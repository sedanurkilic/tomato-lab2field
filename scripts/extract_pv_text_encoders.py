"""Extract pinned frozen PV text embeddings without truncation or target-domain data."""
import argparse,hashlib,json,platform,time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs/experiment_results/pv_text_encoder_benchmark_v1'
ART=ROOT/'artifacts/pv_text_encoder_benchmark_v1'
COHORT=ROOT/'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def validate_lengths(lengths,limit):
    if not lengths or limit<=0: raise ValueError('Invalid token audit inputs')
    n=sum(x>limit for x in lengths)
    if n: raise ValueError(f'{n} descriptions exceed model sequence limit {limit}; truncation prohibited')
    return dict(max_supported_length=limit,maximum_tokenized_length=max(lengths),would_truncate=n,actually_truncated=0)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('encoder',choices=['e5','bge','gte','sentence_t5']);parser.add_argument('--device',choices=['mps','cpu'],default='cpu'); parser.add_argument('--batch-size',type=int,default=16);args=parser.parse_args()
    import torch,transformers,numpy
    from transformers import AutoModel,AutoTokenizer
    cfg=json.loads((DOCS/'frozen_config.json').read_text()); spec=cfg['model_revisions'][args.encoder]
    if sha(COHORT)!=cfg['cohort_sha256']: raise ValueError('Frozen cohort changed')
    rows=[json.loads(x) for x in COHORT.read_text().splitlines()];ids=[r['source_image_id'] for r in rows]
    if len(rows)!=8096 or len(set(ids))!=8096 or ids!=sorted(ids): raise ValueError('Cohort mismatch')
    texts=[spec['prefix']+r['overall_summary'] for r in rows]
    if any(not r['overall_summary'].strip() for r in rows): raise ValueError('Empty summary')
    checkpoint=ART/'models'/args.encoder; file_manifest=DOCS/'model_file_manifest.json'; manifests=json.loads(file_manifest.read_text())
    for rel,digest in manifests[args.encoder]['files_sha256'].items():
        if sha(checkpoint/rel)!=digest: raise ValueError('Model file mismatch: '+rel)
    if manifests[args.encoder]['revision']!=spec['revision']: raise ValueError('Model revision mismatch')
    output=ART/f'{args.encoder}_embeddings.pt'; auditpath=DOCS/f'{args.encoder}_token_audit.json'
    if output.exists() or auditpath.exists(): raise FileExistsError('Refusing overwrite')
    if args.device=='mps' and not torch.backends.mps.is_available(): raise RuntimeError('MPS unavailable')
    torch.manual_seed(0);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    if args.encoder=='sentence_t5':
        from sentence_transformers import SentenceTransformer
        model=SentenceTransformer(str(checkpoint),device=args.device,local_files_only=True); model.eval();model.requires_grad_(False)
        tokenizer=model.tokenizer; limit=int(model.max_seq_length); processor_class=type(model).__name__
    else:
        options=dict(local_files_only=True)
        tokenizer=AutoTokenizer.from_pretrained(checkpoint,**options)
        if args.encoder=='gte':
            import sys
            code_dir=ART/'gte_code'; code_manifest=json.loads((DOCS/'gte_code_manifest.json').read_text())
            if code_manifest['revision']!='40ced75c3017eb27626c9d4ea981bde21a2662f4': raise ValueError('GTE code revision mismatch')
            for file,digest in code_manifest['file_sha256'].items():
                if sha(code_dir/file)!=digest: raise ValueError('GTE implementation hash mismatch')
            sys.path.insert(0,str(ART))
            from gte_code.configuration import NewConfig
            from gte_code.modeling import NewModel
            model,loading=NewModel.from_pretrained(checkpoint,config=NewConfig.from_pretrained(checkpoint,local_files_only=True),output_loading_info=True,local_files_only=True)
        else:
            model,loading=AutoModel.from_pretrained(checkpoint,output_loading_info=True,**options)
        if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'): raise ValueError('Incomplete model')
        model=model.to(device=args.device,dtype=torch.float32).eval();model.requires_grad_(False)
        limit=min(int(tokenizer.model_max_length),int(model.config.max_position_embeddings));processor_class=type(model).__name__
    lengths=[]
    for begin in range(0,len(texts),256):
        encoded=tokenizer(texts[begin:begin+256],add_special_tokens=True,padding=False,truncation=False,verbose=False)
        lengths.extend(len(x) for x in encoded['input_ids'])
    audit=validate_lengths(lengths,limit)
    vectors=[];started=time.monotonic()
    with torch.inference_mode():
        for begin in range(0,len(texts),args.batch_size):
            batch=texts[begin:begin+args.batch_size]
            if args.encoder=='sentence_t5':
                z=model.encode(batch,batch_size=args.batch_size,convert_to_tensor=True,normalize_embeddings=True,show_progress_bar=False).to(dtype=torch.float32)
            else:
                tokens=tokenizer(batch,padding=True,truncation=False,return_tensors='pt');tokens={k:v.to(args.device) for k,v in tokens.items()}; hidden=model(**tokens).last_hidden_state
                if args.encoder=='e5':
                    mask=tokens['attention_mask'].unsqueeze(-1);z=(hidden*mask).sum(dim=1)/mask.sum(dim=1)
                else: z=hidden[:,0,:]
                z=torch.nn.functional.normalize(z,p=2,dim=1)
            z=z.detach().cpu()
            if z.shape!=(len(batch),768) or not torch.isfinite(z).all() or not (z.norm(dim=1)>0).all(): raise ValueError('Invalid vectors')
            vectors.append(z)
            if begin%1024==0:print(args.encoder,'encoded',begin+len(batch),'/',len(texts),flush=True)
    x=torch.cat(vectors); norms=x.norm(dim=1)
    if not torch.allclose(norms,torch.ones_like(norms),atol=1e-6,rtol=0): raise ValueError('Invalid final norms')
    if sha(COHORT)!=cfg['cohort_sha256']: raise ValueError('Cohort changed during extraction')
    provenance=dict(encoder=args.encoder,model=spec['id'],revision=spec['revision'],model_files_sha256=manifests[args.encoder]['files_sha256'],pooling=spec['pooling'],prefix=spec['prefix'],
        tokenizer_class=type(tokenizer).__name__,model_class=processor_class,cohort_sha256=sha(COHORT),source_ids=ids,text_sha256=[hashlib.sha256(r['overall_summary'].encode()).hexdigest() for r in rows],
        token_lengths=lengths,token_audit=audit,shape=list(x.shape),dtype=str(x.dtype),device=args.device,batch_size=args.batch_size,seed=0,deterministic_algorithms=True,
        python=platform.python_version(),torch=str(torch.__version__),transformers=transformers.__version__,numpy=numpy.__version__,extraction_code_sha256=sha(Path(__file__)),elapsed_seconds=time.monotonic()-started)
    if args.encoder=='sentence_t5': provenance['sentence_transformers']=__import__('sentence_transformers').__version__
    if args.encoder=='gte': provenance['gte_implementation']=code_manifest
    with output.open('xb') as f: torch.save(dict(embeddings=x,metadata=provenance),f)
    audit.update(dict(encoder=args.encoder,model=spec['id'],revision=spec['revision'],dimension=768,tokenizer_class=type(tokenizer).__name__,prefix=spec['prefix'],pooling=spec['pooling'],embedding_sha256=sha(output),source_sha256=sha(COHORT)))
    with auditpath.open('x') as f: json.dump(audit,f,indent=2);f.write('\n')
    print(json.dumps(audit,indent=2))


if __name__=='__main__':main()
