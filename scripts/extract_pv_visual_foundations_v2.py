"""Extract one pinned frozen visual encoder for the matched PV cohort."""
import argparse,hashlib,io,json,platform,time
from pathlib import Path
import numpy as np,torch,transformers
from PIL import Image
from transformers import AutoImageProcessor,AutoModel,CLIPVisionModelWithProjection
from pv_visual_foundation_v2 import processor_options
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_visual_foundation_benchmark_v2';A=R/'artifacts/pv_visual_foundation_benchmark_v2';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl';B=R/'artifacts/dinov2_pv_canonical/pv_cls_features.pt'
def sha(p):
 h=hashlib.sha256();n=0;size=p.stat().st_size
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
 if n!=size or n==0:raise ValueError('Incomplete read '+str(p))
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('model',choices=('dinov2_b','dinov2_l','dinov3_l','clip_l'));p.add_argument('--device',choices=('cpu','mps'),default='cpu');args=p.parse_args();cfg=json.loads((D/'frozen_config.json').read_text());spec=cfg['models'][args.model]
 if sha(C)!=cfg['cohort_sha256']:raise ValueError('Cohort changed')
 rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
 if len(ids)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids):raise ValueError('Invalid IDs')
 out=A/'features'/f'{args.model}.pt';meta=D/f'{args.model}_representation.json';out.parent.mkdir(parents=True,exist_ok=True)
 if out.exists() or meta.exists():raise FileExistsError('Refusing overwrite')
 torch.manual_seed(0);torch.set_num_threads(4);torch.use_deterministic_algorithms(True)
 if args.model=='dinov2_b':
  if sha(B)!='0cce93ea82f1584bc4b18c9c848170517db060fa9600b567672de830792060c8':raise ValueError('DINO base hash mismatch')
  d=torch.load(B,map_location='cpu',weights_only=True);m=d['metadata'];idx=m['matched_row_indices']
  if (m['model'],m['revision'])!=(spec['id'],spec['revision']) or len(idx)!=8096 or len(set(idx))!=8096:raise ValueError('Base provenance mismatch')
  for r,i in zip(rows,idx):
   a=m['rows'][i]
   if (r['source_image_id'],r['split'],r['class'],r['class_index'],r['image_sha256'])!=(a['source_image_id'],a['split'],a['class_name'],a['class_index'],a['image_sha256']):raise ValueError('Base metadata mismatch')
  x=d['features'][idx].contiguous();proc=m['preprocessing'];hashes=m['checkpoint_files_sha256'];elapsed=0.;repeat=m['repeated_first_batch_exact']
 else:
  cp=A/'models'/args.model;hashes={}
  for file in ('config.json','preprocessor_config.json','model.safetensors'):
   info=(cp/'.cache/huggingface/download'/f'{file}.metadata').read_text().splitlines()
   if len(info)<2 or info[0]!=spec['revision']:raise ValueError('Downloaded revision mismatch: '+file)
   actual=sha(cp/file);expected=info[1].strip('"')
   if len(expected)==64 and actual!=expected:raise ValueError('Downloaded hash mismatch: '+file)
   hashes[file]=actual
  if args.device=='mps' and not torch.backends.mps.is_available():raise RuntimeError('MPS unavailable')
  processor=AutoImageProcessor.from_pretrained(cp,**processor_options(args.model));proc=processor.to_dict()
  cls=CLIPVisionModelWithProjection if args.model=='clip_l' else AutoModel
  model,loading=cls.from_pretrained(cp,local_files_only=True,output_loading_info=True)
  if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'):raise ValueError('Model loading incomplete: '+str(loading))
  model=model.to(device=args.device,dtype=torch.float32).eval().requires_grad_(False);vectors=[];first_pixels=None;start=time.monotonic()
  with torch.inference_mode():
   for begin in range(0,len(rows),8):
    images=[]
    for r in rows[begin:begin+8]:
     path=(R/r['image_path']).resolve()
     if not path.is_relative_to((R/'data/processed/tomato_plantvillage').resolve()):raise ValueError('Non-PV path')
     raw=path.read_bytes()
     if hashlib.sha256(raw).hexdigest()!=r['image_sha256']:raise ValueError('PV image bytes changed')
     with Image.open(io.BytesIO(raw)) as im:images.append(im.convert('RGB'))
    pixels=processor(images=images,return_tensors='pt')['pixel_values'].to(args.device);first_pixels=pixels.clone() if first_pixels is None else first_pixels
    result=model(pixel_values=pixels);z=result.image_embeds if args.model=='clip_l' else result.last_hidden_state[:,0,:];z=z.detach().cpu()
    if z.shape!=(len(images),spec['dimension']) or not torch.isfinite(z).all() or not (z.norm(dim=1)>0).all():raise ValueError('Invalid model output')
    vectors.append(z)
    if begin%256==0:print(args.model,'extracted',min(begin+8,len(rows)),'/',len(rows),flush=True)
   result=model(pixel_values=first_pixels);again=(result.image_embeds if args.model=='clip_l' else result.last_hidden_state[:,0,:]).cpu();x=torch.cat(vectors);repeat=torch.equal(again,x[:len(again)])
  if not repeat:raise ValueError('Repeated first batch differs')
  elapsed=time.monotonic()-start
 if x.shape!=(8096,spec['dimension']) or x.dtype!=torch.float32 or not torch.isfinite(x).all() or not (x.norm(dim=1)>0).all():raise ValueError('Invalid final tensor')
 record={'model':spec['id'],'revision':spec['revision'],'pooling':spec['pooling'],'normalization':'none, raw global output','preprocessing':proc,'cohort_sha256':sha(C),'source_ids':ids,'image_sha256':[r['image_sha256'] for r in rows],'checkpoint_files_sha256':hashes,'shape':list(x.shape),'dtype':str(x.dtype),'device':args.device if args.model!='dinov2_b' else m['device'],'repeat_first_batch_exact':repeat,'torch':str(torch.__version__),'transformers':transformers.__version__,'numpy':np.__version__,'python':platform.python_version(),'extraction_code_sha256':sha(Path(__file__)),'elapsed_seconds':elapsed}
 with out.open('xb') as f:torch.save({'features':x,'metadata':record},f)
 report={k:v for k,v in record.items() if k not in ('source_ids','image_sha256')};report.update({'artifact':str(out.relative_to(R)),'artifact_sha256':sha(out),'source_id_count':len(ids)})
 with meta.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(args.model,'complete',report['artifact_sha256'],flush=True)
if __name__=='__main__':main()
