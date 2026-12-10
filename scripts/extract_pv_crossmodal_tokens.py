"""Extract matched PV frozen DINO and GTE token states; never contacts GPT or target data."""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor,AutoTokenizer,Dinov2Model
R=Path(__file__).resolve().parents[1]; A=R/'artifacts/pv_token_cross_attention_v1'; D=R/'docs/experiment_results/pv_token_cross_attention_v1'; C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'; DC=R/'artifacts/dinov2_pv_canonical/checkpoint'; GC=R/'artifacts/pv_text_encoder_benchmark_v1/models/gte'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    if not torch.backends.mps.is_available(): raise RuntimeError('MPS required for configured extraction')
    if sha(C)!='58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d': raise ValueError('Cohort mismatch')
    rows=[json.loads(s) for s in C.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]
    if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids): raise ValueError('Bad ids')
    dprov=json.loads((DC/'checkpoint_provenance.json').read_text())
    if dprov['model']!='facebook/dinov2-base' or dprov['revision']!='f9e44c814b77203eaa57a6bdbbd535f21ede1415': raise ValueError('DINO provenance mismatch')
    for n,h in dprov['file_sha256'].items():
        if sha(DC/n)!=h: raise ValueError('DINO hash '+n)
    gprov=json.loads((R/'docs/experiment_results/pv_text_encoder_benchmark_v1/model_file_manifest.json').read_text())['gte']
    if gprov['revision']!='a829fd0e060bb84554da0dfd354d0de0f7712b7f': raise ValueError('GTE provenance mismatch')
    for n,h in gprov['files_sha256'].items():
        if sha(GC/n)!=h: raise ValueError('GTE hash '+n)
    impl=json.loads((R/'docs/experiment_results/pv_text_encoder_benchmark_v1/gte_code_manifest.json').read_text()); cd=R/'artifacts/pv_text_encoder_benchmark_v1/gte_code'
    for n,h in impl['file_sha256'].items():
        if sha(cd/n)!=h: raise ValueError('GTE code hash '+n)
    sys.path.insert(0,str(cd.parent)); from gte_code.configuration import NewConfig; from gte_code.modeling import NewModel
    A.mkdir(parents=True,exist_ok=True); paths=[A/'dino_tokens.npy',A/'gte_tokens.npy',A/'gte_masks.npy',D/'extraction_metadata.json']
    if any(p.exists() for p in paths): raise FileExistsError('Refuse overwrite')
    torch.manual_seed(0);torch.set_num_threads(4);torch.use_deterministic_algorithms(True)
    processor=AutoImageProcessor.from_pretrained(DC,local_files_only=True,use_fast=False); d,di=Dinov2Model.from_pretrained(DC,local_files_only=True,output_loading_info=True); d=d.eval().requires_grad_(False).to('mps')
    tokenizer=AutoTokenizer.from_pretrained(GC,local_files_only=True); g,gi=NewModel.from_pretrained(GC,config=NewConfig.from_pretrained(GC,local_files_only=True),local_files_only=True,output_loading_info=True); g=g.eval().requires_grad_(False).to('mps')
    for info in (di,gi):
        if info['missing_keys'] or info.get('mismatched_keys') or info.get('error_msgs'): raise ValueError('Model loading failed')
    texts=[r['overall_summary'] for r in rows]; token=tokenizer(texts,add_special_tokens=True,padding=False,truncation=False,verbose=False); lengths=[len(v) for v in token['input_ids']]; maxlen=max(lengths)
    if maxlen!=82 or maxlen>min(tokenizer.model_max_length,g.config.max_position_embeddings): raise ValueError('Unexpected tokenizer lengths')
    vision=np.lib.format.open_memmap(paths[0],mode='w+',dtype='float32',shape=(len(rows),257,768)); text=np.lib.format.open_memmap(paths[1],mode='w+',dtype='float32',shape=(len(rows),maxlen,768)); masks=np.lib.format.open_memmap(paths[2],mode='w+',dtype='bool',shape=(len(rows),maxlen)); started=time.monotonic()
    with torch.inference_mode():
        for begin in range(0,len(rows),8):
            batch=rows[begin:begin+8]; images=[]
            for r in batch:
                p=(R/r['image_path']).resolve()
                if not p.is_relative_to((R/'data/processed/tomato_plantvillage').resolve()) or sha(p)!=r['image_sha256']: raise ValueError('Image identity mismatch')
                with Image.open(p) as im: images.append(im.convert('RGB'))
            v=d(pixel_values=processor(images=images,return_tensors='pt')['pixel_values'].to('mps')).last_hidden_state.cpu()
            tokens=tokenizer([r['overall_summary'] for r in batch],padding='max_length',max_length=maxlen,truncation=False,return_tensors='pt'); mask=tokens['attention_mask']; z=g(**{k:v.to('mps') for k,v in tokens.items()}).last_hidden_state.cpu()
            if v.shape!=(len(batch),257,768) or z.shape!=(len(batch),maxlen,768) or not torch.isfinite(v).all() or not torch.isfinite(z).all(): raise ValueError('Unexpected token states')
            if mask.sum(1).tolist()!=lengths[begin:begin+len(batch)]: raise ValueError('Token mask mismatch')
            vision[begin:begin+len(batch)]=v.numpy();text[begin:begin+len(batch)]=z.numpy();masks[begin:begin+len(batch)]=mask.bool().numpy()
            if begin%256==0: print('extracted',begin+len(batch),'/',len(rows),'seconds',round(time.monotonic()-started),flush=True)
    for arr in (vision,text,masks): arr.flush()
    result={'cohort_sha256':sha(C),'dino':dprov,'gte_model':gprov['model'],'gte_revision':gprov['revision'],'gte_model_files':gprov['files_sha256'],'gte_implementation':impl,'source_ids':ids,'text_sha256':[hashlib.sha256(s.encode()).hexdigest() for s in texts],'token_lengths':lengths,'no_truncation':True,'dino_shape':list(vision.shape),'gte_shape':list(text.shape),'mask_shape':list(masks.shape),'dtype':'float32','device':'mps','batch_size':8,'code_sha256':sha(Path(__file__)),'file_sha256':{p.name:sha(p) for p in paths[:3]},'elapsed_seconds':time.monotonic()-started}
    with paths[3].open('x') as f: json.dump(result,f,indent=2);f.write('\n')
    print('extraction complete',flush=True)
if __name__=='__main__': main()
