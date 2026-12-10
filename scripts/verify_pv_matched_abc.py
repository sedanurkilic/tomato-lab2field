"""Independently validate prediction artifacts and compute paired source-only diagnostics."""
import csv,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
import torch
from run_pv_matched_abc import ROOT,OUT,ART,VIS,SEM,COHORT,metrics,build_model,sha


def main():
    cfg=json.loads((OUT/'config.json').read_text()); summary=json.loads((OUT/'summary.json').read_text())
    for p,k in [(VIS,'visual_sha256'),(SEM,'semantic_sha256'),(COHORT,'cohort_sha256')]: assert sha(p)==cfg[k]
    cohort=[json.loads(x) for x in COHORT.read_text().splitlines()]; test=[r for r in cohort if r['split']=='test']; val=[i for i,r in enumerate(cohort) if r['split']=='validation']; labels=np.array([r['class_index'] for r in cohort]); ids=[r['source_image_id'] for r in test]
    visual=torch.load(VIS,map_location='cpu',weights_only=True); semantic=torch.load(SEM,map_location='cpu',weights_only=True); V=visual['features'][torch.tensor(visual['metadata']['matched_row_indices'])]; S=semantic['embeddings']; torch.set_num_threads(1)
    predictions={}; paired={}
    for r in summary['results']:
        a=r['arm']; seed=r['seed']; pred=list(csv.DictReader((OUT/f'{a}_seed_{seed}_predictions.csv').open())); assert [x['source_image_id'] for x in pred]==ids
        truth=[int(x['class_index']) for x in pred]; yhat=[int(x['prediction']) for x in pred]; assert truth==[x['class_index'] for x in test]; assert metrics(truth,yhat)==r['test']
        history=json.loads((OUT/f'{a}_seed_{seed}_history.json').read_text()); assert r['selected_epoch']==next(h['epoch'] for h in history if h['validation_macro_f1']==max(x['validation_macro_f1'] for x in history)); assert r['validation_macro_f1']==max(h['validation_macro_f1'] for h in history)
        checkpoint=ART/f'{a}_seed_{seed}.pt'; assert sha(checkpoint)==r['checkpoint_sha256']; state=torch.load(checkpoint,map_location='cpu',weights_only=True); model=build_model(a); model.load_state_dict(state['state_dict']); model.eval()
        with torch.inference_mode():
            vi=torch.tensor(val); valpred=model(V[vi],S[vi]).argmax(1).numpy(); actual=model(V[torch.tensor([i for i,x in enumerate(cohort) if x['split']=='test'])],S[torch.tensor([i for i,x in enumerate(cohort) if x['split']=='test'])]).argmax(1).numpy()
        assert metrics(labels[val],valpred)['macro_f1']==r['validation_macro_f1']; assert actual.tolist()==yhat
        predictions[a,seed]=np.array(yhat)
        if a=='A':
            full=list(csv.DictReader((OUT/f'A_seed_{seed}_full_test_predictions.csv').open())); assert len(full)==1219 and len({x['source_image_id'] for x in full})==1219
            mapped={x['source_image_id']:x for x in full}; assert [int(mapped[i]['prediction']) for i in ids]==yhat
            assert metrics([int(x['class_index']) for x in full],[int(x['prediction']) for x in full])==r['sensitivity']['full']
    truth=np.array([r['class_index'] for r in test]); paired={}
    for seed in cfg['seeds']:
        a=predictions['A',seed]==truth; c=predictions['C',seed]==truth
        paired[str(seed)]=dict(both_correct=int((a&c).sum()),visual_only_correct=int((a&~c).sum()),fusion_only_correct=int((~a&c).sum()),both_wrong=int((~a&~c).sum()))
    perclass=[]
    for i,name in enumerate(cfg['classes']):
        av=[r['test']['per_class_recall'][i] for r in summary['results'] if r['arm']=='A']; cv=[r['test']['per_class_recall'][i] for r in summary['results'] if r['arm']=='C']
        perclass.append(dict(class_name=name,n=int((truth==i).sum()),visual_recall_mean=float(np.mean(av)),fusion_recall_mean=float(np.mean(cv)),fusion_minus_visual_recall_mean=float(np.mean(np.array(cv)-np.array(av)))))
    sens=[]
    for r in summary['results']:
        if r['arm']=='A': sens.append(dict(seed=r['seed'],full_macro_f1=r['sensitivity']['full']['macro_f1'],matched_macro_f1=r['sensitivity']['matched']['macro_f1'],full_minus_matched=float(r['sensitivity']['full']['macro_f1']-r['sensitivity']['matched']['macro_f1'])))
    output=dict(prediction_artifacts_verified=9,exact_checkpoint_validation_and_test_replay=True,paired_correctness=paired,per_class=perclass,sensitivity=sens,source_test_counts=dict(Counter(str(x) for x in truth)),interpretation='Descriptive paired source-test diagnostics; seeds reuse images and do not form independent test datasets.')
    path=OUT/'paired_analysis.json'
    with path.open('x') as f: json.dump(output,f,indent=2); f.write('\n')
    print(json.dumps(output,indent=2))


if __name__=='__main__': main()
