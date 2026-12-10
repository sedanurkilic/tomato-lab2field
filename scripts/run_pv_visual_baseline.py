"""Run only the predeclared PV validation DINOv2-base linear-probe baseline."""
import csv,hashlib,json,random
from pathlib import Path
from collections import Counter
import numpy as np, torch
from sklearn.metrics import f1_score,accuracy_score,balanced_accuracy_score,recall_score,confusion_matrix
from pv_visual_foundation_probe import normalized,strict_best
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_visual_foundation_benchmark_v1';A=R/'artifacts/pv_visual_foundation_benchmark_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl';V=R/'artifacts/dinov2_pv_canonical/pv_cls_features.pt'
def sha(p):
 h=hashlib.sha256();n=0;size=p.stat().st_size
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
 if n!=size or not n:raise ValueError('Incomplete read '+str(p))
 return h.hexdigest()
def metrics(y,p):
 return {'macro_f1':float(f1_score(y,p,labels=list(range(6)),average='macro',zero_division=0)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),'accuracy':float(accuracy_score(y,p)),'per_class_f1':f1_score(y,p,labels=list(range(6)),average=None,zero_division=0).tolist(),'per_class_recall':recall_score(y,p,labels=list(range(6)),average=None,zero_division=0).tolist(),'confusion_matrix':confusion_matrix(y,p,labels=list(range(6))).tolist()}
def main():
 cfg=json.loads((D/'frozen_config.json').read_text());config_sha=sha(D/'frozen_config.json')
 if sha(C)!=cfg['cohort_sha256'] or sha(V)!='0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8':raise ValueError('Input hash mismatch')
 rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows];d=torch.load(V,map_location='cpu',weights_only=True);m=d['metadata'];idx=m['matched_row_indices']
 if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids) or Counter(r['split'] for r in rows)!={'train':5670,'validation':1219,'test':1207}:raise ValueError('Cohort mismatch')
 if (m['model'],m['revision'])!=(cfg['models']['dinov2_b']['id'],cfg['models']['dinov2_b']['revision']) or len(idx)!=8096 or len(set(idx))!=8096:raise ValueError('DINO provenance mismatch')
 for r,i in zip(rows,idx):
  x=m['rows'][i]
  if (x['source_image_id'],x['split'],x['class_name'],x['class_index'],x['image_sha256'])!=(r['source_image_id'],r['split'],r['class'],r['class_index'],r['image_sha256']):raise ValueError('Metadata mismatch')
 x=normalized(d['features'][idx]);y=torch.tensor([r['class_index'] for r in rows]);train=torch.tensor([i for i,r in enumerate(rows) if r['split']=='train']);val=torch.tensor([i for i,r in enumerate(rows) if r['split']=='validation'])
 if x.shape!=(8096,768) or x.dtype!=torch.float32:raise ValueError('Shape mismatch')
 A.mkdir(parents=True,exist_ok=True); torch.set_num_threads(1);torch.use_deterministic_algorithms(True);results=[]
 for seed in cfg['seeds']:
  path=A/f'dinov2_b_seed_{seed}.pt';out=D/f'dinov2_b_seed_{seed}_validation.json';predpath=D/f'dinov2_b_seed_{seed}_validation_predictions.csv'
  if path.exists() or out.exists() or predpath.exists():raise FileExistsError('Refusing overwrite')
  random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);g=torch.Generator().manual_seed(seed);model=torch.nn.Linear(768,6);opt=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']);best=-1;stale=0;history=[]
  for epoch in range(1,cfg['max_epochs']+1):
   model.train();order=train[torch.randperm(len(train),generator=g)];total=0.
   for b in range(0,len(order),cfg['batch_size']):
    q=order[b:b+cfg['batch_size']];opt.zero_grad(set_to_none=True);loss=torch.nn.functional.cross_entropy(model(x[q]),y[q]);loss.backward();opt.step();total+=float(loss.detach())*len(q)
   model.eval()
   with torch.inference_mode():p=model(x[val]).argmax(1).tolist()
   met=metrics(y[val].tolist(),p);score=met['macro_f1'];history.append({'epoch':epoch,'train_loss':total/len(train),'validation':met})
   if score>best:
    best=score;stale=0;torch.save({'state_dict':model.state_dict(),'epoch':epoch,'seed':seed,'config_sha256':config_sha,'input_sha256':sha(V)},path)
   else:stale+=1
   if stale>=cfg['patience']:break
  ck=torch.load(path,map_location='cpu',weights_only=True);model.load_state_dict(ck['state_dict']);model.eval()
  with torch.inference_mode():p=model(x[val]).argmax(1).tolist()
  met=metrics(y[val].tolist(),p)
  if met['macro_f1']!=best or ck['epoch']!=strict_best([h['validation']['macro_f1'] for h in history]):raise ValueError('Selection mismatch')
  with predpath.open('x',newline='') as f:
   w=csv.writer(f);w.writerow(['source_image_id','class_index','prediction']);w.writerows((ids[i],int(y[i]),q) for i,q in zip(val.tolist(),p))
  rec={'candidate':'dinov2_b','seed':seed,'selected_epoch':ck['epoch'],'validation':met,'history':history,'trainable_parameters':sum(a.numel() for a in model.parameters()),'checkpoint':str(path.relative_to(R)),'checkpoint_sha256':sha(path),'input_sha256':sha(V),'cohort_sha256':sha(C),'config_sha256':config_sha,'code_sha256':sha(Path(__file__))}
  with out.open('x') as f:json.dump(rec,f,indent=2);f.write('\n')
  results.append(rec);print('seed',seed,'selected_epoch',ck['epoch'],'validation_macro_f1',best,flush=True)
 print('Baseline validation complete; test intentionally not evaluated')
if __name__=='__main__':main()
