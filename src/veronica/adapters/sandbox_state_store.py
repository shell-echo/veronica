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
    VALID_BINDING_TRANSITIONS,
    VALID_CLEANUP_STATUSES,
    VALID_CONNECTION_STATES,
    VALID_EXECUTION_GUARANTEES,
    VALID_HEALTH_STATES,
    VALID_OPERATION_STATUSES,
    evaluate_sandbox_admission,
    format_uint64_text,
    parse_uint64_text,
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
_BLOCKING_CLEANUP_STATUSES = frozenset(('pending', 'reconciling', 'quarantined'))
_LIFECYCLE_OP_SOURCE_STATES: Mapping[str, Tuple[str, str]] = {
    'sandbox.workspace.hibernate': ('active', 'hibernating'),
    'sandbox.workspace.hydrate': ('hibernated', 'hydrating'),
    'sandbox.capability.attach': ('active', 'active'),
    'sandbox.capability.detach': ('active', 'active'),
}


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
    last_activity_at REAL NOT NULL DEFAULT 0,
    remote_generation TEXT NOT NULL DEFAULT '0',
    hibernation_gen TEXT NOT NULL DEFAULT '0',
    state_version INTEGER NOT NULL DEFAULT 1,
    lifecycle_op_id TEXT NOT NULL DEFAULT '',
    lifecycle_op_expires_at REAL NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);

CREATE TABLE IF NOT EXISTS sandbox_activity_leases (
    lease_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    lease_kind TEXT NOT NULL,
    holder_id TEXT NOT NULL,
    lease_epoch INTEGER NOT NULL DEFAULT 1,
    acquired_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sandbox_activity_leases_session
    ON sandbox_activity_leases (tenant_id, session_id, expires_at);

CREATE TABLE IF NOT EXISTS sandbox_trusted_slot_profiles (
    tenant_id TEXT NOT NULL,
    slot_id TEXT NOT NULL,
    required_profiles_json TEXT NOT NULL,
    registered_by TEXT NOT NULL DEFAULT '',
    updated_at REAL NOT NULL,
    PRIMARY KEY (tenant_id, slot_id)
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
    bp03_binding_auth_ref TEXT NOT NULL DEFAULT '',
    bp03_effect_auth_ref TEXT NOT NULL DEFAULT '',
    bp04_admission_ref TEXT NOT NULL DEFAULT '',
    provider_id TEXT NOT NULL DEFAULT '',
    connection_revision INTEGER NOT NULL DEFAULT 0,
    endpoint_origin TEXT NOT NULL DEFAULT '',
    executor_identity TEXT NOT NULL DEFAULT '',
    remote_workspace_id TEXT NOT NULL DEFAULT '',
    remote_generation TEXT NOT NULL DEFAULT '0',
    fencing_token INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (tenant_id, session_id, binding_id, allocation_gen, cleanup_binding_id, authorization_ref)
);

CREATE TABLE IF NOT EXISTS sandbox_cleanup_bindings (
    cleanup_binding_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    connection_revision INTEGER NOT NULL,
    endpoint_origin TEXT NOT NULL,
    executor_identity TEXT NOT NULL,
    bp03_binding_auth_ref TEXT NOT NULL,
    bp03_effect_auth_ref TEXT NOT NULL,
    bp04_admission_ref TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    issued_by TEXT NOT NULL DEFAULT '',
    issued_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    revoked_at REAL NOT NULL DEFAULT 0.0,
    revoked_reason TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_sandbox_cleanup_bindings_conn
    ON sandbox_cleanup_bindings (tenant_id, connection_id, status, connection_revision);

CREATE TABLE IF NOT EXISTS sandbox_hitl_approvals (
    approval_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    principal_id TEXT NOT NULL,
    operation_id TEXT NOT NULL,
    capability TEXT NOT NULL,
    access_mode TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    issued_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    consumed_at REAL NOT NULL DEFAULT 0.0
);

CREATE INDEX IF NOT EXISTS idx_sandbox_hitl_approvals_lookup
    ON sandbox_hitl_approvals (tenant_id, session_id, principal_id, operation_id, capability, access_mode);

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
    last_activity_at DOUBLE PRECISION NOT NULL DEFAULT 0,
    remote_generation TEXT NOT NULL DEFAULT '0',
    hibernation_gen TEXT NOT NULL DEFAULT '0',
    state_version BIGINT NOT NULL DEFAULT 1,
    lifecycle_op_id TEXT NOT NULL DEFAULT '',
    lifecycle_op_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, session_id)
);

ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS last_activity_at DOUBLE PRECISION NOT NULL DEFAULT 0;
ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS remote_generation TEXT NOT NULL DEFAULT '0';
ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS hibernation_gen TEXT NOT NULL DEFAULT '0';
ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS state_version BIGINT NOT NULL DEFAULT 1;
ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS lifecycle_op_id TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_bindings ADD COLUMN IF NOT EXISTS lifecycle_op_expires_at DOUBLE PRECISION NOT NULL DEFAULT 0;
UPDATE sandbox_bindings SET last_activity_at = EXTRACT(EPOCH FROM NOW()) WHERE last_activity_at <= 0;

CREATE TABLE IF NOT EXISTS sandbox_activity_leases (
    lease_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    lease_kind TEXT NOT NULL,
    holder_id TEXT NOT NULL,
    lease_epoch BIGINT NOT NULL DEFAULT 1,
    acquired_at DOUBLE PRECISION NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_pg_sandbox_activity_leases_session
    ON sandbox_activity_leases (tenant_id, session_id, expires_at);

CREATE TABLE IF NOT EXISTS sandbox_trusted_slot_profiles (
    tenant_id TEXT NOT NULL,
    slot_id TEXT NOT NULL,
    required_profiles_json JSONB NOT NULL,
    registered_by TEXT NOT NULL DEFAULT '',
    updated_at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (tenant_id, slot_id)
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
    bp03_binding_auth_ref TEXT NOT NULL DEFAULT '',
    bp03_effect_auth_ref TEXT NOT NULL DEFAULT '',
    bp04_admission_ref TEXT NOT NULL DEFAULT '',
    provider_id TEXT NOT NULL DEFAULT '',
    connection_revision BIGINT NOT NULL DEFAULT 0,
    endpoint_origin TEXT NOT NULL DEFAULT '',
    executor_identity TEXT NOT NULL DEFAULT '',
    remote_workspace_id TEXT NOT NULL DEFAULT '',
    remote_generation TEXT NOT NULL DEFAULT '0',
    fencing_token BIGINT NOT NULL DEFAULT 0,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL,
    UNIQUE (tenant_id, session_id, binding_id, allocation_gen, cleanup_binding_id, authorization_ref)
);

ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS bp03_binding_auth_ref TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS bp03_effect_auth_ref TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS bp04_admission_ref TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS provider_id TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS connection_revision BIGINT NOT NULL DEFAULT 0;
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS endpoint_origin TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS executor_identity TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS remote_workspace_id TEXT NOT NULL DEFAULT '';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS remote_generation TEXT NOT NULL DEFAULT '0';
ALTER TABLE sandbox_cleanup_obligations ADD COLUMN IF NOT EXISTS fencing_token BIGINT NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS sandbox_cleanup_bindings (
    cleanup_binding_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    connection_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    connection_revision BIGINT NOT NULL,
    endpoint_origin TEXT NOT NULL,
    executor_identity TEXT NOT NULL,
    bp03_binding_auth_ref TEXT NOT NULL,
    bp03_effect_auth_ref TEXT NOT NULL,
    bp04_admission_ref TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    issued_by TEXT NOT NULL DEFAULT '',
    issued_at DOUBLE PRECISION NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL,
    revoked_at DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    revoked_reason TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_pg_sandbox_cleanup_bindings_conn
    ON sandbox_cleanup_bindings (tenant_id, connection_id, status, connection_revision);

CREATE TABLE IF NOT EXISTS sandbox_hitl_approvals (
    approval_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    principal_id TEXT NOT NULL,
    operation_id TEXT NOT NULL,
    capability TEXT NOT NULL,
    access_mode TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    issued_at DOUBLE PRECISION NOT NULL,
    expires_at DOUBLE PRECISION NOT NULL,
    consumed_at DOUBLE PRECISION NOT NULL DEFAULT 0.0
);

CREATE INDEX IF NOT EXISTS idx_pg_sandbox_hitl_approvals_lookup
    ON sandbox_hitl_approvals (tenant_id, session_id, principal_id, operation_id, capability, access_mode);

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
    row_keys = set(row.keys()) if hasattr(row, 'keys') else set()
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
        'last_activity_at': float(row['last_activity_at']) if 'last_activity_at' in row_keys and row['last_activity_at'] is not None else float(row['updated_at']),
        'remote_generation': parse_uint64_text(row['remote_generation']) if 'remote_generation' in row_keys else 0,
        'hibernation_gen': parse_uint64_text(row['hibernation_gen']) if 'hibernation_gen' in row_keys else 0,
        'state_version': int(row['state_version']) if 'state_version' in row_keys and row['state_version'] is not None else 1,
        'lifecycle_op_id': str(row['lifecycle_op_id'] or '') if 'lifecycle_op_id' in row_keys else '',
        'lifecycle_op_expires_at': float(row['lifecycle_op_expires_at']) if 'lifecycle_op_expires_at' in row_keys and row['lifecycle_op_expires_at'] is not None else 0.0,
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
    row_keys = set(row.keys()) if hasattr(row, 'keys') else set()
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
        'bp03_binding_auth_ref': str(row['bp03_binding_auth_ref'] or '') if 'bp03_binding_auth_ref' in row_keys else '',
        'bp03_effect_auth_ref': str(row['bp03_effect_auth_ref'] or '') if 'bp03_effect_auth_ref' in row_keys else '',
        'bp04_admission_ref': str(row['bp04_admission_ref'] or '') if 'bp04_admission_ref' in row_keys else '',
        'provider_id': str(row['provider_id'] or '') if 'provider_id' in row_keys else '',
        'connection_revision': int(row['connection_revision']) if 'connection_revision' in row_keys and row['connection_revision'] is not None else 0,
        'endpoint_origin': str(row['endpoint_origin'] or '') if 'endpoint_origin' in row_keys else '',
        'executor_identity': str(row['executor_identity'] or '') if 'executor_identity' in row_keys else '',
        'remote_workspace_id': str(row['remote_workspace_id'] or '') if 'remote_workspace_id' in row_keys else '',
        'remote_generation': parse_uint64_text(row['remote_generation']) if 'remote_generation' in row_keys else 0,
        'fencing_token': int(row['fencing_token']) if 'fencing_token' in row_keys and row['fencing_token'] is not None else 0,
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
            b_cols = {str(r['name']) for r in self._conn.execute('PRAGMA table_info(sandbox_bindings)').fetchall()}
            migration_now = time.time()
            for col_name, col_ddl in (
                ('last_activity_at', 'REAL NOT NULL DEFAULT 0'),
                ('remote_generation', "TEXT NOT NULL DEFAULT '0'"),
                ('hibernation_gen', "TEXT NOT NULL DEFAULT '0'"),
                ('state_version', 'INTEGER NOT NULL DEFAULT 1'),
                ('lifecycle_op_id', "TEXT NOT NULL DEFAULT ''"),
                ('lifecycle_op_expires_at', 'REAL NOT NULL DEFAULT 0'),
            ):
                if col_name not in b_cols:
                    self._conn.execute(f'ALTER TABLE sandbox_bindings ADD COLUMN {col_name} {col_ddl}')
            # Upgrade grace window: never treat pre-migration rows (last_activity_at=0) as infinitely idle.
            self._conn.execute(
                'UPDATE sandbox_bindings SET last_activity_at = ? WHERE last_activity_at <= 0',
                (migration_now,),
            )
            cln_cols = {str(r['name']) for r in self._conn.execute('PRAGMA table_info(sandbox_cleanup_obligations)').fetchall()}
            for col_name, col_ddl in (
                ('bp03_binding_auth_ref', "TEXT NOT NULL DEFAULT ''"),
                ('bp03_effect_auth_ref', "TEXT NOT NULL DEFAULT ''"),
                ('bp04_admission_ref', "TEXT NOT NULL DEFAULT ''"),
                ('provider_id', "TEXT NOT NULL DEFAULT ''"),
                ('connection_revision', 'INTEGER NOT NULL DEFAULT 0'),
                ('endpoint_origin', "TEXT NOT NULL DEFAULT ''"),
                ('executor_identity', "TEXT NOT NULL DEFAULT ''"),
                ('remote_workspace_id', "TEXT NOT NULL DEFAULT ''"),
                ('remote_generation', "TEXT NOT NULL DEFAULT '0'"),
                ('fencing_token', 'INTEGER NOT NULL DEFAULT 0'),
            ):
                if col_name not in cln_cols:
                    self._conn.execute(f'ALTER TABLE sandbox_cleanup_obligations ADD COLUMN {col_name} {col_ddl}')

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
                    remote_workspace_id, last_activity_at, remote_generation, hibernation_gen,
                    state_version, lifecycle_op_id, lifecycle_op_expires_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'allocating', 1, 1, ?, ?, '0', '0', 1, '', 0, ?, ?)
                """,
                (
                    tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                    adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                    guarantee_tier, 1 if endpoint_fencing_proven else 0,
                    str(remote_workspace_id or ''), now, now, now,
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
        remote_generation: Optional[int] = None,
        touch_activity: bool = False,
    ) -> Dict[str, Any]:
        if new_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{new_state}')
        rem_gen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        now = time.time()
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?',
                (tenant_id, session_id, int(expected_allocation_gen)),
            ).fetchone()
            if existing is None:
                raise SandboxStateConflictError(
                    'sandbox-binding-generation-mismatch', f'expected_gen={expected_allocation_gen}'
                )
            if str(existing['lifecycle_op_id'] or '').strip():
                raise SandboxStateConflictError(
                    'sandbox-binding-lifecycle-reservation-active',
                    f'op={existing["lifecycle_op_id"]}',
                )
            cur_state = str(existing['state'])
            if new_state != cur_state:
                allowed = VALID_BINDING_TRANSITIONS.get(cur_state, frozenset())
                if new_state not in allowed:
                    raise SandboxStateConflictError(
                        'sandbox-binding-illegal-transition', f'{cur_state}->{new_state}'
                    )
            elif cur_state in ('workspace_lost', 'revoked'):
                raise SandboxStateConflictError(
                    'sandbox-binding-illegal-transition', f'{cur_state}->{new_state}'
                )
            cur_rgen = parse_uint64_text(existing['remote_generation'] or '0')
            if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                raise SandboxStateConflictError(
                    'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                )
            next_ws = remote_workspace_id if remote_workspace_id is not None else str(existing['remote_workspace_id'] or '')
            next_rgen = rem_gen_text if rem_gen_text is not None else str(existing['remote_generation'] or '0')
            next_act = now if (touch_activity or new_state == 'active') else float(existing['last_activity_at'] or existing['updated_at'])
            cur = self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET state = ?, remote_workspace_id = ?, remote_generation = ?,
                    last_activity_at = ?, state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state = ? AND lifecycle_op_id = ''
                """,
                (new_state, next_ws, next_rgen, next_act, now, tenant_id, session_id, int(expected_allocation_gen), cur_state),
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

    def _assert_session_unblocked_for_reset_locked(self, tenant_id: str, session_id: str, *, now: float, ignore_op_id: str = '') -> None:
        frozen_op = self._conn.execute(
            """
            SELECT operation_id, status FROM sandbox_operations
            WHERE tenant_id = ? AND session_id = ?
              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
              AND operation_id != ?
            LIMIT 1
            """,
            (tenant_id, session_id, ignore_op_id),
        ).fetchone()
        if frozen_op is not None:
            code = (
                'sandbox-scope-frozen-outcome-unknown'
                if str(frozen_op['status']) == 'outcome_unknown'
                else 'sandbox-scope-frozen-inflight-operation'
            )
            raise SandboxOperationFrozenError(
                code,
                blocking_operation_id=str(frozen_op['operation_id']),
                detail='reset forbidden while unresolved operations exist on session',
            )
        blocking_cln = self._conn.execute(
            """
            SELECT obligation_id, status FROM sandbox_cleanup_obligations
            WHERE tenant_id = ? AND session_id = ?
              AND status IN ('pending', 'reconciling', 'quarantined')
            LIMIT 1
            """,
            (tenant_id, session_id),
        ).fetchone()
        if blocking_cln is not None:
            raise SandboxStateConflictError(
                'sandbox-reset-blocked-by-cleanup-obligation',
                f'obligation={blocking_cln["obligation_id"]} status={blocking_cln["status"]}',
            )
        active_lease = self._conn.execute(
            """
            SELECT lease_id, lease_kind FROM sandbox_activity_leases
            WHERE tenant_id = ? AND session_id = ? AND expires_at > ?
            LIMIT 1
            """,
            (tenant_id, session_id, now),
        ).fetchone()
        if active_lease is not None:
            raise SandboxStateConflictError(
                'sandbox-workspace-lifecycle-busy',
                f'active_lease={active_lease["lease_id"]} kind={active_lease["lease_kind"]}',
            )

    def claim_reset_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        lease_expires_at: float,
        request_ref: Optional[str] = None,
        args_digest: str = 'reset',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)
        req_ref = request_ref or f'reset:{lifecycle_op_id}'
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-binding-not-found:{tenant_id}:{session_id}')
            if str(existing['lifecycle_op_id'] or ''):
                raise SandboxStateConflictError(
                    'sandbox-workspace-lifecycle-busy', f'lifecycle_op_id={existing["lifecycle_op_id"]}'
                )
            self._assert_session_unblocked_for_reset_locked(tenant_id, session_id, now=ts)
            self._conn.execute(
                """
                INSERT INTO sandbox_operations (
                    operation_id, tenant_id, session_id, request_ref, binding_id,
                    allocation_gen, fencing_token, operation_kind, args_digest,
                    status, remote_operation_id, result_json, error_code,
                    reconciled_by, reconciliation_note, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'sandbox.workspace.reset', ?, 'pending', '', '', '', '', '', ?, ?)
                """,
                (
                    lifecycle_op_id, tenant_id, session_id, req_ref, str(existing['binding_id']),
                    int(existing['allocation_gen']), int(existing['fencing_token']), args_digest, ts, ts,
                ),
            )
            self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET lifecycle_op_id = ?, lifecycle_op_expires_at = ?,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state_version = ?
                """,
                (
                    lifecycle_op_id, float(lease_expires_at), ts,
                    tenant_id, session_id, int(existing['allocation_gen']), int(existing['state_version']),
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def abort_reset_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Release reset reservation ONLY on deterministic pre-effect rejection, keeping original binding intact."""
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            cur = self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND lifecycle_op_id = ?
                """,
                (ts, tenant_id, session_id, lifecycle_op_id),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-reset-reservation-mismatch')
            self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = 'failed', error_code = ?, updated_at = ?
                WHERE operation_id = ? AND status = 'pending'
                """,
                (str(error_code or 'reset-aborted')[:256], ts, lifecycle_op_id),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def mark_reset_outcome_unknown(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Freeze binding & reset op on timeout/5xx/ambiguous response; NEVER silently unlock."""
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            existing = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ? AND lifecycle_op_id = ?',
                (tenant_id, session_id, lifecycle_op_id),
            ).fetchone()
            if existing is None:
                raise SandboxStateConflictError('sandbox-reset-reservation-mismatch')
            self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = 'outcome_unknown', error_code = ?, updated_at = ?
                WHERE operation_id = ? AND status IN ('pending', 'accepted', 'running')
                """,
                (str(error_code or 'sandbox-reset-outcome-unknown')[:256], ts, lifecycle_op_id),
            )
            return _row_to_binding(existing)

    def commit_rebind_after_reset(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
        remote_generation: int = 0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        rgen_text = format_uint64_text(remote_generation)
        ts = time.time() if now is None else float(now)
        with self._write_tx():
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
                    state = 'active',
                    allocation_gen = allocation_gen + 1,
                    fencing_token = fencing_token + 1,
                    remote_workspace_id = ?,
                    remote_generation = ?,
                    hibernation_gen = '0',
                    last_activity_at = ?,
                    state_version = state_version + 1,
                    lifecycle_op_id = '',
                    lifecycle_op_expires_at = 0,
                    updated_at = ?
                WHERE tenant_id = ? AND session_id = ?
                  AND allocation_gen = ? AND state_version = ? AND lifecycle_op_id = ?
                """,
                (
                    connection_id, int(connection_revision), adapter_kind,
                    _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                    guarantee_tier, 1 if endpoint_fencing_proven else 0,
                    str(remote_workspace_id or ''), rgen_text, ts, ts,
                    tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id,
                ),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-reset-commit-cas-mismatch')
            self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = 'completed', updated_at = ?
                WHERE operation_id = ? AND status = 'pending'
                """,
                (ts, lifecycle_op_id),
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
        remote_generation: int = 0,
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        rgen_text = format_uint64_text(remote_generation)
        now = time.time()
        with self._write_tx():
            self._assert_session_unblocked_for_reset_locked(tenant_id, session_id, now=now)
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
                        remote_workspace_id, last_activity_at, remote_generation, hibernation_gen,
                        state_version, lifecycle_op_id, lifecycle_op_expires_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'allocating', 1, 1, ?, ?, ?, '0', 1, '', 0, ?, ?)
                    """,
                    (
                        tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                        adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, 1 if endpoint_fencing_proven else 0,
                        str(remote_workspace_id or ''), now, rgen_text, now, now,
                    ),
                )
            else:
                if str(existing['lifecycle_op_id'] or ''):
                    raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy')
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
                        last_activity_at = ?,
                        remote_generation = ?,
                        hibernation_gen = '0',
                        state_version = state_version + 1,
                        lifecycle_op_id = '',
                        lifecycle_op_expires_at = 0,
                        updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?
                    """,
                    (
                        connection_id, int(connection_revision), adapter_kind,
                        _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, 1 if endpoint_fencing_proven else 0,
                        next_gen, next_fence, str(remote_workspace_id or ''), now, rgen_text, now,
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

    def begin_convergence_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        lifecycle_op_id: str,
        lease_expires_at: float,
        args_digest: str,
        ignore_operation_id: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Atomically acquire durable convergence reservation + ledger op BEFORE any 409 remote attach."""
        with self._write_tx():
            ts = time.time() if now is None else float(now)
            b = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if b is None or int(b['allocation_gen']) != int(expected_allocation_gen):
                raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
            cur_state = str(b['state'])
            lop = str(b['lifecycle_op_id'] or '')
            if lop and lop != str(ignore_operation_id or ''):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
            allowed_states = (
                ('allocating', 'active', 'revoked', 'workspace_lost')
                if (ignore_operation_id and lop == str(ignore_operation_id))
                else ('allocating', 'active')
            )
            if cur_state not in allowed_states:
                raise SandboxStateConflictError('sandbox-converge-illegal-state', f'state={cur_state}')
            if ignore_operation_id:
                frozen = self._conn.execute(
                    """
                    SELECT operation_id, status FROM sandbox_operations
                    WHERE tenant_id = ? AND session_id = ? AND operation_id != ?
                      AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                    LIMIT 1
                    """,
                    (tenant_id, session_id, str(ignore_operation_id)),
                ).fetchone()
            else:
                frozen = self._conn.execute(
                    """
                    SELECT operation_id, status FROM sandbox_operations
                    WHERE tenant_id = ? AND session_id = ?
                      AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                    LIMIT 1
                    """,
                    (tenant_id, session_id),
                ).fetchone()
            if frozen is not None:
                code = (
                    'sandbox-scope-frozen-outcome-unknown'
                    if str(frozen['status']) == 'outcome_unknown'
                    else 'sandbox-scope-frozen-inflight-operation'
                )
                raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
            blocking_cln = self._conn.execute(
                """
                SELECT obligation_id FROM sandbox_cleanup_obligations
                WHERE tenant_id = ? AND session_id = ?
                  AND status IN ('pending', 'reconciling', 'quarantined')
                LIMIT 1
                """,
                (tenant_id, session_id),
            ).fetchone()
            if blocking_cln is not None:
                raise SandboxStateConflictError('sandbox-converge-blocked-by-cleanup')
            if not ignore_operation_id:
                self._conn.execute(
                    """
                    INSERT INTO sandbox_operations (
                        operation_id, tenant_id, session_id, request_ref, binding_id,
                        allocation_gen, fencing_token, operation_kind, args_digest,
                        status, remote_operation_id, result_json, error_code,
                        reconciled_by, reconciliation_note, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'sandbox.workspace.converge', ?, 'running', '', '', '', '', '', ?, ?)
                    """,
                    (
                        lifecycle_op_id, tenant_id, session_id, f'converge:{lifecycle_op_id}',
                        str(b['binding_id']), int(b['allocation_gen']), int(b['fencing_token']),
                        str(args_digest or '')[:256], ts, ts,
                    ),
                )
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET lifecycle_op_id = ?,
                        lifecycle_op_expires_at = ?,
                        state_version = state_version + 1,
                        updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state = ? AND lifecycle_op_id = ''
                    """,
                    (lifecycle_op_id, float(lease_expires_at), ts, tenant_id, session_id, int(expected_allocation_gen), cur_state),
                )
                if cur.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-converge-reservation-conflict')
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def abort_or_freeze_convergence(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        dispatched: bool,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> None:
        """Freeze (`outcome_unknown`) if any remote side-effect was dispatched, else mark `failed` and release reservation."""
        target_status = 'outcome_unknown' if dispatched else 'failed'
        with self._write_tx():
            ts = time.time() if now is None else float(now)
            self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = ?, error_code = ?, updated_at = ?
                WHERE operation_id = ? AND status IN ('pending', 'accepted', 'running')
                """,
                (target_status, str(error_code or '')[:256], ts, lifecycle_op_id),
            )
            self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET lifecycle_op_id = '', lifecycle_op_expires_at = 0.0,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND lifecycle_op_id = ?
                """,
                (ts, tenant_id, session_id, lifecycle_op_id),
            )

    def commit_converged_binding(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        remote_workspace_id: str,
        remote_generation: int,
        connection_id: str = '',
        connection_revision: int = 0,
        ignore_operation_id: str = '',
        convergence_op_id: str = '',
    ) -> Dict[str, Any]:
        """Atomically re-verify scope freedom, complete convergence ledger op & attach converged 409 workspace in ONE tx."""
        rws = str(remote_workspace_id or '').strip()
        if not rws:
            raise ValueError('sandbox-converge-missing-workspace-id')
        rgen = parse_uint64_text(remote_generation)
        if rgen <= 0:
            raise ValueError('sandbox-converge-missing-generation')
        active_op_id = str(convergence_op_id or ignore_operation_id or '')
        with self._write_tx():
            now = time.time()
            b = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if b is None or int(b['allocation_gen']) != int(expected_allocation_gen):
                raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
            cur_state = str(b['state'])
            if cur_state not in ('allocating', 'active'):
                raise SandboxStateConflictError('sandbox-converge-illegal-state', f'state={cur_state}')
            lop = str(b['lifecycle_op_id'] or '')
            if active_op_id:
                if lop and lop != active_op_id:
                    raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
            elif lop:
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
            if connection_id and (
                str(b['connection_id'] or '') != str(connection_id)
                or (int(connection_revision) > 0 and int(b['connection_revision'] or 0) != int(connection_revision))
            ):
                raise SandboxStateConflictError('sandbox-converge-connection-mismatch')
            if active_op_id:
                frozen = self._conn.execute(
                    """
                    SELECT operation_id, status FROM sandbox_operations
                    WHERE tenant_id = ? AND session_id = ? AND operation_id != ?
                      AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                    LIMIT 1
                    """,
                    (tenant_id, session_id, active_op_id),
                ).fetchone()
            else:
                frozen = self._conn.execute(
                    """
                    SELECT operation_id, status FROM sandbox_operations
                    WHERE tenant_id = ? AND session_id = ?
                      AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                    LIMIT 1
                    """,
                    (tenant_id, session_id),
                ).fetchone()
            if frozen is not None:
                code = (
                    'sandbox-scope-frozen-outcome-unknown'
                    if str(frozen['status']) == 'outcome_unknown'
                    else 'sandbox-scope-frozen-inflight-operation'
                )
                raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
            blocking_cln = self._conn.execute(
                """
                SELECT obligation_id FROM sandbox_cleanup_obligations
                WHERE tenant_id = ? AND session_id = ?
                  AND status IN ('pending', 'reconciling', 'quarantined')
                LIMIT 1
                """,
                (tenant_id, session_id),
            ).fetchone()
            if blocking_cln is not None:
                raise SandboxStateConflictError('sandbox-converge-blocked-by-cleanup')
            if convergence_op_id:
                cur_op = self._conn.execute(
                    """
                    UPDATE sandbox_operations
                    SET status = 'completed', updated_at = ?
                    WHERE operation_id = ? AND status IN ('pending', 'accepted', 'running')
                    """,
                    (now, convergence_op_id),
                )
                if cur_op.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-converge-op-not-active')
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET state = 'active',
                        remote_workspace_id = ?,
                        remote_generation = ?,
                        lifecycle_op_id = '',
                        lifecycle_op_expires_at = 0.0,
                        state_version = state_version + 1,
                        last_activity_at = ?,
                        updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state = ? AND lifecycle_op_id = ?
                    """,
                    (rws, str(rgen), now, now, tenant_id, session_id, int(expected_allocation_gen), cur_state, convergence_op_id),
                )
            else:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET state = 'active',
                        remote_workspace_id = ?,
                        remote_generation = ?,
                        state_version = state_version + 1,
                        last_activity_at = ?,
                        updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state = ?
                    """,
                    (rws, str(rgen), now, now, tenant_id, session_id, int(expected_allocation_gen), cur_state),
                )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-converge-cas-conflict')
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def begin_lifecycle_operation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        operation_kind: str,
        request_ref: str,
        args_digest: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        lease_expires_at: float,
        idle_before_ts: Optional[float] = None,
        ignore_lease_id: str = '',
        now: Optional[float] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Atomically claim a lifecycle transition AND register its operation-ledger intent in ONE tx."""
        if operation_kind not in _LIFECYCLE_OP_SOURCE_STATES:
            raise ValueError(f'sandbox-invalid-lifecycle-operation:{operation_kind}')
        req_source, target_mid_state = _LIFECYCLE_OP_SOURCE_STATES[operation_kind]
        ign_lid = str(ignore_lease_id or '').strip()
        with self._write_tx():
            # Sample wall-clock time AFTER acquiring exclusive write lock so leases expiring
            # during lock wait never spuriously reject lifecycle transitions.
            ts = time.time() if now is None else float(now)
            b = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if (
                b is None
                or int(b['allocation_gen']) != int(expected_allocation_gen)
                or int(b['state_version']) != int(expected_state_version)
            ):
                raise SandboxStateConflictError('sandbox-binding-version-mismatch')
            if str(b['lifecycle_op_id'] or ''):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={b["lifecycle_op_id"]}')
            if str(b['state']) != req_source:
                raise SandboxStateConflictError(
                    'sandbox-lifecycle-illegal-source-state', f'expected={req_source} actual={b["state"]}'
                )
            if operation_kind == 'sandbox.workspace.hibernate':
                if idle_before_ts is not None:
                    eff_act = max(float(b['last_activity_at'] or 0.0), float(b['updated_at'] or 0.0), float(b['created_at'] or 0.0))
                    if eff_act > float(idle_before_ts):
                        raise SandboxStateConflictError('sandbox-workspace-not-idle')
                if ign_lid:
                    active_lease = self._conn.execute(
                        'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = ? AND session_id = ? AND expires_at > ? AND lease_id != ? LIMIT 1',
                        (tenant_id, session_id, ts, ign_lid),
                    ).fetchone()
                else:
                    active_lease = self._conn.execute(
                        'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = ? AND session_id = ? AND expires_at > ? LIMIT 1',
                        (tenant_id, session_id, ts),
                    ).fetchone()
                if active_lease is not None:
                    raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
            elif operation_kind == 'sandbox.capability.detach':
                if ign_lid:
                    active_lease = self._conn.execute(
                        'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = ? AND session_id = ? AND expires_at > ? AND lease_id != ? LIMIT 1',
                        (tenant_id, session_id, ts, ign_lid),
                    ).fetchone()
                else:
                    active_lease = self._conn.execute(
                        'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = ? AND session_id = ? AND expires_at > ? LIMIT 1',
                        (tenant_id, session_id, ts),
                    ).fetchone()
                if active_lease is not None:
                    raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
            elif operation_kind == 'sandbox.capability.attach':
                # Block slot mutations while foreground workspace work (`exec`, `python`, `files`,
                # `live_connection`, `grant`, etc.) is actively leased, while allowing an enclosing
                # agent turn (`turn` / `turn_stream`) to attach capabilities on demand.
                if ign_lid:
                    active_lease = self._conn.execute(
                        """
                        SELECT lease_id FROM sandbox_activity_leases
                        WHERE tenant_id = ? AND session_id = ? AND expires_at > ?
                          AND lease_kind NOT IN ('turn', 'turn_stream')
                          AND lease_id != ?
                        LIMIT 1
                        """,
                        (tenant_id, session_id, ts, ign_lid),
                    ).fetchone()
                else:
                    active_lease = self._conn.execute(
                        """
                        SELECT lease_id FROM sandbox_activity_leases
                        WHERE tenant_id = ? AND session_id = ? AND expires_at > ?
                          AND lease_kind NOT IN ('turn', 'turn_stream')
                        LIMIT 1
                        """,
                        (tenant_id, session_id, ts),
                    ).fetchone()
                if active_lease is not None:
                    raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
            frozen = self._conn.execute(
                """
                SELECT operation_id, status FROM sandbox_operations
                WHERE tenant_id = ? AND session_id = ?
                  AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                LIMIT 1
                """,
                (tenant_id, session_id),
            ).fetchone()
            if frozen is not None:
                code = (
                    'sandbox-scope-frozen-outcome-unknown'
                    if str(frozen['status']) == 'outcome_unknown'
                    else 'sandbox-scope-frozen-inflight-operation'
                )
                raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
            blocking_cln = self._conn.execute(
                """
                SELECT obligation_id FROM sandbox_cleanup_obligations
                WHERE tenant_id = ? AND session_id = ?
                  AND status IN ('pending', 'reconciling', 'quarantined')
                LIMIT 1
                """,
                (tenant_id, session_id),
            ).fetchone()
            if blocking_cln is not None:
                raise SandboxStateConflictError('sandbox-lifecycle-blocked-by-cleanup')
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
                    lifecycle_op_id, tenant_id, session_id, request_ref, str(b['binding_id']),
                    int(b['allocation_gen']), int(b['fencing_token']), operation_kind, args_digest, ts, ts,
                ),
            )
            self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET state = ?, lifecycle_op_id = ?, lifecycle_op_expires_at = ?,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state_version = ?
                """,
                (
                    target_mid_state, lifecycle_op_id, float(lease_expires_at), ts,
                    tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version),
                ),
            )
            b_row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            op_row = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (lifecycle_op_id,),
            ).fetchone()
            return _row_to_binding(b_row), _row_to_operation(op_row)

    def complete_lifecycle_operation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        target_binding_state: str,
        op_status: str,
        remote_operation_id: str = '',
        hibernation_gen: Optional[int] = None,
        remote_generation: Optional[int] = None,
        result_payload: Optional[Mapping[str, Any]] = None,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        if target_binding_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{target_binding_state}')
        if op_status not in VALID_OPERATION_STATUSES:
            raise ValueError(f'sandbox-invalid-operation-status:{op_status}')
        hgen_text = format_uint64_text(hibernation_gen) if hibernation_gen is not None else None
        rgen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        res_json = _canonical_json(result_payload) if result_payload is not None else ''
        ts = time.time() if now is None else float(now)
        keep_frozen = op_status in _FREEZING_OP_STATUSES
        with self._write_tx():
            b = self._conn.execute(
                """
                SELECT * FROM sandbox_bindings
                WHERE tenant_id = ? AND session_id = ?
                  AND allocation_gen = ? AND state_version = ? AND lifecycle_op_id = ?
                """,
                (tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id),
            ).fetchone()
            if b is None:
                raise SandboxStateConflictError('sandbox-lifecycle-complete-cas-mismatch')
            cur_hgen = parse_uint64_text(b['hibernation_gen'] or '0')
            cur_rgen = parse_uint64_text(b['remote_generation'] or '0')
            if hibernation_gen is not None:
                if hibernation_gen < cur_hgen:
                    raise SandboxStateConflictError(
                        'sandbox-stale-hibernation-generation', f'{hibernation_gen}<{cur_hgen}'
                    )
                if target_binding_state == 'hibernated' and op_status == 'completed' and hibernation_gen <= 0:
                    raise SandboxStateConflictError('sandbox-invalid-hibernation-generation')
            if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                raise SandboxStateConflictError(
                    'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                )
            next_hgen = hgen_text if hgen_text is not None else str(b['hibernation_gen'] or '0')
            next_rgen = rgen_text if rgen_text is not None else str(b['remote_generation'] or '0')
            next_act = ts if target_binding_state == 'active' else float(b['last_activity_at'] or b['updated_at'])
            next_op_id = lifecycle_op_id if keep_frozen else ''
            next_exp = float(b['lifecycle_op_expires_at'] or 0.0) if keep_frozen else 0.0
            cur_b = self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET state = ?, hibernation_gen = ?, remote_generation = ?,
                    last_activity_at = ?, lifecycle_op_id = ?, lifecycle_op_expires_at = ?,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ?
                  AND allocation_gen = ? AND state_version = ? AND lifecycle_op_id = ?
                """,
                (
                    target_binding_state, next_hgen, next_rgen, next_act, next_op_id, next_exp, ts,
                    tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id,
                ),
            )
            if cur_b.rowcount != 1:
                raise SandboxStateConflictError('sandbox-lifecycle-complete-cas-mismatch')
            self._conn.execute(
                """
                UPDATE sandbox_operations
                SET status = ?, remote_operation_id = ?, result_json = ?, error_code = ?, updated_at = ?
                WHERE operation_id = ? AND status IN ('pending', 'accepted', 'running')
                """,
                (op_status, str(remote_operation_id or ''), res_json, str(error_code or '')[:256], ts, lifecycle_op_id),
            )
            b_row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            op_row = self._conn.execute(
                'SELECT * FROM sandbox_operations WHERE operation_id = ?',
                (lifecycle_op_id,),
            ).fetchone()
            return _row_to_binding(b_row), _row_to_operation(op_row)

    def record_observed_hibernation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        hibernation_gen: int,
        remote_generation: Optional[int] = None,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Record verified out-of-band upstream hibernation (`active -> hibernated`) when zero ops are active."""
        if type(hibernation_gen) is not int or hibernation_gen <= 0:
            raise ValueError('sandbox-invalid-hibernation-generation')
        hgen_text = format_uint64_text(hibernation_gen)
        rgen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            b = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ?',
                (tenant_id, session_id, int(expected_allocation_gen)),
            ).fetchone()
            if b is None or str(b['state']) != 'active' or str(b['lifecycle_op_id'] or ''):
                raise SandboxStateConflictError('sandbox-observed-hibernation-state-conflict')
            frozen = self._conn.execute(
                "SELECT operation_id FROM sandbox_operations WHERE tenant_id = ? AND session_id = ? AND status IN ('pending', 'accepted', 'running', 'outcome_unknown') LIMIT 1",
                (tenant_id, session_id),
            ).fetchone()
            if frozen is not None:
                raise SandboxOperationFrozenError('sandbox-scope-frozen-inflight-operation', blocking_operation_id=str(frozen['operation_id']))
            cur_hgen = parse_uint64_text(b['hibernation_gen'] or '0')
            cur_rgen = parse_uint64_text(b['remote_generation'] or '0')
            if hibernation_gen < cur_hgen:
                raise SandboxStateConflictError(
                    'sandbox-stale-hibernation-generation', f'{hibernation_gen}<{cur_hgen}'
                )
            if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                raise SandboxStateConflictError(
                    'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                )
            next_rgen = rgen_text if rgen_text is not None else str(b['remote_generation'] or '0')
            cur_obs = self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET state = 'hibernated', hibernation_gen = ?, remote_generation = ?,
                    state_version = state_version + 1, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND allocation_gen = ? AND state = 'active' AND lifecycle_op_id = ''
                """,
                (hgen_text, next_rgen, ts, tenant_id, session_id, int(expected_allocation_gen)),
            )
            if cur_obs.rowcount != 1:
                raise SandboxStateConflictError('sandbox-observed-hibernation-state-conflict')
            row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            return _row_to_binding(row)

    def acquire_foreground_lease(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lease_kind: str,
        holder_id: str,
        ttl_seconds: float = 60.0,
        now: Optional[float] = None,
    ) -> Tuple[str, int]:
        lease_id = f'sbl_{secrets.token_hex(12)}'
        with self._write_tx():
            ts = time.time() if now is None else float(now)
            exp = ts + max(0.05, float(ttl_seconds))
            b = self._conn.execute(
                'SELECT state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if b is not None:
                st = str(b['state'])
                lop = str(b['lifecycle_op_id'] or '')
                if st in ('hibernating', 'draining', 'workspace_lost', 'revoked') or (st == 'hydrating' and lease_kind != 'hydrate') or (lop and lease_kind != 'hydrate'):
                    raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st} op={lop}')
            if lease_kind != 'reconcile':
                frozen = self._conn.execute(
                    """
                    SELECT operation_id FROM sandbox_operations
                    WHERE tenant_id = ? AND session_id = ? AND status = 'outcome_unknown'
                    LIMIT 1
                    """,
                    (tenant_id, session_id),
                ).fetchone()
                if frozen is not None:
                    raise SandboxOperationFrozenError(
                        'sandbox-scope-frozen-outcome-unknown',
                        blocking_operation_id=str(frozen['operation_id']),
                    )
            self._conn.execute(
                """
                INSERT INTO sandbox_activity_leases (
                    lease_id, tenant_id, session_id, lease_kind, holder_id, lease_epoch, acquired_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (lease_id, tenant_id, session_id, lease_kind, str(holder_id or '')[:128], ts, exp),
            )
        return lease_id, 1

    def renew_foreground_lease(
        self,
        *,
        lease_id: str,
        expected_epoch: int,
        ttl_seconds: float = 60.0,
        now: Optional[float] = None,
    ) -> int:
        fenced_err: Optional[SandboxStateConflictError] = None
        next_epoch = 0
        with self._write_tx():
            # Sample wall-clock time AFTER acquiring exclusive write lock so expired leases cannot renew!
            ts = time.time() if now is None else float(now)
            exp = ts + max(0.05, float(ttl_seconds))
            lrow = self._conn.execute(
                'SELECT tenant_id, session_id, lease_kind, lease_epoch, expires_at FROM sandbox_activity_leases WHERE lease_id = ?',
                (lease_id,),
            ).fetchone()
            if lrow is None or int(lrow['lease_epoch']) != int(expected_epoch):
                raise SandboxStateConflictError('sandbox-foreground-lease-lost')
            if float(lrow['expires_at']) <= ts:
                self._conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = ?', (lease_id,))
                fenced_err = SandboxStateConflictError('sandbox-foreground-lease-lost')
            else:
                b = self._conn.execute(
                    'SELECT state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                    (str(lrow['tenant_id']), str(lrow['session_id'])),
                ).fetchone()
                if b is not None:
                    st = str(b['state'])
                    lop = str(b['lifecycle_op_id'] or '')
                    allow_turn_attach_renew = False
                    if st == 'active' and lop and str(lrow['lease_kind'] or '') in ('turn', 'turn_stream'):
                        op_r = self._conn.execute(
                            'SELECT operation_kind FROM sandbox_operations WHERE operation_id = ?',
                            (lop,),
                        ).fetchone()
                        if op_r is not None and str(op_r['operation_kind'] or '') == 'sandbox.capability.attach':
                            allow_turn_attach_renew = True
                    if st in ('hibernating', 'hibernated', 'draining', 'revoked', 'workspace_lost') or (lop and not allow_turn_attach_renew):
                        self._conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = ?', (lease_id,))
                        fenced_err = SandboxStateConflictError('sandbox-foreground-lease-fenced', f'state={st} op={lop}')
                if fenced_err is None:
                    next_epoch = int(expected_epoch) + 1
                    self._conn.execute(
                        'UPDATE sandbox_activity_leases SET lease_epoch = ?, expires_at = ? WHERE lease_id = ? AND lease_epoch = ?',
                        (next_epoch, exp, lease_id, int(expected_epoch)),
                    )
        if fenced_err is not None:
            raise fenced_err
        return next_epoch

    def release_foreground_lease(
        self,
        *,
        lease_id: str,
        touch_activity: bool = True,
        now: Optional[float] = None,
    ) -> None:
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            lrow = self._conn.execute(
                'SELECT tenant_id, session_id FROM sandbox_activity_leases WHERE lease_id = ?',
                (lease_id,),
            ).fetchone()
            self._conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = ?', (lease_id,))
            if touch_activity and lrow is not None:
                self._conn.execute(
                    """
                    UPDATE sandbox_bindings
                    SET last_activity_at = ?, updated_at = ?
                    WHERE tenant_id = ? AND session_id = ? AND state = 'active' AND last_activity_at < ?
                    """,
                    (ts, ts, str(lrow['tenant_id']), str(lrow['session_id']), ts),
                )

    def touch_binding_activity(
        self,
        *,
        tenant_id: str,
        session_id: str,
        now: Optional[float] = None,
        min_interval_seconds: float = 30.0,
    ) -> bool:
        ts = time.time() if now is None else float(now)
        cutoff = ts - max(0.0, float(min_interval_seconds))
        with self._write_tx():
            cur = self._conn.execute(
                """
                UPDATE sandbox_bindings
                SET last_activity_at = ?, updated_at = ?
                WHERE tenant_id = ? AND session_id = ? AND state = 'active'
                  AND last_activity_at <= ?
                """,
                (ts, ts, tenant_id, session_id, cutoff),
            )
            return cur.rowcount == 1

    def list_idle_active_bindings(
        self,
        *,
        idle_before_ts: float,
        limit: int = 64,
    ) -> List[Dict[str, Any]]:
        lim = max(1, min(int(limit), 256))
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM sandbox_bindings
                WHERE state = 'active' AND lifecycle_op_id = ''
                  AND MAX(last_activity_at, updated_at, created_at) <= ?
                ORDER BY last_activity_at ASC
                LIMIT ?
                """,
                (float(idle_before_ts), lim),
            ).fetchall()
            return [_row_to_binding(r) for r in rows]

    def upsert_trusted_slot_profile(
        self,
        *,
        tenant_id: str,
        slot_id: str,
        required_profiles: Sequence[str],
        registered_by: str = '',
    ) -> Dict[str, Any]:
        norm = _validate_profiles(required_profiles)
        if not norm:
            raise ValueError('sandbox-trusted-slot-profiles-required')
        now = time.time()
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_trusted_slot_profiles (
                    tenant_id, slot_id, required_profiles_json, registered_by, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (tenant_id, slot_id) DO UPDATE SET
                    required_profiles_json = excluded.required_profiles_json,
                    registered_by = excluded.registered_by,
                    updated_at = excluded.updated_at
                """,
                (tenant_id, slot_id.strip(), _canonical_json(list(norm)), str(registered_by or '')[:128], now),
            )
        return {'tenant_id': tenant_id, 'slot_id': slot_id.strip(), 'required_profiles': list(norm), 'updated_at': now}

    def list_trusted_slot_profiles(self, *, tenant_id: str) -> Dict[str, Tuple[str, ...]]:
        with self._lock:
            rows = self._conn.execute(
                'SELECT slot_id, required_profiles_json FROM sandbox_trusted_slot_profiles WHERE tenant_id = ?',
                (tenant_id,),
            ).fetchall()
            out: Dict[str, Tuple[str, ...]] = {}
            for r in rows:
                out[str(r['slot_id'])] = tuple(json.loads(str(r['required_profiles_json'])))
            return out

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
            # Verify active binding exists and matches binding_id, allocation_gen, and monotonic fencing_token!
            binding_row = self._conn.execute(
                'SELECT binding_id, allocation_gen, fencing_token, state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchone()
            if (
                binding_row is None
                or str(binding_row['binding_id']) != binding_id
                or int(binding_row['allocation_gen']) != int(allocation_gen)
                or int(fencing_token) < int(binding_row['fencing_token'])
                or str(binding_row['state']) not in ('allocating', 'active')
                or bool(str(binding_row['lifecycle_op_id'] or ''))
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

            # DR-08: Any unresolved in-flight OR outcome_unknown op freezes conflicting mutations!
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
            # Forward-only state transition — NEVER regress (e.g. running->pending) or overwrite outcome_unknown/terminal!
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
            b_row = self._conn.execute(
                'SELECT * FROM sandbox_bindings WHERE tenant_id = ? AND session_id = ?',
                (str(row['tenant_id']), str(row['session_id'])),
            ).fetchone()
            op_kind = str(row['operation_kind'])
            target_b_state: Optional[str] = None
            expected_source_state: Optional[str] = None
            if op_kind == 'sandbox.workspace.hibernate':
                expected_source_state = 'hibernating'
                target_b_state = 'hibernated' if observed_status == 'completed' else 'active'
            elif op_kind == 'sandbox.workspace.hydrate':
                expected_source_state = 'hydrating'
                target_b_state = 'active' if observed_status == 'completed' else 'hibernated'
            elif op_kind in ('sandbox.capability.attach', 'sandbox.capability.detach'):
                expected_source_state = 'active'
                target_b_state = 'active'

            should_update_binding = False
            preserve_terminal_reset_release = False
            hgen_update: Optional[str] = None
            rgen_update: Optional[str] = None
            if b_row is not None and str(b_row['lifecycle_op_id'] or '') == operation_id:
                cur_b_state = str(b_row['state'])
                if (
                    str(b_row['binding_id']) != str(row['binding_id'])
                    or int(b_row['allocation_gen']) != int(row['allocation_gen'])
                ):
                    raise SandboxStateConflictError('sandbox-reconcile-binding-cas-mismatch')
                if cur_b_state in ('workspace_lost', 'revoked', 'draining'):
                    # NEVER recover `workspace_lost`/`revoked`/`draining` to an executable state!
                    # Only a failed/cancelled `sandbox.workspace.reset` reservation may clear `lifecycle_op_id`
                    # while strictly PRESERVING the terminal state unchanged.
                    if op_kind == 'sandbox.workspace.reset' and observed_status in ('failed', 'cancelled') and cur_b_state in ('workspace_lost', 'revoked'):
                        preserve_terminal_reset_release = True
                        expected_source_state = cur_b_state
                        target_b_state = cur_b_state
                    else:
                        raise SandboxStateConflictError(
                            'sandbox-reconcile-terminal-binding-forbidden',
                            f'state={cur_b_state} op={operation_id}',
                        )
                if expected_source_state is not None and cur_b_state != expected_source_state:
                    raise SandboxStateConflictError(
                        'sandbox-reconcile-source-state-mismatch',
                        f'expected={expected_source_state} actual={cur_b_state}',
                    )
                cur_hgen = parse_uint64_text(b_row['hibernation_gen'] or '0')
                cur_rgen = parse_uint64_text(b_row['remote_generation'] or '0')
                if isinstance(result_payload, Mapping) and result_payload.get('hibernation_generation') is not None:
                    new_hgen = parse_uint64_text(result_payload.get('hibernation_generation'))
                    if new_hgen < cur_hgen:
                        raise SandboxStateConflictError(
                            'sandbox-stale-hibernation-generation', f'{new_hgen}<{cur_hgen}'
                        )
                    hgen_update = format_uint64_text(new_hgen)
                if isinstance(result_payload, Mapping):
                    raw_rg = result_payload.get('remote_generation')
                    if raw_rg is None:
                        raw_rg = result_payload.get('generation')
                    if raw_rg is not None:
                        new_rgen = parse_uint64_text(raw_rg)
                        if cur_rgen > 0 and new_rgen < cur_rgen:
                            raise SandboxStateConflictError(
                                'sandbox-stale-remote-generation', f'{new_rgen}<{cur_rgen}'
                            )
                        rgen_update = format_uint64_text(new_rgen)
                should_update_binding = True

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

            if should_update_binding and b_row is not None:
                eff_target = target_b_state if target_b_state is not None else str(b_row['state'])
                eff_source = expected_source_state if expected_source_state is not None else str(b_row['state'])
                eff_hgen = hgen_update if hgen_update is not None else str(b_row['hibernation_gen'] or '0')
                eff_rgen = rgen_update if rgen_update is not None else str(b_row['remote_generation'] or '0')
                if preserve_terminal_reset_release:
                    cur_b = self._conn.execute(
                        """
                        UPDATE sandbox_bindings
                        SET lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                            state_version = state_version + 1, updated_at = ?
                        WHERE tenant_id = ? AND session_id = ?
                          AND binding_id = ? AND allocation_gen = ?
                          AND state_version = ? AND lifecycle_op_id = ? AND state = ?
                        """,
                        (
                            now,
                            str(row['tenant_id']), str(row['session_id']),
                            str(b_row['binding_id']), int(b_row['allocation_gen']),
                            int(b_row['state_version']), operation_id, eff_source,
                        ),
                    )
                else:
                    cur_b = self._conn.execute(
                        """
                        UPDATE sandbox_bindings
                        SET state = ?, hibernation_gen = ?, remote_generation = ?,
                            lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                            state_version = state_version + 1, updated_at = ?
                        WHERE tenant_id = ? AND session_id = ?
                          AND binding_id = ? AND allocation_gen = ?
                          AND state_version = ? AND lifecycle_op_id = ? AND state = ?
                          AND state NOT IN ('workspace_lost', 'revoked', 'draining')
                        """,
                        (
                            eff_target, eff_hgen, eff_rgen, now,
                            str(row['tenant_id']), str(row['session_id']),
                            str(b_row['binding_id']), int(b_row['allocation_gen']),
                            int(b_row['state_version']), operation_id, eff_source,
                        ),
                    )
                if cur_b.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-reconcile-binding-cas-mismatch')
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
        bp03_binding_auth_ref: str = '',
        bp03_effect_auth_ref: str = '',
        bp04_admission_ref: str = '',
        provider_id: str = '',
        connection_revision: int = 0,
        endpoint_origin: str = '',
        executor_identity: str = '',
        remote_workspace_id: str = '',
        remote_generation: int = 0,
        fencing_token: int = 0,
    ) -> Dict[str, Any]:
        if not cleanup_binding_id or not cleanup_binding_id.strip():
            raise PermissionError('sandbox-cleanup-binding-required')
        if not authorization_ref or not authorization_ref.strip():
            raise PermissionError('sandbox-cleanup-authorization-ref-required')
        rgen_text = format_uint64_text(remote_generation)
        now = time.time()
        ob_id = f'sbcln_{secrets.token_hex(12)}'
        handles = sorted({str(h).strip() for h in resource_handles if isinstance(h, str) and h.strip()})
        clean_cb = cleanup_binding_id.strip()
        clean_auth = authorization_ref.strip()
        with self._write_tx():
            # DR-09 single-dispatch stability: forbid spawning a second cleanup obligation on the
            # same (tenant_id, session_id, binding_id, allocation_gen) using a fresh authorization_ref!
            prior_any = self._conn.execute(
                """
                SELECT * FROM sandbox_cleanup_obligations
                WHERE tenant_id = ? AND session_id = ? AND binding_id = ? AND allocation_gen = ?
                LIMIT 1
                """,
                (tenant_id, session_id, binding_id, int(allocation_gen)),
            ).fetchone()
            if prior_any is not None:
                if (
                    str(prior_any['cleanup_binding_id']) != clean_cb
                    or str(prior_any['authorization_ref']) != clean_auth
                ):
                    raise SandboxStateConflictError(
                        'sandbox-cleanup-duplicate-attempt-forbidden',
                        f'existing_obligation={prior_any["obligation_id"]} status={prior_any["status"]}',
                    )
                existing_handles = sorted(json.loads(str(prior_any['resource_handles_json'])))
                if existing_handles != handles:
                    raise SandboxStateConflictError(
                        'sandbox-cleanup-resource-handles-conflict',
                        f'existing={existing_handles} requested={handles}',
                    )
                return _row_to_cleanup(prior_any)
            self._conn.execute(
                """
                INSERT INTO sandbox_cleanup_obligations (
                    obligation_id, tenant_id, session_id, binding_id, allocation_gen,
                    cleanup_binding_id, authorization_ref, resource_handles_json,
                    status, attempts, last_http_status, deletion_receipt_id, last_error,
                    bp03_binding_auth_ref, bp03_effect_auth_ref, bp04_admission_ref,
                    provider_id, connection_revision, endpoint_origin, executor_identity,
                    remote_workspace_id, remote_generation, fencing_token, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, NULL, '', '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ob_id, tenant_id, session_id, binding_id, int(allocation_gen),
                    clean_cb, clean_auth, _canonical_json(handles),
                    str(bp03_binding_auth_ref or '')[:256],
                    str(bp03_effect_auth_ref or '')[:256],
                    str(bp04_admission_ref or '')[:256],
                    str(provider_id or '')[:128],
                    int(connection_revision),
                    str(endpoint_origin or '')[:256],
                    str(executor_identity or '')[:256],
                    str(remote_workspace_id or '')[:256],
                    rgen_text,
                    int(fencing_token),
                    now, now,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (ob_id,),
            ).fetchone()
            return _row_to_cleanup(row)

    def claim_cleanup_dispatch(self, *, obligation_id: str) -> Dict[str, Any]:
        """Single-dispatch CAS (`pending -> reconciling`): enforces live binding expiry & scope INSIDE write lock."""
        quarantined_err = ''
        claimed_doc: Optional[Dict[str, Any]] = None
        with self._write_tx():
            now = time.time()
            existing = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
            if str(existing['status']) != 'pending':
                raise SandboxStateConflictError(
                    'sandbox-cleanup-resend-forbidden', f'status={existing["status"]}'
                )
            if str(existing['provider_id'] or '').strip():
                ob_ws = str(existing['remote_workspace_id'] or '').strip()
                try:
                    ob_handles = json.loads(str(existing['resource_handles_json'] or '[]'))
                except Exception:
                    ob_handles = []
                if not ob_ws or not isinstance(ob_handles, list) or f'workspace:{ob_ws}' not in ob_handles:
                    quarantined_err = 'cleanup-resource-scope-mismatch'
                else:
                    cb_row = self._conn.execute(
                        'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                        (str(existing['cleanup_binding_id'] or ''),),
                    ).fetchone()
                    conn_row = self._conn.execute(
                        'SELECT config_revision, version FROM sandbox_connections WHERE tenant_id = ? AND connection_id = ?',
                        (str(existing['tenant_id']), str(existing['provider_id'])),
                    ).fetchone()
                    live_rev = int(conn_row['config_revision'] or conn_row['version']) if conn_row is not None else -1
                    ob_rev = int(existing['connection_revision'] or 0)
                    cb_valid = (
                        cb_row is not None
                        and str(cb_row['tenant_id']) == str(existing['tenant_id'])
                        and str(cb_row['connection_id']) == str(existing['provider_id'])
                        and int(cb_row['connection_revision']) == ob_rev
                        and live_rev == ob_rev
                        and str(cb_row['status']) == 'active'
                        and float(cb_row['revoked_at'] or 0.0) == 0.0
                        and float(cb_row['expires_at'] or 0.0) > now
                        and str(cb_row['bp03_binding_auth_ref']) == str(existing['bp03_binding_auth_ref'])
                        and str(cb_row['bp03_effect_auth_ref']) == str(existing['bp03_effect_auth_ref'])
                        and str(cb_row['bp04_admission_ref']) == str(existing['bp04_admission_ref'])
                        and str(cb_row['endpoint_origin']).lower() == str(existing['endpoint_origin']).lower()
                        and str(cb_row['executor_identity']).lower() == str(existing['executor_identity']).lower()
                    )
                    if not cb_valid:
                        quarantined_err = 'cleanup-binding-revoked-before-dispatch'
            if quarantined_err:
                self._conn.execute(
                    """
                    UPDATE sandbox_cleanup_obligations
                    SET status = 'quarantined', last_error = ?, updated_at = ?
                    WHERE obligation_id = ? AND status = 'pending'
                    """,
                    (quarantined_err, now, obligation_id),
                )
            else:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_cleanup_obligations
                    SET status = 'reconciling', attempts = attempts + 1, updated_at = ?
                    WHERE obligation_id = ? AND status = 'pending'
                    """,
                    (now, obligation_id),
                )
                if cur.rowcount != 1:
                    raise SandboxStateConflictError('sandbox-cleanup-resend-forbidden')
                row = self._conn.execute(
                    'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                    (obligation_id,),
                ).fetchone()
                claimed_doc = _row_to_cleanup(row)
        if quarantined_err:
            raise SandboxStateConflictError('sandbox-cleanup-binding-revoked-before-dispatch', quarantined_err)
        assert claimed_doc is not None
        return claimed_doc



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
        new_status = _evaluate_cleanup_status(
            verified_deleted=verified_deleted,
            http_status=http_status,
            deletion_receipt_id=deletion_receipt_id,
        )
        assert new_status in VALID_CLEANUP_STATUSES
        with self._write_tx():
            # Sample current time AFTER acquiring exclusive write lock so expirations during lock wait are enforced!
            now = time.time()
            existing = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            if existing is None:
                raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
            # Terminal states (`completed`, `quarantined`) cannot be overwritten by late callbacks.
            if str(existing['status']) != 'reconciling':
                raise SandboxStateConflictError(
                    'sandbox-cleanup-illegal-transition', f'{existing["status"]}->{new_status}'
                )
            eff_status = new_status
            eff_receipt = str(deletion_receipt_id or '')[:128]
            eff_error = str(error_code or '')[:256]
            # Atomically re-verify live unrevoked, unexpired CleanupExecutorBinding,
            # workspace scope in resource_handles, and connection revision INSIDE the locked transaction!
            if eff_status == 'completed' and str(existing['provider_id'] or '').strip():
                b_ref = str(existing['bp03_binding_auth_ref'] or '').strip()
                e_ref = str(existing['bp03_effect_auth_ref'] or '').strip()
                a_ref = str(existing['bp04_admission_ref'] or '').strip()
                ob_ws = str(existing['remote_workspace_id'] or '').strip()
                try:
                    handles_list = json.loads(str(existing['resource_handles_json'] or '[]'))
                except Exception:
                    handles_list = []
                scope_ok = bool(ob_ws and isinstance(handles_list, list) and f'workspace:{ob_ws}' in handles_list)
                auth_valid = bool(scope_ok and b_ref and e_ref and b_ref != e_ref and a_ref)
                if auth_valid:
                    cb_row = self._conn.execute(
                        """
                        SELECT cleanup_binding_id, expires_at FROM sandbox_cleanup_bindings
                        WHERE cleanup_binding_id = ?
                          AND tenant_id = ?
                          AND connection_id = ?
                          AND connection_revision = ?
                          AND LOWER(endpoint_origin) = LOWER(?)
                          AND LOWER(executor_identity) = LOWER(?)
                          AND bp03_binding_auth_ref = ?
                          AND bp03_effect_auth_ref = ?
                          AND bp04_admission_ref = ?
                          AND status = 'active'
                          AND revoked_at = 0.0
                          AND expires_at > ?
                        LIMIT 1
                        """,
                        (
                            str(existing['cleanup_binding_id'] or ''),
                            str(existing['tenant_id'] or ''),
                            str(existing['provider_id'] or ''),
                            int(existing['connection_revision'] or 0),
                            str(existing['endpoint_origin'] or ''),
                            str(existing['executor_identity'] or ''),
                            b_ref,
                            e_ref,
                            a_ref,
                            now,
                        ),
                    ).fetchone()
                    conn_row = self._conn.execute(
                        """
                        SELECT config_revision FROM sandbox_connections
                        WHERE tenant_id = ? AND connection_id = ?
                        LIMIT 1
                        """,
                        (str(existing['tenant_id'] or ''), str(existing['provider_id'] or '')),
                    ).fetchone()
                    if (
                        cb_row is None
                        or float(cb_row['expires_at'] or 0.0) <= time.time()
                        or conn_row is None
                        or int(conn_row['config_revision'] or 0) != int(existing['connection_revision'] or 0)
                    ):
                        auth_valid = False
                if not auth_valid:
                    eff_status = 'quarantined'
                    eff_receipt = ''
                    eff_error = 'cleanup-resource-scope-mismatch' if not scope_ok else 'cleanup-binding-revoked-before-commit'
            cur = self._conn.execute(
                """
                UPDATE sandbox_cleanup_obligations
                SET status = ?, last_http_status = ?, deletion_receipt_id = ?, last_error = ?, updated_at = ?
                WHERE obligation_id = ? AND status = 'reconciling'
                """,
                (eff_status, http_status, eff_receipt, eff_error, time.time(), obligation_id),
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

    def get_cleanup_obligation(self, *, obligation_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            return _row_to_cleanup(row) if row is not None else None

    def list_due_cleanup_obligations(
        self,
        *,
        statuses: Sequence[str] = ('pending', 'reconciling'),
        limit: int = 64,
    ) -> List[Dict[str, Any]]:
        clean = [s for s in statuses if s in VALID_CLEANUP_STATUSES]
        if not clean:
            return []
        placeholders = ','.join('?' for _ in clean)
        lim = max(1, min(int(limit), 256))
        with self._lock:
            rows = self._conn.execute(
                f'SELECT * FROM sandbox_cleanup_obligations WHERE status IN ({placeholders}) ORDER BY updated_at ASC LIMIT ?',
                (*clean, lim),
            ).fetchall()
            return [_row_to_cleanup(r) for r in rows]

    def mark_cleanup_quarantined(self, *, obligation_id: str, error_code: str = '') -> Dict[str, Any]:
        now = time.time()
        with self._write_tx():
            cur = self._conn.execute(
                """
                UPDATE sandbox_cleanup_obligations
                SET status = 'quarantined', last_error = ?, updated_at = ?
                WHERE obligation_id = ? AND status IN ('pending', 'reconciling')
                """,
                (str(error_code or 'cleanup-quarantined')[:256], now, obligation_id),
            )
            if cur.rowcount != 1:
                raise SandboxStateConflictError('sandbox-cleanup-illegal-transition')
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = ?',
                (obligation_id,),
            ).fetchone()
            return _row_to_cleanup(row)

    def issue_cleanup_binding(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        provider_id: str,
        connection_revision: int,
        endpoint_origin: str,
        executor_identity: str,
        bp03_binding_auth_ref: str,
        bp03_effect_auth_ref: str,
        bp04_admission_ref: str,
        issued_by: str = 'system',
        ttl_seconds: float = 86400.0 * 30.0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        for label, val in (
            ('provider_id', provider_id),
            ('endpoint_origin', endpoint_origin),
            ('executor_identity', executor_identity),
            ('bp03_binding_auth_ref', bp03_binding_auth_ref),
            ('bp03_effect_auth_ref', bp03_effect_auth_ref),
            ('bp04_admission_ref', bp04_admission_ref),
        ):
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f'sandbox-cleanup-binding-missing-{label}')
        if bp03_binding_auth_ref.strip() == bp03_effect_auth_ref.strip():
            raise ValueError('sandbox-cleanup-binding-distinct-bp03-refs-required')
        ts = time.time() if now is None else float(now)
        exp = ts + max(60.0, float(ttl_seconds))
        rev = int(connection_revision)
        if rev <= 0:
            raise ValueError('sandbox-cleanup-binding-invalid-revision')
        with self._write_tx():
            existing = self._conn.execute(
                """
                SELECT * FROM sandbox_cleanup_bindings
                WHERE tenant_id = ? AND connection_id = ? AND status = 'active'
                  AND revoked_at = 0.0 AND expires_at > ?
                ORDER BY issued_at DESC LIMIT 1
                """,
                (tenant_id, connection_id, ts),
            ).fetchone()
            if existing is not None:
                if (
                    int(existing['connection_revision']) == rev
                    and str(existing['provider_id']) == provider_id.strip()
                    and str(existing['endpoint_origin']) == endpoint_origin.strip()
                    and str(existing['executor_identity']) == executor_identity.strip()
                    and str(existing['bp04_admission_ref']) == bp04_admission_ref.strip()
                ):
                    return dict(existing)
                self._conn.execute(
                    """
                    UPDATE sandbox_cleanup_bindings
                    SET status = 'revoked', revoked_at = ?, revoked_reason = 'superseded'
                    WHERE tenant_id = ? AND connection_id = ? AND status = 'active'
                    """,
                    (ts, tenant_id, connection_id),
                )
            cb_id = f'clnb_{secrets.token_hex(12)}'
            self._conn.execute(
                """
                INSERT INTO sandbox_cleanup_bindings (
                    cleanup_binding_id, tenant_id, connection_id, provider_id,
                    connection_revision, endpoint_origin, executor_identity,
                    bp03_binding_auth_ref, bp03_effect_auth_ref, bp04_admission_ref,
                    status, issued_by, issued_at, expires_at, revoked_at, revoked_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, 0.0, '')
                """,
                (
                    cb_id, tenant_id, connection_id, provider_id.strip(), rev,
                    endpoint_origin.strip(), executor_identity.strip(),
                    bp03_binding_auth_ref.strip(), bp03_effect_auth_ref.strip(),
                    bp04_admission_ref.strip(), str(issued_by or 'system')[:128], ts, exp,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                (cb_id,),
            ).fetchone()
            return dict(row)

    def get_cleanup_binding(self, *, cleanup_binding_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                (cleanup_binding_id,),
            ).fetchone()
            return dict(row) if row is not None else None

    def get_active_cleanup_binding(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        connection_revision: Optional[int] = None,
        cleanup_binding_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)
        with self._lock:
            if cleanup_binding_id:
                row = self._conn.execute(
                    """
                    SELECT * FROM sandbox_cleanup_bindings
                    WHERE cleanup_binding_id = ? AND tenant_id = ? AND connection_id = ?
                      AND status = 'active' AND revoked_at = 0.0 AND expires_at > ?
                    """,
                    (cleanup_binding_id, tenant_id, connection_id, ts),
                ).fetchone()
            else:
                row = self._conn.execute(
                    """
                    SELECT * FROM sandbox_cleanup_bindings
                    WHERE tenant_id = ? AND connection_id = ?
                      AND status = 'active' AND revoked_at = 0.0 AND expires_at > ?
                    ORDER BY connection_revision DESC, issued_at DESC LIMIT 1
                    """,
                    (tenant_id, connection_id, ts),
                ).fetchone()
            if row is None:
                return None
            if connection_revision is not None and int(row['connection_revision']) != int(connection_revision):
                return None
            return dict(row)

    def revoke_cleanup_bindings(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        cleanup_binding_id: Optional[str] = None,
        reason: str = 'revoked',
        now: Optional[float] = None,
    ) -> int:
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            if cleanup_binding_id:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_cleanup_bindings
                    SET status = 'revoked', revoked_at = ?, revoked_reason = ?
                    WHERE cleanup_binding_id = ? AND tenant_id = ? AND connection_id = ? AND status = 'active'
                    """,
                    (ts, str(reason or 'revoked')[:128], cleanup_binding_id, tenant_id, connection_id),
                )
            else:
                cur = self._conn.execute(
                    """
                    UPDATE sandbox_cleanup_bindings
                    SET status = 'revoked', revoked_at = ?, revoked_reason = ?
                    WHERE tenant_id = ? AND connection_id = ? AND status = 'active'
                    """,
                    (ts, str(reason or 'revoked')[:128], tenant_id, connection_id),
                )
            return int(cur.rowcount or 0)

    def issue_hitl_approval(
        self,
        *,
        tenant_id: str,
        session_id: str,
        principal_id: str,
        operation_id: str,
        capability: str,
        access_mode: str,
        approved_by: str,
        reason: str = '',
        ttl_seconds: float = 300.0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, min(float(ttl_seconds), 3600.0))
        app_id = f'hitl_{secrets.token_hex(12)}'
        with self._write_tx():
            self._conn.execute(
                """
                INSERT INTO sandbox_hitl_approvals (
                    approval_id, tenant_id, session_id, principal_id,
                    operation_id, capability, access_mode, approved_by,
                    reason, issued_at, expires_at, consumed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0)
                """,
                (
                    app_id, tenant_id, session_id, principal_id,
                    operation_id.strip(), capability.strip(), access_mode.strip().lower(),
                    str(approved_by or principal_id)[:128], str(reason or '')[:240], ts, exp,
                ),
            )
            row = self._conn.execute(
                'SELECT * FROM sandbox_hitl_approvals WHERE approval_id = ?',
                (app_id,),
            ).fetchone()
            return dict(row)

    def verify_and_consume_hitl_approval(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        session_id: str,
        principal_id: str,
        operation_id: str,
        capability: str,
        access_mode: str,
        now: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        if not isinstance(approval_id, str) or not approval_id.strip():
            return None
        ts = time.time() if now is None else float(now)
        with self._write_tx():
            cur = self._conn.execute(
                """
                UPDATE sandbox_hitl_approvals
                SET consumed_at = ?
                WHERE approval_id = ? AND tenant_id = ? AND session_id = ?
                  AND principal_id = ? AND operation_id = ? AND capability = ?
                  AND access_mode = ? AND consumed_at = 0.0 AND expires_at > ?
                """,
                (
                    ts, approval_id.strip(), tenant_id, session_id,
                    principal_id, operation_id.strip(), capability.strip(),
                    access_mode.strip().lower(), ts,
                ),
            )
            if cur.rowcount != 1:
                return None
            row = self._conn.execute(
                'SELECT * FROM sandbox_hitl_approvals WHERE approval_id = ?',
                (approval_id.strip(),),
            ).fetchone()
            return dict(row) if row is not None else None

    # ── Multi-Replica Slot Grants (Atomic 32 Quota), CTK, Formal Admission, Explicit Grants & Compensations ──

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
                remote_workspace_id, last_activity_at, remote_generation, hibernation_gen,
                state_version, lifecycle_op_id, lifecycle_op_expires_at, created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, 'allocating', 1, 1, $11, $12, '0', '0', 1, '', 0, $12, $12)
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
        remote_generation: Optional[int] = None,
        touch_activity: bool = False,
    ) -> Dict[str, Any]:
        if new_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{new_state}')
        rem_gen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 AND allocation_gen = $3 FOR UPDATE',
                        tenant_id, session_id, int(expected_allocation_gen),
                    )
                    if existing is None:
                        raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
                    ex = dict(existing)
                    if str(ex.get('lifecycle_op_id') or '').strip():
                        raise SandboxStateConflictError(
                            'sandbox-binding-lifecycle-reservation-active',
                            f'op={ex.get("lifecycle_op_id")}',
                        )
                    cur_state = str(ex['state'])
                    if new_state != cur_state:
                        if new_state not in VALID_BINDING_TRANSITIONS.get(cur_state, frozenset()):
                            raise SandboxStateConflictError(
                                'sandbox-binding-illegal-transition', f'{cur_state}->{new_state}'
                            )
                    elif cur_state in ('workspace_lost', 'revoked'):
                        raise SandboxStateConflictError(
                            'sandbox-binding-illegal-transition', f'{cur_state}->{new_state}'
                        )
                    cur_rgen = parse_uint64_text(ex.get('remote_generation') or '0')
                    if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                        raise SandboxStateConflictError(
                            'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                        )
                    next_ws = remote_workspace_id if remote_workspace_id is not None else str(ex.get('remote_workspace_id') or '')
                    next_rgen = rem_gen_text if rem_gen_text is not None else str(ex.get('remote_generation') or '0')
                    next_act = now if (touch_activity or new_state == 'active') else float(ex.get('last_activity_at') or ex['updated_at'])
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = $1, remote_workspace_id = $2, remote_generation = $3,
                            last_activity_at = $4, state_version = state_version + 1, updated_at = $5
                        WHERE tenant_id = $6 AND session_id = $7 AND allocation_gen = $8 AND state = $9 AND lifecycle_op_id = ''
                        RETURNING *
                        """,
                        new_state, next_ws, next_rgen, next_act, now,
                        tenant_id, session_id, int(expected_allocation_gen), cur_state,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
                    return _row_to_binding(dict(row))

        return self._run(_op())

    async def _assert_session_unblocked_for_reset_pg(self, conn: Any, tenant_id: str, session_id: str, *, now: float, ignore_op_id: str = '') -> None:
        frozen_op = await conn.fetchrow(
            """
            SELECT operation_id, status FROM sandbox_operations
            WHERE tenant_id = $1 AND session_id = $2
              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
              AND operation_id != $3
            LIMIT 1
            """,
            tenant_id, session_id, ignore_op_id,
        )
        if frozen_op is not None:
            code = (
                'sandbox-scope-frozen-outcome-unknown'
                if str(frozen_op['status']) == 'outcome_unknown'
                else 'sandbox-scope-frozen-inflight-operation'
            )
            raise SandboxOperationFrozenError(
                code, blocking_operation_id=str(frozen_op['operation_id'])
            )
        blocking_cln = await conn.fetchrow(
            """
            SELECT obligation_id, status FROM sandbox_cleanup_obligations
            WHERE tenant_id = $1 AND session_id = $2
              AND status IN ('pending', 'reconciling', 'quarantined')
            LIMIT 1
            """,
            tenant_id, session_id,
        )
        if blocking_cln is not None:
            raise SandboxStateConflictError(
                'sandbox-reset-blocked-by-cleanup-obligation',
                f'obligation={blocking_cln["obligation_id"]} status={blocking_cln["status"]}',
            )
        active_lease = await conn.fetchrow(
            'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3 LIMIT 1',
            tenant_id, session_id, now,
        )
        if active_lease is not None:
            raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy')

    def claim_reset_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        lease_expires_at: float,
        request_ref: Optional[str] = None,
        args_digest: str = 'reset',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)
        req_ref = request_ref or f'reset:{lifecycle_op_id}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    if existing is None:
                        raise KeyError(f'sandbox-binding-not-found:{tenant_id}:{session_id}')
                    ex = dict(existing)
                    if str(ex.get('lifecycle_op_id') or ''):
                        raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy')
                    await self._assert_session_unblocked_for_reset_pg(conn, tenant_id, session_id, now=ts)
                    await conn.execute(
                        """
                        INSERT INTO sandbox_operations (
                            operation_id, tenant_id, session_id, request_ref, binding_id,
                            allocation_gen, fencing_token, operation_kind, args_digest,
                            status, remote_operation_id, result_json, error_code,
                            reconciled_by, reconciliation_note, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'sandbox.workspace.reset', $8, 'pending', '', '', '', '', '', $9, $9)
                        """,
                        lifecycle_op_id, tenant_id, session_id, req_ref, str(ex['binding_id']),
                        int(ex['allocation_gen']), int(ex['fencing_token']), args_digest, ts,
                    )
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET lifecycle_op_id = $1, lifecycle_op_expires_at = $2,
                            state_version = state_version + 1, updated_at = $3
                        WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6 AND state_version = $7
                        RETURNING *
                        """,
                        lifecycle_op_id, float(lease_expires_at), ts,
                        tenant_id, session_id, int(ex['allocation_gen']), int(ex.get('state_version') or 1),
                    )
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def abort_reset_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                            state_version = state_version + 1, updated_at = $1
                        WHERE tenant_id = $2 AND session_id = $3 AND lifecycle_op_id = $4
                        RETURNING *
                        """,
                        ts, tenant_id, session_id, lifecycle_op_id,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-reset-reservation-mismatch')
                    await conn.execute(
                        "UPDATE sandbox_operations SET status = 'failed', error_code = $1, updated_at = $2 WHERE operation_id = $3 AND status = 'pending'",
                        str(error_code or 'reset-aborted')[:256], ts, lifecycle_op_id,
                    )
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def mark_reset_outcome_unknown(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 AND lifecycle_op_id = $3 FOR UPDATE',
                        tenant_id, session_id, lifecycle_op_id,
                    )
                    if existing is None:
                        raise SandboxStateConflictError('sandbox-reset-reservation-mismatch')
                    await conn.execute(
                        "UPDATE sandbox_operations SET status = 'outcome_unknown', error_code = $1, updated_at = $2 WHERE operation_id = $3 AND status IN ('pending', 'accepted', 'running')",
                        str(error_code or 'sandbox-reset-outcome-unknown')[:256], ts, lifecycle_op_id,
                    )
                    return _row_to_binding(dict(existing))

        return self._run(_op())

    def commit_rebind_after_reset(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        connection_id: str,
        connection_revision: int,
        adapter_kind: str,
        approved_profiles: Sequence[str],
        network_policy_ref: str,
        guarantee_tier: str,
        endpoint_fencing_proven: bool,
        remote_workspace_id: str = '',
        remote_generation: int = 0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        rgen_text = format_uint64_text(remote_generation)
        ts = time.time() if now is None else float(now)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET connection_id = $1,
                            connection_revision = $2,
                            adapter_kind = $3,
                            approved_profiles_json = $4::jsonb,
                            network_policy_ref = $5,
                            guarantee_tier = $6,
                            endpoint_fencing_proven = $7,
                            state = 'active',
                            allocation_gen = allocation_gen + 1,
                            fencing_token = fencing_token + 1,
                            remote_workspace_id = $8,
                            remote_generation = $9,
                            hibernation_gen = '0',
                            last_activity_at = $10,
                            state_version = state_version + 1,
                            lifecycle_op_id = '',
                            lifecycle_op_expires_at = 0,
                            updated_at = $10
                        WHERE tenant_id = $11 AND session_id = $12
                          AND allocation_gen = $13 AND state_version = $14 AND lifecycle_op_id = $15
                        RETURNING *
                        """,
                        connection_id, int(connection_revision), adapter_kind,
                        _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, bool(endpoint_fencing_proven),
                        str(remote_workspace_id or ''), rgen_text, ts,
                        tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id,
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-reset-commit-cas-mismatch')
                    await conn.execute(
                        "UPDATE sandbox_operations SET status = 'completed', updated_at = $1 WHERE operation_id = $2 AND status = 'pending'",
                        ts, lifecycle_op_id,
                    )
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
        remote_generation: int = 0,
    ) -> Dict[str, Any]:
        norm_profiles = _validate_profiles(approved_profiles)
        rgen_text = format_uint64_text(remote_generation)
        now = time.time()
        binding_id = f'sbb_{secrets.token_hex(12)}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await self._assert_session_unblocked_for_reset_pg(conn, tenant_id, session_id, now=now)
                    # Atomic CAS upsert: preserves positional $1..$12 order for mock compatibility while adding $13 remote_generation.
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_bindings (
                            tenant_id, session_id, binding_id, connection_id, connection_revision,
                            adapter_kind, approved_profiles_json, network_policy_ref, guarantee_tier,
                            endpoint_fencing_proven, state, allocation_gen, fencing_token,
                            remote_workspace_id, last_activity_at, remote_generation, hibernation_gen,
                            state_version, lifecycle_op_id, lifecycle_op_expires_at, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, 'allocating', 1, 1, $11, $12, $13, '0', 1, '', 0, $12, $12)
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
                            last_activity_at = EXCLUDED.last_activity_at,
                            remote_generation = EXCLUDED.remote_generation,
                            hibernation_gen = '0',
                            state_version = sandbox_bindings.state_version + 1,
                            lifecycle_op_id = '',
                            lifecycle_op_expires_at = 0,
                            updated_at = EXCLUDED.updated_at
                        RETURNING *
                        """,
                        tenant_id, session_id, binding_id, connection_id, int(connection_revision),
                        adapter_kind, _canonical_json(list(norm_profiles)), str(network_policy_ref or ''),
                        guarantee_tier, bool(endpoint_fencing_proven), str(remote_workspace_id or ''), now, rgen_text,
                    )
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def begin_convergence_reservation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        lifecycle_op_id: str,
        lease_expires_at: float,
        args_digest: str,
        ignore_operation_id: str = '',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Atomically acquire durable convergence reservation + ledger op in PG18 BEFORE any 409 attach."""

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b_raw = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    ts = time.time() if now is None else float(now)
                    if b_raw is None or int(b_raw['allocation_gen']) != int(expected_allocation_gen):
                        raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
                    b = dict(b_raw)
                    cur_state = str(b['state'])
                    lop = str(b.get('lifecycle_op_id') or '')
                    if lop and lop != str(ignore_operation_id or ''):
                        raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
                    allowed_states = (
                        ('allocating', 'active', 'revoked', 'workspace_lost')
                        if (ignore_operation_id and lop == str(ignore_operation_id))
                        else ('allocating', 'active')
                    )
                    if cur_state not in allowed_states:
                        raise SandboxStateConflictError('sandbox-converge-illegal-state', f'state={cur_state}')
                    if ignore_operation_id:
                        frozen = await conn.fetchrow(
                            """
                            SELECT operation_id, status FROM sandbox_operations
                            WHERE tenant_id = $1 AND session_id = $2 AND operation_id != $3
                              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                            LIMIT 1
                            """,
                            tenant_id, session_id, str(ignore_operation_id),
                        )
                    else:
                        frozen = await conn.fetchrow(
                            """
                            SELECT operation_id, status FROM sandbox_operations
                            WHERE tenant_id = $1 AND session_id = $2
                              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                            LIMIT 1
                            """,
                            tenant_id, session_id,
                        )
                    if frozen is not None:
                        code = (
                            'sandbox-scope-frozen-outcome-unknown'
                            if str(frozen['status']) == 'outcome_unknown'
                            else 'sandbox-scope-frozen-inflight-operation'
                        )
                        raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
                    blocking_cln = await conn.fetchrow(
                        """
                        SELECT obligation_id FROM sandbox_cleanup_obligations
                        WHERE tenant_id = $1 AND session_id = $2
                          AND status IN ('pending', 'reconciling', 'quarantined')
                        LIMIT 1
                        """,
                        tenant_id, session_id,
                    )
                    if blocking_cln is not None:
                        raise SandboxStateConflictError('sandbox-converge-blocked-by-cleanup')
                    if not ignore_operation_id:
                        await conn.execute(
                            """
                            INSERT INTO sandbox_operations (
                                operation_id, tenant_id, session_id, request_ref, binding_id,
                                allocation_gen, fencing_token, operation_kind, args_digest,
                                status, remote_operation_id, result_json, error_code,
                                reconciled_by, reconciliation_note, created_at, updated_at
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, 'sandbox.workspace.converge', $8, 'running', '', '', '', '', '', $9, $9)
                            """,
                            lifecycle_op_id, tenant_id, session_id, f'converge:{lifecycle_op_id}',
                            str(b['binding_id']), int(b['allocation_gen']), int(b['fencing_token']),
                            str(args_digest or '')[:256], ts,
                        )
                        row = await conn.fetchrow(
                            """
                            UPDATE sandbox_bindings
                            SET lifecycle_op_id = $1,
                                lifecycle_op_expires_at = $2,
                                state_version = state_version + 1,
                                updated_at = $3
                            WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6 AND state = $7 AND lifecycle_op_id = ''
                            RETURNING *
                            """,
                            lifecycle_op_id, float(lease_expires_at), ts, tenant_id, session_id, int(expected_allocation_gen), cur_state,
                        )
                        if row is None:
                            raise SandboxStateConflictError('sandbox-converge-reservation-conflict')
                        return _row_to_binding(dict(row))
                    return _row_to_binding(b)

        return self._run(_op())

    def abort_or_freeze_convergence(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lifecycle_op_id: str,
        dispatched: bool,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> None:
        target_status = 'outcome_unknown' if dispatched else 'failed'

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    ts = time.time() if now is None else float(now)
                    await conn.execute(
                        """
                        UPDATE sandbox_operations
                        SET status = $1, error_code = $2, updated_at = $3
                        WHERE operation_id = $4 AND status IN ('pending', 'accepted', 'running')
                        """,
                        target_status, str(error_code or '')[:256], ts, lifecycle_op_id,
                    )
                    await conn.execute(
                        """
                        UPDATE sandbox_bindings
                        SET lifecycle_op_id = '', lifecycle_op_expires_at = 0.0,
                            state_version = state_version + 1, updated_at = $1
                        WHERE tenant_id = $2 AND session_id = $3 AND lifecycle_op_id = $4
                        """,
                        ts, tenant_id, session_id, lifecycle_op_id,
                    )

        self._run(_op())

    def commit_converged_binding(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        remote_workspace_id: str,
        remote_generation: int,
        connection_id: str = '',
        connection_revision: int = 0,
        ignore_operation_id: str = '',
        convergence_op_id: str = '',
    ) -> Dict[str, Any]:
        """Atomically re-verify scope freedom, complete convergence op & attach converged 409 workspace in ONE PG tx."""
        rws = str(remote_workspace_id or '').strip()
        if not rws:
            raise ValueError('sandbox-converge-missing-workspace-id')
        rgen = parse_uint64_text(remote_generation)
        if rgen <= 0:
            raise ValueError('sandbox-converge-missing-generation')
        active_op_id = str(convergence_op_id or ignore_operation_id or '')

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b_raw = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    now = time.time()
                    if b_raw is None or int(b_raw['allocation_gen']) != int(expected_allocation_gen):
                        raise SandboxStateConflictError('sandbox-binding-generation-mismatch')
                    b = dict(b_raw)
                    cur_state = str(b['state'])
                    if cur_state not in ('allocating', 'active'):
                        raise SandboxStateConflictError('sandbox-converge-illegal-state', f'state={cur_state}')
                    lop = str(b.get('lifecycle_op_id') or '')
                    if active_op_id:
                        if lop and lop != active_op_id:
                            raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
                    elif lop:
                        raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'op={lop}')
                    if connection_id and (
                        str(b.get('connection_id') or '') != str(connection_id)
                        or (int(connection_revision) > 0 and int(b.get('connection_revision') or 0) != int(connection_revision))
                    ):
                        raise SandboxStateConflictError('sandbox-converge-connection-mismatch')
                    if active_op_id:
                        frozen = await conn.fetchrow(
                            """
                            SELECT operation_id, status FROM sandbox_operations
                            WHERE tenant_id = $1 AND session_id = $2 AND operation_id != $3
                              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                            LIMIT 1
                            """,
                            tenant_id, session_id, active_op_id,
                        )
                    else:
                        frozen = await conn.fetchrow(
                            """
                            SELECT operation_id, status FROM sandbox_operations
                            WHERE tenant_id = $1 AND session_id = $2
                              AND status IN ('pending', 'accepted', 'running', 'outcome_unknown')
                            LIMIT 1
                            """,
                            tenant_id, session_id,
                        )
                    if frozen is not None:
                        code = (
                            'sandbox-scope-frozen-outcome-unknown'
                            if str(frozen['status']) == 'outcome_unknown'
                            else 'sandbox-scope-frozen-inflight-operation'
                        )
                        raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
                    blocking_cln = await conn.fetchrow(
                        """
                        SELECT obligation_id FROM sandbox_cleanup_obligations
                        WHERE tenant_id = $1 AND session_id = $2
                          AND status IN ('pending', 'reconciling', 'quarantined')
                        LIMIT 1
                        """,
                        tenant_id, session_id,
                    )
                    if blocking_cln is not None:
                        raise SandboxStateConflictError('sandbox-converge-blocked-by-cleanup')
                    if convergence_op_id:
                        op_done = await conn.fetchrow(
                            """
                            UPDATE sandbox_operations
                            SET status = 'completed', updated_at = $1
                            WHERE operation_id = $2 AND status IN ('pending', 'accepted', 'running')
                            RETURNING operation_id
                            """,
                            now, convergence_op_id,
                        )
                        if op_done is None:
                            raise SandboxStateConflictError('sandbox-converge-op-not-active')
                        row = await conn.fetchrow(
                            """
                            UPDATE sandbox_bindings
                            SET state = 'active',
                                remote_workspace_id = $1,
                                remote_generation = $2,
                                lifecycle_op_id = '',
                                lifecycle_op_expires_at = 0.0,
                                state_version = state_version + 1,
                                last_activity_at = $3,
                                updated_at = $3
                            WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6 AND state = $7 AND lifecycle_op_id = $8
                            RETURNING *
                            """,
                            rws, str(rgen), now, tenant_id, session_id, int(expected_allocation_gen), cur_state, convergence_op_id,
                        )
                    else:
                        row = await conn.fetchrow(
                            """
                            UPDATE sandbox_bindings
                            SET state = 'active',
                                remote_workspace_id = $1,
                                remote_generation = $2,
                                state_version = state_version + 1,
                                last_activity_at = $3,
                                updated_at = $3
                            WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6 AND state = $7
                            RETURNING *
                            """,
                            rws, str(rgen), now, tenant_id, session_id, int(expected_allocation_gen), cur_state,
                        )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-converge-cas-conflict')
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def begin_lifecycle_operation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        operation_kind: str,
        request_ref: str,
        args_digest: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        lease_expires_at: float,
        idle_before_ts: Optional[float] = None,
        ignore_lease_id: str = '',
        now: Optional[float] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        if operation_kind not in _LIFECYCLE_OP_SOURCE_STATES:
            raise ValueError(f'sandbox-invalid-lifecycle-operation:{operation_kind}')
        req_source, target_mid_state = _LIFECYCLE_OP_SOURCE_STATES[operation_kind]
        ign_lid = str(ignore_lease_id or '').strip()

        async def _op() -> Tuple[Dict[str, Any], Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b_raw = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    # Sample wall-clock time AFTER acquiring row lock so leases expiring
                    # during lock wait never spuriously reject lifecycle transitions.
                    ts = time.time() if now is None else float(now)
                    if b_raw is None:
                        raise SandboxStateConflictError('sandbox-binding-version-mismatch')
                    b = dict(b_raw)
                    if int(b['allocation_gen']) != int(expected_allocation_gen) or int(b.get('state_version') or 1) != int(expected_state_version):
                        raise SandboxStateConflictError('sandbox-binding-version-mismatch')
                    if str(b.get('lifecycle_op_id') or ''):
                        raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy')
                    if str(b['state']) != req_source:
                        raise SandboxStateConflictError('sandbox-lifecycle-illegal-source-state')
                    if operation_kind == 'sandbox.workspace.hibernate':
                        if idle_before_ts is not None:
                            eff_act = max(float(b.get('last_activity_at') or 0.0), float(b.get('updated_at') or 0.0), float(b.get('created_at') or 0.0))
                            if eff_act > float(idle_before_ts):
                                raise SandboxStateConflictError('sandbox-workspace-not-idle')
                        if ign_lid:
                            active_lease = await conn.fetchrow(
                                'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3 AND lease_id != $4 LIMIT 1',
                                tenant_id, session_id, ts, ign_lid,
                            )
                        else:
                            active_lease = await conn.fetchrow(
                                'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3 LIMIT 1',
                                tenant_id, session_id, ts,
                            )
                        if active_lease is not None:
                            raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
                    elif operation_kind == 'sandbox.capability.detach':
                        if ign_lid:
                            active_lease = await conn.fetchrow(
                                'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3 AND lease_id != $4 LIMIT 1',
                                tenant_id, session_id, ts, ign_lid,
                            )
                        else:
                            active_lease = await conn.fetchrow(
                                'SELECT lease_id FROM sandbox_activity_leases WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3 LIMIT 1',
                                tenant_id, session_id, ts,
                            )
                        if active_lease is not None:
                            raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
                    elif operation_kind == 'sandbox.capability.attach':
                        if ign_lid:
                            active_lease = await conn.fetchrow(
                                """
                                SELECT lease_id FROM sandbox_activity_leases
                                WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3
                                  AND lease_kind NOT IN ('turn', 'turn_stream')
                                  AND lease_id != $4
                                LIMIT 1
                                """,
                                tenant_id, session_id, ts, ign_lid,
                            )
                        else:
                            active_lease = await conn.fetchrow(
                                """
                                SELECT lease_id FROM sandbox_activity_leases
                                WHERE tenant_id = $1 AND session_id = $2 AND expires_at > $3
                                  AND lease_kind NOT IN ('turn', 'turn_stream')
                                LIMIT 1
                                """,
                                tenant_id, session_id, ts,
                            )
                        if active_lease is not None:
                            raise SandboxStateConflictError('sandbox-workspace-active-foreground-lease')
                    frozen = await conn.fetchrow(
                        "SELECT operation_id, status FROM sandbox_operations WHERE tenant_id = $1 AND session_id = $2 AND status IN ('pending', 'accepted', 'running', 'outcome_unknown') LIMIT 1",
                        tenant_id, session_id,
                    )
                    if frozen is not None:
                        code = 'sandbox-scope-frozen-outcome-unknown' if str(frozen['status']) == 'outcome_unknown' else 'sandbox-scope-frozen-inflight-operation'
                        raise SandboxOperationFrozenError(code, blocking_operation_id=str(frozen['operation_id']))
                    blocking_cln = await conn.fetchrow(
                        "SELECT obligation_id FROM sandbox_cleanup_obligations WHERE tenant_id = $1 AND session_id = $2 AND status IN ('pending', 'reconciling', 'quarantined') LIMIT 1",
                        tenant_id, session_id,
                    )
                    if blocking_cln is not None:
                        raise SandboxStateConflictError('sandbox-lifecycle-blocked-by-cleanup')
                    op_row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_operations (
                            operation_id, tenant_id, session_id, request_ref, binding_id,
                            allocation_gen, fencing_token, operation_kind, args_digest,
                            status, remote_operation_id, result_json, error_code,
                            reconciled_by, reconciliation_note, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 'pending', '', '', '', '', '', $10, $10)
                        RETURNING *
                        """,
                        lifecycle_op_id, tenant_id, session_id, request_ref, str(b['binding_id']),
                        int(b['allocation_gen']), int(b['fencing_token']), operation_kind, args_digest, ts,
                    )
                    b_updated = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = $1, lifecycle_op_id = $2, lifecycle_op_expires_at = $3,
                            state_version = state_version + 1, updated_at = $4
                        WHERE tenant_id = $5 AND session_id = $6 AND allocation_gen = $7 AND state_version = $8
                        RETURNING *
                        """,
                        target_mid_state, lifecycle_op_id, float(lease_expires_at), ts,
                        tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version),
                    )
                    return _row_to_binding(dict(b_updated)), _row_to_operation(dict(op_row))

        return self._run(_op())

    def complete_lifecycle_operation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        expected_state_version: int,
        lifecycle_op_id: str,
        target_binding_state: str,
        op_status: str,
        remote_operation_id: str = '',
        hibernation_gen: Optional[int] = None,
        remote_generation: Optional[int] = None,
        result_payload: Optional[Mapping[str, Any]] = None,
        error_code: str = '',
        now: Optional[float] = None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        if target_binding_state not in VALID_BINDING_STATES:
            raise ValueError(f'sandbox-invalid-binding-state:{target_binding_state}')
        if op_status not in VALID_OPERATION_STATUSES:
            raise ValueError(f'sandbox-invalid-operation-status:{op_status}')
        hgen_text = format_uint64_text(hibernation_gen) if hibernation_gen is not None else None
        rgen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        res_json = _canonical_json(result_payload) if result_payload is not None else ''
        ts = time.time() if now is None else float(now)
        keep_frozen = op_status in _FREEZING_OP_STATUSES

        async def _op() -> Tuple[Dict[str, Any], Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b_raw = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_bindings
                        WHERE tenant_id = $1 AND session_id = $2
                          AND allocation_gen = $3 AND state_version = $4 AND lifecycle_op_id = $5
                        FOR UPDATE
                        """,
                        tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id,
                    )
                    if b_raw is None:
                        raise SandboxStateConflictError('sandbox-lifecycle-complete-cas-mismatch')
                    b = dict(b_raw)
                    cur_hgen = parse_uint64_text(b.get('hibernation_gen') or '0')
                    cur_rgen = parse_uint64_text(b.get('remote_generation') or '0')
                    if hibernation_gen is not None:
                        if hibernation_gen < cur_hgen:
                            raise SandboxStateConflictError(
                                'sandbox-stale-hibernation-generation', f'{hibernation_gen}<{cur_hgen}'
                            )
                        if target_binding_state == 'hibernated' and op_status == 'completed' and hibernation_gen <= 0:
                            raise SandboxStateConflictError('sandbox-invalid-hibernation-generation')
                    if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                        raise SandboxStateConflictError(
                            'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                        )
                    next_hgen = hgen_text if hgen_text is not None else str(b.get('hibernation_gen') or '0')
                    next_rgen = rgen_text if rgen_text is not None else str(b.get('remote_generation') or '0')
                    next_act = ts if target_binding_state == 'active' else float(b.get('last_activity_at') or b['updated_at'])
                    next_op_id = lifecycle_op_id if keep_frozen else ''
                    next_exp = float(b.get('lifecycle_op_expires_at') or 0.0) if keep_frozen else 0.0
                    b_updated = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = $1, hibernation_gen = $2, remote_generation = $3,
                            last_activity_at = $4, lifecycle_op_id = $5, lifecycle_op_expires_at = $6,
                            state_version = state_version + 1, updated_at = $7
                        WHERE tenant_id = $8 AND session_id = $9
                          AND allocation_gen = $10 AND state_version = $11 AND lifecycle_op_id = $12
                        RETURNING *
                        """,
                        target_binding_state, next_hgen, next_rgen, next_act, next_op_id, next_exp, ts,
                        tenant_id, session_id, int(expected_allocation_gen), int(expected_state_version), lifecycle_op_id,
                    )
                    if b_updated is None:
                        raise SandboxStateConflictError('sandbox-lifecycle-complete-cas-mismatch')
                    op_row = await conn.fetchrow(
                        """
                        UPDATE sandbox_operations
                        SET status = $1, remote_operation_id = $2, result_json = $3, error_code = $4, updated_at = $5
                        WHERE operation_id = $6 AND status IN ('pending', 'accepted', 'running')
                        RETURNING *
                        """,
                        op_status, str(remote_operation_id or ''), res_json, str(error_code or '')[:256], ts, lifecycle_op_id,
                    )
                    return _row_to_binding(dict(b_updated)), _row_to_operation(dict(op_row))

        return self._run(_op())

    def record_observed_hibernation(
        self,
        *,
        tenant_id: str,
        session_id: str,
        expected_allocation_gen: int,
        hibernation_gen: int,
        remote_generation: Optional[int] = None,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        if type(hibernation_gen) is not int or hibernation_gen <= 0:
            raise ValueError('sandbox-invalid-hibernation-generation')
        hgen_text = format_uint64_text(hibernation_gen)
        rgen_text = format_uint64_text(remote_generation) if remote_generation is not None else None
        ts = time.time() if now is None else float(now)

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b_raw = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 AND allocation_gen = $3 FOR UPDATE',
                        tenant_id, session_id, int(expected_allocation_gen),
                    )
                    if b_raw is None or str(b_raw['state']) != 'active' or str(b_raw.get('lifecycle_op_id') or ''):
                        raise SandboxStateConflictError('sandbox-observed-hibernation-state-conflict')
                    frozen = await conn.fetchrow(
                        "SELECT operation_id FROM sandbox_operations WHERE tenant_id = $1 AND session_id = $2 AND status IN ('pending', 'accepted', 'running', 'outcome_unknown') LIMIT 1",
                        tenant_id, session_id,
                    )
                    if frozen is not None:
                        raise SandboxOperationFrozenError('sandbox-scope-frozen-inflight-operation', blocking_operation_id=str(frozen['operation_id']))
                    cur_hgen = parse_uint64_text(b_raw.get('hibernation_gen') or '0')
                    cur_rgen = parse_uint64_text(b_raw.get('remote_generation') or '0')
                    if hibernation_gen < cur_hgen:
                        raise SandboxStateConflictError(
                            'sandbox-stale-hibernation-generation', f'{hibernation_gen}<{cur_hgen}'
                        )
                    if remote_generation is not None and cur_rgen > 0 and remote_generation < cur_rgen:
                        raise SandboxStateConflictError(
                            'sandbox-stale-remote-generation', f'{remote_generation}<{cur_rgen}'
                        )
                    next_rgen = rgen_text if rgen_text is not None else str(b_raw.get('remote_generation') or '0')
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_bindings
                        SET state = 'hibernated', hibernation_gen = $1, remote_generation = $2,
                            state_version = state_version + 1, updated_at = $3
                        WHERE tenant_id = $4 AND session_id = $5 AND allocation_gen = $6 AND state = 'active' AND lifecycle_op_id = ''
                        RETURNING *
                        """,
                        hgen_text, next_rgen, ts, tenant_id, session_id, int(expected_allocation_gen),
                    )
                    if row is None:
                        raise SandboxStateConflictError('sandbox-observed-hibernation-state-conflict')
                    return _row_to_binding(dict(row))

        return self._run(_op())

    def acquire_foreground_lease(
        self,
        *,
        tenant_id: str,
        session_id: str,
        lease_kind: str,
        holder_id: str,
        ttl_seconds: float = 60.0,
        now: Optional[float] = None,
    ) -> Tuple[str, int]:
        lease_id = f'sbl_{secrets.token_hex(12)}'

        async def _op() -> Tuple[str, int]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    b = await conn.fetchrow(
                        'SELECT state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    ts = time.time() if now is None else float(now)
                    exp = ts + max(0.05, float(ttl_seconds))
                    if b is not None:
                        st = str(b['state'])
                        lop = str(b.get('lifecycle_op_id') or '')
                        if st in ('hibernating', 'draining', 'workspace_lost', 'revoked') or (st == 'hydrating' and lease_kind != 'hydrate') or (lop and lease_kind != 'hydrate'):
                            raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st} op={lop}')
                    if lease_kind != 'reconcile':
                        frozen = await conn.fetchrow(
                            """
                            SELECT operation_id FROM sandbox_operations
                            WHERE tenant_id = $1 AND session_id = $2 AND status = 'outcome_unknown'
                            LIMIT 1
                            """,
                            tenant_id, session_id,
                        )
                        if frozen is not None:
                            raise SandboxOperationFrozenError(
                                'sandbox-scope-frozen-outcome-unknown',
                                blocking_operation_id=str(frozen['operation_id']),
                            )
                    await conn.execute(
                        """
                        INSERT INTO sandbox_activity_leases (
                            lease_id, tenant_id, session_id, lease_kind, holder_id, lease_epoch, acquired_at, expires_at
                        ) VALUES ($1, $2, $3, $4, $5, 1, $6, $7)
                        """,
                        lease_id, tenant_id, session_id, lease_kind, str(holder_id or '')[:128], ts, exp,
                    )
                    return lease_id, 1

        return self._run(_op())

    def renew_foreground_lease(
        self,
        *,
        lease_id: str,
        expected_epoch: int,
        ttl_seconds: float = 60.0,
        now: Optional[float] = None,
    ) -> int:
        async def _op() -> int:
            fenced_err: Optional[SandboxStateConflictError] = None
            next_epoch = 0
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    lrow = await conn.fetchrow(
                        'SELECT tenant_id, session_id, lease_kind, lease_epoch, expires_at FROM sandbox_activity_leases WHERE lease_id = $1 FOR UPDATE',
                        lease_id,
                    )
                    ts = time.time() if now is None else float(now)
                    exp = ts + max(0.05, float(ttl_seconds))
                    if lrow is None or int(lrow['lease_epoch']) != int(expected_epoch):
                        raise SandboxStateConflictError('sandbox-foreground-lease-lost')
                    if float(lrow['expires_at']) <= ts:
                        await conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = $1', lease_id)
                        fenced_err = SandboxStateConflictError('sandbox-foreground-lease-lost')
                    else:
                        b = await conn.fetchrow(
                            'SELECT state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                            str(lrow['tenant_id']), str(lrow['session_id']),
                        )
                        # Re-sample wall-clock time AFTER acquiring the second FOR UPDATE row lock!
                        ts_after = time.time() if now is None else float(now)
                        if float(lrow['expires_at']) <= ts_after:
                            await conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = $1', lease_id)
                            fenced_err = SandboxStateConflictError('sandbox-foreground-lease-lost')
                        elif b is not None:
                            st = str(b['state'])
                            lop = str(b.get('lifecycle_op_id') or '')
                            allow_turn_attach_renew = False
                            if st == 'active' and lop and str(lrow.get('lease_kind') or '') in ('turn', 'turn_stream'):
                                op_r = await conn.fetchrow(
                                    'SELECT operation_kind FROM sandbox_operations WHERE operation_id = $1',
                                    lop,
                                )
                                if op_r is not None and str(op_r.get('operation_kind') or '') == 'sandbox.capability.attach':
                                    allow_turn_attach_renew = True
                            if st in ('hibernating', 'hibernated', 'draining', 'revoked', 'workspace_lost') or (lop and not allow_turn_attach_renew):
                                await conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = $1', lease_id)
                                fenced_err = SandboxStateConflictError('sandbox-foreground-lease-fenced', f'state={st} op={lop}')
                        if fenced_err is None:
                            exp_after = ts_after + max(0.05, float(ttl_seconds))
                            next_epoch = int(expected_epoch) + 1
                            await conn.execute(
                                'UPDATE sandbox_activity_leases SET lease_epoch = $1, expires_at = $2 WHERE lease_id = $3 AND lease_epoch = $4',
                                next_epoch, exp_after, lease_id, int(expected_epoch),
                            )
            if fenced_err is not None:
                raise fenced_err
            return next_epoch

        return self._run(_op())

    def release_foreground_lease(
        self,
        *,
        lease_id: str,
        touch_activity: bool = True,
        now: Optional[float] = None,
    ) -> None:
        ts = time.time() if now is None else float(now)

        async def _op() -> None:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    lrow = await conn.fetchrow(
                        'DELETE FROM sandbox_activity_leases WHERE lease_id = $1 RETURNING tenant_id, session_id',
                        lease_id,
                    )
                    if touch_activity and lrow is not None:
                        await conn.execute(
                            """
                            UPDATE sandbox_bindings
                            SET last_activity_at = $1, updated_at = $1
                            WHERE tenant_id = $2 AND session_id = $3 AND state = 'active' AND last_activity_at < $1
                            """,
                            ts, str(lrow['tenant_id']), str(lrow['session_id']),
                        )

        self._run(_op())

    def touch_binding_activity(
        self,
        *,
        tenant_id: str,
        session_id: str,
        now: Optional[float] = None,
        min_interval_seconds: float = 30.0,
    ) -> bool:
        ts = time.time() if now is None else float(now)
        cutoff = ts - max(0.0, float(min_interval_seconds))

        async def _op() -> bool:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE sandbox_bindings
                    SET last_activity_at = $1, updated_at = $1
                    WHERE tenant_id = $2 AND session_id = $3 AND state = 'active' AND last_activity_at <= $4
                    RETURNING session_id
                    """,
                    ts, tenant_id, session_id, cutoff,
                )
                return row is not None

        return self._run(_op())

    def list_idle_active_bindings(
        self,
        *,
        idle_before_ts: float,
        limit: int = 64,
    ) -> List[Dict[str, Any]]:
        lim = max(1, min(int(limit), 256))

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM sandbox_bindings
                    WHERE state = 'active' AND lifecycle_op_id = ''
                      AND GREATEST(last_activity_at, updated_at, created_at) <= $1
                    ORDER BY last_activity_at ASC
                    LIMIT $2
                    """,
                    float(idle_before_ts), lim,
                )
                return [_row_to_binding(dict(r)) for r in rows]

        return self._run(_op())

    def upsert_trusted_slot_profile(
        self,
        *,
        tenant_id: str,
        slot_id: str,
        required_profiles: Sequence[str],
        registered_by: str = '',
    ) -> Dict[str, Any]:
        norm = _validate_profiles(required_profiles)
        if not norm:
            raise ValueError('sandbox-trusted-slot-profiles-required')
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO sandbox_trusted_slot_profiles (
                        tenant_id, slot_id, required_profiles_json, registered_by, updated_at
                    ) VALUES ($1, $2, $3::jsonb, $4, $5)
                    ON CONFLICT (tenant_id, slot_id) DO UPDATE SET
                        required_profiles_json = EXCLUDED.required_profiles_json,
                        registered_by = EXCLUDED.registered_by,
                        updated_at = EXCLUDED.updated_at
                    """,
                    tenant_id, slot_id.strip(), _canonical_json(list(norm)), str(registered_by or '')[:128], now,
                )
                return {'tenant_id': tenant_id, 'slot_id': slot_id.strip(), 'required_profiles': list(norm), 'updated_at': now}

        return self._run(_op())

    def list_trusted_slot_profiles(self, *, tenant_id: str) -> Dict[str, Tuple[str, ...]]:
        async def _op() -> Dict[str, Tuple[str, ...]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    'SELECT slot_id, required_profiles_json FROM sandbox_trusted_slot_profiles WHERE tenant_id = $1',
                    tenant_id,
                )
                out: Dict[str, Tuple[str, ...]] = {}
                for r in rows:
                    raw = r['required_profiles_json']
                    parsed = json.loads(raw) if isinstance(raw, str) else list(raw)
                    out[str(r['slot_id'])] = tuple(parsed)
                return out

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
                        'SELECT binding_id, allocation_gen, fencing_token, state, lifecycle_op_id FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        tenant_id, session_id,
                    )
                    if (
                        binding_row is None
                        or str(binding_row['binding_id']) != binding_id
                        or int(binding_row['allocation_gen']) != int(allocation_gen)
                        or int(fencing_token) < int(binding_row['fencing_token'])
                        or str(binding_row['state']) not in ('allocating', 'active')
                        or bool(str(binding_row.get('lifecycle_op_id') or ''))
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
                async with conn.transaction():
                    existing_op = await conn.fetchrow(
                        'SELECT * FROM sandbox_operations WHERE operation_id = $1 FOR UPDATE',
                        operation_id,
                    )
                    if existing_op is None:
                        raise KeyError(f'sandbox-operation-not-found:{operation_id}')
                    ex_op = dict(existing_op)
                    if str(ex_op['status']) not in _FREEZING_OP_STATUSES:
                        raise SandboxStateConflictError('sandbox-operation-already-terminal')
                    b_raw = await conn.fetchrow(
                        'SELECT * FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                        str(ex_op['tenant_id']), str(ex_op['session_id']),
                    )
                    b_dict = dict(b_raw) if b_raw is not None else None
                    op_kind = str(ex_op['operation_kind'])
                    target_b_state: Optional[str] = None
                    expected_source_state: Optional[str] = None
                    if op_kind == 'sandbox.workspace.hibernate':
                        expected_source_state = 'hibernating'
                        target_b_state = 'hibernated' if observed_status == 'completed' else 'active'
                    elif op_kind == 'sandbox.workspace.hydrate':
                        expected_source_state = 'hydrating'
                        target_b_state = 'active' if observed_status == 'completed' else 'hibernated'
                    elif op_kind in ('sandbox.capability.attach', 'sandbox.capability.detach'):
                        expected_source_state = 'active'
                        target_b_state = 'active'

                    should_update_binding = False
                    preserve_terminal_reset_release = False
                    hgen_update: Optional[str] = None
                    rgen_update: Optional[str] = None
                    if b_dict is not None and str(b_dict.get('lifecycle_op_id') or '') == operation_id:
                        cur_b_state = str(b_dict['state'])
                        if (
                            str(b_dict['binding_id']) != str(ex_op['binding_id'])
                            or int(b_dict['allocation_gen']) != int(ex_op['allocation_gen'])
                        ):
                            raise SandboxStateConflictError('sandbox-reconcile-binding-cas-mismatch')
                        if cur_b_state in ('workspace_lost', 'revoked', 'draining'):
                            if op_kind == 'sandbox.workspace.reset' and observed_status in ('failed', 'cancelled') and cur_b_state in ('workspace_lost', 'revoked'):
                                preserve_terminal_reset_release = True
                                expected_source_state = cur_b_state
                                target_b_state = cur_b_state
                            else:
                                raise SandboxStateConflictError(
                                    'sandbox-reconcile-terminal-binding-forbidden',
                                    f'state={cur_b_state} op={operation_id}',
                                )
                        if expected_source_state is not None and cur_b_state != expected_source_state:
                            raise SandboxStateConflictError(
                                'sandbox-reconcile-source-state-mismatch',
                                f'expected={expected_source_state} actual={cur_b_state}',
                            )
                        cur_hgen = parse_uint64_text(b_dict.get('hibernation_gen') or '0')
                        cur_rgen = parse_uint64_text(b_dict.get('remote_generation') or '0')
                        if isinstance(result_payload, Mapping) and result_payload.get('hibernation_generation') is not None:
                            new_hgen = parse_uint64_text(result_payload.get('hibernation_generation'))
                            if new_hgen < cur_hgen:
                                raise SandboxStateConflictError(
                                    'sandbox-stale-hibernation-generation', f'{new_hgen}<{cur_hgen}'
                                )
                            hgen_update = format_uint64_text(new_hgen)
                        if isinstance(result_payload, Mapping):
                            raw_rg = result_payload.get('remote_generation')
                            if raw_rg is None:
                                raw_rg = result_payload.get('generation')
                            if raw_rg is not None:
                                new_rgen = parse_uint64_text(raw_rg)
                                if cur_rgen > 0 and new_rgen < cur_rgen:
                                    raise SandboxStateConflictError(
                                        'sandbox-stale-remote-generation', f'{new_rgen}<{cur_rgen}'
                                    )
                                rgen_update = format_uint64_text(new_rgen)
                        should_update_binding = True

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
                    rm = dict(row)
                    if should_update_binding and b_dict is not None:
                        eff_target = target_b_state if target_b_state is not None else str(b_dict['state'])
                        eff_source = expected_source_state if expected_source_state is not None else str(b_dict['state'])
                        eff_hgen = hgen_update if hgen_update is not None else str(b_dict.get('hibernation_gen') or '0')
                        eff_rgen = rgen_update if rgen_update is not None else str(b_dict.get('remote_generation') or '0')
                        if preserve_terminal_reset_release:
                            b_updated = await conn.fetchrow(
                                """
                                UPDATE sandbox_bindings
                                SET lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                                    state_version = state_version + 1, updated_at = $1
                                WHERE tenant_id = $2 AND session_id = $3
                                  AND binding_id = $4 AND allocation_gen = $5
                                  AND state_version = $6 AND lifecycle_op_id = $7 AND state = $8
                                RETURNING binding_id
                                """,
                                now,
                                str(rm['tenant_id']), str(rm['session_id']),
                                str(b_dict['binding_id']), int(b_dict['allocation_gen']),
                                int(b_dict['state_version']), operation_id, eff_source,
                            )
                        else:
                            b_updated = await conn.fetchrow(
                                """
                                UPDATE sandbox_bindings
                                SET state = $1, hibernation_gen = $2, remote_generation = $3,
                                    lifecycle_op_id = '', lifecycle_op_expires_at = 0,
                                    state_version = state_version + 1, updated_at = $4
                                WHERE tenant_id = $5 AND session_id = $6
                                  AND binding_id = $7 AND allocation_gen = $8
                                  AND state_version = $9 AND lifecycle_op_id = $10 AND state = $11
                                  AND state NOT IN ('workspace_lost', 'revoked', 'draining')
                                RETURNING binding_id
                                """,
                                eff_target, eff_hgen, eff_rgen, now,
                                str(rm['tenant_id']), str(rm['session_id']),
                                str(b_dict['binding_id']), int(b_dict['allocation_gen']),
                                int(b_dict['state_version']), operation_id, eff_source,
                            )
                        if b_updated is None:
                            raise SandboxStateConflictError('sandbox-reconcile-binding-cas-mismatch')
                    return _row_to_operation(rm)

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
        bp03_binding_auth_ref: str = '',
        bp03_effect_auth_ref: str = '',
        bp04_admission_ref: str = '',
        provider_id: str = '',
        connection_revision: int = 0,
        endpoint_origin: str = '',
        executor_identity: str = '',
        remote_workspace_id: str = '',
        remote_generation: int = 0,
        fencing_token: int = 0,
    ) -> Dict[str, Any]:
        if not cleanup_binding_id or not cleanup_binding_id.strip():
            raise PermissionError('sandbox-cleanup-binding-required')
        if not authorization_ref or not authorization_ref.strip():
            raise PermissionError('sandbox-cleanup-authorization-ref-required')
        rgen_text = format_uint64_text(remote_generation)
        now = time.time()
        ob_id = f'sbcln_{secrets.token_hex(12)}'
        handles = sorted({str(h).strip() for h in resource_handles if isinstance(h, str) and h.strip()})
        clean_cb = cleanup_binding_id.strip()
        clean_auth = authorization_ref.strip()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        'SELECT pg_advisory_xact_lock(hashtext($1))',
                        f'sbx-cln:{tenant_id}:{session_id}:{binding_id}:{int(allocation_gen)}',
                    )
                    prior_any = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_cleanup_obligations
                        WHERE tenant_id = $1 AND session_id = $2 AND binding_id = $3 AND allocation_gen = $4
                        LIMIT 1
                        """,
                        tenant_id, session_id, binding_id, int(allocation_gen),
                    )
                    if prior_any is not None:
                        rec = _row_to_cleanup(dict(prior_any))
                        if rec['cleanup_binding_id'] != clean_cb or rec['authorization_ref'] != clean_auth:
                            raise SandboxStateConflictError(
                                'sandbox-cleanup-duplicate-attempt-forbidden',
                                f'existing_obligation={rec["obligation_id"]} status={rec["status"]}',
                            )
                        if sorted(rec['resource_handles']) != handles:
                            raise SandboxStateConflictError('sandbox-cleanup-resource-handles-conflict')
                        return rec
                    inserted = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_cleanup_obligations (
                            obligation_id, tenant_id, session_id, binding_id, allocation_gen,
                            cleanup_binding_id, authorization_ref, resource_handles_json,
                            status, attempts, last_http_status, deletion_receipt_id, last_error,
                            bp03_binding_auth_ref, bp03_effect_auth_ref, bp04_admission_ref,
                            provider_id, connection_revision, endpoint_origin, executor_identity,
                            remote_workspace_id, remote_generation, fencing_token, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, 'pending', 0, NULL, '', '', $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $19)
                        RETURNING *
                        """,
                        ob_id, tenant_id, session_id, binding_id, int(allocation_gen),
                        clean_cb, clean_auth, _canonical_json(handles),
                        str(bp03_binding_auth_ref or '')[:256],
                        str(bp03_effect_auth_ref or '')[:256],
                        str(bp04_admission_ref or '')[:256],
                        str(provider_id or '')[:128],
                        int(connection_revision),
                        str(endpoint_origin or '')[:256],
                        str(executor_identity or '')[:256],
                        str(remote_workspace_id or '')[:256],
                        rgen_text,
                        int(fencing_token),
                        now,
                    )
                    return _row_to_cleanup(dict(inserted))

        return self._run(_op())

    def claim_cleanup_dispatch(self, *, obligation_id: str) -> Dict[str, Any]:
        async def _op() -> Dict[str, Any]:
            quarantined_err = ''
            claimed_doc: Optional[Dict[str, Any]] = None
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = $1 FOR UPDATE',
                        obligation_id,
                    )
                    now = time.time()
                    if existing is None:
                        raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
                    ex = dict(existing)
                    if str(ex['status']) != 'pending':
                        raise SandboxStateConflictError(
                            'sandbox-cleanup-resend-forbidden', f'status={ex["status"]}'
                        )
                    if str(ex.get('provider_id') or '').strip():
                        ob_ws = str(ex.get('remote_workspace_id') or '').strip()
                        try:
                            ob_handles = json.loads(str(ex.get('resource_handles_json') or '[]'))
                        except Exception:
                            ob_handles = []
                        if not ob_ws or not isinstance(ob_handles, list) or f'workspace:{ob_ws}' not in ob_handles:
                            quarantined_err = 'cleanup-resource-scope-mismatch'
                        else:
                            cb_row = await conn.fetchrow(
                                'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = $1 FOR SHARE',
                                str(ex.get('cleanup_binding_id') or ''),
                            )
                            conn_row = await conn.fetchrow(
                                'SELECT config_revision, version FROM sandbox_connections WHERE tenant_id = $1 AND connection_id = $2 FOR SHARE',
                                str(ex['tenant_id']), str(ex['provider_id']),
                            )
                            check_now = time.time()
                            live_rev = int(conn_row['config_revision'] or conn_row['version']) if conn_row is not None else -1
                            ob_rev = int(ex.get('connection_revision') or 0)
                            cb_valid = (
                                cb_row is not None
                                and str(cb_row['tenant_id']) == str(ex['tenant_id'])
                                and str(cb_row['connection_id']) == str(ex['provider_id'])
                                and int(cb_row['connection_revision']) == ob_rev
                                and live_rev == ob_rev
                                and str(cb_row['status']) == 'active'
                                and float(cb_row['revoked_at'] or 0.0) == 0.0
                                and float(cb_row['expires_at'] or 0.0) > check_now
                                and str(cb_row['bp03_binding_auth_ref']) == str(ex.get('bp03_binding_auth_ref') or '')
                                and str(cb_row['bp03_effect_auth_ref']) == str(ex.get('bp03_effect_auth_ref') or '')
                                and str(cb_row['bp04_admission_ref']) == str(ex.get('bp04_admission_ref') or '')
                                and str(cb_row['endpoint_origin']).lower() == str(ex.get('endpoint_origin') or '').lower()
                                and str(cb_row['executor_identity']).lower() == str(ex.get('executor_identity') or '').lower()
                            )
                            if not cb_valid:
                                quarantined_err = 'cleanup-binding-revoked-before-dispatch'
                    if quarantined_err:
                        await conn.execute(
                            """
                            UPDATE sandbox_cleanup_obligations
                            SET status = 'quarantined', last_error = $1, updated_at = $2
                            WHERE obligation_id = $3 AND status = 'pending'
                            """,
                            quarantined_err, now, obligation_id,
                        )
                    else:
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
                        claimed_doc = _row_to_cleanup(dict(row))
            if quarantined_err:
                raise SandboxStateConflictError('sandbox-cleanup-binding-revoked-before-dispatch', quarantined_err)
            assert claimed_doc is not None
            return claimed_doc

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
        new_status = _evaluate_cleanup_status(
            verified_deleted=verified_deleted,
            http_status=http_status,
            deletion_receipt_id=deletion_receipt_id,
        )

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = $1 FOR UPDATE',
                        obligation_id,
                    )
                    # Sample current time AFTER acquiring connection + FOR UPDATE row lock!
                    now = time.time()
                    if existing is None:
                        raise KeyError(f'sandbox-cleanup-not-found:{obligation_id}')
                    ex = dict(existing)
                    if str(ex['status']) != 'reconciling':
                        raise SandboxStateConflictError(
                            'sandbox-cleanup-illegal-transition', f'{ex["status"]}->{new_status}'
                        )
                    eff_status = new_status
                    eff_receipt = str(deletion_receipt_id or '')[:128]
                    eff_error = str(error_code or '')[:256]
                    # Atomically re-verify live unrevoked, unexpired CleanupExecutorBinding,
                    # workspace scope in resource_handles, and connection revision INSIDE the locked PG transaction!
                    if eff_status == 'completed' and str(ex.get('provider_id') or '').strip():
                        b_ref = str(ex.get('bp03_binding_auth_ref') or '').strip()
                        e_ref = str(ex.get('bp03_effect_auth_ref') or '').strip()
                        a_ref = str(ex.get('bp04_admission_ref') or '').strip()
                        ob_ws = str(ex.get('remote_workspace_id') or '').strip()
                        raw_handles = ex.get('resource_handles_json')
                        try:
                            handles_list = json.loads(raw_handles) if isinstance(raw_handles, str) else list(raw_handles or ())
                        except Exception:
                            handles_list = []
                        scope_ok = bool(ob_ws and isinstance(handles_list, list) and f'workspace:{ob_ws}' in handles_list)
                        auth_valid = bool(scope_ok and b_ref and e_ref and b_ref != e_ref and a_ref)
                        if auth_valid:
                            cb_row = await conn.fetchrow(
                                """
                                SELECT cleanup_binding_id, expires_at FROM sandbox_cleanup_bindings
                                WHERE cleanup_binding_id = $1
                                  AND tenant_id = $2
                                  AND connection_id = $3
                                  AND connection_revision = $4
                                  AND LOWER(endpoint_origin) = LOWER($5)
                                  AND LOWER(executor_identity) = LOWER($6)
                                  AND bp03_binding_auth_ref = $7
                                  AND bp03_effect_auth_ref = $8
                                  AND bp04_admission_ref = $9
                                  AND status = 'active'
                                  AND revoked_at = 0.0
                                  AND expires_at > $10
                                LIMIT 1
                                FOR SHARE
                                """,
                                str(ex.get('cleanup_binding_id') or ''),
                                str(ex.get('tenant_id') or ''),
                                str(ex.get('provider_id') or ''),
                                int(ex.get('connection_revision') or 0),
                                str(ex.get('endpoint_origin') or ''),
                                str(ex.get('executor_identity') or ''),
                                b_ref,
                                e_ref,
                                a_ref,
                                now,
                            )
                            conn_row = await conn.fetchrow(
                                """
                                SELECT config_revision FROM sandbox_connections
                                WHERE tenant_id = $1 AND connection_id = $2
                                LIMIT 1
                                FOR SHARE
                                """,
                                str(ex.get('tenant_id') or ''),
                                str(ex.get('provider_id') or ''),
                            )
                            # Re-verify expiry AFTER FOR SHARE lock returns too!
                            if (
                                cb_row is None
                                or float(cb_row['expires_at'] or 0.0) <= time.time()
                                or conn_row is None
                                or int(conn_row['config_revision'] or 0) != int(ex.get('connection_revision') or 0)
                            ):
                                auth_valid = False
                        if not auth_valid:
                            eff_status = 'quarantined'
                            eff_receipt = ''
                            eff_error = 'cleanup-resource-scope-mismatch' if not scope_ok else 'cleanup-binding-revoked-before-commit'
                    commit_ts = time.time()
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_cleanup_obligations
                        SET status = $1, last_http_status = $2, deletion_receipt_id = $3, last_error = $4, updated_at = $5
                        WHERE obligation_id = $6 AND status = 'reconciling'
                        RETURNING *
                        """,
                        eff_status, http_status, eff_receipt, eff_error, commit_ts, obligation_id,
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

    def get_cleanup_obligation(self, *, obligation_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_cleanup_obligations WHERE obligation_id = $1',
                    obligation_id,
                )
                return _row_to_cleanup(dict(row)) if row is not None else None

        return self._run(_op())

    def list_due_cleanup_obligations(
        self,
        *,
        statuses: Sequence[str] = ('pending', 'reconciling'),
        limit: int = 64,
    ) -> List[Dict[str, Any]]:
        clean = [s for s in statuses if s in VALID_CLEANUP_STATUSES]
        if not clean:
            return []
        lim = max(1, min(int(limit), 256))

        async def _op() -> List[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(
                    'SELECT * FROM sandbox_cleanup_obligations WHERE status = ANY($1::text[]) ORDER BY updated_at ASC LIMIT $2',
                    clean, lim,
                )
                return [_row_to_cleanup(dict(r)) for r in rows]

        return self._run(_op())

    def mark_cleanup_quarantined(self, *, obligation_id: str, error_code: str = '') -> Dict[str, Any]:
        now = time.time()

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE sandbox_cleanup_obligations
                    SET status = 'quarantined', last_error = $1, updated_at = $2
                    WHERE obligation_id = $3 AND status IN ('pending', 'reconciling')
                    RETURNING *
                    """,
                    str(error_code or 'cleanup-quarantined')[:256], now, obligation_id,
                )
                if row is None:
                    raise SandboxStateConflictError('sandbox-cleanup-illegal-transition')
                return _row_to_cleanup(dict(row))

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

    # ── Multi-Replica Slot Grants (Atomic 32 Quota), CTK, Formal Admission, Explicit Grants & Compensations ──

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

    def issue_cleanup_binding(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        provider_id: str,
        connection_revision: int,
        endpoint_origin: str,
        executor_identity: str,
        bp03_binding_auth_ref: str,
        bp03_effect_auth_ref: str,
        bp04_admission_ref: str,
        issued_by: str = 'system',
        ttl_seconds: float = 86400.0 * 30.0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        for label, val in (
            ('provider_id', provider_id),
            ('endpoint_origin', endpoint_origin),
            ('executor_identity', executor_identity),
            ('bp03_binding_auth_ref', bp03_binding_auth_ref),
            ('bp03_effect_auth_ref', bp03_effect_auth_ref),
            ('bp04_admission_ref', bp04_admission_ref),
        ):
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f'sandbox-cleanup-binding-missing-{label}')
        if bp03_binding_auth_ref.strip() == bp03_effect_auth_ref.strip():
            raise ValueError('sandbox-cleanup-binding-distinct-bp03-refs-required')
        ts = time.time() if now is None else float(now)
        exp = ts + max(60.0, float(ttl_seconds))
        rev = int(connection_revision)
        if rev <= 0:
            raise ValueError('sandbox-cleanup-binding-invalid-revision')

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    existing = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_cleanup_bindings
                        WHERE tenant_id = $1 AND connection_id = $2 AND status = 'active'
                          AND revoked_at = 0.0 AND expires_at > $3
                        ORDER BY issued_at DESC LIMIT 1
                        FOR UPDATE
                        """,
                        tenant_id, connection_id, ts,
                    )
                    if existing is not None:
                        ex = dict(existing)
                        if (
                            int(ex['connection_revision']) == rev
                            and str(ex['provider_id']) == provider_id.strip()
                            and str(ex['endpoint_origin']) == endpoint_origin.strip()
                            and str(ex['executor_identity']) == executor_identity.strip()
                            and str(ex['bp04_admission_ref']) == bp04_admission_ref.strip()
                        ):
                            return ex
                        await conn.execute(
                            """
                            UPDATE sandbox_cleanup_bindings
                            SET status = 'revoked', revoked_at = $1, revoked_reason = 'superseded'
                            WHERE tenant_id = $2 AND connection_id = $3 AND status = 'active'
                            """,
                            ts, tenant_id, connection_id,
                        )
                    cb_id = f'clnb_{secrets.token_hex(12)}'
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_cleanup_bindings (
                            cleanup_binding_id, tenant_id, connection_id, provider_id,
                            connection_revision, endpoint_origin, executor_identity,
                            bp03_binding_auth_ref, bp03_effect_auth_ref, bp04_admission_ref,
                            status, issued_by, issued_at, expires_at, revoked_at, revoked_reason
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'active', $11, $12, $13, 0.0, '')
                        RETURNING *
                        """,
                        cb_id, tenant_id, connection_id, provider_id.strip(), rev,
                        endpoint_origin.strip(), executor_identity.strip(),
                        bp03_binding_auth_ref.strip(), bp03_effect_auth_ref.strip(),
                        bp04_admission_ref.strip(), str(issued_by or 'system')[:128], ts, exp,
                    )
                    return dict(row)

        return self._run(_op())

    def get_cleanup_binding(self, *, cleanup_binding_id: str) -> Optional[Dict[str, Any]]:
        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = $1',
                    cleanup_binding_id,
                )
                return dict(row) if row is not None else None

        return self._run(_op())

    def get_active_cleanup_binding(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        connection_revision: Optional[int] = None,
        cleanup_binding_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        ts = time.time() if now is None else float(now)

        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                if cleanup_binding_id:
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_cleanup_bindings
                        WHERE cleanup_binding_id = $1 AND tenant_id = $2 AND connection_id = $3
                          AND status = 'active' AND revoked_at = 0.0 AND expires_at > $4
                        """,
                        cleanup_binding_id, tenant_id, connection_id, ts,
                    )
                else:
                    row = await conn.fetchrow(
                        """
                        SELECT * FROM sandbox_cleanup_bindings
                        WHERE tenant_id = $1 AND connection_id = $2
                          AND status = 'active' AND revoked_at = 0.0 AND expires_at > $3
                        ORDER BY connection_revision DESC, issued_at DESC LIMIT 1
                        """,
                        tenant_id, connection_id, ts,
                    )
                if row is None:
                    return None
                d = dict(row)
                if connection_revision is not None and int(d['connection_revision']) != int(connection_revision):
                    return None
                return d

        return self._run(_op())

    def revoke_cleanup_bindings(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        cleanup_binding_id: Optional[str] = None,
        reason: str = 'revoked',
        now: Optional[float] = None,
    ) -> int:
        ts = time.time() if now is None else float(now)

        async def _op() -> int:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    if cleanup_binding_id:
                        rows = await conn.fetch(
                            """
                            UPDATE sandbox_cleanup_bindings
                            SET status = 'revoked', revoked_at = $1, revoked_reason = $2
                            WHERE cleanup_binding_id = $3 AND tenant_id = $4 AND connection_id = $5 AND status = 'active'
                            RETURNING cleanup_binding_id
                            """,
                            ts, str(reason or 'revoked')[:128], cleanup_binding_id, tenant_id, connection_id,
                        )
                    else:
                        rows = await conn.fetch(
                            """
                            UPDATE sandbox_cleanup_bindings
                            SET status = 'revoked', revoked_at = $1, revoked_reason = $2
                            WHERE tenant_id = $3 AND connection_id = $4 AND status = 'active'
                            RETURNING cleanup_binding_id
                            """,
                            ts, str(reason or 'revoked')[:128], tenant_id, connection_id,
                        )
                    return len(rows)

        return self._run(_op())

    def issue_hitl_approval(
        self,
        *,
        tenant_id: str,
        session_id: str,
        principal_id: str,
        operation_id: str,
        capability: str,
        access_mode: str,
        approved_by: str,
        reason: str = '',
        ttl_seconds: float = 300.0,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        ts = time.time() if now is None else float(now)
        exp = ts + max(5.0, min(float(ttl_seconds), 3600.0))
        app_id = f'hitl_{secrets.token_hex(12)}'

        async def _op() -> Dict[str, Any]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        INSERT INTO sandbox_hitl_approvals (
                            approval_id, tenant_id, session_id, principal_id,
                            operation_id, capability, access_mode, approved_by,
                            reason, issued_at, expires_at, consumed_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, 0.0)
                        RETURNING *
                        """,
                        app_id, tenant_id, session_id, principal_id,
                        operation_id.strip(), capability.strip(), access_mode.strip().lower(),
                        str(approved_by or principal_id)[:128], str(reason or '')[:240], ts, exp,
                    )
                    return dict(row)

        return self._run(_op())

    def verify_and_consume_hitl_approval(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        session_id: str,
        principal_id: str,
        operation_id: str,
        capability: str,
        access_mode: str,
        now: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        if not isinstance(approval_id, str) or not approval_id.strip():
            return None
        ts = time.time() if now is None else float(now)

        async def _op() -> Optional[Dict[str, Any]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        UPDATE sandbox_hitl_approvals
                        SET consumed_at = $1
                        WHERE approval_id = $2 AND tenant_id = $3 AND session_id = $4
                          AND principal_id = $5 AND operation_id = $6 AND capability = $7
                          AND access_mode = $8 AND consumed_at = 0.0 AND expires_at > $9
                        RETURNING *
                        """,
                        ts, approval_id.strip(), tenant_id, session_id,
                        principal_id, operation_id.strip(), capability.strip(),
                        access_mode.strip().lower(), ts,
                    )
                    return dict(row) if row is not None else None

        return self._run(_op())
