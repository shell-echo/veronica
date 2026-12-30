"""Multi-tenant runtime store/adapter composition, lifecycle leasing, and shared sync (P2-01)."""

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


def build_default_llm_provider_from_env() -> LlmProviderPort:
    """Build default `LlmProviderPort` from env (`VERONICA_LLM_BASE_URL`) or deterministic stub.

    When `VERONICA_REQUIRE_EXTERNAL_LLM` is set to a truthy value (`1`/`true`/`yes`),
    missing `VERONICA_LLM_BASE_URL` fails closed instead of falling back to the stub adapter.
    """
    base_url = os.environ.get('VERONICA_LLM_BASE_URL', '').strip()
    if base_url:
        api_key = os.environ.get('VERONICA_LLM_API_KEY') or None
        provider_id = os.environ.get('VERONICA_LLM_PROVIDER_ID', '').strip() or 'openai-compat'
        return OpenAICompatibleHttpAdapter(
            base_url=base_url,
            api_key=api_key,
            provider_id=provider_id,
        )
    if os.environ.get(REQUIRE_EXTERNAL_LLM_ENV_VAR, '').strip().lower() in ('1', 'true', 'yes'):
        raise ValueError('llm-provider-external-required')
    return DeterministicStubLlmAdapter(provider_id='veronica-stub-llm')


class RuntimeCompositionMixin:
    """Mixin encapsulating lazy store/service composition, lifecycle draining, and shared-state sync."""

    def _get_control_plane_store(self, *, create: bool = True) -> Optional[ControlPlaneStorePort]:
        with self._cp_store_lock:
            if self._control_plane_store is not None:
                return self._control_plane_store
            if not create and self._agent_postgres_dsn is None:
                return None
            if self._lifecycle.is_draining and not self._lifecycle.has_current_thread_lease():
                raise RuntimeError('multitenant-runtime-closed')
            if self._agent_postgres_dsn is not None:
                self._control_plane_store = PostgresControlPlaneStore(self._agent_postgres_dsn)
            else:
                self._control_plane_store = SqliteControlPlaneStore(self.data_dir)
            self._owns_control_plane_store = True
            return self._control_plane_store

    def _finalize_all_resources(self) -> None:
        """Single non-throwing finalizer executed outside `_registry_lock` before transitioning to CLOSED."""
        with self._registry_lock:
            self._closed = True
            self._draining = True
            runtimes = list(self._runtimes.values())
            self._runtimes.clear()
            hosts = list(self._module_hosts.values())
            self._module_hosts.clear()
            self._module_clocks.clear()
            self._mod_synced_versions.clear()
            self._module_op_locks.clear()
            runners: list[GovernedAgentLlmRunner] = []
            for r in list(self._agent_runners.values()):
                if self._agent_runner_inflight.get(r, 0) > 0:
                    self._agent_runners_deferred_close.add(r)
                else:
                    runners.append(r)
            self._agent_runners.clear()
            self._wo_synced_versions.clear()
            shared_store = self._platform_state_store if self._owns_platform_state_store else None
            if shared_store is not None:
                self._owns_platform_state_store = False
                self._platform_state_store = None

        with self._cp_store_lock:
            cp_store = self._control_plane_store if self._owns_control_plane_store else None
            if cp_store is not None:
                self._owns_control_plane_store = False
                self._control_plane_store = None

        with self._sandbox_state_lock:
            sbx_store = self._sandbox_state_store if self._owns_sandbox_state_store else None
            if sbx_store is not None:
                self._owns_sandbox_state_store = False
                self._sandbox_state_store = None

        with self._computer_stores_lock:
            comp_stores = list(self._computer_stores.values())
            self._computer_stores.clear()

        with self._preview_service_lock:
            prev_svc = self._preview_service
            self._preview_service = None
            self._preview_share_service = None

        tel_pipe = getattr(self, '_telemetry_pipeline', None) if getattr(self, '_owns_telemetry_pipeline', False) else None
        if tel_pipe is not None:
            self._owns_telemetry_pipeline = False
            self._telemetry_pipeline = None
            try:
                tel_pipe.close(timeout_seconds=0.5)
            except Exception:
                pass

        with self._project_store_lock:
            proj_store = self._project_store
            self._project_store = None

        with self._session_action_store_lock:
            sa_store = self._session_action_store
            self._session_action_store = None

        with self._media_handoff_store_lock:
            mh_store = self._media_handoff_store
            self._media_handoff_store = None

        with self._delivery_store_lock:
            del_store = self._delivery_store
            self._delivery_store = None

        with self._capability_policy_lock:
            cap_store = self._capability_policy_store if self._owns_capability_policy_store else None
            if cap_store is not None:
                self._owns_capability_policy_store = False
                self._capability_policy_store = None

        with self._capability_catalog_lock:
            cat_store = self._capability_catalog_store if self._owns_capability_catalog_store else None
            if cat_store is not None:
                self._owns_capability_catalog_store = False
                self._capability_catalog_store = None

        with self._active_recordings_lock:
            self._recording_archive_threads.clear()

        with self._uploads_lock:
            up_store = self._uploads if self._owns_uploads else None
            if up_store is not None:
                self._owns_uploads = False
                self._uploads = None

        with self._pg_tool_results_lock:
            pg_tr_store = self._pg_tool_results
            self._pg_tool_results = None

        with self._run_log_lock:
            run_log_store = self._run_log_store
            self._run_log_store = None

        with self._delegation_slot_store_lock:
            del_slot_store = self._delegation_slot_store
            self._delegation_slot_store = None

        with self._memory_store_lock:
            mem_store = self._memory_store
            self._memory_store = None

        mcp_registry = getattr(self, '_mcp_client_registry', None)

        # Close ALL owned child stores outside `_registry_lock` and every other store lock.
        closables: list[Any] = [
            up_store,
            self._tool_results,
            pg_tr_store,
            run_log_store,
            del_slot_store,
            mem_store,
            mcp_registry,
            *runtimes,
            *hosts,
            *runners,
            *comp_stores,
            sbx_store,
            prev_svc,
            proj_store,
            sa_store,
            mh_store,
            del_store,
            cap_store,
            cat_store,
            shared_store,
            cp_store,
        ]
        for obj in closables:
            if obj is None:
                continue
            try:
                obj.close()
            except Exception:
                pass

    @contextlib.contextmanager
    def _lease_operation(self):
        with self._lifecycle.lease_operation():
            yield

    def lifecycle_state(self) -> str:
        st = self._lifecycle.state()
        self._lifecycle_state = st
        if st != 'RUNNING':
            self._closed = True
            self._draining = True
        return st

    @contextlib.contextmanager
    def _lease_stream_slot(self, tenant_id: str, principal_id: str):
        tenant_rec = self._enforce_tenant_lifecycle(tenant_id, is_write=True)
        tenant_stream_cap = self._max_streams_per_tenant
        if tenant_rec is not None:
            quota_cap = tenant_rec.get('quota', {}).get('max_active_streams')
            if isinstance(quota_cap, int) and quota_cap >= 1:
                tenant_stream_cap = min(tenant_stream_cap, quota_cap)
        p_key = (tenant_id, principal_id)
        self._lifecycle.acquire_stream_lease()
        slot_acquired = False
        try:
            with self._registry_lock:
                if self._active_streams_global >= self._max_streams_global:
                    self._stream_telemetry['rejected'] += 1
                    raise TooManyStreamsError('too-many-active-streams:global')
                if self._active_streams_by_tenant.get(tenant_id, 0) >= tenant_stream_cap:
                    self._stream_telemetry['rejected'] += 1
                    raise TooManyStreamsError('too-many-active-streams:tenant')
                if self._active_streams_by_principal.get(p_key, 0) >= self._max_streams_per_principal:
                    self._stream_telemetry['rejected'] += 1
                    raise TooManyStreamsError('too-many-active-streams:principal')
                self._active_streams_global += 1
                self._active_streams_by_tenant[tenant_id] = self._active_streams_by_tenant.get(tenant_id, 0) + 1
                self._active_streams_by_principal[p_key] = self._active_streams_by_principal.get(p_key, 0) + 1
                self._stream_telemetry['started'] += 1
                slot_acquired = True
            yield
        finally:
            if slot_acquired:
                with self._registry_lock:
                    self._active_streams_global = max(0, self._active_streams_global - 1)
                    t_cnt = self._active_streams_by_tenant.get(tenant_id, 0) - 1
                    if t_cnt <= 0:
                        self._active_streams_by_tenant.pop(tenant_id, None)
                    else:
                        self._active_streams_by_tenant[tenant_id] = t_cnt
                    p_cnt = self._active_streams_by_principal.get(p_key, 0) - 1
                    if p_cnt <= 0:
                        self._active_streams_by_principal.pop(p_key, None)
                    else:
                        self._active_streams_by_principal[p_key] = p_cnt
            self._lifecycle.release_stream_lease()

    @staticmethod
    def _is_unresolved_stream_error(err_msg: str) -> bool:
        m = str(err_msg or '')
        return any(
            tok in m
            for tok in (
                'missing-usage',
                'incomplete',
                'aborted',
                'eof-before-done',
                'fenced',
                'unresolved',
                'llm-provider-',
                'agent-stream-',
            )
        )

    def _record_stream_outcome(self, outcome: str, *, unresolved: bool = False) -> None:
        with self._registry_lock:
            if outcome in ('completed', 'cancelled', 'interrupted'):
                self._stream_telemetry[outcome] = self._stream_telemetry.get(outcome, 0) + 1
            if unresolved:
                self._stream_telemetry['usage_unresolved'] = self._stream_telemetry.get('usage_unresolved', 0) + 1

    def _wo_shared_lock(self, tenant_id: str, work_order_id: str) -> contextlib.AbstractContextManager:
        if self._platform_state_store is not None:
            return self._platform_state_store.workorder_lock(tenant_id, work_order_id)
        return contextlib.nullcontext()

    def _mod_shared_lock(self, tenant_id: str) -> contextlib.AbstractContextManager:
        if self._platform_state_store is not None:
            return self._platform_state_store.module_lock(tenant_id)
        return contextlib.nullcontext()

    def _sync_work_order_from_shared(self, tenant_id: str, work_order_id: str) -> bool:
        if self._platform_state_store is None:
            return False
        remote_ver = self._platform_state_store.get_work_order_version(tenant_id, work_order_id)
        if remote_ver is None:
            return False
        key = (tenant_id, work_order_id)
        with self._registry_lock:
            if self._wo_synced_versions.get(key) == remote_ver and key in self._owners:
                return True
        state = self._platform_state_store.load_work_order_state(tenant_id, work_order_id)
        if state is None:
            return False
        # Validate owner metadata JSON in memory BEFORE touching local disk.
        try:
            parsed_meta = json.loads(state['owner_metadata_json'])
        except Exception as err:
            raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered') from err
        if not isinstance(parsed_meta, dict):
            raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered')
        claimed_dig = parsed_meta.get('owner_digest')
        meta_body = {k: v for k, v in parsed_meta.items() if k != 'owner_digest'}
        if (
            not isinstance(claimed_dig, str)
            or _canonical_digest(meta_body) != claimed_dig
            or claimed_dig != state['owner_digest']
            or parsed_meta.get('tenant_id') != tenant_id
            or parsed_meta.get('work_order_id') != work_order_id
            or parsed_meta.get('principal_id') != state['principal_id']
        ):
            raise WorkOrderMetadataCorruptedError('workorder-shared-owner-metadata-drift')
        try:
            _validate_identifier(parsed_meta.get('principal_id'), 'principal_id')
        except ValueError as err:
            raise WorkOrderMetadataCorruptedError('workorder-owner-metadata-tampered') from err

        wo_dir = self._wo_dir(tenant_id, work_order_id)
        with self._registry_lock:
            old_rt = self._runtimes.pop(key, None)
            if old_rt is not None:
                old_rt.close()
            wo_dir.mkdir(parents=True, exist_ok=True)
            try:
                unpack_workorder_stores(
                    wo_dir,
                    state['stores_bundle_b64'],
                    state['bundle_sha256'],
                    FirstLoopPlatformRuntime.STORE_FILES,
                )
            except ValueError as err:
                raise WorkOrderMetadataCorruptedError(str(err)) from err
            meta_tmp = wo_dir / f'.{OWNER_METADATA_FILENAME}.sync.{os.getpid()}.{threading.get_ident()}'
            meta_tmp.write_text(state['owner_metadata_json'], encoding='utf-8')
            os.replace(meta_tmp, wo_dir / OWNER_METADATA_FILENAME)
            self._owners[key] = parsed_meta['principal_id']
            self._wo_synced_versions[key] = int(state['version'])
        return True

    def _invalidate_local_work_order_cache(self, tenant_id: str, work_order_id: str, *, remove_unpushed: bool) -> None:
        key = (tenant_id, work_order_id)
        with self._registry_lock:
            old_rt = self._runtimes.pop(key, None)
            self._wo_synced_versions.pop(key, None)
            self._owners.pop(key, None)
        if old_rt is not None:
            old_rt.close()
        if remove_unpushed:
            wo_dir = self._wo_dir(tenant_id, work_order_id)
            if wo_dir.is_dir() and not wo_dir.is_symlink():
                shutil.rmtree(wo_dir, ignore_errors=True)

    def _push_work_order_to_shared(self, rt: FirstLoopPlatformRuntime) -> None:
        if self._platform_state_store is None:
            return
        key = (rt.tenant_identity, rt.work_order_identity)
        with self._registry_lock:
            expected_ver = self._wo_synced_versions.get(key, 0)
        wo_dir = self._wo_dir(rt.tenant_identity, rt.work_order_identity)
        with rt._lock:
            meta = _read_and_verify_owner_metadata(wo_dir, rt.tenant_identity, rt.work_order_identity)
            owner_metadata_json = (wo_dir / OWNER_METADATA_FILENAME).read_text(encoding='utf-8')
            stores_b64, bundle_sha = pack_workorder_stores(wo_dir, FirstLoopPlatformRuntime.STORE_FILES)
        new_ver = self._platform_state_store.save_work_order_state(
            tenant_id=rt.tenant_identity,
            work_order_id=rt.work_order_identity,
            principal_id=rt.principal_identity,
            owner_metadata_json=owner_metadata_json,
            owner_digest=meta['owner_digest'],
            stores_bundle_b64=stores_b64,
            bundle_sha256=bundle_sha,
            expected_version=expected_ver,
        )
        with self._registry_lock:
            self._wo_synced_versions[key] = new_ver

    def _get_module_op_lock(self, tenant_id: str) -> KeyedLockHandle[str]:
        return self._module_op_locks.lock(tenant_id)

    def _sync_modules_from_shared(self, tenant_id: str) -> bool:
        if self._platform_state_store is None:
            return False
        remote_ver = self._platform_state_store.get_module_state_version(tenant_id)
        if remote_ver is None:
            return False
        with self._registry_lock:
            if self._mod_synced_versions.get(tenant_id) == remote_ver:
                return True
        state = self._platform_state_store.load_module_state(tenant_id)
        if state is None:
            return False
        mod_dir = self._tenant_modules_dir(tenant_id)
        with self._registry_lock:
            old_host = self._module_hosts.pop(tenant_id, None)
            if old_host is not None:
                old_host.close()
            mod_dir.mkdir(parents=True, exist_ok=True)
            try:
                unpack_module_bp02_store(
                    mod_dir / 'bp02_formal_admission.sqlite',
                    state['bp02_db_b64'],
                    state['bp02_db_sha256'],
                )
            except ValueError as err:
                raise WorkOrderMetadataCorruptedError(str(err)) from err
            pid = os.getpid()
            tid = threading.get_ident()
            ptr_tmp = mod_dir / f'.{POINTER_INDEX_FILENAME}.sync.{pid}.{tid}'
            ptr_tmp.write_text(state['pointers_json'], encoding='utf-8')
            os.replace(ptr_tmp, mod_dir / POINTER_INDEX_FILENAME)
            clk_tmp = mod_dir / f'.module_clock.json.sync.{pid}.{tid}'
            clk_tmp.write_text(json.dumps({'clock': int(state['clock_value'])}) + '\n', encoding='utf-8')
            os.replace(clk_tmp, mod_dir / '.module_clock.json')
            self._module_clocks[tenant_id] = int(state['clock_value'])
            self._mod_synced_versions[tenant_id] = int(state['version'])
        return True

    def _invalidate_local_module_cache(self, tenant_id: str, *, remove_unpushed: bool) -> None:
        with self._registry_lock:
            old_host = self._module_hosts.pop(tenant_id, None)
            self._mod_synced_versions.pop(tenant_id, None)
            self._module_clocks.pop(tenant_id, None)
        if old_host is not None:
            old_host.close()
        if remove_unpushed:
            mod_dir = self._tenant_modules_dir(tenant_id)
            if mod_dir.is_dir() and not mod_dir.is_symlink():
                shutil.rmtree(mod_dir, ignore_errors=True)

    def _push_modules_to_shared(self, tenant_id: str, host: GovernedModuleHost) -> None:
        if self._platform_state_store is None:
            return
        with self._registry_lock:
            expected_ver = self._mod_synced_versions.get(tenant_id, 0)
        with host._lock:
            bp02_b64, bp02_sha = pack_module_bp02_store(host.db_path)
            if host._pointer_path.is_file():
                pointers_json = host._pointer_path.read_text(encoding='utf-8')
            else:
                pointers_json = '{}\n'
        clock_val = self._module_clocks.get(tenant_id, 20)
        new_ver = self._platform_state_store.save_module_state(
            tenant_id=tenant_id,
            clock_value=clock_val,
            pointers_json=pointers_json,
            bp02_db_b64=bp02_b64,
            bp02_db_sha256=bp02_sha,
            expected_version=expected_ver,
        )
        with self._registry_lock:
            self._mod_synced_versions[tenant_id] = new_ver

    def _wo_dir(self, tenant_id: str, work_order_id: str) -> Path:
        return self._tenants_root / tenant_id / 'workorders' / work_order_id

    def _tenant_modules_dir(self, tenant_id: str) -> Path:
        return self._tenants_root / tenant_id / 'modules'

    def _tenant_agent_dir(self, tenant_id: str) -> Path:
        return self._tenants_root / tenant_id / 'agent'

    def _discover_existing(self) -> None:
        if not self._tenants_root.is_dir():
            return
        for tenant_dir in sorted(self._tenants_root.iterdir()):
            if tenant_dir.is_symlink():
                raise ValueError('multitenant-symlink-forbidden')
            if not tenant_dir.is_dir():
                continue
            tenant_id = _validate_identifier(tenant_dir.name, 'tenant_id')
            mod_root = tenant_dir / 'modules'
            if mod_root.is_symlink():
                raise ValueError('multitenant-symlink-forbidden')
            agent_root = tenant_dir / 'agent'
            if agent_root.is_symlink():
                raise ValueError('multitenant-symlink-forbidden')
            wo_root = tenant_dir / 'workorders'
            if wo_root.is_symlink():
                raise ValueError('multitenant-symlink-forbidden')
            if not wo_root.is_dir():
                continue
            for wo_dir in sorted(wo_root.iterdir()):
                if wo_dir.is_symlink():
                    raise ValueError('multitenant-symlink-forbidden')
                if not wo_dir.is_dir():
                    continue
                wo_id = _validate_identifier(wo_dir.name, 'work_order_id')
                meta = _read_and_verify_owner_metadata(wo_dir, tenant_id, wo_id)
                self._owners[(tenant_id, wo_id)] = meta['principal_id']

    def _get_or_create_runtime(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        work_order_id: str,
        *,
        create: bool,
    ) -> FirstLoopPlatformRuntime:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        wo_id = _validate_identifier(work_order_id, 'work_order_id')

        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')

        key = (t_tenant, wo_id)
        with self._registry_lock:
            if self._lifecycle.is_draining and not self._lifecycle.has_current_thread_lease():
                raise RuntimeError('multitenant-runtime-closed')
            existing_principal = self._owners.get(key)
            if existing_principal is not None:
                if existing_principal != c_principal:
                    raise PermissionError('cross-principal-access-denied')
                rt = self._runtimes.get(key)
                if rt is None:
                    wo_dir = self._wo_dir(t_tenant, wo_id)
                    _read_and_verify_owner_metadata(wo_dir, t_tenant, wo_id)
                    try:
                        rt = FirstLoopPlatformRuntime(
                            wo_dir,
                            work_order_identity=wo_id,
                            tenant_identity=t_tenant,
                            principal_identity=existing_principal,
                        )
                    except Exception as exc:
                        raise WorkOrderMetadataCorruptedError(
                            f'workorder-store-integrity-error:{exc}'
                        ) from exc
                    self._runtimes[key] = rt
                return rt

            if not create:
                raise WorkOrderNotFoundError(f'work-order-not-found:{t_tenant}/{wo_id}')

            wo_dir = self._wo_dir(t_tenant, wo_id)
            wo_dir.mkdir(parents=True, exist_ok=True)
            _write_owner_metadata_atomic(wo_dir, t_tenant, c_principal, wo_id)
            rt = FirstLoopPlatformRuntime(
                wo_dir,
                work_order_identity=wo_id,
                tenant_identity=t_tenant,
                principal_identity=c_principal,
            )
            self._owners[key] = c_principal
            self._runtimes[key] = rt
            return rt

    def _get_or_create_module_host(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> Tuple[GovernedModuleHost, KeyedLockHandle[str]]:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        with self._registry_lock:
            if self._lifecycle.is_draining and not self._lifecycle.has_current_thread_lease():
                raise RuntimeError('multitenant-runtime-closed')
            host = self._module_hosts.get(t_tenant)
            if host is None:
                tenant_dir = self._tenants_root / t_tenant
                mod_dir = self._tenant_modules_dir(t_tenant)
                if tenant_dir.is_symlink() or mod_dir.is_symlink():
                    raise ValueError('multitenant-symlink-forbidden')
                if (mod_dir / 'bp02_formal_admission.sqlite').is_symlink():
                    raise WorkOrderMetadataCorruptedError('module-audit-bp02-store-invalid')
                if (mod_dir / POINTER_INDEX_FILENAME).is_symlink():
                    raise WorkOrderMetadataCorruptedError('module-audit-pointers-invalid')
                host = GovernedModuleHost(
                    mod_dir,
                    self._modules_root,
                    extra_modules_roots=self._extra_modules_roots,
                    tenant_identity=t_tenant,
                )
                self._module_hosts[t_tenant] = host
            return host, self._get_module_op_lock(t_tenant)

    def _acquire_agent_runner(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        *,
        lease: bool,
    ) -> GovernedAgentLlmRunner:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('cross-tenant-access-denied')
        evicted: list[GovernedAgentLlmRunner] = []
        with self._registry_lock:
            if self._lifecycle.is_draining and not self._lifecycle.has_current_thread_lease():
                raise RuntimeError('multitenant-runtime-closed')
            runner = self._agent_runners.get(t_tenant)
            if runner is not None:
                self._agent_runners.move_to_end(t_tenant)
                if lease:
                    self._agent_runner_inflight[runner] = self._agent_runner_inflight.get(runner, 0) + 1
                return runner
            routed_provider = RoutingLlmProviderAdapter(
                tenant_id=t_tenant,
                resolve_provider_fn=self._resolve_model_provider_for_tenant,
                fallback_provider=self._llm_provider,
                circuit_breaker=self._provider_circuit_breaker,
                telemetry=self._routing_telemetry,
            )
            if self._agent_postgres_dsn is not None:
                pg_store = PostgresAgentStoreBundle(self._agent_postgres_dsn, t_tenant)
                runner = GovernedAgentLlmRunner(
                    None,
                    t_tenant,
                    routed_provider,
                    store=pg_store,
                    model_compat_map=self._model_compat_map,
                )
            else:
                tenant_dir = self._tenants_root / t_tenant
                agent_dir = self._tenant_agent_dir(t_tenant)
                if tenant_dir.is_symlink() or agent_dir.is_symlink():
                    raise ValueError('multitenant-symlink-forbidden')
                runner = GovernedAgentLlmRunner(
                    agent_dir,
                    t_tenant,
                    routed_provider,
                    model_compat_map=self._model_compat_map,
                )
            self._agent_runners[t_tenant] = runner
            if lease:
                self._agent_runner_inflight[runner] = 1
            if len(self._agent_runners) > self._max_cached_agent_runners:
                for cand_tid in list(self._agent_runners.keys()):
                    if cand_tid == t_tenant or len(self._agent_runners) <= self._max_cached_agent_runners:
                        break
                    cand = self._agent_runners[cand_tid]
                    if self._agent_runner_inflight.get(cand, 0) == 0:
                        self._agent_runners.pop(cand_tid, None)
                        self._agent_runner_inflight.pop(cand, None)
                        evicted.append(cand)
        for old_runner in evicted:
            try:
                old_runner.close()
            except Exception:
                pass
        return runner

    def _get_or_create_agent_runner(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> GovernedAgentLlmRunner:
        return self._acquire_agent_runner(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            lease=False,
        )

    @contextlib.contextmanager
    def _lease_agent_runner(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ):
        with self._lease_operation():
            runner = self._acquire_agent_runner(
                caller_tenant_id,
                caller_principal_id,
                target_tenant_id,
                lease=True,
            )
            try:
                yield runner
            finally:
                to_close: list[GovernedAgentLlmRunner] = []
                with self._registry_lock:
                    rem = self._agent_runner_inflight.get(runner, 0) - 1
                    if rem <= 0:
                        self._agent_runner_inflight.pop(runner, None)
                        if runner in self._agent_runners_deferred_close:
                            self._agent_runners_deferred_close.discard(runner)
                            to_close.append(runner)
                    else:
                        self._agent_runner_inflight[runner] = rem
                    if len(self._agent_runners) > self._max_cached_agent_runners:
                        for cand_tid in list(self._agent_runners.keys()):
                            if len(self._agent_runners) <= self._max_cached_agent_runners:
                                break
                            cand = self._agent_runners[cand_tid]
                            if self._agent_runner_inflight.get(cand, 0) == 0:
                                self._agent_runners.pop(cand_tid, None)
                                self._agent_runner_inflight.pop(cand, None)
                                to_close.append(cand)
                for old_runner in to_close:
                    try:
                        old_runner.close()
                    except Exception:
                        pass

    def _get_upload_store(self, *, create: bool = True) -> Optional[Any]:
        """Resolve UploadStore (SQLite) or PostgresUploadStore (PG18 multi-replica); fail-closed if PG backend missing (P1-20)."""
        with self._uploads_lock:
            if self._uploads is not None:
                return self._uploads
            if self._agent_postgres_dsn is not None:
                if not create:
                    return None
                try:
                    self._uploads = PostgresUploadStore(self._agent_postgres_dsn, lifecycle=self._lifecycle)
                    self._owns_uploads = True
                    return self._uploads
                except Exception as exc:
                    raise PermissionError(f'shared-upload-store-unavailable:{type(exc).__name__}') from exc
            if not create:
                return None
            self._uploads = UploadStore(self.data_dir, lifecycle=self._lifecycle)
            self._owns_uploads = True
            return self._uploads

    def _get_computer_store(self, tenant_id: str) -> Any:
        tid = _validate_identifier(tenant_id, 'tenant_id')
        with self._computer_stores_lock:
            existing = self._computer_stores.get(tid)
            if existing is not None:
                return existing
            if self._computer_store_factory is not None:
                created = self._computer_store_factory(tid)
                self._computer_stores[tid] = created
                return created
            if self._agent_postgres_dsn is not None:
                # P0-03: Default-enable PostgresComputerTimelineStore in PG mode; fail closed if unavailable!
                try:
                    created = PostgresComputerTimelineStore(
                        self._agent_postgres_dsn,
                        tid,
                        recording_blob_store=self._recording_blob_store,
                    )
                except Exception as exc:
                    raise PermissionError(f'shared-computer-store-unavailable:{type(exc).__name__}') from exc
                self._computer_stores[tid] = created
                return created
            comp_dir = self._tenants_root / tid / 'computer'
            created = ComputerTimelineStore(comp_dir, tid)
            self._computer_stores[tid] = created
            return created

    def _get_sandbox_state_store(self, *, create: bool = True) -> Optional[SandboxStateStorePort]:
        """Lazily open SandboxStateStore (PostgreSQL 18 whenever PG DSN configured, including create=False) (P0-03)."""
        with self._sandbox_state_lock:
            if self._sandbox_state_store is not None:
                return self._sandbox_state_store
            if self._agent_postgres_dsn is not None:
                # P0-03: ALWAYS default-enable PostgresSandboxStateStore in PG mode (even when create=False)
                # and fail closed if required PG driver/backend is missing!
                try:
                    self._sandbox_state_store = PostgresSandboxStateStore(self._agent_postgres_dsn)
                    self._owns_sandbox_state_store = True
                    return self._sandbox_state_store
                except Exception as exc:
                    raise PermissionError(f'shared-sandbox-state-store-unavailable:{type(exc).__name__}') from exc
            if not create and not self._sandbox_state_db_path.is_file():
                return None
            self._sandbox_state_store = SqliteSandboxStateStore(self._sandbox_state_db_path)
            self._owns_sandbox_state_store = True
            return self._sandbox_state_store

    def _get_capability_policy_store(self, *, create: bool = False) -> Optional[CapabilityPolicyStorePort]:
        """Lazily open the Capability Policy store (SQLite WAL or PostgreSQL 18)."""
        with self._capability_policy_lock:
            if self._capability_policy_store is not None:
                return self._capability_policy_store
            if self._agent_postgres_dsn:
                # P0-05: Always connect in PostgreSQL multi-worker deployments so read/exec replicas
                # never skip shared entitlements.
                self._capability_policy_store = PostgresCapabilityPolicyStore(self._agent_postgres_dsn)
                self._owns_capability_policy_store = True
                return self._capability_policy_store
            if not create and not self._capability_policy_db_path.is_file():
                return None
            self._capability_policy_store = SqliteCapabilityPolicyStore(self._capability_policy_db_path)
            self._owns_capability_policy_store = True
            return self._capability_policy_store

    def _get_capability_catalog_store(self, *, create: bool = False) -> Optional[CapabilityCatalogPort]:
        """Lazily open the Versioned Capability Catalog store (SQLite WAL or PostgreSQL 18)."""
        with self._capability_catalog_lock:
            if self._capability_catalog_store is not None:
                return self._capability_catalog_store
            if self._agent_postgres_dsn:
                self._capability_catalog_store = PostgresCapabilityCatalogStore(self._agent_postgres_dsn)
                self._owns_capability_catalog_store = True
                return self._capability_catalog_store
            if not create and not self._capability_catalog_db_path.is_file():
                return None
            self._capability_catalog_store = SqliteCapabilityCatalogStore(self._capability_catalog_db_path)
            self._owns_capability_catalog_store = True
            return self._capability_catalog_store

    def _context_store(self, tenant_id: str) -> ContextStore:
        return ContextStore(self._tenants_root / tenant_id / 'agent')

    @property
    def project_store(self) -> ProjectStorePort:
        with self._project_store_lock:
            if self._closed:
                raise RuntimeError('runtime-closed')
            if self._project_store is None:
                if self._agent_postgres_dsn is not None:
                    tr_mod = sys.modules.get('veronica.tenant_runtime')
                    pg_proj_cls = getattr(tr_mod, 'PostgresProjectStore', PostgresProjectStore) if tr_mod is not None else PostgresProjectStore
                    self._project_store = pg_proj_cls(self._agent_postgres_dsn)
                else:
                    self._project_store = SqliteProjectStore(self.data_dir / 'projects.sqlite')
            return self._project_store

    @property
    def preview_service(self) -> PreviewService:
        with self._preview_service_lock:
            if self._preview_service is not None:
                return self._preview_service
            shared_dir = os.environ.get('VERONICA_SHARED_PREVIEW_DIR', '').strip()
            base_dir = Path(shared_dir) if shared_dir else self.data_dir

            def _authorize_preview_action(
                *,
                tenant_id: str,
                principal_id: str,
                action: str,
                source: Any = None,
                app_id: Optional[str] = None,
            ) -> bool:
                is_write = action in ('edit_in_place', 'save_as_new_revision', 'save_as_copy', 'export', 'erase_session')
                self._enforce_tenant_lifecycle(tenant_id, is_write=is_write)
                policy = self._effective_tenant_rbac(tenant_id)
                perms = policy.permissions_for(tenant_id=tenant_id, principal_id=principal_id) if policy is not None else None

                # P0-06: Positive default-deny RBAC check (empty permission set ALWAYS fails closed!)
                if perms is not None:
                    if not perms:
                        return False
                    if action in ('erase_session', 'erasure_status'):
                        if not {'agent:turn:execute', 'agent:grant:write', 'capability:manage', 'sandbox:provider:manage'}.intersection(perms):
                            return False
                    elif action in ('edit_in_place', 'save_as_new_revision', 'save_as_copy', 'export'):
                        if not {'sandbox:files:write', 'agent:turn:execute', 'capability:manage'}.intersection(perms):
                            return False
                    else:
                        # read / probe / convert / render / download / storage_browse require explicit positive permission
                        if not {'agent:turn:execute', 'agent:grant:write', 'sandbox:use', 'capability:manage', 'sandbox:provider:manage'}.intersection(perms):
                            return False

                # P0-02: Session-scoped actions (including erase_session & erasure_status) MUST verify session ownership
                if source is not None and getattr(source, 'session_id', None):
                    sid = str(source.session_id)
                    if action in ('erase_session', 'erasure_status'):
                        self._require_session_for_sandbox(
                            tenant_id,
                            principal_id,
                            tenant_id,
                            sid,
                            is_write=(action == 'erase_session'),
                            require_active_grant=False,
                        )
                        return True
                    sbx_perm = 'sandbox:files:write' if (source.kind == 'sandbox_file' and is_write) else ('sandbox:use' if source.kind == 'sandbox_file' else None)
                    req_prof = 'files' if source.kind == 'sandbox_file' else None
                    self._require_session_for_sandbox(
                        tenant_id,
                        principal_id,
                        tenant_id,
                        sid,
                        is_write=is_write,
                        require_active_grant=(source.kind in ('delivery_revision', 'snippet') or is_write),
                        sandbox_permission=sbx_perm,
                        required_profile=req_prof,
                    )
                return True

            def _resolve_authoritative_app(
                *,
                tenant_id: str,
                principal_id: str,
                source: Any,
                requested_app_id: Optional[str],
            ) -> Optional[str]:
                # NEW-P0-01: Read authoritative session->application binding from capability policy store and fail closed on errors
                if source is not None and getattr(source, 'session_id', None):
                    sid = str(source.session_id)
                    cap_store = self._get_capability_policy_store(create=False)
                    if cap_store is not None:
                        bound_app = cap_store.get_session_application(tenant_id, sid)
                        if isinstance(bound_app, str) and bound_app.strip():
                            return bound_app.strip()
                    # Verify session exists and belongs to caller; never silently trust client app_id on lookup failure
                    with self._lease_agent_runner(tenant_id, principal_id, tenant_id) as runner:
                        sess = runner.get_session(
                            caller_tenant_id=tenant_id,
                            caller_principal_id=principal_id,
                            session_id=sid,
                        )
                    meta_app = sess.get('app_id') or (sess.get('metadata') or {}).get('app_id')
                    if isinstance(meta_app, str) and meta_app.strip():
                        return meta_app.strip()
                    return None
                return requested_app_id

            def _resolve_sandbox(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int) -> dict:
                # Prefer single-exec stat+digest+64KiB peek + bounded parallel ordered range reader
                fast_stat_fn = getattr(self._sandbox_provider, 'stat_digest_and_peek_workspace_file', None)
                iter_ranges_fn = getattr(self._sandbox_provider, 'iter_workspace_file_ranges', None)
                stat_fn = getattr(self._sandbox_provider, 'stat_workspace_file', None)
                range_fn = getattr(self._sandbox_provider, 'read_workspace_file_range', None)
                if callable(fast_stat_fn) and (callable(iter_ranges_fn) or callable(range_fn)):
                    t_tenant, sid = self._require_session_for_sandbox(
                        tenant_id, principal_id, tenant_id, session_id,
                        is_write=False, require_active_grant=False,
                        sandbox_permission='sandbox:use', required_profile='files',
                    )
                    norm_p = normalize_sandbox_workspace_path(path)
                    ws_id = derive_sandbox_workspace_id(t_tenant, sid)
                    # P0-3: Never fall back to legacy read_session_sandbox_file on SandboxBoundaryError;
                    # security rejections (hardlink st_nlink != 1, symlink O_NOFOLLOW, non-regular file) MUST fail closed!
                    st = fast_stat_fn(ws_id, norm_p, peek_bytes=65536)
                    f_size = int(st.get('size') or 0)
                    if f_size > max_bytes:
                        raise ValueError('preview-file-exceeds-policy-limit')
                    f_sha = str(st.get('sha256') or '')
                    head = bytes(st.get('header_bytes') or b'')
                    vt = f'sbx:{f_sha[:32]}:{f_size}'
                    from veronica.preview_contract import (
                        PreviewSource as _PS,
                        SourceSnapshot as _Snap,
                        StreamedSourceHandle as _SSH,
                    )
                    if f_size <= len(head):
                        if len(head) != f_size or hashlib.sha256(head).hexdigest() != f_sha:
                            raise ValueError('source_changed')
                        return _Snap(
                            source=_PS(kind='sandbox_file', session_id=session_id, path=norm_p),
                            filename=PurePosixPath(norm_p).name,
                            declared_mime=None,
                            byte_length=f_size,
                            version_token=vt,
                            sha256=f_sha,
                            raw_bytes=head,
                            stream_handle=None,
                            truncated=False,
                            supports_in_place_write=(f_size <= MAX_CHUNKED_FILE_WRITE_BYTES),
                            immutable_source=False,
                            metadata={'path': norm_p},
                        )
                    exp_id = {
                        'dev': int(st['dev']),
                        'ino': int(st['ino']),
                        'size': f_size,
                        'mtime_ns': int(st['mtime_ns']),
                        'ctime_ns': int(st['ctime_ns']),
                    }

                    if callable(iter_ranges_fn):
                        def _iter_sbx() -> Iterator[bytes]:
                            return iter_ranges_fn(
                                ws_id, norm_p, f_size, exp_id, max_workers=4, max_in_flight=4
                            )
                        _verify_sbx_eof = None  # iter_workspace_file_ranges verifies stat at EOF
                    else:
                        def _iter_sbx() -> Iterator[bytes]:
                            off = 0
                            while off < f_size:
                                r_res = range_fn(
                                    ws_id, norm_p, offset=off, length=min(160 * 1024, f_size - off),
                                    expected_identity=exp_id,
                                )
                                chunk = bytes(r_res['data'])
                                if not chunk:
                                    break
                                off += len(chunk)
                                yield chunk
                            if off != f_size:
                                raise ValueError('source_changed')

                        def _verify_sbx_eof() -> None:
                            if not callable(stat_fn):
                                return
                            st_eof = stat_fn(ws_id, norm_p)
                            if (
                                not st_eof.get('exists')
                                or int(st_eof.get('dev', -1)) != exp_id['dev']
                                or int(st_eof.get('ino', -1)) != exp_id['ino']
                                or int(st_eof.get('size', -1)) != exp_id['size']
                                or int(st_eof.get('mtime_ns', -1)) != exp_id['mtime_ns']
                                or int(st_eof.get('ctime_ns', -1)) != exp_id['ctime_ns']
                            ):
                                raise ValueError('source_changed')

                    return _Snap(
                        source=_PS(kind='sandbox_file', session_id=session_id, path=norm_p),
                        filename=PurePosixPath(norm_p).name,
                        declared_mime=None,
                        byte_length=f_size,
                        version_token=vt,
                        sha256=f_sha,
                        raw_bytes=None,
                        stream_handle=_SSH(
                            total_bytes=f_size,
                            header_bytes=head,
                            stream_factory=_iter_sbx,
                            verify_after_eof=_verify_sbx_eof,
                        ),
                        truncated=False,
                        supports_in_place_write=(f_size <= MAX_CHUNKED_FILE_WRITE_BYTES),
                        immutable_source=False,
                        metadata={'path': norm_p, 'streamed': True},
                    )
                elif callable(stat_fn) and callable(range_fn):
                    t_tenant, sid = self._require_session_for_sandbox(
                        tenant_id, principal_id, tenant_id, session_id,
                        is_write=False, require_active_grant=False,
                        sandbox_permission='sandbox:use', required_profile='files',
                    )
                    norm_p = normalize_sandbox_workspace_path(path)
                    ws_id = derive_sandbox_workspace_id(t_tenant, sid)
                    # P0-3: Fail closed on SandboxBoundaryError (never fall back past O_NOFOLLOW/st_nlink checks)
                    st = stat_fn(ws_id, norm_p)
                    f_size = int(st.get('size') or 0)
                    if f_size > max_bytes:
                        raise ValueError('preview-file-exceeds-policy-limit')
                    if f_size > MAX_PREVIEW_FILE_READ_BYTES:
                        from veronica.preview_contract import (
                            PreviewSource as _PS,
                            SourceSnapshot as _Snap,
                            StreamedSourceHandle as _SSH,
                        )
                        exp_id = {
                            'dev': int(st['dev']),
                            'ino': int(st['ino']),
                            'size': f_size,
                            'mtime_ns': int(st['mtime_ns']),
                            'ctime_ns': int(st['ctime_ns']),
                        }
                        head_res = range_fn(
                            ws_id, norm_p, offset=0, length=min(65536, f_size), expected_identity=exp_id
                        )
                        head = bytes(head_res['data'])
                        pre_vt = f"sbxfs:{st['dev']}:{st['ino']}:{st['mtime_ns']}:{st['ctime_ns']}:{f_size}"

                        def _iter_sbx() -> Iterator[bytes]:
                            off = 0
                            while off < f_size:
                                r_res = range_fn(
                                    ws_id, norm_p, offset=off, length=min(160 * 1024, f_size - off),
                                    expected_identity=exp_id,
                                )
                                chunk = bytes(r_res['data'])
                                if not chunk:
                                    break
                                off += len(chunk)
                                yield chunk
                            if off != f_size:
                                raise ValueError('source_changed')

                        def _verify_sbx_eof() -> None:
                            st_eof = stat_fn(ws_id, norm_p)
                            if (
                                not st_eof.get('exists')
                                or int(st_eof.get('dev', -1)) != exp_id['dev']
                                or int(st_eof.get('ino', -1)) != exp_id['ino']
                                or int(st_eof.get('size', -1)) != exp_id['size']
                                or int(st_eof.get('mtime_ns', -1)) != exp_id['mtime_ns']
                                or int(st_eof.get('ctime_ns', -1)) != exp_id['ctime_ns']
                            ):
                                raise ValueError('source_changed')

                        return _Snap(
                            source=_PS(kind='sandbox_file', session_id=session_id, path=norm_p),
                            filename=PurePosixPath(norm_p).name,
                            declared_mime=None,
                            byte_length=f_size,
                            version_token=pre_vt,
                            sha256='',
                            raw_bytes=None,
                            stream_handle=_SSH(
                                total_bytes=f_size,
                                header_bytes=head,
                                stream_factory=_iter_sbx,
                                verify_after_eof=_verify_sbx_eof,
                            ),
                            truncated=False,
                            supports_in_place_write=(f_size <= MAX_CHUNKED_FILE_WRITE_BYTES),
                            immutable_source=False,
                            metadata={'path': norm_p, 'streamed': True},
                        )
                res = self.read_session_sandbox_file(
                    tenant_id, principal_id, tenant_id, session_id, path=path, max_bytes=max_bytes
                )
                fdoc = res['file']
                raw_b64 = fdoc.get('content_base64')
                if isinstance(raw_b64, str) and raw_b64:
                    raw = base64.b64decode(raw_b64.encode('ascii'), validate=True)
                else:
                    raw = str(fdoc.get('content') or '').encode('utf-8')
                digest = hashlib.sha256(raw).hexdigest()
                return {
                    'raw_bytes': raw,
                    'version_token': f'sbx:{digest[:32]}:{len(raw)}',
                    'truncated': bool(fdoc.get('truncated', False)),
                    'supports_in_place_write': True,
                    'metadata': {'path': path},
                }

            def _write_sandbox(
                *,
                tenant_id: str,
                principal_id: str,
                session_id: str,
                path: str,
                data: bytes,
                expected_version_token: Optional[str],
                create_only: bool,
            ) -> dict:
                t_tenant, sid = self._require_session_for_sandbox(
                    tenant_id,
                    principal_id,
                    tenant_id,
                    session_id,
                    is_write=True,
                    require_active_grant=True,
                    sandbox_permission='sandbox:files:write',
                    required_profile='files',
                )
                norm_path = normalize_sandbox_workspace_path(path)
                ws_id = derive_sandbox_workspace_id(t_tenant, sid)
                # P0-08: Perform baseline CAS check / exclusive creation INSIDE provider flock critical section
                try:
                    chunked_fn = getattr(self._sandbox_provider, 'write_workspace_file_chunked', None)
                    if callable(chunked_fn):
                        chunked_fn(
                            ws_id,
                            norm_path,
                            data,
                            expected_version_token=expected_version_token,
                            create_only=create_only,
                            max_bytes=MAX_CHUNKED_FILE_WRITE_BYTES,
                        )
                    else:
                        self._sandbox_provider.write_workspace_file(
                            ws_id,
                            norm_path,
                            data,
                            expected_version_token=expected_version_token,
                            create_only=create_only,
                        )
                except SandboxBoundaryError as exc:
                    if exc.status_code in (409, 412):
                        raise PreviewPreconditionFailedError(exc.error_code, status_code=exc.status_code) from exc
                    raise
                digest = hashlib.sha256(data).hexdigest()
                return {'version_token': f'sbx:{digest[:32]}:{len(data)}', 'sha256': digest}

            def _resolve_delivery(
                *,
                tenant_id: str,
                principal_id: str,
                session_id: str,
                revision_id: str,
                asset_id: Optional[str],
            ) -> Tuple[Dict[str, Any], bytes]:
                action = 'assets' if asset_id else 'content'
                meta, raw = self.session_artifacts(
                    tenant_id, principal_id, tenant_id, session_id, revision_id, action, asset_id
                )
                return dict(meta), raw

            def _validate_delivery_active(
                *,
                tenant_id: str,
                principal_id: str,
                session_id: str,
                revision_id: str,
            ) -> bool:
                # Re-verify delivery revision is still on active branch, available, and unexpired.
                # Only confirmed absence (`FileNotFoundError`) or explicit non-available/expired status
                # returns False; arbitrary KeyError or malformed/transient errors raise RuntimeError so
                # callers fail closed for the current request without irreversibly destroying share keys.
                try:
                    meta = self.session_artifacts(tenant_id, principal_id, tenant_id, session_id, revision_id)
                except FileNotFoundError:
                    return False
                except Exception as exc:
                    raise RuntimeError('delivery-validation-inconclusive') from exc
                if not isinstance(meta, dict):
                    raise RuntimeError('delivery-validation-inconclusive')
                status_val = meta.get('status')
                if status_val == 'available':
                    exp = meta.get('expires')
                    if exp is not None:
                        if isinstance(exp, bool) or not isinstance(exp, (int, float)):
                            raise RuntimeError('delivery-validation-inconclusive')
                        if time.time() >= float(exp):
                            return False
                    return True
                if status_val in ('revoked', 'withdrawn', 'expired', 'deleted', 'denied'):
                    return False
                raise RuntimeError('delivery-validation-inconclusive')

            def _publish_delivery(
                *,
                tenant_id: str,
                principal_id: str,
                session_id: str,
                filename: str,
                data: bytes,
                idempotency_key: str,
                source_revision_id: Optional[str],
                source_sha256: str,
                title: str,
                description: str,
            ) -> Dict[str, Any]:
                t_tenant, sid = self._require_session_for_sandbox(
                    tenant_id,
                    principal_id,
                    tenant_id,
                    session_id,
                    is_write=True,
                    require_active_grant=True,
                    sandbox_permission='sandbox:files:write',
                    required_profile='files',
                )
                # P0-09: Verify active branch lineage and stage in a unique non-colliding path under /mnt/user-data/outputs/
                delivery = self._delivery(tenant_id, principal_id, t_tenant, sid)
                with self._lease_agent_runner(tenant_id, principal_id, t_tenant) as runner:
                    sess = runner.get_session(
                        caller_tenant_id=tenant_id, caller_principal_id=principal_id, session_id=sid
                    )
                rows = delivery.catalog(sess.get('messages') or [])
                src_row = next(
                    (r for r in rows if r.get('revision_id') == source_revision_id and r.get('status') == 'available'),
                    None,
                )
                if not source_revision_id or src_row is None:
                    raise PermissionError('delivery-source-revision-not-active')

                raw_name = PurePosixPath(str(filename or 'edited.txt')).name
                safe_name = ''.join(ch for ch in raw_name if ch not in '/\\\x00' and ord(ch) >= 32).strip()
                if not safe_name or safe_name in ('.', '..'):
                    safe_name = 'edited.txt'
                stage_tag = hashlib.sha256(idempotency_key.encode('utf-8')).hexdigest()[:12]
                out_path = f'/mnt/user-data/outputs/.preview-rev-{stage_tag}/{safe_name}'
                ws_id = derive_sandbox_workspace_id(t_tenant, sid)
                chunked_fn = getattr(self._sandbox_provider, 'write_workspace_file_chunked', None)
                if callable(chunked_fn):
                    chunked_fn(ws_id, out_path, data, create_only=False, max_bytes=MAX_INTERNAL_STAGE_WRITE_BYTES)
                else:
                    self._sandbox_provider.write_workspace_file(ws_id, out_path, data, create_only=False)

                def _exec(**kwargs: Any) -> Dict[str, Any]:
                    return {'exec': self._sandbox_provider.exec_in_workspace(ws_id, **kwargs)}

                published = delivery.publish(
                    out_path,
                    _exec,
                    key=f'preview-edit:{idempotency_key}',
                    expected_sha256=hashlib.sha256(data).hexdigest(),
                    title=title,
                    description=f'{description} (source_revision={source_revision_id}; source_sha256={source_sha256[:16]})',
                    turn_id=str(src_row.get('turn_id') or ''),
                    call_id=str(src_row.get('call_id') or ''),
                    previous_revision=source_revision_id,
                )
                if published.get('status') != 'available':
                    raise PermissionError(f"delivery-publish-rejected:{published.get('reason') or 'ineligible'}")
                # Bind the published revision immediately to the active session branch entry
                delivery.catalog(sess.get('messages') or [])
                return published

            def _resolve_snippet(
                *,
                tenant_id: str,
                principal_id: str,
                session_id: str,
                branch_id: Optional[str],
                message_id: str,
                snippet_index: int,
            ) -> Tuple[str, str, str]:
                with self._lease_agent_runner(tenant_id, principal_id, tenant_id) as runner:
                    sess = runner.get_session(
                        caller_tenant_id=tenant_id, caller_principal_id=principal_id, session_id=session_id
                    )
                if branch_id and sess.get('active_leaf_id') and branch_id != sess.get('active_leaf_id'):
                    raise PermissionError('snippet-branch-mismatch')
                messages = sess.get('messages') or []
                for msg in messages:
                    mid = str(msg.get('entry_id') or msg.get('id') or msg.get('turn_id') or '')
                    if mid == message_id:
                        content = str(msg.get('content') or '')
                        lang, code = PreviewService.extract_snippet_from_text(content, snippet_index)
                        return lang, code, hashlib.sha256(content.encode('utf-8')).hexdigest()
                raise FileNotFoundError('snippet-message-not-found')

            def _approve_interactive_html(
                *,
                tenant_id: str,
                principal_id: str,
                source: Any,
                closure_digest: str,
            ) -> bool:
                if self._preview_policy is None:
                    return False
                rev_or_ref = getattr(source, 'revision_id', None) or getattr(source, 'path', None) or ''
                return self._preview_policy(tenant_id, principal_id, rev_or_ref, closure_digest) is True

            self._preview_service = PreviewService(
                base_dir,
                postgres_dsn=self._agent_postgres_dsn,
                secret_registry=self._secret_registry,
                sandbox_resolver=_resolve_sandbox,
                sandbox_writer=_write_sandbox,
                delivery_resolver=_resolve_delivery,
                delivery_validator=_validate_delivery_active,
                delivery_publisher=_publish_delivery,
                snippet_resolver=_resolve_snippet,
                action_authorizer=_authorize_preview_action,
                app_id_resolver=_resolve_authoritative_app,
                interactive_html_approver=_approve_interactive_html,
                defer_startup_replay=True,
            )
            self._preview_service.add_session_erasure_listener(
                lambda tid, sid, rsn: self.preview_share_service.cascade_revoke_for_session(
                    tenant_id=tid, session_id=sid, reason=rsn
                )
            )
            def _cascade_wave2_erasure(tid: str, sid: str, rsn: str) -> None:
                rep = self._erase_wave2_session_state(tid, sid, reason=rsn)
                if not rep.get('barriers_written') or not rep.get('physical_cleanup_complete'):
                    raise RuntimeError(
                        f"wave2-erasure-incomplete:sa={rep['session_actions'].get('error')}:mh={rep['media_handoffs'].get('error')}"
                    )

            self._preview_service.add_session_erasure_listener(_cascade_wave2_erasure)
            # P1-03: Replay persisted erasure dispositions ONLY AFTER share-cascade hook is registered
            self._preview_service.keys.replay_erasure_dispositions()
            return self._preview_service

    @property
    def preview_share_service(self) -> PreviewShareService:
        with self._preview_service_lock:
            if self._preview_share_service is not None:
                return self._preview_share_service
            prev = self.preview_service

            def _resolve_transcript(
                *, tenant_id: str, principal_id: str, session_id: str
            ) -> Sequence[Mapping[str, Any]]:
                with self._lease_agent_runner(tenant_id, principal_id, tenant_id) as runner:
                    sess = runner.get_session(
                        caller_tenant_id=tenant_id,
                        caller_principal_id=principal_id,
                        session_id=session_id,
                    )
                return list(sess.get('messages') or [])

            def _is_tenant_active(tenant_id: str) -> bool:
                try:
                    # P1-01: Treat suspended AND archived tenants as inactive for external sharing
                    self._enforce_tenant_lifecycle(tenant_id, is_write=True)
                    return True
                except (TenantSuspendedError, TenantArchivedError):
                    return False

            self._preview_share_service = PreviewShareService(
                prev,
                transcript_resolver=_resolve_transcript,
                tenant_active_checker=_is_tenant_active,
                outbound_quota_lock=self._outbound_share_quota_lock,
                extra_active_share_counter=lambda tid: self.media_handoff_store.count_active_for_tenant(tenant_id=tid),
            )
            return self._preview_share_service

    def _get_postgres_delivery_store(self) -> PostgresDeliveryStore:
        with self._delivery_store_lock:
            if self._closed:
                raise RuntimeError('runtime-closed')
            if self._agent_postgres_dsn is None:
                raise PermissionError('shared-delivery-store-unavailable')
            if self._delivery_store is None:
                tr_mod = sys.modules.get('veronica.tenant_runtime')
                pg_del_cls = getattr(tr_mod, 'PostgresDeliveryStore', PostgresDeliveryStore) if tr_mod is not None else PostgresDeliveryStore
                self._delivery_store = pg_del_cls(self._agent_postgres_dsn)
            return self._delivery_store

    def _delivery(self, caller, principal, tenant, sid):
        # P1-20: Keep delivery directory decoupled from derived preview cache directory unless explicitly configured.
        # Fail closed if VERONICA_SHARED_DELIVERY_DIR is set alongside PostgreSQL mode so PG persistence/erasure cannot be bypassed.
        shared_del_dir = os.environ.get('VERONICA_SHARED_DELIVERY_DIR', '').strip()
        if self._agent_postgres_dsn is not None and shared_del_dir:
            raise PermissionError('conflicting-delivery-storage-config')
        pg_store = self._get_postgres_delivery_store() if self._agent_postgres_dsn is not None else None

        def authorize():
            policy = self._effective_tenant_rbac(tenant)
            if policy is not None:
                perms = policy.permissions_for(tenant_id=tenant, principal_id=principal)
                if 'agent:audit' in perms and not {'agent:turn:execute', 'agent:grant:write'}.intersection(perms):
                    raise PermissionError('delivery-content-forbidden')
            self._require_session_for_sandbox(caller, principal, tenant, sid,
                                              is_write=False, require_active_grant=True)
            return True
        root = Path(shared_del_dir) if shared_del_dir else self.data_dir
        return ArtifactDelivery(root, (tenant, principal, sid), authorize, rules=self._delivery_rules, pg_store=pg_store)

    def runtime_counts(self) -> dict:
        with self._registry_lock:
            tenants = {t for t, _ in self._owners}
            runners = list(self._agent_runners.values())
            work_order_count = len(self._owners)
            loaded_runtime_count = len(self._runtimes)
            cached_agent_runner_count = len(runners)
            active_streams = int(self._active_streams_global)
            telemetry = dict(self._stream_telemetry)
            lifecycle_state = self._lifecycle.state()
        active_res = 0
        for r in runners:
            if isinstance(r._store, AgentBudgetReservationPort):
                try:
                    active_res += len(r._store.list_budget_reservations(state='active'))
                except Exception:
                    pass
        rt_counters = self._routing_telemetry.counters()
        open_cb_count = len(self._provider_circuit_breaker.open_provider_ids())
        tel_pipe = getattr(self, '_telemetry_pipeline', None)
        tel_stats: dict = {}
        if tel_pipe is not None:
            try:
                tel_stats = dict(tel_pipe.stats())
            except Exception:
                tel_stats = {}
        return {
            'tenant_count': len(tenants),
            'work_order_count': work_order_count,
            'loaded_runtime_count': loaded_runtime_count,
            'cached_agent_runner_count': cached_agent_runner_count,
            'active_streams': active_streams,
            'streams_started_total': int(telemetry.get('started', 0)),
            'streams_completed_total': int(telemetry.get('completed', 0)),
            'streams_cancelled_total': int(telemetry.get('cancelled', 0)),
            'streams_interrupted_total': int(telemetry.get('interrupted', 0)),
            'streams_rejected_total': int(telemetry.get('rejected', 0)),
            'usage_unresolved_total': int(telemetry.get('usage_unresolved', 0)),
            'budget_reservations_active': int(active_res),
            'provider_circuits_open': int(open_cb_count),
            'routing_failovers_total': int(rt_counters.get('failovers_total', 0)),
            'routing_auto_routed_total': int(rt_counters.get('auto_routed_total', 0)),
            'routing_rule_rejections_total': int(rt_counters.get('rule_rejections_total', 0)),
            'telemetry_enabled': int(tel_stats.get('telemetry_enabled', 0)),
            'telemetry_config_valid': 1 if getattr(self, '_telemetry_config_valid', True) else 0,
            'telemetry_authorizer_configured': int(tel_stats.get('authorizer_configured', 0)),
            'telemetry_config_errors_total': int(getattr(self, '_telemetry_config_errors_total', 0)),
            'telemetry_spans_exported_total': int(tel_stats.get('spans_exported_total', 0)),
            'telemetry_spans_dropped_total': int(tel_stats.get('spans_dropped_total', 0)),
            'telemetry_export_failures_total': int(tel_stats.get('export_failures_total', 0)),
            'telemetry_export_auth_errors_total': int(tel_stats.get('export_auth_errors_total', 0)),
            'telemetry_export_timeouts_total': int(tel_stats.get('export_timeouts_total', 0)),
            'telemetry_export_rejected_4xx_total': int(tel_stats.get('export_rejected_4xx_total', 0)),
            'telemetry_auth_denied_total': int(tel_stats.get('auth_denied_total', 0)),
            'telemetry_partial_rejected_total': int(tel_stats.get('partial_rejected_total', 0)),
            'telemetry_dropped_queue_full_total': int(tel_stats.get('dropped_queue_full_total', 0)),
            'telemetry_dropped_tenant_quota_total': int(tel_stats.get('dropped_tenant_quota_total', 0)),
            'telemetry_dropped_shutdown_total': int(tel_stats.get('dropped_shutdown_total', 0)),
            'telemetry_dropped_auth_revoked_total': int(tel_stats.get('dropped_auth_revoked_total', 0)),
            'telemetry_dropped_circuit_open_total': int(tel_stats.get('dropped_circuit_open_total', 0)),
            'telemetry_queue_bytes': int(tel_stats.get('queue_bytes', 0)),
            'telemetry_circuit_open': int(tel_stats.get('circuit_open', 0)),
            'lifecycle_state': lifecycle_state,
        }

    def begin_drain(self) -> str:
        """Signal-safe lock-free transition to DRAINING so probes fail readiness and new work is rejected."""
        self._draining = True
        st = self._lifecycle.begin_drain()
        if st != 'CLOSED':
            self._lifecycle_state = st
        return st

    def close(self, *, drain_timeout_seconds: float = 0.0) -> None:
        self._draining = True
        self._closed = True
        self._lifecycle.close(drain_timeout_seconds=drain_timeout_seconds)
        self._lifecycle_state = self._lifecycle.state()
