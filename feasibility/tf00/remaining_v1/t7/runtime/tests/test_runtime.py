import copy
import importlib.util
import json
import os
from pathlib import Path
import signal
import selectors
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
        r = {'errors': [], 'cleanup': True, 'ports': [12345, 12345, 12346], 'runs': []}
        for family in run.FAMILIES:
            prefix = 't7-' + ('collector' if family == run.FAMILIES[0] else 'reference')
            for i in range(3):
                r['runs'].append(dict(family=family, index=i, run_id=prefix+'-'+str(i), outcome='pass',
                    port=r['ports'][i] if family == run.FAMILIES[0] else None,
                    schedule=['duplicate-delivery'], observations=[{'fixture': g} for g in fixtures.GROUPS]))
        original = f1.derive_hypothesis
        with patch.object(f1, 'derive_hypothesis', wraps=original) as derive:
            self.assertEqual(run.reduce_result(r, f1), 'pass')
            candidates = derive.call_args.args[1]
            self.assertEqual([len(r.resources.listener_endpoints) for c in candidates for r in c.runs], [1,1,1,0,0,0])
            self.assertEqual([r.resources.logical_cpu for c in candidates for r in c.runs], [6,6,6,1,1,1])
            self.assertTrue(all(r.resources.run_minutes == 7 for c in candidates for r in c.runs))
        r['runs'][3]['port'] = 12345
        self.assertEqual(run.reduce_result(r, f1), 'unknown')
        r['runs'][3]['port'] = None
        r['runs'][0]['run_id'] = r['runs'][1]['run_id']
        self.assertEqual(run.reduce_result(r, f1), 'unknown')
        r['runs'].pop()
        self.assertEqual(run.reduce_result(r, f1), 'unknown')

    def test_nonce_is_independent_random_per_run(self):
        values = [transport.capture_nonce() for _ in range(20)]
        self.assertEqual(len(set(values)), 20)
        self.assertTrue(all(len(v) == 32 and len(bytes.fromhex(v)) == 16 for v in values))
        with patch.object(transport.secrets, 'token_hex', return_value='fixture') as random:
            self.assertEqual(transport.capture_nonce(), 'fixture')
            random.assert_called_once_with(16)

    def test_spec_is_digest_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'INPUTS.json').write_text('{}'); (root/'SPEC.md').write_text('one')
            with patch.object(run, 'HERE', root):
                first = run.candidate_digest()
                (root/'SPEC.md').write_text('two')
                self.assertNotEqual(first, run.candidate_digest())

    def test_drain_reads_tail_sentinel_and_eof(self):
        with tempfile.TemporaryDirectory() as tmp:
            ps = run.control.Processes(Path(tmp), seconds=5)
            reader, writer = os.pipe()
            try:
                # Two actual reads required when chunked. No target child is spawned.
                data = b'x' * 4096 + fixtures.SENTINELS[0].encode()
                os.write(writer, data); os.close(writer); writer = None
                stream = os.fdopen(reader, 'rb', buffering=0); os.set_blocking(reader, False)
                child = Mock(pid=123); child.poll.return_value = 0
                ps.children = [child]; ps.logs[123] = [bytearray(), bytearray()]
                ps.selector.register(stream, selectors.EVENT_READ, (child, 0))
                original = os.read
                with patch.object(run.control.os, 'read', side_effect=lambda fd, n: original(fd, min(n, 4096))):
                    ps.tick()
                    self.assertNotIn(fixtures.SENTINELS[0].encode(), ps.logs[123][0])
                    self.assertTrue(ps.selector.get_map())
                    run.drain_outputs(ps)
                self.assertFalse(ps.selector.get_map())
                with self.assertRaises(RuntimeError):
                    run.scan_bytes(ps.logs[123][0])
            finally:
                if writer is not None: os.close(writer)
                ps.close()

    def test_drain_enforces_tail_output_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            ps = run.control.Processes(Path(tmp), seconds=5)
            reader, writer = os.pipe()
            try:
                os.write(writer, b'tail'); os.close(writer); writer = None
                stream = os.fdopen(reader, 'rb', buffering=0); os.set_blocking(reader, False)
                child = Mock(pid=123); child.poll.return_value = 0
                ps.children = [child]; ps.logs[123] = [bytearray(1 << 20), bytearray()]
                ps.selector.register(stream, selectors.EVENT_READ, (child, 0))
                with self.assertRaisesRegex(RuntimeError, 'child output cap'):
                    run.drain_outputs(ps)
            finally:
                if writer is not None: os.close(writer)
                ps.close()

    def test_acquisition_cleanup_and_unknown_on_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'owned'; path.mkdir(); (path/'artifact').write_text('fixture')
            r = {'cleanup': False}
            with patch.object(run, 'verify_acquisition') as verify:
                run.cleanup(r, None, None, [], path)
                verify.assert_called_once_with(path)
            self.assertTrue(r['cleanup']); self.assertTrue(r['acquisition_cleanup'])
            path.mkdir()
            with patch.object(run, 'verify_acquisition', side_effect=ValueError('drift')):
                with self.assertRaises(ValueError):
                    run.cleanup({'cleanup': False}, None, None, [], path)
            self.assertTrue(path.exists())


if __name__ == '__main__':
    unittest.main()
