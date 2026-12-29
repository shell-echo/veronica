"""Lazy-import PostgreSQL Control Plane store adapter implementing `ControlPlaneStorePort` (P2-01)."""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
from datetime import datetime, timedelta, timezone
import json
import secrets
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Tuple
from urllib import parse as urlparse

from veronica.adapters.control_plane_contract import (
    ALLOWED_PROVIDER_KEY_ENV_VARS_ENV,
    BUILTIN_MODEL_ROLES,
    CONTROL_PLANE_DB_DIRNAME,
    CONTROL_PLANE_DB_FILENAME,
    CONTROL_PLANE_SCHEMA_VERSION,
    CONTROL_PLANE_UNSET,
    ControlPlaneConflictError,
    ControlPlaneNotFoundError,
    ControlPlaneStorePort,
    DEFAULT_TENANT_METADATA,
    DEFAULT_TENANT_QUOTA,
    SELECTION_STRATEGIES,
    TENANT_STATES,
    TenantArchivedError,
    TenantSuspendedError,
    _ALLOWED_ENV_PREFIX,
    _ALLOWED_ENV_SUFFIXES,
    _ALLOWED_TRANSITIONS,
    _CAPABILITY_TOKEN_RE,
    _ENV_VAR_RE,
    _FORBIDDEN_ENV_PREFIXES,
    _FORBIDDEN_ENV_TOKENS,
    _LOOPBACK_HOSTS,
    _MAX_DESCRIPTION_LEN,
    _MAX_DISPLAY_NAME_LEN,
    _MAX_METADATA_JSON_BYTES,
    _MAX_REASON_LEN,
    _MODEL_PATTERN_RE,
    _MODEL_ROLE_ID_RE,
    _OFFERING_MODEL_ID_RE,
    _PG_AUDIT_CHAIN_LOCK,
    _PROVIDER_KINDS,
    _ROUTING_DECISION_MODES,
    _ROUTING_DECISION_OUTCOMES,
    _ROUTING_DECISION_SURFACES,
    _ROUTING_SURFACES,
    _SAFE_ERROR_CATEGORY_PREFIX_RE,
    _SAFE_ERROR_CODE_RE,
    _SAFE_ID_RE,
    _aggregate_routing_decision_rows,
    _canonical_json,
    _compute_audit_event_digest,
    _ensure_no_symlink_path,
    _format_circuit_state_snapshot,
    _format_offering_telemetry_snapshot,
    _match_model_score,
    _normalize_routing_decision_input,
    _offering_rank_key,
    _offering_strategy_rank_key,
    _pg_lock_keys,
    _routing_rule_matches,
    _sanitize_decision_field,
    _sanitize_error_code,
    _select_best_provider,
    _select_provider_for_model,
    _telemetry_percentile,
    _utc_now_iso,
    _validate_analytics_params,
    _validate_api_key_env_var,
    _validate_capability_token,
    _validate_capability_token_list,
    _validate_circuit_params,
    _validate_context_window,
    _validate_cost_per_1k_tokens,
    _validate_display_name,
    _validate_extensible_metadata,
    _validate_id,
    _validate_latency_ms,
    _validate_model_icon,
    _validate_model_role_id,
    _validate_offering_model_id,
    _validate_optional_max_cost,
    _validate_optional_max_latency_ms,
    _validate_optional_min_context_window,
    _validate_optional_tenant_scope,
    _validate_optional_tier,
    _validate_priority,
    _validate_provider_base_url,
    _validate_provider_kind,
    _validate_provider_models,
    _validate_reason,
    _validate_role_description,
    _validate_routing_match,
    _validate_scope_and_tenant,
    _validate_selection_strategy,
    _validate_telemetry_sample_input,
    _validate_tier,
    _validate_timeout_seconds,
    canonical_digest,
    compute_effective_offering_guardrails,
    default_builtin_model_roles,
    evaluate_routing_rules_from_records,
    inspect_explicit_model_from_records,
    normalize_tenant_metadata,
    normalize_tenant_quota,
    resolve_model_offering_from_records,
    validate_provider_api_key_env_var,
    verify_control_plane_audit_chain,
)
from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)


def _validate_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('postgres-invalid-dsn')
    return cleaned


class PostgresControlPlaneStore:
    """Lazy-import PostgreSQL `ControlPlaneStorePort` adapter over optional Apache-2.0 `asyncpg`."""

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 10.0,
        command_timeout: Optional[float] = None,
        pool_factory: Optional[Any] = None,
    ) -> None:
        self._dsn = _validate_postgres_dsn(dsn)
        self._connect_timeout = max(1.0, float(connect_timeout))
        self._command_timeout = (
            max(0.05, float(command_timeout))
            if command_timeout is not None
            else max(30.0, self._connect_timeout * 3.0)
        )
        self._pool_factory = pool_factory
        self._lock = threading.RLock()
        self._tx_auth_local = threading.local()
        self._closed = False
        self._runtime_loop = get_postgres_runtime_loop()
        self._pool_handle: Optional[PostgresPoolHandle] = self._runtime_loop.acquire_pool(
            self._dsn,
            profile='runtime',
            connect_timeout=self._connect_timeout,
            command_timeout=self._command_timeout,
            min_size=1,
            max_size=4,
            pool_factory=pool_factory,
        )
        self._pool: Any = None
        try:
            self._run(self._async_init())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('control-plane-store-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout)

    @contextlib.contextmanager
    def with_platform_actor_authorizer(
        self,
        authorizer: Optional[Callable[[Optional[dict]], None]],
    ) -> Iterator[None]:
        prev = getattr(self._tx_auth_local, 'authorizer', None)
        self._tx_auth_local.authorizer = authorizer
        try:
            yield
        finally:
            self._tx_auth_local.authorizer = prev

    def _resolve_actor_authorizer(
        self,
        explicit: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> Optional[Callable[[Optional[dict]], None]]:
        return explicit if explicit is not None else getattr(self._tx_auth_local, 'authorizer', None)

    async def _lock_and_verify_platform_actor_in_tx(
        self,
        conn: Any,
        authz: Optional[Callable[[Optional[dict]], None]],
    ) -> None:
        if authz is None:
            return
        p_lock = _pg_lock_keys('veronica:cp:rbac:platform:')
        await conn.execute('SELECT pg_advisory_xact_lock_shared($1, $2)', p_lock[0], p_lock[1])
        p_row = await conn.fetchrow(
            """
            SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
            FROM veronica_cp_rbac_policies WHERE scope = 'platform' AND tenant_id = ''
            """
        )
        p_doc = self._rbac_row_to_dict(p_row) if p_row is not None else None
        authz(p_doc)

    async def _async_init(self) -> None:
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
            await self._init_schema_on_pool(schema_pool)
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()

    async def _init_schema_on_pool(self, schema_pool: Any) -> None:
        async with schema_pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_tenants (
                        tenant_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        state TEXT NOT NULL CHECK (state IN ('active', 'suspended', 'archived')),
                        metadata_json TEXT NOT NULL,
                        quota_json TEXT NOT NULL,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        archived_at TEXT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_rbac_policies (
                        scope TEXT NOT NULL CHECK (scope IN ('platform', 'tenant')),
                        tenant_id TEXT NOT NULL DEFAULT '',
                        policy_json TEXT NOT NULL,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        updated_by TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        PRIMARY KEY (scope, tenant_id)
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_audit (
                        seq BIGSERIAL PRIMARY KEY,
                        event_id TEXT NOT NULL UNIQUE,
                        tenant_id TEXT NULL,
                        actor_principal_id TEXT NOT NULL,
                        action TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        previous_digest TEXT NULL,
                        event_digest TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_audit_tenant_seq ON veronica_cp_audit (tenant_id, seq)'
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_providers (
                        provider_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        provider_kind TEXT NOT NULL CHECK (provider_kind IN ('openai_compat', 'stub')),
                        base_url TEXT NOT NULL DEFAULT '',
                        api_key_env_var TEXT NOT NULL DEFAULT '',
                        models_json TEXT NOT NULL,
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        timeout_seconds DOUBLE PRECISION NOT NULL DEFAULT 30.0,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        icon TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
                await conn.execute(
                    "ALTER TABLE veronica_cp_model_providers ADD COLUMN IF NOT EXISTS icon TEXT NOT NULL DEFAULT ''"
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_roles (
                        role_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        default_input_modalities_json TEXT NOT NULL,
                        default_output_modalities_json TEXT NOT NULL,
                        allowed_completion_modes_json TEXT NOT NULL,
                        default_usage_dimension TEXT NOT NULL,
                        default_allow_tool_calls BOOLEAN NOT NULL DEFAULT TRUE,
                        require_structured_output BOOLEAN NOT NULL DEFAULT FALSE,
                        builtin BOOLEAN NOT NULL DEFAULT FALSE,
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_offerings (
                        offering_id TEXT PRIMARY KEY,
                        provider_id TEXT NOT NULL,
                        model_id TEXT NOT NULL,
                        display_name TEXT NOT NULL,
                        model_role TEXT NOT NULL,
                        input_modalities_json TEXT NOT NULL,
                        output_modalities_json TEXT NOT NULL,
                        completion_mode TEXT NOT NULL,
                        usage_dimension TEXT NOT NULL,
                        context_window BIGINT NOT NULL DEFAULT 128000 CHECK (context_window >= 1),
                        priority INTEGER NOT NULL DEFAULT 100 CHECK (priority >= 0),
                        allow_tool_calls BOOLEAN NOT NULL DEFAULT TRUE,
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        tier TEXT NOT NULL DEFAULT 'balanced',
                        cost_per_1k_tokens DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (cost_per_1k_tokens >= 0.0),
                        latency_ms_p50 INTEGER NOT NULL DEFAULT 0 CHECK (latency_ms_p50 >= 0),
                        icon TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
                await conn.execute(
                    "ALTER TABLE veronica_cp_model_offerings ADD COLUMN IF NOT EXISTS tier TEXT NOT NULL DEFAULT 'balanced'"
                )
                await conn.execute(
                    'ALTER TABLE veronica_cp_model_offerings ADD COLUMN IF NOT EXISTS cost_per_1k_tokens DOUBLE PRECISION NOT NULL DEFAULT 0.0'
                )
                await conn.execute(
                    'ALTER TABLE veronica_cp_model_offerings ADD COLUMN IF NOT EXISTS latency_ms_p50 INTEGER NOT NULL DEFAULT 0'
                )
                await conn.execute(
                    "ALTER TABLE veronica_cp_model_offerings ADD COLUMN IF NOT EXISTS icon TEXT NOT NULL DEFAULT ''"
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_routing_rules (
                        rule_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        priority INTEGER NOT NULL DEFAULT 100 CHECK (priority >= 0),
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        match_json TEXT NOT NULL DEFAULT '{}',
                        target_model_role TEXT NOT NULL,
                        selection_strategy TEXT NOT NULL DEFAULT 'priority',
                        required_tier TEXT NOT NULL DEFAULT '',
                        min_context_window BIGINT NOT NULL DEFAULT 0 CHECK (min_context_window >= 0),
                        max_cost_per_1k_tokens DOUBLE PRECISION NOT NULL DEFAULT -1.0,
                        max_latency_ms INTEGER NOT NULL DEFAULT 0 CHECK (max_latency_ms >= 0),
                        required_input_modalities_json TEXT NOT NULL DEFAULT '[]',
                        required_output_modalities_json TEXT NOT NULL DEFAULT '[]',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_routing_rules_scope_prio ON veronica_cp_routing_rules (tenant_scope, priority)'
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_offerings_role_scope ON veronica_cp_model_offerings (model_role, tenant_scope, priority)'
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_offerings_provider ON veronica_cp_model_offerings (provider_id)'
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_provider_circuit_states (
                        provider_id TEXT PRIMARY KEY,
                        consecutive_failures INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0),
                        total_failures BIGINT NOT NULL DEFAULT 0 CHECK (total_failures >= 0),
                        total_successes BIGINT NOT NULL DEFAULT 0 CHECK (total_successes >= 0),
                        opened_until_epoch DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                        last_error TEXT NOT NULL DEFAULT '',
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_routing_decision_logs (
                        seq BIGSERIAL PRIMARY KEY,
                        decision_id TEXT NOT NULL UNIQUE,
                        tenant_id TEXT NOT NULL,
                        principal_id TEXT NOT NULL,
                        execution_surface TEXT NOT NULL,
                        requested_mode TEXT NOT NULL,
                        task_tag TEXT NOT NULL DEFAULT '',
                        matched_rule_id TEXT NOT NULL DEFAULT '',
                        model_role TEXT NOT NULL DEFAULT '',
                        selection_strategy TEXT NOT NULL DEFAULT 'priority',
                        selected_offering_id TEXT NOT NULL DEFAULT '',
                        executed_offering_id TEXT NOT NULL DEFAULT '',
                        executed_provider_id TEXT NOT NULL DEFAULT '',
                        executed_model_id TEXT NOT NULL DEFAULT '',
                        failover_used BOOLEAN NOT NULL DEFAULT FALSE,
                        executed_latency_ms INTEGER NOT NULL DEFAULT 0 CHECK (executed_latency_ms >= 0),
                        outcome TEXT NOT NULL,
                        error_code TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_routing_decision_tenant_seq ON veronica_cp_routing_decision_logs (tenant_id, seq DESC)'
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_routing_decision_outcome_seq ON veronica_cp_routing_decision_logs (outcome, seq DESC)'
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_offering_telemetry_snapshots (
                        offering_id TEXT PRIMARY KEY,
                        provider_id TEXT NOT NULL,
                        model_id TEXT NOT NULL,
                        samples_json TEXT NOT NULL DEFAULT '[]',
                        success_count BIGINT NOT NULL DEFAULT 0 CHECK (success_count >= 0),
                        failure_count BIGINT NOT NULL DEFAULT 0 CHECK (failure_count >= 0),
                        failover_in_count BIGINT NOT NULL DEFAULT 0 CHECK (failover_in_count >= 0),
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                seed_now = _utc_now_iso()
                for spec in BUILTIN_MODEL_ROLES:
                    await conn.execute(
                        """
                        INSERT INTO veronica_cp_model_roles (
                            role_id, display_name, description,
                            default_input_modalities_json, default_output_modalities_json,
                            allowed_completion_modes_json, default_usage_dimension,
                            default_allow_tool_calls, require_structured_output,
                            builtin, enabled, version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, TRUE, TRUE, 1, $10, $11, $11)
                        ON CONFLICT (role_id) DO NOTHING
                        """,
                        str(spec['role_id']),
                        str(spec['display_name']),
                        str(spec['description']),
                        _canonical_json(list(spec['default_input_modalities'])),
                        _canonical_json(list(spec['default_output_modalities'])),
                        _canonical_json(list(spec['allowed_completion_modes'])),
                        str(spec['default_usage_dimension']),
                        bool(spec['default_allow_tool_calls']),
                        bool(spec['require_structured_output']),
                        _canonical_json(dict(spec['metadata'])),
                        seed_now,
                    )

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError('control-plane-store-closed')

    @staticmethod
    def _tenant_row_to_dict(row: Any) -> dict:
        return {
            'tenant_id': str(row['tenant_id']),
            'display_name': str(row['display_name']),
            'state': str(row['state']),
            'metadata': json.loads(str(row['metadata_json'])),
            'quota': json.loads(str(row['quota_json'])),
            'version': int(row['version']),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
            'archived_at': str(row['archived_at']) if row['archived_at'] is not None else None,
        }

    @staticmethod
    def _rbac_row_to_dict(row: Any) -> dict:
        scope = str(row['scope'])
        tid = str(row['tenant_id'])
        return {
            'scope': scope,
            'tenant_id': tid if scope == 'tenant' else None,
            'bindings': json.loads(str(row['policy_json'])),
            'version': int(row['version']),
            'updated_by': str(row['updated_by']),
            'updated_at': str(row['updated_at']),
        }

    @staticmethod
    def _audit_row_to_dict(row: Any) -> dict:
        return {
            'seq': int(row['seq']),
            'event_id': str(row['event_id']),
            'tenant_id': str(row['tenant_id']) if row['tenant_id'] is not None else None,
            'actor_principal_id': str(row['actor_principal_id']),
            'action': str(row['action']),
            'request_digest': str(row['request_digest']),
            'payload': json.loads(str(row['payload_json'])),
            'previous_digest': str(row['previous_digest']) if row['previous_digest'] is not None else None,
            'event_digest': str(row['event_digest']),
            'created_at': str(row['created_at']),
        }

    async def _append_audit_in_tx(
        self,
        conn: Any,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', _PG_AUDIT_CHAIN_LOCK[0], _PG_AUDIT_CHAIN_LOCK[1])
        prev_row = await conn.fetchrow('SELECT event_digest FROM veronica_cp_audit ORDER BY seq DESC LIMIT 1')
        previous_digest = str(prev_row['event_digest']) if prev_row is not None else None
        event_id = f'cpe_{secrets.token_hex(12)}'
        created_at = _utc_now_iso()
        payload_dict = dict(payload)
        event_digest = _compute_audit_event_digest(
            event_id=event_id,
            tenant_id=tenant_id,
            actor_principal_id=actor_principal_id,
            action=action,
            request_digest=request_digest,
            payload=payload_dict,
            previous_digest=previous_digest,
            created_at=created_at,
        )
        row = await conn.fetchrow(
            """
            INSERT INTO veronica_cp_audit (
                event_id, tenant_id, actor_principal_id, action,
                request_digest, payload_json, previous_digest, event_digest, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING seq, event_id, tenant_id, actor_principal_id, action,
                      request_digest, payload_json, previous_digest, event_digest, created_at
            """,
            event_id,
            tenant_id,
            actor_principal_id,
            action,
            request_digest,
            _canonical_json(payload_dict),
            previous_digest,
            event_digest,
            created_at,
        )
        return self._audit_row_to_dict(row)

    def create_tenant(
        self,
        *,
        tenant_id: str,
        display_name: str,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        d_name = _validate_display_name(display_name)
        actor_id = _validate_id(actor, 'actor')
        norm_meta = normalize_tenant_metadata(metadata)
        norm_quota = normalize_tenant_quota(quota)
        now = _utc_now_iso()
        eff_authz = self._resolve_actor_authorizer(actor_authorizer)

        async def _op() -> dict:
            t_lock = _pg_lock_keys(f'veronica:cp:tenant:{t_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_lock[0], t_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT state FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE',
                        t_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'tenant-already-exists:{t_id}:{existing["state"]}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_tenants (
                            tenant_id, display_name, state, metadata_json, quota_json,
                            version, created_at, updated_at, archived_at
                        ) VALUES ($1, $2, 'active', $3, $4, 1, $5, $5, NULL)
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        t_id,
                        d_name,
                        _canonical_json(norm_meta),
                        _canonical_json(norm_quota),
                        now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action='tenant.create',
                        request_digest=request_digest,
                        payload={'tenant_id': t_id, 'display_name': d_name, 'state': 'active', 'version': 1},
                    )
                    return self._tenant_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM veronica_cp_tenants WHERE tenant_id = $1
                    """,
                    t_id,
                )
                return self._tenant_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def list_tenants(self, *, state: Optional[str] = None) -> List[dict]:
        if state is not None and state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{state}')

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                if state is None:
                    rows = await conn.fetch(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants ORDER BY tenant_id ASC
                        """
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE state = $1 ORDER BY tenant_id ASC
                        """,
                        state,
                    )
                return [self._tenant_row_to_dict(r) for r in rows]

        self._require_open()
        return self._run(_op())

    def update_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)
        eff_authz = self._resolve_actor_authorizer(actor_authorizer)

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    row = await conn.fetchrow(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                        """,
                        t_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                    current = self._tenant_row_to_dict(row)
                    if current['state'] == 'archived':
                        raise TenantArchivedError(f'tenant-archived:{t_id}')
                    if current['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else current['display_name']
                    new_meta = normalize_tenant_metadata(metadata, base=current['metadata']) if metadata is not None else current['metadata']
                    new_quota = normalize_tenant_quota(quota, base=current['quota']) if quota is not None else current['quota']
                    new_version = current['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_tenants
                        SET display_name = $1, metadata_json = $2, quota_json = $3, version = $4, updated_at = $5
                        WHERE tenant_id = $6 AND version = $7
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        new_display,
                        _canonical_json(new_meta),
                        _canonical_json(new_quota),
                        new_version,
                        now,
                        t_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action='tenant.update',
                        request_digest=request_digest,
                        payload={
                            'tenant_id': t_id,
                            'old_version': current['version'],
                            'new_version': new_version,
                            'reason': clean_reason,
                        },
                    )
                    return self._tenant_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def transition_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str,
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        if target_state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{target_state}')
        clean_reason = _validate_reason(reason, required=True)
        eff_authz = self._resolve_actor_authorizer(actor_authorizer)

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # Unified lock order: platform RBAC shared -> tenant RBAC advisory -> tenant row -> tenant policy row -> audit
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    if target_state == 'active':
                        t_rbac_lock = _pg_lock_keys(f'veronica:cp:rbac:tenant:{t_id}')
                        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_rbac_lock[0], t_rbac_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                        """,
                        t_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                    current = self._tenant_row_to_dict(row)
                    if current['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                        )
                    if target_state not in _ALLOWED_TRANSITIONS.get(current['state'], ()):
                        raise ControlPlaneConflictError(
                            f'tenant-invalid-transition:{t_id}:{current["state"]}->{target_state}'
                        )
                    if target_state == 'active':
                        rbac_row = await conn.fetchrow(
                            """
                            SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                            FROM veronica_cp_rbac_policies WHERE scope = 'tenant' AND tenant_id = $1 FOR UPDATE
                            """,
                            t_id,
                        )
                        if rbac_row is not None:
                            dyn_rbac = self._rbac_row_to_dict(rbac_row)
                            t_admins = [p for p, r in dyn_rbac.get('bindings', {}).items() if 'tenant_admin' in r]
                            if not t_admins:
                                raise ControlPlaneConflictError(f'rbac-anti-lockout-last-tenant-admin:{t_id}')
                    new_version = current['version'] + 1
                    now = _utc_now_iso()
                    archived_at = now if target_state == 'archived' else current['archived_at']
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_tenants
                        SET state = $1, version = $2, updated_at = $3, archived_at = $4
                        WHERE tenant_id = $5 AND version = $6
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        target_state,
                        new_version,
                        now,
                        archived_at,
                        t_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action=f'tenant.transition.{target_state}',
                        request_digest=request_digest,
                        payload={
                            'tenant_id': t_id,
                            'from_state': current['state'],
                            'to_state': target_state,
                            'old_version': current['version'],
                            'new_version': new_version,
                            'reason': clean_reason,
                        },
                    )
                    return self._tenant_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_rbac_policy(self, *, scope: str, tenant_id: Optional[str] = None) -> Optional[dict]:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                    FROM veronica_cp_rbac_policies WHERE scope = $1 AND tenant_id = $2
                    """,
                    norm_scope,
                    norm_tid,
                )
                return self._rbac_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def put_rbac_policy(
        self,
        *,
        scope: str,
        tenant_id: Optional[str] = None,
        expected_version: int,
        bindings: Mapping[str, List[str]],
        actor: str,
        reason: str,
        request_digest: str,
        anti_lockout_validator: Optional[Callable[[Optional[dict], Mapping[str, List[str]], Optional[dict]], None]] = None,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)
        norm_bindings: Dict[str, List[str]] = {}
        for raw_p, roles in sorted(bindings.items()):
            p_id = _validate_id(raw_p, 'principal_id')
            norm_bindings[p_id] = sorted(set(str(r) for r in roles))
        eff_authz = self._resolve_actor_authorizer(actor_authorizer)

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:rbac:{norm_scope}:{norm_tid}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # Unified lock order: platform RBAC (excl for platform, shared for tenant) -> tenant RBAC advisory -> tenant row -> tenant policy row -> audit
                    if norm_scope == 'tenant':
                        await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    tenant_rec: Optional[dict] = None
                    if norm_scope == 'tenant':
                        t_row = await conn.fetchrow(
                            """
                            SELECT tenant_id, display_name, state, metadata_json, quota_json,
                                   version, created_at, updated_at, archived_at
                            FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                            """,
                            norm_tid,
                        )
                        if t_row is not None:
                            tenant_rec = self._tenant_row_to_dict(t_row)
                    existing_row = await conn.fetchrow(
                        """
                        SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                        FROM veronica_cp_rbac_policies WHERE scope = $1 AND tenant_id = $2 FOR UPDATE
                        """,
                        norm_scope,
                        norm_tid,
                    )
                    existing_doc = self._rbac_row_to_dict(existing_row) if existing_row is not None else None
                    if norm_scope == 'platform' and eff_authz is not None:
                        # Platform scope already holds exclusive `r_lock`; re-verify actor on locked row without lock upgrade.
                        eff_authz(existing_doc)
                    current_version = existing_doc['version'] if existing_doc is not None else 0
                    if current_version != expected_version:
                        raise ControlPlaneConflictError(
                            f'rbac-version-conflict:{norm_scope}:{norm_tid}:expected={expected_version}:actual={current_version}'
                        )
                    if anti_lockout_validator is not None:
                        anti_lockout_validator(existing_doc, norm_bindings, tenant_rec)
                    new_version = current_version + 1
                    now = _utc_now_iso()
                    if existing_doc is None:
                        row = await conn.fetchrow(
                            """
                            INSERT INTO veronica_cp_rbac_policies (
                                scope, tenant_id, policy_json, version, updated_by, updated_at
                            ) VALUES ($1, $2, $3, $4, $5, $6)
                            RETURNING scope, tenant_id, policy_json, version, updated_by, updated_at
                            """,
                            norm_scope,
                            norm_tid,
                            _canonical_json(norm_bindings),
                            new_version,
                            actor_id,
                            now,
                        )
                    else:
                        row = await conn.fetchrow(
                            """
                            UPDATE veronica_cp_rbac_policies
                            SET policy_json = $1, version = $2, updated_by = $3, updated_at = $4
                            WHERE scope = $5 AND tenant_id = $6 AND version = $7
                            RETURNING scope, tenant_id, policy_json, version, updated_by, updated_at
                            """,
                            _canonical_json(norm_bindings),
                            new_version,
                            actor_id,
                            now,
                            norm_scope,
                            norm_tid,
                            expected_version,
                        )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=norm_tid if norm_scope == 'tenant' else None,
                        actor_principal_id=actor_id,
                        action=f'rbac.{norm_scope}.update',
                        request_digest=request_digest,
                        payload={
                            'scope': norm_scope,
                            'tenant_id': norm_tid if norm_scope == 'tenant' else None,
                            'old_version': current_version,
                            'new_version': new_version,
                            'principal_count': len(norm_bindings),
                            'reason': clean_reason,
                        },
                    )
                    return self._rbac_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def append_audit_event(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        actor_id = _validate_id(actor_principal_id, 'actor')
        if not isinstance(action, str) or not action.strip() or len(action.strip()) > 128:
            raise ValueError('control-plane-invalid-audit-action')

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    return await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action=action.strip(),
                        request_digest=str(request_digest),
                        payload=payload,
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_audit_events(
        self,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        if type(limit) is not int or limit < 1 or limit > 500:
            raise ValueError('control-plane-invalid-limit')
        after_seq = 0
        if cursor is not None and cursor != '':
            try:
                after_seq = int(cursor)
            except (TypeError, ValueError) as exc:
                raise ValueError('control-plane-invalid-cursor') from exc
            if after_seq < 0:
                raise ValueError('control-plane-invalid-cursor')

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                if t_id is None:
                    rows = await conn.fetch(
                        """
                        SELECT seq, event_id, tenant_id, actor_principal_id, action,
                               request_digest, payload_json, previous_digest, event_digest, created_at
                        FROM veronica_cp_audit
                        WHERE seq > $1
                        ORDER BY seq ASC
                        LIMIT $2
                        """,
                        after_seq,
                        limit + 1,
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT seq, event_id, tenant_id, actor_principal_id, action,
                               request_digest, payload_json, previous_digest, event_digest, created_at
                        FROM veronica_cp_audit
                        WHERE tenant_id = $1 AND seq > $2
                        ORDER BY seq ASC
                        LIMIT $3
                        """,
                        t_id,
                        after_seq,
                        limit + 1,
                    )
                has_more = len(rows) > limit
                items = [self._audit_row_to_dict(r) for r in rows[:limit]]
                next_cursor = str(items[-1]['seq']) if has_more and items else None
                return {
                    'items': items,
                    'next_cursor': next_cursor,
                }

        self._require_open()
        return self._run(_op())

    @staticmethod
    def _provider_row_to_dict(row: Any) -> dict:
        scope = str(row['tenant_scope'])
        keys = set(row.keys()) if hasattr(row, 'keys') else set()
        raw_icon = str(row['icon']) if 'icon' in keys and row['icon'] is not None else ''
        return {
            'provider_id': str(row['provider_id']),
            'display_name': str(row['display_name']),
            'provider_kind': str(row['provider_kind']),
            'base_url': str(row['base_url']),
            'api_key_env_var': str(row['api_key_env_var']),
            'models': json.loads(str(row['models_json'])),
            'tenant_scope': scope if scope else None,
            'enabled': bool(row['enabled']),
            'timeout_seconds': float(row['timeout_seconds']),
            'version': int(row['version']),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
            'icon': raw_icon if raw_icon else None,
        }

    def create_model_provider(
        self,
        *,
        provider_id: str,
        display_name: str,
        provider_kind: str,
        base_url: str = '',
        api_key_env_var: str = '',
        models: List[str],
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        timeout_seconds: float = 30.0,
        icon: Optional[str] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        d_name = _validate_display_name(display_name)
        kind = _validate_provider_kind(provider_kind)
        clean_url = _validate_provider_base_url(kind, base_url)
        clean_env = _validate_api_key_env_var(api_key_env_var)
        clean_models = _validate_provider_models(models)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-provider-enabled')
        timeout = _validate_timeout_seconds(timeout_seconds)
        clean_icon = _validate_model_icon(icon)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT provider_id FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE',
                        p_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'provider-already-exists:{p_id}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_providers (
                            provider_id, display_name, provider_kind, base_url, api_key_env_var,
                            models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 1, $10, $10, $11)
                        RETURNING provider_id, display_name, provider_kind, base_url, api_key_env_var,
                                  models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        """,
                        p_id, d_name, kind, clean_url, clean_env,
                        _canonical_json(clean_models), scope, enabled, timeout, now, clean_icon,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=scope or None,
                        actor_principal_id=actor_id,
                        action='provider.create',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'provider_kind': kind, 'tenant_scope': scope or None, 'version': 1},
                    )
                    return self._provider_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_provider(self, provider_id: str) -> Optional[dict]:
        p_id = _validate_id(provider_id, 'provider_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                    FROM veronica_cp_model_providers WHERE provider_id = $1
                    """,
                    p_id,
                )
                return self._provider_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def list_model_providers(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                clauses: List[str] = []
                params: List[Any] = []
                if scope_filter is not None:
                    params.append(scope_filter)
                    clauses.append(f'tenant_scope = ${len(params)}')
                if enabled_only:
                    clauses.append('enabled = TRUE')
                where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
                rows = await conn.fetch(
                    f"""
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                    FROM veronica_cp_model_providers {where_sql}
                    ORDER BY provider_id ASC
                    """,
                    *params,
                )
                return [self._provider_row_to_dict(r) for r in rows]

        self._require_open()
        return self._run(_op())

    def update_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        models: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        icon: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    cur = self._provider_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_url = _validate_provider_base_url(cur['provider_kind'], base_url) if base_url is not None else cur['base_url']
                    new_env = _validate_api_key_env_var(api_key_env_var) if api_key_env_var is not None else cur['api_key_env_var']
                    new_models = _validate_provider_models(models) if models is not None else cur['models']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-provider-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_timeout = _validate_timeout_seconds(timeout_seconds) if timeout_seconds is not None else cur['timeout_seconds']
                    new_icon = _validate_model_icon(icon) if icon is not CONTROL_PLANE_UNSET else (cur.get('icon') or '')
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_providers
                        SET display_name = $1, base_url = $2, api_key_env_var = $3, models_json = $4,
                            enabled = $5, timeout_seconds = $6, version = $7, updated_at = $8, icon = $9
                        WHERE provider_id = $10 AND version = $11
                        RETURNING provider_id, display_name, provider_kind, base_url, api_key_env_var,
                                  models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        """,
                        new_display, new_url, new_env, _canonical_json(new_models),
                        new_enabled, new_timeout, new_ver, now, new_icon, p_id, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='provider.update',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._provider_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            c_lock = _pg_lock_keys(f'veronica:cp:circuit:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', c_lock[0], c_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    cur = self._provider_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    ref_row = await conn.fetchrow(
                        'SELECT COUNT(*) AS cnt FROM veronica_cp_model_offerings WHERE provider_id = $1',
                        p_id,
                    )
                    if ref_row is not None and int(ref_row['cnt']) > 0:
                        raise ControlPlaneConflictError(f'provider-referenced-by-offerings:{p_id}:{int(ref_row["cnt"])}')
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_providers WHERE provider_id = $1 AND version = $2',
                        p_id,
                        expected_version,
                    )
                    await conn.execute(
                        'DELETE FROM veronica_cp_provider_circuit_states WHERE provider_id = $1',
                        p_id,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='provider.delete',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'provider_id': p_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def _read_routing_snapshot(self) -> Tuple[List[dict], List[dict], List[dict], List[dict]]:
        """Read roles, offerings, providers, and routing rules in a single REPEATABLE READ snapshot."""
        async def _op() -> Tuple[List[dict], List[dict], List[dict], List[dict]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    role_rows = await conn.fetch(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles
                        ORDER BY builtin DESC, role_id ASC
                        """
                    )
                    off_rows = await conn.fetch(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at,
                               tier, cost_per_1k_tokens, latency_ms_p50, icon
                        FROM veronica_cp_model_offerings
                        ORDER BY priority ASC, offering_id ASC
                        """
                    )
                    prov_rows = await conn.fetch(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at, icon
                        FROM veronica_cp_model_providers
                        ORDER BY provider_id ASC
                        """
                    )
                    rule_rows = await conn.fetch(
                        """
                        SELECT rule_id, display_name, priority, tenant_scope, match_json,
                               target_model_role, selection_strategy, required_tier,
                               min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                               required_input_modalities_json, required_output_modalities_json,
                               enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_routing_rules
                        ORDER BY priority ASC, rule_id ASC
                        """
                    )
                    return (
                        [self._model_role_row_to_dict(r) for r in role_rows],
                        [self._model_offering_row_to_dict(r) for r in off_rows],
                        [self._provider_row_to_dict(r) for r in prov_rows],
                        [self._routing_rule_row_to_dict(r) for r in rule_rows],
                    )

        self._require_open()
        return self._run(_op())

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(model, str) or not model.strip():
            return None
        roles, offerings, providers, _ = self._read_routing_snapshot()
        return _select_provider_for_model(providers, offerings, tenant_id=t_id, model=model.strip(), roles=roles)

    @staticmethod
    def _model_role_row_to_dict(row: Any) -> dict:
        return {
            'role_id': str(row['role_id']),
            'display_name': str(row['display_name']),
            'description': str(row['description']),
            'default_input_modalities': json.loads(str(row['default_input_modalities_json'])),
            'default_output_modalities': json.loads(str(row['default_output_modalities_json'])),
            'allowed_completion_modes': json.loads(str(row['allowed_completion_modes_json'])),
            'default_usage_dimension': str(row['default_usage_dimension']),
            'default_allow_tool_calls': bool(row['default_allow_tool_calls']),
            'require_structured_output': bool(row['require_structured_output']),
            'builtin': bool(row['builtin']),
            'enabled': bool(row['enabled']),
            'version': int(row['version']),
            'metadata': json.loads(str(row['metadata_json'])),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
        }

    @staticmethod
    def _model_offering_row_to_dict(row: Any) -> dict:
        scope = str(row['tenant_scope'])
        keys = set(row.keys()) if hasattr(row, 'keys') else set()
        raw_icon = str(row['icon']) if 'icon' in keys and row['icon'] is not None else ''
        return {
            'offering_id': str(row['offering_id']),
            'provider_id': str(row['provider_id']),
            'model_id': str(row['model_id']),
            'display_name': str(row['display_name']),
            'model_role': str(row['model_role']),
            'input_modalities': json.loads(str(row['input_modalities_json'])),
            'output_modalities': json.loads(str(row['output_modalities_json'])),
            'completion_mode': str(row['completion_mode']),
            'usage_dimension': str(row['usage_dimension']),
            'context_window': int(row['context_window']),
            'priority': int(row['priority']),
            'allow_tool_calls': bool(row['allow_tool_calls']),
            'tenant_scope': scope if scope else None,
            'enabled': bool(row['enabled']),
            'version': int(row['version']),
            'metadata': json.loads(str(row['metadata_json'])),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
            'tier': str(row['tier']) if 'tier' in keys else 'balanced',
            'cost_per_1k_tokens': float(row['cost_per_1k_tokens']) if 'cost_per_1k_tokens' in keys else 0.0,
            'latency_ms_p50': int(row['latency_ms_p50']) if 'latency_ms_p50' in keys else 0,
            'icon': raw_icon if raw_icon else None,
        }

    @staticmethod
    def _routing_rule_row_to_dict(row: Any) -> dict:
        scope = str(row['tenant_scope'])
        req_tier = str(row['required_tier'])
        min_ctx = int(row['min_context_window'])
        max_cost = float(row['max_cost_per_1k_tokens'])
        max_lat = int(row['max_latency_ms'])
        meta = json.loads(str(row['metadata_json']))
        desc = str(meta.get('description', '')) if isinstance(meta, dict) else ''
        return {
            'rule_id': str(row['rule_id']),
            'display_name': str(row['display_name']),
            'description': desc,
            'priority': int(row['priority']),
            'tenant_scope': scope if scope else None,
            'match': json.loads(str(row['match_json'])),
            'target_model_role': str(row['target_model_role']),
            'selection_strategy': str(row['selection_strategy']),
            'required_tier': req_tier if req_tier else None,
            'min_context_window': min_ctx if min_ctx > 0 else None,
            'max_cost_per_1k_tokens': max_cost if max_cost >= 0.0 else None,
            'max_latency_ms': max_lat if max_lat > 0 else None,
            'required_input_modalities': json.loads(str(row['required_input_modalities_json'])),
            'required_output_modalities': json.loads(str(row['required_output_modalities_json'])),
            'enabled': bool(row['enabled']),
            'version': int(row['version']),
            'metadata': meta,
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
        }

    def create_model_role(
        self,
        *,
        role_id: str,
        display_name: str,
        description: str = '',
        default_input_modalities: List[str],
        default_output_modalities: List[str],
        allowed_completion_modes: List[str],
        default_usage_dimension: str,
        default_allow_tool_calls: bool = True,
        require_structured_output: bool = False,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        d_name = _validate_display_name(display_name)
        desc = _validate_role_description(description)
        in_mods = _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
        out_mods = _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
        comp_modes = _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
        usage_dim = _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
        if type(default_allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-default-allow-tool-calls')
        if type(require_structured_output) is not bool:
            raise ValueError('control-plane-invalid-require-structured-output')
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-role-enabled')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT role_id FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE',
                        r_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'model-role-already-exists:{r_id}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_roles (
                            role_id, display_name, description,
                            default_input_modalities_json, default_output_modalities_json,
                            allowed_completion_modes_json, default_usage_dimension,
                            default_allow_tool_calls, require_structured_output,
                            builtin, enabled, version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, FALSE, $10, 1, $11, $12, $12)
                        RETURNING role_id, display_name, description,
                                  default_input_modalities_json, default_output_modalities_json,
                                  allowed_completion_modes_json, default_usage_dimension,
                                  default_allow_tool_calls, require_structured_output,
                                  builtin, enabled, version, metadata_json, created_at, updated_at
                        """,
                        r_id, d_name, desc,
                        _canonical_json(in_mods), _canonical_json(out_mods),
                        _canonical_json(comp_modes), usage_dim,
                        default_allow_tool_calls, require_structured_output,
                        enabled, _canonical_json(norm_meta), now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.create',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'display_name': d_name, 'builtin': False, 'version': 1},
                    )
                    return self._model_role_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_role(self, role_id: str) -> Optional[dict]:
        r_id = _validate_model_role_id(role_id)

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_roles WHERE role_id = $1
                    """,
                    r_id,
                )
                return self._model_role_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def list_model_roles(self, *, enabled_only: bool = False) -> List[dict]:
        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                where_sql = 'WHERE enabled = TRUE' if enabled_only else ''
                rows = await conn.fetch(
                    f"""
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_roles {where_sql}
                    ORDER BY builtin DESC, role_id ASC
                    """
                )
                return [self._model_role_row_to_dict(r) for r in rows]

        self._require_open()
        return self._run(_op())

    def update_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        default_input_modalities: Optional[List[str]] = None,
        default_output_modalities: Optional[List[str]] = None,
        allowed_completion_modes: Optional[List[str]] = None,
        default_usage_dimension: Optional[str] = None,
        default_allow_tool_calls: Optional[bool] = None,
        require_structured_output: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE
                        """,
                        r_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    cur = self._model_role_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_desc = _validate_role_description(description) if description is not None else cur['description']
                    new_in = (
                        _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
                        if default_input_modalities is not None
                        else cur['default_input_modalities']
                    )
                    new_out = (
                        _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
                        if default_output_modalities is not None
                        else cur['default_output_modalities']
                    )
                    new_modes = (
                        _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
                        if allowed_completion_modes is not None
                        else cur['allowed_completion_modes']
                    )
                    if allowed_completion_modes is not None:
                        used_rows = await conn.fetch(
                            'SELECT DISTINCT completion_mode FROM veronica_cp_model_offerings WHERE model_role = $1',
                            r_id,
                        )
                        for ur in used_rows:
                            used_mode = str(ur['completion_mode'])
                            if used_mode not in new_modes:
                                raise ControlPlaneConflictError(f'model-role-completion-mode-in-use:{r_id}:{used_mode}')
                    new_usage = (
                        _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
                        if default_usage_dimension is not None
                        else cur['default_usage_dimension']
                    )
                    if default_allow_tool_calls is not None and type(default_allow_tool_calls) is not bool:
                        raise ValueError('control-plane-invalid-default-allow-tool-calls')
                    new_tools = default_allow_tool_calls if default_allow_tool_calls is not None else cur['default_allow_tool_calls']
                    if require_structured_output is not None and type(require_structured_output) is not bool:
                        raise ValueError('control-plane-invalid-require-structured-output')
                    new_struct = require_structured_output if require_structured_output is not None else cur['require_structured_output']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-role-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_roles
                        SET display_name = $1, description = $2,
                            default_input_modalities_json = $3, default_output_modalities_json = $4,
                            allowed_completion_modes_json = $5, default_usage_dimension = $6,
                            default_allow_tool_calls = $7, require_structured_output = $8,
                            enabled = $9, version = $10, metadata_json = $11, updated_at = $12
                        WHERE role_id = $13 AND version = $14
                        RETURNING role_id, display_name, description,
                                  default_input_modalities_json, default_output_modalities_json,
                                  allowed_completion_modes_json, default_usage_dimension,
                                  default_allow_tool_calls, require_structured_output,
                                  builtin, enabled, version, metadata_json, created_at, updated_at
                        """,
                        new_display, new_desc,
                        _canonical_json(new_in), _canonical_json(new_out),
                        _canonical_json(new_modes), new_usage,
                        new_tools, new_struct, new_enabled, new_ver, _canonical_json(new_meta), now,
                        r_id, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.update',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._model_role_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE
                        """,
                        r_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    cur = self._model_role_row_to_dict(row)
                    if cur['builtin']:
                        raise ControlPlaneConflictError(f'model-role-builtin-cannot-delete:{r_id}')
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    ref_row = await conn.fetchrow(
                        'SELECT COUNT(*) AS cnt FROM veronica_cp_model_offerings WHERE model_role = $1',
                        r_id,
                    )
                    if ref_row is not None and int(ref_row['cnt']) > 0:
                        raise ControlPlaneConflictError(f'model-role-referenced-by-offerings:{r_id}:{int(ref_row["cnt"])}')
                    rule_ref = await conn.fetchrow(
                        'SELECT COUNT(*) AS cnt FROM veronica_cp_routing_rules WHERE target_model_role = $1',
                        r_id,
                    )
                    if rule_ref is not None and int(rule_ref['cnt']) > 0:
                        raise ControlPlaneConflictError(f'model-role-referenced-by-routing-rules:{r_id}:{int(rule_ref["cnt"])}')
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_roles WHERE role_id = $1 AND version = $2',
                        r_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.delete',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'role_id': r_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def create_model_offering(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        display_name: str,
        model_role: str,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: int = 128000,
        priority: int = 100,
        allow_tool_calls: Optional[bool] = None,
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        tier: str = 'balanced',
        cost_per_1k_tokens: float = 0.0,
        latency_ms_p50: int = 0,
        icon: Optional[str] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        p_id = _validate_id(provider_id, 'provider_id')
        m_id = _validate_offering_model_id(model_id)
        d_name = _validate_display_name(display_name)
        r_id = _validate_model_role_id(model_role)
        ctx_win = _validate_context_window(context_window)
        prio = _validate_priority(priority)
        norm_tier = _validate_tier(tier)
        norm_cost = _validate_cost_per_1k_tokens(cost_per_1k_tokens)
        norm_lat = _validate_latency_ms(latency_ms_p50)
        clean_icon = _validate_model_icon(icon)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-offering-enabled')
        if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-allow-tool-calls')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT offering_id FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE',
                        o_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'model-offering-already-exists:{o_id}')
                    prov_row = await conn.fetchrow(
                        'SELECT provider_id, tenant_scope FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                        p_id,
                    )
                    if prov_row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    prov_scope = str(prov_row['tenant_scope'])
                    if prov_scope and scope != prov_scope:
                        raise ValueError(
                            f'control-plane-offering-provider-tenant-scope-mismatch:{p_id}:provider={prov_scope}:offering={scope or "global"}'
                        )
                    role_row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE
                        """,
                        r_id,
                    )
                    if role_row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    role_rec = self._model_role_row_to_dict(role_row)
                    in_mods = (
                        _validate_capability_token_list(input_modalities, 'input_modalities')
                        if input_modalities is not None
                        else list(role_rec['default_input_modalities'])
                    )
                    out_mods = (
                        _validate_capability_token_list(output_modalities, 'output_modalities')
                        if output_modalities is not None
                        else list(role_rec['default_output_modalities'])
                    )
                    comp_mode = (
                        _validate_capability_token(completion_mode, 'completion_mode')
                        if completion_mode is not None and completion_mode != ''
                        else str(role_rec['allowed_completion_modes'][0])
                    )
                    if role_rec['allowed_completion_modes'] and comp_mode not in role_rec['allowed_completion_modes']:
                        raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{r_id}:{comp_mode}')
                    u_dim = (
                        _validate_capability_token(usage_dimension, 'usage_dimension')
                        if usage_dimension is not None and usage_dimension != ''
                        else str(role_rec['default_usage_dimension'])
                    )
                    eff_tools = role_rec['default_allow_tool_calls'] if allow_tool_calls is None else allow_tool_calls
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_offerings (
                            offering_id, provider_id, model_id, display_name, model_role,
                            input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                            context_window, priority, allow_tool_calls, tenant_scope, enabled,
                            version, metadata_json, created_at, updated_at,
                            tier, cost_per_1k_tokens, latency_ms_p50, icon
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, 1, $15, $16, $16, $17, $18, $19, $20)
                        RETURNING offering_id, provider_id, model_id, display_name, model_role,
                                  input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                                  context_window, priority, allow_tool_calls, tenant_scope, enabled,
                                  version, metadata_json, created_at, updated_at,
                                  tier, cost_per_1k_tokens, latency_ms_p50, icon
                        """,
                        o_id, p_id, m_id, d_name, r_id,
                        _canonical_json(in_mods), _canonical_json(out_mods), comp_mode, u_dim,
                        ctx_win, prio, eff_tools, scope, enabled, _canonical_json(norm_meta), now,
                        norm_tier, norm_cost, norm_lat, clean_icon,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=scope or None,
                        actor_principal_id=actor_id,
                        action='model_offering.create',
                        request_digest=request_digest,
                        payload={
                            'offering_id': o_id,
                            'provider_id': p_id,
                            'model_id': m_id,
                            'model_role': r_id,
                            'tenant_scope': scope or None,
                            'version': 1,
                        },
                    )
                    return self._model_offering_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_offering(self, offering_id: str) -> Optional[dict]:
        o_id = _validate_id(offering_id, 'offering_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at,
                           tier, cost_per_1k_tokens, latency_ms_p50, icon
                    FROM veronica_cp_model_offerings WHERE offering_id = $1
                    """,
                    o_id,
                )
                return self._model_offering_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def list_model_offerings(
        self,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None
        role_filter = _validate_model_role_id(model_role) if model_role is not None else None
        prov_filter = _validate_id(provider_id, 'provider_id') if provider_id is not None else None

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                clauses: List[str] = []
                params: List[Any] = []
                if scope_filter is not None:
                    params.append(scope_filter)
                    clauses.append(f'tenant_scope = ${len(params)}')
                if role_filter is not None:
                    params.append(role_filter)
                    clauses.append(f'model_role = ${len(params)}')
                if prov_filter is not None:
                    params.append(prov_filter)
                    clauses.append(f'provider_id = ${len(params)}')
                if enabled_only:
                    clauses.append('enabled = TRUE')
                where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
                rows = await conn.fetch(
                    f"""
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at,
                           tier, cost_per_1k_tokens, latency_ms_p50, icon
                    FROM veronica_cp_model_offerings {where_sql}
                    ORDER BY priority ASC, offering_id ASC
                    """,
                    *params,
                )
                return [self._model_offering_row_to_dict(r) for r in rows]

        self._require_open()
        return self._run(_op())

    def update_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        provider_id: Optional[str] = None,
        model_id: Optional[str] = None,
        display_name: Optional[str] = None,
        model_role: Optional[str] = None,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: Optional[int] = None,
        priority: Optional[int] = None,
        allow_tool_calls: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        tier: Optional[str] = None,
        cost_per_1k_tokens: Optional[float] = None,
        latency_ms_p50: Optional[int] = None,
        icon: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at,
                               tier, cost_per_1k_tokens, latency_ms_p50, icon
                        FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE
                        """,
                        o_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                    cur = self._model_offering_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_prov = _validate_id(provider_id, 'provider_id') if provider_id is not None else cur['provider_id']
                    if provider_id is not None:
                        prov_row = await conn.fetchrow(
                            'SELECT provider_id, tenant_scope FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                            new_prov,
                        )
                        if prov_row is None:
                            raise ControlPlaneNotFoundError(f'provider-not-found:{new_prov}')
                        prov_scope = str(prov_row['tenant_scope'])
                        cur_scope = cur['tenant_scope'] or ''
                        if prov_scope and cur_scope != prov_scope:
                            raise ValueError(
                                f'control-plane-offering-provider-tenant-scope-mismatch:{new_prov}:provider={prov_scope}:offering={cur_scope or "global"}'
                            )
                    new_role = _validate_model_role_id(model_role) if model_role is not None else cur['model_role']
                    role_row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE
                        """,
                        new_role,
                    )
                    if role_row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{new_role}')
                    role_rec = self._model_role_row_to_dict(role_row)
                    new_model = _validate_offering_model_id(model_id) if model_id is not None else cur['model_id']
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_in = (
                        _validate_capability_token_list(input_modalities, 'input_modalities')
                        if input_modalities is not None
                        else cur['input_modalities']
                    )
                    new_out = (
                        _validate_capability_token_list(output_modalities, 'output_modalities')
                        if output_modalities is not None
                        else cur['output_modalities']
                    )
                    new_mode = (
                        _validate_capability_token(completion_mode, 'completion_mode')
                        if completion_mode is not None
                        else cur['completion_mode']
                    )
                    if role_rec['allowed_completion_modes'] and new_mode not in role_rec['allowed_completion_modes']:
                        raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{new_role}:{new_mode}')
                    new_usage = (
                        _validate_capability_token(usage_dimension, 'usage_dimension')
                        if usage_dimension is not None
                        else cur['usage_dimension']
                    )
                    new_ctx = _validate_context_window(context_window) if context_window is not None else cur['context_window']
                    new_prio = _validate_priority(priority) if priority is not None else cur['priority']
                    if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
                        raise ValueError('control-plane-invalid-allow-tool-calls')
                    new_tools = allow_tool_calls if allow_tool_calls is not None else cur['allow_tool_calls']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-offering-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                    new_tier = _validate_tier(tier) if tier is not None else cur['tier']
                    new_cost = _validate_cost_per_1k_tokens(cost_per_1k_tokens) if cost_per_1k_tokens is not None else cur['cost_per_1k_tokens']
                    new_lat = _validate_latency_ms(latency_ms_p50) if latency_ms_p50 is not None else cur['latency_ms_p50']
                    new_icon = _validate_model_icon(icon) if icon is not CONTROL_PLANE_UNSET else (cur.get('icon') or '')
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_offerings
                        SET provider_id = $1, model_id = $2, display_name = $3, model_role = $4,
                            input_modalities_json = $5, output_modalities_json = $6, completion_mode = $7,
                            usage_dimension = $8, context_window = $9, priority = $10, allow_tool_calls = $11,
                            enabled = $12, version = $13, metadata_json = $14, updated_at = $15,
                            tier = $16, cost_per_1k_tokens = $17, latency_ms_p50 = $18, icon = $19
                        WHERE offering_id = $20 AND version = $21
                        RETURNING offering_id, provider_id, model_id, display_name, model_role,
                                  input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                                  context_window, priority, allow_tool_calls, tenant_scope, enabled,
                                  version, metadata_json, created_at, updated_at,
                                  tier, cost_per_1k_tokens, latency_ms_p50, icon
                        """,
                        new_prov, new_model, new_display, new_role,
                        _canonical_json(new_in), _canonical_json(new_out), new_mode,
                        new_usage, new_ctx, new_prio, new_tools,
                        new_enabled, new_ver, _canonical_json(new_meta), now,
                        new_tier, new_cost, new_lat, new_icon,
                        o_id, expected_version,
                    )
                    if new_prov != cur['provider_id'] or new_model != cur['model_id']:
                        t_lock = _pg_lock_keys(f'veronica:cp:telemetry:{o_id}')
                        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_lock[0], t_lock[1])
                        await conn.execute(
                            'DELETE FROM veronica_cp_offering_telemetry_snapshots WHERE offering_id = $1',
                            o_id,
                        )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='model_offering.update',
                        request_digest=request_digest,
                        payload={'offering_id': o_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._model_offering_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at,
                               tier, cost_per_1k_tokens, latency_ms_p50, icon
                        FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE
                        """,
                        o_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                    cur = self._model_offering_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    t_lock = _pg_lock_keys(f'veronica:cp:telemetry:{o_id}')
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_lock[0], t_lock[1])
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_offerings WHERE offering_id = $1 AND version = $2',
                        o_id,
                        expected_version,
                    )
                    await conn.execute(
                        'DELETE FROM veronica_cp_offering_telemetry_snapshots WHERE offering_id = $1',
                        o_id,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='model_offering.delete',
                        request_digest=request_digest,
                        payload={'offering_id': o_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'offering_id': o_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def resolve_model_offering(
        self,
        *,
        tenant_id: str,
        model_role: str,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        allowed_models: Optional[List[str]] = None,
        explicit_model: Optional[str] = None,
        selection_strategy: str = 'priority',
        required_tier: Optional[str] = None,
        min_context_window: Optional[int] = None,
        max_cost_per_1k_tokens: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        exclude_provider_ids: Optional[List[str]] = None,
        observed_latency_by_offering: Optional[Mapping[str, int]] = None,
    ) -> dict:
        roles, all_offerings, providers, _ = self._read_routing_snapshot()
        return resolve_model_offering_from_records(
            roles=roles,
            offerings=[o for o in all_offerings if o.get('enabled')],
            providers=providers,
            tenant_id=tenant_id,
            model_role=model_role,
            required_input_modalities=required_input_modalities,
            required_output_modalities=required_output_modalities,
            required_completion_mode=required_completion_mode,
            allowed_models=allowed_models,
            explicit_model=explicit_model,
            selection_strategy=selection_strategy,
            required_tier=required_tier,
            min_context_window=min_context_window,
            max_cost_per_1k_tokens=max_cost_per_1k_tokens,
            max_latency_ms=max_latency_ms,
            exclude_provider_ids=exclude_provider_ids,
            observed_latency_by_offering=observed_latency_by_offering,
        )

    def inspect_explicit_model(self, *, tenant_id: str, model: str) -> dict:
        roles, all_offerings, providers, _ = self._read_routing_snapshot()
        return inspect_explicit_model_from_records(
            roles=roles,
            offerings=all_offerings,
            providers=providers,
            tenant_id=tenant_id,
            model=model,
        )

    def create_routing_rule(
        self,
        *,
        rule_id: str,
        display_name: str,
        priority: int = 100,
        tenant_scope: Optional[str] = None,
        match: Optional[Mapping[str, Any]] = None,
        target_model_role: str,
        selection_strategy: str = 'priority',
        required_tier: Optional[str] = None,
        min_context_window: Optional[int] = None,
        max_cost_per_1k_tokens: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        rid = _validate_id(rule_id, 'rule_id')
        d_name = _validate_display_name(display_name)
        prio = _validate_priority(priority)
        scope = _validate_optional_tenant_scope(tenant_scope)
        norm_match = _validate_routing_match(match)
        t_role = _validate_model_role_id(target_model_role)
        strat = _validate_selection_strategy(selection_strategy)
        req_tier = _validate_optional_tier(required_tier) or ''
        min_ctx = _validate_optional_min_context_window(min_context_window) or 0
        max_cost = _validate_optional_max_cost(max_cost_per_1k_tokens)
        max_cost_val = max_cost if max_cost is not None else -1.0
        max_lat = _validate_optional_max_latency_ms(max_latency_ms) or 0
        req_in = (
            _validate_capability_token_list(required_input_modalities, 'required_input_modalities', allow_empty=True)
            if required_input_modalities is not None
            else []
        )
        req_out = (
            _validate_capability_token_list(required_output_modalities, 'required_output_modalities', allow_empty=True)
            if required_output_modalities is not None
            else []
        )
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-routing-rule-enabled')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            rk = _pg_lock_keys(f'veronica:cp:rule:{rid}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', rk[0], rk[1])
                    if await conn.fetchrow('SELECT rule_id FROM veronica_cp_routing_rules WHERE rule_id = $1 FOR UPDATE', rid) is not None:
                        raise ControlPlaneConflictError(f'routing-rule-already-exists:{rid}')
                    if await conn.fetchrow('SELECT role_id FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE', t_role) is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{t_role}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_routing_rules (
                            rule_id, display_name, priority, tenant_scope, match_json,
                            target_model_role, selection_strategy, required_tier,
                            min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                            required_input_modalities_json, required_output_modalities_json,
                            enabled, version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, 1, $15, $16, $16)
                        RETURNING rule_id, display_name, priority, tenant_scope, match_json,
                                  target_model_role, selection_strategy, required_tier,
                                  min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                                  required_input_modalities_json, required_output_modalities_json,
                                  enabled, version, metadata_json, created_at, updated_at
                        """,
                        rid, d_name, prio, scope, _canonical_json(norm_match),
                        t_role, strat, req_tier, min_ctx, max_cost_val, max_lat,
                        _canonical_json(req_in), _canonical_json(req_out),
                        enabled, _canonical_json(norm_meta), now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=scope or None,
                        actor_principal_id=actor_id,
                        action='routing_rule.create',
                        request_digest=request_digest,
                        payload={'rule_id': rid, 'target_model_role': t_role, 'tenant_scope': scope or None, 'version': 1},
                    )
                    return self._routing_rule_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_routing_rule(self, rule_id: str) -> Optional[dict]:
        rid = _validate_id(rule_id, 'rule_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT rule_id, display_name, priority, tenant_scope, match_json,
                           target_model_role, selection_strategy, required_tier,
                           min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                           required_input_modalities_json, required_output_modalities_json,
                           enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_routing_rules WHERE rule_id = $1
                    """,
                    rid,
                )
                return self._routing_rule_row_to_dict(row) if row is not None else None

        self._require_open()
        return self._run(_op())

    def list_routing_rules(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                clauses: List[str] = []
                params: List[Any] = []
                if scope_filter is not None:
                    params.append(scope_filter)
                    clauses.append(f'tenant_scope = ${len(params)}')
                if enabled_only:
                    clauses.append('enabled = TRUE')
                where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
                rows = await conn.fetch(
                    f"""
                    SELECT rule_id, display_name, priority, tenant_scope, match_json,
                           target_model_role, selection_strategy, required_tier,
                           min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                           required_input_modalities_json, required_output_modalities_json,
                           enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_routing_rules {where_sql}
                    ORDER BY priority ASC, rule_id ASC
                    """,
                    *params,
                )
                return [self._routing_rule_row_to_dict(r) for r in rows]

        self._require_open()
        return self._run(_op())

    def update_routing_rule(
        self,
        *,
        rule_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        priority: Optional[int] = None,
        match: Optional[Mapping[str, Any]] = None,
        target_model_role: Optional[str] = None,
        selection_strategy: Optional[str] = None,
        required_tier: Any = CONTROL_PLANE_UNSET,
        min_context_window: Any = CONTROL_PLANE_UNSET,
        max_cost_per_1k_tokens: Any = CONTROL_PLANE_UNSET,
        max_latency_ms: Any = CONTROL_PLANE_UNSET,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        description: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        rid = _validate_id(rule_id, 'rule_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            rk = _pg_lock_keys(f'veronica:cp:rule:{rid}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', rk[0], rk[1])
                    row = await conn.fetchrow(
                        """
                        SELECT rule_id, display_name, priority, tenant_scope, match_json,
                               target_model_role, selection_strategy, required_tier,
                               min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                               required_input_modalities_json, required_output_modalities_json,
                               enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_routing_rules WHERE rule_id = $1 FOR UPDATE
                        """,
                        rid,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'routing-rule-not-found:{rid}')
                    cur = self._routing_rule_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'routing-rule-version-conflict:{rid}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_prio = _validate_priority(priority) if priority is not None else cur['priority']
                    new_match = _validate_routing_match(match) if match is not None else cur['match']
                    new_role = _validate_model_role_id(target_model_role) if target_model_role is not None else cur['target_model_role']
                    if target_model_role is not None:
                        if await conn.fetchrow('SELECT role_id FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE', new_role) is None:
                            raise ControlPlaneNotFoundError(f'model-role-not-found:{new_role}')
                    new_strat = _validate_selection_strategy(selection_strategy) if selection_strategy is not None else cur['selection_strategy']
                    new_tier = (_validate_optional_tier(required_tier) or '') if required_tier is not CONTROL_PLANE_UNSET else (cur['required_tier'] or '')
                    new_min_ctx = (_validate_optional_min_context_window(min_context_window) or 0) if min_context_window is not CONTROL_PLANE_UNSET else (cur['min_context_window'] or 0)
                    if max_cost_per_1k_tokens is not CONTROL_PLANE_UNSET:
                        mc = _validate_optional_max_cost(max_cost_per_1k_tokens)
                        new_max_cost = mc if mc is not None else -1.0
                    else:
                        new_max_cost = cur['max_cost_per_1k_tokens'] if cur['max_cost_per_1k_tokens'] is not None else -1.0
                    new_max_lat = (_validate_optional_max_latency_ms(max_latency_ms) or 0) if max_latency_ms is not CONTROL_PLANE_UNSET else (cur['max_latency_ms'] or 0)
                    new_in = (
                        _validate_capability_token_list(required_input_modalities, 'required_input_modalities', allow_empty=True)
                        if required_input_modalities is not None
                        else cur['required_input_modalities']
                    )
                    new_out = (
                        _validate_capability_token_list(required_output_modalities, 'required_output_modalities', allow_empty=True)
                        if required_output_modalities is not None
                        else cur['required_output_modalities']
                    )
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-routing-rule-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    base_meta = _validate_extensible_metadata(metadata) if metadata is not None else dict(cur['metadata'])
                    if description is not CONTROL_PLANE_UNSET:
                        if description is None:
                            base_meta.pop('description', None)
                        elif type(description) is not str or len(description) > _MAX_DESCRIPTION_LEN:
                            raise ValueError('control-plane-invalid-description')
                        elif description.strip():
                            base_meta['description'] = description.strip()
                        else:
                            base_meta.pop('description', None)
                    new_meta = _validate_extensible_metadata(base_meta)
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_routing_rules
                        SET display_name = $1, priority = $2, match_json = $3, target_model_role = $4,
                            selection_strategy = $5, required_tier = $6, min_context_window = $7,
                            max_cost_per_1k_tokens = $8, max_latency_ms = $9,
                            required_input_modalities_json = $10, required_output_modalities_json = $11,
                            enabled = $12, version = $13, metadata_json = $14, updated_at = $15
                        WHERE rule_id = $16 AND version = $17
                        RETURNING rule_id, display_name, priority, tenant_scope, match_json,
                                  target_model_role, selection_strategy, required_tier,
                                  min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                                  required_input_modalities_json, required_output_modalities_json,
                                  enabled, version, metadata_json, created_at, updated_at
                        """,
                        new_display, new_prio, _canonical_json(new_match), new_role,
                        new_strat, new_tier, new_min_ctx, new_max_cost, new_max_lat,
                        _canonical_json(new_in), _canonical_json(new_out),
                        new_enabled, new_ver, _canonical_json(new_meta), now,
                        rid, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='routing_rule.update',
                        request_digest=request_digest,
                        payload={'rule_id': rid, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._routing_rule_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_routing_rule(
        self,
        *,
        rule_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        rid = _validate_id(rule_id, 'rule_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            rk = _pg_lock_keys(f'veronica:cp:rule:{rid}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', rk[0], rk[1])
                    row = await conn.fetchrow(
                        """
                        SELECT rule_id, display_name, priority, tenant_scope, match_json,
                               target_model_role, selection_strategy, required_tier,
                               min_context_window, max_cost_per_1k_tokens, max_latency_ms,
                               required_input_modalities_json, required_output_modalities_json,
                               enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_routing_rules WHERE rule_id = $1 FOR UPDATE
                        """,
                        rid,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'routing-rule-not-found:{rid}')
                    cur = self._routing_rule_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'routing-rule-version-conflict:{rid}:expected={expected_version}:actual={cur["version"]}'
                        )
                    await conn.execute(
                        'DELETE FROM veronica_cp_routing_rules WHERE rule_id = $1 AND version = $2',
                        rid,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='routing_rule.delete',
                        request_digest=request_digest,
                        payload={'rule_id': rid, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'rule_id': rid, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def evaluate_routing_rules(
        self,
        *,
        tenant_id: str,
        task_tag: Optional[str] = None,
        has_tools: bool = False,
        input_modalities: Optional[List[str]] = None,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        execution_surface: Optional[str] = None,
        prompt_chars: int = 0,
        allowed_models: Optional[List[str]] = None,
        exclude_provider_ids: Optional[List[str]] = None,
        observed_latency_by_offering: Optional[Mapping[str, int]] = None,
    ) -> dict:
        roles, all_offerings, providers, rules = self._read_routing_snapshot()
        return evaluate_routing_rules_from_records(
            rules=rules,
            roles=roles,
            offerings=all_offerings,
            providers=providers,
            tenant_id=tenant_id,
            task_tag=task_tag,
            has_tools=has_tools,
            input_modalities=input_modalities,
            required_input_modalities=required_input_modalities,
            required_output_modalities=required_output_modalities,
            required_completion_mode=required_completion_mode,
            execution_surface=execution_surface,
            prompt_chars=prompt_chars,
            allowed_models=allowed_models,
            exclude_provider_ids=exclude_provider_ids,
            observed_latency_by_offering=observed_latency_by_offering,
        )

    def record_provider_circuit_failure(
        self,
        provider_id: str,
        *,
        failure_threshold: int = 3,
        cooldown_seconds: float = 30.0,
        error: str = '',
        now_unix: Optional[float] = None,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        now_ts = _validate_circuit_params(
            failure_threshold=failure_threshold,
            cooldown_seconds=cooldown_seconds,
            now_unix=now_unix,
        )
        err_s = str(error)[:200]
        now_iso = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            ck = _pg_lock_keys(f'veronica:cp:circuit:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', ck[0], ck[1])
                    prov_exists = await conn.fetchrow(
                        'SELECT 1 FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                        p_id,
                    )
                    if prov_exists is None:
                        return _format_circuit_state_snapshot(
                            consecutive_failures=0,
                            total_failures=0,
                            total_successes=0,
                            opened_until_epoch=0.0,
                            last_error='',
                            failure_threshold=failure_threshold,
                            now_unix=now_ts,
                        )
                    row = await conn.fetchrow(
                        """
                        SELECT consecutive_failures, total_failures, total_successes, opened_until_epoch
                        FROM veronica_cp_provider_circuit_states WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        consec = 1
                        tot_f = 1
                        tot_s = 0
                        opened = now_ts + float(cooldown_seconds) if consec >= failure_threshold else 0.0
                        await conn.execute(
                            """
                            INSERT INTO veronica_cp_provider_circuit_states (
                                provider_id, consecutive_failures, total_failures,
                                total_successes, opened_until_epoch, last_error, updated_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                            """,
                            p_id, consec, tot_f, tot_s, opened, err_s, now_iso,
                        )
                    else:
                        consec = int(row['consecutive_failures']) + 1
                        tot_f = int(row['total_failures']) + 1
                        tot_s = int(row['total_successes'])
                        opened = float(row['opened_until_epoch'])
                        if consec >= failure_threshold:
                            opened = now_ts + float(cooldown_seconds)
                        await conn.execute(
                            """
                            UPDATE veronica_cp_provider_circuit_states
                            SET consecutive_failures = $1, total_failures = $2,
                                opened_until_epoch = $3, last_error = $4, updated_at = $5
                            WHERE provider_id = $6
                            """,
                            consec, tot_f, opened, err_s, now_iso, p_id,
                        )
                    return _format_circuit_state_snapshot(
                        consecutive_failures=consec,
                        total_failures=tot_f,
                        total_successes=tot_s,
                        opened_until_epoch=opened,
                        last_error=err_s,
                        failure_threshold=failure_threshold,
                        now_unix=now_ts,
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def record_provider_circuit_success(
        self,
        provider_id: str,
        *,
        failure_threshold: int = 3,
        now_unix: Optional[float] = None,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        now_ts = _validate_circuit_params(failure_threshold=failure_threshold, now_unix=now_unix)
        now_iso = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            ck = _pg_lock_keys(f'veronica:cp:circuit:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', ck[0], ck[1])
                    prov_exists = await conn.fetchrow(
                        'SELECT 1 FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                        p_id,
                    )
                    if prov_exists is None:
                        return _format_circuit_state_snapshot(
                            consecutive_failures=0,
                            total_failures=0,
                            total_successes=0,
                            opened_until_epoch=0.0,
                            last_error='',
                            failure_threshold=failure_threshold,
                            now_unix=now_ts,
                        )
                    row = await conn.fetchrow(
                        """
                        SELECT total_failures, total_successes
                        FROM veronica_cp_provider_circuit_states WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        tot_f = 0
                        tot_s = 1
                        await conn.execute(
                            """
                            INSERT INTO veronica_cp_provider_circuit_states (
                                provider_id, consecutive_failures, total_failures,
                                total_successes, opened_until_epoch, last_error, updated_at
                            ) VALUES ($1, 0, 0, 1, 0.0, '', $2)
                            """,
                            p_id, now_iso,
                        )
                    else:
                        tot_f = int(row['total_failures'])
                        tot_s = int(row['total_successes']) + 1
                        await conn.execute(
                            """
                            UPDATE veronica_cp_provider_circuit_states
                            SET consecutive_failures = 0, total_successes = $1,
                                opened_until_epoch = 0.0, last_error = '', updated_at = $2
                            WHERE provider_id = $3
                            """,
                            tot_s, now_iso, p_id,
                        )
                    return _format_circuit_state_snapshot(
                        consecutive_failures=0,
                        total_failures=tot_f,
                        total_successes=tot_s,
                        opened_until_epoch=0.0,
                        last_error='',
                        failure_threshold=failure_threshold,
                        now_unix=now_ts,
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def reset_provider_circuit(
        self,
        provider_id: str,
        *,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        clean_reason = _validate_reason(reason, required=True)
        now_ts = time.time()
        now_iso = _utc_now_iso()

        eff_authz = self._resolve_actor_authorizer()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            ck = _pg_lock_keys(f'veronica:cp:circuit:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._lock_and_verify_platform_actor_in_tx(conn, eff_authz)
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', ck[0], ck[1])
                    prov_row = await conn.fetchrow(
                        'SELECT tenant_scope FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                        p_id,
                    )
                    if prov_row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    t_scope = str(prov_row['tenant_scope']) or None
                    row = await conn.fetchrow(
                        """
                        SELECT consecutive_failures, total_failures, total_successes, opened_until_epoch
                        FROM veronica_cp_provider_circuit_states WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    prev_consec = int(row['consecutive_failures']) if row is not None else 0
                    tot_f = int(row['total_failures']) if row is not None else 0
                    tot_s = int(row['total_successes']) if row is not None else 0
                    if row is None:
                        await conn.execute(
                            """
                            INSERT INTO veronica_cp_provider_circuit_states (
                                provider_id, consecutive_failures, total_failures,
                                total_successes, opened_until_epoch, last_error, updated_at
                            ) VALUES ($1, 0, 0, 0, 0.0, '', $2)
                            """,
                            p_id, now_iso,
                        )
                    else:
                        await conn.execute(
                            """
                            UPDATE veronica_cp_provider_circuit_states
                            SET consecutive_failures = 0, opened_until_epoch = 0.0, last_error = '', updated_at = $1
                            WHERE provider_id = $2
                            """,
                            now_iso, p_id,
                        )
                    audit_ev = await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_scope,
                        actor_principal_id=actor_id,
                        action='provider_circuit.reset',
                        request_digest=request_digest,
                        payload={
                            'provider_id': p_id,
                            'previous_consecutive_failures': prev_consec,
                            'reason': clean_reason,
                        },
                    )
                    return {
                        'provider_id': p_id,
                        'reset': True,
                        'audit_event_id': audit_ev['event_id'],
                        'circuit': _format_circuit_state_snapshot(
                            consecutive_failures=0,
                            total_failures=tot_f,
                            total_successes=tot_s,
                            opened_until_epoch=0.0,
                            last_error='',
                            failure_threshold=3,
                            now_unix=now_ts,
                        ),
                    }

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_provider_circuit_states(
        self,
        *,
        failure_threshold: int = 3,
        now_unix: Optional[float] = None,
    ) -> Dict[str, dict]:
        now_ts = _validate_circuit_params(failure_threshold=failure_threshold, now_unix=now_unix)

        async def _op() -> Dict[str, dict]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT provider_id, consecutive_failures, total_failures,
                           total_successes, opened_until_epoch, last_error
                    FROM veronica_cp_provider_circuit_states
                    ORDER BY provider_id ASC
                    """
                )
            out: Dict[str, dict] = {}
            for r in rows:
                out[str(r['provider_id'])] = _format_circuit_state_snapshot(
                    consecutive_failures=int(r['consecutive_failures']),
                    total_failures=int(r['total_failures']),
                    total_successes=int(r['total_successes']),
                    opened_until_epoch=float(r['opened_until_epoch']),
                    last_error=str(r['last_error']),
                    failure_threshold=failure_threshold,
                    now_unix=now_ts,
                )
            return out

        self._require_open()
        return self._run(_op())

    def record_routing_decision(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        execution_surface: str,
        requested_mode: str,
        task_tag: str = '',
        matched_rule_id: str = '',
        model_role: str = '',
        selection_strategy: str = 'priority',
        selected_offering_id: str = '',
        executed_offering_id: str = '',
        executed_provider_id: str = '',
        executed_model_id: str = '',
        failover_used: bool = False,
        executed_latency_ms: int = 0,
        outcome: str = 'succeeded',
        error_code: str = '',
        max_rows: int = 5000,
    ) -> dict:
        rec = _normalize_routing_decision_input(
            tenant_id=tenant_id,
            principal_id=principal_id,
            execution_surface=execution_surface,
            requested_mode=requested_mode,
            task_tag=task_tag,
            matched_rule_id=matched_rule_id,
            model_role=model_role,
            selection_strategy=selection_strategy,
            selected_offering_id=selected_offering_id,
            executed_offering_id=executed_offering_id,
            executed_provider_id=executed_provider_id,
            executed_model_id=executed_model_id,
            failover_used=failover_used,
            executed_latency_ms=executed_latency_ms,
            outcome=outcome,
            error_code=error_code,
            max_rows=max_rows,
        )

        async def _op() -> dict:
            prune_lock = _pg_lock_keys('veronica:cp:routing_decisions:prune')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_routing_decision_logs (
                            decision_id, tenant_id, principal_id, execution_surface, requested_mode,
                            task_tag, matched_rule_id, model_role, selection_strategy,
                            selected_offering_id, executed_offering_id, executed_provider_id,
                            executed_model_id, failover_used, executed_latency_ms,
                            outcome, error_code, created_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
                        RETURNING seq
                        """,
                        rec['decision_id'], rec['tenant_id'], rec['principal_id'],
                        rec['execution_surface'], rec['requested_mode'], rec['task_tag'],
                        rec['matched_rule_id'], rec['model_role'], rec['selection_strategy'],
                        rec['selected_offering_id'], rec['executed_offering_id'],
                        rec['executed_provider_id'], rec['executed_model_id'],
                        rec['failover_used'], rec['executed_latency_ms'],
                        rec['outcome'], rec['error_code'], rec['created_at'],
                    )
                    seq_val = int(row['seq']) if row is not None else 0
                try:
                    async with conn.transaction():
                        got_lock = await conn.fetchval(
                            'SELECT pg_try_advisory_xact_lock($1, $2)',
                            prune_lock[0],
                            prune_lock[1],
                        )
                        if got_lock:
                            await conn.execute(
                                """
                                DELETE FROM veronica_cp_routing_decision_logs
                                WHERE seq <= (
                                    SELECT seq FROM veronica_cp_routing_decision_logs
                                    ORDER BY seq DESC
                                    LIMIT 1 OFFSET $1
                                )
                                """,
                                rec['max_rows'],
                            )
                except Exception:
                    # Retention pruning is best-effort and must never roll back the committed decision record.
                    pass
            out = {k: v for k, v in rec.items() if k != 'max_rows'}
            out['seq'] = seq_val
            return out

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_routing_decisions(
        self,
        *,
        tenant_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 50,
    ) -> List[dict]:
        if type(limit) is not int or not (1 <= limit <= 500):
            raise ValueError('control-plane-routing-decision-invalid-limit')
        clauses: List[str] = []
        params: List[Any] = []
        idx = 1
        if tenant_id is not None and tenant_id != '':
            clauses.append(f'tenant_id = ${idx}')
            params.append(_validate_id(tenant_id, 'tenant_id'))
            idx += 1
        if outcome is not None and outcome != '':
            clean_out = _sanitize_decision_field(outcome, max_len=32).lower()
            if clean_out not in _ROUTING_DECISION_OUTCOMES:
                raise ValueError(f'control-plane-routing-decision-invalid-outcome:{clean_out}')
            clauses.append(f'outcome = ${idx}')
            params.append(clean_out)
            idx += 1
        where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
        params.append(limit)
        limit_placeholder = f'${idx}'

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    f"""
                    SELECT seq, decision_id, tenant_id, principal_id, execution_surface, requested_mode,
                           task_tag, matched_rule_id, model_role, selection_strategy,
                           selected_offering_id, executed_offering_id, executed_provider_id,
                           executed_model_id, failover_used, executed_latency_ms,
                           outcome, error_code, created_at
                    FROM veronica_cp_routing_decision_logs
                    {where_sql}
                    ORDER BY seq DESC
                    LIMIT {limit_placeholder}
                    """,
                    *params,
                )
            return [
                {
                    'seq': int(r['seq']),
                    'decision_id': str(r['decision_id']),
                    'tenant_id': str(r['tenant_id']),
                    'principal_id': str(r['principal_id']),
                    'execution_surface': str(r['execution_surface']),
                    'requested_mode': str(r['requested_mode']),
                    'task_tag': str(r['task_tag']),
                    'matched_rule_id': str(r['matched_rule_id']),
                    'model_role': str(r['model_role']),
                    'selection_strategy': str(r['selection_strategy']),
                    'selected_offering_id': str(r['selected_offering_id']),
                    'executed_offering_id': str(r['executed_offering_id']),
                    'executed_provider_id': str(r['executed_provider_id']),
                    'executed_model_id': str(r['executed_model_id']),
                    'failover_used': bool(r['failover_used']),
                    'executed_latency_ms': int(r['executed_latency_ms']),
                    'outcome': str(r['outcome']),
                    'error_code': str(r['error_code']),
                    'created_at': str(r['created_at']),
                }
                for r in rows
            ]

        self._require_open()
        return self._run(_op())

    def summarize_routing_decisions(
        self,
        *,
        tenant_id: Optional[str] = None,
        window_hours: Optional[int] = None,
        max_rows: int = 5000,
    ) -> dict:
        clean_tenant, clean_hours, cutoff_iso, clean_max = _validate_analytics_params(
            tenant_id=tenant_id,
            window_hours=window_hours,
            max_rows=max_rows,
        )
        clauses: List[str] = []
        params: List[Any] = []
        idx = 1
        if clean_tenant is not None:
            clauses.append(f'tenant_id = ${idx}')
            params.append(clean_tenant)
            idx += 1
        if cutoff_iso is not None:
            clauses.append(f'created_at >= ${idx}')
            params.append(cutoff_iso)
            idx += 1
        where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
        params.append(clean_max)
        limit_placeholder = f'${idx}'

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                raw_rows = await conn.fetch(
                    f"""
                    SELECT execution_surface, requested_mode, matched_rule_id, model_role,
                           executed_model_id, failover_used, executed_latency_ms, outcome
                    FROM veronica_cp_routing_decision_logs
                    {where_sql}
                    ORDER BY seq DESC
                    LIMIT {limit_placeholder}
                    """,
                    *params,
                )
            norm_rows = [
                (
                    str(r['execution_surface']), str(r['requested_mode']), str(r['matched_rule_id']),
                    str(r['model_role']), str(r['executed_model_id']), bool(r['failover_used']),
                    int(r['executed_latency_ms']), str(r['outcome']),
                )
                for r in raw_rows
            ]
            return _aggregate_routing_decision_rows(norm_rows, tenant_id=clean_tenant, window_hours=clean_hours)

        self._require_open()
        return self._run(_op())

    def record_offering_telemetry_sample(
        self,
        offering_id: str,
        *,
        provider_id: str,
        model_id: str,
        latency_ms: int,
        success: bool,
        failover_used: bool = False,
        window_size: int = 64,
    ) -> Optional[dict]:
        o_id, p_id, m_id, lat, ok, fo, win = _validate_telemetry_sample_input(
            offering_id,
            provider_id=provider_id,
            model_id=model_id,
            latency_ms=latency_ms,
            success=success,
            failover_used=failover_used,
            window_size=window_size,
        )
        now_iso = _utc_now_iso()

        async def _op() -> Optional[dict]:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            t_lock = _pg_lock_keys(f'veronica:cp:telemetry:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_lock[0], t_lock[1])
                    off_row = await conn.fetchrow(
                        'SELECT provider_id, model_id FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR SHARE',
                        o_id,
                    )
                    if off_row is None or str(off_row['provider_id']) != p_id or str(off_row['model_id']) != m_id:
                        return None
                    row = await conn.fetchrow(
                        """
                        SELECT provider_id, model_id, samples_json, success_count, failure_count, failover_in_count
                        FROM veronica_cp_offering_telemetry_snapshots WHERE offering_id = $1 FOR UPDATE
                        """,
                        o_id,
                    )
                    if row is None or str(row['provider_id']) != p_id or str(row['model_id']) != m_id:
                        samples: List[int] = []
                        succ_cnt = 0
                        fail_cnt = 0
                        fo_cnt = 0
                    else:
                        try:
                            parsed = json.loads(str(row['samples_json']))
                            samples = [max(1, int(x)) for x in parsed if not isinstance(x, bool)] if isinstance(parsed, list) else []
                        except Exception:
                            samples = []
                        succ_cnt = int(row['success_count'])
                        fail_cnt = int(row['failure_count'])
                        fo_cnt = int(row['failover_in_count'])
                    if ok:
                        succ_cnt += 1
                        samples.append(lat)
                        if len(samples) > win:
                            samples = samples[-win:]
                        if fo:
                            fo_cnt += 1
                    else:
                        fail_cnt += 1
                    if row is None:
                        await conn.execute(
                            """
                            INSERT INTO veronica_cp_offering_telemetry_snapshots (
                                offering_id, provider_id, model_id, samples_json,
                                success_count, failure_count, failover_in_count, updated_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                            """,
                            o_id, p_id, m_id, _canonical_json(samples), succ_cnt, fail_cnt, fo_cnt, now_iso,
                        )
                    else:
                        await conn.execute(
                            """
                            UPDATE veronica_cp_offering_telemetry_snapshots
                            SET provider_id = $1, model_id = $2, samples_json = $3,
                                success_count = $4, failure_count = $5, failover_in_count = $6, updated_at = $7
                            WHERE offering_id = $8
                            """,
                            p_id, m_id, _canonical_json(samples), succ_cnt, fail_cnt, fo_cnt, now_iso, o_id,
                        )
                    return _format_offering_telemetry_snapshot(
                        offering_id=o_id,
                        provider_id=p_id,
                        model_id=m_id,
                        samples=samples,
                        success_count=succ_cnt,
                        failure_count=fail_cnt,
                        failover_in_count=fo_cnt,
                        updated_at=now_iso,
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_offering_telemetry_snapshots(self) -> Dict[str, dict]:
        async def _op() -> Dict[str, dict]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT offering_id, provider_id, model_id, samples_json,
                           success_count, failure_count, failover_in_count, updated_at
                    FROM veronica_cp_offering_telemetry_snapshots
                    ORDER BY offering_id ASC
                    """
                )
            out: Dict[str, dict] = {}
            for r in rows:
                try:
                    parsed = json.loads(str(r['samples_json']))
                    samples = [max(1, int(x)) for x in parsed if not isinstance(x, bool)] if isinstance(parsed, list) else []
                except Exception:
                    samples = []
                oid = str(r['offering_id'])
                out[oid] = _format_offering_telemetry_snapshot(
                    offering_id=oid,
                    provider_id=str(r['provider_id']),
                    model_id=str(r['model_id']),
                    samples=samples,
                    success_count=int(r['success_count']),
                    failure_count=int(r['failure_count']),
                    failover_in_count=int(r['failover_in_count']),
                    updated_at=str(r['updated_at']),
                )
            return out

        self._require_open()
        return self._run(_op())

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

__all__ = ('_validate_postgres_dsn', 'PostgresControlPlaneStore')
