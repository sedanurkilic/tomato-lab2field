import json,sys,torch
from pathlib import Path
from PIL import Image
from transformers import AutoImageProcessor,AutoTokenizer,Dinov2Model
root=Path.cwd(); cohort=root/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'; row=json.loads(cohort.open().readline()); cp=root/'artifacts/dinov2_pv_canonical/checkpoint'; gp=root/'artifacts/pv_text_encoder_benchmark_v1/models/gte'; sys.path.insert(0,str(root/'artifacts/pv_text_encoder_benchmark_v1')); from gte_code.configuration import NewConfig; from gte_code.modeling import NewModel
print('loading models',flush=True)
p=AutoImageProcessor.from_pretrained(cp,local_files_only=True,use_fast=False); d=Dinov2Model.from_pretrained(cp,local_files_only=True).eval().requires_grad_(False)
t=AutoTokenizer.from_pretrained(gp,local_files_only=True); g=NewModel.from_pretrained(gp,config=NewConfig.from_pretrained(gp,local_files_only=True),local_files_only=True).eval().requires_grad_(False)
with Image.open(root/row['image_path']) as im: pixels=p(images=im.convert('RGB'),return_tensors='pt')['pixel_values']
tokens=t([row['overall_summary']],padding=True,truncation=False,return_tensors='pt')
with torch.inference_mode():
 v=d(pixel_values=pixels).last_hidden_state; h=g(**tokens).last_hidden_state
print(json.dumps({'dino_shape':list(v.shape),'gte_shape':list(h.shape),'mask_shape':list(tokens['attention_mask'].shape),'gte_valid_tokens':int(tokens['attention_mask'].sum())}),flush=True)
