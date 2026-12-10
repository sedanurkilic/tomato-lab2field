"""Train fixed V/M/S PV token models and evaluate test only after selection lock."""
import csv, hashlib, json, random, time
from pathlib import Path
import numpy as np
import torch
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, recall_score
from pv_token_cross_attention import VisualOnly, CrossModal, split_derangement

R=Path(__file__).resolve().parents[1]; D=R/'docs/experiment_results/pv_token_cross_attention_v1'; A=R/'artifacts/pv_token_cross_attention_v1'; C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def save_json(path,obj):
    with path.open('x') as f: json.dump(obj,f,indent=2,allow_nan=False); f.write('\n')

def metrics(y,p):
    return {'macro_f1':float(f1_score(y,p,labels=list(range(6)),average='macro',zero_division=0)), 'accuracy':float(accuracy_score(y,p)), 'balanced_accuracy':float(balanced_accuracy_score(y,p)), 'per_class_f1':f1_score(y,p,labels=list(range(6)),average=None,zero_division=0).tolist(), 'per_class_recall':recall_score(y,p,labels=list(range(6)),average=None,zero_division=0).tolist(), 'confusion_matrix':confusion_matrix(y,p,labels=list(range(6))).tolist()}

def batch_data(indices,visual,text,masks,mapping,device):
    vi=torch.from_numpy(np.array(visual[indices],copy=True)).to(device)
    ti=np.asarray([mapping[i] for i in indices],dtype=np.int64)
    mask=np.array(masks[ti],copy=True); width=int(mask.sum(axis=1).max()); mask=mask[:,:width]
    if np.any(mask.sum(axis=1)==0) or np.any(mask[:,1:] > mask[:,:-1]): raise ValueError('Invalid text attention mask')
    return vi,torch.from_numpy(np.array(text[ti,:width],copy=True)).to(device),torch.from_numpy(mask).to(device)

def evaluate(model,kind,indices,labels,visual,text,masks,mapping,batch_size,device,attention=False):
    model.eval(); all_y=[]; all_p=[]; pad_max=0.; entropy=[]
    with torch.inference_mode():
        for start in range(0,len(indices),batch_size):
            batch=indices[start:start+batch_size]
            v,t,mask=batch_data(batch,visual,text,masks,mapping,device)
            if kind=='V': logits=model(v)
            elif attention:
                logits,w=model(v,t,mask,return_attention=True); w=w.cpu(); m=mask.cpu(); pad_max=max(pad_max,float(w.masked_fill(m[:,None,:],0).abs().max())); entropy.extend((-(w.clamp_min(1e-12)*w.clamp_min(1e-12).log()).sum(-1).mean(-1)).tolist())
            else: logits=model(v,t,mask)
            all_y.extend(labels[batch].tolist()); all_p.extend(logits.argmax(1).cpu().tolist())
    diag={'maximum_padding_attention':pad_max,'mean_attention_entropy_nats':float(np.mean(entropy))} if attention and kind!='V' else None
    return metrics(all_y,all_p),all_p,diag

def predictions(path,indices,rows,mapping,preds,text_used=True):
    with path.open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id','split','class_index','predicted_class_index'])
        for i,p in zip(indices,preds): w.writerow([rows[i]['source_image_id'],rows[mapping[i]]['source_image_id'] if text_used else '',rows[i]['split'],rows[i]['class_index'],p])

def main():
    config_path=D/'frozen_config.json'; cfg=json.loads(config_path.read_text()); config_hash=sha(config_path)
    if not torch.backends.mps.is_available(): raise RuntimeError('Configured MPS unavailable')
    meta=json.loads((D/'extraction_metadata.json').read_text()); rows=[json.loads(x) for x in C.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]; splits=[r['split'] for r in rows]
    if sha(C)!=cfg['cohort_sha256'] or ids!=meta['source_ids'] or meta['text_sha256']!=[hashlib.sha256(r['overall_summary'].encode()).hexdigest() for r in rows]: raise ValueError('Source alignment failed')
    for name,h in meta['file_sha256'].items():
        if sha(A/name)!=h: raise ValueError('Token artifact mismatch: '+name)
    visual=np.load(A/'dino_tokens.npy',mmap_mode='r'); text=np.load(A/'gte_tokens.npy',mmap_mode='r'); masks=np.load(A/'gte_masks.npy',mmap_mode='r')
    if visual.shape!=(8096,257,768) or text.shape!=(8096,82,768) or masks.shape!=(8096,82) or masks.dtype!=np.bool_: raise ValueError('Token shape mismatch')
    if masks.sum(axis=1).tolist()!=meta['token_lengths'] or not meta['no_truncation']: raise ValueError('Mask/length mismatch')
    labels=np.array([r['class_index'] for r in rows],dtype=np.int64); split_idx={s:np.array([i for i,v in enumerate(splits) if v==s],dtype=np.int64) for s in ('train','validation','test')}
    if {s:len(v) for s,v in split_idx.items()}!={'train':5670,'validation':1219,'test':1207}: raise ValueError('Split counts')
    mapping=split_derangement(splits,cfg['shuffle_mapping_seed']); identity=list(range(len(rows)))
    if len(set(mapping))!=len(rows) or any(i==j or splits[i]!=splits[j] for i,j in enumerate(mapping)): raise ValueError('Invalid permutation')
    perm=D/'shuffled_mapping.csv'
    with perm.open('x',newline='') as f:
        w=csv.writer(f);w.writerow(['source_image_id','text_source_image_id','split']);w.writerows((ids[i],ids[j],splits[i]) for i,j in enumerate(mapping))
    import platform, sklearn
    save_json(D/'training_runtime.json',{'python':platform.python_version(),'torch':str(torch.__version__),'numpy':np.__version__,'scikit_learn':sklearn.__version__,'device':cfg['device'],'threads':4,'config_sha256':config_hash,'training_code_sha256':sha(Path(__file__)),'model_code_sha256':sha(R/'scripts/pv_token_cross_attention.py'),'token_file_sha256':meta['file_sha256'],'permutation_sha256':sha(perm)})
    torch.set_num_threads(4); torch.use_deterministic_algorithms(True); device=torch.device(cfg['device']); output=A/'checkpoints'; output.mkdir(exist_ok=False); result=[]
    for kind in ('V','M','S'):
        for seed in cfg['seeds']:
            if sha(config_path)!=config_hash: raise ValueError('Config changed')
            random.seed(seed);np.random.seed(seed);torch.manual_seed(seed); rng=np.random.default_rng(seed)
            model=(VisualOnly() if kind=='V' else CrossModal()).to(device); n=sum(p.numel() for p in model.parameters() if p.requires_grad)
            if n!=cfg['trainable_parameters'][kind]: raise ValueError('Parameter mismatch')
            opt=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay']); best=-1.;best_epoch=None; stale=0; history=[]; path=output/f'{kind}_seed_{seed}.pt'; source_map=mapping if kind=='S' else identity
            for epoch in range(1,cfg['max_epochs']+1):
                started=time.monotonic(); model.train(); order=rng.permutation(split_idx['train']); losses=[]
                for begin in range(0,len(order),cfg['batch_size']):
                    batch=order[begin:begin+cfg['batch_size']]; v,t,mask=batch_data(batch,visual,text,masks,source_map,device); y=torch.from_numpy(labels[batch]).to(device);opt.zero_grad(set_to_none=True)
                    logits=model(v) if kind=='V' else model(v,t,mask);loss=torch.nn.functional.cross_entropy(logits,y);loss.backward();opt.step();losses.append((float(loss.detach().cpu()),len(batch)))
                val,_,_=evaluate(model,kind,split_idx['validation'],labels,visual,text,masks,source_map,cfg['batch_size'],device); score=val['macro_f1']; history.append({'epoch':epoch,'train_loss':sum(l*n for l,n in losses)/sum(n for _,n in losses),'validation':val,'seconds':time.monotonic()-started})
                if score>best:
                    best=score;best_epoch=epoch;stale=0;torch.save({'state_dict':model.state_dict(),'seed':seed,'kind':kind,'epoch':epoch,'validation_macro_f1':score,'config_sha256':config_hash},path)
                else: stale+=1
                print(kind,seed,'epoch',epoch,'val_f1',round(score,6),'best',round(best,6),'seconds',round(history[-1]['seconds'],1),flush=True)
                if stale>=cfg['patience']:break
            checkpoint=torch.load(path,map_location='cpu',weights_only=True); model.load_state_dict(checkpoint['state_dict']);model.to(device)
            val,pred,diag=evaluate(model,kind,split_idx['validation'],labels,visual,text,masks,source_map,cfg['batch_size'],device,attention=True)
            if abs(val['macro_f1']-best)>1e-12 or (diag and diag['maximum_padding_attention']>1e-7): raise ValueError('Selection or attention mask verification failed')
            predictions(D/f'{kind}_seed_{seed}_validation_predictions.csv',split_idx['validation'],rows,source_map,pred,kind!='V')
            sensitivity=None
            if kind=='M':
                swapped,swapped_pred,_=evaluate(model,kind,split_idx['validation'],labels,visual,text,masks,mapping,cfg['batch_size'],device)
                sensitivity={'same_checkpoint_deranged_text_macro_f1':swapped['macro_f1'],'prediction_change_fraction':float(np.mean(np.asarray(pred)!=np.asarray(swapped_pred))),'scope':'diagnostic only; not used for selection'}
            entry={'kind':kind,'seed':seed,'selected_epoch':best_epoch,'validation':val,'attention_diagnostics':diag,'deranged_text_sensitivity':sensitivity,'trainable_parameters':n,'checkpoint':str(path.relative_to(R)),'checkpoint_sha256':sha(path),'history':history};save_json(D/f'{kind}_seed_{seed}_validation.json',entry);result.append(entry)
    lock={'config_sha256':config_hash,'training_code_sha256':sha(Path(__file__)),'model_code_sha256':sha(R/'scripts/pv_token_cross_attention.py'),'permutation_sha256':sha(perm),'selection_rule':cfg['checkpoint_selection'],'models':[{'kind':x['kind'],'seed':x['seed'],'epoch':x['selected_epoch'],'checkpoint':x['checkpoint'],'sha256':x['checkpoint_sha256']} for x in result]};save_json(D/'validation_selection_lock.json',lock)
    print('ALL VALIDATION SELECTIONS LOCKED; starting descriptive test',flush=True)
    for entry in result:
        kind=entry['kind'];seed=entry['seed'];path=R/entry['checkpoint']
        if sha(path)!=entry['checkpoint_sha256'] or sha(config_path)!=config_hash:raise ValueError('Lock changed')
        ck=torch.load(path,map_location='cpu',weights_only=True);model=(VisualOnly() if kind=='V' else CrossModal()).to(device);model.load_state_dict(ck['state_dict']);source_map=mapping if kind=='S' else identity
        test,pred,diag=evaluate(model,kind,split_idx['test'],labels,visual,text,masks,source_map,cfg['batch_size'],device,attention=True)
        predictions(D/f'{kind}_seed_{seed}_test_predictions.csv',split_idx['test'],rows,source_map,pred,kind!='V');save_json(D/f'{kind}_seed_{seed}_test.json',{'kind':kind,'seed':seed,'checkpoint_sha256':entry['checkpoint_sha256'],'test':test,'attention_diagnostics':diag})
        print(kind,seed,'test macro f1',test['macro_f1'],flush=True)
    print('completed all V/M/S runs',flush=True)
if __name__=='__main__':main()
