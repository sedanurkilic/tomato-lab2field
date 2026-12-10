"""Replay selected D/E/F PV checkpoints and audit permutations."""
import csv,json
from pathlib import Path
import numpy as np
import torch
from run_pv_matched_abc import ROOT, VIS,SEM,COHORT,OUT as PRIMARY,sha,metrics
from run_pv_matched_controls import OUT, ART, split_permutation, build_control


def main():
    controls=json.loads((OUT/'summary.json').read_text()); primary=json.loads((PRIMARY/'summary.json').read_text()); cfg=json.loads((PRIMARY/'config.json').read_text())
    rows=[json.loads(line) for line in COHORT.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]; splits={s:np.array([i for i,r in enumerate(rows) if r['split']==s]) for s in ('train','validation','test')}
    visual=torch.load(VIS,map_location='cpu',weights_only=True); semantic=torch.load(SEM,map_location='cpu',weights_only=True); V=visual['features'][torch.tensor(visual['metadata']['matched_row_indices'])]; S=semantic['embeddings']; labels=torch.tensor([r['class_index'] for r in rows]); torch.set_num_threads(1)
    permutations={}
    for seed in cfg['seeds']:
        mapping=split_permutation(splits,seed,len(rows)); data=list(csv.DictReader((OUT/f'F_seed_{seed}_permutation.csv').open())); assert len(data)==len(rows)
        for i,r in enumerate(data): assert (r['split'],r['source_image_id'],r['semantic_source_image_id'])==(rows[i]['split'],ids[i],ids[mapping[i]])
        for ix in splits.values(): assert set(mapping[ix])==set(ix) and np.all(mapping[ix]!=ix)
        permutations[seed]=mapping
    preds={}; replay=[]
    for r in controls['results']:
        a=r['arm']; seed=r['seed']; pred=list(csv.DictReader((OUT/f'{a}_seed_{seed}_predictions.csv').open())); ti=splits['test']; assert [p['source_image_id'] for p in pred]==[ids[i] for i in ti]; y=[int(p['class_index']) for p in pred]; yp=[int(p['prediction']) for p in pred]
        assert y==labels[torch.tensor(ti)].tolist() and metrics(y,yp)==r['test']; h=json.loads((OUT/f'{a}_seed_{seed}_history.json').read_text()); assert r['selected_epoch']==next(q['epoch'] for q in h if q['validation_macro_f1']==max(z['validation_macro_f1'] for z in h))
        path=ART/f'{a}_seed_{seed}.pt'; assert sha(path)==r['checkpoint_sha256']; checkpoint=torch.load(path,map_location='cpu',weights_only=True); model=build_control(a); model.load_state_dict(checkpoint['state_dict']); model.eval(); inp=S[torch.tensor(permutations[seed])] if a=='F' else S
        with torch.inference_mode():
            vi=torch.tensor(splits['validation']); test=torch.tensor(ti); vp=model(V[vi],inp[vi]).argmax(1).numpy(); tp=model(V[test],inp[test]).argmax(1).numpy()
        assert metrics(labels[vi].numpy(),vp)['macro_f1']==r['validation_macro_f1'] and tp.tolist()==yp
        if a=='F': assert sha(OUT/f'F_seed_{seed}_permutation.csv')==r['permutation_sha256']
        preds[a,seed]=np.array(yp); replay.append(f'{a}_{seed}')
    combined={(r['arm'],r['seed']):r for r in primary['results']+controls['results']}; deltas={}; cls=[]
    for seed in cfg['seeds']:
        c=combined['C',seed]['test']; d=combined['D',seed]['test']; f=combined['F',seed]['test']
        deltas[str(seed)]=dict(C_minus_D=c['macro_f1']-d['macro_f1'],C_minus_F=c['macro_f1']-f['macro_f1'])
    for i,name in enumerate(cfg['classes']):
        changes={k:[combined['C',s]['test']['per_class_recall'][i]-combined[k,s]['test']['per_class_recall'][i] for s in cfg['seeds']] for k in ('D','F')}
        cls.append(dict(class_name=name,C_minus_D_recall=changes['D'],C_minus_F_recall=changes['F'],C_minus_D_mean=float(np.mean(changes['D'])),C_minus_F_mean=float(np.mean(changes['F']))))
    result=dict(replayed=replay,permutation_within_split_exact=True,permutation_no_fixed_points=True,seed_deltas=deltas,per_class_recall_deltas=cls)
    with (OUT/'verification.json').open('x') as f: json.dump(result,f,indent=2); f.write('\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
