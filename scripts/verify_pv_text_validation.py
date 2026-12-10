"""Replay validation selection without reading any test labels or predictions."""
import csv,json,os
import numpy as np
import torch
from run_pv_text_encoder_probes import DOCS,ART,COHORT,sha,inputs,load_embedding,metrics,rank_validation


def main():
    cfg,proto,rows,ids,splits=inputs(); lock=DOCS/'validation_selection.json';selection=json.loads(lock.read_text()); assert not selection['test_metrics_used'];torch.set_num_threads(1)
    labels=torch.tensor([r['class_index'] if r['split']!='test' else -1 for r in rows]);val=splits['validation']; results=selection['all_validation_results']; model_scores={}
    for name,spec in cfg['model_revisions'].items():
        X,path,audit=load_embedding(name,cfg,ids); vals=[]
        for seed in cfg['seeds']:
            r=next(z for z in results if z['encoder']==name and z['seed']==seed);checkpoint=ART/f'{name}_seed_{seed}_probe.pt'; assert sha(checkpoint)==r['checkpoint_sha256'] and sha(path)==r['embedding_sha256']
            model=torch.nn.Linear(768,6); model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True)['state_dict']);model.eval();idx=torch.tensor(val)
            with torch.inference_mode(): prediction=model(X[idx]).argmax(1).numpy()
            saved=list(csv.DictReader((DOCS/f'{name}_seed_{seed}_validation_predictions.csv').open())); assert [q['source_image_id'] for q in saved]==[ids[i] for i in val]
            assert [int(q['prediction']) for q in saved]==prediction.tolist() and [int(q['class_index']) for q in saved]==labels[idx].tolist()
            measured=metrics(labels[idx].numpy(),prediction); assert measured==r['validation']
            h=json.loads((DOCS/f'{name}_seed_{seed}_history.json').read_text()); assert r['selected_epoch']==next(e['epoch'] for e in h if e['validation_macro_f1']==max(z['validation_macro_f1'] for z in h))
            vals.append(measured['macro_f1'])
        model_scores[spec['id']]=vals
    ranking=rank_validation(model_scores);assert [r['model'] for r in selection['ranking']]==ranking and selection['selected_model']==ranking[0]
    with lock.open('rb') as f:os.fsync(f.fileno())
    fd=os.open(DOCS,os.O_RDONLY);os.fsync(fd);os.close(fd)
    report=dict(validation_selection_sha256=sha(lock),replayed_models=15,ranking_exact=True,checkpoint_predictions_exact=True,test_labels_or_metrics_used=False)
    with (DOCS/'validation_verification.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps(report,indent=2));print(json.dumps(selection['ranking'],indent=2))


if __name__=='__main__':main()
