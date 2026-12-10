"""Coverage-gated first teacher baseline: offline preflight, no API calls.

Current repository coverage blocks training. This script deliberately implements
only the mandatory gate, not an untested training path. Once coverage is complete,
it still stops for implementation/review of the planned matched training run.
Run: python3 -B scripts/train_dino_v2_siglip_fusion_teacher.py
"""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from siglip_text_encoding import ENCODING_RULE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/experiment_results/dino_v2_siglip_fusion_teacher/summary.json'
MANIFEST = ROOT / 'manifests/primary_split_manifest.csv'
META = ROOT / 'artifacts/dinov2_raw/metadata.csv'
CLS = ROOT / 'artifacts/dinov2_raw/cls_features.pt'
PROMPT = ROOT / 'data/pv_vlm_description_prompt_structured.txt'
SOURCES = [ROOT / 'docs/experiment_results' / path for path in (
    'pv_vlm_description_structured_pilot/descriptions.jsonl',
    'pv_vlm_semantic_confirmation/descriptions_v2.jsonl',
    'pv_vlm_v2_v4_confirmation2/v2_descriptions.jsonl',
)]
TOTALS = {'train': 5692, 'validation': 1221, 'test': 1219}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pv_rows(path):
    # Shared manifest/cache metadata contain other datasets. Filter immediately;
    # never inspect their IDs, labels or metrics. No feature tensor is opened.
    with path.open(newline='') as handle:
        return [(index, row) for index, row in enumerate(csv.DictReader(handle))
                if row['dataset'] == 'plantvillage']


def main():
    manifest = [r for _, r in pv_rows(MANIFEST) if r['primary_included'].lower() == 'true']
    assert Counter(r['split'] for r in manifest) == Counter(TOTALS)
    by_id = {r['image_id']: r for r in manifest}
    assert len(by_id) == len(manifest) == 8132
    classes = sorted({r['canonical_label'] for r in manifest})
    assert len(classes) == 6
    # Fail on any identity/hash leakage across frozen source splits.
    for key in ('image_id', 'sha256'):
        groups = defaultdict(set)
        for r in manifest:
            assert r[key]
            groups[r[key]].add(r['split'])
        assert all(len(splits) == 1 for splits in groups.values()), key
    pv_meta = pv_rows(META)
    feature_rows = {r['image_id']: (index, r) for index, r in pv_meta}
    assert len(feature_rows) == len(pv_meta) == len(by_id)
    assert set(feature_rows) == set(by_id)
    for image_id, row in by_id.items():
        _, cached = feature_rows[image_id]
        assert cached['split'] == row['split'] and cached['canonical_label'] == row['canonical_label']
        assert int(cached['label']) == classes.index(row['canonical_label'])
    prompt_hash = sha(PROMPT)
    seen, usable = defaultdict(list), defaultdict(list)
    source_reports, alignment, invalid = [], [], []
    for path in SOURCES:
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        local_ids = set()
        local_counts = Counter()
        for row in rows:
            image_id = row['source_image_id']
            assert image_id in by_id, (path, image_id)
            assert image_id not in local_ids, (path, 'duplicate source identity')
            local_ids.add(image_id)
            manifest_row = by_id[image_id]
            assert row['hidden_ground_truth_class'] == manifest_row['canonical_label']
            record_hash = row.get('prompt_sha256') or row['protocol']['prompts']['v2']['sha256']
            assert record_hash == prompt_hash
            text = row.get('fields', {}).get('overall_summary')
            has_text = isinstance(text, str) and bool(text.strip())
            valid = has_text and all(row.get(k) is True for k in ('completed', 'parse_valid', 'validation_pass'))
            valid = valid and row.get('leakage') is False and not row.get('errors')
            source = str(path.relative_to(ROOT))
            if has_text:
                seen[image_id].append(source)
                local_counts['nonempty_summary'] += 1
            if valid:
                usable[image_id].append((source, text))
                local_counts['valid_summary'] += 1
            else:
                invalid.append(dict(image_id=row['image_id'], source_image_id=image_id, source=source,
                                    split=manifest_row['split'], errors=row.get('errors', []),
                                    completed=row.get('completed'), parse_valid=row.get('parse_valid'),
                                    validation_pass=row.get('validation_pass'), has_summary=has_text))
            alignment.append(dict(source=source, semantic_image_id=row['image_id'], source_image_id=image_id,
                                  split=manifest_row['split'], dino_metadata_row_index=feature_rows[image_id][0],
                                  text_available=has_text, frozen_validation_pass=valid))
        source_reports.append(dict(path=str(path.relative_to(ROOT)), sha256=sha(path), record_count=len(rows),
                                   counts=dict(local_counts), split_counts=dict(Counter(by_id[i]['split'] for i in local_ids))))
    duplicates = {i: sources for i, sources in seen.items() if len(sources) > 1}
    conflicts = [i for i, entries in usable.items() if len({text for _, text in entries}) > 1]
    coverage = []
    for split, total in TOTALS.items():
        raw_count = sum(by_id[i]['split'] == split for i in seen)
        valid_count = sum(by_id[i]['split'] == split for i in usable)
        coverage.append(dict(split=split, total_images=total, v2_text_available=raw_count,
                             v2_valid_semantic_available=valid_count, coverage_percent=100*valid_count/total,
                             missing_valid_semantics=total-valid_count))
    sufficient = all(r['missing_valid_semantics'] == 0 for r in coverage) and not conflicts
    report = dict(
        experiment_id='dino_v2_siglip_fusion_teacher_v1', experiment_date='2026-12-01',
        status='blocked_insufficient_v2_semantic_coverage' if not sufficient else 'preflight_complete_training_not_implemented',
        training_performed=False, inference_performed=False,
        semantic_coverage_preflight=dict(coverage=coverage, sources=source_reports, invalid_records=invalid,
            raw_unique_summary_count=len(seen), valid_unique_summary_count=len(usable),
            duplicate_source_ids=duplicates, conflicting_valid_summary_ids=conflicts,
            sufficient_for_full_split_training=sufficient),
        feature_provenance=dict(
            manifest=dict(path=str(MANIFEST.relative_to(ROOT)), sha256=sha(MANIFEST)),
            pv_metadata=dict(path=str(META.relative_to(ROOT)),
                filtered_pv_rows_sha256=hashlib.sha256(json.dumps(pv_meta, sort_keys=True).encode()).hexdigest()),
            visual=dict(encoder='DINOv2 ViT-B/14', representation='CLS', expected_dimension=768,
                path=str(CLS.relative_to(ROOT)), cache_exists=CLS.is_file(),
                tensor_loaded=False, tensor_shape_finiteness_and_row_content_verified=False,
                note='Shared tensor is not loaded: stop at coverage gate; alignment verified against indexed PV cache metadata only.'),
            semantic=dict(encoder='google/siglip-base-patch16-224', expected_dimension=768,
                field='overall_summary', encoding_rule=ENCODING_RULE,
                helper_path='scripts/siglip_text_encoding.py', helper_sha256=sha(ROOT/'scripts/siglip_text_encoding.py'),
                prompt_path=str(PROMPT.relative_to(ROOT)), prompt_sha256=prompt_hash,
                embeddings_loaded_or_encoded=False)),
        alignment_checks=dict(pv_manifest_count=8132, pv_cached_metadata_count=len(pv_meta),
            six_classes=True, class_order=classes, exact_pv_id_sets_match=True,
            cached_labels_and_splits_match=True, source_split_id_and_sha256_overlap=False,
            semantic_source_ids_labels_and_prompt_hash_match=True, records=alignment),
        planned_architectures=dict(status='specified_only_not_instantiated',
            visual_only='Frozen DINO CLS 768 -> Linear(768,6) matched linear probe.',
            semantic_only='Frozen SigLIP V2 overall_summary 768 -> Linear(768,6) matched linear probe.',
            fusion_teacher='Each frozen 768D branch: Linear(768,256), LayerNorm, GELU; concatenate to 512; Linear(512,256), GELU, Dropout, Linear(256,6).'),
        training_protocol=dict(status='not_executed_hyperparameters_not_selected', seeds=[42,0,1],
            model_selection='PV validation Macro-F1 only; evaluate PV test once after selection per model/seed.',
            optimizer=None, learning_rate=None, batch_size=None, epochs=None, early_stopping=None,
            weight_decay=None, dropout=None, initialization=None,
            aggregation='mean and sample standard deviation ddof=1',
            historical_visual_result_used=False,
            note='Do not compare an old probe until training/feature protocol comparability is established.'),
        per_seed_results=None, aggregated_results=None, per_class_recall_deltas=None,
        paired_complementarity_counts=None,
        next_required_actions=[
            'Obtain separately authorized, budgeted V2 data completion under the unchanged prompt/model and frozen PV membership; no API generation in this task.',
            'Resolve five existing V2 validation failures explicitly; do not silently admit or overwrite failed records.',
            'Generate missing train/validation/test summaries tied to stable source IDs; retain hashes and validation evidence.',
            'Encode approved summaries using the frozen lossless SigLIP helper; validate 768D finite/unit-norm vectors and exact ID alignment.',
            'Only after full coverage, validate cached CLS tensor dimensions/finite PV rows and implement/run the matched three-seed baseline protocol.'
        ],
        limitations=[
            'Preflight only; no source-classification, complementarity, significance, field-robustness or domain-gap result.',
            'Existing development/confirmation texts are exclusively train-side and cannot substitute for validation/test coverage.',
            'Nonempty but validation-failed summaries are counted separately and excluded from admissible coverage.',
            'Semantic coverage means valid text availability, not verified ready-to-train embeddings.',
            'Alignment is to cached metadata row indices; tensor shape, numeric integrity and encoder provenance still need verification after coverage is complete.',
            'No PlantDoc images, labels, tensors or metrics are used; shared CSVs are filtered immediately to PlantVillage.',
            'Training architectures are specifications only; training code and hyperparameters are intentionally deferred at the mandatory gate.'
        ], script_sha256=sha(Path(__file__)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    print('split | total images | valid V2 semantic available | coverage % | raw text | missing valid')
    for row in coverage:
        print(f"{row['split']} | {row['total_images']} | {row['v2_valid_semantic_available']} | {row['coverage_percent']:.4f} | {row['v2_text_available']} | {row['missing_valid_semantics']}")
    print('Status:', report['status'])
    print('Alignment PASS: exact PV ID sets, labels, splits, class indices and semantic prompt hashes; tensor not loaded.')
    print('Duplicate source IDs:', len(duplicates), 'conflicting valid summaries:', len(conflicts))
    print('Invalid records:', json.dumps(invalid))
    print('No inference, API requests, encoding or training performed.')
    print('Saved:', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
