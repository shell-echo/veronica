"""Integration tests for AP00 Option A first runnable business-loop prototype (8 targets + SIGTERM restart)."""

from __future__ import annotations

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

from veronica.first_loop_runtime import FirstLoopPlatformRuntime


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
                self.assertEqual(health['independent_store_count'], 10)
                self.assertFalse(health['formal_contract_gate_passed'])
                self.assertFalse(health['application_dependency_lock_passed'])
                self.assertFalse(health['platform_integration_gate_passed'])
                self.assertFalse(health['production_approved'])

                # Cross-tenant negative check fails closed
                with self.assertRaisesRegex(ValueError, 'credential-grant-command-scope'):
                    rt.step2_governed_credential_and_capacity(cross_tenant=True)

                demo = rt.run_full_demo()
                self.assertEqual(demo['step1']['work_order_identity'], 'wo-loop-1')
                self.assertFalse(demo['step1']['historical'])
                self.assertEqual(demo['step2']['credential_state'], 'granted')
                self.assertEqual(demo['step2']['capacity_held_units'], 4)
                self.assertEqual(demo['step3']['handling_outcome'], 'permitted')
                self.assertTrue(demo['step5_observation']['derived_only_no_writer'])
                self.assertFalse(demo['step5_observation']['ack_fact_settled'])
                self.assertEqual(demo['step6_and_7']['convergence_state_after_late_success'], 'control_stopped')
                self.assertFalse(demo['step6_and_7']['permission_restored'])
                self.assertEqual(demo['step8']['handoff_state'], 'accepted')

                # Verify all 10 independent SQLite files exist on disk
                for filename in FirstLoopPlatformRuntime.STORE_FILES:
                    self.assertTrue((data_dir / filename).is_file(), filename)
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
                self.assertEqual(h1['independent_store_count'], 10)

                s1_code, s1_body = _http_json(f'{base1}/v1/first-loop/step1', method='POST', body={})
                self.assertEqual(s1_code, 200, s1_body)
                self.assertFalse(s1_body['historical'])

                s2_code, s2_body = _http_json(f'{base1}/v1/first-loop/step2', method='POST', body={})
                self.assertEqual(s2_code, 200, s2_body)
                self.assertFalse(s2_body['credential_historical'])

                s3_code, s3_body = _http_json(f'{base1}/v1/first-loop/step3', method='POST', body={})
                self.assertEqual(s3_code, 200, s3_body)

                obs1_code, obs1_body = _http_json(f'{base1}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs1_code, 200, obs1_body)
                first_digest = obs1_body['observation_digest']
            finally:
                p1.send_signal(signal.SIGTERM)
                p1.wait(timeout=10)
                if p1.stdout is not None:
                    p1.stdout.close()
                if p1.stderr is not None:
                    p1.stderr.close()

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

                # Cross-tenant negative request rejected with HTTP 400
                bad_code, bad_body = _http_json(
                    f'{base2}/v1/first-loop/step2', method='POST', body={'cross_tenant': True}
                )
                self.assertEqual(bad_code, 400, bad_body)
                self.assertIn('credential-grant-command-scope', bad_body['error'])

                # Continue remaining steps (6+7 & 8) on restarted process
                s67_code, s67_body = _http_json(f'{base2}/v1/first-loop/step6-7', method='POST', body={})
                self.assertEqual(s67_code, 200, s67_body)
                self.assertEqual(s67_body['convergence_state_after_late_success'], 'control_stopped')

                s8_code, s8_body = _http_json(f'{base2}/v1/first-loop/step8', method='POST', body={})
                self.assertEqual(s8_code, 200, s8_body)
                self.assertEqual(s8_body['handoff_state'], 'accepted')
            finally:
                p2.send_signal(signal.SIGTERM)
                p2.wait(timeout=10)
                if p2.stdout is not None:
                    p2.stdout.close()
                if p2.stderr is not None:
                    p2.stderr.close()


if __name__ == '__main__':
    unittest.main()
