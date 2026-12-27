"""PostgreSQL 18 multi-replica persistence adapter for `ArtifactDelivery`.

Preserves 100% of `ArtifactAuthority` (r36) cryptographic verification (`ArtifactScanStore`,
`ArtifactEligibilityStore`, trust frames, subject digests, withdrawal journal) while sharing
session-scoped catalog, chunked immutable blobs (256 KiB chunks, 16 MiB cap), task criteria /
skill locks, and consistent SQLite-backup authority bundles across multiple control-plane replicas.

Zero mandatory external dependencies: `asyncpg` is imported lazily only when constructed without
an injected `pool_factory`.
"""

from __future__ import annotations

import asyncio
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import tempfile
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.adapters.artifact_blob_boundary import MAX_BYTES
from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)


DELIVERY_BLOB_CHUNK_SIZE = 256 * 1024
MAX_AUTHORITY_DB_BYTES = 4 * 1024 * 1024
REVISION_ID_RE = re.compile(r'^rev_[a-f0-9]{32}\Z')
AUTHORITY_ALLOWED_FILES = frozenset({'scan.sqlite', 'eligibility.sqlite', 'withdrawals.sqlite'})
_PG_STATUS_ROWCOUNT_RE = re.compile(r'^(?:INSERT\s+\d+|UPDATE|DELETE)\s+(\d+)\Z')


def _advisory_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_PG_DELIVERY_SCHEMA_LOCK_KEYS = _advisory_lock_keys('veronica:delivery:pg:schema:v1')


def delivery_session_lock_keys(tenant_id: str, session_id: str) -> Tuple[int, int]:
    scope = json.dumps(['veronica:delivery:pg:scope:v1', tenant_id, session_id], separators=(',', ':'))
    return _advisory_lock_keys(scope)


def delivery_owner_lock_keys(owner_hash: str) -> Tuple[int, int]:
    scope = json.dumps(['veronica:delivery:pg:owner:v1', owner_hash], separators=(',', ':'))
    return _advisory_lock_keys(scope)


def compute_owner_hash(owner: Tuple[str, str, str]) -> str:
    tenant, principal, session = owner
    raw = json.dumps([tenant, principal, session], sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def validate_delivery_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('delivery-postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('delivery-postgres-invalid-dsn')
    return cleaned


def validate_revision_id(revision: str) -> str:
    if not isinstance(revision, str) or not REVISION_ID_RE.fullmatch(revision):
        raise PermissionError('invalid-delivery-revision')
    return revision


def _parse_pg_rowcount(status: Any) -> int:
    if not isinstance(status, str):
        return -1
    m = _PG_STATUS_ROWCOUNT_RE.match(status.strip())
    if not m:
        return -1
    return int(m.group(1))


def split_blob_chunks(data: bytes, *, chunk_size: int = DELIVERY_BLOB_CHUNK_SIZE) -> Tuple[str, List[Tuple[int, str, bytes]]]:
    """Split immutable blob bytes into 256 KiB chunks with per-chunk and total SHA-256 digests."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValueError('invalid-blob-data')
    raw = bytes(data)
    if len(raw) > MAX_BYTES:
        raise PermissionError('blob-size-exceeded')
    total_sha256 = hashlib.sha256(raw).hexdigest()
    if not raw:
        return total_sha256, []
    chunks: List[Tuple[int, str, bytes]] = []
    idx = 0
    for offset in range(0, len(raw), chunk_size):
        piece = raw[offset:offset + chunk_size]
        chunks.append((idx, hashlib.sha256(piece).hexdigest(), piece))
        idx += 1
    return total_sha256, chunks


def snapshot_sqlite_file(src_path: Path) -> bytes:
    """Capture a clean, self-contained SQLite image using the official `conn.backup()` API.

    Never raw-copies open WAL/journal files. Enforces strict allowlist and byte cap.
    """
    if src_path.name not in AUTHORITY_ALLOWED_FILES:
        raise PermissionError('delivery-authority-file-disallowed')
    if src_path.is_symlink() or not src_path.is_file():
        raise PermissionError('delivery-authority-file-missing')
    with tempfile.TemporaryDirectory(prefix='veronica-auth-snap-') as tmp_dir:
        os.chmod(tmp_dir, 0o700)
        dst_path = Path(tmp_dir) / src_path.name
        with closing(sqlite3.connect(f'file:{src_path.resolve()}?mode=ro', uri=True)) as src_conn:
            with closing(sqlite3.connect(str(dst_path))) as dst_conn:
                src_conn.backup(dst_conn)
        raw = dst_path.read_bytes()
    if not raw or len(raw) > MAX_AUTHORITY_DB_BYTES:
        raise PermissionError('delivery-authority-file-size-invalid')
    return raw


def compute_authority_bundle_sha256(
    *,
    owner_hash: str,
    generation: int,
    revision: str,
    bundle_seq: int,
    subject_digest: str,
    decision_digest: str,
    scan_db_bytes: bytes,
    eligibility_db_bytes: bytes,
    withdrawals_db_bytes: Optional[bytes],
) -> str:
    payload = {
        'owner_hash': owner_hash,
        'generation': int(generation),
        'revision': revision,
        'bundle_seq': int(bundle_seq),
        'subject_digest': subject_digest,
        'decision_digest': decision_digest,
        'file_hashes': {
            'scan.sqlite': hashlib.sha256(scan_db_bytes).hexdigest(),
            'eligibility.sqlite': hashlib.sha256(eligibility_db_bytes).hexdigest(),
            'withdrawals.sqlite': (
                hashlib.sha256(withdrawals_db_bytes).hexdigest()
                if withdrawals_db_bytes is not None
                else None
            ),
        },
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    ).hexdigest()


@dataclass(frozen=True)
class AuthorityBundle:
    owner_hash: str
    generation: int
    revision: str
    bundle_seq: int
    subject_digest: str
    decision_digest: str
    bundle_sha256: str
    scan_db_bytes: bytes
    eligibility_db_bytes: bytes
    withdrawals_db_bytes: Optional[bytes] = None


@dataclass(frozen=True)
class CatalogRecord:
    owner_hash: str
    generation: int
    revision: str
    request: str
    ordinal: int
    status: str
    withdrawal_pending_reason: Optional[str]
    document: str
    entry: Optional[str]
    authority_bundle_seq: int
    withdrawal_intent_seq: int = 0
    path: str = ''


@dataclass(frozen=True)
class PublishContext:
    owner_hash: str
    generation: int
    existing_row: Optional[Dict[str, Any]]
    prev_row: Optional[Dict[str, Any]]
    expected_max_ordinal: int


def capture_authority_bundle(
    revision_dir: Path,
    *,
    owner_hash: str,
    generation: int,
    revision: str,
    bundle_seq: int,
    subject_digest: str,
    decision_digest: str,
) -> AuthorityBundle:
    """Snapshot `scan.sqlite`, `eligibility.sqlite`, and optional `withdrawals.sqlite` via `conn.backup()`."""
    validate_revision_id(revision)
    if bundle_seq < 1:
        raise PermissionError('delivery-authority-bundle-seq-invalid')
    scan_bytes = snapshot_sqlite_file(revision_dir / 'scan.sqlite')
    elig_bytes = snapshot_sqlite_file(revision_dir / 'eligibility.sqlite')
    withdrawals_path = revision_dir / 'withdrawals.sqlite'
    withdrawals_bytes: Optional[bytes] = None
    if withdrawals_path.exists():
        withdrawals_bytes = snapshot_sqlite_file(withdrawals_path)
    bundle_sha256 = compute_authority_bundle_sha256(
        owner_hash=owner_hash,
        generation=generation,
        revision=revision,
        bundle_seq=bundle_seq,
        subject_digest=subject_digest,
        decision_digest=decision_digest,
        scan_db_bytes=scan_bytes,
        eligibility_db_bytes=elig_bytes,
        withdrawals_db_bytes=withdrawals_bytes,
    )
    return AuthorityBundle(
        owner_hash=owner_hash,
        generation=int(generation),
        revision=revision,
        bundle_seq=int(bundle_seq),
        subject_digest=subject_digest,
        decision_digest=decision_digest,
        bundle_sha256=bundle_sha256,
        scan_db_bytes=scan_bytes,
        eligibility_db_bytes=elig_bytes,
        withdrawals_db_bytes=withdrawals_bytes,
    )


def verify_and_materialize_authority_bundle(
    bundle: AuthorityBundle,
    tmp_root: Path,
    *,
    expected_owner_hash: str,
    expected_generation: int,
    expected_revision: str,
    expected_bundle_seq: int,
    expected_subject_digest: str,
    expected_decision_digest: str,
) -> Path:
    """Verify every integrity anchor on `bundle` fail-closed, then materialize into `0700` dir."""
    validate_revision_id(expected_revision)
    if (
        bundle.owner_hash != expected_owner_hash
        or int(bundle.generation) != int(expected_generation)
        or bundle.revision != expected_revision
        or int(bundle.bundle_seq) != int(expected_bundle_seq)
        or int(bundle.bundle_seq) < 1
        or bundle.subject_digest != expected_subject_digest
        or bundle.decision_digest != expected_decision_digest
    ):
        raise PermissionError('delivery-authority-bundle-mismatch')

    scan_bytes = bytes(bundle.scan_db_bytes)
    elig_bytes = bytes(bundle.eligibility_db_bytes)
    withdrawals_bytes = bytes(bundle.withdrawals_db_bytes) if bundle.withdrawals_db_bytes is not None else None

    if (
        not scan_bytes
        or len(scan_bytes) > MAX_AUTHORITY_DB_BYTES
        or not elig_bytes
        or len(elig_bytes) > MAX_AUTHORITY_DB_BYTES
        or (withdrawals_bytes is not None and (not withdrawals_bytes or len(withdrawals_bytes) > MAX_AUTHORITY_DB_BYTES))
    ):
        raise PermissionError('delivery-authority-bundle-size-invalid')

    actual_sha = compute_authority_bundle_sha256(
        owner_hash=bundle.owner_hash,
        generation=bundle.generation,
        revision=bundle.revision,
        bundle_seq=bundle.bundle_seq,
        subject_digest=bundle.subject_digest,
        decision_digest=bundle.decision_digest,
        scan_db_bytes=scan_bytes,
        eligibility_db_bytes=elig_bytes,
        withdrawals_db_bytes=withdrawals_bytes,
    )
    if actual_sha != bundle.bundle_sha256:
        raise PermissionError('delivery-authority-bundle-corrupt')

    rev_dir = tmp_root / expected_revision
    rev_dir.mkdir(mode=0o700, parents=False, exist_ok=False)
    for fname, content in (
        ('scan.sqlite', scan_bytes),
        ('eligibility.sqlite', elig_bytes),
        ('withdrawals.sqlite', withdrawals_bytes),
    ):
        if content is None:
            continue
        if fname not in AUTHORITY_ALLOWED_FILES:
            raise PermissionError('delivery-authority-file-disallowed')
        fpath = rev_dir / fname
        fd = os.open(fpath, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(content)
    return rev_dir


POSTGRES_DELIVERY_SCHEMA_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_scopes (
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        generation BIGINT NOT NULL DEFAULT 1,
        erasure_state TEXT NOT NULL DEFAULT 'active',
        erased_at BIGINT,
        PRIMARY KEY (tenant_id, session_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_owners (
        owner_hash TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        session_id TEXT NOT NULL,
        generation BIGINT NOT NULL,
        principal_id TEXT NOT NULL,
        UNIQUE (tenant_id, session_id, generation, principal_id),
        FOREIGN KEY (tenant_id, session_id)
            REFERENCES veronica_delivery_scopes (tenant_id, session_id)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_catalog (
        owner_hash TEXT NOT NULL,
        generation BIGINT NOT NULL,
        revision TEXT NOT NULL,
        request TEXT NOT NULL,
        ordinal BIGINT NOT NULL,
        path TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL,
        withdrawal_pending_reason TEXT,
        withdrawal_intent_seq BIGINT NOT NULL DEFAULT 0,
        document TEXT NOT NULL,
        entry TEXT,
        authority_bundle_seq BIGINT NOT NULL DEFAULT 0,
        PRIMARY KEY (owner_hash, revision),
        UNIQUE (owner_hash, request),
        FOREIGN KEY (owner_hash)
            REFERENCES veronica_delivery_owners (owner_hash)
            ON DELETE CASCADE
    )
    """,
    "ALTER TABLE veronica_delivery_catalog ADD COLUMN IF NOT EXISTS path TEXT NOT NULL DEFAULT ''",
    "UPDATE veronica_delivery_catalog SET path = COALESCE((document::jsonb)->>'path', '') WHERE path = ''",
    'ALTER TABLE veronica_delivery_catalog ADD COLUMN IF NOT EXISTS withdrawal_intent_seq BIGINT NOT NULL DEFAULT 0',
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_task_meta (
        owner_hash TEXT NOT NULL,
        generation BIGINT NOT NULL,
        kind TEXT NOT NULL,
        task_key TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        PRIMARY KEY (owner_hash, kind, task_key),
        FOREIGN KEY (owner_hash)
            REFERENCES veronica_delivery_owners (owner_hash)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_blobs (
        owner_hash TEXT NOT NULL,
        generation BIGINT NOT NULL,
        blob_id TEXT NOT NULL,
        byte_length BIGINT NOT NULL,
        sha256 TEXT NOT NULL,
        chunk_count INT NOT NULL,
        created_at BIGINT NOT NULL,
        PRIMARY KEY (owner_hash, blob_id),
        FOREIGN KEY (owner_hash)
            REFERENCES veronica_delivery_owners (owner_hash)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_blob_chunks (
        owner_hash TEXT NOT NULL,
        blob_id TEXT NOT NULL,
        chunk_index INT NOT NULL,
        chunk_sha256 TEXT NOT NULL,
        chunk_bytes BYTEA NOT NULL,
        PRIMARY KEY (owner_hash, blob_id, chunk_index),
        FOREIGN KEY (owner_hash, blob_id)
            REFERENCES veronica_delivery_blobs (owner_hash, blob_id)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS veronica_delivery_authority_bundles (
        owner_hash TEXT NOT NULL,
        generation BIGINT NOT NULL,
        revision TEXT NOT NULL,
        bundle_seq BIGINT NOT NULL,
        subject_digest TEXT NOT NULL,
        decision_digest TEXT NOT NULL,
        bundle_sha256 TEXT NOT NULL,
        scan_db_bytes BYTEA NOT NULL,
        eligibility_db_bytes BYTEA NOT NULL,
        withdrawals_db_bytes BYTEA,
        PRIMARY KEY (owner_hash, revision),
        FOREIGN KEY (owner_hash)
            REFERENCES veronica_delivery_owners (owner_hash)
            ON DELETE CASCADE
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_delivery_owners_scope
        ON veronica_delivery_owners (tenant_id, session_id)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_delivery_catalog_owner_ordinal
        ON veronica_delivery_catalog (owner_hash, ordinal ASC)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_delivery_catalog_owner_path_ordinal
        ON veronica_delivery_catalog (owner_hash, path, ordinal DESC)
    """,
)


class PostgresDeliveryStore:
    """Runtime-owned PostgreSQL 18 multi-replica store for `ArtifactDelivery`.

    Lock ordering invariant: every mutating transaction acquires
    `pg_advisory_xact_lock(session_scope_key)` FIRST and `pg_advisory_xact_lock(owner_key)` SECOND.
    """

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        command_timeout: float = 30.0,
        min_pool_size: int = 1,
        max_pool_size: int = 8,
        statement_timeout_ms: int = 30000,
        lock_timeout_ms: int = 10000,
        idle_in_transaction_session_timeout_ms: int = 60000,
        pool_factory: Optional[Any] = None,
    ) -> None:
        self._dsn = validate_delivery_postgres_dsn(dsn)
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._min_pool_size = max(1, int(min_pool_size))
        self._max_pool_size = max(self._min_pool_size, int(max_pool_size))
        self._statement_timeout_ms = max(1000, int(statement_timeout_ms))
        self._lock_timeout_ms = max(1000, int(lock_timeout_ms))
        self._idle_in_tx_timeout_ms = max(1000, int(idle_in_transaction_session_timeout_ms))
        self._pool_factory = pool_factory

        if pool_factory is None:
            try:
                import asyncpg  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError('delivery-postgres-store-requires-asyncpg') from exc
            self._asyncpg = asyncpg
        else:
            self._asyncpg = None

        self._lock = threading.RLock()
        self._closed = False
        self._pool: Any = None
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            min_size=self._min_pool_size,
            max_size=self._max_pool_size,
            statement_timeout_ms=self._statement_timeout_ms,
            lock_timeout_ms=self._lock_timeout_ms,
            idle_in_transaction_session_timeout_ms=self._idle_in_tx_timeout_ms,
            pool_factory=pool_factory,
        )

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
            raise RuntimeError('delivery-store-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout)

    async def _init_pool_and_schema(self) -> None:
        assert self._pool_handle is not None
        pool = await self._pool_handle.get_pool()
        if self._pool_factory is not None:
            schema_pool = pool
            schema_handle: Optional[PostgresPoolHandle] = None
        else:
            schema_handle = self._runtime_loop.acquire_pool(
                self._dsn,
                profile='schema_init',
                connect_timeout=self._connect_timeout,
                command_timeout=self._command_timeout,
                statement_timeout_ms=self._statement_timeout_ms,
                lock_timeout_ms=self._lock_timeout_ms,
                idle_in_transaction_session_timeout_ms=self._idle_in_tx_timeout_ms,
            )
            schema_pool = await schema_handle.get_pool()
        try:
            async with schema_pool.acquire() as conn:
                await conn.execute(
                    'SELECT pg_advisory_lock($1, $2)',
                    _PG_DELIVERY_SCHEMA_LOCK_KEYS[0],
                    _PG_DELIVERY_SCHEMA_LOCK_KEYS[1],
                )
                try:
                    for stmt in POSTGRES_DELIVERY_SCHEMA_STATEMENTS:
                        await conn.execute(stmt)
                finally:
                    await conn.execute(
                        'SELECT pg_advisory_unlock($1, $2)',
                        _PG_DELIVERY_SCHEMA_LOCK_KEYS[0],
                        _PG_DELIVERY_SCHEMA_LOCK_KEYS[1],
                    )
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()
        self._pool = pool

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._pool = None
            handle = self._pool_handle
            self._pool_handle = None
        if handle is not None:
            handle.close()

    async def _lock_scope_and_owner(self, conn: Any, owner: Tuple[str, str, str]) -> str:
        tenant_id, _principal_id, session_id = owner
        owner_hash = compute_owner_hash(owner)
        sk1, sk2 = delivery_session_lock_keys(tenant_id, session_id)
        ok1, ok2 = delivery_owner_lock_keys(owner_hash)
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', sk1, sk2)
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', ok1, ok2)
        return owner_hash

    async def _ensure_active_scope_and_owner_locked(
        self,
        conn: Any,
        owner: Tuple[str, str, str],
        owner_hash: str,
        *,
        expected_generation: Optional[int] = None,
    ) -> int:
        tenant_id, principal_id, session_id = owner
        scope_row = await conn.fetchrow(
            """
            SELECT generation, erasure_state FROM veronica_delivery_scopes
            WHERE tenant_id = $1 AND session_id = $2
            """,
            tenant_id,
            session_id,
        )
        if scope_row is None:
            if expected_generation is not None and int(expected_generation) != 1:
                raise PermissionError('delivery-generation-mismatch')
            await conn.execute(
                """
                INSERT INTO veronica_delivery_scopes (tenant_id, session_id, generation, erasure_state, erased_at)
                VALUES ($1, $2, 1, 'active', NULL)
                ON CONFLICT (tenant_id, session_id) DO NOTHING
                """,
                tenant_id,
                session_id,
            )
            scope_row = await conn.fetchrow(
                """
                SELECT generation, erasure_state FROM veronica_delivery_scopes
                WHERE tenant_id = $1 AND session_id = $2
                """,
                tenant_id,
                session_id,
            )
        if scope_row is None or str(scope_row['erasure_state']) != 'active':
            raise PermissionError('delivery-session-erased')
        generation = int(scope_row['generation'])
        if expected_generation is not None and generation != int(expected_generation):
            raise PermissionError('delivery-generation-mismatch')
        await conn.execute(
            """
            INSERT INTO veronica_delivery_owners (owner_hash, tenant_id, session_id, generation, principal_id)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (owner_hash) DO NOTHING
            """,
            owner_hash,
            tenant_id,
            session_id,
            generation,
            principal_id,
        )
        owner_row = await conn.fetchrow(
            """
            SELECT generation, tenant_id, session_id, principal_id FROM veronica_delivery_owners
            WHERE owner_hash = $1
            """,
            owner_hash,
        )
        if (
            owner_row is None
            or int(owner_row['generation']) != generation
            or str(owner_row['tenant_id']) != tenant_id
            or str(owner_row['session_id']) != session_id
            or str(owner_row['principal_id']) != principal_id
        ):
            raise PermissionError('delivery-owner-generation-mismatch')
        return generation

    @staticmethod
    def _row_to_catalog(row: Any) -> CatalogRecord:
        return CatalogRecord(
            owner_hash=str(row['owner_hash']),
            generation=int(row['generation']),
            revision=str(row['revision']),
            request=str(row['request']),
            ordinal=int(row['ordinal']),
            status=str(row['status']),
            withdrawal_pending_reason=(
                str(row['withdrawal_pending_reason'])
                if row['withdrawal_pending_reason'] is not None
                else None
            ),
            document=str(row['document']),
            entry=str(row['entry']) if row['entry'] is not None else None,
            authority_bundle_seq=int(row['authority_bundle_seq']),
            withdrawal_intent_seq=int(row['withdrawal_intent_seq']) if 'withdrawal_intent_seq' in row else 0,
            path=str(row['path']) if 'path' in row and row['path'] is not None else '',
        )

    @staticmethod
    def _row_to_bundle(row: Any) -> AuthorityBundle:
        w = row['withdrawals_db_bytes']
        return AuthorityBundle(
            owner_hash=str(row['owner_hash']),
            generation=int(row['generation']),
            revision=str(row['revision']),
            bundle_seq=int(row['bundle_seq']),
            subject_digest=str(row['subject_digest']),
            decision_digest=str(row['decision_digest']),
            bundle_sha256=str(row['bundle_sha256']),
            scan_db_bytes=bytes(row['scan_db_bytes']),
            eligibility_db_bytes=bytes(row['eligibility_db_bytes']),
            withdrawals_db_bytes=bytes(w) if w is not None else None,
        )

    def capture_active_generation(self, owner: Tuple[str, str, str]) -> int:
        """Capture the current active session generation before executing sandbox I/O outside locks."""
        tenant_id, _principal_id, session_id = owner

        async def _op() -> int:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sk1, sk2 = delivery_session_lock_keys(tenant_id, session_id)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', sk1, sk2)
                    row = await conn.fetchrow(
                        """
                        SELECT generation, erasure_state FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if row is None:
                        await conn.execute(
                            """
                            INSERT INTO veronica_delivery_scopes (tenant_id, session_id, generation, erasure_state, erased_at)
                            VALUES ($1, $2, 1, 'active', NULL)
                            ON CONFLICT (tenant_id, session_id) DO NOTHING
                            """,
                            tenant_id,
                            session_id,
                        )
                        row = await conn.fetchrow(
                            """
                            SELECT generation, erasure_state FROM veronica_delivery_scopes
                            WHERE tenant_id = $1 AND session_id = $2
                            """,
                            tenant_id,
                            session_id,
                        )
                    if row is None or str(row['erasure_state']) != 'active':
                        raise PermissionError('delivery-session-erased')
                    return int(row['generation'])

        return self._run(_op())

    def bind_task(
        self,
        owner: Tuple[str, str, str],
        task: str,
        rules_json: str,
    ) -> Tuple[str, Optional[Tuple[str, str, str]]]:
        """Atomically persist immutable task criteria on first bind and return `(saved_rules_json, skill_tuple)`."""

        async def _op() -> Tuple[str, Optional[Tuple[str, str, str]]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_task_meta (owner_hash, generation, kind, task_key, payload_json)
                        VALUES ($1, $2, 'criteria', $3, $4)
                        ON CONFLICT (owner_hash, kind, task_key) DO NOTHING
                        """,
                        owner_hash,
                        generation,
                        task,
                        rules_json,
                    )
                    crit_row = await conn.fetchrow(
                        """
                        SELECT payload_json FROM veronica_delivery_task_meta
                        WHERE owner_hash = $1 AND kind = 'criteria' AND task_key = $2
                        """,
                        owner_hash,
                        task,
                    )
                    if crit_row is None:
                        raise PermissionError('delivery-task-criteria-missing')
                    skill_row = await conn.fetchrow(
                        """
                        SELECT payload_json FROM veronica_delivery_task_meta
                        WHERE owner_hash = $1 AND kind = 'task_skills' AND task_key = $2
                        """,
                        owner_hash,
                        task,
                    )
                    skill_tuple: Optional[Tuple[str, str, str]] = None
                    if skill_row is not None:
                        parsed = json.loads(str(skill_row['payload_json']))
                        skill_tuple = (str(parsed['name']), str(parsed['version']), str(parsed['revision']))
                    return str(crit_row['payload_json']), skill_tuple

        return self._run(_op())

    def bind_safety(self, owner: Tuple[str, str, str], task: str, proofs_json: str) -> None:
        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_task_meta (owner_hash, generation, kind, task_key, payload_json)
                        VALUES ($1, $2, 'skill_proofs', $3, $4)
                        ON CONFLICT (owner_hash, kind, task_key) DO NOTHING
                        """,
                        owner_hash,
                        generation,
                        task,
                        proofs_json,
                    )
                    row = await conn.fetchrow(
                        """
                        SELECT payload_json FROM veronica_delivery_task_meta
                        WHERE owner_hash = $1 AND kind = 'skill_proofs' AND task_key = $2
                        """,
                        owner_hash,
                        task,
                    )
                    if row is None or str(row['payload_json']) != proofs_json:
                        raise PermissionError('skill-decision-changed')

        self._run(_op())

    def activate_skill(
        self,
        owner: Tuple[str, str, str],
        task: str,
        name: str,
        version: str,
        revision: str,
        proofs_json: str,
    ) -> Tuple[str, str, str]:
        skill_payload = json.dumps({'name': name, 'version': version, 'revision': revision}, sort_keys=True)

        async def _op() -> Tuple[str, str, str]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_task_meta (owner_hash, generation, kind, task_key, payload_json)
                        VALUES ($1, $2, 'task_skills', $3, $4)
                        ON CONFLICT (owner_hash, kind, task_key) DO NOTHING
                        """,
                        owner_hash,
                        generation,
                        task,
                        skill_payload,
                    )
                    srow = await conn.fetchrow(
                        """
                        SELECT payload_json FROM veronica_delivery_task_meta
                        WHERE owner_hash = $1 AND kind = 'task_skills' AND task_key = $2
                        """,
                        owner_hash,
                        task,
                    )
                    if srow is None:
                        raise PermissionError('task-skill-locked')
                    parsed = json.loads(str(srow['payload_json']))
                    saved = (str(parsed['name']), str(parsed['version']), str(parsed['revision']))
                    if saved != (name, version, revision):
                        raise PermissionError('task-skill-locked')
                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_task_meta (owner_hash, generation, kind, task_key, payload_json)
                        VALUES ($1, $2, 'skill_proofs', $3, $4)
                        ON CONFLICT (owner_hash, kind, task_key) DO NOTHING
                        """,
                        owner_hash,
                        generation,
                        task,
                        proofs_json,
                    )
                    prow = await conn.fetchrow(
                        """
                        SELECT payload_json FROM veronica_delivery_task_meta
                        WHERE owner_hash = $1 AND kind = 'skill_proofs' AND task_key = $2
                        """,
                        owner_hash,
                        task,
                    )
                    if prow is None or str(prow['payload_json']) != proofs_json:
                        raise PermissionError('skill-decision-changed')
                    return saved

        return self._run(_op())

    def prepare_publish_context(
        self,
        *,
        owner: Tuple[str, str, str],
        expected_generation: int,
        request: str,
        payload: str,
        path: str,
        turn_id: str,
        task: Optional[str],
        expected_skill: Optional[Tuple[str, str, str]],
        previous_revision: Optional[str],
        active_entries: Iterable[str],
        pending_revisions: Iterable[str],
    ) -> PublishContext:
        """Read-only REPEATABLE READ snapshot preparing ordinal & bounded indexed head lookup outside PG locks."""
        tenant_id, _principal_id, session_id = owner
        owner_hash = compute_owner_hash(owner)
        active_list = list(active_entries)
        active_set = set(active_list)
        pending_list = list(pending_revisions)
        pending_set = set(pending_list)

        async def _op() -> PublishContext:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    scope_row = await conn.fetchrow(
                        """
                        SELECT generation, erasure_state FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if scope_row is None or str(scope_row['erasure_state']) != 'active':
                        raise PermissionError('delivery-session-erased')
                    generation = int(scope_row['generation'])
                    if generation != int(expected_generation):
                        raise PermissionError('delivery-generation-mismatch')

                    if task:
                        srow = await conn.fetchrow(
                            """
                            SELECT payload_json FROM veronica_delivery_task_meta
                            WHERE owner_hash = $1 AND kind = 'task_skills' AND task_key = $2
                            """,
                            owner_hash,
                            task,
                        )
                        current_skill: Optional[Tuple[str, str, str]] = None
                        if srow is not None:
                            parsed = json.loads(str(srow['payload_json']))
                            current_skill = (str(parsed['name']), str(parsed['version']), str(parsed['revision']))
                        if current_skill != expected_skill:
                            raise PermissionError('task-skill-changed')

                    found = await conn.fetchrow(
                        """
                        SELECT document FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND request = $2
                        """,
                        owner_hash,
                        request,
                    )
                    if found is not None:
                        existing = json.loads(str(found['document']))
                        if existing.get('payload') != payload:
                            raise ValueError('delivery-idempotency-conflict')
                        return PublishContext(
                            owner_hash=owner_hash,
                            generation=generation,
                            existing_row=existing,
                            prev_row=None,
                            expected_max_ordinal=0,
                        )

                    ord_row = await conn.fetchrow(
                        """
                        SELECT COALESCE(MAX(ordinal), 0) AS max_ord
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2
                        """,
                        owner_hash,
                        generation,
                    )
                    max_ordinal = int(ord_row['max_ord']) if ord_row is not None else 0

                    prev: Optional[Dict[str, Any]] = None
                    if previous_revision is not None:
                        prev_row = await conn.fetchrow(
                            """
                            SELECT document, entry FROM veronica_delivery_catalog
                            WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                            """,
                            owner_hash,
                            generation,
                            previous_revision,
                        )
                        if prev_row is None:
                            raise KeyError('delivery-not-found')
                        candidate = json.loads(str(prev_row['document']))
                        if not (
                            prev_row['entry'] in active_set
                            or (not turn_id and not candidate.get('turn_id'))
                            or candidate.get('revision_id') in pending_set
                        ):
                            raise PermissionError('delivery-previous-not-active')
                        prev = candidate
                    else:
                        # Bounded indexed head lookup by (owner_hash, path, ordinal DESC).
                        candidates = await conn.fetch(
                            """
                            SELECT document, entry FROM veronica_delivery_catalog
                            WHERE owner_hash = $1
                              AND generation = $2
                              AND path = $3
                              AND (
                                  entry = ANY($4::text[])
                                  OR revision = ANY($5::text[])
                                  OR $6 = ''
                              )
                            ORDER BY ordinal DESC
                            LIMIT 64
                            """,
                            owner_hash,
                            generation,
                            path,
                            active_list,
                            pending_list,
                            turn_id,
                        )
                        for cand_row in candidates:
                            candidate = json.loads(str(cand_row['document']))
                            if (
                                cand_row['entry'] in active_set
                                or (not turn_id and not candidate.get('turn_id'))
                                or candidate.get('revision_id') in pending_set
                            ):
                                prev = candidate
                                break

                    return PublishContext(
                        owner_hash=owner_hash,
                        generation=generation,
                        existing_row=None,
                        prev_row=prev,
                        expected_max_ordinal=max_ordinal,
                    )

        return self._run(_op())

    def commit_prepared_publish(
        self,
        *,
        owner: Tuple[str, str, str],
        expected_generation: int,
        expected_max_ordinal: int,
        request: str,
        payload: str,
        path: str,
        task: Optional[str],
        expected_skill: Optional[Tuple[str, str, str]],
        previous_revision: Optional[str],
        row: Dict[str, Any],
        ordinal: int,
        bundle: AuthorityBundle,
        blob_entries: Sequence[Tuple[str, int, str, List[Tuple[int, str, bytes]]]],
        created_at: int,
        authorize: Optional[Callable[[], Any]] = None,
    ) -> Tuple[str, Optional[Dict[str, Any]]]:
        """Short, pure-SQL CAS commit transaction (no SQLite I/O or external callbacks under PG locks).

        Returns `('created', row)`, `('existing', existing_row)`, or `('retry', None)` on ordinal CAS conflict.
        """

        async def _op() -> Tuple[str, Optional[Dict[str, Any]]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(
                        conn,
                        owner,
                        owner_hash,
                        expected_generation=expected_generation,
                    )
                    if bundle.owner_hash != owner_hash or int(bundle.generation) != generation:
                        raise PermissionError('delivery-authority-bundle-mismatch')

                    if task:
                        srow = await conn.fetchrow(
                            """
                            SELECT payload_json FROM veronica_delivery_task_meta
                            WHERE owner_hash = $1 AND kind = 'task_skills' AND task_key = $2
                            """,
                            owner_hash,
                            task,
                        )
                        current_skill: Optional[Tuple[str, str, str]] = None
                        if srow is not None:
                            parsed = json.loads(str(srow['payload_json']))
                            current_skill = (str(parsed['name']), str(parsed['version']), str(parsed['revision']))
                        if current_skill != expected_skill:
                            raise PermissionError('task-skill-changed')

                    found = await conn.fetchrow(
                        """
                        SELECT document FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND request = $2
                        """,
                        owner_hash,
                        request,
                    )
                    if found is not None:
                        existing = json.loads(str(found['document']))
                        if existing.get('payload') != payload:
                            raise ValueError('delivery-idempotency-conflict')
                        return 'existing', existing

                    ord_row = await conn.fetchrow(
                        """
                        SELECT COALESCE(MAX(ordinal), 0) AS max_ord
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2
                        """,
                        owner_hash,
                        generation,
                    )
                    current_max = int(ord_row['max_ord']) if ord_row is not None else 0
                    if current_max != int(expected_max_ordinal) or int(ordinal) != current_max + 1:
                        return 'retry', None

                    if previous_revision is not None:
                        prev_exists = await conn.fetchrow(
                            """
                            SELECT 1 FROM veronica_delivery_catalog
                            WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                            """,
                            owner_hash,
                            generation,
                            previous_revision,
                        )
                        if prev_exists is None:
                            raise KeyError('delivery-not-found')

                    if authorize is not None:
                        if await asyncio.to_thread(authorize) is not True:
                            raise PermissionError('delivery-forbidden')

                    for blob_id, byte_length, sha256_hex, chunks in blob_entries:
                        validate_revision_id(blob_id)
                        await conn.execute(
                            """
                            INSERT INTO veronica_delivery_blobs (
                                owner_hash, generation, blob_id, byte_length, sha256, chunk_count, created_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                            """,
                            owner_hash,
                            generation,
                            blob_id,
                            int(byte_length),
                            sha256_hex,
                            len(chunks),
                            int(created_at),
                        )
                        for chunk_index, chunk_sha256, chunk_bytes in chunks:
                            await conn.execute(
                                """
                                INSERT INTO veronica_delivery_blob_chunks (
                                    owner_hash, blob_id, chunk_index, chunk_sha256, chunk_bytes
                                ) VALUES ($1, $2, $3, $4, $5)
                                """,
                                owner_hash,
                                blob_id,
                                int(chunk_index),
                                chunk_sha256,
                                chunk_bytes,
                            )

                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_authority_bundles (
                            owner_hash, generation, revision, bundle_seq,
                            subject_digest, decision_digest, bundle_sha256,
                            scan_db_bytes, eligibility_db_bytes, withdrawals_db_bytes
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                        """,
                        bundle.owner_hash,
                        bundle.generation,
                        bundle.revision,
                        bundle.bundle_seq,
                        bundle.subject_digest,
                        bundle.decision_digest,
                        bundle.bundle_sha256,
                        bundle.scan_db_bytes,
                        bundle.eligibility_db_bytes,
                        bundle.withdrawals_db_bytes,
                    )

                    await conn.execute(
                        """
                        INSERT INTO veronica_delivery_catalog (
                            owner_hash, generation, revision, request, ordinal, path,
                            status, withdrawal_pending_reason, withdrawal_intent_seq,
                            document, entry, authority_bundle_seq
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, NULL, 0, $8, NULL, $9)
                        """,
                        owner_hash,
                        generation,
                        row['revision_id'],
                        request,
                        int(ordinal),
                        path,
                        str(row['status']),
                        json.dumps(row),
                        bundle.bundle_seq,
                    )
                    return 'created', row

        return self._run(_op())

    def fetch_revision_with_bundle(
        self,
        owner: Tuple[str, str, str],
        revision: str,
    ) -> Optional[Tuple[CatalogRecord, Optional[AuthorityBundle]]]:
        """Consistent REPEATABLE READ snapshot of catalog row + authority bundle for an active scope."""
        tenant_id, _principal_id, session_id = owner
        owner_hash = compute_owner_hash(owner)

        async def _op() -> Optional[Tuple[CatalogRecord, Optional[AuthorityBundle]]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    scope_row = await conn.fetchrow(
                        """
                        SELECT generation, erasure_state FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if scope_row is None or str(scope_row['erasure_state']) != 'active':
                        return None
                    generation = int(scope_row['generation'])
                    cat_row = await conn.fetchrow(
                        """
                        SELECT owner_hash, generation, revision, request, ordinal, path,
                               status, withdrawal_pending_reason, withdrawal_intent_seq,
                               document, entry, authority_bundle_seq
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND revision = $2 AND generation = $3
                        """,
                        owner_hash,
                        revision,
                        generation,
                    )
                    if cat_row is None:
                        return None
                    bundle_row = await conn.fetchrow(
                        """
                        SELECT owner_hash, generation, revision, bundle_seq,
                               subject_digest, decision_digest, bundle_sha256,
                               scan_db_bytes, eligibility_db_bytes, withdrawals_db_bytes
                        FROM veronica_delivery_authority_bundles
                        WHERE owner_hash = $1 AND revision = $2 AND generation = $3
                        """,
                        owner_hash,
                        revision,
                        generation,
                    )
                    return (
                        self._row_to_catalog(cat_row),
                        self._row_to_bundle(bundle_row) if bundle_row is not None else None,
                    )

        return self._run(_op())

    def fetch_catalog_rows(self, owner: Tuple[str, str, str]) -> List[CatalogRecord]:
        """Consistent REPEATABLE READ snapshot of all active-generation catalog rows ordered by ordinal."""
        tenant_id, _principal_id, session_id = owner
        owner_hash = compute_owner_hash(owner)

        async def _op() -> List[CatalogRecord]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    scope_row = await conn.fetchrow(
                        """
                        SELECT generation, erasure_state FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if scope_row is None or str(scope_row['erasure_state']) != 'active':
                        return []
                    generation = int(scope_row['generation'])
                    rows = await conn.fetch(
                        """
                        SELECT owner_hash, generation, revision, request, ordinal, path,
                               status, withdrawal_pending_reason, withdrawal_intent_seq,
                               document, entry, authority_bundle_seq
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2
                        ORDER BY ordinal ASC
                        """,
                        owner_hash,
                        generation,
                    )
                    return [self._row_to_catalog(r) for r in rows]

        return self._run(_op())

    def bind_catalog_entry(self, owner: Tuple[str, str, str], revision: str, entry_id: str) -> None:
        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    await conn.execute(
                        """
                        UPDATE veronica_delivery_catalog
                        SET entry = $1
                        WHERE owner_hash = $2 AND generation = $3 AND revision = $4 AND entry IS NULL
                        """,
                        entry_id,
                        owner_hash,
                        generation,
                        revision,
                    )

        self._run(_op())

    def mark_withdrawal_pending(
        self,
        owner: Tuple[str, str, str],
        revision: str,
        reason: str,
    ) -> CatalogRecord:
        """Phase 1 of durable crash-safe withdrawal: persist `withdrawal_pending_reason` first.

        Immediately blocks content reads across ALL replicas before r36 decision mutation runs.
        Never downgrades a permanently `deleted` revision.
        """
        if reason not in ('revoked', 'quarantined', 'deleted', 'expired'):
            raise ValueError('invalid-withdrawal')

        async def _op() -> CatalogRecord:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    cat_row = await conn.fetchrow(
                        """
                        SELECT owner_hash, generation, revision, request, ordinal, path,
                               status, withdrawal_pending_reason, withdrawal_intent_seq,
                               document, entry, authority_bundle_seq
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                        """,
                        owner_hash,
                        generation,
                        revision,
                    )
                    if cat_row is None:
                        raise KeyError('delivery-not-found')
                    doc = json.loads(str(cat_row['document']))
                    current_reason = doc.get('reason')
                    current_pending = (
                        str(cat_row['withdrawal_pending_reason'])
                        if cat_row['withdrawal_pending_reason'] is not None
                        else None
                    )
                    # `deleted` is permanently irreversible; ensure blobs stay purged.
                    if current_reason == 'deleted':
                        purge_ids = [revision, *[a['asset_id'] for a in doc.get('assets', [])]]
                        for bid in purge_ids:
                            await conn.execute(
                                'DELETE FROM veronica_delivery_blobs WHERE owner_hash = $1 AND blob_id = $2',
                                owner_hash,
                                bid,
                            )
                        if current_pending is not None:
                            await conn.execute(
                                """
                                UPDATE veronica_delivery_catalog
                                SET withdrawal_pending_reason = NULL,
                                    withdrawal_intent_seq = withdrawal_intent_seq + 1
                                WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                                """,
                                owner_hash,
                                generation,
                                revision,
                            )
                        refreshed = await conn.fetchrow(
                            """
                            SELECT owner_hash, generation, revision, request, ordinal, path,
                                   status, withdrawal_pending_reason, withdrawal_intent_seq,
                                   document, entry, authority_bundle_seq
                            FROM veronica_delivery_catalog
                            WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                            """,
                            owner_hash,
                            generation,
                            revision,
                        )
                        assert refreshed is not None
                        return self._row_to_catalog(refreshed)

                    if current_reason == reason and str(cat_row['status']) == 'revoked' and current_pending is None:
                        return self._row_to_catalog(cat_row)

                    # Strict priority: `deleted` dominates all lower-priority withdrawals and can never be downgraded.
                    target_pending = 'deleted' if (current_pending == 'deleted' or reason == 'deleted') else reason
                    if target_pending != current_pending:
                        await conn.execute(
                            """
                            UPDATE veronica_delivery_catalog
                            SET withdrawal_pending_reason = $1,
                                withdrawal_intent_seq = withdrawal_intent_seq + 1
                            WHERE owner_hash = $2 AND generation = $3 AND revision = $4
                            """,
                            target_pending,
                            owner_hash,
                            generation,
                            revision,
                        )
                    refreshed = await conn.fetchrow(
                        """
                        SELECT owner_hash, generation, revision, request, ordinal, path,
                               status, withdrawal_pending_reason, withdrawal_intent_seq,
                               document, entry, authority_bundle_seq
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                        """,
                        owner_hash,
                        generation,
                        revision,
                    )
                    assert refreshed is not None
                    return self._row_to_catalog(refreshed)

        return self._run(_op())

    def commit_withdrawal_and_bundle(
        self,
        *,
        owner: Tuple[str, str, str],
        revision: str,
        expected_bundle_seq: int,
        expected_withdrawal_pending_reason: Optional[str],
        expected_withdrawal_intent_seq: int,
        new_row: Dict[str, Any],
        new_bundle: AuthorityBundle,
        purge_blob_ids: Sequence[str] = (),
    ) -> bool:
        """Phase 3 of durable crash-safe withdrawal: atomic CAS on `bundle_seq` + `withdrawal_intent_seq` + `withdrawal_pending_reason`.

        Returns True if CAS succeeded; returns False if another replica advanced `bundle_seq` or
        upgraded `withdrawal_pending_reason` (e.g. a concurrent `deleted` intent).
        """
        if int(new_bundle.bundle_seq) != int(expected_bundle_seq) + 1:
            raise PermissionError('delivery-authority-bundle-seq-invalid')

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    owner_hash = await self._lock_scope_and_owner(conn, owner)
                    generation = await self._ensure_active_scope_and_owner_locked(conn, owner, owner_hash)
                    if new_bundle.owner_hash != owner_hash or int(new_bundle.generation) != generation:
                        raise PermissionError('delivery-authority-bundle-mismatch')

                    cur_cat = await conn.fetchrow(
                        """
                        SELECT authority_bundle_seq, withdrawal_pending_reason, withdrawal_intent_seq
                        FROM veronica_delivery_catalog
                        WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                        """,
                        owner_hash,
                        generation,
                        revision,
                    )
                    if cur_cat is None:
                        raise KeyError('delivery-not-found')
                    cur_pending = (
                        str(cur_cat['withdrawal_pending_reason'])
                        if cur_cat['withdrawal_pending_reason'] is not None
                        else None
                    )
                    # Never allow a non-deleted commit to overwrite or clear a `deleted` intent!
                    if cur_pending == 'deleted' and new_row.get('reason') != 'deleted':
                        return False
                    if (
                        int(cur_cat['authority_bundle_seq']) != int(expected_bundle_seq)
                        or int(cur_cat['withdrawal_intent_seq']) != int(expected_withdrawal_intent_seq)
                        or cur_pending != expected_withdrawal_pending_reason
                    ):
                        return False

                    bundle_status = await conn.execute(
                        """
                        UPDATE veronica_delivery_authority_bundles
                        SET bundle_seq = $1,
                            subject_digest = $2,
                            decision_digest = $3,
                            bundle_sha256 = $4,
                            scan_db_bytes = $5,
                            eligibility_db_bytes = $6,
                            withdrawals_db_bytes = $7
                        WHERE owner_hash = $8 AND generation = $9 AND revision = $10 AND bundle_seq = $11
                        """,
                        new_bundle.bundle_seq,
                        new_bundle.subject_digest,
                        new_bundle.decision_digest,
                        new_bundle.bundle_sha256,
                        new_bundle.scan_db_bytes,
                        new_bundle.eligibility_db_bytes,
                        new_bundle.withdrawals_db_bytes,
                        owner_hash,
                        generation,
                        revision,
                        int(expected_bundle_seq),
                    )
                    if _parse_pg_rowcount(bundle_status) != 1:
                        return False

                    cat_status = await conn.execute(
                        """
                        UPDATE veronica_delivery_catalog
                        SET status = $1,
                            withdrawal_pending_reason = NULL,
                            document = $2,
                            authority_bundle_seq = $3
                        WHERE owner_hash = $4
                          AND generation = $5
                          AND revision = $6
                          AND authority_bundle_seq = $7
                          AND withdrawal_intent_seq = $8
                          AND withdrawal_pending_reason IS NOT DISTINCT FROM $9
                        """,
                        str(new_row['status']),
                        json.dumps(new_row),
                        new_bundle.bundle_seq,
                        owner_hash,
                        generation,
                        revision,
                        int(expected_bundle_seq),
                        int(expected_withdrawal_intent_seq),
                        expected_withdrawal_pending_reason,
                    )
                    if _parse_pg_rowcount(cat_status) != 1:
                        raise PermissionError('delivery-catalog-bundle-seq-drift')

                    for bid in purge_blob_ids:
                        validate_revision_id(bid)
                        await conn.execute(
                            'DELETE FROM veronica_delivery_blobs WHERE owner_hash = $1 AND blob_id = $2',
                            owner_hash,
                            bid,
                        )
                    return True

        return self._run(_op())

    def read_blob(
        self,
        owner: Tuple[str, str, str],
        blob_id: str,
        expected_size: int,
        expected_sha256: str,
        *,
        revision_for_liveness: Optional[str] = None,
    ) -> bytes:
        """Read and cryptographically verify an immutable chunked blob in a consistent REPEATABLE READ snapshot."""
        validate_revision_id(blob_id)
        if isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size < 0 or expected_size > MAX_BYTES:
            raise PermissionError('blob-mismatch')
        tenant_id, _principal_id, session_id = owner
        owner_hash = compute_owner_hash(owner)

        async def _op() -> bytes:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    scope_row = await conn.fetchrow(
                        """
                        SELECT generation, erasure_state FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if scope_row is None or str(scope_row['erasure_state']) != 'active':
                        raise PermissionError('delivery-unavailable')
                    generation = int(scope_row['generation'])

                    if revision_for_liveness is not None:
                        cat_row = await conn.fetchrow(
                            """
                            SELECT status, withdrawal_pending_reason FROM veronica_delivery_catalog
                            WHERE owner_hash = $1 AND generation = $2 AND revision = $3
                            """,
                            owner_hash,
                            generation,
                            revision_for_liveness,
                        )
                        if (
                            cat_row is None
                            or str(cat_row['status']) != 'available'
                            or cat_row['withdrawal_pending_reason'] is not None
                        ):
                            raise PermissionError('delivery-ineligible')

                    blob_row = await conn.fetchrow(
                        """
                        SELECT generation, byte_length, sha256, chunk_count
                        FROM veronica_delivery_blobs
                        WHERE owner_hash = $1 AND blob_id = $2
                        """,
                        owner_hash,
                        blob_id,
                    )
                    if blob_row is None:
                        raise PermissionError('delivery-unavailable')
                    if (
                        int(blob_row['generation']) != generation
                        or int(blob_row['byte_length']) != expected_size
                        or str(blob_row['sha256']) != expected_sha256
                        or int(blob_row['byte_length']) > MAX_BYTES
                    ):
                        raise PermissionError('blob-mismatch')

                    chunk_count = int(blob_row['chunk_count'])
                    chunk_rows = await conn.fetch(
                        """
                        SELECT chunk_index, chunk_sha256, chunk_bytes
                        FROM veronica_delivery_blob_chunks
                        WHERE owner_hash = $1 AND blob_id = $2
                        ORDER BY chunk_index ASC
                        """,
                        owner_hash,
                        blob_id,
                    )
                    if len(chunk_rows) != chunk_count:
                        raise PermissionError('blob-mismatch')

                    out = bytearray()
                    total_hasher = hashlib.sha256()
                    for expected_idx, cr in enumerate(chunk_rows):
                        if int(cr['chunk_index']) != expected_idx:
                            raise PermissionError('blob-mismatch')
                        piece = bytes(cr['chunk_bytes'])
                        if hashlib.sha256(piece).hexdigest() != str(cr['chunk_sha256']):
                            raise PermissionError('blob-mismatch')
                        out.extend(piece)
                        if len(out) > expected_size:
                            raise PermissionError('blob-mismatch')
                        total_hasher.update(piece)

                    if len(out) != expected_size or total_hasher.hexdigest() != expected_sha256:
                        raise PermissionError('blob-mismatch')
                    return bytes(out)

        return self._run(_op())

    def erase_session(self, tenant_id: str, session_id: str) -> Dict[str, Any]:
        """Session-wide multi-owner atomic erasure.

        Acquires `session_scope_key` then every owner lock in sorted `owner_hash` order,
        advances `generation`, marks `erasure_state = 'erased'`, and deletes ALL owners,
        catalog entries, task metadata, blobs, blob chunks, and authority bundles across
        every principal in `(tenant_id, session_id)`.
        """
        now = int(time.time())

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    sk1, sk2 = delivery_session_lock_keys(tenant_id, session_id)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', sk1, sk2)
                    scope_row = await conn.fetchrow(
                        """
                        SELECT generation FROM veronica_delivery_scopes
                        WHERE tenant_id = $1 AND session_id = $2
                        """,
                        tenant_id,
                        session_id,
                    )
                    if scope_row is None:
                        new_generation = 2
                        await conn.execute(
                            """
                            INSERT INTO veronica_delivery_scopes (
                                tenant_id, session_id, generation, erasure_state, erased_at
                            ) VALUES ($1, $2, $3, 'erased', $4)
                            """,
                            tenant_id,
                            session_id,
                            new_generation,
                            now,
                        )
                    else:
                        new_generation = int(scope_row['generation']) + 1
                        await conn.execute(
                            """
                            UPDATE veronica_delivery_scopes
                            SET generation = $1, erasure_state = 'erased', erased_at = $2
                            WHERE tenant_id = $3 AND session_id = $4
                            """,
                            new_generation,
                            now,
                            tenant_id,
                            session_id,
                        )

                    owner_rows = await conn.fetch(
                        """
                        SELECT owner_hash FROM veronica_delivery_owners
                        WHERE tenant_id = $1 AND session_id = $2
                        ORDER BY owner_hash ASC
                        """,
                        tenant_id,
                        session_id,
                    )
                    owner_hashes = [str(r['owner_hash']) for r in owner_rows]
                    for oh in owner_hashes:
                        ok1, ok2 = delivery_owner_lock_keys(oh)
                        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', ok1, ok2)

                    if owner_hashes:
                        await conn.execute(
                            'DELETE FROM veronica_delivery_blob_chunks WHERE owner_hash = ANY($1::text[])',
                            owner_hashes,
                        )
                        await conn.execute(
                            'DELETE FROM veronica_delivery_blobs WHERE owner_hash = ANY($1::text[])',
                            owner_hashes,
                        )
                        await conn.execute(
                            'DELETE FROM veronica_delivery_authority_bundles WHERE owner_hash = ANY($1::text[])',
                            owner_hashes,
                        )
                        await conn.execute(
                            'DELETE FROM veronica_delivery_catalog WHERE owner_hash = ANY($1::text[])',
                            owner_hashes,
                        )
                        await conn.execute(
                            'DELETE FROM veronica_delivery_task_meta WHERE owner_hash = ANY($1::text[])',
                            owner_hashes,
                        )
                        await conn.execute(
                            'DELETE FROM veronica_delivery_owners WHERE tenant_id = $1 AND session_id = $2',
                            tenant_id,
                            session_id,
                        )

                    return {
                        'tenant_id': tenant_id,
                        'session_id': session_id,
                        'generation': new_generation,
                        'erasure_state': 'erased',
                        'erased_at': now,
                        'erased_owners': len(owner_hashes),
                    }

        return self._run(_op())
