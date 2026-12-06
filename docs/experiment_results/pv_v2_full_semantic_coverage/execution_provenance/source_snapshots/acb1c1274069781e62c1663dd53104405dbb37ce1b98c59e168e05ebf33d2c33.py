"""Frozen V2 production coverage, default offline dry run.

python3 -B scripts/run_pv_v2_full_semantic_coverage.py
Generation requires --execute; never invoke it for preparation/review. An
ambiguous in-flight request blocks automatic replay: exactly-once remote effects
cannot be guaranteed across a network crash. No inference in default mode.
"""
import argparse
import base64
import fcntl
import hashlib
import importlib.metadata
import json
import os
import platform
import time
from collections import Counter, defaultdict
from pathlib import Path

import run_pv_vlm_description_structured_pilot as v2
import train_dino_v2_siglip_fusion_teacher as preflight

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/experiment_results/pv_v2_full_semantic_coverage'
MANIFEST = OUT / 'generation_manifest.json'
SUMMARY = OUT / 'coverage_summary.json'
ATTEMPTS = OUT / 'attempts.jsonl'  # Created only by explicit execution.
PROMPT_HASH = '4a5150a8b66d27b132a0be35816b9fcf15592531fb552538886312fbd770935c'
HISTORICAL_MODEL = 'gpt-4.1-mini'
SNAPSHOT = 'gpt-4.1-mini-2025-04-14'
MAX_ATTEMPTS = 3
MODEL_DOC = 'https://developers.openai.com/api/docs/models/gpt-4.1-mini'
# Historical script identity recorded in the frozen production manifest. The
# record-limit CLI is an operational change, not a new generation protocol.
FROZEN_SCRIPT_HASH = '7cf33b01c5fd690e97da68734bf1c00c2c437408ea022db6a2d56a43fa5d369d'
# No historical production reservations exist in the recorded research log.
# Only independently verified historical event hashes may be added here.
VERIFIED_LEGACY_RESERVATION_HASHES = frozenset()
RESERVATION_SCHEMA_VERSION = 1


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def hash_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('w') as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())
    temporary.replace(path)
    sync_directory(path.parent)


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def verify_source_snapshot(provenance):
    digest = provenance.get('current_runner_sha256')
    require(isinstance(digest, str) and len(digest) == 64
            and all(c in '0123456789abcdef' for c in digest)
            and provenance.get('source_snapshot_sha256') == digest,
            'Invalid source snapshot identity.')
    path = ATTEMPTS.parent / 'execution_provenance' / 'source_snapshots' / (digest + '.py')
    try:
        source = path.read_bytes()
    except OSError as exc:
        raise RuntimeError('Missing or unreadable source snapshot.') from exc
    require(hashlib.sha256(source).hexdigest() == digest, 'Source snapshot hash mismatch.')


def check_dependencies():
    # The historical validator catches schema exceptions internally. Check its
    # Pydantic API first so a missing dependency cannot look like bad model text.
    from pydantic import ConfigDict, create_model
    require(hasattr(create_model('V2DependencyCheck', __config__=ConfigDict(strict=True)), 'model_validate'),
            'Historical validator requires Pydantic v2.')


def build_manifest():
    check_dependencies()
    require(preflight.sha(v2.PROMPT) == PROMPT_HASH, 'Frozen V2 prompt hash mismatch.')
    configured = os.environ.get('OPENAI_MODEL', HISTORICAL_MODEL).strip()
    require(configured in (HISTORICAL_MODEL, SNAPSHOT), 'OPENAI_MODEL differs from historical model; no substitution allowed.')
    rows = [r for _, r in preflight.pv_rows(preflight.MANIFEST) if r['primary_included'].lower() == 'true']
    require(Counter(r['split'] for r in rows) == Counter(preflight.TOTALS), 'PV split totals changed.')
    by_id = {r['image_id']: r for r in rows}
    require(len(rows) == len(by_id) == 8132, 'PV source identity duplication.')
    classes = sorted({r['canonical_label'] for r in rows})
    require(len(classes) == 6, 'Expected six classes.')
    content_splits = defaultdict(set)
    for row in rows:
        content_splits[row['sha256']].add(row['split'])
        path = (ROOT / row['relative_path']).resolve()
        require(path.is_relative_to((ROOT/'data/processed/tomato_plantvillage').resolve()), 'Non-PV image path.')
        require(path.is_file(), 'Missing PV image: ' + row['image_id'])
    require(all(len(s) == 1 for s in content_splits.values()), 'PV content hash overlaps splits.')
    metadata = preflight.pv_rows(preflight.META)
    cached = {r['image_id']: (index, r) for index, r in metadata}
    require(len(cached) == len(metadata) == len(by_id) and set(cached) == set(by_id), 'DINO PV identity mismatch.')
    for image_id, row in by_id.items():
        other = cached[image_id][1]
        require((other['split'], other['canonical_label'], int(other['label'])) ==
                (row['split'], row['canonical_label'], classes.index(row['canonical_label'])), 'DINO label/split mismatch.')
    require(preflight.CLS.is_file(), 'DINO CLS cache missing.')
    existing, source_reports = {}, []
    for source in preflight.SOURCES:
        records = [json.loads(line) for line in source.read_text().splitlines() if line.strip()]
        valid_count = 0
        for record in records:
            image_id = record['source_image_id']
            require(image_id in by_id and image_id not in existing, 'Unknown or duplicate V2 source identity.')
            require(record['hidden_ground_truth_class'] == by_id[image_id]['canonical_label'], 'V2 label mismatch.')
            prompt_hash = record.get('prompt_sha256') or record['protocol']['prompts']['v2']['sha256']
            require(prompt_hash == PROMPT_HASH, 'Historical V2 prompt mismatch.')
            require(record.get('model') == HISTORICAL_MODEL and record.get('model_version') == SNAPSHOT,
                    'Historical V2 model identity mismatch.')
            validation = v2.parse_and_validate(record['raw_response'])
            for key in ('parse_valid', 'validation_pass', 'total_word_count', 'leakage', 'errors', 'fields'):
                require(validation[key] == record[key], 'Historical validation replay differs: '+image_id+' '+key)
            valid = record['completed'] is True and validation['validation_pass']
            if not valid:
                require(record['completed'] is True and validation['errors'] == ['over_150_words'],
                        'Unexpected historical failure; review before queue construction.')
            valid_count += int(valid)
            existing[image_id] = dict(valid=valid, source=str(source.relative_to(ROOT)),
                                     record_id=record['image_id'], errors=validation['errors'])
        source_reports.append(dict(path=str(source.relative_to(ROOT)), sha256=preflight.sha(source),
                                   records=len(records), valid=valid_count))
    queue = []
    # Split order is frozen, IDs sorted within split. Neutral numbers reveal no class.
    for split in preflight.TOTALS:
        for row in sorted((r for r in rows if r['split'] == split), key=lambda r:r['image_id']):
            previous = existing.get(row['image_id'])
            if previous and previous['valid']:
                continue
            queue.append(dict(production_id=f'pv_v2_prod_{len(queue)+1:05d}', source_image_id=row['image_id'],
                split=split, hidden_ground_truth_class=row['canonical_label'], image_path=row['relative_path'],
                image_sha256=row['sha256'], dino_metadata_row_index=cached[row['image_id']][0],
                previous_semantic_status='frozen_word_limit_failure' if previous else 'no_record',
                reason_for_generation='previous_validation_failure' if previous else 'missing',
                previous_record=previous))
    policy = dict(prompt_path=str(v2.PROMPT.relative_to(ROOT)), prompt_sha256=PROMPT_HASH,
        historical_model_alias=HISTORICAL_MODEL, historical_observed_model=SNAPSHOT,
        requested_model=SNAPSHOT, temperature=0, store=False, schema=v2.SCHEMA,
        schema_name=v2.SCHEMA_NAME, schema_version=v2.SCHEMA_VERSION, selected_field='overall_summary',
        combined_word_limit=150, max_total_production_attempts_per_image=MAX_ATTEMPTS,
        retry='Only completed, exact-snapshot responses failing frozen validation; no transport/incomplete/model-mismatch retry.',
        validator_script_sha256=preflight.sha(Path(v2.__file__)),
        validator_leakage_dependency_sha256=preflight.sha(ROOT/'scripts/run_pv_vlm_description_pilot.py'),
        queue_order='train, validation, test; lexical source_image_id within each split; neutral sequential IDs',
        request_content='Unchanged prompt, neutral production ID, cleaned image bytes only; no labels or image paths.',
        execution_sdk_retries=0, journal_version=1)
    inputs = dict(pv_manifest_sha256=preflight.sha(preflight.MANIFEST),
                  pv_dino_metadata_sha256=hash_json(metadata), semantic_sources=source_reports)
    value = dict(experiment_id='pv_v2_full_semantic_coverage_v1', policy=policy, input_provenance=inputs,
                 class_order=classes, queue=queue, reused_valid_records=[dict(source_image_id=i, **r)
                    for i, r in sorted(existing.items()) if r['valid']],
                 checks=dict(pv_split_totals=preflight.TOTALS, pv_images_exist=8132,
                    unique_source_ids=True, no_source_split_overlap=True, no_content_hash_split_overlap=True,
                    dino_metadata_alignment=True, historical_validator_replay=True,
                    plantdoc_excluded=True, feature_tensors_opened=False),
                 script_sha256=FROZEN_SCRIPT_HASH)
    value['protocol_sha256'] = hash_json(value)
    return value, by_id, existing


def read_events(path):
    if not path.exists():
        return []
    raw = path.read_bytes()
    require(not raw or raw.endswith(b'\n'), 'Torn journal tail: reconcile manually; refusing automatic replay.')
    return [json.loads(line) for line in raw.splitlines()]


def append_event(path, event):
    # Exclusive run lock protects all appenders. fsync before any next remote call.
    with path.open('ab') as handle:
        handle.write((json.dumps(event, ensure_ascii=False, allow_nan=False)+'\n').encode())
        handle.flush()
        os.fsync(handle.fileno())
    sync_directory(path.parent)


def replay(events, manifest):
    """Reject impossible histories; never silently discard malformed events."""
    state = {q['source_image_id']: [] for q in manifest['queue']}
    rows = {q['source_image_id']: q for q in manifest['queue']}
    protocol = manifest['protocol_sha256']
    for event in events:
        require(event['protocol_sha256'] == protocol, 'Journal protocol mismatch.')
        require(event['source_image_id'] in state, 'Journal source not in frozen queue.')
        attempts = state[event['source_image_id']]
        kind, number = event['event'], event['attempt']
        if kind == 'reserved':
            if 'reservation_schema_version' not in event:
                require(hash_json(event) in VERIFIED_LEGACY_RESERVATION_HASHES,
                        'Unrecognized legacy reservation; manual verification required.')
            else:
                require(event['reservation_schema_version'] == RESERVATION_SCHEMA_VERSION,
                        'Unknown reservation schema version.')
                provenance = event.get('execution_provenance')
                digest = event.get('execution_provenance_sha256')
                required_fields = {'current_runner_sha256', 'source_snapshot_sha256',
                    'historical_manifest_runner_sha256', 'protocol_sha256', 'prompt_sha256',
                    'validator_sha256', 'requested_model', 'cli_execution_mode', 'max_records',
                    'first_selected_production_id', 'retry_policy', 'canary_limited',
                    'source_identity_relationship', 'byte_identical_to_historical'}
                require(isinstance(provenance, dict) and isinstance(digest, str)
                        and required_fields <= provenance.keys()
                        and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest)
                        and hash_json(provenance) == digest and provenance.get('protocol_sha256') == protocol,
                        'Invalid execution provenance on reservation.')
                path = ATTEMPTS.parent / 'execution_provenance' / (digest + '.json')
                try:
                    stored = json.loads(path.read_text())
                except (OSError, ValueError) as exc:
                    raise RuntimeError('Missing or unreadable durable execution provenance.') from exc
                require(hash_json(stored) == digest and stored == provenance,
                        'Durable execution provenance mismatch.')
                verify_source_snapshot(provenance)
            require(number == len(attempts)+1 and number <= MAX_ATTEMPTS, 'Invalid attempt sequence.')
            require(not attempts or (attempts[-1].get('validation') is not None and
                    not attempts[-1]['validation']['validation_pass']), 'Retry requires previous validation failure.')
            attempts.append(dict(reserved=event))
        else:
            require(attempts and number == len(attempts), 'Unreserved attempt event.')
            current = attempts[-1]
            require(kind in ('response', 'validation', 'transport_error', 'quarantine_unknown', 'quarantine_manual_interruption', 'terminal_nonretryable'), 'Unknown event type.')
            require('quarantine_unknown' not in current and 'quarantine_manual_interruption' not in current and 'terminal_nonretryable' not in current,
                    'Classified attempt cannot receive further events.')
            require(kind not in current, 'Duplicate event.')
            if kind == 'quarantine_manual_interruption':
                reservation = current['reserved']
                require(not any(k in current for k in ('response', 'validation', 'transport_error')),
                        'Manual interruption requires an open reservation.')
                require(event.get('production_id') == rows[event['source_image_id']]['production_id']
                        and bool(reservation.get('request_sha256'))
                        and event.get('request_sha256') == reservation['request_sha256']
                        and event.get('reservation_sha256') == hash_json(reservation)
                        and event.get('reason') == 'manual_client_interruption_after_reservation'
                        and event.get('remote_outcome') == 'unknown'
                        and event.get('automatic_resend_prohibited') is True,
                        'Manual interruption quarantine identity or policy mismatch.')
                current[kind] = event
                continue
            if kind == 'quarantine_unknown':
                reservation = current['reserved']
                require('transport_error' in current and 'response' not in current and 'validation' not in current,
                        'Only an unresolved transport error may be quarantined.')
                require(current['transport_error'].get('http_status') is None
                        and current['transport_error'].get('error_type') in ('APIConnectionError', 'APITimeoutError', 'TimeoutError'),
                        'Quarantine requires a connection/timeout error with unknown outcome.')
                require(event.get('production_id') == rows[event['source_image_id']]['production_id']
                        and bool(reservation.get('request_sha256'))
                        and event.get('request_sha256') == reservation['request_sha256']
                        and event.get('reservation_sha256') == hash_json(reservation)
                        and event.get('remote_outcome') == 'unknown_after_transport_error'
                        and event.get('automatic_resend_prohibited') is True,
                        'Quarantine identity or policy mismatch.')
                current[kind] = event
                continue
            if kind == 'terminal_nonretryable':
                reservation = current['reserved']
                error = current.get('transport_error', {})
                require('response' not in current and 'validation' not in current
                        and error.get('error_type') == 'InternalServerError' and error.get('http_status') == 500,
                        'Only an unresolved explicit HTTP 500 InternalServerError may be classified.')
                require(event.get('production_id') == rows[event['source_image_id']]['production_id']
                        and bool(reservation.get('request_sha256'))
                        and event.get('request_sha256') == reservation['request_sha256']
                        and event.get('reservation_sha256') == hash_json(reservation)
                        and event.get('error_type') == error['error_type'] and event.get('http_status') == error['http_status']
                        and event.get('reason') == 'explicit_http_500_nonretryable_under_frozen_policy'
                        and event.get('automatic_retry_prohibited') is True,
                        'Terminal classification identity or policy mismatch.')
                current[kind] = event
                continue
            if kind in ('response', 'transport_error'):
                require('response' not in current and 'transport_error' not in current, 'Duplicate remote outcome.')
            if kind == 'validation':
                require('response' in current and current['response']['model_version'] == SNAPSHOT
                        and current['response']['completed'], 'Cannot validate mismatched/incomplete response.')
                require(event['validation'] == v2.parse_and_validate(current['response']['raw_response']), 'Validation event mismatch.')
                current['validation'] = event['validation']
            else:
                current[kind] = event
    return state


def make_quarantine_event(manifest, events, source_id):
    state = replay(events, manifest)
    require(source_id in state and state[source_id], 'No reserved attempt for quarantine.')
    attempt = state[source_id][-1]
    reservation = attempt['reserved']
    row = next(q for q in manifest['queue'] if q['source_image_id'] == source_id)
    event = dict(event='quarantine_unknown', source_image_id=source_id, production_id=row['production_id'],
        attempt=reservation['attempt'], protocol_sha256=manifest['protocol_sha256'],
        request_sha256=reservation.get('request_sha256'), reservation_sha256=hash_json(reservation),
        remote_outcome='unknown_after_transport_error', automatic_resend_prohibited=True)
    replay(events + [event], manifest)
    return event


def make_terminal_event(manifest, events, source_id):
    state = replay(events, manifest)
    require(source_id in state and state[source_id], 'No reserved attempt for terminal classification.')
    attempt = state[source_id][-1]
    reservation = attempt['reserved']
    error = attempt.get('transport_error', {})
    row = next(q for q in manifest['queue'] if q['source_image_id'] == source_id)
    event = dict(event='terminal_nonretryable', source_image_id=source_id, production_id=row['production_id'],
        attempt=reservation['attempt'], protocol_sha256=manifest['protocol_sha256'],
        request_sha256=reservation.get('request_sha256'), reservation_sha256=hash_json(reservation),
        error_type=error.get('error_type'), http_status=error.get('http_status'),
        reason='explicit_http_500_nonretryable_under_frozen_policy', automatic_retry_prohibited=True)
    replay(events + [event], manifest)
    return event


def make_manual_interruption_event(manifest, events, source_id):
    state = replay(events, manifest)
    require(source_id in state and state[source_id], 'No reserved attempt for manual interruption quarantine.')
    reservation = state[source_id][-1]['reserved']
    row = next(q for q in manifest['queue'] if q['source_image_id'] == source_id)
    event = dict(event='quarantine_manual_interruption', source_image_id=source_id, production_id=row['production_id'],
        attempt=reservation['attempt'], protocol_sha256=manifest['protocol_sha256'],
        request_sha256=reservation.get('request_sha256'), reservation_sha256=hash_json(reservation),
        reason='manual_client_interruption_after_reservation', remote_outcome='unknown',
        automatic_resend_prohibited=True)
    replay(events + [event], manifest)
    return event


def inspect_state(state):
    valid, blocked, exhausted, pending_validation = [], [], [], []
    for image_id, attempts in state.items():
        if not attempts:
            continue
        last = attempts[-1]
        if 'quarantine_unknown' in last or 'quarantine_manual_interruption' in last or 'terminal_nonretryable' in last:
            continue
        if 'validation' in last:
            if last['validation']['validation_pass']:
                valid.append(image_id)
            elif len(attempts) == MAX_ATTEMPTS:
                exhausted.append(image_id)
        elif 'response' in last and last['response']['model_version'] == SNAPSHOT and last['response']['completed']:
            pending_validation.append(image_id)
        else:
            blocked.append(image_id)
    return valid, blocked, exhausted, pending_validation


def prepare_reports(manifest, by_id, existing, events):
    state = replay(events, manifest)
    new_valid, blocked, exhausted, pending = inspect_state(state)
    quarantined = [image_id for image_id, attempts in state.items()
                   if attempts and 'quarantine_unknown' in attempts[-1]]
    manual = [image_id for image_id, attempts in state.items()
              if attempts and 'quarantine_manual_interruption' in attempts[-1]]
    terminal = [image_id for image_id, attempts in state.items()
                if attempts and 'terminal_nonretryable' in attempts[-1]]
    ordinary_unresolved = len(manifest['queue']) - len(new_valid) - len(quarantined) - len(manual) - len(terminal) - len(blocked) - len(exhausted) - len(pending)
    observed_models = sorted({e['model_version'] for e in events
                              if e['event'] == 'response' and e.get('model_version')})
    exact_observed = any(e['event'] == 'response' and e.get('completed')
                         and e.get('model_version') == SNAPSHOT for e in events)
    coverage = []
    for split, total in preflight.TOTALS.items():
        old_count = sum(by_id[i]['split'] == split and r['valid'] for i, r in existing.items())
        new_count = sum(by_id[i]['split'] == split for i in new_valid)
        coverage.append(dict(split=split, total=total, already_valid=old_count+new_count,
                             reused_historical_valid=old_count, new_production_valid=new_count,
                             generation_required=total-old_count-new_count, coverage_percent=100*(old_count+new_count)/total))
    return dict(experiment_id=manifest['experiment_id'],
        status='production_journal_present' if events else 'dry_run_no_generation',
        protocol_sha256=manifest['protocol_sha256'], coverage=coverage,
        initial_generation_queue_size=len(manifest['queue']),
        unresolved_queue_size=len(manifest['queue'])-len(new_valid), previous_invalid_count=sum(not r['valid'] for r in existing.values()),
        existing_record_count=len(existing), existing_valid_count=sum(r['valid'] for r in existing.values()),
        maximum_theoretical_production_attempts=len(manifest['queue'])*MAX_ATTEMPTS,
        attempts_reserved=sum(len(a) for a in state.values()),
        blocked_unknown_or_nonretryable_ids=blocked, exhausted_unresolved_ids=exhausted,
        quarantined_unknown_ids=quarantined, quarantined_manual_interruption_ids=manual,
        terminal_nonretryable_ids=terminal, ordinary_unresolved_count=ordinary_unresolved,
        persisted_response_pending_validation_ids=pending,
        snapshot_compatibility=dict(status=('exact_snapshot_observed_in_completed_response' if exact_observed
                                           else 'publicly_documented_account_access_unverified'),
            historical_alias=HISTORICAL_MODEL, historical_observed_version=SNAPSHOT, requested_model=SNAPSHOT,
            observed_model_versions=observed_models,
            official_reference=MODEL_DOC, documentation_checked_date='2026-12-01',
            note=('A completed exact-snapshot response is recorded in the journal; current account access must still be checked on execution.'
                  if exact_observed else 'Historical dry run did not verify authenticated snapshot access.'),
            production_gate='Retrieve exact model ID before generation; every response.model must equal historical snapshot; no fallback.'),
        prompt_sha256=PROMPT_HASH, checks=manifest['checks'],
        attempt_storage=str(ATTEMPTS.relative_to(ROOT)),
        production_started=bool(events), embeddings_created=False, fusion_training_started=False,
        limitations=['A dry run does not check current authenticated snapshot access.',
            'Remote exactly-once delivery cannot be guaranteed; reserved attempts with unknown outcomes require manual reconciliation, never automatic resend.',
            'DINO alignment is PV cache-metadata alignment only; no shared tensor values are loaded.',
            'Shared source CSVs are immediately filtered to PV before examining labels/paths; no PlantDoc data or metrics used.',
            'No semantic quality, complementarity, classification, robustness or domain-gap conclusion.'])


def make_request(prompt, production_id, image):
    # The API function intentionally does not accept a queue row/class/path.
    return dict(model=SNAPSHOT, temperature=0, store=False,
        input=[dict(role='user', content=[dict(type='input_text', text=prompt),
            dict(type='input_text', text=production_id),
            dict(type='input_image', image_url='data:image/png;base64,'+base64.b64encode(image).decode('ascii'))])],
        text=dict(format=dict(type='json_schema', name=v2.SCHEMA_NAME, strict=True, schema=v2.SCHEMA)))


def first_unresolved(manifest, state):
    return next((row for row in manifest['queue'] if not state[row['source_image_id']]
                 or ('quarantine_unknown' not in state[row['source_image_id']][-1]
                     and 'quarantine_manual_interruption' not in state[row['source_image_id']][-1]
                     and 'terminal_nonretryable' not in state[row['source_image_id']][-1]
                     and not state[row['source_image_id']][-1].get('validation', {}).get('validation_pass'))), None)


def first_request_eligible(manifest, state):
    """First request candidate across the full queue, independent of max_records."""
    for row in manifest['queue']:
        attempts = state[row['source_image_id']]
        if not attempts:
            return row
        last = attempts[-1]
        if 'quarantine_unknown' in last or 'quarantine_manual_interruption' in last or 'terminal_nonretryable' in last or len(attempts) >= MAX_ATTEMPTS:
            continue
        validation = last.get('validation')
        if validation is None and 'response' in last:
            response = last['response']
            if response['model_version'] == SNAPSHOT and response['completed']:
                validation = v2.parse_and_validate(response['raw_response'])
        if validation is not None and not validation['validation_pass']:
            return row
    return None


def execution_provenance(manifest, first, runner_sha, max_records, mode='execute', first_request=None):
    policy = manifest['policy']
    def installed_version(name):
        try:
            return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            return None
    # One invocation shares provenance across retries; a restart computes its
    # own identity, so later retry reservations may reference another record.
    return dict(current_runner_sha256=runner_sha, source_snapshot_sha256=runner_sha,
        runtime_dependencies=dict(python_version=platform.python_version(),
                                  openai_version=installed_version('openai'),
                                  pillow_version=installed_version('Pillow')),
        historical_manifest_runner_sha256=manifest['script_sha256'],
        protocol_sha256=manifest['protocol_sha256'], prompt_sha256=PROMPT_HASH,
        validator_sha256=policy['validator_script_sha256'], requested_model=SNAPSHOT,
        cli_execution_mode=mode, max_records=max_records,
        first_selected_production_id=first['production_id'] if first else None,
        first_visited_unresolved_production_id=first['production_id'] if first else None,
        first_request_eligible_production_id=first_request['production_id'] if first_request else None,
        first_request_eligible_scope='full_queue_independent_of_max_records',
        max_records_semantics='visited_unresolved_including_exhausted_excluding_quarantined_and_terminal',
        retry_policy=dict(description=policy['retry'], max_attempts=policy['max_total_production_attempts_per_image']),
        canary_limited=max_records == 1,
        source_identity_relationship=('Current runner includes the operational record-limit change and is not '
                                      'byte-identical to the historical runner.'),
        byte_identical_to_historical=runner_sha == manifest['script_sha256'])


def diagnose_pre_provenance(manifest, max_records):
    previous = time.monotonic()
    def checkpoint(message):
        nonlocal previous
        now = time.monotonic()
        print(f'[diagnostic +{now-previous:.3f}s] {message}', flush=True)
        previous = now
    checkpoint('entering execute-path preparation')
    journal = ATTEMPTS.resolve()
    checkpoint(f'journal path resolution: {journal}')
    checkpoint('journal replay start')
    state = replay(read_events(journal), manifest)
    checkpoint('journal replay end')
    checkpoint('blocked-attempt check start')
    _, blocked, _, _ = inspect_state(state)
    require(not blocked, 'Ambiguous/transport/incomplete/model-mismatch attempts require reconciliation: '+str(blocked))
    checkpoint('blocked-attempt check end')
    checkpoint('deterministic unresolved queue selection start')
    first = first_unresolved(manifest, state)
    checkpoint('deterministic unresolved queue selection end')
    checkpoint(f"first selected production ID: {first['production_id'] if first else None}")
    runner_path = Path(__file__).resolve()
    checkpoint(f'runner source path resolution: {runner_path}')
    runner_bytes = runner_path.read_bytes()
    checkpoint(f'runner source bytes read: {len(runner_bytes)} bytes')
    runner_sha = hashlib.sha256(runner_bytes).hexdigest()
    checkpoint(f'runner SHA-256: {runner_sha}')
    first_request = first_request_eligible(manifest, state)
    checkpoint(f"first request-eligible production ID (full queue): {first_request['production_id'] if first_request else None}")
    provenance = execution_provenance(manifest, first, runner_sha, max_records, first_request=first_request)
    require(not provenance['byte_identical_to_historical'], 'Current runner unexpectedly matches historical runner.')
    provenance_dir = ATTEMPTS.parent / 'execution_provenance'
    checkpoint(f"provenance target: {provenance_dir / (hash_json(provenance) + '.json')}; "
               f"source snapshot target: {provenance_dir / 'source_snapshots' / (runner_sha + '.py')}")
    checkpoint('stop BEFORE provenance/source-snapshot writes, attempt reservation, or API access')


def prepare_execution_provenance(manifest, max_records, mode='execute'):
    # Caller holds the script lock. Preserve the journal's fail-closed replay.
    state = replay(read_events(ATTEMPTS), manifest)
    _, blocked, _, _ = inspect_state(state)
    require(not blocked, 'Ambiguous/transport/incomplete/model-mismatch attempts require reconciliation: '+str(blocked))
    first = first_unresolved(manifest, state)
    runner_bytes = Path(__file__).read_bytes()
    runner_sha = hashlib.sha256(runner_bytes).hexdigest()
    provenance = execution_provenance(manifest, first, runner_sha, max_records, mode,
                                      first_request=first_request_eligible(manifest, state))
    require(not provenance['byte_identical_to_historical'], 'Current runner unexpectedly matches historical runner.')
    provenance_sha = hash_json(provenance)
    provenance_dir = ATTEMPTS.parent / 'execution_provenance'
    provenance_dir.mkdir(exist_ok=True)
    sync_directory(provenance_dir.parent)
    snapshots = provenance_dir / 'source_snapshots'
    snapshots.mkdir(exist_ok=True)
    sync_directory(provenance_dir)
    snapshot_path = snapshots / (runner_sha + '.py')
    if snapshot_path.exists():
        require(snapshot_path.read_bytes() == runner_bytes, 'Existing source snapshot mismatch.')
    else:
        temporary = snapshot_path.with_suffix('.py.tmp')
        with temporary.open('wb') as handle:
            handle.write(runner_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(snapshot_path)
        sync_directory(snapshots)
    verify_source_snapshot(provenance)
    provenance_path = provenance_dir / (provenance_sha + '.json')
    if provenance_path.exists():
        require(json.loads(provenance_path.read_text()) == provenance, 'Execution provenance mismatch.')
    else:
        atomic_json(provenance_path, provenance)
    stored = json.loads(provenance_path.read_text())
    require(stored == provenance and hash_json(stored) == provenance_sha, 'Execution provenance verification failed.')
    # Provenance is durable before even the account-specific model lookup.
    require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == runner_sha, 'Runner changed during execution.')
    return state, provenance, provenance_sha, snapshot_path, provenance_path


def execute(manifest, client, max_records=None):
    state, provenance, provenance_sha, _, _ = prepare_execution_provenance(manifest, max_records)
    runner_sha = provenance['current_runner_sha256']
    require(client.models.retrieve(SNAPSHOT).id == SNAPSHOT, 'Exact snapshot unavailable; no generation permitted.')
    prompt = v2.PROMPT.read_text()
    processed = 0
    for row in manifest['queue']:
        image_id = row['source_image_id']
        attempts = state[image_id]
        if attempts and ('quarantine_unknown' in attempts[-1] or 'quarantine_manual_interruption' in attempts[-1] or 'terminal_nonretryable' in attempts[-1]):
            continue
        if attempts and attempts[-1].get('validation', {}).get('validation_pass'):
            continue
        if max_records is not None and processed >= max_records:
            break
        # Count visited unresolved records, including exhausted records. A limit
        # does not guarantee that a request is made or skip past an exhausted row.
        processed += 1
        while True:
            if attempts and 'validation' not in attempts[-1]:
                response = attempts[-1]['response']
                validation = v2.parse_and_validate(response['raw_response'])
                event = dict(event='validation', source_image_id=image_id, attempt=len(attempts),
                             protocol_sha256=manifest['protocol_sha256'], validation=validation)
                append_event(ATTEMPTS, event)
                attempts[-1]['validation'] = validation
            if attempts and attempts[-1]['validation']['validation_pass']:
                break
            if len(attempts) >= MAX_ATTEMPTS:
                break
            path = ROOT / row['image_path']
            require(preflight.sha(path) == row['image_sha256'], 'Image bytes changed.')
            image, original, sent = v2.encode_image(path)
            require(original == sent == [256,256], 'Image resolution differs from historical protocol.')
            number = len(attempts)+1
            request = make_request(prompt, row['production_id'], image)
            require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == runner_sha, 'Runner changed during execution.')
            verify_source_snapshot(provenance)
            event = dict(event='reserved', source_image_id=image_id, attempt=number,
                         protocol_sha256=manifest['protocol_sha256'], request_sha256=hash_json(request),
                         reservation_schema_version=RESERVATION_SCHEMA_VERSION,
                         execution_provenance_sha256=provenance_sha, execution_provenance=provenance)
            append_event(ATTEMPTS, event)
            attempts.append(dict(reserved=event))
            try:
                response = client.responses.create(**request)
            except Exception as exc:
                append_event(ATTEMPTS, dict(event='transport_error', source_image_id=image_id, attempt=number,
                    protocol_sha256=manifest['protocol_sha256'], error_type=type(exc).__name__,
                    http_status=getattr(exc,'status_code',None)))
                raise RuntimeError('API error; outcome may be unknown. Automatic retry prohibited.') from None
            event = dict(event='response', source_image_id=image_id, attempt=number,
                protocol_sha256=manifest['protocol_sha256'], model_version=response.model,
                completed=response.status == 'completed', response_id=response.id, raw_response=response.output_text or '')
            append_event(ATTEMPTS, event)
            attempts[-1]['response'] = event
            require(response.model == SNAPSHOT, 'Returned snapshot mismatch; production stopped.')
            require(event['completed'], 'Incomplete response; production stopped without retry.')


def positive_int(value):
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError('must be a positive integer') from exc
    if number <= 0:
        raise argparse.ArgumentTypeError('must be a positive integer')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--execute', action='store_true', help='Explicitly authorize production API generation; default is offline dry run.')
    mode.add_argument('--diagnose-pre-provenance', action='store_true', help='Trace local preparation without writing or API access.')
    mode.add_argument('--diagnose-provenance-write', action='store_true', help='Write diagnostic provenance and source snapshot; no API access or attempts.')
    mode.add_argument('--quarantine-unknown', metavar='SOURCE_ID', help='Durably quarantine a specific unknown transport outcome; no API access.')
    mode.add_argument('--quarantine-manual-interruption', metavar='SOURCE_ID', help='Quarantine an open manually interrupted reservation; no API access.')
    mode.add_argument('--classify-terminal', metavar='SOURCE_ID', help='Durably classify a specific HTTP 500 as nonretryable; no API access.')
    parser.add_argument('--max-records', type=positive_int, default=None,
                        help='Limit visited unresolved records (including exhausted ones); retries do not count separately.')
    args = parser.parse_args()
    # Lock the script inode so dry run creates no extra lock artifact; OS releases
    # it on crash. Do not edit/replace this script during an execution.
    with Path(__file__).open('rb') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest, by_id, existing = build_manifest()
        if MANIFEST.exists():
            require(json.loads(MANIFEST.read_text()) == manifest, 'Frozen production manifest differs; review instead of overwriting.')
        else:
            require(not (args.diagnose_pre_provenance or args.diagnose_provenance_write or args.quarantine_unknown or args.quarantine_manual_interruption or args.classify_terminal), 'This mode requires an existing frozen manifest; no file will be created.')
            atomic_json(MANIFEST, manifest)
        if args.diagnose_pre_provenance:
            print('Frozen manifest preflight: PASS; diagnostic is read-only.', flush=True)
            diagnose_pre_provenance(manifest, args.max_records)
            return
        if args.diagnose_provenance_write:
            require(args.max_records == 1, 'Write diagnostic requires --max-records 1.')
            print('Writing diagnostic artifacts; NOT a production attempt.', flush=True)
            _, provenance, digest, snapshot, provenance_path = prepare_execution_provenance(
                manifest, args.max_records, mode='diagnose-provenance-write')
            require(provenance['max_records'] == 1 and provenance['first_selected_production_id'] is not None,
                    'No selected record for the one-record diagnostic.')
            print(f"Verified diagnostic provenance: {provenance_path} (SHA-256 {digest})", flush=True)
            print(f"Verified source snapshot: {snapshot}; selected: {provenance['first_selected_production_id']}", flush=True)
            print('Stopped before model access or attempt reservation.', flush=True)
            return
        if args.quarantine_unknown:
            event = make_quarantine_event(manifest, read_events(ATTEMPTS), args.quarantine_unknown)
            append_event(ATTEMPTS, event)
            print('Quarantined unknown outcome; record remains unresolved; automatic resend prohibited:', event['production_id'])
            return
        if args.quarantine_manual_interruption:
            event = make_manual_interruption_event(manifest, read_events(ATTEMPTS), args.quarantine_manual_interruption)
            append_event(ATTEMPTS, event)
            print('Quarantined manual interruption; record remains unresolved:', event['production_id'])
            return
        if args.classify_terminal:
            event = make_terminal_event(manifest, read_events(ATTEMPTS), args.classify_terminal)
            append_event(ATTEMPTS, event)
            print('Classified terminal nonretryable; record remains unresolved:', event['production_id'])
            return
        events = read_events(ATTEMPTS)
        summary = prepare_reports(manifest, by_id, existing, events)
        atomic_json(SUMMARY, summary)
        print('split | total | already valid | generation required | coverage %')
        for r in summary['coverage']:
            print(f"{r['split']} | {r['total']} | {r['already_valid']} | {r['generation_required']} | {r['coverage_percent']:.4f}")
        print('Unresolved queue:', summary['unresolved_queue_size'], 'previous invalid:', summary['previous_invalid_count'])
        print('Maximum theoretical production attempts:', summary['maximum_theoretical_production_attempts'])
        print('Prompt SHA256:', PROMPT_HASH)
        print('Configured historical model:', os.environ.get('OPENAI_MODEL', HISTORICAL_MODEL))
        print('Requested model:', SNAPSHOT, 'historical observed version:', SNAPSHOT)
        print('Snapshot compatibility:', summary['snapshot_compatibility']['status'])
        print('PV-only paths/identities, no overlap, DINO metadata alignment: PASS. No feature tensors accessed.')
        if args.execute:
            from openai import OpenAI
            # No SDK transport retries. A network failure never triggers resend.
            with OpenAI(base_url='https://api.openai.com/v1', max_retries=0, timeout=60.0) as client:
                try:
                    execute(manifest, client, max_records=args.max_records)
                finally:
                    summary = prepare_reports(manifest, by_id, existing, read_events(ATTEMPTS))
                    summary['status'] = 'execution_finished_or_stopped_review_journal'
                    atomic_json(SUMMARY, summary)
        else:
            print('DRY RUN ONLY: this invocation made no API call, generation, journal append, embeddings or training.')


if __name__ == '__main__':
    main()
