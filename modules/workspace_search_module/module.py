"""Sandboxed read-only workspace inspection module for B08 governed host (CT717).

Strictly jailed inside operator-configured `VERONICA_WORKSPACE_SEARCH_ROOT` with:
  - Fail-closed rejection when root is unconfigured, a symlink, or filesystem root `/`
  - Segment-by-segment symlink & traversal (`..`, absolute, null byte) rejection
  - Atomic `O_NOFOLLOW` reads on POSIX
  - Sensitive file/directory exclusion (`.git`, `.ssh`, `.env*`, `*.pem`, `*.key`, `*secret*`, `*id_rsa*`, `*id_ed25519*`)
  - Bounded scan/read/result limits (zero ReDoS, zero writes, zero network, zero third-party deps)
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import List


WORKSPACE_SEARCH_ROOT_ENV_VAR = 'VERONICA_WORKSPACE_SEARCH_ROOT'
_SENSITIVE_DIRS = frozenset(('.git', '.ssh', '.aws', '.gnupg', '__pycache__'))
_SENSITIVE_SUFFIXES = ('.pem', '.key', '.p12', '.pfx', '.kdbx')
_SENSITIVE_SUBSTRINGS = ('id_rsa', 'id_ed25519', 'secret')
_MAX_SCAN_FILES = 500
_MAX_SEARCH_FILE_BYTES = 262144


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _is_sensitive_name(name: str) -> bool:
    low = name.lower()
    if low in _SENSITIVE_DIRS:
        return True
    if low == '.env' or low.startswith('.env.'):
        return True
    if any(low.endswith(suf) for suf in _SENSITIVE_SUFFIXES):
        return True
    if any(sub in low for sub in _SENSITIVE_SUBSTRINGS):
        return True
    return False


def _resolve_jailed_root() -> Path:
    raw = os.environ.get(WORKSPACE_SEARCH_ROOT_ENV_VAR, '').strip()
    if not raw:
        raise PermissionError('workspace-search-root-not-configured')
    p = Path(raw)
    if p.is_symlink():
        raise PermissionError('workspace-search-root-symlink-rejected')
    if not p.is_dir():
        raise ValueError('workspace-search-root-not-directory')
    resolved = p.resolve(strict=True)
    if resolved == resolved.parent:
        raise PermissionError('workspace-search-root-too-broad')
    return resolved


def _safe_resolve_under_root(root: Path, rel_path: str, *, allow_root: bool = False) -> Path:
    if not isinstance(rel_path, str):
        raise ValueError('workspace-search-path-invalid')
    cleaned = rel_path.strip()
    if cleaned in ('', '.'):
        if allow_root:
            return root
        raise ValueError('workspace-search-path-invalid')
    if '\x00' in cleaned or cleaned.startswith(('/', '\\')) or ':' in cleaned:
        raise PermissionError('workspace-search-path-escape')
    parts = [p for p in cleaned.replace('\\', '/').split('/') if p]
    if not parts:
        if allow_root:
            return root
        raise ValueError('workspace-search-path-invalid')
    cur = root
    for part in parts:
        if part in ('.', '..'):
            raise PermissionError('workspace-search-path-escape')
        if _is_sensitive_name(part):
            raise PermissionError('workspace-search-sensitive-path-blocked')
        cur = cur / part
        if cur.is_symlink():
            raise PermissionError('workspace-search-symlink-rejected')
    if not cur.exists():
        raise FileNotFoundError(f'workspace-search-not-found:{cleaned}')
    resolved = cur.resolve(strict=True)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise PermissionError('workspace-search-path-escape') from exc
    return resolved


def _read_bounded_nofollow(path: Path, max_bytes: int) -> bytes:
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        raise PermissionError('workspace-search-open-rejected') from exc
    try:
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
    root = _resolve_jailed_root()

    if action == 'list':
        rel_dir = payload.get('path', '.')
        max_results = _require_bounded_int(payload.get('max_results'), 20, 1, 50, 'max-results')
        target_dir = _safe_resolve_under_root(root, rel_dir, allow_root=True)
        if not target_dir.is_dir():
            raise ValueError('workspace-search-not-directory')
        entries: List[str] = []
        scanned = 0
        truncated = False
        for cur_str, dirnames, filenames in os.walk(str(target_dir), followlinks=False):
            cur_dir = Path(cur_str)
            dirnames[:] = sorted(
                d for d in dirnames if not _is_sensitive_name(d) and not (cur_dir / d).is_symlink()
            )
            for fname in sorted(filenames):
                if _is_sensitive_name(fname):
                    continue
                fpath = cur_dir / fname
                if fpath.is_symlink():
                    continue
                scanned += 1
                if scanned > _MAX_SCAN_FILES:
                    truncated = True
                    break
                try:
                    rel = fpath.resolve(strict=True).relative_to(root).as_posix()
                except Exception:
                    continue
                entries.append(rel)
                if len(entries) >= max_results:
                    truncated = True
                    break
            if truncated:
                break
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
        rel_file = payload.get('path')
        max_bytes = _require_bounded_int(payload.get('max_bytes'), 8192, 1, 32768, 'max-bytes')
        fpath = _safe_resolve_under_root(root, rel_file, allow_root=False)
        if not fpath.is_file():
            raise ValueError('workspace-search-not-file')
        raw = _read_bounded_nofollow(fpath, max_bytes)
        truncated = len(raw) > max_bytes
        content = raw[:max_bytes].decode('utf-8', errors='replace')
        rel_posix = fpath.relative_to(root).as_posix()
        body = {
            'module_id': 'workspace-search-module',
            'capability': 'workspace.readonly_search',
            'action': 'read',
            'path': rel_posix,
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
    rel_dir = payload.get('path', '.')
    max_results = _require_bounded_int(payload.get('max_results'), 20, 1, 50, 'max-results')
    target_dir = _safe_resolve_under_root(root, rel_dir, allow_root=True)
    if not target_dir.is_dir():
        raise ValueError('workspace-search-not-directory')

    needle = query if case_sensitive else query.lower()
    matches: List[dict] = []
    files_scanned = 0
    truncated = False
    for cur_str, dirnames, filenames in os.walk(str(target_dir), followlinks=False):
        cur_dir = Path(cur_str)
        dirnames[:] = sorted(
            d for d in dirnames if not _is_sensitive_name(d) and not (cur_dir / d).is_symlink()
        )
        for fname in sorted(filenames):
            if _is_sensitive_name(fname):
                continue
            fpath = cur_dir / fname
            if fpath.is_symlink():
                continue
            files_scanned += 1
            if files_scanned > _MAX_SCAN_FILES:
                truncated = True
                break
            try:
                resolved = fpath.resolve(strict=True)
                rel = resolved.relative_to(root).as_posix()
                raw = _read_bounded_nofollow(resolved, _MAX_SEARCH_FILE_BYTES)
            except Exception:
                continue
            if b'\x00' in raw[:4096]:
                continue
            text = raw[:_MAX_SEARCH_FILE_BYTES].decode('utf-8', errors='replace')
            for lineno, line in enumerate(text.splitlines(), start=1):
                hay = line if case_sensitive else line.lower()
                if needle in hay:
                    matches.append({
                        'path': rel,
                        'line': lineno,
                        'snippet': line[:240],
                    })
                    if len(matches) >= max_results:
                        truncated = True
                        break
            if truncated:
                break
        if truncated:
            break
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
