"""Option A3 lazy-import PostgreSQL `AgentStorePort` adapter over Apache-2.0 `asyncpg` (CT691).

Isolates all `asyncpg` connections and SQL details behind the framework-free `AgentStorePort`
Protocol so `GovernedAgentLlmRunner` runs identically on single-node SQLite WAL (Option A2)
or multi-host PostgreSQL (Option A3) with zero driver objects leaking into domain logic.

License compliance: `asyncpg` is Apache-2.0 (zero GPL/LGPL), lazily imported so bare stdlib
deployments keep `pyproject.toml: dependencies = []`.
Honesty boundary: Option A3 adapter prototype does NOT alter formal Gate status.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import hashlib
import json
import math
import os
import re
import secrets
import socket
import struct
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.postgres_runtime import (
    PostgresCommitOutcomeUnknownError,
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.adapters.store_boundary import (
    AGENT_STORE_FILENAMES,
    MAX_SESSION_TREE_DEPTH,
    MAX_SESSION_TREE_ENTRIES,
    compute_session_tombstone_digest,
    compute_session_tombstone_v2_digest,
)
from veronica.lock_pool import RefCountedLockPool


_SAFE_TENANT_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')


def _advisory_lock_keys(scope: str) -> Tuple[int, int]:
    """Derive deterministic signed int32 key pair for PostgreSQL `pg_advisory_*lock(int4, int4)`."""
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_SCHEMA_INIT_LOCK_KEYS = _advisory_lock_keys('veronica:pg:schema_init:v1')
_TIMEOUT_ERRORS = (
    TimeoutError,
    asyncio.TimeoutError,
    concurrent.futures.TimeoutError,
    socket.timeout,
)
_NON_NETWORK_OS_ERRORS = (
    PermissionError,
    FileNotFoundError,
    FileExistsError,
    IsADirectoryError,
    NotADirectoryError,
    ChildProcessError,
    ProcessLookupError,
)
_STALE_PG_EXCEPTION_NAMES = frozenset({
    'ConnectionDoesNotExistError',
    'CannotConnectNowError',
    'AdminShutdownError',
    'CrashShutdownError',
    'PostgresConnectionError',
    'ConnectionFailureError',
})


def _is_conn_closed(conn: Any) -> bool:
    is_closed_fn = getattr(conn, 'is_closed', None)
    if not callable(is_closed_fn):
        return False
    try:
        return bool(is_closed_fn())
    except Exception:
        return True


def _is_stale_connection_error(exc: BaseException, conn: Any) -> bool:
    if not isinstance(exc, Exception) or isinstance(exc, _TIMEOUT_ERRORS) or isinstance(exc, _NON_NETWORK_OS_ERRORS):
        return False
    if conn is not None and _is_conn_closed(conn):
        return True
    if isinstance(exc, (ConnectionError, EOFError, OSError)):
        return True
    sqlstate = getattr(exc, 'sqlstate', None)
    if isinstance(sqlstate, str) and (sqlstate.startswith('08') or sqlstate in ('57P01', '57P02', '57P03')):
        return True
    cls_name = type(exc).__name__
    if cls_name in _STALE_PG_EXCEPTION_NAMES:
        return True
    if cls_name == 'InterfaceError':
        msg = str(exc).lower()
        if 'closed' in msg or 'connection' in msg:
            return True
    return False


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _validate_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('postgres-invalid-dsn')
    return cleaned


def _redact_dsn(dsn: str) -> str:
    parsed = urlparse.urlsplit(dsn)
    host = parsed.hostname or ''
    port = f':{parsed.port}' if parsed.port else ''
    path = parsed.path or ''
    return f'{parsed.scheme}://{host}{port}{path}'


def ping_postgres_dsn(dsn: str, *, timeout: float = 3.0) -> Tuple[bool, str]:
    """Fail-closed live PostgreSQL readiness probe (`SELECT 1`), zero DSN/password leakage.

    Safe to invoke both synchronously and from inside a running asyncio event loop
    (e.g. ASGI / uvicorn) via a dedicated short-lived event loop thread.
    """
    cleaned = _validate_postgres_dsn(dsn)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(float(timeout)) or float(timeout) <= 0:
        raise ValueError('postgres-invalid-timeout')
    timeout_s = float(timeout)
    try:
        import asyncpg
    except ImportError:
        return False, 'postgres-asyncpg-dependency-missing'

    result: list = [False, 'postgres-unreachable']

    async def _probe() -> None:
        conn = None
        try:
            conn = await asyncio.wait_for(asyncpg.connect(dsn=cleaned, timeout=timeout_s), timeout=timeout_s)
            val = await asyncio.wait_for(conn.fetchval('SELECT 1'), timeout=timeout_s)
            if type(val) is int and val == 1:
                result[0] = True
                result[1] = 'ok'
        except Exception:
            result[0] = False
            result[1] = 'postgres-unreachable'
        finally:
            if conn is not None:
                try:
                    await asyncio.wait_for(conn.close(), timeout=min(timeout_s, 1.0))
                except Exception:
                    pass

    def _runner() -> None:
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_probe())
        except Exception:
            result[0] = False
            result[1] = 'postgres-unreachable'
        finally:
            try:
                loop.close()
            except Exception:
                pass

    t = threading.Thread(target=_runner, name='veronica-pg-ping', daemon=True)
    t.start()
    t.join(timeout=timeout_s * 2.0 + 1.0)
    if t.is_alive():
        return False, 'postgres-unreachable'
    return bool(result[0]), str(result[1])


def check_postgres_durable_nonce_table(dsn: str, *, timeout: float = 3.0) -> Tuple[bool, str]:
    """Fail-closed check that any existing `veronica_replay_nonces` table is WAL-logged (not UNLOGGED)."""
    cleaned = _validate_postgres_dsn(dsn)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(float(timeout)) or float(timeout) <= 0:
        raise ValueError('postgres-invalid-timeout')
    timeout_s = float(timeout)
    try:
        import asyncpg
    except ImportError:
        return False, 'postgres-asyncpg-dependency-missing'

    result: list = [False, 'postgres-unreachable']

    async def _probe() -> None:
        conn = None
        try:
            conn = await asyncio.wait_for(asyncpg.connect(dsn=cleaned, timeout=timeout_s), timeout=timeout_s)
            relp = await asyncio.wait_for(
                conn.fetchval("SELECT relpersistence::text FROM pg_class WHERE oid = to_regclass('veronica_replay_nonces')"),
                timeout=timeout_s,
            )
            if relp in ('u', b'u'):
                result[0] = False
                result[1] = 'nonce-store-existing-table-unlogged-migration-required'
            else:
                result[0] = True
                result[1] = 'ok'
        except Exception:
            result[0] = False
            result[1] = 'postgres-unreachable'
        finally:
            if conn is not None:
                try:
                    await asyncio.wait_for(conn.close(), timeout=min(timeout_s, 1.0))
                except Exception:
                    pass

    def _runner() -> None:
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_probe())
        except Exception:
            result[0] = False
            result[1] = 'postgres-unreachable'
        finally:
            try:
                loop.close()
            except Exception:
                pass

    t = threading.Thread(target=_runner, name='veronica-pg-nonce-check', daemon=True)
    t.start()
    t.join(timeout=timeout_s * 2.0 + 1.0)
    if t.is_alive():
        return False, 'postgres-unreachable'
    return bool(result[0]), str(result[1])


class PostgresAgentStoreBundle:
    """Option A3 `AgentStorePort` backed by PostgreSQL via lazy-imported Apache-2.0 `asyncpg`.

    All queries are strictly tenant-scoped (`WHERE tenant_id = $1`) so multiple tenants sharing
    a PostgreSQL cluster cannot read or mutate each other's grants, usage, or turn logs.
    """

    def __init__(self, dsn: str, tenant_id: str, *, connect_timeout: float = 10.0) -> None:
        self._dsn = _validate_postgres_dsn(dsn)
        if not isinstance(tenant_id, str) or _SAFE_TENANT_RE.fullmatch(tenant_id) is None:
            raise ValueError('postgres-invalid-tenant-id')
        if isinstance(connect_timeout, bool) or not isinstance(connect_timeout, (int, float)) or not math.isfinite(float(connect_timeout)) or float(connect_timeout) <= 0:
            raise ValueError('postgres-invalid-timeout')
        self._tenant_id = tenant_id
        self._timeout = float(connect_timeout)
        self._redacted = _redact_dsn(self._dsn)
        self._runtime_loop = get_postgres_runtime_loop()
        # Compatibility attributes: no per-tenant private event loop or thread is created.
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._conn: Any = None
        self._init_lock = threading.RLock()
        self._advisory_lock_guard = threading.RLock()
        self._advisory_lock_depth = 0
        self._tenant_lock_keys = _advisory_lock_keys(f'veronica:pg:tenant:{self._tenant_id}')
        self._closed = False

    def __repr__(self) -> str:
        return f"PostgresAgentStoreBundle(tenant_id={self._tenant_id!r}, dsn={self._redacted!r})"

    def _ensure_connected(self) -> Any:
        if self._closed:
            raise RuntimeError('postgres-store-closed')
        with self._init_lock:
            if self._closed:
                raise RuntimeError('postgres-store-closed')
            if self._conn is not None:
                if not _is_conn_closed(self._conn):
                    return self._conn
                if self._advisory_lock_depth > 0:
                    raise ConnectionError('postgres-advisory-lock-connection-lost')
                self._drop_connection()
            elif self._advisory_lock_depth > 0:
                raise ConnectionError('postgres-advisory-lock-connection-lost')
            try:
                self._conn = self._run(
                    self._runtime_loop.connect_session_lock_async(
                        self._dsn,
                        connect_timeout=self._timeout,
                    )
                )
                self._run(self._init_schemas())
                return self._conn
            except BaseException:
                self._drop_connection()
                raise

    def _run_db_op(self, op_factory: Callable[[Any], Any], *, idempotent_read: bool = False) -> Any:
        with self._advisory_lock_guard:
            max_attempts = 2 if (idempotent_read and self._advisory_lock_depth == 0) else 1
            for attempt in range(max_attempts):
                conn = self._ensure_connected()
                try:
                    return self._run(op_factory(conn))
                except BaseException as exc:
                    if isinstance(exc, PostgresCommitOutcomeUnknownError):
                        self._drop_connection()
                        raise
                    stale = _is_stale_connection_error(exc, conn)
                    if stale and self._advisory_lock_depth == 0:
                        self._drop_connection()
                        if attempt + 1 < max_attempts and not self._closed:
                            continue
                    raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        wait_s = (self._timeout * 2) if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=wait_s)

    def _drop_connection(self) -> None:
        """Fail-closed disconnect current PostgreSQL session so any server advisory locks release immediately."""
        with self._init_lock:
            conn = self._conn
            self._conn = None
            if conn is not None:
                try:
                    self._runtime_loop.run(conn.close(), timeout=min(self._timeout, 2.0), cleanup_grace=1.0)
                except Exception:
                    term_fn = getattr(conn, 'terminate', None)
                    if callable(term_fn):
                        async def _do_terminate() -> None:
                            term_fn()

                        try:
                            self._runtime_loop.run(_do_terminate(), timeout=1.0, cleanup_grace=0.5)
                        except Exception:
                            pass

    async def _acquire_advisory_lock_bounded(self, conn: Any, k1: int, k2: int, wait_timeout: float) -> None:
        deadline = time.monotonic() + wait_timeout
        while True:
            got = await conn.fetchval('SELECT pg_try_advisory_lock($1, $2)', k1, k2)
            if got is True:
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('postgres-advisory-lock-timeout')
            await asyncio.sleep(min(0.02, remaining))

    @contextlib.contextmanager
    def tenant_operation_lock(self, *, wait_timeout: Optional[float] = None) -> Iterator[None]:
        """Acquire per-tenant PostgreSQL session advisory lock for cross-replica fencing.

        Uses bounded non-blocking `pg_try_advisory_lock` polling so lock-wait timeouts never
        orphan an in-flight `pg_advisory_lock` query. When the cached connection was closed or
        hits a stale-socket error before the lock is held (`depth == 0`), transparently drops
        and reconnects once so PostgreSQL restarts recover without transient 500s. If
        `pg_advisory_unlock` fails or returns false, fails closed by disconnecting the session.
        """
        lock_wait = self._timeout if wait_timeout is None else float(wait_timeout)
        if isinstance(wait_timeout, bool) or not math.isfinite(lock_wait) or lock_wait <= 0:
            raise ValueError('postgres-invalid-timeout')
        with self._advisory_lock_guard:
            acquired_here = False
            if self._advisory_lock_depth == 0:
                k1, k2 = self._tenant_lock_keys
                for attempt in range(2):
                    conn = self._ensure_connected()
                    try:
                        self._run(
                            self._acquire_advisory_lock_bounded(conn, k1, k2, lock_wait),
                            timeout=lock_wait + self._timeout,
                        )
                        break
                    except _TIMEOUT_ERRORS as exc:
                        if str(exc) != 'postgres-advisory-lock-timeout':
                            self._drop_connection()
                        raise
                    except BaseException as exc:
                        stale = _is_stale_connection_error(exc, conn)
                        self._drop_connection()
                        if attempt == 0 and stale and not self._closed:
                            continue
                        raise
                acquired_here = True
            else:
                self._ensure_connected()
            self._advisory_lock_depth += 1
            try:
                yield
            finally:
                self._advisory_lock_depth = max(0, self._advisory_lock_depth - 1)
                if acquired_here and self._advisory_lock_depth == 0 and not self._closed and self._conn is not None:
                    if _is_conn_closed(self._conn):
                        self._drop_connection()
                    else:
                        k1, k2 = self._tenant_lock_keys
                        try:
                            unlocked = self._run(
                                self._conn.fetchval('SELECT pg_advisory_unlock($1, $2)', k1, k2),
                                timeout=min(self._timeout, 5.0),
                            )
                            if unlocked is not True:
                                self._drop_connection()
                        except Exception:
                            self._drop_connection()

    async def _init_schemas(self) -> None:
        async with self._conn.transaction():
            await self._conn.execute(
                'SELECT pg_advisory_xact_lock($1, $2)',
                _SCHEMA_INIT_LOCK_KEYS[0],
                _SCHEMA_INIT_LOCK_KEYS[1],
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp03_agent_grants (
                    tenant_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    allowed_models_json TEXT NOT NULL,
                    budget_token_limit BIGINT NOT NULL,
                    max_tokens_per_call BIGINT NOT NULL,
                    state TEXT NOT NULL,
                    budget_frozen BOOLEAN NOT NULL DEFAULT FALSE,
                    PRIMARY KEY (tenant_id, grant_id)
                )
                """
            )
            await self._conn.execute(
                'ALTER TABLE bp03_agent_grants ADD COLUMN IF NOT EXISTS budget_frozen BOOLEAN NOT NULL DEFAULT FALSE'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp03r1_llm_usage_ledger (
                    seq BIGSERIAL PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    work_order_id TEXT NOT NULL,
                    provider_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    prompt_tokens BIGINT NOT NULL,
                    completion_tokens BIGINT NOT NULL,
                    total_tokens BIGINT NOT NULL,
                    response_digest TEXT NOT NULL,
                    entry_digest TEXT NOT NULL,
                    UNIQUE (tenant_id, turn_id)
                )
                """
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp03r1_agent_budget_reservations (
                    tenant_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    owner_epoch BIGINT NOT NULL DEFAULT 1,
                    reserved_tokens BIGINT NOT NULL,
                    state TEXT NOT NULL,
                    observed_usage BOOLEAN NOT NULL DEFAULT FALSE,
                    reason TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (tenant_id, turn_id)
                )
                """
            )
            await self._conn.execute(
                'ALTER TABLE bp03r1_agent_budget_reservations ADD COLUMN IF NOT EXISTS owner_epoch BIGINT NOT NULL DEFAULT 1'
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp03r1_budget_res_tgs ON bp03r1_agent_budget_reservations (tenant_id, grant_id, state)'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_turn_log (
                    seq BIGSERIAL PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    work_order_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    request_digest TEXT NOT NULL,
                    response_digest TEXT NOT NULL,
                    usage_entry_digest TEXT NOT NULL,
                    error_code TEXT NOT NULL,
                    receipt_digest TEXT NOT NULL,
                    execution_id TEXT NOT NULL DEFAULT '',
                    owner_id TEXT NOT NULL DEFAULT '',
                    owner_epoch BIGINT NOT NULL DEFAULT 1,
                    dispatch_state TEXT NOT NULL DEFAULT 'not_dispatched',
                    lease_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    UNIQUE (tenant_id, turn_id)
                )
                """
            )
            await self._conn.execute(
                "ALTER TABLE bp01_agent_turn_log ADD COLUMN IF NOT EXISTS execution_id TEXT NOT NULL DEFAULT ''"
            )
            await self._conn.execute(
                "ALTER TABLE bp01_agent_turn_log ADD COLUMN IF NOT EXISTS owner_id TEXT NOT NULL DEFAULT ''"
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_turn_log ADD COLUMN IF NOT EXISTS owner_epoch BIGINT NOT NULL DEFAULT 1'
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_turn_log ADD COLUMN IF NOT EXISTS lease_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0.0'
            )
            await self._conn.execute(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_schema = current_schema()
                          AND table_name = 'bp01_agent_turn_log'
                          AND column_name = 'dispatch_state'
                    ) THEN
                        ALTER TABLE bp01_agent_turn_log ADD COLUMN dispatch_state TEXT NOT NULL DEFAULT 'not_dispatched';
                        UPDATE bp01_agent_turn_log SET dispatch_state = 'legacy_unknown' WHERE status = 'pending';
                    END IF;
                END $$;
                """
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_turn_seq (
                    tenant_id TEXT PRIMARY KEY,
                    next_seq BIGINT NOT NULL
                )
                """
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_tool_call_claims (
                    tenant_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    args_digest TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    session_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL,
                    result_json TEXT NOT NULL DEFAULT '',
                    error_code TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (tenant_id, turn_id, tool_call_id)
                )
                """
            )
            await self._conn.execute(
                "ALTER TABLE bp01_tool_call_claims ADD COLUMN IF NOT EXISTS session_id TEXT NOT NULL DEFAULT ''"
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp01_tool_claims_ts ON bp01_tool_call_claims (tenant_id, session_id)'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_sessions (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    grant_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    system_prompt TEXT NOT NULL,
                    erased_message_count BIGINT NOT NULL DEFAULT 0,
                    deleted_entry_count BIGINT NOT NULL DEFAULT 0,
                    deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                    deleted_reason TEXT NOT NULL DEFAULT '',
                    tombstone_digest TEXT NOT NULL DEFAULT '',
                    active_leaf_id TEXT,
                    version BIGINT NOT NULL DEFAULT 1,
                    deletion_state TEXT NOT NULL DEFAULT 'active',
                    erasure_proof_version BIGINT NOT NULL DEFAULT 0,
                    active_turn_exec_id TEXT NOT NULL DEFAULT '',
                    active_turn_lease_until DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    PRIMARY KEY (tenant_id, session_id)
                )
                """
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS active_leaf_id TEXT'
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS version BIGINT NOT NULL DEFAULT 1'
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS erasure_proof_version BIGINT NOT NULL DEFAULT 0'
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS deleted_entry_count BIGINT NOT NULL DEFAULT 0'
            )
            await self._conn.execute(
                "ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS active_turn_exec_id TEXT NOT NULL DEFAULT ''"
            )
            await self._conn.execute(
                'ALTER TABLE bp01_agent_sessions ADD COLUMN IF NOT EXISTS active_turn_lease_until DOUBLE PRECISION NOT NULL DEFAULT 0.0'
            )
            await self._conn.execute(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_schema = current_schema()
                          AND table_name = 'bp01_agent_sessions'
                          AND column_name = 'deletion_state'
                    ) THEN
                        ALTER TABLE bp01_agent_sessions ADD COLUMN deletion_state TEXT NOT NULL DEFAULT 'active';
                        UPDATE bp01_agent_sessions SET deletion_state = 'deleted' WHERE state = 'deleted';
                    END IF;
                END $$;
                """
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_session_cleanup_outbox (
                    outbox_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    tombstone_digest TEXT NOT NULL,
                    deletion_version BIGINT NOT NULL,
                    required_scopes_json JSONB NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    next_retry_at DOUBLE PRECISION NOT NULL DEFAULT 0,
                    claim_owner TEXT NOT NULL DEFAULT '',
                    claim_epoch BIGINT NOT NULL DEFAULT 0,
                    claim_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0,
                    last_error TEXT NOT NULL DEFAULT '',
                    created_at DOUBLE PRECISION NOT NULL,
                    updated_at DOUBLE PRECISION NOT NULL,
                    UNIQUE (tenant_id, session_id)
                )
                """
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp01_session_cleanup_outbox_due ON bp01_agent_session_cleanup_outbox (status, next_retry_at, claim_expires_at)'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_session_messages (
                    seq BIGSERIAL PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp01_agent_session_messages_ts ON bp01_agent_session_messages (tenant_id, session_id, seq)'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_session_entries (
                    tenant_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    entry_id TEXT NOT NULL,
                    parent_entry_id TEXT,
                    entry_kind TEXT NOT NULL DEFAULT 'message',
                    turn_id TEXT NOT NULL DEFAULT '',
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]',
                    reasoning_content TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    created_seq BIGINT NOT NULL,
                    PRIMARY KEY (tenant_id, session_id, entry_id)
                )
                """
            )
            await self._conn.execute(
                "ALTER TABLE bp01_agent_session_entries ADD COLUMN IF NOT EXISTS model TEXT NOT NULL DEFAULT ''"
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp01_agent_session_entries_tss ON bp01_agent_session_entries (tenant_id, session_id, created_seq)'
            )
            await self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_bp01_agent_session_entries_parent ON bp01_agent_session_entries (tenant_id, session_id, parent_entry_id)'
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bp01_agent_run_intents (
                    tenant_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    session_id TEXT NOT NULL DEFAULT '',
                    execution_id TEXT NOT NULL DEFAULT '',
                    state TEXT NOT NULL,
                    cancel_requested BOOLEAN NOT NULL DEFAULT FALSE,
                    cancel_reason TEXT NOT NULL DEFAULT '',
                    cancelled_by_principal_id TEXT NOT NULL DEFAULT '',
                    requested_at DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    PRIMARY KEY (tenant_id, run_id)
                )
                """
            )
            await self._conn.execute(
                "ALTER TABLE bp01_agent_run_intents ADD COLUMN IF NOT EXISTS execution_id TEXT NOT NULL DEFAULT ''"
            )
            await self._migrate_pg_legacy_sessions()

    def issue_grant(
        self,
        *,
        grant_id: str,
        tenant_id: str,
        principal_id: str,
        allowed_models: List[str],
        budget_token_limit: int,
        max_tokens_per_call: int,
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            try:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT grant_id FROM bp03_agent_grants WHERE tenant_id = $1 AND grant_id = $2',
                        self._tenant_id,
                        grant_id,
                    )
                    if existing is not None:
                        raise ValueError(f'agent-grant-already-exists:{grant_id}')
                    await conn.execute(
                        """
                        INSERT INTO bp03_agent_grants (
                            tenant_id, grant_id, principal_id, allowed_models_json,
                            budget_token_limit, max_tokens_per_call, state
                        ) VALUES ($1, $2, $3, $4, $5, $6, 'active')
                        """,
                        self._tenant_id,
                        grant_id,
                        principal_id,
                        json.dumps(allowed_models),
                        budget_token_limit,
                        max_tokens_per_call,
                    )
            except Exception as exc:
                if getattr(exc, 'sqlstate', None) == '23505':
                    raise ValueError(f'agent-grant-already-exists:{grant_id}') from exc
                raise

        self._run_db_op(_op, idempotent_read=False)

    def revoke_grant(
        self,
        *,
        grant_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                row = await conn.fetchrow(
                    'SELECT tenant_id, principal_id, state FROM bp03_agent_grants WHERE tenant_id = $1 AND grant_id = $2',
                    self._tenant_id,
                    grant_id,
                )
                if row is None:
                    raise ValueError(f'agent-grant-not-found:{grant_id}')
                if row['tenant_id'] != caller_tenant_id:
                    raise PermissionError('agent-grant-tenant-mismatch')
                if not allow_tenant_admin_override and row['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-grant-principal-mismatch')
                await conn.execute(
                    "UPDATE bp03_agent_grants SET state = 'revoked' WHERE tenant_id = $1 AND grant_id = $2",
                    self._tenant_id,
                    grant_id,
                )

        self._run_db_op(_op, idempotent_read=False)

    def get_grant(self, grant_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT tenant_id, principal_id, allowed_models_json,
                       budget_token_limit, max_tokens_per_call, state, budget_frozen
                FROM bp03_agent_grants WHERE tenant_id = $1 AND grant_id = $2
                """,
                self._tenant_id,
                grant_id,
            )
            if row is None:
                return None
            row_map = dict(row)
            return {
                'tenant_id': row_map['tenant_id'],
                'principal_id': row_map['principal_id'],
                'allowed_models': list(json.loads(row_map['allowed_models_json'])),
                'budget_token_limit': int(row_map['budget_token_limit']),
                'max_tokens_per_call': int(row_map['max_tokens_per_call']),
                'state': row_map['state'],
                'budget_frozen': bool(row_map.get('budget_frozen', False)),
            }

        return self._run_db_op(_op, idempotent_read=True)

    def list_grants(self, *, principal_id: str) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            rows = await conn.fetch(
                """
                SELECT grant_id, tenant_id, principal_id, allowed_models_json,
                       budget_token_limit, max_tokens_per_call, state, budget_frozen
                FROM bp03_agent_grants
                WHERE tenant_id = $1 AND principal_id = $2
                ORDER BY grant_id ASC
                """,
                self._tenant_id,
                principal_id,
            )
            out: List[dict] = []
            for r in rows:
                rm = dict(r)
                out.append(
                    {
                        'grant_id': rm['grant_id'],
                        'tenant_id': rm['tenant_id'],
                        'principal_id': rm['principal_id'],
                        'allowed_models': list(json.loads(rm['allowed_models_json'])),
                        'budget_token_limit': int(rm['budget_token_limit']),
                        'max_tokens_per_call': int(rm['max_tokens_per_call']),
                        'state': rm['state'],
                        'budget_frozen': bool(rm.get('budget_frozen', False)),
                    }
                )
            return out

        return self._run_db_op(_op, idempotent_read=True)

    def set_grant_budget_frozen(self, *, grant_id: str, tenant_id: str, frozen: bool) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                row = await conn.fetchrow(
                    'SELECT tenant_id FROM bp03_agent_grants WHERE tenant_id = $1 AND grant_id = $2 FOR UPDATE',
                    self._tenant_id,
                    grant_id,
                )
                if row is None:
                    raise ValueError(f'agent-grant-not-found:{grant_id}')
                await conn.execute(
                    'UPDATE bp03_agent_grants SET budget_frozen = $3 WHERE tenant_id = $1 AND grant_id = $2',
                    self._tenant_id,
                    grant_id,
                    bool(frozen),
                )

        self._run_db_op(_op, idempotent_read=False)

    def used_tokens_for_grant(self, grant_id: str) -> int:
        async def _op(conn: Any) -> int:
            val = await conn.fetchval(
                'SELECT COALESCE(SUM(total_tokens), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2',
                self._tenant_id,
                grant_id,
            )
            return int(val or 0)

        return self._run_db_op(_op, idempotent_read=True)

    def used_tokens_for_grant_up_to_turn(self, grant_id: str, turn_id: str) -> int:
        async def _op(conn: Any) -> int:
            seq = await conn.fetchval(
                'SELECT seq FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2 AND turn_id = $3',
                self._tenant_id,
                grant_id,
                turn_id,
            )
            if seq is None:
                val = await conn.fetchval(
                    'SELECT COALESCE(SUM(total_tokens), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2',
                    self._tenant_id,
                    grant_id,
                )
                return int(val or 0)
            val = await conn.fetchval(
                'SELECT COALESCE(SUM(total_tokens), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2 AND seq <= $3',
                self._tenant_id,
                grant_id,
                int(seq),
            )
            return int(val or 0)

        return int(self._run_db_op(_op, idempotent_read=True))

    def next_turn_seq(self) -> int:
        seq_lock_keys = _advisory_lock_keys(f'veronica:pg:turn_seq:{self._tenant_id}')

        async def _op(conn: Any) -> int:
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', seq_lock_keys[0], seq_lock_keys[1])
                t_seq = await conn.fetchval(
                    'SELECT COALESCE(MAX(seq), 0) FROM bp01_agent_turn_log WHERE tenant_id = $1',
                    self._tenant_id,
                )
                u_seq = await conn.fetchval(
                    'SELECT COALESCE(MAX(seq), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1',
                    self._tenant_id,
                )
                cur_next = await conn.fetchval(
                    'SELECT next_seq FROM bp01_agent_turn_seq WHERE tenant_id = $1 FOR UPDATE',
                    self._tenant_id,
                )
                floor_seq = max(int(t_seq or 0), int(u_seq or 0)) + 1
                allocated = max(floor_seq, int(cur_next)) if cur_next is not None else floor_seq
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_turn_seq (tenant_id, next_seq)
                    VALUES ($1, $2)
                    ON CONFLICT (tenant_id) DO UPDATE SET next_seq = EXCLUDED.next_seq
                    """,
                    self._tenant_id,
                    allocated + 1,
                )
                return allocated

        return int(self._run_db_op(_op, idempotent_read=False))

    @staticmethod
    def _pg_turn_row_to_dict(r: Any) -> dict:
        rm = dict(r)
        return {
            'turn_id': rm['turn_id'],
            'grant_id': rm['grant_id'],
            'tenant_id': rm['tenant_id'],
            'work_order_id': rm['work_order_id'],
            'status': rm['status'],
            'request_digest': rm['request_digest'],
            'response_digest': rm.get('response_digest', ''),
            'usage_entry_digest': rm.get('usage_entry_digest', ''),
            'error_code': rm.get('error_code', ''),
            'receipt_digest': rm.get('receipt_digest', ''),
            'execution_id': rm.get('execution_id', ''),
            'owner_id': rm.get('owner_id', ''),
            'owner_epoch': int(rm.get('owner_epoch', 1)),
            'dispatch_state': rm.get('dispatch_state', 'not_dispatched'),
            'lease_expires_at': float(rm.get('lease_expires_at', 0.0)),
        }

    def record_pending_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        execution_id: str = '',
        owner_id: str = '',
        owner_epoch: int = 1,
        lease_expires_at: float = 0.0,
        dispatch_state: str = 'not_dispatched',
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        if dispatch_state not in ('not_dispatched', 'dispatched', 'legacy_unknown'):
            raise ValueError(f'agent-invalid-dispatch-state:{dispatch_state}')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                existing = await conn.fetchrow(
                    """
                    SELECT status, request_digest, execution_id, owner_epoch
                    FROM bp01_agent_turn_log
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if existing is not None:
                    if (
                        existing['status'] == 'pending'
                        and existing['request_digest'] == request_digest
                        and existing['execution_id'] == execution_id
                        and int(existing['owner_epoch']) == int(owner_epoch)
                    ):
                        return
                    raise ValueError(f'agent-turn-already-exists:{turn_id}')
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_turn_log (
                        tenant_id, turn_id, grant_id, work_order_id, status,
                        request_digest, response_digest, usage_entry_digest, error_code, receipt_digest,
                        execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                    ) VALUES ($1, $2, $3, $4, 'pending', $5, '', '', '', '', $6, $7, $8, $9, $10)
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    work_order_id,
                    request_digest,
                    execution_id,
                    owner_id,
                    int(owner_epoch),
                    dispatch_state,
                    float(lease_expires_at),
                )

        self._run_db_op(_op, idempotent_read=False)

    def get_turn_record(self, turn_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM bp01_agent_turn_log
                WHERE tenant_id = $1 AND turn_id = $2
                """,
                self._tenant_id,
                turn_id,
            )
            return self._pg_turn_row_to_dict(row) if row is not None else None

        return self._run_db_op(_op, idempotent_read=True)

    def list_pending_turns(self) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            rows = await conn.fetch(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                       response_digest, usage_entry_digest, error_code, receipt_digest,
                       execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                FROM bp01_agent_turn_log
                WHERE tenant_id = $1 AND status = 'pending'
                ORDER BY seq ASC
                """,
                self._tenant_id,
            )
            return [self._pg_turn_row_to_dict(r) for r in rows]

        return self._run_db_op(_op, idempotent_read=True)

    def authorize_turn_dispatch(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> dict:
        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                           response_digest, usage_entry_digest, error_code, receipt_digest,
                           execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at,
                           EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
                    FROM bp01_agent_turn_log
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                row_map = dict(row) if row is not None else None
                db_now = row_map.get('db_now') if row_map is not None else None
                now_val = float(now_ts) if now_ts is not None else float(db_now if db_now is not None else time.time())
                if (
                    row is None
                    or row['status'] != 'pending'
                    or row['execution_id'] != execution_id
                    or int(row['owner_epoch']) != int(owner_epoch)
                    or float(row['lease_expires_at'] or 0.0) <= now_val
                ):
                    raise ValueError('agent-execution-fenced')
                if row['dispatch_state'] == 'dispatched':
                    return self._pg_turn_row_to_dict(row)
                if row['dispatch_state'] != 'not_dispatched':
                    raise ValueError('agent-execution-fenced')
                if now_ts is None:
                    updated = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_turn_log
                        SET dispatch_state = 'dispatched',
                            lease_expires_at = $5
                        WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                          AND dispatch_state = 'not_dispatched' AND execution_id = $3
                          AND owner_epoch = $4 AND lease_expires_at > EXTRACT(EPOCH FROM clock_timestamp())
                        RETURNING turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                                  response_digest, usage_entry_digest, error_code, receipt_digest,
                                  execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                        """,
                        self._tenant_id,
                        turn_id,
                        execution_id,
                        int(owner_epoch),
                        float(lease_expires_at),
                    )
                else:
                    updated = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_turn_log
                        SET dispatch_state = 'dispatched',
                            lease_expires_at = $5
                        WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                          AND dispatch_state = 'not_dispatched' AND execution_id = $3
                          AND owner_epoch = $4 AND lease_expires_at > $6
                        RETURNING turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                                  response_digest, usage_entry_digest, error_code, receipt_digest,
                                  execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                        """,
                        self._tenant_id,
                        turn_id,
                        execution_id,
                        int(owner_epoch),
                        float(lease_expires_at),
                        now_val,
                    )
                if updated is None:
                    raise ValueError('agent-execution-fenced')
                return self._pg_turn_row_to_dict(updated)

        return self._run_db_op(_op, idempotent_read=False)

    def renew_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
        lease_expires_at: float,
        now_ts: Optional[float] = None,
    ) -> None:
        async def _op(conn: Any) -> None:
            async with conn.transaction():
                locked = await conn.fetchrow(
                    'SELECT turn_id FROM bp01_agent_turn_log WHERE tenant_id = $1 AND turn_id = $2 FOR UPDATE',
                    self._tenant_id,
                    turn_id,
                )
                if locked is None:
                    raise ValueError('agent-execution-fenced')
                if now_ts is None:
                    row = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_turn_log
                        SET lease_expires_at = $5
                        WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                          AND dispatch_state IN ('not_dispatched', 'dispatched')
                          AND execution_id = $3 AND owner_epoch = $4
                          AND lease_expires_at > EXTRACT(EPOCH FROM clock_timestamp())
                        RETURNING turn_id
                        """,
                        self._tenant_id,
                        turn_id,
                        execution_id,
                        int(owner_epoch),
                        float(lease_expires_at),
                    )
                else:
                    row = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_turn_log
                        SET lease_expires_at = $5
                        WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                          AND dispatch_state IN ('not_dispatched', 'dispatched')
                          AND execution_id = $3 AND owner_epoch = $4 AND lease_expires_at > $6
                        RETURNING turn_id
                        """,
                        self._tenant_id,
                        turn_id,
                        execution_id,
                        int(owner_epoch),
                        float(lease_expires_at),
                        float(now_ts),
                    )
                if row is None:
                    raise ValueError('agent-execution-fenced')

        self._run_db_op(_op, idempotent_read=False)

    def release_turn_lease(
        self,
        *,
        turn_id: str,
        execution_id: str,
        owner_epoch: int,
    ) -> None:
        async def _op(conn: Any) -> None:
            async with conn.transaction():
                await conn.execute(
                    """
                    UPDATE bp01_agent_turn_log
                    SET lease_expires_at = 0.0
                    WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                      AND execution_id = $3 AND owner_epoch = $4
                    """,
                    self._tenant_id,
                    turn_id,
                    execution_id,
                    int(owner_epoch),
                )

        self._run_db_op(_op, idempotent_read=False)

    def reconcile_takeover_pending_turn(
        self,
        *,
        turn_id: str,
        expected_owner_epoch: int,
        takeover_owner_id: str,
        now_ts: Optional[float] = None,
    ) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                           response_digest, usage_entry_digest, error_code, receipt_digest,
                           execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at,
                           EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
                    FROM bp01_agent_turn_log
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                row_map = dict(row) if row is not None else None
                db_now = row_map.get('db_now') if row_map is not None else None
                now_val = float(now_ts) if now_ts is not None else float(db_now if db_now is not None else time.time())
                if row is None or row['status'] != 'pending':
                    return None
                lease_exp = float(row['lease_expires_at'])
                if lease_exp > 0.0 and lease_exp > now_val:
                    out = self._pg_turn_row_to_dict(row)
                    out['taken_over'] = False
                    out['reason'] = 'active-lease'
                    return out
                if int(row['owner_epoch']) != int(expected_owner_epoch):
                    out = self._pg_turn_row_to_dict(row)
                    out['taken_over'] = False
                    out['reason'] = 'epoch-changed'
                    return out
                new_epoch = int(row['owner_epoch']) + 1
                updated = await conn.fetchrow(
                    """
                    UPDATE bp01_agent_turn_log
                    SET owner_epoch = $4, owner_id = $5, lease_expires_at = 0.0
                    WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending' AND owner_epoch = $3
                    RETURNING turn_id, grant_id, tenant_id, work_order_id, status, request_digest,
                              response_digest, usage_entry_digest, error_code, receipt_digest,
                              execution_id, owner_id, owner_epoch, dispatch_state, lease_expires_at
                    """,
                    self._tenant_id,
                    turn_id,
                    int(expected_owner_epoch),
                    new_epoch,
                    takeover_owner_id,
                )
                if updated is None:
                    return {'taken_over': False, 'reason': 'epoch-changed', 'turn_id': turn_id}
                out = self._pg_turn_row_to_dict(updated)
                out['taken_over'] = True
                return out

        return self._run_db_op(_op, idempotent_read=False)

    def get_usage_entry(self, turn_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT turn_id, grant_id, tenant_id, work_order_id, provider_id, model,
                       prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                FROM bp03r1_llm_usage_ledger
                WHERE tenant_id = $1 AND turn_id = $2
                """,
                self._tenant_id,
                turn_id,
            )
            if row is None:
                return None
            return {
                'turn_id': row['turn_id'],
                'grant_id': row['grant_id'],
                'tenant_id': row['tenant_id'],
                'work_order_id': row['work_order_id'],
                'provider_id': row['provider_id'],
                'model': row['model'],
                'prompt_tokens': int(row['prompt_tokens']),
                'completion_tokens': int(row['completion_tokens']),
                'total_tokens': int(row['total_tokens']),
                'response_digest': row['response_digest'],
                'entry_digest': row['entry_digest'],
            }

        return self._run_db_op(_op, idempotent_read=True)

    def record_failed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        error_code: str,
        receipt_digest: str,
        expected_execution_id: Optional[str] = None,
        expected_owner_epoch: Optional[int] = None,
        terminal_status: str = 'failed',
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        if terminal_status not in ('failed', 'cancelled'):
            raise ValueError(f'agent-invalid-terminal-status:{terminal_status}')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                existing = await conn.fetchrow(
                    """
                    SELECT status, receipt_digest, execution_id, owner_epoch
                    FROM bp01_agent_turn_log
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if existing is not None:
                    if existing['status'] == terminal_status and existing['receipt_digest'] == receipt_digest:
                        return
                    if existing['status'] == 'pending':
                        if expected_execution_id is not None and existing['execution_id'] != expected_execution_id:
                            raise ValueError('agent-execution-fenced')
                        if expected_owner_epoch is not None and int(existing['owner_epoch']) != int(expected_owner_epoch):
                            raise ValueError('agent-execution-fenced')
                        updated = await conn.fetchrow(
                            """
                            UPDATE bp01_agent_turn_log
                            SET status = $5,
                                response_digest = '',
                                usage_entry_digest = '',
                                error_code = $3,
                                receipt_digest = $4,
                                lease_expires_at = 0.0
                            WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                            RETURNING turn_id
                            """,
                            self._tenant_id,
                            turn_id,
                            error_code,
                            receipt_digest,
                            terminal_status,
                        )
                        if updated is None:
                            raise ValueError('agent-execution-fenced')
                        return
                    raise ValueError(f'agent-turn-already-finalized:{turn_id}')
                if expected_execution_id is not None or expected_owner_epoch is not None:
                    raise ValueError('agent-execution-fenced')
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_turn_log (
                        tenant_id, turn_id, grant_id, work_order_id, status,
                        request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                    ) VALUES ($1, $2, $3, $4, $8, $5, '', '', $6, $7)
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    work_order_id,
                    request_digest,
                    error_code,
                    receipt_digest,
                    terminal_status,
                )

        self._run_db_op(_op, idempotent_read=False)

    def record_usage_entry(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            try:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT entry_digest FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND turn_id = $2 FOR UPDATE',
                        self._tenant_id,
                        turn_id,
                    )
                    if existing is not None:
                        if existing['entry_digest'] == entry_digest:
                            return
                        raise ValueError(f'agent-usage-turn-id-conflict:{turn_id}')
                    await conn.execute(
                        """
                        INSERT INTO bp03r1_llm_usage_ledger (
                            tenant_id, turn_id, grant_id, work_order_id, provider_id, model,
                            prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                        """,
                        self._tenant_id,
                        turn_id,
                        grant_id,
                        work_order_id,
                        provider_id,
                        model,
                        prompt_tokens,
                        completion_tokens,
                        total_tokens,
                        response_digest,
                        entry_digest,
                    )
            except Exception as exc:
                if getattr(exc, 'sqlstate', None) == '23505':
                    existing = await conn.fetchrow(
                        'SELECT entry_digest FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND turn_id = $2',
                        self._tenant_id,
                        turn_id,
                    )
                    if existing is not None and existing['entry_digest'] == entry_digest:
                        return
                    raise ValueError(f'agent-usage-turn-id-conflict:{turn_id}') from exc
                raise

        self._run_db_op(_op, idempotent_read=False)

    def record_completed_turn(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        request_digest: str,
        response_digest: str,
        usage_entry_digest: str,
        receipt_digest: str,
        expected_execution_id: Optional[str] = None,
        expected_owner_epoch: Optional[int] = None,
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                existing = await conn.fetchrow(
                    """
                    SELECT status, receipt_digest, execution_id, owner_epoch
                    FROM bp01_agent_turn_log
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if existing is not None:
                    if existing['status'] == 'completed' and existing['receipt_digest'] == receipt_digest:
                        return
                    if existing['status'] == 'pending':
                        if expected_execution_id is not None and existing['execution_id'] != expected_execution_id:
                            raise ValueError('agent-execution-fenced')
                        if expected_owner_epoch is not None and int(existing['owner_epoch']) != int(expected_owner_epoch):
                            raise ValueError('agent-execution-fenced')
                        updated = await conn.fetchrow(
                            """
                            UPDATE bp01_agent_turn_log
                            SET status = 'completed',
                                response_digest = $3,
                                usage_entry_digest = $4,
                                error_code = '',
                                receipt_digest = $5,
                                lease_expires_at = 0.0
                            WHERE tenant_id = $1 AND turn_id = $2 AND status = 'pending'
                            RETURNING turn_id
                            """,
                            self._tenant_id,
                            turn_id,
                            response_digest,
                            usage_entry_digest,
                            receipt_digest,
                        )
                        if updated is None:
                            raise ValueError('agent-execution-fenced')
                        return
                    raise ValueError(f'agent-turn-already-finalized:{turn_id}')
                if expected_execution_id is not None or expected_owner_epoch is not None:
                    raise ValueError('agent-execution-fenced')
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_turn_log (
                        tenant_id, turn_id, grant_id, work_order_id, status,
                        request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                    ) VALUES ($1, $2, $3, $4, 'completed', $5, $6, $7, '', $8)
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    work_order_id,
                    request_digest,
                    response_digest,
                    usage_entry_digest,
                    receipt_digest,
                )

        self._run_db_op(_op, idempotent_read=False)

    @staticmethod
    def _pg_reservation_row_to_dict(row: Any) -> dict:
        rm = dict(row)
        return {
            'turn_id': rm['turn_id'],
            'grant_id': rm['grant_id'],
            'tenant_id': rm['tenant_id'],
            'execution_id': rm['execution_id'],
            'reserved_tokens': int(rm['reserved_tokens']),
            'state': rm['state'],
            'observed_usage': bool(rm['observed_usage']),
            'reason': rm['reason'],
            'owner_epoch': int(rm.get('owner_epoch', 1)),
        }

    def reserved_tokens_for_grant(self, grant_id: str) -> int:
        async def _op(conn: Any) -> int:
            val = await conn.fetchval(
                """
                SELECT COALESCE(SUM(reserved_tokens), 0)
                FROM bp03r1_agent_budget_reservations
                WHERE tenant_id = $1 AND grant_id = $2 AND state IN ('active', 'unresolved')
                """,
                self._tenant_id,
                grant_id,
            )
            return int(val or 0)

        return int(self._run_db_op(_op, idempotent_read=True))

    def get_budget_reservation(self, turn_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                FROM bp03r1_agent_budget_reservations
                WHERE tenant_id = $1 AND turn_id = $2
                """,
                self._tenant_id,
                turn_id,
            )
            return self._pg_reservation_row_to_dict(row) if row is not None else None

        return self._run_db_op(_op, idempotent_read=True)

    def list_budget_reservations(
        self,
        *,
        grant_id: Optional[str] = None,
        state: Optional[str] = None,
    ) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            clauses = ['tenant_id = $1']
            params: List[Any] = [self._tenant_id]
            if grant_id is not None:
                params.append(grant_id)
                clauses.append(f'grant_id = ${len(params)}')
            if state is not None:
                params.append(state)
                clauses.append(f'state = ${len(params)}')
            rows = await conn.fetch(
                f"""
                SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                FROM bp03r1_agent_budget_reservations
                WHERE {' AND '.join(clauses)}
                ORDER BY turn_id ASC
                """,
                *params,
            )
            return [self._pg_reservation_row_to_dict(r) for r in rows]

        return self._run_db_op(_op, idempotent_read=True)

    def reserve_budget_tokens(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        execution_id: str,
        reserved_tokens: int,
        budget_limit: int,
        owner_epoch: int = 1,
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        if isinstance(reserved_tokens, bool) or not isinstance(reserved_tokens, int) or reserved_tokens < 0:
            raise ValueError('agent-invalid-reserved-tokens')
        if isinstance(budget_limit, bool) or not isinstance(budget_limit, int) or budget_limit < 0:
            raise ValueError('agent-invalid-budget-limit')
        lock_keys = _advisory_lock_keys(f'veronica:pg:grant_budget:{self._tenant_id}:{grant_id}')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', lock_keys[0], lock_keys[1])
                existing = await conn.fetchrow(
                    """
                    SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                    FROM bp03r1_agent_budget_reservations
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if existing is not None:
                    if (
                        existing['grant_id'] == grant_id
                        and existing['tenant_id'] == tenant_id
                        and existing['execution_id'] == execution_id
                        and int(existing['reserved_tokens']) == reserved_tokens
                        and int(existing['owner_epoch']) == int(owner_epoch)
                        and existing['state'] == 'active'
                    ):
                        return self._pg_reservation_row_to_dict(existing)
                    raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
                used_val = await conn.fetchval(
                    'SELECT COALESCE(SUM(total_tokens), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2',
                    self._tenant_id,
                    grant_id,
                )
                res_val = await conn.fetchval(
                    """
                    SELECT COALESCE(SUM(reserved_tokens), 0)
                    FROM bp03r1_agent_budget_reservations
                    WHERE tenant_id = $1 AND grant_id = $2 AND state IN ('active', 'unresolved')
                    """,
                    self._tenant_id,
                    grant_id,
                )
                used = int(used_val or 0)
                reserved = int(res_val or 0)
                if used + reserved + reserved_tokens > budget_limit:
                    raise ValueError('agent-budget-exceeded')
                await conn.execute(
                    """
                    INSERT INTO bp03r1_agent_budget_reservations (
                        tenant_id, turn_id, grant_id, execution_id, owner_epoch, reserved_tokens, state, observed_usage, reason
                    ) VALUES ($1, $2, $3, $4, $5, $6, 'active', FALSE, '')
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    execution_id,
                    int(owner_epoch),
                    reserved_tokens,
                )
                return {
                    'turn_id': turn_id,
                    'grant_id': grant_id,
                    'tenant_id': tenant_id,
                    'execution_id': execution_id,
                    'owner_epoch': int(owner_epoch),
                    'reserved_tokens': reserved_tokens,
                    'state': 'active',
                    'observed_usage': False,
                    'reason': '',
                    'used_tokens_before': used,
                    'reserved_tokens_before': reserved,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def commit_usage_and_settle_reservation(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        work_order_id: str,
        provider_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        response_digest: str,
        entry_digest: str,
        execution_id: Optional[str] = None,
        owner_epoch: Optional[int] = None,
        observed_usage: bool = True,
        allow_unresolved_reconcile: bool = False,
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        lock_keys = _advisory_lock_keys(f'veronica:pg:grant_budget:{self._tenant_id}:{grant_id}')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', lock_keys[0], lock_keys[1])
                existing = await conn.fetchrow(
                    'SELECT entry_digest FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND turn_id = $2 FOR UPDATE',
                    self._tenant_id,
                    turn_id,
                )
                res = await conn.fetchrow(
                    """
                    SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                    FROM bp03r1_agent_budget_reservations
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if existing is not None:
                    if existing['entry_digest'] != entry_digest:
                        raise ValueError(f'agent-usage-turn-id-conflict:{turn_id}')
                    if res is not None and res['state'] in ('active', 'unresolved'):
                        if res['grant_id'] != grant_id or res['tenant_id'] != tenant_id:
                            await conn.execute(
                                "UPDATE bp03r1_agent_budget_reservations SET state = 'unresolved', reason = 'reservation-identity-mismatch' WHERE tenant_id = $1 AND turn_id = $2",
                                self._tenant_id,
                                turn_id,
                            )
                            raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
                        if res['state'] == 'unresolved':
                            if not allow_unresolved_reconcile:
                                raise ValueError('agent-execution-fenced')
                            if res['execution_id'] and (execution_id is None or res['execution_id'] != execution_id):
                                raise ValueError('agent-execution-fenced')
                            if owner_epoch is None or int(res['owner_epoch']) != int(owner_epoch):
                                raise ValueError('agent-execution-fenced')
                        elif res['state'] == 'active':
                            if execution_id is not None and res['execution_id'] != execution_id:
                                raise ValueError('agent-execution-fenced')
                            if owner_epoch is not None and int(res['owner_epoch']) != int(owner_epoch):
                                raise ValueError('agent-execution-fenced')
                        await conn.execute(
                            "UPDATE bp03r1_agent_budget_reservations SET state = 'settled', observed_usage = $3, reason = 'settled' WHERE tenant_id = $1 AND turn_id = $2",
                            self._tenant_id,
                            turn_id,
                            bool(observed_usage),
                        )
                    return {'turn_id': turn_id, 'state': 'settled', 'idempotent': True}
                if res is not None:
                    if res['grant_id'] != grant_id or res['tenant_id'] != tenant_id:
                        await conn.execute(
                            "UPDATE bp03r1_agent_budget_reservations SET state = 'unresolved', reason = 'reservation-identity-mismatch' WHERE tenant_id = $1 AND turn_id = $2",
                            self._tenant_id,
                            turn_id,
                        )
                        raise ValueError(f'agent-budget-reservation-conflict:{turn_id}')
                    if res['state'] == 'released':
                        raise ValueError(f'agent-budget-reservation-already-released:{turn_id}')
                    if res['state'] == 'unresolved':
                        if not allow_unresolved_reconcile:
                            raise ValueError('agent-execution-fenced')
                        if res['execution_id'] and (execution_id is None or res['execution_id'] != execution_id):
                            raise ValueError('agent-execution-fenced')
                        if owner_epoch is None or int(res['owner_epoch']) != int(owner_epoch):
                            raise ValueError('agent-execution-fenced')
                    elif res['state'] == 'active':
                        if execution_id is not None and res['execution_id'] != execution_id:
                            raise ValueError('agent-execution-fenced')
                        if owner_epoch is not None and int(res['owner_epoch']) != int(owner_epoch):
                            raise ValueError('agent-execution-fenced')
                await conn.execute(
                    """
                    INSERT INTO bp03r1_llm_usage_ledger (
                        tenant_id, turn_id, grant_id, work_order_id, provider_id, model,
                        prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    work_order_id,
                    provider_id,
                    model,
                    prompt_tokens,
                    completion_tokens,
                    total_tokens,
                    response_digest,
                    entry_digest,
                )
                if res is not None and res['state'] in ('active', 'unresolved'):
                    await conn.execute(
                        "UPDATE bp03r1_agent_budget_reservations SET state = 'settled', observed_usage = $3, reason = 'settled' WHERE tenant_id = $1 AND turn_id = $2",
                        self._tenant_id,
                        turn_id,
                        bool(observed_usage),
                    )
                return {'turn_id': turn_id, 'state': 'settled', 'idempotent': False}

        return self._run_db_op(_op, idempotent_read=False)

    def transition_reservation_state(
        self,
        *,
        turn_id: str,
        grant_id: str,
        tenant_id: str,
        target_state: str,
        execution_id: Optional[str] = None,
        reason: str = '',
        observed_usage: bool = False,
    ) -> Optional[dict]:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        if target_state not in ('released', 'unresolved'):
            raise ValueError(f'agent-budget-invalid-target-state:{target_state}')
        lock_keys = _advisory_lock_keys(f'veronica:pg:grant_budget:{self._tenant_id}:{grant_id}')

        async def _op(conn: Any) -> Optional[dict]:
            async with conn.transaction():
                await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', lock_keys[0], lock_keys[1])
                res = await conn.fetchrow(
                    """
                    SELECT turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                    FROM bp03r1_agent_budget_reservations
                    WHERE tenant_id = $1 AND turn_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    turn_id,
                )
                if res is None:
                    return None
                if res['grant_id'] != grant_id or res['tenant_id'] != tenant_id:
                    row = await conn.fetchrow(
                        """
                        UPDATE bp03r1_agent_budget_reservations
                        SET state = 'unresolved', reason = 'reservation-identity-mismatch'
                        WHERE tenant_id = $1 AND turn_id = $2
                        RETURNING turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                        """,
                        self._tenant_id,
                        turn_id,
                    )
                    return self._pg_reservation_row_to_dict(row)
                ledger = await conn.fetchrow(
                    'SELECT turn_id FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND turn_id = $2',
                    self._tenant_id,
                    turn_id,
                )
                if ledger is not None:
                    if res['state'] in ('active', 'unresolved'):
                        row = await conn.fetchrow(
                            """
                            UPDATE bp03r1_agent_budget_reservations
                            SET state = 'settled', observed_usage = TRUE, reason = 'settled-from-ledger'
                            WHERE tenant_id = $1 AND turn_id = $2
                            RETURNING turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                            """,
                            self._tenant_id,
                            turn_id,
                        )
                        return self._pg_reservation_row_to_dict(row)
                    return self._pg_reservation_row_to_dict(res)
                if res['state'] == target_state:
                    if observed_usage and not bool(res['observed_usage']):
                        row = await conn.fetchrow(
                            """
                            UPDATE bp03r1_agent_budget_reservations
                            SET observed_usage = TRUE
                            WHERE tenant_id = $1 AND turn_id = $2
                            RETURNING turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                            """,
                            self._tenant_id,
                            turn_id,
                        )
                        return self._pg_reservation_row_to_dict(row)
                    return self._pg_reservation_row_to_dict(res)
                if target_state == 'released':
                    if res['state'] != 'active':
                        raise ValueError(f"agent-budget-invalid-transition:{res['state']}->released")
                    if execution_id is not None and res['execution_id'] != execution_id:
                        raise ValueError('agent-execution-fenced')
                else:
                    if res['state'] in ('settled', 'released'):
                        raise ValueError(f"agent-budget-invalid-transition:{res['state']}->unresolved")
                row = await conn.fetchrow(
                    """
                    UPDATE bp03r1_agent_budget_reservations
                    SET state = $3, observed_usage = $4, reason = $5
                    WHERE tenant_id = $1 AND turn_id = $2
                    RETURNING turn_id, grant_id, tenant_id, execution_id, reserved_tokens, state, observed_usage, reason, owner_epoch
                    """,
                    self._tenant_id,
                    turn_id,
                    target_state,
                    bool(observed_usage or bool(res['observed_usage'])),
                    reason or res['reason'],
                )
                return self._pg_reservation_row_to_dict(row)

        return self._run_db_op(_op, idempotent_read=False)

    def claim_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        tool_name: str,
        args_digest: str,
        execution_id: str,
        session_id: str = '',
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                inserted = await conn.fetchrow(
                    """
                    INSERT INTO bp01_tool_call_claims (
                        tenant_id, turn_id, tool_call_id, tool_name, args_digest, execution_id, session_id, status, result_json, error_code
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'claimed', '', '')
                    ON CONFLICT (tenant_id, turn_id, tool_call_id) DO NOTHING
                    RETURNING tool_call_id
                    """,
                    self._tenant_id,
                    turn_id,
                    tool_call_id,
                    tool_name,
                    args_digest,
                    execution_id,
                    str(session_id or ''),
                )
                if inserted is not None:
                    return {
                        'claimed': True,
                        'status': 'claimed',
                        'execution_id': execution_id,
                        'result_json': None,
                        'error_code': None,
                    }
                row = await conn.fetchrow(
                    """
                    SELECT tool_name, args_digest, execution_id, status, result_json, error_code
                    FROM bp01_tool_call_claims
                    WHERE tenant_id = $1 AND turn_id = $2 AND tool_call_id = $3
                    """,
                    self._tenant_id,
                    turn_id,
                    tool_call_id,
                )
                same_call = (row['tool_name'] == tool_name and row['args_digest'] == args_digest)
                status = row['status'] if same_call else 'conflict'
                return {
                    'claimed': False,
                    'status': status,
                    'execution_id': row['execution_id'],
                    'result_json': row['result_json'] if row['result_json'] else None,
                    'error_code': row['error_code'] if row['error_code'] else None,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def complete_tool_call_execution(
        self,
        *,
        tenant_id: str,
        turn_id: str,
        tool_call_id: str,
        execution_id: str,
        status: str,
        result_json: str,
        error_code: str = '',
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        if status not in ('completed', 'failed', 'cancelled'):
            raise ValueError(f'agent-invalid-tool-claim-status:{status}')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    UPDATE bp01_tool_call_claims
                    SET status = $5, result_json = $6, error_code = $7
                    WHERE tenant_id = $1 AND turn_id = $2 AND tool_call_id = $3 AND execution_id = $4
                    RETURNING tool_call_id
                    """,
                    self._tenant_id,
                    turn_id,
                    tool_call_id,
                    execution_id,
                    status,
                    result_json,
                    error_code,
                )
                if row is None:
                    raise ValueError('agent-tool-claim-fenced')

        self._run_db_op(_op, idempotent_read=False)

    def export_store_audit_stats(self) -> dict:
        async def _op(conn: Any) -> dict:
            async with conn.transaction(readonly=True, isolation='repeatable_read'):
                g_rows = await conn.fetch(
                    """
                    SELECT grant_id, principal_id, allowed_models_json, budget_token_limit, max_tokens_per_call, state
                    FROM bp03_agent_grants WHERE tenant_id = $1 ORDER BY grant_id ASC
                    """,
                    self._tenant_id,
                )
                u_rows = await conn.fetch(
                    """
                    SELECT turn_id, grant_id, work_order_id, provider_id, model,
                           prompt_tokens, completion_tokens, total_tokens, response_digest, entry_digest
                    FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 ORDER BY seq ASC
                    """,
                    self._tenant_id,
                )
                t_rows = await conn.fetch(
                    """
                    SELECT turn_id, grant_id, work_order_id, status,
                           request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                    FROM bp01_agent_turn_log WHERE tenant_id = $1 ORDER BY seq ASC
                    """,
                    self._tenant_id,
                )
            g_list = [dict(r) for r in g_rows]
            u_list = [dict(r) for r in u_rows]
            t_list = [dict(r) for r in t_rows]
            store_sha256s = {
                AGENT_STORE_FILENAMES[0]: _canonical_sha256(g_list),
                AGENT_STORE_FILENAMES[1]: _canonical_sha256(u_list),
                AGENT_STORE_FILENAMES[2]: _canonical_sha256(t_list),
            }
            return {
                'store_sha256s': store_sha256s,
                'grant_count': len(g_list),
                'active_grant_count': sum(1 for r in g_list if r['state'] == 'active'),
                'completed_turn_count': sum(1 for r in t_list if r['status'] == 'completed'),
                'failed_turn_count': sum(1 for r in t_list if r['status'] == 'failed'),
                'total_tokens_used': sum(int(r['total_tokens']) for r in u_list),
            }

        return self._run_db_op(_op, idempotent_read=True)

    def register_run_intent(
        self,
        *,
        run_id: str,
        tenant_id: str,
        principal_id: str,
        session_id: str = '',
        execution_id: str = '',
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')
        now_ts = float(time.time())

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                row = await conn.fetchrow(
                    'SELECT principal_id, session_id, state, cancel_requested, execution_id FROM bp01_agent_run_intents WHERE tenant_id = $1 AND run_id = $2 FOR UPDATE',
                    self._tenant_id,
                    run_id,
                )
                if row is not None:
                    rm = dict(row)
                    if rm['principal_id'] != principal_id:
                        raise PermissionError('agent-run-principal-mismatch')
                    if rm['session_id'] != session_id:
                        raise ValueError('agent-run-session-mismatch')
                    if rm['state'] != 'running' or (execution_id and rm.get('execution_id') and rm.get('execution_id') != execution_id):
                        raise ValueError('agent-run-id-conflict')
                    return {
                        'tenant_id': self._tenant_id,
                        'run_id': run_id,
                        'principal_id': rm['principal_id'],
                        'session_id': rm['session_id'],
                        'state': rm['state'],
                        'cancel_requested': bool(rm['cancel_requested']),
                    }
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_run_intents (
                        tenant_id, run_id, principal_id, session_id, execution_id, state, cancel_requested, requested_at
                    ) VALUES ($1, $2, $3, $4, $5, 'running', FALSE, $6)
                    """,
                    self._tenant_id,
                    run_id,
                    principal_id,
                    session_id,
                    execution_id,
                    now_ts,
                )
                return {
                    'tenant_id': self._tenant_id,
                    'run_id': run_id,
                    'principal_id': principal_id,
                    'session_id': session_id,
                    'state': 'running',
                    'cancel_requested': False,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def request_run_cancellation(
        self,
        *,
        run_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str = 'user-cancelled',
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT principal_id, session_id, state, cancel_requested
                    FROM bp01_agent_run_intents
                    WHERE tenant_id = $1 AND run_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    run_id,
                )
                if row is None:
                    raise ValueError(f'agent-run-not-found:{run_id}')
                rm = dict(row)
                if not allow_tenant_admin_override and rm['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-run-principal-mismatch')
                if rm['state'] in ('completed', 'failed', 'cancelled') and not bool(rm['cancel_requested']) and rm['state'] != 'running':
                    return {
                        'tenant_id': self._tenant_id,
                        'run_id': run_id,
                        'principal_id': rm['principal_id'],
                        'session_id': rm['session_id'],
                        'state': rm['state'],
                        'cancel_requested': False,
                    }
                await conn.execute(
                    """
                    UPDATE bp01_agent_run_intents
                    SET cancel_requested = TRUE, cancel_reason = $3, cancelled_by_principal_id = $4
                    WHERE tenant_id = $1 AND run_id = $2
                    """,
                    self._tenant_id,
                    run_id,
                    reason,
                    caller_principal_id,
                )
                return {
                    'tenant_id': self._tenant_id,
                    'run_id': run_id,
                    'principal_id': rm['principal_id'],
                    'session_id': rm['session_id'],
                    'state': rm['state'],
                    'cancel_requested': True,
                    'cancel_reason': reason,
                    'cancelled_by_principal_id': caller_principal_id,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def is_run_cancellation_requested(self, *, tenant_id: str, run_id: str) -> bool:
        if tenant_id != self._tenant_id:
            return False

        async def _op(conn: Any) -> bool:
            val = await conn.fetchval(
                'SELECT cancel_requested FROM bp01_agent_run_intents WHERE tenant_id = $1 AND run_id = $2',
                self._tenant_id,
                run_id,
            )
            return bool(val)

        return bool(self._run_db_op(_op, idempotent_read=True))

    def complete_run_intent(
        self,
        *,
        tenant_id: str,
        run_id: str,
        final_state: str,
        execution_id: Optional[str] = None,
        principal_id: Optional[str] = None,
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                if principal_id is not None and execution_id is not None:
                    await conn.execute(
                        """
                        UPDATE bp01_agent_run_intents SET state = $3
                        WHERE tenant_id = $1 AND run_id = $2 AND state = 'running'
                          AND principal_id = $4 AND (execution_id = '' OR execution_id = $5)
                        """,
                        self._tenant_id,
                        run_id,
                        final_state,
                        principal_id,
                        execution_id,
                    )
                elif principal_id is not None:
                    await conn.execute(
                        "UPDATE bp01_agent_run_intents SET state = $3 WHERE tenant_id = $1 AND run_id = $2 AND state = 'running' AND principal_id = $4",
                        self._tenant_id,
                        run_id,
                        final_state,
                        principal_id,
                    )
                else:
                    await conn.execute(
                        "UPDATE bp01_agent_run_intents SET state = $3 WHERE tenant_id = $1 AND run_id = $2 AND state = 'running'",
                        self._tenant_id,
                        run_id,
                        final_state,
                    )

        self._run_db_op(_op, idempotent_read=False)

    def cancel_active_session_runs(
        self,
        *,
        tenant_id: str,
        session_id: str,
        caller_principal_id: str,
        reason: str = 'session-deleted',
    ) -> int:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> int:
            async with conn.transaction():
                rows = await conn.fetch(
                    """
                    UPDATE bp01_agent_run_intents
                    SET cancel_requested = TRUE, cancel_reason = $3, cancelled_by_principal_id = $4
                    WHERE tenant_id = $1 AND session_id = $2 AND state = 'running'
                    RETURNING run_id
                    """,
                    self._tenant_id,
                    session_id,
                    reason,
                    caller_principal_id,
                )
                return len(rows)

        return int(self._run_db_op(_op, idempotent_read=False))

    async def _migrate_pg_legacy_sessions(self) -> None:
        rows = await self._conn.fetch(
            'SELECT tenant_id, session_id, state, deletion_state, system_prompt, active_leaf_id FROM bp01_agent_sessions WHERE tenant_id = $1',
            self._tenant_id,
        )
        for r in rows:
            rm = dict(r)
            tid = rm['tenant_id']
            sid = rm['session_id']
            st = rm['state']
            dst = rm.get('deletion_state') or ('deleted' if st == 'deleted' else 'active')
            leaf = rm.get('active_leaf_id')
            if st != 'active' or dst != 'active':
                await self._conn.execute(
                    'DELETE FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                    tid,
                    sid,
                )
                await self._conn.execute(
                    'DELETE FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                    tid,
                    sid,
                )
                if st == 'deleted' and dst != 'deleted':
                    await self._conn.execute(
                        "UPDATE bp01_agent_sessions SET deletion_state = 'deleted', system_prompt = '', active_leaf_id = NULL WHERE tenant_id = $1 AND session_id = $2",
                        tid,
                        sid,
                    )
                continue
            existing_cnt = int(
                await self._conn.fetchval(
                    'SELECT COUNT(*) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                    tid,
                    sid,
                )
                or 0
            )
            if existing_cnt == 0:
                msgs = await self._conn.fetch(
                    """
                    SELECT seq, role, content, tool_call_id, tool_calls_json
                    FROM bp01_agent_session_messages
                    WHERE tenant_id = $1 AND session_id = $2
                    ORDER BY seq ASC
                    """,
                    tid,
                    sid,
                )
                if msgs:
                    prev_id: Optional[str] = None
                    for idx, m in enumerate(msgs, start=1):
                        mm = dict(m)
                        eid = f"{sid}:legacy:{int(mm['seq'])}"
                        await self._conn.execute(
                            """
                            INSERT INTO bp01_agent_session_entries (
                                tenant_id, session_id, entry_id, parent_entry_id, entry_kind,
                                turn_id, role, content, tool_call_id, tool_calls_json,
                                reasoning_content, created_seq
                            ) VALUES ($1, $2, $3, $4, 'message', '', $5, $6, $7, $8, '', $9)
                            ON CONFLICT (tenant_id, session_id, entry_id) DO NOTHING
                            """,
                            tid,
                            sid,
                            eid,
                            prev_id,
                            mm['role'],
                            mm['content'],
                            mm['tool_call_id'],
                            mm['tool_calls_json'],
                            idx,
                        )
                        prev_id = eid
                    if leaf is None and prev_id is not None:
                        await self._conn.execute(
                            'UPDATE bp01_agent_sessions SET active_leaf_id = $3 WHERE tenant_id = $1 AND session_id = $2 AND active_leaf_id IS NULL',
                            tid,
                            sid,
                            prev_id,
                        )
        await self._conn.execute(
            """
            DELETE FROM bp01_agent_session_messages m
            WHERE NOT EXISTS (
                SELECT 1 FROM bp01_agent_sessions s
                WHERE s.tenant_id = m.tenant_id AND s.session_id = m.session_id
                  AND s.state = 'active' AND s.deletion_state = 'active'
            )
            """
        )

    @staticmethod
    def _validate_unclosed_tool_calls_at_path(path_entries: List[dict]) -> None:
        if not path_entries:
            return
        pending_call_ids: Optional[set] = None
        for entry in path_entries:
            role = entry['role']
            if pending_call_ids is not None:
                if role != 'tool':
                    raise ValueError('agent-session-incomplete-tool-call-branch')
                tcid = str(entry.get('tool_call_id') or '').strip()
                if not tcid or tcid not in pending_call_ids:
                    raise ValueError('agent-session-incomplete-tool-call-branch')
                pending_call_ids.remove(tcid)
                if not pending_call_ids:
                    pending_call_ids = None
                continue
            if role == 'assistant' and entry.get('tool_calls'):
                pending_call_ids = {
                    str(tc['call_id']).strip()
                    for tc in entry['tool_calls']
                    if isinstance(tc, dict) and str(tc.get('call_id') or '').strip()
                }
                if not pending_call_ids:
                    raise ValueError('agent-session-incomplete-tool-call-branch')
            elif role == 'tool':
                raise ValueError('agent-session-incomplete-tool-call-branch')
        if pending_call_ids:
            raise ValueError('agent-session-incomplete-tool-call-branch')

    async def _reconstruct_pg_active_path(
        self,
        conn: Any,
        session_id: str,
        active_leaf_id: Optional[str],
        *,
        include_reasoning: bool = False,
    ) -> List[dict]:
        if active_leaf_id is None:
            return []
        rows = await conn.fetch(
            """
            SELECT entry_id, session_id, tenant_id, parent_entry_id, entry_kind, turn_id,
                   role, content, tool_call_id, tool_calls_json, reasoning_content, model, created_seq
            FROM bp01_agent_session_entries
            WHERE tenant_id = $1 AND session_id = $2
            """,
            self._tenant_id,
            session_id,
        )
        by_id = {}
        for r in rows:
            rm = dict(r)
            item = {
                'entry_id': rm['entry_id'],
                'session_id': rm['session_id'],
                'tenant_id': rm['tenant_id'],
                'parent_entry_id': rm.get('parent_entry_id'),
                'entry_kind': rm.get('entry_kind', 'message'),
                'turn_id': rm.get('turn_id', ''),
                'role': rm['role'],
                'content': rm['content'],
                'tool_call_id': rm.get('tool_call_id', ''),
                'tool_calls': list(json.loads(rm.get('tool_calls_json', '[]'))),
                'model': rm.get('model', ''),
                'seq': int(rm['created_seq']),
                'created_seq': int(rm['created_seq']),
            }
            if include_reasoning:
                item['reasoning_content'] = rm.get('reasoning_content', '')
            by_id[rm['entry_id']] = item
        path: List[dict] = []
        seen: set = set()
        curr: Optional[str] = active_leaf_id
        while curr is not None:
            if curr in seen:
                raise ValueError('agent-session-tree-cycle-detected')
            seen.add(curr)
            node = by_id.get(curr)
            if node is None:
                raise ValueError('agent-session-broken-leaf-pointer')
            path.append(node)
            if len(path) > MAX_SESSION_TREE_DEPTH:
                raise ValueError('agent-session-tree-depth-exceeded')
            curr = node['parent_entry_id']
        path.reverse()
        return path

    def create_session(
        self,
        *,
        session_id: str,
        tenant_id: str,
        principal_id: str,
        grant_id: str,
        system_prompt: str,
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            try:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT session_id FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    if existing is not None:
                        raise ValueError(f'agent-session-already-exists:{session_id}')
                    await conn.execute(
                        """
                        INSERT INTO bp01_agent_sessions (
                            tenant_id, session_id, principal_id, grant_id, state,
                            system_prompt, erased_message_count, deleted_by_principal_id,
                            deleted_reason, tombstone_digest, active_leaf_id, version, deletion_state, erasure_proof_version
                        ) VALUES ($1, $2, $3, $4, 'active', $5, 0, '', '', '', NULL, 1, 'active', 0)
                        """,
                        self._tenant_id,
                        session_id,
                        principal_id,
                        grant_id,
                        system_prompt,
                    )
            except Exception as exc:
                if getattr(exc, 'sqlstate', None) == '23505':
                    raise ValueError(f'agent-session-already-exists:{session_id}') from exc
                raise
            return {
                'session_id': session_id,
                'tenant_id': self._tenant_id,
                'principal_id': principal_id,
                'grant_id': grant_id,
                'state': 'active',
                'deletion_state': 'active',
                'version': 1,
                'active_leaf_id': None,
                'system_prompt': system_prompt,
                'message_count': 0,
                'erased_message_count': 0,
                'deleted_by_principal_id': '',
                'deleted_reason': '',
                'tombstone_digest': '',
            }

        return self._run_db_op(_op, idempotent_read=False)

    def get_session(self, session_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT session_id, tenant_id, principal_id, grant_id, state,
                       system_prompt, erased_message_count, deleted_by_principal_id,
                       deleted_reason, tombstone_digest, active_leaf_id, version,
                       deletion_state, erasure_proof_version
                FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                """,
                self._tenant_id,
                session_id,
            )
            if row is None:
                return None
            rm = dict(row)
            del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
            is_active = (rm['state'] == 'active' and del_state == 'active')
            leaf = rm.get('active_leaf_id') if is_active else None
            if is_active:
                entry_cnt = int(
                    await conn.fetchval(
                        'SELECT COUNT(*) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    or 0
                )
                if entry_cnt > 0:
                    msg_count = len(await self._reconstruct_pg_active_path(conn, session_id, leaf))
                else:
                    msg_count = int(
                        await conn.fetchval(
                            'SELECT COUNT(*) FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                            self._tenant_id,
                            session_id,
                        )
                        or 0
                    )
            else:
                msg_count = 0
            out = {
                'session_id': rm['session_id'],
                'tenant_id': rm['tenant_id'],
                'principal_id': rm['principal_id'],
                'grant_id': rm['grant_id'],
                'state': rm['state'],
                'deletion_state': del_state,
                'version': int(rm.get('version', 1)),
                'active_leaf_id': leaf,
                'system_prompt': rm['system_prompt'] if is_active else '',
                'message_count': msg_count,
                'erased_message_count': int(rm['erased_message_count']),
                'deleted_by_principal_id': rm['deleted_by_principal_id'],
                'deleted_reason': rm['deleted_reason'],
                'tombstone_digest': rm['tombstone_digest'],
            }
            if rm['state'] == 'deleted' or del_state == 'deleting':
                out['erasure_guarantee'] = 'postgresql-logical-delete-tombstone'
            return out

        return self._run_db_op(_op, idempotent_read=True)

    def list_sessions(self, *, principal_id: Optional[str] = None) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            if principal_id is not None:
                rows = await conn.fetch(
                    """
                    SELECT s.session_id, s.tenant_id, s.principal_id, s.grant_id, s.state,
                           s.erased_message_count, s.deleted_by_principal_id,
                           s.deleted_reason, s.tombstone_digest, s.active_leaf_id, s.version,
                           s.deletion_state,
                           (SELECT COUNT(*) FROM bp01_agent_session_messages m
                            WHERE m.tenant_id = s.tenant_id AND m.session_id = s.session_id) AS msg_cnt
                    FROM bp01_agent_sessions s
                    WHERE s.tenant_id = $1 AND s.principal_id = $2
                    ORDER BY s.session_id ASC
                    """,
                    self._tenant_id,
                    principal_id,
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT s.session_id, s.tenant_id, s.principal_id, s.grant_id, s.state,
                           s.erased_message_count, s.deleted_by_principal_id,
                           s.deleted_reason, s.tombstone_digest, s.active_leaf_id, s.version,
                           s.deletion_state,
                           (SELECT COUNT(*) FROM bp01_agent_session_messages m
                            WHERE m.tenant_id = s.tenant_id AND m.session_id = s.session_id) AS msg_cnt
                    FROM bp01_agent_sessions s
                    WHERE s.tenant_id = $1
                    ORDER BY s.session_id ASC
                    """,
                    self._tenant_id,
                )
            out: List[dict] = []
            for r in rows:
                rm = dict(r)
                del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
                is_active = (rm['state'] == 'active' and del_state == 'active')
                leaf = rm.get('active_leaf_id') if is_active else None
                if is_active and leaf is not None:
                    msg_cnt = len(await self._reconstruct_pg_active_path(conn, rm['session_id'], leaf))
                elif is_active:
                    msg_cnt = int(rm.get('msg_cnt') or 0)
                else:
                    msg_cnt = 0
                out.append(
                    {
                        'session_id': rm['session_id'],
                        'tenant_id': rm['tenant_id'],
                        'principal_id': rm['principal_id'],
                        'grant_id': rm['grant_id'],
                        'state': rm['state'],
                        'deletion_state': del_state,
                        'version': int(rm.get('version', 1)),
                        'active_leaf_id': leaf,
                        'message_count': msg_cnt,
                        'erased_message_count': int(rm['erased_message_count']),
                        'deleted_by_principal_id': rm['deleted_by_principal_id'],
                        'deleted_reason': rm['deleted_reason'],
                        'tombstone_digest': rm['tombstone_digest'],
                    }
                )
            return out

        return self._run_db_op(_op, idempotent_read=True)

    def list_session_messages(self, session_id: str, *, include_reasoning: bool = False) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            s_row = await conn.fetchrow(
                'SELECT state, deletion_state, active_leaf_id FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2',
                self._tenant_id,
                session_id,
            )
            if s_row is None:
                return []
            sm = dict(s_row)
            del_state = sm.get('deletion_state') or ('deleted' if sm['state'] == 'deleted' else 'active')
            if sm['state'] != 'active' or del_state != 'active':
                return []
            entry_cnt = int(
                await conn.fetchval(
                    'SELECT COUNT(*) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                or 0
            )
            if entry_cnt > 0 or sm.get('active_leaf_id') is not None:
                return await self._reconstruct_pg_active_path(
                    conn,
                    session_id,
                    sm.get('active_leaf_id'),
                    include_reasoning=include_reasoning,
                )
            rows = await conn.fetch(
                """
                SELECT seq, role, content, tool_call_id, tool_calls_json
                FROM bp01_agent_session_messages
                WHERE tenant_id = $1 AND session_id = $2
                ORDER BY seq ASC
                """,
                self._tenant_id,
                session_id,
            )
            return [
                {
                    'seq': int(r['seq']),
                    'role': r['role'],
                    'content': r['content'],
                    'tool_call_id': r['tool_call_id'],
                    'tool_calls': list(json.loads(r['tool_calls_json'])),
                }
                for r in rows
            ]

        return self._run_db_op(_op, idempotent_read=True)

    def get_session_tree(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        include_reasoning: bool = False,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            row = await conn.fetchrow(
                """
                SELECT tenant_id, principal_id, grant_id, state, deletion_state, active_leaf_id,
                       version, erased_message_count, tombstone_digest
                FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                """,
                self._tenant_id,
                session_id,
            )
            if row is None:
                raise ValueError(f'agent-session-not-found:{session_id}')
            rm = dict(row)
            if rm['tenant_id'] != caller_tenant_id:
                raise PermissionError('agent-session-tenant-mismatch')
            if not allow_tenant_admin_override and rm['principal_id'] != caller_principal_id:
                raise PermissionError('agent-session-principal-mismatch')
            del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
            if rm['state'] != 'active' or del_state != 'active':
                return {
                    'session_id': session_id,
                    'tenant_id': rm['tenant_id'],
                    'principal_id': rm['principal_id'],
                    'grant_id': rm['grant_id'],
                    'state': rm['state'],
                    'deletion_state': del_state,
                    'version': int(rm.get('version', 1)),
                    'active_leaf_id': None,
                    'entries': [],
                    'active_path': [],
                    'erased_message_count': int(rm['erased_message_count']),
                    'tombstone_digest': rm['tombstone_digest'],
                    'erasure_guarantee': 'postgresql-logical-delete-tombstone',
                }
            # Non-owner metadata override (tenant_admin / auditor) MUST NOT expose plaintext conversation entries.
            if rm['principal_id'] != caller_principal_id:
                return {
                    'session_id': session_id,
                    'tenant_id': rm['tenant_id'],
                    'principal_id': rm['principal_id'],
                    'grant_id': rm['grant_id'],
                    'state': rm['state'],
                    'deletion_state': del_state,
                    'version': int(rm.get('version', 1)),
                    'active_leaf_id': rm.get('active_leaf_id'),
                    'entries': [],
                    'active_path': [],
                }
            rows = await conn.fetch(
                """
                SELECT entry_id, session_id, tenant_id, parent_entry_id, entry_kind, turn_id,
                       role, content, tool_call_id, tool_calls_json, reasoning_content, model, created_seq
                FROM bp01_agent_session_entries
                WHERE tenant_id = $1 AND session_id = $2
                ORDER BY created_seq ASC, entry_id ASC
                """,
                self._tenant_id,
                session_id,
            )
            entries: List[dict] = []
            for r in rows:
                em = dict(r)
                item = {
                    'entry_id': em['entry_id'],
                    'session_id': em['session_id'],
                    'tenant_id': em['tenant_id'],
                    'parent_entry_id': em.get('parent_entry_id'),
                    'entry_kind': em.get('entry_kind', 'message'),
                    'turn_id': em.get('turn_id', ''),
                    'role': em['role'],
                    'content': em['content'],
                    'tool_call_id': em.get('tool_call_id', ''),
                    'tool_calls': list(json.loads(em.get('tool_calls_json', '[]'))),
                    'model': em.get('model', ''),
                    'created_seq': int(em['created_seq']),
                }
                if include_reasoning:
                    item['reasoning_content'] = em.get('reasoning_content', '')
                entries.append(item)
            active_path = await self._reconstruct_pg_active_path(
                conn,
                session_id,
                rm.get('active_leaf_id'),
                include_reasoning=include_reasoning,
            )
            return {
                'session_id': session_id,
                'tenant_id': rm['tenant_id'],
                'principal_id': rm['principal_id'],
                'grant_id': rm['grant_id'],
                'state': rm['state'],
                'deletion_state': del_state,
                'version': int(rm.get('version', 1)),
                'active_leaf_id': rm.get('active_leaf_id'),
                'entries': entries,
                'active_path': active_path,
            }

        return self._run_db_op(_op, idempotent_read=True)

    async def _append_pg_session_entries_in_tx(
        self,
        conn: Any,
        *,
        session_id: str,
        tenant_id: str,
        expected_version: Optional[int],
        expected_active_leaf_id: Optional[str],
        use_cas: bool,
        entries: List[dict],
        execution_id: Optional[str] = None,
    ) -> dict:
        if execution_id is not None and (not isinstance(execution_id, str) or not execution_id.strip()):
            raise ValueError('agent-invalid-execution-id')
        row = await conn.fetchrow(
            """
            SELECT tenant_id, state, deletion_state, version, active_leaf_id,
                   active_turn_exec_id, active_turn_lease_until,
                   EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
            FROM bp01_agent_sessions
            WHERE tenant_id = $1 AND session_id = $2
            FOR UPDATE
            """,
            self._tenant_id,
            session_id,
        )
        if row is None:
            raise ValueError(f'agent-session-not-found:{session_id}')
        rm = dict(row)
        now_val = float(rm['db_now']) if rm.get('db_now') is not None else float(time.time())
        if rm['tenant_id'] != tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
        if rm['state'] != 'active' or del_state != 'active':
            raise PermissionError('agent-session-deleted')
        current_version = int(rm.get('version', 1))
        current_leaf = rm.get('active_leaf_id')
        cur_exec = str(rm.get('active_turn_exec_id') or '')
        cur_exp = float(rm.get('active_turn_lease_until') or 0.0)
        if use_cas:
            if current_version != int(expected_version) or current_leaf != expected_active_leaf_id:
                raise ValueError('agent-session-cas-conflict')
        if execution_id is not None:
            if not cur_exec or cur_exec != execution_id or cur_exp <= now_val:
                raise ValueError('agent-session-cas-conflict')
        elif cur_exec and cur_exp > now_val:
            raise ValueError('agent-session-cas-conflict')
        existing_cnt = int(
            await conn.fetchval(
                'SELECT COUNT(*) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                self._tenant_id,
                session_id,
            )
            or 0
        )
        if existing_cnt + len(entries) > MAX_SESSION_TREE_ENTRIES:
            raise ValueError('agent-session-tree-entries-limit-exceeded')
        base_path = await self._reconstruct_pg_active_path(conn, session_id, current_leaf)
        if len(base_path) + len(entries) > MAX_SESSION_TREE_DEPTH:
            raise ValueError('agent-session-tree-depth-exceeded')
        max_seq = int(
            await conn.fetchval(
                'SELECT COALESCE(MAX(created_seq), 0) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                self._tenant_id,
                session_id,
            )
            or 0
        )
        parent_id: Optional[str] = current_leaf
        appended_ids: List[str] = []
        for entry in entries:
            max_seq += 1
            eid = str(entry.get('entry_id') or f'{session_id}:e:{max_seq}:{hashlib.sha256((str(parent_id) + str(max_seq)).encode()).hexdigest()[:8]}')
            if eid == parent_id:
                raise ValueError('agent-session-tree-cycle-detected')
            await conn.execute(
                """
                INSERT INTO bp01_agent_session_entries (
                    tenant_id, session_id, entry_id, parent_entry_id, entry_kind,
                    turn_id, role, content, tool_call_id, tool_calls_json,
                    reasoning_content, model, created_seq
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
                """,
                self._tenant_id,
                session_id,
                eid,
                parent_id,
                str(entry.get('entry_kind', 'message')),
                str(entry.get('turn_id', '')),
                str(entry['role']),
                str(entry.get('content', '')),
                str(entry.get('tool_call_id', '')),
                json.dumps(entry.get('tool_calls', []), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                str(entry.get('reasoning_content', '')),
                str(entry.get('model', '')),
                max_seq,
            )
            parent_id = eid
            appended_ids.append(eid)
        new_version = current_version + 1
        if execution_id is not None:
            updated = await conn.fetchrow(
                """
                UPDATE bp01_agent_sessions
                SET active_leaf_id = $3, version = $4, active_turn_exec_id = '', active_turn_lease_until = 0.0
                WHERE tenant_id = $1 AND session_id = $2 AND state = 'active' AND deletion_state = 'active'
                  AND version = $5 AND active_leaf_id IS NOT DISTINCT FROM $6
                  AND active_turn_exec_id <> '' AND active_turn_exec_id = $7
                  AND active_turn_lease_until > EXTRACT(EPOCH FROM clock_timestamp())
                RETURNING session_id
                """,
                self._tenant_id,
                session_id,
                parent_id,
                new_version,
                current_version,
                current_leaf,
                execution_id,
            )
        else:
            updated = await conn.fetchrow(
                """
                UPDATE bp01_agent_sessions
                SET active_leaf_id = $3, version = $4, active_turn_exec_id = '', active_turn_lease_until = 0.0
                WHERE tenant_id = $1 AND session_id = $2 AND state = 'active' AND deletion_state = 'active'
                  AND version = $5 AND active_leaf_id IS NOT DISTINCT FROM $6
                  AND (
                    active_turn_exec_id = ''
                    OR active_turn_lease_until <= EXTRACT(EPOCH FROM clock_timestamp())
                  )
                RETURNING session_id
                """,
                self._tenant_id,
                session_id,
                parent_id,
                new_version,
                current_version,
                current_leaf,
            )
        if updated is None:
            raise ValueError('agent-session-cas-conflict')
        return {
            'session_id': session_id,
            'version': new_version,
            'active_leaf_id': parent_id,
            'appended_entry_ids': appended_ids,
            'active_path_count': len(base_path) + len(entries),
        }

    def append_session_entries_cas(
        self,
        *,
        session_id: str,
        tenant_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        entries: List[dict],
        execution_id: Optional[str] = None,
    ) -> dict:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                return await self._append_pg_session_entries_in_tx(
                    conn,
                    session_id=session_id,
                    tenant_id=tenant_id,
                    expected_version=expected_version,
                    expected_active_leaf_id=expected_active_leaf_id,
                    use_cas=True,
                    entries=entries,
                    execution_id=execution_id,
                )

        return self._run_db_op(_op, idempotent_read=False)

    def acquire_session_turn_slot(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        expected_version: int,
        expected_active_leaf_id: Optional[str],
        execution_id: str,
        lease_expires_at: float,
        allow_tenant_admin_override: bool = False,
    ) -> None:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError('agent-invalid-execution-id')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT tenant_id, principal_id, state, deletion_state, version, active_leaf_id,
                           active_turn_exec_id, active_turn_lease_until,
                           EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
                    FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    session_id,
                )
                if row is None:
                    raise ValueError(f'agent-session-not-found:{session_id}')
                rm = dict(row)
                if not allow_tenant_admin_override and rm['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-session-principal-mismatch')
                del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
                if rm['state'] != 'active' or del_state != 'active':
                    raise PermissionError('agent-session-deleted')
                if int(rm.get('version', 1)) != int(expected_version) or rm.get('active_leaf_id') != expected_active_leaf_id:
                    raise ValueError('agent-session-cas-conflict')
                cur_exec = rm.get('active_turn_exec_id') or ''
                cur_exp = float(rm.get('active_turn_lease_until') or 0.0)
                now_val = float(rm['db_now']) if rm.get('db_now') is not None else float(time.time())
                if cur_exec and cur_exec != execution_id and cur_exp > now_val:
                    raise ValueError('agent-session-cas-conflict')
                updated = await conn.fetchrow(
                    """
                    UPDATE bp01_agent_sessions
                    SET active_turn_exec_id = $3, active_turn_lease_until = $4
                    WHERE tenant_id = $1 AND session_id = $2 AND state = 'active' AND deletion_state = 'active'
                      AND version = $5 AND active_leaf_id IS NOT DISTINCT FROM $6
                      AND (
                          active_turn_exec_id = ''
                          OR active_turn_exec_id = $3
                          OR active_turn_lease_until <= EXTRACT(EPOCH FROM clock_timestamp())
                      )
                    RETURNING session_id
                    """,
                    self._tenant_id,
                    session_id,
                    execution_id,
                    float(lease_expires_at),
                    int(expected_version),
                    expected_active_leaf_id,
                )
                if updated is None:
                    raise ValueError('agent-session-cas-conflict')

        self._run_db_op(_op, idempotent_read=False)

    def verify_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
        expected_version: int,
    ) -> bool:
        if not isinstance(execution_id, str) or not execution_id.strip():
            return False

        async def _op(conn: Any) -> bool:
            row = await conn.fetchrow(
                """
                SELECT state, deletion_state, version, active_turn_exec_id, active_turn_lease_until,
                       EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
                FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                """,
                self._tenant_id,
                session_id,
            )
            if row is None:
                return False
            rm = dict(row)
            del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
            if rm['state'] != 'active' or del_state != 'active':
                return False
            if int(rm.get('version', 1)) != int(expected_version) or rm.get('active_turn_exec_id') != execution_id:
                return False
            now_val = float(rm['db_now']) if rm.get('db_now') is not None else float(time.time())
            if float(rm.get('active_turn_lease_until') or 0.0) <= now_val:
                return False
            return True

        return bool(self._run_db_op(_op, idempotent_read=True))

    def release_session_turn_slot(
        self,
        *,
        session_id: str,
        execution_id: str,
    ) -> None:
        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError('agent-invalid-execution-id')
        async def _op(conn: Any) -> None:
            async with conn.transaction():
                await conn.execute(
                    """
                    UPDATE bp01_agent_sessions
                    SET active_turn_exec_id = '', active_turn_lease_until = 0.0
                    WHERE tenant_id = $1 AND session_id = $2 AND active_turn_exec_id = $3
                    """,
                    self._tenant_id,
                    session_id,
                    execution_id,
                )

        self._run_db_op(_op, idempotent_read=False)

    def switch_session_leaf(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_entry_id: Optional[str],
        expected_version: Optional[int] = None,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT tenant_id, principal_id, state, deletion_state, version, active_leaf_id,
                           active_turn_exec_id, active_turn_lease_until,
                           EXTRACT(EPOCH FROM clock_timestamp()) AS db_now
                    FROM bp01_agent_sessions
                    WHERE tenant_id = $1 AND session_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    session_id,
                )
                if row is None:
                    raise ValueError(f'agent-session-not-found:{session_id}')
                rm = dict(row)
                now_val = float(rm['db_now']) if rm.get('db_now') is not None else float(time.time())
                if rm['tenant_id'] != caller_tenant_id:
                    raise PermissionError('agent-session-tenant-mismatch')
                if not allow_tenant_admin_override and rm['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-session-principal-mismatch')
                del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
                if rm['state'] != 'active' or del_state != 'active':
                    raise PermissionError('agent-session-deleted')
                current_version = int(rm.get('version', 1))
                current_leaf = rm.get('active_leaf_id')
                active_exec = str(rm.get('active_turn_exec_id') or '')
                active_lease = float(rm.get('active_turn_lease_until') or 0.0)
                if active_exec and active_lease > now_val:
                    raise ValueError('agent-session-cas-conflict')
                if expected_version is not None and current_version != int(expected_version):
                    raise ValueError('agent-session-cas-conflict')
                if target_entry_id is not None:
                    t_row = await conn.fetchrow(
                        'SELECT entry_id FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2 AND entry_id = $3',
                        self._tenant_id,
                        session_id,
                        target_entry_id,
                    )
                    if t_row is None:
                        raise ValueError(f'agent-session-entry-not-found:{target_entry_id}')
                    path = await self._reconstruct_pg_active_path(conn, session_id, target_entry_id)
                    self._validate_unclosed_tool_calls_at_path(path)
                new_version = current_version + 1
                updated = await conn.fetchrow(
                    """
                    UPDATE bp01_agent_sessions
                    SET active_leaf_id = $3, version = $4, active_turn_exec_id = '', active_turn_lease_until = 0.0
                    WHERE tenant_id = $1 AND session_id = $2 AND state = 'active' AND deletion_state = 'active'
                      AND version = $5 AND active_leaf_id IS NOT DISTINCT FROM $6
                      AND (active_turn_exec_id = '' OR active_turn_lease_until <= EXTRACT(EPOCH FROM clock_timestamp()))
                    RETURNING session_id
                    """,
                    self._tenant_id,
                    session_id,
                    target_entry_id,
                    new_version,
                    current_version,
                    current_leaf,
                )
                if updated is None:
                    raise ValueError('agent-session-cas-conflict')
                return {
                    'session_id': session_id,
                    'tenant_id': caller_tenant_id,
                    'active_leaf_id': target_entry_id,
                    'version': new_version,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def append_session_messages(
        self,
        *,
        session_id: str,
        tenant_id: str,
        messages: List[dict],
    ) -> int:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> int:
            async with conn.transaction():
                res = await self._append_pg_session_entries_in_tx(
                    conn,
                    session_id=session_id,
                    tenant_id=tenant_id,
                    expected_version=None,
                    expected_active_leaf_id=None,
                    use_cas=False,
                    entries=messages,
                )
                return int(res['active_path_count'])

        return self._run_db_op(_op, idempotent_read=False)

    def delete_session(
        self,
        *,
        session_id: str,
        caller_tenant_id: str,
        caller_principal_id: str,
        reason: str,
        allow_tenant_admin_override: bool = False,
    ) -> dict:
        if caller_tenant_id != self._tenant_id:
            raise PermissionError('agent-session-tenant-mismatch')

        async def _op(conn: Any) -> dict:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT tenant_id, principal_id, grant_id, state, deletion_state,
                           version, erased_message_count, deleted_entry_count,
                           deleted_by_principal_id, deleted_reason, tombstone_digest,
                           erasure_proof_version
                    FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                    FOR UPDATE
                    """,
                    self._tenant_id,
                    session_id,
                )
                if row is None:
                    raise ValueError(f'agent-session-not-found:{session_id}')
                rm = dict(row)
                if rm['tenant_id'] != caller_tenant_id:
                    raise PermissionError('agent-session-tenant-mismatch')
                if not allow_tenant_admin_override and rm['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-session-principal-mismatch')
                del_state = rm.get('deletion_state') or ('deleted' if rm['state'] == 'deleted' else 'active')
                await conn.execute(
                    """
                    UPDATE bp01_agent_run_intents
                    SET cancel_requested = TRUE, cancel_reason = $3, cancelled_by_principal_id = $4
                    WHERE tenant_id = $1 AND session_id = $2 AND state = 'running'
                    """,
                    self._tenant_id,
                    session_id,
                    reason,
                    caller_principal_id,
                )
                turn_rows = await conn.fetch(
                    "SELECT DISTINCT turn_id FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2 AND turn_id != ''",
                    self._tenant_id,
                    session_id,
                )
                turn_ids = [str(dict(r)['turn_id']) for r in turn_rows if dict(r).get('turn_id')]
                await conn.execute(
                    'DELETE FROM bp01_tool_call_claims WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                if turn_ids:
                    await conn.execute(
                        'DELETE FROM bp01_tool_call_claims WHERE tenant_id = $1 AND turn_id = ANY($2::text[])',
                        self._tenant_id,
                        turn_ids,
                    )
                if rm['state'] == 'deleted' and del_state == 'deleted':
                    await conn.execute(
                        'DELETE FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    await conn.execute(
                        'DELETE FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    return {
                        'session_id': session_id,
                        'tenant_id': rm['tenant_id'],
                        'principal_id': rm['principal_id'],
                        'grant_id': rm['grant_id'],
                        'state': 'deleted',
                        'deletion_state': 'deleted',
                        'version': int(rm.get('version', 1)),
                        'message_count': 0,
                        'erased_message_count': int(rm['erased_message_count']),
                        'erased_entry_count': int(rm.get('deleted_entry_count') or 0),
                        'deleted_by_principal_id': rm['deleted_by_principal_id'],
                        'deleted_reason': rm['deleted_reason'],
                        'tombstone_digest': rm['tombstone_digest'],
                        'erasure_proof_version': int(rm.get('erasure_proof_version', 0)),
                        'erasure_guarantee': 'postgresql-logical-delete-tombstone',
                    }
                msg_cnt = int(
                    await conn.fetchval(
                        'SELECT COUNT(*) FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    or 0
                )
                entry_cnt = int(
                    await conn.fetchval(
                        'SELECT COUNT(*) FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                        self._tenant_id,
                        session_id,
                    )
                    or 0
                )
                erased_count = max(msg_cnt, entry_cnt) if (msg_cnt > 0 and entry_cnt > 0) else (msg_cnt + entry_cnt)
                last_version = int(rm.get('version', 1)) + 1
                tombstone = compute_session_tombstone_v2_digest(
                    tenant_id=rm['tenant_id'],
                    session_id=session_id,
                    owner_principal_id=rm['principal_id'],
                    grant_id=rm['grant_id'],
                    erased_message_count=erased_count,
                    erased_entry_count=entry_cnt,
                    deleted_by_principal_id=caller_principal_id,
                    deleted_reason=reason,
                    last_version=last_version,
                )
                await conn.execute(
                    'DELETE FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                await conn.execute(
                    'DELETE FROM bp01_agent_session_entries WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                await conn.execute(
                    """
                    UPDATE bp01_agent_sessions
                    SET state = 'deleted',
                        deletion_state = 'deleted',
                        active_leaf_id = NULL,
                        active_turn_exec_id = '',
                        active_turn_lease_until = 0.0,
                        version = $7,
                        system_prompt = '',
                        erased_message_count = $3,
                        deleted_entry_count = $8,
                        deleted_by_principal_id = $4,
                        deleted_reason = $5,
                        tombstone_digest = $6,
                        erasure_proof_version = 2
                    WHERE tenant_id = $1 AND session_id = $2
                    """,
                    self._tenant_id,
                    session_id,
                    erased_count,
                    caller_principal_id,
                    reason,
                    tombstone,
                    last_version,
                    entry_cnt,
                )
                now_outbox = time.time()
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_session_cleanup_outbox (
                        outbox_id, tenant_id, session_id, tombstone_digest, deletion_version,
                        required_scopes_json, status, attempts, next_retry_at,
                        claim_owner, claim_epoch, claim_expires_at, last_error, created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, 'pending', 0, $7, '', 0, 0, '', $7, $7)
                    ON CONFLICT (tenant_id, session_id) DO NOTHING
                    """,
                    f'sco_{secrets.token_hex(10)}',
                    self._tenant_id,
                    session_id,
                    tombstone,
                    last_version,
                    '["sandbox","computer","preview","delivery","uploads","tool_results","context","projects"]',
                    now_outbox,
                )
                return {
                    'session_id': session_id,
                    'tenant_id': rm['tenant_id'],
                    'principal_id': rm['principal_id'],
                    'grant_id': rm['grant_id'],
                    'state': 'deleted',
                    'deletion_state': 'deleted',
                    'version': last_version,
                    'message_count': 0,
                    'erased_message_count': erased_count,
                    'erased_entry_count': entry_cnt,
                    'deleted_by_principal_id': caller_principal_id,
                    'deleted_reason': reason,
                    'tombstone_digest': tombstone,
                    'erasure_proof_version': 2,
                    'erasure_guarantee': 'postgresql-logical-delete-tombstone',
                }

        return self._run_db_op(_op, idempotent_read=False)

    def has_active_turn_lease(self, session_id: str, *, now: Optional[float] = None) -> bool:
        ts = time.time() if now is None else float(now)

        async def _op(conn: Any) -> bool:
            row = await conn.fetchrow(
                "SELECT active_turn_exec_id, active_turn_lease_until FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2 AND state = 'active'",
                self._tenant_id,
                session_id,
            )
            if row is not None:
                rm = dict(row)
                if bool(str(rm.get('active_turn_exec_id') or '').strip()) and float(rm.get('active_turn_lease_until') or 0.0) > ts:
                    return True
            intent = await conn.fetchrow(
                "SELECT 1 FROM bp01_agent_run_intents WHERE tenant_id = $1 AND session_id = $2 AND state = 'running' LIMIT 1",
                self._tenant_id,
                session_id,
            )
            return intent is not None

        return self._run_db_op(_op, idempotent_read=True)

    def list_cleanup_outbox(self, *, status: Optional[str] = None, cross_tenant: bool = False) -> List[Dict[str, Any]]:
        async def _op(conn: Any) -> List[Dict[str, Any]]:
            if cross_tenant and status is not None:
                rows = await conn.fetch(
                    'SELECT * FROM bp01_agent_session_cleanup_outbox WHERE status = $1 ORDER BY created_at ASC',
                    status,
                )
            elif cross_tenant:
                rows = await conn.fetch('SELECT * FROM bp01_agent_session_cleanup_outbox ORDER BY created_at ASC')
            elif status is not None:
                rows = await conn.fetch(
                    'SELECT * FROM bp01_agent_session_cleanup_outbox WHERE tenant_id = $1 AND status = $2 ORDER BY created_at ASC',
                    self._tenant_id, status,
                )
            else:
                rows = await conn.fetch(
                    'SELECT * FROM bp01_agent_session_cleanup_outbox WHERE tenant_id = $1 ORDER BY created_at ASC',
                    self._tenant_id,
                )
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                raw = d.pop('required_scopes_json', '[]')
                d['required_scopes'] = json.loads(raw) if isinstance(raw, str) else list(raw)
                out.append(d)
            return out

        return self._run_db_op(_op, idempotent_read=True)

    def claim_due_cleanup_outbox(
        self,
        *,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
        limit: int = 16,
        cross_tenant: bool = False,
    ) -> List[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        lim = max(1, min(int(limit), 64))
        clean_owner = str(owner or 'worker')[:128]

        async def _op(conn: Any) -> List[Dict[str, Any]]:
            async with conn.transaction():
                if cross_tenant:
                    rows = await conn.fetch(
                        """
                        SELECT outbox_id, claim_epoch FROM bp01_agent_session_cleanup_outbox
                        WHERE (status = 'pending' AND next_retry_at <= $1)
                           OR (status = 'retrying' AND claim_expires_at <= $1)
                        ORDER BY created_at ASC
                        LIMIT $2
                        FOR UPDATE SKIP LOCKED
                        """,
                        ts, lim,
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT outbox_id, claim_epoch FROM bp01_agent_session_cleanup_outbox
                        WHERE tenant_id = $1
                          AND ((status = 'pending' AND next_retry_at <= $2)
                            OR (status = 'retrying' AND claim_expires_at <= $2))
                        ORDER BY created_at ASC
                        LIMIT $3
                        FOR UPDATE SKIP LOCKED
                        """,
                        self._tenant_id, ts, lim,
                    )
                claimed: List[Dict[str, Any]] = []
                for r in rows:
                    oid = str(r['outbox_id'])
                    prev_ep = int(r['claim_epoch'] or 0)
                    next_ep = prev_ep + 1
                    full = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_session_cleanup_outbox
                        SET status = 'retrying', claim_owner = $1, claim_epoch = $2,
                            claim_expires_at = $3, updated_at = $4
                        WHERE outbox_id = $5 AND claim_epoch = $6
                        RETURNING *
                        """,
                        clean_owner, next_ep, exp, ts, oid, prev_ep,
                    )
                    if full is not None:
                        d = dict(full)
                        raw = d.pop('required_scopes_json', '[]')
                        d['required_scopes'] = json.loads(raw) if isinstance(raw, str) else list(raw)
                        claimed.append(d)
                return claimed

        return self._run_db_op(_op, idempotent_read=False)

    def claim_session_cleanup_outbox(
        self,
        *,
        session_id: str,
        owner: str,
        now: Optional[float] = None,
        lease_seconds: float = 60.0,
        tenant_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, float(lease_seconds))
        clean_owner = str(owner or 'sync')[:128]
        eff_tid = tenant_id or self._tenant_id

        async def _op(conn: Any) -> Optional[Dict[str, Any]]:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    SELECT outbox_id, claim_epoch FROM bp01_agent_session_cleanup_outbox
                    WHERE tenant_id = $1 AND session_id = $2
                      AND (status = 'pending' OR (status = 'retrying' AND claim_expires_at <= $3))
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                    """,
                    eff_tid, session_id, ts,
                )
                if row is None:
                    return None
                oid = str(row['outbox_id'])
                prev_ep = int(row['claim_epoch'] or 0)
                next_ep = prev_ep + 1
                full = await conn.fetchrow(
                    """
                    UPDATE bp01_agent_session_cleanup_outbox
                    SET status = 'retrying', claim_owner = $1, claim_epoch = $2,
                        claim_expires_at = $3, updated_at = $4
                    WHERE outbox_id = $5 AND claim_epoch = $6
                    RETURNING *
                    """,
                    clean_owner, next_ep, exp, ts, oid, prev_ep,
                )
                if full is None:
                    return None
                d = dict(full)
                raw = d.pop('required_scopes_json', '[]')
                d['required_scopes'] = json.loads(raw) if isinstance(raw, str) else list(raw)
                return d

        return self._run_db_op(_op, idempotent_read=False)

    def has_session_cleanup_outbox(self, session_id: str, *, tenant_id: Optional[str] = None) -> bool:
        eff_tid = tenant_id or self._tenant_id

        async def _op(conn: Any) -> bool:
            row = await conn.fetchrow(
                'SELECT 1 FROM bp01_agent_session_cleanup_outbox WHERE tenant_id = $1 AND session_id = $2 LIMIT 1',
                eff_tid, session_id,
            )
            return row is not None

        return self._run_db_op(_op, idempotent_read=True)

    def update_cleanup_outbox(
        self,
        *,
        session_id: str,
        status: str,
        last_error: str = '',
        next_retry_at: Optional[float] = None,
        claim_owner: Optional[str] = None,
        claim_epoch: Optional[int] = None,
        now: Optional[float] = None,
        tenant_id: Optional[str] = None,
    ) -> bool:
        ts = time.time() if now is None else float(now)
        eff_retry = ts if next_retry_at is None else float(next_retry_at)
        eff_tid = tenant_id or self._tenant_id

        async def _op(conn: Any) -> bool:
            async with conn.transaction():
                if claim_owner is not None and claim_epoch is not None:
                    row = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_session_cleanup_outbox
                        SET status = $1, last_error = $2, attempts = attempts + 1,
                            next_retry_at = $3, claim_owner = '', claim_expires_at = 0, updated_at = $4
                        WHERE tenant_id = $5 AND session_id = $6 AND claim_owner = $7 AND claim_epoch = $8
                        RETURNING outbox_id
                        """,
                        status, str(last_error or '')[:256], eff_retry, ts, eff_tid, session_id, claim_owner, int(claim_epoch),
                    )
                else:
                    row = await conn.fetchrow(
                        """
                        UPDATE bp01_agent_session_cleanup_outbox
                        SET status = $1, last_error = $2, attempts = attempts + 1,
                            next_retry_at = $3, claim_owner = '', claim_expires_at = 0, updated_at = $4
                        WHERE tenant_id = $5 AND session_id = $6
                        RETURNING outbox_id
                        """,
                        status, str(last_error or '')[:256], eff_retry, ts, eff_tid, session_id,
                    )
                return row is not None

        return self._run_db_op(_op, idempotent_read=False)

    def close(self) -> None:
        self._closed = True
        self._drop_connection()


_PLATFORM_SCHEMA_INIT_LOCK_KEYS = _advisory_lock_keys('veronica:pg:platform_state_schema:v1')
_NONCE_SCHEMA_INIT_LOCK_KEYS = _advisory_lock_keys('veronica:pg:replay_nonce_schema:v1')
_NONCE_CAPACITY_LOCK_KEYS = _advisory_lock_keys('veronica:pg:replay_nonce_capacity:v1')


class _BaseAsyncpgRunner:
    """Shared lazy-import `asyncpg` dedicated-loop connection helper with auto-reconnect."""

    def __init__(self, dsn: str, thread_name: str, *, connect_timeout: float = 10.0) -> None:
        self._dsn = _validate_postgres_dsn(dsn)
        if isinstance(connect_timeout, bool) or not isinstance(connect_timeout, (int, float)) or not math.isfinite(float(connect_timeout)) or float(connect_timeout) <= 0:
            raise ValueError('postgres-invalid-timeout')
        self._timeout = float(connect_timeout)
        self._redacted = _redact_dsn(self._dsn)
        self._thread_name = thread_name
        self._runtime_loop = get_postgres_runtime_loop()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._conn: Any = None
        self._init_lock = threading.RLock()
        self._op_guard = threading.RLock()
        self._closed = False

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        wait_s = (self._timeout * 2) if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=wait_s)

    def _drop_connection(self) -> None:
        with self._init_lock:
            conn = self._conn
            self._conn = None
            if conn is not None:
                try:
                    self._runtime_loop.run(conn.close(), timeout=min(self._timeout, 2.0), cleanup_grace=1.0)
                except Exception:
                    term_fn = getattr(conn, 'terminate', None)
                    if callable(term_fn):
                        async def _do_terminate() -> None:
                            term_fn()

                        try:
                            self._runtime_loop.run(_do_terminate(), timeout=1.0, cleanup_grace=0.5)
                        except Exception:
                            pass

    async def _init_schemas(self) -> None:
        raise NotImplementedError

    def _has_active_locks(self) -> bool:
        return False

    def _ensure_connected(self) -> Any:
        if self._closed:
            raise RuntimeError('postgres-store-closed')
        with self._init_lock:
            if self._closed:
                raise RuntimeError('postgres-store-closed')
            if self._conn is not None:
                if not _is_conn_closed(self._conn):
                    return self._conn
                if self._has_active_locks():
                    raise ConnectionError('postgres-advisory-lock-connection-lost')
                self._drop_connection()
            elif self._has_active_locks():
                raise ConnectionError('postgres-advisory-lock-connection-lost')
            try:
                self._conn = self._run(
                    self._runtime_loop.connect_session_lock_async(
                        self._dsn,
                        connect_timeout=self._timeout,
                    )
                )
                self._run(self._init_schemas())
                return self._conn
            except BaseException:
                self._drop_connection()
                raise

    def _run_db_op(self, op_factory: Callable[[Any], Any], *, allow_retry: bool = False) -> Any:
        with self._op_guard:
            max_attempts = 2 if (allow_retry and not self._has_active_locks()) else 1
            for attempt in range(max_attempts):
                conn = self._ensure_connected()
                try:
                    return self._run(op_factory(conn))
                except BaseException as exc:
                    if isinstance(exc, PostgresCommitOutcomeUnknownError):
                        self._drop_connection()
                        raise
                    stale = _is_stale_connection_error(exc, conn)
                    if stale and not self._has_active_locks():
                        self._drop_connection()
                        if attempt + 1 < max_attempts and not self._closed:
                            continue
                    raise

    def close(self) -> None:
        self._closed = True
        self._drop_connection()


class PostgresPlatformStateStore(_BaseAsyncpgRunner):
    """Shared PostgreSQL implementation of `PlatformStateStorePort` for multi-replica WorkOrders & Modules."""

    def __init__(self, dsn: str, *, connect_timeout: float = 10.0) -> None:
        super().__init__(dsn, 'veronica-pg-platform', connect_timeout=connect_timeout)
        self._held_locks: dict = {}
        self._unlock_dirty = False
        self._scope_locks: RefCountedLockPool[Tuple[int, int]] = RefCountedLockPool(lock_factory=threading.RLock)

    @contextlib.contextmanager
    def _acquire_scope_local_lock(self, keys: Tuple[int, int], wait_timeout: float) -> Iterator[None]:
        with self._scope_locks.acquire(
            keys,
            timeout=max(0.0, float(wait_timeout)),
            timeout_error='postgres-advisory-lock-timeout',
        ):
            yield

    def __repr__(self) -> str:
        return f"PostgresPlatformStateStore(dsn={self._redacted!r})"

    def _has_active_locks(self) -> bool:
        return bool(self._held_locks)

    async def _init_schemas(self) -> None:
        async with self._conn.transaction():
            await self._conn.execute(
                'SELECT pg_advisory_xact_lock($1, $2)',
                _PLATFORM_SCHEMA_INIT_LOCK_KEYS[0],
                _PLATFORM_SCHEMA_INIT_LOCK_KEYS[1],
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_workorder_state (
                    tenant_id TEXT NOT NULL,
                    work_order_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    owner_metadata_json TEXT NOT NULL,
                    owner_digest TEXT NOT NULL,
                    stores_bundle_b64 TEXT NOT NULL,
                    bundle_sha256 TEXT NOT NULL,
                    version BIGINT NOT NULL DEFAULT 1,
                    PRIMARY KEY (tenant_id, work_order_id)
                )
                """
            )
            await self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS veronica_module_state (
                    tenant_id TEXT NOT NULL PRIMARY KEY,
                    clock_value BIGINT NOT NULL,
                    pointers_json TEXT NOT NULL,
                    bp02_db_b64 TEXT NOT NULL,
                    bp02_db_sha256 TEXT NOT NULL,
                    version BIGINT NOT NULL DEFAULT 1
                )
                """
            )

    @contextlib.contextmanager
    def _scoped_advisory_lock(self, scope: str, *, wait_timeout: Optional[float] = None) -> Iterator[None]:
        lock_wait = self._timeout if wait_timeout is None else float(wait_timeout)
        keys = _advisory_lock_keys(scope)
        deadline = time.monotonic() + lock_wait
        with self._acquire_scope_local_lock(keys, lock_wait):
            acquired_here = False
            while True:
                with self._op_guard:
                    depth = self._held_locks.get(keys, 0)
                    if depth > 0:
                        self._ensure_connected()
                        self._held_locks[keys] = depth + 1
                        break
                    got_lock = False
                    for attempt in range(2):
                        conn = self._ensure_connected()
                        try:
                            got_lock = bool(
                                self._run(
                                    conn.fetchval('SELECT pg_try_advisory_lock($1, $2)', keys[0], keys[1]),
                                    timeout=min(lock_wait + self._timeout, self._timeout * 2),
                                )
                            )
                            break
                        except _TIMEOUT_ERRORS:
                            if not self._held_locks:
                                self._drop_connection()
                            raise
                        except BaseException as exc:
                            stale = _is_stale_connection_error(exc, conn)
                            if not self._held_locks:
                                self._drop_connection()
                                if attempt == 0 and stale and not self._closed:
                                    continue
                            raise
                    if got_lock:
                        self._held_locks[keys] = 1
                        acquired_here = True
                        break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('postgres-advisory-lock-timeout')
                time.sleep(min(0.02, remaining))
            try:
                yield
            finally:
                with self._op_guard:
                    new_depth = self._held_locks.get(keys, 1) - 1
                    if new_depth <= 0:
                        self._held_locks.pop(keys, None)
                    else:
                        self._held_locks[keys] = new_depth
                    if acquired_here and new_depth <= 0 and not self._closed and self._conn is not None:
                        if _is_conn_closed(self._conn):
                            self._unlock_dirty = True
                        else:
                            try:
                                unlocked = self._run(
                                    self._conn.fetchval('SELECT pg_advisory_unlock($1, $2)', keys[0], keys[1]),
                                    timeout=min(self._timeout, 5.0),
                                )
                                if unlocked is not True:
                                    self._unlock_dirty = True
                            except Exception:
                                self._unlock_dirty = True
                    if self._unlock_dirty and not self._held_locks:
                        self._unlock_dirty = False
                        self._drop_connection()

    @contextlib.contextmanager
    def workorder_lock(self, tenant_id: str, work_order_id: str) -> Iterator[None]:
        with self._scoped_advisory_lock(f'veronica:pg:wo:{tenant_id}:{work_order_id}'):
            yield

    @contextlib.contextmanager
    def module_lock(self, tenant_id: str) -> Iterator[None]:
        with self._scoped_advisory_lock(f'veronica:pg:mod:{tenant_id}'):
            yield

    def list_work_orders(self, tenant_id: str, principal_id: str) -> List[str]:
        async def _op(conn: Any) -> List[str]:
            rows = await conn.fetch(
                """
                SELECT work_order_id FROM veronica_workorder_state
                WHERE tenant_id = $1 AND principal_id = $2
                ORDER BY work_order_id ASC
                """,
                tenant_id,
                principal_id,
            )
            return [str(r['work_order_id']) for r in rows]

        return self._run_db_op(_op, allow_retry=True)

    def get_work_order_owner(self, tenant_id: str, work_order_id: str) -> Optional[str]:
        async def _op(conn: Any) -> Optional[str]:
            val = await conn.fetchval(
                """
                SELECT principal_id FROM veronica_workorder_state
                WHERE tenant_id = $1 AND work_order_id = $2
                """,
                tenant_id,
                work_order_id,
            )
            return None if val is None else str(val)

        return self._run_db_op(_op, allow_retry=True)

    def get_work_order_version(self, tenant_id: str, work_order_id: str) -> Optional[int]:
        async def _op(conn: Any) -> Optional[int]:
            val = await conn.fetchval(
                """
                SELECT version FROM veronica_workorder_state
                WHERE tenant_id = $1 AND work_order_id = $2
                """,
                tenant_id,
                work_order_id,
            )
            return None if val is None else int(val)

        return self._run_db_op(_op, allow_retry=True)

    def load_work_order_state(self, tenant_id: str, work_order_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT principal_id, owner_metadata_json, owner_digest,
                       stores_bundle_b64, bundle_sha256, version
                FROM veronica_workorder_state
                WHERE tenant_id = $1 AND work_order_id = $2
                """,
                tenant_id,
                work_order_id,
            )
            if row is None:
                return None
            return {
                'tenant_id': tenant_id,
                'work_order_id': work_order_id,
                'principal_id': str(row['principal_id']),
                'owner_metadata_json': str(row['owner_metadata_json']),
                'owner_digest': str(row['owner_digest']),
                'stores_bundle_b64': str(row['stores_bundle_b64']),
                'bundle_sha256': str(row['bundle_sha256']),
                'version': int(row['version']),
            }

        return self._run_db_op(_op, allow_retry=True)

    def save_work_order_state(
        self,
        *,
        tenant_id: str,
        work_order_id: str,
        principal_id: str,
        owner_metadata_json: str,
        owner_digest: str,
        stores_bundle_b64: str,
        bundle_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        async def _op(conn: Any) -> int:
            async with conn.transaction():
                cur = await conn.fetchrow(
                    """
                    SELECT principal_id, version FROM veronica_workorder_state
                    WHERE tenant_id = $1 AND work_order_id = $2
                    FOR UPDATE
                    """,
                    tenant_id,
                    work_order_id,
                )
                cur_ver = 0 if cur is None else int(cur['version'])
                if expected_version is not None and cur_ver != expected_version:
                    raise RuntimeError('platform-state-version-conflict')
                if cur is None:
                    new_ver = 1
                    await conn.execute(
                        """
                        INSERT INTO veronica_workorder_state (
                            tenant_id, work_order_id, principal_id, owner_metadata_json,
                            owner_digest, stores_bundle_b64, bundle_sha256, version
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                        """,
                        tenant_id,
                        work_order_id,
                        principal_id,
                        owner_metadata_json,
                        owner_digest,
                        stores_bundle_b64,
                        bundle_sha256,
                        new_ver,
                    )
                    return new_ver
                if str(cur['principal_id']) != principal_id:
                    raise PermissionError('cross-principal-access-denied')
                new_ver = cur_ver + 1
                await conn.execute(
                    """
                    UPDATE veronica_workorder_state
                    SET owner_metadata_json = $1, owner_digest = $2,
                        stores_bundle_b64 = $3, bundle_sha256 = $4, version = $5
                    WHERE tenant_id = $6 AND work_order_id = $7
                    """,
                    owner_metadata_json,
                    owner_digest,
                    stores_bundle_b64,
                    bundle_sha256,
                    new_ver,
                    tenant_id,
                    work_order_id,
                )
                return new_ver

        return self._run_db_op(_op, allow_retry=False)

    def get_module_state_version(self, tenant_id: str) -> Optional[int]:
        async def _op(conn: Any) -> Optional[int]:
            val = await conn.fetchval(
                'SELECT version FROM veronica_module_state WHERE tenant_id = $1',
                tenant_id,
            )
            return None if val is None else int(val)

        return self._run_db_op(_op, allow_retry=True)

    def load_module_state(self, tenant_id: str) -> Optional[dict]:
        async def _op(conn: Any) -> Optional[dict]:
            row = await conn.fetchrow(
                """
                SELECT clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, version
                FROM veronica_module_state
                WHERE tenant_id = $1
                """,
                tenant_id,
            )
            if row is None:
                return None
            return {
                'tenant_id': tenant_id,
                'clock_value': int(row['clock_value']),
                'pointers_json': str(row['pointers_json']),
                'bp02_db_b64': str(row['bp02_db_b64']),
                'bp02_db_sha256': str(row['bp02_db_sha256']),
                'version': int(row['version']),
            }

        return self._run_db_op(_op, allow_retry=True)

    def save_module_state(
        self,
        *,
        tenant_id: str,
        clock_value: int,
        pointers_json: str,
        bp02_db_b64: str,
        bp02_db_sha256: str,
        expected_version: Optional[int] = None,
    ) -> int:
        async def _op(conn: Any) -> int:
            async with conn.transaction():
                cur = await conn.fetchrow(
                    'SELECT version FROM veronica_module_state WHERE tenant_id = $1 FOR UPDATE',
                    tenant_id,
                )
                cur_ver = 0 if cur is None else int(cur['version'])
                if expected_version is not None and cur_ver != expected_version:
                    raise RuntimeError('platform-state-version-conflict')
                if cur is None:
                    new_ver = 1
                    await conn.execute(
                        """
                        INSERT INTO veronica_module_state (
                            tenant_id, clock_value, pointers_json, bp02_db_b64, bp02_db_sha256, version
                        ) VALUES ($1, $2, $3, $4, $5, $6)
                        """,
                        tenant_id,
                        clock_value,
                        pointers_json,
                        bp02_db_b64,
                        bp02_db_sha256,
                        new_ver,
                    )
                    return new_ver
                new_ver = cur_ver + 1
                await conn.execute(
                    """
                    UPDATE veronica_module_state
                    SET clock_value = $1, pointers_json = $2, bp02_db_b64 = $3,
                        bp02_db_sha256 = $4, version = $5
                    WHERE tenant_id = $6
                    """,
                    clock_value,
                    pointers_json,
                    bp02_db_b64,
                    bp02_db_sha256,
                    new_ver,
                    tenant_id,
                )
                return new_ver

        return self._run_db_op(_op, allow_retry=False)


class PostgresNonceStore(_BaseAsyncpgRunner):
    """Distributed PostgreSQL anti-replay `NonceStorePort` for multi-replica gateways.

    Defaults to a crash-durable WAL-logged table (`durable=True`) so anti-replay continuity
    survives PostgreSQL restarts/failovers. Operators upgrading an existing `UNLOGGED` table
    from earlier deployments should run a one-time `ALTER TABLE veronica_replay_nonces SET LOGGED;`.
    Operators accepting ephemeral crash semantics for higher write throughput may pass
    `durable=False` (or set `VERONICA_POSTGRES_NONCE_UNLOGGED=1`).
    """

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        sweep_interval: int = 256,
        durable: Optional[bool] = None,
        max_entries: int = 0,
        verify_on_init: bool = False,
    ) -> None:
        super().__init__(dsn, 'veronica-pg-nonces', connect_timeout=connect_timeout)
        self._sweep_interval = max(1, int(sweep_interval))
        if durable is None:
            self._durable = os.environ.get('VERONICA_POSTGRES_NONCE_UNLOGGED', '').strip().lower() not in ('1', 'true', 'yes')
        else:
            self._durable = bool(durable)
        if type(max_entries) is not int or max_entries < 0:
            raise ValueError('nonce-store-invalid-max-entries')
        self._max_entries = max_entries
        self._ops = 0
        self._pool_handle: Optional[PostgresPoolHandle] = None
        self._schema_initialized = False
        if verify_on_init:
            try:
                self.verify_startup()
            except BaseException:
                self.close()
                raise

    def _ensure_nonce_pool(self) -> PostgresPoolHandle:
        if self._closed:
            raise RuntimeError('postgres-store-closed')
        with self._init_lock:
            if self._closed:
                raise RuntimeError('postgres-store-closed')
            if self._pool_handle is None:
                self._pool_handle = self._runtime_loop.acquire_pool(
                    self._dsn,
                    profile='nonce',
                    connect_timeout=self._timeout,
                    command_timeout=max(10.0, self._timeout * 2.0),
                )
            if not self._schema_initialized:
                schema_handle = self._runtime_loop.acquire_pool(
                    self._dsn,
                    profile='schema_init',
                    connect_timeout=self._timeout,
                    command_timeout=max(10.0, self._timeout * 2.0),
                )
                try:
                    async def _do_init() -> None:
                        pool = await schema_handle.get_pool()
                        async with pool.acquire() as conn:
                            await self._init_schemas_on_conn(conn)

                    self._runtime_loop.run(_do_init(), timeout=max(15.0, self._timeout * 2.0))
                finally:
                    schema_handle.close()
                self._schema_initialized = True
            return self._pool_handle

    def verify_startup(self) -> None:
        """Eagerly initialize schema and verify table durability before accepting traffic."""
        with self._op_guard:
            handle = self._ensure_nonce_pool()
            self._runtime_loop.run(handle.get_pool(), timeout=max(15.0, self._timeout * 2.0))

    def __repr__(self) -> str:
        return f"PostgresNonceStore(dsn={self._redacted!r}, durable={self._durable!r})"

    async def _init_schemas_on_conn(self, conn: Any) -> None:
        table_kw = 'TABLE' if self._durable else 'UNLOGGED TABLE'
        async with conn.transaction():
            await conn.execute(
                'SELECT pg_advisory_xact_lock($1, $2)',
                _NONCE_SCHEMA_INIT_LOCK_KEYS[0],
                _NONCE_SCHEMA_INIT_LOCK_KEYS[1],
            )
            await conn.execute(
                f"""
                CREATE {table_kw} IF NOT EXISTS veronica_replay_nonces (
                    nonce_key TEXT PRIMARY KEY,
                    expires_at BIGINT NOT NULL
                )
                """
            )
            await conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_veronica_replay_nonces_exp ON veronica_replay_nonces (expires_at)'
            )
            if self._durable:
                relp = await conn.fetchval(
                    "SELECT relpersistence::text FROM pg_class WHERE oid = to_regclass('veronica_replay_nonces')"
                )
                if relp in ('u', b'u'):
                    raise RuntimeError('nonce-store-existing-table-unlogged-migration-required')

    async def _init_schemas(self) -> None:
        await self._init_schemas_on_conn(self._conn)

    def _run_db_op(self, op_factory: Callable[[Any], Any], *, allow_retry: bool = False) -> Any:
        handle = self._ensure_nonce_pool()

        async def _pooled_op() -> Any:
            pool = await handle.get_pool()
            async with pool.acquire() as conn:
                return await op_factory(conn)

        return handle.run(_pooled_op())

    def close(self) -> None:
        self._closed = True
        with self._init_lock:
            handle = self._pool_handle
            self._pool_handle = None
        if handle is not None:
            handle.close()
        self._drop_connection()

    def active_nonce_count(self) -> int:
        async def _op(conn: Any) -> int:
            val = await conn.fetchval(
                'SELECT COUNT(*) FROM veronica_replay_nonces WHERE expires_at >= EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
            )
            return int(val or 0)

        return int(self._run_db_op(_op, allow_retry=True))

    def check_and_record(self, nonce_key: str, timestamp: int, *, ttl_seconds: int) -> bool:
        if not isinstance(nonce_key, str) or not nonce_key.strip():
            raise ValueError('nonce-store-invalid-key')
        if type(timestamp) is not int:
            raise ValueError('nonce-store-invalid-timestamp')
        if type(ttl_seconds) is not int or ttl_seconds <= 0:
            raise ValueError('nonce-store-invalid-ttl')

        async def _op(conn: Any) -> bool:
            self._ops += 1
            if self._max_entries > 0:
                async with conn.transaction():
                    await conn.execute(
                        'SELECT pg_advisory_xact_lock($1, $2)',
                        _NONCE_CAPACITY_LOCK_KEYS[0],
                        _NONCE_CAPACITY_LOCK_KEYS[1],
                    )
                    if self._ops % self._sweep_interval == 0:
                        await conn.execute(
                            'DELETE FROM veronica_replay_nonces WHERE expires_at < EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
                        )
                    cur_cnt = int(
                        (
                            await conn.fetchval(
                                'SELECT COUNT(*) FROM veronica_replay_nonces WHERE expires_at >= EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
                            )
                        )
                        or 0
                    )
                    if cur_cnt >= self._max_entries:
                        await conn.execute(
                            'DELETE FROM veronica_replay_nonces WHERE expires_at < EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
                        )
                        cur_cnt = int(
                            (
                                await conn.fetchval(
                                    'SELECT COUNT(*) FROM veronica_replay_nonces WHERE expires_at >= EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
                                )
                            )
                            or 0
                        )
                        if cur_cnt >= self._max_entries:
                            raise RuntimeError('nonce-store-capacity-exceeded')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_replay_nonces (nonce_key, expires_at)
                        VALUES ($1, GREATEST(EXTRACT(EPOCH FROM clock_timestamp())::BIGINT, $2::BIGINT) + $3::BIGINT)
                        ON CONFLICT (nonce_key) DO UPDATE
                            SET expires_at = EXCLUDED.expires_at
                            WHERE veronica_replay_nonces.expires_at < EXTRACT(EPOCH FROM clock_timestamp())::BIGINT
                        RETURNING nonce_key
                        """,
                        nonce_key,
                        timestamp,
                        ttl_seconds,
                    )
                    return row is not None
            if self._ops % self._sweep_interval == 0:
                await conn.execute(
                    'DELETE FROM veronica_replay_nonces WHERE expires_at < EXTRACT(EPOCH FROM clock_timestamp())::BIGINT'
                )
            row = await conn.fetchrow(
                """
                INSERT INTO veronica_replay_nonces (nonce_key, expires_at)
                VALUES ($1, GREATEST(EXTRACT(EPOCH FROM clock_timestamp())::BIGINT, $2::BIGINT) + $3::BIGINT)
                ON CONFLICT (nonce_key) DO UPDATE
                    SET expires_at = EXCLUDED.expires_at
                    WHERE veronica_replay_nonces.expires_at < EXTRACT(EPOCH FROM clock_timestamp())::BIGINT
                RETURNING nonce_key
                """,
                nonce_key,
                timestamp,
                ttl_seconds,
            )
            return row is not None

        try:
            return bool(self._run_db_op(_op, allow_retry=True))
        except Exception as exc:
            raise RuntimeError('nonce-store-unavailable') from exc
