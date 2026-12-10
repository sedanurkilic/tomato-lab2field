"""Audit the immutable validation lock and run only its predeclared test evaluation."""
import argparse,csv,hashlib,io,json
from pathlib import Path
import numpy as np,torch
from pv_token_cross_attention import VisualOnly,CrossModal,split_derangement
from train_pv_token_cross_attention import evaluate,metrics,predictions,save_json
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_token_cross_attention_v1';A=R/'artifacts/pv_token_cross_attention_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'

def checked_stream_sha256(stream,expected_size):
    h=hashlib.sha256();n=0
    while True:
        block=stream.read(1048576)
        if not block: break
        h.update(block);n+=len(block)
    if n!=expected_size: raise ValueError(f'Incomplete read: {n} of {expected_size} bytes')
    return h.hexdigest()

def checked_sha(path):
    size=path.stat().st_size
    with path.open('rb') as f: return checked_stream_sha256(f,size)

def audit():
    cfg=json.loads((D/'frozen_config.json').read_text());lock_path=D/'validation_selection_lock.json';lock=json.loads(lock_path.read_text());runtime=json.loads((D/'training_runtime.json').read_text()); rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows];splits=[r['split'] for r in rows]
    if checked_sha(D/'frozen_config.json')!=lock['config_sha256'] or checked_sha(C)!=cfg['cohort_sha256']:raise ValueError('Frozen source or config changed')
    if checked_sha(R/'scripts/train_pv_token_cross_attention.py')!=lock['training_code_sha256'] or checked_sha(R/'scripts/pv_token_cross_attention.py')!=lock['model_code_sha256']:raise ValueError('Training code changed')
    expected=split_derangement(splits,cfg['shuffle_mapping_seed']); mp=D/'shuffled_mapping.csv';actual_hash=checked_sha(mp)
    if actual_hash!=runtime['permutation_sha256']:raise ValueError('Permutation differs from pre-training record')
    with mp.open('rb') as f: raw=f.read()
    if len(raw)!=mp.stat().st_size:raise ValueError('Incomplete permutation read')
    pairs=list(csv.DictReader(io.StringIO(raw.decode())))
    if len(pairs)!=8096 or len(set(expected))!=8096:raise ValueError('Permutation count')
    for i,(row,j) in enumerate(zip(pairs,expected)):
        if (row['source_image_id'],row['text_source_image_id'],row['split'])!=(ids[i],ids[j],splits[i]) or i==j or splits[i]!=splits[j]:raise ValueError('Permutation mapping mismatch')
    selected={(x['kind'],x['seed']):x for x in lock['models']}
    if len(selected)!=9:raise ValueError('Selection count')
    for kind in ('V','M','S'):
        for seed in cfg['seeds']:
            item=selected[kind,seed];path=R/item['checkpoint']; record=json.loads((D/f'{kind}_seed_{seed}_validation.json').read_text()); ck=torch.load(path,map_location='cpu',weights_only=True)
            if checked_sha(path)!=item['sha256'] or record['checkpoint_sha256']!=item['sha256'] or (ck['kind'],ck['seed'],ck['epoch'])!=(kind,seed,item['epoch']) or ck['config_sha256']!=lock['config_sha256']:raise ValueError('Checkpoint mismatch')
            history=record['history'];best=max(x['validation']['macro_f1'] for x in history);earliest=next(x['epoch'] for x in history if x['validation']['macro_f1']==best)
            if earliest!=item['epoch'] or best!=record['validation']['macro_f1'] or ck['validation_macro_f1']!=best:raise ValueError('Validation selection mismatch')
            predpath=D/f'{kind}_seed_{seed}_validation_predictions.csv'
            with predpath.open('rb') as f: raw=f.read()
            if len(raw)!=predpath.stat().st_size:raise ValueError('Incomplete validation prediction read: '+str(predpath))
            pred=list(csv.DictReader(io.StringIO(raw.decode())))
            positions=[i for i,s in enumerate(splits) if s=='validation']
            if len(pred)!=len(positions):raise ValueError('Prediction count')
            for p,i in zip(pred,positions):
                source=ids[expected[i]] if kind=='S' else (ids[i] if kind=='M' else '')
                if p['source_image_id']!=ids[i] or p['text_source_image_id']!=source or int(p['class_index'])!=rows[i]['class_index'] or p['split']!='validation':raise ValueError('Validation source alignment')
            if metrics([int(p['class_index']) for p in pred],[int(p['predicted_class_index']) for p in pred])!=record['validation']:raise ValueError('Prediction metrics mismatch')
            if kind!='V' and record['attention_diagnostics']['maximum_padding_attention']>1e-7:raise ValueError('Padding attention')
    report={'original_selection_lock_sha256':checked_sha(lock_path),'original_permutation_sha256':lock['permutation_sha256'],'verified_permutation_sha256':actual_hash,'pretraining_permutation_sha256':runtime['permutation_sha256'],'reason':'Original lock recorded empty-file digest for a nonempty mapping; verified original mapping against the pre-training digest and deterministic split-local derivation. Original selection lock and model choices are unchanged.','all_nine_checkpoint_hashes_and_validation_selections_verified':True,'no_test_predictions_before_audit':not any(D.glob('*_test_predictions.csv'))}
    if not report['no_test_predictions_before_audit']:raise ValueError('Test files already exist')
    return cfg,lock,rows,expected,report

def main():
    p=argparse.ArgumentParser();p.add_argument('--test',action='store_true');args=p.parse_args(); cfg,lock,rows,mapping,report=audit();verified=D/'validation_lock_integrity_addendum.json'
    if not args.test:
        save_json(verified,report);print(json.dumps(report,indent=2));return
    saved=json.loads(verified.read_text())
    if saved!=report:raise ValueError('Lock audit changed')
    if not torch.backends.mps.is_available():raise RuntimeError('MPS required')
    meta=json.loads((D/'extraction_metadata.json').read_text())
    for name,h in meta['file_sha256'].items():
        if checked_sha(A/name)!=h:raise ValueError('Token file mismatch')
    visual=np.load(A/'dino_tokens.npy',mmap_mode='r');text=np.load(A/'gte_tokens.npy',mmap_mode='r');masks=np.load(A/'gte_masks.npy',mmap_mode='r');labels=np.array([r['class_index'] for r in rows],dtype=np.int64);indices=np.array([i for i,r in enumerate(rows) if r['split']=='test'],dtype=np.int64);identity=list(range(len(rows)))
    torch.set_num_threads(4);torch.use_deterministic_algorithms(True);device=torch.device(cfg['device'])
    for item in lock['models']:
        kind=item['kind'];seed=item['seed'];path=R/item['checkpoint']
        if checked_sha(path)!=item['sha256'] or checked_sha(D/'frozen_config.json')!=lock['config_sha256']:raise ValueError('Lock changed')
        ck=torch.load(path,map_location='cpu',weights_only=True);model=(VisualOnly() if kind=='V' else CrossModal()).to(device);model.load_state_dict(ck['state_dict']);source_map=mapping if kind=='S' else identity
        test,pred,diag=evaluate(model,kind,indices,labels,visual,text,masks,source_map,cfg['batch_size'],device,attention=True)
        if diag and diag['maximum_padding_attention']>1e-7:raise ValueError('Padding attention')
        predictions(D/f'{kind}_seed_{seed}_test_predictions.csv',indices,rows,source_map,pred,kind!='V');save_json(D/f'{kind}_seed_{seed}_test.json',{'kind':kind,'seed':seed,'checkpoint_sha256':item['sha256'],'test':test,'attention_diagnostics':diag})
        print(kind,seed,'test evaluated',flush=True)
if __name__=='__main__':main()
