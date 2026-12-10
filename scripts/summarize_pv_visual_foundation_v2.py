"""Audit locked predictions and summarize the corrected PV visual benchmark."""
import csv,json,statistics
from pathlib import Path
from run_pv_visual_foundation_v2 import sha,metrics
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_visual_foundation_benchmark_v2';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'
def main():
 cfg=json.loads((D/'frozen_config.json').read_text());lock=json.loads((D/'validation_selection_lock.json').read_text());rows=[json.loads(x) for x in C.read_text().splitlines()];assert sha(C)==cfg['cohort_sha256'] and sha(D/'frozen_config.json')==lock['config_sha256']
 for name,h in lock['feature_sha256'].items():assert sha(R/'artifacts/pv_visual_foundation_benchmark_v2/features'/f'{name}.pt')==h
 for x in lock['selected_checkpoints']:assert sha(R/x['path'])==x['sha256']
 groups={}
 for x in lock['selected_checkpoints']:
  name=x['candidate'];seed=x['seed'];val=json.loads((D/f'{name}_seed_{seed}_validation.json').read_text());test=json.loads((D/f'{name}_seed_{seed}_test.json').read_text());assert val['checkpoint_sha256']==test['checkpoint_sha256']==x['sha256'];assert val['selected_epoch']==x['epoch']
  for split,ref in [('validation',val['validation']),('test',test['test'])]:
   file=D/f'{name}_seed_{seed}_{split}_predictions.csv'; assert split!='test' or (D/'validation_selection_lock.json').stat().st_mtime_ns<=file.stat().st_mtime_ns
   with file.open(newline='') as f:pred=list(csv.DictReader(f))
   expected=[r for r in rows if r['split']==split];assert len(pred)==len(expected)
   for p,r in zip(pred,expected):assert p['source_image_id']==r['source_image_id'] and int(p['class_index'])==r['class_index']
   assert metrics([int(p['class_index']) for p in pred],[int(p['prediction']) for p in pred])==ref
  groups.setdefault(name,{})[seed]={'selected_epoch':x['epoch'],'epochs_run':val['epochs_run'],'convergence':val['convergence'],'parameters':val['trainable_parameters'],'dimension':val['input_dimension'],'checkpoint_sha256':x['sha256'],'validation':val['validation'],'test':test['test']}
 summary={'status':'pass','selected_candidate':lock['selected_candidate'],'config_sha256':lock['config_sha256'],'selection_lock_sha256':sha(D/'validation_selection_lock.json'),'feature_sha256':lock['feature_sha256'],'capacity_controls':lock['capacity_controls'],'similarity':json.loads((D/'validation_feature_similarity.json').read_text()),'class_names':[next(r['class'] for r in rows if r['class_index']==i) for i in range(6)],'results':groups,'aggregates':{},'paired_validation_vs_baseline':{},'per_class_validation_vs_baseline':{},'validation_confusions':{}}
 for name,g in groups.items():
  assert set(g)=={42,0,1}; summary['aggregates'][name]={}
  for split in ('validation','test'):
   summary['aggregates'][name][split]={}
   for metric in ('macro_f1','balanced_accuracy','accuracy'):
    x=[g[z][split][metric] for z in (42,0,1)];summary['aggregates'][name][split][metric]={'mean':statistics.mean(x),'sample_sd':statistics.stdev(x)}
  d=[g[z]['validation']['macro_f1']-groups['dinov2_b'][z]['validation']['macro_f1'] for z in (42,0,1)];summary['paired_validation_vs_baseline'][name]={'by_seed':dict(zip(('42','0','1'),d)),'mean':statistics.mean(d),'sample_sd':statistics.stdev(d)}
  summary['per_class_validation_vs_baseline'][name]=[statistics.mean(g[z]['validation']['per_class_f1'][i]-groups['dinov2_b'][z]['validation']['per_class_f1'][i] for z in (42,0,1)) for i in range(6)]
  summary['validation_confusions'][name]={'early_as_septoria_mean':statistics.mean(g[z]['validation']['confusion_matrix'][1][4] for z in (42,0,1)),'septoria_as_early_mean':statistics.mean(g[z]['validation']['confusion_matrix'][4][1] for z in (42,0,1)),'bacterial_as_septoria_mean':statistics.mean(g[z]['validation']['confusion_matrix'][0][4] for z in (42,0,1)),'septoria_as_bacterial_mean':statistics.mean(g[z]['validation']['confusion_matrix'][4][0] for z in (42,0,1))}
 with (D/'machine_summary.json').open('x') as f:json.dump(summary,f,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps({'selected':summary['selected_candidate'],'aggregates':summary['aggregates'],'paired':summary['paired_validation_vs_baseline'],'capacity_controls':summary['capacity_controls'],'cka':summary['similarity']},indent=2))
if __name__=='__main__':main()
