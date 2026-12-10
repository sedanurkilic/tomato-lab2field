"""Fixed PV-only six-candidate mapper comparison; lock validation before test."""
import csv,hashlib,json,os,random,statistics
from pathlib import Path
import numpy as np,torch
from sklearn.metrics import f1_score,accuracy_score,balanced_accuracy_score,recall_score,confusion_matrix
from pv_visual_foundation_v2 import Mapper,fuse,duplicate_feature
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_visual_foundation_benchmark_v2';A=R/'artifacts/pv_visual_foundation_benchmark_v2';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'
def sha(p):
 h=hashlib.sha256();n=0;size=p.stat().st_size
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
 if n!=size or not n:raise ValueError('Incomplete read: '+str(p))
 return h.hexdigest()
def save(p,x):
 with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def metrics(y,p):
 a=list(range(6));return {'macro_f1':float(f1_score(y,p,labels=a,average='macro',zero_division=0)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),'accuracy':float(accuracy_score(y,p)),'per_class_f1':f1_score(y,p,labels=a,average=None,zero_division=0).tolist(),'per_class_recall':recall_score(y,p,labels=a,average=None,zero_division=0).tolist(),'confusion_matrix':confusion_matrix(y,p,labels=a).tolist()}
def predictions(p,ids,labels,pred):
 with p.open('x',newline='') as f:
  w=csv.writer(f);w.writerow(['source_image_id','class_index','prediction']);w.writerows(zip(ids,labels,pred))
def train(name,x,cfg,rows,labels,trainidx,validx,source_hashes):
 out=[];ids=[r['source_image_id'] for r in rows];ckdir=A/'checkpoints';ckdir.mkdir(parents=True,exist_ok=True);config_hash=sha(D/'frozen_config.json')
 for seed in cfg['seeds']:
  cp=ckdir/f'{name}_seed_{seed}.pt';rp=D/f'{name}_seed_{seed}_validation.json';pp=D/f'{name}_seed_{seed}_validation_predictions.csv'
  if cp.exists() or rp.exists() or pp.exists():raise FileExistsError('Refusing overwrite')
  random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);g=torch.Generator().manual_seed(seed);model=Mapper(x.shape[1]);opt=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']);best=-1.;stale=0;history=[]
  for epoch in range(1,cfg['max_epochs']+1):
   model.train();order=trainidx[torch.randperm(len(trainidx),generator=g)];total=0.
   for b in range(0,len(order),cfg['batch_size']):
    q=order[b:b+cfg['batch_size']];opt.zero_grad(set_to_none=True);loss=torch.nn.functional.cross_entropy(model(x[q]),labels[q]);
    if not torch.isfinite(loss):raise ValueError('Nonfinite loss')
    loss.backward();opt.step();total+=float(loss.detach())*len(q)
   model.eval()
   with torch.inference_mode():p=model(x[validx]).argmax(1).tolist()
   met=metrics(labels[validx].tolist(),p);score=met['macro_f1'];history.append({'epoch':epoch,'train_loss':total/len(trainidx),'validation':met})
   if score>best:
    best=score;stale=0;torch.save({'candidate':name,'seed':seed,'epoch':epoch,'config_sha256':config_hash,'state_dict':model.state_dict()},cp)
   else:stale+=1
   if stale>=cfg['patience']:break
  ck=torch.load(cp,map_location='cpu',weights_only=True);model.load_state_dict(ck['state_dict']);model.eval()
  with torch.inference_mode():p=model(x[validx]).argmax(1).tolist()
  met=metrics(labels[validx].tolist(),p)
  if met['macro_f1']!=best or ck['epoch']!=1+max(range(len(history)),key=lambda i:history[i]['validation']['macro_f1']):raise ValueError('Validation selection mismatch')
  predictions(pp,[ids[i] for i in validx.tolist()],labels[validx].tolist(),p)
  rec={'candidate':name,'seed':seed,'selected_epoch':ck['epoch'],'epochs_run':len(history),'convergence':'max_epoch_limit' if len(history)==cfg['max_epochs'] else 'early_stopped','validation':met,'history':history,'trainable_parameters':sum(v.numel() for v in model.parameters()),'input_dimension':x.shape[1],'source_hashes':source_hashes,'config_sha256':config_hash,'checkpoint':str(cp.relative_to(R)),'checkpoint_sha256':sha(cp)};save(rp,rec);out.append(rec);print(name,seed,'selected',ck['epoch'],'epochs',len(history),'validation',best,flush=True)
 return out

def cka(x,y):
 x=x.double()-x.double().mean(0);y=y.double()-y.double().mean(0);xy=(x.T@y).square().sum();xx=(x.T@x).square().sum().sqrt();yy=(y.T@y).square().sum().sqrt();return float(xy/(xx*yy))

def main():
 stat=os.statvfs(R);free=stat.f_bavail*stat.f_frsize
 if free<20*1024**3:raise RuntimeError(f'Training preflight: only {free/1024**3:.3f} GiB writable free; 20 GiB required')
 cfg=json.loads((D/'frozen_config.json').read_text());config_hash=sha(D/'frozen_config.json')
 if sha(C)!=cfg['cohort_sha256']:raise ValueError('Cohort mismatch')
 rows=[json.loads(q) for q in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
 if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids):raise ValueError('IDs')
 labels=torch.tensor([r['class_index'] for r in rows]);trainidx=torch.tensor([i for i,r in enumerate(rows) if r['split']=='train']);validx=torch.tensor([i for i,r in enumerate(rows) if r['split']=='validation']);testidx=torch.tensor([i for i,r in enumerate(rows) if r['split']=='test']);assert (len(trainidx),len(validx),len(testidx))==(5670,1219,1207)
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);features={};hashes={}
 for name,spec in cfg['models'].items():
  p=A/'features'/f'{name}.pt';rep=json.loads((D/f'{name}_representation.json').read_text());data=torch.load(p,map_location='cpu',weights_only=True);x=data['features'];m=data['metadata']
  if sha(p)!=rep['artifact_sha256'] or (m['model'],m['revision'])!=(spec['id'],spec['revision']) or m['source_ids']!=ids or m['image_sha256']!=[r['image_sha256'] for r in rows] or x.shape!=(8096,spec['dimension']) or x.dtype!=torch.float32 or not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Feature provenance mismatch '+name)
  features[name]=x;hashes[name]=sha(p)
 save(D/'training_preflight.json',{'status':'pass','free_bytes':free,'minimum_free_bytes':20*1024**3,'config_sha256':config_hash,'feature_sha256':hashes,'models_verified':list(features),'no_plantdoc':True})
 similarity={}
 for a,b in [('dinov2_b','dinov2_l'),('dinov2_b','dinov3_l'),('dinov2_b','clip_l'),('dinov2_l','dinov3_l'),('dinov2_l','clip_l'),('dinov3_l','clip_l')]:similarity[f'{a}__{b}']=cka(features[a][validx],features[b][validx])
 save(D/'validation_feature_similarity.json',{'metric':'centered linear CKA','subset':'PV validation only','values':similarity,'diagnostic_only':True})
 allruns={};inputs={}
 for candidate,components in cfg['candidates'].items():
  inputs[candidate]=features[components[0]] if len(components)==1 else fuse([features[c] for c in components]);allruns[candidate]=train(candidate,inputs[candidate],cfg,rows,labels,trainidx,validx,{c:hashes[c] for c in components})
 means={k:statistics.mean(q['validation']['macro_f1'] for q in rr) for k,rr in allruns.items()};controls={}
 def rank(n):return (-means[n],statistics.stdev(r['validation']['macro_f1'] for r in allruns[n]),-min(statistics.mean(r['validation']['per_class_f1'][i] for r in allruns[n]) for i in range(6)),n)
 single=[k for k,v in cfg['candidates'].items() if len(v)==1];best_single=sorted(single,key=rank)[0]
 for name,components in cfg['candidates'].items():
  if len(components)==1:continue
  if means[name]-means[best_single]>=.005:
   cname=f'{name}__duplicate_{best_single}';inputs[cname]=duplicate_feature(features[best_single],inputs[name].shape[1]);controls[cname]=train(cname,inputs[cname],cfg,rows,labels,trainidx,validx,{best_single:hashes[best_single]})
 top=sorted(means,key=rank)[0]
 chosen=best_single if len(cfg['candidates'][top])>1 and means[top]-means[best_single]<.001 else top
 runs=[r for rr in list(allruns.values())+list(controls.values()) for r in rr]
 for r in runs:
  if sha(R/r['checkpoint'])!=r['checkpoint_sha256']:raise ValueError('Checkpoint changed')
 if sha(D/'frozen_config.json')!=config_hash:raise ValueError('Config changed')
 lock={'selection_rule':cfg['selection'],'selected_candidate':chosen,'mean_validation_macro_f1':means,'capacity_controls':list(controls),'config_sha256':config_hash,'feature_sha256':hashes,'model_code_sha256':sha(R/'scripts/pv_visual_foundation_v2.py'),'training_code_sha256':sha(Path(__file__)),'selected_checkpoints':[{'candidate':r['candidate'],'seed':r['seed'],'epoch':r['selected_epoch'],'path':r['checkpoint'],'sha256':r['checkpoint_sha256']} for r in runs]};save(D/'validation_selection_lock.json',lock)
 print('VALIDATION LOCKED selected',chosen,'beginning descriptive PV test',flush=True)
 for r in runs:
  cp=R/r['checkpoint']
  if sha(cp)!=r['checkpoint_sha256'] or sha(D/'frozen_config.json')!=config_hash:raise ValueError('Lock changed')
  model=Mapper(r['input_dimension']);model.load_state_dict(torch.load(cp,map_location='cpu',weights_only=True)['state_dict']);model.eval()
  with torch.inference_mode():p=model(inputs[r['candidate']][testidx]).argmax(1).tolist()
  predictions(D/f"{r['candidate']}_seed_{r['seed']}_test_predictions.csv",[ids[i] for i in testidx.tolist()],labels[testidx].tolist(),p);save(D/f"{r['candidate']}_seed_{r['seed']}_test.json",{'candidate':r['candidate'],'seed':r['seed'],'checkpoint_sha256':r['checkpoint_sha256'],'test':metrics(labels[testidx].tolist(),p)})
 print('ALL PV TEST EVALUATIONS COMPLETE',flush=True)
if __name__=='__main__':main()
