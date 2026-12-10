"""Independently check selected prediction files and summarize fixed PV experiment."""
import csv,hashlib,json,statistics
from pathlib import Path
from train_pv_token_cross_attention import metrics
from evaluate_pv_token_locked import checked_sha
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_token_cross_attention_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 cfg=json.loads((D/'frozen_config.json').read_text());lock=json.loads((D/'validation_selection_lock.json').read_text()); addendum=json.loads((D/'validation_lock_integrity_addendum.json').read_text()); assert checked_sha(D/'frozen_config.json')==lock['config_sha256'] and checked_sha(D/'validation_selection_lock.json')==addendum['original_selection_lock_sha256'] and checked_sha(D/'shuffled_mapping.csv')==addendum['verified_permutation_sha256']==addendum['pretraining_permutation_sha256']
 rows=[json.loads(x) for x in C.read_text().splitlines()]; byid={r['source_image_id']:r for r in rows};perm={}
 with (D/'shuffled_mapping.csv').open(newline='') as f:
  for r in csv.DictReader(f):
   a=r['source_image_id'];b=r['text_source_image_id'];assert a not in perm and a!=b and byid[a]['split']==r['split']==byid[b]['split'];perm[a]=b
 assert len(perm)==len(rows)==len(set(perm.values()))
 results={};selected={(x['kind'],x['seed']):x for x in lock['models']};assert len(selected)==9
 for kind in ('V','M','S'):
  for seed in cfg['seeds']:
   item=selected[kind,seed];assert checked_sha(R/item['checkpoint'])==item['sha256']
   val=json.loads((D/f'{kind}_seed_{seed}_validation.json').read_text());test=json.loads((D/f'{kind}_seed_{seed}_test.json').read_text());assert val['checkpoint_sha256']==test['checkpoint_sha256']==item['sha256'];results[kind,seed]={'selected_epoch':item['epoch'],'checkpoint':item['checkpoint'],'checkpoint_sha256':item['sha256'],'validation_attention_diagnostics':val['attention_diagnostics'],'validation_deranged_text_sensitivity':val['deranged_text_sensitivity'],'test_attention_diagnostics':test['attention_diagnostics']}
   for split,entry in [('validation',val['validation']),('test',test['test'])]:
    with (D/f'{kind}_seed_{seed}_{split}_predictions.csv').open(newline='') as f: predictions=list(csv.DictReader(f))
    expected=[r for r in rows if r['split']==split];assert len(expected)==len(predictions)
    for p,r in zip(predictions,expected):
     id=r['source_image_id'];assert p['source_image_id']==id and p['split']==split and int(p['class_index'])==r['class_index'] and p['text_source_image_id']==(perm[id] if kind=='S' else (id if kind=='M' else ''))
    actual=metrics([int(p['class_index']) for p in predictions],[int(p['predicted_class_index']) for p in predictions]);assert actual==entry
    results[kind,seed][split]=actual
   if kind!='V':assert val['attention_diagnostics']['maximum_padding_attention']<=1e-7 and test['attention_diagnostics']['maximum_padding_attention']<=1e-7
 summary={'experiment_id':cfg['experiment_id'],'config_sha256':lock['config_sha256'],'permutation_sha256':addendum['verified_permutation_sha256'],'selection_lock_original_permutation_sha256':lock['permutation_sha256'],'selection_lock_integrity_addendum':'validation_lock_integrity_addendum.json','integrity':'pass','class_names':[next(r['class'] for r in rows if r['class_index']==i) for i in range(6)],'seeds':cfg['seeds'],'results':{f'{k}_seed_{s}':v for (k,s),v in results.items()},'aggregate':{},'paired_deltas':{},'per_class_validation':{}}
 for split in ('validation','test'):
  summary['aggregate'][split]={}
  for kind in ('V','M','S'):
   xs=[results[kind,s][split]['macro_f1'] for s in cfg['seeds']]; summary['aggregate'][split][kind]={'mean':statistics.mean(xs),'sample_sd':statistics.stdev(xs)}
  summary['paired_deltas'][split]={}
  for other in ('V','S'):
   ds=[results['M',s][split]['macro_f1']-results[other,s][split]['macro_f1'] for s in cfg['seeds']];summary['paired_deltas'][split]['M_minus_'+other]={'by_seed':dict(zip(map(str,cfg['seeds']),ds)),'mean':statistics.mean(ds),'sample_sd':statistics.stdev(ds)}
 for other in ('V','S'):
  summary['per_class_validation']['M_minus_'+other]=[statistics.mean(results['M',s]['validation']['per_class_f1'][i]-results[other,s]['validation']['per_class_f1'][i] for s in cfg['seeds']) for i in range(6)]
 with (D/'machine_summary.json').open('x') as f:json.dump(summary,f,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps({'integrity':'pass','validation':summary['aggregate']['validation'],'test':summary['aggregate']['test'],'paired_validation':summary['paired_deltas']['validation'],'per_class_validation':summary['per_class_validation']},indent=2))
if __name__=='__main__':main()
