#!/usr/bin/env python3
"""Isolated Option A2 runtime venv bootstrap (CT669).

Pure Python standard library bootstrap; zero pip resolver, zero build hooks.
1. Validates `tools/runtime/requirements.a2.lock.json` via `verify_runtime_candidate_lock`;
2. Acquires (or verifies in `--verify-only` mode) all 13 locked wheels for the current
   platform strictly from `https://files.pythonhosted.org/` with exact byte-size and
   SHA256 verification before atomic staging;
3. Creates `tools/runtime/.venv` with `--without-pip` on the lockfile's target CPython (3.14) and installs the
   13 verified wheels offline via the SHA256-verified `installer` wheel from
   `tools/contract/artifacts/` with `--validate-record all --no-compile-bytecode`;
4. Runs an isolated import & Ed25519 sign/verify smoke test inside `tools/runtime/.venv`.

Honesty boundary: building this isolated local A2 environment does NOT constitute
formal ApplicationDependencyLockGate, ContractArtifactGate, or ProductionApproval.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request


RUNTIME_DIR = Path(__file__).resolve().parent
REPO_ROOT = RUNTIME_DIR.parent.parent
LOCK_FILE = RUNTIME_DIR / 'requirements.a2.lock.json'
CONTRACT_LOCK_FILE = REPO_ROOT / 'tools' / 'contract' / 'requirements.lock'
CONTRACT_ARTIFACTS_DIR = REPO_ROOT / 'tools' / 'contract' / 'artifacts'
ARTIFACTS_DIR = RUNTIME_DIR / 'artifacts'
VENV_DIR = RUNTIME_DIR / '.venv'
ALLOWED_HOSTS = frozenset(('files.pythonhosted.org',))

sys.path.insert(0, str(REPO_ROOT / 'src'))
sys.path.insert(0, str(REPO_ROOT / 'spec' / 'contract' / 'source_inputs'))
from veronica.dependency_lock_verifier import verify_runtime_candidate_lock  # noqa: E402


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _detect_platform() -> str:
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    if sys_name == 'darwin' and machine in ('arm64', 'aarch64'):
        return 'darwin/arm64'
    if sys_name == 'linux' and machine in ('x86_64', 'amd64'):
        return 'linux/amd64'
    if sys_name == 'linux' and machine in ('aarch64', 'arm64'):
        return 'linux/arm64'
    raise ValueError(f'a2-setup-unsupported-platform:{sys_name}/{machine}')


def _check_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    _require(
        parsed.scheme == 'https'
        and parsed.hostname in ALLOWED_HOSTS
        and parsed.port in (None, 443)
        and not parsed.username
        and not parsed.password
        and not parsed.fragment,
        f'a2-setup-unapproved-url:{url}',
    )


class _StrictRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self) -> None:
        self._count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self._count += 1
        _require(self._count <= 2, 'a2-setup-redirect-limit')
        _check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _verify_local_wheel(path: Path, expected_size: int, expected_sha256: str) -> None:
    _require(not path.is_symlink(), f'a2-setup-symlink-rejected:{path.name}')
    _require(path.is_file(), f'a2-setup-wheel-missing:{path.name}')
    actual_size = path.stat().st_size
    _require(actual_size == expected_size, f'a2-setup-size-mismatch:{path.name}')
    actual_sha = _file_sha256(path)
    _require(actual_sha == expected_sha256, f'a2-setup-sha256-mismatch:{path.name}')


def _download_verified_wheel(dest: Path, url: str, expected_size: int, expected_sha256: str) -> None:
    _check_url(url)
    opener = urllib.request.build_opener(_StrictRedirectHandler())
    req = urllib.request.Request(url, headers={'User-Agent': 'veronica-a2-setup/1.0'})
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=str(dest.parent), prefix='.tmp-', suffix='.whl', delete=False) as tf:
        tmp_path = Path(tf.name)
        try:
            h = hashlib.sha256()
            total = 0
            with opener.open(req, timeout=30) as resp:
                _check_url(resp.url)
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    _require(total <= expected_size, f'a2-setup-download-exceeded-size:{dest.name}')
                    tf.write(chunk)
                    h.update(chunk)
            tf.flush()
            _require(total == expected_size, f'a2-setup-download-size-mismatch:{dest.name}')
            _require(h.hexdigest() == expected_sha256, f'a2-setup-download-sha256-mismatch:{dest.name}')
            os.replace(str(tmp_path), str(dest))
        except BaseException:
            if tmp_path.exists():
                tmp_path.unlink()
            raise


def _resolve_verified_installer_wheel() -> Path:
    _require(not CONTRACT_LOCK_FILE.is_symlink() and CONTRACT_LOCK_FILE.is_file(), 'a2-setup-contract-lock-missing')
    contract_doc = json.loads(CONTRACT_LOCK_FILE.read_text(encoding='utf-8'))
    installer_entry = next((w for w in contract_doc.get('wheels', []) if w.get('name') == 'installer'), None)
    _require(installer_entry is not None, 'a2-setup-installer-lock-entry-missing')
    wheel_path = CONTRACT_ARTIFACTS_DIR / installer_entry['filename']
    _verify_local_wheel(wheel_path, installer_entry['size'], installer_entry['sha256'])
    return wheel_path


def _install_offline_venv(wheel_paths: list[Path], installer_wheel: Path) -> Path:
    doc = json.loads(LOCK_FILE.read_text(encoding='utf-8'))
    target_py = str(doc.get('target_python', '3.14')).strip()
    expected_ver = tuple(int(p) for p in target_py.split('.'))
    _require(
        sys.version_info[:2] == expected_ver,
        f'a2-setup-requires-python-{target_py}:got-{sys.version_info[0]}.{sys.version_info[1]}',
    )
    if VENV_DIR.is_symlink():
        raise ValueError('a2-setup-venv-symlink-rejected')
    if VENV_DIR.exists():
        shutil.rmtree(VENV_DIR)
    with tempfile.TemporaryDirectory() as tmp_dir:
        clean_env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C', 'TMPDIR': tmp_dir}
        subprocess.run([sys.executable, '-I', '-B', '-m', 'venv', '--without-pip', str(VENV_DIR)], env=clean_env, check=True)
        venv_python = VENV_DIR / 'bin' / 'python'
        _require(venv_python.is_file(), 'a2-setup-venv-python-missing')

        bootstrap = "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('installer',run_name='__main__')"
        for wh in wheel_paths:
            cmd = [
                str(venv_python),
                '-I',
                '-B',
                '-c',
                bootstrap,
                str(installer_wheel),
                '--validate-record',
                'all',
                '--no-compile-bytecode',
                str(wh),
            ]
            subprocess.run(cmd, env=clean_env, check=True)
    return venv_python


def _smoke_verify_venv(venv_python: Path) -> dict:
    _require(not VENV_DIR.is_symlink(), 'a2-setup-venv-symlink-rejected')
    _require(venv_python.is_file(), 'a2-setup-venv-missing')
    probe = (
        "import json, uvicorn, starlette, httpx, cryptography\n"
        "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey\n"
        "sk = Ed25519PrivateKey.generate()\n"
        "msg = b'veronica-a2-smoke'\n"
        "sig = sk.sign(msg)\n"
        "sk.public_key().verify(sig, msg)\n"
        "print(json.dumps({\n"
        "  'uvicorn': uvicorn.__version__,\n"
        "  'starlette': starlette.__version__,\n"
        "  'httpx': httpx.__version__,\n"
        "  'cryptography': cryptography.__version__,\n"
        "  'ed25519_smoke_verified': True,\n"
        "}, sort_keys=True))\n"
    )
    with tempfile.TemporaryDirectory() as tmp_dir:
        clean_env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C', 'TMPDIR': tmp_dir}
        proc = subprocess.run(
            [str(venv_python), '-I', '-B', '-c', probe],
            env=clean_env,
            capture_output=True,
            text=True,
            check=True,
        )
    return json.loads(proc.stdout)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Bootstrap isolated Option A2 runtime venv from SHA256-locked wheels')
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help='Offline mode: verify lockfile, all 13 local wheels SHA256/size, and existing .venv without downloading',
    )
    args = parser.parse_args(argv)

    lock_summary = verify_runtime_candidate_lock(LOCK_FILE)
    doc = json.loads(LOCK_FILE.read_text(encoding='utf-8'))
    plat = _detect_platform()
    _require(plat in doc['target_platforms'], f'a2-setup-platform-not-in-lock:{plat}')

    if ARTIFACTS_DIR.is_symlink():
        raise ValueError('a2-setup-artifacts-symlink-rejected')
    plat_dir = ARTIFACTS_DIR / plat.replace('/', '_')
    if plat_dir.is_symlink():
        raise ValueError('a2-setup-platform-dir-symlink-rejected')

    wheel_paths = []
    for pkg in doc['packages']:
        w_meta = pkg['wheels_by_platform'][plat]
        dest = plat_dir / w_meta['filename']
        if dest.exists() or dest.is_symlink():
            _verify_local_wheel(dest, w_meta['size'], w_meta['sha256'])
        else:
            _require(not args.verify_only, f'a2-setup-wheel-missing-offline:{w_meta["filename"]}')
            _download_verified_wheel(dest, w_meta['url'], w_meta['size'], w_meta['sha256'])
        wheel_paths.append(dest)

    venv_python = VENV_DIR / 'bin' / 'python'
    if not args.verify_only:
        installer_wheel = _resolve_verified_installer_wheel()
        venv_python = _install_offline_venv(wheel_paths, installer_wheel)

    smoke = _smoke_verify_venv(venv_python)
    report = {
        'verified': True,
        'mode': 'verify_only' if args.verify_only else 'bootstrap_and_verify',
        'platform': plat,
        'verified_wheel_count': len(wheel_paths),
        'runtime_lock_summary_digest': lock_summary['runtime_lock_summary_digest'],
        'smoke': smoke,
        'maturity': lock_summary['maturity'],
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
