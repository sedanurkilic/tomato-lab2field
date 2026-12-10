"""Reconstruct the frozen matched PV cohort offline; never executes production."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import run_pv_v2_full_semantic_coverage as coverage
import train_dino_v2_siglip_fusion_teacher as preflight

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/experiment_results/pv_v2_matched_semantic_dataset'
EXPECTED = {'manifest': 'cbb5f3b137e3ec37382e4b014f35fd373d319aab584084dac120455a560c19be',
            'journal': 'a6c7fb293ddb521afc17df4612a9d8f5387fd54f3d17967ac895f2196ee2c368',
            'summary': '6308e72c3d443762b2f6d84a837913a1da731359ccdffad79b081f3a3184efe5'}


def check_partition(universe, included, excluded):
    a, b = set(included), set(excluded)
    if len(a) != len(included) or len(b) != len(excluded) or a & b or a | b != universe:
        raise ValueError('Duplicate, overlapping or incomplete cohort partition')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path, rows):
    data = ''.join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n' for row in rows)
    path.write_text(data, encoding='utf-8')


def main():
    for name, path in [('manifest', coverage.MANIFEST), ('journal', coverage.ATTEMPTS), ('summary', coverage.SUMMARY)]:
        if sha(path) != EXPECTED[name]:
            raise ValueError('Frozen checkpoint hash mismatch: ' + name)
    frozen = json.loads(coverage.MANIFEST.read_text())
    rebuilt, by_id, _ = coverage.build_manifest()
    if rebuilt != frozen:
        raise ValueError('Reconstructed manifest differs from frozen manifest')
    events = coverage.read_events(coverage.ATTEMPTS)
    state = coverage.replay(events, frozen)
    valid, blocked, exhausted, pending = coverage.inspect_state(state)
    if blocked or pending or coverage.first_request_eligible(frozen, state) is not None:
        raise ValueError('Unexpected unresolved journal state')
    meta = {r['image_id']: (i, r) for i, r in preflight.pv_rows(preflight.META)}
    historical = {}
    for item in frozen['reused_valid_records']:
        path = ROOT / item['source']
        # Source hash and every historical validation were verified by build_manifest.
        if item['source'] not in historical:
            historical[item['source']] = {r['source_image_id']: r for r in map(json.loads, path.read_text().splitlines()) if r}
    included, excluded = [], []
    reused = {r['source_image_id']: r for r in frozen['reused_valid_records']}
    queue = {r['source_image_id']: r for r in frozen['queue']}
    for image_id in sorted(by_id):
        row = by_id[image_id]
        idx, m = meta[image_id]
        base = dict(source_image_id=image_id, split=row['split'], **{'class': row['canonical_label']},
                    class_index=int(m['label']), image_path=row['relative_path'], image_sha256=row['sha256'],
                    dino_metadata_row_index=idx)
        if image_id in reused:
            entry = reused[image_id]
            record = historical[entry['source']][image_id]
            text = record['fields']['overall_summary']
            provenance = dict(category='historical_valid', path=entry['source'], source_sha256=sha(ROOT / entry['source']), record_id=entry['record_id'])
        else:
            q = queue[image_id]
            attempts = state[image_id]
            last = attempts[-1] if attempts else {}
            if 'validation' in last and last['validation']['validation_pass']:
                text = last['validation']['fields']['overall_summary']
                provenance = dict(category='production_valid', path=str(coverage.ATTEMPTS.relative_to(ROOT)),
                                  journal_sha256=EXPECTED['journal'], production_id=q['production_id'], attempt=len(attempts),
                                  response_event_sha256=coverage.hash_json(last['response']),
                                  reservation_sha256=coverage.hash_json(last['reserved']),
                                  execution_provenance_sha256=last['reserved']['execution_provenance_sha256'])
            else:
                if image_id in exhausted:
                    errors = [a['validation']['errors'] for a in attempts]
                    if errors != [['over_150_words']] * 3:
                        raise ValueError('Unexpected exhausted validation reasons')
                    category, reason = 'exhausted', 'Three completed exact-snapshot attempts failed validation: over_150_words.'
                elif 'quarantine_unknown' in last:
                    category, reason = 'connection_error_quarantine', 'APIConnectionError with null HTTP status; remote outcome unknown; automatic resend prohibited.'
                elif 'quarantine_manual_interruption' in last:
                    category, reason = 'manual_interruption_quarantine', 'manual_client_interruption_after_reservation; remote outcome unknown; automatic resend prohibited.'
                elif 'terminal_nonretryable' in last:
                    category, reason = 'terminal_http_500', 'InternalServerError HTTP 500; explicit_http_500_nonretryable_under_frozen_policy.'
                else:
                    raise ValueError('Unclassified exclusion: ' + image_id)
                excluded.append(dict(**base, production_id=q['production_id'], exclusion_category=category, exact_reason=reason,
                                     attempts=len(attempts), reservation_sha256=coverage.hash_json(last['reserved'])))
                continue
        if not isinstance(text, str) or not text.strip():
            raise ValueError('Missing validated summary: ' + image_id)
        included.append(dict(**base, overall_summary=text, semantic_provenance=provenance))
    check_partition(set(by_id), [r['source_image_id'] for r in included], [r['source_image_id'] for r in excluded])
    if len(included) != 8096 or len(excluded) != 36 or len(valid) != 7891 or len(reused) != 205:
        raise ValueError('Unexpected cohort counts')
    cats = Counter(r['exclusion_category'] for r in excluded)
    if cats != Counter(exhausted=33, connection_error_quarantine=1, manual_interruption_quarantine=1, terminal_http_500=1):
        raise ValueError('Unexpected exclusion categories')
    summary = json.loads(coverage.SUMMARY.read_text())
    expected_excluded = set().union(*(set(summary[k]) for k in ('exhausted_unresolved_ids', 'quarantined_unknown_ids', 'quarantined_manual_interruption_ids', 'terminal_nonretryable_ids')))
    if expected_excluded != {r['source_image_id'] for r in excluded}:
        raise ValueError('Journal and coverage summary exclusions differ')
    OUT.mkdir(parents=True, exist_ok=True)
    write_jsonl(OUT/'matched_records.jsonl', included)
    write_jsonl(OUT/'excluded_records.jsonl', excluded)
    distribution = {split: {cls: sum(r['split'] == split and r['class'] == cls for r in excluded) for cls in frozen['class_order']} for split in preflight.TOTALS}
    report = dict(protocol_sha256=frozen['protocol_sha256'], checkpoint_sha256=EXPECTED, included=len(included), excluded=len(excluded),
                  historical_valid=len(reused), production_valid=len(valid), excluded_by_category=dict(cats),
                  excluded_by_split_class=distribution, excluded_by_split=dict(Counter(r['split'] for r in excluded)),
                  included_by_split=dict(Counter(r['split'] for r in included)), class_order=frozen['class_order'],
                  matched_records_sha256=sha(OUT/'matched_records.jsonl'), excluded_records_sha256=sha(OUT/'excluded_records.jsonl'),
                  ordering='lexicographic source_image_id', dino_alignment='PV metadata only; tensor integrity not yet verified',
                  limitations=['Missingness is not assumed random.', 'Validation is not independent visual grounding.'])
    (OUT/'summary.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
