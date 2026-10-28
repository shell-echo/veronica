"""Host-only diagnostic: macOS bind permission versus inbound permission.

No target package, external address, user file, credential, or global setting.
The parent bounds a single child and keeps its PID until termination/reaping.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import signal
import socket
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
HOST_PYTHON = Path('/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3')
DYLD = Path('/System/Library/Sandbox/Profiles/dyld-support.sb')
DYLD_SHA = '06215a5d32689aefe395c29710e182eb54ba22162f50df8b4842290f8a19bf1c'
CHILD = r'''
import errno, json, socket
result = {}
s = socket.socket()
try:
    s.bind(('127.0.0.1', 0))
    result['bind'] = {'state': 'ok', 'port': s.getsockname()[1]}
    try:
        s.listen(1)
        result['listen'] = {'state': 'ok'}
    except OSError as e:
        result['listen'] = {'state': 'denied', 'errno': e.errno}
finally:
    s.close()
print(json.dumps(result, sort_keys=True))
'''


def quote(path):
    text = str(path)
    if not text.startswith('/') or any(x in text for x in ('"', '\\', '\n', '\r')):
        raise ValueError('unsafe sandbox literal')
    return '"' + text + '"'


def profile(scratch, inbound):
    runtime = HOST_PYTHON.parent.parent.parent
    lines = [
        '(version 1)', '(deny default)', '(import ' + quote(DYLD) + ')',
        '(allow syscall*)', '(allow sysctl-read)',
        '(allow process-exec (subpath ' + quote(runtime) + '))',
        '(allow file-read* (subpath ' + quote(runtime) + ') (subpath ' + quote(scratch) + ')'
        ' (subpath "/System/Library") (subpath "/usr/lib")'
        ' (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))',
        '(allow file-read-metadata (subpath "/Applications") (subpath "/System") (subpath "/usr"))',
        '(allow network-bind (local tcp "localhost:*"))',
    ]
    if inbound:
        lines.append('(allow network-inbound (local tcp "localhost:*"))')
    return '\n'.join(lines) + '\n'


def limits():
    for key, val in [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_NOFILE, 32),
                     (resource.RLIMIT_CPU, 5), (resource.RLIMIT_FSIZE, 8192)]:
        resource.setrlimit(key, (val, val))


def run_probe():
    if sys.version_info[:3] != (3, 9, 6) or platform.system() != 'Darwin':
        raise RuntimeError('unexpected host')
    if hashlib.sha256(DYLD.read_bytes()).hexdigest() != DYLD_SHA:
        raise RuntimeError('dyld profile drift')
    result = {'kind': 'host-only-synthetic-network-probe', 'target_executed': False,
              'public_network': False, 'cases': [], 'cleanup': False}
    with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-probe-', dir=str(BASE)) as td:
        root = Path(td).resolve()
        script = root / 'probe.py'
        script.write_text(CHILD)
        for inbound in (False, True):
            policy = root / 'probe.sb'
            policy.write_text(profile(root, inbound))
            child = subprocess.Popen(['/usr/bin/sandbox-exec', '-f', str(policy),
                                      str(HOST_PYTHON), '-I', '-S', '-B', str(script)],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, cwd=str(root),
                                     env={'PATH': '/usr/bin:/bin', 'HOME': str(root), 'TMPDIR': str(root)},
                                     preexec_fn=limits)
            try:
                out, err = child.communicate(timeout=10)
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=5)
            if len(out) + len(err) > 8192:
                raise RuntimeError('probe output exceeded')
            result['cases'].append({'inbound_allowed': inbound, 'returncode': child.returncode,
                                    'stdout': out.decode(), 'stderr': err.decode()})
    result['cleanup'] = not root.exists()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--probe', action='store_true')
    args = parser.parse_args()
    if args.probe:
        print(json.dumps(run_probe(), indent=2, sort_keys=True))
    else:
        print('offline; use --probe for the host-only synthetic test')
