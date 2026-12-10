"""PV-only fixed shared-latent experiment; selection lock precedes test evaluation."""
import csv,hashlib,json,random,sys,time
from collections import Counter
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,f1_score,recall_score
from pv_shared_latent_teacher import Teacher,Unimodal,alignment_loss
from pv_token_cross_attention import split_derangement
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_shared_latent_teacher_v1';A=R/'artifacts/pv_shared_latent_teacher_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl';V=R/'artifacts/dinov2_pv_canonical/pv_cls_features.pt';T=R/'artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt'

def sha(p):
    h=hashlib.sha256();n=0;size=p.stat().st_size
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
    if n!=size or n==0: raise ValueError(f'Incomplete file read {p}: {n}/{size}')
    return h.hexdigest()

def save(path,data):
    with path.open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')

def get_metrics(y,p):
    classes=list(range(6));return {'macro_f1':float(f1_score(y,p,labels=classes,average='macro',zero_division=0)),'balanced_accuracy':float(balanced_accuracy_score(y,p)),'accuracy':float(accuracy_score(y,p)),'per_class_f1':f1_score(y,p,labels=classes,average=None,zero_division=0).tolist(),'per_class_recall':recall_score(y,p,labels=classes,average=None,zero_division=0).tolist(),'confusion_matrix':confusion_matrix(y,p,labels=classes).tolist()}

def verify_inputs(cfg):
    if sha(C)!=cfg['cohort_sha256'] or sha(V)!=cfg['dino_tensor_sha256'] or sha(T)!=cfg['gte_tensor_sha256']:raise ValueError('Input artifact hash mismatch')
    rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
    if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids) or Counter(r['split'] for r in rows)!={'train':5670,'validation':1219,'test':1207}:raise ValueError('Cohort mismatch')
    vd=torch.load(V,map_location='cpu',weights_only=True);td=torch.load(T,map_location='cpu',weights_only=True); vm=vd['metadata'];tm=td['metadata']; indices=vm['matched_row_indices']
    if (vm['model'],vm['revision'])!=(cfg['dino_model'],cfg['dino_revision']) or (tm['model'],tm['revision'])!=(cfg['gte_model'],cfg['gte_revision']):raise ValueError('Encoder revision mismatch')
    if len(indices)!=8096 or len(set(indices))!=8096 or tm['source_ids']!=ids or tm['cohort_sha256']!=cfg['cohort_sha256'] or tm['text_sha256']!=[hashlib.sha256(r['overall_summary'].encode()).hexdigest() for r in rows]:raise ValueError('Source text or ordering mismatch')
    for r,i in zip(rows,indices):
        a=vm['rows'][i]
        if (a['source_image_id'],a['split'],a['class_name'],a['class_index'],a['image_sha256'])!=(r['source_image_id'],r['split'],r['class'],r['class_index'],r['image_sha256']):raise ValueError('Visual metadata mismatch')
    v=vd['features'][indices].contiguous();t=td['embeddings'].contiguous()
    for x in (v,t):
        if x.shape!=(8096,768) or x.dtype!=torch.float32 or not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Invalid source tensor')
    if not torch.allclose(t.norm(dim=1),torch.ones(8096),atol=1e-6,rtol=0):raise ValueError('GTE unit norm mismatch')
    return rows,ids,indices,v,t

def losses(j,a,b,zv,zt,y,cfg):
    lj=F.cross_entropy(j,y);lv=F.cross_entropy(a,y);lt=F.cross_entropy(b,y);la=alignment_loss(zv,zt,cfg['temperature']);w=cfg['loss']
    return lj+w['visual']*lv+w['semantic']*lt+w['alignment']*la,{'joint':lj,'visual':lv,'semantic':lt,'alignment':la}

def evaluate(model,kind,idx,labels,v,t,mapping,cfg):
    model.eval();truth=[];pred={'joint':[],'visual':[],'semantic':[]}; loss_sum={k:0. for k in ('joint','visual','semantic','alignment','total')};pos=neg=0.;n=neg_n=0
    with torch.inference_mode():
        for begin in range(0,len(idx),cfg['batch_size']):
            ix=idx[begin:begin+cfg['batch_size']];y=labels[ix];x=v[ix];z=t[torch.tensor([mapping[int(i)] for i in ix],dtype=torch.long)]; count=len(ix);truth.extend(y.tolist());n+=count
            if kind=='A2':pred['visual'].extend(model(x).argmax(1).tolist());continue
            if kind=='B2':pred['semantic'].extend(model(z).argmax(1).tolist());continue
            j,a,b,zv,zt=model(x,z);total,parts=losses(j,a,b,zv,zt,y,cfg)
            for key,logits in [('joint',j),('visual',a),('semantic',b)]:pred[key].extend(logits.argmax(1).tolist())
            for key,val in parts.items():loss_sum[key]+=float(val)*count
            loss_sum['total']+=float(total)*count
            cos=F.normalize(zv,dim=1)@F.normalize(zt,dim=1).T;diag=cos.diagonal().sum().item();pos+=diag;neg+=cos.sum().item()-diag;neg_n+=count*(count-1)
    metrics={k:get_metrics(truth,p) for k,p in pred.items() if p};diag=None
    if kind in ('T','TS'):diag={'losses':{k:x/n for k,x in loss_sum.items()},'mean_assigned_pair_cosine':pos/n,'mean_off_diagonal_cosine':neg/neg_n,'pair_scope':'assigned pair; TS pairs are deliberately mismatched','negative_scope':'all off-diagonal pairs within each deterministic evaluation batch'}
    return metrics,pred,diag

def write_predictions(path,kind,idx,rows,mapping,pred):
    with path.open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id','split','class_index','predicted_visual','predicted_semantic','predicted_joint'])
        for j,i in enumerate(idx.tolist()):
            row=rows[i];w.writerow([row['source_image_id'],rows[mapping[i]]['source_image_id'] if kind!='A2' else '',row['split'],row['class_index']]+[pred[k][j] if pred[k] else '' for k in ('visual','semantic','joint')])

def main():
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);cfg=json.loads((D/'frozen_config.json').read_text()); config_hash=sha(D/'frozen_config.json');rows,ids,indices,v,t=verify_inputs(cfg);labels=torch.tensor([r['class_index'] for r in rows]);splits=[r['split'] for r in rows];parts={s:torch.tensor([i for i,x in enumerate(splits) if x==s],dtype=torch.long) for s in ('train','validation','test')};identity=list(range(len(rows)));mapping=split_derangement(splits,cfg['shuffle_mapping_seed'])
    if len(set(mapping))!=8096 or any(i==j or splits[i]!=splits[j] for i,j in enumerate(mapping)):raise ValueError('Invalid derangement')
    A.mkdir(parents=True,exist_ok=True);out=A/'checkpoints';out.mkdir(exist_ok=False)
    with (D/'source_mapping.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['source_image_id','split','class','class_index','dino_row_index','text_sha256']);w.writerows((r['source_image_id'],r['split'],r['class'],r['class_index'],i,hashlib.sha256(r['overall_summary'].encode()).hexdigest()) for r,i in zip(rows,indices))
    with (D/'shuffled_mapping.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id','split']);w.writerows((ids[i],ids[j],splits[i]) for i,j in enumerate(mapping))
    sh=sha(D/'shuffled_mapping.csv');save(D/'input_verification.json',{'status':'pass','rows':len(rows),'split_counts':dict(Counter(splits)),'dino_shape':list(v.shape),'gte_shape':list(t.shape),'source_mapping_sha256':sha(D/'source_mapping.csv'),'permutation_sha256':sh,'config_sha256':config_hash,'dino_sha256':sha(V),'gte_sha256':sha(T),'training_code_sha256':sha(Path(__file__)),'model_code_sha256':sha(R/'scripts/pv_shared_latent_teacher.py'),'python':sys.version,'torch':str(torch.__version__),'numpy':np.__version__})
    selected=[]
    for kind in cfg['arms']:
        for seed in cfg['seeds']:
            if sha(D/'frozen_config.json')!=config_hash:raise ValueError('Config changed')
            random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);g=torch.Generator().manual_seed(seed);model=Teacher() if kind in ('T','TS') else Unimodal();count=sum(p.numel() for p in model.parameters())
            if count!=cfg['trainable_parameters'][kind]:raise ValueError('Parameter count')
            opt=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']);best=-1.;stale=0;best_epoch=0;history=[];path=out/f'{kind}_seed_{seed}.pt';mp=mapping if kind=='TS' else identity;head='visual' if kind=='A2' else ('semantic' if kind=='B2' else 'joint')
            for epoch in range(1,cfg['max_epochs']+1):
                started=time.monotonic();model.train();order=parts['train'][torch.randperm(len(parts['train']),generator=g)];train_loss={k:0. for k in ('total','joint','visual','semantic','alignment')};n=0
                for begin in range(0,len(order),cfg['batch_size']):
                    ix=order[begin:begin+cfg['batch_size']];y=labels[ix];x=v[ix];z=t[torch.tensor([mp[int(i)] for i in ix])];opt.zero_grad(set_to_none=True)
                    if kind in ('T','TS'):
                        j,a,b,zv,zt=model(x,z);loss,ls=losses(j,a,b,zv,zt,y,cfg)
                        for key,val in ls.items():train_loss[key]+=float(val.detach())*len(ix)
                    else:loss=F.cross_entropy(model(x if kind=='A2' else z),y)
                    if not torch.isfinite(loss):raise ValueError('Nonfinite training loss')
                    loss.backward();opt.step();train_loss['total']+=float(loss.detach())*len(ix);n+=len(ix)
                val,_,diag=evaluate(model,kind,parts['validation'],labels,v,t,mp,cfg);score=val[head]['macro_f1'];history.append({'epoch':epoch,'training_losses':{k:(x/n if kind in ('T','TS') or k=='total' else None) for k,x in train_loss.items()},'validation':val,'validation_alignment':diag,'seconds':time.monotonic()-started})
                if score>best:
                    best=score;best_epoch=epoch;stale=0;torch.save({'kind':kind,'seed':seed,'epoch':epoch,'config_sha256':config_hash,'validation_macro_f1':score,'state_dict':model.state_dict()},path)
                else:stale+=1
                print(kind,seed,'epoch',epoch,'val_f1',round(score,6),flush=True)
                if stale>=cfg['patience']:break
            ck=torch.load(path,map_location='cpu',weights_only=True);model.load_state_dict(ck['state_dict']);val,pred,diag=evaluate(model,kind,parts['validation'],labels,v,t,mp,cfg)
            if abs(val[head]['macro_f1']-best)>1e-12:raise ValueError('Selected checkpoint mismatch')
            write_predictions(D/f'{kind}_seed_{seed}_validation_predictions.csv',kind,parts['validation'],rows,mp,pred)
            rec={'kind':kind,'seed':seed,'selected_epoch':best_epoch,'validation':val,'alignment_diagnostics':diag,'history':history,'parameters':count,'checkpoint':str(path.relative_to(R)),'checkpoint_sha256':sha(path)};save(D/f'{kind}_seed_{seed}_validation.json',rec);selected.append(rec)
    if sha(D/'shuffled_mapping.csv')!=sh or sha(D/'frozen_config.json')!=config_hash:raise ValueError('Mapping or config changed')
    for rec in selected:
        if sha(R/rec['checkpoint'])!=rec['checkpoint_sha256']:raise ValueError('Checkpoint changed before selection lock')
    lock={'config_sha256':config_hash,'permutation_sha256':sh,'training_code_sha256':sha(Path(__file__)),'model_code_sha256':sha(R/'scripts/pv_shared_latent_teacher.py'),'selection_rule':cfg['selection'],'models':[{'kind':r['kind'],'seed':r['seed'],'epoch':r['selected_epoch'],'checkpoint':r['checkpoint'],'sha256':r['checkpoint_sha256']} for r in selected]};save(D/'validation_selection_lock.json',lock)
    if sha(D/'validation_selection_lock.json')==hashlib.sha256(b'').hexdigest():raise ValueError('Empty selection lock')
    print('ALL TWELVE VALIDATION SELECTIONS LOCKED; descriptive test begins',flush=True)
    for r in selected:
        if sha(R/r['checkpoint'])!=r['checkpoint_sha256'] or sha(D/'frozen_config.json')!=config_hash:raise ValueError('Locked file changed')
        kind=r['kind'];seed=r['seed'];model=Teacher() if kind in ('T','TS') else Unimodal();model.load_state_dict(torch.load(R/r['checkpoint'],map_location='cpu',weights_only=True)['state_dict']);mp=mapping if kind=='TS' else identity
        met,pred,diag=evaluate(model,kind,parts['test'],labels,v,t,mp,cfg);write_predictions(D/f'{kind}_seed_{seed}_test_predictions.csv',kind,parts['test'],rows,mp,pred);save(D/f'{kind}_seed_{seed}_test.json',{'kind':kind,'seed':seed,'checkpoint_sha256':r['checkpoint_sha256'],'test':met,'alignment_diagnostics':diag});print(kind,seed,'test evaluated',flush=True)
    print('experiment complete',flush=True)
if __name__=='__main__':main()
