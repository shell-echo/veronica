import copy
import importlib.util
import json
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / 't2_t3_bounded_runtime'))
import boundary
import fixtures
import transport
spec = importlib.util.spec_from_file_location('t7_runtime', HERE / 'run.py')
run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.events, self.authority = fixtures.inputs('unit-run')
        self.exporter = boundary.MemoryExporter()
        self.p = boundary.Projection(self.events, self.exporter)

    def test_reference_all_twelve_groups(self):
        result = fixtures.matrix(self.exporter, 'unit-run', ['duplicate-delivery'])
        self.assertEqual([x['fixture'] for x in result], list(fixtures.GROUPS))
        self.assertEqual(len(result[10]['data']), 170)
        self.assertEqual(len(set(x['authority_digest'] for x in result)), 1)

    def test_golden_projection_and_redaction(self):
        root = self.p.project(self.events[0]); model = self.p.project(self.events[1])
        self.assertEqual(root['spanId'], '0000000000000001')
        self.assertEqual(root['parentSpanId'], '')
        self.assertEqual(model['parentSpanId'], root['spanId'])
        self.assertEqual({a['key'] for a in model['attributes']}, boundary.SAFE_ATTRIBUTES)
        self.assertNotIn(b'T7_SYNTHETIC', boundary.canonical(model))
        self.assertEqual(model['startTimeUnixNano'], '1000010000')

    def test_oracle_is_not_mutable_by_caller(self):
        self.events[0]['heads'][0] = 'forged'
        with self.assertRaises(ValueError):
            self.p.emit(self.events[:1])
        self.assertEqual(self.exporter.calls, 0)

    def test_policy_before_transport(self):
        before = self.authority
        for sampling in ('zero',):
            self.assertEqual(self.p.emit(self.events, sampling)['status'], 'suppressed')
        self.p.emit(self.events, no_export=True)
        self.assertEqual(self.exporter.calls, 0)
        self.assertEqual(self.authority, before)

    def test_invalid_identity_cannot_hide_behind_no_export(self):
        event = copy.deepcopy(self.events[0]); event['trace'] = 'f' * 32
        with self.assertRaises(ValueError):
            self.p.emit([event], no_export=True)

    def test_all_invalid_variants_prevent_transport(self):
        for e in self.events:
            for _, bad in fixtures.bad_variants(e):
                with self.assertRaises(ValueError):
                    self.p.emit([bad])
        self.assertEqual(self.exporter.calls, 0)

    def test_failure_modes_leave_authority_intact(self):
        for mode in ('reject', 'unavailable', 'timeout', 'backpressure', 'connection-loss'):
            self.exporter.mode = mode
            self.assertEqual(self.p.emit(self.events)['status'], 'export-failed')
        self.assertEqual(json.loads(self.authority)['usage'], [{'id': 'unit-run-usage', 'units': 7}])

    def test_malicious_exporter_cannot_mutate_oracle(self):
        def mutate(payload):
            payload.clear()
            raise RuntimeError('hostile sink')
        self.exporter.send = mutate
        self.p.emit(self.events)
        self.assertEqual(self.p.project(self.events[0])['name'], 'execution')

    def test_extra_and_duplicate_capture_fields(self):
        self.p.emit(self.events[:1])
        data = self.exporter.records[0]['payload']
        data['resourceSpans'][0]['resource'] = {'attributes': [{'key': 'secret', 'value': {}}]}
        with self.assertRaises(ValueError):
            boundary.flatten(data)

    def test_unexpected_successful_failure_is_not_pass(self):
        self.exporter.send = lambda payload: self.exporter.records.append({'mode': self.exporter.mode, 'payload': payload})
        with self.assertRaisesRegex(AssertionError, 'failure silently succeeded'):
            fixtures.matrix(self.exporter, 'unit-run', ['duplicate-delivery'])


class RuntimeTests(unittest.TestCase):
    def test_config_uses_unix_and_no_internal_listener_or_queue(self):
        c = transport.config(12345, 'fixture')
        self.assertEqual(set(c['receivers']['otlp']['protocols']), {'http'})
        self.assertEqual(c['receivers']['otlp']['protocols']['http']['transport'], 'unix')
        self.assertEqual(c['service']['telemetry']['metrics'], {'level': 'none', 'readers': []})
        self.assertEqual(c['exporters']['otlp_http']['sending_queue'], {'enabled': False})
        self.assertEqual(c['exporters']['otlp_http']['retry_on_failure'], {'enabled': False})

    def test_policy_has_no_tcp_inbound_or_wildcard_outbound(self):
        with patch.object(transport.control, 'policy', return_value='base\n'):
            p = transport.policy(Path('/bin/fixture'), Path('/task'), 12345)
        self.assertNotIn('local tcp', p)
        self.assertNotIn('localhost:*', p)
        self.assertIn('localhost:12345', p)
        self.assertIn('"/task/receiver.sock"', p)

    def test_terminal_timeout_never_publishes(self):
        with patch.object(run.signal, 'signal'), patch.object(run.signal, 'setitimer'), \
             patch.object(run, 'cleanup', side_effect=run.TerminalTimeout()), \
             patch.object(run.terminal, 'exclusive_json') as publish:
            with self.assertRaises(run.TerminalTimeout):
                run.finish({'errors': []}, None, None, [], None)
            publish.assert_not_called()

    def test_raw_first_and_reduction_error_unknown(self):
        writes = []
        r = {'errors': [], 'cleanup': True, 'runs': []}
        with patch.object(run.signal, 'signal'), patch.object(run.signal, 'setitimer'), \
             patch.object(run, 'cleanup'), patch.object(run, 'reduce_result', side_effect=ValueError('bad reducer')), \
             patch.object(run.terminal, 'exclusive_json', side_effect=lambda p, v: writes.append((p.name, copy.deepcopy(v)))):
            self.assertEqual(run.finish(r, None, None, [], None), 2)
        self.assertEqual([w[0] for w in writes], ['OBSERVATION.json', 'RESULT.json'])
        self.assertNotIn('proposed_T7', writes[0][1])
        self.assertEqual(writes[1][1]['proposed_T7'], 'unknown')

    def test_cleanup_error_forces_unknown(self):
        r = {'errors': [], 'cleanup': False, 'runs': []}
        with patch.object(run.signal, 'signal'), patch.object(run.signal, 'setitimer'), \
             patch.object(run, 'cleanup', side_effect=RuntimeError('alive')), \
             patch.object(run.terminal, 'exclusive_json'):
            self.assertEqual(run.finish(r, None, None, [], None), 2)
        self.assertFalse(r['cleanup'])

    def test_secret_scan_and_no_delete_when_child_cleanup_fails(self):
        with self.assertRaises(RuntimeError):
            run.scan_bytes(fixtures.SENTINELS[0].encode())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); ps = Mock(); ps.close.side_effect = RuntimeError('alive')
            with self.assertRaises(RuntimeError):
                run.cleanup({'cleanup': False}, root, ps, [])
            self.assertTrue(root.exists())

    def test_no_execution_without_matching_review(self):
        with patch.object(run, 'preflight', return_value=(None, None)), \
             patch.object(run, 'candidate_digest', return_value='correct'), \
             patch.object(run.terminal, 'exclusive_json') as publish:
            with self.assertRaises(ValueError):
                run.execute('wrong')
            publish.assert_not_called()

    def test_free_disk_before_start(self):
        with patch.object(run, 'preflight', return_value=(None, None)), \
             patch.object(run, 'candidate_digest', return_value='correct'), \
             patch.object(run.shutil, 'disk_usage', return_value=Mock(free=0)), \
             patch.object(run.terminal, 'exclusive_json') as publish:
            with self.assertRaises(RuntimeError):
                run.execute('correct')
            publish.assert_not_called()

    def test_reducer_exact_six_run_identity_and_fixtures(self):
        spec = importlib.util.spec_from_file_location('f1_unit', run.BASE / 'runner.py')
        f1 = importlib.util.module_from_spec(spec); sys.modules[spec.name] = f1; spec.loader.exec_module(f1)
        r = {'errors': [], 'cleanup': True, 'ports': [12345], 'runs': []}
        for family in run.FAMILIES:
            prefix = 't7-' + ('collector' if family == run.FAMILIES[0] else 'reference')
            for i in range(3):
                r['runs'].append(dict(family=family, index=i, run_id=prefix+'-'+str(i), outcome='pass',
                    schedule=['duplicate-delivery'], observations=[{'fixture': g} for g in fixtures.GROUPS]))
        self.assertEqual(run.reduce_result(r, f1), 'pass')
        r['runs'][0]['run_id'] = r['runs'][1]['run_id']
        self.assertEqual(run.reduce_result(r, f1), 'unknown')
        r['runs'].pop()
        self.assertEqual(run.reduce_result(r, f1), 'unknown')


if __name__ == '__main__':
    unittest.main()
