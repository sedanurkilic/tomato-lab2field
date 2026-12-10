"""Encode existing valid frozen PlantDoc summaries with the pinned PV GTE procedure."""
import hashlib,json,platform,sys,time
from pathlib import Path
import torch,transformers,numpy
from transformers import AutoTokenizer
from preflight_plantdoc_shared_latent import R,D,O,G,GC,sha,load_frozen
from plantdoc_shared_latent_eval import cls_l2

def main():
 rows,valid,excluded,_,audit=load_frozen(); previous=json.loads((O/'preflight.json').read_text())
 if audit!=previous:raise ValueError('Preflight changed')
 target=R/'artifacts/plantdoc_shared_latent_frozen_v1';target.mkdir(parents=True,exist_ok=True);path=target/'gte_embeddings.pt';side=O/'gte_metadata.json'
 if path.exists() or side.exists():raise FileExistsError('Refusing overwrite')
 ids=[r['source_image_id'] for r,_ in valid];texts=[a['validation']['fields']['overall_summary'] for _,a in valid]
 sys.path.insert(0,str(GC.parent));from gte_code.configuration import NewConfig;from gte_code.modeling import NewModel
 tokenizer=AutoTokenizer.from_pretrained(G,local_files_only=True);model,loading=NewModel.from_pretrained(G,config=NewConfig.from_pretrained(G,local_files_only=True),local_files_only=True,output_loading_info=True)
 if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'):raise ValueError('Incomplete GTE model')
 torch.manual_seed(0);torch.set_num_threads(4);torch.use_deterministic_algorithms(True);model=model.cpu().float().eval().requires_grad_(False)
 lengths=[]
 for i in range(0,len(texts),128):lengths.extend(len(q) for q in tokenizer(texts[i:i+128],padding=False,truncation=False,add_special_tokens=True,verbose=False)['input_ids'])
 limit=min(int(tokenizer.model_max_length),int(model.config.max_position_embeddings))
 if max(lengths)>limit:raise ValueError('Text would truncate; prohibited')
 vectors=[];start=time.monotonic()
 with torch.inference_mode():
  for i in range(0,len(texts),16):
   b=tokenizer(texts[i:i+16],padding=True,truncation=False,return_tensors='pt');z=cls_l2(model(**b).last_hidden_state)
   if b['attention_mask'].sum(1).tolist()!=lengths[i:i+len(z)]:raise ValueError('Mask mismatch')
   vectors.append(z.cpu())
   if i%160==0:print('GTE encoded',min(i+16,len(texts)),'/',len(texts),flush=True)
 x=torch.cat(vectors)
 if x.shape!=(599,768) or x.dtype!=torch.float32 or not torch.isfinite(x).all() or not torch.allclose(x.norm(dim=1),torch.ones(599),atol=1e-6,rtol=0):raise ValueError('Invalid embedding')
 m={'model':audit['gte_model'],'revision':audit['gte_revision'],'cohort_sha256':audit['cohort_sha256'],'journal_sha256':audit['journal_sha256'],'source_ids':ids,'text_sha256':[hashlib.sha256(t.encode()).hexdigest() for t in texts],'token_lengths':lengths,'max_supported_length':limit,'no_truncation':True,'pooling':'last hidden state first CLS token','normalization':'row-wise L2','prefix':'','shape':list(x.shape),'dtype':str(x.dtype),'device':'cpu','batch_size':16,'torch':str(torch.__version__),'transformers':transformers.__version__,'numpy':numpy.__version__,'python':platform.python_version(),'model_file_sha256':audit['gte_file_sha256'],'implementation':audit['gte_code_manifest'],'code_sha256':sha(Path(__file__)),'elapsed_seconds':time.monotonic()-start}
 with path.open('xb') as f:torch.save({'embeddings':x,'metadata':m},f)
 m['artifact_sha256']=sha(path)
 with side.open('x') as f:json.dump(m,f,indent=2);f.write('\n')
 print('GTE complete',x.shape,'max tokens',max(lengths),'sha256',m['artifact_sha256'],flush=True)
if __name__=='__main__':main()
