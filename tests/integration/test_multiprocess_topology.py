"""Integration tests for CT617/CT618/CT619 5-process per-owner topology, HMAC auth, SIGKILL recovery, and compose."""

from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from veronica.cli import main as cli_main
from veronica.multi_process_topology import (
    EXPECTED_STORE_COUNTS,
    MAX_NONCE_CACHE,
    PREVIOUS_SECRET_ENV_VAR,
    ROLE_METRICS_FORMAT,
    SECRET_ENV_VAR,
    TOPOLOGY_METRICS_FORMAT,
    InterserviceAuthVerifier,
    OwnerRoleService,
    _decode_artifact_scan_record,
    _decode_data_handling_decision,
    _decode_ref,
    _find_free_port,
    _make_role_handler,
    _plain_http_json,
    _signed_http_json,
    _stop_proc,
    _wait_role_health,
    sign_interservice_headers,
    verify_multiprocess_concurrent_burst,
    verify_multiprocess_disk_tamper_fail_closed,
    verify_multiprocess_topology,
)
from veronica.http_server import _VeronicaThreadingHTTPServer
import threading


REPO_ROOT = Path(__file__).resolve().parents[2]


class MultiprocessOwnerTopologyTest(unittest.TestCase):
    def test_five_process_topology_hmac_isolation_and_bp01_sigkill_recovery(self):
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mp_data'
            out_json = Path(tmp) / 'mp_report.json'

            rc = cli_main([
                'verify-multiprocess',
                '--data-dir', str(data_dir),
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertTrue(report['verified'])
            self.assertEqual(report['processes_verified'], 5)
            self.assertEqual(report['targets_verified'], [1, 2, 3, 4, 5, 6, 7, 8])
            self.assertTrue(report['empty_observation_404_verified'])
            self.assertTrue(report['negative_guards_verified']['cross_tenant_rejected_400'])
            self.assertTrue(report['negative_guards_verified']['unknown_cleanup_reuse_blocked_400'])
            self.assertEqual(report['per_role_sqlite_counts'], EXPECTED_STORE_COUNTS)
            self.assertEqual(report['total_sqlite_stores'], 17)
            self.assertTrue(report['auth_guards_verified']['unsigned_rejected_401'])
            self.assertTrue(report['auth_guards_verified']['tampered_rejected_401'])
            self.assertTrue(report['auth_guards_verified']['nonce_replay_rejected_401'])
            self.assertTrue(report['bp01_sigkill_isolated_recovery_verified'])
            self.assertEqual(report['stateful_roles_sigkill_recovery_verified'], ['bp01', 'bp03', 'bp02', 'bp04'])
            self.assertEqual(report['all_roles_sigkill_recovery_verified'], ['bp01', 'bp03', 'bp02', 'bp04', 'gateway'])
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(report['maturity'][flag])

            # Non-empty data_dir fails closed
            with self.assertRaisesRegex(ValueError, 'multiprocess-data-dir-not-empty'):
                verify_multiprocess_topology(data_dir, python_executable=sys.executable)

    def test_live_five_process_zero_downtime_secret_rotation(self):
        with TemporaryDirectory() as tmp:
            rot_dir = Path(tmp) / 'rot_data'
            out_json = Path(tmp) / 'rot_report.json'
            rc = cli_main([
                'verify-secret-rotation',
                '--data-dir', str(rot_dir),
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertTrue(report['verified'])
            self.assertEqual(
                report['phases_verified'],
                [
                    'v1_baseline',
                    'backends_v2_plus_v1_gateway_v1_zero_downtime',
                    'all_roles_v2_plus_v1_dual_key_accepted',
                    'v1_revoked_401_v2_only_200',
                ],
            )
            self.assertTrue(report['observation_digest'].startswith('sha256:'))
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(report['maturity'][flag])

    def test_five_process_16_thread_signed_http_burst(self):
        with TemporaryDirectory() as tmp:
            burst_dir = Path(tmp) / 'burst_data'
            out_json = Path(tmp) / 'burst_report.json'
            rc = cli_main([
                'verify-burst',
                '--data-dir', str(burst_dir),
                '--concurrency', '16',
                '--python', sys.executable,
                '--output', str(out_json),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding='utf-8'))
            self.assertTrue(report['verified'])
            self.assertEqual(report['concurrency'], 16)
            self.assertEqual(report['responses_200'], 16)
            self.assertEqual(report['unique_observation_digests'], 1)
            self.assertEqual(report['per_role_sqlite_counts'], EXPECTED_STORE_COUNTS)
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(report['maturity'][flag])

            # Negative fail-closed guards for burst verifier (CT628 P3-1)
            for bad_conc in (1, True, 65):
                with self.assertRaisesRegex(ValueError, 'invalid-burst-concurrency'):
                    verify_multiprocess_concurrent_burst(Path(tmp) / 'unused', concurrency=bad_conc)
            with self.assertRaisesRegex(ValueError, 'multiprocess-data-dir-not-empty'):
                verify_multiprocess_concurrent_burst(burst_dir, concurrency=4, python_executable=sys.executable)

    def test_five_process_bp01_disk_tamper_fails_closed(self):
        with TemporaryDirectory() as tmp:
            tamper_dir = Path(tmp) / 'tamper_data'
            report = verify_multiprocess_disk_tamper_fail_closed(tamper_dir, python_executable=sys.executable)
            self.assertTrue(report['verified'])
            self.assertTrue(report['bp01_startup_failed_closed'])
            self.assertNotEqual(report['bp01_startup_returncode'], 0)
            self.assertEqual(report['bp01_tamper_error_detected'], 'execution-record-content')
            self.assertTrue(report['four_peers_remained_alive'])
            self.assertNotEqual(report['gateway_failed_closed_status'], 200)
            for flag in (
                'formal_contract_gate_passed',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
            ):
                self.assertFalse(report['maturity'][flag])

            with self.assertRaisesRegex(ValueError, 'multiprocess-data-dir-not-empty'):
                verify_multiprocess_disk_tamper_fail_closed(tamper_dir, python_executable=sys.executable)

    def test_hmac_verifier_unit_guards_and_dockerfile_boundary(self):
        with self.assertRaisesRegex(ValueError, 'interservice-secret-invalid'):
            InterserviceAuthVerifier('too-short')

        secret = 'unit-test-secret-0123456789abcdef'
        verifier = InterserviceAuthVerifier(secret)
        headers = sign_interservice_headers(secret, 'POST', '/v1/test', b'{"a":1}')
        verifier.verify('POST', '/v1/test', headers, b'{"a":1}')

        # Replay of exact same nonce rejected
        with self.assertRaisesRegex(PermissionError, 'auth-nonce-replayed'):
            verifier.verify('POST', '/v1/test', headers, b'{"a":1}')

        # Dual-secret zero-downtime rotation: previous_secret accepted, replay blocked, unknown 3rd secret rejected (CT626)
        with self.assertRaisesRegex(ValueError, 'interservice-previous-secret-invalid'):
            InterserviceAuthVerifier(secret, previous_secret='too-short')
        old_secret = 'previous-secret-0123456789abcdef'
        rot_verifier = InterserviceAuthVerifier(secret, previous_secret=old_secret)
        old_headers = sign_interservice_headers(old_secret, 'POST', '/v1/rot', b'{"k":1}')
        rot_verifier.verify('POST', '/v1/rot', old_headers, b'{"k":1}')
        with self.assertRaisesRegex(PermissionError, 'auth-nonce-replayed'):
            rot_verifier.verify('POST', '/v1/rot', old_headers, b'{"k":1}')
        rogue_headers = sign_interservice_headers('rogue-secret-0123456789abcdef', 'POST', '/v1/rot', b'{"k":1}')
        with self.assertRaisesRegex(PermissionError, 'auth-signature-invalid'):
            rot_verifier.verify('POST', '/v1/rot', rogue_headers, b'{"k":1}')

        # Expired timestamp rejected
        expired = sign_interservice_headers(secret, 'POST', '/v1/test', b'{}', now=1)
        with self.assertRaisesRegex(PermissionError, 'auth-timestamp-expired'):
            verifier.verify('POST', '/v1/test', expired, b'{}')

        # Nonce cache saturation fails closed (CT618 P3-2)
        sat_verifier = InterserviceAuthVerifier(secret)
        now_ts = int(__import__('time').time())
        sat_verifier._seen_nonces = {f'nonce-{i:016d}': now_ts for i in range(MAX_NONCE_CACHE)}
        fresh_headers = sign_interservice_headers(secret, 'POST', '/v1/test', b'{}')
        with self.assertRaisesRegex(PermissionError, 'auth-nonce-cache-full'):
            sat_verifier.verify('POST', '/v1/test', fresh_headers, b'{}')

        # Malformed cross-process JSON decoders normalize KeyError/TypeError -> ValueError (CT618 P3-1)
        with self.assertRaisesRegex(ValueError, 'invalid-ref-payload'):
            _decode_ref({'owner': 'o'})
        with self.assertRaisesRegex(ValueError, 'invalid-dh-decision-payload'):
            _decode_data_handling_decision({'lineage': 'not-a-dict'})
        with self.assertRaisesRegex(ValueError, 'invalid-scan-record-payload'):
            _decode_artifact_scan_record({'lineage': {}})

        # End-to-end HTTP role handler maps malformed signed JSON decoder errors to HTTP 400 (CT619 P3-2)
        with TemporaryDirectory() as tmp_bp02:
            svc = OwnerRoleService('bp02', data_dir=Path(tmp_bp02))
            handler_cls = _make_role_handler(svc, InterserviceAuthVerifier(secret))
            server = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), handler_cls)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                st_bad, body_bad = _signed_http_json(
                    secret,
                    'POST',
                    f'http://127.0.0.1:{port}',
                    '/v1/bp02/evaluate',
                    {'scan_record': {'lineage': {}}},
                )
                self.assertEqual(st_bad, 400)
                self.assertIn('invalid-scan-record-payload', str(body_bad.get('error', '')))
            finally:
                server.shutdown()
                server.server_close()
                svc.close()

        # Dockerfile invariants: non-root user, read-only /app, zero pip install, HEALTHCHECK
        dockerfile = (REPO_ROOT / 'Dockerfile').read_text(encoding='utf-8')
        for snippet in (
            'FROM python:3.14-slim',
            'USER veronica',
            'chown -R veronica:veronica /var/lib/veronica',
            'HEALTHCHECK',
            'veronica.cli',
            'PYTHONDONTWRITEBYTECODE=1',
        ):
            self.assertIn(snippet, dockerfile)
        self.assertNotIn('chown -R veronica:veronica /app', dockerfile)
        self.assertNotIn('pip install', dockerfile)

        # five-process compose invariants: 5 isolated services, 4 per-owner volumes, gateway stateless, read_only
        compose = (REPO_ROOT / 'deploy' / 'compose' / 'five-process.yaml').read_text(encoding='utf-8')
        for snippet in (
            'bp03:', 'bp02:', 'bp01:', 'bp04:', 'gateway:',
            'bp03_data:', 'bp02_data:', 'bp01_data:', 'bp04_data:',
            'target: core',
            'VERONICA_INTERSERVICE_SECRET',
            'read_only: true',
            'service_healthy',
        ):
            self.assertIn(snippet, compose)
        self.assertNotIn('gateway_data:', compose)
        self.assertNotIn('privileged: true', compose)

    def test_five_process_topology_metrics_and_sigkill_degraded_visibility(self):
        with TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / 'mp_metrics'
            secret = 'veronica-ct645-topology-metrics-secret-0001'
            env = os.environ.copy()
            env['PYTHONPATH'] = os.pathsep.join([
                str((REPO_ROOT / 'src').resolve()),
                str((REPO_ROOT / 'spec/contract/source_inputs').resolve()),
            ])
            env['PYTHONDONTWRITEBYTECODE'] = '1'
            env[SECRET_ENV_VAR] = secret
            env.pop(PREVIOUS_SECRET_ENV_VAR, None)

            ports = {r: _find_free_port() for r in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
            urls = {r: f'http://127.0.0.1:{ports[r]}' for r in ports}
            peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)
            procs = {}

            def _spawn(role: str):
                cmd = [sys.executable, '-B', '-m', 'veronica.cli', 'serve-role', '--role', role, '--host', '127.0.0.1', '--port', str(ports[role])]
                if role == 'gateway':
                    cmd.extend(['--peers-json', peers_json])
                else:
                    cmd.extend(['--data-dir', str(data_dir)])
                return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            try:
                for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
                    procs[role] = _spawn(role)
                for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
                    _wait_role_health(urls[role], procs[role], role)

                # 1. Unsigned /v1/topology/metrics (gateway) and /metrics (backend bp03) rejected 401 (CT645 P3-1)
                st_unauth, _ = _plain_http_json('GET', f"{urls['gateway']}/v1/topology/metrics")
                st_unauth_bp03, _ = _plain_http_json('GET', f"{urls['bp03']}/metrics")
                self.assertEqual(st_unauth, 401)
                self.assertEqual(st_unauth_bp03, 401)

                # 2. Run full topology once, then inspect aggregated /v1/topology/metrics (HTTP 200)
                st_run, _ = _signed_http_json(secret, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False})
                self.assertEqual(st_run, 200)

                st_m, body_m = _signed_http_json(secret, 'GET', urls['gateway'], '/v1/topology/metrics', None)
                self.assertEqual(st_m, 200)
                self.assertEqual(body_m['format'], TOPOLOGY_METRICS_FORMAT)
                self.assertEqual(body_m['status'], 'ok')
                self.assertEqual(body_m['degraded_roles'], [])
                self.assertEqual(body_m['healthy_roles'], ['bp03', 'bp02', 'bp01', 'bp04'])
                self.assertEqual(body_m['gateway']['format'], ROLE_METRICS_FORMAT)
                self.assertEqual(body_m['gateway']['auth_rejections_401'], 1)
                for role in ('bp03', 'bp02', 'bp01', 'bp04'):
                    peer = body_m['peers'][role]
                    self.assertEqual(peer['status'], 'ok')
                    self.assertIsInstance(peer['latency_ms'], (int, float))
                    self.assertGreaterEqual(peer['latency_ms'], 0.0)
                    self.assertEqual(peer['metrics']['sqlite_store_count'], EXPECTED_STORE_COUNTS[role])
                    self.assertGreaterEqual(peer['metrics']['requests_total'], 1)
                for flag in (
                    'formal_contract_gate_passed',
                    'application_dependency_lock_passed',
                    'platform_integration_gate_passed',
                    'deployment_qualified',
                    'production_approved',
                ):
                    self.assertIs(body_m['maturity'][flag], False)

                # 3. SIGKILL bp01 -> gateway /v1/topology/metrics MUST return 503 and expose bp01 as degraded
                bp01_proc = procs.pop('bp01')
                bp01_rc = _stop_proc(bp01_proc, sig=signal.SIGKILL)
                self.assertEqual(bp01_rc, -int(signal.SIGKILL))

                st_deg, body_deg = _signed_http_json(secret, 'GET', urls['gateway'], '/v1/topology/metrics', None)
                self.assertEqual(st_deg, 503)
                self.assertEqual(body_deg['status'], 'degraded')
                self.assertEqual(body_deg['degraded_roles'], ['bp01'])
                self.assertEqual(body_deg['healthy_roles'], ['bp03', 'bp02', 'bp04'])
                self.assertEqual(body_deg['peers']['bp01']['status'], 'degraded')
                self.assertIsInstance(body_deg['peers']['bp01']['latency_ms'], (int, float))
                self.assertGreaterEqual(body_deg['peers']['bp01']['latency_ms'], 0.0)
            finally:
                for proc in procs.values():
                    _stop_proc(proc, sig=signal.SIGTERM)


if __name__ == '__main__':
    unittest.main()
