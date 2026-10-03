"""CT04 source closure and adversarial grouping/provenance tests; no runtime claims."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_composition as v
import run as launcher
CHECKS = ROOT.parents[3] / 'plans/contract_foundation/.checks'


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        CHECKS.mkdir(parents=True, exist_ok=True)
        cls.schemas = v.Schemas()
        cls.catalog_data = v.common.read_json(ROOT / 'catalog.json')
        cls.catalog = v.Catalog(cls.catalog_data)
        cls.envelope = v.common.read_json(ROOT / 'fixtures/boundaries.json')
        cls.context = cls.envelope['context']
        cls.cases = {c['id']: c for c in cls.envelope['cases']}
        cls.snapshot = v.Snapshot(cls.context, cls.schemas, cls.catalog)

    def value(self, name): return copy.deepcopy(self.cases[name]['input'])

    def rejected(self, layer, code, function, *args):
        with self.assertRaises(v.Rejection) as caught: function(*args)
        self.assertEqual((caught.exception.layer, caught.exception.code), (layer, code))

    def snapshot_reject(self, data, code):
        self.rejected('semantic', code, v.Snapshot, data, self.schemas, self.catalog)

    def test_all_fixtures_offline_non_granting_and_side_effect_free(self):
        before = copy.deepcopy(self.context)
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = v.run_fixtures()
        self.assertEqual(result['fixtures'], 56)
        self.assertEqual(sum(result['catalog_rows'].values()), 41)
        self.assertEqual(result['writer_exclusions'], 6)
        for field in ('operation_authorized', 'platform_gate', 'state_changed'): self.assertIs(result[field], False)
        self.assertEqual(self.context, before)

    def test_every_source_row_and_every_column_is_exact(self):
        for table, key in v.TABLE_KEYS.items():
            for row in self.catalog_data[table]:
                value = {'table': table, 'key': row[key], 'row': row}
                self.assertEqual(self.snapshot.evaluate('rule', value), 'source-rule-preserved')
                for field in row:
                    bad = copy.deepcopy(value); bad['row'][field] += ' modified'
                    self.rejected('semantic', 'source-rule', self.snapshot.evaluate, 'rule', bad)

    def test_catalog_row_order_columns_and_exclusions_cannot_drift(self):
        for table in (*v.TABLES, 'writer_exclusions'):
            for mode in ('drop', 'reverse', 'edit'):
                data = copy.deepcopy(self.catalog_data)
                if mode == 'drop': data[table].pop()
                elif mode == 'reverse': data[table].reverse()
                elif table == 'writer_exclusions': data[table][0] += ' drift'
                else: data[table][0]['new-authority'] = 'runner'
                self.rejected('semantic', 'source-projection-drift', v.Catalog, data)

    def test_catalog_object_key_order_is_transport_only(self):
        data = copy.deepcopy(self.catalog_data)
        for table in v.TABLES:
            data[table] = [dict(reversed(list(row.items()))) for row in data[table]]
        catalog = v.Catalog(data)
        self.assertEqual(catalog.row('owners', 'Execution')['Sole authoritative writer'], 'Execution Authority')

    def test_independent_literal_source_writers_and_exclusions(self):
        self.assertEqual(self.catalog.row('owners', 'Audit')['Sole authoritative writer'], 'Audit Append Authority')
        self.assertEqual(self.catalog.row('owners', 'Recording')['Sole authoritative writer'], 'Recording Append Authority')
        self.assertEqual(self.catalog.row('owners', 'Telemetry')['Sole authoritative writer'], 'no domain fact writer; each producer owns only its observation stream')
        self.assertIn('one authority context only', self.catalog_data['writer_exclusions'][-1])
        self.assertIn('not over the audited state', self.catalog.row('layers', 'Audit')['Authority'])
        self.assertIn('no success fact', self.catalog_data['failures'][0]['Durable knowledge required'])

    def test_catalog_and_snapshot_detach_all_mutable_input(self):
        data = copy.deepcopy(self.catalog_data); catalog = v.Catalog(data)
        data['owners'][3]['Sole authoritative writer'] = 'gateway'
        catalog.row('owners', 'Execution').clear()
        self.assertEqual(catalog.row('owners', 'Execution')['Sole authoritative writer'], 'Execution Authority')
        data = copy.deepcopy(self.context); snapshot = v.Snapshot(data, self.schemas, catalog)
        for group in data: data[group].clear()
        snapshot.entry('messages', 'fixture.message').clear()
        snapshot.source(self.context['sources'][0]['ref']).clear()
        self.assertEqual(snapshot.evaluate('inbox', self.value('inbox-replay-preserves-result')), 'existing-receipt-preserved')

    def test_publication_preserves_each_concrete_owner(self):
        for context, owner in v.OWNERS.items():
            data = copy.deepcopy(self.context)
            # Use independent message-free context so other declared consumer bindings stay coherent.
            data = {key: [] for key in data}
            ref = {'id': 'fixture.one', 'revision': 'r1', 'digest': 'sha256:' + 'a' * 64}
            data['sources'] = [{'ref': ref, 'context': context, 'available': True}]
            snapshot = v.Snapshot(data, self.schemas, self.catalog)
            value = {'source': ref, 'outbox_source': ref, 'source_writer': owner, 'outbox_writer': owner,
                     'source_transaction': 'tx', 'outbox_transaction': 'tx'}
            self.assertEqual(snapshot.evaluate('publication', value), 'publication-grouping-consistent')
            for wrong in ['Publication Reliability Authority', 'Inbox Reliability Authority', 'Gateway', 'Reconciler', 'Telemetry']:
                for field in ('source_writer', 'outbox_writer'):
                    self.rejected('semantic', 'wrong-writer', snapshot.evaluate, 'publication', {**value, field: wrong})

    def test_every_source_reference_dimension_must_resolve(self):
        original = self.value('publication-owned-pair')
        for outer in ('source', 'outbox_source'):
            for field in ('id', 'revision', 'digest'):
                value = copy.deepcopy(original)
                value[outer][field] = 'sha256:' + 'f' * 64 if field == 'digest' else 'fixture.wrong'
                self.rejected('semantic', 'source-binding' if field == 'digest' else 'unknown-source', self.snapshot.evaluate, 'publication', value)
        value = {**original, 'outbox_source': self.context['sources'][3]['ref']}
        self.rejected('semantic', 'outbox-source', self.snapshot.evaluate, 'publication', value)

    def test_publication_transaction_split_cannot_pass(self):
        value = self.value('publication-owned-pair'); value['outbox_transaction'] += '.other'
        self.rejected('semantic', 'split-transaction', self.snapshot.evaluate, 'publication', value)

    def test_inbox_message_bindings_cannot_be_substituted(self):
        original = self.value('inbox-replay-preserves-result')
        for field in ('source', 'payload_digest', 'destination', 'consumer_context'):
            value = copy.deepcopy(original)
            value['message'][field] = {'source': self.context['sources'][3]['ref'], 'payload_digest': 'sha256:' + 'e' * 64,
                                       'destination': 'other', 'consumer_context': 'Execution'}[field]
            self.rejected('semantic', 'message-binding', self.snapshot.evaluate, 'inbox', value)
        self.rejected('semantic', 'duplicate-outcome-conflict', self.snapshot.evaluate, 'inbox', {**original, 'result': self.context['sources'][2]['ref']})

    def test_inbox_attempt_and_final_fact_writers_are_distinct(self):
        original = self.value('inbox-replay-preserves-result')
        for field in ('receipt_writer', 'successor_writer', 'watermark_writer'):
            self.rejected('semantic', 'wrong-writer', self.snapshot.evaluate, 'inbox', {**original, field: 'Inbox Reliability Authority'})
        self.rejected('semantic', 'wrong-attempt-writer', self.snapshot.evaluate, 'inbox', {**original, 'attempt_writer': original['receipt_writer']})

    def test_inbox_every_atomic_member_and_consumer_context(self):
        original = self.value('inbox-replay-preserves-result')
        for field in ('receipt_transaction', 'successor_transaction', 'watermark_transaction', 'outbox_transaction'):
            self.rejected('semantic', 'split-transaction', self.snapshot.evaluate, 'inbox', {**original, field: 'another.tx'})
        self.rejected('semantic', 'consumer-context', self.snapshot.evaluate, 'inbox', {**original, 'result': self.context['sources'][3]['ref']})
        no_outbox = {**original, 'outbox_transaction': None}
        self.assertEqual(self.snapshot.evaluate('inbox', no_outbox), 'existing-receipt-preserved')

    def test_duplicate_declarations_and_source_versions_fail(self):
        for group in ('messages', 'cuts', 'recordings', 'events'):
            data = copy.deepcopy(self.context); data[group].append(copy.deepcopy(data[group][0]))
            self.snapshot_reject(data, 'duplicate-declaration')
        data = copy.deepcopy(self.context); data['sources'].append(copy.deepcopy(data['sources'][0]))
        data['sources'][-1]['ref']['digest'] = 'sha256:' + 'f' * 64
        self.snapshot_reject(data, 'duplicate-source')
        data = copy.deepcopy(self.context); data['receipts'].append(copy.deepcopy(data['receipts'][0]))
        self.snapshot_reject(data, 'duplicate-receipt')

    def test_snapshot_declared_receipts_and_cuts_cannot_conflict(self):
        data = copy.deepcopy(self.context); data['receipts'][0]['payload_digest'] = 'sha256:' + 'f' * 64
        self.snapshot_reject(data, 'message-conflict')
        data = copy.deepcopy(self.context); data['receipts'][0]['result'] = data['sources'][0]['ref']
        self.snapshot_reject(data, 'consumer-context')
        data = copy.deepcopy(self.context); data['cuts'][0]['sources'].append(copy.deepcopy(data['cuts'][0]['sources'][0]))
        self.snapshot_reject(data, 'duplicate-cut-source')
        data = copy.deepcopy(self.context); data['cuts'][0]['sources'][0]['digest'] = 'sha256:' + 'f' * 64
        self.snapshot_reject(data, 'source-binding')

    def test_unknown_declaration_and_missing_recording_integrity(self):
        for group in ('messages', 'cuts', 'recordings', 'events'):
            self.rejected('semantic', 'unknown-declaration', self.snapshot.entry, group, 'missing')
        data = copy.deepcopy(self.context); data['recordings'][0]['integrity_digest'] = None
        self.snapshot_reject(data, 'recording-presence')

    def test_audit_local_and_cross_context_obligations(self):
        local = self.value('audit-local-grouped'); cross = self.value('audit-cross-missing-visible')
        self.rejected('semantic', 'audit-local-atomicity', self.snapshot.evaluate, 'audit', {**local, 'audit_transaction': 'other'})
        self.rejected('semantic', 'audit-presence', self.snapshot.evaluate, 'audit', {**local, 'record_source': None})
        self.rejected('shape', 'audit-local-branch', self.snapshot.evaluate, 'audit', {**local, 'obligation_source': local['action']})
        for change in ({'obligation_source': None}, {'obligation_durable': False}):
            self.rejected('semantic', 'expected-audit-unresolved', self.snapshot.evaluate, 'audit', {**cross, **change})
        self.assertEqual(self.snapshot.evaluate('audit', cross), 'audit-missing-append-visible')

    def test_audit_cross_obligation_is_local_and_append_is_separate(self):
        missing = self.value('audit-cross-missing-visible')
        for transaction in (None, 'other.transaction'):
            self.rejected('semantic', 'audit-obligation-split', self.snapshot.evaluate, 'audit',
                          {**missing, 'obligation_transaction': transaction})
        appended = self.value('audit-cross-appended')
        self.rejected('semantic', 'audit-cross-transaction', self.snapshot.evaluate, 'audit',
                      {**appended, 'audit_transaction': appended['action_transaction']})
        local = self.value('audit-local-grouped')
        self.rejected('shape', 'audit-local-branch', self.snapshot.evaluate, 'audit',
                      {**local, 'obligation_transaction': local['action_transaction']})
        self.assertEqual(self.snapshot.evaluate('audit', appended), 'audit-binding-consistent')

    def test_audit_record_and_obligation_bind_exact_action(self):
        for name, field in [('audit-local-grouped', 'record_source'), ('audit-cross-missing-visible', 'obligation_source')]:
            value = self.value(name); value[field] = self.context['sources'][3]['ref']
            self.rejected('semantic', 'audit-source', self.snapshot.evaluate, 'audit', value)
        value = self.value('audit-local-grouped'); value['writer'] = 'Execution Authority'
        self.rejected('semantic', 'wrong-audit-writer', self.snapshot.evaluate, 'audit', value)

    def test_recording_all_declared_metadata_is_bound(self):
        original = self.value('recording-bound-complete')
        substitutions = {'cut_id': 'other', 'present': False, 'integrity_digest': 'sha256:' + 'f' * 64,
                         'classification': 'public', 'transform': 'other', 'transform_available': False,
                         'gaps': ['new-gap'], 'duplicates': []}
        for field, value in substitutions.items():
            bad = copy.deepcopy(original); bad['recording'][field] = value
            self.rejected('semantic', 'recording-binding', self.snapshot.evaluate, 'recording', bad)
        self.rejected('semantic', 'wrong-recording-writer', self.snapshot.evaluate, 'recording', {**original, 'writer': 'Telemetry'})

    def test_cut_completeness_order_and_watermark_bind_both_consumers(self):
        for name, check in [('recording-bound-complete', 'recording'), ('event-source-stream-bound', 'event')]:
            original = self.value(name)
            for mode in ('drop', 'add', 'reverse', 'watermark', 'id'):
                bad = copy.deepcopy(original)
                if mode == 'drop': bad['source_cut']['sources'].pop()
                elif mode == 'add': bad['source_cut']['sources'].append(self.context['sources'][1]['ref'])
                elif mode == 'reverse': bad['source_cut']['sources'].reverse()
                else: bad['source_cut'][mode] = 'other'
                self.rejected('semantic', 'source-cut-binding', self.snapshot.evaluate, check, bad)

    def test_recording_gaps_and_regeneration_require_declared_inputs(self):
        for name in ('recording-explicit-partial', 'recording-explicit-unavailable'):
            value = self.value(name); value['claim_complete'] = True
            self.rejected('semantic', 'recording-incomplete', self.snapshot.evaluate, 'recording', value)
        for name in ('recording-missing-source-regeneration', 'recording-missing-transform-regeneration'):
            self.rejected('semantic', 'regeneration-unresolved', self.snapshot.evaluate, 'recording', self.value(name))
        self.assertEqual(self.snapshot.evaluate('recording', self.value('recording-regeneration-inputs')), 'recording-bindings-preserved')

    def test_event_envelope_and_all_observations_are_bound(self):
        original = self.value('event-source-stream-bound')
        for field in ('cut_id', 'stream', 'cursor', 'payload_digest', 'retention_policy', 'projection_version', 'gaps', 'duplicates', 'reordered', 'replayed'):
            bad = copy.deepcopy(original)
            old = bad['event'][field]
            bad['event'][field] = not old if type(old) is bool else ([] if old else ['new']) if type(old) is list else 'sha256:' + 'f' * 64 if field == 'payload_digest' else 'other'
            self.rejected('semantic', 'event-binding', self.snapshot.evaluate, 'event', bad)

    def test_event_stream_gap_writer_and_source_fact_are_separate(self):
        value = self.value('event-source-stream-bound')
        for field, new, code in [('ordering_scope', 'global', 'stream-order-scope'), ('writer', 'Execution Authority', 'wrong-event-writer'), ('claim_source_state', True, 'event-not-state')]:
            self.rejected('semantic', code, self.snapshot.evaluate, 'event', {**value, field: new})
        value = self.value('event-explicit-gap'); value['claim_gap_free'] = True
        self.rejected('semantic', 'event-gap-hidden', self.snapshot.evaluate, 'event', value)

    def test_all_symbolic_forbidden_inferences_reject_without_state_mutation(self):
        before = copy.deepcopy(self.snapshot._data)
        probes = [case for case in self.envelope['cases'] if case['check'] == 'probe']
        self.assertEqual(len(probes), 15)
        for case in probes:
            self.rejected('semantic', case['expected']['code'], self.snapshot.evaluate, 'probe', case['input'])
        self.assertEqual(self.snapshot._data, before)

    def test_all_known_but_wrong_fixture_sources_reject(self):
        sources = {case['source'] for case in self.envelope['cases']}
        for case in self.envelope['cases']:
            v.validate_source(case)
            for source in sources - {case['source']}:
                self.rejected('semantic', 'fixture-source', v.validate_source, {**case, 'source': source})

    def test_each_check_has_closed_required_fields(self):
        names = ['source-owners', 'publication-owned-pair', 'inbox-replay-preserves-result', 'audit-local-grouped', 'recording-bound-complete', 'event-source-stream-bound', 'gateway_owns_decision']
        for name in names:
            case = self.cases[name]
            for key in case['input']:
                value = copy.deepcopy(case['input']); del value[key]
                self.rejected('shape', 'schema', self.snapshot.evaluate, case['check'], value)
            self.rejected('shape', 'schema', self.snapshot.evaluate, case['check'], {**case['input'], 'grant': True})
        self.rejected('shape', 'unknown-check', self.snapshot.evaluate, 'unknown', {})

    def test_all_digest_fields_reject_suffixes_and_noncanonical_tokens(self):
        entries = [('ref', self.context['sources'][0]['ref'], 'digest'),
                   ('message', self.context['messages'][0], 'payload_digest'),
                   ('receipt', self.context['receipts'][0], 'payload_digest'),
                   ('recording_decl', self.context['recordings'][0], 'integrity_digest'),
                   ('event_decl', self.context['events'][0], 'payload_digest')]
        for definition, original, field in entries:
            good = original[field]
            for bad_token in [good + suffix for suffix in ('\n', '\r', '\r\n', ' ', '\u2028', '0')] + [good[:-1], 'sha256:' + 'A' * 64, 'sha256:' + 'g' * 64]:
                value = copy.deepcopy(original); value[field] = bad_token
                self.rejected('shape', 'schema', self.schemas.check, 'composition', value, definition)
        # Consistently rewriting every reference must not let malformed Digests enter an oracle snapshot.
        data = copy.deepcopy(self.context)
        def poison(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if isinstance(item, str) and item.startswith('sha256:'): value[key] = item + '\n'
                    else: poison(item)
            elif isinstance(value, list):
                for item in value: poison(item)
        poison(data)
        self.rejected('shape', 'schema', v.Snapshot, data, self.schemas, self.catalog)

    def test_json_nfc_and_resource_boundaries(self):
        for raw, layer, code in [(b'{"a":1,"a":2}', 'parse', 'duplicate-key'), (b'\xef\xbb\xbf{}', 'parse', 'bom'), (b'{"x":NaN}', 'parse', 'number-domain')]:
            self.rejected(layer, code, v.common.parse_json, raw)
        value = self.value('publication-owned-pair'); value['source_transaction'] = 'e\u0301'
        self.rejected('canonical', 'nfc', self.snapshot.evaluate, 'publication', value)
        self.rejected('resource', 'size', v.common.parse_json, b' ' * 65537)

    def test_schema_registry_offline_identity_and_closure(self):
        with tempfile.TemporaryDirectory(prefix='ct04-schema-', dir=CHECKS) as tmp:
            root = Path(tmp) / 'schemas'; shutil.copytree(ROOT / 'schemas', root)
            path = root / 'composition.schema.json'; original = path.read_text()
            data = json.loads(original); data['$id'] += '.wrong'; path.write_text(json.dumps(data))
            self.rejected('shape', 'schema-identity', v.Schemas, root)
            data = json.loads(original); data['$defs']['remote'] = {'$ref': 'https://example.invalid/x'}; path.write_text(json.dumps(data))
            self.rejected('shape', 'schema-reference', v.Schemas, root)
            path.write_text(original); (root / 'extra.json').write_text('{}')
            self.rejected('shape', 'schema-closure', v.Schemas, root)

    def test_fixture_closure_duplicates_and_source_error_outside_expected(self):
        with tempfile.TemporaryDirectory(prefix='ct04-fixtures-', dir=CHECKS) as tmp:
            root = Path(tmp) / 'candidate'; shutil.copytree(ROOT, root)
            path = root / 'fixtures/boundaries.json'; original = path.read_text()
            data = json.loads(original)
            data['cases'][0]['source'] = 'bp04.events'
            data['cases'][0]['expected'] = {'outcome': 'reject', 'layer': 'semantic', 'code': 'fixture-source'}
            path.write_text(json.dumps(data))
            self.rejected('semantic', 'fixture-source', v.run_fixtures, root)
            data = json.loads(original); data['cases'][1]['id'] = data['cases'][0]['id']; path.write_text(json.dumps(data))
            self.rejected('semantic', 'duplicate-fixture', v.run_fixtures, root)
            path.write_text(original); (root / 'fixtures/hidden.json').write_text('{}')
            self.rejected('shape', 'fixture-closure', v.run_fixtures, root)

    def test_bootstrap_rejects_bytes_and_links_before_execution(self):
        with tempfile.TemporaryDirectory(prefix='ct04-bootstrap-', dir=CHECKS) as tmp:
            root = Path(tmp); candidate = root / 'composition_v1'; candidate.mkdir()
            source = root / 'surface_v1'; source.mkdir()
            file = source / 'run.py'; file.write_text("raise AssertionError('must never execute')\n")
            with patch.object(launcher, 'ROOT', candidate), self.assertRaisesRegex(RuntimeError, 'byte drift'):
                launcher.load_bootstrap()
            file.unlink(); file.symlink_to(ROOT.parent / 'surface_v1/run.py')
            with patch.object(launcher, 'ROOT', candidate), self.assertRaisesRegex(RuntimeError, 'path drift'):
                launcher.load_bootstrap()

    def test_source_pin_and_malformed_projection_reject(self):
        self.assertEqual(hashlib.sha256((launcher.BLUEPRINT / v.MEMBER).read_bytes()).hexdigest(), v.MEMBER_SHA)
        with patch.object(launcher, 'checked', return_value=b'wrong source'):
            self.rejected('semantic', 'source-table', v.expected_catalog)
        self.rejected('semantic', 'unknown-source-row', self.catalog.row, 'owners', 'Gateway')

    def test_launch_uses_isolation_and_minimal_environment(self):
        class Boundary:
            calls = 0
            def verify_tools(self, root):
                self.calls += 1
                return Path('/fixture/python'), Path('/fixture/site')
        boundary = Boundary()
        with patch.object(launcher, 'load_checked', return_value=boundary), patch.object(launcher.bootstrap, 'blueprint_check'), patch.object(launcher.subprocess, 'run') as run, patch.object(sys, 'argv', ['run.py', 'fixtures']):
            run.return_value.returncode = 0
            self.assertEqual(launcher.main(), 0)
        args, kw = run.call_args
        self.assertEqual(args[0][1:4], ['-I', '-S', '-B'])
        self.assertEqual(kw['env'], {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
        self.assertEqual(boundary.calls, 2)

    def test_unisolated_startup_rejects_before_importing_dependencies(self):
        result = subprocess.run(['/usr/bin/python3', '-B', str(ROOT / 'run.py'), 'fixtures'], capture_output=True, text=True, env={'PATH': '/usr/bin:/bin'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Use trusted host Python -I -S -B', result.stderr)


if __name__ == '__main__': unittest.main()
