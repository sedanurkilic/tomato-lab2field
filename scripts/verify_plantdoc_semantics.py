"""Independently audit journal, matched text, and saved SigLIP target embeddings."""
import collections,hashlib,json
import torch
from transformers import AutoTokenizer,SiglipTextModel
from prepare_plantdoc_external import ROOT,OUT,sha
from generate_plantdoc_semantics import COHORT,CONFIG,JOURNAL,read_events,replay
from finalize_plantdoc_semantics import classify,ART
from siglip_text_encoding import encode_texts_lossless


def main():
    config=json.loads(CONFIG.read_text()); cohort=[json.loads(x) for x in COHORT.read_text().splitlines()]; events=read_events(); state=replay(cohort,events,sha(CONFIG)); valid,unresolved=classify(cohort,state)
    status=json.loads((OUT/'semantic_coverage_status.json').read_text()); sem=ART/'siglip_semantics.pt'; meta=json.loads((ART/'siglip_semantics.json').read_text()); data=torch.load(sem,map_location='cpu',weights_only=True); x=data['embeddings']; ids=[r['source_image_id'] for r,_ in valid]
    assert len(valid)==status['valid'] and len(unresolved)==status['unresolved'] and sha(JOURNAL)==status['journal_sha256']
    assert meta['output_sha256']==sha(sem) and meta['row_to_source_image_id']==ids==data['metadata']['row_to_source_image_id'] and len(set(ids))==len(ids)
    assert x.shape==(len(ids),768) and x.dtype==torch.float32 and torch.isfinite(x).all() and torch.allclose(x.norm(dim=1),torch.ones(len(ids)),atol=1e-6,rtol=0)
    assert not set(ids)&{r['source_image_id'] for r in unresolved} and len(ids)+len(unresolved)==len(cohort)
    assert all(e.get('model_version')=='gpt-4.1-mini-2025-04-14' and e.get('completed') is True for e in events if e['event']=='response')
    errors=[]
    for item in unresolved:
        attempts=state[item['source_image_id']]; errors.append(dict(**item,attempt_errors=[a['validation']['errors'] for a in attempts],attempt_word_counts=[a['validation']['total_word_count'] for a in attempts]))
    model_id='google/siglip-base-patch16-224';rev='7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed';torch.manual_seed(0);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    tok=AutoTokenizer.from_pretrained(model_id,revision=rev,local_files_only=True); model=SiglipTextModel.from_pretrained(model_id,revision=rev,local_files_only=True).cpu().float().eval();model.requires_grad_(False)
    texts=[a['validation']['fields']['overall_summary'] for _,a in valid[:3]]; repeated,chunk=encode_texts_lossless(texts,tok,model)
    assert torch.equal(repeated,x[:3]) and chunk==meta['chunks'][:3]
    out=dict(total=len(cohort),valid=len(valid),unresolved=len(unresolved),journal_sha256=sha(JOURNAL),embedding_sha256=sha(sem),embedding_shape=list(x.shape),dtype=str(x.dtype),matched_ids_unique=True,all_finite=True,unit_norm=True,zero_discarded_tokens=all(q['discarded_content_tokens']==0 for q in meta['chunks']),one_chunk=sum(q['chunk_count']==1 for q in meta['chunks']),multi_chunk=sum(q['chunk_count']>1 for q in meta['chunks']),max_chunks=max(q['chunk_count'] for q in meta['chunks']),events=dict(collections.Counter(e['event'] for e in events)),all_responses_exact_model_and_completed=True,repeat_first_three_exact=True,excluded=errors)
    assert out['zero_discarded_tokens']
    (OUT/'semantic_verification.json').write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2))


if __name__=='__main__':main()
