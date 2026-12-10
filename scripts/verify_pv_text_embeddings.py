"""Verify PV embedding order, hashes, norms and Sentence-T5 tokenization."""
import hashlib,json
from pathlib import Path
import torch
from extract_pv_text_encoders import ROOT,DOCS,ART,COHORT,sha


def main():
    cfg=json.loads((DOCS/'frozen_config.json').read_text());rows=[json.loads(x) for x in COHORT.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
    texts=[hashlib.sha256(r['overall_summary'].encode()).hexdigest() for r in rows];reports={}
    for name in cfg['model_revisions']:
        path=ROOT/'artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt' if name=='siglip' else ART/f'{name}_embeddings.pt'
        audit=json.loads((DOCS/f'{name}_token_audit.json').read_text()); data=torch.load(path,map_location='cpu',weights_only=True); x=data['embeddings'];m=data['metadata']; stored=m['row_to_source_image_id'] if name=='siglip' else m['source_ids']
        assert sha(path)==audit['embedding_sha256'] and stored==ids and len(set(stored))==8096
        assert x.shape==(8096,768) and x.dtype==torch.float32 and torch.isfinite(x).all() and torch.allclose(x.norm(dim=1),torch.ones(8096),atol=1e-6,rtol=0)
        assert audit['actually_truncated']==0
        if name!='siglip': assert m['text_sha256']==texts and m['token_audit']['maximum_tokenized_length']==audit['maximum_tokenized_length']
        reports[name]=dict(embedding_sha256=sha(path),rows=len(ids),all_finite=True,unit_norm=True,truncated=0)
    from sentence_transformers import SentenceTransformer
    model=SentenceTransformer(str(ART/'models/sentence_t5'),device='cpu',local_files_only=True);expected=torch.load(ART/'sentence_t5_embeddings.pt',map_location='cpu',weights_only=True)['metadata']['token_lengths'];actual=[]
    text=[r['overall_summary'] for r in rows]
    for i in range(0,len(text),128): actual.extend(model.tokenize(text[i:i+128])['attention_mask'].sum(1).tolist())
    if actual!=expected: raise ValueError('Sentence-T5 official tokenize lengths differ from untruncated audit')
    reports['sentence_t5']['official_tokenization_matches_untruncated_lengths']=True
    p=DOCS/'embedding_verification.json'
    with p.open('x') as f:json.dump(reports,f,indent=2);f.write('\n')
    print(json.dumps(reports,indent=2))


if __name__=='__main__':main()
