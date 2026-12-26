"""Standalone file operation executed inside the coding sandbox."""
import base64
import fcntl
import hashlib
import json
import os
import secrets
import stat
import sys
from contextlib import ExitStack

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_LIMIT = 16 * 1024 * 1024
SESSION_LIMIT = 64 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def usage(directory):
    total = 0
    for entry in os.listdir(directory):
        info = os.stat(entry, dir_fd=directory, follow_symlinks=False)
        if stat.S_ISDIR(info.st_mode):
            fd = os.open(entry, DIRECTORY, dir_fd=directory)
            try:
                total += usage(fd)
            finally:
                os.close(fd)
        elif stat.S_ISREG(info.st_mode):
            total += info.st_size
    return total


def operate(req, root='/mnt/user-data'):
    op = req['operation']
    path = req['path']
    require(path.startswith('/mnt/user-data/'), 'invalid-path')
    parts = path[len('/mnt/user-data/'):].split('/')
    require(len(parts) > 1 and not any(p in ('', '.', '..') for p in parts), 'invalid-path')
    require(parts[0] in ('workspace', 'outputs') or (op == 'read' and parts[0] == 'uploads'), 'invalid-root')
    with ExitStack() as stack:
        def directory(name, parent=None):
            fd = os.open(name, DIRECTORY, dir_fd=parent)
            stack.callback(os.close, fd)
            return fd

        top = directory(root)
        fcntl.flock(top, fcntl.LOCK_SH if op == 'read' else fcntl.LOCK_EX)
        parent = top
        for part in parts[:-1]:
            try:
                parent = directory(part, parent)
            except FileNotFoundError:
                if op != 'write' or 'expected_sha256' in req or 'expected_size' in req:
                    raise
                os.mkdir(part, 0o700, dir_fd=parent)
                parent = directory(part, parent)
        name = parts[-1]

        def version():
            try:
                st = os.stat(name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                return None
            require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'not-regular')
            require(st.st_size <= FILE_LIMIT, 'file-quota')
            return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns

        before = version()
        if op == 'read' and req.get('skip_sha256'):
            # Fast O(page) streaming read bound to immutable `(dev, ino, size, mtime_ns, ctime_ns)`.
            require(before is not None, 'not-found')
            start = req.get('offset', 0)
            require(start <= before[2], 'invalid-offset')
            lim = req.get('limit', 2048)
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            with os.fdopen(fd, 'rb') as handle:
                info = os.fstat(fd)
                require(stat.S_ISREG(info.st_mode) and before[:2] == (info.st_dev, info.st_ino), 'source-changed')
                handle.seek(start)
                page = handle.read(lim)
            require(version() == before, 'source-changed')
            end = start + len(page)
            try:
                text = None if req.get('binary') else page.decode()
            except UnicodeDecodeError:
                text = None
            return dict(ok=True, path=path, size=before[2], total_size=before[2], sha256='',
                        source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                        next_offset=end, eof=end == before[2], is_text=text is not None,
                        content=text, content_base64=base64.b64encode(page).decode())

        old = b''
        if before is not None:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            with os.fdopen(fd, 'rb') as handle:
                info = os.fstat(fd)
                require(stat.S_ISREG(info.st_mode) and before[:2] == (info.st_dev, info.st_ino), 'source-changed')
                old = handle.read(FILE_LIMIT + 1)
            require(version() == before and len(old) == before[2], 'source-changed')
        digest = hashlib.sha256(old).hexdigest()
        if op == 'read':
            require(before is not None, 'not-found')
            start = req.get('offset', 0)
            require(start <= len(old), 'invalid-offset')
            page = old[start:start + req.get('limit', 2048)]
            end = start + len(page)
            try:
                text = None if req.get('binary') else page.decode()
            except UnicodeDecodeError:
                text = None
            return dict(ok=True, path=path, size=len(old), total_size=len(old), sha256=digest,
                        source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                        next_offset=end, eof=end == len(old), is_text=text is not None,
                        content=text, content_base64=base64.b64encode(page).decode())

        if op != 'write' or 'expected_sha256' in req or 'expected_size' in req:
            require(before is not None, 'source-changed')
        require(req.get('expected_sha256', digest) == digest and
                req.get('expected_size', len(old)) == len(old), 'source-changed')
        if op == 'replace':
            old.decode()
            needle = req['old_str'].encode()
            pos = old.find(needle)
            require(needle and pos >= 0 and old.find(needle, pos + 1) < 0, 'non-unique-match')
            new = old.replace(needle, req['new_str'].encode(), 1)
        elif op == 'append':
            old.decode()
            new = old + req['content'].encode()
        else:
            require(op == 'write', 'invalid-operation')
            new = req['content'].encode()
        require(len(new) <= FILE_LIMIT, 'file-quota')
        total = 0
        for folder in ('workspace', 'outputs'):
            try:
                folder_fd = directory(folder, top)
            except FileNotFoundError:
                continue
            total += usage(folder_fd)
        require(total - len(old) + len(new) <= SESSION_LIMIT, 'session-quota')
        tmp = '.vrn-' + secrets.token_hex(16)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        try:
            with os.fdopen(fd, 'wb') as handle:
                handle.write(new)
                handle.flush()
                os.fsync(fd)
            require(version() == before, 'source-changed')
            os.replace(tmp, name, src_dir_fd=parent, dst_dir_fd=parent)
        finally:
            try:
                os.unlink(tmp, dir_fd=parent)
            except FileNotFoundError:
                pass
        return dict(ok=True, path=path, bytes_written=len(new), size=len(new), sha256=hashlib.sha256(new).hexdigest())


if __name__ == '__main__':
    try:
        print(json.dumps(operate(json.loads(base64.b64decode(sys.argv[1])))))
    except (OSError, UnicodeError, RecursionError):
        print(json.dumps(dict(ok=False, error='sandbox-file-inaccessible')))
    except ValueError as error:
        print(json.dumps(dict(ok=False, error='sandbox-file-' + str(error), conflict=True)))
