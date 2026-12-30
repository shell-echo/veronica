"""Private, runtime-lifetime & shared-store spill handlers for oversized tool results.

References never resolve outside their `(tenant, principal, session)` boundary and are
wiped atomically on session erasure (`erase(tenant, session)`).

Supports:
- Local single-node `ToolResultStore` (temp-directory backed, zero external deps).
- `SqliteSharedToolResultStore` (SQLite WAL backed for durable/multi-handle local testing).
- `PostgresToolResultStore` (PostgreSQL backed via lazy `asyncpg` / `PostgresPoolHandle`
  so multi-replica Option A3 deployments preserve 100% recoverable `result_ref` outputs).
- `InlineBoundedResultRef` (strict fail-closed inline fallback when no shared store exists).
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import struct
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
import weakref

from veronica.linear_regex import LinearRegex, LinearRegexError, RegexBudgetExceeded


_RESULT_REF_RE = re.compile(r'^tr_[0-9a-f]{32}\Z')
_MAX_SESSION_SPILL_BYTES = 64 * 1024 * 1024
_MAX_RESULT_LINE_READ_BYTES = 12 * 1024
_MAX_SEARCH_SCAN_BYTES = 2 * 1024 * 1024
_MAX_REGEX_LEN = 128
_MAX_REGEX_STEP_BUDGET = 1_500_000
_SEARCH_TEXT_FIELDS = ('extracted_text', 'visible_text', 'stdout', 'stderr', 'content', 'result', 'error')


def _pg_session_lock_key(tenant: str, session: str) -> int:
    """Deterministic signed 64-bit PostgreSQL advisory lock key for (tenant, session)."""
    digest = hashlib.sha256(
        b'veronica:tool_result_store:' + json.dumps([tenant, session], separators=(',', ':')).encode('utf-8')
    ).digest()
    return int(struct.unpack('>q', digest[:8])[0])


def _cleanup(root):
    try:
        shutil.rmtree(root)
    except FileNotFoundError:
        pass  # The runtime's parent data directory may already have been removed.


def _trim_incomplete_utf8_tail(buf: bytes) -> bytes:
    """Trim up to 3 trailing bytes if they form an incomplete multi-byte UTF-8 sequence."""
    n = len(buf)
    if n <= 1:
        return buf
    for back in range(1, min(4, n) + 1):
        b = buf[n - back]
        if b < 0x80:
            return buf
        if b >= 0xC0:
            if (b & 0xE0) == 0xC0:
                expected = 2
            elif (b & 0xF0) == 0xE0:
                expected = 3
            elif (b & 0xF8) == 0xF0:
                expected = 4
            else:
                return buf
            if back < expected and n - back >= 1:
                return buf[:n - back]
            return buf
    return buf


def _build_projection_summary(
    result: dict,
    *,
    raw_len: int,
    ref: str,
    source_truncated: bool,
    limit: int,
) -> dict:
    summary = {
        k: result[k]
        for k in (
            'ok', 'status', 'effect', 'exit_code', 'capability', 'slot', 'surface',
            'path', 'size', 'is_text', 'url', 'title', 'scroll',
            'human_takeover_required', 'guidance', 'recording_stop_failed',
            'snapshot_id', 'frame_asset_id', 'tab_id', 'timed_out', 'error_detail',
        )
        if k in result
    }
    if isinstance(summary.get('url'), str):
        summary['url'] = summary['url'][:512]
    if isinstance(summary.get('title'), str):
        summary['title'] = summary['title'][:200]
    if isinstance(summary.get('guidance'), str):
        summary['guidance'] = summary['guidance'][:320]
    if 'error_detail' in summary and len(json.dumps(summary['error_detail'], default=str)) > 400:
        summary.pop('error_detail', None)
    if isinstance(result.get('elements'), list):
        max_elems = 18 if limit >= 6000 else 8
        summary['elements'] = [
            {k: str(e[k])[:64] if k != 'ref' else e[k] for k in ('ref', 'role', 'name') if k in e}
            for e in result['elements'][:max_elems]
            if isinstance(e, dict)
        ]

    meta_tail = dict(
        truncated=True,
        projection_truncated=True,
        source_truncated=source_truncated,
        result_ref=ref,
        byte_length=raw_len,
        readable_range=[0, raw_len],
        encoding='utf-8-json',
    )

    # Respect caller limit strictly (bounded within 512..7600 ASCII JSON chars).
    max_json_len = max(512, min(int(limit), 7600))
    base_len = len(json.dumps(dict(summary, **meta_tail)))
    avail_ascii_budget = max(128, max_json_len - base_len - 128)
    text_fields = [
        key for key in ('extracted_text', 'visible_text', 'stdout', 'content', 'result', 'stderr', 'error')
        if isinstance(result.get(key), str) and result[key]
    ]

    def _clip_to_ascii_budget(text: str, budget: int) -> str:
        if budget <= 0 or not text:
            return ''
        if len(json.dumps(text)) <= budget:
            return text
        head_b = int(budget * 0.72)
        tail_b = max(0, budget - head_b - 32)
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if len(json.dumps(text[:mid])) <= head_b:
                lo = mid
            else:
                hi = mid - 1
        head = text[:lo]
        tail = ''
        if tail_b >= 48 and lo < len(text):
            t_lo, t_hi = 0, len(text) - lo
            while t_lo < t_hi:
                mid = (t_lo + t_hi + 1) // 2
                if len(json.dumps(text[-mid:])) <= tail_b:
                    t_lo = mid
                else:
                    t_hi = mid - 1
            if t_lo > 0:
                tail = text[-t_lo:]
        return f'{head}\n...[truncated]...\n{tail}' if tail else head

    if text_fields:
        weights = {
            'extracted_text': 4, 'visible_text': 4, 'stdout': 4, 'content': 4,
            'result': 2, 'stderr': 1, 'error': 1,
        }
        total_w = sum(weights.get(k, 1) for k in text_fields)
        for key in text_fields:
            share = max(120, int(avail_ascii_budget * weights.get(key, 1) / max(1, total_w)))
            summary[key] = _clip_to_ascii_budget(result[key], share)

    out = dict(summary, **meta_tail)
    while len(json.dumps(out)) > max_json_len and isinstance(out.get('elements'), list) and len(out['elements']) > 4:
        out['elements'] = out['elements'][:-2]
    return out


def _extract_searchable_sections(raw_bytes: bytes) -> List[Tuple[str, str]]:
    """Unpack stored JSON payload into `(field_name, text)` sections for search/line reading."""
    text = raw_bytes.decode('utf-8', 'replace')
    try:
        doc = json.loads(text)
    except Exception:
        return [('raw', text)]
    if not isinstance(doc, dict):
        return [('raw', text)]
    sections: List[Tuple[str, str]] = []
    for key in _SEARCH_TEXT_FIELDS:
        val = doc.get(key)
        if isinstance(val, str) and val:
            sections.append((key, val))
    return sections or [('raw', text)]


def _read_bytes_slice(
    raw_bytes: bytes,
    *,
    offset: int = 0,
    limit: int = 2048,
    query: Optional[str] = None,
    regex: bool = False,
    case_sensitive: bool = False,
    max_matches: int = 40,
    start_line: Optional[int] = None,
    end_line: Optional[int] = None,
    field: Optional[str] = None,
) -> dict:
    """Serve byte-offset, line-window, or keyword/regex search over a stored spill payload."""
    size = len(raw_bytes)
    if query is not None:
        if not isinstance(query, str) or not query or len(query) > 256:
            raise ValueError('tool-result-invalid-query')
        if type(regex) is not bool or type(case_sensitive) is not bool:
            raise ValueError('tool-result-invalid-query')
        if type(max_matches) is not int or not (1 <= max_matches <= 100):
            raise ValueError('tool-result-invalid-range')
        rx: Optional[LinearRegex] = None
        if regex:
            try:
                rx = LinearRegex(query, case_sensitive=case_sensitive, max_len=_MAX_REGEX_LEN)
            except LinearRegexError as exc:
                code = 'tool-result-unsafe-regex' if str(exc) == 'unsafe-regex' else 'tool-result-invalid-query'
                raise ValueError(code) from exc
        needle = query if case_sensitive else query.lower()
        sections = _extract_searchable_sections(raw_bytes)
        if field:
            sections = [(k, v) for k, v in sections if k == field]
        matches: List[Dict[str, Any]] = []
        truncated = False
        scanned_bytes = 0
        step_budget = [_MAX_REGEX_STEP_BUDGET]
        for sec_name, sec_text in sections:
            for lineno, line in enumerate(sec_text.splitlines(), 1):
                line_bytes = len(line.encode('utf-8', 'ignore')) + 1
                if scanned_bytes + line_bytes > _MAX_SEARCH_SCAN_BYTES:
                    truncated = True
                    break
                scanned_bytes += line_bytes
                hit = False
                if rx is not None:
                    try:
                        hit = rx.search(line, budget=step_budget)
                    except RegexBudgetExceeded:
                        truncated = True
                        break
                else:
                    hit = (needle in line) if case_sensitive else (needle in line.lower())
                if hit:
                    if len(matches) >= max_matches:
                        truncated = True
                        break
                    matches.append({'field': sec_name, 'line': lineno, 'text': line[:240]})
            if truncated:
                break
        return {
            'ok': True,
            'mode': 'search',
            'query': query,
            'matches': matches,
            'total_matches': len(matches),
            'truncated': truncated,
            'byte_length': size,
        }

    if start_line is not None or end_line is not None:
        sl = 1 if start_line is None else start_line
        if type(sl) is not int or sl < 1:
            raise ValueError('tool-result-invalid-range')
        el = (sl + 199) if end_line is None else end_line
        if type(el) is not int or el < sl or (el - sl + 1) > 300:
            raise ValueError('tool-result-invalid-range')
        sections = _extract_searchable_sections(raw_bytes)
        if field:
            matched_secs = [(k, v) for k, v in sections if k == field]
            sec_name, sec_text = matched_secs[0] if matched_secs else (field, '')
        else:
            sec_name, sec_text = sections[0]
        all_lines = sec_text.splitlines()
        total_lines = len(all_lines)
        if total_lines == 0:
            return {
                'ok': True,
                'mode': 'lines',
                'field': sec_name,
                'start_line': 1,
                'end_line': 0,
                'total_lines': 0,
                'has_more': False,
                'eof': True,
                'byte_length': size,
                'content': '',
            }
        if sl > total_lines:
            raise ValueError('tool-result-invalid-range')
        eff_el = min(total_lines, el)
        rendered: List[str] = []
        used = 0
        last_ln = sl - 1
        line_truncated = False
        line_retained_bytes = 0
        line_total_bytes = 0
        for lineno in range(sl, eff_el + 1):
            raw_line = all_lines[lineno - 1]
            prefix = f'{lineno}: '
            row = f'{prefix}{raw_line}'
            r_bytes = len(row.encode('utf-8')) + 1
            if not rendered and r_bytes > _MAX_RESULT_LINE_READ_BYTES:
                suffix = ' ... [line truncated; use offset/limit byte mode or query search]'
                avail = max(64, _MAX_RESULT_LINE_READ_BYTES - len(prefix.encode('utf-8')) - len(suffix.encode('utf-8')) - 1)
                raw_line_bytes = raw_line.encode('utf-8')
                clipped = _trim_incomplete_utf8_tail(raw_line_bytes[:avail])
                rendered.append(prefix + clipped.decode('utf-8', 'replace') + suffix)
                line_truncated = True
                line_retained_bytes = len(clipped)
                line_total_bytes = len(raw_line_bytes)
                last_ln = lineno
                break
            if rendered and used + r_bytes > _MAX_RESULT_LINE_READ_BYTES:
                break
            rendered.append(row)
            used += r_bytes
            last_ln = lineno
        has_more = line_truncated or (last_ln < total_lines)
        out_res: Dict[str, Any] = {
            'ok': True,
            'mode': 'lines',
            'field': sec_name,
            'start_line': sl,
            'end_line': last_ln,
            'total_lines': total_lines,
            'has_more': has_more,
            'next_start_line': (last_ln + 1) if (last_ln < total_lines) else total_lines + 1,
            'line_truncated': line_truncated,
            'eof': not has_more,
            'byte_length': size,
            'content': '\n'.join(rendered),
        }
        if line_truncated:
            out_res['line_byte_offset'] = line_retained_bytes
            out_res['line_total_bytes'] = line_total_bytes
        return out_res

    # Classic byte-range paging (strict 1..4096 byte limit preserved for contract compatibility)
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 4096:
        raise ValueError('tool-result-invalid-range')
    if offset > size:
        raise ValueError('tool-result-invalid-range')
    raw = raw_bytes[offset:offset + limit]

    def _build_page(chunk: bytes) -> dict:
        end_pos = offset + len(chunk)
        return dict(
            ok=True,
            content_base64=base64.b64encode(chunk).decode(),
            content=chunk.decode('utf-8', 'replace'),
            byte_length=size,
            offset=offset,
            next_offset=end_pos,
            eof=end_pos == size,
        )

    data = raw
    if offset + len(data) < size:
        data = _trim_incomplete_utf8_tail(data)
    out = _build_page(data)
    if len(json.dumps(out)) > 7800 and len(data) > 1:
        lo, hi = 1, len(data)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            cand = data[:mid]
            if offset + len(cand) < size:
                cand = _trim_incomplete_utf8_tail(cand)
            if len(json.dumps(_build_page(cand))) <= 7800:
                lo = mid
            else:
                hi = mid - 1
        final_chunk = data[:lo]
        if offset + len(final_chunk) < size:
            final_chunk = _trim_incomplete_utf8_tail(final_chunk)
        out = _build_page(final_chunk)
    return out


class ToolResultStore:
    def __init__(self, root=None):
        self._root = Path(tempfile.mkdtemp(prefix='tool-results-', dir=root))
        self.close = weakref.finalize(self, _cleanup, self._root)
        self._lock = threading.Lock()
        self._erased = set()

    def erase(self, tenant: str, session: str):
        directory = self._root / self._key(tenant, session)
        with self._lock:
            self._erased.add(directory)
            if directory.exists():
                shutil.rmtree(directory)

    @staticmethod
    def _key(*parts):
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    def session(self, tenant: str, principal: str, session: str):
        return ToolResultRef(self, self._root / self._key(tenant, session) / self._key(principal))


class ToolResultRef:
    def __init__(self, owner: ToolResultStore, directory: Path):
        self.owner = owner
        self.directory = directory

    def capture(self, result: dict, *, source_truncated: bool = False, limit: int = 3800) -> dict:
        raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
        if len(raw) <= limit and not source_truncated:
            return result
        ref = 'tr_' + secrets.token_hex(16)
        with self.owner._lock:
            if self.directory.parent in self.owner._erased or not self.owner.close.alive:
                raise ValueError('tool-result-unavailable')
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if sum(p.stat().st_size for p in self.directory.iterdir()) + len(raw) > _MAX_SESSION_SPILL_BYTES:
                raise ValueError('tool-result-session-quota')
            with (self.directory / ref).open('xb') as f:
                f.write(raw)
        return _build_projection_summary(
            result,
            raw_len=len(raw),
            ref=ref,
            source_truncated=source_truncated,
            limit=limit,
        )

    @staticmethod
    def _trim_incomplete_utf8_tail(buf: bytes) -> bytes:
        return _trim_incomplete_utf8_tail(buf)

    def read(
        self,
        result_ref: str,
        offset: int = 0,
        limit: int = 2048,
        *,
        query: Optional[str] = None,
        regex: bool = False,
        case_sensitive: bool = False,
        max_matches: int = 40,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        field: Optional[str] = None,
    ) -> dict:
        if not isinstance(result_ref, str) or _RESULT_REF_RE.fullmatch(result_ref) is None:
            raise ValueError('tool-result-invalid-reference')
        try:
            with self.owner._lock, (self.directory / result_ref).open('rb') as f:
                raw_bytes = f.read()
        except FileNotFoundError:
            raise ValueError('tool-result-unavailable') from None
        return _read_bytes_slice(
            raw_bytes,
            offset=offset,
            limit=limit,
            query=query,
            regex=regex,
            case_sensitive=case_sensitive,
            max_matches=max_matches,
            start_line=start_line,
            end_line=end_line,
            field=field,
        )


class _SharedSessionResultRef:
    """Session-scoped handle delegating capture/read to a shared DB-backed result store."""

    def __init__(self, store: Any, tenant: str, principal: str, session: str) -> None:
        self._store = store
        self._tenant = tenant
        self._principal = principal
        self._session = session

    def capture(self, result: dict, *, source_truncated: bool = False, limit: int = 3800) -> dict:
        raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(raw) <= limit and not source_truncated:
            return result
        ref = 'tr_' + secrets.token_hex(16)
        self._store._put_bytes(self._tenant, self._principal, self._session, ref, raw)
        return _build_projection_summary(
            result,
            raw_len=len(raw),
            ref=ref,
            source_truncated=source_truncated,
            limit=limit,
        )

    def read(
        self,
        result_ref: str,
        offset: int = 0,
        limit: int = 2048,
        *,
        query: Optional[str] = None,
        regex: bool = False,
        case_sensitive: bool = False,
        max_matches: int = 40,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        field: Optional[str] = None,
    ) -> dict:
        if not isinstance(result_ref, str) or _RESULT_REF_RE.fullmatch(result_ref) is None:
            raise ValueError('tool-result-invalid-reference')
        raw_bytes = self._store._get_bytes(self._tenant, self._principal, self._session, result_ref)
        if raw_bytes is None:
            raise ValueError('tool-result-unavailable')
        return _read_bytes_slice(
            raw_bytes,
            offset=offset,
            limit=limit,
            query=query,
            regex=regex,
            case_sensitive=case_sensitive,
            max_matches=max_matches,
            start_line=start_line,
            end_line=end_line,
            field=field,
        )


class SqliteSharedToolResultStore:
    """SQLite WAL shared tool-result store with strict tenant/principal/session isolation.

    Uses explicit `BEGIN IMMEDIATE` write transactions + `busy_timeout` so concurrent connections
    and processes strictly serialize quota checks and session erasure tombstones.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(
            str(self._db_path),
            timeout=30.0,
            isolation_level=None,
            check_same_thread=False,
        )
        self._conn.execute('PRAGMA busy_timeout=30000')
        self._conn.execute('PRAGMA journal_mode=WAL')
        self._conn.execute('PRAGMA synchronous=FULL')
        self._conn.execute('BEGIN IMMEDIATE')
        try:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_tool_results (
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    result_ref TEXT NOT NULL,
                    payload_bytes BLOB NOT NULL,
                    byte_length INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, principal_id, session_id, result_ref)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_tool_results_erased (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    erased_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, session_id)
                )
                """
            )
            self._conn.execute('COMMIT')
        except Exception:
            self._conn.execute('ROLLBACK')
            raise
        self._closed = False

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()

    def session(self, tenant: str, principal: str, session: str) -> _SharedSessionResultRef:
        return _SharedSessionResultRef(self, tenant, principal, session)

    def _put_bytes(self, tenant: str, principal: str, session: str, ref: str, raw: bytes) -> None:
        with self._lock:
            if self._closed:
                raise ValueError('tool-result-unavailable')
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                erased = self._conn.execute(
                    'SELECT 1 FROM veronica_tool_results_erased WHERE tenant_id = ? AND session_id = ?',
                    (tenant, session),
                ).fetchone()
                if erased is not None:
                    raise ValueError('tool-result-unavailable')
                row = self._conn.execute(
                    'SELECT COALESCE(SUM(byte_length), 0) FROM veronica_tool_results '
                    'WHERE tenant_id = ? AND principal_id = ? AND session_id = ?',
                    (tenant, principal, session),
                ).fetchone()
                used = int(row[0]) if row else 0
                if used + len(raw) > _MAX_SESSION_SPILL_BYTES:
                    raise ValueError('tool-result-session-quota')
                self._conn.execute(
                    'INSERT INTO veronica_tool_results '
                    '(tenant_id, principal_id, session_id, result_ref, payload_bytes, byte_length, created_at) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?)',
                    (tenant, principal, session, ref, raw, len(raw), time.time()),
                )
                self._conn.execute('COMMIT')
            except Exception:
                try:
                    self._conn.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
                raise

    def _get_bytes(self, tenant: str, principal: str, session: str, ref: str) -> Optional[bytes]:
        with self._lock:
            if self._closed:
                return None
            row = self._conn.execute(
                'SELECT r.payload_bytes FROM veronica_tool_results r '
                'WHERE r.tenant_id = ? AND r.principal_id = ? AND r.session_id = ? AND r.result_ref = ? '
                'AND NOT EXISTS (SELECT 1 FROM veronica_tool_results_erased e '
                'WHERE e.tenant_id = r.tenant_id AND e.session_id = r.session_id)',
                (tenant, principal, session, ref),
            ).fetchone()
            return bytes(row[0]) if row is not None else None

    def erase(self, tenant: str, session: str) -> None:
        with self._lock:
            if self._closed:
                raise ValueError('tool-result-unavailable')
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                self._conn.execute(
                    'INSERT OR REPLACE INTO veronica_tool_results_erased (tenant_id, session_id, erased_at) '
                    'VALUES (?, ?, ?)',
                    (tenant, session, time.time()),
                )
                self._conn.execute(
                    'DELETE FROM veronica_tool_results WHERE tenant_id = ? AND session_id = ?',
                    (tenant, session),
                )
                self._conn.execute('COMMIT')
            except Exception:
                try:
                    self._conn.execute('ROLLBACK')
                except sqlite3.Error:
                    pass
                raise


class PostgresToolResultStore:
    """Multi-replica Option A3 PostgreSQL tool-result store over shared `PostgresPoolHandle`.

    Lazy-imports `asyncpg` via `PostgresPoolHandle`, enforces strict `(tenant, principal, session)`
    isolation, 64 MiB session quota, and synchronous tombstone erasure on session delete.
    """

    def __init__(
        self,
        dsn: str,
        *,
        timeout_seconds: float = 15.0,
        pool_factory: Optional[Any] = None,
    ) -> None:
        from veronica.adapters.postgres_runtime import get_postgres_runtime_loop

        self._dsn = str(dsn)
        self._timeout = float(timeout_seconds)
        self._loop = get_postgres_runtime_loop()
        self._pool_handle = self._loop.acquire_pool(
            self._dsn,
            profile='runtime',
            command_timeout=self._timeout,
            pool_factory=pool_factory,
        )
        self._schema_handle = self._loop.acquire_pool(
            self._dsn,
            profile='schema_init',
            command_timeout=self._timeout,
            pool_factory=pool_factory,
        )
        self._lock = threading.Lock()
        self._schema_ready = False
        self._closed = False

    def _run(self, coro: Any) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise ValueError('tool-result-unavailable')
        return self._loop.run(coro, timeout=self._timeout)

    def _ensure_schema(self) -> None:
        if self._schema_ready:
            return
        with self._lock:
            if self._schema_ready:
                return
            if self._closed:
                raise ValueError('tool-result-unavailable')

            async def _init() -> None:
                schema_pool = await self._schema_handle.get_pool()
                async with schema_pool.acquire() as conn:
                    await conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS veronica_tool_results (
                            tenant_id TEXT NOT NULL,
                            principal_id TEXT NOT NULL,
                            session_id TEXT NOT NULL,
                            result_ref TEXT NOT NULL,
                            payload_bytes BYTEA NOT NULL,
                            byte_length INTEGER NOT NULL,
                            created_at DOUBLE PRECISION NOT NULL,
                            PRIMARY KEY (tenant_id, principal_id, session_id, result_ref)
                        );
                        CREATE TABLE IF NOT EXISTS veronica_tool_results_erased (
                            tenant_id TEXT NOT NULL,
                            session_id TEXT NOT NULL,
                            erased_at DOUBLE PRECISION NOT NULL,
                            PRIMARY KEY (tenant_id, session_id)
                        );
                        """
                    )

            self._run(_init())
            self._schema_ready = True

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        for handle in (self._pool_handle, self._schema_handle):
            try:
                handle.close()
            except Exception:
                pass

    def session(self, tenant: str, principal: str, session: str) -> _SharedSessionResultRef:
        return _SharedSessionResultRef(self, tenant, principal, session)

    def _put_bytes(self, tenant: str, principal: str, session: str, ref: str, raw: bytes) -> None:
        self._ensure_schema()
        lock_key = _pg_session_lock_key(tenant, session)

        async def _op() -> None:
            pool = await self._pool_handle.get_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    erased = await conn.fetchval(
                        'SELECT 1 FROM veronica_tool_results_erased WHERE tenant_id = $1 AND session_id = $2',
                        tenant, session,
                    )
                    if erased is not None:
                        raise ValueError('tool-result-unavailable')
                    used = await conn.fetchval(
                        'SELECT COALESCE(SUM(byte_length), 0) FROM veronica_tool_results '
                        'WHERE tenant_id = $1 AND principal_id = $2 AND session_id = $3',
                        tenant, principal, session,
                    )
                    if int(used or 0) + len(raw) > _MAX_SESSION_SPILL_BYTES:
                        raise ValueError('tool-result-session-quota')
                    await conn.execute(
                        'INSERT INTO veronica_tool_results '
                        '(tenant_id, principal_id, session_id, result_ref, payload_bytes, byte_length, created_at) '
                        'VALUES ($1, $2, $3, $4, $5, $6, $7)',
                        tenant, principal, session, ref, raw, len(raw), time.time(),
                    )

        self._run(_op())

    def _get_bytes(self, tenant: str, principal: str, session: str, ref: str) -> Optional[bytes]:
        self._ensure_schema()

        async def _op() -> Optional[bytes]:
            pool = await self._pool_handle.get_pool()
            async with pool.acquire() as conn:
                val = await conn.fetchval(
                    'SELECT r.payload_bytes FROM veronica_tool_results r '
                    'WHERE r.tenant_id = $1 AND r.principal_id = $2 AND r.session_id = $3 AND r.result_ref = $4 '
                    'AND NOT EXISTS (SELECT 1 FROM veronica_tool_results_erased e '
                    'WHERE e.tenant_id = r.tenant_id AND e.session_id = r.session_id)',
                    tenant, principal, session, ref,
                )
                return bytes(val) if val is not None else None

        return self._run(_op())

    def erase(self, tenant: str, session: str) -> None:
        if self._closed:
            raise ValueError('tool-result-unavailable')
        self._ensure_schema()
        lock_key = _pg_session_lock_key(tenant, session)

        async def _op() -> None:
            pool = await self._pool_handle.get_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', lock_key)
                    await conn.execute(
                        'INSERT INTO veronica_tool_results_erased (tenant_id, session_id, erased_at) '
                        'VALUES ($1, $2, $3) '
                        'ON CONFLICT (tenant_id, session_id) DO UPDATE SET erased_at = EXCLUDED.erased_at',
                        tenant, session, time.time(),
                    )
                    await conn.execute(
                        'DELETE FROM veronica_tool_results WHERE tenant_id = $1 AND session_id = $2',
                        tenant, session,
                    )

        self._run(_op())


class InlineBoundedResultRef:
    """Multi-replica DR-10/DR-11 inline-only result handler (forbids local-disk spill).

    Never creates local files and never emits a non-shared `result_ref`. Enforces a strict
    overall serialized JSON UTF-8 byte budget across all payload fields (strings, lists, dicts).
    """

    @staticmethod
    def _json_len(obj: dict) -> int:
        return len(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

    def capture(self, result: dict, *, source_truncated: bool = False, limit: int = 3800) -> dict:
        from veronica.sandbox_contract import truncate_utf8_bytes

        budget = max(256, int(limit))
        orig_total_bytes = self._json_len(result)
        out = dict(result)
        out['source_truncated'] = bool(source_truncated or out.get('source_truncated', False))
        out['result_ref'] = None
        out['truncated'] = bool(out.get('truncated', False))
        out['projection_truncated'] = False
        out['output_complete'] = not (out['truncated'] or out['source_truncated'])
        out['total_bytes'] = orig_total_bytes
        out['retained_bytes'] = budget

        if self._json_len(out) <= budget and not out['source_truncated']:
            out['retained_bytes'] = self._json_len(out)
            return out

        local_cut = False
        reserved_meta_keys = frozenset((
            'ok', 'error', 'exit_code', 'timed_out', 'status',
            'truncated', 'projection_truncated', 'source_truncated', 'output_complete',
            'retained_bytes', 'total_bytes', 'result_ref',
        ))

        for _ in range(32):
            out['truncated'] = bool(local_cut or out.get('truncated', False))
            out['projection_truncated'] = bool(local_cut)
            out['output_complete'] = not (out['truncated'] or out['source_truncated'])
            out['retained_bytes'] = budget
            out['total_bytes'] = orig_total_bytes
            cur_len = self._json_len(out)
            if cur_len <= budget:
                break
            excess = cur_len - budget
            candidates = []
            for k, v in out.items():
                if k in reserved_meta_keys:
                    continue
                v_len = len(json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
                if v_len > 16:
                    candidates.append((v_len, k, v))
            if not candidates:
                break
            candidates.sort(reverse=True)
            _, key, val = candidates[0]
            local_cut = True
            if isinstance(val, str):
                raw_len = len(val.encode('utf-8'))
                target_bytes = max(0, raw_len - max(excess, raw_len // 2))
                clipped, _, _ = truncate_utf8_bytes(val, target_bytes)
                out[key] = clipped
            elif isinstance(val, list):
                out[key] = val[: max(0, len(val) // 2)]
            elif isinstance(val, dict):
                out[key] = {}
            else:
                out[key] = ''

        if self._json_len(out) > budget:
            local_cut = True
            out = {
                k: out[k]
                for k in ('ok', 'error', 'exit_code', 'timed_out', 'status', 'source_truncated')
                if k in out
            }
            out['result_ref'] = None
            out['truncated'] = True
            out['projection_truncated'] = True
            out['output_complete'] = False
            out['total_bytes'] = orig_total_bytes
            out['retained_bytes'] = budget
            if isinstance(out.get('error'), str) and self._json_len(out) > budget:
                excess = self._json_len(out) - budget
                err_bytes = len(out['error'].encode('utf-8'))
                clipped_err, _, _ = truncate_utf8_bytes(out['error'], max(0, err_bytes - excess - 16))
                out['error'] = clipped_err

        out['truncated'] = bool(local_cut or out.get('truncated', False))
        out['projection_truncated'] = bool(local_cut)
        out['source_truncated'] = bool(source_truncated or out.get('source_truncated', False))
        out['output_complete'] = not (out['truncated'] or out['source_truncated'])
        out['total_bytes'] = orig_total_bytes
        out['retained_bytes'] = self._json_len(out)
        return out

    def read(
        self,
        result_ref: str,
        offset: int = 0,
        limit: int = 2048,
        *,
        query: Optional[str] = None,
        regex: bool = False,
        case_sensitive: bool = False,
        max_matches: int = 40,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        field: Optional[str] = None,
    ) -> dict:
        raise ValueError('tool-result-shared-store-unavailable')
