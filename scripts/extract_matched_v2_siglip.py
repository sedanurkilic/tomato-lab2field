"""Offline frozen SigLIP extraction; explicitly select --smoke or --full.

Full execution is a separate, reviewable action. Outputs are never overwritten.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

from siglip_text_encoding import ENCODING_RULE, encode_texts_lossless

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'docs/experiment_results/pv_v2_matched_semantic_dataset'
MODEL = 'google/siglip-base-patch16-224'
REVISION = '7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed'
MATCHED_HASH = '58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d'
EXCLUDED_HASH = '9449f9b7c487d76a765f0fa058ff377af76b446c6d17007c31f2d52b0edaa357'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_rows(rows, expected_count=8096):
    ids = [r['source_image_id'] for r in rows]
    if len(ids) != expected_count or len(set(ids)) != len(ids) or ids != sorted(ids):
        raise ValueError('Unexpected ID count, duplication or order')
    if any(not isinstance(r['overall_summary'], str) or not r['overall_summary'].strip() for r in rows):
        raise ValueError('Missing text')


def audit_rows(rows):
    indices = [r['dino_metadata_row_index'] for r in rows]
    if len(set(indices)) != len(indices) or any(not isinstance(i, int) or i < 0 for i in indices):
        raise ValueError('Duplicate or invalid DINO metadata row')
    if any(not r['source_image_id'].startswith('plantvillage_') or r['split'] not in ('train', 'validation', 'test') for r in rows):
        raise ValueError('Non-PV or invalid split record')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--smoke', action='store_true')
    group.add_argument('--full', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cache-dir', type=Path)
    args = parser.parse_args()
    summary_path = args.output.with_suffix(args.output.suffix + '.json')
    if args.output.exists() or summary_path.exists():
        raise FileExistsError('Refusing to overwrite extraction outputs')
    source = DATA/'matched_records.jsonl'
    report = json.loads((DATA/'summary.json').read_text())
    source_hash = sha(source)
    if source_hash != MATCHED_HASH or source_hash != report['matched_records_sha256']:
        raise ValueError('Matched cohort hash mismatch')
    excluded_path = DATA/'excluded_records.jsonl'
    if sha(excluded_path) != EXCLUDED_HASH or sha(excluded_path) != report['excluded_records_sha256']:
        raise ValueError('Excluded cohort hash mismatch')
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    validate_rows(rows)
    audit_rows(rows)
    excluded = [json.loads(line)['source_image_id'] for line in excluded_path.read_text().splitlines()]
    if len(excluded) != 36 or len(set(excluded)) != 36 or set(excluded) & {r['source_image_id'] for r in rows}:
        raise ValueError('Excluded IDs invalid or overlap')
    if args.smoke:
        rows = rows[:3]
    import torch
    import transformers
    import sentencepiece
    import numpy
    import google.protobuf
    from transformers import AutoTokenizer, SiglipTextModel
    torch.manual_seed(0)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    options = dict(revision=REVISION, cache_dir=args.cache_dir, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **options)
    if type(tokenizer).__name__ != 'SiglipTokenizer':
        raise ValueError('Unexpected tokenizer class')
    model, loading = SiglipTextModel.from_pretrained(MODEL, output_loading_info=True, **options)
    if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'):
        raise ValueError('Incomplete SigLIP text checkpoint')
    model = model.to(device='cpu', dtype=torch.float32).eval()
    model.requires_grad_(False)
    if model.config.max_position_embeddings != 64 or model.config.hidden_size != 768:
        raise ValueError('Unexpected frozen SigLIP configuration')
    started = time.monotonic()
    vectors, chunks = encode_texts_lossless([r['overall_summary'] for r in rows], tokenizer, model)
    elapsed = time.monotonic() - started
    if tuple(vectors.shape) != (len(rows), 768) or vectors.dtype != torch.float32 or not torch.isfinite(vectors).all() or not (vectors.norm(dim=1) > 0).all():
        raise ValueError('Invalid embeddings')
    if sha(source) != source_hash:
        raise ValueError('Matched dataset changed during extraction')
    repeat_indices = [0, 1, 2]
    repeated, repeated_chunks = encode_texts_lossless([rows[i]['overall_summary'] for i in repeat_indices], tokenizer, model)
    if not torch.equal(repeated, vectors[repeat_indices]) or repeated_chunks != [chunks[i] for i in repeat_indices]:
        raise ValueError('Fixed-subset repeat differs')
    ids = [r['source_image_id'] for r in rows]
    norms = vectors.norm(dim=1)
    chunk_counts = [c['chunk_count'] for c in chunks]
    if any(c['discarded_content_tokens'] != 0 for c in chunks):
        raise ValueError('Discarded tokens detected')
    metadata = dict(model=MODEL, revision=REVISION, mode='smoke' if args.smoke else 'full',
                    source_path=str(source.relative_to(ROOT)), source_sha256=source_hash,
                    helper_sha256=sha(ROOT/'scripts/siglip_text_encoding.py'), script_sha256=sha(Path(__file__)),
                    encoding_rule=ENCODING_RULE, selected_field='overall_summary', context_length=64,
                    row_to_source_image_id=ids, text_sha256=[hashlib.sha256(r['overall_summary'].encode('utf-8')).hexdigest() for r in rows],
                    row_audit=[dict(row_index=i, source_image_id=r['source_image_id'], split=r['split'],
                                    class_name=r['class'], class_index=r['class_index'], dino_metadata_row_index=r['dino_metadata_row_index'])
                               for i, r in enumerate(rows)], tokenizer_class=type(tokenizer).__name__,
                    chunk_metadata=chunks, shape=list(vectors.shape), dtype=str(vectors.dtype), device='cpu', seed=0,
                    torch_version=str(torch.__version__), transformers_version=transformers.__version__, sentencepiece_version=sentencepiece.__version__,
                    numpy_version=numpy.__version__, protobuf_version=google.protobuf.__version__,
                    finite=True, nonzero=True, unit_norm=True, local_files_only=True, elapsed_seconds=elapsed,
                    chunk_statistics=dict(one_chunk=sum(n == 1 for n in chunk_counts), multi_chunk=sum(n > 1 for n in chunk_counts), max_chunks=max(chunk_counts)),
                    norm_statistics=dict(min=float(norms.min()), max=float(norms.max()), mean=float(norms.mean()), std=float(norms.std(unbiased=False))),
                    duplicate_source_ids=0, duplicate_dino_metadata_indices=0, duplicate_output_row_indices=0,
                    repeat_indices=repeat_indices, repeat_exact_equal=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as handle:
        torch.save(dict(embeddings=vectors, metadata=metadata), handle)
    metadata['output_sha256'] = sha(args.output)
    with summary_path.open('x') as handle:
        json.dump(metadata, handle, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps({k: metadata[k] for k in ('mode','shape','dtype','output_sha256')}, indent=2))


if __name__ == '__main__':
    main()
