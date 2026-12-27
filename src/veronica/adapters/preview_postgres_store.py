"""Shared PostgreSQL preview state adapter over lazy Apache-2.0 `asyncpg`.

Provides multi-replica persistence parity for the Veronica Dedicated Preview Service:
  - Tenant/app preview policies & external storage connection governance (`preview_policies`,
    `storage_connections`, `preview_audit_events`)
  - BP03R2 per-session generation keys & durable erasure obligations (`session_generations`,
    `generation_keys`, `erasure_obligations`)
  - Encrypted chunked object manifests, scoped derived cache & jobs (`chunked_objects`,
    `derived_cache`, `preview_jobs`)
  - Encrypted descriptors, monotonic source versions, edit idempotency & cross-replica Range
    stream leases (`preview_descriptors`, `source_versions`, `edit_idempotency`,
    `preview_range_leases`)

Zero mandatory external dependencies: `asyncpg` is imported lazily only when a PostgreSQL DSN
is configured. Single-node deployments continue to run on pure-stdlib SQLite WAL.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import struct
import threading
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.adapters.postgres_runtime import (
    PostgresCommitOutcomeUnknownError,
    PostgresPoolHandle,
    abort_transaction_safely,
    commit_transaction_safely,
    get_postgres_runtime_loop,
)


def _advisory_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_SCHEMA_LOCK_KEYS = _advisory_lock_keys('veronica:preview:pg:schema:v1')
# Legacy global write lock retained ONLY for optional rolling-upgrade dual-lock mode
# (`dual_lock_mode=True` / `VERONICA_PREVIEW_PG_DUAL_LOCK_MODE=1`). Disabled by default
# once fine-grained canonical lock domains are active (P1-02).
_LEGACY_WRITE_TX_LOCK_KEYS = _advisory_lock_keys('veronica:preview:pg:write_tx:v1')

# Canonical PG preview advisory lock domains and strict global total order (P1-02).
# Any transaction needing multiple locks MUST pass them together to
# `acquire_preview_advisory_locks()` so locks are ALWAYS acquired in ascending
# `(domain_rank, k1, k2)` order across every replica and code path.
PREVIEW_LOCK_DOMAIN_ORDER: Dict[str, int] = {
    'scope': 10,
    'source': 20,
    'share': 30,
    'share_quota': 35,
    'idempotency': 40,
    'job': 50,
    'office_session': 60,
    'policy': 70,
}


def preview_advisory_lock_keys(domain: str, *parts: Any) -> Tuple[int, int]:
    """Derive deterministic two-int32 PG advisory lock keys for a canonical preview domain."""
    if domain not in PREVIEW_LOCK_DOMAIN_ORDER:
        raise ValueError(f'preview-unknown-advisory-lock-domain:{domain}')
    joined = '|'.join(str(p) for p in parts)
    return _advisory_lock_keys(f'veronica:preview:lock:v2:{domain}:{joined}')


def acquire_preview_advisory_locks(
    db: Any,
    lock_specs: Sequence[Tuple[str, Sequence[Any]]],
    *,
    is_pg: Optional[bool] = None,
) -> List[Tuple[int, int, int]]:
    """Acquire PG transaction-scoped advisory locks in canonical total order `(rank, k1, k2)`.

    When `db.dual_lock_mode` is enabled for rolling upgrades alongside older replicas,
    acquires legacy scope locks (`hashtextextended` + legacy sha256 pair) in fixed order
    alongside canonical v2 keys so mixed-version replicas never deadlock or race.
    """
    pg_active = bool(getattr(db, 'is_postgres', False)) if is_pg is None else bool(is_pg)
    if not pg_active or not lock_specs:
        return []
    dual_mode = bool(getattr(db, 'dual_lock_mode', False))
    ordered: Dict[Tuple[int, int, int], Tuple[str, Tuple[Any, ...]]] = {}
    for domain, raw_parts in lock_specs:
        if domain not in PREVIEW_LOCK_DOMAIN_ORDER:
            raise ValueError(f'preview-unknown-advisory-lock-domain:{domain}')
        parts = tuple(raw_parts)
        k1, k2 = preview_advisory_lock_keys(domain, *parts)
        rank = PREVIEW_LOCK_DOMAIN_ORDER[domain]
        ordered[(rank, k1, k2)] = (domain, parts)

    acquired: List[Tuple[int, int, int]] = []
    for key_tuple in sorted(ordered.keys()):
        rank, k1, k2 = key_tuple
        domain, parts = ordered[key_tuple]
        if dual_mode and domain == 'scope' and len(parts) >= 2:
            legacy_scope_str = f'veronica:scope:{parts[0]}:{parts[1]}'
            db.execute('SELECT pg_advisory_xact_lock(hashtextextended(?, 0))', (legacy_scope_str,))
            lk1, lk2 = _advisory_lock_keys(legacy_scope_str)
            db.execute('SELECT pg_advisory_xact_lock(?, ?)', (lk1, lk2))
        db.execute('SELECT pg_advisory_xact_lock(?, ?)', (k1, k2))
        acquired.append(key_tuple)
    return acquired

_STATUS_ROWCOUNT_RE = re.compile(r'^(?:INSERT\s+\d+|UPDATE|DELETE)\s+(\d+)\Z')


def validate_preview_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('preview-postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('preview-postgres-invalid-dsn')
    return cleaned


def translate_qmark_sql(sql: str) -> str:
    """Safely convert `?` parameter placeholders outside SQL string literals into `$1, $2, ...`."""
    out: List[str] = []
    idx = 0
    param_no = 0
    n = len(sql)
    in_single = False
    while idx < n:
        ch = sql[idx]
        if in_single:
            out.append(ch)
            if ch == "'":
                if idx + 1 < n and sql[idx + 1] == "'":
                    out.append("'")
                    idx += 2
                    continue
                in_single = False
            idx += 1
            continue
        if ch == "'":
            in_single = True
            out.append(ch)
            idx += 1
            continue
        if ch == '?':
            param_no += 1
            out.append(f'${param_no}')
            idx += 1
            continue
        out.append(ch)
        idx += 1
    return ''.join(out)


def parse_asyncpg_rowcount(status: Any) -> int:
    if not isinstance(status, str):
        return -1
    m = _STATUS_ROWCOUNT_RE.match(status.strip())
    if not m:
        return -1
    return int(m.group(1))


PREVIEW_POSTGRES_SCHEMA_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS preview_policies (
        tenant_id TEXT NOT NULL,
        scope_key TEXT NOT NULL,
        app_id TEXT,
        version INTEGER NOT NULL,
        inherited INTEGER NOT NULL DEFAULT 0,
        policy_json TEXT NOT NULL,
        updated_by TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '',
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, scope_key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS storage_connections (
        tenant_id TEXT NOT NULL,
        connection_id TEXT NOT NULL,
        backend_kind TEXT NOT NULL,
        provider TEXT NOT NULL,
        state TEXT NOT NULL,
        version INTEGER NOT NULL,
        spec_json TEXT NOT NULL,
        last_probe_json TEXT,
        created_by TEXT NOT NULL,
        updated_by TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, connection_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS preview_audit_events (
        seq BIGSERIAL PRIMARY KEY,
        event_id TEXT UNIQUE NOT NULL,
        tenant_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        action TEXT NOT NULL,
        source_kind TEXT NOT NULL DEFAULT '',
        source_ref TEXT NOT NULL DEFAULT '',
        target_ref TEXT NOT NULL DEFAULT '',
        before_version TEXT NOT NULL DEFAULT '',
        after_version TEXT NOT NULL DEFAULT '',
        auth_decision TEXT NOT NULL DEFAULT '',
        scan_decision TEXT NOT NULL DEFAULT '',
        outcome TEXT NOT NULL DEFAULT '',
        detail_json TEXT NOT NULL DEFAULT '{}',
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_preview_audit_tenant ON preview_audit_events (tenant_id, seq DESC)',
    """
    CREATE TABLE IF NOT EXISTS session_generations (
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        current_generation INTEGER NOT NULL DEFAULT 1,
        erasure_state TEXT NOT NULL DEFAULT 'active',
        erased_below_generation INTEGER NOT NULL DEFAULT 0,
        last_reason TEXT NOT NULL DEFAULT '',
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, scope_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS generation_keys (
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        key_material BYTEA,
        destroyed INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL,
        destroyed_at DOUBLE PRECISION,
        PRIMARY KEY (tenant_id, scope_id, generation)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS erasure_obligations (
        obligation_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        erased_generation INTEGER NOT NULL,
        state TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        reason TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pending_plaintext_cleanup (
        cleanup_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        replica_incarnation_id TEXT NOT NULL DEFAULT '',
        pod_uid TEXT NOT NULL DEFAULT '',
        storage_instance_id TEXT NOT NULL DEFAULT '',
        rel_path TEXT NOT NULL DEFAULT '',
        temp_path TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        fencing_token BIGINT NOT NULL DEFAULT 0,
        claimed_by TEXT NOT NULL DEFAULT '',
        claimed_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL DEFAULT 0
    )
    """,
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS cleanup_id TEXT",
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS replica_incarnation_id TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS pod_uid TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS storage_instance_id TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS rel_path TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'active'",
    'ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS fencing_token BIGINT NOT NULL DEFAULT 0',
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS claimed_by TEXT NOT NULL DEFAULT ''",
    'ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS claimed_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    "ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS last_error TEXT NOT NULL DEFAULT ''",
    'ALTER TABLE pending_plaintext_cleanup ADD COLUMN IF NOT EXISTS updated_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    "UPDATE pending_plaintext_cleanup SET cleanup_id = 'ptcln_mig_' || md5(tenant_id || ':' || scope_id || ':' || generation::text || ':' || temp_path) WHERE cleanup_id IS NULL",
    'CREATE UNIQUE INDEX IF NOT EXISTS idx_plaintext_cleanup_id_uniq ON pending_plaintext_cleanup (cleanup_id)',
    'CREATE INDEX IF NOT EXISTS idx_plaintext_cleanup_scope ON pending_plaintext_cleanup (tenant_id, scope_id, generation, status)',
    """
    CREATE TABLE IF NOT EXISTS preview_worker_holders (
        holder_id TEXT PRIMARY KEY,
        worker_instance_id TEXT NOT NULL,
        worker_endpoint TEXT NOT NULL DEFAULT '',
        job_id TEXT NOT NULL,
        attempt INTEGER NOT NULL,
        tenant_id TEXT NOT NULL,
        scope_hash TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        stage_id TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL,
        last_error TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_worker_holders_scope ON preview_worker_holders (tenant_id, scope_id, generation, state)',
    'CREATE INDEX IF NOT EXISTS idx_worker_holders_stage ON preview_worker_holders (stage_id)',
    """
    CREATE TABLE IF NOT EXISTS preview_source_write_coords (
        coord_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        scope_id TEXT NOT NULL DEFAULT '',
        writer_kind TEXT NOT NULL,
        owner_id TEXT NOT NULL,
        lock_id TEXT NOT NULL DEFAULT '',
        lock_generation BIGINT NOT NULL DEFAULT 0,
        expected_version_token TEXT NOT NULL DEFAULT '',
        target_version_token TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL,
        lease_until DOUBLE PRECISION NOT NULL DEFAULT 0,
        last_error TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_source_write_coords_key ON preview_source_write_coords (tenant_id, source_key, state)',
    """
    CREATE TABLE IF NOT EXISTS chunked_objects (
        object_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        source_key TEXT NOT NULL,
        total_bytes BIGINT NOT NULL,
        total_sha256 TEXT NOT NULL,
        chunk_size INTEGER NOT NULL,
        manifest_sealed BYTEA NOT NULL,
        metadata_json TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'ready',
        invalidated INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    "ALTER TABLE chunked_objects ADD COLUMN IF NOT EXISTS state TEXT NOT NULL DEFAULT 'ready'",
    """
    CREATE TABLE IF NOT EXISTS chunked_manifest_pages (
        object_id TEXT NOT NULL,
        page_index INTEGER NOT NULL,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        page_sealed BYTEA NOT NULL,
        PRIMARY KEY (object_id, page_index)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS derived_pages (
        cache_key TEXT NOT NULL,
        page_num INTEGER NOT NULL,
        variant TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'ready',
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        source_key TEXT NOT NULL,
        source_version_token TEXT NOT NULL DEFAULT '',
        source_seq BIGINT NOT NULL DEFAULT 0,
        render_profile TEXT NOT NULL DEFAULT '',
        mime_type TEXT NOT NULL,
        width INTEGER NOT NULL DEFAULT 0,
        height INTEGER NOT NULL DEFAULT 0,
        sha256 TEXT NOT NULL,
        byte_length BIGINT NOT NULL,
        storage_backend TEXT NOT NULL DEFAULT 'local_fs',
        storage_location_id TEXT NOT NULL DEFAULT '',
        storage_relpath TEXT,
        inline_sealed BYTEA,
        invalidated INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (cache_key, page_num, variant)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_derived_pages_scope ON derived_pages (tenant_id, scope_id, generation)',
    'CREATE INDEX IF NOT EXISTS idx_derived_pages_source ON derived_pages (tenant_id, scope_id, source_key)',
    """
    CREATE TABLE IF NOT EXISTS derived_cache (
        cache_key TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        source_key TEXT NOT NULL,
        source_version_token TEXT NOT NULL,
        payload_sealed BYTEA NOT NULL,
        invalidated INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS source_ingest_cache (
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation INTEGER NOT NULL,
        source_key TEXT NOT NULL,
        content_key TEXT NOT NULL,
        validation_profile TEXT NOT NULL,
        object_id TEXT NOT NULL,
        payload_sealed BYTEA NOT NULL,
        source_epoch INTEGER NOT NULL DEFAULT 1,
        invalidated INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, scope_id, generation, source_key, content_key, validation_profile)
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_ingest_cache_scope_source ON source_ingest_cache (tenant_id, scope_id, source_key)',
    """
    CREATE TABLE IF NOT EXISTS preview_jobs (
        job_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        descriptor_id TEXT NOT NULL,
        state TEXT NOT NULL,
        attempt INTEGER NOT NULL,
        converter_id TEXT NOT NULL,
        source_version_token TEXT NOT NULL,
        policy_version INTEGER NOT NULL,
        session_generation INTEGER NOT NULL,
        error_code TEXT,
        capability_mode TEXT NOT NULL,
        attempt_status TEXT NOT NULL DEFAULT '',
        lease_until DOUBLE PRECISION NOT NULL DEFAULT 0,
        source_epoch INTEGER NOT NULL DEFAULT 0,
        policy_fingerprint TEXT NOT NULL DEFAULT '',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL
    )
    """,
    "ALTER TABLE preview_jobs ADD COLUMN IF NOT EXISTS attempt_status TEXT NOT NULL DEFAULT ''",
    'ALTER TABLE preview_jobs ADD COLUMN IF NOT EXISTS lease_until DOUBLE PRECISION NOT NULL DEFAULT 0',
    'ALTER TABLE preview_jobs ADD COLUMN IF NOT EXISTS source_epoch INTEGER NOT NULL DEFAULT 0',
    "ALTER TABLE preview_jobs ADD COLUMN IF NOT EXISTS policy_fingerprint TEXT NOT NULL DEFAULT ''",
    'CREATE INDEX IF NOT EXISTS idx_chunked_scope ON chunked_objects (tenant_id, scope_id, generation)',
    'CREATE INDEX IF NOT EXISTS idx_derived_scope ON derived_cache (tenant_id, scope_id, source_key)',
    """
    CREATE TABLE IF NOT EXISTS preview_descriptors (
        descriptor_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        session_generation INTEGER NOT NULL,
        source_key TEXT NOT NULL,
        source_version_token TEXT NOT NULL,
        chunk_object_id TEXT NOT NULL,
        opaque_etag TEXT NOT NULL,
        descriptor_sealed BYTEA NOT NULL,
        derived_cache_key TEXT,
        app_id TEXT,
        policy_version INTEGER NOT NULL DEFAULT 0,
        policy_fingerprint TEXT NOT NULL DEFAULT '',
        connection_version INTEGER NOT NULL DEFAULT 0,
        invalidated INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS source_versions (
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        version_token TEXT NOT NULL,
        seq INTEGER NOT NULL DEFAULT 1,
        source_epoch INTEGER NOT NULL DEFAULT 1,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, scope_id, source_key)
    )
    """,
    'ALTER TABLE source_versions ADD COLUMN IF NOT EXISTS source_epoch INTEGER NOT NULL DEFAULT 1',
    """
    CREATE TABLE IF NOT EXISTS edit_idempotency (
        tenant_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        idempotency_key TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        request_digest TEXT NOT NULL,
        state TEXT NOT NULL,
        attempt_token TEXT NOT NULL DEFAULT '',
        receipt_json TEXT NOT NULL DEFAULT '{}',
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, principal_id, idempotency_key)
    )
    """,
    "ALTER TABLE edit_idempotency ADD COLUMN IF NOT EXISTS attempt_token TEXT NOT NULL DEFAULT ''",
    """
    CREATE TABLE IF NOT EXISTS preview_range_leases (
        lease_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        session_generation INTEGER NOT NULL,
        revoked INTEGER NOT NULL DEFAULT 0,
        expires_at DOUBLE PRECISION NOT NULL,
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_desc_scope_source ON preview_descriptors (tenant_id, scope_id, source_key)',
    'CREATE INDEX IF NOT EXISTS idx_idem_scope ON edit_idempotency (tenant_id, scope_id)',
    'CREATE INDEX IF NOT EXISTS idx_range_lease_scope ON preview_range_leases (tenant_id, scope_id, source_key)',
    """
    CREATE TABLE IF NOT EXISTS preview_share_grants (
        share_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        app_id TEXT,
        token_sha256 TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        visibility TEXT NOT NULL,
        allowed_principals_json TEXT NOT NULL DEFAULT '[]',
        passcode_hash TEXT,
        passcode_salt TEXT,
        passcode_failures INTEGER NOT NULL DEFAULT 0,
        passcode_locked_until DOUBLE PRECISION NOT NULL DEFAULT 0,
        state TEXT NOT NULL,
        allow_download INTEGER NOT NULL DEFAULT 0,
        allow_interactive_html INTEGER NOT NULL DEFAULT 0,
        include_sanitized_transcript INTEGER NOT NULL DEFAULT 0,
        max_views INTEGER,
        view_count INTEGER NOT NULL DEFAULT 0,
        last_view_at DOUBLE PRECISION NOT NULL DEFAULT 0,
        policy_version INTEGER NOT NULL DEFAULT 0,
        created_by TEXT NOT NULL,
        created_at DOUBLE PRECISION NOT NULL,
        expires_at DOUBLE PRECISION NOT NULL,
        revoked_by TEXT,
        revoked_at DOUBLE PRECISION,
        revoked_reason TEXT NOT NULL DEFAULT '',
        transcript_sealed BYTEA
    )
    """,
    'ALTER TABLE preview_share_grants ADD COLUMN IF NOT EXISTS last_view_at DOUBLE PRECISION NOT NULL DEFAULT 0',
    """
    CREATE TABLE IF NOT EXISTS preview_share_items (
        share_id TEXT NOT NULL,
        item_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        source_kind TEXT NOT NULL,
        source_revision_id TEXT,
        descriptor_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        format TEXT NOT NULL,
        byte_length BIGINT NOT NULL,
        allow_download INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (share_id, item_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS preview_share_view_leases (
        share_id TEXT NOT NULL,
        visitor_key TEXT NOT NULL,
        expires_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (share_id, visitor_key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS preview_office_sessions (
        session_id TEXT PRIMARY KEY,
        token_sha256 TEXT UNIQUE NOT NULL,
        tenant_id TEXT NOT NULL,
        principal_id TEXT NOT NULL,
        app_id TEXT,
        scope_id TEXT NOT NULL,
        session_generation INTEGER NOT NULL,
        descriptor_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        source_kind TEXT NOT NULL,
        filename TEXT NOT NULL,
        fmt TEXT NOT NULL,
        provider TEXT NOT NULL,
        mode TEXT NOT NULL,
        can_edit INTEGER NOT NULL DEFAULT 0,
        can_present INTEGER NOT NULL DEFAULT 0,
        can_download INTEGER NOT NULL DEFAULT 0,
        revoked INTEGER NOT NULL DEFAULT 0,
        created_at DOUBLE PRECISION NOT NULL,
        expires_at DOUBLE PRECISION NOT NULL
    )
    """,
    'ALTER TABLE preview_office_sessions ADD COLUMN IF NOT EXISTS app_id TEXT',
    """
    CREATE TABLE IF NOT EXISTS preview_wopi_locks (
        tenant_id TEXT NOT NULL,
        source_key TEXT NOT NULL,
        lock_id TEXT NOT NULL,
        lock_generation INTEGER NOT NULL DEFAULT 1,
        owner_session_id TEXT NOT NULL,
        expires_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, source_key)
    )
    """,
    'ALTER TABLE preview_wopi_locks ADD COLUMN IF NOT EXISTS lock_generation INTEGER NOT NULL DEFAULT 1',
    'CREATE INDEX IF NOT EXISTS idx_office_sess_scope ON preview_office_sessions (tenant_id, scope_id)',
    'CREATE INDEX IF NOT EXISTS idx_share_tenant_session ON preview_share_grants (tenant_id, session_id)',
    'CREATE INDEX IF NOT EXISTS idx_share_tenant_state ON preview_share_grants (tenant_id, state)',
    'CREATE INDEX IF NOT EXISTS idx_share_items_rev ON preview_share_items (source_revision_id)',
    """
    CREATE TABLE IF NOT EXISTS preview_share_access_logs (
        log_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        share_id TEXT NOT NULL,
        share_scope_id TEXT NOT NULL,
        generation BIGINT NOT NULL,
        event_kind TEXT NOT NULL,
        outcome TEXT NOT NULL,
        reason_code TEXT NOT NULL,
        viewer_principal_id TEXT,
        client_ip_hash TEXT NOT NULL,
        user_agent_short TEXT NOT NULL,
        item_id TEXT,
        bytes_sent BIGINT NOT NULL DEFAULT 0,
        anomaly_flags_json TEXT NOT NULL DEFAULT '[]',
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_share_access_logs_share ON preview_share_access_logs (tenant_id, share_id, created_at DESC)',
    'CREATE INDEX IF NOT EXISTS idx_share_access_logs_tenant ON preview_share_access_logs (tenant_id, created_at DESC)',
    """
    CREATE TABLE IF NOT EXISTS preview_share_erased_counters (
        tenant_id TEXT NOT NULL,
        share_id TEXT NOT NULL,
        revoked_hit_count BIGINT NOT NULL DEFAULT 0,
        expired_hit_count BIGINT NOT NULL DEFAULT 0,
        last_hit_at DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (tenant_id, share_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS preview_share_runtime_config (
        config_key TEXT PRIMARY KEY,
        config_value BYTEA NOT NULL,
        created_at DOUBLE PRECISION NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS preview_annotations (
        annotation_id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        scope_id TEXT NOT NULL,
        generation BIGINT NOT NULL,
        source_key TEXT NOT NULL,
        version_token TEXT NOT NULL,
        author_principal_id TEXT NOT NULL,
        anchor_kind TEXT NOT NULL,
        ciphertext_blob BYTEA NOT NULL,
        state TEXT NOT NULL DEFAULT 'open',
        version BIGINT NOT NULL DEFAULT 1,
        created_at DOUBLE PRECISION NOT NULL,
        updated_at DOUBLE PRECISION NOT NULL,
        resolved_by TEXT,
        resolved_at DOUBLE PRECISION
    )
    """,
    'CREATE INDEX IF NOT EXISTS idx_preview_annotations_doc ON preview_annotations (tenant_id, scope_id, generation, source_key, version_token, created_at ASC)',
    'CREATE INDEX IF NOT EXISTS idx_preview_annotations_scope ON preview_annotations (tenant_id, scope_id, generation)',
)


class _PgRow:
    """sqlite3.Row-compatible mapping/sequence view over an asyncpg Record."""

    __slots__ = ('_keys', '_values', '_map')

    def __init__(self, keys: Sequence[str], values: Sequence[Any]) -> None:
        self._keys = tuple(keys)
        self._values = tuple(values)
        self._map = {k: v for k, v in zip(self._keys, self._values)}

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return self._map[key]

    def __contains__(self, key: object) -> bool:
        return key in self._map

    def keys(self) -> Tuple[str, ...]:
        return self._keys

    def get(self, key: str, default: Any = None) -> Any:
        return self._map.get(key, default)

    def __iter__(self) -> Iterable[Any]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __repr__(self) -> str:
        return f'_PgRow({self._map!r})'


class _PgCursor:
    """sqlite3.Cursor-compatible result wrapper returned by `PostgresPreviewConnection.execute`."""

    __slots__ = ('_rows', 'rowcount')

    def __init__(self, rows: Optional[List[_PgRow]] = None, rowcount: int = -1) -> None:
        self._rows = rows if rows is not None else []
        self.rowcount = rowcount

    def fetchone(self) -> Optional[_PgRow]:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> List[_PgRow]:
        return list(self._rows)


def _record_to_row(rec: Any) -> _PgRow:
    keys = list(rec.keys())
    vals: List[Any] = []
    for k in keys:
        v = rec[k]
        if isinstance(v, memoryview):
            v = bytes(v)
        vals.append(v)
    return _PgRow(keys, vals)


def _normalize_params(params: Sequence[Any]) -> Tuple[Any, ...]:
    out: List[Any] = []
    for p in params:
        if isinstance(p, (bytearray, memoryview)):
            out.append(bytes(p))
        else:
            out.append(p)
    return tuple(out)


class PostgresPreviewConnection:
    """Thread-safe, sqlite3-compatible synchronous PostgreSQL connection adapter over `asyncpg`.

    Uses PostgreSQL transaction-scoped advisory locks on `BEGIN IMMEDIATE` so multi-replica
    CAS, generation rotation, and idempotency reservations serialize identically to SQLite WAL.
    Consolidated onto the shared `PostgresRuntimeLoop` with profile-isolated pools and
    timeout-safe transaction rollback/termination + `outcome_unknown` on COMMIT timeout.
    """

    is_postgres: bool = True

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        pool_factory: Optional[Any] = None,
        dual_lock_mode: Optional[bool] = None,
    ) -> None:
        self._dsn = validate_preview_postgres_dsn(dsn)
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._pool_factory = pool_factory
        if dual_lock_mode is None:
            self.dual_lock_mode = os.environ.get('VERONICA_PREVIEW_PG_DUAL_LOCK_MODE', '').strip().lower() in ('1', 'true', 'yes')
        else:
            self.dual_lock_mode = bool(dual_lock_mode)
        if pool_factory is None:
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('preview-postgres-store-requires-asyncpg') from exc
            self._asyncpg = asyncpg
        else:
            self._asyncpg = None

        self._lock = threading.RLock()
        self._closed = False
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            pool_factory=pool_factory,
        )
        self._pool: Any = None
        # Thread-local transaction state so concurrent requests NEVER share or cross-commit/rollback transactions
        self._tls = threading.local()
        self._active_tx_slots: Dict[int, Dict[str, Any]] = {}

        try:
            self._run(self._init_pool_and_schema())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('preview-postgres-connection-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        self._pool = await self._pool_handle.get_pool()
        if self._pool_factory is not None:
            schema_pool = self._pool
            schema_handle: Optional[PostgresPoolHandle] = None
        else:
            schema_handle = self._runtime_loop.acquire_pool(
                self._dsn,
                profile='schema_init',
                connect_timeout=self._connect_timeout,
                command_timeout=self._command_timeout,
            )
            schema_pool = await schema_handle.get_pool()
        try:
            async with schema_pool.acquire() as conn:
                await conn.execute('SELECT pg_advisory_lock($1, $2)', _SCHEMA_LOCK_KEYS[0], _SCHEMA_LOCK_KEYS[1])
                try:
                    for stmt in PREVIEW_POSTGRES_SCHEMA_STATEMENTS:
                        await conn.execute(stmt)
                finally:
                    await conn.execute('SELECT pg_advisory_unlock($1, $2)', _SCHEMA_LOCK_KEYS[0], _SCHEMA_LOCK_KEYS[1])
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()

    def _slot(self) -> Dict[str, Any]:
        slot = getattr(self._tls, 'slot', None)
        if slot is None:
            slot = {'conn': None, 'tx': None, 'depth': 0, 'managed': False}
            self._tls.slot = slot
        return slot

    def _track_slot_open(self, slot: Dict[str, Any]) -> None:
        with self._lock:
            self._active_tx_slots[id(slot)] = slot

    def _track_slot_closed(self, slot: Dict[str, Any]) -> None:
        with self._lock:
            self._active_tx_slots.pop(id(slot), None)

    @property
    def in_transaction(self) -> bool:
        return self._slot()['tx'] is not None

    async def _begin_async(self, slot: Dict[str, Any], *, immediate: bool) -> None:
        if slot['tx'] is not None:
            if immediate:
                # P1-02: Never silently skip locks on nested BEGIN IMMEDIATE inside an active tx
                raise RuntimeError('preview-postgres-nested-begin-immediate-forbidden')
            return
        pool = self._pool
        conn = await pool.acquire()
        tx: Any = None
        try:
            tx = conn.transaction()
            await tx.start()
            if immediate and self.dual_lock_mode:
                # Rolling-upgrade dual-lock mode ONLY: acquire legacy global lock first (rank 0)
                # before fine-grained domain locks to remain deadlock-free with older replicas.
                await conn.execute(
                    'SELECT pg_advisory_xact_lock($1, $2)',
                    _LEGACY_WRITE_TX_LOCK_KEYS[0],
                    _LEGACY_WRITE_TX_LOCK_KEYS[1],
                )
            slot['conn'] = conn
            slot['tx'] = tx
            self._track_slot_open(slot)
        except BaseException:
            slot['conn'] = None
            slot['tx'] = None
            slot['depth'] = 0
            slot['managed'] = False
            self._track_slot_closed(slot)
            await abort_transaction_safely(tx, conn, pool)
            raise

    async def _commit_async(self, slot: Dict[str, Any]) -> None:
        tx = slot['tx']
        conn = slot['conn']
        slot['tx'] = None
        slot['conn'] = None
        slot['depth'] = 0
        slot['managed'] = False
        self._track_slot_closed(slot)
        if tx is None or conn is None:
            return
        await commit_transaction_safely(tx, conn, self._pool)

    async def _rollback_async(self, slot: Dict[str, Any]) -> None:
        tx = slot['tx']
        conn = slot['conn']
        slot['tx'] = None
        slot['conn'] = None
        slot['depth'] = 0
        slot['managed'] = False
        self._track_slot_closed(slot)
        if tx is None or conn is None:
            return
        await abort_transaction_safely(tx, conn, self._pool)

    def __enter__(self) -> 'PostgresPreviewConnection':
        slot = self._slot()
        if slot['tx'] is None:
            self._run(self._begin_async(slot, immediate=False))
            slot['depth'] = 1
            slot['managed'] = True
        else:
            slot['depth'] += 1
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        slot = self._slot()
        if slot['managed']:
            slot['depth'] = max(0, int(slot['depth']) - 1)
            if slot['depth'] == 0:
                slot['managed'] = False
                if exc_type is None:
                    self._run(self._commit_async(slot))
                else:
                    self._run(self._rollback_async(slot))

    def commit(self) -> None:
        slot = self._slot()
        slot['managed'] = False
        self._run(self._commit_async(slot))

    def rollback(self) -> None:
        slot = self._slot()
        slot['managed'] = False
        self._run(self._rollback_async(slot))

    def execute(self, sql: str, params: Sequence[Any] = ()) -> _PgCursor:
        stripped = sql.strip()
        upper = stripped.upper()
        slot = self._slot()
        if upper.startswith('BEGIN'):
            self._run(self._begin_async(slot, immediate=('IMMEDIATE' in upper or 'EXCLUSIVE' in upper)))
            return _PgCursor([], 0)
        if upper == 'COMMIT':
            self.commit()
            return _PgCursor([], 0)
        if upper == 'ROLLBACK':
            self.rollback()
            return _PgCursor([], 0)
        if upper.startswith('PRAGMA ') or upper == 'VACUUM':
            # SQLite-only maintenance statements are intentional no-ops on PostgreSQL MVCC
            return _PgCursor([], 0)

        pg_sql = translate_qmark_sql(stripped)
        norm_params = _normalize_params(params)
        is_query = upper.startswith('SELECT') or upper.startswith('WITH') or ' RETURNING ' in upper
        tx_conn = slot['conn']

        async def _exec_op() -> _PgCursor:
            if tx_conn is not None:
                try:
                    if is_query:
                        recs = await tx_conn.fetch(pg_sql, *norm_params)
                        rows = [_record_to_row(r) for r in recs]
                        return _PgCursor(rows, len(rows))
                    status = await tx_conn.execute(pg_sql, *norm_params)
                    return _PgCursor([], parse_asyncpg_rowcount(status))
                except (asyncio.CancelledError, TimeoutError):
                    # Mid-transaction timeout/cancel: shielded rollback or terminate + release slot
                    tx_cur = slot['tx']
                    conn_cur = slot['conn']
                    slot['tx'] = None
                    slot['conn'] = None
                    slot['depth'] = 0
                    slot['managed'] = False
                    self._track_slot_closed(slot)
                    await abort_transaction_safely(tx_cur, conn_cur, self._pool)
                    raise
            async with self._pool.acquire() as conn:
                if is_query:
                    recs = await conn.fetch(pg_sql, *norm_params)
                    rows = [_record_to_row(r) for r in recs]
                    return _PgCursor(rows, len(rows))
                status = await conn.execute(pg_sql, *norm_params)
                return _PgCursor([], parse_asyncpg_rowcount(status))

        return self._run(_exec_op())

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            slots = list(self._active_tx_slots.values())
            self._active_tx_slots.clear()
            pool_handle = self._pool_handle
            self._pool_handle = None
        for slot in slots:
            if slot.get('tx') is not None:
                try:
                    self._runtime_loop.run(self._rollback_async(slot), timeout=5.0)
                except Exception:
                    pass
        self._pool = None
        if pool_handle is not None:
            try:
                pool_handle.close()
            except Exception:
                pass


class SharedPostgresPreviewProxy:
    """Non-owning view over a shared `PostgresPreviewConnection` so sub-stores do not close the shared pool."""

    is_postgres: bool = True

    def __init__(self, conn: PostgresPreviewConnection) -> None:
        self._conn = conn

    @property
    def dual_lock_mode(self) -> bool:
        return bool(getattr(self._conn, 'dual_lock_mode', False))

    @property
    def in_transaction(self) -> bool:
        return self._conn.in_transaction

    def __enter__(self) -> PostgresPreviewConnection:
        return self._conn.__enter__()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._conn.__exit__(exc_type, exc, tb)

    def execute(self, sql: str, params: Sequence[Any] = ()) -> _PgCursor:
        return self._conn.execute(sql, params)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        # Shared pool is owned and closed by `PreviewService.close()`
        return
