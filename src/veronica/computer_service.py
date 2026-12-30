"""Session computer live viewer, control lease, frame capture, and recording/replay service (P2-01)."""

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
    NON_EXEC_SANDBOX_SLOTS,
    SANDBOX_CAPABILITY_CATALOG,
    evaluate_sandbox_admission,
    resolve_capability_ref,
)
from veronica.sandbox_maintenance import SandboxMaintenanceCoordinator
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


class ComputerServiceMixin:
    """Mixin encapsulating computer connections, control leases, timeline/frames, and recording replay."""

    def _session_control_lock(self, tenant_id: str, session_id: str) -> KeyedLockHandle[Tuple[str, str]]:
        return self._computer_control_locks.lock((tenant_id, session_id))

    def _assert_no_human_control_takeover(self, tenant_id: str, session_id: str) -> None:
        store = self._get_computer_store(tenant_id)
        active = store.get_active_control_lease(session_id)
        if active is not None:
            raise PermissionError('computer-human-control-active')

    def _make_computer_event_observer(
        self,
        tenant_id: str,
        principal_id: str,
        session_id: str,
    ) -> Callable[[Dict[str, Any]], None]:
        t_tenant = _validate_identifier(tenant_id, 'tenant_id')
        sid = _validate_identifier(session_id, 'session_id')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        store = self._get_computer_store(t_tenant)

        def _observer(ev: Dict[str, Any]) -> None:
            kind = str(ev.get('kind') or 'event')
            tool_name = str(ev.get('tool_name') or '')
            args = ev.get('args') if isinstance(ev.get('args'), dict) else {}
            turn_id = str(ev.get('turn_id') or '')
            run_id = str(ev.get('run_id') or '')
            actor = 'agent'
            if kind == 'tool.started':
                if tool_name == 'sandbox_exec':
                    summary = f"Run command: {str(args.get('command') or '')[:140]}"
                elif tool_name == 'sandbox_python':
                    first_line = str(args.get('code') or '').strip().splitlines()[0] if str(args.get('code') or '').strip() else ''
                    summary = f"Run Python: {first_line[:140]}"
                elif tool_name in ('sandbox_write_file', 'sandbox_str_replace'):
                    summary = f"Write file: {str(args.get('path') or '')}"
                elif tool_name == 'sandbox_read_file':
                    summary = f"Read file: {str(args.get('path') or '')}"
                elif tool_name == 'sandbox_list_files':
                    summary = f"List files: {str(args.get('path') or '/mnt/user-data/workspace')}"
                elif tool_name == 'sandbox_ensure_capability':
                    summary = f"Attach capability: {str(args.get('capability') or '')}"
                elif tool_name == 'sandbox_browser_open':
                    summary = f"Open browser: {str(args.get('url') or '')[:140]}"
                elif tool_name == 'sandbox_browser_snapshot':
                    summary = 'Inspect browser page snapshot'
                elif tool_name == 'sandbox_browser_action':
                    act_obj = args.get('action') if isinstance(args.get('action'), dict) else args
                    act_kind = str(act_obj.get('kind') or '').strip().lower()
                    if act_kind == 'type':
                        text_len = len(str(act_obj.get('text') or ''))
                        summary = f"Browser type into ref #{act_obj.get('ref', '?')} ({text_len} chars)"
                    elif act_kind == 'click':
                        summary = f"Browser click ref #{act_obj.get('ref', '?')}"
                    elif act_kind == 'scroll':
                        summary = f"Browser scroll {act_obj.get('direction', 'down')}"
                    elif act_kind == 'press':
                        summary = f"Browser press {act_obj.get('key', '')}"
                    elif act_kind == 'extract':
                        summary = 'Extract visible browser content'
                    elif act_kind == 'back':
                        summary = 'Browser navigate back'
                    elif act_kind == 'switch_tab':
                        summary = f"Browser switch tab {act_obj.get('target_tab_id', '')}"
                    elif act_kind == 'wait':
                        summary = f"Browser wait ({act_obj.get('condition', 'content_changed')})"
                    else:
                        summary = f'Browser action: {act_kind or "unknown"}'
                else:
                    summary = f'Start tool: {tool_name}'
            elif kind == 'tool.completed':
                summary = f'Completed: {tool_name}'
            elif kind == 'tool.failed':
                summary = f"Failed: {tool_name} ({str(ev.get('error') or '')[:120]})"
            elif kind == 'loop.warning':
                actor = 'system'
                summary = f"Loop warning ({ev.get('reason', '')}): {tool_name}"
            elif kind == 'loop.blocked':
                actor = 'system'
                summary = f"Loop blocked ({ev.get('reason', '')}): {tool_name}"
            elif kind == 'context.compacted':
                actor = 'system'
                tier_tag = str(ev.get('tier') or 'L2_structured')
                tok_before = int(ev.get('tokens_before') or 0)
                tok_after = int(ev.get('tokens_after') or 0)
                msg_n = int(ev.get('compacted_messages') or 0)
                pruned_n = int(ev.get('pruned_tool_outputs') or 0)
                if tok_before > 0 and tok_after > 0:
                    summary = f"Context compacted ({tier_tag}): {tok_before} -> {tok_after} tokens"
                elif pruned_n > 0 and msg_n == 0:
                    summary = f"Micro-compacted {pruned_n} tool outputs"
                else:
                    summary = f"Compacted {msg_n} messages ({tier_tag})"
            elif kind == 'plan.updated':
                summary = 'Updated execution plan'
            else:
                summary = str(ev.get('summary') or kind)

            payload = {k: v for k, v in ev.items() if k not in ('kind',)}
            # Privacy-at-source redaction: never persist raw typed browser text into computer_events
            if tool_name == 'sandbox_browser_action' and isinstance(payload.get('args'), dict):
                raw_args = dict(payload['args'])
                act_in = raw_args.get('action') if isinstance(raw_args.get('action'), dict) else raw_args
                if isinstance(act_in, dict) and (str(act_in.get('kind') or '').strip().lower() == 'type' or 'text' in act_in):
                    redacted_len = len(str(act_in.get('text') or ''))
                    if isinstance(raw_args.get('action'), dict):
                        safe_act = dict(raw_args['action'])
                        safe_act.pop('text', None)
                        safe_act['text_length'] = redacted_len
                        safe_act['redacted'] = True
                        raw_args['action'] = safe_act
                    else:
                        raw_args.pop('text', None)
                        raw_args['text_length'] = redacted_len
                        raw_args['redacted'] = True
                payload['args'] = raw_args
            if tool_name in ('sandbox_browser_open', 'sandbox_browser_snapshot', 'sandbox_browser_action'):
                payload.setdefault('slot', 'full')
                payload.setdefault('surface', 'browser_page')
            store.append_event(
                session_id=sid,
                principal_id=principal_id,
                workspace_id=ws_id,
                kind=kind,
                actor=actor,
                summary=summary,
                payload=payload,
                turn_id=turn_id,
                run_id=run_id,
            )

            if (kind == 'tool.completed' and tool_name in ('sandbox_write_file', 'sandbox_str_replace')
                    and args.get('path') and (ev.get('output') or {}).get('ok') is True):
                store.append_event(
                    session_id=sid,
                    principal_id=principal_id,
                    workspace_id=ws_id,
                    kind='file.changed',
                    actor='agent',
                    summary=f"Saved {args.get('path')}",
                    payload={'path': args.get('path'), 'tool_name': tool_name},
                    turn_id=turn_id,
                    run_id=run_id,
                )

            # Best-effort bounded keyframe capture ONLY for visual browser/desktop tools when no human takeover is active
            # (never capture a blank about:blank Chromium window for pure shell/python/file operations on `full`).
            if (
                kind == 'tool.completed'
                and (ev.get('output') or {}).get('ok') is True
                and tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_desktop_action')
                and self._sandbox_provider.is_configured()
                and isinstance(self._sandbox_provider, SandboxObservationPort)
                and store.get_active_control_lease(sid) is None
            ):
                now_ts = time.time()
                key = (t_tenant, sid)
                with self._sandbox_grants_lock:
                    last_ts = self._computer_auto_frame_ts.get(key, 0.0)
                    if now_ts - last_ts < 1.5:
                        return
                    self._computer_auto_frame_ts[key] = now_ts
                try:
                    ws = self._sandbox_provider.inspect_workspace(ws_id)
                    slots = ws.get('slots') if isinstance(ws, dict) else None
                    slot_names: List[str] = []
                    if isinstance(slots, dict):
                        slot_names = [
                            str(k)
                            for k, v in slots.items()
                            if isinstance(v, Mapping) and v.get('state') == 'ready'
                        ]
                    elif isinstance(slots, list):
                        for s_item in slots:
                            if (
                                isinstance(s_item, dict)
                                and s_item.get('capability')
                                and s_item.get('state') == 'ready'
                            ):
                                slot_names.append(str(s_item['capability']))
                    graphical_slot = next((s for s in ('full', 'browser', 'desktop') if s in slot_names), None)
                    if graphical_slot:
                        frame = self._sandbox_provider.capture_slot_frame(
                            ws_id,
                            graphical_slot,
                            max_width=1280,
                            fmt='png',
                        )
                        if not frame.get('not_modified') and frame.get('data_bytes'):
                            asset = store.save_frame_asset(
                                session_id=sid,
                                principal_id=principal_id,
                                workspace_id=ws_id,
                                data_bytes=frame['data_bytes'],
                                content_type=frame['content_type'],
                                slot=graphical_slot,
                                surface=str(frame.get('surface') or ''),
                                width=int(frame.get('width') or 0),
                                height=int(frame.get('height') or 0),
                                frame_seq=int(frame.get('frame_seq') or 0),
                            )
                            store.append_event(
                                session_id=sid,
                                principal_id=principal_id,
                                workspace_id=ws_id,
                                kind='frame.captured',
                                actor='system',
                                summary=f'Keyframe ({graphical_slot})',
                                payload={
                                    'slot': graphical_slot,
                                    'surface': asset['surface'],
                                    'width': asset['width'],
                                    'height': asset['height'],
                                    'frame_seq': asset['frame_seq'],
                                },
                                turn_id=turn_id,
                                run_id=run_id,
                                asset_id=asset['asset_id'],
                            )
                except Exception:
                    pass

        return _observer

    def get_session_computer(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        if eff.enforced and not eff.sandbox_enabled:
            raise PermissionError('capability-entitlement-denied:sandbox')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        store = self._get_computer_store(t_tenant)
        summary = store.get_session_summary(sid)
        caps: List[Dict[str, Any]] = []
        ws: Optional[Dict[str, Any]] = None
        attached = False
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            sbx_store = self._get_sandbox_state_store(create=False)
            binding = sbx_store.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store is not None else None
            attached = bool(binding is not None and binding['state'] == 'active' and binding['remote_workspace_id'])
            ws = {'id': binding['remote_workspace_id'], 'status': binding['state']} if binding else None
            try:
                caps = self._list_entitled_sandbox_capabilities(
                    t_tenant, session_id=sid, neutral_conn=neutral_conn, raise_on_error=True
                )
                health = {
                    'provider': neutral_conn['connection_id'],
                    'configured': True,
                    'reachable': neutral_conn['health_status'] != 'unhealthy',
                    'capability_count': len(caps),
                }
            except Exception as exc:
                caps = []
                health = {
                    'provider': neutral_conn['connection_id'],
                    'configured': True,
                    'reachable': False,
                    'error': getattr(exc, 'error_code', type(exc).__name__),
                }
        elif not self._sandbox_provider.is_configured():
            health = self._sandbox_provider.health()
        else:
            try:
                caps = self._list_entitled_sandbox_capabilities(t_tenant, session_id=sid, raise_on_error=True)
                health = {
                    'provider': self._sandbox_provider.provider_name(),
                    'configured': True,
                    'reachable': True,
                    'capability_count': len(caps),
                }
            except (SandboxBoundaryError, PermissionError, ValueError) as exc:
                caps = []
                health = {
                    'provider': self._sandbox_provider.provider_name(),
                    'configured': True,
                    'reachable': False,
                    'error': getattr(exc, 'error_code', type(exc).__name__),
                }
            if health.get('reachable'):
                sbx_st_comp = self._get_sandbox_state_store(create=False)
                b_comp = sbx_st_comp.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_st_comp is not None else None
                if b_comp is not None and b_comp['state'] == 'hibernated':
                    ws = {'id': ws_id, 'status': 'hibernated', 'hibernation_gen': b_comp.get('hibernation_gen', 0)}
                    attached = False
                else:
                    try:
                        ws = self._sandbox_provider.inspect_workspace(ws_id)
                        attached = True
                    except SandboxBoundaryError as exc:
                        if exc.status_code != 404:
                            raise

        obs_by_slot: Dict[str, Dict[str, Any]] = {}
        for item in caps:
            cid = str(item.get('id') or item.get('capability') or '').strip()
            feats = item.get('observation_features')
            if cid and isinstance(feats, dict):
                obs_by_slot[cid] = dict(feats)

        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'attached': attached,
            'workspace': ws,
            'capabilities': caps,
            'observation_features_by_slot': obs_by_slot,
            'computer': summary,
            'sandbox': health,
            'maturity': _honest_maturity(),
        }

    def list_session_computer_timeline(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        after_seq: int = 0,
        limit: int = 200,
        query: Optional[str] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        store = self._get_computer_store(t_tenant)
        page = store.list_timeline(session_id=sid, after_seq=after_seq, limit=limit, query=query)
        return {
            'tenant_id': t_tenant,
            **page,
            'maturity': _honest_maturity(),
        }

    def read_session_computer_asset(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        asset_id: str,
    ) -> Tuple[bytes, str, Dict[str, Any]]:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        store = self._get_computer_store(t_tenant)
        return store.read_asset(session_id=sid, asset_id=asset_id, principal_id=caller_principal_id)

    def _ensure_session_recording_started_best_effort(
        self,
        tenant_id: str,
        principal_id: str,
        session_id: str,
        *,
        slot: str = 'full',
        run_id: str = '',
    ) -> None:
        """Start a slot-level bypass recording on Sandbox if enabled and no human control is active."""
        if slot not in ('full', 'desktop'):
            return
        try:
            eff_rec = self._resolve_effective_capability_policy(tenant_id, session_id=session_id)
            if eff_rec.enforced and (not eff_rec.sandbox_enabled or not eff_rec.allows_sandbox_profile('recording')):
                return
        except Exception:
            return
        try:
            if self._resolve_session_neutral_connection(tenant_id, session_id, for_execution=False) is not None:
                return
        except Exception:
            return
        if not self._sandbox_provider.is_configured() or not isinstance(self._sandbox_provider, SandboxRecordingPort):
            return
        store = self._get_computer_store(tenant_id)
        if store.get_active_control_lease(session_id) is not None or store.is_takeover_intent_active(session_id):
            return
        key = (tenant_id, session_id)
        ws_id = derive_sandbox_workspace_id(tenant_id, session_id)
        op_id = f'recop_{secrets.token_hex(16)}'
        idem = f'vrn-rec-{session_id}-{slot}-{op_id}'

        # Record authoritative remote_generation only (never substitute allocation_gen!).
        ws_gen = 0
        try:
            sbx_st = self._get_sandbox_state_store(create=False)
            if sbx_st is not None:
                b_row = sbx_st.get_binding(tenant_id=tenant_id, session_id=session_id)
                if b_row is not None:
                    ws_gen = int(b_row.get('remote_generation') or 0)
        except Exception:
            ws_gen = 0

        with self._active_recordings_lock:
            if key in self._active_recordings or key in self._recording_finalizing_keys:
                return
            started_ok, _, start_epoch = store.begin_recording_operation(
                session_id=session_id,
                principal_id=principal_id,
                workspace_id=ws_id,
                run_id=run_id,
                slot=slot,
                surface='desktop_display',
                op_id=op_id,
                idempotency_key=idem,
                workspace_generation=ws_gen,
                slot_generation=0,
            )
            if not started_ok:
                return
            self._recording_epochs[key] = start_epoch
            self._active_recordings[key] = {
                'starting': True,
                'op_id': op_id,
                'idempotency_key': idem,
                'slot': slot,
                'epoch': start_epoch,
            }

        def _compensate_remote_delete(remote_rid: str) -> None:
            # Persist pre-dispatch `dispatched_unknown` erasure ref BEFORE remote delete_recording!
            attempt_id = f'disp_{secrets.token_hex(8)}'
            comp_ref = {
                'kind': 'remote_recording',
                'id': remote_rid,
                'ref_id': remote_rid,
                'workspace_id': ws_id,
                'state': 'dispatched_unknown',
                'dispatch_attempt_id': attempt_id,
            }
            comp_owner = f'rec-comp-{os.getpid()}-{secrets.token_hex(4)}'
            job_id = store.record_erasure_job(
                session_id=session_id,
                workspace_id=ws_id,
                pending_refs=[comp_ref],
                last_error='recording-compensation-dispatched',
            )
            try:
                self._sandbox_provider.delete_recording(remote_rid)  # type: ignore[union-attr]
                claimed = store.claim_due_erasure_jobs(owner=comp_owner, now=time.time(), lease_seconds=30.0, limit=32)
                for cj in claimed:
                    if str(cj.get('job_id')) == job_id:
                        pg_mode = getattr(self, '_agent_postgres_dsn', None) is not None
                        upd_kw: Dict[str, Any] = dict(
                            job_id=job_id,
                            claim_owner=cj['claim_owner'],
                            claim_epoch=int(cj['claim_epoch']),
                            pending_refs=[],
                            status='completed',
                            last_error='',
                        )
                        if pg_mode:
                            upd_kw['tenant_id'] = tenant_id
                        store.update_erasure_job_progress(**upd_kw)
                        break
            except Exception:
                # Job already durably holds `dispatched_unknown` + `dispatch_attempt_id` for read-only recovery!
                pass

        rid = ''
        try:
            started_ts = time.time()
            start_kwargs: Dict[str, Any] = {
                'idempotency_key': idem,
                'surface': 'desktop_display',
                'profile': 'webm-vp8',
                'width': 1280,
                'height': 720,
                'fps': 15,
                'bitrate_kbps': 1200,
                'keyframe_interval_seconds': 2,
                'max_duration_seconds': 1800,
                'retention_seconds': 3600,
            }
            if ws_gen > 0:
                start_kwargs['expected_workspace_generation'] = ws_gen
            rec = self._sandbox_provider.start_slot_recording(ws_id, slot, **start_kwargs)
            rid = str(rec.get('recording_id') or '').strip() if isinstance(rec, dict) else ''
            if not rid:
                # Ambiguous empty/malformed start response -> conservatively mark UNKNOWN!
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason='start-recording-missing-rid',
                )
                with self._active_recordings_lock:
                    cur = self._active_recordings.get(key)
                    if cur and cur.get('op_id') == op_id:
                        self._active_recordings.pop(key, None)
                return

            # Atomically attach recording_id in persistent store (fenced against takeover/erasure across replicas)
            attached = store.attach_recording_id(
                session_id=session_id,
                op_id=op_id,
                recording_id=rid,
                expected_recording_epoch=start_epoch,
                started_at=started_ts,
                media_started_at=started_ts,
            )

            with self._active_recordings_lock:
                cur = self._active_recordings.get(key)
                epoch_changed = self._recording_epochs.get(key, 0) != start_epoch
                placeholder_intact = bool(cur and cur.get('starting') and cur.get('op_id') == op_id)
                if not attached or epoch_changed or not placeholder_intact:
                    if placeholder_intact:
                        self._active_recordings.pop(key, None)
                    abort_start = True
                else:
                    self._active_recordings[key] = {
                        'recording_id': rid,
                        'op_id': op_id,
                        'workspace_id': ws_id,
                        'slot': slot,
                        'epoch': start_epoch,
                        'started_at': started_ts,
                        'media_started_at': started_ts,
                    }
                    abort_start = False

            if abort_start:
                try:
                    self._sandbox_provider.finalize_recording(rid)  # type: ignore[union-attr]
                except Exception:
                    store.mark_recording_unknown(
                        session_id=session_id,
                        recording_id=rid,
                        reason='abort-start-finalize-failed',
                    )
                    return
                _compensate_remote_delete(rid)
                try:
                    store.mark_recording_state(recording_id=rid, session_id=session_id, state='deleted', stop_reason='aborted-before-attach')
                except Exception:
                    pass
                return

            clk_lease = self._lifecycle.try_acquire_background_lease(interruptible=True)
            if clk_lease is not None:
                def _anchor_clock() -> None:
                    try:
                        for _ in range(5):
                            if self._lifecycle.stop_event.wait(0.8):
                                return
                            with self._active_recordings_lock:
                                cur = self._active_recordings.get(key)
                                if (
                                    not cur
                                    or cur.get('recording_id') != rid
                                    or self._recording_epochs.get(key, 0) != start_epoch
                                ):
                                    return
                            try:
                                t0 = time.time()
                                clk = self._sandbox_provider.sample_recording_clock(rid)  # type: ignore[union-attr]
                                t1 = time.time()
                                if str(clk.get('state') or '') == 'recording' and int(clk.get('media_time_ms') or 0) > 0:
                                    anchor_ts = ((t0 + t1) / 2.0) - (int(clk['media_time_ms']) / 1000.0)
                                    with self._active_recordings_lock:
                                        cur = self._active_recordings.get(key)
                                        if (
                                            not cur
                                            or cur.get('recording_id') != rid
                                            or self._recording_epochs.get(key, 0) != start_epoch
                                        ):
                                            return
                                        cur['media_started_at'] = anchor_ts
                                    store.update_recording_clock(
                                        recording_id=rid,
                                        session_id=session_id,
                                        media_started_at=anchor_ts,
                                    )
                                    return
                            except Exception:
                                return
                    finally:
                        clk_lease.release()

                clk_thread = threading.Thread(target=_anchor_clock, name=f'vrn-rec-clk-{rid[:8]}', daemon=True)
                try:
                    clk_thread.start()
                except BaseException:
                    clk_lease.release()
                    raise
        except SandboxBoundaryError as exc:
            with self._active_recordings_lock:
                cur = self._active_recordings.get(key)
                if cur and cur.get('op_id') == op_id:
                    self._active_recordings.pop(key, None)
            if 400 <= int(exc.status_code) < 500 and int(exc.status_code) not in (408, 409, 429):
                # Definitive client rejection before remote start -> mark failed
                try:
                    store.mark_recording_state(
                        recording_id=rid or f'pending:{op_id}',
                        session_id=session_id,
                        state='failed',
                        stop_reason=exc.error_code,
                    )
                except Exception:
                    pass
            else:
                # Timeout / 5xx / 408 / 409 / 429 -> conservatively mark UNKNOWN (blocks takeover until reconciled!)
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    recording_id=rid,
                    reason=f'start-recording-ambiguous:{exc.error_code}',
                )
        except Exception as exc:
            with self._active_recordings_lock:
                cur = self._active_recordings.get(key)
                if cur and cur.get('op_id') == op_id:
                    self._active_recordings.pop(key, None)
            # Transport timeout / socket error -> NEVER drop; persist UNKNOWN to block takeover!
            store.mark_recording_unknown(
                session_id=session_id,
                op_id=op_id,
                recording_id=rid,
                reason=f'start-recording-timeout-or-error:{type(exc).__name__}',
            )

    def _spawn_recording_archive_worker(
        self,
        *,
        tenant_id: str,
        session_id: str,
        recording_id: str,
        media_started_at: float,
        reason: str,
        already_finalized: bool,
    ) -> None:
        """Archive a recording on a tracked background thread and delete remote buffer only after durable commit."""
        key = (tenant_id, session_id)
        store = self._get_computer_store(tenant_id)
        with self._active_recordings_lock:
            self._recording_finalizing_keys.add(key)
            self._recording_finalizing_rids[key] = recording_id
            # Prune finished archive threads
            self._recording_archive_threads = [t for t in self._recording_archive_threads if t.is_alive()]

        def _archive_worker() -> None:
            abs_path: Optional[str] = None
            committed_or_terminal = False
            with self._recording_archive_sem:
                try:
                    if not already_finalized:
                        self._sandbox_provider.finalize_recording(recording_id)  # type: ignore[attr-defined]
                    rec_info: Dict[str, Any] = {}
                    deadline = time.monotonic() + 30.0
                    final_state = ''
                    while time.monotonic() < deadline:
                        rec_info = self._sandbox_provider.get_recording(recording_id)  # type: ignore[attr-defined]
                        final_state = str(rec_info.get('state') or '')
                        if final_state in ('ready', 'failed', 'deleted'):
                            break
                        time.sleep(0.4)
                    if final_state not in ('ready', 'failed', 'deleted'):
                        # Polling timed out: do NOT delete remote buffer so it can still be reconciled
                        store.mark_recording_state(
                            recording_id=recording_id,
                            session_id=session_id,
                            state='failed',
                            stop_reason='finalize-poll-timeout',
                        )
                        return
                    if final_state != 'ready' or not rec_info.get('playable'):
                        store.mark_recording_state(
                            recording_id=recording_id,
                            session_id=session_id,
                            state='failed',
                            stop_reason=str(rec_info.get('stop_reason') or reason),
                        )
                        committed_or_terminal = True
                        return
                    media = rec_info.get('media') if isinstance(rec_info.get('media'), dict) else {}
                    expected_size = int(media.get('size_bytes') or 0) or None
                    expected_sha = str(media.get('sha256') or '').strip() or None
                    if hasattr(store, 'archive_recording_stream'):
                        import tempfile
                        fd, staging_path = tempfile.mkstemp(prefix='veronica_rec_', suffix='.webm')
                        os.close(fd)
                        abs_path = staging_path
                        dl = self._sandbox_provider.download_recording_video_to_file(  # type: ignore[attr-defined]
                            recording_id,
                            abs_path,
                            expected_size_bytes=expected_size,
                            expected_sha256=expected_sha,
                        )
                        size_bytes = int(dl.get('size_bytes') or 0)
                        if size_bytes <= 0:
                            raise SandboxBoundaryError(502, 'sandbox-recording-empty')

                        def _iter_staged_chunks(path_str: str) -> Iterator[bytes]:
                            with open(path_str, 'rb') as fp:
                                while True:
                                    blk = fp.read(256 * 1024)
                                    if not blk:
                                        break
                                    yield blk

                        archived = store.archive_recording_stream(  # type: ignore[attr-defined]
                            recording_id=recording_id,
                            session_id=session_id,
                            chunks=_iter_staged_chunks(abs_path),
                        )
                        try:
                            os.unlink(abs_path)
                        except OSError:
                            pass
                        abs_path = None
                        saved = store.mark_recording_ready(
                            recording_id=recording_id,
                            session_id=session_id,
                            rel_path=str(archived.get('storage_object_key') or ''),
                            storage_object_key=str(archived.get('storage_object_key') or ''),
                            mime_type='video/webm',
                            codec=str(media.get('codec') or 'vp8'),
                            width=int(media.get('width') or 0),
                            height=int(media.get('height') or 0),
                            duration_ms=int(media.get('duration_ms') or 0),
                            size_bytes=int(archived.get('size_bytes') or size_bytes),
                            sha256=str(archived.get('sha256') or dl.get('sha256') or ''),
                            etag=str(archived.get('etag') or dl.get('etag') or ''),
                            complete=bool(rec_info.get('complete', True)),
                            stop_reason=str(rec_info.get('stop_reason') or reason),
                            ended_at=time.time(),
                            media_started_at=media_started_at,
                        )
                        committed_or_terminal = True
                        _ = saved
                    else:
                        rel_path, abs_path = store.allocate_recording_file(session_id, recording_id)
                        dl = self._sandbox_provider.download_recording_video_to_file(  # type: ignore[attr-defined]
                            recording_id,
                            abs_path,
                            expected_size_bytes=expected_size,
                            expected_sha256=expected_sha,
                        )
                        size_bytes = int(dl.get('size_bytes') or 0)
                        if size_bytes <= 0:
                            raise SandboxBoundaryError(502, 'sandbox-recording-empty')
                        saved = store.mark_recording_ready(
                            recording_id=recording_id,
                            session_id=session_id,
                            rel_path=rel_path,
                            mime_type='video/webm',
                            codec=str(media.get('codec') or 'vp8'),
                            width=int(media.get('width') or 0),
                            height=int(media.get('height') or 0),
                            duration_ms=int(media.get('duration_ms') or 0),
                            size_bytes=size_bytes,
                            sha256=str(dl.get('sha256') or ''),
                            etag=str(dl.get('etag') or ''),
                            complete=bool(rec_info.get('complete', True)),
                            stop_reason=str(rec_info.get('stop_reason') or reason),
                            ended_at=time.time(),
                            media_started_at=media_started_at,
                        )
                        abs_path = None
                        committed_or_terminal = True
                        _ = saved
                except Exception as exc:
                    if abs_path:
                        try:
                            if os.path.exists(abs_path):
                                os.unlink(abs_path)
                        except OSError as unlink_exc:
                            try:
                                store.record_erasure_job(
                                    session_id=session_id,
                                    workspace_id=derive_sandbox_workspace_id(tenant_id, session_id),
                                    pending_refs=[{'kind': 'local_asset', 'id': abs_path}],
                                    last_error=f'recording-unlink-failed:{unlink_exc}',
                                )
                            except Exception:
                                pass
                    try:
                        store.mark_recording_state(
                            recording_id=recording_id,
                            session_id=session_id,
                            state='failed',
                            stop_reason=str(exc)[:120],
                        )
                    except Exception:
                        pass
                finally:
                    if committed_or_terminal:
                        try:
                            self._sandbox_provider.delete_recording(recording_id)  # type: ignore[attr-defined]
                        except Exception:
                            pass
                    with self._active_recordings_lock:
                        self._recording_finalizing_keys.discard(key)
                        if self._recording_finalizing_rids.get(key) == recording_id:
                            self._recording_finalizing_rids.pop(key, None)

        arch_lease = self._lifecycle.try_acquire_background_lease(interruptible=False)
        if arch_lease is None:
            with self._active_recordings_lock:
                self._recording_finalizing_keys.discard(key)
                if self._recording_finalizing_rids.get(key) == recording_id:
                    self._recording_finalizing_rids.pop(key, None)
            return

        def _archive_worker_entry() -> None:
            try:
                _archive_worker()
            finally:
                arch_lease.release()

        worker = threading.Thread(target=_archive_worker_entry, name=f'vrn-rec-arch-{recording_id[:8]}', daemon=True)
        with self._active_recordings_lock:
            self._recording_archive_threads.append(worker)
        try:
            worker.start()
        except BaseException:
            with self._active_recordings_lock:
                self._recording_finalizing_keys.discard(key)
                if self._recording_finalizing_rids.get(key) == recording_id:
                    self._recording_finalizing_rids.pop(key, None)
            arch_lease.release()
            raise

    def _verify_remote_recording_stopped_conservatively(
        self,
        *,
        store: Any,
        session_id: str,
        workspace_id: str,
        rec_row: Mapping[str, Any],
    ) -> Tuple[bool, str, str]:
        """Conservatively reconcile a single unresolved/unknown recording row (P0-03/P0-06).

        Returns `(proven_stopped, final_recording_id, detail_reason)`.
        NEVER trusts missing-RID early return, arbitrary/malformed dict, or HTTP 404 as proof of stop!
        """
        raw_rid = str(rec_row.get('recording_id') or '').strip()
        op_id = str(rec_row.get('op_id') or '').strip()
        idem_key = str(rec_row.get('idempotency_key') or '').strip()
        slot = str(rec_row.get('slot') or '').strip()
        is_pending = (not raw_rid) or raw_rid.startswith('pending:')

        def _is_valid_terminal_rec_doc(doc: Any, expected_rid: str) -> bool:
            if not isinstance(doc, dict):
                return False
            if str(doc.get('recording_id') or '').strip() != expected_rid:
                return False
            st = str(doc.get('state') or '').strip()
            return st in ('ready', 'failed', 'deleted')

        resolved_rid = '' if is_pending else raw_rid

        # Case 1: Missing recording_id (start timed out before response!) -> MUST reconcile via list_workspace_recordings
        if not resolved_rid:
            list_fn = getattr(self._sandbox_provider, 'list_workspace_recordings', None)
            if not callable(list_fn):
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason='list-workspace-recordings-unsupported',
                )
                return False, raw_rid, 'list-workspace-recordings-unsupported'
            try:
                listing = list_fn(workspace_id, limit=100)
            except Exception as exc:
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason=f'list-recordings-failed:{type(exc).__name__}',
                )
                return False, raw_rid, f'list-recordings-failed:{type(exc).__name__}'
            if not isinstance(listing, dict):
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason='list-recordings-malformed-payload',
                )
                return False, raw_rid, 'list-recordings-malformed-payload'
            items = listing.get('recordings')
            if items is None:
                items = listing.get('items')
            if not isinstance(items, list):
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason='list-recordings-missing-list',
                )
                return False, raw_rid, 'list-recordings-missing-list'

            matched_item: Optional[Dict[str, Any]] = None
            any_active_on_slot = False
            all_echo_idem = True
            for it in items:
                if not isinstance(it, dict):
                    all_echo_idem = False
                    continue
                it_idem = str(it.get('idempotency_key') or '').strip()
                if not it_idem:
                    all_echo_idem = False
                if idem_key and it_idem == idem_key and str(it.get('recording_id') or '').strip():
                    matched_item = it
                    break
                it_state = str(it.get('state') or '').strip()
                it_slot = str(it.get('slot') or '').strip()
                if it_state in ('starting', 'recording', 'finalizing') and (not slot or not it_slot or it_slot == slot):
                    any_active_on_slot = True

            if matched_item is not None:
                resolved_rid = str(matched_item['recording_id']).strip()
                if hasattr(store, 'adopt_unknown_recording_id'):
                    store.adopt_unknown_recording_id(
                        session_id=session_id,
                        op_id=op_id,
                        recording_id=resolved_rid,
                        new_state='finalizing',
                    )
            else:
                # Only prove non-creation if listing explicitly declares idempotency_key echo support
                # (e.g. `idempotency_key_echoed: True` or every item carries idempotency_key and none active)
                # AND no active recording exists AND listing is not truncated (`has_more` is False)!
                truncated = bool(listing.get('has_more') or listing.get('next_cursor'))
                idem_echo_proven = bool(listing.get('idempotency_key_echoed') is True) or (bool(items) and all_echo_idem)
                if not truncated and not any_active_on_slot and idem_echo_proven:
                    store.mark_recording_state(
                        recording_id=raw_rid,
                        session_id=session_id,
                        state='failed',
                        stop_reason='reconciled-not-created',
                    )
                    return True, raw_rid, 'reconciled-not-created'
                store.mark_recording_unknown(
                    session_id=session_id,
                    op_id=op_id,
                    reason='missing-rid-cannot-prove-stopped',
                )
                return False, raw_rid, 'missing-rid-cannot-prove-stopped'

        # Case 2: Concrete recording_id is known -> finalize (if needed) and verify via get_recording!
        try:
            self._sandbox_provider.finalize_recording(resolved_rid)  # type: ignore[attr-defined]
        except SandboxBoundaryError as exc:
            # NEVER treat 404 or timeout from finalize_recording alone as proof of stopped!
            if exc.status_code not in (409,):
                store.mark_recording_unknown(
                    session_id=session_id,
                    recording_id=resolved_rid,
                    reason=f'finalize-failed:{exc.error_code}',
                )
                return False, resolved_rid, f'finalize-failed:{exc.error_code}'
        except Exception as exc:
            store.mark_recording_unknown(
                session_id=session_id,
                recording_id=resolved_rid,
                reason=f'finalize-error:{type(exc).__name__}',
            )
            return False, resolved_rid, f'finalize-error:{type(exc).__name__}'

        # Positive proof via get_recording (must return valid dict with matching recording_id and terminal state)
        try:
            rec_info = self._sandbox_provider.get_recording(resolved_rid)  # type: ignore[attr-defined]
        except Exception as exc:
            store.mark_recording_unknown(
                session_id=session_id,
                recording_id=resolved_rid,
                reason=f'get-recording-failed:{type(exc).__name__}',
            )
            return False, resolved_rid, f'get-recording-failed:{type(exc).__name__}'

        if _is_valid_terminal_rec_doc(rec_info, resolved_rid):
            final_st = str(rec_info['state'])
            store.mark_recording_state(
                recording_id=resolved_rid,
                session_id=session_id,
                state='finalizing' if final_st == 'ready' else final_st,
                stop_reason='reconciled-stopped',
            )
            return True, resolved_rid, final_st

        store.mark_recording_unknown(
            session_id=session_id,
            recording_id=resolved_rid,
            reason='get-recording-not-terminal-or-malformed',
        )
        return False, resolved_rid, 'get-recording-not-terminal-or-malformed'

    def _stop_recording_for_control_takeover(
        self,
        tenant_id: str,
        session_id: str,
        *,
        principal_id: str = 'human',
        reason: str = 'human_control_takeover',
        keep_takeover_intent: bool = False,
    ) -> None:
        """Persist takeover intent and conservatively reconcile ALL unresolved recordings BEFORE human control (P0-03/P0-06)."""
        key = (tenant_id, session_id)
        ws_id = derive_sandbox_workspace_id(tenant_id, session_id)
        store = self._get_computer_store(tenant_id)

        # 1. Persist takeover intent FIRST so NO replica can start a new recording while takeover runs!
        new_rec_epoch = store.set_takeover_intent(
            session_id,
            principal_id=principal_id,
            workspace_id=ws_id,
            active=True,
        )
        try:
            with self._active_recordings_lock:
                self._recording_epochs[key] = max(self._recording_epochs.get(key, 0) + 1, new_rec_epoch)
                active = self._active_recordings.pop(key, None)
                inflight_fin_rid = self._recording_finalizing_rids.get(key)

            # 2. Collect ALL unresolved recordings from persistent store + in-memory state
            unresolved = list(store.list_unresolved_recordings(session_id))
            seen_rids = {str(r.get('recording_id') or '') for r in unresolved}
            if active and active.get('recording_id') and str(active['recording_id']) not in seen_rids:
                unresolved.append(active)
                seen_rids.add(str(active['recording_id']))
            if inflight_fin_rid and inflight_fin_rid not in seen_rids:
                unresolved.append({'recording_id': inflight_fin_rid, 'state': 'finalizing'})

            # 3. Conservatively reconcile every unresolved recording; ANY unproven/UNKNOWN blocks takeover!
            for rec_row in unresolved:
                proven_stopped, resolved_rid, detail = self._verify_remote_recording_stopped_conservatively(
                    store=store,
                    session_id=session_id,
                    workspace_id=ws_id,
                    rec_row=rec_row,
                )
                if not proven_stopped:
                    raise PermissionError(f'computer-recording-stop-failed:computer-recording-unknown-blocks-takeover:{detail}')
                if resolved_rid and not resolved_rid.startswith('pending:') and detail == 'ready':
                    media_started_at = float(rec_row.get('media_started_at') or rec_row.get('started_at') or time.time())
                    self._spawn_recording_archive_worker(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        recording_id=resolved_rid,
                        media_started_at=media_started_at,
                        reason=reason,
                        already_finalized=True,
                    )
        finally:
            if not keep_takeover_intent:
                try:
                    store.set_takeover_intent(session_id, principal_id=principal_id, workspace_id=ws_id, active=False)
                except Exception:
                    pass

    def _finalize_session_recording_async(
        self,
        tenant_id: str,
        session_id: str,
        *,
        reason: str = 'turn_completed',
    ) -> None:
        """Atomically transition ACTIVE -> FINALIZING inside lock, then archive WebM on background worker (P0-06)."""
        key = (tenant_id, session_id)
        with self._active_recordings_lock:
            active = self._active_recordings.pop(key, None)
            if active and active.get('starting') and not active.get('recording_id'):
                self._recording_epochs[key] = self._recording_epochs.get(key, 0) + 1
                return
            if not active or not active.get('recording_id'):
                return
            rid = str(active['recording_id'])
            # P0-06: Register finalizing state atomically BEFORE releasing `_active_recordings_lock`!
            self._recording_finalizing_keys.add(key)
            self._recording_finalizing_rids[key] = rid
        media_started_at = float(active.get('media_started_at') or active.get('started_at') or time.time())
        store = self._get_computer_store(tenant_id)
        try:
            store.mark_recording_state(recording_id=rid, session_id=session_id, state='finalizing')
        except Exception:
            pass
        self._spawn_recording_archive_worker(
            tenant_id=tenant_id,
            session_id=session_id,
            recording_id=rid,
            media_started_at=media_started_at,
            reason=reason,
            already_finalized=False,
        )

    def get_session_computer_replay(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        store = self._get_computer_store(t_tenant)
        recordings = store.list_recordings(sid)
        events: List[Dict[str, Any]] = []
        cursor_seq = 0
        for _ in range(10):  # Up to 5,000 events across pages so long sessions never drop chapters/gaps
            page = store.list_timeline(session_id=sid, after_seq=cursor_seq, limit=500)
            batch = page.get('events') if isinstance(page, dict) else []
            if not isinstance(batch, list) or not batch:
                break
            events.extend(batch)
            if not page.get('has_more'):
                break
            last_seq = int(batch[-1].get('seq') or 0) if isinstance(batch[-1], dict) else 0
            if last_seq <= cursor_seq:
                break
            cursor_seq = last_seq
        manifest = build_replay_manifest(sid, recordings, events)
        return {
            'tenant_id': t_tenant,
            **manifest,
            'maturity': _honest_maturity(),
        }

    def resolve_session_computer_recording_video(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        recording_id: str,
    ) -> Tuple[str, Dict[str, Any]]:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        rid = validate_sandbox_segment(recording_id, 'computer-invalid-recording-id')
        store = self._get_computer_store(t_tenant)
        return store.resolve_recording_file(sid, rid)

    def head_session_computer_recording_video(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        recording_id: str,
    ) -> Tuple[int, Dict[str, Any], Optional[str]]:
        """Return `(total_size, meta, local_abs_path_or_none)` supporting both shared `RecordingBlobStorePort` & local files."""
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        rid = validate_sandbox_segment(recording_id, 'computer-invalid-recording-id')
        store = self._get_computer_store(t_tenant)
        if hasattr(store, 'head_recording_blob'):
            head, meta = store.head_recording_blob(sid, rid)  # type: ignore[attr-defined]
            merged = {**meta, **head}
            return int(head.get('size_bytes') or meta.get('size_bytes') or 0), merged, None
        abs_path, meta = store.resolve_recording_file(sid, rid)
        return int(os.stat(abs_path).st_size), meta, abs_path

    def open_session_computer_recording_video_range(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        recording_id: str,
        *,
        start: int,
        end: int,
        local_abs_path: Optional[str] = None,
    ) -> Iterator[bytes]:
        if local_abs_path is not None:
            return stream_file_range(local_abs_path, start, end)
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id, caller_principal_id, target_tenant_id, session_id, is_write=False
        )
        rid = validate_sandbox_segment(recording_id, 'computer-invalid-recording-id')
        store = self._get_computer_store(t_tenant)
        stream, _meta = store.open_recording_range(sid, rid, start=start, end=end)  # type: ignore[attr-defined]
        return stream

    def capture_session_computer_frame(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=('sandbox:use', 'sandbox:observe'),
            required_profiles=('workspace', 'observation'),
        )
        # Strict single-provider routing — reject legacy frame capture on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'neutral sandbox connection does not support legacy frame capture')
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support frame capture')
        body = payload if isinstance(payload, dict) else {}
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        store = self._get_computer_store(t_tenant)

        allow_during_takeover = body.get('allow_during_takeover', False)
        if type(allow_during_takeover) is not bool:
            raise ValueError('computer-frame-invalid-allow-during-takeover')
        if store.get_active_control_lease(sid) is not None and not allow_during_takeover:
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'captured': False,
                'paused_for_human_control': True,
                'maturity': _honest_maturity(),
            }

        raw_slot = body.get('slot')
        if isinstance(raw_slot, str) and raw_slot.strip():
            slot = validate_sandbox_capability(raw_slot)
        else:
            ws = self._sandbox_provider.inspect_workspace(ws_id)
            slots = ws.get('slots') if isinstance(ws, dict) else None
            slot_names: List[str] = []
            if isinstance(slots, dict):
                slot_names = [
                    str(k)
                    for k, v in slots.items()
                    if isinstance(v, Mapping) and v.get('state') == 'ready'
                ]
            elif isinstance(slots, list):
                for s_item in slots:
                    if (
                        isinstance(s_item, dict)
                        and s_item.get('capability')
                        and s_item.get('state') == 'ready'
                    ):
                        slot_names.append(str(s_item['capability']))
            slot = next((s for s in ('full', 'browser', 'desktop') if s in slot_names), '')
            if not slot:
                raise SandboxBoundaryError(422, 'sandbox-no-graphical-slot', 'no graphical slot attached for frame capture')

        max_width = body.get('max_width', 1280)
        fmt = str(body.get('format') or 'png')
        surface = str(body.get('surface') or 'auto')
        target_id = body.get('target_id') if isinstance(body.get('target_id'), str) else None
        if_none_match = body.get('if_none_match') if isinstance(body.get('if_none_match'), str) else None
        record = body.get('record', True)
        if type(record) is not bool:
            raise ValueError('computer-frame-invalid-record-flag')

        frame = self._sandbox_provider.capture_slot_frame(
            ws_id,
            slot,
            expected_generation=body.get('expected_generation'),
            expected_slot_generation=body.get('expected_slot_generation'),
            max_width=max_width,
            fmt=fmt,
            surface=surface,
            target_id=target_id,
            if_none_match=if_none_match,
        )
        if frame.get('not_modified'):
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'slot': slot,
                'captured': False,
                'not_modified': True,
                'etag': frame.get('etag', ''),
                'maturity': _honest_maturity(),
            }

        asset = store.save_frame_asset(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=ws_id,
            data_bytes=frame['data_bytes'],
            content_type=frame['content_type'],
            slot=slot,
            surface=str(frame.get('surface') or ''),
            width=int(frame.get('width') or 0),
            height=int(frame.get('height') or 0),
            frame_seq=int(frame.get('frame_seq') or 0),
        )
        ev = None
        if record:
            ev = store.append_event(
                session_id=sid,
                principal_id=caller_principal_id,
                workspace_id=ws_id,
                kind='frame.captured',
                actor='human',
                summary=f'Captured frame ({slot})',
                payload={
                    'slot': slot,
                    'surface': asset['surface'],
                    'width': asset['width'],
                    'height': asset['height'],
                    'frame_seq': asset['frame_seq'],
                },
                asset_id=asset['asset_id'],
            )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'slot': slot,
            'captured': True,
            'not_modified': False,
            'etag': frame.get('etag', ''),
            'asset': asset,
            'event': ev,
            'maturity': _honest_maturity(),
        }

    def issue_session_computer_connection(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: dict,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
        )
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support live connections')
        if not isinstance(payload, dict):
            raise ValueError('computer-connection-payload-must-be-object')
        slot = validate_sandbox_capability(str(payload.get('slot') or 'coding'))
        protocol_profile = validate_live_protocol_profile(str(payload.get('protocol_profile') or 'product-terminal.v1'))
        access_mode = validate_sandbox_access_mode(payload.get('access_mode')) or 'view'
        raw_takeover = payload.get('takeover', False)
        if type(raw_takeover) is not bool:
            raise ValueError('computer-connection-invalid-takeover')
        takeover = raw_takeover
        if self._effective_tenant_rbac(t_tenant) is not None:
            self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:use')
            self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:observe')
            if access_mode == 'control' or takeover:
                self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:takeover')
        eff_live = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        if eff_live.enforced:
            if not eff_live.allows_sandbox_profile('workspace'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:workspace')
            if not eff_live.allows_sandbox_profile('observation'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:observation')
            if (access_mode == 'control' or takeover) and not eff_live.allows_sandbox_profile('takeover'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:takeover')
        self._require_sandbox_capability_entitlement(
            eff_live,
            slot,
            tenant_id=t_tenant,
            access_mode=('control' if (access_mode == 'control' or takeover) else access_mode),
            operation_kind='observation',
        )
        # Strict single-provider routing: reject legacy live connections on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-observation-unsupported', 'neutral sandbox connection does not support legacy live computer connections'
            )
        auto_attach = payload.get('auto_attach', True)
        if type(auto_attach) is not bool:
            raise ValueError('computer-connection-invalid-auto-attach')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        store = self._get_computer_store(t_tenant)

        req_cl_id_raw = payload.get('control_lease_id')
        req_cl_id: Optional[str] = None
        if req_cl_id_raw is not None:
            if not isinstance(req_cl_id_raw, str) or not req_cl_id_raw.strip():
                raise ValueError('sandbox-invalid-control-lease-id')
            req_cl_id = validate_sandbox_segment(req_cl_id_raw.strip(), 'sandbox-invalid-control-lease-id')
            existing_cl = store.get_lease(req_cl_id)
            if (
                existing_cl is None
                or existing_cl.get('tenant_id') != t_tenant
                or existing_cl.get('session_id') != sid
                or existing_cl.get('principal_id') != caller_principal_id
                or existing_cl.get('lease_kind') != 'control_lease'
                or existing_cl.get('status') != 'active'
                or existing_cl.get('slot') != slot
                or (float(existing_cl.get('expires_at') or 0.0) > 0 and float(existing_cl.get('expires_at') or 0.0) <= time.time())
            ):
                raise PermissionError('computer-control-lease-not-owned-by-session')

        with self._session_control_lock(t_tenant, sid):
            takeover_held = False
            try:
                if access_mode == 'control':
                    if req_cl_id is None and not takeover:
                        active_cl = store.get_active_control_lease(sid)
                        if active_cl is not None and active_cl.get('principal_id') != caller_principal_id:
                            raise PermissionError('computer-control-lease-held-by-another-principal')
                    # Privacy invariant (P0-03/P0-06): keep persistent takeover intent active until control_lease is persisted!
                    self._stop_recording_for_control_takeover(
                        t_tenant, sid, principal_id=caller_principal_id, reason='human_control_connection', keep_takeover_intent=True
                    )
                    takeover_held = True
                if auto_attach:
                    self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
                with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='live_connection', ttl_seconds=60.0) as fg_lease:
                    try:
                        conn = self._sandbox_provider.issue_live_connection(
                            ws_id,
                            slot,
                            protocol_profile=protocol_profile,
                            access_mode=access_mode,
                            expected_generation=payload.get('expected_generation'),
                            expected_slot_generation=payload.get('expected_slot_generation'),
                            expires_in_seconds=payload.get('expires_in_seconds'),
                            control_lease_id=req_cl_id,
                            control_lease_ttl_seconds=payload.get('control_lease_ttl_seconds'),
                            takeover=takeover,
                        )
                        self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
                    except SandboxBoundaryError as exc:
                        if exc.status_code == 404 and auto_attach:
                            status_404 = self._handle_bound_workspace_404(
                                t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                                confirm_missing=True, principal_id=caller_principal_id,
                            )
                            if status_404 == 'workspace_alive':
                                raise
                            if status_404 != 'hydrated':
                                # NEVER inject `coding` on observable-only non-exec slots (`browser`/`desktop`)!
                                if slot == 'full' or slot in NON_EXEC_SANDBOX_SLOTS or (eff_live.enforced and not eff_live.allows_sandbox_profile('exec')):
                                    init_caps = [slot]
                                else:
                                    init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), slot]))
                                self._provision_composable_workspace_idempotent(
                                    t_tenant, sid, init_caps, principal_id=caller_principal_id
                                )
                                fg_lease.ensure_acquired()
                            conn = self._sandbox_provider.issue_live_connection(
                                ws_id,
                                slot,
                                protocol_profile=protocol_profile,
                                access_mode=access_mode,
                                expires_in_seconds=payload.get('expires_in_seconds'),
                                control_lease_id=req_cl_id,
                                control_lease_ttl_seconds=payload.get('control_lease_ttl_seconds'),
                                takeover=takeover,
                            )
                        else:
                            raise

                conn_id = str(conn.get('connection_id') or '').strip()
                conn_agent_gid = self._get_session_active_grant_id(caller_tenant_id, caller_principal_id, t_tenant, sid)
                conn_auth_gen = store.get_session_auth_generation(sid)
                if conn_id:
                    # Ticket expires_at only bounds single-use redemption; keep the active
                    # stream connection tracked (expires_at=0.0) until revoked or erased.
                    store.upsert_lease(
                        lease_id=conn_id,
                        session_id=sid,
                        principal_id=caller_principal_id,
                        workspace_id=ws_id,
                        lease_kind='connection',
                        slot=slot,
                        access_mode=access_mode,
                        expires_at=0.0,
                        control_fence=int(conn.get('control_fence') or 0),
                        agent_grant_id=conn_agent_gid,
                        auth_generation=conn_auth_gen,
                    )
                cl_id = str(conn.get('control_lease_id') or '').strip()
                if cl_id and access_mode == 'control':
                    cl_exp = self._parse_sandbox_grant_expiry({'expires_at': conn.get('control_lease_expires_at')}) or (time.time() + 30.0)
                    store.upsert_lease(
                        lease_id=cl_id,
                        session_id=sid,
                        principal_id=caller_principal_id,
                        workspace_id=ws_id,
                        lease_kind='control_lease',
                        slot=slot,
                        access_mode='control',
                        expires_at=cl_exp,
                        control_fence=int(conn.get('control_fence') or 0),
                        agent_grant_id=conn_agent_gid,
                        auth_generation=conn_auth_gen,
                    )
            finally:
                if takeover_held:
                    try:
                        store.set_takeover_intent(sid, principal_id=caller_principal_id, workspace_id=ws_id, active=False)
                    except Exception:
                        pass
        store.append_event(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=ws_id,
            kind='connection.opened',
            actor='human',
            summary=f'Opened live {protocol_profile} ({access_mode}) on {slot}',
            payload={
                'connection_id': conn_id,
                'slot': slot,
                'protocol_profile': protocol_profile,
                'access_mode': access_mode,
                'control_lease_id': cl_id or None,
            },
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'slot': slot,
            'connection': conn,
            'maturity': _honest_maturity(),
        }

    def update_session_computer_connection_mode(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        connection_id: str,
        payload: dict,
    ) -> dict:
        if not isinstance(payload, dict):
            raise ValueError('computer-connection-mode-payload-must-be-object')
        access_mode = validate_sandbox_access_mode(payload.get('access_mode'))
        if access_mode is None:
            raise ValueError('sandbox-invalid-access-mode')
        raw_takeover = payload.get('takeover', False)
        if type(raw_takeover) is not bool:
            raise ValueError('computer-connection-invalid-takeover')
        if access_mode == 'view' and raw_takeover:
            raise ValueError('computer-connection-takeover-requires-control-mode')
        raw_release = payload.get('release_lease', False)
        if type(raw_release) is not bool:
            raise ValueError('computer-connection-invalid-release-lease')
        mode_perms = (
            ('sandbox:use', 'sandbox:observe', 'sandbox:takeover')
            if (access_mode == 'control' or raw_takeover)
            else ('sandbox:use', 'sandbox:observe')
        )
        mode_profiles = (
            ('workspace', 'observation', 'takeover')
            if (access_mode == 'control' or raw_takeover)
            else ('workspace', 'observation')
        )
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=(access_mode == 'control'),
            sandbox_permissions=mode_perms,
            required_profiles=mode_profiles,
        )
        # Strict single-provider routing — reject legacy mode transition on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-observation-unsupported', 'neutral sandbox connection does not support legacy live mode transitions'
            )
        if not isinstance(self._sandbox_provider, SandboxLiveModeUpdatePort):
            raise SandboxBoundaryError(
                501,
                'sandbox-observation-unsupported',
                'sandbox provider does not support live connection mode transitions',
            )
        cid = validate_sandbox_segment(connection_id, 'sandbox-invalid-connection-id')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        store = self._get_computer_store(t_tenant)

        req_cl_id_raw = payload.get('control_lease_id')
        req_cl_id: Optional[str] = None
        if req_cl_id_raw is not None:
            if not isinstance(req_cl_id_raw, str) or not req_cl_id_raw.strip():
                raise ValueError('sandbox-invalid-control-lease-id')
            req_cl_id = validate_sandbox_segment(req_cl_id_raw.strip(), 'sandbox-invalid-control-lease-id')

        ttl_seconds = payload.get('control_lease_ttl_seconds')
        if ttl_seconds is not None:
            if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not (5 <= ttl_seconds <= 120):
                raise ValueError('sandbox-invalid-control-lease-ttl')

        with self._session_control_lock(t_tenant, sid):
            conn_lease = store.get_lease(cid)
            if (
                conn_lease is None
                or conn_lease.get('tenant_id') != t_tenant
                or conn_lease.get('session_id') != sid
                or conn_lease.get('lease_kind') != 'connection'
                or conn_lease.get('principal_id') != caller_principal_id
                or conn_lease.get('status') == 'revoked'
            ):
                raise PermissionError('computer-connection-not-owned-by-session')
            conn_slot = str(conn_lease.get('slot') or 'coding')

            if req_cl_id is not None:
                existing_cl = store.get_lease(req_cl_id)
                if (
                    existing_cl is None
                    or existing_cl.get('tenant_id') != t_tenant
                    or existing_cl.get('session_id') != sid
                    or existing_cl.get('principal_id') != caller_principal_id
                    or existing_cl.get('lease_kind') != 'control_lease'
                    or existing_cl.get('status') != 'active'
                    or existing_cl.get('slot') != conn_slot
                    or (float(existing_cl.get('expires_at') or 0.0) > 0 and float(existing_cl.get('expires_at') or 0.0) <= time.time())
                ):
                    raise PermissionError('computer-control-lease-not-owned-by-session')

            takeover_held = False
            try:
                if access_mode == 'control':
                    if req_cl_id is None and not raw_takeover:
                        active_cl = store.get_active_control_lease(sid)
                        if active_cl is not None and active_cl.get('principal_id') != caller_principal_id:
                            raise PermissionError('computer-control-lease-held-by-another-principal')
                    # Privacy invariant (P0-03/P0-06): keep persistent takeover intent active until control_lease is persisted!
                    self._stop_recording_for_control_takeover(
                        t_tenant, sid, principal_id=caller_principal_id, reason='human_control_mode_switch', keep_takeover_intent=True
                    )
                    takeover_held = True

                effective_release = raw_release
                if access_mode == 'view' and not effective_release:
                    caller_has_slot_lease = any(
                        cl.get('principal_id') == caller_principal_id and cl.get('slot') == conn_slot
                        for cl in store.list_active_leases(sid, lease_kind='control_lease')
                    )
                    other_ctrl_conns = any(
                        c.get('lease_id') != cid
                        and c.get('principal_id') == caller_principal_id
                        and c.get('slot') == conn_slot
                        and c.get('access_mode') == 'control'
                        for c in store.list_active_leases(sid, lease_kind='connection')
                    )
                    if caller_has_slot_lease and not other_ctrl_conns:
                        effective_release = True

                mode_status = self._sandbox_provider.update_live_connection_mode(
                    cid,
                    access_mode=access_mode,
                    control_lease_id=req_cl_id,
                    control_lease_ttl_seconds=ttl_seconds,
                    takeover=raw_takeover,
                    release_lease=effective_release,
                )

                def _compensate_malformed_mode_response() -> None:
                    if access_mode != 'control':
                        return
                    try:
                        self._sandbox_provider.update_live_connection_mode(
                            cid,
                            access_mode='view',
                            release_lease=True,
                        )
                    except Exception:
                        try:
                            self._sandbox_provider.revoke_live_connection(cid)
                            store.mark_lease_status(cid, 'revoked')
                        except Exception:
                            pass

                if not isinstance(mode_status, dict):
                    _compensate_malformed_mode_response()
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-invalid-connection-mode-payload',
                        'sandbox returned non-object connection mode status',
                    )
                raw_resolved_mode = mode_status.get('access_mode')
                try:
                    resolved_mode = validate_sandbox_access_mode(raw_resolved_mode) if raw_resolved_mode is not None else None
                except ValueError as exc:
                    _compensate_malformed_mode_response()
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-invalid-connection-mode-payload',
                        'sandbox returned invalid access_mode in mode status',
                    ) from exc
                if resolved_mode != access_mode:
                    _compensate_malformed_mode_response()
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-connection-mode-mismatch',
                        f'sandbox returned access_mode={resolved_mode!r} for requested {access_mode!r}',
                    )

                raw_fence = mode_status.get('control_fence', 0)
                if isinstance(raw_fence, bool) or not isinstance(raw_fence, int) or raw_fence < 0:
                    _compensate_malformed_mode_response()
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-invalid-connection-mode-payload',
                        'sandbox returned invalid control_fence in mode status',
                    )
                fence = int(raw_fence)

                cl_id = str(mode_status.get('control_lease_id') or '').strip()
                cl_exp: float = 0.0
                if resolved_mode == 'control':
                    if not cl_id:
                        _compensate_malformed_mode_response()
                        raise SandboxBoundaryError(
                            502,
                            'sandbox-missing-control-lease',
                            'sandbox switched connection to control without returning control_lease_id',
                        )
                    try:
                        cl_id = validate_sandbox_segment(cl_id, 'sandbox-invalid-control-lease-id')
                    except ValueError as exc:
                        _compensate_malformed_mode_response()
                        raise SandboxBoundaryError(
                            502,
                            'sandbox-invalid-connection-mode-payload',
                            'sandbox returned invalid control_lease_id in mode status',
                        ) from exc
                    parsed_exp = self._parse_sandbox_grant_expiry({'expires_at': mode_status.get('control_lease_expires_at')})
                    if parsed_exp is None or parsed_exp <= time.time():
                        _compensate_malformed_mode_response()
                        raise SandboxBoundaryError(
                            502,
                            'sandbox-invalid-control-lease-expiry',
                            'sandbox returned missing, invalid, or already-expired control_lease_expires_at',
                        )
                    cl_exp = parsed_exp

                # Re-verify connection lease was not revoked concurrently before updating local state.
                latest_conn_lease = store.get_lease(cid)
                if (
                    latest_conn_lease is None
                    or latest_conn_lease.get('session_id') != sid
                    or latest_conn_lease.get('status') == 'revoked'
                ):
                    raise PermissionError('computer-connection-not-owned-by-session')

                mode_agent_gid = str(latest_conn_lease.get('agent_grant_id') or '') or self._get_session_active_grant_id(
                    caller_tenant_id, caller_principal_id, t_tenant, sid
                )
                mode_auth_gen = int(latest_conn_lease.get('auth_generation') or store.get_session_auth_generation(sid))
                store.upsert_lease(
                    lease_id=cid,
                    session_id=sid,
                    principal_id=caller_principal_id,
                    workspace_id=ws_id,
                    lease_kind='connection',
                    slot=conn_slot,
                    access_mode=resolved_mode,
                    expires_at=0.0,
                    control_fence=fence,
                    agent_grant_id=mode_agent_gid,
                    auth_generation=mode_auth_gen,
                )

                if resolved_mode == 'control':
                    store.upsert_lease(
                        lease_id=cl_id,
                        session_id=sid,
                        principal_id=caller_principal_id,
                        workspace_id=ws_id,
                        lease_kind='control_lease',
                        slot=conn_slot,
                        access_mode='control',
                        expires_at=cl_exp,
                        control_fence=fence,
                        agent_grant_id=mode_agent_gid,
                        auth_generation=mode_auth_gen,
                    )
                elif resolved_mode == 'view' and effective_release:
                    for active_cl in store.list_active_leases(sid, lease_kind='control_lease'):
                        if active_cl.get('principal_id') == caller_principal_id and active_cl.get('slot') == conn_slot:
                            store.mark_lease_status(str(active_cl['lease_id']), 'released')
            finally:
                if takeover_held:
                    try:
                        store.set_takeover_intent(sid, principal_id=caller_principal_id, workspace_id=ws_id, active=False)
                    except Exception:
                        pass

        event_kind = (
            'control.acquired'
            if resolved_mode == 'control'
            else ('control.released' if effective_release else 'connection.mode_changed')
        )
        event_summary = (
            f'Human took live control of {conn_slot}'
            if resolved_mode == 'control'
            else (
                f'Released live human control of {conn_slot}'
                if effective_release
                else f'Switched live viewer {cid} to {resolved_mode}'
            )
        )
        store.append_event(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=ws_id,
            kind=event_kind,
            actor='human',
            summary=event_summary,
            payload={
                'connection_id': cid,
                'slot': conn_slot,
                'access_mode': resolved_mode,
                'control_lease_id': cl_id or None,
                'control_fence': fence,
                'release_lease': effective_release,
            },
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'connection_id': cid,
            'mode_status': mode_status,
            'maturity': _honest_maturity(),
        }

    def revoke_session_computer_connection(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        connection_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            allow_cleanup_when_disabled=True,
        )
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support live connections')
        cid = validate_sandbox_segment(connection_id, 'sandbox-invalid-connection-id')
        store = self._get_computer_store(t_tenant)
        with self._session_control_lock(t_tenant, sid):
            lease = store.get_lease(cid)
            if (
                lease is None
                or lease.get('session_id') != sid
                or lease.get('lease_kind') != 'connection'
                or lease.get('principal_id') != caller_principal_id
            ):
                raise PermissionError('computer-connection-not-owned-by-session')
            revoked = self._sandbox_provider.revoke_live_connection(cid)
            store.mark_lease_status(cid, 'revoked')
        store.append_event(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=derive_sandbox_workspace_id(t_tenant, sid),
            kind='connection.revoked',
            actor='human',
            summary=f'Disconnected live viewer {cid}',
            payload={'connection_id': cid},
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'connection_id': cid,
            'revoke': revoked,
            'maturity': _honest_maturity(),
        }

    def acquire_session_computer_control(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=('sandbox:use', 'sandbox:observe', 'sandbox:takeover'),
            required_profiles=('workspace', 'observation', 'takeover'),
        )
        # Strict single-provider routing — reject legacy control leases on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-observation-unsupported', 'neutral sandbox connection does not support legacy control leases'
            )
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support control leases')
        body = payload if isinstance(payload, dict) else {}
        slot = validate_sandbox_capability(str(body.get('slot') or 'coding'))
        ttl_seconds = body.get('ttl_seconds', 30)
        raw_force = body.get('force', False)
        if type(raw_force) is not bool:
            raise ValueError('computer-control-invalid-force')
        force = raw_force
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        agent_gid = self._get_session_active_grant_id(caller_tenant_id, caller_principal_id, t_tenant, sid)
        store = self._get_computer_store(t_tenant)
        with self._session_control_lock(t_tenant, sid):
            auth_gen = store.get_session_auth_generation(sid)
            # Privacy invariant (P0-03/P0-06): persist takeover intent & conservatively reconcile recordings before granting lease
            try:
                self._stop_recording_for_control_takeover(
                    t_tenant, sid, principal_id=caller_principal_id, reason='human_control_takeover', keep_takeover_intent=True
                )
                lease = self._sandbox_provider.acquire_control_lease(
                    ws_id,
                    slot,
                    expected_generation=body.get('expected_generation'),
                    expected_slot_generation=body.get('expected_slot_generation'),
                    ttl_seconds=ttl_seconds,
                    force=force,
                )
                lid = str(lease.get('control_lease_id') or '').strip()
                exp_ts = self._parse_sandbox_grant_expiry(lease) or (time.time() + float(ttl_seconds))
                if lid:
                    store.upsert_lease(
                        lease_id=lid,
                        session_id=sid,
                        principal_id=caller_principal_id,
                        workspace_id=ws_id,
                        lease_kind='control_lease',
                        slot=slot,
                        access_mode='control',
                        expires_at=exp_ts,
                        control_fence=int(lease.get('control_fence') or 0),
                        agent_grant_id=agent_gid,
                        auth_generation=auth_gen,
                    )
            finally:
                try:
                    store.set_takeover_intent(sid, principal_id=caller_principal_id, workspace_id=ws_id, active=False)
                except Exception:
                    pass
        store.append_event(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=ws_id,
            kind='control.acquired',
            actor='human',
            summary=f'Human took control of {slot}',
            payload={'control_lease_id': lid, 'slot': slot, 'control_fence': int(lease.get('control_fence') or 0)},
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'slot': slot,
            'control_lease': lease,
            'maturity': _honest_maturity(),
        }

    def renew_session_computer_control(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        lease_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=('sandbox:use', 'sandbox:observe', 'sandbox:takeover'),
            required_profiles=('workspace', 'observation', 'takeover'),
        )
        # Strict single-provider routing — reject legacy control leases on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-observation-unsupported', 'neutral sandbox connection does not support legacy control leases'
            )
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support control leases')
        lid = validate_sandbox_segment(lease_id, 'sandbox-invalid-control-lease-id')
        store = self._get_computer_store(t_tenant)
        body = payload if isinstance(payload, dict) else {}
        ttl_seconds = body.get('ttl_seconds', 30)
        with self._session_control_lock(t_tenant, sid):
            existing = store.get_lease(lid)
            if (
                existing is None
                or existing.get('session_id') != sid
                or existing.get('lease_kind') != 'control_lease'
                or existing.get('principal_id') != caller_principal_id
                or existing.get('status') != 'active'
            ):
                raise PermissionError('computer-control-lease-not-owned-by-session')
            renewed = self._sandbox_provider.renew_control_lease(lid, ttl_seconds=ttl_seconds)
            exp_ts = self._parse_sandbox_grant_expiry(renewed) or (time.time() + float(ttl_seconds))
            store.upsert_lease(
                lease_id=lid,
                session_id=sid,
                principal_id=caller_principal_id,
                workspace_id=derive_sandbox_workspace_id(t_tenant, sid),
                lease_kind='control_lease',
                slot=str(existing.get('slot') or 'coding'),
                access_mode='control',
                expires_at=exp_ts,
                control_fence=int(renewed.get('control_fence') or existing.get('control_fence') or 0),
                agent_grant_id=str(existing.get('agent_grant_id') or ''),
                auth_generation=int(existing.get('auth_generation') or store.get_session_auth_generation(sid)),
            )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'control_lease_id': lid,
            'control_lease': renewed,
            'maturity': _honest_maturity(),
        }

    def release_session_computer_control(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        lease_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            allow_cleanup_when_disabled=True,
        )
        if not isinstance(self._sandbox_provider, SandboxObservationPort):
            raise SandboxBoundaryError(501, 'sandbox-observation-unsupported', 'sandbox provider does not support control leases')
        lid = validate_sandbox_segment(lease_id, 'sandbox-invalid-control-lease-id')
        store = self._get_computer_store(t_tenant)
        existing = store.get_lease(lid)
        if (
            existing is None
            or existing.get('session_id') != sid
            or existing.get('lease_kind') != 'control_lease'
            or existing.get('principal_id') != caller_principal_id
        ):
            raise PermissionError('computer-control-lease-not-owned-by-session')
        with self._session_control_lock(t_tenant, sid):
            released = self._sandbox_provider.release_control_lease(lid)
            store.mark_lease_status(lid, 'released')
        store.append_event(
            session_id=sid,
            principal_id=caller_principal_id,
            workspace_id=derive_sandbox_workspace_id(t_tenant, sid),
            kind='control.released',
            actor='human',
            summary=f"Released human control of {existing.get('slot') or 'slot'}",
            payload={'control_lease_id': lid, 'slot': existing.get('slot')},
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'control_lease_id': lid,
            'release': released,
            'maturity': _honest_maturity(),
        }
