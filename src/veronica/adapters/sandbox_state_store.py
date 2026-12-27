"""Dual-backend Sandbox Governance State Store (SQLite WAL + optional PostgreSQL 18 via lazy asyncpg).

Implements the four-layer identity & governance state model defined in `docs/SANDBOX_PROVIDERS.zh-CN.md`:
  1. `sandbox_connections`: Connection lifecycle (`draft -> active -> draining -> disabled -> archived`),
     CAS versioning, config-change qualification reset, and monotonic revision-bound health snapshots.
  2. `sandbox_bindings`: Atomic per-session workspace binding CAS (`allocation_gen`, monotonic `fencing_token`),
     preventing concurrent duplicate allocations and silent recreation after `workspace_lost`.
  3. `sandbox_operations`: Durable operation intent ledger (`(tenant_id, session_id, request_ref)` unique),
     binding-serialized freeze check over all unresolved in-flight/unknown operations, conditional outcome
     updates (never overwriting `outcome_unknown` or terminal states), and governed reconciliation.
  4. `sandbox_resource_handles`: Veronica-owned opaque local handles (`sbh_...`) isolating remote IDs across
     providers/generations, strictly forbidding `ON CONFLICT DO UPDATE` ownership hijack.
  5. `sandbox_cleanup_obligations`: BP04 dual-BP03-authorization cleanup obligations with business-level
     dedup key, single-dispatch CAS, terminal-state protection, and strict physical-deletion evidence
     (HTTP 202 / 404 / timeout NEVER mark `completed`).

Zero mandatory third-party dependencies (`asyncpg` imported lazily only when PostgreSQL backend is constructed).
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from typing import Any, Dict, Iterator, List, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable

from veronica.adapters.postgres_runtime import (
    PostgresPoolHandle,
    get_postgres_runtime_loop,
)

from veronica.adapters.sandbox_egress_boundary import validate_logical_secret_id
from veronica.sandbox_contract import (
    VALID_BINDING_STATES,
    VALID_CLEANUP_STATUSES,
    VALID_CONNECTION_STATES,
    VALID_EXECUTION_GUARANTEES,
    VALID_HEALTH_STATES,
    VALID_OPERATION_STATUSES,
    evaluate_sandbox_admission,
    resolve_capability_ref,
)
from veronica.sandbox_interaction import CURRENT_SCHEMA_VERSION, SandboxInteractionPolicy


VALID_ADAPTER_KINDS = frozenset(('legacy_composable', 'shell_echo_provider', 'neutral_http'))
_VALID_CONN_TRANSITIONS: Mapping[str, frozenset[str]] = {
    'draft': frozenset(('active', 'disabled', 'archived')),
    'active': frozenset(('draining', 'disabled')),
    'draining': frozenset(('active', 'disabled', 'archived')),
    'disabled': frozenset(('active', 'archived')),
    'archived': frozenset(),
}
# P0-02: Strict forward-only transition matrix for ordinary outcome recording.
# Terminal states and `outcome_unknown` can NEVER be overwritten by ordinary outcome updates.
_VALID_OP_TRANSITIONS: Mapping[str, frozenset[str]] = {
    'pending': frozenset(('accepted', 'running', 'completed', 'failed', 'cancelled', 'outcome_unknown')),
    'accepted': frozenset(('running', 'completed', 'failed', 'cancelled', 'outcome_unknown')),
    'running': frozenset(('completed', 'failed', 'cancelled', 'outcome_unknown')),
}
_FREEZING_OP_STATUSES = frozenset(('pending', 'accepted', 'running', 'outcome_unknown'))


class SandboxStateConflictError(RuntimeError):
    """Raised on CAS version mismatch, ownership conflict, or illegal state transition."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}: {detail}' if detail else code)


class SandboxOperationFrozenError(RuntimeError):
    """Raised when an unresolved/unknown operation freezes conflicting mutations on a binding scope."""

    def __init__(self, code: str, *, blocking_operation_id: str, detail: str = '') -> None:
        self.code = code
        self.blocking_operation_id = blocking_operation_id
        self.detail = detail
        super().__init__(f'{code} (blocking={blocking_operation_id}): {detail}' if detail else f'{code}:{blocking_operation_id}')


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def _validate_profiles(profiles: Sequence[str]) -> Tuple[str, ...]:
    out: List[str] = []
    for item in profiles:
        ref = resolve_capability_ref(item).canonical_ref
        if ref not in out:
            out.append(ref)
    return tuple(out)


def _evaluate_cleanup_status(
    *,
    verified_deleted: bool,
    http_status: Optional[int],
    deletion_receipt_id: str,
) -> str:
    """DR-09 / P0-03: HTTP 202 (accepted), 404, timeout, or missing receipt NEVER mark `completed`."""
    if verified_deleted and http_status in (200, 204) and bool(deletion_receipt_id.strip()):
        return 'completed'
    if http_status in (None, 202, 404) or not verified_deleted or not deletion_receipt_id.strip():
        return 'reconciling'
    return 'quarantined'


@runtime_checkable
class SandboxStateStorePort(Protocol):
    """Backend-neutral persistence port for Sandbox governance metadata (SQLite / PostgreSQL 18)."""

    def upsert_connection(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        adapter_kind: str,
        endpoint_url: str,
        service_identity: str,
        logical_secret_id: Optional[str],
        egress_scope: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        approved_profiles: Sequence[str],
        expected_version: Optional[int] = None,
        state: str = 'draft',
        max_connections: Optional[int] = None,
    ) -> Dict[str, Any]: ...

    def transition_connection_state(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        new_state: str,
        expected_version: int,
        formal_admitted: bool = False,
        tenant_explicit_grant: bool = False,
    ) -> Dict[str, Any]: ...

    def record_connection_health_snapshot(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        health_status: str,
        health_error: str = '',
        checked_at: Optional[float] = None,
        expected_version: Optional[int] = None,
    ) -> Dict[str, Any]: ...

    def get_connection(self, *, tenant_id: str, connection_id: str) -> Optional[Dict[str, Any]]: ...

    def list_connections(self, *, tenant_id: str, include_archived: bool = False) -> List[Dict[str, Any]]: ...

    def claim_or_get_binding(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Tuple[Dict[str, Any], bool]: ...

    def get_binding(self, *, tenant_id: str, session_id: str) -> Optional[Dict[str, Any]]: ...

    def update_binding_state(
        self,
        *,
        tenant_id: str,
        session_id: str,
        new_state: str,
        expected_allocation_gen: int,
        remote_workspace_id: Optional[str] = None,
    ) -> Dict[str, Any]: ...

    def rebind_after_reset(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Dict[str, Any]: ...

    def begin_operation_intent(
        self,
        *,
        tenant_id: str,
        session_id: str,
        request_ref: str,
        binding_id: str,
        allocation_gen: int,
        fencing_token: int,
        operation_kind: str,
        args_digest: str,
    ) -> Tuple[Dict[str, Any], bool]: ...

    def record_operation_outcome(
        self,
        *,
        operation_id: str,
        status: str,
        remote_operation_id: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
        error_code: str = '',
    ) -> Dict[str, Any]: ...

    def reconcile_operation(
        self,
        *,
        operation_id: str,
        reconciled_by: str,
        observed_status: str,
        note: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]: ...

    def list_operations(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]: ...

    def register_resource_handle(
        self,
        *,
        tenant_id: str,
        session_id: str,
        provider_id: str,
        binding_rev: int,
        allocation_gen: int,
        resource_kind: str,
        remote_id: str,
    ) -> Dict[str, Any]: ...

    def get_resource_handle(self, *, handle_id: str) -> Optional[Dict[str, Any]]: ...

    def list_resource_handles(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]: ...

    def create_cleanup_obligation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        binding_id: str,
        allocation_gen: int,
        cleanup_binding_id: str,
        authorization_ref: str,
        resource_handles: Sequence[str],
    ) -> Dict[str, Any]: ...

    def claim_cleanup_dispatch(self, *, obligation_id: str) -> Dict[str, Any]: ...

    def mark_cleanup_outcome(
        self,
        *,
        obligation_id: str,
        verified_deleted: bool,
        http_status: Optional[int],
        deletion_receipt_id: str = '',
        error_code: str = '',
    ) -> Dict[str, Any]: ...

    def list_cleanup_obligations(self, *, tenant_id: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]: ...

    def get_interaction_policy(self, *, tenant_id: str, scope_key: str) -> Optional[Dict[str, Any]]: ...

    def upsert_interaction_policy(
        self,
        *,
        tenant_id: str,
        scope_key: str,
        policy: Optional[Mapping[str, Any]],
        expected_version: Optional[int] = None,
        inherited: bool = False,
        updated_by: str = '',
        reason: str = '',
    ) -> Dict[str, Any]: ...

    def close(self) -> None: ...


# ── SQLite WAL Schema ───────────────────────────────────────────────────────

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS sandbox_connections (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    config_revision INTEGER NOT NULL DEFAULT 1,
    adapter_kind TEXT NOT NULL,
    endpoint_url TEXT NOT NULL,
    service_identity TEXT NOT NULL,
    logical_secret_id TEXT,
    egress_scope TEXT NOT NULL,
    guarantee_tier TEXT NOT NULL,
    endpoint_fencing_proven INTEGER NOT NULL DEFAULT 0,
    formal_admitted INTEGER NOT NULL DEFAULT 0,
    tenant_explicit_grant INTEGER NOT NULL DEFAULT 0,
    approved_profiles_json TEXT NOT NULL,
    state TEXT NOT NULL,
    health_status TEXT NOT NULL DEFAULT 'unknown',
    health_checked_at REAL,
    health_error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, connection_id)
);

CREATE TABLE IF NOT EXISTS sandbox_bindings (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    binding_id TEXT NOT NULL UNIQUE,
    connection_id TEXT NOT NULL,
    connection_revision INTEGER NOT NULL,
    adapter_kind TEXT NOT NULL,
    approved_profiles_json TEXT NOT NULL,
    network_policy_ref TEXT NOT NULL,
    guarantee_tier TEXT NOT NULL,
    endpoint_fencing_proven INTEGER NOT NULL DEFAULT 0,
    state TEXT NOT NULL,
    allocation_gen INTEGER NOT NULL DEFAULT 1,
    fencing_token INTEGER NOT NULL DEFAULT 1,
    remote_workspace_id TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);

CREATE TABLE IF NOT EXISTS sandbox_operations (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    request_ref TEXT NOT NULL,
    binding_id TEXT NOT NULL,
    allocation_gen INTEGER NOT NULL,
    fencing_token INTEGER NOT NULL,
    operation_kind TEXT NOT NULL,
    args_digest TEXT NOT NULL,
    status TEXT NOT NULL,
    remote_operation_id TEXT NOT NULL DEFAULT '',
    result_json TEXT NOT NULL DEFAULT '',
    error_code TEXT NOT NULL DEFAULT '',
    reconciled_by TEXT NOT NULL DEFAULT '',
    reconciliation_note TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (tenant_id, session_id, request_ref)
);

CREATE INDEX IF NOT EXISTS idx_sandbox_ops_freeze
    ON sandbox_operations (tenant_id, session_id, binding_id, allocation_gen, status);

CREATE TABLE IF NOT EXISTS sandbox_resource_handles (
    handle_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    binding_rev INTEGER NOT NULL,
    allocation_gen INTEGER NOT NULL,
    resource_kind TEXT NOT NULL,
    remote_id TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (provider_id, binding_rev, allocation_gen, resource_kind, remote_id)
);

CREATE TABLE IF NOT EXISTS sandbox_cleanup_obligations (
    obligation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    binding_id TEXT NOT NULL,
    allocation_gen INTEGER NOT NULL,
    cleanup_binding_id TEXT NOT NULL,
    authorization_ref TEXT NOT NULL,
    resource_handles_json TEXT NOT NULL,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_http_status INTEGER,
    deletion_receipt_id TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (tenant_id, session_id, binding_id, allocation_gen, cleanup_binding_id, authorization_ref)
);

CREATE TABLE IF NOT EXISTS sandbox_interaction_policies (
    tenant_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    schema_version INTEGER NOT NULL DEFAULT 1,
    inherited INTEGER NOT NULL DEFAULT 0,
    policy_json TEXT NOT NULL,
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at REAL NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (tenant_id, scope_key)
);

CREATE TABLE IF NOT EXISTS sandbox_slot_grants (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    grant_id TEXT NOT NULL,
    agent_grant_id TEXT NOT NULL DEFAULT '',
    slot TEXT NOT NULL DEFAULT '',
    access_mode TEXT NOT NULL DEFAULT 'view',
    auth_generation INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'active',
    expires_at REAL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, session_id, grant_id)
);

CREATE INDEX IF NOT EXISTS idx_sandbox_slot_grants_agent
    ON sandbox_slot_grants (tenant_id, agent_grant_id, status);

CREATE TABLE IF NOT EXISTS sandbox_ctk_evidence (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version INTEGER NOT NULL,
    evidence_json TEXT NOT NULL,
    verified_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_formal_admissions (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version INTEGER NOT NULL,
    admission_json TEXT NOT NULL,
    admitted_by TEXT NOT NULL DEFAULT '',
    admitted_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_explicit_grants (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version INTEGER NOT NULL,
    granted_by TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    granted_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_grant_compensations (
    compensation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    agent_grant_id TEXT NOT NULL,
    target_kind TEXT NOT NULL,
    target_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 1,
    last_error TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
"""


# ── PostgreSQL 18 DDL Parity Schema ─────────────────────────────────────────

POSTGRES_SANDBOX_STATE_DDL = """
CREATE TABLE IF NOT EXISTS sandbox_connections (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    version BIGINT NOT NULL DEFAULT 1,
    config_revision BIGINT NOT NULL DEFAULT 1,
    adapter_kind TEXT NOT NULL,
    endpoint_url TEXT NOT NULL,
    service_identity TEXT NOT NULL,
    logical_secret_id TEXT,
    egress_scope TEXT NOT NULL,
    guarantee_tier TEXT NOT NULL,
    endpoint_fencing_proven BOOLEAN NOT NULL DEFAULT FALSE,
    formal_admitted BOOLEAN NOT NULL DEFAULT FALSE,
    tenant_explicit_grant BOOLEAN NOT NULL DEFAULT FALSE,
    approved_profiles_json JSONB NOT NULL,
    state TEXT NOT NULL,
    health_status TEXT NOT NULL DEFAULT 'unknown',
    health_checked_at DOUBLE PRECISION,
    health_error TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, connection_id)
);

ALTER TABLE sandbox_connections ADD COLUMN IF NOT EXISTS config_revision BIGINT NOT NULL DEFAULT 1;
ALTER TABLE sandbox_connections ADD COLUMN IF NOT EXISTS formal_admitted BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE sandbox_connections ADD COLUMN IF NOT EXISTS tenant_explicit_grant BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS sandbox_bindings (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    binding_id TEXT NOT NULL UNIQUE,
    connection_id TEXT NOT NULL,
    connection_revision BIGINT NOT NULL,
    adapter_kind TEXT NOT NULL,
    approved_profiles_json JSONB NOT NULL,
    network_policy_ref TEXT NOT NULL,
    guarantee_tier TEXT NOT NULL,
    endpoint_fencing_proven BOOLEAN NOT NULL DEFAULT FALSE,
    state TEXT NOT NULL,
    allocation_gen BIGINT NOT NULL DEFAULT 1,
    fencing_token BIGINT NOT NULL DEFAULT 1,
    remote_workspace_id TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);

CREATE TABLE IF NOT EXISTS sandbox_operations (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    request_ref TEXT NOT NULL,
    binding_id TEXT NOT NULL,
    allocation_gen BIGINT NOT NULL,
    fencing_token BIGINT NOT NULL,
    operation_kind TEXT NOT NULL,
    args_digest TEXT NOT NULL,
    status TEXT NOT NULL,
    remote_operation_id TEXT NOT NULL DEFAULT '',
    result_json TEXT NOT NULL DEFAULT '',
    error_code TEXT NOT NULL DEFAULT '',
    reconciled_by TEXT NOT NULL DEFAULT '',
    reconciliation_note TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    UNIQUE (tenant_id, session_id, request_ref)
);

CREATE INDEX IF NOT EXISTS idx_sandbox_ops_freeze
    ON sandbox_operations (tenant_id, session_id, binding_id, allocation_gen, status);

CREATE TABLE IF NOT EXISTS sandbox_resource_handles (
    handle_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    binding_rev BIGINT NOT NULL,
    allocation_gen BIGINT NOT NULL,
    resource_kind TEXT NOT NULL,
    remote_id TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    UNIQUE (provider_id, binding_rev, allocation_gen, resource_kind, remote_id)
);

CREATE TABLE IF NOT EXISTS sandbox_cleanup_obligations (
    obligation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    binding_id TEXT NOT NULL,
    allocation_gen BIGINT NOT NULL,
    cleanup_binding_id TEXT NOT NULL,
    authorization_ref TEXT NOT NULL,
    resource_handles_json JSONB NOT NULL,
    status TEXT NOT NULL,
    attempts BIGINT NOT NULL DEFAULT 0,
    last_http_status INTEGER,
    deletion_receipt_id TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    UNIQUE (tenant_id, session_id, binding_id, allocation_gen, cleanup_binding_id, authorization_ref)
);

CREATE TABLE IF NOT EXISTS sandbox_interaction_policies (
    tenant_id TEXT NOT NULL,
    scope_key TEXT NOT NULL,
    version BIGINT NOT NULL DEFAULT 1,
    schema_version INTEGER NOT NULL DEFAULT 1,
    inherited BOOLEAN NOT NULL DEFAULT FALSE,
    policy_json JSONB NOT NULL,
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at DOUBLE PRECISION NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (tenant_id, scope_key)
);

CREATE TABLE IF NOT EXISTS sandbox_slot_grants (
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    grant_id TEXT NOT NULL,
    agent_grant_id TEXT NOT NULL DEFAULT '',
    slot TEXT NOT NULL DEFAULT '',
    access_mode TEXT NOT NULL DEFAULT 'view',
    auth_generation BIGINT NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'active',
    expires_at DOUBLE PRECISION,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, session_id, grant_id)
);

CREATE INDEX IF NOT EXISTS idx_pg_sandbox_slot_grants_agent
    ON sandbox_slot_grants (tenant_id, agent_grant_id, status);

CREATE TABLE IF NOT EXISTS sandbox_ctk_evidence (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version BIGINT NOT NULL,
    evidence_json JSONB NOT NULL,
    verified_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_formal_admissions (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version BIGINT NOT NULL,
    admission_json JSONB NOT NULL,
    admitted_by TEXT NOT NULL DEFAULT '',
    admitted_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_explicit_grants (
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    config_version BIGINT NOT NULL,
    granted_by TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    granted_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, connection_id, config_version)
);

CREATE TABLE IF NOT EXISTS sandbox_grant_compensations (
    compensation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    agent_grant_id TEXT NOT NULL,
    target_kind TEXT NOT NULL,
    target_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts BIGINT NOT NULL DEFAULT 1,
    last_error TEXT NOT NULL DEFAULT '',
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);
"""

MAX_ACTIVE_SLOT_GRANTS_PER_SESSION = 32


def _row_to_interaction_policy(row: Mapping[str, Any]) -> Dict[str, Any]:
    raw_policy = row['policy_json']
    policy_obj = json.loads(raw_policy) if isinstance(raw_policy, str) else dict(raw_policy or {})
    inherited = bool(row['inherited'])
    sv = int(row['schema_version'])
    return {
        'tenant_id': str(row['tenant_id']),
        'scope_key': str(row['scope_key']),
        'version': int(row['version']),
        'schema_version': sv,
        'inherited': inherited,
        'policy': None if inherited else policy_obj,
        'updated_by': str(row['updated_by'] or ''),
        'updated_at': float(row['updated_at']),
        'reason': str(row['reason'] or ''),
    }


def _row_to_connection(row: Mapping[str, Any]) -> Dict[str, Any]:
    raw_profiles = row['approved_profiles_json']
    profiles = json.loads(raw_profiles) if isinstance(raw_profiles, str) else list(raw_profiles)
    row_keys = set(row.keys())
    cfg_rev = int(row['config_revision']) if 'config_revision' in row_keys and row['config_revision'] is not None else int(row['version'])
    return {
        'tenant_id': str(row['tenant_id']),
        'connection_id': str(row['connection_id']),
        'version': int(row['version']),
        'config_revision': cfg_rev,
        'adapter_kind': str(row['adapter_kind']),
        'endpoint_url': str(row['endpoint_url']),
        'service_identity': str(row['service_identity']),
        'logical_secret_id': row['logical_secret_id'],
        'egress_scope': str(row['egress_scope']),
        'guarantee_tier': str(row['guarantee_tier']),
        'endpoint_fencing_proven': bool(row['endpoint_fencing_proven']),
        'formal_admitted': bool(row['formal_admitted']) if 'formal_admitted' in row_keys else False,
        'tenant_explicit_grant': bool(row['tenant_explicit_grant']) if 'tenant_explicit_grant' in row_keys else False,
        'approved_profiles': list(profiles),
        'state': str(row['state']),
        'health_status': str(row['health_status']),
        'health_checked_at': row['health_checked_at'],
        'health_error': str(row['health_error'] or ''),
        'created_at': float(row['created_at']),
        'updated_at': float(row['updated_at']),
    }


def _row_to_binding(row: Mapping[str, Any]) -> Dict[str, Any]:
    raw_profiles = row['approved_profiles_json']
    profiles = json.loads(raw_profiles) if isinstance(raw_profiles, str) else list(raw_profiles)
    return {
        'tenant_id': str(row['tenant_id']),
        'session_id': str(row['session_id']),
        'binding_id': str(row['binding_id']),
        'connection_id': str(row['connection_id']),
        'connection_revision': int(row['connection_revision']),
        'adapter_kind': str(row['adapter_kind']),
        'approved_profiles': list(profiles),
        'network_policy_ref': str(row['network_policy_ref']),
        'guarantee_tier': str(row['guarantee_tier']),
        'endpoint_fencing_proven': bool(row['endpoint_fencing_proven']),
        'state': str(row['state']),
        'allocation_gen': int(row['allocation_gen']),
        'fencing_token': int(row['fencing_token']),
        'remote_workspace_id': str(row['remote_workspace_id'] or ''),
        'created_at': float(row['created_at']),
        'updated_at': float(row['updated_at']),
    }


def _row_to_operation(row: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        'operation_id': str(row['operation_id']),
        'tenant_id': str(row['tenant_id']),
        'session_id': str(row['session_id']),
        'request_ref': str(row['request_ref']),
        'binding_id': str(row['binding_id']),
        'allocation_gen': int(row['allocation_gen']),
        'fencing_token': int(row['fencing_token']),
        'operation_kind': str(row['operation_kind']),
        'args_digest': str(row['args_digest']),
        'status': str(row['status']),
        'remote_operation_id': str(row['remote_operation_id'] or ''),
        'result_json': str(row['result_json'] or ''),
        'error_code': str(row['error_code'] or ''),
        'reconciled_by': str(row['reconciled_by'] or ''),
        'reconciliation_note': str(row['reconciliation_note'] or ''),
        'created_at': float(row['created_at']),
        'updated_at': float(row['updated_at']),
    }


def _row_to_handle(row: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        'handle_id': str(row['handle_id']),
        'tenant_id': str(row['tenant_id']),
        'session_id': str(row['session_id']),
        'provider_id': str(row['provider_id']),
        'binding_rev': int(row['binding_rev']),
        'allocation_gen': int(row['allocation_gen']),
        'resource_kind': str(row['resource_kind']),
        'remote_id': str(row['remote_id']),
        'state': str(row['state']),
        'created_at': float(row['created_at']),
        'updated_at': float(row['updated_at']),
    }


def _row_to_cleanup(row: Mapping[str, Any]) -> Dict[str, Any]:
    raw_handles = row['resource_handles_json']
    handles = json.loads(raw_handles) if isinstance(raw_handles, str) else list(raw_handles)
    return {
        'obligation_id': str(row['obligation_id']),
        'tenant_id': str(row['tenant_id']),
        'session_id': str(row['session_id']),
        'binding_id': str(row['binding_id']),
        'allocation_gen': int(row['allocation_gen']),
        'cleanup_binding_id': str(row['cleanup_binding_id']),
        'authorization_ref': str(row['authorization_ref']),
        'resource_handles': list(handles),
        'status': str(row['status']),
        'attempts': int(row['attempts']),
        'last_http_status': row['last_http_status'],
        'deletion_receipt_id': str(row['deletion_receipt_id'] or ''),
        'last_error': str(row['last_error'] or ''),
        'created_at': float(row['created_at']),
        'updated_at': float(row['updated_at']),
    }


# ── SQLite WAL Implementation (Single-Node Zero-Dependency Backend) ─────────

class SqliteSandboxStateStore:
    """Thread-safe SQLite WAL implementation of `SandboxStateStorePort` with explicit rollback & strict CAS."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute('PRAGMA journal_mode = WAL')
            self._conn.execute('PRAGMA synchronous = NORMAL')
            self._conn.execute('PRAGMA foreign_keys = ON')
            self._conn.execute('PRAGMA secure_delete = ON')
            self._conn.execute('PRAGMA busy_timeout = 5000')
            self._conn.executescript(_SQLITE_SCHEMA)
            cols = {str(r['name']) for r in self._conn.execute('PRAGMA table_info(sandbox_connections)').fetchall()}
            if 'config_revision' not in cols:
                self._conn.execute('ALTER TABLE sandbox_connections ADD COLUMN config_revision INTEGER NOT NULL DEFAULT 1')
                self._conn.execute('UPDATE sandbox_connections SET config_revision = version')
            if 'formal_admitted' not in cols:
                self._conn.execute('ALTER TABLE sandbox_connections ADD COLUMN formal_admitted INTEGER NOT NULL DEFAULT 0')
            if 'tenant_explicit_grant' not in cols:
                self._conn.execute('ALTER TABLE sandbox_connections ADD COLUMN tenant_explicit_grant INTEGER NOT NULL DEFAULT 0')

    @contextlib.contextmanager
    def _write_tx(self) -> Iterator[None]:
        """Serialize writers across threads/connections via `BEGIN IMMEDIATE` and always rollback on failure."""
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                yield
                self._conn.execute('COMMIT')
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute('ROLLBACK')
                raise

    def close(self) -> None:
        with self._lock:
            if self._conn.in_transaction:
                self._conn.execute('ROLLBACK')
            self._conn.close()

    def upsert_connection(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        adapter_kind: str,
        endpoint_url: str,
        service_identity: str,
        logical_secret_id: Optional[str],
        egress_scope: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        approved_profiles: Sequence[str],
        expected_version: Optional[int] = None,
        state: str = 'draft',
        max_connections: Optional[int] = None,
    ) -> Dict[str, Any]:
        if adapter_kind not in VALID_ADAPTER_KINDS:
            raise ValueError(f'sandbox-invalid-adapter-kind:{adapter_kind}')
        if guarantee_tier not in VALID_EXECUTION_GUARANTEES:
            raise ValueError(f'sandbox-invalid-guarantee-tier:{guarantee_tier}')
        # P1-04: New connections MUST start in `draft`; activation only happens through admission gate.
        if state != 'draft':
            raise ValueError('sandbox-connection-must-start-in-draft')
        clean_secret = validate_logical_secret_id(logical_secret_id) if logical_secret_id is not None else None
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            if existing is None:
                if expected_version is not None and expected_version != 0:
                    raise SandboxStateConflictError(
                        'sandbox-connection-version-mismatch', f'expected={expected_version} actual=0'
                    )
                if max_connections is not None:
                    cnt_row = self._conn.execute(
                        "SELECT COUNT(*) AS cnt FROM sandbox_connections WHERE tenant_id = ? AND state != 'archived'",
                        (tenant_id,),
                    ).fetchone()
                    if int(cnt_row['cnt']) >= max_connections:
                        raise PermissionError('capability-entitlement-denied:max_sandbox_connections')
                self._conn.execute(
                    """
                    INSERT INTO sandbox_connections (
                        tenant_id, connection_id, version, config_revision, adapter_kind, endpoint_url,
                        service_identity, logical_secret_id, egress_scope, guarantee_tier,
                        endpoint_fencing_proven, formal_admitted, tenant_explicit_grant,
                        approved_profiles_json, state,
                        health_status, health_checked_at, health_error, created_at, updated_at
                    ) VALUES (?, ?, 1, 1, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, 'draft', 'unknown', NULL, '', ?, ?)
                    """,
                    (
                        tenant_id, connection_id, adapter_kind, endpoint_url,
                        service_identity, clean_secret, egress_scope, guarantee_tier,
                        1 if endpoint_fencing_proven else 0, _canonical_json(list(norm_profiles)),
                        now, now,
                    ),
                )
            else:
                cur_ver = int(existing['version'])
                if expected_version is not None and cur_ver != expected_version:
                    raise SandboxStateConflictError(
                        'sandbox-connection-version-mismatch', f'expected={expected_version} actual={cur_ver}'
                    )
                if str(existing['state']) == 'archived':
                    raise SandboxStateConflictError('sandbox-connection-archived')
                # P1-04 & P1-06: Modifying connection configuration increments config_revision and resets admission/health!
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_connections
                    SET version = version + 1,
                        config_revision = config_revision + 1,
                        adapter_kind = ?,
                        endpoint_url = ?,
                        service_identity = ?,
                        logical_secret_id = ?,
                        egress_scope = ?,
                        guarantee_tier = ?,
                        endpoint_fencing_proven = ?,
                        formal_admitted = 0,
                        tenant_explicit_grant = 0,
                        approved_profiles_json = ?,
                        state = 'draft',
                        health_status = 'unknown',
                        health_checked_at = NULL,
                        health_error = '',
                        updated_at = ?
                    WHERE tenant_id = ? AND connection_id = ? AND version = ?
                    """,
                    (
                        adapter_kind, endpoint_url, service_identity, clean_secret,
                        egress_scope, guarantee_tier, 1 if endpoint_fencing_proven else 0,
                        _canonical_json(list(norm_profiles)), now,
                        tenant_id, connection_id, cur_ver,
                    ),
                )
                if cur.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-connection-version-mismatch')
            row = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            return _row_to_connection(row)

    def transition_connection_state(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        new_state: str,
        expected_version: int,
        formal_admitted: bool = False,
        tenant_explicit_grant: bool = False,
    ) -> Dict[str, Any]:
        if new_state not in VALID_CONNECTION_STATES:
            raise ValueError(f'sandbox-invalid-connection-state:{new_state}')
        if type(formal_admitted) is not bool:
            raise ValueError('sandbox-connection-invalid-formal-admitted')
        if type(tenant_explicit_grant) is not bool:
            raise ValueError('sandbox-connection-invalid-tenant-explicit-grant')
        with self._write_tx():
            row = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            if row is None:
                raise KeyError(f'sandbox-connection-not-found:{connection_id}')
            cur_ver = int(row['version'])
            if cur_ver != expected_version:
                raise SandboxStateConflictError(
                    'sandbox-connection-version-mismatch', f'expected={expected_version} actual={cur_ver}'
                )
            cur_state = str(row['state'])
            if new_state not in _VALID_CONN_TRANSITIONS.get(cur_state, frozenset()):
                raise SandboxStateConflictError(
                    'sandbox-connection-illegal-transition', f'{cur_state}->{new_state}'
                )
            next_formal = int(row['formal_admitted'])
            next_grant = int(row['tenant_explicit_grant'])
            if new_state == 'active':
                admission = evaluate_sandbox_admission(
                    guarantee_tier=str(row['guarantee_tier']),
                    endpoint_fencing_proven=bool(row['endpoint_fencing_proven']),
                    formal_admitted=formal_admitted,
                    tenant_explicit_grant=tenant_explicit_grant,
                    adapter_kind=str(row['adapter_kind']),
                )
                if not admission.business_execution_allowed:
                    raise PermissionError(f'sandbox-connection-admission-denied:{admission.reason}')
                next_formal = 1 if formal_admitted else 0
                next_grant = 1 if tenant_explicit_grant else 0
            elif new_state in ('draft', 'archived'):
                next_formal = 0
                next_grant = 0
            now = time.time()
            cur = self._conn.execute(
                """
                UPDATE sandbox_connections
                SET state = ?, version = version + 1, formal_admitted = ?, tenant_explicit_grant = ?, updated_at = ?
                WHERE tenant_id = ? AND connection_id = ? AND version = ?
                """,
                (new_state, next_formal, next_grant, now, tenant_id, connection_id, cur_ver),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-connection-version-mismatch')
            updated = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            return _row_to_connection(updated)

    def record_connection_health_snapshot(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        health_status: str,
        health_error: str = '',
        checked_at: Optional[float] = None,
        expected_version: Optional[int] = None,
    ) -> Dict[str, Any]:
        if health_status not in VALID_HEALTH_STATES:
            raise ValueError(f'sandbox-invalid-health-status:{health_status}')
        ts = time.time() if checked_at is None else float(checked_at)
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT version, health_checked_at FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-connection-not-found:{connection_id}')
            if expected_version is not None and int(existing['version']) != expected_version:
                raise SandboxStateConflictError('sandbox-health-snapshot-version-mismatch')
            prev_ts = existing['health_checked_at']
            if prev_ts is not None and float(prev_ts) > ts:
                raise SandboxStateConflictError('sandbox-health-snapshot-stale')
            cur = self._conn.execute(
                """
                UPDATE sandbox_connections
                SET health_status = ?, health_checked_at = ?, health_error = ?, updated_at = ?
                WHERE tenant_id = ? AND connection_id = ?
                  AND (health_checked_at IS NULL OR health_checked_at <= ?)
                  AND (? IS NULL OR version = ?)
                """,
                (
                    health_status, ts, str(health_error or '')[:256], ts,
                    tenant_id, connection_id, ts, expected_version, expected_version,
                ),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-health-snapshot-stale')
            row = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            return _row_to_connection(row)

    def get_connection(self, *, tenant_id: str, connection_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            return _row_to_connection(row) if row is not None else None

    def list_connections(self, *, tenant_id: str, include_archived: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            if include_archived:
                rows = self._conn.execute(
                    'SELECT * FROM sandbox_connections WHERE tenant_id = ? ORDER BY connection_id',
                    (tenant_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM sandbox_connections WHERE tenant_id = ? AND state != 'archived' ORDER BY connection_id",
                    (tenant_id,),
                ).fetchall()
            return [_row_to_connection(r) for r in rows]

    def claim_or_get_binding(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Tuple[Dict[str, Any], bool]:
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()
        binding_id = f'sbb_{secrets.token_hex(12)}'
        with self._write_tx():
            cur = self._conn.execute(
                """
                INSERT OR IGNORE INTO sandbox_bindings (
                    tenant_id, session_id, binding_id, connection_id, connection_revision,
                    adapter_kind, approved_profiles_json, network_policy_ref, guarantee_tier,
                    endpoint_fencing_proven, state, allocation_gen, fencing_token,
                    remote_workspace_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'allocating', 1, 1, ?, ?, ?)
                """,
                (
                    tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                    adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                    guarantee_tier, 1 if endpoint_fencing_proven else 0,
                    str(remote_workspace_id or ''), now, now,
                ),
            )
            claimed = cur.rowcount == 1
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row), claimed

    def get_binding(self, *, tenant_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row) if row is not None else None

    def update_binding_state(
        self,
        *,
        tenant_id: str,
        session_id: str,
        new_state: str,
        expected_allocation_gen: int,
        remote_workspace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if new_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{new_state}')
        now = time.time()
        with self._write_tx():
            if remote_workspace_id is not None:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET state = ?, remote_workspace_id = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?
                    """,
                    (new_state, remote_workspace_id, now, tenant_id, session_id, int(expected_allocation_gen)),
                )
            else:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET state = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?
                    """,
                    (new_state, now, tenant_id, session_id, int(expected_allocation_gen)),
                )
            if cur.rowcount != 1:
                raise SandboxStateConflictError(
                    'sandbox-binding-generation-mismatch', f'expected_gen={expected_allocation_gen}'
                )
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def rebind_after_reset(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if existing is None:
                binding_id = f'sbb_{secrets.token_hex(12)}'
                self._conn.execute(
                    """
                    INSERT INTO sandbox_bindings (
                        tenant_id, session_id, binding_id, connection_id, connection_revision,
                        adapter_kind, approved_profiles_json, network_policy_ref, guarantee_tier,
                        endpoint_fencing_proven, state, allocation_gen, fencing_token,
                        remote_workspace_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'allocating', 1, 1, ?, ?, ?)
                    """,
                    (
                        tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                        adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, 1 if endpoint_fencing_proven else 0,
                        str(remote_workspace_id or ''), now, now,
                    ),
                )
            else:
                cur_gen = int(existing['allocation_gen'])
                next_gen = cur_gen + 1
                next_fence = int(existing['fencing_token']) + 1
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET connection_id = ?,
                        connection_revision = ?,
                        adapter_kind = ?,
                        approved_profiles_json = ?,
                        network_policy_ref = ?,
                        guarantee_tier = ?,
                        endpoint_fencing_proven = ?,
                        state = 'allocating',
                        allocation_gen = ?,
                        fencing_token = ?,
                        remote_workspace_id = ?,
                        updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?
                    """,
                    (
                        connection_id, int(connection_revision), adapter_kind,
                        _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, 1 if endpoint_fencing_proven else 0,
                        next_gen, next_fence, str(remote_workspace_id or ''), now,
                        tenant_id, session_id, cur_gen,
                    ),
                )
                if cur.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def begin_operation_intent(
        self,
        *,
        tenant_id: str,
        session_id: str,
        request_ref: str,
        binding_id: str,
        allocation_gen: int,
        fencing_token: int,
        operation_kind: str,
        args_digest: str,
    ) -> Tuple[Dict[str, Any], bool]:
        if not request_ref or not args_digest:
            raise ValueError('sandbox-operation-missing-identity')
        now = time.time()
        with self._write_tx():
            # P1-05: Verify active binding exists and matches binding_id, allocation_gen, and monotonic fencing_token!
            binding_row = self._conn.execute(
                'SELECT binding_id, allocation_gen, fencing_token, state FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if (
                binding_row is None
                or str(binding_row['binding_id']) != binding_id
                or int(binding_row['allocation_gen']) != int(allocation_gen)
                or int(fencing_token) < int(binding_row['fencing_token'])
                or str(binding_row['state']) not in ('allocating', 'active')
            ):
                raise SandboxStateConflictError('sandbox-operation-binding-or-fencing-mismatch')

            existing = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE tenant_id = ? AND session_id = ? AND request_ref = ?',
                (tenant_id, session_id, request_ref),
            ).fetchone()
            if existing is not None:
                if (
                    str(existing['args_digest']) != args_digest
                    or str(existing['operation_kind']) != operation_kind
                    or str(existing['binding_id']) != binding_id
                    or int(existing['allocation_gen']) != int(allocation_gen)
                ):
                    raise SandboxStateConflictError('sandbox-operation-args-digest-conflict')
                return _row_to_operation(existing), False

            # P0-02 & DR-08: Any unresolved in-flight OR outcome_unknown op freezes conflicting mutations!
            frozen = self._conn.execute(
                """
                SELECT operation_id, status FROM sandbox_operations
                WHERE tenant_id = ? AND session_id = ? AND binding_id = ? AND allocation_gen = ?
                  AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                LIMIT 1
                """,
                (tenant_id, session_id, binding_id, int(allocation_gen)),
            ).fetchone()
            if frozen is not None:
                code = (
                    'sandbox-scope-frozen-outcome-unknown'
                    if str(frozen['status']) == 'outcome_unknown'
                    else 'sandbox-scope-frozen-inflight-operation'
                )
                raise SandboxOperationFrozenError(
                    code,
                    blocking_operation_id=str(frozen['operation_id']),
                    detail='governed reconciliation or completion required before issuing new operations',
                )

            op_id = f'sbop_{secrets.token_hex(12)}'
            try:
                self._conn.execute(
                    """
                    INSERT INTO sandbox_operations (
                        operation_id, tenant_id, session_id, request_ref, binding_id,
                        allocation_gen, fencing_token, operation_kind, args_digest,
                        status, remote_operation_id, result_json, error_code,
                        reconciled_by, reconciliation_note, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', '', '', '', '', '', ?, ?)
                    """,
                    (
                        op_id, tenant_id, session_id, request_ref, binding_id,
                        int(allocation_gen), int(fencing_token), operation_kind, args_digest,
                        now, now,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise SandboxStateConflictError('sandbox-operation-unique-conflict', str(exc)) from exc
            row = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (op_id,),
            ).fetchone()
            return _row_to_operation(row), True

    def record_operation_outcome(
        self,
        *,
        operation_id: str,
        status: str,
        remote_operation_id: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
        error_code: str = '',
    ) -> Dict[str, Any]:
        if status not in VALID_OPERATION_STATUSES:
            raise ValueError(f'sandbox-invalid-operation-status:{status}')
        now = time.time()
        res_json = _canonical_json(result_payload) if result_payload is not None else ''
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT status FROM sandbox_operations WHERE operation_id = ?',
                (operation_id,),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-operation-not-found:{operation_id}')
            # P0-02: Forward-only state transition — NEVER regress (e.g. running->pending) or overwrite outcome_unknown/terminal!
            cur_status = str(existing['status'])
            if status not in _VALID_OP_TRANSITIONS.get(cur_status, frozenset()):
                raise SandboxStateConflictError(
                    'sandbox-operation-illegal-transition', f'{cur_status}->{status}'
                )
            cur = self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = ?, remote_operation_id = ?, result_json = ?, error_code = ?, updated_at = ?
                WHERE operation_id = ? AND status = ?
                """,
                (status, str(remote_operation_id or ''), res_json, str(error_code or ''), now, operation_id, cur_status),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-operation-illegal-transition')
            row = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (operation_id,),
            ).fetchone()
            return _row_to_operation(row)

    def reconcile_operation(
        self,
        *,
        operation_id: str,
        reconciled_by: str,
        observed_status: str,
        note: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not reconciled_by or not reconciled_by.strip():
            raise ValueError('sandbox-reconcile-actor-required')
        if observed_status not in ('completed', 'failed', 'cancelled'):
            raise ValueError(f'sandbox-reconcile-invalid-observed-status:{observed_status}')
        now = time.time()
        res_json = _canonical_json(result_payload) if result_payload is not None else ''
        with self._write_tx():
            row = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (operation_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f'sandbox-operation-not-found:{operation_id}')
            # Allow governed reconciliation for both outcome_unknown and crash-orphaned pending/accepted/running ops
            if str(row['status']) not in _FREEZING_OP_STATUSES:
                raise SandboxStateConflictError(
                    'sandbox-operation-already-terminal', f'status={row["status"]}'
                )
            cur = self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = ?, result_json = ?, reconciled_by = ?, reconciliation_note = ?, updated_at = ?
                WHERE operation_id = ? AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                """,
                (observed_status, res_json, reconciled_by.strip(), str(note or '')[:512], now, operation_id),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-operation-already-terminal')
            updated = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (operation_id,),
            ).fetchone()
            return _row_to_operation(updated)

    def list_operations(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE tenant_id = ? AND session_id = ? ORDER BY created_at ASC',
                (tenant_id, session_id),
            ).fetchall()
            return [_row_to_operation(r) for r in rows]

    def register_resource_handle(
        self,
        *,
        tenant_id: str,
        session_id: str,
        provider_id: str,
        binding_rev: int,
        allocation_gen: int,
        resource_kind: str,
        remote_id: str,
    ) -> Dict[str, Any]:
        if not provider_id or not resource_kind or not remote_id:
            raise ValueError('sandbox-resource-handle-invalid-args')
        now = time.time()
        handle_id = f'sbh_{secrets.token_hex(12)}'
        with self._write_tx():
            existing = self._conn.execute(
                """
                SELECT * FROM sandbox_resource_handles
                WHERE provider_id = ? AND binding_rev = ? AND allocation_gen = ?
                  AND resource_kind = ? AND remote_id = ?
                """,
                (provider_id, int(binding_rev), int(allocation_gen), resource_kind, remote_id),
            ).fetchone()
            if existing is not None:
                if str(existing['tenant_id']) != tenant_id or str(existing['session_id']) != session_id:
                    raise PermissionError('sandbox-resource-handle-ownership-conflict')
                return _row_to_handle(existing)
            self._conn.execute(
                """
                INSERT INTO sandbox_resource_handles (
                    handle_id, tenant_id, session_id, provider_id, binding_rev,
                    allocation_gen, resource_kind, remote_id, state, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (
                    handle_id, tenant_id, session_id, provider_id, int(binding_rev),
                    int(allocation_gen), resource_kind, remote_id, now, now,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_resource_handles WHERE handle_id = ?',
                (handle_id,),
            ).fetchone()
            return _row_to_handle(row)

    def get_resource_handle(self, *, handle_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_resource_handles WHERE handle_id = ?',
                (handle_id,),
            ).fetchone()
            return _row_to_handle(row) if row is not None else None

    def list_resource_handles(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM sandbox_resource_handles WHERE tenant_id = ? AND session_id = ? ORDER BY created_at ASC',
                (tenant_id, session_id),
            ).fetchall()
            return [_row_to_handle(r) for r in rows]

    def create_cleanup_obligation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        binding_id: str,
        allocation_gen: int,
        cleanup_binding_id: str,
        authorization_ref: str,
        resource_handles: Sequence[str],
    ) -> Dict[str, Any]:
        if not cleanup_binding_id or not cleanup_binding_id.strip():
            raise PermissionError('sandbox-cleanup-binding-required')
        if not authorization_ref or not authorization_ref.strip():
            raise PermissionError('sandbox-cleanup-authorization-ref-required')
        now = time.time()
        ob_id = f'sbcln_{secrets.token_hex(12)}'
        handles = sorted({str(h).strip() for h in resource_handles if isinstance(h, str) and h.strip()})
        clean_cb = cleanup_binding_id.strip()
        clean_auth = authorization_ref.strip()
        with self._write_tx():
            # P1-06: Business-level dedup with strict resource-set consistency check (never swallow different resources!)
            self._conn.execute(
                """
                INSERT OR IGNORE INTO sandbox_cleanup_obligations (
                    obligation_id, tenant_id, session_id, binding_id, allocation_gen,
                    cleanup_binding_id, authorization_ref, resource_handles_json,
                    status, attempts, last_http_status, deletion_receipt_id, last_error, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, NULL, '', '', ?, ?)
                """,
                (
                    ob_id, tenant_id, session_id, binding_id, int(allocation_gen),
                    clean_cb, clean_auth, _canonical_json(handles), now, now,
                ),
            )
            row = self._conn.execute(
                """
                SELECT * FROM sandbox_cleanup_obligations
                WHERE tenant_id = ? AND session_id = ? AND binding_id = ? AND allocation_gen = ?
                  AND cleanup_binding_id = ? AND authorization_ref = ?
                """,
                (tenant_id, session_id, binding_id, int(allocation_gen), clean_cb, clean_auth),
            ).fetchone()
            existing_handles = sorted(json.loads(str(row['resource_handles_json'])))
            if existing_handles != handles:
                raise SandboxStateConflictError(
                    'sandbox-cleanup-resource-handles-conflict',
                    f'existing={existing_handles} requested={handles}',
                )
            return _row_to_cleanup(row)

    def claim_cleanup_dispatch(self, *, obligation_id: str) -> Dict[str, Any]:
        """Single-dispatch CAS (`pending -> reconciling`): forbids blind automatic destroy resend."""
        now = time.time()
        with self._write_tx():
            cur = self._conn.execute(
                """
                UPDATE sandbox_cleanup_obligations
                SET status = 'reconciling', attempts = attempts + 1, updated_at = ?
                WHERE obligation_id = ? AND status = 'pending'
                """,
                (now, obligation_id),
            )
            if cur.rowcount != 1:
                existing = self._conn.execute(
                    'SELECT status FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                    (obligation_id,),
                ).fetchone()
                if existing is None:
                    raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
                raise SandboxStateConflictError(
                    'sandbox-cleanup-resend-forbidden', f'status={existing["status"]}'
                )
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            return _row_to_cleanup(row)

    def mark_cleanup_outcome(
        self,
        *,
        obligation_id: str,
        verified_deleted: bool,
        http_status: Optional[int],
        deletion_receipt_id: str = '',
        error_code: str = '',
    ) -> Dict[str, Any]:
        """Record cleanup outcome: HTTP 202/404/timeout NEVER marks `completed`; terminal states immutable."""
        now = time.time()
        new_status = _evaluate_cleanup_status(
            verified_deleted=verified_deleted,
            http_status=http_status,
            deletion_receipt_id=deletion_receipt_id,
        )
        assert new_status in VALID_CLEANUP_STATUSES
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT status FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
            # P1-06: Terminal states (`completed`, `quarantined`) cannot be overwritten by late callbacks.
            if str(existing['status']) != 'reconciling':
                raise SandboxStateConflictError(
                    'sandbox-cleanup-illegal-transition', f'{existing["status"]}->{new_status}'
                )
            cur = self._conn.execute(
                """
                UPDATE sandbox_cleanup_obligations
                SET status = ?, last_http_status = ?, deletion_receipt_id = ?, last_error = ?, updated_at = ?
                WHERE obligation_id = ? AND status = 'reconciling'
                """,
                (new_status, http_status, str(deletion_receipt_id or '')[:128], str(error_code or '')[:256], now, obligation_id),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-cleanup-illegal-transition')
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            return _row_to_cleanup(row)

    # ── Sandbox Interaction Policies (Monotonic CAS + Inherit Tombstone) ──

    def get_interaction_policy(self, *, tenant_id: str, scope_key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_interaction_policies WHERE tenant_id = ? AND scope_key = ?',
                (tenant_id, scope_key),
            ).fetchone()
            return _row_to_interaction_policy(row) if row is not None else None

    def upsert_interaction_policy(
        self,
        *,
        tenant_id: str,
        scope_key: str,
        policy: Optional[Mapping[str, Any]],
        expected_version: Optional[int] = None,
        inherited: bool = False,
        updated_by: str = '',
        reason: str = '',
    ) -> Dict[str, Any]:
        if inherited:
            policy_json = '{}'
            schema_ver = CURRENT_SCHEMA_VERSION
        else:
            if policy is None:
                raise ValueError('sandbox-interaction-policy-required')
            validated = SandboxInteractionPolicy.from_payload(policy)
            policy_json = _canonical_json(validated.to_dict())
            schema_ver = validated.schema_version
        now = time.time()
        clean_actor = str(updated_by or '')[:128]
        clean_reason = str(reason or '')[:240]
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_interaction_policies WHERE tenant_id = ? AND scope_key = ?',
                (tenant_id, scope_key),
            ).fetchone()
            if existing is None:
                if expected_version is not None and expected_version != 0:
                    raise SandboxStateConflictError(
                        'sandbox-interaction-policy-version-conflict',
                        f'expected={expected_version} actual=0',
                    )
                self._conn.execute(
                    """
                    INSERT INTO sandbox_interaction_policies (
                        tenant_id, scope_key, version, schema_version, inherited,
                        policy_json, updated_by, updated_at, reason
                    ) VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tenant_id, scope_key, schema_ver, 1 if inherited else 0,
                        policy_json, clean_actor, now, clean_reason,
                    ),
                )
            else:
                cur_sv = int(existing['schema_version'])
                if cur_sv > CURRENT_SCHEMA_VERSION:
                    raise SandboxStateConflictError(
                        'sandbox-interaction-policy-unsupported-schema-version',
                        f'stored={cur_sv} supported={CURRENT_SCHEMA_VERSION}',
                    )
                cur_ver = int(existing['version'])
                if expected_version is not None and expected_version != cur_ver:
                    raise SandboxStateConflictError(
                        'sandbox-interaction-policy-version-conflict',
                        f'expected={expected_version} actual={cur_ver}',
                    )
                next_ver = cur_ver + 1
                self._conn.execute(
                    """
                    UPDATE sandbox_interaction_policies
                    SET version = ?, schema_version = ?, inherited = ?,
                        policy_json = ?, updated_by = ?, updated_at = ?, reason = ?
                    WHERE tenant_id = ? AND scope_key = ? AND version = ?
                    """,
                    (
                        next_ver, schema_ver, 1 if inherited else 0,
                        policy_json, clean_actor, now, clean_reason,
                        tenant_id, scope_key, cur_ver,
                    ),
                )
            row = self._conn.execute(
                'SELECT * FROM sandbox_interaction_policies WHERE tenant_id = ? AND scope_key = ?',
                (tenant_id, scope_key),
            ).fetchone()
            return _row_to_interaction_policy(row)

    def list_cleanup_obligations(self, *, tenant_id: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if session_id is not None:
                rows = self._conn.execute(
                    'SELECT * FROM sandbox_cleanup_obligations WHERE tenant_id = ? AND session_id = ? ORDER BY created_at ASC',
                    (tenant_id, session_id),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    'SELECT * FROM sandbox_cleanup_obligations WHERE tenant_id = ? ORDER BY created_at ASC',
                    (tenant_id,),
                ).fetchall()
            return [_row_to_cleanup(r) for r in rows]

    # ── P0-03 / P0-04 Multi-Replica Slot Grants (Atomic 32 Quota), CTK, Formal Admission, Explicit Grants & Compensations ──

    def register_slot_grant(
        self,
        *,
        tenant_id: str,
        session_id: str,
        grant_id: str,
        agent_grant_id: str = '',
        slot: str = '',
        access_mode: str = 'view',
        auth_generation: int = 1,
        expires_at: Optional[float] = None,
        max_active_per_session: int = MAX_ACTIVE_SLOT_GRANTS_PER_SESSION,
    ) -> Dict[str, Any]:
        now = time.time()
        with self._write_tx():
            self._conn.execute(
                """
                UPDATE sandbox_slot_grants
                SET status = 'expired', updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND status = 'active'
                  AND expires_at IS NOT NULL AND expires_at <= ?
                """,
                (now, tenant_id, session_id, now),
            )
            existing = self._conn.execute(
                'SELECT status FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND grant_id = ?',
                (tenant_id, session_id, grant_id),
            ).fetchone()
            if existing is not None and str(existing['status']) != 'active':
                raise SandboxStateConflictError('sandbox-slot-grant-terminal-cannot-resurrect', str(existing['status']))
            if existing is None:
                cnt = int(
                    self._conn.execute(
                        "SELECT COUNT(*) FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND status = 'active'",
                        (tenant_id, session_id),
                    ).fetchone()[0]
                )
                if cnt >= int(max_active_per_session):
                    raise SandboxStateConflictError(
                        'sandbox-slot-grant-quota-exceeded',
                        f'max={max_active_per_session}',
                    )
            self._conn.execute(
                """
                INSERT INTO sandbox_slot_grants (
                    tenant_id, session_id, grant_id, agent_grant_id, slot, access_mode,
                    auth_generation, status, expires_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
                ON CONFLICT (tenant_id, session_id, grant_id) DO UPDATE SET
                    expires_at = excluded.expires_at,
                    updated_at = excluded.updated_at
                WHERE sandbox_slot_grants.status = 'active'
                """,
                (
                    tenant_id, session_id, grant_id, str(agent_grant_id or ''),
                    str(slot or ''), str(access_mode or 'view'), int(auth_generation or 1),
                    float(expires_at) if expires_at is not None else None, now, now,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND grant_id = ?',
                (tenant_id, session_id, grant_id),
            ).fetchone()
            return dict(row)

    def list_active_slot_grants(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        now = time.time()
        with self._write_tx():
            self._conn.execute(
                """
                UPDATE sandbox_slot_grants
                SET status = 'expired', updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND status = 'active'
                  AND expires_at IS NOT NULL AND expires_at <= ?
                """,
                (now, tenant_id, session_id, now),
            )
            rows = self._conn.execute(
                "SELECT * FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND status = 'active' ORDER BY created_at ASC",
                (tenant_id, session_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_slot_grant(self, *, tenant_id: str, session_id: str, grant_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND grant_id = ?',
                (tenant_id, session_id, grant_id),
            ).fetchone()
            return dict(row) if row is not None else None

    def revoke_slot_grant(self, *, tenant_id: str, session_id: str, grant_id: str) -> bool:
        with self._write_tx():
            cur = self._conn.execute(
                "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = ? WHERE tenant_id = ? AND session_id = ? AND grant_id = ? AND status = 'active'",
                (time.time(), tenant_id, session_id, grant_id),
            )
            return cur.rowcount == 1

    def revoke_slot_grants_for_session(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        now = time.time()
        with self._write_tx():
            rows = self._conn.execute(
                "SELECT * FROM sandbox_slot_grants WHERE tenant_id = ? AND session_id = ? AND status = 'active'",
                (tenant_id, session_id),
            ).fetchall()
            self._conn.execute(
                "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = ? WHERE tenant_id = ? AND session_id = ? AND status = 'active'",
                (now, tenant_id, session_id),
            )
            return [dict(r) for r in rows]

    def revoke_slot_grants_for_agent_grant(self, *, tenant_id: str, agent_grant_id: str) -> List[Dict[str, Any]]:
        now = time.time()
        with self._write_tx():
            rows = self._conn.execute(
                "SELECT * FROM sandbox_slot_grants WHERE tenant_id = ? AND agent_grant_id = ? AND status = 'active'",
                (tenant_id, agent_grant_id),
            ).fetchall()
            self._conn.execute(
                "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = ? WHERE tenant_id = ? AND agent_grant_id = ? AND status = 'active'",
                (now, tenant_id, agent_grant_id),
            )
            return [dict(r) for r in rows]

    def record_ctk_evidence(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        evidence: Mapping[str, Any],
    ) -> Dict[str, Any]:
        now = time.time()
        doc_json = _canonical_json(dict(evidence))
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_ctk_evidence (tenant_id, connection_id, config_version, evidence_json, verified_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                    evidence_json = excluded.evidence_json,
                    verified_at = excluded.verified_at
                """,
                (tenant_id, connection_id, int(config_version), doc_json, now),
            )
        return dict(evidence)

    def get_ctk_evidence(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT evidence_json FROM sandbox_ctk_evidence WHERE tenant_id = ? AND connection_id = ? AND config_version = ?',
                (tenant_id, connection_id, int(config_version)),
            ).fetchone()
            return json.loads(str(row['evidence_json'])) if row is not None else None

    def record_formal_admission(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        admission: Mapping[str, Any],
        admitted_by: str = '',
    ) -> Dict[str, Any]:
        now = time.time()
        doc_json = _canonical_json(dict(admission))
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_formal_admissions (tenant_id, connection_id, config_version, admission_json, admitted_by, admitted_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                    admission_json = excluded.admission_json,
                    admitted_by = excluded.admitted_by,
                    admitted_at = excluded.admitted_at
                """,
                (tenant_id, connection_id, int(config_version), doc_json, str(admitted_by or ''), now),
            )
        return dict(admission)

    def get_formal_admission(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT admission_json FROM sandbox_formal_admissions WHERE tenant_id = ? AND connection_id = ? AND config_version = ?',
                (tenant_id, connection_id, int(config_version)),
            ).fetchone()
            return json.loads(str(row['admission_json'])) if row is not None else None

    def record_explicit_grant(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        granted_by: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        now = time.time()
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_explicit_grants (tenant_id, connection_id, config_version, granted_by, reason, granted_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                    granted_by = excluded.granted_by,
                    reason = excluded.reason,
                    granted_at = excluded.granted_at
                """,
                (tenant_id, connection_id, int(config_version), str(granted_by or ''), str(reason or '')[:240], now),
            )
        return {
            'tenant_id': tenant_id,
            'connection_id': connection_id,
            'config_version': int(config_version),
            'granted_by': str(granted_by or ''),
            'reason': str(reason or '')[:240],
            'granted_at': now,
        }

    def get_explicit_grant(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_explicit_grants WHERE tenant_id = ? AND connection_id = ? AND config_version = ?',
                (tenant_id, connection_id, int(config_version)),
            ).fetchone()
            return dict(row) if row is not None else None

    def record_grant_compensation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        agent_grant_id: str,
        target_kind: str,
        target_id: str,
        last_error: str,
    ) -> str:
        comp_id = f'sgc_{secrets.token_hex(12)}'
        now = time.time()
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_grant_compensations (
                    compensation_id, tenant_id, session_id, agent_grant_id,
                    target_kind, target_id, status, attempts, last_error, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending', 1, ?, ?, ?)
                """,
                (comp_id, tenant_id, session_id, agent_grant_id, target_kind, target_id, str(last_error or '')[:240], now, now),
            )
        return comp_id

    def list_grant_compensations(self, *, tenant_id: str, status: Optional[str] = 'pending') -> List[Dict[str, Any]]:
        with self._lock:
            if status is not None:
                rows = self._conn.execute(
                    'SELECT * FROM sandbox_grant_compensations WHERE tenant_id = ? AND status = ? ORDER BY created_at ASC',
                    (tenant_id, status),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    'SELECT * FROM sandbox_grant_compensations WHERE tenant_id = ? ORDER BY created_at ASC',
                    (tenant_id,),
                ).fetchall()
            return [dict(r) for r in rows]


# ── PostgreSQL 18 Adapter (Lazy Apache-2.0 `asyncpg`) ───────────────────────


def _advisory_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1 = int.from_bytes(digest[:4], 'big', signed=True)
    k2 = int.from_bytes(digest[4:8], 'big', signed=True)
    return k1, k2


class PostgresSandboxStateStore:
    """Multi-replica PostgreSQL 18 implementation of `SandboxStateStorePort` via lazy `asyncpg`.

    Consolidated onto the shared `PostgresRuntimeLoop` with profile-isolated pools (`runtime`,
    `schema_init`), global statement/lock timeouts, atomic first-create CAS, and init failure cleanup.
    """

    def __init__(
        self,
        dsn: str,
        *,
        connect_timeout: float = 5.0,
        command_timeout: float = 30.0,
        pool_factory: Optional[Any] = None,
    ) -> None:
        if not isinstance(dsn, str) or not dsn.strip().startswith(('postgres://', 'postgresql://')):
            raise ValueError('postgres-invalid-dsn')
        self._dsn = dsn.strip()
        self._connect_timeout = float(connect_timeout)
        self._command_timeout = float(command_timeout)
        self._pool_factory = pool_factory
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
        try:
            self._run(self._init_async())
        except BaseException:
            self.close()
            raise

    def _run(self, coro: Any, *, timeout: Optional[float] = None) -> Any:
        if self._closed:
            try:
                coro.close()
            except Exception:
                pass
            raise RuntimeError('sandbox-state-store-closed')
        eff_timeout = self._command_timeout if timeout is None else float(timeout)
        return self._runtime_loop.run(coro, timeout=eff_timeout)

    async def _init_async(self) -> None:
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
        k1 = int.from_bytes(hashlib.sha256(b'veronica:pg:sandbox_state:v1').digest()[:4], 'big', signed=True)
        k2 = int.from_bytes(hashlib.sha256(b'veronica:pg:sandbox_state:v1').digest()[4:8], 'big', signed=True)
        try:
            async with schema_pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', k1, k2)
                    for stmt in (s.strip() for s in POSTGRES_SANDBOX_STATE_DDL.split(';') if s.strip()):
                        await conn.execute(stmt)
        finally:
            if schema_handle is not None:
                await schema_handle.aclose()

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

    def upsert_connection(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        adapter_kind: str,
        endpoint_url: str,
        service_identity: str,
        logical_secret_id: Optional[str],
        egress_scope: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        approved_profiles: Sequence[str],
        expected_version: Optional[int] = None,
        state: str = 'draft',
        max_connections: Optional[int] = None,
    ) -> Dict[str, Any]:
        if adapter_kind not in VALID_ADAPTER_KINDS:
            raise ValueError(f'sandbox-invalid-adapter-kind:{adapter_kind}')
        if guarantee_tier not in VALID_EXECUTION_GUARANTEES:
            raise ValueError(f'sandbox-invalid-guarantee-tier:{guarantee_tier}')
        if state != 'draft':
            raise ValueError('sandbox-connection-must-start-in-draft')
        clean_secret = validate_logical_secret_id(logical_secret_id) if logical_secret_id is not None else None
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    if max_connections is not None:
                        await conn.execute(
                            'SELECT pg_advisory_xact_lock(hashtext($1))',
                            f'sbx-conn-quota:{tenant_id}',
                        )
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_connections WHERE tenant_id = $1 AND connection_id = $2 FOR UPDATE',
                        tenant_id, connection_id,
                    )
                    if existing is None:
                        if expected_version is not None and expected_version != 0:
                            raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                        if max_connections is not None:
                            cnt = await conn.fetchval(
                                "SELECT COUNT(*) FROM sandbox_connections WHERE tenant_id = $1 AND state != 'archived'",
                                tenant_id,
                            )
                            if int(cnt or 0) >= max_connections:
                                raise PermissionError('capability-entitlement-denied:max_sandbox_connections')
                        row = await conn.fetchrow(
                            """
                            INSERT INTO sandbox_connections (
                                tenant_id, connection_id, version, config_revision, adapter_kind, endpoint_url,
                                service_identity, logical_secret_id, egress_scope, guarantee_tier,
                                endpoint_fencing_proven, formal_admitted, tenant_explicit_grant,
                                approved_profiles_json, state,
                                health_status, health_checked_at, health_error, created_at, updated_at
                            ) VALUES ($1, $2, 1, 1, $3, $4, $5, $6, $7, $8, $9, FALSE, FALSE, $10::jsonb, 'draft', 'unknown', NULL, '', $11, $11)
                            ON CONFLICT (tenant_id, connection_id) DO NOTHING
                            RETURNING *
                            """,
                            tenant_id, connection_id, adapter_kind, endpoint_url, service_identity,
                            clean_secret, egress_scope, guarantee_tier, bool(endpoint_fencing_proven),
                            _canonical_json(list(norm_profiles)), now,
                        )
                        if row is None:
                            raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                        return _row_to_connection(dict(row))
                    cur_ver = int(existing['version'])
                    if expected_version is not None and cur_ver != expected_version:
                        raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                    if str(existing['state']) == 'archived':
                        raise SandboxStateConflictError('sandbox-connection-archived')
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_connections
                        SET version = version + 1, config_revision = config_revision + 1,
                            adapter_kind = $1, endpoint_url = $2,
                            service_identity = $3, logical_secret_id = $4, egress_scope = $5,
                            guarantee_tier = $6, endpoint_fencing_proven = $7,
                            formal_admitted = FALSE, tenant_explicit_grant = FALSE,
                            approved_profiles_json = $8::jsonb,
                            state = 'draft', health_status = 'unknown', health_checked_at = NULL,
                            health_error = '', updated_at = $9
                        WHERE tenant_id = $10 AND connection_id = $11 AND version = $12
                        RETURNING *
                        """,
                        adapter_kind, endpoint_url, service_identity, clean_secret, egress_scope,
                        guarantee_tier, bool(endpoint_fencing_proven), _canonical_json(list(norm_profiles)),
                        now, tenant_id, connection_id, cur_ver,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                    return _row_to_connection(dict(row))

        return self._run(_op())

    def transition_connection_state(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        new_state: str,
        expected_version: int,
        formal_admitted: bool = False,
        tenant_explicit_grant: bool = False,
    ) -> Dict[str, Any]:
        if new_state not in VALID_CONNECTION_STATES:
            raise ValueError(f'sandbox-invalid-connection-state:{new_state}')
        if type(formal_admitted) is not bool:
            raise ValueError('sandbox-connection-invalid-formal-admitted')
        if type(tenant_explicit_grant) is not bool:
            raise ValueError('sandbox-connection-invalid-tenant-explicit-grant')
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        'SELECT * FROM sandbox_connections WHERE tenant_id = $1 AND connection_id = $2 FOR UPDATE',
                        tenant_id, connection_id,
                    )
                    if row is None:
                        raise KeyError(f'sandbox-connection-not-found:{connection_id}')
                    cur_ver = int(row['version'])
                    if cur_ver != expected_version:
                        raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                    cur_state = str(row['state'])
                    if new_state not in _VALID_CONN_TRANSITIONS.get(cur_state, frozenset()):
                        raise SandboxStateConflictError('sandbox-connection-illegal-transition')
                    next_formal = bool(row['formal_admitted'])
                    next_grant = bool(row['tenant_explicit_grant'])
                    if new_state == 'active':
                        admission = evaluate_sandbox_admission(
                            guarantee_tier=str(row['guarantee_tier']),
                            endpoint_fencing_proven=bool(row['endpoint_fencing_proven']),
                            formal_admitted=formal_admitted,
                            tenant_explicit_grant=tenant_explicit_grant,
                            adapter_kind=str(row['adapter_kind']),
                        )
                        if not admission.business_execution_allowed:
                            raise PermissionError(f'sandbox-connection-admission-denied:{admission.reason}')
                        next_formal = bool(formal_admitted)
                        next_grant = bool(tenant_explicit_grant)
                    elif new_state in ('draft', 'archived'):
                        next_formal = False
                        next_grant = False
                    updated = await conn.fetchrow(
                        """
                        UPDATE sandbox_connections
                        SET state = $1, version = version + 1, formal_admitted = $2,
                            tenant_explicit_grant = $3, updated_at = $4
                        WHERE tenant_id = $5 AND connection_id = $6 AND version = $7
                        RETURNING *
                        """,
                        new_state, next_formal, next_grant, now, tenant_id, connection_id, cur_ver,
                    )
                    if updated is None:
                        raise SandboxStateConflictError('sandbox-connection-version-mismatch')
                    return _row_to_connection(dict(updated))

        return self._run(_op())

    def record_connection_health_snapshot(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        health_status: str,
        health_error: str = '',
        checked_at: Optional[float] = None,
        expected_version: Optional[int] = None,
    ) -> Dict[str, Any]:
        if health_status not in VALID_HEALTH_STATES:
            raise ValueError(f'sandbox-invalid-health-status:{health_status}')
        ts = time.time() if checked_at is None else float(checked_at)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT version, health_checked_at FROM sandbox_connections WHERE tenant_id = $1 AND connection_id = $2 FOR UPDATE',
                        tenant_id, connection_id,
                    )
                    if existing is None:
                        raise KeyError(f'sandbox-connection-not-found:{connection_id}')
                    if expected_version is not None and int(existing['version']) != expected_version:
                        raise SandboxStateConflictError('sandbox-health-snapshot-version-mismatch')
                    if existing['health_checked_at'] is not None and float(existing['health_checked_at']) > ts:
                        raise SandboxStateConflictError('sandbox-health-snapshot-stale')
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_connections
                        SET health_status = $1, health_checked_at = $2, health_error = $3, updated_at = $2
                        WHERE tenant_id = $4 AND connection_id = $5
                        RETURNING *
                        """,
                        health_status, ts, str(health_error or '')[:256], tenant_id, connection_id,
                    )
                    return _row_to_connection(dict(row))

        return self._run(_op())

    def get_connection(self, *, tenant_id: str, connection_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_connections WHERE tenant_id = $1 AND connection_id = $2',
                    tenant_id, connection_id,
                )
                return _row_to_connection(dict(row)) if row is not None else None

        return self._run(_op())

    def list_connections(self, *, tenant_id: str, include_archived: bool = False) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                sql = (
                    'SELECT * FROM sandbox_connections WHERE tenant_id = $1 ORDER BY connection_id'
                    if include_archived
                    else "SELECT * FROM sandbox_connections WHERE tenant_id = $1 AND state != 'archived' ORDER BY connection_id"
                )
                rows = await conn.fetch(sql, tenant_id)
                return [_row_to_connection(dict(r)) for r in rows]

        return self._run(_op())

    async def _claim_or_get_binding_tx(
        self,
        conn: Any,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        norm_profiles: Tuple[str, ...],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str,
        now: float,
    ) -> Tuple[Dict[str, Any], bool]:
        binding_id = f'sbb_{secrets.token_hex(12)}'
        inserted = await conn.fetchrow(
            """
            INSERT INTO sandbox_bindings (
                tenant_id, session_id, binding_id, connection_id, connection_revision,
                adapter_kind, approved_profiles_json, network_policy_ref, guarantee_tier,
                endpoint_fencing_proven, state, allocation_gen, fencing_token,
                remote_workspace_id, created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, 'allocating', 1, 1, $11, $12, $12)
            ON CONFLICT (tenant_id, session_id) DO NOTHING
            RETURNING *
            """,
            tenant_id, session_id, binding_id, connection_id, int(connection_revision),
            adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
            guarantee_tier, bool(endpoint_fencing_proven), str(remote_workspace_id or ''), now,
        )
        if inserted is not None:
            return _row_to_binding(dict(inserted)), True
        row = await conn.fetchrow(
            'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2',
            tenant_id, session_id,
        )
        return _row_to_binding(dict(row)), False

    def claim_or_get_binding(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Tuple[Dict[str, Any], bool]:
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()

        async def _op() -> Tuple[Dict[str, Any], bool]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    return await self._claim_or_get_binding_tx(
                        conn,
                        tenant_id=tenant_id,
                        session_id=session_id,
                        connection_id=connection_id,
                        connection_revision=connection_revision,
                        adapter_kind=adapter_kind,
                        norm_profiles=norm_profiles,
                        network_policy_ref=network_policy_ref,
                        guarantee_tier=guarantee_tier,
                        endpoint_fencing_proven=endpoint_fencing_proven,
                        remote_workspace_id=remote_workspace_id,
                        now=now,
                    )

        return self._run(_op())

    def get_binding(self, *, tenant_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2',
                    tenant_id, session_id,
                )
                return _row_to_binding(dict(row)) if row is not None else None

        return self._run(_op())

    def update_binding_state(
        self,
        *,
        tenant_id: str,
        session_id: str,
        new_state: str,
        expected_allocation_gen: int,
        remote_workspace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if new_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{new_state}')
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                if remote_workspace_id is not None:
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = $1, remote_workspace_id = $2, updated_at = $3
                        WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6
                        RETURNING *
                        """,
                        new_state, remote_workspace_id, now, tenant_id, session_id, int(expected_allocation_gen),
                    )
                else:
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = $1, updated_at = $2
                        WHERE tenant_id = $3 AND session_id = $4 AND allocation_gen = $5
                        RETURNING *
                        """,
                        new_state, now, tenant_id, session_id, int(expected_allocation_gen),
                    )
                if row is None:
                    raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
                return _row_to_binding(dict(row))

        return self._run(_op())

    def rebind_after_reset(
        self,
        *,
        tenant_id: str,
        session_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        now = time.time()
        binding_id = f'sbb_{secrets.token_hex(12)}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # Atomic CAS upsert: creates (gen=1, fencing=1) if absent or bumps both
                    # monotonically if a row already exists (even under concurrent first-create).
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_bindings (
                            tenant_id, session_id, binding_id, connection_id, connection_revision,
                            adapter_kind, approved_profiles_json, network_policy_ref, guarantee_tier,
                            endpoint_fencing_proven, state, allocation_gen, fencing_token,
                            remote_workspace_id, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, 'allocating', 1, 1, $11, $12, $12)
                        ON CONFLICT (tenant_id, session_id) DO UPDATE SET
                            connection_id = EXCLUDED.connection_id,
                            connection_revision = EXCLUDED.connection_revision,
                            adapter_kind = EXCLUDED.adapter_kind,
                            approved_profiles_json = EXCLUDED.approved_profiles_json,
                            network_policy_ref = EXCLUDED.network_policy_ref,
                            guarantee_tier = EXCLUDED.guarantee_tier,
                            endpoint_fencing_proven = EXCLUDED.endpoint_fencing_proven,
                            state = 'allocating',
                            allocation_gen = sandbox_bindings.allocation_gen + 1,
                            fencing_token = sandbox_bindings.fencing_token + 1,
                            remote_workspace_id = EXCLUDED.remote_workspace_id,
                            updated_at = EXCLUDED.updated_at
                        RETURNING *
                        """,
                        tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                        adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, bool(endpoint_fencing_proven), str(remote_workspace_id or ''), now,
                    )
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def begin_operation_intent(
        self,
        *,
        tenant_id: str,
        session_id: str,
        request_ref: str,
        binding_id: str,
        allocation_gen: int,
        fencing_token: int,
        operation_kind: str,
        args_digest: str,
    ) -> Tuple[Dict[str, Any], bool]:
        if not request_ref or not args_digest:
            raise ValueError('sandbox-operation-missing-identity')
        now = time.time()
        op_id = f'sbop_{secrets.token_hex(12)}'

        async def _op() -> Tuple[Dict[str, Any], bool]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    # P1-05: Serialize per-binding across replicas AND verify binding/generation/fencing token!
                    binding_row = await conn.fetchrow(
                        'SELECT binding_id, allocation_gen, fencing_token, state FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    if (
                        binding_row is None
                        or str(binding_row['binding_id']) != binding_id
                        or int(binding_row['allocation_gen']) != int(allocation_gen)
                        or int(fencing_token) < int(binding_row['fencing_token'])
                        or str(binding_row['state']) not in ('allocating', 'active')
                    ):
                        raise SandboxStateConflictError('sandbox-operation-binding-or-fencing-mismatch')
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_operations WHERE tenant_id = $1 AND session_id = $2 AND request_ref = $3',
                        tenant_id, session_id, request_ref,
                    )
                    if existing is not None:
                        if (
                            str(existing['args_digest']) != args_digest
                            or str(existing['operation_kind']) != operation_kind
                            or str(existing['binding_id']) != binding_id
                            or int(existing['allocation_gen']) != int(allocation_gen)
                        ):
                            raise SandboxStateConflictError('sandbox-operation-args-digest-conflict')
                        return _row_to_operation(dict(existing)), False
                    frozen = await conn.fetchrow(
                        """
                        SELECT operation_id, status FROM sandbox_operations
                        WHERE tenant_id = $1 AND session_id = $2 AND binding_id = $3 AND allocation_gen = $4
                          AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                        LIMIT 1
                        """,
                        tenant_id, session_id, binding_id, int(allocation_gen),
                    )
                    if frozen is not None:
                        code = (
                            'sandbox-scope-frozen-outcome-unknown'
                            if str(frozen['status']) == 'outcome_unknown'
                            else 'sandbox-scope-frozen-inflight-operation'
                        )
                        raise SandboxOperationFrozenError(
                            code,
                            blocking_operation_id=str(frozen['operation_id']),
                        )
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_operations (
                            operation_id, tenant_id, session_id, request_ref, binding_id,
                            allocation_gen, fencing_token, operation_kind, args_digest,
                            status, remote_operation_id, result_json, error_code,
                            reconciled_by, reconciliation_note, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'pending', '', '', '', '', '', $10, $10)
                        RETURNING *
                        """,
                        op_id, tenant_id, session_id, request_ref, binding_id,
                        int(allocation_gen), int(fencing_token), operation_kind, args_digest, now,
                    )
                    return _row_to_operation(dict(row)), True

        return self._run(_op())

    def record_operation_outcome(
        self,
        *,
        operation_id: str,
        status: str,
        remote_operation_id: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
        error_code: str = '',
    ) -> Dict[str, Any]:
        if status not in VALID_OPERATION_STATUSES:
            raise ValueError(f'sandbox-invalid-operation-status:{status}')
        now = time.time()
        res_json = _canonical_json(result_payload) if result_payload is not None else ''

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT status FROM sandbox_operations WHERE operation_id = $1 FOR UPDATE',
                        operation_id,
                    )
                    if existing is None:
                        raise KeyError(f'sandbox-operation-not-found:{operation_id}')
                    cur_status = str(existing['status'])
                    if status not in _VALID_OP_TRANSITIONS.get(cur_status, frozenset()):
                        raise SandboxStateConflictError('sandbox-operation-illegal-transition')
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_operations
                        SET status = $1, remote_operation_id = $2, result_json = $3, error_code = $4, updated_at = $5
                        WHERE operation_id = $6 AND status = $7
                        RETURNING *
                        """,
                        status, str(remote_operation_id or ''), res_json, str(error_code or ''), now, operation_id, cur_status,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-operation-illegal-transition')
                    return _row_to_operation(dict(row))

        return self._run(_op())

    def reconcile_operation(
        self,
        *,
        operation_id: str,
        reconciled_by: str,
        observed_status: str,
        note: str = '',
        result_payload: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not reconciled_by or not reconciled_by.strip():
            raise ValueError('sandbox-reconcile-actor-required')
        if observed_status not in ('completed', 'failed', 'cancelled'):
            raise ValueError(f'sandbox-reconcile-invalid-observed-status:{observed_status}')
        now = time.time()
        res_json = _canonical_json(result_payload) if result_payload is not None else ''

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE sandbox_operations
                    SET status = $1, result_json = $2, reconciled_by = $3, reconciliation_note = $4, updated_at = $5
                    WHERE operation_id = $6 AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                    RETURNING *
                    """,
                    observed_status, res_json, reconciled_by.strip(), str(note or '')[:512], now, operation_id,
                )
                if row is None:
                    raise SandboxStateConflictError('sandbox-operation-already-terminal')
                return _row_to_operation(dict(row))

        return self._run(_op())

    def list_operations(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    'SELECT * FROM sandbox_operations WHERE tenant_id = $1 AND session_id = $2 ORDER BY created_at ASC',
                    tenant_id, session_id,
                )
                return [_row_to_operation(dict(r)) for r in rows]

        return self._run(_op())

    def register_resource_handle(
        self,
        *,
        tenant_id: str,
        session_id: str,
        provider_id: str,
        binding_rev: int,
        allocation_gen: int,
        resource_kind: str,
        remote_id: str,
    ) -> Dict[str, Any]:
        now = time.time()
        handle_id = f'sbh_{secrets.token_hex(12)}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_resource_handles (
                            handle_id, tenant_id, session_id, provider_id, binding_rev,
                            allocation_gen, resource_kind, remote_id, state, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'active', $9, $9)
                        ON CONFLICT (provider_id, binding_rev, allocation_gen, resource_kind, remote_id) DO NOTHING
                        RETURNING *
                        """,
                        handle_id, tenant_id, session_id, provider_id, int(binding_rev),
                        int(allocation_gen), resource_kind, remote_id, now,
                    )
                    if inserted is not None:
                        return _row_to_handle(dict(inserted))
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_resource_handles
                        WHERE provider_id = $1 AND binding_rev = $2 AND allocation_gen = $3
                          AND resource_kind = $4 AND remote_id = $5
                        """,
                        provider_id, int(binding_rev), int(allocation_gen), resource_kind, remote_id,
                    )
                    if str(existing['tenant_id']) != tenant_id or str(existing['session_id']) != session_id:
                        raise PermissionError('sandbox-resource-handle-ownership-conflict')
                    return _row_to_handle(dict(existing))

        return self._run(_op())

    def get_resource_handle(self, *, handle_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_resource_handles WHERE handle_id = $1', handle_id
                )
                return _row_to_handle(dict(row)) if row is not None else None

        return self._run(_op())

    def list_resource_handles(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    'SELECT * FROM sandbox_resource_handles WHERE tenant_id = $1 AND session_id = $2 ORDER BY created_at ASC',
                    tenant_id, session_id,
                )
                return [_row_to_handle(dict(r)) for r in rows]

        return self._run(_op())

    def create_cleanup_obligation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        binding_id: str,
        allocation_gen: int,
        cleanup_binding_id: str,
        authorization_ref: str,
        resource_handles: Sequence[str],
    ) -> Dict[str, Any]:
        if not cleanup_binding_id or not cleanup_binding_id.strip():
            raise PermissionError('sandbox-cleanup-binding-required')
        if not authorization_ref or not authorization_ref.strip():
            raise PermissionError('sandbox-cleanup-authorization-ref-required')
        now = time.time()
        ob_id = f'sbcln_{secrets.token_hex(12)}'
        handles = sorted({str(h).strip() for h in resource_handles if isinstance(h, str) and h.strip()})
        clean_cb = cleanup_binding_id.strip()
        clean_auth = authorization_ref.strip()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_cleanup_obligations (
                            obligation_id, tenant_id, session_id, binding_id, allocation_gen,
                            cleanup_binding_id, authorization_ref, resource_handles_json,
                            status, attempts, last_http_status, deletion_receipt_id, last_error, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, 'pending', 0, NULL, '', '', $9, $9)
                        ON CONFLICT (tenant_id, session_id, binding_id, allocation_gen, cleanup_binding_id, authorization_ref)
                        DO NOTHING
                        RETURNING *
                        """,
                        ob_id, tenant_id, session_id, binding_id, int(allocation_gen),
                        clean_cb, clean_auth, _canonical_json(handles), now,
                    )
                    if inserted is not None:
                        return _row_to_cleanup(dict(inserted))
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_cleanup_obligations
                        WHERE tenant_id = $1 AND session_id = $2 AND binding_id = $3 AND allocation_gen = $4
                          AND cleanup_binding_id = $5 AND authorization_ref = $6
                        """,
                        tenant_id, session_id, binding_id, int(allocation_gen), clean_cb, clean_auth,
                    )
                    rec = _row_to_cleanup(dict(row))
                    if sorted(rec['resource_handles']) != handles:
                        raise SandboxStateConflictError('sandbox-cleanup-resource-handles-conflict')
                    return rec

        return self._run(_op())

    def claim_cleanup_dispatch(self, *, obligation_id: str) -> Dict[str, Any]:
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE sandbox_cleanup_obligations
                    SET status = 'reconciling', attempts = attempts + 1, updated_at = $1
                    WHERE obligation_id = $2 AND status = 'pending'
                    RETURNING *
                    """,
                    now, obligation_id,
                )
                if row is None:
                    raise SandboxStateConflictError('sandbox-cleanup-resend-forbidden')
                return _row_to_cleanup(dict(row))

        return self._run(_op())

    def mark_cleanup_outcome(
        self,
        *,
        obligation_id: str,
        verified_deleted: bool,
        http_status: Optional[int],
        deletion_receipt_id: str = '',
        error_code: str = '',
    ) -> Dict[str, Any]:
        now = time.time()
        new_status = _evaluate_cleanup_status(
            verified_deleted=verified_deleted,
            http_status=http_status,
            deletion_receipt_id=deletion_receipt_id,
        )

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE sandbox_cleanup_obligations
                    SET status = $1, last_http_status = $2, deletion_receipt_id = $3, last_error = $4, updated_at = $5
                    WHERE obligation_id = $6 AND status = 'reconciling'
                    RETURNING *
                    """,
                    new_status, http_status, str(deletion_receipt_id or '')[:128], str(error_code or '')[:256], now, obligation_id,
                )
                if row is None:
                    raise SandboxStateConflictError('sandbox-cleanup-illegal-transition')
                return _row_to_cleanup(dict(row))

        return self._run(_op())

    def list_cleanup_obligations(self, *, tenant_id: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                if session_id is not None:
                    rows = await conn.fetch(
                        'SELECT * FROM sandbox_cleanup_obligations WHERE tenant_id = $1 AND session_id = $2 ORDER BY created_at ASC',
                        tenant_id, session_id,
                    )
                else:
                    rows = await conn.fetch(
                        'SELECT * FROM sandbox_cleanup_obligations WHERE tenant_id = $1 ORDER BY created_at ASC',
                        tenant_id,
                    )
                return [_row_to_cleanup(dict(r)) for r in rows]

        return self._run(_op())

    def get_interaction_policy(self, *, tenant_id: str, scope_key: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_interaction_policies WHERE tenant_id = $1 AND scope_key = $2',
                    tenant_id, scope_key,
                )
                return _row_to_interaction_policy(dict(row)) if row is not None else None

        return self._run(_op())

    def upsert_interaction_policy(
        self,
        *,
        tenant_id: str,
        scope_key: str,
        policy: Optional[Mapping[str, Any]],
        expected_version: Optional[int] = None,
        inherited: bool = False,
        updated_by: str = '',
        reason: str = '',
    ) -> Dict[str, Any]:
        if inherited:
            policy_json = '{}'
            schema_ver = CURRENT_SCHEMA_VERSION
        else:
            if policy is None:
                raise ValueError('sandbox-interaction-policy-required')
            validated = SandboxInteractionPolicy.from_payload(policy)
            policy_json = _canonical_json(validated.to_dict())
            schema_ver = validated.schema_version
        now = time.time()
        clean_actor = str(updated_by or '')[:128]
        clean_reason = str(reason or '')[:240]

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_interaction_policies WHERE tenant_id = $1 AND scope_key = $2 FOR UPDATE',
                        tenant_id, scope_key,
                    )
                    if existing is None:
                        if expected_version is not None and expected_version != 0:
                            raise SandboxStateConflictError(
                                'sandbox-interaction-policy-version-conflict',
                                f'expected={expected_version} actual=0',
                            )
                        row = await conn.fetchrow(
                            """
                            INSERT INTO sandbox_interaction_policies (
                                tenant_id, scope_key, version, schema_version, inherited,
                                policy_json, updated_by, updated_at, reason
                            ) VALUES ($1, $2, 1, $3, $4, $5::jsonb, $6, $7, $8)
                            ON CONFLICT (tenant_id, scope_key) DO NOTHING
                            RETURNING *
                            """,
                            tenant_id, scope_key, schema_ver, bool(inherited),
                            policy_json, clean_actor, now, clean_reason,
                        )
                        if row is None:
                            raise SandboxStateConflictError(
                                'sandbox-interaction-policy-version-conflict',
                                'concurrent-create-conflict',
                            )
                    else:
                        cur_sv = int(existing['schema_version'])
                        if cur_sv > CURRENT_SCHEMA_VERSION:
                            raise SandboxStateConflictError(
                                'sandbox-interaction-policy-unsupported-schema-version',
                                f'stored={cur_sv} supported={CURRENT_SCHEMA_VERSION}',
                            )
                        cur_ver = int(existing['version'])
                        if expected_version is not None and expected_version != cur_ver:
                            raise SandboxStateConflictError(
                                'sandbox-interaction-policy-version-conflict',
                                f'expected={expected_version} actual={cur_ver}',
                            )
                        row = await conn.fetchrow(
                            """
                            UPDATE sandbox_interaction_policies
                            SET version = $1, schema_version = $2, inherited = $3,
                                policy_json = $4::jsonb, updated_by = $5, updated_at = $6, reason = $7
                            WHERE tenant_id = $8 AND scope_key = $9 AND version = $10
                            RETURNING *
                            """,
                            cur_ver + 1, schema_ver, bool(inherited),
                            policy_json, clean_actor, now, clean_reason,
                            tenant_id, scope_key, cur_ver,
                        )
                        if row is None:
                            raise SandboxStateConflictError(
                                'sandbox-interaction-policy-version-conflict',
                                f'expected={cur_ver}',
                            )
                    return _row_to_interaction_policy(dict(row))

        return self._run(_op())

    # ── P0-03 / P0-04 Multi-Replica Slot Grants (Atomic 32 Quota), CTK, Formal Admission, Explicit Grants & Compensations ──

    def register_slot_grant(
        self,
        *,
        tenant_id: str,
        session_id: str,
        grant_id: str,
        agent_grant_id: str = '',
        slot: str = '',
        access_mode: str = 'view',
        auth_generation: int = 1,
        expires_at: Optional[float] = None,
        max_active_per_session: int = MAX_ACTIVE_SLOT_GRANTS_PER_SESSION,
    ) -> Dict[str, Any]:
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    lk1, lk2 = _advisory_lock_keys(f'veronica:sbx:slot_grant:{tenant_id}:{session_id}')
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', lk1, lk2)
                    await conn.execute(
                        """
                        UPDATE sandbox_slot_grants
                        SET status = 'expired', updated_at = $1
                        WHERE tenant_id = $2 AND session_id = $3 AND status = 'active'
                          AND expires_at IS NOT NULL AND expires_at <= $4
                        """,
                        now, tenant_id, session_id, now,
                    )
                    existing = await conn.fetchrow(
                        'SELECT status FROM sandbox_slot_grants WHERE tenant_id = $1 AND session_id = $2 AND grant_id = $3 FOR UPDATE',
                        tenant_id, session_id, grant_id,
                    )
                    if existing is not None and str(existing['status']) != 'active':
                        raise SandboxStateConflictError('sandbox-slot-grant-terminal-cannot-resurrect', str(existing['status']))
                    if existing is None:
                        cnt = await conn.fetchval(
                            "SELECT COUNT(*) FROM sandbox_slot_grants WHERE tenant_id = $1 AND session_id = $2 AND status = 'active'",
                            tenant_id, session_id,
                        )
                        if int(cnt or 0) >= int(max_active_per_session):
                            raise SandboxStateConflictError(
                                'sandbox-slot-grant-quota-exceeded',
                                f'max={max_active_per_session}',
                            )
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_slot_grants (
                            tenant_id, session_id, grant_id, agent_grant_id, slot, access_mode,
                            auth_generation, status, expires_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'active', $8, $9, $10)
                        ON CONFLICT (tenant_id, session_id, grant_id) DO UPDATE SET
                            expires_at = EXCLUDED.expires_at,
                            updated_at = EXCLUDED.updated_at
                        WHERE sandbox_slot_grants.status = 'active'
                        RETURNING *
                        """,
                        tenant_id, session_id, grant_id, str(agent_grant_id or ''),
                        str(slot or ''), str(access_mode or 'view'), int(auth_generation or 1),
                        float(expires_at) if expires_at is not None else None, now, now,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-slot-grant-terminal-cannot-resurrect')
                    return dict(row)

        return self._run(_op())

    def list_active_slot_grants(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        now = time.time()

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        UPDATE sandbox_slot_grants
                        SET status = 'expired', updated_at = $1
                        WHERE tenant_id = $2 AND session_id = $3 AND status = 'active'
                          AND expires_at IS NOT NULL AND expires_at <= $4
                        """,
                        now, tenant_id, session_id, now,
                    )
                    rows = await conn.fetch(
                        "SELECT * FROM sandbox_slot_grants WHERE tenant_id = $1 AND session_id = $2 AND status = 'active' ORDER BY created_at ASC",
                        tenant_id, session_id,
                    )
                    return [dict(r) for r in rows]

        return self._run(_op())

    def get_slot_grant(self, *, tenant_id: str, session_id: str, grant_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_slot_grants WHERE tenant_id = $1 AND session_id = $2 AND grant_id = $3',
                    tenant_id, session_id, grant_id,
                )
                return dict(row) if row is not None else None

        return self._run(_op())

    def revoke_slot_grant(self, *, tenant_id: str, session_id: str, grant_id: str) -> bool:
        now = time.time()

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    status = await conn.execute(
                        "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = $1 WHERE tenant_id = $2 AND session_id = $3 AND grant_id = $4 AND status = 'active'",
                        now, tenant_id, session_id, grant_id,
                    )
                    return str(status).endswith(' 1')

        return self._run(_op())

    def revoke_slot_grants_for_session(self, *, tenant_id: str, session_id: str) -> List[Dict[str, Any]]:
        now = time.time()

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    lk1, lk2 = _advisory_lock_keys(f'veronica:sbx:slot_grant:{tenant_id}:{session_id}')
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', lk1, lk2)
                    rows = await conn.fetch(
                        "SELECT * FROM sandbox_slot_grants WHERE tenant_id = $1 AND session_id = $2 AND status = 'active' FOR UPDATE",
                        tenant_id, session_id,
                    )
                    await conn.execute(
                        "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = $1 WHERE tenant_id = $2 AND session_id = $3 AND status = 'active'",
                        now, tenant_id, session_id,
                    )
                    return [dict(r) for r in rows]

        return self._run(_op())

    def revoke_slot_grants_for_agent_grant(self, *, tenant_id: str, agent_grant_id: str) -> List[Dict[str, Any]]:
        now = time.time()

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    rows = await conn.fetch(
                        "SELECT * FROM sandbox_slot_grants WHERE tenant_id = $1 AND agent_grant_id = $2 AND status = 'active' FOR UPDATE",
                        tenant_id, agent_grant_id,
                    )
                    await conn.execute(
                        "UPDATE sandbox_slot_grants SET status = 'revoked', updated_at = $1 WHERE tenant_id = $2 AND agent_grant_id = $3 AND status = 'active'",
                        now, tenant_id, agent_grant_id,
                    )
                    return [dict(r) for r in rows]

        return self._run(_op())

    def record_ctk_evidence(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        evidence: Mapping[str, Any],
    ) -> Dict[str, Any]:
        now = time.time()
        doc_json = _canonical_json(dict(evidence))

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        INSERT INTO sandbox_ctk_evidence (tenant_id, connection_id, config_version, evidence_json, verified_at)
                        VALUES ($1, $2, $3, $4::jsonb, $5)
                        ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                            evidence_json = EXCLUDED.evidence_json,
                            verified_at = EXCLUDED.verified_at
                        """,
                        tenant_id, connection_id, int(config_version), doc_json, now,
                    )
                    return dict(evidence)

        return self._run(_op())

    def get_ctk_evidence(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT evidence_json FROM sandbox_ctk_evidence WHERE tenant_id = $1 AND connection_id = $2 AND config_version = $3',
                    tenant_id, connection_id, int(config_version),
                )
                if row is None:
                    return None
                raw = row['evidence_json']
                return json.loads(raw) if isinstance(raw, str) else dict(raw)

        return self._run(_op())

    def record_formal_admission(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        admission: Mapping[str, Any],
        admitted_by: str = '',
    ) -> Dict[str, Any]:
        now = time.time()
        doc_json = _canonical_json(dict(admission))

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        INSERT INTO sandbox_formal_admissions (tenant_id, connection_id, config_version, admission_json, admitted_by, admitted_at)
                        VALUES ($1, $2, $3, $4::jsonb, $5, $6)
                        ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                            admission_json = EXCLUDED.admission_json,
                            admitted_by = EXCLUDED.admitted_by,
                            admitted_at = EXCLUDED.admitted_at
                        """,
                        tenant_id, connection_id, int(config_version), doc_json, str(admitted_by or ''), now,
                    )
                    return dict(admission)

        return self._run(_op())

    def get_formal_admission(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT admission_json FROM sandbox_formal_admissions WHERE tenant_id = $1 AND connection_id = $2 AND config_version = $3',
                    tenant_id, connection_id, int(config_version),
                )
                if row is None:
                    return None
                raw = row['admission_json']
                return json.loads(raw) if isinstance(raw, str) else dict(raw)

        return self._run(_op())

    def record_explicit_grant(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
        granted_by: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        INSERT INTO sandbox_explicit_grants (tenant_id, connection_id, config_version, granted_by, reason, granted_at)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (tenant_id, connection_id, config_version) DO UPDATE SET
                            granted_by = EXCLUDED.granted_by,
                            reason = EXCLUDED.reason,
                            granted_at = EXCLUDED.granted_at
                        """,
                        tenant_id, connection_id, int(config_version), str(granted_by or ''), str(reason or '')[:240], now,
                    )
                    return {
                        'tenant_id': tenant_id,
                        'connection_id': connection_id,
                        'config_version': int(config_version),
                        'granted_by': str(granted_by or ''),
                        'reason': str(reason or '')[:240],
                        'granted_at': now,
                    }

        return self._run(_op())

    def get_explicit_grant(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_explicit_grants WHERE tenant_id = $1 AND connection_id = $2 AND config_version = $3',
                    tenant_id, connection_id, int(config_version),
                )
                return dict(row) if row is not None else None

        return self._run(_op())

    def record_grant_compensation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        agent_grant_id: str,
        target_kind: str,
        target_id: str,
        last_error: str,
    ) -> str:
        comp_id = f'sgc_{secrets.token_hex(12)}'
        now = time.time()

        async def _op() -> str:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        INSERT INTO sandbox_grant_compensations (
                            compensation_id, tenant_id, session_id, agent_grant_id,
                            target_kind, target_id, status, attempts, last_error, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, 'pending', 1, $7, $8, $9)
                        """,
                        comp_id, tenant_id, session_id, agent_grant_id, target_kind, target_id, str(last_error or '')[:240], now, now,
                    )
                    return comp_id

        return self._run(_op())

    def list_grant_compensations(self, *, tenant_id: str, status: Optional[str] = 'pending') -> List[Dict[str, Any]]:
        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                if status is not None:
                    rows = await conn.fetch(
                        'SELECT * FROM sandbox_grant_compensations WHERE tenant_id = $1 AND status = $2 ORDER BY created_at ASC',
                        tenant_id, status,
                    )
                else:
                    rows = await conn.fetch(
                        'SELECT * FROM sandbox_grant_compensations WHERE tenant_id = $1 ORDER BY created_at ASC',
                        tenant_id,
                    )
                return [dict(r) for r in rows]

        return self._run(_op())
