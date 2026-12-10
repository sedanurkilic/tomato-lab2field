import json, hashlib, sys
from pathlib import Path
import torch
from transformers import AutoTokenizer
R=Path.cwd(); D=R/'docs/experiment_results/pv_text_encoder_benchmark_v1'; C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'; G=R/'artifacts/pv_text_encoder_benchmark_v1/models/gte'; code=R/'artifacts/pv_text_encoder_benchmark_v1/gte_code'; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[json.loads(s) for s in C.read_text().splitlines()]; ids=[r['source_image_id'] for r in rows]; assert len(ids)==len(set(ids))==8096 and ids==sorted(ids)
manifest=json.loads((D/'model_file_manifest.json').read_text())['gte']; assert manifest['model']=='Alibaba-NLP/gte-base-en-v1.5' and manifest['revision']=='a829fd0e060bb84554da0dfd354d0de0f7712b7f'
for n,h in manifest['files_sha256'].items(): assert sha(G/n)==h,n
cm=json.loads((D/'gte_code_manifest.json').read_text()); assert cm['revision']=='40ced75c3017eb27626c9d4ea981bde21a2662f4'
for n,h in cm['file_sha256'].items(): assert sha(code/n)==h,n
sys.path.insert(0,str(code.parent)); from gte_code.modeling import NewModel; from gte_code.configuration import NewConfig
T=AutoTokenizer.from_pretrained(G,local_files_only=True); model=NewModel.from_pretrained(G,config=NewConfig.from_pretrained(G,local_files_only=True),local_files_only=True).eval(); model.requires_grad_(False)
texts=[r['overall_summary'] for r in rows]; lengths=[]
for i in range(0,len(texts),256): lengths.extend(map(len,T(texts[i:i+256],add_special_tokens=True,padding=False,truncation=False,verbose=False)['input_ids']))
assert max(lengths)==82 and max(lengths)<=min(T.model_max_length,model.config.max_position_embeddings)
a=min(range(len(lengths)),key=lengths.__getitem__);b=max(range(len(lengths)),key=lengths.__getitem__); tokens=T([texts[a],texts[b]],padding=True,truncation=False,return_tensors='pt');mask=tokens['attention_mask']; assert mask.sum(1).tolist()==[lengths[a],lengths[b]] and (mask[0]==0).any()
with torch.inference_mode(): states=model(**tokens).last_hidden_state
assert states.shape==(2,max(lengths),768) and torch.isfinite(states).all()
print(json.dumps({'rows':len(rows),'shortest':min(lengths),'longest':max(lengths),'model_limit':min(T.model_max_length,model.config.max_position_embeddings),'gte_padded_shape':list(states.shape),'mask_shape':list(mask.shape),'mask_sums':mask.sum(1).tolist(),'padding_present':True,'no_truncation':True,'model_and_code_hashes':'pass'},indent=2))
