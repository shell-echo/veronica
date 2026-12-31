"""Tenant sandbox provisioning, capability catalog, applications, and file/exec service (P2-01)."""

from __future__ import annotations

import ast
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
import shlex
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
    MAX_EXEC_COMMAND_BYTES,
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
    _validate_generation_guard,
    build_default_sandbox_provider_from_env,
    derive_sandbox_workspace_id,
    is_workspace_slot_ready,
    normalize_sandbox_exec_cwd,
    normalize_sandbox_workspace_path,
    validate_live_protocol_profile,
    validate_sandbox_access_mode,
    validate_sandbox_capability,
    validate_sandbox_segment,
)
from veronica.sandbox_contract import (
    BUILTIN_SLOT_BASE_PROFILES,
    NON_EXEC_SANDBOX_SLOTS,
    OBSERVABLE_SANDBOX_SLOTS,
    NeutralSandboxCapabilityPort,
    NeutralSandboxCatalogPort,
    NeutralSandboxCleanupReceiptPort,
    NeutralSandboxLifecyclePort,
    SANDBOX_CAPABILITY_CATALOG,
    evaluate_sandbox_admission,
    normalize_capability_catalog,
    parse_uint64_text,
    requires_hitl_approval,
    resolve_capability_ref,
    resolve_operation_mapping,
    resolve_slot_required_profiles,
)
from veronica.adapters.sandbox_file_ops import execute_file_op
from veronica.sandbox_maintenance import (
    SandboxMaintenanceCoordinator,
    classify_failed_computer_path,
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
_CATALOG_I18N_LOCALE_RE = re.compile(r'^(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*|default)\Z')
_CATALOG_CONTROL_CHAR_RE = re.compile(r'[\x00-\x1f\x7f]')
_MAX_CATALOG_DISPLAY_NAME_CHARS = 160
_MAX_CATALOG_DESCRIPTION_CHARS = 512
_MAX_CATALOG_I18N_LOCALES = 16


def _sanitize_catalog_i18n_text(val: Any, *, max_chars: int) -> Optional[str]:
    if type(val) is not str:
        return None
    if _CATALOG_CONTROL_CHAR_RE.search(val) is not None:
        return None
    cleaned = val.strip()
    if not cleaned or len(cleaned) > max_chars:
        return None
    return cleaned


def _sanitize_catalog_i18n_map(raw: Any, *, max_chars: int) -> Optional[Dict[str, str]]:
    if type(raw) is not dict or not (1 <= len(raw) <= _MAX_CATALOG_I18N_LOCALES):
        return None
    cleaned_map: Dict[str, str] = {}
    seen_lower: set[str] = set()
    for locale_key, text_val in raw.items():
        if type(locale_key) is not str or not _CATALOG_I18N_LOCALE_RE.match(locale_key):
            return None
        lower_key = locale_key.lower()
        if lower_key in seen_lower:
            return None
        seen_lower.add(lower_key)
        cleaned_val = _sanitize_catalog_i18n_text(text_val, max_chars=max_chars)
        if cleaned_val is None:
            return None
        cleaned_map[locale_key] = cleaned_val
    return cleaned_map


def _extract_optional_catalog_i18n_fields(raw: Mapping[str, Any]) -> Dict[str, Any]:
    """Fail-closed projection of optional catalog i18n metadata (`display_name`, `display_name_i18n`, `description_i18n`)."""
    out: Dict[str, Any] = {}
    if 'display_name' in raw:
        raw_dn = raw['display_name']
        if type(raw_dn) is str:
            cleaned_dn = _sanitize_catalog_i18n_text(raw_dn, max_chars=_MAX_CATALOG_DISPLAY_NAME_CHARS)
            if cleaned_dn is not None:
                out['display_name'] = cleaned_dn
        elif type(raw_dn) is dict:
            cleaned_dn_map = _sanitize_catalog_i18n_map(raw_dn, max_chars=_MAX_CATALOG_DISPLAY_NAME_CHARS)
            if cleaned_dn_map is not None:
                out['display_name'] = cleaned_dn_map
    if 'display_name_i18n' in raw:
        cleaned_name_i18n = _sanitize_catalog_i18n_map(
            raw['display_name_i18n'],
            max_chars=_MAX_CATALOG_DISPLAY_NAME_CHARS,
        )
        if cleaned_name_i18n is not None:
            out['display_name_i18n'] = cleaned_name_i18n
    if 'description_i18n' in raw:
        cleaned_desc_i18n = _sanitize_catalog_i18n_map(
            raw['description_i18n'],
            max_chars=_MAX_CATALOG_DESCRIPTION_CHARS,
        )
        if cleaned_desc_i18n is not None:
            out['description_i18n'] = cleaned_desc_i18n
    return out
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


SANDBOX_WRITABLE_TMP_DIR = '/mnt/user-data/.tmp'
SANDBOX_VENV_DIR = '/mnt/user-data/.venv'
SANDBOX_WRITABLE_TMP_EXPORTS: Tuple[Tuple[str, str], ...] = (
    ('TMPDIR', '/mnt/user-data/.tmp'),
    ('TEMP', '/mnt/user-data/.tmp'),
    ('TMP', '/mnt/user-data/.tmp'),
    ('PIP_CACHE_DIR', '/mnt/user-data/.pip-cache'),
    ('MPLCONFIGDIR', '/mnt/user-data/.mpl'),
    ('XDG_CACHE_HOME', '/mnt/user-data/.cache'),
)
_SANDBOX_TMP_SHELL_PREAMBLE = (
    'mkdir -p /mnt/user-data/.tmp /mnt/user-data/.pip-cache /mnt/user-data/.mpl /mnt/user-data/.cache '
    '/mnt/user-data/workspace /mnt/user-data/outputs /mnt/user-data/uploads 2>/dev/null || true; '
    'export TMPDIR=/mnt/user-data/.tmp TEMP=/mnt/user-data/.tmp TMP=/mnt/user-data/.tmp '
    'PIP_CACHE_DIR=/mnt/user-data/.pip-cache MPLCONFIGDIR=/mnt/user-data/.mpl XDG_CACHE_HOME=/mnt/user-data/.cache; '
    'if [ -x /mnt/user-data/.venv/bin/python3 ]; then export PATH="/mnt/user-data/.venv/bin:$PATH" VIRTUAL_ENV=/mnt/user-data/.venv; fi; '
)
_SANDBOX_TMP_PYTHON_PREAMBLE = (
    "import os as _v_os, tempfile as _v_tf\n"
    "for _v_k, _v_d in (('TMPDIR', '/mnt/user-data/.tmp'), ('TEMP', '/mnt/user-data/.tmp'), "
    "('TMP', '/mnt/user-data/.tmp'), ('PIP_CACHE_DIR', '/mnt/user-data/.pip-cache'), "
    "('MPLCONFIGDIR', '/mnt/user-data/.mpl'), ('XDG_CACHE_HOME', '/mnt/user-data/.cache')):\n"
    "    try:\n"
    "        _v_os.makedirs(_v_d, exist_ok=True)\n"
    "        if _v_os.environ.get(_v_k) in (None, '', '/tmp', '/var/tmp'):\n"
    "            _v_os.environ[_v_k] = _v_d\n"
    "    except OSError:\n"
    "        pass\n"
    "if _v_os.path.isdir('/mnt/user-data/.tmp'):\n"
    "    _v_tf.tempdir = '/mnt/user-data/.tmp'\n"
    "for _v_vp in ('/mnt/user-data/.venv', '/mnt/user-data/workspace/.venv'):\n"
    "    if _v_os.path.isdir(_v_vp):\n"
    "        import glob as _v_gl, sys as _v_sys\n"
    "        _v_sys.path.extend([_p for _p in _v_gl.glob(_v_vp + '/lib/python*/site-packages') if _p not in _v_sys.path])\n"
    "        del _v_gl, _v_sys\n"
    "del _v_os, _v_tf, _v_k, _v_d, _v_vp\n"
)
_SANDBOX_ENV_PROBE_LIBS: Tuple[Tuple[str, str], ...] = (
    ('openpyxl', 'openpyxl'),
    ('numpy', 'numpy'),
    ('pandas', 'pandas'),
    ('matplotlib', 'matplotlib'),
    ('PIL', 'Pillow'),
    ('docx', 'python-docx'),
    ('pptx', 'python-pptx'),
    ('pypdf', 'pypdf'),
    ('weasyprint', 'weasyprint'),
    ('reportlab', 'reportlab'),
    ('bs4', 'beautifulsoup4'),
    ('playwright', 'playwright'),
)
_SANDBOX_ENV_PROBE_SCRIPT = (
    'import glob, importlib.util, json, os, platform, shutil, subprocess, sys\n'
    'tmp_dir = "/mnt/user-data/.tmp"\n'
    'try:\n'
    '    os.makedirs(tmp_dir, exist_ok=True)\n'
    'except OSError:\n'
    '    pass\n'
    'os_id = ""\n'
    'libc_name = ""\n'
    'try:\n'
    '    if os.path.exists("/etc/alpine-release"):\n'
    '        with open("/etc/alpine-release", "r", encoding="utf-8", errors="ignore") as f:\n'
    '            ver = f.read().strip()\n'
    '        os_id = f"alpine-{ver}" if ver else "alpine"\n'
    '        libc_name = "musl"\n'
    '    elif os.path.exists("/etc/os-release"):\n'
    '        with open("/etc/os-release", "r", encoding="utf-8", errors="ignore") as f:\n'
    '            for ln in f:\n'
    '                if ln.startswith("ID="):\n'
    '                    os_id = ln.split("=", 1)[1].strip().strip("\\"\'").lower()\n'
    '                    break\n'
    '    if not libc_name:\n'
    '        lib, _ = platform.libc_ver()\n'
    '        libc_name = (lib or "").lower()\n'
    '    if not libc_name and ("alpine" in os_id or glob.glob("/lib/ld-musl-*.so*") or glob.glob("/usr/lib/ld-musl-*.so*")):\n'
    '        libc_name = "musl"\n'
    'except Exception:\n'
    '    pass\n'
    'node_bin = shutil.which("node")\n'
    'node_ver = ""\n'
    'if node_bin:\n'
    '    try:\n'
    '        node_ver = subprocess.check_output([node_bin, "-v"], text=True, timeout=2).strip()\n'
    '    except Exception:\n'
    '        node_ver = "available"\n'
    'libs = ["openpyxl","numpy","pandas","matplotlib","PIL","docx","pptx","pypdf","weasyprint","reportlab","bs4","playwright"]\n'
    'installed = [m for m in libs if importlib.util.find_spec(m) is not None]\n'
    'venv_candidates = ("/mnt/user-data/.venv", "/mnt/user-data/workspace/.venv")\n'
    'venv_path = next((vp for vp in venv_candidates if os.path.isdir(vp)), "")\n'
    'venv_installed = []\n'
    'for vp in reversed(venv_candidates):\n'
    '    if os.path.isdir(vp):\n'
    '        for sp in glob.glob(os.path.join(vp, "lib", "python*", "site-packages")):\n'
    '            if sp not in sys.path:\n'
    '                sys.path.insert(0, sp)\n'
    'if venv_path:\n'
    '    venv_installed = [m for m in libs if m not in installed and importlib.util.find_spec(m) is not None]\n'
    'chromium = next((b for b in ("chromium","chromium-browser","google-chrome","chrome") if shutil.which(b)), "")\n'
    'soffice = next((b for b in ("soffice","libreoffice") if shutil.which(b)), "")\n'
    'pdftoppm = shutil.which("pdftoppm") or ""\n'
    'zh_fonts = []\n'
    'if shutil.which("fc-list"):\n'
    '    try:\n'
    '        fc_out = subprocess.check_output(["fc-list", ":lang=zh", "family"], text=True, timeout=3, stderr=subprocess.DEVNULL)\n'
    '        seen_f = []\n'
    '        for ln in fc_out.splitlines():\n'
    '            fam = ln.split(",")[0].strip()\n'
    '            if fam and fam not in seen_f:\n'
    '                seen_f.append(fam)\n'
    '                if len(seen_f) >= 6:\n'
    '                    break\n'
    '        zh_fonts = seen_f\n'
    '    except Exception:\n'
    '        zh_fonts = []\n'
    'free_mb = None\n'
    'try:\n'
    '    du = shutil.disk_usage("/mnt/user-data")\n'
    '    free_mb = int(du.free // (1024 * 1024))\n'
    'except OSError:\n'
    '    pass\n'
    'print(json.dumps({\n'
    '    "python": sys.version.split()[0],\n'
    '    "node": node_ver,\n'
    '    "os": os_id,\n'
    '    "libc": libc_name,\n'
    '    "installed": installed,\n'
    '    "venv_path": venv_path,\n'
    '    "venv_installed": venv_installed,\n'
    '    "chromium": bool(chromium),\n'
    '    "soffice": bool(soffice),\n'
    '    "pdftoppm": bool(pdftoppm),\n'
    '    "zh_fonts": zh_fonts,\n'
    '    "tmp_dir": tmp_dir,\n'
    '    "free_mb": free_mb,\n'
    '    "egress_proxy": bool(os.environ.get("HTTP_PROXY") or os.environ.get("HTTPS_PROXY") or os.environ.get("http_proxy") or os.environ.get("https_proxy")),\n'
    '}, separators=(",", ":")))\n'
)
_SANDBOX_ENV_CACHE_TTL_SECONDS = 600.0
_SANDBOX_ENV_CACHE_MAX_ENTRIES = 256
_SANDBOX_ENV_CACHE_GEN_MAX_ENTRIES = 1024
_SANDBOX_CAP_CACHE_DEFAULT_TTL_SECONDS = 30.0
_SANDBOX_CAP_CACHE_MAX_ENTRIES = 64
_SANDBOX_ATTACH_DEFAULT_TIMEOUT_SECONDS = 45.0


def wrap_sandbox_shell_command_with_tmp_env(command: str) -> str:
    """Ensure writable user-data temp/cache directories are prepared and exported before shell execution."""
    if not isinstance(command, str) or not command.strip():
        return command
    if command.startswith(_SANDBOX_TMP_SHELL_PREAMBLE):
        return command
    wrapped = _SANDBOX_TMP_SHELL_PREAMBLE + command
    if len(wrapped.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
        return command
    return wrapped


def wrap_sandbox_python_with_tmp_env(code: str) -> str:
    """Inject writable user-data TMPDIR/cache setup into Python code while preserving leading docstrings & __future__ imports."""
    if not isinstance(code, str) or not code.strip():
        return code
    if 'import os as _v_os, tempfile as _v_tf' in code:
        return code
    lines = code.splitlines(keepends=True)
    insert_idx = 0
    try:
        tree = ast.parse(code)
    except SyntaxError:
        # Leave syntactically invalid user code unmodified so the sandbox surfaces the original SyntaxError line numbers.
        return code
    body = tree.body
    if body:
        pos = 0
        first = body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            insert_idx = max(insert_idx, int(first.end_lineno or first.lineno))
            pos = 1
        while pos < len(body):
            stmt = body[pos]
            if isinstance(stmt, ast.ImportFrom) and stmt.module == '__future__':
                insert_idx = max(insert_idx, int(stmt.end_lineno or stmt.lineno))
                pos += 1
            else:
                break
    prefix = ''.join(lines[:insert_idx])
    if prefix and not prefix.endswith(('\n', '\r')):
        prefix += '\n'
    wrapped = prefix + _SANDBOX_TMP_PYTHON_PREAMBLE + ''.join(lines[insert_idx:])
    if len(wrapped.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
        return code
    return wrapped


def format_sandbox_environment_summary(
    probe: Mapping[str, Any],
    *,
    available_capabilities: Iterable[str] = (),
    entitled_capabilities: Iterable[Mapping[str, Any]] = (),
) -> str:
    """Format a concise, actionable sandbox environment summary for agent system context."""
    norm_entitled, _ = normalize_capability_catalog(entitled_capabilities)
    avail_caps = {str(c).strip() for c in available_capabilities if isinstance(c, str) and c.strip()}
    for item in norm_entitled:
        avail_caps.add(item['id'])
    has_office_cap = 'office' in avail_caps
    has_full_cap = 'full' in avail_caps
    py_ver = str(probe.get('python') or 'unknown').strip()
    node_ver = str(probe.get('node') or '').strip() or 'unavailable'
    os_id = str(probe.get('os') or '').strip()
    libc_name = str(probe.get('libc') or '').strip().lower()
    is_alpine_musl = ('alpine' in os_id.lower()) or ('musl' in libc_name)
    os_label = ''
    if os_id and libc_name:
        os_label = f' | OS: {os_id} ({libc_name})'
    elif os_id:
        os_label = f' | OS: {os_id}'
    elif libc_name:
        os_label = f' | libc: {libc_name}'
    raw_installed = probe.get('installed')
    installed_set = {str(x) for x in raw_installed} if isinstance(raw_installed, list) else set()
    raw_venv_installed = probe.get('venv_installed')
    venv_installed_set = {str(x) for x in raw_venv_installed} if isinstance(raw_venv_installed, list) else set()
    all_installed = installed_set | venv_installed_set
    present_labels = [label for mod, label in _SANDBOX_ENV_PROBE_LIBS if mod in installed_set]
    venv_labels = [label for mod, label in _SANDBOX_ENV_PROBE_LIBS if mod in venv_installed_set]
    missing_labels = [label for mod, label in _SANDBOX_ENV_PROBE_LIBS if mod not in all_installed]
    free_mb = probe.get('free_mb')
    space_note = ''
    if isinstance(free_mb, int) and free_mb >= 0:
        space_note = f'; ~{free_mb / 1024:.1f} GB free' if free_mb >= 1024 else f'; ~{free_mb} MB free'
    tmp_dir = str(probe.get('tmp_dir') or SANDBOX_WRITABLE_TMP_DIR)
    venv_path = str(probe.get('venv_path') or '').strip()
    has_chromium = bool(probe.get('chromium'))
    has_playwright = 'playwright' in all_installed
    has_soffice = bool(probe.get('soffice'))
    has_pdftoppm = bool(probe.get('pdftoppm'))
    raw_zh_fonts = probe.get('zh_fonts')
    zh_fonts = [str(f).strip() for f in raw_zh_fonts if isinstance(f, str) and f.strip()] if isinstance(raw_zh_fonts, list) else []
    egress_note = (
        'egress proxy active'
        if probe.get('egress_proxy')
        else 'no HTTP_PROXY env (direct or policy-controlled egress)'
    )
    if has_playwright and has_chromium:
        browser_note = 'Chromium + playwright present (prefer sandbox_browser_* for visible browsing/screenshots)'
    elif has_chromium:
        browser_note = 'Chromium present (prefer sandbox_browser_* for live browsing/screenshots; do NOT pip install playwright)'
    elif has_full_cap:
        browser_note = 'on-demand `full` slot available with Chromium + X11 (attach via `sandbox_browser_open` or `sandbox_exec(capability="full", ...)` ONLY when visual browsing or local HTML screenshots are needed; do NOT pip install playwright)'
    else:
        browser_note = 'no local Chromium binary (do NOT waste steps installing Playwright or Chromium)'
    if zh_fonts:
        fonts_note = f'{", ".join(zh_fonts)} (already installed — do NOT download Google Fonts / NotoSansSC!)'
    elif has_office_cap:
        fonts_note = 'not in minimal `coding` slot, but pre-installed in on-demand `office` slot (WenQuanYi Zen Hei / Micro Hei + Liberation/DejaVu — run Office/chart scripts with `capability="office"` and NEVER download webfont packs)'
    else:
        fonts_note = 'no CJK font reported by fc-list (use clean system font stacks in HTML/CSS; avoid downloading 50MB font packs unless explicitly required)'
    if has_soffice and has_pdftoppm:
        office_render_note = 'LibreOffice + pdftoppm present'
    elif has_office_cap:
        office_render_note = (
            'On-demand `office` capability slot available (pre-installed: headless LibreOffice `soffice`, Poppler `pdftoppm`/`pdfinfo`, '
            'CJK fonts, `python-pptx`, `python-docx`, `openpyxl`, `matplotlib`, `pandas`, `numpy`, `Pillow`, `pypdf`) — '
            'pass `capability="office"` to `sandbox_exec` or `sandbox_python` (or `sandbox_ensure_capability(capability="office")`); '
            'it dynamically hot-attaches and shares `/mnt/user-data` with zero pip install wait!'
        )
    elif has_soffice:
        office_render_note = 'LibreOffice present (no pdftoppm)'
    else:
        office_render_note = 'no LibreOffice/soffice (skip soffice conversion; do NOT activate ppt-generation skill which requires soffice+pdftoppm — build .pptx directly + interactive HTML deck and visually verify HTML via Chromium screenshot if available)'
    lines = [
        '[Sandbox Runtime Environment (Minimal `coding` Slot Verified — do not waste steps re-probing)]',
        f'- Base Slot (`coding`): Python {py_ver} | Node {node_ver}{os_label} | Network: {egress_note}',
        f'- Writable Temp/Cache: {tmp_dir} (TMPDIR/TEMP/TMP/PIP_CACHE_DIR/MPLCONFIGDIR pre-exported{space_note}; workspace/outputs/uploads auto-created)',
        f'- Pre-installed Python libs in `coding`: {", ".join(present_labels) if present_labels else "stdlib only"}',
    ]
    if venv_path and venv_labels:
        lines.append(f'- Sandbox venv ({venv_path}) libs: {", ".join(venv_labels)}')
    if not has_office_cap:
        lines.append(f'- Missing Python libs in `coding`: {", ".join(missing_labels) if missing_labels else "none"}')
    lines.extend([
        f'- CJK Fonts: {fonts_note}',
        f'- Office Render & Data-Science: {office_render_note}',
        f'- Browser: {browser_note}',
    ])
    extra_caps = [c for c in norm_entitled if c['id'] not in ('coding', 'office', 'full')][:12]
    if extra_caps:
        cap_json = json.dumps(
            [
                {
                    'id': c['id'],
                    'category': c.get('category', ''),
                    'adapter': c.get('adapter', ''),
                    'description': c.get('description', ''),
                }
                for c in extra_caps
            ],
            ensure_ascii=False,
            separators=(',', ':'),
        )
        lines.append(
            f'- Additional Entitled Capabilities (data-only metadata, use `sandbox_list_capabilities` for full details): {cap_json}'
        )
    if is_alpine_musl and has_office_cap:
        lines.append(
            '- Dynamic Capability Routing (CRITICAL): The base `coding` slot is intentionally minimal Alpine/musl for fast startup. '
            'NEVER `pip install` `python-pptx`, `openpyxl`, `python-docx`, `matplotlib`, `pandas`, `numpy`, `Pillow`, or `pypdf` inside `coding` — '
            'they are ALL already pre-installed in the on-demand `office` slot (`capability="office"`), which shares `/mnt/user-data` directly!'
        )
    elif is_alpine_musl:
        lines.append(
            '- Alpine/musl Packaging Constraint: Pure-Python and musl-wheel packages (e.g. openpyxl, Pillow, pypdf, numpy) install cleanly '
            'into `/mnt/user-data/.venv` (outside workspace/ and outputs/ so packages never consume the 64 MiB session file quota), '
            'but heavy C/C++ packages without Alpine musl wheels (especially `matplotlib`, `pandas`, `scipy`, `weasyprint`, `playwright`) '
            'FAIL or stall during pip sdist builds. '
            'Do NOT attempt `pip install matplotlib` OR `pip install pandas`, bundle them into a shared pip command, or retry them on Alpine/musl '
            '(install only wheel-friendly packages such as `openpyxl Pillow pypdf` or `numpy`) — immediately use pure-Python `csv` for tabular data '
            'and generate crisp standalone SVG charts (pure Python, zero dependencies, native Chinese text), '
            'Pillow PNG charts, and/or native openpyxl embedded charts inside .xlsx workbooks instead.'
        )
    return '\n'.join(lines)


def build_autonomous_execution_guidance(
    *,
    sandbox_enabled: bool,
    planner_enabled: bool,
    available_capabilities: Iterable[str] = (),
) -> str:
    """Return concise built-in execution playbooks for autonomous sandbox & planning turns."""
    if not sandbox_enabled and not planner_enabled:
        return ''
    avail_caps = {str(c).strip() for c in available_capabilities if isinstance(c, str) and c.strip()}
    has_office_cap = 'office' in avail_caps
    has_full_cap = 'full' in avail_caps
    sections: List[str] = ['[Veronica Execution Playbooks]']
    if sandbox_enabled:
        if has_office_cap:
            ppt_playbook = (
                '- 16:9 Presentations (PPTX & Interactive HTML): Write your scripts with `sandbox_write_file` (fast minimal `coding` slot), '
                'then run PPTX generation and visual slide verification directly in the on-demand `office` slot '
                '(`sandbox_exec(capability="office", ...)` or `sandbox_python(capability="office", ...)` — pre-installed with `python-pptx`, `Pillow`, `matplotlib`, CJK fonts, headless `soffice`, and `pdftoppm`/`pdfinfo`; ZERO pip install needed and shares `/mnt/user-data`!). '
                'NEVER call `sandbox_read_file` on binary `.png`/`.jpg`/`.pptx` files (use `sandbox_view_image` on rendered slide PNGs or programmatic checks instead). '
                'Build crisp 16:9 widescreen slides (`13.333 × 7.5 in`) with strong visual hierarchy, consistent margins, high-contrast typography, '
                'zero out-of-bounds shapes, and native PowerPoint transitions/animations when requested. '
                'After generating `.pptx`, verify rendered slides in `capability="office"` via `soffice --headless --convert-to pdf` + `pdftoppm -png -r 144` (and check page count via `pdfinfo`), saving temporary PDF/PNG check files to `/tmp` or `/mnt/user-data/workspace/` (NOT `/mnt/user-data/outputs/`, so outputs stays clean for final user deliverables). '
                'When animations or interactivity are requested, ship BOTH a verified native `.pptx` AND a polished single-file interactive HTML deck (`/mnt/user-data/outputs/index.html`) '
                'within ~10-14 tool steps total, then publish ALL outputs with `present_files`.'
            )
            data_playbook = (
                '- Data Analysis, Spreadsheets & Charts: For any `.xlsx`/`.docx`/`.pdf` generation, `matplotlib`/`pandas`/`numpy` analysis, '
                'or chart rendering, execute directly in the on-demand `office` slot (`sandbox_exec(capability="office", ...)` or `sandbox_python(capability="office", ...)`) — '
                'all libraries (`openpyxl`, `python-docx`, `python-pptx`, `matplotlib`, `pandas`, `numpy`, `Pillow`, `pypdf`), CJK fonts, and headless `soffice` are pre-installed with zero pip overhead! '
                'Keep everyday shell/file/Node/JSON/API scripts in the fast minimal `coding` slot. '
                'For Excel models, include real dynamic formulas (`SUM`, `SUMIFS`, `IFERROR`, YoY/QoQ %, margins), clean formatting (currency, %, borders, frozen headers, generous column widths), and native embedded charts. '
                'ALWAYS use high-contrast dark ink (`#18181B` / `#0F172A`) with explicit cell background fills (`#FFFFFF` / `#F8FAFC`, including title and note rows) so every row stays crisp in both light and dark spreadsheet editors—NEVER leave dark-ink title/note cells with transparent fill or put light-gray text on white cells! '
                'NEVER concatenate a text label with a formula string in the same cell (e.g. never `"YoY =IFERROR(...)"` — put label and formula in separate cells), '
                'and NEVER write self-referencing totals (e.g. `SUM(C18:C22)` in cell `C22`, which causes `Err:522`). '
                'After saving `.xlsx`, run real LibreOffice Calc formula recalculation in `capability="office"` (`soffice --headless --convert-to xlsx --outdir /tmp/recalc /mnt/user-data/outputs/<file>.xlsx`) '
                'and verify with `openpyxl.load_workbook(..., data_only=True)` that EVERY formula cell evaluates cleanly with ZERO `#REF!`, `#NAME?`, `#DIV/0!`, `#VALUE!`, `#N/A`, or `Err:` values!'
            )
        else:
            ppt_playbook = (
                '- 16:9 Presentations (PPTX & Interactive HTML): Use pre-installed CJK fonts (see verified environment above) and NEVER waste steps '
                'downloading huge webfont files. Install `python-pptx` once into `/mnt/user-data/.venv` only if missing (pure-Python, ~2s). '
                'NEVER call `sandbox_read_file` on binary `.png`/`.jpg`/`.pptx` files (text-only tools cannot see images; validate dimensions/layout in Python instead). '
                'Build crisp 16:9 widescreen slides (`13.333 × 7.5 in`) with strong visual hierarchy, consistent margins, high-contrast typography, '
                'zero out-of-bounds shapes (validate bounding boxes in Python), and native PowerPoint transitions/animations when requested. '
                'When animations or interactivity are requested, aim to ship BOTH a clean native `.pptx` AND a polished single-file interactive HTML deck (`/mnt/user-data/outputs/index.html`) '
                'within ~12-16 tool steps total (keep each builder script concise and modular, skip unnecessary extra probing or `pip install playwright`), '
                'with keyboard/button navigation, smooth transitions, dynamic Canvas/CSS visuals, and click interactions. '
                'If LibreOffice/pdftoppm is unavailable, do NOT activate `ppt-generation` (its validator requires soffice+pdftoppm); '
                'instead visually inspect `index.html` via `sandbox_browser_open` + screenshot (when Chromium is present) or programmatic checks, then publish ALL outputs with `present_files`.'
            )
            data_playbook = (
                '- Data Analysis, Spreadsheets & Charts: Consult the verified Sandbox Runtime Environment above before running commands. '
                'If a required Python package is missing and egress is active, install once into `/mnt/user-data/.venv` '
                '(NEVER inside `/mnt/user-data/workspace/.venv`, which eats the 64 MiB workspace+outputs file quota and clutters the file tree) '
                'using the pre-exported $TMPDIR and $PIP_CACHE_DIR — without bundling incompatible C/C++ packages like `matplotlib` or `pandas` '
                'alongside `openpyxl`/`Pillow`/`pypdf`/`numpy`, and NEVER retry a failed `pip install <pkg>` more than once. '
                'On Alpine/musl containers, do NOT attempt `pip install matplotlib` OR `pip install pandas` (neither has Alpine musl wheels): '
                'install `openpyxl` + `Pillow` (and `pypdf` if needed) in 1 step and use pure-Python `csv` plus crisp standalone SVG charts '
                '(pure Python, zero dependencies, native Chinese text), Pillow PNG charts, and/or native `openpyxl` embedded charts inside `.xlsx` workbooks. '
                'For Excel models, include real dynamic formulas (`SUM`, `SUMIFS`, `IFERROR`, YoY/QoQ %, margins), clean formatting (currency, %, borders, '
                'frozen headers, generous column widths), native embedded charts, and verify zero formula syntax/reference errors before publishing. '
                'NEVER concatenate a text label with a formula string in the same cell (e.g. never `"YoY =IFERROR(...)"` — put label and formula in separate cells so Excel/Calc actually evaluates it), '
                'and NEVER write self-referencing totals (e.g. `SUM(C18:C22)` in cell `C22`, which causes `Err:522` circular reference in Calc/Excel — sum only detail rows above the total row and check for circular references and undefined named ranges in Python).'
            )
        web_verify_hint = (
            'When visual Chromium verification of a local HTML app is needed, run headless Chromium on-demand in `capability="full"` (do NOT attach `full` for simple text/code tasks); '
            if has_full_cap
            else ''
        )
        chart_hint = (
            'Generate crisp charts (using `capability="office"` with matplotlib + WenQuanYi Zen Hei, or standalone SVG) saved to /mnt/user-data/outputs/. '
            if has_office_cap
            else 'Generate crisp pure-Python standalone SVG charts saved to /mnt/user-data/outputs/. '
        )
        sections.extend([
            '- Minimal-Start & Dynamic Capabilities: Workspaces start minimal in the fast `coding` slot. Keep file authoring, Git, Node, JSON/API fetching, and lightweight Python in `coding`. '
            'Attach heavy capabilities ONLY on demand via `sandbox_exec(capability="<id>", ...)`, `sandbox_python(capability="<id>", ...)`, or `sandbox_ensure_capability(capability="<id>")` — all slots share `/mnt/user-data`.',
            '- File Authoring & Tool Call Size Discipline: Always write scripts, reports, and HTML apps directly with `sandbox_write_file` '
            'rather than pasting giant multi-KB heredocs inside `sandbox_exec`. `sandbox_write_file` supports up to 256 KiB UTF-8 per call '
            'with transparent server-side chunking; still keep individual tool calls cleanly modular so generated arguments stay well within '
            'your per-call `max_tokens` output limit (split very large deliverables into modular scripts or helper files rather than risking length truncation). '
            'Run scripts via `python3 /mnt/user-data/workspace/<script>.py` and print concise structured summaries to stdout. '
            'Trust the verified Sandbox Runtime Environment above and do NOT spend extra steps re-probing already-listed tools or fonts.',
            ppt_playbook,
            data_playbook,
            '- Interactive Web Prototypes (Single-File HTML / Projects): Write the complete, working application directly to '
            '/mnt/user-data/outputs/<name>.html EARLY in 1 `sandbox_write_file` call before verification. '
            'Keep HTML 100% self-contained with inline `<style>` and `<script>` ONLY (zero external CDN `<script src>`, `<link href>`, `<img src="https://...">`, CSS `url("data:image/svg+xml,...")` grain/noise textures, `<iframe>`, `<form action>`, or `<meta http-equiv>`; use pure CSS gradients or `<canvas>` noise; citation links `<a href="https://...">` are fine). '
            "Use system UI font stacks (`-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', 'WenQuanYi Zen Hei', sans-serif`) "
            'and NEVER waste steps downloading Google Fonts / webfont files. '
            'Validate inline script syntax with `node --check` (or Python html.parser), '
            'guard every `localStorage`/`sessionStorage` call with `try { ... } catch {}` and an in-memory fallback so sandboxed previews never throw SecurityError, '
            'do NOT call `sandbox_browser_open` on `file://` or `localhost`/`127.0.0.1` URLs (blocked by egress policy; use local headless Chromium in shell to screenshot local HTML files), '
            f'wait >= 800ms after switching slides/tabs before taking verification screenshots so CSS fade transitions finish cleanly without ghosting, {web_verify_hint}'
            'and NEVER spend steps trying to `pip install playwright`.',
            '- Deep Research & Reports: Batch multi-endpoint HTTP/API queries (e.g., GitHub API for 5 repos) into ONE concise Python script in `coding` instead of 1 call per URL so you keep plenty of steps for report generation and publishing. '
            'Extract compact structured notes and metrics rather than printing raw HTML/JSON. '
            f'{chart_hint}'
            'Include clickable numbered citations `[1]`, `[2]` backed by verified URLs and retrieval dates, save BOTH Markdown and standalone HTML reports when requested to /mnt/user-data/outputs/, and publish them.',
            '- Delivery Closure: Complete verification promptly and publish ALL final user-facing files in /mnt/user-data/outputs/ via `present_files` BEFORE concluding (never spend your final steps polishing instead of publishing).',
        ])
    if planner_enabled:
        sections.append(
            '- Plan Discipline: Keep `update_plan` synchronized with real progress; before your final answer, accurately mark completed steps `done` and leave unfinished steps honest (`pending`/`blocked`).'
        )
    return '\n'.join(sections)


class SandboxServiceMixin:
    """Mixin encapsulating sandbox bindings, formal admission, capabilities, applications, and exec/files."""

    def _parse_sandbox_grant_expiry(self, grant: dict) -> Optional[float]:
        raw = grant.get('expires_at')
        if isinstance(raw, (int, float)) and not isinstance(raw, bool):
            return float(raw)
        if isinstance(raw, str) and raw.strip():
            s = raw.strip()
            if s.endswith('Z'):
                s = s[:-1] + '+00:00'
            try:
                dt = datetime.fromisoformat(s)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.timestamp()
            except ValueError:
                return None
        return None

    def _prune_expired_sandbox_grants_locked(self, key: Tuple[str, str], now_ts: Optional[float] = None) -> Dict[str, Optional[float]]:
        owned = self._sandbox_session_grants.get(key)
        if not owned:
            return {}
        now_val = time.time() if now_ts is None else now_ts
        expired = [gid for gid, exp in owned.items() if exp is not None and exp <= now_val]
        for gid in expired:
            owned.pop(gid, None)
        if not owned:
            self._sandbox_session_grants.pop(key, None)
            return {}
        return owned

    def _erase_session_delivery_scope(self, tenant_id: str, session_id: str) -> str:
        shared_del_dir = os.environ.get('VERONICA_SHARED_DELIVERY_DIR', '').strip()
        if self._agent_postgres_dsn is not None:
            err = 'conflicting-delivery-storage-config' if shared_del_dir else ''
            try:
                self._get_postgres_delivery_store().erase_session(tenant_id, session_id)
            except Exception as del_pg_exc:
                err = f'delivery-pg-erasure-failed:{type(del_pg_exc).__name__}'
                import logging
                logging.getLogger('veronica.erasure').error(
                    'postgres delivery erasure failed tenant=%s session=%s err=%s',
                    tenant_id, session_id, type(del_pg_exc).__name__,
                )
            return err
        try:
            ArtifactDelivery.erase(Path(shared_del_dir) if shared_del_dir else self.data_dir, tenant_id, session_id)
            return ''
        except Exception as del_fs_exc:
            import logging
            logging.getLogger('veronica.erasure').error(
                'filesystem delivery erasure failed tenant=%s session=%s err=%s',
                tenant_id, session_id, type(del_fs_exc).__name__,
            )
            return f'delivery-fs-erasure-failed:{type(del_fs_exc).__name__}'

    def _erase_session_project_bindings_scope(self, tenant_id: str, session_id: str) -> str:
        try:
            if (
                self._agent_postgres_dsn is not None
                or self._project_store is not None
                or (self.data_dir / 'projects.sqlite').exists()
            ):
                self.project_store.purge_session_bindings(tenant_id=tenant_id, session_id=session_id)
            return ''
        except Exception as proj_unbind_exc:
            import logging
            logging.getLogger('veronica.erasure').error(
                'project session binding cleanup failed tenant=%s session=%s err=%s',
                tenant_id, session_id, type(proj_unbind_exc).__name__,
            )
            return f'project-erasure-failed:{type(proj_unbind_exc).__name__}'

    def _erase_session_preview_scope(self, tenant_id: str, session_id: str) -> str:
        preview_erasure_error = ''
        try:
            self.preview_service.erase_session_previews_internal(
                tenant_id=tenant_id,
                session_id=session_id,
                actor_principal_id='system:erasure',
                reason='session-teardown',
            )
            return ''
        except Exception as primary_exc:
            try:
                from veronica.adapters.preview_derived_store import SessionGenerationKeyStore
                from veronica.adapters.preview_postgres_store import PostgresPreviewConnection
                shared_prev = os.environ.get('VERONICA_SHARED_PREVIEW_DIR', '').strip()
                ks_path = (Path(shared_prev) if shared_prev else self.data_dir) / 'preview_service' / 'keys.sqlite'
                if self._agent_postgres_dsn:
                    pg_c = PostgresPreviewConnection(self._agent_postgres_dsn)
                    try:
                        ks = SessionGenerationKeyStore(ks_path, pg_conn=pg_c)
                        ks.erase_scope(tenant_id, f'session:{session_id}', reason='session-teardown-fallback-pg')
                        try:
                            sh_rows = pg_c.execute(
                                'SELECT share_id FROM preview_share_grants WHERE tenant_id = ? AND session_id = ?',
                                (tenant_id, session_id),
                            ).fetchall()
                            for sr in sh_rows:
                                s_id = str(sr['share_id'])
                                pg_c.execute(
                                    """
                                    UPDATE preview_share_grants
                                    SET state = 'cascaded_revoked', title = '', description = '',
                                        allowed_principals_json = '[]', passcode_hash = NULL,
                                        passcode_salt = NULL, passcode_failures = 0,
                                        passcode_locked_until = 0, revoked_by = 'system:erasure-fallback',
                                        revoked_at = ?, revoked_reason = 'session-teardown-fallback-pg',
                                        transcript_sealed = NULL
                                    WHERE tenant_id = ? AND share_id = ?
                                    """,
                                    (time.time(), tenant_id, s_id),
                                )
                                pg_c.execute("UPDATE preview_share_items SET filename = '' WHERE share_id = ?", (s_id,))
                                pg_c.execute('DELETE FROM preview_share_view_leases WHERE share_id = ?', (s_id,))
                                pg_c.execute('DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?', (tenant_id, s_id))
                                ks.erase_scope(tenant_id, f'share:{s_id}', reason='session-teardown-fallback-pg')
                            pg_c.commit()
                        except Exception as share_fb_exc:
                            preview_erasure_error = f'preview-share-erasure-fallback-pg-failed:{type(share_fb_exc).__name__}'
                    finally:
                        pg_c.close()
                elif ks_path.exists():
                    ks = SessionGenerationKeyStore(ks_path)
                    try:
                        ks.erase_scope(tenant_id, f'session:{session_id}', reason='session-teardown-fallback')
                        desc_db_path = ks_path.parent / 'descriptors.sqlite'
                        if desc_db_path.exists():
                            try:
                                p_conn = sqlite3.connect(str(desc_db_path), timeout=5.0)
                                p_conn.row_factory = sqlite3.Row
                                try:
                                    tbl = p_conn.execute(
                                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_grants'"
                                    ).fetchone()
                                    if tbl is not None:
                                        sh_rows = p_conn.execute(
                                            'SELECT share_id FROM preview_share_grants WHERE tenant_id = ? AND session_id = ?',
                                            (tenant_id, session_id),
                                        ).fetchall()
                                        for sr in sh_rows:
                                            s_id = str(sr['share_id'])
                                            p_conn.execute(
                                                """
                                                UPDATE preview_share_grants
                                                SET state = 'cascaded_revoked', title = '', description = '',
                                                    allowed_principals_json = '[]', passcode_hash = NULL,
                                                    passcode_salt = NULL, passcode_failures = 0,
                                                    passcode_locked_until = 0, revoked_by = 'system:erasure-fallback',
                                                    revoked_at = ?, revoked_reason = 'session-teardown-fallback',
                                                    transcript_sealed = NULL
                                                WHERE tenant_id = ? AND share_id = ?
                                                """,
                                                (time.time(), tenant_id, s_id),
                                            )
                                            if p_conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_items'").fetchone() is not None:
                                                p_conn.execute("UPDATE preview_share_items SET filename = '' WHERE share_id = ?", (s_id,))
                                            if p_conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_view_leases'").fetchone() is not None:
                                                p_conn.execute('DELETE FROM preview_share_view_leases WHERE share_id = ?', (s_id,))
                                            if p_conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_access_logs'").fetchone() is not None:
                                                p_conn.execute('DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?', (tenant_id, s_id))
                                            ks.erase_scope(tenant_id, f'share:{s_id}', reason='session-teardown-fallback')
                                        p_conn.commit()
                                finally:
                                    p_conn.close()
                            except Exception as share_fb_exc:
                                preview_erasure_error = f'preview-share-erasure-fallback-failed:{type(share_fb_exc).__name__}'
                    finally:
                        ks.close()
                else:
                    preview_erasure_error = f'preview-erasure-primary-failed:{type(primary_exc).__name__}'
            except Exception as fallback_exc:
                preview_erasure_error = f'preview-erasure-double-failure:{type(primary_exc).__name__}:{type(fallback_exc).__name__}'
        return preview_erasure_error

    def _teardown_session_sandbox_best_effort(self, tenant_id: str, session_id: str) -> str:
        """BP03R2 cleanup returning teardown status string."""
        status, _ = self._teardown_session_sandbox_with_handoff(tenant_id, session_id)
        return status

    def _teardown_session_sandbox_with_handoff(self, tenant_id: str, session_id: str) -> Tuple[str, str]:
        """BP03R2 cleanup: persist pre-delete cleanup manifest atomically, then dispatch strictly via pre-dispatch durability."""
        with self._session_control_lock(tenant_id, session_id):
            up_er = self._get_upload_store(create=False)
            if up_er is not None:
                up_er.erase(tenant_id, session_id)
            self._tool_results.erase(tenant_id, session_id)
            delivery_erasure_error = self._erase_session_delivery_scope(tenant_id, session_id)
            project_erasure_error = self._erase_session_project_bindings_scope(tenant_id, session_id)
            preview_erasure_error = self._erase_session_preview_scope(tenant_id, session_id)

        key = (tenant_id, session_id)
        ws_id = derive_sandbox_workspace_id(tenant_id, session_id)
        self._invalidate_sandbox_env_cache(tenant_id, session_id)
        with self._sandbox_grants_lock:
            tracked_grants = list(self._sandbox_session_grants.pop(key, {}).keys())
            was_in_mem_bound = self._sandbox_bound_sessions.pop(key, None) is not None
            self._sandbox_session_network_policies.pop(key, None)
            self._computer_auto_frame_ts.pop(key, None)

        context_erasure_error = ''
        try:
            self._context_store(tenant_id).clear(session_id, erase=True)
        except Exception as ctx_exc:
            context_erasure_error = f'context-store-erasure-failed:{type(ctx_exc).__name__}'

        sandbox_state_erasure_error = ''
        sbx_store: Optional[SandboxStateStorePort] = None
        persisted_binding: Optional[Dict[str, Any]] = None
        try:
            get_sbx_store = getattr(self, '_get_sandbox_state_store', None)
            sbx_store = get_sbx_store(create=False) if callable(get_sbx_store) else None
            if sbx_store is not None:
                persisted_binding = sbx_store.get_binding(tenant_id=tenant_id, session_id=session_id)
        except Exception as sbx_exc:
            sandbox_state_erasure_error = f'sandbox-state-store-unavailable:{type(sbx_exc).__name__}'
            import logging
            logging.getLogger('veronica.erasure').error(
                'sandbox state store lookup failed during teardown tenant=%s session=%s err=%s',
                tenant_id,
                session_id,
                type(sbx_exc).__name__,
            )
            sbx_store = None
            persisted_binding = None
        is_neutral_adapter = bool(
            persisted_binding is not None
            and persisted_binding['adapter_kind'] in ('shell_echo_provider', 'neutral_http')
            and persisted_binding['state'] != 'revoked'
        )
        is_neutral_binding = bool(
            is_neutral_adapter
            and str(persisted_binding.get('remote_workspace_id') or '').strip()
        )
        is_neutral_pending_remote_id = bool(is_neutral_adapter and not is_neutral_binding)
        if sbx_store is not None and hasattr(sbx_store, 'list_active_slot_grants'):
            try:
                for sg in sbx_store.list_active_slot_grants(tenant_id=tenant_id, session_id=session_id):
                    gid = str(sg.get('grant_id') or '').strip()
                    if gid and gid not in tracked_grants:
                        tracked_grants.append(gid)
            except Exception:
                pass

        with self._active_recordings_lock:
            self._recording_epochs[key] = self._recording_epochs.get(key, 0) + 1
            active_rec = self._active_recordings.pop(key, None)

        # Build pre-delete extra refs for legacy sessions BEFORE deleting computer_leases/computer_recordings!
        pre_delete_refs: List[Dict[str, Any]] = []
        erasure_errors: List[str] = []
        if sandbox_state_erasure_error:
            pre_delete_refs.append({
                'kind': 'sandbox_state_store',
                'id': f'{tenant_id}:{session_id}',
                'state': 'pending',
                'error': sandbox_state_erasure_error,
                'had_in_mem_legacy_ws': bool(was_in_mem_bound),
                'workspace_id': ws_id,
            })
            erasure_errors.append(sandbox_state_erasure_error)
        elif is_neutral_pending_remote_id:
            pre_delete_refs.append({
                'kind': 'sandbox_state_store',
                'id': f'{tenant_id}:{session_id}',
                'state': 'pending',
                'error': 'neutral-binding-remote-workspace-pending',
            })
            erasure_errors.append('neutral-binding-remote-workspace-pending')
        if context_erasure_error:
            pre_delete_refs.append({'kind': 'context_store', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': context_erasure_error})
            erasure_errors.append(context_erasure_error)
        if preview_erasure_error:
            pre_delete_refs.append({'kind': 'preview_session', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': preview_erasure_error})
            erasure_errors.append(preview_erasure_error)
        if delivery_erasure_error:
            pre_delete_refs.append({'kind': 'delivery_session', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': delivery_erasure_error})
            erasure_errors.append(delivery_erasure_error)
        if project_erasure_error:
            pre_delete_refs.append({'kind': 'project_session_bindings', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': project_erasure_error})
            erasure_errors.append(project_erasure_error)

        if not is_neutral_adapter:
            for gid in tracked_grants:
                pre_delete_refs.append({'kind': 'slot_grant', 'id': gid, 'state': 'pending'})
            if active_rec and active_rec.get('recording_id'):
                pre_delete_refs.append({'kind': 'remote_recording', 'id': str(active_rec['recording_id']), 'state': 'pending'})
            had_legacy_ws = bool(
                not sandbox_state_erasure_error
                and (
                    was_in_mem_bound
                    or (
                        persisted_binding is not None
                        and persisted_binding['adapter_kind'] == 'legacy_composable'
                        and persisted_binding['state'] != 'revoked'
                    )
                )
            )
            if self._sandbox_provider.is_configured() and had_legacy_ws:
                pre_delete_refs.append({'kind': 'workspace_legacy', 'id': ws_id, 'state': 'pending'})

        sync_owner = f'sync-teardown-{os.getpid()}-{secrets.token_hex(4)}'
        store: Optional[ComputerTimelineStorePort] = None
        computer_erasure_error = ''
        erase_res: Dict[str, Any] = {}
        try:
            store = self._get_computer_store(tenant_id)
            if not is_neutral_binding:
                erase_res = store.erase_session(
                    session_id,
                    workspace_id=ws_id,
                    persist_erasure_job=True,
                    extra_remote_refs=pre_delete_refs,
                    claim_owner=sync_owner,
                    lease_seconds=60.0,
                )
            else:
                erase_res = store.erase_session(session_id, workspace_id=ws_id)
        except Exception as comp_exc:
            computer_erasure_error = f'computer-erasure-failed:{type(comp_exc).__name__}'
            import logging
            logging.getLogger('veronica.erasure').error(
                'computer session erasure failed tenant=%s session=%s err=%s',
                tenant_id, session_id, type(comp_exc).__name__,
            )
            erase_res = {}

        failed_disk_paths = list(erase_res.get('failed_disk_paths') or [])

        # Neutral-bound session: route strictly through DR-09 `sandbox_cleanup_obligations` with real CleanupExecutorBinding!
        if is_neutral_binding:
            assert sbx_store is not None and persisted_binding is not None
            pending_refs: List[Dict[str, Any]] = [classify_failed_computer_path(p) for p in failed_disk_paths]
            pending_refs.extend(pre_delete_refs)
            if computer_erasure_error:
                pending_refs.append({'kind': 'computer_session', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': computer_erasure_error})
                erasure_errors.append(computer_erasure_error)
            if failed_disk_paths:
                erasure_errors.append('local-asset-unlink-failed')
            conn_id = str(persisted_binding['connection_id'])
            cfg_rev = int(persisted_binding['connection_revision'])
            conn = sbx_store.get_connection(tenant_id=tenant_id, connection_id=conn_id)
            cb = (
                sbx_store.get_active_cleanup_binding(
                    tenant_id=tenant_id, connection_id=conn_id, connection_revision=cfg_rev
                )
                if hasattr(sbx_store, 'get_active_cleanup_binding')
                else None
            )
            rgen = int(persisted_binding.get('remote_generation') or 0)
            if rgen <= 0 and conn is not None and int(conn.get('config_revision', conn['version'])) == cfg_rev:
                try:
                    insp_adapter = self._build_neutral_adapter_for_connection(tenant_id, conn)
                    ws_insp = insp_adapter.inspect_workspace(str(persisted_binding['remote_workspace_id']))
                    rgen = parse_uint64_text(ws_insp.get('generation'))
                except Exception:
                    rgen = 0
            if cb is None or rgen <= 0:
                if persisted_binding['state'] != 'draining':
                    try:
                        sbx_store.update_binding_state(
                            tenant_id=tenant_id, session_id=session_id,
                            new_state='draining', expected_allocation_gen=persisted_binding['allocation_gen'],
                        )
                    except Exception:
                        pass
                err_code = 'cleanup-binding-not-issued' if cb is None else 'cleanup-remote-generation-unknown'
                return 'handoff_failed', ''

            handles = [
                h['handle_id']
                for h in sbx_store.list_resource_handles(tenant_id=tenant_id, session_id=session_id)
                if h['provider_id'] == conn_id and int(h['allocation_gen']) == int(persisted_binding['allocation_gen'])
            ]
            try:
                ob = sbx_store.create_cleanup_obligation(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    binding_id=persisted_binding['binding_id'],
                    allocation_gen=persisted_binding['allocation_gen'],
                    cleanup_binding_id=str(cb['cleanup_binding_id']),
                    authorization_ref=str(cb['bp03_binding_auth_ref']),
                    resource_handles=list(dict.fromkeys([
                        *(handles or []),
                        f'workspace:{persisted_binding["remote_workspace_id"]}',
                        persisted_binding['binding_id'],
                    ])),
                    bp03_binding_auth_ref=str(cb['bp03_binding_auth_ref']),
                    bp03_effect_auth_ref=str(cb['bp03_effect_auth_ref']),
                    bp04_admission_ref=str(cb['bp04_admission_ref']),
                    provider_id=conn_id,
                    connection_revision=cfg_rev,
                    endpoint_origin=str(cb['endpoint_origin']),
                    executor_identity=str(cb['executor_identity']),
                    remote_workspace_id=str(persisted_binding['remote_workspace_id']),
                    remote_generation=rgen,
                    fencing_token=int(persisted_binding['fencing_token']),
                )
            except SandboxStateConflictError:
                existing_obs = sbx_store.list_cleanup_obligations(tenant_id=tenant_id, session_id=session_id)
                ob = next(
                    (
                        o for o in existing_obs
                        if o['binding_id'] == persisted_binding['binding_id']
                        and int(o['allocation_gen']) == int(persisted_binding['allocation_gen'])
                    ),
                    None,
                )
            neutral_status = 'deferred_erasure_job'
            handoff_id = str(ob['obligation_id']) if ob is not None else ''
            if ob is not None:
                maint = SandboxMaintenanceCoordinator(self)
                auth_ok, _ = maint._verify_cleanup_authorization_chain(sbx_store, ob, conn, now=time.time())
                if ob['status'] == 'pending' and auth_ok and conn is not None:
                    try:
                        ob = sbx_store.claim_cleanup_dispatch(obligation_id=ob['obligation_id'])
                        adapter = self._build_neutral_adapter_for_connection(tenant_id, conn)
                        destroy_res = adapter.destroy_workspace(
                            str(persisted_binding['remote_workspace_id']),
                            expected_generation=rgen,
                            fencing_token=int(persisted_binding['fencing_token']),
                            operation_id=ob['obligation_id'],
                            cleanup_binding_id=str(cb['cleanup_binding_id']),
                            bp04_admission_ref=str(cb['bp04_admission_ref']),
                            bp03_effect_auth_ref=str(cb['bp03_effect_auth_ref']),
                        )
                        verified = SandboxMaintenanceCoordinator._verify_cleanup_receipt_match(ob, destroy_res)
                        ob = sbx_store.mark_cleanup_outcome(
                            obligation_id=ob['obligation_id'],
                            verified_deleted=verified,
                            http_status=destroy_res.get('http_status'),
                            deletion_receipt_id=str(destroy_res.get('deletion_receipt_id') or '') if verified else '',
                            error_code='' if verified else 'cleanup-receipt-verification-failed',
                        )
                    except SandboxBoundaryError as exc:
                        ob = sbx_store.mark_cleanup_outcome(
                            obligation_id=ob['obligation_id'],
                            verified_deleted=False,
                            http_status=exc.status_code if exc.status_code != 503 else None,
                            error_code=exc.error_code,
                        )
                    except Exception as exc:
                        ob = sbx_store.mark_cleanup_outcome(
                            obligation_id=ob['obligation_id'],
                            verified_deleted=False,
                            http_status=None,
                            error_code=type(exc).__name__,
                        )
                if ob['status'] == 'completed':
                    sbx_store.update_binding_state(
                        tenant_id=tenant_id, session_id=session_id,
                        new_state='revoked', expected_allocation_gen=persisted_binding['allocation_gen'],
                    )
                    neutral_status = 'destroyed'
                else:
                    if persisted_binding['state'] != 'draining':
                        try:
                            sbx_store.update_binding_state(
                                tenant_id=tenant_id, session_id=session_id,
                                new_state='draining', expected_allocation_gen=persisted_binding['allocation_gen'],
                            )
                        except Exception:
                            pass
                    pending_refs.append({'kind': 'cleanup_obligation', 'id': ob['obligation_id'], 'state': 'pending'})
                    erasure_errors.append(ob.get('last_error') or 'neutral-cleanup-reconciling')
            if pending_refs:
                if store is None:
                    return 'handoff_failed', ''
                try:
                    jid = store.record_erasure_job(
                        session_id=session_id,
                        workspace_id=ws_id,
                        pending_refs=pending_refs,
                        last_error=';'.join(erasure_errors) or 'sandbox-teardown-deferred',
                    )
                    return 'deferred_erasure_job', jid
                except Exception:
                    return 'handoff_failed', ''
            return neutral_status, handoff_id

        # Legacy composable path: ALL remote calls go strictly through the persisted pre-dispatch job!
        if computer_erasure_error:
            if store is None:
                return 'handoff_failed', ''
            fallback_refs = list(pre_delete_refs)
            fallback_refs.append({'kind': 'computer_session', 'id': f'{tenant_id}:{session_id}', 'state': 'pending', 'error': computer_erasure_error})
            try:
                jid = store.record_erasure_job(
                    session_id=session_id,
                    workspace_id=ws_id,
                    pending_refs=fallback_refs,
                    last_error=';'.join([*erasure_errors, computer_erasure_error]),
                )
                return 'deferred_erasure_job', jid
            except Exception:
                return 'handoff_failed', ''

        claimed_job = erase_res.get('erasure_job')
        if failed_disk_paths:
            disk_refs = [classify_failed_computer_path(p) for p in failed_disk_paths]
            if claimed_job is not None and store is not None:
                merged_refs = list(claimed_job.get('pending_refs') or []) + disk_refs
                claimed_job['pending_refs'] = merged_refs
                pg_mode = getattr(self, '_agent_postgres_dsn', None) is not None
                upd_kw: Dict[str, Any] = dict(
                    job_id=claimed_job['job_id'],
                    claim_owner=claimed_job['claim_owner'],
                    claim_epoch=int(claimed_job['claim_epoch']),
                    pending_refs=merged_refs,
                    status='retrying',
                    last_error='local-asset-unlink-failed',
                )
                if pg_mode:
                    upd_kw['tenant_id'] = tenant_id
                store.update_erasure_job_progress(**upd_kw)
            elif store is not None:
                merged_fallback = list(pre_delete_refs) + disk_refs
                merged_errs = ';'.join([*erasure_errors, 'local-asset-unlink-failed'])
                try:
                    jid = store.record_erasure_job(
                        session_id=session_id,
                        workspace_id=ws_id,
                        pending_refs=merged_fallback,
                        last_error=merged_errs,
                    )
                    return 'deferred_erasure_job', jid
                except Exception:
                    return 'handoff_failed', ''

        if claimed_job is None:
            if pre_delete_refs and store is not None:
                try:
                    jid = store.record_erasure_job(
                        session_id=session_id,
                        workspace_id=ws_id,
                        pending_refs=list(pre_delete_refs),
                        last_error=';'.join(erasure_errors) or 'sandbox-teardown-deferred',
                    )
                    return 'deferred_erasure_job', jid
                except Exception:
                    return 'handoff_failed', ''
            if not self._sandbox_provider.is_configured():
                return 'not_configured', ''
            return 'not_found', ''

        assert store is not None
        had_ws_ref = any(r.get('kind') == 'workspace_legacy' for r in (claimed_job.get('pending_refs') or []))
        job_id = str(claimed_job['job_id'])
        if not self._sandbox_provider.is_configured():
            # Release claim back to pending for deferred recovery once configured
            pg_mode = getattr(self, '_agent_postgres_dsn', None) is not None
            rel_kw: Dict[str, Any] = dict(
                job_id=job_id,
                claim_owner=claimed_job['claim_owner'],
                claim_epoch=int(claimed_job['claim_epoch']),
                pending_refs=list(claimed_job.get('pending_refs') or []),
                status='pending',
                last_error='sandbox-not-configured',
            )
            if pg_mode:
                rel_kw['tenant_id'] = tenant_id
            store.update_erasure_job_progress(**rel_kw)
            return 'deferred_erasure_job', job_id

        outcome = SandboxMaintenanceCoordinator(self).execute_claimed_erasure_job(store, claimed_job)
        if outcome == 'completed':
            if sbx_store is not None and hasattr(sbx_store, 'revoke_session_slot_grants'):
                try:
                    sbx_store.revoke_session_slot_grants(tenant_id=tenant_id, session_id=session_id)
                except Exception:
                    pass
            return ('destroyed' if had_ws_ref else 'not_found'), job_id
        return 'deferred_erasure_job', job_id

    def _mark_session_sandbox_bound(
        self,
        tenant_id: str,
        session_id: str,
        *,
        workspace_id: str,
        network_policy_ref: Optional[str] = None,
        reset: bool = False,
        remote_generation: Optional[int] = None,
    ) -> None:
        key = (tenant_id, session_id)
        adapter_kind = (
            'legacy_composable'
            if isinstance(self._sandbox_provider, ShellEchoSandboxAdapter)
            else str(getattr(self._sandbox_provider, 'adapter_kind', 'legacy_composable'))
        )
        if adapter_kind not in ('legacy_composable', 'shell_echo_provider', 'neutral_http'):
            adapter_kind = 'legacy_composable'
        guarantee_tier = str(getattr(self._sandbox_provider, 'guarantee_tier', 'single_dispatch_attempt'))
        if guarantee_tier not in ('single_dispatch_attempt', 'reconcilable_exec', 'durable_dedup_exec'):
            guarantee_tier = 'single_dispatch_attempt'
        fencing_proven = bool(getattr(self._sandbox_provider, 'endpoint_fencing_proven', False))
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        existing_db = store.get_binding(tenant_id=tenant_id, session_id=session_id)
        eff_np = (
            network_policy_ref
            if network_policy_ref is not None
            else (existing_db['network_policy_ref'] if existing_db is not None else '')
        )
        rgen_val = parse_uint64_text(remote_generation) if remote_generation is not None else None
        if existing_db is not None and not reset:
            st = str(existing_db['state'])
            if st == 'workspace_lost':
                raise SandboxBoundaryError(
                    409,
                    'sandbox-workspace-lost',
                    f'workspace {workspace_id} was lost after binding; explicit reset=true required',
                )
            if st == 'revoked':
                raise SandboxBoundaryError(
                    409,
                    'sandbox-workspace-revoked',
                    f'workspace {workspace_id} was destroyed/revoked; explicit re-provision required',
                )
            if st in ('hibernating', 'hibernated', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st}')
            if st == 'allocating':
                store.update_binding_state(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    new_state='active',
                    expected_allocation_gen=existing_db['allocation_gen'],
                    remote_workspace_id=workspace_id,
                    remote_generation=rgen_val,
                )
            else:
                # Already active: touch activity (throttled) and persist newly observed remote_generation if higher
                if rgen_val is not None and rgen_val > int(existing_db.get('remote_generation') or 0):
                    store.update_binding_state(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        new_state='active',
                        expected_allocation_gen=existing_db['allocation_gen'],
                        remote_workspace_id=workspace_id,
                        remote_generation=rgen_val,
                    )
                elif hasattr(store, 'touch_binding_activity'):
                    store.touch_binding_activity(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        min_interval_seconds=30.0,
                    )
        elif reset:
            binding = store.rebind_after_reset(
                tenant_id=tenant_id,
                session_id=session_id,
                connection_id=self._sandbox_provider.provider_name(),
                connection_revision=1,
                adapter_kind=adapter_kind,
                approved_profiles=['workspace'],
                network_policy_ref=eff_np,
                guarantee_tier=guarantee_tier,
                endpoint_fencing_proven=fencing_proven,
                remote_workspace_id=workspace_id,
                remote_generation=rgen_val or 0,
            )
            store.update_binding_state(
                tenant_id=tenant_id,
                session_id=session_id,
                new_state='active',
                expected_allocation_gen=binding['allocation_gen'],
                remote_workspace_id=workspace_id,
                remote_generation=rgen_val,
            )
        else:
            binding, _ = store.claim_or_get_binding(
                tenant_id=tenant_id,
                session_id=session_id,
                connection_id=self._sandbox_provider.provider_name(),
                connection_revision=1,
                adapter_kind=adapter_kind,
                approved_profiles=['workspace'],
                network_policy_ref=eff_np,
                guarantee_tier=guarantee_tier,
                endpoint_fencing_proven=fencing_proven,
                remote_workspace_id=workspace_id,
            )
            store.update_binding_state(
                tenant_id=tenant_id,
                session_id=session_id,
                new_state='active',
                expected_allocation_gen=binding['allocation_gen'],
                remote_workspace_id=workspace_id,
                remote_generation=rgen_val,
            )
        with self._sandbox_grants_lock:
            existing = self._sandbox_bound_sessions.get(key) or {}
            self._sandbox_bound_sessions[key] = {
                'workspace_id': workspace_id,
                'state': 'bound',
                'bound_at': existing.get('bound_at', time.time()),
                'updated_at': time.time(),
            }
            if network_policy_ref is not None:
                self._sandbox_session_network_policies[key] = network_policy_ref

    def _clear_session_sandbox_binding(
        self,
        tenant_id: str,
        session_id: str,
        *,
        expected_adapter_kind: Optional[str] = None,
    ) -> None:
        key = (tenant_id, session_id)
        store = self._get_sandbox_state_store(create=False)
        if store is not None:
            existing_db = store.get_binding(tenant_id=tenant_id, session_id=session_id)
            if (
                existing_db is not None
                and existing_db['state'] not in ('revoked', 'workspace_lost')
                and (expected_adapter_kind is None or existing_db.get('adapter_kind') == expected_adapter_kind)
            ):
                store.update_binding_state(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    new_state='revoked',
                    expected_allocation_gen=existing_db['allocation_gen'],
                )
        with self._sandbox_grants_lock:
            self._sandbox_bound_sessions.pop(key, None)
            self._sandbox_session_network_policies.pop(key, None)

    def _is_session_sandbox_bound(self, tenant_id: str, session_id: str) -> bool:
        with self._sandbox_grants_lock:
            if (tenant_id, session_id) in self._sandbox_bound_sessions:
                return True
        store = self._get_sandbox_state_store(create=False)
        if store is not None:
            existing_db = store.get_binding(tenant_id=tenant_id, session_id=session_id)
            if existing_db is not None and existing_db['state'] in (
                'allocating', 'active', 'hibernating', 'hibernated', 'hydrating', 'workspace_lost'
            ):
                return True
        return False

    def _handle_bound_workspace_404(
        self,
        tenant_id: str,
        session_id: str,
        *,
        workspace_id: str,
        auto_hydrate: bool = False,
        raise_on_lost: bool = True,
        confirm_missing: bool = True,
        principal_id: str = 'system:hydrate',
    ) -> str:
        """Disambiguate a 404: resource-level 404 vs verified out-of-band hibernation vs confirmed workspace_lost."""
        key = (tenant_id, session_id)
        store = self._get_sandbox_state_store(create=False)
        persisted = store.get_binding(tenant_id=tenant_id, session_id=session_id) if store is not None else None
        if persisted is not None:
            st = str(persisted['state'])
            if st == 'hibernated':
                if auto_hydrate:
                    self._hydrate_binding_internal(tenant_id, session_id, principal_id=principal_id)
                    return 'hydrated'
                return 'hibernated'
            if st in ('hibernating', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st}')
            if st == 'workspace_lost':
                if raise_on_lost:
                    raise SandboxBoundaryError(
                        409,
                        'sandbox-workspace-lost',
                        f'workspace {workspace_id} was lost after binding; explicit reset required',
                    )
                return 'workspace_lost'
            if st == 'revoked':
                if raise_on_lost:
                    raise SandboxBoundaryError(
                        409,
                        'sandbox-workspace-revoked',
                        f'workspace {workspace_id} was destroyed/revoked; explicit re-provision required',
                    )
                return 'revoked'

        with self._sandbox_grants_lock:
            in_mem = self._sandbox_bound_sessions.get(key)
        was_bound = (
            in_mem is not None
            or (persisted is not None and persisted['state'] in ('allocating', 'active'))
        )

        # Confirm workspace itself is missing before treating a slot/file/exec 404 as workspace loss!
        if confirm_missing and self._sandbox_provider.is_configured():
            try:
                self._sandbox_provider.inspect_workspace(workspace_id)
                return 'workspace_alive'
            except SandboxBoundaryError as insp_exc:
                if insp_exc.status_code != 404:
                    raise

        if not was_bound:
            return 'not_bound'

        # Check verified out-of-band upstream hibernation BEFORE declaring `workspace_lost`!
        # NEVER swallow 5xx/timeout/conflict/frozen/ValueError into `workspace_lost`!
        observed_hibernated = False
        get_hib_fn = getattr(self._sandbox_provider, 'get_hibernation_status', None)
        if callable(get_hib_fn) and self._sandbox_provider.is_configured():
            try:
                hstat = get_hib_fn(workspace_id)
            except SandboxBoundaryError as hib_exc:
                if hib_exc.status_code not in (404, 501):
                    raise
                hstat = None
            if hstat is not None:
                if not isinstance(hstat, Mapping):
                    raise SandboxBoundaryError(502, 'sandbox-invalid-hibernation-payload')
                hstate = str(hstat.get('state') or '').upper()
                if hstate in ('HIBERNATING', 'HYDRATING'):
                    raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'remote_state={hstate}')
                elif hstate == 'HIBERNATED':
                    raw_hgen = hstat.get('hibernation_generation')
                    hgen = parse_uint64_text(raw_hgen) if raw_hgen is not None else 0
                    if hgen <= 0:
                        raise SandboxBoundaryError(502, 'sandbox-invalid-hibernation-payload')
                    raw_rgen = hstat.get('workspace_generation') if hstat.get('workspace_generation') is not None else hstat.get('generation')
                    obs_rgen = parse_uint64_text(raw_rgen) if raw_rgen is not None else None
                    if store is not None and persisted is not None and persisted['state'] == 'active':
                        store.record_observed_hibernation(
                            tenant_id=tenant_id,
                            session_id=session_id,
                            expected_allocation_gen=persisted['allocation_gen'],
                            hibernation_gen=hgen,
                            remote_generation=obs_rgen if (obs_rgen is not None and obs_rgen > 0) else None,
                        )
                        self._invalidate_sandbox_env_cache(tenant_id, session_id)
                        with self._sandbox_grants_lock:
                            self._sandbox_bound_sessions[key] = {
                                'workspace_id': workspace_id,
                                'state': 'hibernated',
                                'bound_at': (in_mem or {}).get('bound_at', persisted['created_at']),
                                'updated_at': time.time(),
                            }
                        observed_hibernated = True
                elif hstate == 'NONE':
                    pass
                else:
                    # Ambiguous/unknown hibernation status MUST NOT degrade into terminal `workspace_lost`!
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-hibernation-status-ambiguous',
                        f'unexpected hibernation state={hstate or "empty"}',
                    )

        if observed_hibernated:
            if auto_hydrate:
                # Run hydration OUTSIDE any try/except so `outcome_unknown` NEVER degrades to `workspace_lost`!
                self._hydrate_binding_internal(tenant_id, session_id, principal_id=principal_id)
                return 'hydrated'
            return 'hibernated'

        # Confirmed workspace loss: persist `workspace_lost` durably to SandboxStateStore AND memory!
        self._invalidate_sandbox_env_cache(tenant_id, session_id)
        with self._sandbox_grants_lock:
            if in_mem is not None:
                in_mem['state'] = 'workspace_lost'
                in_mem['updated_at'] = time.time()
            else:
                self._sandbox_bound_sessions[key] = {
                    'workspace_id': workspace_id,
                    'state': 'workspace_lost',
                    'bound_at': persisted['created_at'] if persisted else time.time(),
                    'updated_at': time.time(),
                }
        if store is not None and persisted is not None and persisted['state'] != 'workspace_lost':
            store.update_binding_state(
                tenant_id=tenant_id,
                session_id=session_id,
                new_state='workspace_lost',
                expected_allocation_gen=persisted['allocation_gen'],
            )
        if raise_on_lost:
            raise SandboxBoundaryError(
                409,
                'sandbox-workspace-lost',
                f'workspace {workspace_id} was lost after binding; explicit reset required',
            )
        return 'workspace_lost'

    def _fail_if_session_sandbox_lost(self, tenant_id: str, session_id: str, *, workspace_id: str) -> None:
        self._handle_bound_workspace_404(
            tenant_id,
            session_id,
            workspace_id=workspace_id,
            auto_hydrate=False,
            raise_on_lost=True,
        )

    def _get_session_network_policy(self, tenant_id: str, session_id: str) -> Optional[str]:
        with self._sandbox_grants_lock:
            if (tenant_id, session_id) in self._sandbox_session_network_policies:
                return self._sandbox_session_network_policies[(tenant_id, session_id)]
        store = self._get_sandbox_state_store(create=False)
        if store is not None:
            persisted = store.get_binding(tenant_id=tenant_id, session_id=session_id)
            if persisted is not None and persisted['state'] in ('allocating', 'active', 'workspace_lost'):
                np_val = persisted.get('network_policy_ref')
                if isinstance(np_val, str) and np_val:
                    return np_val
        return None

    def _build_neutral_sandbox_view(
        self,
        tenant_id: str,
        session_id: str,
        *,
        attached: bool,
        workspace: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        with self._sandbox_grants_lock:
            binding = dict(self._sandbox_bound_sessions.get((tenant_id, session_id)) or {})
        sbx_store = self._get_sandbox_state_store(create=False)
        persisted = sbx_store.get_binding(tenant_id=tenant_id, session_id=session_id) if sbx_store is not None else None
        if persisted is not None and persisted['state'] != 'revoked':
            if not binding or persisted.get('adapter_kind') in ('shell_echo_provider', 'neutral_http'):
                binding = dict(persisted)

        # Apply live effective policy AND active Neutral connection metadata.
        # NEVER fall back to legacy provider identity when the session is bound to a Neutral connection!
        is_neutral_binding = bool(
            persisted is not None
            and persisted.get('adapter_kind') in ('shell_echo_provider', 'neutral_http')
        )
        policy_failed = False
        eff: Optional[EffectiveCapabilityPolicy] = None
        try:
            eff = self._resolve_effective_capability_policy(tenant_id, session_id=session_id)
        except Exception:
            policy_failed = True
        neutral_conn: Optional[Dict[str, Any]] = None
        neutral_conn_unavailable = False
        if not policy_failed:
            try:
                neutral_conn = self._resolve_session_neutral_connection(
                    tenant_id,
                    session_id,
                    requested_connection_id=(eff.default_sandbox_connection_id if eff is not None else None),
                )
            except Exception:
                neutral_conn = None
                if is_neutral_binding:
                    neutral_conn_unavailable = True

        def _policy_allows(profile_or_ref: str) -> bool:
            if policy_failed:
                return False
            if eff is None or not eff.enforced:
                return True
            if not eff.sandbox_enabled:
                return False
            return eff.allows_sandbox_profile(profile_or_ref)

        binding_state = str(binding.get('state') or '')
        if binding_state == 'workspace_lost':
            ws_state = 'workspace_lost'
        elif binding_state in ('hibernating', 'hibernated', 'hydrating', 'draining'):
            ws_state = binding_state
        elif attached:
            ws_state = 'attached'
        else:
            ws_state = 'unallocated'

        if is_neutral_binding and (neutral_conn is None or neutral_conn_unavailable or policy_failed):
            assert persisted is not None
            raw_conn = (
                sbx_store.get_connection(tenant_id=tenant_id, connection_id=str(persisted.get('connection_id') or ''))
                if sbx_store is not None
                else None
            )
            return {
                'provider': str(persisted.get('connection_id') or ''),
                'adapter_kind': str(persisted.get('adapter_kind') or 'neutral_http'),
                'workspace_state': ws_state,
                'connection_state': str((raw_conn or {}).get('state') or 'unavailable'),
                'health_status': str((raw_conn or {}).get('health_status') or 'unknown'),
                'guarantee_tier': str((raw_conn or persisted).get('guarantee_tier') or 'single_dispatch_attempt'),
                'endpoint_fencing_proven': bool((raw_conn or persisted).get('endpoint_fencing_proven', False)),
                'enabled_profiles': [],
                'available_profile_catalog': [],
                'logical_roots': ['workspace', 'uploads', 'outputs'],
            }

        if neutral_conn is not None:
            approved_set = {
                resolve_capability_ref(str(p)).canonical_ref
                for p in (neutral_conn.get('approved_profiles') or ())
                if isinstance(p, str) and p.strip()
            }
            bound_profs = binding.get('approved_profiles') if isinstance(binding.get('approved_profiles'), (list, tuple)) else ()
            candidate_enabled: List[str] = []
            for p in bound_profs:
                try:
                    cref = resolve_capability_ref(str(p)).canonical_ref
                except ValueError:
                    continue
                if cref in approved_set and _policy_allows(cref) and cref not in candidate_enabled:
                    candidate_enabled.append(cref)
            if attached:
                ws_ref = resolve_capability_ref('workspace').canonical_ref
                if ws_ref in approved_set and _policy_allows(ws_ref) and ws_ref not in candidate_enabled:
                    candidate_enabled.insert(0, ws_ref)
            avail_catalog = sorted(
                alias
                for alias, spec in SANDBOX_CAPABILITY_CATALOG.items()
                if spec.ref.canonical_ref in approved_set and _policy_allows(spec.ref.canonical_ref)
            )
            return {
                'provider': str(neutral_conn.get('connection_id') or ''),
                'adapter_kind': str(neutral_conn.get('adapter_kind') or 'neutral_http'),
                'workspace_state': ws_state,
                'guarantee_tier': str(neutral_conn.get('guarantee_tier') or 'single_dispatch_attempt'),
                'endpoint_fencing_proven': bool(neutral_conn.get('endpoint_fencing_proven', False)),
                'enabled_profiles': candidate_enabled,
                'available_profile_catalog': avail_catalog,
                'logical_roots': ['workspace', 'uploads', 'outputs'],
            }

        raw_caps: List[str] = []
        if isinstance(workspace, Mapping):
            ws_slots = workspace.get('slots')
            if isinstance(ws_slots, list):
                for item in ws_slots:
                    if is_workspace_slot_ready(item):
                        cap_val = item.get('capability') or item.get('id')
                        if isinstance(cap_val, str) and cap_val.strip():
                            raw_caps.append(cap_val.strip())
        legacy_slot_map = {
            'coding': ('exec', 'files', 'code_interpreter'),
            'office': ('exec', 'code_interpreter', 'document_render'),
            'full': ('exec', 'files', 'code_interpreter', 'browser', 'observation', 'takeover', 'recording'),
            'browser': ('browser', 'observation', 'takeover'),
            'desktop': ('observation', 'takeover', 'recording'),
        }
        enabled_profiles: List[str] = []
        for cap_name in raw_caps:
            mapped_aliases = legacy_slot_map.get(cap_name, (cap_name,))
            for alias in mapped_aliases:
                try:
                    ref = resolve_capability_ref(alias)
                except ValueError:
                    continue
                if _policy_allows(ref.canonical_ref) and ref.canonical_ref not in enabled_profiles:
                    enabled_profiles.append(ref.canonical_ref)
        ws_ref = resolve_capability_ref('workspace').canonical_ref
        if attached and _policy_allows(ws_ref) and ws_ref not in enabled_profiles:
            enabled_profiles.insert(0, ws_ref)
        avail_catalog = sorted(
            alias
            for alias, spec in SANDBOX_CAPABILITY_CATALOG.items()
            if _policy_allows(spec.ref.canonical_ref)
        )
        adapter_kind = (
            'legacy_composable'
            if isinstance(self._sandbox_provider, ShellEchoSandboxAdapter)
            else str(getattr(self._sandbox_provider, 'adapter_kind', 'custom'))
        )
        return {
            'provider': self._sandbox_provider.provider_name(),
            'adapter_kind': adapter_kind,
            'workspace_state': ws_state,
            'guarantee_tier': str(getattr(self._sandbox_provider, 'guarantee_tier', 'best_effort_ephemeral')),
            'endpoint_fencing_proven': bool(getattr(self._sandbox_provider, 'endpoint_fencing_proven', False)),
            'enabled_profiles': enabled_profiles,
            'available_profile_catalog': avail_catalog,
            'logical_roots': ['workspace', 'uploads', 'outputs'],
        }

    def _safe_list_network_policies(self) -> List[Dict[str, Any]]:
        if not self._sandbox_provider.is_configured():
            return []
        list_fn = getattr(self._sandbox_provider, 'list_network_policies', None)
        if not callable(list_fn):
            return []
        try:
            raw = list_fn()
            if not isinstance(raw, list):
                return []
            out: List[Dict[str, Any]] = []
            for item in raw:
                if not isinstance(item, dict) or not isinstance(item.get('ref'), str):
                    continue
                out.append({
                    'ref': item['ref'],
                    'mode': str(item.get('mode') or 'allowlist'),
                    'allowed_hosts': list(item.get('allowed_hosts') or []),
                    'denied_hosts': list(item.get('denied_hosts') or []),
                    'allowed_ports': list(item.get('allowed_ports') or []),
                    'allow_redirects': bool(item.get('allow_redirects', False)),
                })
            return out
        except SandboxBoundaryError:
            return []

    def _default_network_policy_ref(self) -> Optional[str]:
        val = getattr(self._sandbox_provider, 'default_network_policy_ref', None)
        return val if isinstance(val, str) and val.strip() else None

    @staticmethod
    def _canonical_endpoint_origin(endpoint_url: str) -> str:
        parsed = urlparse.urlsplit(str(endpoint_url or '').strip())
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise ValueError('sandbox-connection-invalid-endpoint-url')
        return f'{parsed.scheme.lower()}://{parsed.netloc.lower()}'

    def _build_neutral_adapter_for_connection(
        self,
        tenant_id: str,
        conn: Mapping[str, Any],
    ) -> NeutralSandboxWorkspacePort:
        kind = str(conn.get('adapter_kind') or '')
        endpoint_url = str(conn['endpoint_url'])
        canonical_origin = self._canonical_endpoint_origin(endpoint_url)
        # P0-1: Enforce strict origin == service_identity binding so secrets can never be redirected!
        if str(conn.get('service_identity') or '').strip().lower() != canonical_origin:
            raise PermissionError('sandbox-service-identity-origin-mismatch')
        secret_id = conn.get('logical_secret_id')
        cleanup_secret_id: Optional[str] = None
        if isinstance(secret_id, str) and secret_id:
            if self._agent_postgres_dsn is not None and not getattr(self._secret_registry, 'is_shared', False):
                raise PermissionError('shared-secret-resolver-unavailable')
            cand = f'{secret_id}-cleanup'
            try:
                self._secret_registry.describe_secret(cand)
                cleanup_secret_id = cand
            except KeyError:
                cleanup_secret_id = None
        common = dict(
            base_url=endpoint_url,
            egress_policy=self._sandbox_egress_policy,
            tenant_id=tenant_id,
            service_identity=canonical_origin,
            secret_resolver=self._secret_registry if secret_id else None,
            logical_secret_id=secret_id,
            cleanup_logical_secret_id=cleanup_secret_id,
        )
        if kind == 'shell_echo_provider':
            return ShellEchoProviderAdapter(**common)
        if kind == 'neutral_http':
            return NeutralHttpSandboxAdapter(**common)
        raise ValueError(f'sandbox-unsupported-neutral-adapter:{kind}')

    def _load_authoritative_ctk_evidence(
        self,
        store: Optional[Any],
        tenant_id: str,
        connection_id: str,
        config_version: int,
    ) -> Optional[Mapping[str, Any]]:
        """Read persistent CTK evidence authoritatively: when DB store exists and returns None, evict stale cache!"""
        key = (tenant_id, connection_id, config_version)
        if store is not None and hasattr(store, 'get_ctk_evidence'):
            db_ev = store.get_ctk_evidence(
                tenant_id=tenant_id, connection_id=connection_id, config_version=config_version
            )
            if db_ev is None:
                self._verified_sandbox_ctk_evidence.pop(key, None)
                return None
            self._verified_sandbox_ctk_evidence[key] = dict(db_ev)
            return db_ev
        return self._verified_sandbox_ctk_evidence.get(key)

    def _verify_connection_execution_admission(self, conn: Mapping[str, Any]) -> None:
        if conn['state'] != 'active':
            raise PermissionError(f'sandbox-connection-not-active:{conn["state"]}')
        health = str(conn.get('health_status') or '')
        if health != 'healthy':
            raise PermissionError(f'sandbox-connection-unhealthy:{health or "unknown"}')
        tid = str(conn.get('tenant_id') or '')
        cid = str(conn.get('connection_id') or '')
        cfg_rev = int(conn.get('config_revision', conn.get('version', 1)))
        store = self._get_sandbox_state_store(create=False)
        ctk_ev = self._load_authoritative_ctk_evidence(store, tid, cid, cfg_rev) if (tid and cid) else None
        ep_ev = ctk_ev.get('endpoint_evidence') if isinstance(ctk_ev, Mapping) else None
        if (
            not isinstance(ctk_ev, Mapping)
            or ctk_ev.get('all_required_passed') is not True
            or ctk_ev.get('endpoint_fencing_proven') is not True
            or not isinstance(ep_ev, Mapping)
            or ep_ev.get('cleanup_auth_rejected') is not True
            or ep_ev.get('cleanup_receipt_proven') is not True
        ):
            raise PermissionError('sandbox-connection-ctk-evidence-invalidated')
        adm = evaluate_sandbox_admission(
            guarantee_tier=str(conn['guarantee_tier']),
            endpoint_fencing_proven=bool(conn['endpoint_fencing_proven']),
            formal_admitted=bool(conn.get('formal_admitted', False)),
            tenant_explicit_grant=bool(conn.get('tenant_explicit_grant', False)),
            adapter_kind=str(conn['adapter_kind']),
        )
        if not adm.business_execution_allowed:
            raise PermissionError(f'sandbox-connection-admission-denied:{adm.reason}')

    def _resolve_session_neutral_connection(
        self,
        tenant_id: str,
        session_id: str,
        *,
        requested_connection_id: Optional[str] = None,
        for_execution: bool = True,
        allow_rebind: bool = False,
    ) -> Optional[Dict[str, Any]]:
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            if requested_connection_id:
                raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{requested_connection_id}')
            return None
        # Strict single-provider routing: check existing non-revoked persistent binding FIRST so
        # a bound session never silently switches providers or falls back to legacy `_sandbox_provider`.
        binding = store.get_binding(tenant_id=tenant_id, session_id=session_id)
        if binding is not None and binding['state'] != 'revoked' and not allow_rebind:
            b_kind = str(binding.get('adapter_kind') or '')
            if b_kind in ('shell_echo_provider', 'neutral_http'):
                if requested_connection_id and requested_connection_id != binding['connection_id']:
                    raise SandboxStateConflictError(
                        'sandbox-binding-connection-mismatch',
                        f'bound={binding["connection_id"]} requested={requested_connection_id}',
                    )
                conn = store.get_connection(tenant_id=tenant_id, connection_id=binding['connection_id'])
                if conn is None:
                    raise PermissionError('sandbox-connection-missing-for-bound-session')
                if for_execution:
                    # Bound session must NEVER execute on a disabled/reconfigured/unadmitted connection!
                    if conn['state'] != 'active':
                        raise PermissionError(f'sandbox-connection-not-active:{conn["state"]}')
                    conn_cfg_rev = int(conn.get('config_revision', conn['version']))
                    if int(binding['connection_revision']) != conn_cfg_rev:
                        raise PermissionError('sandbox-connection-revision-changed-rebind-required')
                    self._verify_connection_execution_admission(conn)
                return conn
            if b_kind == 'legacy_composable':
                if requested_connection_id:
                    raise SandboxStateConflictError(
                        'sandbox-binding-connection-mismatch',
                        f'bound=legacy_composable requested={requested_connection_id}',
                    )
                return None

        if requested_connection_id:
            conn = store.get_connection(tenant_id=tenant_id, connection_id=requested_connection_id)
            if conn is None:
                raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{requested_connection_id}')
            if for_execution:
                self._verify_connection_execution_admission(conn)
            return conn
        if not self._sandbox_provider.is_configured():
            active = [
                c for c in store.list_connections(tenant_id=tenant_id, include_archived=False)
                if c['state'] == 'active' and c['adapter_kind'] in ('shell_echo_provider', 'neutral_http')
            ]
            if active:
                chosen = next((c for c in active if c['connection_id'] == 'default'), active[0])
                if for_execution:
                    self._verify_connection_execution_admission(chosen)
                return chosen
        return None

    def admit_sandbox_connection(
        self,
        tenant_id: str,
        connection_id: str,
        expected_version: int,
        *,
        approved_by: str,
        note: str = '',
    ) -> Dict[str, Any]:
        """Record server-side formal admission approval separately from CTK behavioral evidence (P0-2/P1-06)."""
        t_tenant = _validate_identifier(tenant_id, 'tenant_id')
        cid = _validate_identifier(connection_id, 'connection_id')
        if not approved_by or not approved_by.strip():
            raise ValueError('sandbox-admission-approver-required')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('sandbox-connection-expected-version-required')
        store = self._get_sandbox_state_store(create=False)
        conn = store.get_connection(tenant_id=t_tenant, connection_id=cid) if store is not None else None
        if conn is not None:
            if int(conn['version']) != expected_version:
                raise SandboxStateConflictError(
                    'sandbox-connection-version-mismatch', f'expected={expected_version} actual={conn["version"]}'
                )
            cfg_rev = int(conn.get('config_revision', conn['version']))
        else:
            cfg_rev = int(expected_version)
        ctk_ev = self._load_authoritative_ctk_evidence(store, t_tenant, cid, cfg_rev)
        if (
            not isinstance(ctk_ev, Mapping)
            or ctk_ev.get('all_required_passed') is not True
            or ctk_ev.get('endpoint_fencing_proven') is not True
        ):
            raise PermissionError('sandbox-admission-requires-verified-ctk-fencing')
        rec = {
            'tenant_id': t_tenant,
            'connection_id': cid,
            'version': int(expected_version),
            'config_revision': cfg_rev,
            'approved_by': approved_by.strip(),
            'note': str(note or '')[:256],
            'admitted_at': time.time(),
        }
        self._admitted_sandbox_connections[(t_tenant, cid, cfg_rev)] = rec
        persist_store = self._get_sandbox_state_store(create=True)
        if persist_store is not None and hasattr(persist_store, 'record_formal_admission'):
            persist_store.record_formal_admission(
                tenant_id=t_tenant,
                connection_id=cid,
                config_version=cfg_rev,
                admission=rec,
                admitted_by=approved_by.strip(),
            )
        return dict(rec)

    def register_sandbox_secret(
        self,
        logical_secret_id: str,
        *,
        tenant_id: str,
        service_identity: str,
        purpose: str,
        auth_mode: str,
        secret_value: str,
        allowed_endpoints: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Deployment-bootstrap helper registering a bound logical secret (never exposed as tenant write API)."""
        if self._agent_postgres_dsn is not None and not getattr(self._secret_registry, 'is_shared', False):
            raise PermissionError('shared-secret-resolver-unavailable')
        if not hasattr(self._secret_registry, 'register_secret'):
            raise PermissionError('shared-secret-store-read-only')
        return self._secret_registry.register_secret(
            logical_secret_id,
            tenant_id=tenant_id,
            service_identity=service_identity,
            purpose=purpose,
            auth_mode=auth_mode,
            secret_value=secret_value,
            allowed_endpoints=allowed_endpoints,
        )

    def list_tenant_sandbox_secrets(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        return {
            'tenant_id': t_tenant,
            'secrets': self._secret_registry.list_secret_metadata(tenant_id=t_tenant),
            'maturity': _honest_maturity(),
        }

    def list_tenant_sandbox_connections(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> dict:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._effective_tenant_rbac(t_tenant)
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            if not ({'sandbox:provider:manage', 'sandbox:catalog:discover', 'agent:grant:read'} & perms):
                raise PermissionError('rbac-permission-denied:sandbox:catalog:discover')
            can_manage = 'sandbox:provider:manage' in perms
        else:
            can_manage = True
        store = self._get_sandbox_state_store(create=False)
        eff = self._resolve_effective_capability_policy(t_tenant)
        if eff.enforced and not eff.sandbox_enabled:
            return {
                'tenant_id': t_tenant,
                'sandbox_enabled': False,
                'connections': [],
                'can_manage': can_manage,
                'maturity': _honest_maturity(),
            }
        conns = store.list_connections(tenant_id=t_tenant, include_archived=False) if store is not None else []
        if not can_manage:
            # P1-8: Non-admin callers only receive safe public projection (zero endpoint/secret/error leakage)
            conns = [
                {
                    'connection_id': c['connection_id'],
                    'version': c['version'],
                    'adapter_kind': c['adapter_kind'],
                    'state': c['state'],
                    'health_status': c['health_status'],
                    'guarantee_tier': c['guarantee_tier'],
                    'endpoint_fencing_proven': c['endpoint_fencing_proven'],
                    'approved_profiles': list(c['approved_profiles']),
                }
                for c in conns
                if c['state'] == 'active'
            ]
        return {
            'tenant_id': t_tenant,
            'connections': conns,
            'can_manage': can_manage,
            'maturity': _honest_maturity(),
        }

    def _resolve_sandbox_interaction_policy(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
    ) -> Tuple[SandboxInteractionPolicy, str, int, Optional[dict], Optional[dict]]:
        """Resolve effective interaction policy: app override -> tenant default -> built-in balanced.

        Storage errors propagate explicitly; inheritance occurs ONLY when the app scope row is
        absent or explicitly marked `inherited=True`.
        """
        t_tenant = _validate_identifier(tenant_id, 'tenant_id')
        app_scope_key, clean_app_id = scope_key_for_app(app_id)
        store = self._get_sandbox_state_store(create=False)
        tenant_rec = (
            store.get_interaction_policy(tenant_id=t_tenant, scope_key=TENANT_DEFAULT_SCOPE_KEY)
            if store is not None
            else None
        )
        app_rec = (
            store.get_interaction_policy(tenant_id=t_tenant, scope_key=app_scope_key)
            if (store is not None and clean_app_id is not None)
            else None
        )
        if clean_app_id is not None:
            scope_version = int(app_rec['version']) if app_rec is not None else 0
            if app_rec is not None and not app_rec.get('inherited') and isinstance(app_rec.get('policy'), dict):
                return (
                    SandboxInteractionPolicy.from_payload(app_rec['policy']),
                    'app_override',
                    scope_version,
                    tenant_rec,
                    app_rec,
                )
        else:
            scope_version = int(tenant_rec['version']) if tenant_rec is not None else 0

        if tenant_rec is not None and not tenant_rec.get('inherited') and isinstance(tenant_rec.get('policy'), dict):
            return (
                SandboxInteractionPolicy.from_payload(tenant_rec['policy']),
                'tenant_default',
                scope_version,
                tenant_rec,
                app_rec,
            )
        return (
            SandboxInteractionPolicy.default(),
            'system_default',
            scope_version,
            tenant_rec,
            app_rec,
        )

    def _project_interaction_record(self, rec: Optional[dict], *, can_manage: bool) -> Optional[dict]:
        if rec is None:
            return None
        out = {
            'scope_key': rec['scope_key'],
            'version': rec['version'],
            'schema_version': rec['schema_version'],
            'inherited': bool(rec.get('inherited')),
            'policy': rec.get('policy'),
            'updated_at': rec.get('updated_at'),
        }
        if can_manage:
            out['updated_by'] = rec.get('updated_by', '')
            out['reason'] = rec.get('reason', '')
        return out

    def get_tenant_sandbox_interaction_policy(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        *,
        app_id: Optional[str] = None,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._rbac_policy
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            if not ({'sandbox:provider:manage', 'sandbox:catalog:discover', 'agent:grant:read'} & perms):
                raise PermissionError('rbac-permission-denied:sandbox:catalog:discover')
            can_manage = 'sandbox:provider:manage' in perms
        else:
            can_manage = True

        _, clean_app_id = scope_key_for_app(app_id)
        if clean_app_id is not None:
            cp_store = self._get_capability_policy_store(create=False)
            app_profile = cp_store.get_application_profile(t_tenant, clean_app_id) if cp_store is not None else None
            if app_profile is None:
                raise ControlPlaneNotFoundError(f'application-profile-not-found:{clean_app_id}')

        eff_policy, source, scope_version, tenant_rec, app_rec = self._resolve_sandbox_interaction_policy(
            t_tenant, app_id=clean_app_id,
        )
        return {
            'tenant_id': t_tenant,
            'app_id': clean_app_id,
            'can_manage': can_manage,
            'source': source,
            'scope_version': scope_version,
            'inherited': bool(clean_app_id is not None and (app_rec is None or app_rec.get('inherited'))),
            'effective': eff_policy.to_dict(),
            'tenant_policy': self._project_interaction_record(tenant_rec, can_manage=can_manage),
            'app_policy': self._project_interaction_record(app_rec, can_manage=can_manage),
            'presets': list_interaction_presets(),
            'maturity': _honest_maturity(),
        }

    def put_tenant_sandbox_interaction_policy(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        payload: dict,
        *,
        query_app_id: Optional[str] = None,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('sandbox-interaction-payload-must-be-object')

        # Single authoritative app_id check: reject blank values and query/body conflicts
        body_has_app = 'app_id' in payload and payload.get('app_id') is not None
        raw_body_app = payload.get('app_id') if body_has_app else None
        if body_has_app and (not isinstance(raw_body_app, str) or not raw_body_app.strip()):
            raise ValueError('sandbox-interaction-invalid-app-id')
        if query_app_id is not None and (not isinstance(query_app_id, str) or not query_app_id.strip()):
            raise ValueError('sandbox-interaction-invalid-app-id')
        if body_has_app and query_app_id is not None and raw_body_app.strip() != query_app_id.strip():
            raise ValueError('sandbox-interaction-conflicting-app-id')
        raw_app_id = raw_body_app.strip() if body_has_app else (query_app_id.strip() if query_app_id is not None else None)
        scope_key, clean_app_id = scope_key_for_app(raw_app_id)

        if clean_app_id is not None:
            cp_store = self._get_capability_policy_store(create=False)
            app_profile = cp_store.get_application_profile(t_tenant, clean_app_id) if cp_store is not None else None
            if app_profile is None:
                raise ControlPlaneNotFoundError(f'application-profile-not-found:{clean_app_id}')

        exp_ver = payload.get('expected_version')
        if exp_ver is not None and (type(exp_ver) is not int or exp_ver < 0):
            raise ValueError('sandbox-interaction-invalid-expected-version')

        inherit_flag = payload.get('inherit', False)
        if type(inherit_flag) is not bool:
            raise ValueError('sandbox-interaction-invalid-bool:inherit')
        if inherit_flag and clean_app_id is None:
            raise ValueError('sandbox-interaction-tenant-cannot-inherit')

        raw_reason = payload.get('reason', '')
        if not isinstance(raw_reason, str):
            raise ValueError('sandbox-interaction-invalid-reason')
        reason = raw_reason.strip()[:240]

        policy_input = payload.get('policy') if isinstance(payload.get('policy'), dict) else payload
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        updated_rec = store.upsert_interaction_policy(
            tenant_id=t_tenant,
            scope_key=scope_key,
            policy=None if inherit_flag else policy_input,
            expected_version=exp_ver,
            inherited=inherit_flag,
            updated_by=f'principal:{caller_principal_id}',
            reason=reason,
        )

        cp = self._get_control_plane_store(create=False)
        if cp is not None:
            cp.append_audit_event(
                tenant_id=t_tenant,
                actor_principal_id=caller_principal_id,
                action='tenant.sandbox.interaction_policy.updated',
                request_digest=_cp_canonical_digest(payload),
                payload={
                    'scope_key': scope_key,
                    'app_id': clean_app_id,
                    'version': updated_rec['version'],
                    'inherited': updated_rec['inherited'],
                    'policy': updated_rec['policy'],
                    'reason': reason,
                },
            )

        return self.get_tenant_sandbox_interaction_policy(
            caller_tenant_id, caller_principal_id, t_tenant, app_id=clean_app_id,
        )

    def upsert_tenant_sandbox_connection(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('sandbox-connection-payload-must-be-object')
        conn_id = _validate_identifier(payload.get('connection_id'), 'connection_id')
        adapter_kind = str(payload.get('adapter_kind') or '').strip()
        endpoint_url = str(payload.get('endpoint_url') or '').strip()
        if not endpoint_url:
            raise ValueError('sandbox-connection-endpoint-required')
        # P0-1: Always derive service_identity canonically from endpoint_url origin (reject mismatched overrides)
        canonical_origin = self._canonical_endpoint_origin(endpoint_url)
        raw_si = payload.get('service_identity')
        if raw_si is not None and str(raw_si).strip() and str(raw_si).strip().lower() != canonical_origin:
            raise ValueError('sandbox-connection-service-identity-must-match-endpoint-origin')
        service_identity = canonical_origin
        raw_secret = payload.get('logical_secret_id')
        logical_secret_id = str(raw_secret).strip() if isinstance(raw_secret, str) and raw_secret.strip() else None
        egress_scope = str(payload.get('egress_scope') or 'tenant-default').strip()
        # P0-2: Never trust client-asserted fencing proof or guarantee tier; always start unverified until CTK probe!
        guarantee_tier = 'single_dispatch_attempt'
        fencing_proven = False
        raw_profiles = payload.get('approved_profiles')
        if not isinstance(raw_profiles, list) or not raw_profiles:
            approved_profiles = ['workspace', 'exec']
        else:
            approved_profiles = [str(p) for p in raw_profiles]
        exp_ver = payload.get('expected_version')
        if exp_ver is not None and (type(exp_ver) is not int or exp_ver < 0):
            raise ValueError('sandbox-connection-invalid-expected-version')
        eff = self._resolve_effective_capability_policy(t_tenant)
        if eff.enforced:
            if not eff.sandbox_enabled:
                raise PermissionError('capability-entitlement-denied:sandbox')
            for prof in approved_profiles:
                if not eff.allows_sandbox_profile(prof):
                    raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{prof}')
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        rec = store.upsert_connection(
            tenant_id=t_tenant,
            connection_id=conn_id,
            adapter_kind=adapter_kind,
            endpoint_url=endpoint_url,
            service_identity=service_identity,
            logical_secret_id=logical_secret_id,
            egress_scope=egress_scope,
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=fencing_proven,
            approved_profiles=approved_profiles,
            expected_version=exp_ver,
            state='draft',
            max_connections=eff.max_sandbox_connections if eff.enforced else None,
        )
        if hasattr(store, 'revoke_cleanup_bindings'):
            store.revoke_cleanup_bindings(tenant_id=t_tenant, connection_id=conn_id, reason='connection-reconfigured')
        return {'tenant_id': t_tenant, 'connection': rec, 'maturity': _honest_maturity()}

    def probe_tenant_sandbox_connection(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        connection_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        cid = _validate_identifier(connection_id, 'connection_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        eff = self._resolve_effective_capability_policy(t_tenant)
        if eff.enforced and not eff.sandbox_enabled:
            raise PermissionError('capability-entitlement-denied:sandbox')
        store = self._get_sandbox_state_store(create=False)
        conn = store.get_connection(tenant_id=t_tenant, connection_id=cid) if store is not None else None
        if conn is None or store is None:
            raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{cid}')
        raw_apply = (payload or {}).get('apply_ctk_evidence', True)
        if type(raw_apply) is not bool:
            raise ValueError('sandbox-connection-invalid-apply-ctk-evidence')
        apply_evidence = raw_apply
        adapter = self._build_neutral_adapter_for_connection(t_tenant, conn)
        checked_at = time.time()
        ep_origin = self._canonical_endpoint_origin(str(conn['endpoint_url']))
        exec_id = str(conn.get('service_identity') or ep_origin)
        probe_cfg_rev = int(conn.get('config_revision', conn['version']))
        probe_issued_bindings: List[Tuple[str, str]] = []

        class _StoreBackedCtkCleanupAuthFixture:
            """Issue real persisted CleanupExecutorBindings in an isolated CTK probe namespace (zero hardcoded tokens!)."""

            def _make_refs(self, ws_id: str) -> Tuple[str, str, str]:
                tag = secrets.token_hex(6)
                bind_ref = f'bp03:bind:{t_tenant}:{cid}:r{probe_cfg_rev}:{tag}:{secrets.token_hex(4)}'
                eff_ref = f'bp03:eff:{t_tenant}:{cid}:r{probe_cfg_rev}:{tag}:{secrets.token_hex(4)}'
                adm_ref = f'bp04:adm:{t_tenant}:{cid}:r{probe_cfg_rev}:{tag}'
                return bind_ref, eff_ref, adm_ref

            def issue_valid(self, ws_id: str) -> Tuple[str, str, str]:
                bind_ref, eff_ref, adm_ref = self._make_refs(ws_id)
                probe_cid = f'ctk-probe:{cid}:{secrets.token_hex(6)}'
                rec = store.issue_cleanup_binding(
                    tenant_id=t_tenant,
                    connection_id=probe_cid,
                    provider_id=cid,
                    connection_revision=probe_cfg_rev,
                    endpoint_origin=ep_origin,
                    executor_identity=exec_id,
                    bp03_binding_auth_ref=bind_ref,
                    bp03_effect_auth_ref=eff_ref,
                    bp04_admission_ref=adm_ref,
                    issued_by=f'ctk-scope:{ws_id}',
                    ttl_seconds=300.0,
                )
                cb_id = str(rec['cleanup_binding_id'])
                probe_issued_bindings.append((probe_cid, cb_id))
                return cb_id, adm_ref, eff_ref

            def issue_revoked(self, ws_id: str) -> Tuple[str, str, str]:
                bind_ref, eff_ref, adm_ref = self._make_refs(ws_id)
                probe_cid = f'ctk-probe:{cid}:{secrets.token_hex(6)}'
                rec = store.issue_cleanup_binding(
                    tenant_id=t_tenant,
                    connection_id=probe_cid,
                    provider_id=cid,
                    connection_revision=probe_cfg_rev,
                    endpoint_origin=ep_origin,
                    executor_identity=exec_id,
                    bp03_binding_auth_ref=bind_ref,
                    bp03_effect_auth_ref=eff_ref,
                    bp04_admission_ref=adm_ref,
                    issued_by=f'ctk-scope:{ws_id}',
                    ttl_seconds=300.0,
                )
                cb_id = str(rec['cleanup_binding_id'])
                store.revoke_cleanup_bindings(
                    tenant_id=t_tenant,
                    connection_id=probe_cid,
                    cleanup_binding_id=cb_id,
                    reason='ctk-probe-revoked',
                )
                return cb_id, adm_ref, eff_ref

            def issue_expired(self, ws_id: str) -> Tuple[str, str, str]:
                bind_ref, eff_ref, adm_ref = self._make_refs(ws_id)
                probe_cid = f'ctk-probe:{cid}:{secrets.token_hex(6)}'
                rec = store.issue_cleanup_binding(
                    tenant_id=t_tenant,
                    connection_id=probe_cid,
                    provider_id=cid,
                    connection_revision=probe_cfg_rev,
                    endpoint_origin=ep_origin,
                    executor_identity=exec_id,
                    bp03_binding_auth_ref=bind_ref,
                    bp03_effect_auth_ref=eff_ref,
                    bp04_admission_ref=adm_ref,
                    issued_by=f'ctk-scope:{ws_id}',
                    ttl_seconds=60.0,
                    now=time.time() - 3600.0,
                )
                return str(rec['cleanup_binding_id']), adm_ref, eff_ref

            def make_unissued(self, ws_id: str) -> Tuple[str, str, str]:
                _, eff_ref, adm_ref = self._make_refs(ws_id)
                return f'clnb_{secrets.token_hex(12)}', adm_ref, eff_ref

        ctk_fixture = _StoreBackedCtkCleanupAuthFixture() if hasattr(store, 'issue_cleanup_binding') else None
        try:
            try:
                report = verify_sandbox_adapter(adapter, cleanup_auth_fixture=ctk_fixture)
            finally:
                if hasattr(store, 'revoke_cleanup_bindings'):
                    for p_cid, p_cb_id in probe_issued_bindings:
                        try:
                            store.revoke_cleanup_bindings(
                                tenant_id=t_tenant,
                                connection_id=p_cid,
                                cleanup_binding_id=p_cb_id,
                                reason='ctk-probe-complete',
                            )
                        except Exception:
                            pass
            report_dict = report.to_dict()
            # Persist observed fencing proof & guarantee tier cleanly on draft connection if requested
            cur_conn = conn
            if apply_evidence and conn['state'] == 'draft':
                cur_conn = store.upsert_connection(
                    tenant_id=t_tenant,
                    connection_id=cid,
                    adapter_kind=conn['adapter_kind'],
                    endpoint_url=conn['endpoint_url'],
                    service_identity=conn['service_identity'],
                    logical_secret_id=conn['logical_secret_id'],
                    egress_scope=conn['egress_scope'],
                    guarantee_tier=report.observed_guarantee_tier,
                    endpoint_fencing_proven=report.endpoint_fencing_proven,
                    approved_profiles=conn['approved_profiles'],
                    expected_version=conn['version'],
                    state='draft',
                )
            updated = store.record_connection_health_snapshot(
                tenant_id=t_tenant,
                connection_id=cid,
                health_status='healthy' if report.all_required_passed else 'unhealthy',
                health_error='' if report.all_required_passed else 'ctk-checks-incomplete',
                checked_at=checked_at,
                expected_version=cur_conn['version'],
            )
            cfg_rev = int(updated.get('config_revision', updated['version']))
            if report.all_required_passed and report.endpoint_fencing_proven:
                ev_doc = {
                    'verified_at': checked_at,
                    'all_required_passed': True,
                    'observed_guarantee_tier': report.observed_guarantee_tier,
                    'endpoint_fencing_proven': True,
                    'endpoint_evidence': dict(report.endpoint_evidence),
                    'dynamic_capabilities_supported': bool(report_dict.get('endpoint_evidence', {}).get('attach_capability_fencing_proven', False)),
                    'hibernation_supported': bool(
                        report_dict.get('endpoint_evidence', {}).get('hibernate_fencing_proven', False)
                        and report_dict.get('endpoint_evidence', {}).get('hydrate_fencing_proven', False)
                    ),
                }
            else:
                # Failed re-probe MUST overwrite/invalidate any prior passing CTK evidence for this revision!
                ev_doc = {
                    'verified_at': checked_at,
                    'all_required_passed': False,
                    'observed_guarantee_tier': report.observed_guarantee_tier,
                    'endpoint_fencing_proven': False,
                    'endpoint_evidence': dict(report.endpoint_evidence),
                    'dynamic_capabilities_supported': False,
                    'hibernation_supported': False,
                }
            self._verified_sandbox_ctk_evidence[(t_tenant, cid, cfg_rev)] = ev_doc
            if hasattr(store, 'record_ctk_evidence'):
                store.record_ctk_evidence(
                    tenant_id=t_tenant,
                    connection_id=cid,
                    config_version=cfg_rev,
                    evidence=ev_doc,
                )
            return {
                'tenant_id': t_tenant,
                'connection': updated,
                'ctk_report': report_dict,
                'maturity': _honest_maturity(),
            }
        except (SandboxBoundaryError, PermissionError, ValueError, RuntimeError) as exc:
            updated = store.record_connection_health_snapshot(
                tenant_id=t_tenant,
                connection_id=cid,
                health_status='unhealthy',
                health_error=str(exc)[:256],
                checked_at=checked_at,
                expected_version=conn['version'],
            )
            cfg_rev = int(updated.get('config_revision', updated['version']))
            failed_ev = {
                'verified_at': checked_at,
                'all_required_passed': False,
                'observed_guarantee_tier': 'offline_evaluation_only',
                'endpoint_fencing_proven': False,
                'endpoint_evidence': {},
                'dynamic_capabilities_supported': False,
                'hibernation_supported': False,
            }
            self._verified_sandbox_ctk_evidence[(t_tenant, cid, cfg_rev)] = failed_ev
            if hasattr(store, 'record_ctk_evidence'):
                store.record_ctk_evidence(
                    tenant_id=t_tenant,
                    connection_id=cid,
                    config_version=cfg_rev,
                    evidence=failed_ev,
                )
            return {
                'tenant_id': t_tenant,
                'connection': updated,
                'ctk_report': {'all_required_passed': False, 'error': str(exc)},
                'maturity': _honest_maturity(),
            }

    def transition_tenant_sandbox_connection_state(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        connection_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        cid = _validate_identifier(connection_id, 'connection_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('sandbox-connection-state-payload-must-be-object')
        new_state = str(payload.get('state') or '').strip()
        exp_ver = payload.get('expected_version')
        if type(exp_ver) is not int or exp_ver < 1:
            raise ValueError('sandbox-connection-expected-version-required')
        raw_grant = payload.get('tenant_explicit_grant', False)
        if type(raw_grant) is not bool:
            raise ValueError('sandbox-connection-invalid-tenant-explicit-grant')
        tenant_explicit_grant = raw_grant
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{cid}')
        cur_conn = store.get_connection(tenant_id=t_tenant, connection_id=cid)
        if cur_conn is None:
            raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{cid}')
        cfg_rev = int(cur_conn.get('config_revision', cur_conn['version']))
        # P0-2 & P1-06: Separate CTK behavioral evidence from formal governance admission, keyed by config_revision.
        # Check lazy control-plane store existence rather than only already-opened `_control_plane_store`.
        ctk_ev = self._load_authoritative_ctk_evidence(store, t_tenant, cid, cfg_rev)
        ep_ev_ctk = ctk_ev.get('endpoint_evidence') if isinstance(ctk_ev, Mapping) else None
        has_ctk = bool(
            isinstance(ctk_ev, Mapping)
            and ctk_ev.get('all_required_passed') is True
            and ctk_ev.get('endpoint_fencing_proven') is True
            and isinstance(ep_ev_ctk, Mapping)
            and ep_ev_ctk.get('cleanup_auth_rejected') is True
            and ep_ev_ctk.get('cleanup_receipt_proven') is True
            and str(cur_conn.get('health_status') or '') == 'healthy'
        )
        has_platform_governance = (
            self._static_platform_admin_policy is not None
            or self._get_control_plane_store(create=False) is not None
        )
        has_formal_record = (t_tenant, cid, cfg_rev) in self._admitted_sandbox_connections
        if not has_formal_record and hasattr(store, 'get_formal_admission'):
            has_formal_record = store.get_formal_admission(
                tenant_id=t_tenant, connection_id=cid, config_version=cfg_rev
            ) is not None
        if tenant_explicit_grant and hasattr(store, 'record_explicit_grant'):
            store.record_explicit_grant(
                tenant_id=t_tenant,
                connection_id=cid,
                config_version=cfg_rev,
                granted_by=caller_principal_id,
                reason='transition-state-explicit-grant',
            )
        formal_admitted = bool(has_ctk and (has_formal_record or not has_platform_governance))
        if new_state == 'active':
            eff = self._resolve_effective_capability_policy(t_tenant)
            if eff.enforced:
                if not eff.sandbox_enabled:
                    raise PermissionError('capability-entitlement-denied:sandbox')
                active_non_archived = len(store.list_connections(tenant_id=t_tenant, include_archived=False))
                if active_non_archived > eff.max_sandbox_connections:
                    raise PermissionError('capability-entitlement-denied:max_sandbox_connections')
                for prof in cur_conn.get('approved_profiles') or ():
                    if not eff.allows_sandbox_profile(prof):
                        raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{prof}')
        try:
            updated = store.transition_connection_state(
                tenant_id=t_tenant,
                connection_id=cid,
                new_state=new_state,
                expected_version=exp_ver,
                formal_admitted=formal_admitted,
                tenant_explicit_grant=tenant_explicit_grant,
            )
        except KeyError as exc:
            raise ControlPlaneNotFoundError(str(exc)) from exc
        cleanup_binding: Optional[Dict[str, Any]] = None
        if new_state == 'active' and formal_admitted and hasattr(store, 'issue_cleanup_binding'):
            ep_origin = self._canonical_endpoint_origin(str(updated['endpoint_url']))
            exec_id = str(updated.get('service_identity') or ep_origin)
            adm_digest = hashlib.sha256(
                f'{t_tenant}:{cid}:{cfg_rev}:{ep_origin}:{exec_id}:{bool(has_formal_record)}'.encode('utf-8')
            ).hexdigest()[:16]
            bind_scope_sig = hashlib.sha256(
                f'bp03:bind:{t_tenant}:{cid}:r{cfg_rev}:{ep_origin}:{exec_id}:{adm_digest}:{caller_principal_id}'.encode('utf-8')
            ).hexdigest()[:16]
            eff_scope_sig = hashlib.sha256(
                f'bp03:eff:{t_tenant}:{cid}:r{cfg_rev}:{ep_origin}:{exec_id}:{adm_digest}:{caller_principal_id}'.encode('utf-8')
            ).hexdigest()[:16]
            cleanup_binding = store.issue_cleanup_binding(
                tenant_id=t_tenant,
                connection_id=cid,
                provider_id=cid,
                connection_revision=int(updated.get('config_revision', updated['version'])),
                endpoint_origin=ep_origin,
                executor_identity=exec_id,
                bp03_binding_auth_ref=f'bp03:bind:{t_tenant}:{cid}:r{cfg_rev}:{bind_scope_sig}:{secrets.token_hex(6)}',
                bp03_effect_auth_ref=f'bp03:eff:{t_tenant}:{cid}:r{cfg_rev}:{eff_scope_sig}:{secrets.token_hex(6)}',
                bp04_admission_ref=f'bp04:adm:{t_tenant}:{cid}:r{cfg_rev}:{adm_digest}',
                issued_by=f'principal:{caller_principal_id}',
            )
        elif new_state in ('disabled', 'archived') and hasattr(store, 'revoke_cleanup_bindings'):
            store.revoke_cleanup_bindings(
                tenant_id=t_tenant, connection_id=cid, reason=f'connection-{new_state}'
            )
        out = {'tenant_id': t_tenant, 'connection': updated, 'maturity': _honest_maturity()}
        if cleanup_binding is not None:
            out['cleanup_binding'] = cleanup_binding
        return out

    def list_session_sandbox_operations(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=False,
            sandbox_permission='sandbox:use',
        )
        store = self._get_sandbox_state_store(create=False)
        ops = store.list_operations(tenant_id=t_tenant, session_id=sid) if store is not None else []
        binding = store.get_binding(tenant_id=t_tenant, session_id=sid) if store is not None else None
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'binding': binding,
            'operations': ops,
            'maturity': _honest_maturity(),
        }

    def reconcile_session_sandbox_operation(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        operation_id: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            sandbox_permission='sandbox:exec',
        )
        body = payload if isinstance(payload, dict) else {}
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            raise ControlPlaneNotFoundError(f'sandbox-operation-not-found:{operation_id}')
        ops = store.list_operations(tenant_id=t_tenant, session_id=sid)
        target_op = next((o for o in ops if o['operation_id'] == operation_id), None)
        if target_op is None:
            raise ControlPlaneNotFoundError(f'sandbox-operation-not-found:{operation_id}')

        observed_status = str(body.get('observed_status') or '').strip()
        note = str(body.get('note') or '').strip()
        result_payload: Optional[Mapping[str, Any]] = None
        probe_remote = bool(body.get('probe_remote', True))
        if observed_status and not probe_remote:
            # P0-4: Manual override without remote operation verification requires admin `sandbox:provider:manage` + audit note!
            if self._effective_tenant_rbac(t_tenant) is not None:
                self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
            if not note:
                raise ValueError('sandbox-reconcile-manual-note-required')
        elif not observed_status or probe_remote:
            binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if (
                binding is None
                or binding['binding_id'] != target_op['binding_id']
                or int(binding['allocation_gen']) != int(target_op['allocation_gen'])
            ):
                raise SandboxStateConflictError('sandbox-reconcile-binding-generation-mismatch')
            conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
            if conn is None or conn['connection_id'] != binding['connection_id']:
                raise SandboxStateConflictError('sandbox-reconcile-connection-mismatch')
            adapter = self._build_neutral_adapter_for_connection(t_tenant, conn)
            if not isinstance(adapter, NeutralSandboxExecPort):
                raise ValueError('sandbox-reconcile-adapter-missing-exec-port')
            remote_id = target_op.get('remote_operation_id') or target_op['operation_id']
            remote_op = adapter.get_operation(remote_id)
            if remote_op.get('request_digest') and remote_op['request_digest'] != target_op['args_digest']:
                raise SandboxStateConflictError('sandbox-reconcile-digest-mismatch')
            r_raw = str(remote_op.get('status') or '')
            r_status = 'completed' if r_raw == 'succeeded' else r_raw
            if r_status not in ('completed', 'failed', 'cancelled'):
                raise SandboxStateConflictError('sandbox-reconcile-remote-not-terminal', f'status={r_raw}')
            observed_status = r_status
            result_payload = remote_op.get('exec') if isinstance(remote_op.get('exec'), Mapping) else remote_op
            note = note or 'reconciled via remote operation lookup'

        reconciled = store.reconcile_operation(
            operation_id=operation_id,
            reconciled_by=f'principal:{caller_principal_id}',
            observed_status=observed_status,
            note=note,
            result_payload=result_payload,
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'operation': reconciled,
            'maturity': _honest_maturity(),
        }

    def get_tenant_capabilities_catalog(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        *,
        app_id: Optional[str] = None,
    ) -> dict:
        """Read-only Capability Hub catalog (Stage 2B + Tenant Entitlements & Application Projection).

        Invariants:
          - Strict tenant isolation and per-section RBAC (never leaks unauthorized names/counts).
          - Strict four-layer monotonic narrowing via `_resolve_effective_capability_policy`.
          - Zero synchronous external Sandbox HTTP calls on GET (reads local projections & health snapshots only).
          - Separates backend `SkillPackageRevision` from frontend `WorkspaceSkill` templates.
          - Deduplicates B08 modules and MCP projections into a single canonical entry per module.
        """
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        eff = self._resolve_effective_capability_policy(t_tenant, app_id=app_id)

        policy = self._effective_tenant_rbac(t_tenant)
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            can_read_modules = 'module:read' in perms
            can_invoke_modules = 'module:invoke' in perms
            can_tools = can_read_modules or can_invoke_modules
            can_skills = 'agent:turn:execute' in perms or 'agent:grant:read' in perms or 'capability:read' in perms or 'capability:manage' in perms
            can_sandboxes = 'sandbox:catalog:discover' in perms or 'agent:grant:read' in perms
            can_manage_sandboxes = 'sandbox:provider:manage' in perms
            can_read_capabilities = 'capability:read' in perms or 'capability:manage' in perms or can_skills
            if not (can_tools or can_skills or can_sandboxes or can_read_capabilities):
                raise PermissionError('rbac-permission-denied:capabilities:catalog')
        else:
            can_read_modules = True
            can_invoke_modules = True
            can_tools = True
            can_skills = True
            can_sandboxes = True
            can_manage_sandboxes = True
            can_read_capabilities = True

        # 1. Sandboxes section (strictly local projections + TTL-checked health snapshots; ZERO sync remote probes)
        health_stale_ttl_seconds = 300.0
        now_ts = time.time()
        sandbox_section: Dict[str, Any]
        active_sandbox_profiles: set[str] = set()
        if can_sandboxes and (not eff.enforced or eff.sandbox_enabled):
            sbx_store = self._get_sandbox_state_store(create=False)
            stored_conns = sbx_store.list_connections(tenant_id=t_tenant, include_archived=False) if sbx_store is not None else []
            conn_entries: List[Dict[str, Any]] = []
            for conn in stored_conns:
                # P1-09: Non-admin principals only discover active connections; draft/draining/disabled are admin-only
                if not can_manage_sandboxes and conn['state'] != 'active':
                    continue
                eff_conn_profiles = [
                    p
                    for p in (conn.get('approved_profiles') or [])
                    if not eff.enforced or eff.allows_sandbox_profile(p)
                ]
                if eff.enforced and not eff_conn_profiles and not can_manage_sandboxes:
                    continue
                admission = evaluate_sandbox_admission(
                    guarantee_tier=conn['guarantee_tier'],
                    endpoint_fencing_proven=conn['endpoint_fencing_proven'],
                    formal_admitted=bool(conn.get('formal_admitted', False)),
                    tenant_explicit_grant=bool(conn.get('tenant_explicit_grant', False)),
                    adapter_kind=conn['adapter_kind'],
                )
                raw_health = str(conn.get('health_status') or 'unknown')
                checked_at = conn.get('health_checked_at')
                # P2-02: Enforce snapshot freshness TTL — stale healthy snapshots drop out of dependencies_satisfied
                if raw_health == 'healthy' and (checked_at is None or (now_ts - float(checked_at)) > health_stale_ttl_seconds):
                    health_status = 'stale'
                else:
                    health_status = raw_health
                if conn['state'] != 'active' or not admission.business_execution_allowed:
                    cat_state = 'requires_config_or_approval'
                elif health_status == 'healthy':
                    cat_state = 'dependencies_satisfied'
                elif health_status == 'unhealthy':
                    cat_state = 'temporarily_unavailable'
                else:
                    cat_state = 'discoverable'
                if cat_state == 'dependencies_satisfied':
                    active_sandbox_profiles.update(eff_conn_profiles)
                conn_entries.append({
                    'connection_id': conn['connection_id'],
                    'version': conn['version'],
                    'adapter_kind': conn['adapter_kind'],
                    'guarantee_tier': conn['guarantee_tier'],
                    'endpoint_fencing_proven': conn['endpoint_fencing_proven'],
                    'approved_profiles': eff_conn_profiles,
                    'state': conn['state'],
                    'health_status': health_status,
                    'health_checked_at': checked_at,
                    'catalog_state': cat_state,
                    'qualification_level': admission.qualification_level,
                    'admission_reason': admission.reason,
                })

            default_configured = bool(self._sandbox_provider.is_configured())
            default_provider_summary = {
                'provider_name': self._sandbox_provider.provider_name(),
                'adapter_kind': (
                    'legacy_composable'
                    if isinstance(self._sandbox_provider, ShellEchoSandboxAdapter)
                    else str(getattr(self._sandbox_provider, 'adapter_kind', 'custom'))
                ),
                'configured': default_configured,
                'catalog_state': 'discoverable' if default_configured else 'requires_config_or_approval',
                'health_status': 'unknown',
                'note_code': 'local_projection_async_probe',
                'note': 'Read-only local projection; live upstream probes run asynchronously outside GET catalog.',
            }

            profile_entries: List[Dict[str, Any]] = []
            for alias, spec in sorted(SANDBOX_CAPABILITY_CATALOG.items()):
                ref_str = spec.ref.canonical_ref
                if eff.enforced and not eff.allows_sandbox_profile(ref_str):
                    continue
                if ref_str in active_sandbox_profiles:
                    p_state = 'dependencies_satisfied'
                elif not spec.default_enabled:
                    p_state = 'requires_config_or_approval'
                elif default_configured or any(c['state'] == 'active' for c in stored_conns):
                    p_state = 'discoverable'
                else:
                    p_state = 'requires_config_or_approval'
                profile_entries.append({
                    'alias': alias,
                    'canonical_ref': ref_str,
                    'classification': spec.classification,
                    'default_enabled': spec.default_enabled,
                    'required_permissions': list(spec.required_permissions),
                    'requires_base_workspace': spec.requires_base_workspace,
                    'catalog_state': p_state,
                })

            sandbox_section = {
                'authorized': True,
                'sandbox_enabled': True,
                'connections': conn_entries,
                'default_provider': default_provider_summary,
                'profiles': profile_entries,
            }
        elif can_sandboxes:
            sandbox_section = {
                'authorized': True,
                'sandbox_enabled': False,
                'connections': [],
                'default_provider': None,
                'profiles': [],
            }
        else:
            sandbox_section = {
                'authorized': False,
                'sandbox_enabled': False,
                'connections': [],
                'default_provider': None,
                'profiles': [],
            }

        # 2. Tools & Integrations section (deduplicated B08 modules + MCP projection; zero unauthorized leaks)
        tools_section: Dict[str, Any]
        if can_tools:
            with self._lease_operation():
                with self._get_module_op_lock(t_tenant), self._mod_shared_lock(t_tenant):
                    self._sync_modules_from_shared(t_tenant)
                    host, _ = self._get_or_create_module_host(c_tenant, c_principal, t_tenant)
                    now = self._module_now(t_tenant, advance=False)
                    raw_mods = host.list_modules(now=now, include_tool_metadata=True)
            tool_entries: List[Dict[str, Any]] = []
            for mod in raw_mods:
                state_str = str(mod.get('state') or 'unknown')
                is_enabled = state_str in ('active', 'enabled', 'installed')
                # Callers with only `module:invoke` (not `module:read`) only see invokable modules
                if not can_read_modules and not is_enabled:
                    continue
                mod_id = str(mod.get('module_dir') or mod.get('module_id') or '')
                if eff.enforced and not self._module_allowed_by_policy(eff, mod_id):
                    continue
                entry: Dict[str, Any] = {
                    'id': mod_id,
                    'name': str(mod.get('name') or mod_id),
                    'version': str(mod.get('version') or ''),
                    'description': str(mod.get('description') or ''),
                    'source_kind': 'b08_module',
                    'exposure_channels': ['b08_module', 'mcp_projection'],
                    'state': state_str,
                    'catalog_state': 'dependencies_satisfied' if is_enabled else 'requires_config_or_approval',
                    'risk_tier': str(mod.get('risk_tier') or 'governed'),
                }
                entry.update(_extract_optional_catalog_i18n_fields(mod))
                tool_entries.append(entry)
            tools_section = {
                'authorized': True,
                'deduplicated_mcp_projection': True,
                'entries': tool_entries,
            }
        else:
            tools_section = {
                'authorized': False,
                'deduplicated_mcp_projection': True,
                'entries': [],
            }

        # 3. Backend Governed Skills section (strictly separated from frontend WorkspaceSkill templates)
        skills_section: Dict[str, Any]
        if can_skills:
            from veronica import skills as backend_skills

            permitted = self._skill_policy.get(t_tenant, {}) if self._skill_policy is not None else None
            pkg_entries: List[Dict[str, Any]] = []
            try:
                raw_catalog = backend_skills.catalog()
            except (OSError, PermissionError):
                raw_catalog = {}
            # P2-03: Exact tool/profile dependency matching (present_files backed by SQLite or PostgreSQL delivery store)
            available_skill_tools: set[str] = set()
            has_exec_profile = (
                (not eff.enforced or eff.allows_sandbox_profile('exec'))
                and (
                    'veronica.sandbox.exec@1.0.0/exec-v1' in active_sandbox_profiles
                    or bool(self._sandbox_provider.is_configured())
                )
            )
            has_files_profile = (
                (not eff.enforced or eff.allows_sandbox_profile('files'))
                and (
                    'veronica.sandbox.files@1.0.0/files-v1' in active_sandbox_profiles
                    or bool(self._sandbox_provider.is_configured())
                )
            )
            if has_exec_profile:
                available_skill_tools.update(('sandbox_exec', 'sandbox_python'))
            if has_files_profile:
                available_skill_tools.update(('sandbox_list_files', 'sandbox_read_file', 'sandbox_write_file', 'sandbox_str_replace', 'present_files'))
            for name, spec in sorted(raw_catalog.items()):
                if permitted is not None and name not in permitted:
                    continue
                if eff.enforced and not eff.allows_skill_package(name):
                    continue
                reqs = list(spec.get('requires') or [])
                missing_deps = [str(r) for r in reqs if str(r) not in available_skill_tools]
                if missing_deps:
                    s_state = 'requires_config_or_approval'
                else:
                    s_state = 'dependencies_satisfied'
                pkg_entry: Dict[str, Any] = {
                    'name': name,
                    'version': str(spec.get('version') or ''),
                    'description': str(spec.get('description') or ''),
                    'requires': reqs,
                    'source_kind': 'backend_skill_package_revision',
                    'catalog_state': s_state,
                    'missing_dependencies': missing_deps,
                }
                pkg_entry.update(_extract_optional_catalog_i18n_fields(spec))
                pkg_entries.append(pkg_entry)
            # Active tenant-owned declarative skills (strictly intersected with TenantCustomCeiling and AppProfile)
            tenant_skill_entries: List[Dict[str, Any]] = []
            if eff.allow_tenant_custom_skills:
                cat_store = self._get_capability_catalog_store(create=False)
                if cat_store is not None:
                    admitted_mod_ids = {
                        str(e['id'])
                        for e in tools_section.get('entries', [])
                        if e.get('catalog_state') == 'dependencies_satisfied'
                    }
                    available_all_tools = available_skill_tools | admitted_mod_ids
                    for defn, rev in cat_store.list_active_revisions(t_tenant, kind='skill'):
                        if not eff.allows_tenant_skill(defn.key.resource_id):
                            continue
                        reqs = list(rev.spec.get('required_tools') or [])
                        missing_deps = [str(r) for r in reqs if str(r) not in available_all_tools]
                        tenant_skill_entries.append({
                            'resource_id': defn.key.resource_id,
                            'owner': 'tenant',
                            'state': defn.state,
                            'generation': defn.generation,
                            'revision_id': rev.ref.revision_id,
                            'digest': rev.ref.digest,
                            'provenance': rev.provenance.to_dict(),
                            'spec': rev.spec,
                            'missing_dependencies': missing_deps,
                            'catalog_state': 'requires_config_or_approval' if missing_deps else 'dependencies_satisfied',
                        })
            skills_section = {
                'authorized': True,
                'separation_policy': 'strict_backend_package_only',
                'governed_packages': pkg_entries,
                'tenant_skills': tenant_skill_entries,
            }
        else:
            skills_section = {
                'authorized': False,
                'separation_policy': 'strict_backend_package_only',
                'governed_packages': [],
                'tenant_skills': [],
            }

        tenant_ext_entries: List[Dict[str, Any]] = []
        if can_read_capabilities and eff.allow_tenant_custom_extensions:
            cat_store = self._get_capability_catalog_store(create=False)
            if cat_store is not None:
                for defn, rev in cat_store.list_active_revisions(t_tenant, kind='extension'):
                    if not eff.allows_tenant_extension(defn.key.resource_id):
                        continue
                    tenant_ext_entries.append({
                        'resource_id': defn.key.resource_id,
                        'owner': 'tenant',
                        'state': defn.state,
                        'generation': defn.generation,
                        'revision_id': rev.ref.revision_id,
                        'digest': rev.ref.digest,
                        'provenance': rev.provenance.to_dict(),
                        'spec': rev.spec,
                        'catalog_state': 'dependencies_satisfied',
                    })

        return {
            'tenant_id': t_tenant,
            'principal_id': c_principal,
            'read_only': True,
            'synchronous_remote_probes': False,
            'entitlement_enforced': eff.enforced,
            'ui_policy': eff.to_ui_policy_dict(),
            'sections': {
                'skills': skills_section,
                'tools_and_integrations': tools_section,
                'sandboxes': sandbox_section,
                'extensions': {
                    'authorized': True,
                    'source_kind': 'studio_plugin_registry',
                    'tenant_extensions': tenant_ext_entries,
                    'note': 'UI extensions combine static StudioPlugin entries and published tenant declarative views filtered by ui_policy.',
                },
            },
            'maturity': _honest_maturity(),
        }

    def _sandbox_cap_cache_ttl_seconds(self) -> float:
        raw = os.environ.get('VERONICA_SANDBOX_CAPABILITIES_CACHE_TTL_SECONDS', '').strip()
        if not raw:
            return _SANDBOX_CAP_CACHE_DEFAULT_TTL_SECONDS
        try:
            val = float(raw)
        except ValueError:
            return _SANDBOX_CAP_CACHE_DEFAULT_TTL_SECONDS
        return max(0.0, min(val, 300.0))

    def _sandbox_attach_timeout_seconds(self) -> float:
        raw = os.environ.get('VERONICA_SANDBOX_ATTACH_TIMEOUT_SECONDS', '').strip()
        if not raw:
            return _SANDBOX_ATTACH_DEFAULT_TIMEOUT_SECONDS
        try:
            val = float(raw)
        except ValueError:
            return _SANDBOX_ATTACH_DEFAULT_TIMEOUT_SECONDS
        return max(5.0, min(val, 300.0))

    def _sandbox_cap_cache_state(
        self,
    ) -> Tuple[threading.Lock, OrderedDict[Tuple[Any, ...], Tuple[float, List[Dict[str, Any]], set[str]]], Dict[Tuple[Any, ...], threading.Event]]:
        lock = getattr(self, '_sandbox_cap_cache_lock', None)
        cache = getattr(self, '_sandbox_cap_cache', None)
        inflight = getattr(self, '_sandbox_cap_cache_inflight', None)
        if lock is None or cache is None or inflight is None:
            lock = threading.Lock()
            cache = OrderedDict()
            inflight = {}
            self._sandbox_cap_cache_lock = lock
            self._sandbox_cap_cache = cache
            self._sandbox_cap_cache_inflight = inflight
        return lock, cache, inflight

    def _invalidate_sandbox_cap_cache(self) -> None:
        lock, cache, _ = self._sandbox_cap_cache_state()
        with lock:
            cache.clear()

    def _provider_catalog_cache_key(
        self,
        *,
        tenant_id: str = '',
        neutral_conn: Optional[Mapping[str, Any]] = None,
    ) -> Tuple[Any, ...]:
        if neutral_conn is not None:
            origin = ''
            try:
                origin = self._canonical_endpoint_origin(str(neutral_conn.get('endpoint_url') or ''))
            except ValueError:
                origin = str(neutral_conn.get('endpoint_url') or '')
            return (
                'neutral',
                tenant_id,
                str(neutral_conn.get('connection_id') or ''),
                str(neutral_conn.get('adapter_kind') or ''),
                origin,
                int(neutral_conn.get('config_revision', neutral_conn.get('version', 1))),
            )
        base_url = str(
            getattr(self._sandbox_provider, '_base_url', '')
            or getattr(self._sandbox_provider, 'base_url', '')
            or ''
        )
        cfg_rev = int(getattr(self._sandbox_provider, 'config_revision', 1) or 1)
        return (
            'legacy',
            id(self._sandbox_provider),
            self._sandbox_provider.provider_name(),
            base_url,
            cfg_rev,
        )

    def _list_cached_provider_capabilities(
        self,
        *,
        tenant_id: str = '',
        neutral_conn: Optional[Mapping[str, Any]] = None,
        force_refresh: bool = False,
        raise_on_error: bool = False,
    ) -> Tuple[List[Dict[str, Any]], set[str]]:
        if neutral_conn is None and not self._sandbox_provider.is_configured():
            return [], set()
        key = self._provider_catalog_cache_key(tenant_id=tenant_id, neutral_conn=neutral_conn)
        ttl = self._sandbox_cap_cache_ttl_seconds()
        lock, cache, inflight = self._sandbox_cap_cache_state()

        while True:
            now_mono = time.monotonic()
            wait_ev: Optional[threading.Event] = None
            with lock:
                if not force_refresh and ttl > 0.0:
                    entry = cache.get(key)
                    if entry is not None:
                        exp, caps_list, conflicts = entry
                        if now_mono < exp:
                            cache.move_to_end(key)
                            return [dict(c) for c in caps_list], set(conflicts)
                        cache.pop(key, None)
                existing_ev = inflight.get(key)
                if existing_ev is not None:
                    wait_ev = existing_ev
                else:
                    my_ev = threading.Event()
                    inflight[key] = my_ev
                    break
            wait_ev.wait(timeout=10.0)
            force_refresh = False

        try:
            raw_caps: Iterable[Any]
            if neutral_conn is not None:
                if self._neutral_extension_ready(
                    tenant_id,
                    neutral_conn,
                    capability_flag='dynamic_capabilities_supported',
                    ctk_evidence_flag='attach_capability_fencing_proven',
                ):
                    adapter = self._build_neutral_adapter_for_connection(tenant_id, neutral_conn)
                    if isinstance(adapter, NeutralSandboxCatalogPort):
                        raw_caps = adapter.list_capabilities()
                    else:
                        raw_caps = ()
                else:
                    raw_caps = ()
            else:
                raw_caps = self._sandbox_provider.list_capabilities()
            normalized, conflicts = normalize_capability_catalog(raw_caps if isinstance(raw_caps, Iterable) else ())
            if ttl > 0.0:
                with lock:
                    cache[key] = (time.monotonic() + ttl, [dict(c) for c in normalized], set(conflicts))
                    cache.move_to_end(key)
                    while len(cache) > _SANDBOX_CAP_CACHE_MAX_ENTRIES:
                        cache.popitem(last=False)
            return [dict(c) for c in normalized], set(conflicts)
        except SandboxBoundaryError:
            if raise_on_error:
                raise
            return [], set()
        finally:
            with lock:
                ev = inflight.pop(key, None)
                if ev is not None:
                    ev.set()

    def _trusted_slot_profiles_for_tenant(self, tenant_id: str) -> Dict[str, Tuple[str, ...]]:
        merged: Dict[str, Tuple[str, ...]] = {}
        defaults = getattr(self, '_default_trusted_slot_profiles', None)
        if isinstance(defaults, Mapping):
            for sid_k, profs in defaults.items():
                if isinstance(sid_k, str) and sid_k.strip():
                    merged[sid_k.strip()] = tuple(str(p) for p in profs)
        if tenant_id:
            store = self._get_sandbox_state_store(create=False)
            if store is not None and hasattr(store, 'list_trusted_slot_profiles'):
                try:
                    merged.update(store.list_trusted_slot_profiles(tenant_id=tenant_id))
                except Exception:
                    pass
        return merged

    def register_trusted_slot_profile(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        slot_id: str,
        required_profiles: Sequence[str],
    ) -> dict:
        """Admin API registering server-owned required capability profiles for a custom third-party slot."""
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'sandbox:provider:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        clean_slot = validate_sandbox_capability(slot_id)
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        rec = store.upsert_trusted_slot_profile(
            tenant_id=t_tenant,
            slot_id=clean_slot,
            required_profiles=required_profiles,
            registered_by=f'principal:{caller_principal_id}',
        )
        return {'tenant_id': t_tenant, 'slot_profile': rec, 'maturity': _honest_maturity()}

    def _list_entitled_sandbox_capabilities(
        self,
        tenant_id: str,
        *,
        session_id: Optional[str] = None,
        force_refresh: bool = False,
        neutral_conn: Optional[Mapping[str, Any]] = None,
        raise_on_error: bool = False,
    ) -> List[Dict[str, Any]]:
        eff = self._resolve_effective_capability_policy(tenant_id, session_id=session_id) if tenant_id else None
        if eff is not None and eff.enforced and not eff.sandbox_enabled:
            return []
        if neutral_conn is not None:
            if not self._neutral_extension_ready(
                tenant_id,
                neutral_conn,
                capability_flag='dynamic_capabilities_supported',
                ctk_evidence_flag='attach_capability_fencing_proven',
            ):
                return []
        normalized, conflicts = self._list_cached_provider_capabilities(
            tenant_id=tenant_id,
            neutral_conn=neutral_conn,
            force_refresh=force_refresh,
            raise_on_error=raise_on_error,
        )
        trusted = self._trusted_slot_profiles_for_tenant(tenant_id) if tenant_id else {}
        approved_neutral: Optional[set[str]] = None
        if neutral_conn is not None:
            approved_neutral = set(neutral_conn.get('approved_profiles') or ())
        out: List[Dict[str, Any]] = []
        enforced = bool(eff is not None and eff.enforced)
        for desc in normalized:
            cid = str(desc['id'])
            if cid in conflicts or desc.get('enabled') is not True:
                continue
            try:
                req_profiles = resolve_slot_required_profiles(
                    cid,
                    descriptor=desc,
                    trusted_slot_profiles=trusted,
                    enforced=enforced,
                )
            except (ValueError, PermissionError):
                continue
            if req_profiles is None:
                continue
            if enforced and eff is not None:
                if not all(eff.allows_sandbox_profile(p) for p in req_profiles):
                    continue
            if approved_neutral is not None:
                if not all(resolve_capability_ref(p).canonical_ref in approved_neutral for p in req_profiles):
                    continue
            out.append(desc)
        return out

    def _neutral_extension_ready(
        self,
        tenant_id: str,
        conn: Mapping[str, Any],
        *,
        capability_flag: str,
        ctk_evidence_flag: str,
    ) -> bool:
        """Four-way gate for optional Neutral extensions: active+admitted ∧ config_rev CTK ∧ per-endpoint proof."""
        if conn.get('state') != 'active':
            return False
        try:
            self._verify_connection_execution_admission(conn)
        except Exception:
            return False
        cid = str(conn.get('connection_id') or '')
        cfg_rev = int(conn.get('config_revision', conn.get('version', 1)))
        store = self._get_sandbox_state_store(create=False)
        ctk_ev = self._load_authoritative_ctk_evidence(store, tenant_id, cid, cfg_rev)
        if (
            not isinstance(ctk_ev, Mapping)
            or ctk_ev.get('all_required_passed') is not True
            or ctk_ev.get('endpoint_fencing_proven') is not True
        ):
            return False
        ep_ev = ctk_ev.get('endpoint_evidence')
        if not isinstance(ep_ev, Mapping) or ep_ev.get(ctk_evidence_flag) is not True:
            return False
        if ctk_ev.get(capability_flag) is not True:
            return False
        return True

    def _emit_sandbox_lifecycle_event(
        self,
        tenant_id: str,
        principal_id: str,
        session_id: str,
        *,
        kind: str,
        summary: str,
        payload: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Emit a timeline event ONLY on real sandbox lifecycle state transitions (best-effort)."""
        try:
            comp_store = self._get_computer_store(tenant_id)
            comp_store.append_event(
                session_id=session_id,
                principal_id=principal_id or 'system:sandbox',
                workspace_id=derive_sandbox_workspace_id(tenant_id, session_id),
                kind=kind,
                actor='system',
                summary=summary,
                payload=dict(payload or {}),
            )
        except Exception:
            pass

    @contextlib.contextmanager
    def _sandbox_foreground_lease(
        self,
        tenant_id: str,
        session_id: str,
        *,
        lease_kind: str,
        ttl_seconds: float = 60.0,
        holder_id: str = '',
        cancel_event: Optional[threading.Event] = None,
        renew_interval_seconds: Optional[float] = None,
    ) -> Iterable[Any]:
        """Acquire a durable cross-replica foreground lease with TTL/3 heartbeat renewal & lost-lease cancellation."""
        eff_ttl = max(0.05, float(ttl_seconds))
        eff_interval = max(0.02, eff_ttl / 3.0) if renew_interval_seconds is None else max(0.02, float(renew_interval_seconds))
        eff_holder = holder_id or f'fg-{os.getpid()}'
        outer = self
        stop_ev = threading.Event()
        lost_ev = threading.Event()
        state: Dict[str, Any] = {
            'lease_id': '', 'epoch': 0, 'expires_at': 0.0, 'expired': False,
            'thread': None, 'timer': None, 'store': None,
        }
        state_lock = threading.Lock()

        def _release_lost_lease_best_effort(st_obj: Any, lid_val: str) -> None:
            if not lid_val or st_obj is None:
                return
            try:
                st_obj.release_foreground_lease(lease_id=lid_val, touch_activity=False)
            except Exception:
                pass

        def _fire_deadline_expired() -> None:
            rel_store = None
            rel_lid = ''
            with state_lock:
                if stop_ev.is_set() or state['expired']:
                    return
                if state['expires_at'] > 0.0 and time.monotonic() < state['expires_at']:
                    # Spurious early wake -> re-arm for exact remaining window
                    _arm_deadline_timer_locked()
                    return
                state['expired'] = True
                rel_store = state.get('store')
                rel_lid = str(state.get('lease_id') or '')
            lost_ev.set()
            if cancel_event is not None:
                cancel_event.set()
            if rel_lid and rel_store is not None:
                t_rel = threading.Thread(
                    target=_release_lost_lease_best_effort,
                    args=(rel_store, rel_lid),
                    daemon=True,
                )
                t_rel.start()

        def _arm_deadline_timer_locked() -> None:
            old_t = state.get('timer')
            if old_t is not None:
                try:
                    old_t.cancel()
                except Exception:
                    pass
                state['timer'] = None
            if stop_ev.is_set() or state['expired'] or state['expires_at'] <= 0.0:
                return
            rem = max(0.0, state['expires_at'] - time.monotonic())
            tm = threading.Timer(rem, _fire_deadline_expired)
            tm.daemon = True
            state['timer'] = tm
            tm.start()

        def _start_heartbeat_locked(store_obj: Any, lid: str, ep: int) -> None:
            def _hb() -> None:
                cur_ep = ep
                while not stop_ev.wait(timeout=eff_interval):
                    with state_lock:
                        if state['expired'] or lost_ev.is_set():
                            return
                    renew_started_mono = time.monotonic()
                    try:
                        cur_ep = store_obj.renew_foreground_lease(
                            lease_id=lid,
                            expected_epoch=cur_ep,
                            ttl_seconds=eff_ttl,
                        )
                        late_loss = False
                        with state_lock:
                            # Late renewal returning AFTER lease deadline MUST NOT resurrect lost lease!
                            if (
                                stop_ev.is_set()
                                or state['expired']
                                or lost_ev.is_set()
                                or (state['expires_at'] > 0.0 and time.monotonic() >= state['expires_at'])
                            ):
                                state['expired'] = True
                                late_loss = True
                            else:
                                state['epoch'] = cur_ep
                                state['expires_at'] = renew_started_mono + eff_ttl
                                _arm_deadline_timer_locked()
                        if late_loss:
                            lost_ev.set()
                            if cancel_event is not None:
                                cancel_event.set()
                            _release_lost_lease_best_effort(store_obj, lid)
                            return
                    except SandboxStateConflictError:
                        with state_lock:
                            state['expired'] = True
                        lost_ev.set()
                        if cancel_event is not None:
                            cancel_event.set()
                        return
                    except Exception:
                        # Transient renewal errors may retry ONLY while local deadline has NOT expired!
                        with state_lock:
                            expired = state['expired'] or (state['expires_at'] > 0.0 and time.monotonic() >= state['expires_at'])
                            if expired:
                                state['expired'] = True
                        if expired:
                            lost_ev.set()
                            if cancel_event is not None:
                                cancel_event.set()
                            return

            t = threading.Thread(target=_hb, name=f'veronica-fg-lease-{lid[:10]}', daemon=True)
            state['thread'] = t
            t.start()

        class _ForegroundLeaseHandle:
            @property
            def lease_id(self) -> str:
                with state_lock:
                    return str(state['lease_id'])

            @property
            def epoch(self) -> int:
                with state_lock:
                    return int(state['epoch'])

            @property
            def lost_event(self) -> threading.Event:
                return lost_ev

            def __iter__(self) -> Iterator[Any]:
                yield self.lease_id
                yield self.epoch

            def ensure_acquired(self) -> bool:
                """Acquire lease lazily right after cold-start binding creation."""
                with state_lock:
                    if state['lease_id']:
                        return True
                    get_st = getattr(outer, '_get_sandbox_state_store', None)
                    st = get_st(create=False) if callable(get_st) else None
                    if st is None or not hasattr(st, 'acquire_foreground_lease'):
                        return False
                    b = st.get_binding(tenant_id=tenant_id, session_id=session_id)
                    if b is None:
                        return False
                    acq_mono = time.monotonic()
                    lid, ep = st.acquire_foreground_lease(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        lease_kind=lease_kind,
                        holder_id=eff_holder,
                        ttl_seconds=eff_ttl,
                    )
                    state['store'] = st
                    state['lease_id'] = lid
                    state['epoch'] = ep
                    state['expires_at'] = acq_mono + eff_ttl
                    _arm_deadline_timer_locked()
                    _start_heartbeat_locked(st, lid, ep)
                    return True

            def assert_alive(self) -> None:
                with state_lock:
                    expired = bool(
                        state['expired']
                        or (state['lease_id'] and state['expires_at'] > 0.0 and time.monotonic() >= state['expires_at'])
                    )
                    if expired:
                        state['expired'] = True
                if lost_ev.is_set() or expired:
                    lost_ev.set()
                    if cancel_event is not None:
                        cancel_event.set()
                    raise SandboxStateConflictError('sandbox-foreground-lease-lost')

        handle = _ForegroundLeaseHandle()
        handle.ensure_acquired()
        try:
            yield handle
        finally:
            stop_ev.set()
            with state_lock:
                hb_timer = state.get('timer')
                state['timer'] = None
                hb_thread = state['thread']
                lid = state['lease_id']
                st = state['store']
            if hb_timer is not None:
                try:
                    hb_timer.cancel()
                except Exception:
                    pass
            if hb_thread is not None and hb_thread.is_alive():
                hb_thread.join(timeout=2.0)
            if lid and st is not None:
                try:
                    st.release_foreground_lease(lease_id=lid, touch_activity=not lost_ev.is_set())
                except Exception:
                    pass

    def _ensure_session_workspace_hydrated_if_hibernated(
        self,
        tenant_id: str,
        session_id: str,
        *,
        principal_id: str = 'system:hydrate',
    ) -> Optional[Dict[str, Any]]:
        """Auto-hydrate a `hibernated` binding inside an already-authorized foreground call."""
        get_st = getattr(self, '_get_sandbox_state_store', None)
        store = get_st(create=False) if callable(get_st) else None
        if store is None:
            return None
        binding = store.get_binding(tenant_id=tenant_id, session_id=session_id)
        if binding is None:
            return None
        for op in store.list_operations(tenant_id=tenant_id, session_id=session_id):
            if str(op.get('status') or '') == 'outcome_unknown':
                raise SandboxOperationFrozenError(
                    'sandbox-scope-frozen-outcome-unknown',
                    blocking_operation_id=str(op.get('operation_id') or ''),
                )
        st = str(binding['state'])
        if st == 'hibernated':
            return self._hydrate_binding_internal(tenant_id, session_id, principal_id=principal_id)
        if st in ('hibernating', 'hydrating', 'draining'):
            raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st}')
        if st == 'workspace_lost':
            raise SandboxBoundaryError(
                409,
                'sandbox-workspace-lost',
                f'workspace {binding.get("remote_workspace_id") or session_id} was lost after binding; explicit reset required',
            )
        return None

    def _hibernate_binding_internal(
        self,
        tenant_id: str,
        session_id: str,
        *,
        binding: Optional[Mapping[str, Any]] = None,
        idle_before_ts: Optional[float] = None,
        now: Optional[float] = None,
        active_work_checker: Optional[Callable[[], bool]] = None,
        principal_id: str = 'system:maintenance',
        strict: bool = False,
    ) -> bool:
        """Atomically hibernate an `active` workspace via persistent lifecycle+ledger CAS."""
        ts = time.time() if now is None else float(now)
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            if strict:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'no sandbox binding exists')
            return False
        cur = dict(binding) if binding is not None else store.get_binding(tenant_id=tenant_id, session_id=session_id)
        if cur is None or cur['state'] != 'active':
            if strict:
                st = cur['state'] if cur is not None else 'unallocated'
                if st == 'hibernated':
                    return False
                raise SandboxStateConflictError('sandbox-hibernate-invalid-state', f'state={st}')
            return False
        if active_work_checker is not None and active_work_checker():
            if strict:
                raise SandboxStateConflictError('sandbox-workspace-active-work')
            return False

        is_neutral = cur['adapter_kind'] in ('shell_echo_provider', 'neutral_http')
        adapter: Any = None
        remote_ws_id = str(cur.get('remote_workspace_id') or derive_sandbox_workspace_id(tenant_id, session_id))
        remote_gen = int(cur.get('remote_generation') or 0)
        if is_neutral:
            conn = store.get_connection(tenant_id=tenant_id, connection_id=cur['connection_id'])
            if conn is None or int(conn.get('config_revision', conn['version'])) != int(cur['connection_revision']):
                if strict:
                    raise PermissionError('sandbox-connection-revision-changed-rebind-required')
                return False
            if not self._neutral_extension_ready(
                tenant_id,
                conn,
                capability_flag='hibernation_supported',
                ctk_evidence_flag='hibernate_fencing_proven',
            ):
                if strict:
                    raise SandboxBoundaryError(501, 'sandbox-hibernation-unsupported', 'neutral connection does not have verified hibernation fencing')
                return False
            adapter = self._build_neutral_adapter_for_connection(tenant_id, conn)
            if not isinstance(adapter, NeutralSandboxLifecyclePort):
                if strict:
                    raise SandboxBoundaryError(501, 'sandbox-hibernation-unsupported', 'adapter does not implement lifecycle port')
                return False
            manifest = adapter.manifest()
            if manifest.get('hibernation_supported') is not True:
                if strict:
                    raise SandboxBoundaryError(501, 'sandbox-hibernation-unsupported', 'provider manifest does not declare hibernation_supported=true')
                return False
            if remote_gen <= 0:
                ws_insp = adapter.inspect_workspace(remote_ws_id)
                raw_ig = ws_insp.get('generation')
                remote_gen = parse_uint64_text(raw_ig) if raw_ig is not None else 0
                if remote_gen <= 0:
                    if strict:
                        raise SandboxStateConflictError('sandbox-remote-generation-unknown')
                    return False
        else:
            hib_fn = getattr(self._sandbox_provider, 'hibernate_workspace', None)
            if not self._sandbox_provider.is_configured() or not callable(hib_fn):
                if strict:
                    raise SandboxBoundaryError(501, 'sandbox-hibernation-unsupported', 'sandbox provider does not support hibernation')
                return False
            # Legacy bindings with `remote_generation == 0` MUST refresh generation via inspect_workspace
            # and refuse to dispatch hibernation without a verified positive generation!
            if remote_gen <= 0:
                ws_insp = self._sandbox_provider.inspect_workspace(remote_ws_id)
                if isinstance(ws_insp, Mapping):
                    raw_ig = (
                        ws_insp.get('workspace_generation')
                        if ws_insp.get('workspace_generation') is not None
                        else ws_insp.get('generation')
                    )
                    remote_gen = parse_uint64_text(raw_ig) if raw_ig is not None else 0
                if remote_gen <= 0:
                    if strict:
                        raise SandboxStateConflictError('sandbox-remote-generation-unknown')
                    return False

        op_id = f'sbop_hib_{secrets.token_hex(12)}'
        claimed_b, _ = store.begin_lifecycle_operation(
            tenant_id=tenant_id,
            session_id=session_id,
            operation_kind='sandbox.workspace.hibernate',
            request_ref=f'hibernate:{op_id}',
            args_digest=f'hibernate:{remote_ws_id}',
            expected_allocation_gen=cur['allocation_gen'],
            expected_state_version=cur['state_version'],
            lifecycle_op_id=op_id,
            lease_expires_at=ts + 60.0,
            idle_before_ts=idle_before_ts,
            now=now,
        )
        # Re-check external work AFTER claim, BEFORE remote HTTP dispatch -> clean pre-dispatch abort if busy!
        if active_work_checker is not None and active_work_checker():
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='active',
                op_status='cancelled',
                error_code='active-work-detected-before-dispatch',
                now=ts,
            )
            if strict:
                raise SandboxStateConflictError('sandbox-workspace-active-work')
            return False

        self._emit_sandbox_lifecycle_event(
            tenant_id, principal_id, session_id,
            kind='sandbox.workspace.hibernating',
            summary='Hibernating idle sandbox workspace',
            payload={'workspace_id': remote_ws_id, 'operation_id': op_id},
        )
        try:
            if is_neutral:
                res = adapter.hibernate_workspace(
                    remote_ws_id,
                    expected_generation=remote_gen,
                    fencing_token=int(claimed_b['fencing_token']),
                    operation_id=op_id,
                    idempotency_key=op_id,
                )
            else:
                hib_fn = self._sandbox_provider.hibernate_workspace  # type: ignore[attr-defined]
                hib_kw: Dict[str, Any] = {}
                if remote_gen > 0:
                    import inspect
                    try:
                        sig = inspect.signature(hib_fn)
                        if 'expected_generation' in sig.parameters or any(
                            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
                        ):
                            hib_kw['expected_generation'] = remote_gen
                    except (TypeError, ValueError):
                        pass
                res = hib_fn(remote_ws_id, **hib_kw)
            if not isinstance(res, Mapping) or str(res.get('state') or '').upper() != 'HIBERNATED':
                raise SandboxBoundaryError(502, 'sandbox-hibernate-ambiguous-response')
            raw_hgen = res.get('hibernation_generation')
            hgen = parse_uint64_text(raw_hgen) if raw_hgen is not None else 0
            if hgen <= 0:
                raise SandboxBoundaryError(502, 'sandbox-hibernate-invalid-generation')
            raw_res_gen = res.get('workspace_generation') if res.get('workspace_generation') is not None else res.get('generation')
            obs_rgen = parse_uint64_text(raw_res_gen) if raw_res_gen is not None else (remote_gen or None)
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='hibernated',
                op_status='completed',
                remote_operation_id=str(res.get('operation_id') or op_id),
                hibernation_gen=hgen,
                remote_generation=obs_rgen,
                result_payload=res,
                now=ts,
            )
            self._invalidate_sandbox_env_cache(tenant_id, session_id)
            with self._sandbox_grants_lock:
                self._sandbox_bound_sessions[(tenant_id, session_id)] = {
                    'workspace_id': remote_ws_id,
                    'state': 'hibernated',
                    'bound_at': claimed_b['created_at'],
                    'updated_at': time.time(),
                }
            self._emit_sandbox_lifecycle_event(
                tenant_id, principal_id, session_id,
                kind='sandbox.workspace.hibernated',
                summary='Sandbox workspace hibernated',
                payload={'workspace_id': remote_ws_id, 'hibernation_gen': hgen},
            )
            return True
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                store.complete_lifecycle_operation(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id,
                    target_binding_state='workspace_lost',
                    op_status='failed',
                    error_code='sandbox-workspace-lost',
                    now=ts,
                )
                self._invalidate_sandbox_env_cache(tenant_id, session_id)
                if strict:
                    raise SandboxBoundaryError(409, 'sandbox-workspace-lost', 'workspace lost during hibernation') from exc
                return False
            if exc.status_code in (400, 401, 403, 422, 501):
                store.complete_lifecycle_operation(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id,
                    target_binding_state='active',
                    op_status='failed',
                    error_code=exc.error_code,
                    now=ts,
                )
                if strict:
                    raise
                return False
            # 408 / 409 / 429 / 5xx / malformed -> keep binding frozen in `hibernating` with `outcome_unknown`!
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='hibernating',
                op_status='outcome_unknown',
                remote_operation_id=str(getattr(exc, 'remote_operation_id', '') or op_id),
                error_code=exc.error_code,
                now=ts,
            )
            if strict:
                raise SandboxBoundaryError(
                    504,
                    'sandbox-hibernate-outcome-unknown',
                    f'operation_id={op_id}; reconciliation required',
                ) from exc
            return False
        except Exception as exc:
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='hibernating',
                op_status='outcome_unknown',
                remote_operation_id=op_id,
                error_code=type(exc).__name__,
                now=ts,
            )
            if strict:
                raise SandboxBoundaryError(
                    504,
                    'sandbox-hibernate-outcome-unknown',
                    f'operation_id={op_id}; reconciliation required',
                ) from exc
            return False

    def _hydrate_binding_internal(
        self,
        tenant_id: str,
        session_id: str,
        *,
        principal_id: str = 'system:hydrate',
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Atomically hydrate a `hibernated` workspace back to `active` via persistent lifecycle+ledger CAS."""
        ts = time.time() if now is None else float(now)
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'no sandbox binding exists')
        cur = store.get_binding(tenant_id=tenant_id, session_id=session_id)
        if cur is None:
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'no sandbox binding exists')
        if cur['state'] != 'hibernated':
            raise SandboxStateConflictError('sandbox-hydrate-invalid-state', f'state={cur["state"]}')

        is_neutral = cur['adapter_kind'] in ('shell_echo_provider', 'neutral_http')
        adapter: Any = None
        remote_ws_id = str(cur.get('remote_workspace_id') or derive_sandbox_workspace_id(tenant_id, session_id))
        hgen = int(cur.get('hibernation_gen') or 0)
        if is_neutral:
            conn = store.get_connection(tenant_id=tenant_id, connection_id=cur['connection_id'])
            if conn is None or int(conn.get('config_revision', conn['version'])) != int(cur['connection_revision']):
                raise PermissionError('sandbox-connection-revision-changed-rebind-required')
            if not self._neutral_extension_ready(
                tenant_id,
                conn,
                capability_flag='hibernation_supported',
                ctk_evidence_flag='hydrate_fencing_proven',
            ):
                raise SandboxBoundaryError(501, 'sandbox-hydration-unsupported', 'neutral connection lacks verified hydration fencing')
            adapter = self._build_neutral_adapter_for_connection(tenant_id, conn)
            if not isinstance(adapter, NeutralSandboxLifecyclePort):
                raise SandboxBoundaryError(501, 'sandbox-hydration-unsupported', 'adapter does not implement lifecycle port')
            if adapter.manifest().get('hibernation_supported') is not True:
                raise SandboxBoundaryError(501, 'sandbox-hydration-unsupported', 'provider manifest does not declare hibernation_supported=true')
        else:
            hyd_fn = getattr(self._sandbox_provider, 'hydrate_workspace', None)
            if not self._sandbox_provider.is_configured() or not callable(hyd_fn):
                raise SandboxBoundaryError(501, 'sandbox-hydration-unsupported', 'sandbox provider does not support hydration')

        op_id = f'sbop_hyd_{secrets.token_hex(12)}'
        claimed_b, _ = store.begin_lifecycle_operation(
            tenant_id=tenant_id,
            session_id=session_id,
            operation_kind='sandbox.workspace.hydrate',
            request_ref=f'hydrate:{op_id}',
            args_digest=f'hydrate:{remote_ws_id}:{hgen}',
            expected_allocation_gen=cur['allocation_gen'],
            expected_state_version=cur['state_version'],
            lifecycle_op_id=op_id,
            lease_expires_at=ts + 90.0,
            now=ts,
        )
        self._emit_sandbox_lifecycle_event(
            tenant_id, principal_id, session_id,
            kind='sandbox.workspace.hydrating',
            summary='Hydrating hibernated sandbox workspace',
            payload={'workspace_id': remote_ws_id, 'hibernation_gen': hgen, 'operation_id': op_id},
        )
        try:
            if is_neutral:
                res = adapter.hydrate_workspace(
                    remote_ws_id,
                    expected_hibernation_generation=hgen,
                    fencing_token=int(claimed_b['fencing_token']),
                    operation_id=op_id,
                    idempotency_key=op_id,
                )
            else:
                hyd_fn = self._sandbox_provider.hydrate_workspace  # type: ignore[attr-defined]
                hyd_kw: Dict[str, Any] = {}
                if hgen > 0:
                    import inspect
                    try:
                        sig = inspect.signature(hyd_fn)
                        if 'expected_generation' in sig.parameters or any(
                            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
                        ):
                            hyd_kw['expected_generation'] = hgen
                    except (TypeError, ValueError):
                        pass
                res = hyd_fn(remote_ws_id, **hyd_kw)
            if not isinstance(res, Mapping) or str(res.get('state') or '').upper() not in ('READY', 'ACTIVE'):
                raise SandboxBoundaryError(502, 'sandbox-hydrate-ambiguous-response')
            raw_hyd_gen = res.get('workspace_generation') if res.get('workspace_generation') is not None else res.get('generation')
            obs_rgen = parse_uint64_text(raw_hyd_gen) if raw_hyd_gen is not None else None
            done_b, _ = store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='active',
                op_status='completed',
                remote_operation_id=str(res.get('operation_id') or op_id),
                remote_generation=obs_rgen,
                result_payload=res,
                now=ts,
            )
            self._invalidate_sandbox_env_cache(tenant_id, session_id)
            with self._sandbox_grants_lock:
                self._sandbox_bound_sessions[(tenant_id, session_id)] = {
                    'workspace_id': remote_ws_id,
                    'state': 'bound',
                    'bound_at': done_b['created_at'],
                    'updated_at': time.time(),
                }
            self._emit_sandbox_lifecycle_event(
                tenant_id, principal_id, session_id,
                kind='sandbox.workspace.ready',
                summary='Sandbox workspace hydrated and ready',
                payload={'workspace_id': remote_ws_id},
            )
            return {'binding': done_b, 'hydrate': dict(res)}
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                store.complete_lifecycle_operation(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id,
                    target_binding_state='workspace_lost',
                    op_status='failed',
                    error_code='sandbox-workspace-lost',
                    now=ts,
                )
                self._invalidate_sandbox_env_cache(tenant_id, session_id)
                raise SandboxBoundaryError(409, 'sandbox-workspace-lost', 'hibernated workspace snapshot missing') from exc
            if exc.status_code in (400, 401, 403, 422, 501):
                store.complete_lifecycle_operation(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id,
                    target_binding_state='hibernated',
                    op_status='failed',
                    error_code=exc.error_code,
                    now=ts,
                )
                raise
            # Timeout / 408 / 409 / 429 / 5xx -> keep frozen in `hydrating` with `outcome_unknown`!
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='hydrating',
                op_status='outcome_unknown',
                remote_operation_id=str(getattr(exc, 'remote_operation_id', '') or op_id),
                error_code=exc.error_code,
                now=ts,
            )
            raise SandboxBoundaryError(
                504,
                'sandbox-hydrate-outcome-unknown',
                f'operation_id={op_id}; reconciliation required',
            ) from exc
        except Exception as exc:
            store.complete_lifecycle_operation(
                tenant_id=tenant_id,
                session_id=session_id,
                expected_allocation_gen=claimed_b['allocation_gen'],
                expected_state_version=claimed_b['state_version'],
                lifecycle_op_id=op_id,
                target_binding_state='hydrating',
                op_status='outcome_unknown',
                remote_operation_id=op_id,
                error_code=type(exc).__name__,
                now=ts,
            )
            raise SandboxBoundaryError(
                504,
                'sandbox-hydrate-outcome-unknown',
                f'operation_id={op_id}; reconciliation required',
            ) from exc

    def hibernate_session_sandbox(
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
            require_active_grant=False,
            sandbox_permission='sandbox:use',
        )
        maint = getattr(self, '_sandbox_maintenance', None)
        active_checker = (
            (lambda: maint._has_active_external_session_work(t_tenant, sid, now=time.time()))
            if maint is not None
            else None
        )
        hibernated = self._hibernate_binding_internal(
            t_tenant,
            sid,
            active_work_checker=active_checker,
            principal_id=caller_principal_id,
            strict=True,
        )
        store = self._get_sandbox_state_store(create=False)
        binding = store.get_binding(tenant_id=t_tenant, session_id=sid) if store is not None else None
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'hibernated': bool(hibernated or (binding is not None and binding['state'] == 'hibernated')),
            'binding': binding,
            'maturity': _honest_maturity(),
        }

    def hydrate_session_sandbox(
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
            sandbox_permission='sandbox:use',
        )
        res = self._hydrate_binding_internal(t_tenant, sid, principal_id=caller_principal_id)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'hydrated': True,
            'binding': res['binding'],
            'result': res['hydrate'],
            'maturity': _honest_maturity(),
        }

    def run_sandbox_maintenance_pass(
        self,
        *,
        now: Optional[float] = None,
        idle_hibernate_seconds: Optional[float] = None,
    ) -> dict:
        maint = getattr(self, '_sandbox_maintenance', None)
        if maint is None:
            maint = SandboxMaintenanceCoordinator(self)
            self._sandbox_maintenance = maint
        eff_idle = (
            float(idle_hibernate_seconds)
            if idle_hibernate_seconds is not None
            else float(getattr(self, '_sandbox_idle_hibernate_seconds', 0.0) or 0.0)
        )
        return maint.run_maintenance_pass(now=now, idle_hibernate_seconds=eff_idle)

    def reap_idle_sandboxes(
        self,
        *,
        now: Optional[float] = None,
        idle_hibernate_seconds: Optional[float] = None,
        limit: int = 32,
    ) -> dict:
        maint = getattr(self, '_sandbox_maintenance', None)
        if maint is None:
            maint = SandboxMaintenanceCoordinator(self)
            self._sandbox_maintenance = maint
        eff_idle = (
            float(idle_hibernate_seconds)
            if idle_hibernate_seconds is not None
            else float(getattr(self, '_sandbox_idle_hibernate_seconds', 0.0) or 0.0)
        )
        return maint.reap_idle_sandboxes(now=now, idle_hibernate_seconds=eff_idle, limit=limit)

    def _provision_composable_workspace_idempotent(
        self,
        tenant_id: str,
        session_id: str,
        init_caps: Sequence[str],
        *,
        network_policy_ref: Optional[str] = None,
        reset: bool = False,
        allow_rebind_revoked: bool = False,
        if_match: Optional[str] = None,
        expected_generation: Optional[int] = None,
        principal_id: str = 'system:sandbox',
    ) -> Tuple[Dict[str, Any], bool]:
        """Unified composable workspace provisioning with strict persisted ownership proof & two-phase reset."""
        if if_match is not None or expected_generation is not None:
            raise SandboxBoundaryError(
                404,
                'sandbox-workspace-not-found',
                'workspace not found while conditional generation precondition was supplied',
            )
        ws_id = derive_sandbox_workspace_id(tenant_id, session_id)
        caps_list = list(dict.fromkeys(init_caps))
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        existing_db = store.get_binding(tenant_id=tenant_id, session_id=session_id)

        adapter_kind = (
            'legacy_composable'
            if isinstance(self._sandbox_provider, ShellEchoSandboxAdapter)
            else str(getattr(self._sandbox_provider, 'adapter_kind', 'legacy_composable'))
        )
        if adapter_kind not in ('legacy_composable', 'shell_echo_provider', 'neutral_http'):
            adapter_kind = 'legacy_composable'
        guarantee_tier = str(getattr(self._sandbox_provider, 'guarantee_tier', 'single_dispatch_attempt'))
        if guarantee_tier not in ('single_dispatch_attempt', 'reconcilable_exec', 'durable_dedup_exec'):
            guarantee_tier = 'single_dispatch_attempt'
        fencing_proven = bool(getattr(self._sandbox_provider, 'endpoint_fencing_proven', False))
        trusted_np = (
            network_policy_ref
            if network_policy_ref is not None
            else (
                existing_db['network_policy_ref']
                if existing_db is not None and existing_db.get('network_policy_ref')
                else (self._default_network_policy_ref() or '')
            )
        )

        # Block non-reset provisioning while an unresolved `outcome_unknown` operation freezes this scope!
        if not reset:
            for op in store.list_operations(tenant_id=tenant_id, session_id=session_id):
                if str(op.get('status') or '') == 'outcome_unknown':
                    raise SandboxOperationFrozenError(
                        'sandbox-scope-frozen-outcome-unknown',
                        blocking_operation_id=str(op.get('operation_id') or ''),
                    )

        # Check existing binding state before ANY remote create call!
        need_two_phase_reset = False
        if existing_db is not None:
            st = str(existing_db['state'])
            if st == 'workspace_lost' and not reset:
                raise SandboxBoundaryError(
                    409,
                    'sandbox-workspace-lost',
                    f'workspace {ws_id} was lost after binding; explicit reset=true required',
                )
            if st == 'revoked' and not (reset or allow_rebind_revoked):
                raise SandboxBoundaryError(
                    409,
                    'sandbox-workspace-revoked',
                    f'workspace {ws_id} was destroyed/revoked; explicit re-provision required',
                )
            if st == 'hibernated' and not reset:
                self._hydrate_binding_internal(tenant_id, session_id, principal_id=principal_id)
                for cap in caps_list:
                    self._call_provider_ensure_capability(ws_id, cap)
                ws_insp = self._sandbox_provider.inspect_workspace(ws_id)
                return ws_insp, False
            if st in ('hibernating', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st}')
            if reset or (st == 'revoked' and allow_rebind_revoked):
                need_two_phase_reset = True

        reset_op_id = ''
        reserved_b: Optional[Dict[str, Any]] = None
        if need_two_phase_reset and existing_db is not None:
            reset_op_id = f'sbop_rst_{secrets.token_hex(12)}'
            reserved_b = store.claim_reset_reservation(
                tenant_id=tenant_id,
                session_id=session_id,
                lifecycle_op_id=reset_op_id,
                lease_expires_at=time.time() + 90.0,
                args_digest=f'reset:{ws_id}',
            )
        elif existing_db is None:
            # Persist positive `allocating` ownership claim BEFORE remote create so 409 convergence
            # has cryptographic/durable proof of ownership matching `(tenant_id, session_id)`.
            store.claim_or_get_binding(
                tenant_id=tenant_id,
                session_id=session_id,
                connection_id=self._sandbox_provider.provider_name(),
                connection_revision=1,
                adapter_kind=adapter_kind,
                approved_profiles=['workspace'],
                network_policy_ref=trusted_np,
                guarantee_tier=guarantee_tier,
                endpoint_fencing_proven=fencing_proven,
                remote_workspace_id=ws_id,
            )

        created = False
        converged_409 = False
        converged_rgen = 0
        converged_alloc_gen = 0
        conv_op_id = ''
        dispatched = False
        ws: Dict[str, Any]
        _ALREADY_EXISTS_409_CODES = frozenset((
            'sandbox-workspace-already-exists',
            'workspace-already-exists',
            'workspace_already_exists',
            'sandbox-already-exists',
            'already_exists',
            'already-exists',
        ))

        def _collect_alias_values(doc_obj: Mapping[str, Any], keys: Tuple[str, ...]) -> List[Any]:
            """Collect ALL present alias values (INCLUDING explicit None) so null/malformed fields fail closed."""
            vals: List[Any] = []
            for k in keys:
                if k in doc_obj:
                    vals.append(doc_obj[k])
            for container_k in ('metadata', 'labels'):
                sub = doc_obj.get(container_k)
                if isinstance(sub, Mapping):
                    for k in keys:
                        if k in sub:
                            vals.append(sub[k])
            return vals

        def _verify_workspace_id_aliases(
            doc_obj: Any,
            *,
            err_status: int,
            err_code: str,
            require_top_level: bool = False,
        ) -> None:
            if not isinstance(doc_obj, Mapping):
                raise SandboxBoundaryError(err_status, err_code, 'invalid workspace payload')
            if require_top_level and not any(k in doc_obj for k in ('id', 'workspace_id')):
                raise SandboxBoundaryError(err_status, err_code, 'missing top-level workspace id in response')
            id_vals = _collect_alias_values(doc_obj, ('id', 'workspace_id'))
            if not id_vals:
                raise SandboxBoundaryError(err_status, err_code, 'missing workspace id in response')
            for v in id_vals:
                if type(v) is not str or v != ws_id:
                    raise SandboxBoundaryError(err_status, err_code, f'expected={ws_id} actual={v!r}')

        def _parse_consistent_generation(
            doc_obj: Mapping[str, Any],
            *,
            err_status: int,
            missing_code: str,
            invalid_code: str,
            require_top_level: bool = False,
        ) -> Optional[int]:
            if require_top_level and not any(k in doc_obj for k in ('workspace_generation', 'generation')):
                raise SandboxBoundaryError(err_status, missing_code, 'missing top-level workspace generation')
            gen_vals = _collect_alias_values(doc_obj, ('workspace_generation', 'generation'))
            if not gen_vals:
                return None
            parsed_vals: List[int] = []
            for raw_g in gen_vals:
                try:
                    parsed_vals.append(parse_uint64_text(raw_g))
                except ValueError as exc_g:
                    raise SandboxBoundaryError(err_status, invalid_code, 'invalid workspace generation') from exc_g
            if len(set(parsed_vals)) > 1:
                raise SandboxBoundaryError(err_status, invalid_code, f'conflicting generation aliases: {parsed_vals}')
            return parsed_vals[0]

        def _verify_409_workspace_proof(
            doc: Any,
            *,
            expected_alloc_gen: int,
            expected_binding_id: str,
            expected_rgen: int,
            require_allocation_proof: bool = False,
            require_generation_advance: bool = False,
        ) -> int:
            _verify_workspace_id_aliases(
                doc,
                err_status=409,
                err_code='sandbox-ownership-proof-mismatch',
                require_top_level=require_allocation_proof,
            )
            # Reject ANY missing, explicit null, or conflicting tenant/session/allocation/binding/generation alias!
            tid_vals = _collect_alias_values(doc, ('tenant_id', 'owner_tenant_id'))
            if not tid_vals or any(type(v) is not str or v != tenant_id for v in tid_vals):
                raise SandboxBoundaryError(409, 'sandbox-ownership-proof-missing-tenant', 'remote owner tenant proof missing or mismatched')
            sid_vals = _collect_alias_values(doc, ('session_id', 'owner_session_id'))
            if not sid_vals or any(type(v) is not str or v != session_id for v in sid_vals):
                raise SandboxBoundaryError(409, 'sandbox-ownership-proof-missing-session', 'remote owner session proof missing or mismatched')
            ag_vals = _collect_alias_values(doc, ('allocation_gen', 'owner_allocation_gen'))
            if require_allocation_proof and not ag_vals:
                raise SandboxBoundaryError(
                    409, 'sandbox-allocation-proof-mismatch',
                    'reset 409 convergence requires explicit remote allocation_gen proof for the new allocation',
                )
            for raw_ag in ag_vals:
                try:
                    rem_ag = parse_uint64_text(raw_ag)
                except ValueError as exc_ag:
                    raise SandboxBoundaryError(409, 'sandbox-allocation-proof-mismatch', 'invalid allocation_gen') from exc_ag
                if rem_ag != int(expected_alloc_gen):
                    raise SandboxBoundaryError(
                        409, 'sandbox-allocation-proof-mismatch',
                        f'expected allocation_gen={expected_alloc_gen} actual={rem_ag}',
                    )
            bid_vals = _collect_alias_values(doc, ('binding_id', 'allocation_id'))
            for raw_bid in bid_vals:
                if type(raw_bid) is not str or raw_bid != expected_binding_id:
                    raise SandboxBoundaryError(409, 'sandbox-allocation-proof-mismatch', 'binding_id/allocation_id mismatch')
            remote_np = doc.get('network_policy_ref')
            if trusted_np:
                if type(remote_np) is not str or remote_np != trusted_np:
                    raise SandboxBoundaryError(409, 'sandbox-network-policy-mismatch', 'existing workspace network policy missing or differs')
            insp_rgen = _parse_consistent_generation(
                doc,
                err_status=409,
                missing_code='sandbox-generation-proof-missing',
                invalid_code='sandbox-generation-proof-invalid',
                require_top_level=require_allocation_proof,
            )
            if insp_rgen is None:
                raise SandboxBoundaryError(409, 'sandbox-generation-proof-missing', 'existing workspace generation proof missing')
            if insp_rgen <= 0:
                raise SandboxBoundaryError(409, 'sandbox-generation-proof-invalid', 'existing workspace generation must be positive')
            if require_generation_advance:
                if expected_rgen > 0 and insp_rgen <= expected_rgen:
                    raise SandboxBoundaryError(409, 'sandbox-generation-mismatch', 'reset 409 workspace generation did not advance')
            elif expected_rgen > 0 and insp_rgen != expected_rgen:
                raise SandboxBoundaryError(409, 'sandbox-generation-mismatch', 'existing workspace generation differs')
            return insp_rgen

        try:
            dispatched = True
            if network_policy_ref is not None:
                ws = self._sandbox_provider.create_workspace(ws_id, caps_list, network_policy_ref=network_policy_ref)
            else:
                ws = self._sandbox_provider.create_workspace(ws_id, caps_list)
            created = True
        except SandboxBoundaryError as exc:
            if exc.status_code == 409:
                # Exact error-code allowlist ONLY (NEVER substring match!)
                err_low = str(exc.error_code or '').strip().lower()
                is_explicit_exists = err_low in _ALREADY_EXISTS_409_CODES
                if not is_explicit_exists:
                    if reserved_b is not None:
                        store.mark_reset_outcome_unknown(
                            tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=exc.error_code
                        )
                    raise
                conv_reserved = False
                conv_side_effect_dispatched = False
                try:
                    # Strict positive ownership, allocation, generation, and unblocked-state verification BEFORE attach!
                    cur_b = store.get_binding(tenant_id=tenant_id, session_id=session_id)
                    if cur_b is None or cur_b['tenant_id'] != tenant_id or cur_b['session_id'] != session_id:
                        raise SandboxBoundaryError(409, 'sandbox-ownership-proof-missing', 'no local binding ownership claim')
                    if cur_b['remote_workspace_id'] and cur_b['remote_workspace_id'] != ws_id:
                        raise SandboxBoundaryError(409, 'sandbox-ownership-workspace-mismatch', 'local workspace id differs')
                    if not need_two_phase_reset and cur_b['state'] in ('workspace_lost', 'draining', 'revoked', 'hibernating', 'hydrating'):
                        raise SandboxBoundaryError(409, 'sandbox-binding-state-blocks-convergence', f'state={cur_b["state"]}')
                    if str(cur_b.get('lifecycle_op_id') or '') not in ('', reset_op_id):
                        raise SandboxBoundaryError(409, 'sandbox-lifecycle-reservation-blocks-convergence')
                    ws_insp = self._sandbox_provider.inspect_workspace(ws_id)
                    persisted_rgen = int(cur_b.get('remote_generation') or 0)
                    expected_ag = int(cur_b['allocation_gen']) + (1 if need_two_phase_reset else 0)
                    insp_rgen = _verify_409_workspace_proof(
                        ws_insp,
                        expected_alloc_gen=expected_ag,
                        expected_binding_id=str(cur_b['binding_id']),
                        expected_rgen=persisted_rgen,
                        require_allocation_proof=bool(reserved_b is not None),
                        require_generation_advance=bool(reserved_b is not None),
                    )
                    # Acquire durable convergence reservation + ledger op BEFORE ANY remote attach!
                    if reserved_b is None:
                        conv_op_id = f'sbop_cnv_{secrets.token_hex(12)}'
                        store.begin_convergence_reservation(
                            tenant_id=tenant_id,
                            session_id=session_id,
                            expected_allocation_gen=int(cur_b['allocation_gen']),
                            lifecycle_op_id=conv_op_id,
                            lease_expires_at=time.time() + 90.0,
                            args_digest=f'converge:{ws_id}:{",".join(caps_list)}',
                            ignore_operation_id=reset_op_id,
                        )
                        conv_reserved = True
                    else:
                        store.begin_convergence_reservation(
                            tenant_id=tenant_id,
                            session_id=session_id,
                            expected_allocation_gen=int(cur_b['allocation_gen']),
                            lifecycle_op_id=reset_op_id,
                            lease_expires_at=time.time() + 90.0,
                            args_digest=f'converge:{ws_id}:{",".join(caps_list)}',
                            ignore_operation_id=reset_op_id,
                        )
                    for cap in caps_list:
                        conv_side_effect_dispatched = True
                        self._call_provider_ensure_capability(ws_id, cap)
                    ws = self._sandbox_provider.inspect_workspace(ws_id)
                    # Re-verify ALL ownership, allocation (still required on reset!), policy & exact generation proofs on final inspect!
                    _verify_409_workspace_proof(
                        ws,
                        expected_alloc_gen=expected_ag,
                        expected_binding_id=str(cur_b['binding_id']),
                        expected_rgen=insp_rgen,
                        require_allocation_proof=bool(reserved_b is not None),
                        require_generation_advance=False,
                    )
                    created = False
                    converged_409 = True
                    converged_rgen = insp_rgen
                    converged_alloc_gen = int(cur_b['allocation_gen'])
                except BaseException as conv_exc:
                    err_tag = getattr(conv_exc, 'error_code', getattr(conv_exc, 'code', type(conv_exc).__name__))
                    if reserved_b is not None:
                        store.mark_reset_outcome_unknown(
                            tenant_id=tenant_id,
                            session_id=session_id,
                            lifecycle_op_id=reset_op_id,
                            error_code=str(err_tag),
                        )
                    elif conv_reserved and conv_op_id:
                        store.abort_or_freeze_convergence(
                            tenant_id=tenant_id,
                            session_id=session_id,
                            lifecycle_op_id=conv_op_id,
                            dispatched=conv_side_effect_dispatched,
                            error_code=str(err_tag),
                        )
                    raise
            elif reserved_b is not None:
                if exc.status_code in (400, 401, 403, 422):
                    store.abort_reset_reservation(
                        tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=exc.error_code
                    )
                else:
                    store.mark_reset_outcome_unknown(
                        tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=exc.error_code
                    )
                raise
            else:
                raise
        except PermissionError as exc:
            if reserved_b is not None:
                if not dispatched:
                    store.abort_reset_reservation(
                        tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=str(exc)[:128]
                    )
                else:
                    store.mark_reset_outcome_unknown(
                        tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=str(exc)[:128]
                    )
            raise
        except Exception as exc:
            if reserved_b is not None:
                # Any post-dispatch failure (including response parse ValueError!) freezes as outcome_unknown!
                store.mark_reset_outcome_unknown(
                    tenant_id=tenant_id, session_id=session_id, lifecycle_op_id=reset_op_id, error_code=type(exc).__name__
                )
            raise

        try:
            # Verify exact & consistent returned workspace identity across all aliases (incl. null rejection) BEFORE committing!
            _verify_workspace_id_aliases(
                ws,
                err_status=502,
                err_code='sandbox-reset-workspace-id-mismatch' if reserved_b is not None else 'sandbox-create-workspace-id-mismatch',
                require_top_level=bool(reserved_b is not None),
            )
            obs_rgen_opt = _parse_consistent_generation(
                ws,
                err_status=502,
                missing_code='sandbox-reset-missing-generation',
                invalid_code='sandbox-reset-invalid-generation' if reserved_b is not None else 'sandbox-create-invalid-generation',
                require_top_level=bool(reserved_b is not None),
            )
            obs_rgen = 0 if obs_rgen_opt is None else obs_rgen_opt
            if reserved_b is not None:
                # Reset response MUST provide a positive uint64 generation; missing/zero/conflicting freezes outcome_unknown!
                if obs_rgen_opt is None or obs_rgen <= 0:
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-reset-missing-generation',
                        'reset response missing positive workspace generation',
                    )
                store.commit_rebind_after_reset(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=reserved_b['allocation_gen'],
                    expected_state_version=reserved_b['state_version'],
                    lifecycle_op_id=reset_op_id,
                    connection_id=self._sandbox_provider.provider_name(),
                    connection_revision=1,
                    adapter_kind=adapter_kind,
                    approved_profiles=['workspace'],
                    network_policy_ref=trusted_np,
                    guarantee_tier=guarantee_tier,
                    endpoint_fencing_proven=fencing_proven,
                    remote_workspace_id=ws_id,
                    remote_generation=obs_rgen,
                )
            elif converged_409:
                # Atomically complete convergence ledger op & attach converged workspace in ONE tx!
                store.commit_converged_binding(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    expected_allocation_gen=converged_alloc_gen,
                    remote_workspace_id=ws_id,
                    remote_generation=converged_rgen,
                    ignore_operation_id=reset_op_id,
                    convergence_op_id=conv_op_id,
                )
        except BaseException as post_exc:
            err_tag = getattr(post_exc, 'error_code', getattr(post_exc, 'code', type(post_exc).__name__))
            if reserved_b is not None:
                try:
                    store.mark_reset_outcome_unknown(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        lifecycle_op_id=reset_op_id,
                        error_code=str(err_tag),
                    )
                except Exception:
                    pass
            elif converged_409 and conv_op_id:
                try:
                    store.abort_or_freeze_convergence(
                        tenant_id=tenant_id,
                        session_id=session_id,
                        lifecycle_op_id=conv_op_id,
                        dispatched=True,
                        error_code=str(err_tag),
                    )
                except Exception:
                    pass
            raise

        if reserved_b is not None or converged_409:
            with self._sandbox_grants_lock:
                self._sandbox_bound_sessions[(tenant_id, session_id)] = {
                    'workspace_id': ws_id,
                    'state': 'bound',
                    'bound_at': time.time(),
                    'updated_at': time.time(),
                }
                if trusted_np:
                    self._sandbox_session_network_policies[(tenant_id, session_id)] = trusted_np
        else:
            self._mark_session_sandbox_bound(
                tenant_id,
                session_id,
                workspace_id=ws_id,
                network_policy_ref=trusted_np if network_policy_ref is not None or trusted_np else None,
                remote_generation=obs_rgen if obs_rgen > 0 else None,
            )
        return ws, created

    def _call_provider_ensure_capability(
        self,
        ws_id: str,
        cap: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        fn = self._sandbox_provider.ensure_capability
        kw: Dict[str, Any] = {'access_mode': access_mode, 'if_match': if_match}
        if timeout_seconds is not None:
            import inspect
            try:
                sig = inspect.signature(fn)
                if 'timeout_seconds' in sig.parameters or any(
                    p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
                ):
                    kw['timeout_seconds'] = timeout_seconds
            except (TypeError, ValueError):
                pass
        return fn(ws_id, cap, **kw)

    def list_tenant_sandbox_capabilities(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> dict:
        self._authorize(caller_tenant_id, caller_principal_id, target_tenant_id, 'agent:grant:read')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        eff = self._resolve_effective_capability_policy(t_tenant)
        if eff.enforced and not eff.sandbox_enabled:
            return {
                'tenant_id': t_tenant,
                'sandbox': {'provider': self._sandbox_provider.provider_name(), 'configured': False, 'reachable': False},
                'sandbox_enabled': False,
                'capabilities': [],
                'network_policies': [],
                'default_network_policy_ref': None,
                'maturity': _honest_maturity(),
            }
        caps: List[Dict[str, Any]] = []
        network_policies: List[Dict[str, Any]] = []
        # Check tenant default or active neutral connection before legacy provider!
        neutral_conn: Optional[Dict[str, Any]] = None
        sbx_store = self._get_sandbox_state_store(create=False)
        if sbx_store is not None:
            if eff.default_sandbox_connection_id:
                cand = sbx_store.get_connection(tenant_id=t_tenant, connection_id=eff.default_sandbox_connection_id)
                if cand is not None and cand['state'] == 'active' and cand['adapter_kind'] in ('shell_echo_provider', 'neutral_http'):
                    neutral_conn = cand
            elif not self._sandbox_provider.is_configured():
                active = [
                    c for c in sbx_store.list_connections(tenant_id=t_tenant, include_archived=False)
                    if c['state'] == 'active' and c['adapter_kind'] in ('shell_echo_provider', 'neutral_http')
                ]
                if active:
                    neutral_conn = next((c for c in active if c['connection_id'] == 'default'), active[0])
        if neutral_conn is not None:
            try:
                caps = self._list_entitled_sandbox_capabilities(
                    t_tenant, neutral_conn=neutral_conn, raise_on_error=True
                )
                health = {
                    'provider': neutral_conn['connection_id'],
                    'adapter_kind': neutral_conn['adapter_kind'],
                    'configured': True,
                    'reachable': neutral_conn.get('health_status') != 'unhealthy',
                    'capability_count': len(caps),
                }
            except Exception as exc:
                health = {
                    'provider': neutral_conn['connection_id'],
                    'adapter_kind': neutral_conn['adapter_kind'],
                    'configured': True,
                    'reachable': False,
                    'error': getattr(exc, 'error_code', type(exc).__name__),
                }
        elif not self._sandbox_provider.is_configured():
            health = self._sandbox_provider.health()
        else:
            try:
                caps = self._list_entitled_sandbox_capabilities(t_tenant, raise_on_error=True)
                network_policies = self._safe_list_network_policies()
                health = {
                    'provider': self._sandbox_provider.provider_name(),
                    'configured': True,
                    'reachable': True,
                    'capability_count': len(caps),
                }
            except SandboxBoundaryError as exc:
                health = {
                    'provider': self._sandbox_provider.provider_name(),
                    'configured': True,
                    'reachable': False,
                    'error': exc.error_code,
                }
        return {
            'tenant_id': t_tenant,
            'sandbox': health,
            'capabilities': caps,
            'network_policies': network_policies,
            'default_network_policy_ref': self._default_network_policy_ref(),
            'maturity': _honest_maturity(),
        }

    def get_session_sandbox(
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
        with self._sandbox_grants_lock:
            owned = self._prune_expired_sandbox_grants_locked((t_tenant, sid))
            tracked_grants = sorted(owned.keys())
        # Check active neutral binding first so Workspace reflects neutral provider status accurately!
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            sbx_store = self._get_sandbox_state_store(create=False)
            binding = sbx_store.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store is not None else None
            is_attached = bool(binding is not None and binding['state'] == 'active' and binding['remote_workspace_id'])
            is_lost = bool(binding is not None and binding['state'] == 'workspace_lost')
            is_hibernated = bool(binding is not None and binding['state'] == 'hibernated')
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'connection_id': neutral_conn['connection_id'],
                'workspace_id': binding['remote_workspace_id'] if binding and binding['remote_workspace_id'] else ws_id,
                'attached': is_attached,
                'workspace_lost': is_lost,
                'hibernated': is_hibernated,
                'workspace': {'id': binding['remote_workspace_id'], 'status': binding['state']} if binding else None,
                'active_grant_ids': tracked_grants,
                'network_policies': [],
                'default_network_policy_ref': None,
                'sandbox': {
                    'provider': neutral_conn['connection_id'],
                    'configured': True,
                    'reachable': neutral_conn['health_status'] != 'unhealthy',
                },
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=is_attached, workspace=None),
                'maturity': _honest_maturity(),
            }
        health = self._sandbox_provider.health()
        if not self._sandbox_provider.is_configured():
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': False,
                'hibernated': False,
                'workspace': None,
                'active_grant_ids': tracked_grants,
                'network_policies': [],
                'default_network_policy_ref': None,
                'sandbox': health,
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=False, workspace=None),
                'maturity': _honest_maturity(),
            }
        # Never wake a hibernated workspace on GET!
        sbx_store_leg = self._get_sandbox_state_store(create=False)
        persisted_leg = sbx_store_leg.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store_leg is not None else None
        network_policies = self._safe_list_network_policies()
        default_np = self._default_network_policy_ref()
        if persisted_leg is not None and persisted_leg['state'] == 'hibernated':
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': False,
                'workspace_lost': False,
                'hibernated': True,
                'workspace': {'id': ws_id, 'status': 'hibernated', 'hibernation_gen': persisted_leg.get('hibernation_gen', 0)},
                'active_grant_ids': tracked_grants,
                'network_policies': network_policies,
                'default_network_policy_ref': default_np,
                'sandbox': health,
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=False, workspace=None),
                'maturity': _honest_maturity(),
            }
        try:
            ws = self._sandbox_provider.inspect_workspace(ws_id)
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': True,
                'hibernated': False,
                'workspace': ws,
                'active_grant_ids': tracked_grants,
                'network_policies': network_policies,
                'default_network_policy_ref': default_np,
                'sandbox': health,
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=True, workspace=ws),
                'maturity': _honest_maturity(),
            }
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                status_404 = self._handle_bound_workspace_404(
                    t_tenant,
                    sid,
                    workspace_id=ws_id,
                    auto_hydrate=False,
                    raise_on_lost=False,
                    confirm_missing=False,
                )
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'workspace_id': ws_id,
                    'attached': False,
                    'workspace_lost': status_404 == 'workspace_lost',
                    'hibernated': status_404 == 'hibernated',
                    'workspace': None,
                    'active_grant_ids': tracked_grants,
                    'network_policies': network_policies,
                    'default_network_policy_ref': default_np,
                    'sandbox': health,
                    'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=False, workspace=None),
                    'maturity': _honest_maturity(),
                }
            raise

    def _list_enabled_sandbox_capabilities(
        self,
        tenant_id: str = '',
        *,
        session_id: Optional[str] = None,
        force_refresh: bool = False,
    ) -> List[Dict[str, Any]]:
        if tenant_id:
            return self._list_entitled_sandbox_capabilities(
                tenant_id, session_id=session_id, force_refresh=force_refresh
            )
        normalized, _ = self._list_cached_provider_capabilities(force_refresh=force_refresh)
        return normalized

    def _default_sandbox_capabilities(self) -> List[str]:
        """Start minimal with lightweight `coding`; attach heavier capabilities dynamically on demand."""
        return ['coding']

    def _preferred_exec_capability(self, tenant_id: str = '', session_id: str = '') -> str:
        """Default exec slot is lightweight `coding`; heavier slots (`office`, `full`) attach on demand."""
        return 'coding'

    def _require_sandbox_capability_entitlement(
        self,
        eff: EffectiveCapabilityPolicy,
        capability: str,
        *,
        tenant_id: str = '',
        access_mode: Optional[str] = None,
        operation_kind: str = 'slot',
        descriptor: Optional[Mapping[str, Any]] = None,
        neutral_conn: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Unified fail-closed slot & operation authorization across all sandbox/computer entrypoints."""
        if operation_kind in ('exec', 'code_interpreter') and capability in NON_EXEC_SANDBOX_SLOTS:
            raise SandboxBoundaryError(
                400,
                'sandbox-slot-does-not-support-exec',
                f'slot {capability!r} does not support command or code execution',
            )
        if eff.enforced:
            if not eff.sandbox_enabled:
                raise PermissionError('capability-entitlement-denied:sandbox')
            if not eff.allows_sandbox_profile('workspace'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:workspace')
            # Enforce static operation-level profile requirements FIRST (zero remote calls on denial!)
            if operation_kind == 'exec' and not eff.allows_sandbox_profile('exec'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:exec')
            if operation_kind == 'code_interpreter' and not eff.allows_sandbox_profile('code_interpreter'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:code_interpreter')
            if operation_kind == 'files' and not eff.allows_sandbox_profile('files'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:files')
            if access_mode == 'control' and not eff.allows_sandbox_profile('takeover'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:takeover')
            if (access_mode in ('view', 'control') or operation_kind == 'observation') and not eff.allows_sandbox_profile('observation'):
                raise PermissionError('capability-entitlement-denied:sandbox_profile:observation')
            # Enforce server-known static minimum profile floors BEFORE any remote catalog query!
            # Builtin slot floors (`office` -> `document_render`, `browser` -> `browser`+`observation`, etc.)
            # and trusted custom slot registry minimums are authoritative server-side floors that a provider
            # catalog can only tighten, never weaken — rejecting statically guarantees ZERO remote calls!
            base_floor = BUILTIN_SLOT_BASE_PROFILES.get(capability)
            if base_floor is not None:
                for prof in base_floor:
                    if not eff.allows_sandbox_profile(prof):
                        raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{prof}')
            else:
                trusted_pre = self._trusted_slot_profiles_for_tenant(tenant_id) if tenant_id else {}
                if capability not in trusted_pre:
                    raise PermissionError(f'capability-entitlement-denied:unregistered_custom_slot:{capability}')
                for prof in trusted_pre[capability]:
                    if not eff.allows_sandbox_profile(prof):
                        raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{prof}')

        # Resolve descriptor & conflict status FAIL-CLOSED when entitlements are enforced
        # or on a Neutral provider connection — catalog unavailability (e.g. HTTP 503) MUST NEVER
        # drop disabled/additional-profile constraints and fall back to builtin floors!
        # Unenforced legacy composable sessions avoid extra cold-path catalog round-trips unless
        # a descriptor was explicitly supplied by the caller.
        eff_desc = descriptor
        if (
            eff_desc is None
            and (eff.enforced or neutral_conn is not None)
            and (neutral_conn is not None or self._sandbox_provider.is_configured())
        ):
            try:
                cached_caps, conflicts = self._list_cached_provider_capabilities(
                    tenant_id=tenant_id, neutral_conn=neutral_conn, raise_on_error=True
                )
            except (SandboxBoundaryError, OSError) as cat_exc:
                raise PermissionError(
                    f'capability-entitlement-denied:catalog_unavailable:{capability}'
                ) from cat_exc
            if capability in conflicts:
                raise PermissionError(f'capability-entitlement-denied:conflicting_descriptor:{capability}')
            eff_desc = next((c for c in cached_caps if c.get('id') == capability), None)

        trusted = self._trusted_slot_profiles_for_tenant(tenant_id) if tenant_id else {}
        if eff_desc is not None and eff_desc.get('enabled') is not True:
            raise PermissionError(f'capability-entitlement-denied:slot_disabled:{capability}')
        if not eff.enforced:
            if eff_desc is not None:
                try:
                    resolve_slot_required_profiles(
                        capability,
                        access_mode=access_mode,
                        descriptor=eff_desc,
                        trusted_slot_profiles=trusted,
                        enforced=False,
                        operation_kind=operation_kind,
                    )
                except ValueError as exc:
                    raise PermissionError(f'capability-entitlement-denied:{exc}') from exc
            return

        try:
            req_profiles = resolve_slot_required_profiles(
                capability,
                access_mode=access_mode,
                descriptor=eff_desc,
                trusted_slot_profiles=trusted,
                enforced=True,
                operation_kind=operation_kind,
            )
        except ValueError as exc:
            raise PermissionError(f'capability-entitlement-denied:{exc}') from exc
        if req_profiles is None:
            raise PermissionError(f'capability-entitlement-denied:unregistered_custom_slot:{capability}')
        for prof in req_profiles:
            if not eff.allows_sandbox_profile(prof):
                raise PermissionError(f'capability-entitlement-denied:sandbox_profile:{prof}')

    def _preferred_office_capability(self, tenant_id: str = '', session_id: str = '') -> str:
        """Select on-demand `office` slot when entitled & enabled, otherwise fail closed to `coding`."""
        if tenant_id and session_id:
            try:
                eff = self._resolve_effective_capability_policy(tenant_id, session_id=session_id)
            except Exception:
                return self._preferred_exec_capability(tenant_id, session_id)
            if eff.enforced and not eff.allows_sandbox_profile('document_render'):
                return self._preferred_exec_capability(tenant_id, session_id)
        caps = self._list_enabled_sandbox_capabilities(tenant_id=tenant_id, session_id=session_id)
        if any(c.get('id') == 'office' for c in caps):
            return 'office'
        return self._preferred_exec_capability(tenant_id, session_id)

    @staticmethod
    def _build_runtime_date_context(payload: Mapping[str, Any]) -> str:
        """Build an authoritative server-clock date/time context note (always present; fails closed on invalid client_timezone)."""
        if 'client_timezone' not in payload:
            now = datetime.now().astimezone()
            tz_label = now.tzname() or 'UTC'
        else:
            raw_tz = payload['client_timezone']
            if not isinstance(raw_tz, str):
                raise ValueError('agent-invalid-client-timezone')
            tz_clean = raw_tz.strip()
            if not tz_clean or len(tz_clean) > 64 or any(ord(c) < 32 or ord(c) == 127 for c in tz_clean):
                raise ValueError('agent-invalid-client-timezone')
            try:
                tz_obj = ZoneInfo(tz_clean)
                now = datetime.now(tz_obj)
                tz_label = tz_clean
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError('agent-invalid-client-timezone') from exc
        offset = now.strftime('%z')
        offset_fmt = f'UTC{offset[:3]}:{offset[3:]}' if len(offset) == 5 else 'UTC'
        weekday = now.strftime('%A')
        year = now.strftime('%Y')
        return (
            f'[Runtime Clock Context: Authoritative current date and time (day granularity for prompt-cache stability) is '
            f'{now.strftime("%Y-%m-%d")} ({weekday}) {tz_label} ({offset_fmt}). '
            f'Always use {year} and this verified date for "today", recency checks, filenames, trading status, '
            f'and reports—never default to outdated training-cutoff years; run `date` in sandbox if minute-level precision is required.]'
        )

    def _sandbox_env_cache_state(
        self,
    ) -> Tuple[threading.Lock, OrderedDict[str, Tuple[float, Dict[str, Any], Tuple[int, int]]], OrderedDict[str, int]]:
        lock = getattr(self, '_sandbox_env_cache_lock', None)
        cache = getattr(self, '_sandbox_env_cache', None)
        gens = getattr(self, '_sandbox_env_cache_gen', None)
        if lock is None or cache is None or gens is None or not isinstance(gens, OrderedDict):
            lock = threading.Lock()
            cache = OrderedDict()
            gens = OrderedDict(gens) if isinstance(gens, dict) else OrderedDict()
            self._sandbox_env_cache_lock = lock
            self._sandbox_env_cache = cache
            self._sandbox_env_cache_gen = gens
        return lock, cache, gens

    def _invalidate_sandbox_env_cache(self, tenant_id: str, session_id: str) -> None:
        ws_key = derive_sandbox_workspace_id(tenant_id, session_id)
        lock, cache, gens = self._sandbox_env_cache_state()
        with lock:
            cache.pop(ws_key, None)
            gens[ws_key] = gens.get(ws_key, 0) + 1
            gens.move_to_end(ws_key)
            while len(gens) > _SANDBOX_ENV_CACHE_GEN_MAX_ENTRIES:
                gens.popitem(last=False)

    def _probe_sandbox_environment_summary(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        available_capabilities: Optional[Iterable[str]] = None,
        entitled_capabilities: Optional[Iterable[Mapping[str, Any]]] = None,
    ) -> Optional[str]:
        if not self._sandbox_provider.is_configured():
            return None
        try:
            if self._resolve_session_neutral_connection(
                target_tenant_id, session_id, for_execution=False
            ) is not None:
                return None
        except Exception:
            return None
        # Never probe or silently reactivate non-active bindings (`workspace_lost`, `revoked`,
        # `draining`, `hibernating`, `hibernated`, `hydrating`).
        sbx_store = self._get_sandbox_state_store(create=False)
        persisted_b = sbx_store.get_binding(tenant_id=target_tenant_id, session_id=session_id) if sbx_store is not None else None
        if persisted_b is not None and persisted_b['state'] in (
            'workspace_lost', 'draining', 'revoked', 'hibernating', 'hibernated', 'hydrating'
        ):
            return None
        if hasattr(self, '_assert_no_human_control_takeover'):
            try:
                self._assert_no_human_control_takeover(target_tenant_id, session_id)
            except Exception:
                return None
        if entitled_capabilities is not None:
            entitled_list = [dict(c) for c in entitled_capabilities if isinstance(c, Mapping)]
        else:
            entitled_list = self._list_entitled_sandbox_capabilities(target_tenant_id, session_id=session_id)
        if available_capabilities is None:
            avail_cap_ids = [str(c.get('id') or '') for c in entitled_list if c.get('id')]
        else:
            avail_cap_ids = [str(c).strip() for c in available_capabilities if isinstance(c, str) and c.strip()]

        binding_sig = (
            (int(persisted_b['allocation_gen']), int(persisted_b.get('state_version', 1)))
            if persisted_b is not None
            else (0, 0)
        )
        ws_key = derive_sandbox_workspace_id(target_tenant_id, session_id)
        now = time.monotonic()
        lock, cache, gens = self._sandbox_env_cache_state()
        with lock:
            cached = cache.get(ws_key)
            if cached is not None:
                if len(cached) == 3:
                    exp, probe_data, cached_sig = cached
                else:
                    exp, probe_data = cached  # type: ignore[misc]
                    cached_sig = binding_sig
                if now < exp and isinstance(probe_data, dict) and cached_sig == binding_sig:
                    cache.move_to_end(ws_key)
                    return format_sandbox_environment_summary(
                        probe_data,
                        available_capabilities=avail_cap_ids,
                        entitled_capabilities=entitled_list,
                    )
                cache.pop(ws_key, None)
            probe_gen = gens.get(ws_key, 0)

        cmd = f'python3 -c {shlex.quote(_SANDBOX_ENV_PROBE_SCRIPT)}'
        preferred_cap = self._preferred_exec_capability(target_tenant_id, session_id)
        try:
            exec_res = self.exec_session_sandbox(
                caller_tenant_id,
                caller_principal_id,
                target_tenant_id,
                session_id,
                {'command': cmd, 'capability': preferred_cap, 'timeout_seconds': 20},
                auto_create=False,
            )
        except Exception:
            return None

        inner = exec_res.get('exec') if isinstance(exec_res, dict) else None
        raw_res = inner.get('result') if isinstance(inner, dict) else None
        if not isinstance(raw_res, dict) or raw_res.get('exit_code') != 0:
            return None
        stdout = str(raw_res.get('stdout') or '').strip()
        if not stdout:
            return None
        last_line = stdout.splitlines()[-1].strip()
        try:
            parsed = json.loads(last_line)
        except ValueError:
            return None
        if not isinstance(parsed, dict) or not isinstance(parsed.get('python'), str):
            return None

        # Discard probe if binding rebind/lifecycle/state_version drifted during probe execution!
        post_b = sbx_store.get_binding(tenant_id=target_tenant_id, session_id=session_id) if sbx_store is not None else None
        if post_b is not None and post_b['state'] != 'active':
            return None
        post_sig = (
            (int(post_b['allocation_gen']), int(post_b.get('state_version', 1)))
            if post_b is not None
            else (0, 0)
        )
        if post_sig != binding_sig:
            return None
        with lock:
            if gens.get(ws_key, 0) == probe_gen:
                cache[ws_key] = (now + _SANDBOX_ENV_CACHE_TTL_SECONDS, parsed, post_sig)
                cache.move_to_end(ws_key)
                while len(cache) > _SANDBOX_ENV_CACHE_MAX_ENTRIES:
                    cache.popitem(last=False)
        return format_sandbox_environment_summary(
            parsed,
            available_capabilities=avail_cap_ids,
            entitled_capabilities=entitled_list,
        )

    def _build_turn_runtime_context(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: Mapping[str, Any],
        *,
        sandbox_enabled: bool,
        planner_enabled: bool,
    ) -> Optional[str]:
        parts: List[str] = []
        has_client_tz = 'client_timezone' in payload
        web_search_enabled = bool(payload.get('enable_web_search'))
        if has_client_tz or sandbox_enabled or planner_enabled or web_search_enabled:
            parts.append(self._build_runtime_date_context(payload))
        avail_cap_ids: List[str] = []
        is_neutral_minimal = False
        if sandbox_enabled:
            neutral_conn: Optional[Dict[str, Any]] = None
            neutral_resolve_error = ''
            try:
                neutral_conn = self._resolve_session_neutral_connection(
                    target_tenant_id, session_id, for_execution=False
                )
            except Exception as exc:
                neutral_conn = None
                neutral_resolve_error = getattr(exc, 'code', getattr(exc, 'error_code', type(exc).__name__))

            if neutral_resolve_error:
                # Fail closed — never fall back to legacy composable catalog when neutral resolution fails!
                is_neutral_minimal = True
                parts.append(
                    '[Sandbox Neutral Provider Mode]\n'
                    f'- Sandbox connection resolution unavailable ({neutral_resolve_error}). Do not assume legacy slots or paths.'
                )
            elif neutral_conn is not None:
                is_neutral_minimal = True
                try:
                    eff = self._resolve_effective_capability_policy(target_tenant_id, session_id=session_id)
                except Exception:
                    eff = None
                if eff is None:
                    approved_profs: List[str] = []
                    entitled_neutral_caps: List[Dict[str, Any]] = []
                else:
                    approved_profs = [
                        p for p in (neutral_conn.get('approved_profiles') or ())
                        if not eff.enforced or eff.allows_sandbox_profile(p)
                    ]
                    entitled_neutral_caps = self._list_entitled_sandbox_capabilities(
                        target_tenant_id, session_id=session_id, neutral_conn=neutral_conn
                    )
                neutral_lines = [
                    '[Sandbox Neutral Provider Mode]',
                    f'- Bound Connection: {neutral_conn["connection_id"]} ({neutral_conn["adapter_kind"]})',
                    f'- Approved Profiles: {", ".join(approved_profs) if approved_profs else "none"}',
                    '- Use ONLY the sandbox tools exposed in this session. Do not assume legacy composable slots or fixed mount paths unless confirmed at runtime.',
                ]
                if entitled_neutral_caps:
                    meta_json = json.dumps(
                        [{'id': c['id'], 'category': c.get('category', ''), 'description': c.get('description', '')} for c in entitled_neutral_caps[:12]],
                        ensure_ascii=False,
                        separators=(',', ':'),
                    )
                    neutral_lines.append(f'- Dynamic Capabilities (data-only metadata): {meta_json}')
                parts.append('\n'.join(neutral_lines))
            else:
                entitled_caps = self._list_entitled_sandbox_capabilities(target_tenant_id, session_id=session_id)
                avail_cap_ids = [str(c.get('id') or '') for c in entitled_caps if c.get('id')]
                # Cold-path zero-probe gate: skip exec probe unless binding is already `active`!
                sbx_store = self._get_sandbox_state_store(create=False)
                cur_binding = sbx_store.get_binding(tenant_id=target_tenant_id, session_id=session_id) if sbx_store is not None else None
                env_summary: Optional[str] = None
                if cur_binding is not None and cur_binding['state'] == 'active':
                    env_summary = self._probe_sandbox_environment_summary(
                        caller_tenant_id,
                        caller_principal_id,
                        target_tenant_id,
                        session_id,
                        available_capabilities=avail_cap_ids,
                        entitled_capabilities=entitled_caps,
                    )
                if env_summary:
                    parts.append(env_summary)
                else:
                    hint_lines = [
                        '[Sandbox Minimal Cold-Start Mode & On-Demand Capabilities]',
                        '- Workspaces start minimal in the fast lightweight `coding` slot (bash, git, curl, jq, Node.js, stdlib Python 3) for instant startup and low memory overhead.',
                        '- All capability slots share `/mnt/user-data` (workspace/uploads/outputs) and attach dynamically on demand via `sandbox_exec(capability="<id>", ...)`, `sandbox_python(capability="<id>", ...)`, or `sandbox_ensure_capability(capability="<id>")`:',
                    ]
                    if 'office' in avail_cap_ids:
                        hint_lines.append(
                            '  * `office` (exec, on-demand): Headless LibreOffice (`soffice`), Poppler (`pdftoppm`, `pdfinfo`), CJK fonts (WenQuanYi Zen Hei/Micro Hei), '
                            '`python-pptx`, `python-docx`, `openpyxl`, `matplotlib`, `pandas`, `numpy`, `Pillow`, `pypdf`. '
                            'Use `capability="office"` directly for `.pptx`/`.xlsx`/`.docx`/PDF generation, chart rendering, PPTX slide rasterization (`soffice` + `pdftoppm`), and Excel formula recalculation — NEVER `pip install` these packages inside `coding`!'
                        )
                    if 'full' in avail_cap_ids:
                        hint_lines.append(
                            '  * `full` (exec + Chromium + X11, on-demand): Attach ONLY when live visible browsing (`sandbox_browser_open`), headless Chromium screenshots of local HTML apps, or desktop GUI is needed.'
                        )
                    extra_caps = [c for c in entitled_caps if c['id'] not in ('coding', 'office', 'full')][:12]
                    if extra_caps:
                        extra_json = json.dumps(
                            [
                                {
                                    'id': c['id'],
                                    'category': c.get('category', ''),
                                    'adapter': c.get('adapter', ''),
                                    'description': c.get('description', ''),
                                }
                                for c in extra_caps
                            ],
                            ensure_ascii=False,
                            separators=(',', ':'),
                        )
                        hint_lines.append(
                            f'  * Additional entitled capabilities (data-only metadata, use `sandbox_list_capabilities` for pagination): {extra_json}'
                        )
                    hint_lines.append(
                        '- Do NOT spend multiple steps probing packages, NEVER `pip install playwright`, and NEVER call `sandbox_read_file` on binary `.png`/`.jpg`/`.pptx` files.'
                    )
                    parts.append('\n'.join(hint_lines))
        guidance = build_autonomous_execution_guidance(
            sandbox_enabled=(sandbox_enabled and not is_neutral_minimal),
            planner_enabled=planner_enabled,
            available_capabilities=avail_cap_ids,
        )
        if guidance:
            parts.append(guidance)
        joined = '\n\n'.join(p for p in parts if p)
        return joined or None

    def ensure_session_sandbox(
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
            sandbox_permission='sandbox:use',
        )
        raw_reset = (payload or {}).get('reset', False)
        if type(raw_reset) is not bool:
            raise ValueError('sandbox-invalid-reset-flag')
        reset_requested = raw_reset
        if reset_requested:
            self._invalidate_sandbox_env_cache(t_tenant, sid)
        raw_conn_id = (payload or {}).get('connection_id')
        requested_conn_id = _validate_identifier(raw_conn_id, 'connection_id') if raw_conn_id is not None and str(raw_conn_id).strip() else None
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        if eff.enforced and not eff.sandbox_enabled:
            raise PermissionError('capability-entitlement-denied:sandbox')
        if requested_conn_id is None and eff.default_sandbox_connection_id:
            requested_conn_id = eff.default_sandbox_connection_id

        neutral_conn = self._resolve_session_neutral_connection(
            t_tenant, sid, requested_connection_id=requested_conn_id, allow_rebind=reset_requested
        )
        if neutral_conn is not None:
            raw_np = (payload or {}).get('network_policy_ref')
            np_str = str(raw_np).strip() if isinstance(raw_np, str) else ''
            ws_canon = resolve_capability_ref('workspace').canonical_ref
            eff_profiles = [
                p
                for p in (neutral_conn.get('approved_profiles') or ())
                if not eff.enforced or eff.allows_sandbox_profile(p)
            ]
            if ws_canon not in eff_profiles:
                raise PermissionError('capability-entitlement-denied:sandbox_profile:workspace')
            store = self._get_sandbox_state_store(create=True)
            assert store is not None
            if not reset_requested:
                for op in store.list_operations(tenant_id=t_tenant, session_id=sid):
                    if str(op.get('status') or '') == 'outcome_unknown':
                        raise SandboxOperationFrozenError(
                            'sandbox-scope-frozen-outcome-unknown',
                            blocking_operation_id=str(op.get('operation_id') or ''),
                        )
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            existing_binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            conn_cfg_rev = int(neutral_conn.get('config_revision', neutral_conn['version']))
            if (
                existing_binding is not None
                and existing_binding['state'] == 'active'
                and existing_binding['remote_workspace_id']
                and existing_binding['connection_id'] == neutral_conn['connection_id']
                and int(existing_binding['connection_revision']) == conn_cfg_rev
                and not reset_requested
            ):
                ws_info = adapter.inspect_workspace(existing_binding['remote_workspace_id'])
                obs_rgen = parse_uint64_text(ws_info.get('generation', 0)) if ws_info.get('generation') is not None else 0
                if obs_rgen > 0 and obs_rgen != int(existing_binding.get('remote_generation') or 0):
                    store.update_binding_state(
                        tenant_id=t_tenant,
                        session_id=sid,
                        new_state='active',
                        expected_allocation_gen=existing_binding['allocation_gen'],
                        remote_workspace_id=existing_binding['remote_workspace_id'],
                        remote_generation=obs_rgen,
                    )
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'connection_id': neutral_conn['connection_id'],
                    'binding_id': existing_binding['binding_id'],
                    'allocation_gen': existing_binding['allocation_gen'],
                    'fencing_token': existing_binding['fencing_token'],
                    'workspace_id': existing_binding['remote_workspace_id'],
                    'created': False,
                    'attached': True,
                    'workspace': ws_info,
                    'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=True, workspace=ws_info),
                    'maturity': _honest_maturity(),
                }

            if existing_binding is not None and existing_binding['state'] == 'hibernated' and not reset_requested:
                hyd = self._hydrate_binding_internal(t_tenant, sid, principal_id=caller_principal_id)
                hb = hyd['binding']
                ws_info = adapter.inspect_workspace(hb['remote_workspace_id'])
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'connection_id': neutral_conn['connection_id'],
                    'binding_id': hb['binding_id'],
                    'allocation_gen': hb['allocation_gen'],
                    'fencing_token': hb['fencing_token'],
                    'workspace_id': hb['remote_workspace_id'],
                    'created': False,
                    'attached': True,
                    'workspace': ws_info,
                    'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=True, workspace=ws_info),
                    'maturity': _honest_maturity(),
                }

            if existing_binding is not None and existing_binding['state'] == 'workspace_lost' and not reset_requested:
                raise SandboxBoundaryError(
                    409, 'sandbox-workspace-lost', 'workspace was lost after binding; explicit reset=true required'
                )
            if existing_binding is not None and existing_binding['state'] == 'revoked' and not reset_requested:
                raise SandboxBoundaryError(
                    409, 'sandbox-workspace-revoked', 'workspace was destroyed/revoked; explicit reset=true required'
                )
            if existing_binding is not None and existing_binding['state'] in ('hibernating', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={existing_binding["state"]}')

            need_rebind = existing_binding is not None and (
                reset_requested
                or existing_binding['connection_id'] != neutral_conn['connection_id']
                or int(existing_binding['connection_revision']) != conn_cfg_rev
            )
            if need_rebind and existing_binding is not None:
                # Two-phase safe reset: reserve FIRST without mutating old binding!
                reset_op_id = f'sbop_rst_{secrets.token_hex(12)}'
                reserved = store.claim_reset_reservation(
                    tenant_id=t_tenant,
                    session_id=sid,
                    lifecycle_op_id=reset_op_id,
                    lease_expires_at=time.time() + 90.0,
                    args_digest=f'reset:{neutral_conn["connection_id"]}',
                )
                next_fence = int(reserved['fencing_token']) + 1
                alloc_key = f'{reserved["binding_id"]}:gen:{int(reserved["allocation_gen"]) + 1}'
                try:
                    ws_info = adapter.create_workspace(
                        allocation_id=alloc_key,
                        idempotency_key=alloc_key,
                        fencing_token=next_fence,
                        profiles=eff_profiles,
                        network_policy_ref=np_str or None,
                    )
                    obs_rgen = parse_uint64_text(ws_info.get('generation'))
                    if obs_rgen <= 0:
                        raise SandboxBoundaryError(502, 'sandbox-invalid-workspace-generation')
                    binding = store.commit_rebind_after_reset(
                        tenant_id=t_tenant,
                        session_id=sid,
                        expected_allocation_gen=reserved['allocation_gen'],
                        expected_state_version=reserved['state_version'],
                        lifecycle_op_id=reset_op_id,
                        connection_id=neutral_conn['connection_id'],
                        connection_revision=conn_cfg_rev,
                        adapter_kind=neutral_conn['adapter_kind'],
                        approved_profiles=eff_profiles,
                        network_policy_ref=np_str,
                        guarantee_tier=neutral_conn['guarantee_tier'],
                        endpoint_fencing_proven=neutral_conn['endpoint_fencing_proven'],
                        remote_workspace_id=ws_info['remote_workspace_id'],
                        remote_generation=obs_rgen,
                    )
                except SandboxBoundaryError as exc:
                    if exc.status_code in (400, 401, 403, 422):
                        store.abort_reset_reservation(
                            tenant_id=t_tenant, session_id=sid, lifecycle_op_id=reset_op_id, error_code=exc.error_code
                        )
                    else:
                        store.mark_reset_outcome_unknown(
                            tenant_id=t_tenant, session_id=sid, lifecycle_op_id=reset_op_id, error_code=exc.error_code
                        )
                    raise
                except Exception as exc:
                    store.mark_reset_outcome_unknown(
                        tenant_id=t_tenant, session_id=sid, lifecycle_op_id=reset_op_id, error_code=type(exc).__name__
                    )
                    raise
                created = True
            else:
                binding, created = store.claim_or_get_binding(
                    tenant_id=t_tenant,
                    session_id=sid,
                    connection_id=neutral_conn['connection_id'],
                    connection_revision=conn_cfg_rev,
                    adapter_kind=neutral_conn['adapter_kind'],
                    approved_profiles=eff_profiles,
                    network_policy_ref=np_str,
                    guarantee_tier=neutral_conn['guarantee_tier'],
                    endpoint_fencing_proven=neutral_conn['endpoint_fencing_proven'],
                )
                ws_info = adapter.create_workspace(
                    allocation_id=binding['binding_id'],
                    idempotency_key=binding['binding_id'],
                    fencing_token=binding['fencing_token'],
                    profiles=eff_profiles,
                    network_policy_ref=np_str or None,
                )
                obs_rgen = parse_uint64_text(ws_info.get('generation', 0)) if ws_info.get('generation') is not None else 0
                binding = store.update_binding_state(
                    tenant_id=t_tenant,
                    session_id=sid,
                    new_state='active',
                    expected_allocation_gen=binding['allocation_gen'],
                    remote_workspace_id=ws_info['remote_workspace_id'],
                    remote_generation=obs_rgen,
                )
            store.register_resource_handle(
                tenant_id=t_tenant,
                session_id=sid,
                provider_id=neutral_conn['connection_id'],
                binding_rev=neutral_conn['version'],
                allocation_gen=binding['allocation_gen'],
                resource_kind='workspace',
                remote_id=ws_info['remote_workspace_id'],
            )
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'connection_id': neutral_conn['connection_id'],
                'binding_id': binding['binding_id'],
                'allocation_gen': binding['allocation_gen'],
                'fencing_token': binding['fencing_token'],
                'workspace_id': ws_info['remote_workspace_id'],
                'created': created,
                'attached': True,
                'workspace': ws_info,
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=True, workspace=ws_info),
                'maturity': _honest_maturity(),
            }

        raw_caps = (payload or {}).get('capabilities')
        if raw_caps is None:
            caps = self._default_sandbox_capabilities()
        elif isinstance(raw_caps, list) and all(isinstance(x, str) for x in raw_caps):
            deduped = list(dict.fromkeys(validate_sandbox_capability(x) for x in raw_caps))
            if len(deduped) > 16:
                raise ValueError('sandbox-too-many-capabilities')
            if deduped and 'coding' not in deduped and 'full' not in deduped:
                if not all(c in NON_EXEC_SANDBOX_SLOTS for c in deduped) and (
                    not eff.enforced or eff.allows_sandbox_profile('exec')
                ):
                    deduped = ['coding', *deduped]
            caps = deduped or self._default_sandbox_capabilities()
        else:
            raise ValueError('sandbox-invalid-capabilities-list')
        for cap_item in caps:
            self._require_sandbox_capability_entitlement(eff, cap_item, tenant_id=t_tenant)
        raw_np = (payload or {}).get('network_policy_ref')
        np_ref: Optional[str] = None
        if raw_np is not None:
            if not isinstance(raw_np, str):
                raise ValueError('sandbox-invalid-network-policy-ref')
            cleaned_np = raw_np.strip()
            if cleaned_np:
                np_ref = validate_sandbox_capability(cleaned_np)
                available = self._safe_list_network_policies()
                if available and not any(p['ref'] == np_ref for p in available):
                    raise ValueError(f'sandbox-unknown-network-policy-ref:{np_ref}')
            else:
                np_ref = ''
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        ws, created = self._provision_composable_workspace_idempotent(
            t_tenant,
            sid,
            caps,
            network_policy_ref=np_ref,
            reset=reset_requested,
            allow_rebind_revoked=False,
            principal_id=caller_principal_id,
        )
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'created': created,
            'attached': True,
            'workspace': ws,
            'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=True, workspace=ws),
            'maturity': _honest_maturity(),
        }

    def issue_sandbox_hitl_approval(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        capability: str,
        access_mode: str = 'control',
        operation_id: str = 'sandbox.capability.attach_control',
        reason: str = '',
        ttl_seconds: float = 300.0,
    ) -> dict:
        """Issue a server-side parameter-bound HITL approval record for high-risk sandbox control operations."""
        cap = validate_sandbox_capability(capability)
        mode = validate_sandbox_access_mode(access_mode)
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=('sandbox:use', 'sandbox:observe', 'sandbox:takeover'),
        )
        store = self._get_sandbox_state_store(create=True)
        assert store is not None
        rec = store.issue_hitl_approval(
            tenant_id=t_tenant,
            session_id=sid,
            principal_id=caller_principal_id,
            operation_id=operation_id,
            capability=cap,
            access_mode=mode,
            approved_by=caller_principal_id,
            reason=reason,
            ttl_seconds=ttl_seconds,
        )
        return {'tenant_id': t_tenant, 'session_id': sid, 'approval': rec, 'maturity': _honest_maturity()}

    @staticmethod
    def _resolve_neutral_capability_profile_ref(
        cap: str,
        *,
        access_mode: Optional[str],
        trusted_slot_profiles: Mapping[str, Tuple[str, ...]],
        enforced: bool,
    ) -> Tuple[str, Tuple[str, ...]]:
        """Map slot or capability identifier to canonical Neutral `capability_profile_ref` plus full required profiles."""
        slot_to_profile = {
            'coding': 'exec',
            'office': 'document_render',
            'full': 'browser',
            'browser': 'browser',
            'desktop': 'observation',
        }
        op_kind = 'observation' if (access_mode in ('view', 'control') or cap in OBSERVABLE_SANDBOX_SLOTS) else 'slot'
        req_profs_raw = resolve_slot_required_profiles(
            cap,
            trusted_slot_profiles=trusted_slot_profiles,
            enforced=enforced,
            operation_kind=op_kind,
        )
        if req_profs_raw is None:
            raise PermissionError(f'capability-entitlement-denied:unregistered_custom_slot:{cap}')
        all_profs: List[str] = [resolve_capability_ref('workspace').canonical_ref]
        for p in req_profs_raw:
            cp = resolve_capability_ref(p).canonical_ref
            if cp not in all_profs:
                all_profs.append(cp)
        if access_mode in ('view', 'control'):
            obs_c = resolve_capability_ref('observation').canonical_ref
            if obs_c not in all_profs:
                all_profs.append(obs_c)
        if access_mode == 'control':
            tk_c = resolve_capability_ref('takeover').canonical_ref
            if tk_c not in all_profs:
                all_profs.append(tk_c)
        try:
            canon_target = resolve_capability_ref(slot_to_profile.get(cap, cap)).canonical_ref
        except ValueError:
            non_ws = [p for p in all_profs if p != resolve_capability_ref('workspace').canonical_ref]
            canon_target = non_ws[0] if non_ws else resolve_capability_ref('workspace').canonical_ref
        return canon_target, tuple(all_profs)

    def ensure_session_sandbox_capability(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        capability: str,
        payload: Optional[dict] = None,
    ) -> dict:
        # Parse capability & access_mode FIRST so RBAC, HITL, and entitlement checks run BEFORE any remote call!
        cap = validate_sandbox_capability(capability)
        body = payload or {}
        if not isinstance(body, dict):
            raise ValueError('sandbox-ensure-capability-payload-must-be-object')
        access_mode = (
            validate_sandbox_access_mode(body.get('access_mode'))
            if body.get('access_mode') is not None
            else None
        )
        if_match = body.get('if_match')
        # Additive RBAC matrix (control requires sandbox:use + sandbox:observe + sandbox:takeover!)
        req_perms: List[str] = ['sandbox:use']
        if access_mode == 'control':
            req_perms.extend(['sandbox:observe', 'sandbox:takeover'])
        elif access_mode == 'view' or cap in OBSERVABLE_SANDBOX_SLOTS:
            req_perms.append('sandbox:observe')
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=tuple(req_perms),
        )
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        neutral_conn = self._resolve_session_neutral_connection(
            t_tenant, sid, requested_connection_id=eff.default_sandbox_connection_id
        )
        self._require_sandbox_capability_entitlement(
            eff,
            cap,
            tenant_id=t_tenant,
            access_mode=access_mode,
            operation_kind=('observation' if (access_mode is not None or cap in OBSERVABLE_SANDBOX_SLOTS) else 'slot'),
            neutral_conn=neutral_conn,
        )
        # Runtime HITL enforcement for parameter-escalated `access_mode='control'` BEFORE any remote call!
        hitl_args = {'capability': cap, 'access_mode': access_mode}
        op_mapping = resolve_operation_mapping('sandbox_ensure_capability', args=hitl_args)
        if requires_hitl_approval('sandbox_ensure_capability', args=hitl_args):
            approval_ref = str(body.get('hitl_approval_id') or body.get('hitl_approval_ref') or '').strip()
            hitl_store = self._get_sandbox_state_store(create=False)
            approved = (
                hitl_store.verify_and_consume_hitl_approval(
                    approval_id=approval_ref,
                    tenant_id=t_tenant,
                    session_id=sid,
                    principal_id=caller_principal_id,
                    operation_id=op_mapping.operation_id,
                    capability=cap,
                    access_mode=access_mode or '',
                )
                if (hitl_store is not None and approval_ref and hasattr(hitl_store, 'verify_and_consume_hitl_approval'))
                else None
            )
            if approved is None:
                raise PermissionError(f'hitl-approval-required:{op_mapping.operation_id}')

        # Check Neutral bound connection first
        if neutral_conn is not None:
            if not self._neutral_extension_ready(
                t_tenant,
                neutral_conn,
                capability_flag='dynamic_capabilities_supported',
                ctk_evidence_flag='attach_capability_fencing_proven',
            ):
                raise SandboxBoundaryError(
                    501,
                    'sandbox-dynamic-capabilities-unsupported',
                    'neutral connection lacks verified dynamic capability attach fencing',
                )
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            if not isinstance(adapter, NeutralSandboxCapabilityPort):
                raise SandboxBoundaryError(501, 'sandbox-dynamic-capabilities-unsupported', 'adapter lacks capability port')
            if adapter.manifest().get('dynamic_capabilities_supported') is not True:
                raise SandboxBoundaryError(501, 'sandbox-dynamic-capabilities-unsupported', 'manifest does not enable dynamic capabilities')
            # Intersect ALL slot + access_mode required profiles with neutral approved_profiles!
            trusted = self._trusted_slot_profiles_for_tenant(t_tenant)
            canon_profile_ref, req_profs = self._resolve_neutral_capability_profile_ref(
                cap, access_mode=access_mode, trusted_slot_profiles=trusted, enforced=eff.enforced
            )
            approved_set = set(neutral_conn.get('approved_profiles') or ())
            for p in req_profs:
                if p not in approved_set:
                    raise PermissionError(f'sandbox-connection-profile-not-approved:{p}')
            self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
            store = self._get_sandbox_state_store(create=True)
            assert store is not None
            binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if binding is None or binding['state'] != 'active' or not binding['remote_workspace_id']:
                self.ensure_session_sandbox(
                    caller_tenant_id, caller_principal_id, target_tenant_id, session_id,
                    {'connection_id': neutral_conn['connection_id']},
                )
                binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
                assert binding is not None
            rgen = int(binding.get('remote_generation') or 0)
            if rgen <= 0:
                ws_insp = adapter.inspect_workspace(binding['remote_workspace_id'])
                raw_rg = ws_insp.get('generation')
                rgen = parse_uint64_text(raw_rg) if raw_rg is not None else 0
                if rgen <= 0:
                    raise SandboxStateConflictError('sandbox-remote-generation-unknown')
            op_id = f'sbop_att_{secrets.token_hex(12)}'
            ts = time.time()
            claimed_b, _ = store.begin_lifecycle_operation(
                tenant_id=t_tenant,
                session_id=sid,
                operation_kind='sandbox.capability.attach',
                request_ref=f'attach:{cap}:{op_id}',
                args_digest=f'attach:{canon_profile_ref}:{access_mode or ""}',
                expected_allocation_gen=binding['allocation_gen'],
                expected_state_version=binding['state_version'],
                lifecycle_op_id=op_id,
                lease_expires_at=ts + self._sandbox_attach_timeout_seconds(),
            )
            self._emit_sandbox_lifecycle_event(
                t_tenant, caller_principal_id, sid,
                kind='sandbox.capability.attaching',
                summary=f'Attaching capability {cap}',
                payload={'capability': cap, 'profile_ref': canon_profile_ref, 'operation_id': op_id},
            )
            try:
                res = adapter.attach_capability(
                    claimed_b['remote_workspace_id'],
                    capability_profile_ref=canon_profile_ref,
                    expected_generation=rgen,
                    fencing_token=int(claimed_b['fencing_token']),
                    operation_id=op_id,
                    idempotency_key=op_id,
                )
                if not isinstance(res, Mapping) or res.get('attached') is not True:
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-attach-capability-unconfirmed',
                        'capability attach did not confirm attached=true',
                    )
                raw_att_g = res.get('generation') if isinstance(res, Mapping) else None
                obs_rgen = parse_uint64_text(raw_att_g) if raw_att_g is not None else None
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant,
                    session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id,
                    target_binding_state='active',
                    op_status='completed',
                    remote_operation_id=str(res.get('operation_id') or op_id),
                    remote_generation=obs_rgen if (obs_rgen is not None and obs_rgen > 0) else None,
                    result_payload=res,
                    now=time.time(),
                )
                self._invalidate_sandbox_env_cache(t_tenant, sid)
                self._emit_sandbox_lifecycle_event(
                    t_tenant, caller_principal_id, sid,
                    kind='sandbox.capability.attached',
                    summary=f'Attached capability {cap}',
                    payload={'capability': cap, 'profile_ref': canon_profile_ref},
                )
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'connection_id': neutral_conn['connection_id'],
                    'workspace_id': claimed_b['remote_workspace_id'],
                    'capability': cap,
                    'profile_ref': canon_profile_ref,
                    'ensured': res,
                    'maturity': _honest_maturity(),
                }
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    store.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_b['allocation_gen'],
                        expected_state_version=claimed_b['state_version'],
                        lifecycle_op_id=op_id, target_binding_state='workspace_lost',
                        op_status='failed', error_code='sandbox-workspace-lost',
                    )
                    raise SandboxBoundaryError(409, 'sandbox-workspace-lost', 'workspace lost during attach') from exc
                if exc.status_code in (400, 401, 403, 422, 501):
                    store.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_b['allocation_gen'],
                        expected_state_version=claimed_b['state_version'],
                        lifecycle_op_id=op_id, target_binding_state='active',
                        op_status='failed', error_code=exc.error_code,
                    )
                    raise
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown',
                    remote_operation_id=str(getattr(exc, 'remote_operation_id', '') or op_id),
                    error_code=exc.error_code,
                )
                raise
            except Exception as exc:
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id, error_code=type(exc).__name__,
                )
                raise

        # Legacy composable path (atomic lifecycle CAS bumps `state_version` across replicas!)
        self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        attach_timeout = self._sandbox_attach_timeout_seconds()
        sbx_store = self._get_sandbox_state_store(create=False)
        existing_b = sbx_store.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store is not None else None
        if existing_b is not None and existing_b['state'] != 'active':
            st_b = str(existing_b['state'])
            if st_b == 'workspace_lost':
                raise SandboxBoundaryError(409, 'sandbox-workspace-lost', 'workspace was lost after binding; explicit reset=true required')
            if st_b == 'revoked':
                raise SandboxBoundaryError(409, 'sandbox-workspace-revoked', 'workspace was destroyed/revoked; explicit reset=true required')
            if st_b in ('hibernating', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st_b}')

        def _attach_via_ledger(
            store_ref: Any,
            b_row: Mapping[str, Any],
            *,
            ignore_lease_id: str = '',
        ) -> Dict[str, Any]:
            op_id_l = f'sbop_latt_{secrets.token_hex(12)}'
            ts_l = time.time()
            claimed_l, _ = store_ref.begin_lifecycle_operation(
                tenant_id=t_tenant,
                session_id=sid,
                operation_kind='sandbox.capability.attach',
                request_ref=f'legacy-attach:{cap}:{op_id_l}',
                args_digest=f'legacy-attach:{cap}:{access_mode or ""}',
                expected_allocation_gen=b_row['allocation_gen'],
                expected_state_version=b_row['state_version'],
                lifecycle_op_id=op_id_l,
                lease_expires_at=ts_l + max(60.0, attach_timeout + 15.0),
                ignore_lease_id=ignore_lease_id,
            )
            try:
                ens_l = self._call_provider_ensure_capability(
                    ws_id, cap, access_mode=access_mode, if_match=if_match, timeout_seconds=attach_timeout
                )
                store_ref.complete_lifecycle_operation(
                    tenant_id=t_tenant,
                    session_id=sid,
                    expected_allocation_gen=claimed_l['allocation_gen'],
                    expected_state_version=claimed_l['state_version'],
                    lifecycle_op_id=op_id_l,
                    target_binding_state='active',
                    op_status='completed',
                    remote_operation_id=op_id_l,
                    result_payload=(ens_l if isinstance(ens_l, Mapping) else {}),
                    now=time.time(),
                )
                return ens_l
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    ws_alive = False
                    try:
                        self._sandbox_provider.inspect_workspace(ws_id)
                        ws_alive = True
                    except SandboxBoundaryError as insp_exc:
                        if insp_exc.status_code != 404:
                            store_ref.complete_lifecycle_operation(
                                tenant_id=t_tenant, session_id=sid,
                                expected_allocation_gen=claimed_l['allocation_gen'],
                                expected_state_version=claimed_l['state_version'],
                                lifecycle_op_id=op_id_l, target_binding_state='active',
                                op_status='outcome_unknown', remote_operation_id=op_id_l, error_code=insp_exc.error_code,
                            )
                            raise
                    store_ref.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_l['allocation_gen'],
                        expected_state_version=claimed_l['state_version'],
                        lifecycle_op_id=op_id_l, target_binding_state='active',
                        op_status='failed', error_code=exc.error_code,
                    )
                    if ws_alive:
                        raise
                    status_404 = self._handle_bound_workspace_404(
                        t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                        confirm_missing=False, principal_id=caller_principal_id,
                    )
                    if status_404 == 'hydrated':
                        refreshed_b = store_ref.get_binding(tenant_id=t_tenant, session_id=sid)
                        if refreshed_b is not None and refreshed_b['state'] == 'active':
                            return _attach_via_ledger(store_ref, refreshed_b, ignore_lease_id=ignore_lease_id)
                    raise
                if exc.status_code in (400, 401, 403, 422, 501):
                    store_ref.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_l['allocation_gen'],
                        expected_state_version=claimed_l['state_version'],
                        lifecycle_op_id=op_id_l, target_binding_state='active',
                        op_status='failed', error_code=exc.error_code,
                    )
                    raise
                store_ref.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_l['allocation_gen'],
                    expected_state_version=claimed_l['state_version'],
                    lifecycle_op_id=op_id_l, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id_l, error_code=exc.error_code,
                )
                raise
            except Exception as exc:
                store_ref.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_l['allocation_gen'],
                    expected_state_version=claimed_l['state_version'],
                    lifecycle_op_id=op_id_l, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id_l, error_code=type(exc).__name__,
                )
                raise

        if existing_b is not None and existing_b['state'] == 'active' and sbx_store is not None:
            ensured = _attach_via_ledger(sbx_store, existing_b)
        else:
            with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='attach', ttl_seconds=max(60.0, attach_timeout + 15.0)) as fg_lease:
                try:
                    ensured = self._call_provider_ensure_capability(
                        ws_id, cap, access_mode=access_mode, if_match=if_match, timeout_seconds=attach_timeout
                    )
                    self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
                except SandboxBoundaryError as exc:
                    if exc.status_code == 404:
                        status_404 = self._handle_bound_workspace_404(
                            t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                            confirm_missing=True, principal_id=caller_principal_id,
                        )
                        if status_404 == 'workspace_alive':
                            raise
                        if status_404 == 'hydrated':
                            st_post = self._get_sandbox_state_store(create=False)
                            b_post = st_post.get_binding(tenant_id=t_tenant, session_id=sid) if st_post is not None else None
                            if st_post is not None and b_post is not None and b_post['state'] == 'active':
                                ensured = _attach_via_ledger(st_post, b_post, ignore_lease_id=fg_lease.lease_id)
                            else:
                                ensured = self._call_provider_ensure_capability(
                                    ws_id, cap, access_mode=access_mode, if_match=if_match, timeout_seconds=attach_timeout
                                )
                        else:
                            # NEVER inject `coding` on observable-only non-exec slots (`browser`/`desktop`)!
                            if cap == 'full' or cap in NON_EXEC_SANDBOX_SLOTS or (eff.enforced and not eff.allows_sandbox_profile('exec')):
                                init_caps = [cap]
                            else:
                                init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                            self._provision_composable_workspace_idempotent(
                                t_tenant, sid, init_caps, if_match=if_match, principal_id=caller_principal_id
                            )
                            st_post = self._get_sandbox_state_store(create=False)
                            b_post = st_post.get_binding(tenant_id=t_tenant, session_id=sid) if st_post is not None else None
                            if st_post is not None and b_post is not None and b_post['state'] == 'active':
                                ensured = _attach_via_ledger(st_post, b_post, ignore_lease_id=fg_lease.lease_id)
                            else:
                                fg_lease.ensure_acquired()
                                ensured = self._call_provider_ensure_capability(
                                    ws_id, cap, access_mode=access_mode, timeout_seconds=attach_timeout
                                )
                    else:
                        raise
        if isinstance(ensured, Mapping) and ensured.get('attached') is not False:
            self._invalidate_sandbox_env_cache(t_tenant, sid)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'capability': cap,
            'ensured': ensured,
            'maturity': _honest_maturity(),
        }

    def detach_session_sandbox_capability(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        capability: str,
        payload: Optional[dict] = None,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=False,
            allow_cleanup_when_disabled=True,
        )
        cap = validate_sandbox_capability(capability)
        body = payload or {}
        if_match = body.get('if_match')
        expected_generation = body.get('expected_generation')
        # Enforce bound revision & active admission on Neutral detach (`for_execution=True`)!
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=True)
        if neutral_conn is not None:
            if not self._neutral_extension_ready(
                t_tenant,
                neutral_conn,
                capability_flag='dynamic_capabilities_supported',
                ctk_evidence_flag='detach_capability_fencing_proven',
            ):
                raise SandboxBoundaryError(
                    501,
                    'sandbox-dynamic-capabilities-unsupported',
                    'neutral connection lacks verified dynamic capability detach fencing',
                )
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            if not isinstance(adapter, NeutralSandboxCapabilityPort):
                raise SandboxBoundaryError(501, 'sandbox-dynamic-capabilities-unsupported', 'adapter lacks capability port')
            if adapter.manifest().get('dynamic_capabilities_supported') is not True:
                raise SandboxBoundaryError(501, 'sandbox-dynamic-capabilities-unsupported', 'manifest does not enable dynamic capabilities')
            trusted = self._trusted_slot_profiles_for_tenant(t_tenant)
            canon_profile_ref, _ = self._resolve_neutral_capability_profile_ref(
                cap, access_mode=None, trusted_slot_profiles=trusted, enforced=False
            )
            store = self._get_sandbox_state_store(create=False)
            binding = store.get_binding(tenant_id=t_tenant, session_id=sid) if store is not None else None
            if store is None or binding is None or binding['state'] != 'active' or not binding['remote_workspace_id']:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'no active binding to detach from')
            rgen = int(binding.get('remote_generation') or 0)
            if rgen <= 0:
                ws_insp = adapter.inspect_workspace(binding['remote_workspace_id'])
                raw_rg = ws_insp.get('generation')
                rgen = parse_uint64_text(raw_rg) if raw_rg is not None else 0
                if rgen <= 0:
                    raise SandboxStateConflictError('sandbox-remote-generation-unknown')
            op_id = f'sbop_det_{secrets.token_hex(12)}'
            ts = time.time()
            claimed_b, _ = store.begin_lifecycle_operation(
                tenant_id=t_tenant,
                session_id=sid,
                operation_kind='sandbox.capability.detach',
                request_ref=f'detach:{cap}:{op_id}',
                args_digest=f'detach:{canon_profile_ref}',
                expected_allocation_gen=binding['allocation_gen'],
                expected_state_version=binding['state_version'],
                lifecycle_op_id=op_id,
                lease_expires_at=ts + 60.0,
            )
            try:
                detached = adapter.detach_capability(
                    claimed_b['remote_workspace_id'],
                    capability_profile_ref=canon_profile_ref,
                    expected_generation=rgen,
                    fencing_token=int(claimed_b['fencing_token']),
                    operation_id=op_id,
                    idempotency_key=op_id,
                )
                if not isinstance(detached, Mapping) or detached.get('detached') is not True:
                    raise SandboxBoundaryError(
                        502,
                        'sandbox-detach-capability-unconfirmed',
                        'capability detach did not confirm detached=true',
                    )
                raw_det_g = detached.get('generation') if isinstance(detached, Mapping) else None
                obs_rgen = parse_uint64_text(raw_det_g) if raw_det_g is not None else None
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='completed', remote_operation_id=str(detached.get('operation_id') or op_id),
                    remote_generation=obs_rgen if (obs_rgen is not None and obs_rgen > 0) else None,
                    result_payload=detached,
                )
            except SandboxBoundaryError as exc:
                if exc.status_code in (400, 401, 403, 404, 409, 412, 422, 501):
                    store.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_b['allocation_gen'],
                        expected_state_version=claimed_b['state_version'],
                        lifecycle_op_id=op_id, target_binding_state='active',
                        op_status='failed', error_code=exc.error_code,
                    )
                    raise
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown',
                    remote_operation_id=str(getattr(exc, 'remote_operation_id', '') or op_id),
                    error_code=exc.error_code,
                )
                raise
            except Exception as exc:
                store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id, error_code=type(exc).__name__,
                )
                raise
            self._invalidate_sandbox_env_cache(t_tenant, sid)
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'connection_id': neutral_conn['connection_id'],
                'workspace_id': claimed_b['remote_workspace_id'],
                'capability': cap,
                'profile_ref': canon_profile_ref,
                'detached': detached,
                'maturity': _honest_maturity(),
            }

        # Legacy detach also goes through atomic lifecycle CAS and rejects non-active persisted bindings!
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        sbx_store = self._get_sandbox_state_store(create=False)
        existing_b = sbx_store.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store is not None else None
        if existing_b is not None and existing_b['state'] != 'active':
            st_b = str(existing_b['state'])
            if st_b == 'workspace_lost':
                raise SandboxBoundaryError(409, 'sandbox-workspace-lost', 'workspace was lost after binding')
            if st_b == 'revoked':
                raise SandboxBoundaryError(409, 'sandbox-workspace-revoked', 'workspace was destroyed/revoked')
            raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={st_b}')
        # Validate generation guard BEFORE claiming a lifecycle op so invalid/conflicting args fail fast.
        _validate_generation_guard(if_match, expected_generation)
        detach_kwargs: Dict[str, Any] = {'if_match': if_match}
        if expected_generation is not None:
            detach_kwargs['expected_generation'] = expected_generation
        if existing_b is not None and existing_b['state'] == 'active' and sbx_store is not None:
            op_id = f'sbop_ldet_{secrets.token_hex(12)}'
            ts = time.time()
            claimed_b, _ = sbx_store.begin_lifecycle_operation(
                tenant_id=t_tenant,
                session_id=sid,
                operation_kind='sandbox.capability.detach',
                request_ref=f'legacy-detach:{cap}:{op_id}',
                args_digest=f'legacy-detach:{cap}',
                expected_allocation_gen=existing_b['allocation_gen'],
                expected_state_version=existing_b['state_version'],
                lifecycle_op_id=op_id,
                lease_expires_at=ts + 60.0,
            )
            try:
                detached = self._sandbox_provider.detach_capability(ws_id, cap, **detach_kwargs)
                sbx_store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='completed', remote_operation_id=op_id,
                    result_payload=(detached if isinstance(detached, Mapping) else {}),
                    now=time.time(),
                )
            except SandboxBoundaryError as exc:
                if exc.status_code in (400, 401, 403, 404, 409, 412, 422, 501):
                    sbx_store.complete_lifecycle_operation(
                        tenant_id=t_tenant, session_id=sid,
                        expected_allocation_gen=claimed_b['allocation_gen'],
                        expected_state_version=claimed_b['state_version'],
                        lifecycle_op_id=op_id, target_binding_state='active',
                        op_status='failed', error_code=exc.error_code,
                    )
                    raise
                sbx_store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id, error_code=exc.error_code,
                )
                raise
            except Exception as exc:
                sbx_store.complete_lifecycle_operation(
                    tenant_id=t_tenant, session_id=sid,
                    expected_allocation_gen=claimed_b['allocation_gen'],
                    expected_state_version=claimed_b['state_version'],
                    lifecycle_op_id=op_id, target_binding_state='active',
                    op_status='outcome_unknown', remote_operation_id=op_id, error_code=type(exc).__name__,
                )
                raise
        else:
            detached = self._sandbox_provider.detach_capability(ws_id, cap, **detach_kwargs)
        self._invalidate_sandbox_env_cache(t_tenant, sid)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'capability': cap,
            'detached': detached,
            'maturity': _honest_maturity(),
        }

    def _sync_provider_default_cap(self, ws_id: str, tenant_id: str, session_id: str, explicit_cap: Optional[str] = None) -> str:
        base_cap = self._preferred_exec_capability(tenant_id, session_id)
        set_default_cap = getattr(self._sandbox_provider, 'set_workspace_default_capability', None)
        if callable(set_default_cap):
            try:
                set_default_cap(ws_id, base_cap)
            except Exception:
                pass
        return explicit_cap if explicit_cap is not None else base_cap

    def exec_session_sandbox(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: dict,
        *,
        auto_create: bool = True,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permission='sandbox:exec',
        )
        if not isinstance(payload, dict):
            raise ValueError('sandbox-exec-payload-must-be-object')
        command = payload.get('command')
        if not isinstance(command, str) or not command.strip():
            raise ValueError('sandbox-exec-empty-command')
        cap = validate_sandbox_capability(payload['capability']) if payload.get('capability') else None
        raw_cwd = payload.get('cwd')
        cwd: Optional[str] = None
        if raw_cwd is not None:
            if not isinstance(raw_cwd, str) or len(raw_cwd) > 512 or any(c in raw_cwd for c in ('\x00', '\r', '\n')):
                raise ValueError('sandbox-exec-invalid-cwd')
            if raw_cwd.strip():
                cwd = normalize_sandbox_exec_cwd(raw_cwd.strip())
        timeout_seconds = payload.get('timeout_seconds')
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        neutral_conn = self._resolve_session_neutral_connection(
            t_tenant, sid, requested_connection_id=eff.default_sandbox_connection_id
        )
        # Resolve effective capability FIRST and enforce slot + exec entitlement BEFORE any remote call!
        eff_target_cap = cap if cap is not None else self._preferred_exec_capability(t_tenant, sid)
        self._require_sandbox_capability_entitlement(
            eff, eff_target_cap, tenant_id=t_tenant, operation_kind='exec', neutral_conn=neutral_conn
        )
        if neutral_conn is not None:
            if cap == 'office':
                raise SandboxBoundaryError(
                    400,
                    'sandbox-office-capability-unavailable',
                    'neutral sandbox connection does not support composable office slot routing',
                )
            # Verify exec adapter port & approved exec profile BEFORE any remote workspace calls!
            if 'veronica.sandbox.exec@1.0.0/exec-v1' not in (neutral_conn.get('approved_profiles') or ()):
                raise PermissionError('sandbox-connection-exec-profile-not-approved')
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            if not isinstance(adapter, NeutralSandboxExecPort):
                raise SandboxBoundaryError(501, 'sandbox-exec-unsupported', 'adapter does not support exec')
            if timeout_seconds is not None and (isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int)):
                raise ValueError('sandbox-exec-invalid-timeout')
            eff_timeout = max(1, min(int(timeout_seconds) if timeout_seconds is not None else 30, 3600))
            store = self._get_sandbox_state_store(create=auto_create)
            if store is None:
                raise SandboxBoundaryError(
                    404, 'sandbox-workspace-not-found', 'workspace not created and auto_create is disabled'
                )
            binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if binding is not None and binding['state'] == 'workspace_lost':
                raise SandboxBoundaryError(
                    409, 'sandbox-workspace-lost', 'workspace was lost after binding; explicit reset required'
                )
            if binding is not None and binding['state'] == 'revoked':
                raise SandboxBoundaryError(
                    409, 'sandbox-workspace-revoked', 'workspace was destroyed/revoked; explicit reset required'
                )
            if binding is not None and binding['state'] in ('hibernating', 'hydrating', 'draining'):
                raise SandboxStateConflictError('sandbox-workspace-lifecycle-busy', f'state={binding["state"]}')
            if binding is None or (binding['state'] == 'active' and not binding['remote_workspace_id']):
                if not auto_create:
                    raise SandboxBoundaryError(
                        404, 'sandbox-workspace-not-found', 'workspace not created and auto_create is disabled'
                    )
            if binding is not None and binding['state'] == 'hibernated' and not auto_create:
                raise SandboxStateConflictError('sandbox-workspace-hibernated')
            # Require EXPLICIT revision-bound `exec_fencing_proven is True` strictly BEFORE
            # provisioning, hydrating, or executing on any Neutral connection!
            cid_n = str(neutral_conn['connection_id'])
            cfg_rev_n = int(neutral_conn.get('config_revision', neutral_conn.get('version', 1)))
            ctk_ev = self._load_authoritative_ctk_evidence(store, t_tenant, cid_n, cfg_rev_n)
            ep_ev = ctk_ev.get('endpoint_evidence') if isinstance(ctk_ev, Mapping) else None
            if (
                not isinstance(ctk_ev, Mapping)
                or ctk_ev.get('all_required_passed') is not True
                or ctk_ev.get('endpoint_fencing_proven') is not True
                or not isinstance(ep_ev, Mapping)
                or ep_ev.get('exec_fencing_proven') is not True
            ):
                raise PermissionError('sandbox-connection-exec-fencing-unproven')
            if binding is not None and binding['state'] == 'hibernated':
                self._hydrate_binding_internal(t_tenant, sid, principal_id=caller_principal_id)
                binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if binding is None or binding['state'] != 'active' or not binding['remote_workspace_id']:
                if not auto_create:
                    raise SandboxBoundaryError(
                        404, 'sandbox-workspace-not-found', 'workspace not created and auto_create is disabled'
                    )
                ensured = self.ensure_session_sandbox(
                    caller_tenant_id,
                    caller_principal_id,
                    target_tenant_id,
                    session_id,
                    {'connection_id': neutral_conn['connection_id']},
                )
                binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
                assert binding is not None and ensured['workspace_id']
            # Resolve authoritative remote_generation (never guess allocation_gen if remote_generation == 0)
            remote_gen = int(binding.get('remote_generation') or 0)
            if remote_gen <= 0:
                ws_insp = adapter.inspect_workspace(binding['remote_workspace_id'])
                raw_rg = ws_insp.get('generation')
                remote_gen = parse_uint64_text(raw_rg) if raw_rg is not None else 0
                if remote_gen <= 0:
                    raise SandboxStateConflictError('sandbox-remote-generation-unknown')
                store.update_binding_state(
                    tenant_id=t_tenant,
                    session_id=sid,
                    new_state='active',
                    expected_allocation_gen=binding['allocation_gen'],
                    remote_workspace_id=binding['remote_workspace_id'],
                    remote_generation=remote_gen,
                )
            req_digest = compute_exec_request_digest(command=command, cwd=cwd, timeout_seconds=eff_timeout)
            req_ref = str(payload.get('request_ref') or f'exec:{secrets.token_hex(12)}').strip()
            with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='exec', ttl_seconds=max(60.0, float(eff_timeout) + 15.0)):
                op, created = store.begin_operation_intent(
                    tenant_id=t_tenant,
                    session_id=sid,
                    request_ref=req_ref,
                    binding_id=binding['binding_id'],
                    allocation_gen=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    operation_kind='sandbox.exec',
                    args_digest=req_digest,
                )
                if not created:
                    if op['status'] in ('completed', 'failed') and op['result_json']:
                        cached = json.loads(op['result_json'])
                        return {
                            'tenant_id': t_tenant,
                            'session_id': sid,
                            'connection_id': neutral_conn['connection_id'],
                            'workspace_id': binding['remote_workspace_id'],
                            'operation_id': op['operation_id'],
                            'deduplicated': True,
                            'exec': {'capability': 'exec', 'result': cached},
                            'maturity': _honest_maturity(),
                        }
                    raise SandboxOperationFrozenError(
                        'sandbox-operation-still-unresolved',
                        blocking_operation_id=op['operation_id'],
                        detail=f'status={op["status"]}',
                    )
                try:
                    exec_res = adapter.submit_exec(
                        binding['remote_workspace_id'],
                        operation_id=op['operation_id'],
                        attempt_id='att-1',
                        idempotency_key=op['operation_id'],
                        request_digest=req_digest,
                        expected_generation=remote_gen,
                        fencing_token=binding['fencing_token'],
                        command=command,
                        cwd=cwd,
                        timeout_seconds=eff_timeout,
                    )
                except (ValueError, OverflowError) as exc:
                    store.record_operation_outcome(
                        operation_id=op['operation_id'],
                        status='failed',
                        error_code=str(exc)[:128],
                    )
                    raise
                except SandboxBoundaryError as exc:
                    if exc.status_code == 404:
                        store.update_binding_state(
                            tenant_id=t_tenant,
                            session_id=sid,
                            new_state='workspace_lost',
                            expected_allocation_gen=binding['allocation_gen'],
                        )
                        store.record_operation_outcome(
                            operation_id=op['operation_id'],
                            status='failed',
                            error_code='sandbox-workspace-lost',
                        )
                        raise SandboxBoundaryError(
                            409, 'sandbox-workspace-lost', 'workspace was lost after binding; explicit reset required'
                        ) from exc
                    if exc.status_code >= 500:
                        store.record_operation_outcome(
                            operation_id=op['operation_id'],
                            status='outcome_unknown',
                            remote_operation_id=op['operation_id'],
                            error_code=exc.error_code,
                        )
                        raise SandboxBoundaryError(
                            504,
                            'sandbox-exec-outcome-unknown',
                            f'operation_id={op["operation_id"]}; governed reconciliation required',
                        ) from exc
                    store.record_operation_outcome(
                        operation_id=op['operation_id'],
                        status='failed',
                        error_code=exc.error_code,
                    )
                    raise
                if exec_res.get('status') in ('accepted', 'running', 'outcome_unknown'):
                    final_status = str(exec_res['status'])
                else:
                    final_status = 'completed' if exec_res.get('ok') else 'failed'
                store.record_operation_outcome(
                    operation_id=op['operation_id'],
                    status=final_status,
                    remote_operation_id=str(exec_res.get('remote_operation_id') or op['operation_id']),
                    result_payload=exec_res,
                    error_code=str(exec_res.get('error') or ''),
                )
                if final_status == 'outcome_unknown':
                    raise SandboxBoundaryError(
                        504,
                        'sandbox-exec-outcome-unknown',
                        f'operation_id={op["operation_id"]}; malformed or incomplete remote exec outcome requires reconciliation',
                    )
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'connection_id': neutral_conn['connection_id'],
                    'workspace_id': binding['remote_workspace_id'],
                    'operation_id': op['operation_id'],
                    'deduplicated': bool(exec_res.get('deduplicated', False)),
                    'exec': {'capability': 'exec', 'result': exec_res},
                    'maturity': _honest_maturity(),
                }

        if auto_create:
            self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        eff_cap = self._sync_provider_default_cap(ws_id, t_tenant, sid, cap)
        if_match = payload.get('if_match')
        expected_generation = payload.get('expected_generation')
        _validate_generation_guard(if_match, expected_generation)
        exec_guard_kw: Dict[str, Any] = {'if_match': if_match}
        if expected_generation is not None:
            exec_guard_kw['expected_generation'] = expected_generation
        lease_ttl = max(60.0, float(timeout_seconds) + 15.0) if isinstance(timeout_seconds, int) and not isinstance(timeout_seconds, bool) else 60.0
        with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='exec', ttl_seconds=lease_ttl) as fg_lease:
            try:
                res = self._sandbox_provider.exec_in_workspace(
                    ws_id,
                    command,
                    capability=eff_cap,
                    cwd=cwd,
                    timeout_seconds=timeout_seconds,
                    **exec_guard_kw,
                )
                self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
            except SandboxBoundaryError as exc:
                if exc.status_code == 404 and auto_create:
                    if if_match is not None or expected_generation is not None:
                        raise SandboxBoundaryError(
                            404,
                            'sandbox-workspace-not-found',
                            'workspace not found while conditional generation precondition was supplied',
                        ) from exc
                    status_404 = self._handle_bound_workspace_404(
                        t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                        confirm_missing=True, principal_id=caller_principal_id,
                    )
                    if status_404 == 'workspace_alive':
                        raise
                    if status_404 == 'hydrated':
                        res = self._sandbox_provider.exec_in_workspace(
                            ws_id,
                            command,
                            capability=eff_cap,
                            cwd=cwd,
                            timeout_seconds=timeout_seconds,
                            **exec_guard_kw,
                        )
                    else:
                        if cap is None:
                            init_caps = self._default_sandbox_capabilities()
                        elif cap == 'full':
                            init_caps = ['full']
                        else:
                            init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                        self._provision_composable_workspace_idempotent(
                            t_tenant,
                            sid,
                            init_caps,
                            if_match=if_match,
                            expected_generation=expected_generation,
                            principal_id=caller_principal_id,
                        )
                        fg_lease.ensure_acquired()
                        res = self._sandbox_provider.exec_in_workspace(
                            ws_id,
                            command,
                            capability=eff_cap,
                            cwd=cwd,
                            timeout_seconds=timeout_seconds,
                        )
                else:
                    raise
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'exec': res,
            'maturity': _honest_maturity(),
        }

    def _execute_session_sandbox_file_request(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        req: Mapping[str, Any],
        call_id: str,
        ledger: Any = None,
    ) -> dict:
        """Trusted structured file-worker boundary enforcing additive `workspace` + `files` profiles & RBAC."""
        if not isinstance(req, Mapping):
            raise ValueError('sandbox-file-invalid-request')
        op = str(req.get('operation') or '').strip()
        if op not in ('read', 'write', 'append', 'replace', 'glob', 'grep'):
            raise ValueError(f'sandbox-file-invalid-operation:{op}')
        is_write = op not in ('read', 'glob', 'grep')
        req_perms = ('sandbox:use', 'sandbox:files:write') if is_write else ('sandbox:use',)
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=is_write,
            require_active_grant=True,
            sandbox_permissions=req_perms,
            required_profiles=('workspace', 'files'),
        )
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=True)
        if neutral_conn is not None:
            approved_set = set(neutral_conn.get('approved_profiles') or ())
            if 'veronica.sandbox.files@1.0.0/files-v1' not in approved_set:
                raise PermissionError('sandbox-connection-files-profile-not-approved')
            raise SandboxBoundaryError(501, 'sandbox-neutral-files-unsupported', 'neutral provider does not support composable file worker transport')
        self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        eff_cap = self._sync_provider_default_cap(ws_id, t_tenant, sid)

        def _fixed_worker_exec(**kw: Any) -> dict:
            worker_cmd = str(kw.get('command') or '')
            worker_timeout = kw.get('timeout_seconds')
            with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='files', ttl_seconds=60.0) as fg_lease:
                try:
                    res = self._sandbox_provider.exec_in_workspace(
                        ws_id, worker_cmd, capability=eff_cap, timeout_seconds=worker_timeout
                    )
                    self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
                except SandboxBoundaryError as exc:
                    if exc.status_code == 404:
                        status_404 = self._handle_bound_workspace_404(
                            t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                            confirm_missing=True, principal_id=caller_principal_id,
                        )
                        if status_404 == 'workspace_alive':
                            raise
                        if status_404 != 'hydrated':
                            self._provision_composable_workspace_idempotent(
                                t_tenant, sid, self._default_sandbox_capabilities(), principal_id=caller_principal_id
                            )
                            fg_lease.ensure_acquired()
                        res = self._sandbox_provider.exec_in_workspace(
                            ws_id, worker_cmd, capability=eff_cap, timeout_seconds=worker_timeout
                        )
                    else:
                        raise
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'exec': res,
                'maturity': _honest_maturity(),
            }

        return execute_file_op(dict(req), _fixed_worker_exec, ledger=ledger, session=(t_tenant, sid), call_id=call_id)

    def issue_session_sandbox_grant(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        payload: dict,
    ) -> dict:
        if not isinstance(payload, dict):
            raise ValueError('sandbox-grant-payload-must-be-object')
        cap = validate_sandbox_capability(str(payload.get('capability') or ''))
        access_mode = (
            validate_sandbox_access_mode(payload.get('access_mode'))
            if payload.get('access_mode') is not None
            else 'view'
        )
        raw_auto = payload.get('auto_attach', True)
        if type(raw_auto) is not bool:
            raise ValueError('sandbox-grant-invalid-auto-attach')
        auto_attach = raw_auto
        grant_perms = (
            ('sandbox:use', 'sandbox:observe', 'sandbox:takeover')
            if access_mode == 'control'
            else ('sandbox:use', 'sandbox:observe')
        )
        grant_profiles = (
            ('workspace', 'observation', 'takeover')
            if access_mode == 'control'
            else ('workspace', 'observation')
        )
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permissions=grant_perms,
            required_profiles=grant_profiles,
        )
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        self._require_sandbox_capability_entitlement(
            eff, cap, tenant_id=t_tenant, access_mode=access_mode, operation_kind='observation'
        )
        # Strict single-provider routing: reject slot grants on Neutral-bound sessions!
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-slot-grants-unsupported', 'neutral sandbox connection does not support legacy slot grants'
            )
        with self._sandbox_grants_lock:
            owned = self._prune_expired_sandbox_grants_locked((t_tenant, sid))
            if len(owned) >= 32:
                raise ValueError('sandbox-too-many-active-grants')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)

        def _issue() -> dict:
            if auto_attach:
                self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
            with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='grant', ttl_seconds=60.0) as fg_lease:
                try:
                    g = self._sandbox_provider.issue_slot_grant(
                        ws_id, cap, access_mode=access_mode, auto_attach=auto_attach
                    )
                    self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
                    return g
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
                            if cap == 'full' or cap in NON_EXEC_SANDBOX_SLOTS or (eff.enforced and not eff.allows_sandbox_profile('exec')):
                                init_caps = [cap]
                            else:
                                init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                            self._provision_composable_workspace_idempotent(
                                t_tenant, sid, init_caps, principal_id=caller_principal_id
                            )
                            fg_lease.ensure_acquired()
                        return self._sandbox_provider.issue_slot_grant(
                            ws_id, cap, access_mode=access_mode, auto_attach=True
                        )
                    raise

        def _persist_slot_grant(grant_doc: dict) -> None:
            gid = str(grant_doc.get('grant_id') or '').strip()
            if not gid:
                return
            exp_ts = self._parse_sandbox_grant_expiry(grant_doc)
            agent_gid = self._get_session_active_grant_id(caller_tenant_id, caller_principal_id, t_tenant, sid)
            comp_store = self._get_computer_store(t_tenant)
            auth_gen = comp_store.get_session_auth_generation(sid)
            sbx_store = self._get_sandbox_state_store(create=True)
            if sbx_store is not None and hasattr(sbx_store, 'register_slot_grant'):
                try:
                    sbx_store.register_slot_grant(
                        tenant_id=t_tenant,
                        session_id=sid,
                        grant_id=gid,
                        agent_grant_id=agent_gid,
                        slot=cap,
                        access_mode=str(access_mode or 'view'),
                        auth_generation=auth_gen,
                        expires_at=exp_ts,
                        max_active_per_session=MAX_ACTIVE_SLOT_GRANTS_PER_SESSION,
                    )
                except SandboxStateConflictError as exc:
                    try:
                        self._sandbox_provider.revoke_grant(gid)
                    except Exception:
                        pass
                    raise PermissionError(exc.code) from exc
            with self._sandbox_grants_lock:
                self._sandbox_session_grants.setdefault((t_tenant, sid), {})[gid] = exp_ts
            try:
                comp_store.upsert_lease(
                    lease_id=gid,
                    session_id=sid,
                    principal_id=caller_principal_id,
                    workspace_id=ws_id,
                    lease_kind='slot_grant',
                    slot=cap,
                    access_mode=str(access_mode or 'view'),
                    expires_at=exp_ts or (time.time() + 300.0),
                    agent_grant_id=agent_gid,
                    auth_generation=auth_gen,
                )
            except Exception:
                pass

        if access_mode == 'control':
            comp_store_ctrl = self._get_computer_store(t_tenant)
            with self._session_control_lock(t_tenant, sid):
                try:
                    self._stop_recording_for_control_takeover(
                        t_tenant, sid, principal_id=caller_principal_id, reason='human_control_slot_grant', keep_takeover_intent=True
                    )
                    grant = _issue()
                    _persist_slot_grant(grant)
                finally:
                    try:
                        comp_store_ctrl.set_takeover_intent(sid, principal_id=caller_principal_id, workspace_id=ws_id, active=False)
                    except Exception:
                        pass
        else:
            grant = _issue()
            _persist_slot_grant(grant)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'capability': cap,
            'grant': grant,
            'maturity': _honest_maturity(),
        }

    def revoke_session_sandbox_grant(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        grant_id: str,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            allow_cleanup_when_disabled=True,
        )
        gid = validate_sandbox_segment(grant_id, 'sandbox-invalid-grant-id')
        key = (t_tenant, sid)
        sbx_store = self._get_sandbox_state_store(create=False)
        persisted_sg = (
            sbx_store.get_slot_grant(tenant_id=t_tenant, session_id=sid, grant_id=gid)
            if (sbx_store is not None and hasattr(sbx_store, 'get_slot_grant'))
            else None
        )
        with self._sandbox_grants_lock:
            owned = self._sandbox_session_grants.get(key, {})
            if gid not in owned and (persisted_sg is None or str(persisted_sg.get('status')) != 'active'):
                raise PermissionError('sandbox-grant-not-owned-by-session')
        revoked = self._sandbox_provider.revoke_grant(gid)
        if sbx_store is not None and hasattr(sbx_store, 'revoke_slot_grant'):
            sbx_store.revoke_slot_grant(tenant_id=t_tenant, session_id=sid, grant_id=gid)
        with self._sandbox_grants_lock:
            owned = self._sandbox_session_grants.get(key)
            if owned is not None:
                owned.pop(gid, None)
                if not owned:
                    self._sandbox_session_grants.pop(key, None)
        try:
            self._get_computer_store(t_tenant).mark_lease_status(gid, 'revoked')
        except Exception:
            pass
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'grant_id': gid,
            'revoke': revoked,
            'maturity': _honest_maturity(),
        }

    def destroy_session_sandbox(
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
            sandbox_permission='sandbox:cleanup',
            allow_cleanup_when_disabled=True,
        )
        self._invalidate_sandbox_env_cache(t_tenant, sid)
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            store = self._get_sandbox_state_store(create=True)
            assert store is not None
            binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if binding is None or not binding['remote_workspace_id']:
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'connection_id': neutral_conn['connection_id'],
                    'destroyed': False,
                    'status': 'no_active_binding',
                    'maturity': _honest_maturity(),
                }
            # Require real server-issued CleanupExecutorBinding and verified positive uint64 generation!
            cfg_rev = int(binding['connection_revision'])
            cb = (
                store.get_active_cleanup_binding(
                    tenant_id=t_tenant,
                    connection_id=neutral_conn['connection_id'],
                    connection_revision=cfg_rev,
                )
                if hasattr(store, 'get_active_cleanup_binding')
                else None
            )
            if cb is None:
                raise PermissionError('sandbox-cleanup-binding-not-issued')
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            rgen = int(binding.get('remote_generation') or 0)
            if rgen <= 0:
                ws_insp = adapter.inspect_workspace(binding['remote_workspace_id'])
                raw_rg = ws_insp.get('generation')
                rgen = parse_uint64_text(raw_rg) if raw_rg is not None else 0
                if rgen <= 0:
                    raise SandboxStateConflictError('sandbox-remote-generation-unknown')
            handles = [
                h['handle_id']
                for h in store.list_resource_handles(tenant_id=t_tenant, session_id=sid)
                if h['provider_id'] == neutral_conn['connection_id']
                and int(h['allocation_gen']) == int(binding['allocation_gen'])
            ]
            ob = store.create_cleanup_obligation(
                tenant_id=t_tenant,
                session_id=sid,
                binding_id=binding['binding_id'],
                allocation_gen=binding['allocation_gen'],
                cleanup_binding_id=str(cb['cleanup_binding_id']),
                authorization_ref=str(cb['bp03_binding_auth_ref']),
                resource_handles=list(dict.fromkeys([
                    *(handles or []),
                    f'workspace:{binding["remote_workspace_id"]}',
                    binding['binding_id'],
                ])),
                bp03_binding_auth_ref=str(cb['bp03_binding_auth_ref']),
                bp03_effect_auth_ref=str(cb['bp03_effect_auth_ref']),
                bp04_admission_ref=str(cb['bp04_admission_ref']),
                provider_id=neutral_conn['connection_id'],
                connection_revision=cfg_rev,
                endpoint_origin=str(cb['endpoint_origin']),
                executor_identity=str(cb['executor_identity']),
                remote_workspace_id=binding['remote_workspace_id'],
                remote_generation=rgen,
                fencing_token=int(binding['fencing_token']),
            )
            maint = SandboxMaintenanceCoordinator(self)
            auth_ok, auth_err = maint._verify_cleanup_authorization_chain(store, ob, neutral_conn, now=time.time())
            if not auth_ok:
                raise PermissionError(f'sandbox-cleanup-authorization-failed:{auth_err}')
            ob = store.claim_cleanup_dispatch(obligation_id=ob['obligation_id'])
            try:
                destroy_res = adapter.destroy_workspace(
                    binding['remote_workspace_id'],
                    expected_generation=rgen,
                    fencing_token=int(binding['fencing_token']),
                    operation_id=ob['obligation_id'],
                    cleanup_binding_id=str(cb['cleanup_binding_id']),
                    bp04_admission_ref=str(cb['bp04_admission_ref']),
                    bp03_effect_auth_ref=str(cb['bp03_effect_auth_ref']),
                )
                verified = SandboxMaintenanceCoordinator._verify_cleanup_receipt_match(ob, destroy_res)
                ob = store.mark_cleanup_outcome(
                    obligation_id=ob['obligation_id'],
                    verified_deleted=verified,
                    http_status=destroy_res.get('http_status'),
                    deletion_receipt_id=str(destroy_res.get('deletion_receipt_id') or '') if verified else '',
                    error_code='' if verified else 'cleanup-receipt-verification-failed',
                )
            except SandboxBoundaryError as exc:
                ob = store.mark_cleanup_outcome(
                    obligation_id=ob['obligation_id'],
                    verified_deleted=False,
                    http_status=exc.status_code if exc.status_code != 503 else None,
                    error_code=exc.error_code,
                )
                destroy_res = {'verified_deleted': False, 'error': exc.error_code}
            verified_done = ob['status'] == 'completed'
            store.update_binding_state(
                tenant_id=t_tenant,
                session_id=sid,
                new_state='revoked' if verified_done else 'draining',
                expected_allocation_gen=binding['allocation_gen'],
            )
            with self._session_control_lock(t_tenant, sid):
                up_er = self._get_upload_store(create=False)
                if up_er is not None:
                    up_er.erase(t_tenant, sid)
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'connection_id': neutral_conn['connection_id'],
                'workspace_id': binding['remote_workspace_id'],
                'destroyed': verified_done,
                'cleanup_obligation': ob,
                'result': destroy_res,
                'maturity': _honest_maturity(),
            }
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        with self._session_control_lock(t_tenant, sid):
            res = self._sandbox_provider.destroy_workspace(ws_id, if_match=(payload or {}).get('if_match'))
            up_er2 = self._get_upload_store(create=False)
            if up_er2 is not None:
                up_er2.erase(t_tenant, sid)
        self._clear_session_sandbox_binding(t_tenant, sid)
        key = (t_tenant, sid)
        with self._sandbox_grants_lock:
            tracked_grants = list(self._sandbox_session_grants.get(key, {}).keys())
        revoked_ids: List[str] = []
        for gid in tracked_grants:
            try:
                self._sandbox_provider.revoke_grant(gid)
                revoked_ids.append(gid)
            except Exception:
                pass
        if revoked_ids:
            with self._sandbox_grants_lock:
                owned = self._sandbox_session_grants.get(key)
                if owned is not None:
                    for gid in revoked_ids:
                        owned.pop(gid, None)
                    if not owned:
                        self._sandbox_session_grants.pop(key, None)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'destroyed': True,
            'result': res,
            'maturity': _honest_maturity(),
        }

    def exec_session_sandbox_python(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        code: str,
        capability: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        cwd: Optional[str] = None,
        state_replay_code: Optional[str] = None,
        retry_on_kernel_restart: bool = False,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permission='sandbox:exec',
            required_profile='code_interpreter',
        )
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        cap = validate_sandbox_capability(capability) if capability is not None and str(capability).strip() else None
        if type(retry_on_kernel_restart) is not bool:
            raise ValueError('sandbox-python-invalid-retry-flag')
        if state_replay_code is not None:
            if not isinstance(state_replay_code, str):
                raise ValueError('sandbox-python-invalid-replay-code')
            if len(state_replay_code.encode('utf-8')) > 256 * 1024:
                raise ValueError('sandbox-python-replay-code-too-large')
        norm_cwd: Optional[str] = None
        if cwd is not None and str(cwd).strip():
            norm_cwd = normalize_sandbox_exec_cwd(str(cwd).strip())
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        eff_target_cap = cap if cap is not None else self._preferred_exec_capability(t_tenant, sid)
        self._require_sandbox_capability_entitlement(
            eff, eff_target_cap, tenant_id=t_tenant, operation_kind='code_interpreter'
        )
        if self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False) is not None:
            raise SandboxBoundaryError(
                501, 'sandbox-python-unsupported', 'neutral sandbox connection does not support managed python context; use sandbox_exec'
            )
        self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        eff_cap = self._sync_provider_default_cap(ws_id, t_tenant, sid, cap)
        # Only inject Alpine `/mnt/user-data/.venv` & `.tmp` overrides on the lightweight `coding` slot;
        # Debian-based `office` / `full` slots have pre-installed native libraries and dedicated tmpfs.
        effective_code = wrap_sandbox_python_with_tmp_env(code) if eff_cap == 'coding' else code
        effective_replay = (
            wrap_sandbox_python_with_tmp_env(state_replay_code)
            if (isinstance(state_replay_code, str) and state_replay_code.strip() and eff_cap == 'coding')
            else state_replay_code
        )
        py_call_kw: Dict[str, Any] = {'timeout_seconds': timeout_seconds}
        import inspect
        fn = self._sandbox_provider.execute_workspace_python
        try:
            sig = inspect.signature(fn)
            has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
            params = sig.parameters
        except (TypeError, ValueError):
            has_varkw = True
            params = {}
        if cap is not None and (has_varkw or 'capability' in params):
            py_call_kw['capability'] = eff_cap
        if norm_cwd is not None and (has_varkw or 'cwd' in params):
            py_call_kw['cwd'] = norm_cwd
        if effective_replay is not None and (has_varkw or 'state_replay_code' in params):
            py_call_kw['state_replay_code'] = effective_replay
        if retry_on_kernel_restart is True and (has_varkw or 'retry_on_kernel_restart' in params):
            py_call_kw['retry_on_kernel_restart'] = True

        def _run_py() -> Dict[str, Any]:
            return self._sandbox_provider.execute_workspace_python(ws_id, effective_code, **py_call_kw)

        lease_ttl = max(60.0, float(timeout_seconds) + 15.0) if isinstance(timeout_seconds, int) and not isinstance(timeout_seconds, bool) else 60.0
        with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='python', ttl_seconds=lease_ttl):
            try:
                res = _run_py()
                self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    # Confirm the workspace itself is missing before declaring `workspace_lost` or recreating;
                    # a 404 from an unloaded slot or expired Python context must not poison a healthy workspace.
                    workspace_alive = False
                    try:
                        self._sandbox_provider.inspect_workspace(ws_id)
                        workspace_alive = True
                    except SandboxBoundaryError as insp_exc:
                        if insp_exc.status_code != 404:
                            raise
                    if workspace_alive:
                        raise
                    status_404 = self._handle_bound_workspace_404(
                        t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True, principal_id=caller_principal_id
                    )
                    if status_404 != 'hydrated':
                        if cap is None:
                            init_caps = self._default_sandbox_capabilities()
                        elif cap == 'full':
                            init_caps = ['full']
                        else:
                            init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                        self._provision_composable_workspace_idempotent(
                            t_tenant, sid, init_caps, principal_id=caller_principal_id
                        )
                    res = _run_py()
                else:
                    raise
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'python': res,
            'maturity': _honest_maturity(),
        }

    def list_session_sandbox_files(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        path: str = '/mnt/user-data/workspace',
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=False,
            sandbox_permission='sandbox:use',
            required_profile='files',
        )
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            approved_set = set(neutral_conn.get('approved_profiles') or ())
            if 'veronica.sandbox.files@1.0.0/files-v1' not in approved_set:
                raise PermissionError('sandbox-connection-files-profile-not-approved')
            raise SandboxBoundaryError(501, 'sandbox-neutral-files-unsupported', 'neutral provider does not support composable file listing')
        norm_path = normalize_sandbox_workspace_path(path or '/mnt/user-data/workspace')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        if not self._sandbox_provider.is_configured():
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': False,
                'listing': {'path': norm_path, 'exists': False, 'is_dir': False, 'entries': []},
                'maturity': _honest_maturity(),
            }
        self._sync_provider_default_cap(ws_id, t_tenant, sid)
        try:
            listing = self._sandbox_provider.list_workspace_files(ws_id, path=norm_path)
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': True,
                'listing': listing,
                'maturity': _honest_maturity(),
            }
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'workspace_id': ws_id,
                    'attached': False,
                    'listing': {'path': norm_path, 'exists': False, 'is_dir': False, 'entries': []},
                    'maturity': _honest_maturity(),
                }
            raise

    def read_session_sandbox_file(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        path: str,
        max_bytes: int = MAX_FILE_READ_BYTES,
    ) -> dict:
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=False,
            sandbox_permission='sandbox:use',
            required_profile='files',
        )
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            approved_set = set(neutral_conn.get('approved_profiles') or ())
            if 'veronica.sandbox.files@1.0.0/files-v1' not in approved_set:
                raise PermissionError('sandbox-connection-files-profile-not-approved')
            raise SandboxBoundaryError(501, 'sandbox-neutral-files-unsupported', 'neutral provider does not support composable file reads')
        norm_path = normalize_sandbox_workspace_path(path)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        self._sync_provider_default_cap(ws_id, t_tenant, sid)
        with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='files', ttl_seconds=60.0):
            file_doc = self._sandbox_provider.read_workspace_file(ws_id, norm_path, max_bytes=max_bytes)
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'file': file_doc,
            'maturity': _honest_maturity(),
        }

    def write_session_sandbox_file(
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
            sandbox_permissions=('sandbox:use', 'sandbox:files:write'),
            required_profiles=('workspace', 'files'),
        )
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=True)
        if neutral_conn is not None:
            approved_set = set(neutral_conn.get('approved_profiles') or ())
            if 'veronica.sandbox.files@1.0.0/files-v1' not in approved_set:
                raise PermissionError('sandbox-connection-files-profile-not-approved')
            raise SandboxBoundaryError(501, 'sandbox-neutral-files-unsupported', 'neutral provider does not support composable file writes')
        if not isinstance(payload, dict):
            raise ValueError('sandbox-file-payload-must-be-object')
        raw_path = payload.get('path')
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError('sandbox-invalid-workspace-path')
        norm_path = normalize_sandbox_workspace_path(raw_path)
        if 'content_base64' in payload and payload['content_base64'] is not None:
            raw_b64 = payload['content_base64']
            if not isinstance(raw_b64, str):
                raise ValueError('sandbox-write-file-invalid-base64')
            max_b64_chars = ((MAX_FILE_WRITE_BYTES + 2) // 3) * 4 + 8
            if len(raw_b64) > max_b64_chars:
                raise ValueError('sandbox-write-file-too-large')
            try:
                content_bytes = base64.b64decode(raw_b64.encode('ascii'), validate=True)
            except Exception as exc:
                raise ValueError('sandbox-write-file-invalid-base64') from exc
        elif 'content' in payload and payload['content'] is not None:
            raw_text = payload['content']
            if not isinstance(raw_text, str):
                raise ValueError('sandbox-write-file-content-must-be-string')
            if len(raw_text) > MAX_FILE_WRITE_BYTES:
                raise ValueError('sandbox-write-file-too-large')
            content_bytes = raw_text.encode('utf-8')
        else:
            raise ValueError('sandbox-write-file-content-required')
        if len(content_bytes) > MAX_FILE_WRITE_BYTES:
            raise ValueError('sandbox-write-file-too-large')

        self._ensure_session_workspace_hydrated_if_hibernated(t_tenant, sid, principal_id=caller_principal_id)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        self._sync_provider_default_cap(ws_id, t_tenant, sid)
        with self._sandbox_foreground_lease(t_tenant, sid, lease_kind='files', ttl_seconds=60.0) as fg_lease:
            try:
                written = self._sandbox_provider.write_workspace_file(ws_id, norm_path, content_bytes)
                self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    status_404 = self._handle_bound_workspace_404(
                        t_tenant, sid, workspace_id=ws_id, auto_hydrate=True, raise_on_lost=True,
                        confirm_missing=True, principal_id=caller_principal_id,
                    )
                    if status_404 == 'workspace_alive':
                        raise
                    if status_404 != 'hydrated':
                        self._provision_composable_workspace_idempotent(
                            t_tenant, sid, self._default_sandbox_capabilities(), principal_id=caller_principal_id
                        )
                        fg_lease.ensure_acquired()
                    written = self._sandbox_provider.write_workspace_file(ws_id, norm_path, content_bytes)
                else:
                    raise
        return {
            'tenant_id': t_tenant,
            'session_id': sid,
            'workspace_id': ws_id,
            'file': written,
            'maturity': _honest_maturity(),
        }

    def session_upload(self, caller, principal, parts, payload, *, delete=False):
        tenant, sid = parts[2], parts[5]
        upload_store = self._get_upload_store(create=True)
        if upload_store is None:
            raise PermissionError('shared-upload-store-unavailable')

        def authorize():
            self._require_session_for_sandbox(
                caller,
                principal,
                tenant,
                sid,
                is_write=True,
                require_active_grant=True,
                sandbox_permission='sandbox:files:write',
            )
            self._assert_no_human_control_takeover(tenant, sid)
            with self._lease_agent_runner(caller, principal, tenant) as runner:
                return runner.get_session(caller_tenant_id=caller, caller_principal_id=principal, session_id=sid,
                                          include_messages=False, allow_metadata_override=False)['grant_id']

        def execute(**kwargs):
            self._assert_no_human_control_takeover(tenant, sid)
            return self.exec_session_sandbox(caller, principal, tenant, sid, kwargs)

        # Restricted cleanup never provisions a workspace or reuses caller-supplied commands.
        def cleanup(**kwargs):
            ws = derive_sandbox_workspace_id(tenant, sid)
            return {'exec': self._sandbox_provider.exec_in_workspace(ws, **kwargs)}

        execute.cleanup = cleanup
        return upload_store.dispatch((tenant, sid, principal), parts[7:], payload, execute,
                                     lambda: self._session_control_lock(tenant, sid), authorize, delete=delete)

    def list_tenant_applications(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
    ) -> dict:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._effective_tenant_rbac(t_tenant)
        can_manage = True
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            can_manage = 'application:manage' in perms
            if not (can_manage or 'application:read' in perms or 'sandbox:catalog:discover' in perms):
                raise PermissionError('rbac-permission-denied:application:read')
        store = self._get_capability_policy_store(create=False)
        apps = (
            store.list_application_profiles(t_tenant, active_only=not can_manage)
            if store is not None
            else []
        )
        eff = self._resolve_effective_capability_policy(t_tenant)
        return {
            'tenant_id': t_tenant,
            'enforced': eff.enforced,
            'tenant_entitlement': eff.to_ui_policy_dict(),
            'applications': [a.to_dict() for a in apps],
            'maturity': _honest_maturity(),
        }

    def upsert_tenant_application(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'application:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('application-profile-payload-must-be-object')
        app_id = validate_policy_identifier(payload.get('app_id'), 'app_id')
        exp_ver = payload.get('expected_version', 0)
        if type(exp_ver) is not int or exp_ver < 0:
            raise ValueError('capability-policy-invalid-expected-version')
        reason = str(payload.get('reason') or '').strip()
        with self._lease_operation():
            # Verify referenced tenant custom capabilities exist in this tenant and are not archived (tombstoned).
            raw_t_skills = payload.get('allowed_tenant_skills') or []
            raw_t_exts = payload.get('allowed_tenant_extensions') or []
            if raw_t_skills or raw_t_exts:
                cat_store = self._get_capability_catalog_store(create=False)
                if cat_store is None:
                    raise ValueError('application-references-unknown-tenant-capability')
                for rid in raw_t_skills:
                    rid_clean = validate_resource_id(rid, 'allowed_tenant_skills')
                    defn = cat_store.get_definition(t_tenant, 'skill', rid_clean)
                    if defn is None:
                        raise ValueError(f'application-references-unknown-tenant-skill:{rid_clean}')
                    if defn.state == 'archived':
                        raise CapabilityCatalogConflictError('capability-tombstoned', f'skill:{rid_clean}')
                for rid in raw_t_exts:
                    rid_clean = validate_resource_id(rid, 'allowed_tenant_extensions')
                    defn = cat_store.get_definition(t_tenant, 'extension', rid_clean)
                    if defn is None:
                        raise ValueError(f'application-references-unknown-tenant-extension:{rid_clean}')
                    if defn.state == 'archived':
                        raise CapabilityCatalogConflictError('capability-tombstoned', f'extension:{rid_clean}')
            store = self._get_capability_policy_store(create=True)
            assert store is not None
            updated = store.put_application_profile(
                t_tenant,
                app_id,
                expected_version=exp_ver,
                payload=payload,
                actor=f'principal:{caller_principal_id}',
                reason=reason,
            )
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.application.upserted',
                    request_digest=_cp_canonical_digest(payload),
                    payload=updated.to_dict(),
                )
        return {
            'tenant_id': t_tenant,
            'application': updated.to_dict(),
            'maturity': _honest_maturity(),
        }

    def transition_tenant_application_state(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        app_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'application:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('application-state-payload-must-be-object')
        target_state = str(payload.get('state') or '').strip()
        exp_ver = payload.get('expected_version')
        if type(exp_ver) is not int or exp_ver < 1:
            raise ValueError('capability-policy-invalid-expected-version')
        reason = str(payload.get('reason') or '').strip()
        with self._lease_operation():
            store = self._get_capability_policy_store(create=False)
            if store is None:
                raise ControlPlaneNotFoundError(f'application-profile-not-found:{aid}')
            try:
                updated = store.transition_application_profile(
                    t_tenant,
                    aid,
                    expected_version=exp_ver,
                    target_state=target_state,
                    actor=f'principal:{caller_principal_id}',
                    reason=reason,
                )
            except LookupError as exc:
                raise ControlPlaneNotFoundError(str(exc)) from exc
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.application.state_changed',
                    request_digest=_cp_canonical_digest(payload),
                    payload=updated.to_dict(),
                )
        return {
            'tenant_id': t_tenant,
            'application': updated.to_dict(),
            'maturity': _honest_maturity(),
        }

    def list_tenant_capability_definitions(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        *,
        kind: Optional[str] = None,
        include_archived: bool = False,
    ) -> dict:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._effective_tenant_rbac(t_tenant)
        can_manage = True
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            can_manage = 'capability:manage' in perms
            if not (can_manage or 'capability:read' in perms):
                raise PermissionError('rbac-permission-denied:capability:read')
        eff = self._resolve_effective_capability_policy(t_tenant)
        store = self._get_capability_catalog_store(create=False)
        items: List[Dict[str, Any]] = []
        if store is not None:
            defs = store.list_definitions(
                t_tenant,
                kind=kind,  # type: ignore[arg-type]
                include_archived=(include_archived and can_manage),
            )
            for defn in defs:
                if not can_manage and defn.state != 'active':
                    continue
                if defn.key.kind == 'skill' and not eff.allow_tenant_custom_skills and not can_manage:
                    continue
                if defn.key.kind == 'extension' and not eff.allow_tenant_custom_extensions and not can_manage:
                    continue
                active_rev = (
                    store.get_revision(t_tenant, defn.key.kind, defn.key.resource_id, defn.active_revision_id)
                    if defn.active_revision_id is not None
                    else None
                )
                # P1-2: Never expose unpublished draft revisions (or draft revision IDs) to read-only callers!
                if can_manage:
                    latest_rev = store.get_revision(t_tenant, defn.key.kind, defn.key.resource_id, defn.latest_revision_id)
                    def_dict = defn.to_dict()
                else:
                    latest_rev = None
                    def_dict = {**defn.to_dict(), 'latest_revision_id': defn.active_revision_id}
                items.append({
                    'definition': def_dict,
                    'latest_revision': latest_rev.to_dict() if latest_rev is not None else None,
                    'active_revision': active_rev.to_dict() if active_rev is not None else None,
                })
        return {
            'tenant_id': t_tenant,
            'can_manage': can_manage,
            'ceilings': {
                'allow_tenant_custom_skills': eff.allow_tenant_custom_skills,
                'max_tenant_custom_skills': eff.max_tenant_custom_skills,
                'allow_tenant_custom_extensions': eff.allow_tenant_custom_extensions,
                'max_tenant_custom_extensions': eff.max_tenant_custom_extensions,
            },
            'definitions': items,
            'maturity': _honest_maturity(),
        }

    def get_tenant_capability_definition(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        kind: str,
        resource_id: str,
    ) -> dict:
        c_tenant = _validate_identifier(caller_tenant_id, 'caller_tenant_id')
        c_principal = _validate_identifier(caller_principal_id, 'caller_principal_id')
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        if c_tenant != t_tenant:
            raise PermissionError('tenant-isolation-violation')
        self._enforce_tenant_lifecycle(t_tenant, is_write=False)
        policy = self._effective_tenant_rbac(t_tenant)
        can_manage = True
        if policy is not None:
            perms = policy.permissions_for(tenant_id=t_tenant, principal_id=c_principal)
            can_manage = 'capability:manage' in perms
            if not (can_manage or 'capability:read' in perms):
                raise PermissionError('rbac-permission-denied:capability:read')
        rid = validate_resource_id(resource_id, 'resource_id')
        eff = self._resolve_effective_capability_policy(t_tenant)
        store = self._get_capability_catalog_store(create=False)
        if store is None:
            raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
        defn = store.get_definition(t_tenant, kind, rid)  # type: ignore[arg-type]
        if defn is None or (not can_manage and defn.state != 'active'):
            raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
        # P1-3: Enforce live platform entitlement ceiling on read-only detail fetches too!
        if not can_manage:
            if defn.key.kind == 'skill' and not eff.allow_tenant_custom_skills:
                raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
            if defn.key.kind == 'extension' and not eff.allow_tenant_custom_extensions:
                raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
        revisions = (
            store.list_revisions(t_tenant, defn.key.kind, rid)
            if can_manage
            else (
                [r]
                if defn.active_revision_id
                and (r := store.get_revision(t_tenant, defn.key.kind, rid, defn.active_revision_id)) is not None
                else []
            )
        )
        def_dict = defn.to_dict() if can_manage else {**defn.to_dict(), 'latest_revision_id': defn.active_revision_id}
        return {
            'tenant_id': t_tenant,
            'definition': def_dict,
            'revisions': [r.to_dict() for r in revisions],
            'maturity': _honest_maturity(),
        }

    def save_tenant_capability_draft(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        kind: str,
        resource_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'capability:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('capability-draft-payload-must-be-object')
        rid = validate_resource_id(resource_id, 'resource_id')
        max_quota = self._require_tenant_custom_ceiling(t_tenant, kind)
        exp_gen = payload.get('expected_generation', 0)
        spec = payload.get('spec')
        change_note = str(payload.get('change_note') or '').strip()
        with self._lease_operation():
            store = self._get_capability_catalog_store(create=True)
            assert store is not None
            defn, rev = store.save_draft(
                tenant_id=t_tenant,
                kind=kind,  # type: ignore[arg-type]
                resource_id=rid,
                expected_generation=exp_gen,
                spec=spec,  # type: ignore[arg-type]
                actor=f'principal:{caller_principal_id}',
                change_note=change_note,
                max_quota=max_quota,
            )
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.capability.draft_saved',
                    request_digest=_cp_canonical_digest(payload),
                    payload={
                        'kind': defn.key.kind,
                        'resource_id': defn.key.resource_id,
                        'generation': defn.generation,
                        'revision_id': rev.ref.revision_id,
                        'digest': rev.ref.digest,
                    },
                )
        return {
            'tenant_id': t_tenant,
            'definition': defn.to_dict(),
            'revision': rev.to_dict(),
            'maturity': _honest_maturity(),
        }

    def publish_tenant_capability_revision(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        kind: str,
        resource_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'capability:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('capability-publish-payload-must-be-object')
        rid = validate_resource_id(resource_id, 'resource_id')
        self._require_tenant_custom_ceiling(t_tenant, kind)
        exp_gen = payload.get('expected_generation')
        revision_id = payload.get('revision_id')
        reason = str(payload.get('reason') or '').strip()
        with self._lease_operation():
            store = self._get_capability_catalog_store(create=False)
            if store is None:
                raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
            try:
                defn, rev = store.publish_revision(
                    tenant_id=t_tenant,
                    kind=kind,  # type: ignore[arg-type]
                    resource_id=rid,
                    expected_generation=exp_gen,  # type: ignore[arg-type]
                    revision_id=revision_id,  # type: ignore[arg-type]
                    actor=f'principal:{caller_principal_id}',
                    reason=reason,
                )
            except KeyError as exc:
                raise ControlPlaneNotFoundError(str(exc)) from exc
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.capability.published',
                    request_digest=_cp_canonical_digest(payload),
                    payload={
                        'kind': defn.key.kind,
                        'resource_id': defn.key.resource_id,
                        'generation': defn.generation,
                        'active_revision_id': rev.ref.revision_id,
                        'digest': rev.ref.digest,
                        'reason': reason,
                    },
                )
        return {
            'tenant_id': t_tenant,
            'definition': defn.to_dict(),
            'revision': rev.to_dict(),
            'maturity': _honest_maturity(),
        }

    def disable_tenant_capability(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        kind: str,
        resource_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'capability:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('capability-disable-payload-must-be-object')
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = payload.get('expected_generation')
        reason = str(payload.get('reason') or '').strip()
        with self._lease_operation():
            store = self._get_capability_catalog_store(create=False)
            if store is None:
                raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
            try:
                defn = store.disable_capability(
                    tenant_id=t_tenant,
                    kind=kind,  # type: ignore[arg-type]
                    resource_id=rid,
                    expected_generation=exp_gen,  # type: ignore[arg-type]
                    actor=f'principal:{caller_principal_id}',
                    reason=reason,
                )
            except KeyError as exc:
                raise ControlPlaneNotFoundError(str(exc)) from exc
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.capability.disabled',
                    request_digest=_cp_canonical_digest(payload),
                    payload=defn.to_dict(),
                )
        return {
            'tenant_id': t_tenant,
            'definition': defn.to_dict(),
            'maturity': _honest_maturity(),
        }

    def archive_tenant_capability(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        kind: str,
        resource_id: str,
        payload: dict,
    ) -> dict:
        t_tenant = _validate_identifier(target_tenant_id, 'tenant_id')
        self._authorize(caller_tenant_id, caller_principal_id, t_tenant, 'capability:manage')
        self._enforce_tenant_lifecycle(t_tenant, is_write=True)
        if not isinstance(payload, dict):
            raise ValueError('capability-archive-payload-must-be-object')
        rid = validate_resource_id(resource_id, 'resource_id')
        exp_gen = payload.get('expected_generation')
        reason = str(payload.get('reason') or '').strip()
        with self._lease_operation():
            store = self._get_capability_catalog_store(create=False)
            if store is None:
                raise ControlPlaneNotFoundError(f'capability-not-found:{kind}:{rid}')
            try:
                defn = store.archive_capability(
                    tenant_id=t_tenant,
                    kind=kind,  # type: ignore[arg-type]
                    resource_id=rid,
                    expected_generation=exp_gen,  # type: ignore[arg-type]
                    actor=f'principal:{caller_principal_id}',
                    reason=reason,
                )
            except KeyError as exc:
                raise ControlPlaneNotFoundError(str(exc)) from exc
            cp = self._get_control_plane_store(create=False)
            if cp is not None:
                cp.append_audit_event(
                    tenant_id=t_tenant,
                    actor_principal_id=caller_principal_id,
                    action='tenant.capability.archived',
                    request_digest=_cp_canonical_digest(payload),
                    payload=defn.to_dict(),
                )
        return {
            'tenant_id': t_tenant,
            'definition': defn.to_dict(),
            'maturity': _honest_maturity(),
        }
