"""Owned stdlib-only OS negatives; no SDK or real registry inputs."""
import errno
import json
import os
from pathlib import Path
import socket
import sys

allowed, denied, output, port = sys.argv[1:]
result = {'allowed_read': Path(allowed).read_bytes() == b'allowed-fixture'}

def refused(action):
    try:
        action()
    except OSError as exc:
        return exc.errno in (errno.EPERM, errno.EACCES)
    return False

result['denied_read'] = refused(lambda: Path(denied).read_bytes())
def write():
    with open(output, 'xb') as stream:
        stream.write(b'synthetic unexpected write')
result['denied_write'] = refused(write)
def connect():
    with socket.socket() as client:
        client.settimeout(1)
        client.connect(('127.0.0.1', int(port)))
result['denied_network'] = refused(connect)
def fork():
    pid = os.fork()
    if pid == 0:
        os._exit(77)
    os.waitpid(pid, 0)
result['denied_fork'] = refused(fork)
result['denied_exec'] = refused(lambda: os.execve('/usr/bin/true', ['true'], {'PATH': '/usr/bin:/bin'}))
print(json.dumps(result, sort_keys=True))
if not all(result.values()):
    raise SystemExit(1)
