"""Sandboxed read-only workspace inspection module for B08 governed host (CT717).

Strictly jailed inside operator-configured `VERONICA_WORKSPACE_SEARCH_ROOT` with:
  - Fail-closed rejection when root is unconfigured, relative, symlink, broad system root, or sensitive dir
  - TOCTOU-resistant `dir_fd` + `O_DIRECTORY | O_NOFOLLOW` segment-by-segment traversal on POSIX
  - Non-blocking `O_RDONLY | O_NOFOLLOW | O_NONBLOCK` + `fstat` `S_ISREG` guards (FIFO/device/socket safe)
  - Sensitive file/directory exclusion (`.git`, `.ssh`, `.aws`, `.gnupg`, `.env*`, `.netrc`, `.npmrc`,
    `.pypirc`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.kdbx`, `*secret*`, `*id_rsa*`, `*id_ed25519*`, `*id_dsa*`, `*id_ecdsa*`)
  - Bounded directory, entry, file, byte, and match limits (zero ReDoS, zero writes, zero network, zero third-party deps)
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Iterator, List, Tuple


WORKSPACE_SEARCH_ROOT_ENV_VAR = 'VERONICA_WORKSPACE_SEARCH_ROOT'
_SENSITIVE_DIRS = frozenset(('.git', '.ssh', '.aws', '.gnupg', '__pycache__'))
_SENSITIVE_EXACT = frozenset(('.netrc', '.npmrc', '.pypirc'))
_SENSITIVE_SUFFIXES = ('.pem', '.key', '.p12', '.pfx', '.kdbx')
_SENSITIVE_SUBSTRINGS = ('id_rsa', 'id_ed25519', 'id_dsa', 'id_ecdsa', 'secret')
_BROAD_SYSTEM_ROOTS = frozenset((
    '/', '/etc', '/private/etc', '/var', '/private/var', '/usr', '/bin', '/sbin',
    '/lib', '/lib64', '/proc', '/sys', '/dev', '/Users', '/home', '/root',
    '/private', '/System', '/Library',
))
_MAX_SCAN_FILES = 500
_MAX_WALK_DIRS = 200
_MAX_WALK_ENTRIES = 2000
_MAX_WALK_DEPTH = 32
_MAX_SEARCH_FILE_BYTES = 262144

_O_NOFOLLOW = getattr(os, 'O_NOFOLLOW', 0)
_O_DIRECTORY = getattr(os, 'O_DIRECTORY', 0)
_O_NONBLOCK = getattr(os, 'O_NONBLOCK', 0)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _is_sensitive_name(name: str) -> bool:
    low = name.lower()
    if low in _SENSITIVE_DIRS or low in _SENSITIVE_EXACT:
        return True
    if low.startswith('.env'):
        return True
    if any(low.endswith(suf) for suf in _SENSITIVE_SUFFIXES):
        return True
    if any(sub in low for sub in _SENSITIVE_SUBSTRINGS):
        return True
    return False


def _open_jailed_root_fd() -> Tuple[int, Path]:
    raw = os.environ.get(WORKSPACE_SEARCH_ROOT_ENV_VAR, '').strip()
    if not raw:
        raise PermissionError('workspace-search-root-not-configured')
    if '\x00' in raw:
        raise PermissionError('workspace-search-root-invalid')
    p = Path(raw)
    if not p.is_absolute() or '..' in p.parts:
        raise PermissionError('workspace-search-root-invalid')
    if p.is_symlink():
        raise PermissionError('workspace-search-root-symlink-rejected')
    if not p.exists():
        raise ValueError('workspace-search-root-not-directory')
    if not p.is_dir():
        raise ValueError('workspace-search-root-not-directory')
    resolved = p.resolve(strict=True)
    broad = set(_BROAD_SYSTEM_ROOTS)
    try:
        broad.add(str(Path.home().resolve()))
    except Exception:
        pass
    if resolved == resolved.parent or str(resolved) in broad:
        raise PermissionError('workspace-search-root-too-broad')
    if _is_sensitive_name(resolved.name):
        raise PermissionError('workspace-search-sensitive-path-blocked')
    try:
        root_fd = os.open(str(p), os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise PermissionError('workspace-search-root-symlink-rejected') from exc
        if exc.errno == errno.ENOTDIR:
            if p.is_symlink():
                raise PermissionError('workspace-search-root-symlink-rejected') from exc
            raise ValueError('workspace-search-root-not-directory') from exc
        raise PermissionError('workspace-search-root-open-rejected') from exc
    return root_fd, resolved


def _parse_relative_parts(rel_path: object, *, allow_root: bool) -> List[str]:
    if not isinstance(rel_path, str):
        raise ValueError('workspace-search-path-invalid')
    cleaned = rel_path.strip()
    if '\x00' in cleaned:
        raise PermissionError('workspace-search-path-escape')
    if cleaned in ('', '.'):
        if allow_root:
            return []
        raise ValueError('workspace-search-path-invalid')
    if cleaned.startswith(('/', '\\')) or ':' in cleaned:
        raise PermissionError('workspace-search-path-escape')
    parts = [seg for seg in cleaned.replace('\\', '/').split('/') if seg]
    if not parts:
        if allow_root:
            return []
        raise ValueError('workspace-search-path-invalid')
    if len(parts) > _MAX_WALK_DEPTH:
        raise ValueError('workspace-search-path-too-deep')
    for part in parts:
        if part in ('.', '..'):
            raise PermissionError('workspace-search-path-escape')
        if _is_sensitive_name(part):
            raise PermissionError('workspace-search-sensitive-path-blocked')
    return parts


def _open_subpath_dir_fd(root_fd: int, parts: List[str]) -> int:
    """Descend segment-by-segment from root_fd using O_DIRECTORY | O_NOFOLLOW."""
    cur_fd = os.dup(root_fd)
    for part in parts:
        try:
            next_fd = os.open(part, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=cur_fd)
        except OSError as exc:
            is_symlink = False
            if exc.errno == errno.ENOTDIR:
                try:
                    is_symlink = stat.S_ISLNK(os.lstat(part, dir_fd=cur_fd).st_mode)
                except OSError:
                    is_symlink = False
            os.close(cur_fd)
            if exc.errno == errno.ELOOP or is_symlink:
                raise PermissionError('workspace-search-symlink-rejected') from exc
            if exc.errno == errno.ENOENT:
                raise FileNotFoundError(f'workspace-search-not-found:{"/".join(parts)}') from exc
            if exc.errno == errno.ENOTDIR:
                raise ValueError('workspace-search-not-directory') from exc
            raise PermissionError('workspace-search-open-rejected') from exc
        os.close(cur_fd)
        cur_fd = next_fd
    return cur_fd


def _read_regular_file_at(parent_fd: int, leaf: str, max_bytes: int) -> bytes:
    """Open leaf under parent_fd with O_NOFOLLOW | O_NONBLOCK and verify S_ISREG before reading."""
    try:
        fd = os.open(leaf, os.O_RDONLY | _O_NOFOLLOW | _O_NONBLOCK, dir_fd=parent_fd)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise PermissionError('workspace-search-symlink-rejected') from exc
        if exc.errno == errno.ENOENT:
            raise FileNotFoundError(f'workspace-search-not-found:{leaf}') from exc
        if exc.errno == errno.EISDIR:
            raise ValueError('workspace-search-not-file') from exc
        raise PermissionError('workspace-search-open-rejected') from exc
    try:
        st = os.fstat(fd)
        if stat.S_ISDIR(st.st_mode):
            raise ValueError('workspace-search-not-file')
        if not stat.S_ISREG(st.st_mode):
            raise PermissionError('workspace-search-non-regular-file-rejected')
        chunks: List[bytes] = []
        remaining = max_bytes + 1
        while remaining > 0:
            chunk = os.read(fd, min(remaining, 16384))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b''.join(chunks)
    finally:
        os.close(fd)


def _walk_regular_files_dirfd(
    start_fd: int,
    start_prefix: str,
    state: dict,
) -> Iterator[Tuple[int, str, str]]:
    """Depth-bounded deterministic DFS yielding (parent_dir_fd, filename, rel_posix) with zero TOCTOU deref."""
    def _recurse(dir_fd: int, prefix: str, depth: int) -> Iterator[Tuple[int, str, str]]:
        state['visited_dirs'] += 1
        if state['visited_dirs'] > _MAX_WALK_DIRS:
            state['walk_truncated'] = True
            return
        try:
            names = sorted(os.listdir(dir_fd))
        except OSError:
            return
        subdirs: List[Tuple[str, str]] = []
        for name in names:
            state['visited_entries'] += 1
            if state['visited_entries'] > _MAX_WALK_ENTRIES:
                state['walk_truncated'] = True
                return
            if _is_sensitive_name(name):
                continue
            try:
                st = os.lstat(name, dir_fd=dir_fd)
            except OSError:
                continue
            if stat.S_ISLNK(st.st_mode):
                continue
            rel = f'{prefix}/{name}' if prefix else name
            if stat.S_ISREG(st.st_mode):
                yield (dir_fd, name, rel)
            elif stat.S_ISDIR(st.st_mode):
                if depth < _MAX_WALK_DEPTH:
                    subdirs.append((name, rel))
                else:
                    state['walk_truncated'] = True
        for dname, drel in subdirs:
            try:
                child_fd = os.open(dname, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW, dir_fd=dir_fd)
            except OSError:
                continue
            try:
                yield from _recurse(child_fd, drel, depth + 1)
            finally:
                os.close(child_fd)
            if state['walk_truncated']:
                return

    yield from _recurse(start_fd, start_prefix, 0)


def _require_bounded_int(val: object, default: int, lo: int, hi: int, name: str) -> int:
    if val is None:
        return default
    if type(val) is not int or val < lo or val > hi:
        raise ValueError(f'workspace-search-invalid-{name}')
    return val


def handle(payload: dict) -> dict:
    """Execute bounded read-only workspace list/read/search inside jailed root."""
    if not isinstance(payload, dict):
        raise ValueError('module-payload-must-be-dict')
    action = payload.get('action')
    if action not in ('list', 'read', 'search'):
        raise ValueError('workspace-search-invalid-action')

    root_fd, _ = _open_jailed_root_fd()
    try:
        if action == 'list':
            parts = _parse_relative_parts(payload.get('path', '.'), allow_root=True)
            max_results = _require_bounded_int(payload.get('max_results'), 20, 1, 50, 'max-results')
            start_fd = _open_subpath_dir_fd(root_fd, parts)
            try:
                entries: List[str] = []
                scanned = 0
                truncated = False
                walk_state = {'visited_dirs': 0, 'visited_entries': 0, 'walk_truncated': False}
                for _, _, rel in _walk_regular_files_dirfd(start_fd, '/'.join(parts), walk_state):
                    scanned += 1
                    if scanned > _MAX_SCAN_FILES:
                        truncated = True
                        break
                    if len(entries) >= max_results:
                        truncated = True
                        break
                    entries.append(rel)
                if walk_state['walk_truncated']:
                    truncated = True
            finally:
                os.close(start_fd)
            body = {
                'module_id': 'workspace-search-module',
                'capability': 'workspace.readonly_search',
                'action': 'list',
                'entries': entries,
                'entry_count': len(entries),
                'truncated': truncated,
            }
            return dict(body, result_digest=_canonical_digest(body))

        if action == 'read':
            parts = _parse_relative_parts(payload.get('path'), allow_root=False)
            max_bytes = _require_bounded_int(payload.get('max_bytes'), 8192, 1, 32768, 'max-bytes')
            parent_fd = _open_subpath_dir_fd(root_fd, parts[:-1])
            try:
                raw = _read_regular_file_at(parent_fd, parts[-1], max_bytes)
            finally:
                os.close(parent_fd)
            truncated = len(raw) > max_bytes
            content = raw[:max_bytes].decode('utf-8', errors='replace')
            body = {
                'module_id': 'workspace-search-module',
                'capability': 'workspace.readonly_search',
                'action': 'read',
                'path': '/'.join(parts),
                'content': content,
                'byte_length': len(raw[:max_bytes]),
                'truncated': truncated,
            }
            return dict(body, result_digest=_canonical_digest(body))

        # action == 'search'
        query = payload.get('query')
        if not isinstance(query, str) or not query.strip() or len(query) > 128:
            raise ValueError('workspace-search-invalid-query')
        case_sensitive = payload.get('case_sensitive', False)
        if type(case_sensitive) is not bool:
            raise ValueError('workspace-search-invalid-case-sensitive')
        parts = _parse_relative_parts(payload.get('path', '.'), allow_root=True)
        max_results = _require_bounded_int(payload.get('max_results'), 20, 1, 50, 'max-results')
        start_fd = _open_subpath_dir_fd(root_fd, parts)
        try:
            needle = query if case_sensitive else query.lower()
            matches: List[dict] = []
            files_scanned = 0
            truncated = False
            walk_state = {'visited_dirs': 0, 'visited_entries': 0, 'walk_truncated': False}
            for parent_fd, fname, rel in _walk_regular_files_dirfd(start_fd, '/'.join(parts), walk_state):
                files_scanned += 1
                if files_scanned > _MAX_SCAN_FILES:
                    truncated = True
                    break
                try:
                    raw = _read_regular_file_at(parent_fd, fname, _MAX_SEARCH_FILE_BYTES)
                except Exception:
                    continue
                if b'\x00' in raw[:4096]:
                    continue
                text = raw[:_MAX_SEARCH_FILE_BYTES].decode('utf-8', errors='replace')
                for lineno, line in enumerate(text.splitlines(), start=1):
                    hay = line if case_sensitive else line.lower()
                    if needle in hay:
                        if len(matches) >= max_results:
                            truncated = True
                            break
                        matches.append({
                            'path': rel,
                            'line': lineno,
                            'snippet': line[:240],
                        })
                if truncated:
                    break
            if walk_state['walk_truncated']:
                truncated = True
        finally:
            os.close(start_fd)
        body = {
            'module_id': 'workspace-search-module',
            'capability': 'workspace.readonly_search',
            'action': 'search',
            'query': query,
            'match_count': len(matches),
            'matches': matches,
            'files_scanned': min(files_scanned, _MAX_SCAN_FILES),
            'truncated': truncated,
        }
        return dict(body, result_digest=_canonical_digest(body))
    finally:
        os.close(root_fd)
