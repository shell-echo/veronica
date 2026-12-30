"""Persistent per-tenant AI Computer Timeline, Frame Asset Store, Leases, and BP03R2 Erasure Jobs.

Zero external dependencies (Python stdlib sqlite3 + pathlib).
Design invariants:
  - Single authoritative event timeline (`computer_events`) with monotonic `seq` per session.
  - Bounded frame asset store (`computer_assets`) with strict tenant/session/principal ownership
    verification, path confinement, and automatic FIFO retention eviction.
  - Durable lease registry (`computer_leases`) tracking active live connections, exclusive
    `control_lease` human takeover locks, and web slot grants across runtime restarts.
  - Fail-closed secret redaction before persisting any event payload.
  - BP03R2 full-tree session erasure with `PRAGMA secure_delete = ON`, disk asset shredding,
    epoch bump fencing, and recoverable `computer_erasure_jobs` if sandbox cleanup is deferred.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Optional, Protocol, Tuple, runtime_checkable

from veronica.sandbox_contract import format_uint64_text, parse_uint64_text


def _normalize_recording_row(row: Any) -> Dict[str, Any]:
    d = dict(row)
    if 'workspace_generation' in d:
        raw_wg = d['workspace_generation']
        d['workspace_generation'] = 0 if (raw_wg is None or raw_wg == '') else parse_uint64_text(raw_wg)
    return d


MAX_ASSETS_PER_SESSION = 120
MAX_ASSET_BYTES_PER_SESSION = 32 * 1024 * 1024
MAX_SINGLE_ASSET_BYTES = 2 * 1024 * 1024
MAX_RECORDING_BYTES = 512 * 1024 * 1024
MAX_TIMELINE_PAGE_LIMIT = 500
MAX_SUMMARY_CHARS = 320
MAX_PAYLOAD_STRING_CHARS = 4096
TERMINAL_LEASE_STATUSES = frozenset(('released', 'revoked', 'superseded', 'expired'))


@runtime_checkable
class RecordingBlobStorePort(Protocol):
    """Encrypted streaming shared object storage abstraction for WebM recordings (<=512 MiB) with HEAD/ETag/Range (P0-03)."""

    def put_recording_stream(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        chunks: Iterator[bytes],
        max_bytes: int = MAX_RECORDING_BYTES,
    ) -> Dict[str, Any]: ...

    def head_recording(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
    ) -> Optional[Dict[str, Any]]: ...

    def open_recording_range(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
        start: int,
        end: int,
    ) -> Iterator[bytes]: ...

    def delete_recording_blob(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        storage_object_key: str,
    ) -> bool: ...


@runtime_checkable
class ComputerTimelineStorePort(Protocol):
    """Backend-neutral persistence port for AI Computer timelines, frames, recordings, leases & erasure (P0-03)."""

    def close(self) -> None: ...
    def append_event(self, **kwargs: Any) -> Dict[str, Any]: ...
    def list_timeline(self, *, session_id: str, after_seq: int = 0, limit: int = 100) -> Dict[str, Any]: ...
    def save_frame_asset(self, **kwargs: Any) -> Dict[str, Any]: ...
    def read_asset(self, session_id: str, asset_id: str) -> Tuple[bytes, Dict[str, Any]]: ...
    def upsert_lease(self, **kwargs: Any) -> Dict[str, Any]: ...
    def get_lease(self, lease_id: str) -> Optional[Dict[str, Any]]: ...
    def mark_lease_status(self, lease_id: str, status: str) -> None: ...
    def list_active_leases(self, session_id: str, *, lease_kind: Optional[str] = None) -> List[Dict[str, Any]]: ...
    def get_active_control_lease(self, session_id: str) -> Optional[Dict[str, Any]]: ...
    def get_session_summary(self, session_id: str) -> Dict[str, Any]: ...
    def erase_session(self, session_id: str, *, workspace_id: str) -> Dict[str, Any]: ...
    def set_takeover_intent(self, session_id: str, *, principal_id: str, workspace_id: str, active: bool) -> int: ...
    def is_takeover_intent_active(self, session_id: str) -> bool: ...
    def begin_recording_operation(self, **kwargs: Any) -> Tuple[bool, Optional[Dict[str, Any]], int]: ...
    def attach_recording_id(self, **kwargs: Any) -> bool: ...
    def mark_recording_unknown(self, **kwargs: Any) -> None: ...
    def list_unresolved_recordings(self, session_id: str) -> List[Dict[str, Any]]: ...
    def revoke_leases_for_agent_grant(self, agent_grant_id: str, *, reason: str = 'grant-revoked') -> List[Dict[str, Any]]: ...
    def get_session_auth_generation(self, session_id: str) -> int: ...
    def upsert_recording(self, **kwargs: Any) -> Dict[str, Any]: ...
    def mark_recording_ready(self, **kwargs: Any) -> Optional[Dict[str, Any]]: ...
    def mark_recording_state(self, **kwargs: Any) -> None: ...
    def list_recordings(self, session_id: str) -> List[Dict[str, Any]]: ...
    def record_erasure_job(self, **kwargs: Any) -> str: ...
    def list_erasure_jobs(self, *, status: Optional[str] = None) -> List[Dict[str, Any]]: ...

_SECRET_KEY_RE = re.compile(
    r'(?i)(token|secret|password|passwd|authorization|api[_-]?key|ticket|cookie|private[_-]?key|credential|bearer)'
)
_SECRET_VALUE_PATTERNS = (
    re.compile(r'(?i)\b(bearer|ticket|basic)\s+[A-Za-z0-9._~+/=-]{8,}'),
    re.compile(r'(?i)\b(authorization|cookie|set-cookie)\s*:\s*[^\r\n;,]{4,}'),
    re.compile(r'(?i)\b(api[_-]?key|token|secret|password|passwd|access[_-]?token|connection[_-]?ticket)\s*[=:]\s*["\']?[^\s"\'&;]{4,}'),
    re.compile(r'\b(?:sk|sbx|ghp|gho|glpat|xoxb|xoxp)-[A-Za-z0-9._-]{12,}'),
    re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'),
)
_SAFE_ASSET_ID_RE = re.compile(r'^[A-Za-z0-9._-]{4,96}$')


def _redact_text(text: str) -> str:
    out = text
    for pat in _SECRET_VALUE_PATTERNS:
        out = pat.sub('[REDACTED]', out)
    return out


def _redact_payload(value: Any, *, depth: int = 0) -> Any:
    if depth > 6:
        return '[truncated]'
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for k, v in list(value.items())[:64]:
            ks = str(k)
            if _SECRET_KEY_RE.search(ks):
                out[ks] = '[REDACTED]'
            else:
                out[ks] = _redact_payload(v, depth=depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_redact_payload(item, depth=depth + 1) for item in value[:64]]
    if isinstance(value, str):
        cleaned = _redact_text(value)
        if len(cleaned) > MAX_PAYLOAD_STRING_CHARS:
            return cleaned[:MAX_PAYLOAD_STRING_CHARS] + '...[truncated]'
        return cleaned
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return _redact_text(str(value))[:512]


def _session_dir_slug(session_id: str) -> str:
    return hashlib.sha256(session_id.encode('utf-8')).hexdigest()[:24]


class ComputerTimelineStore:
    """Thread-safe per-tenant SQLite store for AI Computer timelines, keyframes, and takeover leases."""

    def __init__(self, tenant_dir: Path, tenant_id: str) -> None:
        self._tenant_dir = Path(tenant_dir)
        self._tenant_id = str(tenant_id)
        self._db_path = self._tenant_dir / 'computer_timeline.sqlite'
        self._assets_dir = (self._tenant_dir / 'computer_assets').resolve()
        self._lock = threading.RLock()
        self._closed = False
        self._tenant_dir.mkdir(parents=True, exist_ok=True)
        self._assets_dir.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute('PRAGMA journal_mode = WAL')
            self._conn.execute('PRAGMA synchronous = NORMAL')
            self._conn.execute('PRAGMA foreign_keys = ON')
            self._conn.execute('PRAGMA secure_delete = ON')
            self._conn.execute('PRAGMA busy_timeout = 5000')
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS computer_sessions (
                    session_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    workspace_id TEXT NOT NULL,
                    epoch INTEGER NOT NULL DEFAULT 1,
                    next_seq INTEGER NOT NULL DEFAULT 0,
                    erased INTEGER NOT NULL DEFAULT 0,
                    takeover_intent_active INTEGER NOT NULL DEFAULT 0,
                    takeover_intent_principal TEXT NOT NULL DEFAULT '',
                    takeover_intent_updated_at REAL NOT NULL DEFAULT 0,
                    recording_epoch INTEGER NOT NULL DEFAULT 0,
                    auth_generation INTEGER NOT NULL DEFAULT 1,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS computer_events (
                    event_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    epoch INTEGER NOT NULL,
                    branch_leaf_id TEXT NOT NULL DEFAULT '',
                    turn_id TEXT NOT NULL DEFAULT '',
                    run_id TEXT NOT NULL DEFAULT '',
                    kind TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    asset_id TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    UNIQUE(session_id, seq)
                );
                CREATE INDEX IF NOT EXISTS idx_computer_events_sess_seq
                    ON computer_events(session_id, seq);

                CREATE TABLE IF NOT EXISTS computer_assets (
                    asset_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    byte_size INTEGER NOT NULL,
                    width INTEGER NOT NULL DEFAULT 0,
                    height INTEGER NOT NULL DEFAULT 0,
                    surface TEXT NOT NULL DEFAULT '',
                    slot TEXT NOT NULL DEFAULT '',
                    frame_seq INTEGER NOT NULL DEFAULT 0,
                    rel_path TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_computer_assets_sess_created
                    ON computer_assets(session_id, created_at);

                CREATE TABLE IF NOT EXISTS computer_recordings (
                    recording_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    workspace_id TEXT NOT NULL,
                    epoch INTEGER NOT NULL DEFAULT 1,
                    run_id TEXT NOT NULL DEFAULT '',
                    turn_id TEXT NOT NULL DEFAULT '',
                    slot TEXT NOT NULL DEFAULT 'full',
                    surface TEXT NOT NULL DEFAULT 'desktop_display',
                    state TEXT NOT NULL DEFAULT 'recording',
                    op_id TEXT NOT NULL DEFAULT '',
                    idempotency_key TEXT NOT NULL DEFAULT '',
                    workspace_generation TEXT NOT NULL DEFAULT '0',
                    slot_generation INTEGER NOT NULL DEFAULT 0,
                    archive_state TEXT NOT NULL DEFAULT 'pending',
                    storage_object_key TEXT NOT NULL DEFAULT '',
                    mime_type TEXT NOT NULL DEFAULT 'video/webm',
                    codec TEXT NOT NULL DEFAULT 'vp8',
                    width INTEGER NOT NULL DEFAULT 0,
                    height INTEGER NOT NULL DEFAULT 0,
                    duration_ms INTEGER NOT NULL DEFAULT 0,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    sha256 TEXT NOT NULL DEFAULT '',
                    etag TEXT NOT NULL DEFAULT '',
                    complete INTEGER NOT NULL DEFAULT 0,
                    stop_reason TEXT NOT NULL DEFAULT '',
                    started_at REAL NOT NULL,
                    ended_at REAL NOT NULL DEFAULT 0,
                    media_started_at REAL NOT NULL DEFAULT 0,
                    rel_path TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_computer_recordings_sess_started
                    ON computer_recordings(session_id, started_at);

                CREATE TABLE IF NOT EXISTS computer_leases (
                    lease_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    lease_kind TEXT NOT NULL,
                    slot TEXT NOT NULL,
                    access_mode TEXT NOT NULL,
                    control_fence INTEGER NOT NULL DEFAULT 0,
                    agent_grant_id TEXT NOT NULL DEFAULT '',
                    auth_generation INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'active',
                    expires_at REAL NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_computer_leases_sess_kind
                    ON computer_leases(session_id, lease_kind, status);

                CREATE TABLE IF NOT EXISTS computer_erasure_jobs (
                    job_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL,
                    workspace_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    pending_refs_json TEXT NOT NULL,
                    last_error TEXT NOT NULL DEFAULT '',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 8,
                    next_retry_at REAL NOT NULL DEFAULT 0,
                    claim_owner TEXT NOT NULL DEFAULT '',
                    claim_epoch INTEGER NOT NULL DEFAULT 0,
                    claim_expires_at REAL NOT NULL DEFAULT 0,
                    last_attempt_at REAL NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS computer_erasure_dispatches (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    ref_kind TEXT NOT NULL,
                    ref_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    dispatch_attempt_id TEXT NOT NULL DEFAULT '',
                    job_id TEXT NOT NULL DEFAULT '',
                    last_error TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, session_id, ref_kind, ref_id)
                );
                """
            )
            ej_cols = {r['name'] for r in self._conn.execute('PRAGMA table_info(computer_erasure_jobs)').fetchall()}
            for col_name, col_ddl in (
                ('max_attempts', 'INTEGER NOT NULL DEFAULT 8'),
                ('next_retry_at', 'REAL NOT NULL DEFAULT 0'),
                ('claim_owner', "TEXT NOT NULL DEFAULT ''"),
                ('claim_epoch', 'INTEGER NOT NULL DEFAULT 0'),
                ('claim_expires_at', 'REAL NOT NULL DEFAULT 0'),
                ('last_attempt_at', 'REAL NOT NULL DEFAULT 0'),
            ):
                if col_name not in ej_cols:
                    self._conn.execute(f'ALTER TABLE computer_erasure_jobs ADD COLUMN {col_name} {col_ddl}')
            sess_cols = {r['name'] for r in self._conn.execute('PRAGMA table_info(computer_sessions)').fetchall()}
            for col_name, col_ddl in (
                ('takeover_intent_active', 'INTEGER NOT NULL DEFAULT 0'),
                ('takeover_intent_principal', "TEXT NOT NULL DEFAULT ''"),
                ('takeover_intent_updated_at', 'REAL NOT NULL DEFAULT 0'),
                ('recording_epoch', 'INTEGER NOT NULL DEFAULT 0'),
                ('auth_generation', 'INTEGER NOT NULL DEFAULT 1'),
            ):
                if col_name not in sess_cols:
                    self._conn.execute(f'ALTER TABLE computer_sessions ADD COLUMN {col_name} {col_ddl}')
            rec_info = self._conn.execute('PRAGMA table_info(computer_recordings)').fetchall()
            rec_cols = {r['name'] for r in rec_info}
            for col_name, col_ddl in (
                ('op_id', "TEXT NOT NULL DEFAULT ''"),
                ('idempotency_key', "TEXT NOT NULL DEFAULT ''"),
                ('workspace_generation', "TEXT NOT NULL DEFAULT '0'"),
                ('slot_generation', 'INTEGER NOT NULL DEFAULT 0'),
                ('archive_state', "TEXT NOT NULL DEFAULT 'pending'"),
                ('storage_object_key', "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in rec_cols:
                    self._conn.execute(f'ALTER TABLE computer_recordings ADD COLUMN {col_name} {col_ddl}')
            # Losslessly migrate legacy SQLite `INTEGER` affinity `workspace_generation` column to `TEXT`
            # so full unsigned 64-bit integers (up to 2^64-1) NEVER silently degrade into IEEE-754 REAL!
            rec_info_after = self._conn.execute('PRAGMA table_info(computer_recordings)').fetchall()
            ws_gen_col = next((r for r in rec_info_after if r['name'] == 'workspace_generation'), None)
            if ws_gen_col is not None and str(ws_gen_col['type'] or '').strip().upper() != 'TEXT':
                self._conn.execute('DROP TABLE IF EXISTS computer_recordings__gen_text_mig')
                self._conn.execute(
                    """
                    CREATE TABLE computer_recordings__gen_text_mig (
                        recording_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        tenant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        workspace_id TEXT NOT NULL,
                        epoch INTEGER NOT NULL DEFAULT 1,
                        run_id TEXT NOT NULL DEFAULT '',
                        turn_id TEXT NOT NULL DEFAULT '',
                        slot TEXT NOT NULL DEFAULT 'full',
                        surface TEXT NOT NULL DEFAULT 'desktop_display',
                        state TEXT NOT NULL DEFAULT 'recording',
                        op_id TEXT NOT NULL DEFAULT '',
                        idempotency_key TEXT NOT NULL DEFAULT '',
                        workspace_generation TEXT NOT NULL DEFAULT '0',
                        slot_generation INTEGER NOT NULL DEFAULT 0,
                        archive_state TEXT NOT NULL DEFAULT 'pending',
                        storage_object_key TEXT NOT NULL DEFAULT '',
                        mime_type TEXT NOT NULL DEFAULT 'video/webm',
                        codec TEXT NOT NULL DEFAULT 'vp8',
                        width INTEGER NOT NULL DEFAULT 0,
                        height INTEGER NOT NULL DEFAULT 0,
                        duration_ms INTEGER NOT NULL DEFAULT 0,
                        size_bytes INTEGER NOT NULL DEFAULT 0,
                        sha256 TEXT NOT NULL DEFAULT '',
                        etag TEXT NOT NULL DEFAULT '',
                        complete INTEGER NOT NULL DEFAULT 0,
                        stop_reason TEXT NOT NULL DEFAULT '',
                        started_at REAL NOT NULL,
                        ended_at REAL NOT NULL DEFAULT 0,
                        media_started_at REAL NOT NULL DEFAULT 0,
                        rel_path TEXT NOT NULL DEFAULT '',
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL
                    )
                    """
                )
                target_cols = [
                    'recording_id', 'session_id', 'tenant_id', 'principal_id', 'workspace_id',
                    'epoch', 'run_id', 'turn_id', 'slot', 'surface', 'state', 'op_id', 'idempotency_key',
                    'workspace_generation', 'slot_generation', 'archive_state', 'storage_object_key',
                    'mime_type', 'codec', 'width', 'height', 'duration_ms', 'size_bytes', 'sha256',
                    'etag', 'complete', 'stop_reason', 'started_at', 'ended_at', 'media_started_at',
                    'rel_path', 'created_at', 'updated_at',
                ]
                existing_set = {str(r['name']) for r in rec_info_after}
                copy_cols = [c for c in target_cols if c in existing_set]
                select_exprs = [
                    "CAST(workspace_generation AS TEXT)" if c == 'workspace_generation' else c
                    for c in copy_cols
                ]
                self._conn.execute(
                    f"INSERT INTO computer_recordings__gen_text_mig ({', '.join(copy_cols)}) "
                    f"SELECT {', '.join(select_exprs)} FROM computer_recordings"
                )
                self._conn.execute('DROP TABLE computer_recordings')
                self._conn.execute('ALTER TABLE computer_recordings__gen_text_mig RENAME TO computer_recordings')
                self._conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_computer_recordings_sess_started '
                    'ON computer_recordings(session_id, started_at)'
                )
            lease_cols = {r['name'] for r in self._conn.execute('PRAGMA table_info(computer_leases)').fetchall()}
            for col_name, col_ddl in (
                ('agent_grant_id', "TEXT NOT NULL DEFAULT ''"),
                ('auth_generation', 'INTEGER NOT NULL DEFAULT 0'),
            ):
                if col_name not in lease_cols:
                    self._conn.execute(f'ALTER TABLE computer_leases ADD COLUMN {col_name} {col_ddl}')
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                try:
                    self._conn.close()
                except Exception:
                    pass

    def _ensure_session_row_locked(
        self,
        session_id: str,
        *,
        principal_id: str,
        workspace_id: str,
    ) -> sqlite3.Row:
        row = self._conn.execute(
            'SELECT * FROM computer_sessions WHERE session_id = ?',
            (session_id,),
        ).fetchone()
        if row is not None:
            if int(row['erased']) != 0:
                raise PermissionError('computer-session-erased')
            return row
        now = time.time()
        self._conn.execute(
            """
            INSERT INTO computer_sessions (session_id, tenant_id, principal_id, workspace_id, epoch, next_seq, erased, updated_at)
            VALUES (?, ?, ?, ?, 1, 0, 0, ?)
            """,
            (session_id, self._tenant_id, principal_id, workspace_id, now),
        )
        return self._conn.execute(
            'SELECT * FROM computer_sessions WHERE session_id = ?',
            (session_id,),
        ).fetchone()

    def append_event(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        kind: str,
        actor: str,
        summary: str,
        payload: Optional[Dict[str, Any]] = None,
        branch_leaf_id: str = '',
        turn_id: str = '',
        run_id: str = '',
        asset_id: str = '',
    ) -> Dict[str, Any]:
        with self._lock:
            sess = self._ensure_session_row_locked(session_id, principal_id=principal_id, workspace_id=workspace_id)
            next_seq = int(sess['next_seq']) + 1
            epoch = int(sess['epoch'])
            now = time.time()
            ev_id = f'cev-{secrets.token_hex(12)}'
            clean_summary = _redact_text(str(summary or kind).strip())[:MAX_SUMMARY_CHARS]
            safe_payload = _redact_payload(payload or {})
            payload_json = json.dumps(safe_payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
            self._conn.execute(
                'UPDATE computer_sessions SET next_seq = ?, updated_at = ? WHERE session_id = ?',
                (next_seq, now, session_id),
            )
            self._conn.execute(
                """
                INSERT INTO computer_events (
                    event_id, session_id, tenant_id, seq, epoch, branch_leaf_id,
                    turn_id, run_id, kind, actor, summary, payload_json, asset_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ev_id,
                    session_id,
                    self._tenant_id,
                    next_seq,
                    epoch,
                    str(branch_leaf_id or '')[:128],
                    str(turn_id or '')[:128],
                    str(run_id or '')[:128],
                    str(kind)[:64],
                    str(actor)[:64],
                    clean_summary,
                    payload_json,
                    str(asset_id or '')[:96],
                    now,
                ),
            )
            self._conn.commit()
            return {
                'event_id': ev_id,
                'session_id': session_id,
                'tenant_id': self._tenant_id,
                'seq': next_seq,
                'epoch': epoch,
                'branch_leaf_id': str(branch_leaf_id or '')[:128],
                'turn_id': str(turn_id or '')[:128],
                'run_id': str(run_id or '')[:128],
                'kind': str(kind)[:64],
                'actor': str(actor)[:64],
                'summary': clean_summary,
                'payload': safe_payload,
                'asset_id': str(asset_id or '')[:96],
                'created_at': now,
            }

    def list_timeline(
        self,
        *,
        session_id: str,
        after_seq: int = 0,
        limit: int = 200,
        query: Optional[str] = None,
    ) -> Dict[str, Any]:
        lim = max(1, min(int(limit), MAX_TIMELINE_PAGE_LIMIT))
        after = max(0, int(after_seq))
        q = (query or '').strip().lower()
        with self._lock:
            sess = self._conn.execute(
                'SELECT epoch, next_seq, erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) != 0:
                raise PermissionError('computer-session-erased')
            if q:
                like = f'%{q}%'
                rows = self._conn.execute(
                    """
                    SELECT * FROM computer_events
                    WHERE session_id = ? AND seq > ?
                      AND (LOWER(kind) LIKE ? OR LOWER(summary) LIKE ? OR LOWER(payload_json) LIKE ?)
                    ORDER BY seq ASC
                    LIMIT ?
                    """,
                    (session_id, after, like, like, like, lim + 1),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT * FROM computer_events
                    WHERE session_id = ? AND seq > ?
                    ORDER BY seq ASC
                    LIMIT ?
                    """,
                    (session_id, after, lim + 1),
                ).fetchall()
            has_more = len(rows) > lim
            rows = rows[:lim]
            events: List[Dict[str, Any]] = []
            for r in rows:
                try:
                    parsed_payload = json.loads(r['payload_json'])
                except Exception:
                    parsed_payload = {}
                events.append({
                    'event_id': r['event_id'],
                    'session_id': r['session_id'],
                    'seq': int(r['seq']),
                    'epoch': int(r['epoch']),
                    'branch_leaf_id': r['branch_leaf_id'],
                    'turn_id': r['turn_id'],
                    'run_id': r['run_id'],
                    'kind': r['kind'],
                    'actor': r['actor'],
                    'summary': r['summary'],
                    'payload': parsed_payload,
                    'asset_id': r['asset_id'] or None,
                    'created_at': float(r['created_at']),
                })
            return {
                'session_id': session_id,
                'epoch': int(sess['epoch']) if sess is not None else 1,
                'latest_seq': int(sess['next_seq']) if sess is not None else 0,
                'has_more': has_more,
                'events': events,
            }

    def save_frame_asset(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        data_bytes: bytes,
        content_type: str,
        slot: str,
        surface: str = '',
        width: int = 0,
        height: int = 0,
        frame_seq: int = 0,
    ) -> Dict[str, Any]:
        if not isinstance(data_bytes, (bytes, bytearray)) or len(data_bytes) == 0:
            raise ValueError('computer-asset-empty')
        raw = bytes(data_bytes)
        if len(raw) > MAX_SINGLE_ASSET_BYTES:
            raise ValueError('computer-asset-too-large')
        ct = str(content_type or 'image/png').split(';', 1)[0].strip().lower()
        if ct not in ('image/png', 'image/webp'):
            raise ValueError('computer-asset-unsupported-content-type')
        ext = 'webp' if ct == 'image/webp' else 'png'
        sha = hashlib.sha256(raw).hexdigest()
        asset_id = f'frm-{secrets.token_hex(12)}'
        slug = _session_dir_slug(session_id)
        rel_path = f'{slug}/{asset_id}.{ext}'

        with self._lock:
            self._ensure_session_row_locked(session_id, principal_id=principal_id, workspace_id=workspace_id)
            target_dir = (self._assets_dir / slug).resolve()
            if not str(target_dir).startswith(str(self._assets_dir) + os.sep) and target_dir != self._assets_dir:
                raise ValueError('computer-asset-path-escape')
            target_dir.mkdir(parents=True, exist_ok=True)
            filename = f'{asset_id}.{ext}'
            dir_flags = os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0)
            nofollow = getattr(os, 'O_NOFOLLOW', 0)
            dir_fd = os.open(str(target_dir), dir_flags)
            try:
                fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | nofollow, 0o600, dir_fd=dir_fd)
                try:
                    with os.fdopen(fd, 'wb') as fh:
                        fh.write(raw)
                        fh.flush()
                except BaseException:
                    try:
                        os.unlink(filename, dir_fd=dir_fd)
                    except Exception:
                        pass
                    raise
            finally:
                os.close(dir_fd)

            now = time.time()
            self._conn.execute(
                """
                INSERT INTO computer_assets (
                    asset_id, session_id, tenant_id, principal_id, kind, content_type,
                    sha256, byte_size, width, height, surface, slot, frame_seq, rel_path, created_at
                ) VALUES (?, ?, ?, ?, 'frame', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    asset_id,
                    session_id,
                    self._tenant_id,
                    principal_id,
                    ct,
                    sha,
                    len(raw),
                    int(width or 0),
                    int(height or 0),
                    str(surface or '')[:64],
                    str(slot or '')[:64],
                    int(frame_seq or 0),
                    rel_path,
                    now,
                ),
            )
            self._evict_excess_assets_locked(session_id)
            self._conn.commit()
            return {
                'asset_id': asset_id,
                'session_id': session_id,
                'content_type': ct,
                'sha256': sha,
                'byte_size': len(raw),
                'width': int(width or 0),
                'height': int(height or 0),
                'surface': str(surface or '')[:64],
                'slot': str(slot or '')[:64],
                'frame_seq': int(frame_seq or 0),
                'created_at': now,
            }

    def _evict_excess_assets_locked(self, session_id: str) -> None:
        rows = self._conn.execute(
            'SELECT asset_id, byte_size, rel_path FROM computer_assets WHERE session_id = ? ORDER BY created_at ASC',
            (session_id,),
        ).fetchall()
        total_bytes = sum(int(r['byte_size']) for r in rows)
        count = len(rows)
        evict_ids: List[Tuple[str, str]] = []
        for r in rows:
            if count <= MAX_ASSETS_PER_SESSION and total_bytes <= MAX_ASSET_BYTES_PER_SESSION:
                break
            evict_ids.append((r['asset_id'], r['rel_path']))
            count -= 1
            total_bytes -= int(r['byte_size'])
        for aid, rel in evict_ids:
            self._conn.execute('DELETE FROM computer_assets WHERE asset_id = ?', (aid,))
            self._unlink_rel_path_safe(rel)

    def _unlink_rel_path_safe(self, rel_path: str) -> None:
        try:
            candidate = (self._assets_dir / rel_path).resolve()
            if str(candidate).startswith(str(self._assets_dir) + os.sep):
                candidate.unlink(missing_ok=True)
        except Exception:
            pass

    def read_asset(
        self,
        *,
        session_id: str,
        asset_id: str,
        principal_id: str,
    ) -> Tuple[bytes, str, Dict[str, Any]]:
        aid = str(asset_id or '').strip()
        if not _SAFE_ASSET_ID_RE.fullmatch(aid):
            raise ValueError('computer-invalid-asset-id')
        with self._lock:
            sess = self._conn.execute(
                'SELECT erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) != 0:
                raise PermissionError('computer-session-erased')
            row = self._conn.execute(
                'SELECT * FROM computer_assets WHERE asset_id = ?',
                (aid,),
            ).fetchone()
            if row is None:
                raise FileNotFoundError(f'computer-asset-not-found:{aid}')
            if row['tenant_id'] != self._tenant_id or row['session_id'] != session_id:
                raise PermissionError('computer-asset-session-mismatch')
            if row['principal_id'] != principal_id:
                raise PermissionError('computer-asset-principal-mismatch')
            rel = str(row['rel_path'])
            parts = rel.split('/')
            if len(parts) != 2 or not parts[0] or not parts[1] or parts[0] in ('.', '..') or parts[1] in ('.', '..'):
                raise PermissionError('computer-asset-path-escape')
            subdir_path = (self._assets_dir / parts[0]).resolve()
            if not str(subdir_path).startswith(str(self._assets_dir) + os.sep):
                raise PermissionError('computer-asset-path-escape')
            dir_flags = os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0)
            nofollow = getattr(os, 'O_NOFOLLOW', 0)
            try:
                dir_fd = os.open(str(subdir_path), dir_flags)
            except FileNotFoundError as exc:
                raise FileNotFoundError(f'computer-asset-missing-on-disk:{aid}') from exc
            try:
                try:
                    fd = os.open(parts[1], os.O_RDONLY | nofollow, dir_fd=dir_fd)
                except FileNotFoundError as exc:
                    raise FileNotFoundError(f'computer-asset-missing-on-disk:{aid}') from exc
                with os.fdopen(fd, 'rb') as fh:
                    raw = fh.read(MAX_SINGLE_ASSET_BYTES + 1)
                if len(raw) > MAX_SINGLE_ASSET_BYTES:
                    raise PermissionError('computer-asset-too-large')
            finally:
                os.close(dir_fd)
            meta = {
                'asset_id': aid,
                'content_type': row['content_type'],
                'sha256': row['sha256'],
                'byte_size': len(raw),
                'width': int(row['width']),
                'height': int(row['height']),
                'surface': row['surface'],
                'slot': row['slot'],
                'frame_seq': int(row['frame_seq']),
                'created_at': float(row['created_at']),
            }
            return raw, str(row['content_type']), meta

    def upsert_lease(
        self,
        *,
        lease_id: str,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        lease_kind: str,
        slot: str,
        access_mode: str,
        expires_at: float,
        control_fence: int = 0,
        agent_grant_id: str = '',
        auth_generation: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Persist or renew a lease without EVER resurrecting a terminal row (P0-04)."""
        now = time.time()
        with self._lock:
            sess = self._ensure_session_row_locked(session_id, principal_id=principal_id, workspace_id=workspace_id)
            cur_auth_gen = int(sess['auth_generation'] or 1)
            eff_auth_gen = cur_auth_gen if auth_generation is None else int(auth_generation)
            if auth_generation is not None and eff_auth_gen < cur_auth_gen:
                raise PermissionError('computer-lease-stale-auth-generation')

            existing = self._conn.execute(
                'SELECT status, auth_generation FROM computer_leases WHERE lease_id = ?',
                (lease_id,),
            ).fetchone()
            if existing is not None:
                if str(existing['status']) in TERMINAL_LEASE_STATUSES:
                    raise PermissionError(f"computer-lease-terminal-cannot-resurrect:{existing['status']}")
                if int(existing['auth_generation'] or 0) > eff_auth_gen:
                    raise PermissionError('computer-lease-stale-auth-generation')

            if lease_kind == 'control_lease':
                # Exclusive control lease per session: mark older active control leases superseded
                self._conn.execute(
                    """
                    UPDATE computer_leases
                    SET status = 'superseded', updated_at = ?
                    WHERE session_id = ? AND lease_kind = 'control_lease' AND status = 'active' AND lease_id != ?
                    """,
                    (now, session_id, lease_id),
                )
            # Conditional UPSERT: WHERE computer_leases.status = 'active' guarantees terminal rows can NEVER be resurrected!
            cur = self._conn.execute(
                """
                INSERT INTO computer_leases (
                    lease_id, session_id, tenant_id, principal_id, lease_kind,
                    slot, access_mode, control_fence, agent_grant_id, auth_generation,
                    status, expires_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
                ON CONFLICT(lease_id) DO UPDATE SET
                    slot = excluded.slot,
                    access_mode = excluded.access_mode,
                    control_fence = excluded.control_fence,
                    agent_grant_id = CASE WHEN excluded.agent_grant_id != '' THEN excluded.agent_grant_id ELSE computer_leases.agent_grant_id END,
                    auth_generation = MAX(computer_leases.auth_generation, excluded.auth_generation),
                    expires_at = excluded.expires_at,
                    updated_at = excluded.updated_at
                WHERE computer_leases.status = 'active'
                  AND computer_leases.auth_generation <= excluded.auth_generation
                """,
                (
                    lease_id,
                    session_id,
                    self._tenant_id,
                    principal_id,
                    lease_kind,
                    slot,
                    access_mode,
                    int(control_fence or 0),
                    str(agent_grant_id or ''),
                    eff_auth_gen,
                    float(expires_at),
                    now,
                    now,
                ),
            )
            if cur.rowcount != 1:
                self._conn.rollback()
                raise PermissionError('computer-lease-terminal-cannot-resurrect')
            self._conn.commit()
            return {
                'lease_id': lease_id,
                'session_id': session_id,
                'principal_id': principal_id,
                'lease_kind': lease_kind,
                'slot': slot,
                'access_mode': access_mode,
                'control_fence': int(control_fence or 0),
                'agent_grant_id': str(agent_grant_id or ''),
                'auth_generation': eff_auth_gen,
                'status': 'active',
                'expires_at': float(expires_at),
            }

    def get_session_auth_generation(self, session_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                'SELECT auth_generation FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            return int(row['auth_generation']) if row is not None else 1

    def revoke_leases_for_agent_grant(
        self,
        agent_grant_id: str,
        *,
        reason: str = 'grant-revoked',
    ) -> List[Dict[str, Any]]:
        """Atomically bump session auth_generation and revoke all active leases bound to `agent_grant_id` (P0-04)."""
        gid = str(agent_grant_id or '').strip()
        if not gid:
            return []
        now = time.time()
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases WHERE agent_grant_id = ? AND status = 'active'",
                (gid,),
            ).fetchall()
            revoked = [dict(r) for r in rows]
            session_ids = sorted({str(r['session_id']) for r in revoked})
            for sid in session_ids:
                self._conn.execute(
                    'UPDATE computer_sessions SET auth_generation = auth_generation + 1, updated_at = ? WHERE session_id = ?',
                    (now, sid),
                )
            self._conn.execute(
                "UPDATE computer_leases SET status = 'revoked', updated_at = ? WHERE agent_grant_id = ? AND status = 'active'",
                (now, gid),
            )
            self._conn.commit()
            return revoked

    def set_takeover_intent(
        self,
        session_id: str,
        *,
        principal_id: str,
        workspace_id: str,
        active: bool,
    ) -> int:
        """Persist human control takeover intent & bump recording_epoch to block new recordings across replicas (P0-03/P0-06)."""
        now = time.time()
        with self._lock:
            sess = self._ensure_session_row_locked(session_id, principal_id=principal_id, workspace_id=workspace_id)
            next_rec_epoch = int(sess['recording_epoch'] or 0) + (1 if active else 0)
            self._conn.execute(
                """
                UPDATE computer_sessions
                SET takeover_intent_active = ?,
                    takeover_intent_principal = ?,
                    takeover_intent_updated_at = ?,
                    recording_epoch = ?,
                    updated_at = ?
                WHERE session_id = ?
                """,
                (1 if active else 0, principal_id if active else '', now, next_rec_epoch, now, session_id),
            )
            self._conn.commit()
            return next_rec_epoch

    def is_takeover_intent_active(self, session_id: str) -> bool:
        with self._lock:
            row = self._conn.execute(
                'SELECT takeover_intent_active FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            return bool(row is not None and int(row['takeover_intent_active'] or 0) != 0)

    def begin_recording_operation(
        self,
        *,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        run_id: str = '',
        slot: str = 'full',
        surface: str = 'desktop_display',
        op_id: str,
        idempotency_key: str,
        workspace_generation: int = 0,
        slot_generation: int = 0,
    ) -> Tuple[bool, Optional[Dict[str, Any]], int]:
        """Atomically persist a `starting` recording op BEFORE remote start_slot_recording (P0-03/P0-06)."""
        now = time.time()
        with self._lock:
            sess = self._ensure_session_row_locked(session_id, principal_id=principal_id, workspace_id=workspace_id)
            if int(sess['takeover_intent_active'] or 0) != 0:
                return False, None, int(sess['recording_epoch'] or 0)
            if self.get_active_control_lease(session_id) is not None:
                return False, None, int(sess['recording_epoch'] or 0)
            unresolved = self._conn.execute(
                """
                SELECT * FROM computer_recordings
                WHERE session_id = ? AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()
            if unresolved is not None:
                return False, _normalize_recording_row(unresolved), int(sess['recording_epoch'] or 0)
            rec_epoch = int(sess['recording_epoch'] or 0)
            placeholder_rid = f'pending:{op_id}'
            wg_text = format_uint64_text(parse_uint64_text(0 if workspace_generation is None else workspace_generation))
            self._conn.execute(
                """
                INSERT INTO computer_recordings (
                    recording_id, session_id, tenant_id, principal_id, workspace_id, epoch,
                    run_id, slot, surface, state, op_id, idempotency_key,
                    workspace_generation, slot_generation, archive_state,
                    started_at, media_started_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'starting', ?, ?, ?, ?, 'pending', ?, ?, ?, ?)
                """,
                (
                    placeholder_rid,
                    session_id,
                    self._tenant_id,
                    principal_id,
                    workspace_id,
                    int(sess['epoch']),
                    run_id,
                    slot,
                    surface,
                    op_id,
                    idempotency_key,
                    wg_text,
                    int(slot_generation or 0),
                    now,
                    now,
                    now,
                    now,
                ),
            )
            self._conn.commit()
            row = self._conn.execute(
                'SELECT * FROM computer_recordings WHERE recording_id = ?',
                (placeholder_rid,),
            ).fetchone()
            return True, _normalize_recording_row(row) if row is not None else None, rec_epoch

    def attach_recording_id(
        self,
        *,
        session_id: str,
        op_id: str,
        recording_id: str,
        expected_recording_epoch: int,
        started_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> bool:
        """Atomically transition `starting -> recording` with real `recording_id` only if no takeover/erasure raced."""
        now = time.time()
        placeholder_rid = f'pending:{op_id}'
        with self._lock:
            sess = self._conn.execute(
                'SELECT erased, takeover_intent_active, recording_epoch FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if (
                sess is None
                or int(sess['erased'] or 0) != 0
                or int(sess['takeover_intent_active'] or 0) != 0
                or int(sess['recording_epoch'] or 0) != int(expected_recording_epoch)
                or self.get_active_control_lease(session_id) is not None
            ):
                self._conn.execute(
                    """
                    UPDATE computer_recordings
                    SET recording_id = ?, state = 'finalizing', updated_at = ?
                    WHERE recording_id = ? AND session_id = ? AND state = 'starting'
                    """,
                    (recording_id, now, placeholder_rid, session_id),
                )
                self._conn.commit()
                return False
            cur = self._conn.execute(
                """
                UPDATE computer_recordings
                SET recording_id = ?, state = 'recording',
                    started_at = ?, media_started_at = ?, updated_at = ?
                WHERE recording_id = ? AND session_id = ? AND state = 'starting'
                """,
                (
                    recording_id,
                    float(started_at if started_at is not None else now),
                    float(media_started_at if media_started_at is not None else now),
                    now,
                    placeholder_rid,
                    session_id,
                ),
            )
            self._conn.commit()
            return cur.rowcount == 1

    def mark_recording_unknown(
        self,
        *,
        session_id: str,
        op_id: str = '',
        recording_id: str = '',
        reason: str = 'remote-outcome-unknown',
    ) -> None:
        """Persist `state = 'unknown'` so human takeover is conservatively blocked until reconciliation proves stopped."""
        now = time.time()
        target_rid = recording_id or (f'pending:{op_id}' if op_id else '')
        if not target_rid:
            return
        with self._lock:
            self._conn.execute(
                """
                UPDATE computer_recordings
                SET state = 'unknown', stop_reason = ?, updated_at = ?
                WHERE (recording_id = ? OR (op_id != '' AND op_id = ?)) AND session_id = ?
                  AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                """,
                (str(reason or 'remote-outcome-unknown')[:160], now, target_rid, op_id, session_id),
            )
            self._conn.commit()

    def adopt_unknown_recording_id(
        self,
        *,
        session_id: str,
        op_id: str,
        recording_id: str,
        new_state: str = 'finalizing',
        stop_reason: str = '',
    ) -> bool:
        """Attach a discovered remote `recording_id` onto an unresolved `pending:<op_id>` row during reconciliation."""
        now = time.time()
        placeholder_rid = f'pending:{op_id}'
        with self._lock:
            cur = self._conn.execute(
                """
                UPDATE computer_recordings
                SET recording_id = ?, state = ?,
                    stop_reason = CASE WHEN ? != '' THEN ? ELSE stop_reason END,
                    updated_at = ?
                WHERE (recording_id = ? OR (op_id != '' AND op_id = ?)) AND session_id = ?
                """,
                (recording_id, new_state, stop_reason, stop_reason, now, placeholder_rid, op_id, session_id),
            )
            self._conn.commit()
            return cur.rowcount == 1

    def list_unresolved_recordings(self, session_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM computer_recordings
                WHERE session_id = ? AND state IN ('starting', 'recording', 'finalizing', 'unknown')
                ORDER BY created_at ASC
                """,
                (session_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_lease(self, lease_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute('SELECT * FROM computer_leases WHERE lease_id = ?', (lease_id,)).fetchone()
            return dict(row) if row is not None else None

    def mark_lease_status(self, lease_id: str, status: str) -> None:
        with self._lock:
            self._conn.execute(
                'UPDATE computer_leases SET status = ?, updated_at = ? WHERE lease_id = ?',
                (status, time.time(), lease_id),
            )
            self._conn.commit()

    def list_active_leases(self, session_id: str, *, lease_kind: Optional[str] = None) -> List[Dict[str, Any]]:
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                UPDATE computer_leases
                SET status = 'expired', updated_at = ?
                WHERE session_id = ? AND status = 'active' AND expires_at > 0 AND expires_at <= ?
                """,
                (now, session_id, now),
            )
            self._conn.commit()
            if lease_kind:
                rows = self._conn.execute(
                    """
                    SELECT * FROM computer_leases
                    WHERE session_id = ? AND lease_kind = ? AND status = 'active'
                    ORDER BY updated_at DESC
                    """,
                    (session_id, lease_kind),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT * FROM computer_leases
                    WHERE session_id = ? AND status = 'active'
                    ORDER BY updated_at DESC
                    """,
                    (session_id,),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_active_control_lease(self, session_id: str) -> Optional[Dict[str, Any]]:
        leases = self.list_active_leases(session_id, lease_kind='control_lease')
        return leases[0] if leases else None

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            sess = self._conn.execute(
                'SELECT epoch, next_seq, erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            latest_asset = self._conn.execute(
                """
                SELECT asset_id, content_type, width, height, surface, slot, frame_seq, created_at
                FROM computer_assets
                WHERE session_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()
            active_control = self.get_active_control_lease(session_id)
            active_conns = self.list_active_leases(session_id, lease_kind='connection')
            return {
                'epoch': int(sess['epoch']) if sess is not None else 1,
                'event_count': int(sess['next_seq']) if sess is not None else 0,
                'erased': bool(int(sess['erased'])) if sess is not None else False,
                'latest_frame': dict(latest_asset) if latest_asset is not None else None,
                'active_control_lease': active_control,
                'active_connections': active_conns,
            }

    def erase_session(
        self,
        session_id: str,
        *,
        workspace_id: str,
        persist_erasure_job: bool = False,
        extra_remote_refs: Optional[List[Dict[str, Any]]] = None,
        claim_owner: Optional[str] = None,
        lease_seconds: float = 60.0,
    ) -> Dict[str, Any]:
        """BP03R2 full-tree session erasure: fence epoch, persist pre-delete cleanup manifest atomically, purge rows."""
        now = time.time()
        erasure_job_id = ''
        erasure_job_record: Optional[Dict[str, Any]] = None
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                sess = self._conn.execute(
                    'SELECT epoch FROM computer_sessions WHERE session_id = ?',
                    (session_id,),
                ).fetchone()
                new_epoch = (int(sess['epoch']) + 1) if sess is not None else 2
                if sess is not None:
                    self._conn.execute(
                        'UPDATE computer_sessions SET erased = 1, epoch = ?, updated_at = ? WHERE session_id = ?',
                        (new_epoch, now, session_id),
                    )
                else:
                    self._conn.execute(
                        """
                        INSERT INTO computer_sessions (session_id, tenant_id, principal_id, workspace_id, epoch, next_seq, erased, updated_at)
                        VALUES (?, ?, '', ?, ?, 0, 1, ?)
                        """,
                        (session_id, self._tenant_id, workspace_id, new_epoch, now),
                    )
                tracked_leases = [
                    dict(r)
                    for r in self._conn.execute(
                        "SELECT lease_id, lease_kind, slot FROM computer_leases WHERE session_id = ? AND status = 'active'",
                        (session_id,),
                    ).fetchall()
                ]
                ev_cnt = self._conn.execute(
                    'DELETE FROM computer_events WHERE session_id = ?',
                    (session_id,),
                ).rowcount
                asset_rows = self._conn.execute(
                    'SELECT rel_path FROM computer_assets WHERE session_id = ?',
                    (session_id,),
                ).fetchall()
                asset_cnt = self._conn.execute(
                    'DELETE FROM computer_assets WHERE session_id = ?',
                    (session_id,),
                ).rowcount
                rec_rows = self._conn.execute(
                    'SELECT recording_id, rel_path, state FROM computer_recordings WHERE session_id = ?',
                    (session_id,),
                ).fetchall()
                rec_cnt = self._conn.execute(
                    'DELETE FROM computer_recordings WHERE session_id = ?',
                    (session_id,),
                ).rowcount
                self._conn.execute('DELETE FROM computer_leases WHERE session_id = ?', (session_id,))

                if persist_erasure_job:
                    manifest_refs: List[Dict[str, Any]] = []
                    seen_keys: set[Tuple[str, str]] = set()
                    # Pre-populate already-dispatched or already-queued refs across jobs
                    # so re-entrant teardown NEVER creates duplicate erasure jobs for the same resource!
                    for dr in self._conn.execute(
                        'SELECT ref_kind, ref_id FROM computer_erasure_dispatches WHERE tenant_id = ? AND session_id = ?',
                        (self._tenant_id, session_id),
                    ).fetchall():
                        seen_keys.add((str(dr['ref_kind']), str(dr['ref_id'])))
                    for jr in self._conn.execute(
                        """
                        SELECT pending_refs_json FROM computer_erasure_jobs
                        WHERE tenant_id = ? AND session_id = ? AND status IN ('pending', 'retrying', 'quarantined')
                        """,
                        (self._tenant_id, session_id),
                    ).fetchall():
                        try:
                            for existing_ref in json.loads(str(jr['pending_refs_json'] or '[]')):
                                if isinstance(existing_ref, dict):
                                    rk = str(existing_ref.get('kind') or '').strip()
                                    ri = str(existing_ref.get('id') or existing_ref.get('ref_id') or '').strip()
                                    if rk and ri:
                                        seen_keys.add((rk, ri))
                        except Exception:
                            pass
                    for lease in tracked_leases:
                        lk = str(lease.get('lease_kind') or '')
                        lid = str(lease.get('lease_id') or '').strip()
                        if not lid or lk not in ('connection', 'live_connection', 'control_lease', 'slot_grant'):
                            continue
                        norm_lk = 'connection' if lk == 'live_connection' else lk
                        key = (norm_lk, lid)
                        if key in seen_keys:
                            continue
                        seen_keys.add(key)
                        ref_item: Dict[str, Any] = {
                            'kind': norm_lk,
                            'id': lid,
                            'ref_id': lid,
                            'workspace_id': workspace_id,
                            'state': 'pending',
                            'dispatch_attempt_id': '',
                        }
                        if lease.get('slot'):
                            ref_item['slot'] = str(lease['slot'])
                        manifest_refs.append(ref_item)
                    for rr in rec_rows:
                        rid = str(rr['recording_id'] or '').strip()
                        if not rid or rid.startswith('pending:'):
                            continue
                        key = ('remote_recording', rid)
                        if key in seen_keys:
                            continue
                        seen_keys.add(key)
                        manifest_refs.append({
                            'kind': 'remote_recording',
                            'id': rid,
                            'ref_id': rid,
                            'workspace_id': workspace_id,
                            'state': 'pending',
                            'dispatch_attempt_id': '',
                        })
                    for extra in (extra_remote_refs or ()):
                        if not isinstance(extra, dict):
                            continue
                        ek = str(extra.get('kind') or '').strip()
                        erid = str(extra.get('id') or extra.get('ref_id') or '').strip()
                        if not ek or not erid:
                            continue
                        key = (ek, erid)
                        if key in seen_keys:
                            continue
                        seen_keys.add(key)
                        item = dict(extra)
                        item['kind'] = ek
                        item['id'] = erid
                        item['ref_id'] = erid
                        item.setdefault('workspace_id', workspace_id)
                        item.setdefault('state', 'pending')
                        item.setdefault('dispatch_attempt_id', '')
                        manifest_refs.append(item)
                    if manifest_refs:
                        erasure_job_id = f'cej-{secrets.token_hex(10)}'
                        eff_owner = str(claim_owner or '')[:128]
                        eff_status = 'retrying' if eff_owner else 'pending'
                        eff_epoch = 1 if eff_owner else 0
                        eff_exp = (now + max(5.0, float(lease_seconds))) if eff_owner else 0.0
                        self._conn.execute(
                            """
                            INSERT INTO computer_erasure_jobs (
                                job_id, session_id, tenant_id, workspace_id, status,
                                pending_refs_json, last_error, attempts, max_attempts,
                                next_retry_at, claim_owner, claim_epoch, claim_expires_at,
                                last_attempt_at, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, '', 0, 8, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                erasure_job_id, session_id, self._tenant_id, workspace_id, eff_status,
                                json.dumps(manifest_refs, sort_keys=True, separators=(',', ':')),
                                now, eff_owner, eff_epoch, eff_exp, now, now, now,
                            ),
                        )
                        erasure_job_record = {
                            'job_id': erasure_job_id,
                            'session_id': session_id,
                            'tenant_id': self._tenant_id,
                            'workspace_id': workspace_id,
                            'status': eff_status,
                            'pending_refs': manifest_refs,
                            'attempts': 0,
                            'max_attempts': 8,
                            'claim_owner': eff_owner,
                            'claim_epoch': eff_epoch,
                            'claim_expires_at': eff_exp,
                        }
                self._conn.commit()
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise
            failed_disk_paths: List[str] = []
            # Force WAL truncation so secure_delete-cleared pages are flushed out of -wal immediately;
            # never silently swallow BUSY or checkpoint errors.
            try:
                chk = self._conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                if chk is not None and int(chk[0]) != 0:
                    failed_disk_paths.append('sqlite:wal_checkpoint_busy')
            except Exception:
                failed_disk_paths.append('sqlite:wal_checkpoint_error')

            for r in asset_rows:
                rel = str(r['rel_path'])
                try:
                    candidate = (self._assets_dir / rel).resolve()
                    if str(candidate).startswith(str(self._assets_dir) + os.sep) and candidate.exists():
                        candidate.unlink()
                except Exception:
                    failed_disk_paths.append(rel)
            for rr in rec_rows:
                rel = str(rr['rel_path'] or '')
                if not rel:
                    continue
                try:
                    candidate = (self._assets_dir / rel).resolve()
                    if str(candidate).startswith(str(self._assets_dir) + os.sep) and candidate.exists():
                        candidate.unlink()
                except Exception:
                    failed_disk_paths.append(rel)
            sess_dir = (self._assets_dir / _session_dir_slug(session_id)).resolve()
            if str(sess_dir).startswith(str(self._assets_dir) + os.sep) and sess_dir.exists():
                try:
                    shutil.rmtree(sess_dir)
                except Exception:
                    failed_disk_paths.append(str(sess_dir.name))
            return {
                'epoch': new_epoch,
                'erased_events': int(ev_cnt or 0),
                'erased_assets': int(asset_cnt or 0),
                'erased_recordings': int(rec_cnt or 0),
                'tracked_recording_ids': [str(rr['recording_id']) for rr in rec_rows],
                'tracked_leases': tracked_leases,
                'failed_disk_paths': failed_disk_paths,
                'erasure_job_id': erasure_job_id,
                'erasure_job': erasure_job_record,
            }

    # ── Durable Video Recording Archive (Veronica-owned long-term Seekable WebM store) ──

    def upsert_recording(
        self,
        *,
        recording_id: str,
        session_id: str,
        principal_id: str,
        workspace_id: str,
        run_id: str = '',
        turn_id: str = '',
        slot: str = 'full',
        surface: str = 'desktop_display',
        state: str = 'recording',
        started_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        st_at = float(started_at if started_at is not None else now)
        m_st_at = float(media_started_at if media_started_at is not None else st_at)
        with self._lock:
            sess = self._conn.execute(
                'SELECT epoch, erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) == 1:
                raise PermissionError('computer-session-erased')
            epoch = int(sess['epoch']) if sess is not None else 1
            self._conn.execute(
                """
                INSERT INTO computer_recordings (
                    recording_id, session_id, tenant_id, principal_id, workspace_id,
                    epoch, run_id, turn_id, slot, surface, state,
                    started_at, media_started_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(recording_id) DO UPDATE SET
                    state = excluded.state,
                    media_started_at = CASE WHEN excluded.media_started_at > 0 THEN excluded.media_started_at ELSE computer_recordings.media_started_at END,
                    updated_at = excluded.updated_at
                """,
                (
                    recording_id,
                    session_id,
                    self._tenant_id,
                    principal_id,
                    workspace_id,
                    epoch,
                    run_id,
                    turn_id,
                    slot,
                    surface,
                    state,
                    st_at,
                    m_st_at,
                    now,
                    now,
                ),
            )
            self._conn.commit()
            row = self._conn.execute(
                'SELECT * FROM computer_recordings WHERE recording_id = ?',
                (recording_id,),
            ).fetchone()
            return _normalize_recording_row(row) if row is not None else {}

    def update_recording_clock(
        self,
        *,
        recording_id: str,
        session_id: str,
        media_started_at: float,
    ) -> bool:
        """Update media_started_at ONLY while the recording is still actively recording (never reverts ready/deleted)."""
        if not media_started_at or media_started_at <= 0:
            return False
        now = time.time()
        with self._lock:
            cur = self._conn.execute(
                """
                UPDATE computer_recordings
                SET media_started_at = ?, updated_at = ?
                WHERE recording_id = ? AND session_id = ? AND state = 'recording'
                """,
                (float(media_started_at), now, recording_id, session_id),
            )
            self._conn.commit()
            return bool(cur.rowcount and cur.rowcount > 0)

    def allocate_recording_file(self, session_id: str, recording_id: str) -> Tuple[str, str]:
        """Return (rel_path, abs_path) inside the session's collision-free bounded assets directory."""
        rid_hash = hashlib.sha256(str(recording_id).encode('utf-8')).hexdigest()[:32]
        slug = _session_dir_slug(session_id)
        session_dir = (self._assets_dir / slug).resolve()
        if not str(session_dir).startswith(str(self._assets_dir) + os.sep):
            raise ValueError('computer-recording-path-escape')
        rel_path = f'{slug}/rec_{rid_hash}.webm'
        abs_path = (self._assets_dir / rel_path).resolve()
        if not str(abs_path).startswith(str(session_dir) + os.sep):
            raise ValueError('computer-recording-path-escape')
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        return rel_path, str(abs_path)

    def _evict_recordings_over_quota_locked(self, *, keep_recording_id: str) -> None:
        """Enforce cumulative tenant recording byte budget via FIFO eviction of oldest ready recordings."""
        raw_cap = os.environ.get('VERONICA_COMPUTER_MAX_RECORDINGS_BYTES', '').strip()
        try:
            max_total = int(raw_cap) if raw_cap else 2 * 1024 * 1024 * 1024  # 2 GiB default per tenant
        except ValueError:
            max_total = 2 * 1024 * 1024 * 1024
        if max_total <= 0:
            return
        rows = self._conn.execute(
            """
            SELECT recording_id, rel_path, size_bytes
            FROM computer_recordings
            WHERE state = 'ready' AND size_bytes > 0
            ORDER BY started_at ASC, created_at ASC
            """
        ).fetchall()
        total = sum(int(r['size_bytes'] or 0) for r in rows)
        if total <= max_total:
            return
        for r in rows:
            if total <= max_total:
                break
            rid = str(r['recording_id'])
            if rid == keep_recording_id:
                continue
            rel = str(r['rel_path'] or '')
            if rel:
                try:
                    cand = (self._assets_dir / rel).resolve()
                    if str(cand).startswith(str(self._assets_dir) + os.sep) and cand.is_file():
                        cand.unlink()
                except OSError:
                    pass
            self._conn.execute(
                "UPDATE computer_recordings SET state = 'evicted', rel_path = '', size_bytes = 0, updated_at = ? WHERE recording_id = ?",
                (time.time(), rid),
            )
            total -= int(r['size_bytes'] or 0)

    def mark_recording_ready(
        self,
        *,
        recording_id: str,
        session_id: str,
        rel_path: str,
        mime_type: str = 'video/webm',
        codec: str = 'vp8',
        width: int = 0,
        height: int = 0,
        duration_ms: int = 0,
        size_bytes: int = 0,
        sha256: str = '',
        etag: str = '',
        complete: bool = True,
        stop_reason: str = '',
        ended_at: Optional[float] = None,
        media_started_at: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        now = time.time()
        with self._lock:
            sess = self._conn.execute(
                'SELECT erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) == 1:
                # Session erased concurrently: remove newly archived file immediately
                try:
                    cand = (self._assets_dir / rel_path).resolve()
                    if str(cand).startswith(str(self._assets_dir) + os.sep) and cand.exists():
                        cand.unlink()
                except OSError:
                    pass
                return None
            safe_sha = str(sha256 or '').strip().lower()
            local_etag = f'"{safe_sha[:32]}"' if safe_sha else ''
            self._conn.execute(
                """
                UPDATE computer_recordings
                SET state = 'ready',
                    rel_path = ?,
                    mime_type = ?,
                    codec = ?,
                    width = ?,
                    height = ?,
                    duration_ms = ?,
                    size_bytes = ?,
                    sha256 = ?,
                    etag = ?,
                    complete = ?,
                    stop_reason = ?,
                    ended_at = ?,
                    media_started_at = CASE WHEN ? > 0 THEN ? ELSE media_started_at END,
                    updated_at = ?
                WHERE recording_id = ? AND session_id = ?
                """,
                (
                    rel_path,
                    'video/webm',
                    codec or 'vp8',
                    int(width or 0),
                    int(height or 0),
                    int(duration_ms or 0),
                    int(size_bytes or 0),
                    safe_sha,
                    local_etag,
                    1 if complete else 0,
                    stop_reason or '',
                    float(ended_at if ended_at is not None else now),
                    float(media_started_at or 0.0),
                    float(media_started_at or 0.0),
                    now,
                    recording_id,
                    session_id,
                ),
            )
            self._evict_recordings_over_quota_locked(keep_recording_id=recording_id)
            self._conn.commit()
            row = self._conn.execute(
                'SELECT * FROM computer_recordings WHERE recording_id = ? AND session_id = ?',
                (recording_id, session_id),
            ).fetchone()
            return _normalize_recording_row(row) if row is not None else None

    def mark_recording_state(
        self,
        *,
        recording_id: str,
        session_id: str,
        state: str,
        stop_reason: str = '',
    ) -> None:
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                UPDATE computer_recordings
                SET state = ?, stop_reason = CASE WHEN ? != '' THEN ? ELSE stop_reason END, updated_at = ?
                WHERE recording_id = ? AND session_id = ?
                """,
                (state, stop_reason, stop_reason, now, recording_id, session_id),
            )
            self._conn.commit()

    def list_recordings(self, session_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            sess = self._conn.execute(
                'SELECT erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) == 1:
                return []
            rows = self._conn.execute(
                'SELECT * FROM computer_recordings WHERE session_id = ? ORDER BY started_at ASC, created_at ASC',
                (session_id,),
            ).fetchall()
            return [_normalize_recording_row(r) for r in rows]

    def resolve_recording_file(
        self,
        session_id: str,
        recording_id: str,
    ) -> Tuple[str, Dict[str, Any]]:
        """Validate ownership & non-erasure, returning (abs_file_path, recording_meta)."""
        with self._lock:
            sess = self._conn.execute(
                'SELECT erased FROM computer_sessions WHERE session_id = ?',
                (session_id,),
            ).fetchone()
            if sess is not None and int(sess['erased']) == 1:
                raise KeyError('computer-recording-not-found')
            row = self._conn.execute(
                'SELECT * FROM computer_recordings WHERE recording_id = ? AND session_id = ?',
                (recording_id, session_id),
            ).fetchone()
            if row is None:
                raise KeyError('computer-recording-not-found')
            meta = _normalize_recording_row(row)
            if meta.get('state') != 'ready' or not meta.get('rel_path'):
                raise ValueError('computer-recording-not-ready')
            slug = _session_dir_slug(session_id)
            session_dir = (self._assets_dir / slug).resolve()
            candidate = (self._assets_dir / str(meta['rel_path'])).resolve()
            if not str(candidate).startswith(str(session_dir) + os.sep) or not candidate.is_file():
                raise KeyError('computer-recording-not-found')
            return str(candidate), meta

    def reserve_remote_erasure_dispatch(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        dispatch_attempt_id: str,
        job_id: str,
        tenant_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Atomically reserve cross-job single-dispatch slot for (tenant, session, ref_kind, ref_id)."""
        ts = time.time() if now is None else float(now)
        eff_tid = str(tenant_id or self._tenant_id)
        rk = str(ref_kind or '').strip()
        ri = str(ref_id or '').strip()
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                cur = self._conn.execute(
                    """
                    INSERT OR IGNORE INTO computer_erasure_dispatches (
                        tenant_id, session_id, ref_kind, ref_id, state,
                        dispatch_attempt_id, job_id, last_error, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'dispatched_unknown', ?, ?, '', ?, ?)
                    """,
                    (eff_tid, session_id, rk, ri, str(dispatch_attempt_id or '')[:128], str(job_id or '')[:128], ts, ts),
                )
                if cur.rowcount == 1:
                    self._conn.commit()
                    return True, None
                row = self._conn.execute(
                    """
                    SELECT * FROM computer_erasure_dispatches
                    WHERE tenant_id = ? AND session_id = ? AND ref_kind = ? AND ref_id = ?
                    """,
                    (eff_tid, session_id, rk, ri),
                ).fetchone()
                self._conn.commit()
                return False, (dict(row) if row is not None else {'state': 'dispatched_unknown'})
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def update_remote_erasure_dispatch_state(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        state: str,
        last_error: str = '',
        tenant_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> None:
        if state not in ('completed', 'quarantined'):
            return
        ts = time.time() if now is None else float(now)
        eff_tid = str(tenant_id or self._tenant_id)
        with self._lock:
            self._conn.execute(
                """
                UPDATE computer_erasure_dispatches
                SET state = ?, last_error = ?, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND ref_kind = ? AND ref_id = ?
                  AND state = 'dispatched_unknown'
                """,
                (state, str(last_error or '')[:256], ts, eff_tid, session_id, str(ref_kind or '').strip(), str(ref_id or '').strip()),
            )
            self._conn.commit()

    def get_remote_erasure_dispatch(
        self,
        *,
        session_id: str,
        ref_kind: str,
        ref_id: str,
        tenant_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        eff_tid = str(tenant_id or self._tenant_id)
        with self._lock:
            row = self._conn.execute(
                """
                SELECT * FROM computer_erasure_dispatches
                WHERE tenant_id = ? AND session_id = ? AND ref_kind = ? AND ref_id = ?
                """,
                (eff_tid, session_id, str(ref_kind or '').strip(), str(ref_id or '').strip()),
            ).fetchone()
            return dict(row) if row is not None else None

    def record_erasure_job(
        self,
        *,
        session_id: str,
        workspace_id: str,
        pending_refs: List[Dict[str, Any]],
        last_error: str,
        max_attempts: int = 8,
        next_retry_at: Optional[float] = None,
        tenant_id: Optional[str] = None,
    ) -> str:
        eff_tid = self._tenant_id if tenant_id is None else str(tenant_id)
        now = time.time()
        job_id = f'cej-{secrets.token_hex(10)}'
        retry_ts = now if next_retry_at is None else float(next_retry_at)
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                seen_keys: set[Tuple[str, str]] = set()
                for dr in self._conn.execute(
                    'SELECT ref_kind, ref_id FROM computer_erasure_dispatches WHERE tenant_id = ? AND session_id = ?',
                    (eff_tid, session_id),
                ).fetchall():
                    seen_keys.add((str(dr['ref_kind']), str(dr['ref_id'])))
                existing_job_id = ''
                for jr in self._conn.execute(
                    """
                    SELECT job_id, pending_refs_json FROM computer_erasure_jobs
                    WHERE tenant_id = ? AND session_id = ? AND status IN ('pending', 'retrying', 'quarantined')
                    ORDER BY created_at ASC
                    """,
                    (eff_tid, session_id),
                ).fetchall():
                    if not existing_job_id:
                        existing_job_id = str(jr['job_id'])
                    try:
                        for er in json.loads(str(jr['pending_refs_json'] or '[]')):
                            if isinstance(er, dict):
                                rk = str(er.get('kind') or '').strip()
                                ri = str(er.get('id') or er.get('ref_id') or '').strip()
                                if rk and ri:
                                    seen_keys.add((rk, ri))
                    except Exception:
                        pass
                filtered_refs: List[Dict[str, Any]] = []
                for ref in pending_refs:
                    if not isinstance(ref, dict):
                        continue
                    rk = str(ref.get('kind') or '').strip()
                    ri = str(ref.get('id') or ref.get('ref_id') or '').strip()
                    if rk and ri and (rk, ri) in seen_keys:
                        continue
                    if rk and ri:
                        seen_keys.add((rk, ri))
                    filtered_refs.append(ref)
                if not filtered_refs:
                    self._conn.commit()
                    return existing_job_id
                self._conn.execute(
                    """
                    INSERT INTO computer_erasure_jobs (
                        job_id, session_id, tenant_id, workspace_id, status,
                        pending_refs_json, last_error, attempts, max_attempts,
                        next_retry_at, claim_owner, claim_epoch, claim_expires_at,
                        last_attempt_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'pending', ?, ?, 1, ?, ?, '', 0, 0, ?, ?, ?)
                    """,
                    (
                        job_id,
                        session_id,
                        eff_tid,
                        workspace_id,
                        json.dumps(filtered_refs, sort_keys=True, separators=(',', ':')),
                        str(last_error or '')[:256],
                        max(1, int(max_attempts)),
                        retry_ts,
                        now,
                        now,
                        now,
                    ),
                )
                self._conn.commit()
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise
        return job_id

    def list_erasure_jobs(self, *, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if status:
                rows = self._conn.execute(
                    'SELECT * FROM computer_erasure_jobs WHERE status = ? ORDER BY created_at ASC',
                    (status,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    'SELECT * FROM computer_erasure_jobs ORDER BY created_at ASC'
                ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                try:
                    d['pending_refs'] = json.loads(d.pop('pending_refs_json', '[]'))
                except Exception:
                    d['pending_refs'] = []
                out.append(d)
            return out

    def claim_due_erasure_jobs(
        self,
        *,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
        limit: int = 16,
    ) -> List[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        lim = max(1, min(int(limit), 64))
        clean_owner = str(owner or 'worker')[:128]
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                rows = self._conn.execute(
                    """
                    SELECT job_id, claim_epoch FROM computer_erasure_jobs
                    WHERE (status = 'pending' AND next_retry_at <= ?)
                       OR (status = 'retrying' AND claim_expires_at <= ?)
                    ORDER BY created_at ASC
                    LIMIT ?
                    """,
                    (ts, ts, lim),
                ).fetchall()
                claimed: List[Dict[str, Any]] = []
                for r in rows:
                    jid = str(r['job_id'])
                    prev_epoch = int(r['claim_epoch'] or 0)
                    next_epoch = prev_epoch + 1
                    cur = self._conn.execute(
                        """
                        UPDATE computer_erasure_jobs
                        SET status = 'retrying',
                            claim_owner = ?,
                            claim_epoch = ?,
                            claim_expires_at = ?,
                            last_attempt_at = ?,
                            updated_at = ?
                        WHERE job_id = ? AND claim_epoch = ?
                        """,
                        (clean_owner, next_epoch, exp, ts, ts, jid, prev_epoch),
                    )
                    if cur.rowcount == 1:
                        full = self._conn.execute(
                            'SELECT * FROM computer_erasure_jobs WHERE job_id = ?',
                            (jid,),
                        ).fetchone()
                        if full is not None:
                            d = dict(full)
                            try:
                                d['pending_refs'] = json.loads(d.pop('pending_refs_json', '[]'))
                            except Exception:
                                d['pending_refs'] = []
                            claimed.append(d)
                self._conn.commit()
                return claimed
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def update_erasure_job_progress(
        self,
        *,
        job_id: str,
        claim_owner: str,
        claim_epoch: int,
        pending_refs: List[Dict[str, Any]],
        status: Optional[str] = None,
        last_error: str = '',
        next_retry_at: Optional[float] = None,
        increment_attempts: bool = False,
        now: Optional[float] = None,
        tenant_id: Optional[str] = None,
        clock: Optional[Callable[[], float]] = None,
    ) -> bool:
        """Atomically persist ref dispatch state / partial progress / terminal status conditioned on claim ownership."""
        eff_tid = self._tenant_id if tenant_id is None else str(tenant_id)
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                cur_row = self._conn.execute(
                    'SELECT status, attempts, max_attempts, next_retry_at, claim_expires_at FROM computer_erasure_jobs WHERE tenant_id = ? AND job_id = ? AND claim_owner = ? AND claim_epoch = ?',
                    (eff_tid, job_id, str(claim_owner), int(claim_epoch)),
                ).fetchone()
                # Sample fresh comparison clock AFTER acquiring self._lock AND BEGIN IMMEDIATE write lock!
                ts = (float(clock()) if clock is not None else time.time()) if now is None else float(now)
                if cur_row is None or float(cur_row['claim_expires_at'] or 0.0) <= ts:
                    self._conn.execute('ROLLBACK')
                    return False
                next_attempts = int(cur_row['attempts'] or 0) + (1 if increment_attempts else 0)
                max_att = int(cur_row['max_attempts'] or 8)
                eff_status = status or str(cur_row['status'])
                if eff_status == 'pending' and next_attempts >= max_att:
                    eff_status = 'quarantined'
                eff_retry = float(cur_row['next_retry_at'] or 0.0) if next_retry_at is None else float(next_retry_at)
                clear_claim = eff_status in ('pending', 'completed', 'quarantined')
                cur = self._conn.execute(
                    """
                    UPDATE computer_erasure_jobs
                    SET status = ?,
                        pending_refs_json = ?,
                        last_error = ?,
                        attempts = ?,
                        next_retry_at = ?,
                        claim_owner = ?,
                        claim_expires_at = ?,
                        updated_at = ?
                    WHERE tenant_id = ? AND job_id = ? AND claim_owner = ? AND claim_epoch = ?
                    """,
                    (
                        eff_status,
                        json.dumps(pending_refs, sort_keys=True, separators=(',', ':')),
                        str(last_error or '')[:256],
                        next_attempts,
                        eff_retry,
                        '' if clear_claim else str(claim_owner),
                        0.0 if clear_claim else ts + 60.0,
                        ts,
                        eff_tid,
                        job_id,
                        str(claim_owner),
                        int(claim_epoch),
                    ),
                )
                self._conn.commit()
                return cur.rowcount == 1
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def checkpoint_wal_truncate(self) -> bool:
        """Re-attempt SQLite WAL truncation checkpoint for deferred `sqlite_wal_checkpoint` erasure refs."""
        with self._lock:
            try:
                chk = self._conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                return chk is None or int(chk[0]) == 0
            except Exception:
                return False

    def unlink_confined_asset(self, rel_path: str) -> bool:
        """Unlink a path strictly confined under this tenant's computer assets directory."""
        if not isinstance(rel_path, str) or not rel_path.strip() or rel_path.startswith('sqlite:'):
            return False
        candidate = (self._assets_dir / rel_path.strip()).resolve()
        if not str(candidate).startswith(str(self._assets_dir) + os.sep):
            return False
        if not candidate.exists():
            return True
        if candidate.is_dir():
            shutil.rmtree(candidate)
            return True
        candidate.unlink()
        return True
