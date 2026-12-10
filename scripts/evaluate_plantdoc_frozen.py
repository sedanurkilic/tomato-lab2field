"""Frozen PV checkpoints evaluated once on a finalized PlantDoc semantic cohort."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
import torch
from run_pv_matched_abc import ROOT,metrics,build_model,sha

DOCS=ROOT/'docs/experiment_results/plantdoc_external_frozen_v1'
ART=ROOT/'artifacts/plantdoc_external_frozen_v1'


def main():
    config=json.loads((DOCS/'frozen_config.json').read_text()); plan=json.loads((DOCS/'evaluation_plan.json').read_text()); cohort=DOCS/'cohort.jsonl'; full=[json.loads(x) for x in cohort.read_text().splitlines()]
    if sha(cohort)!=config['cohort_sha256'] or sha(cohort)!=plan['cohort_sha256'] or sha(DOCS/'frozen_config.json')!=plan['frozen_config_sha256']: raise ValueError('Frozen cohort or config mismatch')
    dino=ART/'dino_cls.pt'; semantic=ART/'siglip_semantics.pt'; sem_meta=ART/'siglip_semantics.json'
    if not semantic.is_file() or not sem_meta.is_file(): raise RuntimeError('Finalized matched semantic embeddings required before any target metrics')
    coverage=json.loads((DOCS/'semantic_coverage_status.json').read_text()); 
    if any(k!='exhausted_validation_failures' for k in coverage['reasons']): raise RuntimeError('Semantic generation not finalized')
    if sha(dino)!=plan['dino_sha256'] or sha(semantic)!=json.loads(sem_meta.read_text())['output_sha256']: raise ValueError('Embedding artifact hash mismatch')
    visual=torch.load(dino,map_location='cpu',weights_only=True); sem=torch.load(semantic,map_location='cpu',weights_only=True); V=visual['features']; S=sem['embeddings']; ids=sem['metadata']['row_to_source_image_id']
    if sem['metadata']['cohort_sha256']!=sha(cohort) or sem['metadata']['journal_sha256']!=coverage['journal_sha256'] or coverage['journal_sha256']!=sha(DOCS/'semantic_attempts.jsonl'): raise ValueError('Semantic provenance mismatch')
    if len(ids)!=coverage['valid'] or ids!=sorted(ids) or len(set(ids))!=len(ids) or not set(ids)<={r['source_image_id'] for r in full}: raise ValueError('Matched IDs invalid')
    if [r['source_image_id'] for r in visual['metadata']['rows']]!=[r['source_image_id'] for r in full] or V.shape!=(603,768) or S.shape!=(len(ids),768): raise ValueError('Feature alignment mismatch')
    if not torch.isfinite(V).all() or not torch.isfinite(S).all(): raise ValueError('Nonfinite features')
    index={r['source_image_id']:i for i,r in enumerate(full)}; rows=[full[index[id]] for id in ids]; indices=torch.tensor([index[id] for id in ids]); VM=V[indices]; labels=np.array([r['class_index'] for r in rows]); full_labels=np.array([r['class_index'] for r in full]); full_ids=[r['source_image_id'] for r in full]
    if len(ids)<2: raise ValueError('Cannot derange matched subset')
    target=DOCS/'predictions'; target.mkdir(parents=True,exist_ok=False); torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    permutations={}
    for seed in plan['seeds']:
        order=np.random.default_rng(seed*1000+37).permutation(len(ids)); mapping=np.empty(len(ids),dtype=np.int64); mapping[order]=np.roll(order,1)
        if np.any(mapping==np.arange(len(ids))) or len(set(mapping))!=len(ids): raise ValueError('Invalid shuffle')
        permutations[seed]=mapping
        with (target/f'F_seed_{seed}_permutation.csv').open('x',newline='') as f:
            w=csv.writer(f); w.writerow(['source_image_id','semantic_source_image_id']); w.writerows((ids[i],ids[mapping[i]]) for i in range(len(ids)))
    source={}
    for experiment in ('pv_matched_abc_v1','pv_matched_controls_v1','pv_matched_exact_controls_v1'):
        x=json.loads((ROOT/'docs/experiment_results'/experiment/'summary.json').read_text())
        for r in x['results']: source[(r['arm'],r['seed'])]=r
    results=[]
    for arm in plan['primary_models']+plan['secondary_models']:
        for seed in plan['seeds']:
            item=config['checkpoints'][f'{arm}_{seed}']; checkpoint=ROOT/item['path']
            if sha(checkpoint)!=item['sha256'] or source[(arm,seed)]['checkpoint_sha256']!=item['sha256']: raise ValueError('Checkpoint mismatch')
            model=build_model('C' if arm in ('H','G','F') else arm); model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True)['state_dict']); model.eval()
            second=VM if arm=='H' else torch.zeros_like(VM) if arm=='G' else S[torch.tensor(permutations[seed])] if arm=='F' else S
            with torch.inference_mode():
                pred=model(VM,second).argmax(1).numpy()
                fullpred=model(V,torch.zeros_like(V)).argmax(1).numpy() if arm=='A' else None
            if arm=='A' and pred.tolist()!=fullpred[indices.numpy()].tolist(): raise ValueError('Visual full/matched inconsistency')
            test=metrics(labels,pred); pv=source[(arm,seed)]['test']['macro_f1']; result=dict(arm=arm,seed=seed,checkpoint_sha256=item['sha256'],n=len(ids),pv_matched_test_macro_f1=pv,plantdoc=test,pv_to_pd_macro_f1_gap=pv-test['macro_f1'])
            if arm=='A': result['full_plantdoc']=metrics(full_labels,fullpred)
            results.append(result)
            with (target/f'{arm}_seed_{seed}.csv').open('x',newline='') as f:
                w=csv.writer(f); w.writerow(['source_image_id','class_index','prediction']); w.writerows(zip(ids,labels.tolist(),pred.tolist()))
            if arm=='A':
                with (target/f'A_seed_{seed}_full.csv').open('x',newline='') as f:
                    w=csv.writer(f); w.writerow(['source_image_id','class_index','prediction']); w.writerows(zip(full_ids,full_labels.tolist(),fullpred.tolist()))
    aggregates={}
    for arm in plan['primary_models']+plan['secondary_models']:
        rr=[r for r in results if r['arm']==arm]; aggregates[arm]={}
        values_by_metric=[('pv_macro_f1',[r['pv_matched_test_macro_f1'] for r in rr]),('plantdoc_macro_f1',[r['plantdoc']['macro_f1'] for r in rr]),('gap',[r['pv_to_pd_macro_f1_gap'] for r in rr])]
        values_by_metric += [(f'plantdoc_{k}',[r['plantdoc'][k] for r in rr]) for k in ('balanced_accuracy','accuracy')]
        for label,values in values_by_metric: aggregates[arm][label]=dict(mean=float(np.mean(values)),std=float(np.std(values,ddof=1)))
    summary=dict(matched_n=len(ids),full_n=len(full),matched_ids_sha256=hashlib.sha256(('\n'.join(ids)+'\n').encode()).hexdigest(),semantic_sha256=sha(semantic),dino_sha256=sha(dino),results=results,aggregates=aggregates,limitations=['PlantDoc historical exposure through earlier visual baselines and diagnostics.','Three seeds share the same test images; no significance inference.','Semantic exclusion may be nonrandom.','Causal semantic contribution requires comparisons with H, G and F.'],no_tuning_or_retraining=True)
    with (DOCS/'evaluation_summary.json').open('x') as f: json.dump(summary,f,indent=2,allow_nan=False); f.write('\n')
    print('Frozen evaluation complete; matched n',len(ids))


if __name__=='__main__': main()
