"""Self-contained .git-free deployment bundle staging & HTTP smoke verification (CT615).

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: stages and verifies a local prototype deployment bundle; does NOT
constitute formal ContractArtifactGate, ApplicationDependencyLockGate,
DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from typing import Optional
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.reproducible_check import (
    _REQUIRED_RELATIVE_DIRS,
    _REQUIRED_RELATIVE_FILES,
    _ignore_pycache,
    _iter_runtime_files,
    compute_runtime_source_tree_digest,
)


BUNDLE_FORMAT = 'veronica-ap00-deployment-bundle-v1'
MANIFEST_FILENAME = 'deployment_manifest.json'
BLUEPRINT_REVISION = 'veronica-blueprint-kernel-v1-revision-0036'


def _canonical_json_bytes(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def _manifest_digest(manifest_body: dict) -> str:
    return 'sha256:' + hashlib.sha256(_canonical_json_bytes(manifest_body)).hexdigest()


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def _http_json(method: str, url: str, body: Optional[dict] = None, timeout: float = 15.0) -> tuple:
    data = None if body is None else json.dumps(body).encode('utf-8')
    headers = {'Content-Type': 'application/json'} if data is not None else {}
    req = urlrequest.Request(url, data=data, headers=headers, method=method)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        try:
            raw = err.read().decode('utf-8', errors='replace')
            code = err.code
        finally:
            err.close()
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return code, parsed


def _wait_for_health(base_url: str, proc: subprocess.Popen, timeout_seconds: float = 15.0) -> dict:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            stderr = proc.stderr.read().decode('utf-8', errors='replace') if proc.stderr else ''
            raise RuntimeError(f'deploy-bundle-server-exited:{proc.returncode}:{stderr}')
        try:
            status, body = _http_json('GET', f'{base_url}/health', timeout=2.0)
            if status == 200 and body.get('status') == 'ok':
                return body
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError('deploy-bundle-server-health-timeout')


def _stop_server_gracefully(proc: subprocess.Popen) -> int:
    try:
        if proc.poll() is None:
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=10.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5.0)
        return int(proc.returncode if proc.returncode is not None else -1)
    finally:
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass


def stage_deployment_bundle(repo_root: Path, output_dir: Path) -> dict:
    """Stage a .git-free, __pycache__-free deployment bundle with a deterministic manifest."""
    root = Path(repo_root).resolve()
    dest = Path(output_dir).resolve()
    if dest == root or root in dest.parents:
        raise ValueError('deploy-bundle-dir-nested-in-repo')
    if dest.exists():
        if not dest.is_dir() or any(dest.iterdir()):
            raise ValueError('deploy-bundle-dir-not-empty')
    else:
        dest.mkdir(parents=True, exist_ok=True)

    source_summary = compute_runtime_source_tree_digest(root)

    for rel_file in _REQUIRED_RELATIVE_FILES:
        src = (root / rel_file).resolve()
        dst = dest / rel_file
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    for rel_dir in _REQUIRED_RELATIVE_DIRS:
        src = (root / rel_dir).resolve()
        dst = dest / rel_dir
        shutil.copytree(src, dst, ignore=_ignore_pycache)

    staged_summary = compute_runtime_source_tree_digest(dest)
    if staged_summary != source_summary:
        raise RuntimeError('deploy-bundle-staging-digest-mismatch')

    manifest_body = {
        'format': BUNDLE_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'package_name': 'veronica-runtime-prototype',
        'runtime_dependencies': [],
        'file_count': staged_summary['file_count'],
        'source_tree_digest': staged_summary['source_tree_digest'],
        'isolated_has_git': False,
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }
    manifest = dict(manifest_body)
    manifest['manifest_digest'] = _manifest_digest(manifest_body)

    manifest_path = dest / MANIFEST_FILENAME
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
        encoding='utf-8',
    )
    return manifest


def _run_http_smoke(bundle_dir: Path, python_executable: str) -> dict:
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join([
        str((bundle_dir / 'src').resolve()),
        str((bundle_dir / 'spec/contract/source_inputs').resolve()),
    ])
    env['PYTHONDONTWRITEBYTECODE'] = '1'

    with tempfile.TemporaryDirectory(prefix='veronica-deploy-smoke-') as tmp_data:
        data_dir = Path(tmp_data).resolve()
        port1 = _find_free_port()
        base1 = f'http://127.0.0.1:{port1}'
        proc1 = subprocess.Popen(
            [
                python_executable, '-B', '-m', 'veronica.cli', 'serve',
                '--data-dir', str(data_dir), '--host', '127.0.0.1', '--port', str(port1),
            ],
            cwd=str(bundle_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            _wait_for_health(base1, proc1)
            step1_resp = None
            for ep, payload in (
                ('/v1/first-loop/step1', {}),
                ('/v1/first-loop/step2', {'cross_tenant': False}),
                ('/v1/first-loop/step3', {}),
                ('/v1/first-loop/step4', {}),
                ('/v1/first-loop/step6-7', {}),
                ('/v1/first-loop/step8', {'attempt_reuse_while_unknown': False}),
            ):
                status, resp = _http_json('POST', f'{base1}{ep}', payload)
                if status != 200:
                    raise RuntimeError(f'deploy-bundle-http-failed:{ep}:{status}:{resp}')
                if ep == '/v1/first-loop/step1':
                    step1_resp = resp
            wo_id = step1_resp['work_order_identity']
            obs_status1, obs1 = _http_json('GET', f'{base1}/v1/observations/workorders/{wo_id}')
            if obs_status1 != 200:
                raise RuntimeError(f'deploy-bundle-obs-failed:{obs_status1}:{obs1}')
            if not isinstance(obs1.get('observation_digest'), str) or not obs1['observation_digest']:
                raise RuntimeError('deploy-bundle-observation-digest-missing')
            exit1 = _stop_server_gracefully(proc1)
        except Exception:
            _stop_server_gracefully(proc1)
            raise

        sqlite_count = len(list(data_dir.glob('*.sqlite')))
        if sqlite_count != 17:
            raise RuntimeError(f'deploy-bundle-sqlite-store-count-invalid:{sqlite_count}')

        # Cold restart against the exact same 17 SQLite stores -> idempotent replay & identical observation digest
        port2 = _find_free_port()
        base2 = f'http://127.0.0.1:{port2}'
        proc2 = subprocess.Popen(
            [
                python_executable, '-B', '-m', 'veronica.cli', 'serve',
                '--data-dir', str(data_dir), '--host', '127.0.0.1', '--port', str(port2),
            ],
            cwd=str(bundle_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            _wait_for_health(base2, proc2)
            st_replay, replay_step1 = _http_json('POST', f'{base2}/v1/first-loop/step1', {})
            if st_replay != 200:
                raise RuntimeError(f'deploy-bundle-restart-step1-failed:{st_replay}:{replay_step1}')
            obs_status2, obs2 = _http_json('GET', f'{base2}/v1/observations/workorders/{wo_id}')
            if obs_status2 != 200:
                raise RuntimeError(f'deploy-bundle-restart-obs-failed:{obs_status2}:{obs2}')
            if obs2.get('observation_digest') != obs1.get('observation_digest'):
                raise RuntimeError('deploy-bundle-restart-observation-drift')
            exit2 = _stop_server_gracefully(proc2)
        except Exception:
            _stop_server_gracefully(proc2)
            raise

    if exit1 != 0 or exit2 != 0:
        raise RuntimeError(f'deploy-bundle-sigterm-unclean-exit:{exit1}:{exit2}')

    return {
        'http_smoke_passed': True,
        'sqlite_store_count': sqlite_count,
        'sigterm_exit_codes': [exit1, exit2],
        'restart_observation_digest_matched': True,
        'observation_digest': obs1['observation_digest'],
    }


def verify_deployment_bundle(
    bundle_dir: Path,
    *,
    python_executable: Optional[str] = None,
    run_http_smoke: bool = True,
) -> dict:
    """Verify a staged deployment bundle's manifest, tree digest, cleanliness, and optional HTTP smoke."""
    dest = Path(bundle_dir).resolve()
    if not dest.is_dir():
        raise ValueError('deploy-bundle-dir-missing')
    if (dest / '.git').exists():
        raise ValueError('deploy-bundle-contains-git')
    actual_rel_files = set()
    for path in dest.rglob('*'):
        if path.name == '.git':
            raise ValueError('deploy-bundle-contains-git')
        if path.name == '__pycache__' or path.suffix in ('.pyc', '.pyo'):
            raise ValueError('deploy-bundle-contains-pycache')
        if path.is_file():
            rel = path.relative_to(dest).as_posix()
            if rel != MANIFEST_FILENAME:
                actual_rel_files.add(rel)

    manifest_path = dest / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise ValueError('deploy-bundle-manifest-missing')
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except Exception as err:
        raise ValueError('deploy-bundle-manifest-tampered') from err
    if not isinstance(manifest, dict) or manifest.get('format') != BUNDLE_FORMAT:
        raise ValueError('deploy-bundle-manifest-tampered')

    claimed_digest = manifest.get('manifest_digest')
    body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
    if not isinstance(claimed_digest, str) or claimed_digest != _manifest_digest(body):
        raise ValueError('deploy-bundle-manifest-tampered')

    managed_rel_files = {rel for rel, _ in _iter_runtime_files(dest)}
    if actual_rel_files != managed_rel_files:
        raise ValueError('deploy-bundle-tree-tampered')

    actual_tree = compute_runtime_source_tree_digest(dest)
    if (
        actual_tree['source_tree_digest'] != manifest.get('source_tree_digest')
        or actual_tree['file_count'] != manifest.get('file_count')
    ):
        raise ValueError('deploy-bundle-tree-tampered')

    maturity = manifest.get('maturity')
    if not isinstance(maturity, dict) or any(maturity.get(k) is not False for k in (
        'formal_contract_gate_passed',
        'application_dependency_lock_passed',
        'platform_integration_gate_passed',
        'deployment_qualified',
        'production_approved',
    )):
        raise ValueError('deploy-bundle-maturity-invalid')

    result = {
        'format': BUNDLE_FORMAT,
        'verified': True,
        'bundle_dir': str(dest),
        'manifest_digest': claimed_digest,
        'source_tree_digest': actual_tree['source_tree_digest'],
        'file_count': actual_tree['file_count'],
        'isolated_has_git': False,
        'maturity': dict(maturity),
    }
    if run_http_smoke:
        py = python_executable or sys.executable
        result['http_smoke'] = _run_http_smoke(dest, py)
    return result
