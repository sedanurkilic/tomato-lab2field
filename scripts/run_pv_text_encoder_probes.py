"""Train validation-only text probes, lock winner, then separately evaluate test."""
import argparse,csv,hashlib,json,platform,random
from pathlib import Path
import numpy as np
import sklearn
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,f1_score,recall_score
import torch
from torch import nn

ROOT=Path(__file__).resolve().parents[1]; DOCS=ROOT/'docs/experiment_results/pv_text_encoder_benchmark_v1';ART=ROOT/'artifacts/pv_text_encoder_benchmark_v1'
COHORT=ROOT/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl';SIG=ROOT/'artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def rank_validation(values):
    return sorted(values,key=lambda key:(-float(np.mean(values[key])),key))


def metrics(y,p):
    labels=list(range(6));return dict(macro_f1=float(f1_score(y,p,labels=labels,average='macro',zero_division=0)),balanced_accuracy=float(balanced_accuracy_score(y,p)),accuracy=float(accuracy_score(y,p)),per_class_recall=recall_score(y,p,labels=labels,average=None,zero_division=0).tolist(),per_class_f1=f1_score(y,p,labels=labels,average=None,zero_division=0).tolist(),confusion_matrix=confusion_matrix(y,p,labels=labels).tolist())


def write_json(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def inputs():
    cfg=json.loads((DOCS/'frozen_config.json').read_text()); protocol=ROOT/cfg['probe_protocol_source']
    if sha(protocol)!=cfg['probe_protocol_sha256'] or sha(COHORT)!=cfg['cohort_sha256']:raise ValueError('Frozen config or cohort mismatch')
    rows=[json.loads(x) for x in COHORT.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
    if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids):raise ValueError('ID mismatch')
    splits={k:np.array([i for i,r in enumerate(rows) if r['split']==k],dtype=np.int64) for k in ('train','validation','test')}
    if {k:len(v) for k,v in splits.items()}!=cfg['split_counts']:raise ValueError('Split mismatch')
    return cfg,json.loads(protocol.read_text()),rows,ids,splits


def load_embedding(key,cfg,ids):
    path=SIG if key=='siglip' else ART/f'{key}_embeddings.pt'
    audit=json.loads((DOCS/f'{key}_token_audit.json').read_text())
    if sha(path)!=audit['embedding_sha256']:raise ValueError('Embedding hash mismatch')
    d=torch.load(path,map_location='cpu',weights_only=True);x=d['embeddings'];meta=d['metadata'];actual=meta['row_to_source_image_id'] if key=='siglip' else meta['source_ids']
    if actual!=ids or tuple(x.shape)!=(8096,768) or not torch.isfinite(x).all():raise ValueError('Embedding alignment')
    return x,path,audit


def main():
    parser=argparse.ArgumentParser();g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--validate',action='store_true');g.add_argument('--test',action='store_true');args=parser.parse_args()
    cfg,proto,rows,ids,splits=inputs();torch.set_num_threads(1);torch.use_deterministic_algorithms(True);ART.mkdir(parents=True,exist_ok=True)
    lock=DOCS/'validation_selection.json'
    labels=torch.tensor([r['class_index'] if (args.test or r['split']!='test') else -1 for r in rows],dtype=torch.long)
    if args.validate:
        if lock.exists():raise FileExistsError('Winner already locked')
        results=[]; mappings={}
        for key,spec in cfg['model_revisions'].items():
            X,path,audit=load_embedding(key,cfg,ids);mappings[spec['id']]=key
            for seed in cfg['seeds']:
                random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
                model=nn.Linear(X.shape[1],6);opt=torch.optim.AdamW(model.parameters(),lr=proto['learning_rate'],weight_decay=proto['weight_decay']);lossfn=nn.CrossEntropyLoss();gen=torch.Generator().manual_seed(seed);best=-1.;bad=0;state=None;history=[]
                for epoch in range(1,proto['max_epochs']+1):
                    model.train(); order=torch.tensor(splits['train'])[torch.randperm(len(splits['train']),generator=gen)];total=0.
                    for batch in order.split(proto['batch_size']):
                        opt.zero_grad(set_to_none=True); logits=model(X[batch]); loss=lossfn(logits,labels[batch]);loss.backward();opt.step();total+=float(loss.detach())*len(batch)
                    model.eval(); vi=torch.tensor(splits['validation'])
                    with torch.inference_mode(): logits=model(X[vi]);pred=logits.argmax(1).numpy();val_loss=float(lossfn(logits,labels[vi]));m=metrics(labels[vi].numpy(),pred)
                    history.append(dict(epoch=epoch,train_loss=total/len(order),validation_loss=val_loss,validation_macro_f1=m['macro_f1'],validation_accuracy=m['accuracy']))
                    if m['macro_f1']>best:
                        best=m['macro_f1'];state={k:v.detach().clone() for k,v in model.state_dict().items()};best_epoch=epoch;best_pred=pred.copy();best_metrics=m;bad=0
                    else:
                        bad+=1
                        if bad>=proto['patience']:break
                checkpoint=ART/f'{key}_seed_{seed}_probe.pt'
                if checkpoint.exists():raise FileExistsError(checkpoint)
                torch.save(dict(state_dict=state,encoder=key,model=spec['id'],revision=spec['revision'],seed=seed,selected_epoch=best_epoch,validation_macro_f1=best,embedding_sha256=sha(path),config_sha256=sha(DOCS/'frozen_config.json')),checkpoint)
                record=dict(encoder=key,model=spec['id'],revision=spec['revision'],seed=seed,dimension=X.shape[1],selected_epoch=best_epoch,epochs_run=len(history),validation=best_metrics,embedding_sha256=sha(path),checkpoint_sha256=sha(checkpoint))
                write_json(DOCS/f'{key}_seed_{seed}_validation.json',record);write_json(DOCS/f'{key}_seed_{seed}_history.json',history)
                with (DOCS/f'{key}_seed_{seed}_validation_predictions.csv').open('x',newline='') as f:
                    w=csv.writer(f);w.writerow(['source_image_id','class_index','prediction']);w.writerows((ids[i],int(labels[i]),int(p)) for i,p in zip(splits['validation'],best_pred))
                results.append(record);print(key,seed,'validation',round(best,5),'epoch',best_epoch,flush=True)
        by_model={spec['id']:[r['validation']['macro_f1'] for r in results if r['encoder']==key] for key,spec in cfg['model_revisions'].items()};ranking=rank_validation(by_model);winner=mappings[ranking[0]]
        selection=dict(selection_rule=cfg['selection'],ranking=[dict(rank=i+1,encoder=mappings[m],model=m,validation_macro_f1_mean=float(np.mean(by_model[m])),validation_macro_f1_sample_sd=float(np.std(by_model[m],ddof=1))) for i,m in enumerate(ranking)],selected_encoder=winner,selected_model=ranking[0],selected_revision=cfg['model_revisions'][winner]['revision'],selected_extraction=cfg['model_revisions'][winner],all_validation_results=results,rationale='Highest mean validation macro-F1 across the fixed seeds; deterministic model-ID tie break.',cohort_sha256=sha(COHORT),config_sha256=sha(DOCS/'frozen_config.json'),test_metrics_used=False,python=platform.python_version(),torch=str(torch.__version__),sklearn=sklearn.__version__)
        write_json(lock,selection);print('Winner locked from validation:',winner,flush=True)
    else:
        if not lock.exists():raise RuntimeError('Validation selection artifact required before test')
        selection=json.loads(lock.read_text())
        if selection['config_sha256']!=sha(DOCS/'frozen_config.json') or selection['cohort_sha256']!=sha(COHORT):raise ValueError('Winner lock provenance changed')
        if (DOCS/'test_summary.json').exists():raise FileExistsError('Test evaluation already exists')
        records=[]
        for key,spec in cfg['model_revisions'].items():
            X,path,audit=load_embedding(key,cfg,ids)
            for seed in cfg['seeds']:
                expected=next(r for r in selection['all_validation_results'] if r['encoder']==key and r['seed']==seed); checkpoint=ART/f'{key}_seed_{seed}_probe.pt'
                if sha(checkpoint)!=expected['checkpoint_sha256'] or sha(path)!=expected['embedding_sha256']:raise ValueError('Locked checkpoint changed')
                model=nn.Linear(X.shape[1],6);model.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=True)['state_dict']);model.eval();ti=torch.tensor(splits['test'])
                with torch.inference_mode():pred=model(X[ti]).argmax(1).numpy()
                truth=labels[ti].numpy();m=metrics(truth,pred);record=dict(encoder=key,model=spec['id'],revision=spec['revision'],seed=seed,test=m,selected_epoch=expected['selected_epoch'],validation_macro_f1=expected['validation']['macro_f1'],checkpoint_sha256=sha(checkpoint))
                write_json(DOCS/f'{key}_seed_{seed}_test.json',record)
                with (DOCS/f'{key}_seed_{seed}_test_predictions.csv').open('x',newline='') as f:
                    w=csv.writer(f);w.writerow(['source_image_id','class_index','prediction']);w.writerows((ids[i],int(t),int(p)) for i,t,p in zip(splits['test'],truth,pred))
                records.append(record);print(key,seed,'test',round(m['macro_f1'],5),flush=True)
        summary=dict(selection_sha256=sha(lock),selected_encoder=selection['selected_encoder'],selection_unchanged=True,test_results=records,aggregation='mean and sample SD ddof=1',aggregates={key:{metric:dict(mean=float(np.mean([r['test'][metric] for r in records if r['encoder']==key])),std=float(np.std([r['test'][metric] for r in records if r['encoder']==key],ddof=1))) for metric in ('macro_f1','balanced_accuracy','accuracy')} for key in cfg['model_revisions']})
        write_json(DOCS/'test_summary.json',summary)


if __name__=='__main__':main()
