"""Audit saved shared-latent predictions and summarize all fixed PV runs."""
import csv,hashlib,json,statistics
from pathlib import Path
from run_pv_shared_latent_teacher import get_metrics,sha
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_shared_latent_teacher_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'
def main():
 cfg=json.loads((D/'frozen_config.json').read_text());lock=json.loads((D/'validation_selection_lock.json').read_text());inp=json.loads((D/'input_verification.json').read_text());rows=[json.loads(x) for x in C.read_text().splitlines()];byid={r['source_image_id']:r for r in rows};assert sha(C)==cfg['cohort_sha256'] and sha(D/'frozen_config.json')==lock['config_sha256'] and sha(D/'shuffled_mapping.csv')==lock['permutation_sha256']==inp['permutation_sha256']
 with (D/'shuffled_mapping.csv').open(newline='') as f:perm={r['source_image_id']:r for r in csv.DictReader(f)}
 assert len(perm)==len(rows) and len({r['text_source_image_id'] for r in perm.values()})==len(rows)
 for id,r in perm.items():assert id!=r['text_source_image_id'] and byid[id]['split']==r['split']==byid[r['text_source_image_id']]['split']
 selected={(x['kind'],x['seed']):x for x in lock['models']};assert len(selected)==12;results={}
 for kind in cfg['arms']:
  for seed in cfg['seeds']:
   item=selected[kind,seed];assert sha(R/item['checkpoint'])==item['sha256'];v=json.loads((D/f'{kind}_seed_{seed}_validation.json').read_text());t=json.loads((D/f'{kind}_seed_{seed}_test.json').read_text());assert v['checkpoint_sha256']==t['checkpoint_sha256']==item['sha256'];head='visual' if kind=='A2' else ('semantic' if kind=='B2' else 'joint');best=max(x['validation'][head]['macro_f1'] for x in v['history']);assert next(x['epoch'] for x in v['history'] if x['validation'][head]['macro_f1']==best)==item['epoch'] and best==v['validation'][head]['macro_f1']
   for split,ref in [('validation',v['validation']),('test',t['test'])]:
    with (D/f'{kind}_seed_{seed}_{split}_predictions.csv').open(newline='') as f:pred=list(csv.DictReader(f))
    expect=[r for r in rows if r['split']==split];assert len(pred)==len(expect)
    for p,r in zip(pred,expect):
     id=r['source_image_id'];assert p['source_image_id']==id and p['split']==split and int(p['class_index'])==r['class_index'] and p['text_source_image_id']==(perm[id]['text_source_image_id'] if kind=='TS' else ('' if kind=='A2' else id))
    for h in ref:assert get_metrics([int(p['class_index']) for p in pred],[int(p['predicted_'+h]) for p in pred])==ref[h]
   results[f'{kind}_seed_{seed}']={'selected_epoch':item['epoch'],'checkpoint':item['checkpoint'],'checkpoint_sha256':item['sha256'],'validation':v['validation'],'validation_alignment':v['alignment_diagnostics'],'test':t['test'],'test_alignment':t['alignment_diagnostics']}
 summary={'status':'pass','class_names':[next(r['class'] for r in rows if r['class_index']==i) for i in range(6)],'config_sha256':lock['config_sha256'],'selection_lock_sha256':sha(D/'validation_selection_lock.json'),'permutation_sha256':lock['permutation_sha256'],'results':results,'aggregates':{},'paired_deltas':{},'per_class_validation':{}}
 for split in ('validation','test'):
  summary['aggregates'][split]={}
  for kind in cfg['arms']:
   head='visual' if kind=='A2' else ('semantic' if kind=='B2' else 'joint');vals=[results[f'{kind}_seed_{z}'][split][head]['macro_f1'] for z in cfg['seeds']];summary['aggregates'][split][kind]={'mean':statistics.mean(vals),'sample_sd':statistics.stdev(vals)}
  summary['paired_deltas'][split]={}
  for arm,head in [('A2','visual'),('TS','joint')]:
   vals=[results[f'T_seed_{z}'][split]['joint']['macro_f1']-results[f'{arm}_seed_{z}'][split][head]['macro_f1'] for z in cfg['seeds']];summary['paired_deltas'][split]['T_minus_'+arm]={'by_seed':dict(zip(map(str,cfg['seeds']),vals)),'mean':statistics.mean(vals),'sample_sd':statistics.stdev(vals)}
 for arm,head in [('A2','visual'),('TS','joint')]:summary['per_class_validation']['T_minus_'+arm]=[statistics.mean(results[f'T_seed_{z}']['validation']['joint']['per_class_f1'][i]-results[f'{arm}_seed_{z}']['validation'][head]['per_class_f1'][i] for z in cfg['seeds']) for i in range(6)]
 with (D/'machine_summary.json').open('x') as f:json.dump(summary,f,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps({'integrity':'pass','aggregates':summary['aggregates'],'paired_deltas':summary['paired_deltas'],'per_class_validation':summary['per_class_validation']},indent=2))
if __name__=='__main__':main()
