"""Replay exact-architecture controls and calculate paired PV-only contrasts."""
import csv,json
import numpy as np
import torch
from run_pv_matched_abc import ROOT, VIS, SEM, COHORT, OUT as PRIMARY, sha, metrics
from run_pv_exact_controls import OUT, ART, build_exact, branch_inputs


def main():
    cfg=json.loads((PRIMARY/'config.json').read_text()); exact=json.loads((OUT/'summary.json').read_text()); primary=json.loads((PRIMARY/'summary.json').read_text()); shuffled=json.loads((ROOT/'docs/experiment_results/pv_matched_controls_v1/summary.json').read_text())
    for p,k in [(VIS,'visual_sha256'),(SEM,'semantic_sha256'),(COHORT,'cohort_sha256')]: assert sha(p)==cfg[k]
    rows=[json.loads(x) for x in COHORT.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]; split={s:np.array([i for i,r in enumerate(rows) if r['split']==s]) for s in ('train','validation','test')}
    visual=torch.load(VIS,map_location='cpu',weights_only=True); V=visual['features'][torch.tensor(visual['metadata']['matched_row_indices'])]; y=torch.tensor([r['class_index'] for r in rows]); torch.set_num_threads(1); pred={}
    for r in exact['results']:
        a=r['arm']; seed=r['seed']; data=list(csv.DictReader((OUT/f'{a}_seed_{seed}_predictions.csv').open())); ti=split['test']; truth=[int(q['class_index']) for q in data]; yp=[int(q['prediction']) for q in data]
        assert [q['source_image_id'] for q in data]==[ids[i] for i in ti] and truth==y[torch.tensor(ti)].tolist() and metrics(truth,yp)==r['test']
        history=json.loads((OUT/f'{a}_seed_{seed}_history.json').read_text()); assert r['selected_epoch']==next(q['epoch'] for q in history if q['validation_macro_f1']==max(z['validation_macro_f1'] for z in history))
        checkpoint=ART/f'{a}_seed_{seed}.pt'; assert sha(checkpoint)==r['checkpoint_sha256']; model=build_exact(); model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True)['state_dict']); model.eval(); second=branch_inputs(a,V)
        with torch.inference_mode():
            vi=torch.tensor(split['validation']); t=torch.tensor(ti); vp=model(V[vi],second[vi]).argmax(1).numpy(); tp=model(V[t],second[t]).argmax(1).numpy()
        assert metrics(y[vi].numpy(),vp)['macro_f1']==r['validation_macro_f1'] and tp.tolist()==yp
        pred[a,seed]=np.array(yp)
    allr={(r['arm'],r['seed']):r for r in primary['results']+shuffled['results']+exact['results']}; deltas={}; classes=[]
    for seed in cfg['seeds']:
        deltas[str(seed)]={f'C_minus_{a}':allr['C',seed]['test']['macro_f1']-allr[a,seed]['test']['macro_f1'] for a in ('H','G','F')}
    for i,name in enumerate(cfg['classes']):
        item={'class_name':name}
        for a in ('H','G','F'):
            d=[allr['C',seed]['test']['per_class_recall'][i]-allr[a,seed]['test']['per_class_recall'][i] for seed in cfg['seeds']]
            item[f'C_minus_{a}_recall']=d; item[f'C_minus_{a}_mean']=float(np.mean(d))
        classes.append(item)
    result=dict(replayed=[f'{a}_{s}' for a,s in pred],checkpoint_prediction_replay_exact=True,seed_deltas=deltas,per_class_recall_deltas=classes,aggregation='mean and sample standard deviation ddof=1')
    with (OUT/'verification.json').open('x') as f: json.dump(result,f,indent=2); f.write('\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
