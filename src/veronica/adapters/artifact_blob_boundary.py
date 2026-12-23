"""Exact sandbox source cuts and immutable private delivery bytes."""
import base64
import hashlib
import os
from pathlib import Path
import re
import stat

from .sandbox_boundary import normalize_sandbox_workspace_path
from .sandbox_file_ops import execute_file_op

OUTPUTS = '/mnt/user-data/outputs/'
MAX_BYTES = 16 * 1024 * 1024


def output_path(path):
    if (not isinstance(path, str) or not path.startswith(OUTPUTS) or '\\' in path
            or any(ord(c) < 32 for c in path) or normalize_sandbox_workspace_path(path) != path):
        raise ValueError('invalid-output-path')
    return path


def snapshot(path, execute):
    """Use the descriptor-based worker. Bind every page to the same file version."""
    path = output_path(path)
    data = bytearray()
    expected = None
    while True:
        req = dict(operation='read', path=path, offset=len(data), limit=96 * 1024, binary=True)
        try:
            page = execute_file_op(req, execute, ledger=None, session=None, call_id='')
            if not page['ok']:
                raise ValueError(page.get('error', 'source-unavailable'))
        except (ValueError, FileNotFoundError, PermissionError) as exc:
            reason = str(exc).removeprefix('sandbox-file-')
            lost_source = isinstance(exc, OSError) or reason in {
                'invalid-offset', 'not-found', 'inaccessible', 'not-regular', 'file-quota',
            }
            if reason == 'source-changed' or (expected is not None and lost_source):
                raise ValueError('source_changed') from None
            raise
        version = (page['sha256'], page['total_size'], page['source_version'])
        if expected is None:
            expected = version
        if version != expected or not 0 <= version[1] <= MAX_BYTES:
            raise ValueError('source_changed')
        raw = base64.b64decode(page['content_base64'], validate=True)
        if len(raw) > req['limit'] or (not raw and not page['eof']):
            raise ValueError('source_changed')
        data.extend(raw)
        if len(data) > version[1] or len(data) != page['next_offset']:
            raise ValueError('source_changed')
        if page['eof']:
            break
    if len(data) != expected[1] or hashlib.sha256(data).hexdigest() != expected[0]:
        raise ValueError('source_changed')
    return bytes(data), expected[2]


class ArtifactBlobs:
    def __init__(self, directory):
        self.root = Path(directory)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)

    def _path(self, revision):
        if not re.fullmatch('rev_[a-f0-9]{32}', revision):
            raise ValueError('invalid-revision')
        return self.root / revision

    def put(self, revision, data):
        path = self._path(revision)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o400)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(fd)

    def read(self, revision, size, digest):
        try:
            fd = os.open(self._path(revision), os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
            with os.fdopen(fd, 'rb') as handle:
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_size != size or size > MAX_BYTES:
                    raise PermissionError('blob-mismatch')
                data = handle.read(size + 1)
        except OSError:
            raise PermissionError('delivery-unavailable') from None
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise PermissionError('blob-mismatch')
        return data

    def delete(self, revision):
        self._path(revision).unlink(missing_ok=True)
