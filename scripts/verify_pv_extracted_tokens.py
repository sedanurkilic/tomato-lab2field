"""Verify completed token artifacts and compare GTE CLS to existing frozen pooled vectors."""
import hashlib,json
from pathlib import Path
import numpy as np,torch
R=Path(__file__).resolve().parents[1];D=R/'docs/experiment_results/pv_token_cross_attention_v1';A=R/'artifacts/pv_token_cross_attention_v1';C=R/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl';P=R/'artifacts/pv_text_encoder_benchmark_v1/gte_embeddings.pt'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 meta=json.loads((D/'extraction_metadata.json').read_text());rows=[json.loads(x) for x in C.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
 assert len(ids)==len(set(ids))==8096 and ids==sorted(ids)==meta['source_ids'] and sha(C)==meta['cohort_sha256']
 assert meta['text_sha256']==[hashlib.sha256(r['overall_summary'].encode()).hexdigest() for r in rows]
 for name,digest in meta['file_sha256'].items():assert sha(A/name)==digest
 v=np.load(A/'dino_tokens.npy',mmap_mode='r');t=np.load(A/'gte_tokens.npy',mmap_mode='r');m=np.load(A/'gte_masks.npy',mmap_mode='r');assert v.shape==(8096,257,768) and t.shape==(8096,82,768) and m.shape==(8096,82) and v.dtype==t.dtype==np.float32 and m.dtype==np.bool_
 assert m.sum(1).tolist()==meta['token_lengths'] and not np.any(m[:,1:]>m[:,:-1]) and meta['no_truncation']
 pooled=torch.load(P,weights_only=True,map_location='cpu'); assert pooled['metadata']['source_ids']==ids and pooled['metadata']['text_sha256']==meta['text_sha256']; x=torch.nn.functional.normalize(torch.from_numpy(np.array(t[:,0,:])),dim=1); y=pooled['embeddings']; cos=torch.nn.functional.cosine_similarity(x,y);diff=(x-y).abs().max().item();assert cos.min().item()>0.99999 and diff<1e-4
 report={'status':'pass','rows':len(rows),'dino_shape':list(v.shape),'gte_shape':list(t.shape),'mask_shape':list(m.shape),'artifact_sha256':meta['file_sha256'],'gte_pooled_reference_sha256':sha(P),'gte_cls_cosine_min':cos.min().item(),'gte_cls_max_abs_difference':diff,'masks_match_all_token_lengths':True,'source_and_text_alignment':'pass'}
 with (D/'token_verification.json').open('x') as f:json.dump(report,f,indent=2);f.write('\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
