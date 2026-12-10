"""Pre-registered source-only matched A/B/C probes; no target data."""
import csv
import hashlib
import json
import platform
import random
from collections import Counter
from pathlib import Path

import numpy as np
import sklearn
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, recall_score
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/experiment_results/pv_matched_abc_v1'
ART = ROOT/'artifacts/pv_matched_abc_v1'
VIS = ROOT/'artifacts/dinov2_pv_canonical/pv_cls_features.pt'
SEM = ROOT/'artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt'
COHORT = ROOT/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metrics(y, pred):
    labs=list(range(6))
    return dict(macro_f1=float(f1_score(y,pred,labels=labs,average='macro',zero_division=0)),
                balanced_accuracy=float(balanced_accuracy_score(y,pred)), accuracy=float(accuracy_score(y,pred)),
                per_class_recall=recall_score(y,pred,labels=labs,average=None,zero_division=0).tolist(),
                per_class_f1=f1_score(y,pred,labels=labs,average=None,zero_division=0).tolist(),
                confusion_matrix=confusion_matrix(y,pred,labels=labs).tolist())


class Fusion(nn.Module):
    def __init__(self):
        super().__init__()
        self.visual=nn.Sequential(nn.Linear(768,256),nn.LayerNorm(256),nn.GELU())
        self.semantic=nn.Sequential(nn.Linear(768,256),nn.LayerNorm(256),nn.GELU())
        self.head=nn.Sequential(nn.Linear(512,256),nn.GELU(),nn.Dropout(.1),nn.Linear(256,6))
    def forward(self,v,s):
        return self.head(torch.cat([self.visual(v),self.semantic(s)],dim=1))


class Single(nn.Module):
    def __init__(self,arm):
        super().__init__(); self.arm=arm; self.head=nn.Linear(768,6)
    def forward(self,v,s):
        return self.head(v if self.arm=='A' else s)


def build_model(arm):
    if arm=='C': return Fusion()
    if arm in ('A','B'): return Single(arm)
    raise ValueError('Unknown arm')


def write_json(path, value):
    with path.open('x') as f: json.dump(value,f,indent=2,allow_nan=False); f.write('\n')


def main():
    cfg=json.loads((OUT/'config.json').read_text())
    for p,k in [(VIS,'visual_sha256'),(SEM,'semantic_sha256'),(COHORT,'cohort_sha256')]:
        if sha(p)!=cfg[k]: raise ValueError('Frozen input mismatch: '+str(p))
    rows=[json.loads(line) for line in COHORT.read_text().splitlines()]
    ids=[r['source_image_id'] for r in rows]
    if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids): raise ValueError('cohort IDs')
    visual=torch.load(VIS,map_location='cpu',weights_only=True)
    semantic=torch.load(SEM,map_location='cpu',weights_only=True)
    vm=visual['metadata']; ix=vm['matched_row_indices']
    if semantic['metadata']['row_to_source_image_id']!=ids or [vm['rows'][i]['source_image_id'] for i in ix]!=ids: raise ValueError('feature ID mismatch')
    if len(ix)!=len(set(ix)) or tuple(semantic['embeddings'].shape)!=(8096,768): raise ValueError('feature shape or duplicates')
    for r,i in zip(rows,ix):
        q=vm['rows'][i]
        if (r['split'],r['class'],r['class_index'])!=(q['split'],q['class_name'],q['class_index']): raise ValueError('split/class mismatch')
    V=visual['features'][torch.tensor(ix)]; S=semantic['embeddings']; y=torch.tensor([r['class_index'] for r in rows],dtype=torch.long)
    if not torch.isfinite(V).all() or not torch.isfinite(S).all(): raise ValueError('nonfinite features')
    split={s:np.array([i for i,r in enumerate(rows) if r['split']==s],dtype=np.int64) for s in ('train','validation','test')}
    if {s:len(v) for s,v in split.items()}!={'train':5670,'validation':1219,'test':1207}: raise ValueError('split sizes')
    full_test=[r for r in vm['rows'] if r['split']=='test']
    if len(full_test)!=1219: raise ValueError('full PV test size')
    full_ids=[r['source_image_id'] for r in full_test]; full_labels=np.array([r['class_index'] for r in full_test]); full_v=visual['features'][torch.tensor([r['row_index'] for r in full_test])]
    if not set(ids[i] for i in split['test'])<=set(full_ids): raise ValueError('full test mismatch')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    ART.mkdir(parents=True,exist_ok=True)
    write_json(OUT/'run_provenance.json',dict(config_sha256=sha(OUT/'config.json'),script_sha256=sha(Path(__file__)),python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,sklearn=sklearn.__version__,input_hashes={p.name:sha(p) for p in [VIS,SEM,COHORT]}, counts={s:len(v) for s,v in split.items()}))
    all_results=[]
    for arm in ('A','B','C'):
        for seed in cfg['seeds']:
            random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
            model=build_model(arm); optimizer=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']); lossfn=nn.CrossEntropyLoss()
            nparams=sum(p.numel() for p in model.parameters() if p.requires_grad)
            gen=torch.Generator().manual_seed(seed); best=-1.; best_epoch=0; bad=0; best_state=None; history=[]
            for epoch in range(1,cfg['max_epochs']+1):
                model.train(); order=torch.tensor(split['train'])[torch.randperm(len(split['train']),generator=gen)]; total_loss=0.
                for batch in order.split(cfg['batch_size']):
                    optimizer.zero_grad(set_to_none=True); logits=model(V[batch],S[batch]); loss=lossfn(logits,y[batch]); loss.backward(); optimizer.step(); total_loss+=float(loss.detach())*len(batch)
                model.eval()
                with torch.inference_mode():
                    val=torch.tensor(split['validation']); logits=model(V[val],S[val]); vl=float(lossfn(logits,y[val])); pred=logits.argmax(1).numpy(); yv=y[val].numpy(); met=metrics(yv,pred)
                history.append(dict(epoch=epoch,train_loss=total_loss/len(order),validation_loss=vl,validation_macro_f1=met['macro_f1'],validation_accuracy=met['accuracy']))
                if met['macro_f1']>best:
                    best=met['macro_f1']; best_epoch=epoch; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}; bad=0
                else:
                    bad+=1
                    if bad>=cfg['patience']: break
            model.load_state_dict(best_state); model.eval(); checkpoint=ART/f'{arm}_seed_{seed}.pt'
            if checkpoint.exists(): raise FileExistsError(checkpoint)
            torch.save(dict(state_dict=best_state,arm=arm,seed=seed,selected_epoch=best_epoch,validation_macro_f1=best,config_sha256=sha(OUT/'config.json')),checkpoint)
            if arm=='A':
                with torch.inference_mode(): allpred=model(full_v,torch.zeros_like(full_v)).argmax(1).numpy()
                full_map={id:i for i,id in enumerate(full_ids)}
                selected_indices=[full_map[ids[i]] for i in split['test']]; pred=allpred[selected_indices]; truth=full_labels[selected_indices]
                sensitivity=dict(full=metrics(full_labels,allpred),matched=metrics(truth,pred),full_n=len(full_ids),matched_n=len(truth))
                with (OUT/f'A_seed_{seed}_full_test_predictions.csv').open('x',newline='') as f:
                    w=csv.writer(f); w.writerow(['source_image_id','class_index','prediction']); w.writerows(zip(full_ids,full_labels.tolist(),allpred.tolist()))
            else:
                ti=torch.tensor(split['test'])
                with torch.inference_mode(): pred=model(V[ti],S[ti]).argmax(1).numpy()
                truth=y[ti].numpy(); sensitivity=None
            m=metrics(truth,pred)
            record=dict(arm=arm,seed=seed,trainable_parameters=nparams,selected_epoch=best_epoch,validation_macro_f1=best,epochs_run=len(history),test=m,sensitivity=sensitivity,checkpoint_sha256=sha(checkpoint))
            write_json(OUT/f'{arm}_seed_{seed}_metrics.json',record); write_json(OUT/f'{arm}_seed_{seed}_history.json',history)
            with (OUT/f'{arm}_seed_{seed}_predictions.csv').open('x',newline='') as f:
                w=csv.writer(f); w.writerow(['source_image_id','class_index','prediction']); w.writerows((ids[i],int(t),int(p)) for i,t,p in zip(split['test'],truth,pred))
            all_results.append(record); print(arm,seed,'selected',best_epoch,'val',round(best,5),'test',round(m['macro_f1'],5),flush=True)
    summary=dict(results=all_results, aggregation='sample standard deviation ddof=1', class_names=cfg['classes'])
    summary['aggregates']={a:{k:dict(mean=float(np.mean([r['test'][k] for r in all_results if r['arm']==a])),std=float(np.std([r['test'][k] for r in all_results if r['arm']==a],ddof=1))) for k in ('macro_f1','balanced_accuracy','accuracy')} for a in ('A','B','C')}
    write_json(OUT/'summary.json',summary)


if __name__=='__main__': main()
