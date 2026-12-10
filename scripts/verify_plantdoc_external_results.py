"""Replay saved frozen external predictions and check cohort/metric/gap provenance."""
import csv,hashlib,json
import numpy as np
import torch
from run_pv_matched_abc import ROOT,build_model,metrics,sha

OUT=ROOT/'docs/experiment_results/plantdoc_external_frozen_v1'; ART=ROOT/'artifacts/plantdoc_external_frozen_v1'


def main():
    result=json.loads((OUT/'evaluation_summary.json').read_text()); config=json.loads((OUT/'frozen_config.json').read_text()); cov=json.loads((OUT/'semantic_coverage_status.json').read_text()); verified=json.loads((OUT/'semantic_verification.json').read_text())
    full=[json.loads(x) for x in (OUT/'cohort.jsonl').read_text().splitlines()]; v=torch.load(ART/'dino_cls.pt',map_location='cpu',weights_only=True); s=torch.load(ART/'siglip_semantics.pt',map_location='cpu',weights_only=True)
    assert sha(ART/'dino_cls.pt')==result['dino_sha256'] and sha(ART/'siglip_semantics.pt')==result['semantic_sha256']==verified['embedding_sha256']
    ids=s['metadata']['row_to_source_image_id']; assert len(ids)==cov['valid']==result['matched_n']==599 and len(set(ids))==len(ids)
    index={r['source_image_id']:i for i,r in enumerate(full)}; assert len(index)==603 and [r['source_image_id'] for r in v['metadata']['rows']]==list(index)
    rows=[full[index[i]] for i in ids]; indices=torch.tensor([index[i] for i in ids]); V=v['features'][indices]; S=s['embeddings']; truth=np.array([r['class_index'] for r in rows]); torch.set_num_threads(1)
    assert hashlib.sha256(('\n'.join(ids)+'\n').encode()).hexdigest()==result['matched_ids_sha256']
    source={}
    for exp in ('pv_matched_abc_v1','pv_matched_controls_v1','pv_matched_exact_controls_v1'):
        for r in json.loads((ROOT/'docs/experiment_results'/exp/'summary.json').read_text())['results']: source[r['arm'],r['seed']]=r
    predictions={}; pairs={}
    for r in result['results']:
        a,seed=r['arm'],r['seed']; info=config['checkpoints'][f'{a}_{seed}']; path=ROOT/info['path']; assert sha(path)==r['checkpoint_sha256']==info['sha256']
        data=list(csv.DictReader((OUT/'predictions'/f'{a}_seed_{seed}.csv').open())); assert [z['source_image_id'] for z in data]==ids and [int(z['class_index']) for z in data]==truth.tolist(); saved=[int(z['prediction']) for z in data]
        assert metrics(truth,saved)==r['plantdoc'] and r['pv_matched_test_macro_f1']==source[a,seed]['test']['macro_f1'] and r['pv_to_pd_macro_f1_gap']==r['pv_matched_test_macro_f1']-r['plantdoc']['macro_f1']
        model=build_model('C' if a in 'HGF' else a); model.load_state_dict(torch.load(path,map_location='cpu',weights_only=True)['state_dict']);model.eval()
        second=V if a=='H' else torch.zeros_like(V) if a=='G' else S
        if a=='F':
            saved_map=list(csv.DictReader((OUT/'predictions'/f'F_seed_{seed}_permutation.csv').open())); order=np.random.default_rng(seed*1000+37).permutation(len(ids)); m=np.empty(len(ids),dtype=np.int64);m[order]=np.roll(order,1)
            assert [z['source_image_id'] for z in saved_map]==ids and [z['semantic_source_image_id'] for z in saved_map]==[ids[i] for i in m] and len(set(m))==len(ids) and np.all(m!=np.arange(len(ids)))
            second=S[torch.tensor(m)]
        with torch.inference_mode(): out=model(V,second).argmax(1).numpy()
        assert out.tolist()==saved; predictions[a,seed]=out
        if a=='A':
            f=list(csv.DictReader((OUT/'predictions'/f'A_seed_{seed}_full.csv').open())); assert [z['source_image_id'] for z in f]==[z['source_image_id'] for z in full]
            fy=[int(z['class_index']) for z in f];fp=[int(z['prediction']) for z in f]; assert fy==[z['class_index'] for z in full] and metrics(fy,fp)==r['full_plantdoc']
    for seed in [42,0,1]:
        pairs[str(seed)]={a:float(next(r['plantdoc']['macro_f1'] for r in result['results'] if r['arm']=='C' and r['seed']==seed)-next(r['plantdoc']['macro_f1'] for r in result['results'] if r['arm']==a and r['seed']==seed)) for a in 'AHGF'}
    delta=[]
    for i,name in enumerate(config['class_order']):
        per={a:[next(r['plantdoc']['per_class_recall'][i] for r in result['results'] if r['arm']=='C' and r['seed']==seed)-next(r['plantdoc']['per_class_recall'][i] for r in result['results'] if r['arm']==a and r['seed']==seed) for seed in [42,0,1]] for a in 'AHGF'}
        delta.append(dict(class_name=name,recall_C_minus_controls=per,mean_C_minus_A=float(np.mean(per['A']))))
    out=dict(replayed_predictions=len(predictions),all_checkpoint_predictions_exact=True,matched_n=len(ids),full_n=len(full),shuffle_valid=True,paired_C_minus_controls=pairs,per_class_recall_deltas=delta)
    (OUT/'evaluation_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))


if __name__=='__main__':main()
