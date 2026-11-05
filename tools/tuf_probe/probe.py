#!/usr/bin/env python3
"""Bounded observation of an explicitly selected TUF target, no authorization."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import signal
import sys

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1] / 'plans/contract_foundation/.checks/ct257-20261105'
TARGET_NAMES = ('artifact.pub', 'trusted_root.json', 'registry.npmjs.org/keys.json')


def require(value, message):
    if not value:
        raise ValueError(message)


def check_environment(lock):
    require(sys.flags.isolated and sys.dont_write_bytecode, 'use isolated Python with -I -B')
    require(sys.version_info[:3] == (3, 13, 16), 'reviewed CPython version required')
    require(Path(sys.prefix).resolve() == (ROOT / '.venv').resolve(), 'use the dedicated probe environment')
    expected = {w['name'].replace('_', '-').lower(): w['version'] for w in lock['wheels']}
    actual = {d.metadata['Name'].replace('_', '-').lower(): d.version for d in importlib.metadata.distributions()}
    require(actual == expected, 'installed package closure drift')
    check_network_environment()


def check_network_environment():
    allowed = {'PATH', 'LC_ALL', 'LANG', 'LC_CTYPE', 'TMPDIR', 'https_proxy', 'no_proxy', '__CF_USER_TEXT_ENCODING'}
    require(set(os.environ) <= allowed, 'unexpected inherited environment')
    encoding = os.environ.get('__CF_USER_TEXT_ENCODING')
    if encoding is not None:
        require(re.fullmatch(r'0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+', encoding)
                and int(encoding.split(':')[0], 16) == os.getuid(), 'unexpected system text encoding')
    require(os.environ.get('PATH') == '/usr/bin:/bin', 'use the documented system PATH')
    require(os.environ.get('LC_ALL') == 'C', 'use the documented locale')
    temp = Path(os.environ.get('TMPDIR', '')).resolve()
    require(CHECKS.resolve() in temp.parents and temp.is_dir(), 'use an owned checks temporary directory')
    proxy = os.environ.get('https_proxy')
    require((proxy == 'http://127.0.0.1:7890' and 'no_proxy' not in os.environ) or
            (proxy is None and os.environ.get('no_proxy') == '*'), 'select fixed local proxy or explicit direct access')


def verify_repository(seed, expected_seed_sha256, metadata_url, targets_url,
                      target_name, expected_target_size, expected_target_sha256, work_dir,
                      fetcher=None):
    """Only the mature Updater decides TUF signature/version/expiry validity."""
    require(target_name in TARGET_NAMES, 'unapproved target name')
    require(hashlib.sha256(seed).hexdigest() == expected_seed_sha256, 'bootstrap digest mismatch')
    work = Path(work_dir).resolve()
    require(CHECKS.resolve() in work.parents, 'work directory must be an owned checks child')
    work.mkdir(mode=0o700, exist_ok=False)
    metadata = work / 'metadata'
    targets = work / 'targets'
    metadata.mkdir(mode=0o700)
    targets.mkdir(mode=0o700)
    from tuf.ngclient import Updater
    from tuf.ngclient.config import UpdaterConfig
    from tuf.ngclient.urllib3_fetcher import Urllib3Fetcher

    config = UpdaterConfig(max_root_rotations=32, max_delegations=8,
                           root_max_length=131072, timestamp_max_length=16384,
                           snapshot_max_length=131072, targets_max_length=524288)
    started = datetime.now(timezone.utc).isoformat()
    updater = Updater(str(metadata), metadata_url, str(targets), targets_url,
                      fetcher=fetcher or Urllib3Fetcher(socket_timeout=10, chunk_size=8192),
                      config=config, bootstrap=seed)
    updater.refresh()
    info = updater.get_targetinfo(target_name)
    require(info is not None, 'requested target absent from verified metadata')
    require(info.path == target_name, 'verified target name mismatch')
    require(info.length == expected_target_size, 'independent target length mismatch')
    require(info.hashes.get('sha256') == expected_target_sha256, 'independent target digest mismatch')
    target = Path(updater.download_target(info))
    require(target.is_file() and not target.is_symlink() and target.resolve().parent == targets.resolve(), 'target escaped owned directory')
    raw = target.read_bytes()
    require(len(raw) == expected_target_size and hashlib.sha256(raw).hexdigest() == expected_target_sha256, 'downloaded target differs from independent expectation')
    observed = {}
    roles = ['root', 'timestamp', 'snapshot', 'targets']
    if target_name == 'registry.npmjs.org/keys.json':
        roles.append('registry.npmjs.org')
    for role in roles:
        path = metadata / (role + '.json')
        require(metadata.resolve() in path.resolve().parents, 'cached metadata escaped owned directory')
        signed = json.loads(path.read_bytes())['signed']
        observed[role] = {'version': signed['version'], 'expires': signed['expires']}
        if role == 'root':
            observed[role]['root_threshold'] = signed['roles']['root']['threshold']
    return {'state': 'target-verified-under-selected-bootstrap', 'update_started_at': started,
            'observed_at': datetime.now(timezone.utc).isoformat(), 'metadata': observed,
            'bootstrap_sha256': expected_seed_sha256,
            'target': {'name': info.path, 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
            'scope': 'One software target under the selected bootstrap, no ceremony-origin or full release/Veronica authorization claim'}


def deadline(signum, frame):
    raise TimeoutError('bounded public TUF probe deadline')


def main():
    lock = json.loads((ROOT / 'requirements.lock').read_text())
    require(set(lock['targets']) == set(TARGET_NAMES), 'target allowlist drift')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', required=True, choices=TARGET_NAMES)
    parser.add_argument('--work-dir', required=True, type=Path)
    args = parser.parse_args()
    check_environment(lock)
    b = lock['bootstrap']
    expected = lock['targets'][args.target]
    seed = (ROOT / b['filename']).read_bytes()
    require(len(seed) == b['size'], 'bootstrap length mismatch')
    previous = signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, 120)
    try:
        result = verify_repository(seed, b['sha256'], b['metadata_base_url'], b['target_base_url'],
                                   args.target, expected['size'], expected['sha256'], args.work_dir)
        print(json.dumps(result, indent=2))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


if __name__ == '__main__':
    main()
