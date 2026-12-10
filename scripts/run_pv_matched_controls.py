"""Frozen PV matched D/E/F controls; splitwise permuted F semantics."""
import csv, json, platform, random
from pathlib import Path
import numpy as np
import sklearn
import torch
from torch import nn
from run_pv_matched_abc import ROOT, VIS, SEM, COHORT, OUT as PRIMARY, sha, metrics, Fusion, write_json

OUT=ROOT/'docs/experiment_results/pv_matched_controls_v1'
ART=ROOT/'artifacts/pv_matched_controls_v1'


class Nonlinear(nn.Module):
    def __init__(self, arm):
        super().__init__(); self.arm=arm
        self.head=nn.Sequential(nn.Linear(768,256),nn.LayerNorm(256),nn.GELU(),nn.Linear(256,256),nn.GELU(),nn.Dropout(.1),nn.Linear(256,6))
    def forward(self,v,s): return self.head(v if self.arm=='D' else s)


def build_control(arm):
    if arm in ('D','E'): return Nonlinear(arm)
    if arm=='F': return Fusion()
    raise ValueError('Unknown control')


def split_permutation(splits, seed, n):
    mapping=np.full(n,-1,dtype=np.int64)
    for name,offset in [('train',11),('validation',23),('test',37)]:
        ix=np.asarray(splits[name]); order=np.random.default_rng(seed*1000+offset).permutation(ix)
        if len(order)<2: raise ValueError('Split too small for derangement')
        mapping[order]=np.roll(order,1)
        if set(mapping[ix])!=set(ix) or np.any(mapping[ix]==ix): raise ValueError('Invalid permutation')
    if np.any(mapping<0) or len(set(mapping))!=n: raise ValueError('Splits are not a partition')
    return mapping


def main():
    control=json.loads((OUT/'config.json').read_text()); cp=PRIMARY/'config.json'
    if sha(cp)!=control['primary_config_sha256']: raise ValueError('Primary config changed')
    cfg=json.loads(cp.read_text())
    for p,k in [(VIS,'visual_sha256'),(SEM,'semantic_sha256'),(COHORT,'cohort_sha256')]:
        if sha(p)!=cfg[k]: raise ValueError('Frozen input mismatch')
    rows=[json.loads(line) for line in COHORT.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]
    if len(ids)!=8096 or ids!=sorted(ids) or len(set(ids))!=8096: raise ValueError('Invalid matched IDs')
    split={s:np.array([i for i,r in enumerate(rows) if r['split']==s],dtype=np.int64) for s in ('train','validation','test')}
    if {k:len(v) for k,v in split.items()}!={'train':5670,'validation':1219,'test':1207}: raise ValueError('Invalid splits')
    visual=torch.load(VIS,map_location='cpu',weights_only=True); semantic=torch.load(SEM,map_location='cpu',weights_only=True); vm=visual['metadata']; ix=vm['matched_row_indices']
    if semantic['metadata']['row_to_source_image_id']!=ids or [vm['rows'][i]['source_image_id'] for i in ix]!=ids or len(set(ix))!=8096: raise ValueError('Feature alignment mismatch')
    for r,i in zip(rows,ix):
        q=vm['rows'][i]
        if (r['split'],r['class'],r['class_index'])!=(q['split'],q['class_name'],q['class_index']): raise ValueError('Metadata mismatch')
    V=visual['features'][torch.tensor(ix)]; S=semantic['embeddings']; y=torch.tensor([r['class_index'] for r in rows],dtype=torch.long)
    if not torch.isfinite(V).all() or not torch.isfinite(S).all(): raise ValueError('Nonfinite feature')
    torch.set_num_threads(1); torch.use_deterministic_algorithms(True); ART.mkdir(parents=True,exist_ok=True)
    write_json(OUT/'run_provenance.json',dict(control_config_sha256=sha(OUT/'config.json'),primary_config_sha256=sha(cp),script_sha256=sha(Path(__file__)),python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,sklearn=sklearn.__version__,input_hashes={p.name:sha(p) for p in [VIS,SEM,COHORT]}))
    permutations={}
    for seed in cfg['seeds']:
        p=split_permutation(split,seed,len(rows)); permutations[seed]=p
        with (OUT/f'F_seed_{seed}_permutation.csv').open('x',newline='') as f:
            w=csv.writer(f); w.writerow(['split','source_image_id','semantic_source_image_id']); w.writerows((r['split'],ids[i],ids[p[i]]) for i,r in enumerate(rows))
    all_results=[]
    for arm in ('D','E','F'):
        for seed in cfg['seeds']:
            random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
            model=build_control(arm); opt=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']); lossfn=nn.CrossEntropyLoss()
            param=sum(p.numel() for p in model.parameters() if p.requires_grad); inp=S[torch.tensor(permutations[seed])] if arm=='F' else S
            gen=torch.Generator().manual_seed(seed); best=-1.; bad=0; best_epoch=0; best_state=None; history=[]
            for epoch in range(1,cfg['max_epochs']+1):
                model.train(); order=torch.tensor(split['train'])[torch.randperm(len(split['train']),generator=gen)]; total=0.
                for batch in order.split(cfg['batch_size']):
                    opt.zero_grad(set_to_none=True); logits=model(V[batch],inp[batch]); loss=lossfn(logits,y[batch]); loss.backward(); opt.step(); total+=float(loss.detach())*len(batch)
                model.eval()
                with torch.inference_mode():
                    val=torch.tensor(split['validation']); logits=model(V[val],inp[val]); val_loss=float(lossfn(logits,y[val])); m=metrics(y[val].numpy(),logits.argmax(1).numpy())
                history.append(dict(epoch=epoch,train_loss=total/len(order),validation_loss=val_loss,validation_macro_f1=m['macro_f1'],validation_accuracy=m['accuracy']))
                if m['macro_f1']>best:
                    best=m['macro_f1']; best_epoch=epoch; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}; bad=0
                else:
                    bad+=1
                    if bad>=cfg['patience']: break
            model.load_state_dict(best_state); model.eval(); checkpoint=ART/f'{arm}_seed_{seed}.pt'
            if checkpoint.exists(): raise FileExistsError(checkpoint)
            torch.save(dict(state_dict=best_state,arm=arm,seed=seed,selected_epoch=best_epoch,validation_macro_f1=best,control_config_sha256=sha(OUT/'config.json')),checkpoint)
            ti=torch.tensor(split['test'])
            with torch.inference_mode(): pred=model(V[ti],inp[ti]).argmax(1).numpy()
            truth=y[ti].numpy(); rec=dict(arm=arm,seed=seed,trainable_parameters=param,selected_epoch=best_epoch,validation_macro_f1=best,epochs_run=len(history),test=metrics(truth,pred),checkpoint_sha256=sha(checkpoint))
            if arm=='F': rec['permutation_sha256']=sha(OUT/f'F_seed_{seed}_permutation.csv')
            write_json(OUT/f'{arm}_seed_{seed}_metrics.json',rec); write_json(OUT/f'{arm}_seed_{seed}_history.json',history)
            with (OUT/f'{arm}_seed_{seed}_predictions.csv').open('x',newline='') as f:
                w=csv.writer(f); w.writerow(['source_image_id','class_index','prediction']); w.writerows((ids[i],int(t),int(p)) for i,t,p in zip(split['test'],truth,pred))
            all_results.append(rec); print(arm,seed,'selected',best_epoch,'val',round(best,5),'test',round(rec['test']['macro_f1'],5),flush=True)
    aggregate={a:{k:dict(mean=float(np.mean([r['test'][k] for r in all_results if r['arm']==a])),std=float(np.std([r['test'][k] for r in all_results if r['arm']==a],ddof=1))) for k in ('macro_f1','balanced_accuracy','accuracy')} for a in 'DEF'}
    write_json(OUT/'summary.json',dict(results=all_results,aggregates=aggregate,aggregation='mean and sample standard deviation ddof=1',classes=cfg['classes']))


if __name__=='__main__': main()
