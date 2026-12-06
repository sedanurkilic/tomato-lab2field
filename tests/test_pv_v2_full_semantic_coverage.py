"""Offline safety checks: mocked client only, temporary attempt journals."""
import json
import contextlib
import copy
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_pv_v2_full_semantic_coverage as pipeline


def response(valid=True, model=pipeline.SNAPSHOT, completed=True):
    fields = {name: 'Green leaf.' for name, _ in pipeline.v2.FIELD_LABELS}
    if not valid:
        fields['overall_summary'] = 'leaf ' * 151
    return SimpleNamespace(model=model, status='completed' if completed else 'incomplete',
                           id='mock_response', output_text=json.dumps(fields))


class ProductionSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.journal = Path(self.temp.name) / 'attempts.jsonl'
        self.manifest = dict(protocol_sha256='test_protocol', queue=[dict(
            source_image_id='source_1', production_id='pv_v2_prod_00001',
            image_path='fixture.png', image_sha256='fixture_hash')],
            script_sha256=pipeline.FROZEN_SCRIPT_HASH,
            policy=dict(validator_script_sha256='validator_hash', retry='frozen retry',
                        max_total_production_attempts_per_image=3))
        self.client = SimpleNamespace(models=Mock(), responses=Mock())
        self.client.models.retrieve.return_value = SimpleNamespace(id=pipeline.SNAPSHOT)
        for target, value in [('ATTEMPTS', self.journal)]:
            p = patch.object(pipeline, target, value)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(pipeline.preflight, 'sha', return_value='fixture_hash')
        p.start(); self.addCleanup(p.stop)
        p = patch.object(pipeline.v2, 'encode_image', return_value=(b'fake_pixels', [256,256], [256,256]))
        p.start(); self.addCleanup(p.stop)

    def events(self):
        return pipeline.read_events(self.journal)

    def test_valid_result_is_skipped_on_resume(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 1)
        self.assertEqual([e['event'] for e in self.events()], ['reserved', 'response', 'validation'])
        self.assertTrue(pipeline.inspect_state(pipeline.replay(self.events(), self.manifest))[0])

    def test_summary_distinguishes_dry_run_and_observed_live_response(self):
        self.manifest.update(experiment_id='test', checks={})
        by_id = {'source_1': {'split': 'train'}}
        with patch.object(pipeline, 'ROOT', Path(self.temp.name)), \
             patch.object(pipeline.preflight, 'TOTALS', {'train': 1}):
            dry = pipeline.prepare_reports(self.manifest, by_id, {}, [])
            self.client.responses.create.return_value = response()
            pipeline.execute(self.manifest, self.client)
            live = pipeline.prepare_reports(self.manifest, by_id, {}, self.events())
        self.assertEqual(dry['status'], 'dry_run_no_generation')
        self.assertEqual(dry['snapshot_compatibility']['status'], 'publicly_documented_account_access_unverified')
        self.assertEqual(live['status'], 'production_journal_present')
        self.assertEqual(live['snapshot_compatibility']['status'], 'exact_snapshot_observed_in_completed_response')
        self.assertEqual(live['snapshot_compatibility']['observed_model_versions'], [pipeline.SNAPSHOT])
        self.assertTrue(live['production_started'])

    def test_new_execution_records_runtime_dependency_versions(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        provenance = self.events()[0]['execution_provenance']
        versions = provenance['runtime_dependencies']
        self.assertTrue(versions['python_version'])
        self.assertIn('openai_version', versions)
        self.assertIn('pillow_version', versions)

    def test_validation_retry_identical_request(self):
        self.client.responses.create.side_effect = [response(False), response()]
        pipeline.execute(self.manifest, self.client)
        requests = self.client.responses.create.call_args_list
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0], requests[1])
        self.assertEqual([e['attempt'] for e in self.events() if e['event'] == 'reserved'], [1,2])

    def test_one_record_limit_retries_first_without_advancing(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = [response(False), response()]
        pipeline.execute(self.manifest, self.client, max_records=1)
        reserved = [e for e in self.events() if e['event'] == 'reserved']
        self.assertEqual([(e['source_image_id'], e['attempt']) for e in reserved],
                         [('source_1', 1), ('source_1', 2)])
        self.assertEqual(self.client.responses.create.call_count, 2)
        records = [e['execution_provenance'] for e in reserved]
        self.assertEqual(records[0], records[1])
        provenance = records[0]
        self.assertEqual(provenance['current_runner_sha256'], hashlib.sha256(Path(pipeline.__file__).read_bytes()).hexdigest())
        self.assertEqual(provenance['historical_manifest_runner_sha256'], pipeline.FROZEN_SCRIPT_HASH)
        self.assertNotEqual(provenance['current_runner_sha256'], provenance['historical_manifest_runner_sha256'])
        self.assertEqual(provenance['max_records'], 1)
        self.assertEqual(provenance['first_selected_production_id'], 'pv_v2_prod_00001')
        self.assertTrue(provenance['canary_limited'])
        self.assertEqual(provenance['protocol_sha256'], 'test_protocol')
        self.assertEqual(provenance['prompt_sha256'], pipeline.PROMPT_HASH)
        self.assertEqual(provenance['validator_sha256'], 'validator_hash')
        self.assertEqual(provenance['requested_model'], pipeline.SNAPSHOT)
        self.assertEqual(provenance['retry_policy']['max_attempts'], 3)
        path = self.journal.parent / 'execution_provenance' / (reserved[0]['execution_provenance_sha256'] + '.json')
        self.assertEqual(json.loads(path.read_text()), provenance)
        snapshot = self.journal.parent / 'execution_provenance' / 'source_snapshots' / (provenance['current_runner_sha256'] + '.py')
        self.assertEqual(snapshot.read_bytes(), Path(pipeline.__file__).read_bytes())
        self.assertEqual(provenance['source_snapshot_sha256'], provenance['current_runner_sha256'])
        self.assertTrue(pipeline.inspect_state(pipeline.replay(self.events(), self.manifest))[0])

    def test_exhausted_first_unresolved_counts_against_limit(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.return_value = response(False)
        pipeline.execute(self.manifest, self.client, max_records=1)
        pipeline.execute(self.manifest, self.client, max_records=1)
        self.assertEqual(self.client.responses.create.call_count, 3)
        self.assertEqual([e['source_image_id'] for e in self.events() if e['event'] == 'reserved'],
                         ['source_1', 'source_1', 'source_1'])

    def test_provenance_distinguishes_visited_from_request_eligible(self):
        self.client.responses.create.return_value = response(False)
        pipeline.execute(self.manifest, self.client, max_records=1)
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00497',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        pipeline.append_event(self.journal, pipeline.make_quarantine_event(self.manifest, self.events(), 'source_2'))
        self.manifest['queue'].append(dict(source_image_id='source_3', production_id='pv_v2_prod_00498',
            image_path='fixture3.png', image_sha256='fixture_hash'))
        state = pipeline.replay(self.events(), self.manifest)
        self.assertEqual(pipeline.first_unresolved(self.manifest, state)['production_id'], 'pv_v2_prod_00001')
        self.assertEqual(pipeline.first_request_eligible(self.manifest, state)['production_id'], 'pv_v2_prod_00498')
        self.client.responses.create.side_effect = None
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        reserved = [e for e in self.events() if e['event'] == 'reserved']
        self.assertEqual([e['source_image_id'] for e in reserved], ['source_1'] * 3 + ['source_2', 'source_3'])
        provenance = reserved[-1]['execution_provenance']
        self.assertEqual(provenance['first_selected_production_id'], 'pv_v2_prod_00001')
        self.assertEqual(provenance['first_visited_unresolved_production_id'], 'pv_v2_prod_00001')
        self.assertEqual(provenance['first_request_eligible_production_id'], 'pv_v2_prod_00498')
        self.assertEqual(provenance['max_records_semantics'], 'visited_unresolved_including_exhausted_excluding_quarantined_and_terminal')

    def test_request_eligibility_checks_pending_response_without_resend(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        for valid, expected in ((True, 'pv_v2_prod_00002'), (False, 'pv_v2_prod_00001')):
            raw = response(valid).output_text
            state = {'source_1': [dict(reserved={}, response=dict(model_version=pipeline.SNAPSHOT,
                                                                  completed=True, raw_response=raw))],
                     'source_2': []}
            with self.subTest(valid=valid):
                self.assertEqual(pipeline.first_request_eligible(self.manifest, state)['production_id'], expected)

    def test_request_eligibility_categories_and_attempt_counts(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        invalid = {'reserved': {}, 'validation': {'validation_pass': False}}
        categories = [
            ('untouched', [], 'pv_v2_prod_00001'),
            ('invalid_below_cap', [invalid], 'pv_v2_prod_00001'),
            ('exhausted', [invalid, invalid, invalid], 'pv_v2_prod_00002'),
            ('valid', [{'reserved': {}, 'validation': {'validation_pass': True}}], 'pv_v2_prod_00002'),
            ('connection_quarantine', [{'reserved': {}, 'quarantine_unknown': {}}], 'pv_v2_prod_00002'),
            ('manual_quarantine', [{'reserved': {}, 'quarantine_manual_interruption': {}}], 'pv_v2_prod_00002'),
            ('terminal', [{'reserved': {}, 'terminal_nonretryable': {}}], 'pv_v2_prod_00002'),
        ]
        for name, attempts, expected in categories:
            with self.subTest(category=name):
                state = {'source_1': attempts, 'source_2': []}
                self.assertEqual(pipeline.first_request_eligible(self.manifest, state)['production_id'], expected)

    def test_runner_hash_is_read_from_disk_at_execution(self):
        runner = Path(self.temp.name) / 'runner.py'
        runner.write_text('first version')
        self.client.responses.create.return_value = response()
        with patch.object(pipeline, '__file__', str(runner)):
            pipeline.execute(self.manifest, self.client, max_records=1)
            runner.write_text('second version')
            pipeline.execute(self.manifest, self.client, max_records=1)
        stored = [json.loads(p.read_text()) for p in (self.journal.parent / 'execution_provenance').glob('*.json')]
        self.assertEqual({p['current_runner_sha256'] for p in stored}, {
            hashlib.sha256(b'first version').hexdigest(), hashlib.sha256(b'second version').hexdigest()})

    def test_historical_manifest_still_matches_rebuilt_protocol(self):
        frozen = json.loads(pipeline.MANIFEST.read_text())
        identity = frozen.pop('protocol_sha256')
        self.assertEqual(identity, 'a89d2f25e877eb3dbbaa765683d53faa93a06824ecdb4eb9529830e0672a4427')
        self.assertEqual(pipeline.hash_json(frozen), identity)
        self.assertEqual(frozen['script_sha256'], pipeline.FROZEN_SCRIPT_HASH)
        self.assertEqual(frozen['policy']['prompt_sha256'], pipeline.PROMPT_HASH)
        self.assertEqual(frozen['policy']['requested_model'], pipeline.SNAPSHOT)
        self.assertEqual(frozen['policy']['selected_field'], 'overall_summary')
        self.assertEqual(frozen['policy']['combined_word_limit'], 150)
        self.assertEqual(frozen['policy']['max_total_production_attempts_per_image'], 3)
        self.assertEqual(len(frozen['queue']), 7927)
        self.assertEqual(len(frozen['reused_valid_records']), 205)

    def test_limit_skips_valid_and_preserves_queue_order(self):
        for i in (2, 3):
            self.manifest['queue'].append(dict(source_image_id=f'source_{i}', production_id=f'pv_v2_prod_{i:05}',
                image_path=f'fixture{i}.png', image_sha256='fixture_hash'))
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        pipeline.execute(self.manifest, self.client, max_records=1)
        reserved = [e['source_image_id'] for e in self.events() if e['event'] == 'reserved']
        self.assertEqual(reserved, ['source_1', 'source_2'])
        self.assertEqual([r['source_image_id'] for r in self.manifest['queue']], ['source_1', 'source_2', 'source_3'])

    def test_invalid_limits_are_rejected_before_work(self):
        for limit in ('0', '-1'):
            with self.subTest(limit=limit), patch.object(sys, 'argv', ['pipeline', '--max-records', limit]):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    pipeline.main()
                self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.journal.exists())

    def test_dry_run_limit_does_not_change_output_or_start_execution(self):
        summary = dict(coverage=[], unresolved_queue_size=2, previous_invalid_count=0,
            maximum_theoretical_production_attempts=6,
            snapshot_compatibility={'status': 'unverified'})
        outputs = []
        for extra in ([], ['--max-records', '1']):
            output = io.StringIO()
            with patch.object(sys, 'argv', ['pipeline', *extra]), \
                 patch.object(pipeline, 'build_manifest', return_value=({}, {}, {})), \
                 patch.object(pipeline, 'MANIFEST', Path(self.temp.name) / 'missing.json'), \
                 patch.object(pipeline, 'atomic_json'), \
                 patch.object(pipeline, 'prepare_reports', return_value=summary), \
                 patch.object(pipeline, 'execute') as execute, contextlib.redirect_stdout(output):
                pipeline.main()
                execute.assert_not_called()
            outputs.append(output.getvalue())
        self.assertEqual(outputs[0], outputs[1])

    def test_diagnostic_is_read_only_and_stops_before_model_access(self):
        self.journal.write_bytes(b'')
        manifest_path = Path(self.temp.name) / 'manifest.json'
        manifest_path.write_text(json.dumps(self.manifest))
        original_manifest = manifest_path.read_bytes()
        output = io.StringIO()
        with patch.object(sys, 'argv', ['pipeline', '--diagnose-pre-provenance', '--max-records', '1']), \
             patch.object(pipeline, 'build_manifest', return_value=(self.manifest, {}, {})), \
             patch.object(pipeline, 'MANIFEST', manifest_path), \
             patch.object(pipeline, 'atomic_json', side_effect=AssertionError('unexpected write')), \
             patch.object(pipeline, 'append_event', side_effect=AssertionError('unexpected reservation')), \
             patch.object(pipeline, 'make_request', side_effect=AssertionError('unexpected request')), \
             patch.object(pipeline, 'execute', side_effect=AssertionError('unexpected execute')), \
             contextlib.redirect_stdout(output):
            pipeline.main()
        self.assertEqual(self.journal.read_bytes(), b'')
        self.assertEqual(manifest_path.read_bytes(), original_manifest)
        self.assertFalse((self.journal.parent / 'execution_provenance').exists())
        self.client.models.retrieve.assert_not_called()
        self.client.responses.create.assert_not_called()
        for checkpoint in ('journal replay start', 'journal replay end', 'blocked-attempt check start',
                           'blocked-attempt check end', 'pv_v2_prod_00001', 'runner source bytes read',
                           'runner SHA-256', 'stop BEFORE'):
            self.assertIn(checkpoint, output.getvalue())

    def test_diagnostic_and_execute_cannot_be_combined(self):
        with patch.object(sys, 'argv', ['pipeline', '--execute', '--diagnose-pre-provenance']), \
             contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            pipeline.main()
        self.assertEqual(error.exception.code, 2)

    def test_write_diagnostic_persists_artifacts_without_attempt_or_api(self):
        manifest_path = Path(self.temp.name) / 'manifest.json'
        manifest_path.write_text(json.dumps(self.manifest))
        before = manifest_path.read_bytes()
        output = io.StringIO()
        with patch.object(sys, 'argv', ['pipeline', '--diagnose-provenance-write', '--max-records', '1']), \
             patch.object(pipeline, 'build_manifest', return_value=(self.manifest, {}, {})), \
             patch.object(pipeline, 'MANIFEST', manifest_path), \
             patch.object(pipeline, 'execute', side_effect=AssertionError('unexpected execution')), \
             patch.object(pipeline, 'make_request', side_effect=AssertionError('unexpected request')), \
             patch.object(pipeline, 'append_event', side_effect=AssertionError('unexpected journal event')), \
             contextlib.redirect_stdout(output):
            pipeline.main()
        self.assertEqual(manifest_path.read_bytes(), before)
        self.assertFalse(self.journal.exists())
        self.client.models.retrieve.assert_not_called()
        self.client.responses.create.assert_not_called()
        provenance_dir = self.journal.parent / 'execution_provenance'
        files = list(provenance_dir.glob('*.json'))
        self.assertEqual(len(files), 1)
        provenance = json.loads(files[0].read_text())
        self.assertEqual(files[0].stem, pipeline.hash_json(provenance))
        self.assertEqual(provenance['cli_execution_mode'], 'diagnose-provenance-write')
        self.assertEqual(provenance['first_selected_production_id'], 'pv_v2_prod_00001')
        self.assertEqual(provenance['max_records'], 1)
        snapshot = provenance_dir / 'source_snapshots' / (provenance['current_runner_sha256'] + '.py')
        self.assertEqual(snapshot.read_bytes(), Path(pipeline.__file__).read_bytes())
        self.assertIn('NOT a production attempt', output.getvalue())

    def test_three_attempt_cap_survives_restart(self):
        self.client.responses.create.return_value = response(False)
        pipeline.execute(self.manifest, self.client)
        pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 3)
        state = pipeline.replay(self.events(), self.manifest)
        self.assertEqual(pipeline.inspect_state(state)[2], ['source_1'])

    def test_raw_response_recovered_without_resend(self):
        real_append = pipeline.append_event
        def fail_validation(path, event):
            if event['event'] == 'validation':
                raise OSError('simulated interruption after durable raw response')
            real_append(path, event)
        self.client.responses.create.return_value = response()
        with patch.object(pipeline, 'append_event', side_effect=fail_validation):
            with self.assertRaises(OSError):
                pipeline.execute(self.manifest, self.client)
        pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 1)
        self.assertEqual(self.events()[-1]['event'], 'validation')

    def test_reserved_only_attempt_blocks_resend(self):
        event = dict(event='reserved', source_image_id='source_1', attempt=1, protocol_sha256='test_protocol')
        pipeline.append_event(self.journal, event)
        with patch.object(pipeline, 'VERIFIED_LEGACY_RESERVATION_HASHES', frozenset([pipeline.hash_json(event)])):
            with self.assertRaisesRegex(RuntimeError, 'reconciliation'):
                pipeline.execute(self.manifest, self.client)
        self.client.responses.create.assert_not_called()

    def test_manual_interruption_quarantine_is_auditable_and_skipped(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            pipeline.execute(self.manifest, self.client)
        events = self.events()
        event = pipeline.make_manual_interruption_event(self.manifest, events, 'source_1')
        for key, value in [('source_image_id', 'other'), ('production_id', 'other'), ('attempt', 2),
                           ('protocol_sha256', 'other'), ('request_sha256', 'other'), ('reservation_sha256', 'other'),
                           ('reason', 'other'), ('remote_outcome', 'known'), ('automatic_resend_prohibited', False)]:
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pipeline.replay(events + [dict(event, **{key:value})], self.manifest)
        pipeline.append_event(self.journal, event)
        state = pipeline.replay(self.events(), self.manifest)
        self.assertEqual(pipeline.inspect_state(state)[1], [])
        self.assertEqual(pipeline.first_request_eligible(self.manifest, state)['production_id'], 'pv_v2_prod_00002')
        self.client.responses.create.side_effect = None
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        self.assertEqual([e['source_image_id'] for e in self.events() if e['event']=='reserved'], ['source_1','source_2'])
        self.manifest.update(experiment_id='test', checks={})
        with patch.object(pipeline, 'ROOT', Path(self.temp.name)), patch.object(pipeline.preflight, 'TOTALS', {'train': 2}):
            summary = pipeline.prepare_reports(self.manifest, {'source_1':{'split':'train'},'source_2':{'split':'train'}}, {}, self.events())
        self.assertEqual(summary['quarantined_manual_interruption_ids'], ['source_1'])
        self.assertEqual(summary['unresolved_queue_size'], 1)
        with self.assertRaises(RuntimeError):
            pipeline.replay(self.events() + [dict(event='transport_error', source_image_id='source_1', attempt=1,
                                                    protocol_sha256='test_protocol')], self.manifest)

    def test_manual_interruption_rejects_closed_and_unreserved_attempts(self):
        with self.assertRaises(RuntimeError):
            pipeline.make_manual_interruption_event(self.manifest, [], 'source_1')
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.make_manual_interruption_event(self.manifest, self.events(), 'source_1')

    def test_manual_interruption_rejects_transport_error(self):
        self.client.responses.create.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.make_manual_interruption_event(self.manifest, self.events(), 'source_1')

    def test_transport_error_blocks_retry(self):
        self.client.responses.create.side_effect = TimeoutError()
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 1)
        self.assertEqual(self.events()[-1]['event'], 'transport_error')

    def test_quarantine_blocks_resend_and_continues_in_order(self):
        for i in (2, 3):
            self.manifest['queue'].append(dict(source_image_id=f'source_{i}', production_id=f'pv_v2_prod_{i:05}',
                image_path=f'fixture{i}.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        event = pipeline.make_quarantine_event(self.manifest, self.events(), 'source_1')
        pipeline.append_event(self.journal, event)
        state = pipeline.replay(self.events(), self.manifest)
        self.assertEqual(pipeline.inspect_state(state)[1], [])
        self.assertEqual(pipeline.first_unresolved(self.manifest, state)['production_id'], 'pv_v2_prod_00002')
        self.client.responses.create.side_effect = None
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        reservations = [e['source_image_id'] for e in self.events() if e['event'] == 'reserved']
        self.assertEqual(reservations, ['source_1', 'source_2'])
        with patch.object(pipeline, 'ROOT', Path(self.temp.name)), \
             patch.object(pipeline.preflight, 'TOTALS', {'train': 3}):
            self.manifest.update(experiment_id='test', checks={})
            summary = pipeline.prepare_reports(self.manifest, {f'source_{i}': {'split': 'train'} for i in (1,2,3)}, {}, self.events())
        self.assertEqual(summary['unresolved_queue_size'], 2)
        self.assertEqual(summary['quarantined_unknown_ids'], ['source_1'])
        self.assertEqual(summary['ordinary_unresolved_count'], 1)

    def test_quarantine_requires_exact_unresolved_transport_reservation(self):
        self.client.responses.create.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        events = self.events()
        event = pipeline.make_quarantine_event(self.manifest, events, 'source_1')
        for key, value in [('production_id', 'other'), ('attempt', 2), ('protocol_sha256', 'other'),
                           ('request_sha256', 'other'), ('reservation_sha256', 'other'),
                           ('remote_outcome', 'completed'), ('automatic_resend_prohibited', False)]:
            changed = dict(event, **{key: value})
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pipeline.replay(events + [changed], self.manifest)
        for field, value in [('http_status', 429), ('error_type', 'AuthenticationError')]:
            altered = copy.deepcopy(events)
            altered[-1][field] = value
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                pipeline.replay(altered + [event], self.manifest)
        with self.assertRaises(RuntimeError):
            pipeline.replay(events + [event, dict(event='response', source_image_id='source_1', attempt=1,
                protocol_sha256='test_protocol')], self.manifest)

    def test_resolved_record_cannot_be_quarantined(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.make_quarantine_event(self.manifest, self.events(), 'source_1')

    def test_new_unquarantined_unknown_still_stops_execution(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = TimeoutError()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        pipeline.append_event(self.journal, pipeline.make_quarantine_event(self.manifest, self.events(), 'source_1'))
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 2)

    def test_terminal_server_error_is_unresolved_and_next_record_proceeds(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        error = type('InternalServerError', (Exception,), {'status_code': 500})()
        self.client.responses.create.side_effect = error
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        event = pipeline.make_terminal_event(self.manifest, self.events(), 'source_1')
        pipeline.append_event(self.journal, event)
        state = pipeline.replay(self.events(), self.manifest)
        self.assertEqual(pipeline.inspect_state(state)[1], [])
        self.assertEqual(pipeline.first_request_eligible(self.manifest, state)['production_id'], 'pv_v2_prod_00002')
        self.client.responses.create.side_effect = None
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        self.assertEqual([e['source_image_id'] for e in self.events() if e['event'] == 'reserved'], ['source_1', 'source_2'])
        self.manifest.update(experiment_id='test', checks={})
        with patch.object(pipeline, 'ROOT', Path(self.temp.name)), patch.object(pipeline.preflight, 'TOTALS', {'train': 2}):
            summary = pipeline.prepare_reports(self.manifest, {'source_1': {'split': 'train'}, 'source_2': {'split': 'train'}}, {}, self.events())
        self.assertEqual(summary['terminal_nonretryable_ids'], ['source_1'])
        self.assertEqual(summary['unresolved_queue_size'], 1)

    def test_terminal_event_rejects_wrong_identity_and_resolved_record(self):
        error = type('InternalServerError', (Exception,), {'status_code': 500})()
        self.client.responses.create.side_effect = error
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        events = self.events()
        event = pipeline.make_terminal_event(self.manifest, events, 'source_1')
        for key, value in [('source_image_id', 'other'), ('production_id', 'other'), ('attempt', 2),
                           ('protocol_sha256', 'other'), ('request_sha256', 'other'), ('reservation_sha256', 'other'),
                           ('error_type', 'other'), ('http_status', 503), ('reason', 'other'),
                           ('automatic_retry_prohibited', False)]:
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                pipeline.replay(events + [dict(event, **{key: value})], self.manifest)
        self.assertEqual(len(pipeline.replay(events + [event], self.manifest)['source_1']), 1)
        self.journal.unlink()
        self.client.responses.create.side_effect = None
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.make_terminal_event(self.manifest, self.events(), 'source_1')

    def test_new_unclassified_failure_after_terminal_still_blocks(self):
        self.manifest['queue'].append(dict(source_image_id='source_2', production_id='pv_v2_prod_00002',
            image_path='fixture2.png', image_sha256='fixture_hash'))
        self.client.responses.create.side_effect = type('InternalServerError', (Exception,), {'status_code': 500})()
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        pipeline.append_event(self.journal, pipeline.make_terminal_event(self.manifest, self.events(), 'source_1'))
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 2)

    def test_model_mismatch_blocks_retry(self):
        self.client.responses.create.return_value = response(model='unexpected_snapshot')
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 1)
        self.assertEqual(self.events()[-1]['event'], 'response')

    def test_incomplete_response_blocks_retry(self):
        self.client.responses.create.return_value = response(completed=False)
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                pipeline.execute(self.manifest, self.client)
        self.assertEqual(self.client.responses.create.call_count, 1)

    def test_snapshot_access_failure_precedes_journal_creation(self):
        def unavailable_after_snapshot(model):
            snapshots = list((self.journal.parent / 'execution_provenance' / 'source_snapshots').glob('*.py'))
            self.assertEqual(len(snapshots), 1)
            self.assertEqual(snapshots[0].read_bytes(), Path(pipeline.__file__).read_bytes())
            raise RuntimeError('not accessible')
        self.client.models.retrieve.side_effect = unavailable_after_snapshot
        with self.assertRaises(RuntimeError):
            pipeline.execute(self.manifest, self.client)
        self.assertFalse(self.journal.exists())
        provenance_files = list((self.journal.parent / 'execution_provenance').glob('*.json'))
        self.assertEqual(len(provenance_files), 1)
        self.assertEqual(json.loads(provenance_files[0].read_text())['first_selected_production_id'], 'pv_v2_prod_00001')
        self.client.responses.create.assert_not_called()

    def test_tampered_reservation_provenance_is_rejected(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        events[0]['execution_provenance']['max_records'] = 2
        with self.assertRaises(RuntimeError):
            pipeline.replay(events, self.manifest)

    def test_current_reservation_requires_both_provenance_fields_and_version(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        for keys in [('execution_provenance',), ('execution_provenance_sha256',),
                     ('execution_provenance', 'execution_provenance_sha256'),
                     ('reservation_schema_version', 'execution_provenance', 'execution_provenance_sha256')]:
            damaged = copy.deepcopy(events)
            for key in keys:
                del damaged[0][key]
            with self.subTest(keys=keys), self.assertRaises(RuntimeError):
                pipeline.replay(damaged, self.manifest)
        self.assertTrue(pipeline.inspect_state(pipeline.replay(events, self.manifest))[0])

    def test_durable_provenance_missing_altered_and_forged(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        reservation = events[0]
        path = self.journal.parent / 'execution_provenance' / (reservation['execution_provenance_sha256'] + '.json')
        original = path.read_text()
        path.unlink()
        with self.assertRaises(RuntimeError):
            pipeline.replay(events, self.manifest)
        path.write_text(original)
        altered = json.loads(original)
        altered['max_records'] = 10
        path.write_text(json.dumps(altered))
        with self.assertRaises(RuntimeError):
            pipeline.replay(events, self.manifest)
        path.write_text(original)
        forged = copy.deepcopy(events)
        forged[0]['execution_provenance']['max_records'] = 10
        forged[0]['execution_provenance_sha256'] = pipeline.hash_json(forged[0]['execution_provenance'])
        with self.assertRaises(RuntimeError):
            pipeline.replay(forged, self.manifest)

    def test_source_snapshot_missing_altered_and_identity_mismatch(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        provenance = events[0]['execution_provenance']
        path = self.journal.parent / 'execution_provenance' / 'source_snapshots' / (provenance['current_runner_sha256'] + '.py')
        original = path.read_bytes()
        path.unlink()
        with self.assertRaises(RuntimeError):
            pipeline.replay(events, self.manifest)
        path.write_bytes(original + b'changed')
        with self.assertRaises(RuntimeError):
            pipeline.replay(events, self.manifest)
        path.write_bytes(original)
        forged = copy.deepcopy(events)
        forged[0]['execution_provenance']['source_snapshot_sha256'] = '0' * 64
        forged[0]['execution_provenance_sha256'] = pipeline.hash_json(forged[0]['execution_provenance'])
        path_json = self.journal.parent / 'execution_provenance' / (forged[0]['execution_provenance_sha256'] + '.json')
        path_json.write_text(json.dumps(forged[0]['execution_provenance']))
        with self.assertRaises(RuntimeError):
            pipeline.replay(forged, self.manifest)

    def test_missing_required_provenance_field_fails_even_with_matching_file(self):
        self.client.responses.create.return_value = response()
        pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        for field in ('source_snapshot_sha256', 'validator_sha256', 'max_records'):
            forged = copy.deepcopy(events)
            del forged[0]['execution_provenance'][field]
            digest = pipeline.hash_json(forged[0]['execution_provenance'])
            forged[0]['execution_provenance_sha256'] = digest
            path = self.journal.parent / 'execution_provenance' / (digest + '.json')
            path.write_text(json.dumps(forged[0]['execution_provenance']))
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                pipeline.replay(forged, self.manifest)

    def test_legacy_requires_explicit_recognition_of_event_identity(self):
        legacy = dict(event='reserved', source_image_id='source_1', attempt=1, protocol_sha256='test_protocol')
        with self.assertRaises(RuntimeError):
            pipeline.replay([legacy], self.manifest)
        with patch.object(pipeline, 'VERIFIED_LEGACY_RESERVATION_HASHES', frozenset([pipeline.hash_json(legacy)])):
            self.assertEqual(len(pipeline.replay([legacy], self.manifest)['source_1']), 1)

    def test_restart_retry_can_use_new_execution_source(self):
        runner = Path(self.temp.name) / 'runner.py'
        runner.write_text('first version')
        real_append = pipeline.append_event
        def interrupt_before_retry(path, event):
            if event['event'] == 'reserved' and event['attempt'] == 2:
                raise OSError('interrupt before next reservation')
            real_append(path, event)
        self.client.responses.create.side_effect = [response(False), response()]
        with patch.object(pipeline, '__file__', str(runner)):
            with patch.object(pipeline, 'append_event', side_effect=interrupt_before_retry), self.assertRaises(OSError):
                pipeline.execute(self.manifest, self.client, max_records=1)
            runner.write_text('second version')
            pipeline.execute(self.manifest, self.client, max_records=1)
        events = self.events()
        reservations = [e for e in events if e['event'] == 'reserved']
        self.assertNotEqual(reservations[0]['execution_provenance_sha256'], reservations[1]['execution_provenance_sha256'])
        for reservation, content in zip(reservations, (b'first version', b'second version')):
            sha = reservation['execution_provenance']['current_runner_sha256']
            self.assertEqual((self.journal.parent / 'execution_provenance' / 'source_snapshots' / (sha + '.py')).read_bytes(), content)
        self.assertTrue(pipeline.inspect_state(pipeline.replay(events, self.manifest))[0])

    def test_torn_journal_is_not_discarded(self):
        self.journal.write_bytes(b'{"event":"reserved"')
        with self.assertRaises(RuntimeError):
            pipeline.read_events(self.journal)

    def test_wrong_protocol_and_unreserved_response_rejected(self):
        for event in [dict(event='reserved', source_image_id='source_1', attempt=1, protocol_sha256='wrong'),
                      dict(event='response', source_image_id='source_1', attempt=1, protocol_sha256='test_protocol')]:
            with self.assertRaises(RuntimeError):
                pipeline.replay([event], self.manifest)

    def test_payload_contains_no_metadata(self):
        payload = pipeline.make_request('frozen prompt', 'pv_v2_prod_00001', b'pixels')
        self.assertEqual([c['text'] for c in payload['input'][0]['content'] if c['type']=='input_text'],
                         ['frozen prompt', 'pv_v2_prod_00001'])
        self.assertNotIn('source_1', json.dumps(payload))
        self.assertNotIn('hidden_ground_truth_class', json.dumps(payload))
        self.assertEqual(payload['model'], pipeline.SNAPSHOT)


if __name__ == '__main__':
    unittest.main()
