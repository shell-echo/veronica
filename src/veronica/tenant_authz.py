"""Tenant and Platform authorization, RBAC evaluation, and identifier/maturity helpers (P2-01)."""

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



_READ_ONLY_RBAC_PERMISSIONS = frozenset((
    'workorder:read',
    'workorder:audit',
    'module:read',
    'module:audit',
    'agent:grant:read',
    'agent:audit',
))

REQUIRE_REGISTERED_TENANT_ENV_VAR = 'VERONICA_REQUIRE_REGISTERED_TENANT'

DEFAULT_MAX_CACHED_AGENT_RUNNERS = 64

MAX_CACHED_AGENT_RUNNERS_ENV_VAR = 'VERONICA_MAX_CACHED_AGENT_RUNNERS'

REQUIRE_EXTERNAL_LLM_ENV_VAR = 'VERONICA_REQUIRE_EXTERNAL_LLM'


class WorkOrderNotFoundError(LookupError):
    """Raised when a requested work order does not exist."""


class TooManyStreamsError(RuntimeError):
    """Raised when concurrent active stream limits are exceeded (maps to HTTP 429)."""


class WorkOrderMetadataCorruptedError(RuntimeError):
    """Raised when persisted workorder_owner.json or cold-loaded work-order SQLite stores fail integrity checks."""


def artifact_route(parts):
    return ((7 <= len(parts) <= 9 or len(parts) == 10 and parts[8] == 'assets') and parts[:2] == ['v1', 'tenants'] and
            parts[3:5] == ['agent', 'sessions'] and parts[6] == 'artifacts')


def artifact_response(runtime, caller, principal, parts):
    result = runtime.session_artifacts(caller, principal, parts[2], parts[5], *parts[7:])
    headers = (('cache-control', 'private, no-store'), ('x-content-type-options', 'nosniff'))
    if len(parts) == 10 or len(parts) == 9 and parts[8] == 'content':
        meta, data = result
        name = urlparse.quote(meta['filename'], safe='')
        return data, headers + (('content-disposition', "attachment; filename*=UTF-8''" + name),
                                ('etag', '"' + meta['sha256'] + '"'))
    return result, headers


def is_v2_required_route(method: str, path: str, body: bytes = b'') -> bool:
    """Return True when the route is a newly introduced real-time/control endpoint requiring X-Veronica-Sig-Version: 2."""
    m = method.upper()
    parts = [p for p in path.split('?', 1)[0].split('/') if p]
    if len(parts) >= 2 and parts[0] == 'v1' and parts[1] == 'platform':
        return True
    if len(parts) >= 4 and parts[0] == 'v1' and parts[1] == 'public' and parts[2] == 'handoff':
        return True
    if len(parts) < 4 or parts[0] != 'v1' or parts[1] != 'tenants':
        return False
    if m == 'POST' and len(parts) == 6 and parts[3:] == ['openai', 'v1', 'responses']:
        return True
    if upload_route(parts):
        return True
    if m == 'GET' and len(parts) >= 7 and parts[3:5] == ['agent', 'sessions'] and parts[6] == 'artifacts':
        return True
    if m == 'GET' and len(parts) == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'tree':
        return True
    if m == 'POST' and len(parts) == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'branch':
        return True
    if m == 'POST' and len(parts) == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'turns' and parts[7] == 'stream':
        return True
    if m == 'POST' and len(parts) == 7 and parts[3] == 'agent' and parts[4] == 'runs' and parts[6] == 'cancel':
        return True
    if len(parts) == 5 and parts[3] == 'routing' and (
        (m == 'GET' and parts[4] in ('catalog', 'decisions', 'analytics'))
        or (m == 'POST' and parts[4] == 'explain')
    ):
        return True
    if len(parts) >= 5 and parts[3] == 'sandbox':
        return True
    if is_preview_or_storage_route(parts):
        return True
    if len(parts) >= 4 and parts[3] == 'applications':
        return True
    if len(parts) >= 5 and parts[3] == 'capabilities' and parts[4] in ('catalog', 'definitions'):
        return True
    if len(parts) >= 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] in (
        'sandbox', 'plan', 'computer', 'context', 'documents', 'actions', 'handoffs',
    ):
        return True
    if m == 'POST' and len(parts) == 8 and parts[3:5] == ['agent', 'sessions'] and parts[6] == 'artifacts' and parts[7] == 'bundle.zip':
        return True
    if m == 'POST' and body and (
        (len(parts) == 7 and parts[3:] == ['openai', 'v1', 'chat', 'completions'])
        or (len(parts) == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'turns')
    ):
        try:
            doc = json.loads(body.decode('utf-8'))
            if isinstance(doc, dict) and (
                doc.get('stream') is True
                or doc.get('enable_sandbox_tools') is True
                or doc.get('enable_planner') is True
                or doc.get('skill_invocation') is not None
            ):
                return True
        except Exception:
            pass
    return False


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _validate_identifier(value: object, field: str) -> str:
    if not isinstance(value, str) or not _SAFE_ID_RE.match(value) or '..' in value:
        raise ValueError(f'invalid-identifier:{field}')
    return value


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


def _read_and_verify_owner_metadata(wo_dir: Path, expected_tenant: str, expected_wo: str) -> dict:
    meta_path = wo_dir / OWNER_METADATA_FILENAME
    if not meta_path.is_file() or meta_path.is_symlink():
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-missing')
    try:
        data = json.loads(meta_path.read_text(encoding='utf-8'))
    except Exception as err:
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered') from err
    if not isinstance(data, dict):
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered')
    claimed = data.get('owner_digest')
    body = {k: v for k, v in data.items() if k != 'owner_digest'}
    if not isinstance(claimed, str) or _canonical_digest(body) != claimed:
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered')
    if data.get('tenant_id') != expected_tenant or data.get('work_order_id') != expected_wo:
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-mismatch')
    try:
        _validate_identifier(data.get('principal_id'), 'principal_id')
    except ValueError as err:
        raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered') from err
    return data


def _write_owner_metadata_atomic(wo_dir: Path, tenant_id: str, principal_id: str, work_order_id: str) -> dict:
    body = {
        'format': 'veronica-workorder-owner-v1',
        'tenant_id': tenant_id,
        'principal_id': principal_id,
        'work_order_id': work_order_id,
    }
    record = {**body, 'owner_digest': _canonical_digest(body)}
    tmp_path = wo_dir / f'.{OWNER_METADATA_FILENAME}.tmp.{os.getpid()}.{threading.get_ident()}'
    final_path = wo_dir / OWNER_METADATA_FILENAME
    tmp_path.write_text(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp_path, final_path)
    return record


def _is_valid_sha256_digest(value: object) -> bool:
    return isinstance(value, str) and value.startswith('sha256:') and bool(_HEX64_RE.match(value[7:]))


class TenantAuthzMixin:
    """Mixin encapsulating tenant/platform RBAC checks, lifecycle enforcement, and policy helpers."""

    def _effective_tenant_rbac(self, tenant_id: str) -> Optional[RbacPolicyPort]:
        cp = self._get_control_plane_store(create=False)
        if cp is None:
            return self._rbac_policy
        layered = LayeredTenantRbacPolicy(static_policy=self._rbac_policy, control_plane_store=cp)
        return layered if layered.has_policy_for_tenant(tenant_id) else None

    def _effective_platform_policy(self) -> LayeredPlatformAdminPolicy:
        cp = self._get_control_plane_store(create=False)
        return LayeredPlatformAdminPolicy(
            static_policy=self._static_platform_admin_policy,
            control_plane_store=cp,
        )

    def _enforce_tenant_lifecycle(self, tenant_id: str, *, is_write: bool) -> Optional[dict]:
        cp = self._get_control_plane_store(create=False)
        rec = cp.get_tenant(tenant_id) if cp is not None else None
        if rec is None:
            if self._require_registered_tenant:
                raise ControlPlaneNotFoundError(f'tenant-not-registered:{tenant_id}')
            return None
        state = rec.get('state')
        if state == 'archived':
            raise TenantArchivedError(f'tenant-archived:{tenant_id}')
        if state == 'suspended' and is_write:
            raise TenantSuspendedError(f'tenant-suspended:{tenant_id}')
        return rec

    def _authorize(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        permission: str,
    ) -> None:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        self._enforce_tenant_lifecycle(t_tenant, is_write=(permission not in _READ_ONLY_RBAC_PERMISSIONS))
        policy = self._effective_tenant_rbac(t_tenant)
        if policy is not None:
            policy.authorize(
                tenant_id=t_tenant,
                principal_id=c_principal,
                permission=permission,
            )

    def rbac_whoami(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> dict:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        tenant_rec = self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._effective_tenant_rbac(t_tenant)
        cp = self._get_control_plane_store(create=False)
        dyn_rbac = cp.get_rbac_policy(scope='tenant', tenant_id=t_tenant) if cp is not None else None
        policy_version = int(dyn_rbac['version']) if dyn_rbac is not None else 0
        if policy is None:
            perms = sorted(ALL_RBAC_PERMISSIONS)
            roles: List[str] = []
            rbac_enabled = False
        else:
            perms = sorted(policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal))
            roles = list(policy.roles_for(tenant_id=t_tenant, principal_id=c_principal)) if hasattr(policy, 'roles_for') else []
            rbac_enabled = True
        return {
            'tenant_id': t_tenant,
            'principal_id': c_principal,
            'rbac_enabled': rbac_enabled,
            'policy_version': policy_version,
            'roles': roles,
            'permissions': perms,
            'tenant_state': tenant_rec['state'] if tenant_rec is not None else 'unregistered',
            'maturity': _honest_maturity(),
        }

    def _authorize_platform(self, actor_principal_id: str, permission: str) -> str:
        actor = _validate_identifier(actor_principal_id, 'principal_id')
        self._effective_platform_policy().authorize(principal_id=actor, permission=permission)
        return actor

    def _make_platform_tx_authorizer(
        self,
        actor: str,
        permission: str,
    ) -> Callable[[Optional[dict]], None]:
        """Build an in-transaction platform RBAC re-verification callback (P0-05)."""
        def _verify(platform_doc: Optional[dict]) -> None:
            if platform_doc is not None:
                roles = platform_doc.get('bindings', {}).get(actor, ())
                perms: set[str] = set()
                for role in roles:
                    perms.update(PLATFORM_ROLES.get(str(role), ()))
                if permission not in perms:
                    raise PermissionError(f'platform-rbac-permission-denied:{permission}')
            else:
                if self._static_platform_admin_policy is None:
                    raise PermissionError('platform-admin-policy-unconfigured')
                self._static_platform_admin_policy.authorize(principal_id=actor, permission=permission)
        return _verify

    @contextlib.contextmanager
    def _platform_tx_auth(
        self,
        cp: Any,
        actor: str,
        permission: str,
    ):
        authz = self._make_platform_tx_authorizer(actor, permission)
        ctx_fn = getattr(cp, 'with_platform_actor_authorizer', None)
        if callable(ctx_fn):
            with ctx_fn(authz):
                yield authz
        else:
            yield authz

    def _require_session_for_sandbox(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        is_write: bool,
        require_active_grant: bool = False,
        sandbox_permission: Optional[str] = None,
        sandbox_permissions: Tuple[str, ...] = (),
        required_profile: Optional[str] = None,
        required_profiles: Tuple[str, ...] = (),
        allow_cleanup_when_disabled: bool = False,
    ) -> Tuple[str, str]:
        """Authorize tenant/principal additive RBAC, capability entitlement/profiles, session ownership, and active grant."""
        perm = 'agent:turn:execute' if is_write else 'agent:grant:read'
        self._authorize(caller_tenant_id, caller_principal_id, target_tenant_id, perm)
        all_sbx_perms: List[str] = []
        if sandbox_permission is not None:
            all_sbx_perms.append(sandbox_permission)
        for sp in sandbox_permissions:
            if sp and sp not in all_sbx_perms:
                all_sbx_perms.append(sp)
        if all_sbx_perms and self._effective_tenant_rbac(target_tenant_id) is not None:
            for sp in all_sbx_perms:
                self._authorize(caller_tenant_id, caller_principal_id, target_tenant_id, sp)
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        # P0-01 / P0-06: Centralized additive entitlement & canonical profile enforcement across ALL sandbox/computer/files paths!
        if not allow_cleanup_when_disabled:
            eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
            if eff.enforced:
                if not eff.sandbox_enabled:
                    raise PermissionError('capability-entitlement-denied:sandbox')
                all_profiles: List[str] = []
                if required_profile is not None or required_profiles:
                    all_profiles.append('workspace')
                if required_profile is not None and required_profile not in all_profiles:
                    all_profiles.append(required_profile)
                for rp in required_profiles:
                    if rp and rp not in all_profiles:
                        all_profiles.append(rp)
                for rp in all_profiles:
                    if not eff.allows_sandbox_profile(rp):
                        raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{rp}')
        with self._lease_agent_runner(caller_tenant_id, caller_principal_id, target_tenant_id) as runner:
            sess = runner.get_session(
                caller_tenant_id=caller_tenant_id,
                caller_principal_id=caller_principal_id,
                session_id=sid,
                include_messages=False,
                allow_metadata_override=False,
            )
            if (
                sess.get('state') != 'active'
                or sess.get('deletion_state', 'active') != 'active'
                or bool(sess.get('tombstone_digest'))
            ):
                raise PermissionError('sandbox-session-erased')
            if require_active_grant:
                gid = str(sess.get('grant_id') or '').strip()
                grants = runner.list_grants(
                    caller_tenant_id=caller_tenant_id,
                    caller_principal_id=caller_principal_id,
                ).get('grants', [])
                matched = next((g for g in grants if g.get('grant_id') == gid), None)
                if matched is None:
                    raise PermissionError('sandbox-grant-not-found')
                if matched.get('state') != 'active':
                    raise PermissionError('sandbox-grant-revoked')
                if bool(matched.get('budget_frozen', False)):
                    raise PermissionError('sandbox-grant-budget-frozen')
        return t_tenant, sid

    def _is_platform_module(self, module_id: str) -> bool:
        mod_path = self._modules_root / module_id
        return mod_path.exists() and not mod_path.is_symlink()

    def _module_allowed_by_policy(self, eff: EffectiveCapabilityPolicy, module_id: str) -> bool:
        if not eff.enforced:
            return True
        if eff.allows_module(module_id):
            return True
        # P0-04: Platform modules in `self._modules_root` MUST ALWAYS be explicitly allowlisted;
        # `allow_tenant_custom_modules` applies ONLY to custom modules outside the platform root
        # (and never widens an Application Profile).
        if eff.app_id is None and eff.allow_tenant_custom_modules and not self._is_platform_module(module_id):
            return True
        return False

    def _resolve_effective_capability_policy(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> EffectiveCapabilityPolicy:
        tid = _validate_identifier(tenant_id, 'tenant_id')
        clean_app_id: Optional[str] = None
        if app_id is not None:
            if not isinstance(app_id, str) or not app_id.strip():
                raise ValueError('capability-policy-invalid-identifier:app_id')
            clean_app_id = validate_policy_identifier(app_id.strip(), 'app_id')
        store = self._get_capability_policy_store(create=False)
        if store is not None:
            # P1-06: Single consistent database snapshot for binding + entitlement + application profile
            entitlement, app_profile, resolved_app_id = store.get_session_policy_snapshot(
                tid,
                app_id=clean_app_id,
                session_id=session_id,
            )
        else:
            entitlement, app_profile, resolved_app_id = None, None, clean_app_id

        if resolved_app_id is not None and app_profile is None:
            raise ControlPlaneNotFoundError(f'application-profile-not-found:{resolved_app_id}')

        enforced = self._enforce_capability_entitlements or (entitlement is not None) or (resolved_app_id is not None)
        return resolve_effective_capability_policy(
            tid,
            entitlement,
            app_profile,
            enforced=enforced,
        )

    def _discover_available_module_ids(self) -> List[str]:
        found: set[str] = set()
        for root in (self._modules_root, *self._extra_modules_roots):
            if not root.is_dir():
                continue
            try:
                for child in root.iterdir():
                    if child.is_dir() and not child.is_symlink() and not child.name.startswith('.'):
                        try:
                            found.add(validate_policy_identifier(child.name, 'module_id'))
                        except ValueError:
                            continue
            except OSError:
                continue
        return sorted(found)

    def _require_tenant_custom_ceiling(
        self,
        tenant_id: str,
        kind: str,
    ) -> int:
        """Enforce strict default-deny platform ceiling before creating or publishing tenant capabilities."""
        eff = self._resolve_effective_capability_policy(tenant_id)
        if kind == 'skill':
            if not eff.allow_tenant_custom_skills:
                raise PermissionError('tenant-custom-skills-disabled')
            return eff.max_tenant_custom_skills
        if kind == 'extension':
            if not eff.allow_tenant_custom_extensions:
                raise PermissionError('tenant-custom-extensions-disabled')
            return eff.max_tenant_custom_extensions
        raise ValueError(f'capability-catalog-unsupported-tenant-kind:{kind}')
