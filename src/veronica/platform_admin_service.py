"""Platform control-plane admin service: tenants, RBAC, providers, offerings, routing, audit (P2-01)."""

from __future__ import annotations

import base64
from .branch_results import branch_plan, visual_verdicts
from collections import OrderedDict
import contextlib
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from dataclasses import replace
import hashlib
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union
from urllib import error as urlerror, parse as urlparse, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.adapters.llm_provider_boundary import (
    DeterministicStubLlmAdapter,
    LlmCompletionRequest,
    LlmMessage,
    LlmProviderError,
    LlmProviderPort,
    LlmToolCall,
    LlmToolDefinition,
    ModelCompatibility,
    ModelRoutingTelemetry,
    OpenAICompatibleHttpAdapter,
    PinnedModelRoute,
    PinnedRouteTarget,
    ProviderCircuitBreaker,
    RoutingLlmProviderAdapter,
    probe_openai_compatible_provider,
)
from veronica.adapters.mcp_server_boundary import (
    MCP_PROTOCOL_VERSION,
    dispatch_mcp_jsonrpc,
    validate_mcp_protocol_header,
)
from veronica.adapters.openai_gateway_boundary import (
    AgentEvent,
    format_openai_chat_chunk_payload,
    format_openai_chat_completions_response,
    format_openai_models_response,
    format_openai_responses_response,
    format_responses_sse_event,
    format_sse_frame,
    parse_openai_chat_completions_stream_request,
    parse_openai_responses_request,
)
from veronica.adapters.sandbox_boundary import (
    MAX_CHUNKED_FILE_WRITE_BYTES,
    MAX_FILE_READ_BYTES,
    MAX_FILE_WRITE_BYTES,
    MAX_INTERNAL_STAGE_WRITE_BYTES,
    MAX_PREVIEW_FILE_READ_BYTES,
    SandboxBoundaryError,
    SandboxLiveModeUpdatePort,
    SandboxObservationPort,
    SandboxRecordingPort,
    SandboxProviderPort,
    ShellEchoSandboxAdapter,
    build_default_sandbox_provider_from_env,
    derive_sandbox_workspace_id,
    normalize_sandbox_workspace_path,
    validate_live_protocol_profile,
    validate_sandbox_access_mode,
    validate_sandbox_capability,
    validate_sandbox_segment,
)
from veronica.sandbox_contract import (
    SANDBOX_CAPABILITY_CATALOG,
    evaluate_sandbox_admission,
    resolve_capability_ref,
)
from veronica.sandbox_interaction import (
    SandboxInteractionPolicy,
    TENANT_DEFAULT_SCOPE_KEY,
    list_interaction_presets,
    scope_key_for_app,
)
from veronica.adapters.sandbox_egress_boundary import (
    LogicalSecretRegistry,
    SafeEgressPolicy,
    SharedLogicalSecretAdapter,
)
from veronica.adapters.sandbox_ctk import verify_sandbox_adapter
from veronica.adapters.sandbox_provider_adapters import (
    NeutralHttpSandboxAdapter,
    NeutralSandboxExecPort,
    NeutralSandboxWorkspacePort,
    ShellEchoProviderAdapter,
    compute_exec_request_digest,
)
from veronica.adapters.sandbox_state_store import (
    MAX_ACTIVE_SLOT_GRANTS_PER_SESSION,
    PostgresSandboxStateStore,
    SandboxOperationFrozenError,
    SandboxStateConflictError,
    SandboxStateStorePort,
    SqliteSandboxStateStore,
)
from veronica.adapters.postgres_computer_store import (
    EncryptedStreamingRecordingBlobStore,
    PostgresComputerTimelineStore,
)
from veronica.adapters.postgres_upload_store import PostgresUploadStore
from veronica.capability_policy import (
    ApplicationCapabilityProfile,
    EffectiveCapabilityPolicy,
    TenantCapabilityEntitlement,
    resolve_effective_capability_policy,
    validate_policy_identifier,
)
from veronica.adapters.capability_policy_store import (
    CapabilityPolicyConflictError,
    CapabilityPolicyStorePort,
    PostgresCapabilityPolicyStore,
    SqliteCapabilityPolicyStore,
)
from veronica.capability_catalog import (
    CapabilityCatalogPort,
    CapabilityKey,
    RevisionRef,
    assemble_tenant_skill_turn_prompt,
    validate_digest,
    validate_resource_id,
    validate_revision_id,
)
from veronica.adapters.capability_catalog_store import (
    CapabilityCatalogConflictError,
    PostgresCapabilityCatalogStore,
    SqliteCapabilityCatalogStore,
    TenantCatalogExtensionSource,
    TenantCatalogSkillSource,
)
from veronica.adapters.tool_result_store import InlineBoundedResultRef, ToolResultStore
from veronica.computer_store import ComputerTimelineStore
from veronica.computer_replay import (
    build_replay_manifest,
    parse_http_byte_range,
    stream_file_range,
)
from veronica.preview_http_router import (
    VerifiedSigV2Context,
    detect_sig_v2_scheme,
    dispatch_office_protocol_http_request,
    dispatch_preview_http_request,
    dispatch_public_share_http_request,
    is_office_protocol_route,
    is_preview_or_storage_route,
    is_public_share_route,
    preview_extra_signed_headers,
    preview_max_body_bytes,
)
from veronica.preview_service import PreviewPreconditionFailedError, PreviewService
from veronica.preview_share_service import PreviewShareService
from veronica.runtime_lifecycle import RuntimeLifecycleManager
from veronica.adapters.project_store import PostgresProjectStore, ProjectStorePort, SqliteProjectStore
from veronica.adapters.postgres_delivery_store import PostgresDeliveryStore
from veronica.project_http_router import (
    dispatch_project_http_request,
    handle_project_route,
    is_project_route,
    project_max_body_bytes,
)
from veronica.adapters.context_store import ContextStore
from veronica.context_insights import Trace, branch_view, merge_state
from veronica.context_compaction import (
    apply_branch_checkpoint_to_rows,
    compact_history_tiered,
    compute_context_budget,
    redact_sensitive_text,
    resolve_model_context_window,
)
from veronica.artifact_delivery import ArtifactDelivery
from veronica.adapters.web_search_boundary import PublicResearch
from veronica import skills
from veronica.uploads import UploadStore, upload_route
from veronica.lock_pool import KeyedLockHandle, RefCountedLockPool
from veronica.artifact_acceptance import AcceptanceRules
from veronica.adapters.sandbox_file_ops import execute_file_op
from veronica.adapters.sandbox_tools import (
    build_autonomous_tool_dispatcher,
    builtin_planner_tool_definitions,
    builtin_sandbox_tool_definitions,
)
from veronica.adapters.store_boundary import AgentBudgetReservationPort
from veronica.adapters.platform_state_boundary import (
    PlatformStateStorePort,
    pack_module_bp02_store,
    pack_workorder_stores,
    unpack_module_bp02_store,
    unpack_workorder_stores,
)
from veronica.adapters.postgres_store_boundary import (
    PostgresAgentStoreBundle,
    PostgresNonceStore,
    PostgresPlatformStateStore,
    _validate_postgres_dsn,
    check_postgres_durable_nonce_table,
    ping_postgres_dsn,
)
from veronica.adapters.control_plane_boundary import (
    CONTROL_PLANE_DB_DIRNAME,
    CONTROL_PLANE_DB_FILENAME,
    CONTROL_PLANE_UNSET,
    ControlPlaneConflictError,
    ControlPlaneNotFoundError,
    ControlPlaneStorePort,
    PostgresControlPlaneStore,
    SqliteControlPlaneStore,
    TenantArchivedError,
    TenantSuspendedError,
    _validate_capability_token,
    _validate_capability_token_list,
    _validate_optional_max_cost,
    _validate_optional_max_latency_ms,
    _validate_optional_min_context_window,
    _validate_optional_tier,
    canonical_digest as _cp_canonical_digest,
    compute_effective_offering_guardrails,
    default_builtin_model_roles,
    evaluate_routing_rules_from_records,
    resolve_model_offering_from_records,
    validate_provider_api_key_env_var as _validate_provider_key_env_var,
)
from veronica.adapters.signature_boundary import InMemoryNonceStore, SqliteNonceStore
from veronica.adapters.rbac_boundary import (
    ALL_PLATFORM_PERMISSIONS,
    ALL_RBAC_PERMISSIONS,
    PLATFORM_ADMIN_POLICY_ENV_VAR,
    PLATFORM_ROLES,
    RBAC_POLICY_ENV_VAR,
    LayeredPlatformAdminPolicy,
    LayeredTenantRbacPolicy,
    PlatformAdminPolicyPort,
    RbacPolicyPort,
    load_platform_admin_policy_file,
    load_rbac_policy_file,
    validate_platform_rbac_bindings,
    validate_tenant_rbac_bindings,
)
from veronica.first_loop_runtime import FirstLoopPlatformRuntime
from veronica.governed_agent_runner import GovernedAgentLlmRunner, pending_clarification
from veronica.http_server import MAX_BODY_BYTES, _VeronicaThreadingHTTPServer
from veronica.module_host import (
    EXTRA_MODULES_DIR_ENV_VAR,
    POINTER_INDEX_FILENAME,
    GovernedModuleHost,
    parse_extra_modules_roots_from_env,
)
from veronica.workbench_ui import (
    WORKBENCH_CONTENT_TYPE,
    WORKBENCH_SECURITY_HEADERS,
    render_workbench_html,
)
from veronica.multi_process_topology import (
    PREVIOUS_SECRET_ENV_VAR,
    SECRET_ENV_VAR,
    InterserviceAuthVerifier,
    extract_v2_signing_context,
    sign_interservice_headers,
)


MULTITENANT_REPORT_FORMAT = 'veronica-ap00-multitenant-isolation-v1'
MULTITENANT_ROTATION_REPORT_FORMAT = 'veronica-ap00-multitenant-hmac-rotation-v1'
MULTITENANT_FAULT_ISOLATION_REPORT_FORMAT = 'veronica-ap00-multitenant-fault-isolation-v1'
MULTITENANT_METRICS_FORMAT = 'veronica-ap00-multitenant-metrics-v1'
PROMETHEUS_CONTENT_TYPE = 'text/plain; version=0.0.4; charset=utf-8'
WORKORDER_AUDIT_SNAPSHOT_FORMAT = 'veronica-ap00-workorder-audit-snapshot-v1'
MODULE_AUDIT_SNAPSHOT_FORMAT = 'veronica-ap00-module-audit-snapshot-v1'
AGENT_POSTGRES_DSN_ENV_VAR = 'VERONICA_AGENT_POSTGRES_DSN'
POSTGRES_DSN_ENV_VAR = 'VERONICA_POSTGRES_DSN'
OWNER_METADATA_FILENAME = 'workorder_owner.json'
_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_HEX64_RE = re.compile(r'^[0-9a-f]{64}\Z')
_NEGATIVE_MATURITY_FLAGS = (
    'formal_contract_gate_passed',
    'application_dependency_lock_passed',
    'platform_integration_gate_passed',
    'deployment_qualified',
    'production_approved',
)
ALLOWED_LIFECYCLE_STEPS = ('step1', 'step2', 'step3', 'step4', 'step6-7', 'step8')



from veronica.tenant_authz import (
    DEFAULT_MAX_CACHED_AGENT_RUNNERS,
    MAX_CACHED_AGENT_RUNNERS_ENV_VAR,
    REQUIRE_EXTERNAL_LLM_ENV_VAR,
    REQUIRE_REGISTERED_TENANT_ENV_VAR,
    TooManyStreamsError,
    WorkOrderMetadataCorruptedError,
    WorkOrderNotFoundError,
    _READ_ONLY_RBAC_PERMISSIONS,
    _canonical_digest,
    _honest_maturity,
    _is_valid_sha256_digest,
    _read_and_verify_owner_metadata,
    _validate_identifier,
    _write_owner_metadata_atomic,
    artifact_response,
    artifact_route,
    is_v2_required_route,
)


class PlatformAdminServiceMixin:
    """Mixin encapsulating platform-tier administration over ControlPlaneStorePort."""

    def platform_get_tenant_capability_entitlement(self, actor_principal_id: str, tenant_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:capability:read')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        store = self._get_capability_policy_store(create=False)
        ent = store.get_tenant_entitlement(t_id) if store is not None else None
        if ent is None:
            ent = TenantCapabilityEntitlement.default_denied(t_id)
        from veronica import skills as backend_skills

        try:
            skill_pkgs = sorted(backend_skills.catalog().keys())
        except (OSError, PermissionError):
            skill_pkgs = []
        return {
            'tenant_id': t_id,
            'enforced': self._enforce_capability_entitlements or ent.version > 0,
            'entitlement': ent.to_dict(),
            'available_catalog': {
                'sandbox_profiles': [
                    {
                        'alias': alias,
                        'canonical_ref': spec.ref.canonical_ref,
                        'default_enabled': spec.default_enabled,
                        'classification': spec.classification,
                    }
                    for alias, spec in sorted(SANDBOX_CAPABILITY_CATALOG.items())
                ],
                'skill_packages': skill_pkgs,
                'module_ids': self._discover_available_module_ids(),
            },
            'maturity': _honest_maturity(),
        }

    def platform_put_tenant_capability_entitlement(
        self,
        actor_principal_id: str,
        tenant_id: str,
        payload: dict,
    ) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:capability:write')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        if not isinstance(payload, dict):
            raise ValueError('capability-entitlement-payload-must-be-object')
        if 'expected_version' not in payload:
            raise ValueError('capability-entitlement-expected-version-required')
        exp_ver = payload['expected_version']
        if type(exp_ver) is not int or exp_ver < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        policy_body = payload.get('entitlement') if isinstance(payload.get('entitlement'), dict) else payload
        reason = str(payload.get('reason') or '').strip()
        cp = self._get_control_plane_store(create=False)
        if cp is not None:
            t_rec = cp.get_tenant(t_id)
            if t_rec is not None and t_rec.get('state') == 'archived':
                raise TenantArchivedError(f'tenant-archived:{t_id}')
        with self._lease_operation():
            store = self._get_capability_policy_store(create=True)
            assert store is not None
            updated = store.put_tenant_entitlement(
                t_id,
                expected_version=exp_ver,
                payload=policy_body,
                actor=actor,
                reason=reason,
            )
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_id,
                    actor_principal_id=actor,
                    action='capability.entitlement.updated',
                    request_digest=_cp_canonical_digest(payload),
                    payload=updated.to_dict(),
                )
        return {
            'tenant_id': t_id,
            'entitlement': updated.to_dict(),
            'maturity': _honest_maturity(),
        }

    def platform_whoami(self, actor_principal_id: str) -> dict:
        actor = _validate_identifier(actor_principal_id, 'principal_id')
        policy = self._effective_platform_policy()
        configured = policy.is_configured()
        policy_version = int(policy.effective_bindings()[0]) if configured else 0
        roles = list(policy.roles_for(principal_id=actor)) if configured else []
        perms = sorted(policy.permissions_for(principal_id=actor)) if configured else []
        return {
            'principal_id': actor,
            'platform_rbac_configured': configured,
            'policy_version': policy_version,
            'roles': roles,
            'permissions': perms,
            'maturity': _honest_maturity(),
        }

    def platform_health(self, actor_principal_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:health:read')
        ready_ok, ready_body = self.readiness()
        cp = self._get_control_plane_store(create=False)
        tenants = cp.list_tenants() if cp is not None else []
        state_counts = {'active': 0, 'suspended': 0, 'archived': 0}
        for t in tenants:
            st = t.get('state')
            if st in state_counts:
                state_counts[st] += 1
        return {
            'status': 'ok' if ready_ok else 'degraded',
            'ready': ready_ok,
            'readiness': ready_body,
            'runtime': self.runtime_counts(),
            'registered_tenants': {
                'total': len(tenants),
                **state_counts,
            },
            'circuit_breakers': self._provider_circuit_breaker.all_snapshots(),
            'routing_telemetry': self._routing_telemetry.summary(force_sync=True),
            'require_registered_tenant': self._require_registered_tenant,
            'maturity': _honest_maturity(),
        }

    def platform_list_tenants(self, actor_principal_id: str, *, state: Optional[str] = None) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:tenant:read')
        cp = self._get_control_plane_store(create=False)
        items = cp.list_tenants(state=state) if cp is not None else []
        return {
            'items': items,
            'count': len(items),
            'maturity': _honest_maturity(),
        }

    def platform_create_tenant(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:tenant:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-tenant-payload-must-be-object')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            rec = cp.create_tenant(
                tenant_id=payload.get('tenant_id'),  # type: ignore[arg-type]
                display_name=payload.get('display_name'),  # type: ignore[arg-type]
                metadata=payload.get('metadata'),
                quota=payload.get('quota'),
                actor=actor,
                request_digest=_cp_canonical_digest(payload),
                actor_authorizer=self._make_platform_tx_authorizer(actor, 'platform:tenant:write'),
            )
        return {'tenant': rec, 'maturity': _honest_maturity()}

    def platform_get_tenant(self, actor_principal_id: str, tenant_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:tenant:read')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_tenant(t_id) if cp is not None else None
        if rec is None:
            raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
        return {'tenant': rec, 'maturity': _honest_maturity()}

    def platform_update_tenant(self, actor_principal_id: str, tenant_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:tenant:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-tenant-payload-must-be-object')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            rec = cp.update_tenant(
                tenant_id=tenant_id,
                expected_version=payload['expected_version'],
                display_name=payload.get('display_name'),
                metadata=payload.get('metadata'),
                quota=payload.get('quota'),
                actor=actor,
                reason=payload.get('reason', ''),
                request_digest=_cp_canonical_digest(payload),
                actor_authorizer=self._make_platform_tx_authorizer(actor, 'platform:tenant:write'),
            )
        return {'tenant': rec, 'maturity': _honest_maturity()}

    def platform_transition_tenant(
        self,
        actor_principal_id: str,
        tenant_id: str,
        target_state: str,
        payload: dict,
    ) -> dict:
        perm_map = {
            'suspended': 'platform:tenant:suspend',
            'active': 'platform:tenant:write',
            'archived': 'platform:tenant:archive',
        }
        perm = perm_map.get(target_state)
        if perm is None:
            raise ValueError(f'control-plane-invalid-tenant-state:{target_state}')
        actor = self._authorize_platform(actor_principal_id, perm)
        if not isinstance(payload, dict):
            raise ValueError('platform-tenant-lifecycle-payload-must-be-object')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            # P0-05: Both actor re-authorization and `suspended -> active` tenant-admin anti-lockout check
            # execute inside `cp.transition_tenant`'s single transaction under unified lock order.
            rec = cp.transition_tenant(
                tenant_id=tenant_id,
                expected_version=payload['expected_version'],
                target_state=target_state,
                actor=actor,
                reason=payload.get('reason'),  # type: ignore[arg-type]
                request_digest=_cp_canonical_digest({'target_state': target_state, **payload}),
                actor_authorizer=self._make_platform_tx_authorizer(actor, perm),
            )
        if target_state in ('suspended', 'archived'):
            # Immediately terminate in-flight external share Range leases & Office sessions across replicas
            try:
                self.preview_service.revoke_active_share_leases(tenant_id)
                self.preview_service.revoke_active_office_sessions(tenant_id)
            except Exception:
                pass
        return {'tenant': rec, 'maturity': _honest_maturity()}

    def platform_get_platform_rbac_policy(self, actor_principal_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:rbac:read')
        policy = self._effective_platform_policy()
        version, bindings, updated_by, updated_at = policy.effective_bindings()
        return {
            'scope': 'platform',
            'tenant_id': None,
            'version': version,
            'source': 'dynamic' if version > 0 else 'static',
            'bindings': bindings,
            'updated_by': updated_by,
            'updated_at': updated_at,
            'maturity': _honest_maturity(),
        }

    def platform_put_platform_rbac_policy(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:rbac:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-rbac-payload-must-be-object')
        if 'expected_version' not in payload or 'bindings' not in payload:
            raise ValueError('platform-rbac-expected-version-and-bindings-required')
        validated_bindings = validate_platform_rbac_bindings(payload['bindings'])

        def _anti_lockout(existing: Optional[dict], new_bindings: Mapping[str, List[str]], _tenant: Optional[dict]) -> None:
            # Re-verify inside the transaction to prevent TOCTOU escalation after concurrent revocation.
            if existing is not None:
                actor_roles = existing.get('bindings', {}).get(actor, ())
                if 'platform_admin' not in actor_roles:
                    raise PermissionError('platform-rbac-permission-denied:platform:rbac:write')
                current_admins = {p for p, roles in existing.get('bindings', {}).items() if 'platform_admin' in roles}
            else:
                if self._static_platform_admin_policy is None:
                    raise PermissionError('platform-admin-policy-unconfigured')
                self._static_platform_admin_policy.authorize(principal_id=actor, permission='platform:rbac:write')
                if hasattr(self._static_platform_admin_policy, 'bindings_dict'):
                    current_admins = {
                        p
                        for p, roles in self._static_platform_admin_policy.bindings_dict().items()  # type: ignore[attr-defined]
                        if 'platform_admin' in roles
                    }
                else:
                    current_admins = {actor}
            admins = [p for p, roles in new_bindings.items() if 'platform_admin' in roles]
            if not admins:
                raise ControlPlaneConflictError('rbac-anti-lockout-last-platform-admin')
            if actor not in admins:
                surviving_existing = [p for p in admins if p in current_admins and p != actor]
                if not surviving_existing:
                    raise ControlPlaneConflictError('rbac-anti-lockout-self-demotion')

        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            doc = cp.put_rbac_policy(
                scope='platform',
                tenant_id=None,
                expected_version=payload['expected_version'],
                bindings=validated_bindings,
                actor=actor,
                reason=payload.get('reason'),  # type: ignore[arg-type]
                request_digest=_cp_canonical_digest(payload),
                anti_lockout_validator=_anti_lockout,
            )
        return {**doc, 'source': 'dynamic', 'maturity': _honest_maturity()}

    def platform_get_tenant_rbac_policy(self, actor_principal_id: str, tenant_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:rbac:read')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        cp = self._get_control_plane_store(create=False)
        layered = LayeredTenantRbacPolicy(static_policy=self._rbac_policy, control_plane_store=cp)
        version, bindings, source, updated_by, updated_at = layered.effective_policy_for_tenant(t_id)
        return {
            'scope': 'tenant',
            'tenant_id': t_id,
            'version': version,
            'source': source,
            'bindings': bindings,
            'updated_by': updated_by,
            'updated_at': updated_at,
            'maturity': _honest_maturity(),
        }

    def platform_put_tenant_rbac_policy(self, actor_principal_id: str, tenant_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:rbac:write')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        if not isinstance(payload, dict):
            raise ValueError('platform-rbac-payload-must-be-object')
        if 'expected_version' not in payload or 'bindings' not in payload:
            raise ValueError('platform-rbac-expected-version-and-bindings-required')
        validated_bindings = validate_tenant_rbac_bindings(payload['bindings'])

        def _anti_lockout(_existing: Optional[dict], new_bindings: Mapping[str, List[str]], tenant_rec: Optional[dict]) -> None:
            if tenant_rec is not None and tenant_rec.get('state') == 'archived':
                raise TenantArchivedError(f'tenant-archived:{t_id}')
            is_suspended = tenant_rec is not None and tenant_rec.get('state') == 'suspended'
            if not is_suspended:
                admins = [p for p, roles in new_bindings.items() if 'tenant_admin' in roles]
                if not admins:
                    raise ControlPlaneConflictError(f'rbac-anti-lockout-last-tenant-admin:{t_id}')

        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            doc = cp.put_rbac_policy(
                scope='tenant',
                tenant_id=t_id,
                expected_version=payload['expected_version'],
                bindings=validated_bindings,
                actor=actor,
                reason=payload.get('reason'),  # type: ignore[arg-type]
                request_digest=_cp_canonical_digest(payload),
                anti_lockout_validator=_anti_lockout,
                actor_authorizer=self._make_platform_tx_authorizer(actor, 'platform:rbac:write'),
            )
        return {**doc, 'source': 'dynamic', 'maturity': _honest_maturity()}

    def platform_list_budget_reservations(
        self,
        actor_principal_id: str,
        tenant_id: str,
        *,
        state: Optional[str] = None,
        grant_id: Optional[str] = None,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:budget:read')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        if state is not None and state not in ('active', 'settled', 'released', 'unresolved'):
            raise ValueError(f'budget-invalid-reservation-state:{state}')
        if grant_id is not None:
            grant_id = _validate_identifier(grant_id, 'grant_id')
        if self._agent_postgres_dsn is None and not (self._tenants_root / t_id / 'agent').exists():
            return {
                'tenant_id': t_id,
                'items': [],
                'next_cursor': None,
                'maturity': _honest_maturity(),
            }
        with self._lease_agent_runner(t_id, actor_principal_id, t_id) as runner:
            if not isinstance(runner._store, AgentBudgetReservationPort):
                items: List[dict] = []
            else:
                items = runner._store.list_budget_reservations(grant_id=grant_id, state=state)
        return {
            'tenant_id': t_id,
            'items': items,
            'next_cursor': None,
            'maturity': _honest_maturity(),
        }

    def platform_freeze_grant(
        self,
        actor_principal_id: str,
        tenant_id: str,
        grant_id: str,
        payload: dict,
    ) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:budget:recover')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        g_id = _validate_identifier(grant_id, 'grant_id')
        if not isinstance(payload, dict):
            raise ValueError('budget-freeze-payload-must-be-object')
        frozen = payload.get('frozen')
        if type(frozen) is not bool:
            raise ValueError('budget-freeze-flag-must-be-bool')
        reason = payload.get('reason')
        if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 256:
            raise ValueError('control-plane-reason-required')
        clean_reason = reason.strip()
        if self._agent_postgres_dsn is None and not (self._tenants_root / t_id / 'agent').exists():
            raise ControlPlaneNotFoundError(f'agent-grant-not-found:{g_id}')
        with self._lease_operation():
            with self._lease_agent_runner(t_id, actor, t_id) as runner:
                grant = runner._store.get_grant(g_id)
                if grant is None:
                    raise ControlPlaneNotFoundError(f'agent-grant-not-found:{g_id}')
                if grant.get('tenant_id') != t_id:
                    raise PermissionError('cross-tenant-access-denied')
                if not isinstance(runner._store, AgentBudgetReservationPort):
                    raise RuntimeError('budget-reservation-port-unavailable')
                runner._store.set_grant_budget_frozen(grant_id=g_id, tenant_id=t_id, frozen=frozen)
                updated_grant = runner._store.get_grant(g_id)
            if frozen:
                # P0-04: Budget freeze cascades across active control_lease / connection / slot_grant
                self._cascade_revoke_agent_grant_resources(t_id, g_id, reason='budget-frozen')
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            audit_ev = cp.append_audit_event(
                tenant_id=t_id,
                actor_principal_id=actor,
                action='budget.grant.freeze' if frozen else 'budget.grant.unfreeze',
                request_digest=_cp_canonical_digest({'tenant_id': t_id, 'grant_id': g_id, **payload}),
                payload={'grant_id': g_id, 'frozen': frozen, 'reason': clean_reason},
            )
        return {
            'tenant_id': t_id,
            'grant_id': g_id,
            'budget_frozen': bool((updated_grant or {}).get('budget_frozen', frozen)),
            'audit_event_id': audit_ev['event_id'],
            'maturity': _honest_maturity(),
        }

    def platform_reconcile_budget_reservation(
        self,
        actor_principal_id: str,
        tenant_id: str,
        turn_id: str,
        payload: dict,
    ) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:budget:recover')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        clean_turn = _validate_identifier(turn_id, 'turn_id')
        if not isinstance(payload, dict):
            raise ValueError('budget-reconcile-payload-must-be-object')
        g_id = _validate_identifier(payload.get('grant_id'), 'grant_id')
        wo_id = _validate_identifier(payload.get('work_order_id'), 'work_order_id')
        provider_id = payload.get('provider_id')
        model = payload.get('model')
        response_digest = payload.get('response_digest')
        entry_digest = payload.get('entry_digest')
        execution_id = payload.get('execution_id')
        owner_epoch = payload.get('owner_epoch')
        reason = payload.get('reason')
        observed_usage = payload.get('observed_usage', True)
        prompt_tokens = payload.get('prompt_tokens')
        completion_tokens = payload.get('completion_tokens')
        total_tokens = payload.get('total_tokens')
        if (
            not isinstance(provider_id, str) or not provider_id.strip()
            or not isinstance(model, str) or not model.strip()
            or not isinstance(response_digest, str) or not response_digest.strip()
            or not isinstance(entry_digest, str) or not entry_digest.strip()
            or not isinstance(execution_id, str) or not execution_id.strip()
            or type(owner_epoch) is not int or owner_epoch < 1
            or type(observed_usage) is not bool
            or type(prompt_tokens) is not int or prompt_tokens < 0
            or type(completion_tokens) is not int or completion_tokens < 0
            or type(total_tokens) is not int or total_tokens < 0
            or total_tokens != prompt_tokens + completion_tokens
        ):
            raise ValueError('budget-reconcile-invalid-settlement-evidence')
        if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 256:
            raise ValueError('control-plane-reason-required')
        clean_reason = reason.strip()

        if self._agent_postgres_dsn is None and not (self._tenants_root / t_id / 'agent').exists():
            raise ControlPlaneNotFoundError(f'budget-reservation-not-found:{clean_turn}')
        with self._lease_operation():
            with self._lease_agent_runner(t_id, actor, t_id) as runner:
                if not isinstance(runner._store, AgentBudgetReservationPort):
                    raise RuntimeError('budget-reservation-port-unavailable')
                existing = runner._store.get_budget_reservation(clean_turn)
                if existing is None:
                    raise ControlPlaneNotFoundError(f'budget-reservation-not-found:{clean_turn}')
                if existing.get('tenant_id') != t_id or existing.get('grant_id') != g_id:
                    raise ControlPlaneConflictError('budget-reservation-identity-mismatch')
                if existing.get('execution_id') != execution_id or int(existing.get('owner_epoch', 0)) != owner_epoch:
                    raise ControlPlaneConflictError('budget-reservation-fence-mismatch')
                if existing.get('state') not in ('unresolved', 'settled'):
                    raise ControlPlaneConflictError(f'budget-reservation-not-reconcilable:{existing.get("state")}')
                try:
                    settlement = runner._store.commit_usage_and_settle_reservation(
                        turn_id=clean_turn,
                        grant_id=g_id,
                        tenant_id=t_id,
                        work_order_id=wo_id,
                        provider_id=provider_id.strip(),
                        model=model.strip(),
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        total_tokens=total_tokens,
                        response_digest=response_digest.strip(),
                        entry_digest=entry_digest.strip(),
                        execution_id=execution_id.strip(),
                        owner_epoch=owner_epoch,
                        observed_usage=observed_usage,
                        allow_unresolved_reconcile=True,
                    )
                except ValueError as exc:
                    msg = str(exc)
                    if any(tok in msg for tok in ('fenced', 'conflict', 'mismatch', 'unresolved', 'settled')):
                        raise ControlPlaneConflictError(msg) from exc
                    raise

            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            audit_ev = cp.append_audit_event(
                tenant_id=t_id,
                actor_principal_id=actor,
                action='budget.reservation.reconcile',
                request_digest=_cp_canonical_digest({'tenant_id': t_id, 'turn_id': clean_turn, **payload}),
                payload={
                    'turn_id': clean_turn,
                    'grant_id': g_id,
                    'total_tokens': total_tokens,
                    'execution_id': execution_id.strip(),
                    'owner_epoch': owner_epoch,
                    'reason': clean_reason,
                },
            )
        return {
            'tenant_id': t_id,
            'turn_id': clean_turn,
            'grant_id': g_id,
            'settlement': settlement,
            'audit_event_id': audit_ev['event_id'],
            'maturity': _honest_maturity(),
        }

    def platform_list_audit_events(
        self,
        actor_principal_id: str,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:audit:read')
        cp = self._get_control_plane_store(create=False)
        res = (
            cp.list_audit_events(tenant_id=tenant_id, limit=limit, cursor=cursor)
            if cp is not None
            else {'items': [], 'next_cursor': None}
        )
        return {**res, 'maturity': _honest_maturity()}

    def platform_erase_tenant_session(
        self,
        actor_principal_id: str,
        tenant_id: str,
        session_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:session:erase')
        t_id = _validate_identifier(tenant_id, 'tenant_id')
        reason = 'platform-compliance-erasure'
        if payload is not None:
            if not isinstance(payload, dict):
                raise ValueError('agent-session-delete-payload-must-be-object')
            if 'reason' in payload and isinstance(payload['reason'], str) and payload['reason'].strip():
                reason = payload['reason'].strip()[:256]
        if self._agent_postgres_dsn is None and not (self._tenants_root / t_id / 'agent').exists():
            raise ControlPlaneNotFoundError(f'agent-session-not-found:{session_id}')
        with self._lease_operation():
            with self._lease_agent_runner(t_id, actor, t_id) as runner:
                res = runner.delete_session(
                    caller_tenant_id=t_id,
                    caller_principal_id=actor,
                    session_id=session_id,
                    reason=reason,
                    allow_tenant_admin_override=True,
                )
            sync_ob_owner = f'platform-erase-{os.getpid()}-{secrets.token_hex(4)}'
            if hasattr(self, '_acquire_session_cleanup_outbox_for_sync'):
                claim_status, claimed_ob = self._acquire_session_cleanup_outbox_for_sync(
                    t_id, actor, session_id, owner=sync_ob_owner
                )
            else:
                try:
                    claimed_ob = self._claim_session_cleanup_outbox(t_id, actor, session_id, owner=sync_ob_owner)
                    if claimed_ob is not None:
                        claim_status = 'claimed'
                    elif hasattr(self, '_has_session_cleanup_outbox'):
                        has_ob = self._has_session_cleanup_outbox(t_id, actor, session_id)
                        claim_status = 'claimed_by_other' if has_ob is True else ('no_outbox' if has_ob is False else 'store_error')
                    else:
                        claim_status = 'store_error'
                except Exception:
                    claim_status, claimed_ob = 'store_error', None
            ob_owner = str(claimed_ob['claim_owner']) if claimed_ob is not None else None
            ob_epoch = int(claimed_ob['claim_epoch']) if claimed_ob is not None else None
            wave2_erasure = (
                self._erase_wave2_session_state(t_id, session_id, reason=reason)
                if hasattr(self, '_erase_wave2_session_state')
                else {'barriers_written': True, 'physical_cleanup_complete': True}
            )
            wave2_done = bool(
                isinstance(wave2_erasure, Mapping)
                and wave2_erasure.get('barriers_written')
                and wave2_erasure.get('physical_cleanup_complete')
            )
            if claim_status in ('claimed_by_other', 'store_error'):
                sandbox_teardown = (
                    'cleanup_claimed_by_other_owner'
                    if claim_status == 'claimed_by_other'
                    else 'cleanup_deferred_outbox_unavailable'
                )
                handoff_id = ''
                tool_result_erasure = 'deferred'
                cleanup_error = None
            else:
                sandbox_teardown, handoff_id = self._teardown_session_sandbox_with_handoff(t_id, session_id)
                tool_result_erasure = self._erase_session_tool_results(t_id, session_id) if hasattr(self, '_erase_session_tool_results') else 'erased'
                cleanup_error = None
                try:
                    self._delete_session_context_checkpoint(t_id, session_id)
                except OSError as exc:
                    cleanup_error = exc
            sandbox_done = (
                sandbox_teardown in ('destroyed', 'not_found', 'not_configured')
                or (sandbox_teardown == 'deferred_erasure_job' and bool(handoff_id))
            )
            if claimed_ob is not None:
                if sandbox_done and tool_result_erasure == 'erased' and cleanup_error is None and wave2_done:
                    self._mark_session_cleanup_outbox_completed(
                        t_id, actor, session_id, claim_owner=ob_owner, claim_epoch=ob_epoch
                    )
                else:
                    self._mark_session_cleanup_outbox_pending(
                        t_id,
                        actor,
                        session_id,
                        last_error=(
                            f'sandbox={sandbox_teardown};tools={tool_result_erasure};'
                            f'ckpt={type(cleanup_error).__name__ if cleanup_error else "ok"};'
                            f'wave2={"ok" if wave2_done else "incomplete"}'
                        ),
                        claim_owner=ob_owner,
                        claim_epoch=ob_epoch,
                    )
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            audit_ev = cp.append_audit_event(
                tenant_id=t_id,
                actor_principal_id=actor,
                action='session.compliance_erase',
                request_digest=_cp_canonical_digest({'tenant_id': t_id, 'session_id': session_id, 'reason': reason}),
                payload={
                    'session_id': session_id,
                    'reason': reason,
                    'tombstone_digest': res.get('tombstone_digest'),
                    'context_cleanup': 'failed' if cleanup_error else 'completed',
                    'sandbox_teardown': sandbox_teardown,
                    'wave2_cleanup': 'completed' if wave2_done else 'incomplete',
                },
            )
            if cleanup_error:
                raise OSError('session-erased-context-cleanup-failed') from cleanup_error
        out = {
            **res,
            'sandbox_teardown': sandbox_teardown,
            'wave2_erasure': wave2_erasure,
            'audit_event_id': audit_ev['event_id'],
            'maturity': _honest_maturity(),
        }
        if not wave2_done:
            out['erasure_cleanup_incomplete'] = True
        return out

    def _decorate_provider_record(
        self,
        rec: dict,
        *,
        circuit_snapshot: Optional[dict] = None,
        force_sync: bool = False,
    ) -> dict:
        env_var = str(rec.get('api_key_env_var') or '').strip()
        if not env_var:
            key_configured = True
        else:
            try:
                safe_env = _validate_provider_key_env_var(env_var)
                key_configured = bool(os.environ.get(safe_env, '').strip())
            except ValueError:
                key_configured = False
        pid = str(rec.get('provider_id', ''))
        snap = (
            circuit_snapshot
            if circuit_snapshot is not None
            else self._provider_circuit_breaker.snapshot(pid, force_sync=force_sync)
        )
        return {
            **rec,
            'api_key_configured': key_configured,
            'circuit': snap,
        }

    def platform_list_providers(self, actor_principal_id: str, *, tenant_scope: Optional[str] = None) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        raw_items = cp.list_model_providers(tenant_scope=tenant_scope) if cp is not None else []
        snaps = self._provider_circuit_breaker.all_snapshots(force_sync=True)
        items = [
            self._decorate_provider_record(
                r,
                circuit_snapshot=snaps.get(str(r.get('provider_id', ''))),
                force_sync=False,
            )
            for r in raw_items
        ]
        return {'items': items, 'count': len(items), 'maturity': _honest_maturity()}

    def platform_create_provider(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-provider-payload-must-be-object')
        allowed_keys = {
            'provider_id', 'display_name', 'provider_kind', 'base_url',
            'api_key_env_var', 'models', 'tenant_scope', 'enabled', 'timeout_seconds', 'icon',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-provider-unknown-field:{unknown_keys[0]}')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.create_model_provider(
                    provider_id=payload.get('provider_id'),  # type: ignore[arg-type]
                    display_name=payload.get('display_name'),  # type: ignore[arg-type]
                    provider_kind=payload.get('provider_kind', 'openai_compat'),  # type: ignore[arg-type]
                    base_url=payload.get('base_url', ''),  # type: ignore[arg-type]
                    api_key_env_var=payload.get('api_key_env_var', ''),  # type: ignore[arg-type]
                    models=payload.get('models'),  # type: ignore[arg-type]
                    tenant_scope=payload.get('tenant_scope'),
                    enabled=payload.get('enabled', True),
                    timeout_seconds=payload.get('timeout_seconds', 30.0),
                    icon=payload.get('icon'),
                    actor=actor,
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'provider': self._decorate_provider_record(rec), 'maturity': _honest_maturity()}

    def platform_get_provider(self, actor_principal_id: str, provider_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_model_provider(provider_id) if cp is not None else None
        if rec is None:
            raise ControlPlaneNotFoundError(f'provider-not-found:{provider_id}')
        return {'provider': self._decorate_provider_record(rec, force_sync=True), 'maturity': _honest_maturity()}

    def platform_update_provider(self, actor_principal_id: str, provider_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-provider-payload-must-be-object')
        allowed_keys = {
            'expected_version', 'display_name', 'base_url', 'api_key_env_var',
            'models', 'enabled', 'timeout_seconds', 'icon', 'reason',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-provider-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.update_model_provider(
                    provider_id=provider_id,
                    expected_version=payload['expected_version'],
                    display_name=payload.get('display_name'),
                    base_url=payload.get('base_url'),
                    api_key_env_var=payload.get('api_key_env_var'),
                    models=payload.get('models'),
                    enabled=payload.get('enabled'),
                    timeout_seconds=payload.get('timeout_seconds'),
                    icon=payload['icon'] if 'icon' in payload else CONTROL_PLANE_UNSET,
                    actor=actor,
                    reason=payload.get('reason', ''),
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'provider': self._decorate_provider_record(rec), 'maturity': _honest_maturity()}

    def platform_delete_provider(self, actor_principal_id: str, provider_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-provider-payload-must-be-object')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                res = cp.delete_model_provider(
                    provider_id=provider_id,
                    expected_version=payload['expected_version'],
                    actor=actor,
                    reason=payload.get('reason'),  # type: ignore[arg-type]
                    request_digest=_cp_canonical_digest(payload),
                )
            self._provider_circuit_breaker.reset(provider_id)
        return {**res, 'maturity': _honest_maturity()}

    def platform_probe_provider_health(self, actor_principal_id: str, provider_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_model_provider(provider_id) if cp is not None else None
        if rec is None:
            raise ControlPlaneNotFoundError(f'provider-not-found:{provider_id}')
        decorated = self._decorate_provider_record(rec, force_sync=True)
        if rec['provider_kind'] == 'stub':
            probe = {'reachable': True, 'status_code': 200, 'latency_ms': 0.0, 'model_count': len(rec['models']), 'error': None}
        else:
            env_var = str(rec.get('api_key_env_var') or '').strip()
            api_key = None
            env_forbidden = False
            if env_var:
                try:
                    safe_env = _validate_provider_key_env_var(env_var)
                    api_key = os.environ.get(safe_env, '').strip() or None
                except ValueError:
                    env_forbidden = True
            if env_forbidden:
                probe = {
                    'reachable': False,
                    'status_code': None,
                    'latency_ms': 0.0,
                    'model_count': None,
                    'error': 'api-key-env-forbidden',
                }
            elif env_var and api_key is None:
                probe = {
                    'reachable': False,
                    'status_code': None,
                    'latency_ms': 0.0,
                    'model_count': None,
                    'error': 'api-key-env-missing',
                }
            else:
                probe = probe_openai_compatible_provider(
                    rec['base_url'],
                    api_key=api_key,
                    timeout_seconds=min(8.0, float(rec.get('timeout_seconds', 10.0))),
                )
        return {
            'provider_id': rec['provider_id'],
            'provider_kind': rec['provider_kind'],
            'api_key_configured': decorated['api_key_configured'],
            'probe': probe,
            'maturity': _honest_maturity(),
        }

    def platform_reset_provider_circuit(
        self,
        actor_principal_id: str,
        provider_id: str,
        payload: dict,
    ) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-provider-circuit-reset-payload-must-be-object')
        unknown_keys = sorted(set(payload.keys()) - {'reason'})
        if unknown_keys:
            raise ValueError(f'platform-provider-circuit-reset-unknown-field:{unknown_keys[0]}')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                res = cp.reset_provider_circuit(
                    provider_id=provider_id,
                    actor=actor,
                    reason=payload.get('reason'),  # type: ignore[arg-type]
                    request_digest=_cp_canonical_digest({'provider_id': provider_id, **payload}),
                )
            self._provider_circuit_breaker.reset(provider_id)
        return {**res, 'maturity': _honest_maturity()}

    def platform_list_model_roles(self, actor_principal_id: str, *, enabled_only: bool = False) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        if cp is not None and hasattr(cp, 'list_model_roles'):
            items = cp.list_model_roles(enabled_only=enabled_only)
        else:
            items = default_builtin_model_roles()
            if enabled_only:
                items = [r for r in items if r.get('enabled')]
        return {'items': items, 'count': len(items), 'maturity': _honest_maturity()}

    def platform_create_model_role(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-role-payload-must-be-object')
        allowed_keys = {
            'role_id', 'display_name', 'description',
            'default_input_modalities', 'default_output_modalities',
            'allowed_completion_modes', 'default_usage_dimension',
            'default_allow_tool_calls', 'require_structured_output',
            'enabled', 'metadata',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-model-role-unknown-field:{unknown_keys[0]}')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.create_model_role(
                    role_id=payload.get('role_id'),  # type: ignore[arg-type]
                    display_name=payload.get('display_name'),  # type: ignore[arg-type]
                    description=payload.get('description', ''),  # type: ignore[arg-type]
                    default_input_modalities=payload.get('default_input_modalities'),  # type: ignore[arg-type]
                    default_output_modalities=payload.get('default_output_modalities'),  # type: ignore[arg-type]
                    allowed_completion_modes=payload.get('allowed_completion_modes'),  # type: ignore[arg-type]
                    default_usage_dimension=payload.get('default_usage_dimension'),  # type: ignore[arg-type]
                    default_allow_tool_calls=payload.get('default_allow_tool_calls', True),
                    require_structured_output=payload.get('require_structured_output', False),
                    enabled=payload.get('enabled', True),
                    metadata=payload.get('metadata'),
                    actor=actor,
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'role': rec, 'maturity': _honest_maturity()}

    def platform_get_model_role(self, actor_principal_id: str, role_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        if cp is not None and hasattr(cp, 'get_model_role'):
            rec = cp.get_model_role(role_id)
        else:
            rec = next((r for r in default_builtin_model_roles() if r['role_id'] == role_id), None)
        if rec is None:
            raise ControlPlaneNotFoundError(f'model-role-not-found:{role_id}')
        return {'role': rec, 'maturity': _honest_maturity()}

    def platform_update_model_role(self, actor_principal_id: str, role_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-role-payload-must-be-object')
        allowed_keys = {
            'expected_version', 'display_name', 'description',
            'default_input_modalities', 'default_output_modalities',
            'allowed_completion_modes', 'default_usage_dimension',
            'default_allow_tool_calls', 'require_structured_output',
            'enabled', 'metadata', 'reason',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-model-role-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.update_model_role(
                    role_id=role_id,
                    expected_version=payload['expected_version'],
                    display_name=payload.get('display_name'),
                    description=payload.get('description'),
                    default_input_modalities=payload.get('default_input_modalities'),
                    default_output_modalities=payload.get('default_output_modalities'),
                    allowed_completion_modes=payload.get('allowed_completion_modes'),
                    default_usage_dimension=payload.get('default_usage_dimension'),
                    default_allow_tool_calls=payload.get('default_allow_tool_calls'),
                    require_structured_output=payload.get('require_structured_output'),
                    enabled=payload.get('enabled'),
                    metadata=payload.get('metadata'),
                    actor=actor,
                    reason=payload.get('reason', ''),
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'role': rec, 'maturity': _honest_maturity()}

    def platform_delete_model_role(self, actor_principal_id: str, role_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-role-payload-must-be-object')
        unknown_keys = sorted(set(payload.keys()) - {'expected_version', 'reason'})
        if unknown_keys:
            raise ValueError(f'platform-model-role-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                res = cp.delete_model_role(
                    role_id=role_id,
                    expected_version=payload['expected_version'],
                    actor=actor,
                    reason=payload.get('reason'),  # type: ignore[arg-type]
                    request_digest=_cp_canonical_digest(payload),
                )
        return {**res, 'maturity': _honest_maturity()}

    def _decorate_offering_record(
        self,
        rec: dict,
        *,
        telemetry_snapshot: Optional[dict] = None,
        use_prefetched: bool = False,
        force_sync: bool = False,
    ) -> dict:
        oid = str(rec.get('offering_id', ''))
        tel = (
            telemetry_snapshot
            if use_prefetched
            else self._routing_telemetry.offering_snapshot(oid, force_sync=force_sync)
        )
        return {**rec, 'live_telemetry': tel}

    def platform_list_model_offerings(
        self,
        actor_principal_id: str,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        raw_items = (
            cp.list_model_offerings(
                tenant_scope=tenant_scope,
                model_role=model_role,
                provider_id=provider_id,
                enabled_only=enabled_only,
            )
            if cp is not None and hasattr(cp, 'list_model_offerings')
            else []
        )
        tel_snaps = self._routing_telemetry.all_offering_snapshots(force_sync=True)
        items = [
            self._decorate_offering_record(
                r,
                telemetry_snapshot=tel_snaps.get(str(r.get('offering_id', ''))),
                use_prefetched=True,
            )
            for r in raw_items
        ]
        return {'items': items, 'count': len(items), 'maturity': _honest_maturity()}

    def platform_create_model_offering(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-offering-payload-must-be-object')
        allowed_keys = {
            'offering_id', 'provider_id', 'model_id', 'display_name', 'model_role',
            'input_modalities', 'output_modalities', 'completion_mode', 'usage_dimension',
            'context_window', 'priority', 'allow_tool_calls', 'tier',
            'cost_per_1k_tokens', 'latency_ms_p50', 'tenant_scope', 'enabled', 'metadata', 'icon',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-model-offering-unknown-field:{unknown_keys[0]}')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.create_model_offering(
                    offering_id=payload.get('offering_id'),  # type: ignore[arg-type]
                    provider_id=payload.get('provider_id'),  # type: ignore[arg-type]
                    model_id=payload.get('model_id'),  # type: ignore[arg-type]
                    display_name=payload.get('display_name'),  # type: ignore[arg-type]
                    model_role=payload.get('model_role'),  # type: ignore[arg-type]
                    input_modalities=payload.get('input_modalities'),
                    output_modalities=payload.get('output_modalities'),
                    completion_mode=payload.get('completion_mode'),
                    usage_dimension=payload.get('usage_dimension'),
                    context_window=payload.get('context_window', 128000),
                    priority=payload.get('priority', 100),
                    allow_tool_calls=payload.get('allow_tool_calls'),
                    tier=payload.get('tier', 'balanced'),
                    cost_per_1k_tokens=payload.get('cost_per_1k_tokens', 0.0),
                    latency_ms_p50=payload.get('latency_ms_p50', 0),
                    tenant_scope=payload.get('tenant_scope'),
                    enabled=payload.get('enabled', True),
                    metadata=payload.get('metadata'),
                    icon=payload.get('icon'),
                    actor=actor,
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'offering': rec, 'maturity': _honest_maturity()}

    def platform_get_model_offering(self, actor_principal_id: str, offering_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_model_offering(offering_id) if cp is not None and hasattr(cp, 'get_model_offering') else None
        if rec is None:
            raise ControlPlaneNotFoundError(f'model-offering-not-found:{offering_id}')
        return {'offering': self._decorate_offering_record(rec, force_sync=True), 'maturity': _honest_maturity()}

    def platform_update_model_offering(self, actor_principal_id: str, offering_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-offering-payload-must-be-object')
        allowed_keys = {
            'expected_version', 'provider_id', 'model_id', 'display_name', 'model_role',
            'input_modalities', 'output_modalities', 'completion_mode', 'usage_dimension',
            'context_window', 'priority', 'allow_tool_calls', 'tier',
            'cost_per_1k_tokens', 'latency_ms_p50', 'enabled', 'metadata', 'icon', 'reason',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-model-offering-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.update_model_offering(
                    offering_id=offering_id,
                    expected_version=payload['expected_version'],
                    provider_id=payload.get('provider_id'),
                    model_id=payload.get('model_id'),
                    display_name=payload.get('display_name'),
                    model_role=payload.get('model_role'),
                    input_modalities=payload.get('input_modalities'),
                    output_modalities=payload.get('output_modalities'),
                    completion_mode=payload.get('completion_mode'),
                    usage_dimension=payload.get('usage_dimension'),
                    context_window=payload.get('context_window'),
                    priority=payload.get('priority'),
                    allow_tool_calls=payload.get('allow_tool_calls'),
                    tier=payload.get('tier'),
                    cost_per_1k_tokens=payload.get('cost_per_1k_tokens'),
                    latency_ms_p50=payload.get('latency_ms_p50'),
                    enabled=payload.get('enabled'),
                    metadata=payload.get('metadata'),
                    icon=payload['icon'] if 'icon' in payload else CONTROL_PLANE_UNSET,
                    actor=actor,
                    reason=payload.get('reason', ''),
                    request_digest=_cp_canonical_digest(payload),
                )
            if payload.get('provider_id') is not None or payload.get('model_id') is not None:
                self._routing_telemetry.forget_offering(offering_id)
        return {'offering': self._decorate_offering_record(rec), 'maturity': _honest_maturity()}

    def platform_delete_model_offering(self, actor_principal_id: str, offering_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-offering-payload-must-be-object')
        unknown_keys = sorted(set(payload.keys()) - {'expected_version', 'reason'})
        if unknown_keys:
            raise ValueError(f'platform-model-offering-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                res = cp.delete_model_offering(
                    offering_id=offering_id,
                    expected_version=payload['expected_version'],
                    actor=actor,
                    reason=payload.get('reason'),  # type: ignore[arg-type]
                    request_digest=_cp_canonical_digest(payload),
                )
            self._routing_telemetry.forget_offering(offering_id)
        return {**res, 'maturity': _honest_maturity()}

    def platform_resolve_model_offering(self, actor_principal_id: str, payload: dict) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        if not isinstance(payload, dict):
            raise ValueError('platform-model-offering-resolve-payload-must-be-object')
        allowed_keys = {
            'tenant_id', 'model_role', 'required_input_modalities',
            'required_output_modalities', 'required_completion_mode',
            'allowed_models', 'explicit_model', 'selection_strategy',
            'required_tier', 'min_context_window', 'max_cost_per_1k_tokens',
            'max_latency_ms', 'exclude_provider_ids', 'use_circuit_breaker',
            'use_live_telemetry',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-model-offering-resolve-unknown-field:{unknown_keys[0]}')
        use_cb = payload.get('use_circuit_breaker', False)
        if type(use_cb) is not bool:
            raise ValueError('platform-model-offering-resolve-invalid-use-circuit-breaker')
        use_live = payload.get('use_live_telemetry', False)
        if type(use_live) is not bool:
            raise ValueError('platform-model-offering-resolve-invalid-use-live-telemetry')
        obs_latencies = self._routing_telemetry.observed_p50_by_offering(force_sync=True) if use_live else None
        raw_exclude = payload.get('exclude_provider_ids')
        exclude_set: set[str] = set()
        if raw_exclude is not None:
            if not isinstance(raw_exclude, list) or not all(isinstance(x, str) and x.strip() for x in raw_exclude):
                raise ValueError('platform-model-offering-resolve-invalid-exclude-provider-ids')
            exclude_set.update(x.strip() for x in raw_exclude)
        if use_cb:
            exclude_set.update(self._provider_circuit_breaker.open_provider_ids())
        eff_exclude = sorted(exclude_set) if exclude_set else None
        strategy = payload.get('selection_strategy')
        eff_strategy = strategy if strategy is not None else 'priority'
        cp = self._get_control_plane_store(create=False)
        if cp is not None and hasattr(cp, 'resolve_model_offering'):
            res = cp.resolve_model_offering(
                tenant_id=payload.get('tenant_id'),  # type: ignore[arg-type]
                model_role=payload.get('model_role'),  # type: ignore[arg-type]
                required_input_modalities=payload.get('required_input_modalities'),
                required_output_modalities=payload.get('required_output_modalities'),
                required_completion_mode=payload.get('required_completion_mode'),
                allowed_models=payload.get('allowed_models'),
                explicit_model=payload.get('explicit_model'),
                selection_strategy=eff_strategy,
                required_tier=payload.get('required_tier'),
                min_context_window=payload.get('min_context_window'),
                max_cost_per_1k_tokens=payload.get('max_cost_per_1k_tokens'),
                max_latency_ms=payload.get('max_latency_ms'),
                exclude_provider_ids=eff_exclude,
                observed_latency_by_offering=obs_latencies or None,
            )
        else:
            res = resolve_model_offering_from_records(
                roles=default_builtin_model_roles(),
                offerings=[],
                providers=[],
                tenant_id=payload.get('tenant_id'),  # type: ignore[arg-type]
                model_role=payload.get('model_role'),  # type: ignore[arg-type]
                required_input_modalities=payload.get('required_input_modalities'),
                required_output_modalities=payload.get('required_output_modalities'),
                required_completion_mode=payload.get('required_completion_mode'),
                allowed_models=payload.get('allowed_models'),
                explicit_model=payload.get('explicit_model'),
                selection_strategy=eff_strategy,
                required_tier=payload.get('required_tier'),
                min_context_window=payload.get('min_context_window'),
                max_cost_per_1k_tokens=payload.get('max_cost_per_1k_tokens'),
                max_latency_ms=payload.get('max_latency_ms'),
                exclude_provider_ids=eff_exclude,
                observed_latency_by_offering=obs_latencies or None,
            )
        if isinstance(res.get('provider'), dict):
            res = {**res, 'provider': self._decorate_provider_record(res['provider'])}
        return {'resolution': res, 'maturity': _honest_maturity()}

    def platform_list_routing_rules(
        self,
        actor_principal_id: str,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        items = (
            cp.list_routing_rules(tenant_scope=tenant_scope, enabled_only=enabled_only)
            if cp is not None and hasattr(cp, 'list_routing_rules')
            else []
        )
        return {'items': items, 'count': len(items), 'maturity': _honest_maturity()}

    def platform_create_routing_rule(self, actor_principal_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-routing-rule-payload-must-be-object')
        allowed_keys = {
            'rule_id', 'display_name', 'description', 'priority', 'tenant_scope',
            'match', 'target_model_role', 'selection_strategy', 'required_tier',
            'min_context_window', 'max_cost_per_1k_tokens', 'max_latency_ms',
            'required_input_modalities', 'required_output_modalities',
            'enabled', 'metadata',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-routing-rule-unknown-field:{unknown_keys[0]}')
        meta_obj = payload.get('metadata')
        if meta_obj is not None and not isinstance(meta_obj, dict):
            raise ValueError('control-plane-invalid-metadata')
        eff_meta = dict(meta_obj) if isinstance(meta_obj, dict) else {}
        if 'description' in payload and payload['description'] is not None:
            if type(payload['description']) is not str or len(payload['description']) > 512:
                raise ValueError('control-plane-invalid-description')
            if payload['description'].strip():
                eff_meta['description'] = payload['description'].strip()
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.create_routing_rule(
                    rule_id=payload.get('rule_id'),  # type: ignore[arg-type]
                    display_name=payload.get('display_name'),  # type: ignore[arg-type]
                    priority=payload.get('priority', 100),
                    tenant_scope=payload.get('tenant_scope'),
                    match=payload.get('match'),
                    target_model_role=payload.get('target_model_role'),  # type: ignore[arg-type]
                    selection_strategy=payload.get('selection_strategy', 'priority'),
                    required_tier=payload.get('required_tier'),
                    min_context_window=payload.get('min_context_window'),
                    max_cost_per_1k_tokens=payload.get('max_cost_per_1k_tokens'),
                    max_latency_ms=payload.get('max_latency_ms'),
                    required_input_modalities=payload.get('required_input_modalities'),
                    required_output_modalities=payload.get('required_output_modalities'),
                    enabled=payload.get('enabled', True),
                    metadata=eff_meta or None,
                    actor=actor,
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'rule': rec, 'maturity': _honest_maturity()}

    def platform_get_routing_rule(self, actor_principal_id: str, rule_id: str) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_routing_rule(rule_id) if cp is not None and hasattr(cp, 'get_routing_rule') else None
        if rec is None:
            raise ControlPlaneNotFoundError(f'routing-rule-not-found:{rule_id}')
        return {'rule': rec, 'maturity': _honest_maturity()}

    def platform_update_routing_rule(self, actor_principal_id: str, rule_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-routing-rule-payload-must-be-object')
        allowed_keys = {
            'expected_version', 'display_name', 'description', 'priority',
            'match', 'target_model_role', 'selection_strategy', 'required_tier',
            'min_context_window', 'max_cost_per_1k_tokens', 'max_latency_ms',
            'required_input_modalities', 'required_output_modalities',
            'enabled', 'metadata', 'reason',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-routing-rule-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        eff_meta_upd = payload.get('metadata')
        if eff_meta_upd is not None and not isinstance(eff_meta_upd, dict):
            raise ValueError('control-plane-invalid-metadata')
        desc_arg = payload['description'] if 'description' in payload else CONTROL_PLANE_UNSET
        if desc_arg is not CONTROL_PLANE_UNSET and desc_arg is not None:
            if type(desc_arg) is not str or len(desc_arg) > 512:
                raise ValueError('control-plane-invalid-description')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                rec = cp.update_routing_rule(
                    rule_id=rule_id,
                    expected_version=payload['expected_version'],
                    display_name=payload.get('display_name'),
                    priority=payload.get('priority'),
                    match=payload.get('match'),
                    target_model_role=payload.get('target_model_role'),
                    selection_strategy=payload.get('selection_strategy'),
                    required_tier=payload['required_tier'] if 'required_tier' in payload else CONTROL_PLANE_UNSET,
                    min_context_window=payload['min_context_window'] if 'min_context_window' in payload else CONTROL_PLANE_UNSET,
                    max_cost_per_1k_tokens=payload['max_cost_per_1k_tokens'] if 'max_cost_per_1k_tokens' in payload else CONTROL_PLANE_UNSET,
                    max_latency_ms=payload['max_latency_ms'] if 'max_latency_ms' in payload else CONTROL_PLANE_UNSET,
                    required_input_modalities=payload.get('required_input_modalities'),
                    required_output_modalities=payload.get('required_output_modalities'),
                    enabled=payload.get('enabled'),
                    metadata=eff_meta_upd,
                    description=desc_arg,
                    actor=actor,
                    reason=payload.get('reason', ''),
                    request_digest=_cp_canonical_digest(payload),
                )
        return {'rule': rec, 'maturity': _honest_maturity()}

    def platform_delete_routing_rule(self, actor_principal_id: str, rule_id: str, payload: dict) -> dict:
        actor = self._authorize_platform(actor_principal_id, 'platform:provider:write')
        if not isinstance(payload, dict):
            raise ValueError('platform-routing-rule-payload-must-be-object')
        unknown_keys = sorted(set(payload.keys()) - {'expected_version', 'reason'})
        if unknown_keys:
            raise ValueError(f'platform-routing-rule-unknown-field:{unknown_keys[0]}')
        if 'expected_version' not in payload:
            raise ValueError('control-plane-expected-version-required')
        with self._lease_operation():
            cp = self._get_control_plane_store(create=True)
            assert cp is not None
            with self._platform_tx_auth(cp, actor, 'platform:provider:write'):
                res = cp.delete_routing_rule(
                    rule_id=rule_id,
                    expected_version=payload['expected_version'],
                    actor=actor,
                    reason=payload.get('reason'),  # type: ignore[arg-type]
                    request_digest=_cp_canonical_digest(payload),
                )
        return {**res, 'maturity': _honest_maturity()}

    def platform_evaluate_routing_rules(self, actor_principal_id: str, payload: dict) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:provider:read')
        if not isinstance(payload, dict):
            raise ValueError('platform-routing-rule-evaluate-payload-must-be-object')
        allowed_keys = {
            'tenant_id', 'task_tag', 'has_tools', 'input_modalities',
            'required_input_modalities', 'required_output_modalities',
            'required_completion_mode', 'execution_surface', 'prompt_chars',
            'allowed_models', 'exclude_provider_ids', 'use_circuit_breaker',
            'use_live_telemetry',
        }
        unknown_keys = sorted(set(payload.keys()) - allowed_keys)
        if unknown_keys:
            raise ValueError(f'platform-routing-rule-evaluate-unknown-field:{unknown_keys[0]}')
        use_cb = payload.get('use_circuit_breaker', False)
        if type(use_cb) is not bool:
            raise ValueError('platform-routing-rule-evaluate-invalid-use-circuit-breaker')
        use_live = payload.get('use_live_telemetry', False)
        if type(use_live) is not bool:
            raise ValueError('platform-routing-rule-evaluate-invalid-use-live-telemetry')
        obs_latencies = self._routing_telemetry.observed_p50_by_offering(force_sync=True) if use_live else None
        raw_exclude = payload.get('exclude_provider_ids')
        exclude_set: set[str] = set()
        if raw_exclude is not None:
            if not isinstance(raw_exclude, list) or not all(isinstance(x, str) and x.strip() for x in raw_exclude):
                raise ValueError('platform-routing-rule-evaluate-invalid-exclude-provider-ids')
            exclude_set.update(x.strip() for x in raw_exclude)
        if use_cb:
            exclude_set.update(self._provider_circuit_breaker.open_provider_ids())
        eff_exclude = sorted(exclude_set) if exclude_set else None
        has_tools = payload.get('has_tools', False)
        if type(has_tools) is not bool:
            raise ValueError('platform-routing-rule-evaluate-invalid-has-tools')
        prompt_chars = payload.get('prompt_chars', 0)
        if type(prompt_chars) is not int or prompt_chars < 0:
            raise ValueError('platform-routing-rule-evaluate-invalid-prompt-chars')
        cp = self._get_control_plane_store(create=False)
        if cp is not None and hasattr(cp, 'evaluate_routing_rules'):
            res = cp.evaluate_routing_rules(
                tenant_id=payload.get('tenant_id'),  # type: ignore[arg-type]
                task_tag=payload.get('task_tag'),
                has_tools=has_tools,
                input_modalities=payload.get('input_modalities'),
                required_input_modalities=payload.get('required_input_modalities'),
                required_output_modalities=payload.get('required_output_modalities'),
                required_completion_mode=payload.get('required_completion_mode'),
                execution_surface=payload.get('execution_surface'),
                prompt_chars=prompt_chars,
                allowed_models=payload.get('allowed_models'),
                exclude_provider_ids=eff_exclude,
                observed_latency_by_offering=obs_latencies or None,
            )
        else:
            res = evaluate_routing_rules_from_records(
                rules=[],
                roles=default_builtin_model_roles(),
                offerings=[],
                providers=[],
                tenant_id=payload.get('tenant_id'),  # type: ignore[arg-type]
                task_tag=payload.get('task_tag'),
                has_tools=has_tools,
                input_modalities=payload.get('input_modalities'),
                required_input_modalities=payload.get('required_input_modalities'),
                required_output_modalities=payload.get('required_output_modalities'),
                required_completion_mode=payload.get('required_completion_mode'),
                execution_surface=payload.get('execution_surface'),
                prompt_chars=prompt_chars,
                allowed_models=payload.get('allowed_models'),
                exclude_provider_ids=eff_exclude,
                observed_latency_by_offering=obs_latencies or None,
            )
        if isinstance(res.get('resolution'), dict) and isinstance(res['resolution'].get('provider'), dict):
            res = {
                **res,
                'resolution': {
                    **res['resolution'],
                    'provider': self._decorate_provider_record(res['resolution']['provider']),
                },
            }
        return {'evaluation': res, 'maturity': _honest_maturity()}

    def platform_list_routing_decisions(
        self,
        actor_principal_id: str,
        *,
        tenant_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 100,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:audit:read')
        clean_tenant, clean_outcome, clean_limit = self._validate_routing_decision_query(
            tenant_id=tenant_id,
            outcome=outcome,
            limit=limit,
        )
        cp = self._get_control_plane_store(create=False)
        items = (
            cp.list_routing_decisions(tenant_id=clean_tenant, outcome=clean_outcome, limit=clean_limit)
            if (cp is not None and hasattr(cp, 'list_routing_decisions'))
            else []
        )
        return {'items': items, 'count': len(items), 'maturity': _honest_maturity()}

    def platform_get_routing_analytics(
        self,
        actor_principal_id: str,
        *,
        tenant_id: Optional[str] = None,
        window_hours: Optional[int] = None,
    ) -> dict:
        self._authorize_platform(actor_principal_id, 'platform:audit:read')
        clean_tenant, clean_hours = self._validate_routing_analytics_query(
            tenant_id=tenant_id,
            window_hours=window_hours,
        )
        cp = self._get_control_plane_store(create=False)
        summary = (
            cp.summarize_routing_decisions(tenant_id=clean_tenant, window_hours=clean_hours)
            if (cp is not None and hasattr(cp, 'summarize_routing_decisions'))
            else self._empty_routing_analytics(tenant_id=clean_tenant, window_hours=clean_hours)
        )
        return {'analytics': summary, 'maturity': _honest_maturity()}


def dispatch_platform_request(
    runtime: MultiTenantPlatformRuntime,
    method: str,
    raw_path: str,
    actor_principal_id: str,
    payload: Optional[dict] = None,
) -> Optional[Tuple[int, dict]]:
    """Shared deterministic router for `/v1/platform/...` Control Plane endpoints."""
    m = method.upper()
    parsed = urlparse.urlsplit(raw_path)
    parts = [p for p in parsed.path.split('/') if p]
    if len(parts) < 3 or parts[0] != 'v1' or parts[1] != 'platform':
        return None
    qs = urlparse.parse_qs(parsed.query, keep_blank_values=False)

    def _q1(name: str) -> Optional[str]:
        vals = qs.get(name)
        return vals[0] if vals else None

    if m == 'GET':
        if len(parts) == 3 and parts[2] == 'whoami':
            return 200, runtime.platform_whoami(actor_principal_id)
        if len(parts) == 3 and parts[2] == 'health':
            return 200, runtime.platform_health(actor_principal_id)
        if len(parts) == 3 and parts[2] == 'tenants':
            return 200, runtime.platform_list_tenants(actor_principal_id, state=_q1('state'))
        if len(parts) == 4 and parts[2] == 'tenants':
            return 200, runtime.platform_get_tenant(actor_principal_id, parts[3])
        if len(parts) == 4 and parts[2] == 'rbac' and parts[3] == 'policy':
            return 200, runtime.platform_get_platform_rbac_policy(actor_principal_id)
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'rbac' and parts[5] == 'policy':
            return 200, runtime.platform_get_tenant_rbac_policy(actor_principal_id, parts[3])
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'capabilities' and parts[5] == 'entitlements':
            return 200, runtime.platform_get_tenant_capability_entitlement(actor_principal_id, parts[3])
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'budget' and parts[5] == 'reservations':
            return 200, runtime.platform_list_budget_reservations(
                actor_principal_id,
                parts[3],
                state=_q1('state'),
                grant_id=_q1('grant_id'),
            )
        if len(parts) == 3 and parts[2] == 'audit':
            raw_limit = _q1('limit')
            limit = 100
            if raw_limit is not None:
                try:
                    limit = int(raw_limit)
                except ValueError as exc:
                    raise ValueError('control-plane-invalid-limit') from exc
            return 200, runtime.platform_list_audit_events(
                actor_principal_id,
                tenant_id=_q1('tenant_id'),
                limit=limit,
                cursor=_q1('cursor'),
            )
        if len(parts) == 3 and parts[2] == 'providers':
            return 200, runtime.platform_list_providers(actor_principal_id, tenant_scope=_q1('tenant_scope'))
        if len(parts) == 4 and parts[2] == 'providers':
            return 200, runtime.platform_get_provider(actor_principal_id, parts[3])
        if len(parts) == 3 and parts[2] == 'model-roles':
            enabled_only = (_q1('enabled_only') or '').lower() in ('1', 'true', 'yes')
            return 200, runtime.platform_list_model_roles(actor_principal_id, enabled_only=enabled_only)
        if len(parts) == 4 and parts[2] == 'model-roles':
            return 200, runtime.platform_get_model_role(actor_principal_id, parts[3])
        if len(parts) == 3 and parts[2] == 'model-offerings':
            enabled_only = (_q1('enabled_only') or '').lower() in ('1', 'true', 'yes')
            return 200, runtime.platform_list_model_offerings(
                actor_principal_id,
                tenant_scope=_q1('tenant_scope'),
                model_role=_q1('model_role'),
                provider_id=_q1('provider_id'),
                enabled_only=enabled_only,
            )
        if len(parts) == 4 and parts[2] == 'model-offerings':
            return 200, runtime.platform_get_model_offering(actor_principal_id, parts[3])
        if len(parts) == 3 and parts[2] == 'routing-rules':
            enabled_only = (_q1('enabled_only') or '').lower() in ('1', 'true', 'yes')
            return 200, runtime.platform_list_routing_rules(
                actor_principal_id,
                tenant_scope=_q1('tenant_scope'),
                enabled_only=enabled_only,
            )
        if len(parts) == 4 and parts[2] == 'routing-rules':
            return 200, runtime.platform_get_routing_rule(actor_principal_id, parts[3])
        if len(parts) == 3 and parts[2] == 'routing-decisions':
            raw_limit = _q1('limit')
            limit = 100
            if raw_limit is not None:
                try:
                    limit = int(raw_limit)
                except ValueError as exc:
                    raise ValueError('control-plane-routing-decision-invalid-limit') from exc
            return 200, runtime.platform_list_routing_decisions(
                actor_principal_id,
                tenant_id=_q1('tenant_id'),
                outcome=_q1('outcome'),
                limit=limit,
            )
        if len(parts) == 3 and parts[2] == 'routing-analytics':
            raw_wh = _q1('window_hours')
            wh_val: Optional[int] = None
            if raw_wh is not None:
                try:
                    wh_val = int(raw_wh)
                except ValueError as exc:
                    raise ValueError('control-plane-analytics-invalid-window-hours') from exc
            return 200, runtime.platform_get_routing_analytics(
                actor_principal_id,
                tenant_id=_q1('tenant_id'),
                window_hours=wh_val,
            )
        return None

    body = payload if payload is not None else {}
    if m == 'POST':
        if len(parts) == 3 and parts[2] == 'tenants':
            return 201, runtime.platform_create_tenant(actor_principal_id, body)
        if len(parts) == 3 and parts[2] == 'providers':
            return 201, runtime.platform_create_provider(actor_principal_id, body)
        if len(parts) == 5 and parts[2] == 'providers' and parts[4] == 'health':
            return 200, runtime.platform_probe_provider_health(actor_principal_id, parts[3])
        if len(parts) == 6 and parts[2] == 'providers' and parts[4] == 'circuit' and parts[5] == 'reset':
            return 200, runtime.platform_reset_provider_circuit(actor_principal_id, parts[3], body)
        if len(parts) == 3 and parts[2] == 'model-roles':
            return 201, runtime.platform_create_model_role(actor_principal_id, body)
        if len(parts) == 3 and parts[2] == 'model-offerings':
            return 201, runtime.platform_create_model_offering(actor_principal_id, body)
        if len(parts) == 4 and parts[2] == 'model-offerings' and parts[3] == 'resolve':
            return 200, runtime.platform_resolve_model_offering(actor_principal_id, body)
        if len(parts) == 3 and parts[2] == 'routing-rules':
            return 201, runtime.platform_create_routing_rule(actor_principal_id, body)
        if len(parts) == 4 and parts[2] == 'routing-rules' and parts[3] == 'evaluate':
            return 200, runtime.platform_evaluate_routing_rules(actor_principal_id, body)
        if len(parts) == 5 and parts[2] == 'tenants' and parts[4] in ('suspend', 'resume', 'archive'):
            state_map = {'suspend': 'suspended', 'resume': 'active', 'archive': 'archived'}
            return 200, runtime.platform_transition_tenant(
                actor_principal_id,
                parts[3],
                state_map[parts[4]],
                body,
            )
        if (
            len(parts) == 8
            and parts[2] == 'tenants'
            and parts[4] == 'budget'
            and parts[5] == 'grants'
            and parts[7] == 'freeze'
        ):
            return 200, runtime.platform_freeze_grant(actor_principal_id, parts[3], parts[6], body)
        if (
            len(parts) == 8
            and parts[2] == 'tenants'
            and parts[4] == 'budget'
            and parts[5] == 'reservations'
            and parts[7] == 'reconcile'
        ):
            return 200, runtime.platform_reconcile_budget_reservation(actor_principal_id, parts[3], parts[6], body)
        return None

    if m == 'PATCH':
        if len(parts) == 4 and parts[2] == 'tenants':
            return 200, runtime.platform_update_tenant(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'providers':
            return 200, runtime.platform_update_provider(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'model-roles':
            return 200, runtime.platform_update_model_role(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'model-offerings':
            return 200, runtime.platform_update_model_offering(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'routing-rules':
            return 200, runtime.platform_update_routing_rule(actor_principal_id, parts[3], body)
        return None

    if m == 'PUT':
        if len(parts) == 4 and parts[2] == 'rbac' and parts[3] == 'policy':
            return 200, runtime.platform_put_platform_rbac_policy(actor_principal_id, body)
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'rbac' and parts[5] == 'policy':
            return 200, runtime.platform_put_tenant_rbac_policy(actor_principal_id, parts[3], body)
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'capabilities' and parts[5] == 'entitlements':
            return 200, runtime.platform_put_tenant_capability_entitlement(actor_principal_id, parts[3], body)
        return None

    if m == 'DELETE':
        if len(parts) == 6 and parts[2] == 'tenants' and parts[4] == 'sessions':
            return 200, runtime.platform_erase_tenant_session(actor_principal_id, parts[3], parts[5], payload)
        if len(parts) == 4 and parts[2] == 'providers':
            return 200, runtime.platform_delete_provider(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'model-roles':
            return 200, runtime.platform_delete_model_role(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'model-offerings':
            return 200, runtime.platform_delete_model_offering(actor_principal_id, parts[3], body)
        if len(parts) == 4 and parts[2] == 'routing-rules':
            return 200, runtime.platform_delete_routing_rule(actor_principal_id, parts[3], body)
        return None

    return None
