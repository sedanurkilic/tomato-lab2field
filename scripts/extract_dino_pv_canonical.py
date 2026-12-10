"""Extract PV-only canonical frozen DINOv2 CLS features, from pinned local weights."""
import argparse
import csv
import hashlib
import io
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'facebook/dinov2-base'
REVISION = 'f9e44c814b77203eaa57a6bdbbd535f21ede1415'
WEIGHTS_SHA256 = 'd73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841'
MATCHED_SHA256 = '58e8da6bcf6cf73db1f7f1a05681d42dda24fd375787fa93764fd36a93c7f42d'
CHECKPOINT = ROOT / 'artifacts/dinov2_pv_canonical/checkpoint'
OUT = ROOT / 'artifacts/dinov2_pv_canonical'
DOCS = ROOT / 'docs/experiment_results/dinov2_pv_canonical'
MANIFEST = ROOT / 'manifests/primary_split_manifest.csv'
COHORT = ROOT / 'docs/experiment_results/pv_v2_matched_semantic_dataset/matched_records.jsonl'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def check_manifest(rows, expected_count=8132):
    ids = [r['image_id'] for r in rows]
    if len(ids) != expected_count or len(set(ids)) != len(ids) or ids != sorted(ids):
        raise ValueError('PV manifest count, uniqueness, or ID ordering mismatch')
    if any(not i.startswith('plantvillage_') for i in ids) or any(len(r['sha256']) != 64 for r in rows):
        raise ValueError('Non-PV identity or invalid image hash')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--smoke', action='store_true')
    mode.add_argument('--full', action='store_true')
    parser.add_argument('--batch-size', type=int, default=8)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--device', choices=('cpu', 'mps'), default='cpu')
    args = parser.parse_args()
    if args.batch_size <= 0 or args.threads <= 0:
        raise ValueError('Invalid runtime parameters')
    import numpy as np
    import PIL
    from PIL import Image
    import torch
    import transformers
    import safetensors
    from transformers import AutoImageProcessor, Dinov2Model
    files = ['config.json', 'preprocessor_config.json', 'model.safetensors']
    file_hashes = {f: sha(CHECKPOINT/f) for f in files}
    if file_hashes['model.safetensors'] != WEIGHTS_SHA256 or sha(COHORT) != MATCHED_SHA256:
        raise ValueError('Checkpoint weights or matched cohort hash mismatch')
    generation = json.loads((ROOT/'docs/experiment_results/pv_v2_full_semantic_coverage/generation_manifest.json').read_text())
    if sha(MANIFEST) != generation['input_provenance']['pv_manifest_sha256']:
        raise ValueError('Frozen primary manifest hash mismatch')
    frozen = json.loads((CHECKPOINT/'checkpoint_provenance.json').read_text())
    if frozen['model'] != MODEL or frozen['revision'] != REVISION or frozen['file_sha256'] != file_hashes:
        raise ValueError('Pinned checkpoint provenance/hash mismatch')
    with MANIFEST.open(newline='') as f:
        rows = sorted((r for r in csv.DictReader(f) if r['dataset'] == 'plantvillage' and r['primary_included'].lower() == 'true'), key=lambda r: r['image_id'])
    check_manifest(rows)
    classes = sorted({r['canonical_label'] for r in rows})
    if len(classes) != 6:
        raise ValueError('Expected six PV classes')
    selected = rows[:3] if args.smoke else rows
    out = OUT / ('smoke.pt' if args.smoke else 'pv_cls_features.pt')
    meta = OUT / ('smoke_metadata.json' if args.smoke else 'pv_cls_metadata.json')
    if out.exists() or meta.exists():
        raise FileExistsError('Refusing overwrite')
    torch.manual_seed(0)
    torch.set_num_threads(args.threads)
    torch.use_deterministic_algorithms(True)
    processor = AutoImageProcessor.from_pretrained(CHECKPOINT, local_files_only=True, use_fast=False)
    model, loading = Dinov2Model.from_pretrained(CHECKPOINT, local_files_only=True, output_loading_info=True)
    if loading['missing_keys'] or loading.get('mismatched_keys') or loading.get('error_msgs'):
        raise ValueError('Incomplete model checkpoint')
    if model.config.hidden_size != 768 or model.config.patch_size != 14:
        raise ValueError('Unexpected model architecture')
    if args.device == 'mps' and not torch.backends.mps.is_available():
        raise RuntimeError('MPS requested but unavailable')
    model = model.to(device=args.device, dtype=torch.float32).eval()
    model.requires_grad_(False)
    proc = processor.to_dict()
    if proc['size'] != {'shortest_edge': 256} or proc['crop_size'] != {'height': 224, 'width': 224} or proc['resample'] != 3:
        raise ValueError('Unexpected image preprocessing configuration')
    if proc['image_mean'] != [0.485, 0.456, 0.406] or proc['image_std'] != [0.229, 0.224, 0.225] or not all(proc[k] for k in ('do_resize','do_center_crop','do_rescale','do_normalize','do_convert_rgb')):
        raise ValueError('Unexpected normalization or preprocessing flags')
    output, audit, first_pixels = [], [], None
    started = time.monotonic()
    with torch.inference_mode():
        for begin in range(0, len(selected), args.batch_size):
            batch = selected[begin:begin+args.batch_size]
            images = []
            for offset, r in enumerate(batch):
                path = (ROOT/r['relative_path']).resolve()
                if not path.is_relative_to((ROOT/'data/processed/tomato_plantvillage').resolve()):
                    raise ValueError('Non-PV image path')
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != r['sha256']:
                    raise ValueError('Image content changed: ' + r['image_id'])
                with Image.open(io.BytesIO(raw)) as im:
                    images.append(im.convert('RGB'))
                audit.append(dict(row_index=begin+offset, source_image_id=r['image_id'], image_path=r['relative_path'],
                                  image_sha256=r['sha256'], split=r['split'], class_name=r['canonical_label'],
                                  class_index=classes.index(r['canonical_label'])))
            pixels = processor(images=images, return_tensors='pt')['pixel_values'].to(device=args.device, dtype=torch.float32)
            if first_pixels is None:
                first_pixels = pixels.clone()
            result = model(pixel_values=pixels).last_hidden_state[:, 0, :].detach().cpu()
            if result.shape != (len(batch),768) or not torch.isfinite(result).all() or not (result.norm(dim=1)>0).all():
                raise ValueError('Invalid CLS vectors')
            output.append(result)
            if begin % 256 == 0:
                print('Encoded', begin+len(batch), '/', len(selected), flush=True)
    tensor = torch.cat(output)
    with torch.inference_mode():
        repeat = model(pixel_values=first_pixels).last_hidden_state[:, 0, :].detach().cpu()
    if not torch.equal(repeat, tensor[:len(repeat)]):
        raise ValueError('Fixed first batch did not repeat bitwise')
    elapsed = time.monotonic()-started
    if tensor.shape != (len(selected), 768) or tensor.dtype != torch.float32:
        raise ValueError('Unexpected tensor')
    match = [json.loads(line) for line in COHORT.read_text().splitlines()]
    index_by_id = {r['source_image_id']: r['row_index'] for r in audit}
    if len(audit) != len(index_by_id) or len({r['row_index'] for r in audit}) != len(audit):
        raise ValueError('Duplicate metadata')
    matched_indices = [index_by_id[r['source_image_id']] for r in match] if args.full else []
    if args.full and (len(matched_indices) != 8096 or len(set(matched_indices)) != 8096):
        raise ValueError('Matched IDs not one-to-one')
    if args.full:
        for r, i in zip(match, matched_indices):
            a = audit[i]
            if (a['split'], a['class_name'], a['class_index'], a['image_sha256']) != (r['split'], r['class'], r['class_index'], r['image_sha256']):
                raise ValueError('Matched image identity or label mismatch')
    code_hash=sha(Path(__file__))
    result = dict(model=MODEL, revision=REVISION, checkpoint_files_sha256=file_hashes, architecture='DINOv2 ViT-B/14',
        representation='last_hidden_state[:, 0, :] CLS; no additional normalization', preprocessing=proc,
        extra_image_transform='PIL Image.open from hash-verified bytes, convert RGB; no EXIF transpose',
        extraction_code_sha256=code_hash, manifest_sha256=sha(MANIFEST), matched_dataset_sha256=sha(COHORT),
        mode='smoke' if args.smoke else 'full', source_only=True, ordering='lexicographic source_image_id',
        rows=audit, matched_row_indices=matched_indices, shape=list(tensor.shape), dtype=str(tensor.dtype),
        finite=True, nonzero=True, seed=0, deterministic_algorithms=True, device=args.device, threads=args.threads,
        repeated_first_batch_exact=True, repeated_first_batch_size=len(repeat),
        batch_size=args.batch_size, python_version=__import__('platform').python_version(), torch_version=str(torch.__version__),
        transformers_version=transformers.__version__, numpy_version=np.__version__, pillow_version=PIL.__version__,
        safetensors_version=safetensors.__version__, elapsed_seconds=elapsed)
    OUT.mkdir(parents=True, exist_ok=True)
    with out.open('xb') as handle:
        torch.save({'features':tensor, 'metadata':result}, handle)
    result['tensor_file_sha256'] = sha(out)
    with meta.open('x') as handle:
        json.dump(result,handle,indent=2,allow_nan=False); handle.write('\n')
    print(json.dumps({k:result[k] for k in ('shape','dtype','tensor_file_sha256','elapsed_seconds')},indent=2))


if __name__ == '__main__':
    main()
