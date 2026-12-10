"""Audit durable external V2 journal and encode its matched valid summaries offline."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
from prepare_plantdoc_external import ROOT,OUT,sha
from generate_plantdoc_semantics import COHORT,CONFIG,JOURNAL,read_events,replay
from siglip_text_encoding import ENCODING_RULE,encode_texts_lossless

ART=ROOT/'artifacts/plantdoc_external_frozen_v1'


def classify(cohort,state):
    valid=[]; unresolved=[]
    for r in cohort:
        attempts=state[r['source_image_id']]
        if not attempts: reason='not_attempted'
        elif attempts[-1].get('validation',{}).get('validation_pass'):
            valid.append((r,attempts[-1])); continue
        elif len(attempts)==3 and all('validation' in x and not x['validation']['validation_pass'] for x in attempts): reason='exhausted_validation_failures'
        elif 'transport_error' in attempts[-1]: reason='transport_error_nonretryable'
        elif 'response' in attempts[-1] and not attempts[-1]['response']['completed']: reason='incomplete_nonretryable'
        elif 'response' in attempts[-1] and attempts[-1]['response']['model_version']!='gpt-4.1-mini-2025-04-14': reason='model_mismatch_nonretryable'
        elif 'response' in attempts[-1] and 'validation' not in attempts[-1]: reason='persisted_response_pending_validation'
        elif 'validation' in attempts[-1]: reason='request_eligible_validation_failure'
        else: reason='unknown_reserved_outcome'
        unresolved.append(dict(source_image_id=r['source_image_id'],neutral_id=r['neutral_id'],class_name=r['class_name'],reason=reason,attempts=len(attempts)))
    return valid,unresolved


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--encode',action='store_true'); args=parser.parse_args()
    config=json.loads(CONFIG.read_text()); cohort=[json.loads(x) for x in COHORT.read_text().splitlines()]
    if sha(COHORT)!=config['cohort_sha256']: raise ValueError('Cohort mismatch')
    events=read_events(); state=replay(cohort,events,sha(CONFIG)); valid,unresolved=classify(cohort,state)
    report=dict(total=len(cohort),valid=len(valid),unresolved=len(unresolved),reasons=dict(Counter(r['reason'] for r in unresolved)),valid_by_class=dict(Counter(r['class_name'] for r,_ in valid)),unresolved_by_class=dict(Counter(r['class_name'] for r in unresolved)),journal_sha256=sha(JOURNAL) if JOURNAL.exists() else None,cohort_sha256=sha(COHORT),limitations=['Missingness is not assumed random.','Validation does not independently establish visual grounding.'])
    (OUT/'semantic_coverage_status.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if not args.encode: return
    # No partial output: a completed run may contain exhausted records only.
    if any(r['reason']!='exhausted_validation_failures' for r in unresolved): raise RuntimeError('Coverage has unattempted, retryable, pending, or blocked records; resolve before evaluation')
    if not valid: raise ValueError('No valid semantics')
    ART.mkdir(parents=True,exist_ok=True); output=ART/'siglip_semantics.pt'; metadata=ART/'siglip_semantics.json'
    if output.exists() or metadata.exists(): raise FileExistsError('Refusing overwrite')
    import numpy,torch,transformers,sentencepiece
    from transformers import AutoTokenizer,SiglipTextModel
    torch.manual_seed(0); torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
    model_id='google/siglip-base-patch16-224'; rev='7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed'
    tokenizer=AutoTokenizer.from_pretrained(model_id,revision=rev,local_files_only=True)
    model,loading=SiglipTextModel.from_pretrained(model_id,revision=rev,local_files_only=True,output_loading_info=True)
    if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs') or type(tokenizer).__name__!='SiglipTokenizer': raise ValueError('Encoder identity mismatch')
    model=model.to(device='cpu',dtype=torch.float32).eval(); model.requires_grad_(False)
    texts=[last['validation']['fields']['overall_summary'] for r,last in valid]
    embeddings,chunks=encode_texts_lossless(texts,tokenizer,model)
    if embeddings.shape!=(len(valid),768) or not torch.isfinite(embeddings).all() or not (embeddings.norm(dim=1)>0).all(): raise ValueError('Invalid vectors')
    meta=dict(cohort_sha256=sha(COHORT),journal_sha256=sha(JOURNAL),model=model_id,revision=rev,tokenizer=type(tokenizer).__name__,encoding_rule=ENCODING_RULE,helper_sha256=sha(ROOT/'scripts/siglip_text_encoding.py'),row_to_source_image_id=[r['source_image_id'] for r,_ in valid],text_sha256=[hashlib.sha256(t.encode()).hexdigest() for t in texts],chunks=chunks,shape=list(embeddings.shape),dtype=str(embeddings.dtype),torch_version=str(torch.__version__),transformers_version=transformers.__version__,sentencepiece_version=sentencepiece.__version__)
    with output.open('xb') as f: torch.save(dict(embeddings=embeddings,metadata=meta),f)
    meta['output_sha256']=sha(output)
    with metadata.open('x') as f: json.dump(meta,f,indent=2); f.write('\n')
    with (OUT/'semantic_exclusions.jsonl').open('x') as f:
        for r in unresolved: f.write(json.dumps(r)+'\n')


if __name__=='__main__': main()
