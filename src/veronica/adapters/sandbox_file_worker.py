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
MAX_LINE_READ_BYTES = 48 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _file_version(digest):
    return ('fv_' + digest[:12]) if isinstance(digest, str) and len(digest) >= 12 else ''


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
                        file_version='', source_version=hashlib.sha256(str(before).encode()).hexdigest(),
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
        fver = _file_version(digest)
        if op == 'read':
            require(before is not None, 'not-found')
            if 'start_line' in req or 'end_line' in req:
                try:
                    full_text = old.decode('utf-8')
                except UnicodeDecodeError:
                    return dict(ok=True, path=path, size=len(old), total_size=len(old), sha256=digest,
                                file_version=fver, source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                                is_text=False, mode='lines', content=None, eof=True)
                all_lines = full_text.splitlines()
                total_lines = len(all_lines)
                start_ln = int(req.get('start_line', 1))
                end_ln = int(req.get('end_line', min(total_lines, start_ln + 499)))
                if total_lines == 0:
                    return dict(ok=True, path=path, size=len(old), total_size=len(old), sha256=digest,
                                file_version=fver, source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                                is_text=True, mode='lines', start_line=1, end_line=0, total_lines=0,
                                has_more=False, next_start_line=1, eof=True, content='')
                require(1 <= start_ln <= total_lines, 'invalid-line-range')
                eff_end = min(total_lines, end_ln, start_ln + 799)
                rendered = []
                used_bytes = 0
                last_ln = start_ln - 1
                truncated_by_bytes = False
                line_truncated = False
                line_retained_bytes = 0
                line_total_bytes = 0
                for lineno in range(start_ln, eff_end + 1):
                    raw_line = all_lines[lineno - 1]
                    prefix = f'{lineno}: '
                    formatted = f'{prefix}{raw_line}'
                    b_len = len(formatted.encode('utf-8')) + 1
                    if not rendered and b_len > MAX_LINE_READ_BYTES:
                        suffix = ' ... [line truncated; use offset/limit byte mode]'
                        avail = max(64, MAX_LINE_READ_BYTES - len(prefix.encode('utf-8')) - len(suffix.encode('utf-8')) - 1)
                        raw_lb = raw_line.encode('utf-8')
                        clipped = raw_lb[:avail]
                        while clipped and (clipped[-1] & 0xC0) == 0x80:
                            clipped = clipped[:-1]
                        if clipped and (clipped[-1] & 0x80):
                            # Trim incomplete multi-byte lead byte
                            lead = clipped[-1]
                            need = 2 if (lead & 0xE0) == 0xC0 else (3 if (lead & 0xF0) == 0xE0 else 4)
                            if need > 1:
                                clipped = clipped[:-1]
                        rendered.append(prefix + clipped.decode('utf-8', 'replace') + suffix)
                        truncated_by_bytes = True
                        line_truncated = True
                        line_retained_bytes = len(clipped)
                        line_total_bytes = len(raw_lb)
                        last_ln = lineno
                        break
                    if rendered and used_bytes + b_len > MAX_LINE_READ_BYTES:
                        truncated_by_bytes = True
                        break
                    rendered.append(formatted)
                    used_bytes += b_len
                    last_ln = lineno
                has_more = line_truncated or (last_ln < total_lines)
                out_line = dict(ok=True, path=path, size=len(old), total_size=len(old), sha256=digest,
                                file_version=fver, source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                                is_text=True, mode='lines', start_line=start_ln, end_line=last_ln,
                                total_lines=total_lines, has_more=has_more,
                                next_start_line=(last_ln + 1) if (last_ln < total_lines) else total_lines + 1,
                                truncated_by_bytes=truncated_by_bytes, line_truncated=line_truncated,
                                eof=not has_more, content='\n'.join(rendered))
                if line_truncated:
                    out_line['line_byte_offset'] = line_retained_bytes
                    out_line['line_total_bytes'] = line_total_bytes
                return out_line

            start = req.get('offset', 0)
            require(start <= len(old), 'invalid-offset')
            page = old[start:start + req.get('limit', 2048)]
            end = start + len(page)
            try:
                text = None if req.get('binary') else page.decode()
            except UnicodeDecodeError:
                text = None
            return dict(ok=True, path=path, size=len(old), total_size=len(old), sha256=digest,
                        file_version=fver, source_version=hashlib.sha256(str(before).encode()).hexdigest(),
                        next_offset=end, eof=end == len(old), is_text=text is not None,
                        content=text, content_base64=base64.b64encode(page).decode())

        if op != 'write' or 'expected_sha256' in req or 'expected_size' in req:
            require(before is not None, 'source-changed')
        require(req.get('expected_sha256', digest) == digest and
                req.get('expected_size', len(old)) == len(old), 'source-changed')
        edits_applied = 0
        if op == 'replace':
            old.decode()
            if 'edits' in req:
                raw_edits = req['edits']
                require(isinstance(raw_edits, list) and 1 <= len(raw_edits) <= 20, 'invalid-replacement')
                spans = []
                for item in raw_edits:
                    needle = item['old_str'].encode()
                    pos = old.find(needle)
                    require(needle and pos >= 0 and old.find(needle, pos + 1) < 0, 'non-unique-match')
                    spans.append((pos, pos + len(needle), item['new_str'].encode()))
                spans.sort(key=lambda sp: sp[0])
                for idx in range(1, len(spans)):
                    require(spans[idx - 1][1] <= spans[idx][0], 'overlapping-edits')
                out_chunks = []
                cursor = 0
                for start_p, end_p, repl in spans:
                    out_chunks.append(old[cursor:start_p])
                    out_chunks.append(repl)
                    cursor = end_p
                out_chunks.append(old[cursor:])
                new = b''.join(out_chunks)
                edits_applied = len(spans)
            else:
                needle = req['old_str'].encode()
                pos = old.find(needle)
                require(needle and pos >= 0 and old.find(needle, pos + 1) < 0, 'non-unique-match')
                new = old.replace(needle, req['new_str'].encode(), 1)
                edits_applied = 1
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
        new_digest = hashlib.sha256(new).hexdigest()
        res = dict(ok=True, path=path, bytes_written=len(new), size=len(new),
                   sha256=new_digest, file_version=_file_version(new_digest))
        if op == 'replace':
            res['edits_applied'] = edits_applied
        return res


if __name__ == '__main__':
    try:
        print(json.dumps(operate(json.loads(base64.b64decode(sys.argv[1])))))
    except (OSError, UnicodeError, RecursionError):
        print(json.dumps(dict(ok=False, error='sandbox-file-inaccessible')))
    except ValueError as error:
        print(json.dumps(dict(ok=False, error='sandbox-file-' + str(error), conflict=True)))
