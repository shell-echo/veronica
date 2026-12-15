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
import re
import socket
import struct
import threading
import time
from typing import Any, Callable, Iterator, List, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.store_boundary import (
    AGENT_STORE_FILENAMES,
    compute_session_tombstone_digest,
)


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
                import asyncpg
            except ImportError as exc:
                raise RuntimeError('postgres-asyncpg-dependency-missing') from exc

            loop = asyncio.new_event_loop()
            started = threading.Event()

            def _run_loop() -> None:
                asyncio.set_event_loop(loop)
                started.set()
                loop.run_forever()

            t = threading.Thread(target=_run_loop, name=f'veronica-pg-{self._tenant_id}', daemon=True)
            t.start()
            started.wait(timeout=5.0)
            self._loop = loop
            self._thread = t
            try:
                self._conn = self._run(asyncpg.connect(dsn=self._dsn, timeout=self._timeout))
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
                    stale = _is_stale_connection_error(exc, conn)
                    if stale and self._advisory_lock_depth == 0:
                        self._drop_connection()
                        if attempt + 1 < max_attempts and not self._closed:
                            continue
                    raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        assert self._loop is not None
        wait_s = (self._timeout * 2) if timeout is None else float(timeout)
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return fut.result(timeout=wait_s)
        except BaseException:
            fut.cancel()
            raise

    def _drop_connection(self) -> None:
        """Fail-closed disconnect current PostgreSQL session so any server advisory locks release immediately."""
        with self._init_lock:
            conn = self._conn
            loop = self._loop
            thread = self._thread
            self._conn = None
            self._loop = None
            self._thread = None
            if conn is not None and loop is not None:
                try:
                    fut = asyncio.run_coroutine_threadsafe(conn.close(), loop)
                    fut.result(timeout=min(self._timeout, 2.0))
                except Exception:
                    term_fn = getattr(conn, 'terminate', None)
                    if callable(term_fn):
                        async def _do_terminate() -> None:
                            term_fn()

                        try:
                            fut_t = asyncio.run_coroutine_threadsafe(_do_terminate(), loop)
                            fut_t.result(timeout=1.0)
                        except Exception:
                            pass
            if loop is not None:
                try:
                    loop.call_soon_threadsafe(loop.stop)
                except Exception:
                    pass
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=3.0)
            if loop is not None:
                try:
                    loop.close()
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
                    PRIMARY KEY (tenant_id, grant_id)
                )
                """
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
                    UNIQUE (tenant_id, turn_id)
                )
                """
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
                    deleted_by_principal_id TEXT NOT NULL DEFAULT '',
                    deleted_reason TEXT NOT NULL DEFAULT '',
                    tombstone_digest TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (tenant_id, session_id)
                )
                """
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
                       budget_token_limit, max_tokens_per_call, state
                FROM bp03_agent_grants WHERE tenant_id = $1 AND grant_id = $2
                """,
                self._tenant_id,
                grant_id,
            )
            if row is None:
                return None
            return {
                'tenant_id': row['tenant_id'],
                'principal_id': row['principal_id'],
                'allowed_models': list(json.loads(row['allowed_models_json'])),
                'budget_token_limit': int(row['budget_token_limit']),
                'max_tokens_per_call': int(row['max_tokens_per_call']),
                'state': row['state'],
            }

        return self._run_db_op(_op, idempotent_read=True)

    def list_grants(self, *, principal_id: str) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            rows = await conn.fetch(
                """
                SELECT grant_id, tenant_id, principal_id, allowed_models_json,
                       budget_token_limit, max_tokens_per_call, state
                FROM bp03_agent_grants
                WHERE tenant_id = $1 AND principal_id = $2
                ORDER BY grant_id ASC
                """,
                self._tenant_id,
                principal_id,
            )
            return [
                {
                    'grant_id': r['grant_id'],
                    'tenant_id': r['tenant_id'],
                    'principal_id': r['principal_id'],
                    'allowed_models': list(json.loads(r['allowed_models_json'])),
                    'budget_token_limit': int(r['budget_token_limit']),
                    'max_tokens_per_call': int(r['max_tokens_per_call']),
                    'state': r['state'],
                }
                for r in rows
            ]

        return self._run_db_op(_op, idempotent_read=True)

    def used_tokens_for_grant(self, grant_id: str) -> int:
        async def _op(conn: Any) -> int:
            val = await conn.fetchval(
                'SELECT COALESCE(SUM(total_tokens), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1 AND grant_id = $2',
                self._tenant_id,
                grant_id,
            )
            return int(val or 0)

        return self._run_db_op(_op, idempotent_read=True)

    def next_turn_seq(self) -> int:
        async def _op(conn: Any) -> int:
            t_seq = await conn.fetchval(
                'SELECT COALESCE(MAX(seq), 0) FROM bp01_agent_turn_log WHERE tenant_id = $1',
                self._tenant_id,
            )
            u_seq = await conn.fetchval(
                'SELECT COALESCE(MAX(seq), 0) FROM bp03r1_llm_usage_ledger WHERE tenant_id = $1',
                self._tenant_id,
            )
            return max(int(t_seq or 0), int(u_seq or 0)) + 1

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
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
                await conn.execute(
                    """
                    INSERT INTO bp01_agent_turn_log (
                        tenant_id, turn_id, grant_id, work_order_id, status,
                        request_digest, response_digest, usage_entry_digest, error_code, receipt_digest
                    ) VALUES ($1, $2, $3, $4, 'failed', $5, '', '', $6, $7)
                    """,
                    self._tenant_id,
                    turn_id,
                    grant_id,
                    work_order_id,
                    request_digest,
                    error_code,
                    receipt_digest,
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
            async with conn.transaction():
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
    ) -> None:
        if tenant_id != self._tenant_id:
            raise PermissionError('agent-grant-tenant-mismatch')

        async def _op(conn: Any) -> None:
            async with conn.transaction():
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
                            deleted_reason, tombstone_digest
                        ) VALUES ($1, $2, $3, $4, 'active', $5, 0, '', '', '')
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
                       deleted_reason, tombstone_digest
                FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                """,
                self._tenant_id,
                session_id,
            )
            if row is None:
                return None
            cnt = await conn.fetchval(
                'SELECT COUNT(*) FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                self._tenant_id,
                session_id,
            )
            is_active = row['state'] == 'active'
            return {
                'session_id': row['session_id'],
                'tenant_id': row['tenant_id'],
                'principal_id': row['principal_id'],
                'grant_id': row['grant_id'],
                'state': row['state'],
                'system_prompt': row['system_prompt'] if is_active else '',
                'message_count': int(cnt or 0) if is_active else 0,
                'erased_message_count': int(row['erased_message_count']),
                'deleted_by_principal_id': row['deleted_by_principal_id'],
                'deleted_reason': row['deleted_reason'],
                'tombstone_digest': row['tombstone_digest'],
            }

        return self._run_db_op(_op, idempotent_read=True)

    def list_sessions(self, *, principal_id: Optional[str] = None) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
            if principal_id is not None:
                rows = await conn.fetch(
                    """
                    SELECT s.session_id, s.tenant_id, s.principal_id, s.grant_id, s.state,
                           s.erased_message_count, s.deleted_by_principal_id,
                           s.deleted_reason, s.tombstone_digest,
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
                           s.deleted_reason, s.tombstone_digest,
                           (SELECT COUNT(*) FROM bp01_agent_session_messages m
                            WHERE m.tenant_id = s.tenant_id AND m.session_id = s.session_id) AS msg_cnt
                    FROM bp01_agent_sessions s
                    WHERE s.tenant_id = $1
                    ORDER BY s.session_id ASC
                    """,
                    self._tenant_id,
                )
            return [
                {
                    'session_id': r['session_id'],
                    'tenant_id': r['tenant_id'],
                    'principal_id': r['principal_id'],
                    'grant_id': r['grant_id'],
                    'state': r['state'],
                    'message_count': int(r['msg_cnt'] or 0) if r['state'] == 'active' else 0,
                    'erased_message_count': int(r['erased_message_count']),
                    'deleted_by_principal_id': r['deleted_by_principal_id'],
                    'deleted_reason': r['deleted_reason'],
                    'tombstone_digest': r['tombstone_digest'],
                }
                for r in rows
            ]

        return self._run_db_op(_op, idempotent_read=True)

    def list_session_messages(self, session_id: str) -> List[dict]:
        async def _op(conn: Any) -> List[dict]:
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
                row = await conn.fetchrow(
                    'SELECT tenant_id, state FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                if row is None:
                    raise ValueError(f'agent-session-not-found:{session_id}')
                if row['tenant_id'] != tenant_id:
                    raise PermissionError('agent-session-tenant-mismatch')
                if row['state'] != 'active':
                    raise PermissionError('agent-session-deleted')
                for msg in messages:
                    await conn.execute(
                        """
                        INSERT INTO bp01_agent_session_messages (
                            tenant_id, session_id, role, content, tool_call_id, tool_calls_json
                        ) VALUES ($1, $2, $3, $4, $5, $6)
                        """,
                        self._tenant_id,
                        session_id,
                        str(msg['role']),
                        str(msg.get('content', '')),
                        str(msg.get('tool_call_id', '')),
                        json.dumps(msg.get('tool_calls', []), sort_keys=True, separators=(',', ':'), ensure_ascii=False),
                    )
                cnt = await conn.fetchval(
                    'SELECT COUNT(*) FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                return int(cnt or 0)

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
                    SELECT tenant_id, principal_id, grant_id, state,
                           erased_message_count, deleted_by_principal_id,
                           deleted_reason, tombstone_digest
                    FROM bp01_agent_sessions WHERE tenant_id = $1 AND session_id = $2
                    """,
                    self._tenant_id,
                    session_id,
                )
                if row is None:
                    raise ValueError(f'agent-session-not-found:{session_id}')
                if row['tenant_id'] != caller_tenant_id:
                    raise PermissionError('agent-session-tenant-mismatch')
                if not allow_tenant_admin_override and row['principal_id'] != caller_principal_id:
                    raise PermissionError('agent-session-principal-mismatch')
                if row['state'] == 'deleted':
                    return {
                        'session_id': session_id,
                        'tenant_id': row['tenant_id'],
                        'principal_id': row['principal_id'],
                        'grant_id': row['grant_id'],
                        'state': 'deleted',
                        'message_count': 0,
                        'erased_message_count': int(row['erased_message_count']),
                        'deleted_by_principal_id': row['deleted_by_principal_id'],
                        'deleted_reason': row['deleted_reason'],
                        'tombstone_digest': row['tombstone_digest'],
                    }
                cnt = await conn.fetchval(
                    'SELECT COUNT(*) FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                erased_count = int(cnt or 0)
                tombstone = compute_session_tombstone_digest(
                    tenant_id=row['tenant_id'],
                    session_id=session_id,
                    owner_principal_id=row['principal_id'],
                    grant_id=row['grant_id'],
                    erased_message_count=erased_count,
                    deleted_by_principal_id=caller_principal_id,
                    deleted_reason=reason,
                )
                await conn.execute(
                    'DELETE FROM bp01_agent_session_messages WHERE tenant_id = $1 AND session_id = $2',
                    self._tenant_id,
                    session_id,
                )
                await conn.execute(
                    """
                    UPDATE bp01_agent_sessions
                    SET state = 'deleted',
                        system_prompt = '',
                        erased_message_count = $3,
                        deleted_by_principal_id = $4,
                        deleted_reason = $5,
                        tombstone_digest = $6
                    WHERE tenant_id = $1 AND session_id = $2
                    """,
                    self._tenant_id,
                    session_id,
                    erased_count,
                    caller_principal_id,
                    reason,
                    tombstone,
                )
                return {
                    'session_id': session_id,
                    'tenant_id': row['tenant_id'],
                    'principal_id': row['principal_id'],
                    'grant_id': row['grant_id'],
                    'state': 'deleted',
                    'message_count': 0,
                    'erased_message_count': erased_count,
                    'deleted_by_principal_id': caller_principal_id,
                    'deleted_reason': reason,
                    'tombstone_digest': tombstone,
                }

        return self._run_db_op(_op, idempotent_read=False)

    def close(self) -> None:
        self._closed = True
        self._drop_connection()
