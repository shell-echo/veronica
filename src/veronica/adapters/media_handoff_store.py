"""SQLite + PostgreSQL 18 dual-backend store for Isolated External Media Handoff (CAP-14).

Zero mandatory external dependencies (`sqlite3` stdlib default; optional PostgreSQL via
`PostgresPoolHandle` + `get_postgres_runtime_loop`).

Security invariants:
- Stores ONLY SHA-256 digests of `handoff_token` and `media_cap`; never persists raw secrets.
- Parent handoff owns `prepare_count`, `total_egress_bytes`, and per-slot `fetch_count`.
  Repeated `prepare()` supersedes prior caps and increments `prepare_count` without resetting
  any fetch or egress byte budgets.
- `handoff_erased_sessions` barrier is checked inside EVERY transaction so concurrent creates,
  prepares, or public media reads cannot resurrect erased sessions.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import sqlite3
import struct
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Protocol, Sequence, Tuple, runtime_checkable

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.media_handoff import (
    HANDOFF_ACTIVE_STATUSES,
    MAX_ACTIVE_HANDOFFS_PER_TENANT,
    MAX_PREPARES_PER_HANDOFF,
    MAX_SLOT_FETCHES,
    MAX_TOTAL_EGRESS_CAP_BYTES,
    MEDIA_CAP_MAX_TTL_SECONDS,
    HandoffErasureReport,
    MediaHandoffError,
    MediaHandoffRecord,
    MediaHandoffSlotRecord,
    generate_handoff_id,
    generate_handoff_token,
    generate_media_cap,
    hash_handoff_secret,
    validate_handoff_id,
    validate_handoff_token,
    validate_media_cap,
    validate_media_filename,
)


def _pg_lock_key(namespace: str, *parts: str) -> int:
    raw = hashlib.sha256(('|'.join((namespace, *parts))).encode('utf-8')).digest()[:8]
    return int(struct.unpack('>q', raw)[0])


@runtime_checkable
class MediaHandoffStorePort(Protocol):
    def count_active_for_tenant(self, *, tenant_id: str) -> int: ...

    def create_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        app_id: Optional[str],
        title: str,
        plain_text: str,
        ttl_seconds: int,
        max_active_for_tenant: int,
        slots: Sequence[Dict[str, Any]],
    ) -> Tuple[MediaHandoffRecord, str]: ...

    def list_handoffs(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[MediaHandoffRecord]: ...

    def revoke_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
        reason: str = 'user-revoked',
    ) -> MediaHandoffRecord: ...

    def confirm_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
    ) -> MediaHandoffRecord: ...

    def get_by_public_token(self, token: str) -> Optional[MediaHandoffRecord]: ...

    def prepare_by_public_token(self, token: str) -> Tuple[MediaHandoffRecord, List[Dict[str, Any]]]: ...

    def peek_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]: ...

    def resolve_and_debit_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
        debit_bytes: int,
        is_head: bool,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]: ...

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> HandoffErasureReport: ...

    def close(self) -> None: ...


class SqliteMediaHandoffStore:
    """Thread-safe SQLite WAL implementation of `MediaHandoffStorePort`."""

    def __init__(self, db_path: str | Path) -> None:
        raw = Path(db_path)
        if raw.is_symlink():
            raise ValueError('media-handoff-store-symlink-rejected')
        self._path = raw
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        try:
            self._init_schema()
        except Exception:
            self._conn.close()
            raise

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute('PRAGMA journal_mode=WAL')
            self._conn.execute('PRAGMA synchronous=FULL')
            self._conn.execute('PRAGMA foreign_keys=ON')
            self._conn.execute('PRAGMA busy_timeout=15000')
            self._conn.execute('PRAGMA secure_delete=ON')
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS handoff_erased_sessions (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    erased_at INTEGER NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (tenant_id, session_id)
                );

                CREATE TABLE IF NOT EXISTS media_handoffs (
                    handoff_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    owner_principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    app_id TEXT,
                    token_sha256 TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    plain_text TEXT NOT NULL,
                    status TEXT NOT NULL,
                    prepare_count INTEGER NOT NULL DEFAULT 0,
                    max_prepares INTEGER NOT NULL,
                    total_egress_bytes INTEGER NOT NULL DEFAULT 0,
                    max_total_egress_bytes INTEGER NOT NULL,
                    total_source_bytes INTEGER NOT NULL,
                    ttl_seconds INTEGER NOT NULL,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    revoked_at INTEGER,
                    revoked_reason TEXT NOT NULL DEFAULT '',
                    confirmed_at INTEGER
                );

                CREATE INDEX IF NOT EXISTS idx_media_handoffs_tenant_session
                    ON media_handoffs (tenant_id, owner_principal_id, session_id, created_at DESC);

                CREATE INDEX IF NOT EXISTS idx_media_handoffs_tenant_active
                    ON media_handoffs (tenant_id, status, expires_at);

                CREATE TABLE IF NOT EXISTS media_handoff_slots (
                    handoff_id TEXT NOT NULL,
                    slot_index INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    revision_id TEXT NOT NULL,
                    entry_id TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    media_type TEXT NOT NULL,
                    representation TEXT NOT NULL,
                    byte_length INTEGER NOT NULL,
                    fetch_count INTEGER NOT NULL DEFAULT 0,
                    max_fetches INTEGER NOT NULL,
                    PRIMARY KEY (handoff_id, slot_index),
                    FOREIGN KEY (handoff_id) REFERENCES media_handoffs (handoff_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS media_handoff_caps (
                    cap_sha256 TEXT PRIMARY KEY,
                    handoff_id TEXT NOT NULL,
                    slot_index INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    generation INTEGER NOT NULL,
                    revoked INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    FOREIGN KEY (handoff_id) REFERENCES media_handoffs (handoff_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_media_handoff_caps_parent
                    ON media_handoff_caps (handoff_id, revoked);
                """
            )

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[None]:
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                yield
                self._conn.execute('COMMIT')
            except Exception:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    @contextlib.contextmanager
    def _read_tx(self) -> Iterator[None]:
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                yield
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')

    def _assert_not_erased(self, tenant_id: str, session_id: str) -> None:
        row = self._conn.execute(
            'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = ? AND session_id = ?',
            (tenant_id, session_id),
        ).fetchone()
        if row is not None:
            raise MediaHandoffError(410, 'handoff-session-erased')

    @staticmethod
    def _to_slot(row: Any) -> MediaHandoffSlotRecord:
        return MediaHandoffSlotRecord(
            handoff_id=str(row['handoff_id']),
            slot_index=int(row['slot_index']),
            filename=str(row['filename']),
            revision_id=str(row['revision_id']),
            entry_id=str(row['entry_id']),
            sha256=str(row['sha256']),
            media_type=str(row['media_type']),
            representation=str(row['representation']),
            byte_length=int(row['byte_length']),
            fetch_count=int(row['fetch_count']),
            max_fetches=int(row['max_fetches']),
        )

    @staticmethod
    def _to_handoff(row: Any, slots: Tuple[MediaHandoffSlotRecord, ...], *, now: int) -> MediaHandoffRecord:
        status = str(row['status'])
        expires_at = int(row['expires_at'])
        if status in HANDOFF_ACTIVE_STATUSES and now >= expires_at:
            status = 'expired'
        return MediaHandoffRecord(
            handoff_id=str(row['handoff_id']),
            tenant_id=str(row['tenant_id']),
            owner_principal_id=str(row['owner_principal_id']),
            session_id=str(row['session_id']),
            app_id=str(row['app_id']) if row['app_id'] is not None else None,
            title=str(row['title']),
            plain_text=str(row['plain_text']),
            status=status,
            prepare_count=int(row['prepare_count']),
            max_prepares=int(row['max_prepares']),
            total_egress_bytes=int(row['total_egress_bytes']),
            max_total_egress_bytes=int(row['max_total_egress_bytes']),
            total_source_bytes=int(row['total_source_bytes']),
            ttl_seconds=int(row['ttl_seconds']),
            created_at=int(row['created_at']),
            updated_at=int(row['updated_at']),
            expires_at=expires_at,
            revoked_at=int(row['revoked_at']) if row['revoked_at'] is not None else None,
            revoked_reason=str(row['revoked_reason'] or ''),
            confirmed_at=int(row['confirmed_at']) if row['confirmed_at'] is not None else None,
            slots=slots,
        )

    def _load_slots_locked(self, handoff_id: str) -> Tuple[MediaHandoffSlotRecord, ...]:
        rows = self._conn.execute(
            'SELECT * FROM media_handoff_slots WHERE handoff_id = ? ORDER BY slot_index ASC',
            (handoff_id,),
        ).fetchall()
        return tuple(self._to_slot(r) for r in rows)

    def count_active_for_tenant(self, *, tenant_id: str) -> int:
        now = int(time.time())
        with self._read_tx():
            return int(
                self._conn.execute(
                    """
                    SELECT COUNT(*) FROM media_handoffs
                    WHERE tenant_id = ? AND status IN ('handoff_issued', 'launch_requested', 'user_confirmed')
                      AND expires_at > ?
                    """,
                    (tenant_id, now),
                ).fetchone()[0]
            )

    def create_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        app_id: Optional[str],
        title: str,
        plain_text: str,
        ttl_seconds: int,
        max_active_for_tenant: int,
        slots: Sequence[Dict[str, Any]],
    ) -> Tuple[MediaHandoffRecord, str]:
        now = int(time.time())
        quota = min(MAX_ACTIVE_HANDOFFS_PER_TENANT, max(1, int(max_active_for_tenant)))
        total_source_bytes = sum(int(s['byte_length']) for s in slots)
        max_egress = min(MAX_TOTAL_EGRESS_CAP_BYTES, max(total_source_bytes, total_source_bytes * MAX_SLOT_FETCHES))
        hid = generate_handoff_id()
        raw_token = generate_handoff_token()
        token_hash = hash_handoff_secret(raw_token)
        expires_at = now + int(ttl_seconds)

        with self._write_tx():
            self._assert_not_erased(tenant_id, session_id)
            active_cnt = int(
                self._conn.execute(
                    """
                    SELECT COUNT(*) FROM media_handoffs
                    WHERE tenant_id = ? AND status IN ('handoff_issued', 'launch_requested', 'user_confirmed')
                      AND expires_at > ?
                    """,
                    (tenant_id, now),
                ).fetchone()[0]
            )
            if active_cnt >= quota:
                raise MediaHandoffError(403, 'handoff-active-quota-exceeded')
            self._conn.execute(
                """
                INSERT INTO media_handoffs (
                    handoff_id, tenant_id, owner_principal_id, session_id, app_id,
                    token_sha256, title, plain_text, status,
                    prepare_count, max_prepares, total_egress_bytes, max_total_egress_bytes,
                    total_source_bytes, ttl_seconds, created_at, updated_at, expires_at,
                    revoked_at, revoked_reason, confirmed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'handoff_issued', 0, ?, 0, ?, ?, ?, ?, ?, ?, NULL, '', NULL)
                """,
                (
                    hid,
                    tenant_id,
                    owner_principal_id,
                    session_id,
                    app_id,
                    token_hash,
                    title,
                    plain_text,
                    MAX_PREPARES_PER_HANDOFF,
                    max_egress,
                    total_source_bytes,
                    int(ttl_seconds),
                    now,
                    now,
                    expires_at,
                ),
            )
            for slot in slots:
                self._conn.execute(
                    """
                    INSERT INTO media_handoff_slots (
                        handoff_id, slot_index, filename, revision_id, entry_id,
                        sha256, media_type, representation, byte_length, fetch_count, max_fetches
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        hid,
                        int(slot['slot_index']),
                        str(slot['filename']),
                        str(slot['revision_id']),
                        str(slot['entry_id']),
                        str(slot['sha256']),
                        str(slot['media_type']),
                        str(slot['representation']),
                        int(slot['byte_length']),
                        MAX_SLOT_FETCHES,
                    ),
                )
            row = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (hid,)).fetchone()
            slot_recs = self._load_slots_locked(hid)
            return self._to_handoff(row, slot_recs, now=now), raw_token

    def list_handoffs(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[MediaHandoffRecord]:
        now = int(time.time())
        with self._read_tx():
            self._assert_not_erased(tenant_id, session_id)
            rows = self._conn.execute(
                """
                SELECT * FROM media_handoffs
                WHERE tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                ORDER BY created_at DESC, handoff_id ASC
                """,
                (tenant_id, owner_principal_id, session_id),
            ).fetchall()
            return [self._to_handoff(r, self._load_slots_locked(str(r['handoff_id'])), now=now) for r in rows]

    def revoke_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
        reason: str = 'user-revoked',
    ) -> MediaHandoffRecord:
        clean_id = validate_handoff_id(handoff_id)
        now = int(time.time())
        clean_reason = str(reason or 'user-revoked').strip()[:256]
        with self._write_tx():
            self._assert_not_erased(tenant_id, session_id)
            row = self._conn.execute(
                """
                SELECT * FROM media_handoffs
                WHERE handoff_id = ? AND tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                """,
                (clean_id, tenant_id, owner_principal_id, session_id),
            ).fetchone()
            if row is None:
                raise MediaHandoffError(404, 'handoff-not-found')
            self._conn.execute(
                """
                UPDATE media_handoffs
                SET status = 'revoked', revoked_at = COALESCE(revoked_at, ?),
                    revoked_reason = ?, updated_at = ?
                WHERE handoff_id = ?
                """,
                (now, clean_reason, now, clean_id),
            )
            self._conn.execute('UPDATE media_handoff_caps SET revoked = 1 WHERE handoff_id = ?', (clean_id,))
            updated = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (clean_id,)).fetchone()
            return self._to_handoff(updated, self._load_slots_locked(clean_id), now=now)

    def confirm_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
    ) -> MediaHandoffRecord:
        clean_id = validate_handoff_id(handoff_id)
        now = int(time.time())
        with self._write_tx():
            self._assert_not_erased(tenant_id, session_id)
            row = self._conn.execute(
                """
                SELECT * FROM media_handoffs
                WHERE handoff_id = ? AND tenant_id = ? AND owner_principal_id = ? AND session_id = ?
                """,
                (clean_id, tenant_id, owner_principal_id, session_id),
            ).fetchone()
            if row is None:
                raise MediaHandoffError(404, 'handoff-not-found')
            status = str(row['status'])
            if status == 'revoked':
                raise MediaHandoffError(409, 'handoff-revoked')
            if now >= int(row['expires_at']):
                self._conn.execute(
                    "UPDATE media_handoffs SET status = 'expired', updated_at = ? WHERE handoff_id = ?",
                    (now, clean_id),
                )
                raise MediaHandoffError(409, 'handoff-expired')
            self._conn.execute(
                """
                UPDATE media_handoffs
                SET status = 'user_confirmed', confirmed_at = COALESCE(confirmed_at, ?), updated_at = ?
                WHERE handoff_id = ?
                """,
                (now, now, clean_id),
            )
            updated = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (clean_id,)).fetchone()
            return self._to_handoff(updated, self._load_slots_locked(clean_id), now=now)

    def get_by_public_token(self, token: str) -> Optional[MediaHandoffRecord]:
        clean = validate_handoff_token(token)
        tok_hash = hash_handoff_secret(clean)
        now = int(time.time())
        with self._read_tx():
            row = self._conn.execute(
                'SELECT * FROM media_handoffs WHERE token_sha256 = ?',
                (tok_hash,),
            ).fetchone()
            if row is None:
                return None
            if self._conn.execute(
                'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = ? AND session_id = ?',
                (str(row['tenant_id']), str(row['session_id'])),
            ).fetchone() is not None:
                return None
            return self._to_handoff(row, self._load_slots_locked(str(row['handoff_id'])), now=now)

    def prepare_by_public_token(self, token: str) -> Tuple[MediaHandoffRecord, List[Dict[str, Any]]]:
        clean = validate_handoff_token(token)
        tok_hash = hash_handoff_secret(clean)
        now = int(time.time())
        with self._write_tx():
            row = self._conn.execute(
                'SELECT * FROM media_handoffs WHERE token_sha256 = ?',
                (tok_hash,),
            ).fetchone()
            if row is None:
                raise MediaHandoffError(404, 'handoff-not-found')
            tid = str(row['tenant_id'])
            sid = str(row['session_id'])
            hid = str(row['handoff_id'])
            self._assert_not_erased(tid, sid)
            status = str(row['status'])
            if status == 'revoked':
                raise MediaHandoffError(403, 'handoff-revoked')
            expires_at = int(row['expires_at'])
            if now >= expires_at or status == 'expired':
                self._conn.execute(
                    "UPDATE media_handoffs SET status = 'expired', updated_at = ? WHERE handoff_id = ?",
                    (now, hid),
                )
                raise MediaHandoffError(410, 'handoff-expired')
            prep_cnt = int(row['prepare_count'])
            max_prep = int(row['max_prepares'])
            if prep_cnt >= max_prep:
                raise MediaHandoffError(429, 'handoff-prepare-budget-exhausted')

            new_gen = prep_cnt + 1
            new_status = 'user_confirmed' if status == 'user_confirmed' else 'launch_requested'
            self._conn.execute(
                """
                UPDATE media_handoffs
                SET status = ?, prepare_count = ?, updated_at = ?
                WHERE handoff_id = ?
                """,
                (new_status, new_gen, now, hid),
            )
            # Supersede all prior caps so at most 1 active generation exists; parent slot fetch counts stay untouched
            self._conn.execute('UPDATE media_handoff_caps SET revoked = 1 WHERE handoff_id = ?', (hid,))

            cap_expires_at = min(expires_at, now + MEDIA_CAP_MAX_TTL_SECONDS)
            slots = self._load_slots_locked(hid)
            prepared_media: List[Dict[str, Any]] = []
            for slot in slots:
                raw_cap = generate_media_cap()
                cap_hash = hash_handoff_secret(raw_cap)
                self._conn.execute(
                    """
                    INSERT INTO media_handoff_caps (
                        cap_sha256, handoff_id, slot_index, filename, generation, revoked, created_at, expires_at
                    ) VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (cap_hash, hid, slot.slot_index, slot.filename, new_gen, now, cap_expires_at),
                )
                prepared_media.append(
                    {
                        'slot_index': slot.slot_index,
                        'filename': slot.filename,
                        'media_type': slot.media_type,
                        'byte_length': slot.byte_length,
                        'cap': raw_cap,
                        'path': f'/api/handoff/media/{raw_cap}/{slot.filename}',
                        'expires_at': cap_expires_at,
                        'remaining_fetches': max(0, slot.max_fetches - slot.fetch_count),
                    }
                )
            updated = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (hid,)).fetchone()
            return self._to_handoff(updated, slots, now=now), prepared_media

    def peek_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
        clean_cap = validate_media_cap(cap_token)
        clean_fname = validate_media_filename(filename)
        cap_hash = hash_handoff_secret(clean_cap)
        now = int(time.time())
        with self._read_tx():
            cap_row = self._conn.execute(
                'SELECT * FROM media_handoff_caps WHERE cap_sha256 = ?',
                (cap_hash,),
            ).fetchone()
            if cap_row is None or str(cap_row['filename']) != clean_fname:
                raise MediaHandoffError(404, 'handoff-media-not-found')
            if bool(cap_row['revoked']):
                raise MediaHandoffError(403, 'handoff-media-cap-revoked')
            if now >= int(cap_row['expires_at']):
                raise MediaHandoffError(410, 'handoff-media-cap-expired')
            hid = str(cap_row['handoff_id'])
            slot_idx = int(cap_row['slot_index'])
            h_row = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (hid,)).fetchone()
            if h_row is None:
                raise MediaHandoffError(404, 'handoff-not-found')
            self._assert_not_erased(str(h_row['tenant_id']), str(h_row['session_id']))
            if str(h_row['status']) == 'revoked':
                raise MediaHandoffError(403, 'handoff-revoked')
            if now >= int(h_row['expires_at']) or str(h_row['status']) == 'expired':
                raise MediaHandoffError(410, 'handoff-expired')
            s_row = self._conn.execute(
                'SELECT * FROM media_handoff_slots WHERE handoff_id = ? AND slot_index = ?',
                (hid, slot_idx),
            ).fetchone()
            if s_row is None:
                raise MediaHandoffError(404, 'handoff-media-not-found')
            return self._to_handoff(h_row, self._load_slots_locked(hid), now=now), self._to_slot(s_row)

    def resolve_and_debit_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
        debit_bytes: int,
        is_head: bool,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
        clean_cap = validate_media_cap(cap_token)
        clean_fname = validate_media_filename(filename)
        cap_hash = hash_handoff_secret(clean_cap)
        now = int(time.time())
        with self._write_tx():
            cap_row = self._conn.execute(
                'SELECT * FROM media_handoff_caps WHERE cap_sha256 = ?',
                (cap_hash,),
            ).fetchone()
            if cap_row is None:
                raise MediaHandoffError(404, 'handoff-media-not-found')
            if str(cap_row['filename']) != clean_fname:
                raise MediaHandoffError(404, 'handoff-media-not-found')
            if bool(cap_row['revoked']):
                raise MediaHandoffError(403, 'handoff-media-cap-revoked')
            if now >= int(cap_row['expires_at']):
                raise MediaHandoffError(410, 'handoff-media-cap-expired')

            hid = str(cap_row['handoff_id'])
            slot_idx = int(cap_row['slot_index'])
            h_row = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (hid,)).fetchone()
            if h_row is None:
                raise MediaHandoffError(404, 'handoff-not-found')
            self._assert_not_erased(str(h_row['tenant_id']), str(h_row['session_id']))
            if str(h_row['status']) == 'revoked':
                raise MediaHandoffError(403, 'handoff-revoked')
            if now >= int(h_row['expires_at']) or str(h_row['status']) == 'expired':
                raise MediaHandoffError(410, 'handoff-expired')

            s_row = self._conn.execute(
                'SELECT * FROM media_handoff_slots WHERE handoff_id = ? AND slot_index = ?',
                (hid, slot_idx),
            ).fetchone()
            if s_row is None:
                raise MediaHandoffError(404, 'handoff-media-not-found')

            if not is_head:
                cur_fetches = int(s_row['fetch_count'])
                max_fetches = int(s_row['max_fetches'])
                if cur_fetches >= max_fetches:
                    raise MediaHandoffError(429, 'handoff-slot-fetch-budget-exhausted')
                # Debit at least source byte_length for full-file read cost or requested slice
                charge = max(1, int(debit_bytes))
                cur_egress = int(h_row['total_egress_bytes'])
                max_egress = int(h_row['max_total_egress_bytes'])
                if cur_egress + charge > max_egress:
                    raise MediaHandoffError(429, 'handoff-egress-budget-exhausted')
                self._conn.execute(
                    'UPDATE media_handoff_slots SET fetch_count = fetch_count + 1 WHERE handoff_id = ? AND slot_index = ?',
                    (hid, slot_idx),
                )
                self._conn.execute(
                    'UPDATE media_handoffs SET total_egress_bytes = total_egress_bytes + ?, updated_at = ? WHERE handoff_id = ?',
                    (charge, now, hid),
                )
                h_row = self._conn.execute('SELECT * FROM media_handoffs WHERE handoff_id = ?', (hid,)).fetchone()
                s_row = self._conn.execute(
                    'SELECT * FROM media_handoff_slots WHERE handoff_id = ? AND slot_index = ?',
                    (hid, slot_idx),
                ).fetchone()

            slots = self._load_slots_locked(hid)
            return self._to_handoff(h_row, slots, now=now), self._to_slot(s_row)

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> HandoffErasureReport:
        now = int(time.time())
        clean_reason = str(reason or 'session-erased').strip()[:256]
        barrier_written = False
        purged_handoffs = 0
        purged_slots = 0
        purged_caps = 0
        try:
            with self._lock:
                # Pre-check BEFORE any DELETE so a disabled `secure_delete` or non-WAL disk DB
                # never deletes rows into unzeroed freed pages (preventing false-positive retry).
                sd_pre = self._conn.execute('PRAGMA secure_delete').fetchone()
                if sd_pre is None or int(sd_pre[0]) != 1:
                    return HandoffErasureReport(
                        ok=False,
                        barrier_written=False,
                        purged_handoffs=0,
                        purged_slots=0,
                        purged_caps=0,
                        error='secure-delete-disabled',
                    )
                jm_pre_row = self._conn.execute('PRAGMA journal_mode').fetchone()
                jm_pre = str(jm_pre_row[0]).lower() if jm_pre_row is not None else ''
                is_memory_db = str(self._path) == ':memory:'
                if not is_memory_db and jm_pre != 'wal':
                    return HandoffErasureReport(
                        ok=False,
                        barrier_written=False,
                        purged_handoffs=0,
                        purged_slots=0,
                        purged_caps=0,
                        error='wal-mode-required',
                    )
                with self._write_tx():
                    self._conn.execute(
                        """
                        INSERT INTO handoff_erased_sessions (tenant_id, session_id, erased_at, reason)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT (tenant_id, session_id) DO UPDATE SET erased_at = excluded.erased_at, reason = excluded.reason
                        """,
                        (tenant_id, session_id, now, clean_reason),
                    )
                    hids = [
                        str(r['handoff_id'])
                        for r in self._conn.execute(
                            'SELECT handoff_id FROM media_handoffs WHERE tenant_id = ? AND session_id = ?',
                            (tenant_id, session_id),
                        ).fetchall()
                    ]
                    if hids:
                        placeholders = ','.join('?' for _ in hids)
                        purged_caps = max(
                            0,
                            int(
                                self._conn.execute(
                                    f'DELETE FROM media_handoff_caps WHERE handoff_id IN ({placeholders})',
                                    tuple(hids),
                                ).rowcount
                            ),
                        )
                        purged_slots = max(
                            0,
                            int(
                                self._conn.execute(
                                    f'DELETE FROM media_handoff_slots WHERE handoff_id IN ({placeholders})',
                                    tuple(hids),
                                ).rowcount
                            ),
                        )
                    h_cur = self._conn.execute(
                        'DELETE FROM media_handoffs WHERE tenant_id = ? AND session_id = ?',
                        (tenant_id, session_id),
                    )
                    purged_handoffs = max(0, int(h_cur.rowcount))
                barrier_written = True
                # Post-check: verify `secure_delete` remained ON and flush/truncate SQLite WAL frames.
                sd_post = self._conn.execute('PRAGMA secure_delete').fetchone()
                if sd_post is None or int(sd_post[0]) != 1:
                    return HandoffErasureReport(
                        ok=False,
                        barrier_written=True,
                        purged_handoffs=purged_handoffs,
                        purged_slots=purged_slots,
                        purged_caps=purged_caps,
                        error='secure-delete-disabled',
                    )
                if jm_pre == 'wal':
                    chk = self._conn.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
                    if (
                        chk is None
                        or len(chk) != 3
                        or int(chk[0]) != 0
                        or int(chk[1]) < 0
                        or int(chk[2]) < 0
                        or int(chk[2]) < int(chk[1])
                    ):
                        return HandoffErasureReport(
                            ok=False,
                            barrier_written=True,
                            purged_handoffs=purged_handoffs,
                            purged_slots=purged_slots,
                            purged_caps=purged_caps,
                            error='wal-checkpoint-busy',
                        )
            return HandoffErasureReport(
                ok=True,
                barrier_written=True,
                purged_handoffs=purged_handoffs,
                purged_slots=purged_slots,
                purged_caps=purged_caps,
            )
        except Exception as exc:
            return HandoffErasureReport(
                ok=False,
                barrier_written=barrier_written,
                purged_handoffs=purged_handoffs if barrier_written else 0,
                purged_slots=purged_slots if barrier_written else 0,
                purged_caps=purged_caps if barrier_written else 0,
                error=f'store-error:{type(exc).__name__}',
            )


class PostgresMediaHandoffStore:
    """PostgreSQL 18 multi-replica implementation of `MediaHandoffStorePort` (optional `asyncpg`).

    Uses Veronica's shared `PostgresRuntimeLoop.acquire_pool(..., profile='runtime')`,
    `handle.get_pool()`, and `runtime_loop.run(...)`. Enforces a strict total lock ordering across
    all mutating transactions to prevent deadlocks:
      1. `handoff_tenant` (create quota only)
      2. `handoff_session` (`tenant_id, session_id`)
      3. `handoff_id` (`handoff_id`)
      4. Row locks: `media_handoffs` -> `media_handoff_slots` -> `media_handoff_caps`
    """

    def __init__(
        self,
        dsn: str,
        *,
        pool_handle: Optional[PostgresPoolHandle] = None,
        pool_factory: Optional[Any] = None,
        command_timeout: float = 30.0,
    ) -> None:
        self._dsn = str(dsn).strip()
        if not self._dsn:
            raise ValueError('media-handoff-postgres-invalid-dsn')
        self._command_timeout = max(1.0, float(command_timeout))
        self._runtime_loop = get_postgres_runtime_loop()
        self._owns_pool = pool_handle is None
        self._pool_handle: Optional[PostgresPoolHandle] = (
            pool_handle
            if pool_handle is not None
            else self._runtime_loop.acquire_pool(
                self._dsn,
                profile='runtime',
                command_timeout=self._command_timeout,
                pool_factory=pool_factory,
            )
        )
        self._closed = False
        self._close_lock = threading.Lock()
        self._schema_ready = False
        self._schema_async_lock: Optional[asyncio.Lock] = None

    def _run(self, coro: Any) -> Any:
        if self._closed or self._pool_handle is None:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('media-handoff-store-closed')
        return self._runtime_loop.run(coro, timeout=self._command_timeout)

    async def _acquire_pool(self) -> Any:
        handle = self._pool_handle
        if handle is None:
            raise RuntimeError('media-handoff-store-closed')
        return await handle.get_pool()

    async def _ensure_schema(self, conn: Any) -> None:
        if self._schema_ready:
            return
        if self._schema_async_lock is None:
            self._schema_async_lock = asyncio.Lock()
        async with self._schema_async_lock:
            if self._schema_ready:
                return
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_schema', 'ddl'))
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS handoff_erased_sessions (
                        tenant_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        erased_at BIGINT NOT NULL,
                        reason TEXT NOT NULL DEFAULT '',
                        PRIMARY KEY (tenant_id, session_id)
                    );
                    CREATE TABLE IF NOT EXISTS media_handoffs (
                        handoff_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        owner_principal_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        app_id TEXT,
                        token_sha256 TEXT NOT NULL UNIQUE,
                        title TEXT NOT NULL,
                        plain_text TEXT NOT NULL,
                        status TEXT NOT NULL,
                        prepare_count INTEGER NOT NULL DEFAULT 0,
                        max_prepares INTEGER NOT NULL,
                        total_egress_bytes BIGINT NOT NULL DEFAULT 0,
                        max_total_egress_bytes BIGINT NOT NULL,
                        total_source_bytes BIGINT NOT NULL,
                        ttl_seconds INTEGER NOT NULL,
                        created_at BIGINT NOT NULL,
                        updated_at BIGINT NOT NULL,
                        expires_at BIGINT NOT NULL,
                        revoked_at BIGINT,
                        revoked_reason TEXT NOT NULL DEFAULT '',
                        confirmed_at BIGINT
                    );
                    CREATE TABLE IF NOT EXISTS media_handoff_slots (
                        handoff_id TEXT NOT NULL REFERENCES media_handoffs (handoff_id) ON DELETE CASCADE,
                        slot_index INTEGER NOT NULL,
                        filename TEXT NOT NULL,
                        revision_id TEXT NOT NULL,
                        entry_id TEXT NOT NULL,
                        sha256 TEXT NOT NULL,
                        media_type TEXT NOT NULL,
                        representation TEXT NOT NULL,
                        byte_length BIGINT NOT NULL,
                        fetch_count INTEGER NOT NULL DEFAULT 0,
                        max_fetches INTEGER NOT NULL,
                        PRIMARY KEY (handoff_id, slot_index)
                    );
                    CREATE TABLE IF NOT EXISTS media_handoff_caps (
                        cap_sha256 TEXT PRIMARY KEY,
                        handoff_id TEXT NOT NULL REFERENCES media_handoffs (handoff_id) ON DELETE CASCADE,
                        slot_index INTEGER NOT NULL,
                        filename TEXT NOT NULL,
                        generation INTEGER NOT NULL,
                        revoked BOOLEAN NOT NULL DEFAULT FALSE,
                        created_at BIGINT NOT NULL,
                        expires_at BIGINT NOT NULL
                    );
                    """
                )
            self._schema_ready = True

    def close(self) -> None:
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
            handle = self._pool_handle if self._owns_pool else None
            self._pool_handle = None
        if handle is not None:
            handle.close()

    def count_active_for_tenant(self, *, tenant_id: str) -> int:
        now = int(time.time())

        async def _op() -> int:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                return int(
                    await conn.fetchval(
                        """
                        SELECT COUNT(*) FROM media_handoffs
                        WHERE tenant_id = $1 AND status IN ('handoff_issued', 'launch_requested', 'user_confirmed')
                          AND expires_at > $2
                        """,
                        tenant_id,
                        now,
                    )
                )

        return self._run(_op())

    async def _load_slots_pg(self, conn: Any, handoff_id: str) -> Tuple[MediaHandoffSlotRecord, ...]:
        rows = await conn.fetch(
            'SELECT * FROM media_handoff_slots WHERE handoff_id = $1 ORDER BY slot_index ASC',
            handoff_id,
        )
        return tuple(SqliteMediaHandoffStore._to_slot(r) for r in rows)

    def create_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        app_id: Optional[str],
        title: str,
        plain_text: str,
        ttl_seconds: int,
        max_active_for_tenant: int,
        slots: Sequence[Dict[str, Any]],
    ) -> Tuple[MediaHandoffRecord, str]:
        now = int(time.time())
        quota = min(MAX_ACTIVE_HANDOFFS_PER_TENANT, max(1, int(max_active_for_tenant)))
        total_source_bytes = sum(int(s['byte_length']) for s in slots)
        max_egress = min(MAX_TOTAL_EGRESS_CAP_BYTES, max(total_source_bytes, total_source_bytes * MAX_SLOT_FETCHES))
        hid = generate_handoff_id()
        raw_token = generate_handoff_token()
        token_hash = hash_handoff_secret(raw_token)
        expires_at = now + int(ttl_seconds)

        async def _op() -> Tuple[MediaHandoffRecord, str]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_tenant', tenant_id))
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tenant_id, session_id))
                    if await conn.fetchrow(
                        'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id,
                        session_id,
                    ):
                        raise MediaHandoffError(410, 'handoff-session-erased')
                    active_cnt = int(
                        await conn.fetchval(
                            """
                            SELECT COUNT(*) FROM media_handoffs
                            WHERE tenant_id = $1 AND status IN ('handoff_issued', 'launch_requested', 'user_confirmed')
                              AND expires_at > $2
                            """,
                            tenant_id,
                            now,
                        )
                    )
                    if active_cnt >= quota:
                        raise MediaHandoffError(403, 'handoff-active-quota-exceeded')
                    h_row = await conn.fetchrow(
                        """
                        INSERT INTO media_handoffs (
                            handoff_id, tenant_id, owner_principal_id, session_id, app_id,
                            token_sha256, title, plain_text, status,
                            prepare_count, max_prepares, total_egress_bytes, max_total_egress_bytes,
                            total_source_bytes, ttl_seconds, created_at, updated_at, expires_at,
                            revoked_at, revoked_reason, confirmed_at
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,'handoff_issued',0,$9,0,$10,$11,$12,$13,$14,$15,NULL,'',NULL)
                        RETURNING *
                        """,
                        hid, tenant_id, owner_principal_id, session_id, app_id,
                        token_hash, title, plain_text, MAX_PREPARES_PER_HANDOFF,
                        max_egress, total_source_bytes, int(ttl_seconds), now, now, expires_at,
                    )
                    for slot in slots:
                        await conn.execute(
                            """
                            INSERT INTO media_handoff_slots (
                                handoff_id, slot_index, filename, revision_id, entry_id,
                                sha256, media_type, representation, byte_length, fetch_count, max_fetches
                            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,0,$10)
                            """,
                            hid, int(slot['slot_index']), str(slot['filename']), str(slot['revision_id']),
                            str(slot['entry_id']), str(slot['sha256']), str(slot['media_type']),
                            str(slot['representation']), int(slot['byte_length']), MAX_SLOT_FETCHES,
                        )
                    slot_recs = await self._load_slots_pg(conn, hid)
                    return SqliteMediaHandoffStore._to_handoff(h_row, slot_recs, now=now), raw_token

        return self._run(_op())

    def list_handoffs(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
    ) -> List[MediaHandoffRecord]:
        now = int(time.time())

        async def _op() -> List[MediaHandoffRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                if await conn.fetchrow(
                    'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id,
                    session_id,
                ):
                    raise MediaHandoffError(410, 'handoff-session-erased')
                rows = await conn.fetch(
                    """
                    SELECT * FROM media_handoffs
                    WHERE tenant_id = $1 AND owner_principal_id = $2 AND session_id = $3
                    ORDER BY created_at DESC, handoff_id ASC
                    """,
                    tenant_id, owner_principal_id, session_id,
                )
                out = []
                for r in rows:
                    out.append(SqliteMediaHandoffStore._to_handoff(r, await self._load_slots_pg(conn, str(r['handoff_id'])), now=now))
                return out

        return self._run(_op())

    def revoke_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
        reason: str = 'user-revoked',
    ) -> MediaHandoffRecord:
        clean_id = validate_handoff_id(handoff_id)
        now = int(time.time())
        clean_reason = str(reason or 'user-revoked').strip()[:256]

        async def _op() -> MediaHandoffRecord:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tenant_id, session_id))
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_id', clean_id))
                    if await conn.fetchrow(
                        'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id, session_id,
                    ):
                        raise MediaHandoffError(410, 'handoff-session-erased')
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM media_handoffs
                        WHERE handoff_id = $1 AND tenant_id = $2 AND owner_principal_id = $3 AND session_id = $4
                        FOR UPDATE
                        """,
                        clean_id, tenant_id, owner_principal_id, session_id,
                    )
                    if row is None:
                        raise MediaHandoffError(404, 'handoff-not-found')
                    updated = await conn.fetchrow(
                        """
                        UPDATE media_handoffs
                        SET status = 'revoked', revoked_at = COALESCE(revoked_at, $1),
                            revoked_reason = $2, updated_at = $3
                        WHERE handoff_id = $4
                        RETURNING *
                        """,
                        now, clean_reason, now, clean_id,
                    )
                    await conn.execute('UPDATE media_handoff_caps SET revoked = TRUE WHERE handoff_id = $1', clean_id)
                    return SqliteMediaHandoffStore._to_handoff(updated, await self._load_slots_pg(conn, clean_id), now=now)

        return self._run(_op())

    def confirm_handoff(
        self,
        *,
        tenant_id: str,
        owner_principal_id: str,
        session_id: str,
        handoff_id: str,
    ) -> MediaHandoffRecord:
        clean_id = validate_handoff_id(handoff_id)
        now = int(time.time())

        async def _op() -> MediaHandoffRecord:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tenant_id, session_id))
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_id', clean_id))
                    if await conn.fetchrow(
                        'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id, session_id,
                    ):
                        raise MediaHandoffError(410, 'handoff-session-erased')
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM media_handoffs
                        WHERE handoff_id = $1 AND tenant_id = $2 AND owner_principal_id = $3 AND session_id = $4
                        FOR UPDATE
                        """,
                        clean_id, tenant_id, owner_principal_id, session_id,
                    )
                    if row is None:
                        raise MediaHandoffError(404, 'handoff-not-found')
                    if str(row['status']) == 'revoked':
                        raise MediaHandoffError(409, 'handoff-revoked')
                    if now >= int(row['expires_at']):
                        await conn.execute("UPDATE media_handoffs SET status = 'expired', updated_at = $1 WHERE handoff_id = $2", now, clean_id)
                        raise MediaHandoffError(409, 'handoff-expired')
                    updated = await conn.fetchrow(
                        """
                        UPDATE media_handoffs
                        SET status = 'user_confirmed', confirmed_at = COALESCE(confirmed_at, $1), updated_at = $2
                        WHERE handoff_id = $3
                        RETURNING *
                        """,
                        now, now, clean_id,
                    )
                    return SqliteMediaHandoffStore._to_handoff(updated, await self._load_slots_pg(conn, clean_id), now=now)

        return self._run(_op())

    def get_by_public_token(self, token: str) -> Optional[MediaHandoffRecord]:
        clean = validate_handoff_token(token)
        tok_hash = hash_handoff_secret(clean)
        now = int(time.time())

        async def _op() -> Optional[MediaHandoffRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                row = await conn.fetchrow('SELECT * FROM media_handoffs WHERE token_sha256 = $1', tok_hash)
                if row is None:
                    return None
                if await conn.fetchrow(
                    'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                    str(row['tenant_id']), str(row['session_id']),
                ):
                    return None
                return SqliteMediaHandoffStore._to_handoff(row, await self._load_slots_pg(conn, str(row['handoff_id'])), now=now)

        return self._run(_op())

    def prepare_by_public_token(self, token: str) -> Tuple[MediaHandoffRecord, List[Dict[str, Any]]]:
        clean = validate_handoff_token(token)
        tok_hash = hash_handoff_secret(clean)
        now = int(time.time())

        async def _op() -> Tuple[MediaHandoffRecord, List[Dict[str, Any]]]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    # Non-locking identity resolution first, then acquire canonical advisory locks:
                    # handoff_session -> handoff_id -> FOR UPDATE media_handoffs
                    meta_row = await conn.fetchrow(
                        'SELECT handoff_id, tenant_id, session_id FROM media_handoffs WHERE token_sha256 = $1',
                        tok_hash,
                    )
                    if meta_row is None:
                        raise MediaHandoffError(404, 'handoff-not-found')
                    tid, sid, hid = str(meta_row['tenant_id']), str(meta_row['session_id']), str(meta_row['handoff_id'])
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tid, sid))
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_id', hid))
                    row = await conn.fetchrow('SELECT * FROM media_handoffs WHERE handoff_id = $1 FOR UPDATE', hid)
                    if row is None:
                        raise MediaHandoffError(404, 'handoff-not-found')
                    if await conn.fetchrow(
                        'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tid, sid,
                    ):
                        raise MediaHandoffError(410, 'handoff-session-erased')
                    status = str(row['status'])
                    if status == 'revoked':
                        raise MediaHandoffError(403, 'handoff-revoked')
                    expires_at = int(row['expires_at'])
                    if now >= expires_at or status == 'expired':
                        await conn.execute("UPDATE media_handoffs SET status = 'expired', updated_at = $1 WHERE handoff_id = $2", now, hid)
                        raise MediaHandoffError(410, 'handoff-expired')
                    prep_cnt = int(row['prepare_count'])
                    if prep_cnt >= int(row['max_prepares']):
                        raise MediaHandoffError(429, 'handoff-prepare-budget-exhausted')
                    new_gen = prep_cnt + 1
                    new_status = 'user_confirmed' if status == 'user_confirmed' else 'launch_requested'
                    updated = await conn.fetchrow(
                        'UPDATE media_handoffs SET status = $1, prepare_count = $2, updated_at = $3 WHERE handoff_id = $4 RETURNING *',
                        new_status, new_gen, now, hid,
                    )
                    await conn.execute('UPDATE media_handoff_caps SET revoked = TRUE WHERE handoff_id = $1', hid)
                    cap_expires_at = min(expires_at, now + MEDIA_CAP_MAX_TTL_SECONDS)
                    slots = await self._load_slots_pg(conn, hid)
                    prepared_media: List[Dict[str, Any]] = []
                    for slot in slots:
                        raw_cap = generate_media_cap()
                        await conn.execute(
                            """
                            INSERT INTO media_handoff_caps (
                                cap_sha256, handoff_id, slot_index, filename, generation, revoked, created_at, expires_at
                            ) VALUES ($1,$2,$3,$4,$5,FALSE,$6,$7)
                            """,
                            hash_handoff_secret(raw_cap), hid, slot.slot_index, slot.filename, new_gen, now, cap_expires_at,
                        )
                        prepared_media.append(
                            {
                                'slot_index': slot.slot_index,
                                'filename': slot.filename,
                                'media_type': slot.media_type,
                                'byte_length': slot.byte_length,
                                'cap': raw_cap,
                                'path': f'/api/handoff/media/{raw_cap}/{slot.filename}',
                                'expires_at': cap_expires_at,
                                'remaining_fetches': max(0, slot.max_fetches - slot.fetch_count),
                            }
                        )
                    return SqliteMediaHandoffStore._to_handoff(updated, slots, now=now), prepared_media

        return self._run(_op())

    def peek_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
        clean_cap = validate_media_cap(cap_token)
        clean_fname = validate_media_filename(filename)
        cap_hash = hash_handoff_secret(clean_cap)
        now = int(time.time())

        async def _op() -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                cap_row = await conn.fetchrow('SELECT * FROM media_handoff_caps WHERE cap_sha256 = $1', cap_hash)
                if cap_row is None or str(cap_row['filename']) != clean_fname:
                    raise MediaHandoffError(404, 'handoff-media-not-found')
                if bool(cap_row['revoked']):
                    raise MediaHandoffError(403, 'handoff-media-cap-revoked')
                if now >= int(cap_row['expires_at']):
                    raise MediaHandoffError(410, 'handoff-media-cap-expired')
                hid = str(cap_row['handoff_id'])
                slot_idx = int(cap_row['slot_index'])
                h_row = await conn.fetchrow('SELECT * FROM media_handoffs WHERE handoff_id = $1', hid)
                if h_row is None:
                    raise MediaHandoffError(404, 'handoff-not-found')
                if await conn.fetchrow(
                    'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                    str(h_row['tenant_id']), str(h_row['session_id']),
                ):
                    raise MediaHandoffError(410, 'handoff-session-erased')
                if str(h_row['status']) == 'revoked':
                    raise MediaHandoffError(403, 'handoff-revoked')
                if now >= int(h_row['expires_at']) or str(h_row['status']) == 'expired':
                    raise MediaHandoffError(410, 'handoff-expired')
                s_row = await conn.fetchrow(
                    'SELECT * FROM media_handoff_slots WHERE handoff_id = $1 AND slot_index = $2',
                    hid, slot_idx,
                )
                if s_row is None:
                    raise MediaHandoffError(404, 'handoff-media-not-found')
                return SqliteMediaHandoffStore._to_handoff(h_row, await self._load_slots_pg(conn, hid), now=now), SqliteMediaHandoffStore._to_slot(s_row)

        return self._run(_op())

    def resolve_and_debit_media_cap(
        self,
        *,
        cap_token: str,
        filename: str,
        debit_bytes: int,
        is_head: bool,
    ) -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
        clean_cap = validate_media_cap(cap_token)
        clean_fname = validate_media_filename(filename)
        cap_hash = hash_handoff_secret(clean_cap)
        now = int(time.time())

        async def _op() -> Tuple[MediaHandoffRecord, MediaHandoffSlotRecord]:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    # Non-locking lookup of parent handoff/session first so locks are ALWAYS acquired
                    # in canonical order: handoff_session -> handoff_id -> media_handoffs -> slots -> caps.
                    cap_meta = await conn.fetchrow(
                        """
                        SELECT c.handoff_id, c.slot_index, h.tenant_id, h.session_id
                        FROM media_handoff_caps c
                        JOIN media_handoffs h ON h.handoff_id = c.handoff_id
                        WHERE c.cap_sha256 = $1
                        """,
                        cap_hash,
                    )
                    if cap_meta is None:
                        raise MediaHandoffError(404, 'handoff-media-not-found')
                    hid = str(cap_meta['handoff_id'])
                    slot_idx = int(cap_meta['slot_index'])
                    tid = str(cap_meta['tenant_id'])
                    sid = str(cap_meta['session_id'])
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tid, sid))
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_id', hid))
                    if await conn.fetchrow(
                        'SELECT 1 FROM handoff_erased_sessions WHERE tenant_id = $1 AND session_id = $2',
                        tid, sid,
                    ):
                        raise MediaHandoffError(410, 'handoff-session-erased')
                    h_row = await conn.fetchrow('SELECT * FROM media_handoffs WHERE handoff_id = $1 FOR UPDATE', hid)
                    if h_row is None:
                        raise MediaHandoffError(404, 'handoff-not-found')
                    if str(h_row['status']) == 'revoked':
                        raise MediaHandoffError(403, 'handoff-revoked')
                    if now >= int(h_row['expires_at']) or str(h_row['status']) == 'expired':
                        raise MediaHandoffError(410, 'handoff-expired')
                    s_row = await conn.fetchrow(
                        'SELECT * FROM media_handoff_slots WHERE handoff_id = $1 AND slot_index = $2 FOR UPDATE',
                        hid, slot_idx,
                    )
                    if s_row is None:
                        raise MediaHandoffError(404, 'handoff-media-not-found')
                    cap_row = await conn.fetchrow('SELECT * FROM media_handoff_caps WHERE cap_sha256 = $1 FOR UPDATE', cap_hash)
                    if cap_row is None or str(cap_row['filename']) != clean_fname:
                        raise MediaHandoffError(404, 'handoff-media-not-found')
                    if bool(cap_row['revoked']):
                        raise MediaHandoffError(403, 'handoff-media-cap-revoked')
                    if now >= int(cap_row['expires_at']):
                        raise MediaHandoffError(410, 'handoff-media-cap-expired')
                    if not is_head:
                        if int(s_row['fetch_count']) >= int(s_row['max_fetches']):
                            raise MediaHandoffError(429, 'handoff-slot-fetch-budget-exhausted')
                        charge = max(1, int(debit_bytes))
                        if int(h_row['total_egress_bytes']) + charge > int(h_row['max_total_egress_bytes']):
                            raise MediaHandoffError(429, 'handoff-egress-budget-exhausted')
                        s_row = await conn.fetchrow(
                            'UPDATE media_handoff_slots SET fetch_count = fetch_count + 1 WHERE handoff_id = $1 AND slot_index = $2 RETURNING *',
                            hid, slot_idx,
                        )
                        h_row = await conn.fetchrow(
                            'UPDATE media_handoffs SET total_egress_bytes = total_egress_bytes + $1, updated_at = $2 WHERE handoff_id = $3 RETURNING *',
                            charge, now, hid,
                        )
                    slots = await self._load_slots_pg(conn, hid)
                    return SqliteMediaHandoffStore._to_handoff(h_row, slots, now=now), SqliteMediaHandoffStore._to_slot(s_row)

        return self._run(_op())

    def erase_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'session-erased',
    ) -> HandoffErasureReport:
        now = int(time.time())
        clean_reason = str(reason or 'session-erased').strip()[:256]

        async def _op() -> HandoffErasureReport:
            pool = await self._acquire_pool()
            async with pool.acquire() as conn:
                await self._ensure_schema(conn)
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_session', tenant_id, session_id))
                    await conn.execute(
                        """
                        INSERT INTO handoff_erased_sessions (tenant_id, session_id, erased_at, reason)
                        VALUES ($1,$2,$3,$4)
                        ON CONFLICT (tenant_id, session_id) DO UPDATE SET erased_at = EXCLUDED.erased_at, reason = EXCLUDED.reason
                        """,
                        tenant_id, session_id, now, clean_reason,
                    )
                    hids = [
                        str(r['handoff_id'])
                        for r in await conn.fetch(
                            'SELECT handoff_id FROM media_handoffs WHERE tenant_id = $1 AND session_id = $2 ORDER BY handoff_id ASC',
                            tenant_id, session_id,
                        )
                    ]
                    purged_caps = 0
                    purged_slots = 0
                    if hids:
                        # Strict canonical lock order: handoff_session -> handoff_id (asc) -> media_handoffs -> slots -> caps
                        for hid in hids:
                            await conn.execute('SELECT pg_advisory_xact_lock($1)', _pg_lock_key('handoff_id', hid))
                        await conn.fetch(
                            'SELECT handoff_id FROM media_handoffs WHERE handoff_id = ANY($1::text[]) ORDER BY handoff_id ASC FOR UPDATE',
                            hids,
                        )
                        await conn.fetch(
                            'SELECT handoff_id, slot_index FROM media_handoff_slots WHERE handoff_id = ANY($1::text[]) ORDER BY handoff_id ASC, slot_index ASC FOR UPDATE',
                            hids,
                        )
                        await conn.fetch(
                            'SELECT cap_sha256 FROM media_handoff_caps WHERE handoff_id = ANY($1::text[]) ORDER BY cap_sha256 ASC FOR UPDATE',
                            hids,
                        )
                        c_res = await conn.execute('DELETE FROM media_handoff_caps WHERE handoff_id = ANY($1::text[])', hids)
                        s_res = await conn.execute('DELETE FROM media_handoff_slots WHERE handoff_id = ANY($1::text[])', hids)
                        purged_caps = max(0, int(str(c_res).split()[-1]))
                        purged_slots = max(0, int(str(s_res).split()[-1]))
                    h_res = await conn.execute(
                        'DELETE FROM media_handoffs WHERE tenant_id = $1 AND session_id = $2',
                        tenant_id, session_id,
                    )
                    return HandoffErasureReport(
                        ok=True,
                        barrier_written=True,
                        purged_handoffs=max(0, int(str(h_res).split()[-1])),
                        purged_slots=purged_slots,
                        purged_caps=purged_caps,
                    )

        try:
            return self._run(_op())
        except Exception as exc:
            return HandoffErasureReport(
                ok=False,
                barrier_written=False,
                purged_handoffs=0,
                purged_slots=0,
                purged_caps=0,
                error=f'store-error:{type(exc).__name__}',
            )
