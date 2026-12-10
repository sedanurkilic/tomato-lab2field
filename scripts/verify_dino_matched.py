"""Audit cached DINO CLS against frozen PV cohort; no model training or target feature inspection."""
import csv
import hashlib
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/experiment_results/pv_v2_matched_semantic_dataset'
CLS = ROOT / 'artifacts/dinov2_raw/cls_features.pt'
META = ROOT / 'artifacts/dinov2_raw/metadata.csv'
SEM = ROOT / 'artifacts/pv_v2_matched_semantic_dataset/siglip_embeddings.pt'
OUT = DATA / 'dino_cls_verification_summary.json'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verify_matched_metadata(rows, metadata):
    indices = [r['dino_metadata_row_index'] for r in rows]
    ids = [r['source_image_id'] for r in rows]
    if len(set(indices)) != len(indices) or len(set(ids)) != len(ids):
        raise ValueError('Duplicate matched source ID or DINO row index')
    for r in rows:
        m = metadata[r['dino_metadata_row_index']]
        if (m['dataset'], m['image_id'], m['split'], m['canonical_label'], int(m['label'])) != (
                'plantvillage', r['source_image_id'], r['split'], r['class'], r['class_index']):
            raise ValueError('Matched DINO metadata mismatch: ' + r['source_image_id'])


def main():
    import torch
    matched_path = DATA / 'matched_records.jsonl'
    excluded_path = DATA / 'excluded_records.jsonl'
    cohort = json.loads((DATA/'summary.json').read_text())
    if sha(matched_path) != cohort['matched_records_sha256'] or sha(excluded_path) != cohort['excluded_records_sha256']:
        raise ValueError('Frozen matched cohort hash mismatch')
    if sha(SEM) != '36729f33302de7267e3cf2cf7a2fc21df2ebc99d6c250f9eca6127d5fa59e2c2':
        raise ValueError('Frozen semantic artifact hash mismatch')
    rows = [json.loads(line) for line in matched_path.read_text().splitlines()]
    excluded = [json.loads(line) for line in excluded_path.read_text().splitlines()]
    ids = [r['source_image_id'] for r in rows]
    if len(ids) != 8096 or ids != sorted(ids) or len(set(ids)) != 8096:
        raise ValueError('Unexpected matched ID order or count')
    xids = [r['source_image_id'] for r in excluded]
    if len(xids) != 36 or len(set(xids)) != 36 or set(ids) & set(xids):
        raise ValueError('Invalid excluded set')
    metadata = {}
    metadata_count = 0
    with META.open(newline='') as handle:
        for index, r in enumerate(csv.DictReader(handle)):
            metadata_count += 1
            if r['dataset'] == 'plantvillage':
                metadata[index] = r
    pv_ids = [r['image_id'] for r in metadata.values()]
    if len(pv_ids) != 8132 or len(set(pv_ids)) != 8132 or set(pv_ids) != set(ids) | set(xids):
        raise ValueError('PV metadata IDs differ from frozen partition')
    verify_matched_metadata(rows, metadata)
    sem = torch.load(SEM, map_location='cpu', weights_only=True)
    if sem['metadata']['row_to_source_image_id'] != ids or tuple(sem['embeddings'].shape) != (8096,768):
        raise ValueError('Semantic artifact row alignment mismatch')
    visual = torch.load(CLS, map_location='cpu', weights_only=True)
    if not isinstance(visual, torch.Tensor) or tuple(visual.shape) != (8735,768) or visual.dtype != torch.float32 or metadata_count != visual.shape[0]:
        raise ValueError('CLS tensor shape/dtype/metadata mismatch')
    # Only PV feature values are examined. Other domain values are not used.
    pv_indices = list(metadata)
    pv = visual[torch.tensor(pv_indices)]
    finite = bool(torch.isfinite(pv).all())
    norms = pv.norm(dim=1)
    nonzero = bool((norms > 0).all())
    if not finite or not nonzero:
        raise ValueError('Nonfinite or zero PV feature row')
    matched_indices = [r['dino_metadata_row_index'] for r in rows]
    selected = visual[torch.tensor(matched_indices)]
    if not torch.isfinite(selected).all() or not (selected.norm(dim=1) > 0).all():
        raise ValueError('Invalid matched visual row')
    duplicate_pv_features = len(pv_indices) - torch.unique(pv, dim=0).shape[0]
    image_hashes = {}
    with (ROOT/'manifests/primary_split_manifest.csv').open(newline='') as handle:
        for record in csv.DictReader(handle):
            if record['dataset'] == 'plantvillage' and record['primary_included'].lower() == 'true':
                image_hashes[record['image_id']] = record['sha256']
    groups = defaultdict(list)
    for i, record in metadata.items():
        groups[hashlib.sha256(visual[i].numpy().tobytes()).digest()].append(record)
    duplicates = [group for group in groups.values() if len(group) > 1]
    duplicates_match_source_hash = all(len({image_hashes[r['image_id']] for r in group}) == 1 for group in duplicates)
    duplicates_same_split_class = all(len({(r['split'], r['canonical_label']) for r in group}) == 1 for group in duplicates)
    index_hash = hashlib.sha256(b''.join(struct.pack('<Q', i) for i in matched_indices)).hexdigest()
    result = dict(status='pass_with_concerns', dino_artifact='artifacts/dinov2_raw/cls_features.pt', dino_sha256=sha(CLS),
        metadata_path='artifacts/dinov2_raw/metadata.csv', metadata_sha256=sha(META), shape=list(visual.shape), dtype=str(visual.dtype),
        metadata_rows=metadata_count, visual_representation='CLS (as named and described by historical records), not GAP or multi-agent attention',
        reported_encoder='Frozen DINOv2 ViT-B/14', architecture='Vision Transformer base, patch size 14, reported 768-dimensional CLS',
        pretrained_checkpoint_source='Not established in available original extraction records', revision='Not established',
        image_preprocessing='Not established', input_resolution='Not established', image_normalization='Not established',
        extraction_order='Metadata row order is the documented consumer contract; original extractor and row-to-image cryptographic binding not found',
        matched_selection='Index original CLS tensor by dino_metadata_row_index in lexicographic matched_records.jsonl source_image_id order for both A and C',
        matched_index_encoding='SHA-256 of ordered unsigned 64-bit little-endian row indices', matched_index_sha256=index_hash,
        semantic_artifact_sha256=sha(SEM), matched_dataset_sha256=sha(matched_path), excluded_dataset_sha256=sha(excluded_path),
        pv_metadata_rows=len(metadata), pv_unique_ids=len(set(pv_ids)), matched_rows=len(rows), excluded_rows=len(xids),
        matched_split_counts=dict(Counter(r['split'] for r in rows)), duplicate_matched_ids=0, duplicate_matched_indices=0,
        duplicate_pv_metadata_ids=0, duplicate_pv_feature_rows=int(duplicate_pv_features),
        duplicate_pv_feature_groups=len(duplicates), duplicate_groups_same_manifest_image_sha256=duplicates_match_source_hash,
        duplicate_groups_same_split_class=duplicates_same_split_class,
        pv_feature_finite=finite, pv_feature_nonzero=nonzero, matched_features_finite=True, matched_features_nonzero=True,
        pv_norm_min=float(norms.min()), pv_norm_max=float(norms.max()),
        semantic_id_order_exact=True, matched_split_class_index_metadata_exact=True, excluded_id_overlap=0,
        target_feature_values_inspected=False, all_tensor_finite_nonzero_checked=False,
        limitations=['Original feature-generation code, actual checkpoint/weights, revision, preprocessing and extraction runtime are not available in the inspected project.',
        'Tensor and metadata hashes establish current file identity only, not original provenance or row-to-image binding.',
        'PV numeric checks do not verify non-PV feature values; complete shared-tensor finite/nonzero status is unverified.',
        'No independent source-image feature recomputation is possible without the actual extraction protocol and checkpoint.',
        'A/B/C scientific comparisons remain conditional on resolving or explicitly accepting these provenance limitations.'])
    OUT.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
