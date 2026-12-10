#!/usr/bin/env python3
"""Summarize locked PV text-probe artifacts and independently verify saved predictions."""
import csv, hashlib, json, statistics
from pathlib import Path
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, recall_score, confusion_matrix

root = Path('docs/experiment_results/pv_text_encoder_benchmark_v1')
load = lambda p: json.loads(p.read_text())
lock = load(root/'validation_selection.json')
test = load(root/'test_summary.json')
assert test['selection_sha256'] == hashlib.sha256((root/'validation_selection.json').read_bytes()).hexdigest()
assert test['selected_encoder'] == lock['selected_encoder'] == 'gte'
classes = load(Path('docs/experiment_results/pv_matched_abc_v1/config.json'))['classes']
names = ['siglip','e5','bge','gte','sentence_t5']
seeds = [42,0,1]
cohort = [json.loads(line) for line in Path('docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl').read_text().splitlines()]
results = {}
for split in ['validation','test']:
    rows = lock['all_validation_results'] if split == 'validation' else test['test_results']
    assert len(rows) == 15
    results[split] = {}
    for name in names:
        entries = [next(r for r in rows if r['encoder']==name and r['seed']==s) for s in seeds]
        results[split][name] = entries
        for e in entries:
            with (root/f"{name}_seed_{e['seed']}_{split}_predictions.csv").open() as f:
                preds = list(csv.DictReader(f))
            assert len(preds) == (1219 if split == 'validation' else 1207)
            assert len({x['source_image_id'] for x in preds}) == len(preds)
            expected = [(x['source_image_id'], int(x['class_index'])) for x in cohort if x['split'] == split]
            assert [(x['source_image_id'], int(x['class_index'])) for x in preds] == expected
            y=[int(x['class_index']) for x in preds]; p=[int(x['prediction']) for x in preds]
            metrics=e[split]
            for key, actual in [('macro_f1',f1_score(y,p,average='macro')),('balanced_accuracy',balanced_accuracy_score(y,p)),('accuracy',accuracy_score(y,p))]:
                assert abs(metrics[key]-actual)<1e-12, (name,split,key)
            assert confusion_matrix(y,p,labels=list(range(6))).tolist()==metrics['confusion_matrix']
            for key, actual in [('per_class_f1',f1_score(y,p,average=None,labels=list(range(6)))),('per_class_recall',recall_score(y,p,average=None,labels=list(range(6))))]:
                assert all(abs(a-b)<1e-12 for a,b in zip(metrics[key],actual))
    with (root/f'{split}_table.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['encoder','dimension','seed_42_macro_f1','seed_0_macro_f1','seed_1_macro_f1','macro_f1_mean','macro_f1_sample_sd','balanced_accuracy_mean','balanced_accuracy_sample_sd','accuracy_mean','accuracy_sample_sd'])
        for name in names:
            es=results[split][name]; vals=[[e[split][metric] for e in es] for metric in ['macro_f1','balanced_accuracy','accuracy']]
            w.writerow([name,768,*vals[0],statistics.mean(vals[0]),statistics.stdev(vals[0]),statistics.mean(vals[1]),statistics.stdev(vals[1]),statistics.mean(vals[2]),statistics.stdev(vals[2])])
with (root/'per_class_comparison.csv').open('w',newline='') as f:
    w=csv.writer(f); w.writerow(['split','class','metric','gte_mean','siglip_mean','paired_mean_delta'])
    for split in results:
        for i,cls in enumerate(classes):
            for metric in ['per_class_recall','per_class_f1']:
                g=[e[split][metric][i] for e in results[split]['gte']]; s=[e[split][metric][i] for e in results[split]['siglip']]
                w.writerow([split,cls,metric,statistics.mean(g),statistics.mean(s),statistics.mean(a-b for a,b in zip(g,s))])
(root/'prediction_verification.json').write_text(json.dumps({'validated_prediction_files':30,'validation_rows_each':1219,'test_rows_each':1207,'metrics_and_confusion_matrices_recomputed':True,'selection_sha256':test['selection_sha256']},indent=2)+'\n')
