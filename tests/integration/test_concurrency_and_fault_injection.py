"""Concurrency, real SIGKILL crash recovery, and on-disk tamper detection tests (CT606)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import socket
import sqlite3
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
        with urlrequest.urlopen(req, timeout=10) as resp:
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


def _close_pipes(proc: subprocess.Popen) -> str:
    stderr_text = ''
    if proc.stderr is not None and not proc.stderr.closed:
        stderr_text = proc.stderr.read()
        proc.stderr.close()
    if proc.stdout is not None and not proc.stdout.closed:
        proc.stdout.close()
    return stderr_text


def _stop_gracefully(proc: subprocess.Popen, *, timeout: float = 10.0) -> str:
    if proc.poll() is None:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
    return _close_pipes(proc)


class ConcurrencyAndFaultInjectionTest(unittest.TestCase):
    def test_concurrent_http_write_burst_converges_idempotently(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'concurrent_data'
            env = dict(os.environ)
            env['PYTHONPATH'] = f'{SRC_DIR}{os.pathsep}{SPEC_SRC_DIR}'

            port = _free_port()
            base = f'http://127.0.0.1:{port}'
            proc = subprocess.Popen(
                [sys.executable, '-B', '-m', 'veronica.cli', 'serve', '--data-dir', str(data_dir), '--port', str(port)],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                _wait_health(base, proc)

                for endpoint, hist_key in (
                    ('/v1/first-loop/step1', 'historical'),
                    ('/v1/first-loop/step2', 'credential_historical'),
                    ('/v1/first-loop/step4', 'settlement_historical'),
                    ('/v1/first-loop/step8', 'cleanup_historical'),
                ):
                    with ThreadPoolExecutor(max_workers=8) as pool:
                        results = list(pool.map(
                            lambda _: _http_json(f'{base}{endpoint}', method='POST', body={}),
                            range(8),
                        ))
                    # Zero 500s / zero SQLITE_BUSY leaks; exactly 1 initial write and 7 idempotent replays
                    self.assertTrue(all(code == 200 for code, _ in results), results)
                    fresh_count = sum(1 for _, body in results if body[hist_key] is False)
                    replay_count = sum(1 for _, body in results if body[hist_key] is True)
                    self.assertEqual((fresh_count, replay_count), (1, 7), f'{endpoint}: {results}')

                obs_code, obs_body = _http_json(f'{base}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs_code, 200, obs_body)
                self.assertEqual(obs_body['latest_sequence'], 1)

                # High-concurrency 16-thread simultaneous burst verifies backlog hardening (request_queue_size=64)
                with ThreadPoolExecutor(max_workers=16) as pool:
                    burst16 = list(pool.map(
                        lambda _: _http_json(f'{base}/v1/first-loop/step3', method='POST', body={}),
                        range(16),
                    ))
                self.assertTrue(all(code == 200 for code, _ in burst16), burst16)
                fresh16 = sum(1 for _, body in burst16 if body['historical'] is False)
                replay16 = sum(1 for _, body in burst16 if body['historical'] is True)
                self.assertEqual((fresh16, replay16), (1, 15), burst16)
            finally:
                stderr_text = _stop_gracefully(proc)
            self.assertEqual(proc.returncode, 0, stderr_text)

    def test_real_subprocess_sigkill_crash_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'sigkill_data'
            env = dict(os.environ)
            env['PYTHONPATH'] = f'{SRC_DIR}{os.pathsep}{SPEC_SRC_DIR}'

            # 1. Start subprocess, commit steps 1..4, then hard-kill with SIGKILL (no graceful shutdown)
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
                _wait_health(base1, p1)
                for ep in ('step1', 'step2', 'step3', 'step4'):
                    code, body = _http_json(f'{base1}/v1/first-loop/{ep}', method='POST', body={})
                    self.assertEqual(code, 200, f'{ep}: {body}')
                obs1_code, obs1_body = _http_json(f'{base1}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs1_code, 200, obs1_body)
                pre_kill_digest = obs1_body['observation_digest']
            finally:
                p1.send_signal(signal.SIGKILL)
                p1.wait(timeout=10)
                _close_pipes(p1)
            self.assertEqual(p1.returncode, -signal.SIGKILL)

            # 2. Restart brand new subprocess over the same data_dir after SIGKILL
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
                h2 = _wait_health(base2, p2)
                self.assertEqual(h2['independent_store_count'], 17)

                obs2_code, obs2_body = _http_json(f'{base2}/v1/observations/workorders/wo-loop-1')
                self.assertEqual(obs2_code, 200, obs2_body)
                self.assertEqual(obs2_body['observation_digest'], pre_kill_digest)

                # All pre-crash committed steps replay idempotently as historical=True
                for ep, hist_key in (
                    ('step1', 'historical'),
                    ('step2', 'credential_historical'),
                    ('step3', 'historical'),
                    ('step4', 'settlement_historical'),
                ):
                    code, body = _http_json(f'{base2}/v1/first-loop/{ep}', method='POST', body={})
                    self.assertEqual(code, 200, f'{ep}: {body}')
                    self.assertTrue(body[hist_key], f'{ep} expected historical=True after SIGKILL: {body}')

                # Remaining steps 6-7 and 8 execute cleanly post-recovery
                s67_code, s67_body = _http_json(f'{base2}/v1/first-loop/step6-7', method='POST', body={})
                self.assertEqual(s67_code, 200, s67_body)
                self.assertEqual(s67_body['convergence_state_after_late_success'], 'control_stopped')

                s8_code, s8_body = _http_json(f'{base2}/v1/first-loop/step8', method='POST', body={})
                self.assertEqual(s8_code, 200, s8_body)
                self.assertEqual(s8_body['cleanup_phase'], 'reused')
            finally:
                p2_stderr = _stop_gracefully(p2)
            self.assertEqual(p2.returncode, 0, p2_stderr)

    def test_on_disk_sqlite_tamper_fails_closed_on_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            data_dir = Path(folder) / 'tamper_disk'
            rt = FirstLoopPlatformRuntime(data_dir)
            try:
                rt.step1_admit_grant_and_create_work_order()
            finally:
                rt.close()

            # Directly corrupt persisted event payload in bp01_execution.sqlite
            db_path = data_dir / 'bp01_execution.sqlite'
            with closing(sqlite3.connect(db_path)) as db:
                db.execute("UPDATE events SET content = X'deadbeef' WHERE sequence = 1")
                db.commit()

            # Reopening runtime MUST fail closed on history replay verification
            with self.assertRaisesRegex(ValueError, 'execution-record-content'):
                FirstLoopPlatformRuntime(data_dir)


if __name__ == '__main__':
    unittest.main()
