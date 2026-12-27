"""Dual-backend Capability Policy Store (SQLite WAL + optional PostgreSQL 18 via lazy asyncpg).

Persists:
  1. `tenant_capability_entitlements`: Platform-granted per-tenant capability entitlements
     with CAS optimistic concurrency (`expected_version`).
  2. `tenant_application_profiles`: Tenant-managed upper-layer Application Capability Profiles
     strictly validated to stay within the tenant's granted entitlements, with CAS versioning
     and lifecycle transitions (`active` <-> `disabled`).
  3. `session_application_bindings`: Immutable `(tenant_id, session_id) -> app_id` binding so
     every agent turn, tool/MCP invocation, skill activation, and sandbox exec inside a session
     enforces the bound Application Profile consistently across restarts and replicas.

Zero mandatory third-party dependencies (`asyncpg` imported lazily only when PostgreSQL backend is constructed).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator, List, Mapping, Optional, Protocol, runtime_checkable

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)
from veronica.capability_policy import (
    ApplicationCapabilityProfile,
    TenantCapabilityEntitlement,
    _normalize_text,
    validate_application_subset,
    validate_policy_identifier,
)


class CapabilityPolicyConflictError(RuntimeError):
    """Raised on CAS version conflict or immutable session app binding mismatch."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}: {detail}' if detail else code)


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


@runtime_checkable
class CapabilityPolicyStorePort(Protocol):
    """Backend-neutral persistence port for tenant capability entitlements and app profiles."""

    def get_tenant_entitlement(self, tenant_id: str) -> Optional[TenantCapabilityEntitlement]:
        ...

    def list_tenant_entitlements(self) -> List[TenantCapabilityEntitlement]:
        ...

    def put_tenant_entitlement(
        self,
        tenant_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> TenantCapabilityEntitlement:
        ...

    def get_application_profile(
        self,
        tenant_id: str,
        app_id: str,
    ) -> Optional[ApplicationCapabilityProfile]:
        ...

    def list_application_profiles(
        self,
        tenant_id: str,
        *,
        active_only: bool = False,
    ) -> List[ApplicationCapabilityProfile]:
        ...

    def put_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        ...

    def transition_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        ...

    def bind_session_application(
        self,
        tenant_id: str,
        session_id: str,
        app_id: str,
    ) -> str:
        ...

    def unbind_session_application(
        self,
        tenant_id: str,
        session_id: str,
    ) -> None:
        ...

    def get_session_application(
        self,
        tenant_id: str,
        session_id: str,
    ) -> Optional[str]:
        ...

    def get_session_policy_snapshot(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> tuple[Optional[TenantCapabilityEntitlement], Optional[ApplicationCapabilityProfile], Optional[str]]:
        ...

    def close(self) -> None:
        ...


_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS tenant_capability_entitlements (
    tenant_id TEXT PRIMARY KEY,
    version INTEGER NOT NULL,
    policy_json TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at INTEGER NOT NULL,
    reason TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tenant_application_profiles (
    tenant_id TEXT NOT NULL,
    app_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    state TEXT NOT NULL,
    display_name TEXT NOT NULL,
    description TEXT NOT NULL,
    config_json TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at INTEGER NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (tenant_id, app_id)
);

CREATE TABLE IF NOT EXISTS session_application_bindings (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    app_id TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);
"""


def _row_to_entitlement(row: Mapping[str, Any]) -> TenantCapabilityEntitlement:
    raw = json.loads(str(row['policy_json']))
    return TenantCapabilityEntitlement.from_payload(
        str(row['tenant_id']),
        raw,
        version=int(row['version']),
        updated_by=str(row['updated_by']),
        updated_at=int(row['updated_at']),
        reason=str(row['reason']),
    )


def _row_to_app_profile(row: Mapping[str, Any]) -> ApplicationCapabilityProfile:
    raw = json.loads(str(row['config_json']))
    payload = dict(raw)
    payload['display_name'] = str(row['display_name'])
    payload['description'] = str(row['description'])
    return ApplicationCapabilityProfile.from_payload(
        str(row['tenant_id']),
        str(row['app_id']),
        payload,
        version=int(row['version']),
        state=str(row['state']),
        updated_by=str(row['updated_by']),
        updated_at=int(row['updated_at']),
        reason=str(row['reason']),
    )


class SqliteCapabilityPolicyStore:
    """Thread-safe SQLite WAL implementation of `CapabilityPolicyStorePort`."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self.db_path),
            timeout=30.0,
            isolation_level=None,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute('PRAGMA journal_mode=WAL')
            self._conn.execute('PRAGMA synchronous=FULL')
            self._conn.execute('PRAGMA busy_timeout=30000')
            self._conn.executescript(_SQLITE_SCHEMA)

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                yield self._conn
                self._conn.execute('COMMIT')
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except Exception:
                pass

    def get_tenant_entitlement(self, tenant_id: str) -> Optional[TenantCapabilityEntitlement]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = ?',
                (tid,),
            ).fetchone()
        return _row_to_entitlement(row) if row is not None else None

    def list_tenant_entitlements(self) -> List[TenantCapabilityEntitlement]:
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM tenant_capability_entitlements ORDER BY tenant_id ASC'
            ).fetchall()
        return [_row_to_entitlement(r) for r in rows]

    def put_tenant_entitlement(
        self,
        tenant_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> TenantCapabilityEntitlement:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        now = int(time.time())
        candidate = TenantCapabilityEntitlement.from_payload(
            tid,
            payload,
            version=expected_version + 1,
            updated_by=actor,
            updated_at=now,
            reason=reason,
        )
        policy_json = _canonical_json(candidate.policy_payload())
        with self._write_tx() as conn:
            existing = conn.execute(
                'SELECT version FROM tenant_capability_entitlements WHERE tenant_id = ?',
                (tid,),
            ).fetchone()
            cur_ver = int(existing['version']) if existing is not None else 0
            if cur_ver != expected_version:
                raise CapabilityPolicyConflictError(
                    'capability-entitlement-version-conflict',
                    f'expected={expected_version},actual={cur_ver}',
                )
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO tenant_capability_entitlements
                        (tenant_id, version, policy_json, updated_by, updated_at, reason)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (tid, 1, policy_json, candidate.updated_by, now, candidate.reason),
                )
            else:
                cur = conn.execute(
                    """
                    UPDATE tenant_capability_entitlements
                    SET version = ?, policy_json = ?, updated_by = ?, updated_at = ?, reason = ?
                    WHERE tenant_id = ? AND version = ?
                    """,
                    (cur_ver + 1, policy_json, candidate.updated_by, now, candidate.reason, tid, expected_version),
                )
                if cur.rowcount != 1:
                    raise CapabilityPolicyConflictError('capability-entitlement-version-conflict')
        return candidate

    def get_application_profile(
        self,
        tenant_id: str,
        app_id: str,
    ) -> Optional[ApplicationCapabilityProfile]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM tenant_application_profiles WHERE tenant_id = ? AND app_id = ?',
                (tid, aid),
            ).fetchone()
        return _row_to_app_profile(row) if row is not None else None

    def list_application_profiles(
        self,
        tenant_id: str,
        *,
        active_only: bool = False,
    ) -> List[ApplicationCapabilityProfile]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        with self._lock:
            if active_only:
                rows = self._conn.execute(
                    """
                    SELECT * FROM tenant_application_profiles
                    WHERE tenant_id = ? AND state = 'active'
                    ORDER BY app_id ASC
                    """,
                    (tid,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    'SELECT * FROM tenant_application_profiles WHERE tenant_id = ? ORDER BY app_id ASC',
                    (tid,),
                ).fetchall()
        return [_row_to_app_profile(r) for r in rows]

    def put_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        now = int(time.time())
        with self._write_tx() as conn:
            ent_row = conn.execute(
                'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = ?',
                (tid,),
            ).fetchone()
            entitlement = (
                _row_to_entitlement(ent_row)
                if ent_row is not None
                else TenantCapabilityEntitlement.default_denied(tid)
            )
            existing = conn.execute(
                'SELECT version, state FROM tenant_application_profiles WHERE tenant_id = ? AND app_id = ?',
                (tid, aid),
            ).fetchone()
            cur_ver = int(existing['version']) if existing is not None else 0
            cur_state = str(existing['state']) if existing is not None else 'active'
            if cur_ver != expected_version:
                raise CapabilityPolicyConflictError(
                    'application-profile-version-conflict',
                    f'expected={expected_version},actual={cur_ver}',
                )
            candidate = ApplicationCapabilityProfile.from_payload(
                tid,
                aid,
                payload,
                version=cur_ver + 1,
                state=cur_state,
                updated_by=actor,
                updated_at=now,
                reason=reason,
            )
            validate_application_subset(entitlement, candidate)
            config_json = _canonical_json(candidate.config_payload())
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO tenant_application_profiles
                        (tenant_id, app_id, version, state, display_name, description,
                         config_json, updated_by, updated_at, reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tid,
                        aid,
                        1,
                        'active',
                        candidate.display_name,
                        candidate.description,
                        config_json,
                        candidate.updated_by,
                        now,
                        candidate.reason,
                    ),
                )
            else:
                cur = conn.execute(
                    """
                    UPDATE tenant_application_profiles
                    SET version = ?, display_name = ?, description = ?, config_json = ?,
                        updated_by = ?, updated_at = ?, reason = ?
                    WHERE tenant_id = ? AND app_id = ? AND version = ?
                    """,
                    (
                        cur_ver + 1,
                        candidate.display_name,
                        candidate.description,
                        config_json,
                        candidate.updated_by,
                        now,
                        candidate.reason,
                        tid,
                        aid,
                        expected_version,
                    ),
                )
                if cur.rowcount != 1:
                    raise CapabilityPolicyConflictError('application-profile-version-conflict')
        return candidate

    def transition_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        if target_state not in ('active', 'disabled'):
            raise ValueError(f'capability-policy-invalid-app-state:{target_state}')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('capability-policy-invalid-expected-version')
        clean_actor = _normalize_text(actor, 'updated_by')
        clean_reason = _normalize_text(reason, 'reason')
        now = int(time.time())
        with self._write_tx() as conn:
            row = conn.execute(
                'SELECT * FROM tenant_application_profiles WHERE tenant_id = ? AND app_id = ?',
                (tid, aid),
            ).fetchone()
            if row is None:
                raise LookupError(f'application-profile-not-found:{aid}')
            cur_ver = int(row['version'])
            if cur_ver != expected_version:
                raise CapabilityPolicyConflictError(
                    'application-profile-version-conflict',
                    f'expected={expected_version},actual={cur_ver}',
                )
            cur = conn.execute(
                """
                UPDATE tenant_application_profiles
                SET version = ?, state = ?, updated_by = ?, updated_at = ?, reason = ?
                WHERE tenant_id = ? AND app_id = ? AND version = ?
                """,
                (cur_ver + 1, target_state, clean_actor, now, clean_reason, tid, aid, expected_version),
            )
            if cur.rowcount != 1:
                raise CapabilityPolicyConflictError('application-profile-version-conflict')
            updated = conn.execute(
                'SELECT * FROM tenant_application_profiles WHERE tenant_id = ? AND app_id = ?',
                (tid, aid),
            ).fetchone()
            # Validate inside transaction BEFORE commit so invalid records can never persist (P1-07)
            result = _row_to_app_profile(updated)
        return result

    def bind_session_application(self, tenant_id: str, session_id: str, app_id: str) -> str:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        now = int(time.time())
        with self._write_tx() as conn:
            existing = conn.execute(
                'SELECT app_id FROM session_application_bindings WHERE tenant_id = ? AND session_id = ?',
                (tid, sid),
            ).fetchone()
            if existing is not None:
                if str(existing['app_id']) != aid:
                    raise CapabilityPolicyConflictError(
                        'session-application-immutable',
                        f'existing={existing["app_id"]},requested={aid}',
                    )
                return aid
            conn.execute(
                """
                INSERT INTO session_application_bindings (tenant_id, session_id, app_id, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (tid, sid, aid, now),
            )
        return aid

    def unbind_session_application(self, tenant_id: str, session_id: str) -> None:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')
        with self._write_tx() as conn:
            conn.execute(
                'DELETE FROM session_application_bindings WHERE tenant_id = ? AND session_id = ?',
                (tid, sid),
            )

    def get_session_application(self, tenant_id: str, session_id: str) -> Optional[str]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')
        with self._lock:
            row = self._conn.execute(
                'SELECT app_id FROM session_application_bindings WHERE tenant_id = ? AND session_id = ?',
                (tid, sid),
            ).fetchone()
        return str(row['app_id']) if row is not None else None

    def get_session_policy_snapshot(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> tuple[Optional[TenantCapabilityEntitlement], Optional[ApplicationCapabilityProfile], Optional[str]]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        resolved_aid = validate_policy_identifier(app_id, 'app_id') if app_id is not None else None
        sid = validate_policy_identifier(session_id, 'session_id') if session_id is not None else None
        with self._lock:
            self._conn.execute('BEGIN DEFERRED')
            try:
                if resolved_aid is None and sid is not None:
                    b_row = self._conn.execute(
                        'SELECT app_id FROM session_application_bindings WHERE tenant_id = ? AND session_id = ?',
                        (tid, sid),
                    ).fetchone()
                    if b_row is not None:
                        resolved_aid = str(b_row['app_id'])
                ent_row = self._conn.execute(
                    'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = ?',
                    (tid,),
                ).fetchone()
                app_row = (
                    self._conn.execute(
                        'SELECT * FROM tenant_application_profiles WHERE tenant_id = ? AND app_id = ?',
                        (tid, resolved_aid),
                    ).fetchone()
                    if resolved_aid is not None
                    else None
                )
            finally:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
        ent = _row_to_entitlement(ent_row) if ent_row is not None else None
        app = _row_to_app_profile(app_row) if app_row is not None else None
        return ent, app, resolved_aid


_PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS tenant_capability_entitlements (
    tenant_id TEXT PRIMARY KEY,
    version BIGINT NOT NULL,
    policy_json TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at BIGINT NOT NULL,
    reason TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tenant_application_profiles (
    tenant_id TEXT NOT NULL,
    app_id TEXT NOT NULL,
    version BIGINT NOT NULL,
    state TEXT NOT NULL,
    display_name TEXT NOT NULL,
    description TEXT NOT NULL,
    config_json TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at BIGINT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (tenant_id, app_id)
);

CREATE TABLE IF NOT EXISTS session_application_bindings (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    app_id TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);
"""


class PostgresCapabilityPolicyStore:
    """PostgreSQL 18 implementation of `CapabilityPolicyStorePort` via lazy `asyncpg`."""

    def __init__(self, dsn: str, *, connect_timeout: float = 10.0) -> None:
        try:
            import asyncpg  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError('postgres-capability-policy-store-requires-asyncpg') from exc
        self._asyncpg = asyncpg
        self._dsn = str(dsn)
        self._connect_timeout = float(connect_timeout)
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            min_size=1,
            max_size=6,
        )
        self._pool: Any = None
        self._closed = False
        self._init_lock: Optional[asyncio.Lock] = None
        try:
            self._run(self._ensure_pool())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: float = 30.0) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('capability-policy-store-closed')
        return self._runtime_loop.run(coro, timeout=timeout)

    async def _ensure_pool(self) -> Any:
        if self._pool is not None:
            return self._pool
        if self._init_lock is None:
            self._init_lock = asyncio.Lock()
        async with self._init_lock:
            if self._pool is not None:
                return self._pool
            assert self._pool_handle is not None
            pool = await self._pool_handle.get_pool()
            schema_handle = self._runtime_loop.acquire_pool(
                self._dsn,
                profile='schema_init',
                connect_timeout=self._connect_timeout,
            )
            try:
                schema_pool = await schema_handle.get_pool()
                async with schema_pool.acquire() as conn:
                    await conn.execute(_PG_SCHEMA)
            finally:
                await schema_handle.aclose()
            self._pool = pool
            return pool

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._pool = None
        handle = self._pool_handle
        self._pool_handle = None
        if handle is not None:
            handle.close()

    def get_tenant_entitlement(self, tenant_id: str) -> Optional[TenantCapabilityEntitlement]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')

        async def _op() -> Optional[TenantCapabilityEntitlement]:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = $1',
                    tid,
                )
            return _row_to_entitlement(dict(row)) if row is not None else None

        return self._run(_op())

    def list_tenant_entitlements(self) -> List[TenantCapabilityEntitlement]:
        async def _op() -> List[TenantCapabilityEntitlement]:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                rows = await conn.fetch(
                    'SELECT * FROM tenant_capability_entitlements ORDER BY tenant_id ASC'
                )
            return [_row_to_entitlement(dict(r)) for r in rows]

        return self._run(_op())

    def put_tenant_entitlement(
        self,
        tenant_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> TenantCapabilityEntitlement:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        now = int(time.time())
        candidate = TenantCapabilityEntitlement.from_payload(
            tid,
            payload,
            version=expected_version + 1,
            updated_by=actor,
            updated_at=now,
            reason=reason,
        )
        policy_json = _canonical_json(candidate.policy_payload())

        async def _op() -> TenantCapabilityEntitlement:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT version FROM tenant_capability_entitlements WHERE tenant_id = $1 FOR UPDATE',
                        tid,
                    )
                    cur_ver = int(existing['version']) if existing is not None else 0
                    if cur_ver != expected_version:
                        raise CapabilityPolicyConflictError(
                            'capability-entitlement-version-conflict',
                            f'expected={expected_version},actual={cur_ver}',
                        )
                    if existing is None:
                        inserted = await conn.fetchrow(
                            """
                            INSERT INTO tenant_capability_entitlements
                                (tenant_id, version, policy_json, updated_by, updated_at, reason)
                            VALUES ($1, $2, $3, $4, $5, $6)
                            ON CONFLICT (tenant_id) DO NOTHING
                            RETURNING tenant_id
                            """,
                            tid,
                            1,
                            policy_json,
                            candidate.updated_by,
                            now,
                            candidate.reason,
                        )
                        if inserted is None:
                            raise CapabilityPolicyConflictError('capability-entitlement-version-conflict')
                    else:
                        await conn.execute(
                            """
                            UPDATE tenant_capability_entitlements
                            SET version = $1, policy_json = $2, updated_by = $3, updated_at = $4, reason = $5
                            WHERE tenant_id = $6 AND version = $7
                            """,
                            cur_ver + 1,
                            policy_json,
                            candidate.updated_by,
                            now,
                            candidate.reason,
                            tid,
                            expected_version,
                        )
            return candidate

        return self._run(_op())

    def get_application_profile(
        self,
        tenant_id: str,
        app_id: str,
    ) -> Optional[ApplicationCapabilityProfile]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')

        async def _op() -> Optional[ApplicationCapabilityProfile]:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM tenant_application_profiles WHERE tenant_id = $1 AND app_id = $2',
                    tid,
                    aid,
                )
            return _row_to_app_profile(dict(row)) if row is not None else None

        return self._run(_op())

    def list_application_profiles(
        self,
        tenant_id: str,
        *,
        active_only: bool = False,
    ) -> List[ApplicationCapabilityProfile]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')

        async def _op() -> List[ApplicationCapabilityProfile]:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                if active_only:
                    rows = await conn.fetch(
                        """
                        SELECT * FROM tenant_application_profiles
                        WHERE tenant_id = $1 AND state = 'active'
                        ORDER BY app_id ASC
                        """,
                        tid,
                    )
                else:
                    rows = await conn.fetch(
                        'SELECT * FROM tenant_application_profiles WHERE tenant_id = $1 ORDER BY app_id ASC',
                        tid,
                    )
            return [_row_to_app_profile(dict(r)) for r in rows]

        return self._run(_op())

    def put_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        payload: Mapping[str, Any],
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        now = int(time.time())

        async def _op() -> ApplicationCapabilityProfile:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    ent_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = $1 FOR SHARE',
                        tid,
                    )
                    entitlement = (
                        _row_to_entitlement(dict(ent_row))
                        if ent_row is not None
                        else TenantCapabilityEntitlement.default_denied(tid)
                    )
                    existing = await conn.fetchrow(
                        """
                        SELECT version, state FROM tenant_application_profiles
                        WHERE tenant_id = $1 AND app_id = $2 FOR UPDATE
                        """,
                        tid,
                        aid,
                    )
                    cur_ver = int(existing['version']) if existing is not None else 0
                    cur_state = str(existing['state']) if existing is not None else 'active'
                    if cur_ver != expected_version:
                        raise CapabilityPolicyConflictError(
                            'application-profile-version-conflict',
                            f'expected={expected_version},actual={cur_ver}',
                        )
                    candidate = ApplicationCapabilityProfile.from_payload(
                        tid,
                        aid,
                        payload,
                        version=cur_ver + 1,
                        state=cur_state,
                        updated_by=actor,
                        updated_at=now,
                        reason=reason,
                    )
                    validate_application_subset(entitlement, candidate)
                    config_json = _canonical_json(candidate.config_payload())
                    if existing is None:
                        inserted = await conn.fetchrow(
                            """
                            INSERT INTO tenant_application_profiles
                                (tenant_id, app_id, version, state, display_name, description,
                                 config_json, updated_by, updated_at, reason)
                            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                            ON CONFLICT (tenant_id, app_id) DO NOTHING
                            RETURNING app_id
                            """,
                            tid,
                            aid,
                            1,
                            'active',
                            candidate.display_name,
                            candidate.description,
                            config_json,
                            candidate.updated_by,
                            now,
                            candidate.reason,
                        )
                        if inserted is None:
                            raise CapabilityPolicyConflictError('application-profile-version-conflict')
                    else:
                        await conn.execute(
                            """
                            UPDATE tenant_application_profiles
                            SET version = $1, display_name = $2, description = $3, config_json = $4,
                                updated_by = $5, updated_at = $6, reason = $7
                            WHERE tenant_id = $8 AND app_id = $9 AND version = $10
                            """,
                            cur_ver + 1,
                            candidate.display_name,
                            candidate.description,
                            config_json,
                            candidate.updated_by,
                            now,
                            candidate.reason,
                            tid,
                            aid,
                            expected_version,
                        )
            return candidate

        return self._run(_op())

    def transition_application_profile(
        self,
        tenant_id: str,
        app_id: str,
        *,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str = '',
    ) -> ApplicationCapabilityProfile:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        if target_state not in ('active', 'disabled'):
            raise ValueError(f'capability-policy-invalid-app-state:{target_state}')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('capability-policy-invalid-expected-version')
        clean_actor = _normalize_text(actor, 'updated_by')
        clean_reason = _normalize_text(reason, 'reason')
        now = int(time.time())

        async def _op() -> ApplicationCapabilityProfile:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM tenant_application_profiles
                        WHERE tenant_id = $1 AND app_id = $2 FOR UPDATE
                        """,
                        tid,
                        aid,
                    )
                    if row is None:
                        raise LookupError(f'application-profile-not-found:{aid}')
                    cur_ver = int(row['version'])
                    if cur_ver != expected_version:
                        raise CapabilityPolicyConflictError(
                            'application-profile-version-conflict',
                            f'expected={expected_version},actual={cur_ver}',
                        )
                    await conn.execute(
                        """
                        UPDATE tenant_application_profiles
                        SET version = $1, state = $2, updated_by = $3, updated_at = $4, reason = $5
                        WHERE tenant_id = $6 AND app_id = $7 AND version = $8
                        """,
                        cur_ver + 1,
                        target_state,
                        clean_actor,
                        now,
                        clean_reason,
                        tid,
                        aid,
                        expected_version,
                    )
                    updated = await conn.fetchrow(
                        'SELECT * FROM tenant_application_profiles WHERE tenant_id = $1 AND app_id = $2',
                        tid,
                        aid,
                    )
                    # Validate inside transaction before commit (P1-07)
                    result = _row_to_app_profile(dict(updated))
            return result

        return self._run(_op())

    def bind_session_application(self, tenant_id: str, session_id: str, app_id: str) -> str:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        now = int(time.time())

        async def _op() -> str:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                async with conn.transaction():
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO session_application_bindings (tenant_id, session_id, app_id, created_at)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (tenant_id, session_id) DO NOTHING
                        RETURNING app_id
                        """,
                        tid,
                        sid,
                        aid,
                        now,
                    )
                    if inserted is not None:
                        return aid
                    existing = await conn.fetchrow(
                        'SELECT app_id FROM session_application_bindings WHERE tenant_id = $1 AND session_id = $2',
                        tid,
                        sid,
                    )
                    if existing is not None and str(existing['app_id']) == aid:
                        return aid
                    raise CapabilityPolicyConflictError(
                        'session-application-immutable',
                        f'existing={existing["app_id"] if existing else "unknown"},requested={aid}',
                    )

        return self._run(_op())

    def unbind_session_application(self, tenant_id: str, session_id: str) -> None:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')

        async def _op() -> None:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                await conn.execute(
                    'DELETE FROM session_application_bindings WHERE tenant_id = $1 AND session_id = $2',
                    tid,
                    sid,
                )

        self._run(_op())

    def get_session_application(self, tenant_id: str, session_id: str) -> Optional[str]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sid = validate_policy_identifier(session_id, 'session_id')

        async def _op() -> Optional[str]:
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT app_id FROM session_application_bindings WHERE tenant_id = $1 AND session_id = $2',
                    tid,
                    sid,
                )
            return str(row['app_id']) if row is not None else None

        return self._run(_op())

    def get_session_policy_snapshot(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> tuple[Optional[TenantCapabilityEntitlement], Optional[ApplicationCapabilityProfile], Optional[str]]:
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        resolved_aid = validate_policy_identifier(app_id, 'app_id') if app_id is not None else None
        sid = validate_policy_identifier(session_id, 'session_id') if session_id is not None else None

        async def _op() -> tuple[
            Optional[TenantCapabilityEntitlement],
            Optional[ApplicationCapabilityProfile],
            Optional[str],
        ]:
            nonlocal resolved_aid
            pool = await self._ensure_pool()
            async with pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    cur_aid = resolved_aid
                    if cur_aid is None and sid is not None:
                        b_row = await conn.fetchrow(
                            'SELECT app_id FROM session_application_bindings WHERE tenant_id = $1 AND session_id = $2',
                            tid,
                            sid,
                        )
                        if b_row is not None:
                            cur_aid = str(b_row['app_id'])
                    ent_row = await conn.fetchrow(
                        'SELECT * FROM tenant_capability_entitlements WHERE tenant_id = $1',
                        tid,
                    )
                    app_row = (
                        await conn.fetchrow(
                            'SELECT * FROM tenant_application_profiles WHERE tenant_id = $1 AND app_id = $2',
                            tid,
                            cur_aid,
                        )
                        if cur_aid is not None
                        else None
                    )
            ent = _row_to_entitlement(dict(ent_row)) if ent_row is not None else None
            app = _row_to_app_profile(dict(app_row)) if app_row is not None else None
            return ent, app, cur_aid

        return self._run(_op())
