"""Integration tests for AP00 Option A first runnable business-loop prototype.

Covers all 8 fixed functional targets of CONTRACT_CLOSEOUT.md across 17 independent
per-owner SQLite stores, real HMAC fail-closed verification, frame_scope zero-leak
checks, HTTP input validation, Target 8 unknown-cleanup-blocks-reuse guard, and real
subprocess SIGTERM restart recovery + full-step idempotency.
"""

from __future__ import annotations

import ast
from dataclasses import replace
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib import error as urlerror
from urllib import request as urlrequest


REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / 'src'
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
SPEC_SRC_DIR = REPO_ROOT / 'spec' / 'contract' / 'source_inputs'
if str(SPEC_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SPEC_SRC_DIR))

from credential_r36 import credential_store as creds
from execution_lifecycle_r36 import execution_store as es
from veronica.first_loop_runtime import FirstLoopPlatformRuntime
from veronica.trust_runtime import make_ref as ref


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def _http_json(url: str, *, method: str = 'GET', body=None):
    data = None if body is None else json.dumps(body).encode('utf-8')
    req = urlrequest.Request(url, data=data, method=method)
    if data is not None:
        req.add_header('Content-Type', 'application/json')
    try:
        with urlrequest.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        return err.code, json.loads(err.read().decode('utf-8'))


def _wait_health(base_url: str, proc: subprocess.Popen, timeout: float = 10.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out, err = proc.communicate(timeout=2)
            raise AssertionError(f'Server exited early ({proc.returncode}): {out} / {err}')
        try:
            status, payload = _http_json(f'{base_url}/health')
            if status == 200 and payload.get('status') == 'ok':
                return payload
        except Exception:
            time.sleep(0.05)
    raise AssertionError('Timed out waiting for /health')


class FirstLoopEightTargetsIntegrationTest(unittest.TestCase):
    def test_full_first_loop_targets_and_cross_tenant_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'veronica_data'
            rt = FirstLoopPlatformRuntime(data_dir)
            try:
                health = rt.health()
                self.assertEqual(health['independent_store_count'], 17)
                self.assertFalse(health['formal_contract_gate_passed'])
                self.assertFalse(health['application_dependency_lock_passed'])
                self.assertFalse(health['platform_integration_gate_passed'])
                self.assertFalse(health['production_approved'])

                # Cross-tenant negative check fails closed
                with self.assertRaisesRegex(ValueError, 'credential-grant-command-scope'):
                    rt.step2_governed_credential_and_capacity(cross_tenant=True)

                # Unknown cleanup result MUST hit dedicated cleanup-unknown-blocks-reuse guard!
                with self.assertRaisesRegex(ValueError, 'cleanup-unknown-blocks-reuse'):
                    rt.step8_handoff_and_protected_release(attempt_reuse_while_unknown=True)

                demo = rt.run_full_demo()
                self.assertEqual(demo['step1']['work_order_identity'], 'wo-loop-1')
                self.assertFalse(demo['step1']['historical'])
                self.assertEqual(demo['step2']['credential_state'], 'granted')
                self.assertEqual(demo['step2']['capacity_held_units'], 4)
                self.assertEqual(demo['step3']['handling_outcome'], 'permitted')
                self.assertEqual(demo['step4']['scan_outcome'], 'passed')
                self.assertEqual(demo['step4']['eligibility_outcome'], 'eligible')
                self.assertEqual(demo['step4']['usage_recognized_quantity'], 40)
                self.assertEqual(demo['step4']['budget_reserved_total'], 0)
                self.assertEqual(demo['step4']['budget_consumed_total'], 40)
                self.assertEqual(demo['step4']['settlement_phase'], 'closed')
                self.assertTrue(demo['step5_observation']['derived_only_no_writer'])
                self.assertFalse(demo['step5_observation']['ack_fact_settled'])
                self.assertEqual(demo['step6_and_7']['convergence_state_after_late_success'], 'control_stopped')
                self.assertFalse(demo['step6_and_7']['permission_restored'])
                self.assertEqual(demo['step8']['handoff_state'], 'accepted')
                self.assertEqual(demo['step8']['cleanup_phase'], 'reused')
                self.assertFalse(demo['step8']['cleanup_reuse_blocked'])

                # Verify all 17 independent SQLite files exist on disk
                for filename in FirstLoopPlatformRuntime.STORE_FILES:
                    self.assertTrue((data_dir / filename).is_file(), filename)

                # Verify frame_scope reclaimed all temporary :memory: connections & HMAC keys (zero leak)
                self.assertEqual(len(rt.trust._keys), 0)
                self.assertEqual(len(rt.trust._cleanups), 0)
            finally:
                rt.close()

    def test_hmac_tamper_wrong_key_and_wrong_scope_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'tamper_data'
            rt = FirstLoopPlatformRuntime(data_dir)
            try:
                cred_cmd = creds.IssueCredentialGrantCommand(
                    reference=ref('Caller', 'cmd-tamper-cred-1'),
                    request='req-tamper-cred-1',
                    scope=rt.cred_scope,
                    authority=rt.cred_auth,
                    lineage=rt.data_lineage,
                    grant_identity='cgrant-tamper-1',
                    credential_ref=ref('Credential Vault Owner', 'vault-cred-1'),
                    work_order_ref=ref(es.BP01_OWNER, rt.work_order_identity),
                    agent_run_ref=ref(es.BP01_OWNER, 'run-root-1'),
                    provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-loop-1'),
                    purpose='provider-call',
                    action='invoke',
                    protocol='https-mtls',
                    direction='outbound',
                    one_use=True,
                    remaining_uses=1,
                    valid_from=10,
                    expires_at=500,
                    issued_at=25,
                )
                with rt.trust.frame_scope():
                    ca, cf = rt._b13_auth(rt.cred_store, cred_cmd, 'bp03-credential-grant-issue', 25)
                    # Direct verify checks: wrong method, wrong key, wrong scope, tampered tag -> all False
                    self.assertFalse(rt.trust.verify(
                        cf.request, cf.handling, cf.authorization, 'wrong-method',
                        cf.policy.key, cf.policy.verification, b'msg', b'tag',
                    ))
                    self.assertFalse(rt.trust.verify(
                        cf.request, cf.handling, cf.authorization, 'fixture-hmac-sha256',
                        ref('Fixture Key Custodian', 'unknown-key'), cf.policy.verification, b'msg', b'tag',
                    ))
                    other_req = replace(cf.request, evidence=replace(cf.request.evidence, scope=ref('Other', 's')))
                    self.assertFalse(rt.trust.verify(
                        other_req, cf.handling, cf.authorization, 'fixture-hmac-sha256',
                        cf.policy.key, cf.policy.verification, b'msg', b'tag',
                    ))

                    # Tamper frame signature tag and assert store fails closed
                    bad_tag = bytes([cf.tag[0] ^ 0xFF]) + cf.tag[1:]
                    tampered_frame = replace(cf, tag=bad_tag)
                    with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
                        rt.cred_store.issue_grant(
                            selected=cred_cmd, observed=cred_cmd, authorization=ca,
                            auth_frame=tampered_frame, lineage_ref=rt.data_lineage.principal,
                            now=25, verify=rt.trust.verify,
                        )
                self.assertEqual(len(rt.trust._keys), 0)
                self.assertEqual(len(rt.trust._cleanups), 0)
            finally:
                rt.close()

    def test_real_subprocess_sigterm_restart_recovery_and_idempotency(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'proc_data'
            env = dict(os.environ)
            env['PYTHONPATH'] = f"{SRC_DIR}{os.pathsep}{REPO_ROOT / 'spec/contract/source_inputs'}"

            # 1. Start first real HTTP server subprocess
            port1 = _free_port()
            base1 = f'http://127.0.0.1:{port1}'
            p1 = subprocess.Popen(
                [sys.executable, '-B', '-m', 'veronica.cli', 'serve', '--data-dir', str(data_dir), '--port', str(port1)],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                h1 = _wait_health(base1, p1)
                self.assertEqual(h1['independent_store_count'], 17)

                s1_code, s1_body = _http_json(f'{base1}/v1/first-loop/step1', method='POST', body={})
                self.assertEqual(s1_code, 200, s1_body)
                self.assertFalse(s1_body['historical'])

                s2_code, s2_body = _http_json(f'{base1}/v1/first-loop/step2', method='POST', body={})
                self.assertEqual(s2_code, 200, s2_body)
                self.assertFalse(s2_body['credential_historical'])

                s3_code, s3_body = _http_json(f'{base1}/v1/first-loop/step3', method='POST', body={})
                self.assertEqual(s3_code, 200, s3_body)

                s4_code, s4_body = _http_json(f'{base1}/v1/first-loop/step4', method='POST', body={})
                self.assertEqual(s4_code, 200, s4_body)
                self.assertEqual(s4_body['eligibility_outcome'], 'eligible')
                self.assertEqual(s4_body['settlement_phase'], 'closed')
                self.assertFalse(s4_body['settlement_historical'])

                obs1_code, obs1_body = _http_json(f'{base1}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs1_code, 200, obs1_body)
                first_digest = obs1_body['observation_digest']
            finally:
                p1.send_signal(signal.SIGTERM)
                p1.wait(timeout=10)
                p1_stderr = p1.stderr.read() if p1.stderr is not None else ''
                if p1.stdout is not None:
                    p1.stdout.close()
                if p1.stderr is not None:
                    p1.stderr.close()
            self.assertEqual(p1.returncode, 0, f'p1 non-zero exit ({p1.returncode}): {p1_stderr}')

            # 2. Start brand new subprocess pointing at the SAME data_dir (proves durable reopen & recovery)
            port2 = _free_port()
            base2 = f'http://127.0.0.1:{port2}'
            p2 = subprocess.Popen(
                [sys.executable, '-B', '-m', 'veronica.cli', 'serve', '--data-dir', str(data_dir), '--port', str(port2)],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                _wait_health(base2, p2)

                # Derived B18 observation matches byte-for-byte after restart
                obs2_code, obs2_body = _http_json(f'{base2}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs2_code, 200, obs2_body)
                self.assertEqual(obs2_body['observation_digest'], first_digest)

                # Replaying step1 & step2 is idempotent (historical=True, no duplicate side effects)
                r1_code, r1_body = _http_json(f'{base2}/v1/first-loop/step1', method='POST', body={})
                self.assertEqual(r1_code, 200, r1_body)
                self.assertTrue(r1_body['historical'])

                r2_code, r2_body = _http_json(f'{base2}/v1/first-loop/step2', method='POST', body={})
                self.assertEqual(r2_code, 200, r2_body)
                self.assertTrue(r2_body['credential_historical'])
                self.assertTrue(r2_body['capacity_historical'])

                r3_code, r3_body = _http_json(f'{base2}/v1/first-loop/step3', method='POST', body={})
                self.assertEqual(r3_code, 200, r3_body)
                self.assertTrue(r3_body['historical'])

                r4_code, r4_body = _http_json(f'{base2}/v1/first-loop/step4', method='POST', body={})
                self.assertEqual(r4_code, 200, r4_body)
                self.assertTrue(r4_body['eligibility_historical'])
                self.assertTrue(r4_body['settlement_historical'])

                # Cross-tenant negative request rejected with HTTP 400
                bad_code, bad_body = _http_json(
                    f'{base2}/v1/first-loop/step2', method='POST', body={'cross_tenant': True}
                )
                self.assertEqual(bad_code, 400, bad_body)
                self.assertIn('credential-grant-command-scope', bad_body['error'])

                # Malformed HTTP inputs return 400 (never 500)
                arr_code, arr_body = _http_json(f'{base2}/v1/first-loop/step2', method='POST', body=[])
                self.assertEqual(arr_code, 400, arr_body)
                self.assertEqual(arr_body['error'], 'json-body-must-be-object')

                str_ct_code, str_ct_body = _http_json(
                    f'{base2}/v1/first-loop/step2', method='POST', body={'cross_tenant': 'false'}
                )
                self.assertEqual(str_ct_code, 400, str_ct_body)
                self.assertEqual(str_ct_body['error'], 'invalid-cross-tenant-flag')

                conn = http.client.HTTPConnection('127.0.0.1', port2, timeout=5)
                try:
                    conn.request('POST', '/v1/first-loop/step1', body=b'', headers={'Content-Length': '-5'})
                    neg_resp = conn.getresponse()
                    self.assertEqual(neg_resp.status, 400)
                    neg_resp.read()
                finally:
                    conn.close()

                # Continue remaining steps (6+7 & 8) on restarted process + idempotent replay
                s67_code, s67_body = _http_json(f'{base2}/v1/first-loop/step6-7', method='POST', body={})
                self.assertEqual(s67_code, 200, s67_body)
                self.assertEqual(s67_body['convergence_state_after_late_success'], 'control_stopped')
                self.assertFalse(s67_body['dispatch_historical'])
                self.assertFalse(s67_body['convergence_historical'])

                r67_code, r67_body = _http_json(f'{base2}/v1/first-loop/step6-7', method='POST', body={})
                self.assertEqual(r67_code, 200, r67_body)
                self.assertTrue(r67_body['dispatch_historical'])
                self.assertTrue(r67_body['convergence_historical'])

                # Target 8 negative: cleanup_unknown blocks reuse with dedicated error (HTTP 400)
                unk_code, unk_body = _http_json(
                    f'{base2}/v1/first-loop/step8', method='POST', body={'attempt_reuse_while_unknown': True}
                )
                self.assertEqual(unk_code, 400, unk_body)
                self.assertIn('cleanup-unknown-blocks-reuse', unk_body['error'])

                bad_flag_code, bad_flag_body = _http_json(
                    f'{base2}/v1/first-loop/step8', method='POST', body={'attempt_reuse_while_unknown': 'true'}
                )
                self.assertEqual(bad_flag_code, 400, bad_flag_body)
                self.assertEqual(bad_flag_body['error'], 'invalid-attempt-reuse-flag')

                s8_code, s8_body = _http_json(f'{base2}/v1/first-loop/step8', method='POST', body={})
                self.assertEqual(s8_code, 200, s8_body)
                self.assertEqual(s8_body['handoff_state'], 'accepted')
                self.assertEqual(s8_body['cleanup_phase'], 'reused')
                self.assertFalse(s8_body['cleanup_reuse_blocked'])
                self.assertFalse(s8_body['cleanup_historical'])

                r8_code, r8_body = _http_json(f'{base2}/v1/first-loop/step8', method='POST', body={})
                self.assertEqual(r8_code, 200, r8_body)
                self.assertTrue(r8_body['historical'])
                self.assertTrue(r8_body['cleanup_historical'])
            finally:
                p2.send_signal(signal.SIGTERM)
                p2.wait(timeout=10)
                p2_stderr = p2.stderr.read() if p2.stderr is not None else ''
                if p2.stdout is not None:
                    p2.stdout.close()
                if p2.stderr is not None:
                    p2.stderr.close()
            self.assertEqual(p2.returncode, 0, f'p2 non-zero exit ({p2.returncode}): {p2_stderr}')

    def test_runtime_zero_test_module_imports_and_pyproject_stdlib_only(self):
        runtime_files = sorted((SRC_DIR / 'veronica').rglob('*.py'))
        self.assertGreaterEqual(len(runtime_files), 6)
        for py_file in runtime_files:
            tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        parts = alias.name.split('.')
                        self.assertNotIn('unittest', parts, f'{py_file}: imports unittest')
                        self.assertFalse(
                            any(part.startswith('test_') for part in parts),
                            f'{py_file}: imports test module {alias.name}',
                        )
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ''
                    parts = mod.split('.')
                    self.assertNotIn('unittest', parts, f'{py_file}: imports from unittest')
                    self.assertFalse(
                        any(part.startswith('test_') for part in parts),
                        f'{py_file}: imports from test module {mod}',
                    )
                    for alias in node.names:
                        self.assertFalse(
                            alias.name.startswith('test_'),
                            f'{py_file}: imports test symbol {alias.name} from {mod}',
                        )

        pyproject = (REPO_ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        self.assertIn('dependencies = []', pyproject)
        self.assertIn('veronica = "veronica.cli:main"', pyproject)


if __name__ == '__main__':
    unittest.main()
