#!/usr/bin/env python3
"""Container build-stage SHA256-verified Option A2 wheel installer (CT673).

Pure Python standard library bootstrap for `Dockerfile` (`a2` / `a3` builder targets):
1. Validates `tools/runtime/requirements.a2.lock.json` via `verify_runtime_candidate_lock`;
2. Detects container Linux architecture (`linux/amd64` or `linux/arm64`);
3. Downloads all 13 locked wheels strictly from `https://files.pythonhosted.org/` into a
   temporary directory, verifying exact byte size and SHA256 before staging;
4. Creates the target venv on the lockfile's target CPython version (3.14) and installs ONLY the verified wheels
   offline (`pip install --no-index --no-deps --no-compile`), then removes temp files.

Honesty boundary: container build packaging does NOT alter formal Gate status.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request


ALLOWED_HOSTS = frozenset(('files.pythonhosted.org',))


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _detect_linux_platform() -> str:
    sys_name = platform.system().lower()
    machine = platform.machine().lower()
    if sys_name == 'linux' and machine in ('x86_64', 'amd64'):
        return 'linux/amd64'
    if sys_name == 'linux' and machine in ('aarch64', 'arm64'):
        return 'linux/arm64'
    raise ValueError(f'a2-container-unsupported-platform:{sys_name}/{machine}')


def _check_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    _require(
        parsed.scheme == 'https'
        and parsed.hostname in ALLOWED_HOSTS
        and parsed.port in (None, 443)
        and not parsed.username
        and not parsed.password
        and not parsed.fragment,
        f'a2-container-unapproved-url:{url}',
    )


class _StrictRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self) -> None:
        self._count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self._count += 1
        _require(self._count <= 2, 'a2-container-redirect-limit')
        _check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download_verified(dest: Path, url: str, expected_size: int, expected_sha256: str) -> None:
    _check_url(url)
    opener = urllib.request.build_opener(_StrictRedirectHandler())
    req = urllib.request.Request(url, headers={'User-Agent': 'veronica-a2-container-build/1.0'})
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
                    _require(total <= expected_size, f'a2-container-download-exceeded-size:{dest.name}')
                    tf.write(chunk)
                    h.update(chunk)
            tf.flush()
            _require(total == expected_size, f'a2-container-download-size-mismatch:{dest.name}')
            _require(h.hexdigest() == expected_sha256, f'a2-container-download-sha256-mismatch:{dest.name}')
            os.replace(str(tmp_path), str(dest))
        except BaseException:
            if tmp_path.exists():
                tmp_path.unlink()
            raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='SHA256-verified Option A2 wheel installer for container builds')
    parser.add_argument('--lock-file', type=Path, required=True)
    parser.add_argument('--venv-dir', type=Path, required=True)
    args = parser.parse_args(argv)

    from veronica.dependency_lock_verifier import verify_runtime_candidate_lock

    lock_summary = verify_runtime_candidate_lock(args.lock_file)
    doc = json.loads(args.lock_file.read_text(encoding='utf-8'))
    target_py = str(doc.get('target_python', '')).strip()
    expected_ver = tuple(int(p) for p in target_py.split('.'))
    _require(
        sys.version_info[:2] == expected_ver,
        f'a2-container-requires-python-{target_py}:got-{sys.version_info[0]}.{sys.version_info[1]}',
    )
    plat = _detect_linux_platform()
    _require(plat in doc['target_platforms'], f'a2-container-platform-not-in-lock:{plat}')

    with tempfile.TemporaryDirectory(prefix='veronica-a2-wheels-') as td:
        wheel_dir = Path(td)
        wheel_paths = []
        for pkg in doc['packages']:
            w_meta = pkg['wheels_by_platform'][plat]
            dest = wheel_dir / w_meta['filename']
            _download_verified(dest, w_meta['url'], w_meta['size'], w_meta['sha256'])
            wheel_paths.append(str(dest))

        subprocess.run([sys.executable, '-I', '-B', '-m', 'venv', str(args.venv_dir)], check=True)
        venv_pip = args.venv_dir / 'bin' / 'pip'
        subprocess.run(
            [
                str(venv_pip),
                'install',
                '--no-index',
                '--no-deps',
                '--no-compile',
                '--no-cache-dir',
                *wheel_paths,
            ],
            check=True,
        )
        # Remove pip/setuptools tooling from runtime venv after offline wheel install.
        subprocess.run([str(venv_pip), 'uninstall', '-y', 'pip'], check=True)

    print(
        json.dumps(
            {
                'verified': True,
                'platform': plat,
                'installed_wheel_count': len(wheel_paths),
                'runtime_lock_summary_digest': lock_summary['runtime_lock_summary_digest'],
                'maturity': lock_summary['maturity'],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
