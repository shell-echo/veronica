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
) -> str:
    """Format a concise, actionable sandbox environment summary for agent system context."""
    avail_caps = {str(c).strip() for c in available_capabilities if isinstance(c, str) and c.strip()}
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
            'rather than pasting giant multi-KB heredocs inside `sandbox_exec`. Keep EACH individual tool call concise '
            '(under ~200 lines / ~8 KiB of code or HTML per call) so it never hits `max_tokens` truncation — for ambitious deliverables, '
            'split cleanly into 2-3 small modular calls (e.g., data/theme -> builder script -> run -> compact interactive `index.html`). '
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

    def _teardown_session_sandbox_best_effort(self, tenant_id: str, session_id: str) -> str:
        """BP03R2 cleanup: purge Computer timeline/assets, revoke persisted leases & grants, destroy workspace."""
        preview_erasure_error: Optional[str] = None
        delivery_erasure_error: Optional[str] = None
        project_erasure_error: Optional[str] = None
        with self._session_control_lock(tenant_id, session_id):
            up_er = self._get_upload_store(create=False)
            if up_er is not None:
                up_er.erase(tenant_id, session_id)
            self._tool_results.erase(tenant_id, session_id)
            shared_del_dir = os.environ.get('VERONICA_SHARED_DELIVERY_DIR', '').strip()
            if self._agent_postgres_dsn is not None:
                # Fail closed against silent PG delivery bypass: always enforce PG delivery erasure in PG mode.
                if shared_del_dir:
                    delivery_erasure_error = 'conflicting-delivery-storage-config'
                try:
                    self._get_postgres_delivery_store().erase_session(tenant_id, session_id)
                except Exception as del_pg_exc:
                    delivery_erasure_error = f'delivery-pg-erasure-failed:{type(del_pg_exc).__name__}'
                    import logging
                    logging.getLogger('veronica.erasure').error(
                        'postgres delivery erasure failed tenant=%s session=%s err=%s',
                        tenant_id,
                        session_id,
                        type(del_pg_exc).__name__,
                    )
            else:
                try:
                    ArtifactDelivery.erase(Path(shared_del_dir) if shared_del_dir else self.data_dir, tenant_id, session_id)
                except Exception as del_fs_exc:
                    delivery_erasure_error = f'delivery-fs-erasure-failed:{type(del_fs_exc).__name__}'
                    import logging
                    logging.getLogger('veronica.erasure').error(
                        'filesystem delivery erasure failed tenant=%s session=%s err=%s',
                        tenant_id,
                        session_id,
                        type(del_fs_exc).__name__,
                    )
            try:
                if (
                    self._agent_postgres_dsn is not None
                    or self._project_store is not None
                    or (self.data_dir / 'projects.sqlite').exists()
                ):
                    self.project_store.purge_session_bindings(tenant_id=tenant_id, session_id=session_id)
            except Exception as proj_unbind_exc:
                project_erasure_error = f'project-erasure-failed:{type(proj_unbind_exc).__name__}'
                import logging
                logging.getLogger('veronica.erasure').error(
                    'project session binding cleanup failed tenant=%s session=%s err=%s',
                    tenant_id,
                    session_id,
                    type(proj_unbind_exc).__name__,
                )
            # P0-04: Always record durable preview erasure even if preview_service was not yet initialized on this replica
            try:
                self.preview_service.erase_session_previews_internal(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    actor_principal_id='system:erasure',
                    reason='session-teardown',
                )
            except Exception as primary_exc:
                # Fall back to direct key-store erasure barrier (PostgreSQL when configured, else SQLite)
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
                                        SET state = 'cascaded_revoked',
                                            title = '',
                                            description = '',
                                            allowed_principals_json = '[]',
                                            passcode_hash = NULL,
                                            passcode_salt = NULL,
                                            passcode_failures = 0,
                                            passcode_locked_until = 0,
                                            revoked_by = 'system:erasure-fallback',
                                            revoked_at = ?,
                                            revoked_reason = 'session-teardown-fallback-pg',
                                            transcript_sealed = NULL
                                        WHERE tenant_id = ? AND share_id = ?
                                        """,
                                        (time.time(), tenant_id, s_id),
                                    )
                                    pg_c.execute(
                                        "UPDATE preview_share_items SET filename = '' WHERE share_id = ?",
                                        (s_id,),
                                    )
                                    pg_c.execute(
                                        'DELETE FROM preview_share_view_leases WHERE share_id = ?',
                                        (s_id,),
                                    )
                                    pg_c.execute(
                                        'DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                                        (tenant_id, s_id),
                                    )
                                    ks.erase_scope(tenant_id, f'share:{s_id}', reason='session-teardown-fallback-pg')
                                pg_c.commit()
                            except Exception as share_fb_exc:
                                preview_erasure_error = f'preview-share-erasure-fallback-pg-failed:{type(share_fb_exc).__name__}'
                                import logging
                                logging.getLogger('veronica.erasure').error(
                                    'preview share fallback erasure failed tenant=%s session=%s err=%s',
                                    tenant_id,
                                    session_id,
                                    type(share_fb_exc).__name__,
                                )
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
                                                    SET state = 'cascaded_revoked',
                                                        title = '',
                                                        description = '',
                                                        allowed_principals_json = '[]',
                                                        passcode_hash = NULL,
                                                        passcode_salt = NULL,
                                                        passcode_failures = 0,
                                                        passcode_locked_until = 0,
                                                        revoked_by = 'system:erasure-fallback',
                                                        revoked_at = ?,
                                                        revoked_reason = 'session-teardown-fallback',
                                                        transcript_sealed = NULL
                                                    WHERE tenant_id = ? AND share_id = ?
                                                    """,
                                                    (time.time(), tenant_id, s_id),
                                                )
                                                if p_conn.execute(
                                                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_items'"
                                                ).fetchone() is not None:
                                                    p_conn.execute(
                                                        "UPDATE preview_share_items SET filename = '' WHERE share_id = ?",
                                                        (s_id,),
                                                    )
                                                if p_conn.execute(
                                                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_view_leases'"
                                                ).fetchone() is not None:
                                                    p_conn.execute(
                                                        'DELETE FROM preview_share_view_leases WHERE share_id = ?',
                                                        (s_id,),
                                                    )
                                                if p_conn.execute(
                                                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='preview_share_access_logs'"
                                                ).fetchone() is not None:
                                                    p_conn.execute(
                                                        'DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                                                        (tenant_id, s_id),
                                                    )
                                                ks.erase_scope(tenant_id, f'share:{s_id}', reason='session-teardown-fallback')
                                            p_conn.commit()
                                    finally:
                                        p_conn.close()
                                except Exception as share_fb_exc:
                                    preview_erasure_error = f'preview-share-erasure-fallback-failed:{type(share_fb_exc).__name__}'
                                    import logging
                                    logging.getLogger('veronica.erasure').error(
                                        'preview share fallback erasure failed tenant=%s session=%s err=%s',
                                        tenant_id,
                                        session_id,
                                        type(share_fb_exc).__name__,
                                    )
                        finally:
                            ks.close()
                    else:
                        preview_erasure_error = f'preview-erasure-primary-failed:{type(primary_exc).__name__}'
                except Exception as fallback_exc:
                    preview_erasure_error = f'preview-erasure-double-failure:{type(primary_exc).__name__}:{type(fallback_exc).__name__}'
                    import logging
                    logging.getLogger('veronica.erasure').error(
                        'preview session erasure barrier failed tenant=%s session=%s primary=%s fallback=%s',
                        tenant_id,
                        session_id,
                        type(primary_exc).__name__,
                        type(fallback_exc).__name__,
                    )
        key = (tenant_id, session_id)
        ws_id = derive_sandbox_workspace_id(tenant_id, session_id)
        with self._sandbox_grants_lock:
            tracked_grants = list(self._sandbox_session_grants.pop(key, {}).keys())
            self._sandbox_bound_sessions.pop(key, None)
            self._sandbox_session_network_policies.pop(key, None)
            self._computer_auto_frame_ts.pop(key, None)

        store: Optional[ComputerTimelineStorePort] = None
        computer_erasure_error = ''
        with self._active_recordings_lock:
            self._recording_epochs[key] = self._recording_epochs.get(key, 0) + 1
            active_rec = self._active_recordings.pop(key, None)
        try:
            store = self._get_computer_store(tenant_id)
            erase_res = store.erase_session(session_id, workspace_id=ws_id)
        except Exception as comp_exc:
            computer_erasure_error = f'computer-erasure-failed:{type(comp_exc).__name__}'
            import logging
            logging.getLogger('veronica.erasure').error(
                'computer session erasure failed tenant=%s session=%s err=%s',
                tenant_id,
                session_id,
                type(comp_exc).__name__,
            )
            erase_res = {}
        tracked_leases = erase_res.get('tracked_leases', [])
        tracked_recording_ids = list(erase_res.get('tracked_recording_ids') or erase_res.get('tracked_recordings') or [])
        if active_rec and active_rec.get('recording_id'):
            rid = str(active_rec['recording_id'])
            if rid not in tracked_recording_ids:
                tracked_recording_ids.append(rid)
        failed_disk_paths = erase_res.get('failed_disk_paths', [])

        pending_refs: List[Dict[str, Any]] = [{'kind': 'local_asset', 'id': p} for p in failed_disk_paths]
        erasure_errors: List[str] = ['local-asset-unlink-failed'] if failed_disk_paths else []
        if computer_erasure_error:
            pending_refs.append({'kind': 'computer_session', 'id': f'{tenant_id}:{session_id}', 'error': computer_erasure_error})
            erasure_errors.append(computer_erasure_error)
        if preview_erasure_error:
            pending_refs.append({'kind': 'preview_session', 'id': f'{tenant_id}:{session_id}', 'error': preview_erasure_error})
            erasure_errors.append(preview_erasure_error)
        if delivery_erasure_error:
            pending_refs.append({'kind': 'delivery_session', 'id': f'{tenant_id}:{session_id}', 'error': delivery_erasure_error})
            erasure_errors.append(delivery_erasure_error)
        if project_erasure_error:
            pending_refs.append({'kind': 'project_session_bindings', 'id': f'{tenant_id}:{session_id}', 'error': project_erasure_error})
            erasure_errors.append(project_erasure_error)
        last_err = ';'.join(erasure_errors)

        if not self._sandbox_provider.is_configured():
            for rid in tracked_recording_ids:
                if rid:
                    pending_refs.append({'kind': 'recording', 'id': rid})
                    last_err = last_err or 'sandbox-not-configured'
            if pending_refs:
                if store is not None:
                    try:
                        store.record_erasure_job(
                            session_id=session_id,
                            workspace_id=ws_id,
                            pending_refs=pending_refs,
                            last_error=last_err,
                        )
                    except Exception:
                        pass
                return 'deferred_erasure_job'
            return 'not_configured'

        has_obs = isinstance(self._sandbox_provider, SandboxObservationPort)

        for lease in tracked_leases:
            lid = str(lease.get('lease_id') or '').strip()
            lkind = str(lease.get('lease_kind') or '')
            if not lid:
                continue
            try:
                if lkind == 'connection' and has_obs:
                    self._sandbox_provider.revoke_live_connection(lid)  # type: ignore[union-attr]
                elif lkind == 'control_lease' and has_obs:
                    self._sandbox_provider.release_control_lease(lid)  # type: ignore[union-attr]
                elif lkind == 'slot_grant':
                    self._sandbox_provider.revoke_grant(lid)
            except SandboxBoundaryError as exc:
                if exc.status_code != 404:
                    pending_refs.append({'kind': lkind, 'id': lid})
                    last_err = exc.error_code
            except Exception as exc:
                pending_refs.append({'kind': lkind, 'id': lid})
                last_err = str(exc) or type(exc).__name__

        for gid in tracked_grants:
            try:
                self._sandbox_provider.revoke_grant(gid)
            except SandboxBoundaryError as exc:
                if exc.status_code != 404:
                    pending_refs.append({'kind': 'slot_grant', 'id': gid})
                    last_err = exc.error_code
            except Exception as exc:
                pending_refs.append({'kind': 'slot_grant', 'id': gid})
                last_err = str(exc) or type(exc).__name__

        for rid in tracked_recording_ids:
            if not rid or not hasattr(self._sandbox_provider, 'delete_recording'):
                continue
            try:
                self._sandbox_provider.delete_recording(rid)  # type: ignore[attr-defined]
            except SandboxBoundaryError as exc:
                if exc.status_code != 404:
                    pending_refs.append({'kind': 'recording', 'id': rid})
                    last_err = exc.error_code
            except Exception as exc:
                pending_refs.append({'kind': 'recording', 'id': rid})
                last_err = str(exc) or type(exc).__name__

        status = 'destroyed'
        try:
            self._sandbox_provider.destroy_workspace(ws_id)
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                status = 'not_found'
            else:
                pending_refs.append({'kind': 'workspace', 'id': ws_id})
                last_err = exc.error_code
                status = 'deferred_erasure_job'
        except Exception as exc:
            pending_refs.append({'kind': 'workspace', 'id': ws_id})
            last_err = str(exc) or type(exc).__name__
            status = 'deferred_erasure_job'

        if pending_refs:
            if store is not None:
                try:
                    store.record_erasure_job(
                        session_id=session_id,
                        workspace_id=ws_id,
                        pending_refs=pending_refs,
                        last_error=last_err or 'sandbox-teardown-deferred',
                    )
                except Exception:
                    pass
            if status in ('destroyed', 'not_found'):
                status = 'deferred_erasure_job'
        return status

    def _mark_session_sandbox_bound(
        self,
        tenant_id: str,
        session_id: str,
        *,
        workspace_id: str,
        network_policy_ref: Optional[str] = None,
        reset: bool = False,
    ) -> None:
        key = (tenant_id, session_id)
        adapter_kind = (
            'legacy_composable'
            if isinstance(self._sandbox_provider, ShellEchoSandboxAdapter)
            else str(getattr(self._sandbox_provider, 'adapter_kind', 'neutral_http'))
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
        if reset or (existing_db is not None and existing_db['state'] in ('revoked', 'workspace_lost')):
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
            )
            store.update_binding_state(
                tenant_id=tenant_id,
                session_id=session_id,
                new_state='active',
                expected_allocation_gen=binding['allocation_gen'],
                remote_workspace_id=workspace_id,
            )
        elif existing_db is None:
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
            )
        elif existing_db['state'] != 'active':
            store.update_binding_state(
                tenant_id=tenant_id,
                session_id=session_id,
                new_state='active',
                expected_allocation_gen=existing_db['allocation_gen'],
                remote_workspace_id=workspace_id,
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

    def _clear_session_sandbox_binding(self, tenant_id: str, session_id: str) -> None:
        key = (tenant_id, session_id)
        store = self._get_sandbox_state_store(create=False)
        if store is not None:
            existing_db = store.get_binding(tenant_id=tenant_id, session_id=session_id)
            if existing_db is not None and existing_db['state'] != 'revoked':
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
            if existing_db is not None and existing_db['state'] in ('allocating', 'active', 'workspace_lost'):
                return True
        return False

    def _fail_if_session_sandbox_lost(self, tenant_id: str, session_id: str, *, workspace_id: str) -> None:
        key = (tenant_id, session_id)
        store = self._get_sandbox_state_store(create=False)
        persisted = store.get_binding(tenant_id=tenant_id, session_id=session_id) if store is not None else None
        was_persisted_bound = persisted is not None and persisted['state'] in ('allocating', 'active', 'workspace_lost')
        with self._sandbox_grants_lock:
            binding = self._sandbox_bound_sessions.get(key)
            if binding is not None or was_persisted_bound:
                if binding is not None:
                    binding['state'] = 'workspace_lost'
                    binding['updated_at'] = time.time()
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
                raise SandboxBoundaryError(
                    409,
                    'sandbox-workspace-lost',
                    f'workspace {workspace_id} was lost after binding; explicit reset required',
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
        if not binding:
            sbx_store = self._get_sandbox_state_store(create=False)
            persisted = sbx_store.get_binding(tenant_id=tenant_id, session_id=session_id) if sbx_store is not None else None
            if persisted is not None and persisted['state'] != 'revoked':
                binding = dict(persisted)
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
                if ref.canonical_ref not in enabled_profiles:
                    enabled_profiles.append(ref.canonical_ref)
        ws_ref = resolve_capability_ref('workspace').canonical_ref
        if attached and ws_ref not in enabled_profiles:
            enabled_profiles.insert(0, ws_ref)
        binding_state = str(binding.get('state') or '')
        if binding_state == 'workspace_lost':
            ws_state = 'workspace_lost'
        elif attached:
            ws_state = 'attached'
        else:
            ws_state = 'unallocated'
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
            'available_profile_catalog': sorted(SANDBOX_CAPABILITY_CATALOG.keys()),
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

    def _verify_connection_execution_admission(self, conn: Mapping[str, Any]) -> None:
        if conn['state'] != 'active':
            raise PermissionError(f'sandbox-connection-not-active:{conn["state"]}')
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
    ) -> Optional[Dict[str, Any]]:
        store = self._get_sandbox_state_store(create=False)
        if store is None:
            if requested_connection_id:
                raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{requested_connection_id}')
            return None
        if requested_connection_id:
            conn = store.get_connection(tenant_id=tenant_id, connection_id=requested_connection_id)
            if conn is None:
                raise ControlPlaneNotFoundError(f'sandbox-connection-not-found:{requested_connection_id}')
            if for_execution:
                self._verify_connection_execution_admission(conn)
            return conn
        binding = store.get_binding(tenant_id=tenant_id, session_id=session_id)
        if binding is not None and binding['state'] != 'revoked':
            conn = store.get_connection(tenant_id=tenant_id, connection_id=binding['connection_id'])
            if conn is not None and conn['adapter_kind'] in ('shell_echo_provider', 'neutral_http'):
                if for_execution:
                    # P0-3 & P1-06: Bound session must NEVER execute on a disabled/reconfigured/unadmitted connection!
                    if conn['state'] != 'active':
                        raise PermissionError(f'sandbox-connection-not-active:{conn["state"]}')
                    conn_cfg_rev = int(conn.get('config_revision', conn['version']))
                    if int(binding['connection_revision']) != conn_cfg_rev:
                        raise PermissionError('sandbox-connection-revision-changed-rebind-required')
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
                    # P1-06: Default/active fallback MUST enforce real persisted admission just like explicit selection!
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
        ctk_ev = self._verified_sandbox_ctk_evidence.get((t_tenant, cid, cfg_rev))
        if ctk_ev is None and store is not None and hasattr(store, 'get_ctk_evidence'):
            ctk_ev = store.get_ctk_evidence(tenant_id=t_tenant, connection_id=cid, config_version=cfg_rev)
        if ctk_ev is None or ctk_ev.get('endpoint_fencing_proven') is not True:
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
        try:
            report = verify_sandbox_adapter(adapter)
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
            if report.all_required_passed and report.endpoint_fencing_proven:
                cfg_rev = int(updated.get('config_revision', updated['version']))
                ev_doc = {
                    'verified_at': checked_at,
                    'observed_guarantee_tier': report.observed_guarantee_tier,
                    'endpoint_fencing_proven': True,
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
        ctk_ev = self._verified_sandbox_ctk_evidence.get((t_tenant, cid, cfg_rev))
        if ctk_ev is None and hasattr(store, 'get_ctk_evidence'):
            ctk_ev = store.get_ctk_evidence(tenant_id=t_tenant, connection_id=cid, config_version=cfg_rev)
        has_ctk = bool(ctk_ev is not None and ctk_ev.get('endpoint_fencing_proven') is True)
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
        return {'tenant_id': t_tenant, 'connection': updated, 'maturity': _honest_maturity()}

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
                    raw_mods = host.list_modules(now=now)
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
                tool_entries.append({
                    'id': mod_id,
                    'name': str(mod.get('name') or mod_id),
                    'version': str(mod.get('version') or ''),
                    'description': str(mod.get('description') or ''),
                    'source_kind': 'b08_module',
                    'exposure_channels': ['b08_module', 'mcp_projection'],
                    'state': state_str,
                    'catalog_state': 'dependencies_satisfied' if is_enabled else 'requires_config_or_approval',
                    'risk_tier': str(mod.get('risk_tier') or 'governed'),
                })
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
                pkg_entries.append({
                    'name': name,
                    'version': str(spec.get('version') or ''),
                    'description': str(spec.get('description') or ''),
                    'requires': reqs,
                    'source_kind': 'backend_skill_package_revision',
                    'catalog_state': s_state,
                    'missing_dependencies': missing_deps,
                })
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
        if not self._sandbox_provider.is_configured():
            health = self._sandbox_provider.health()
        else:
            try:
                caps = self._sandbox_provider.list_capabilities()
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
            'tenant_id': _validate_identifier(target_tenant_id, 'tenant_id'),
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
        # P1-9: Check active neutral binding first so Workspace reflects neutral provider status accurately!
        neutral_conn = self._resolve_session_neutral_connection(t_tenant, sid, for_execution=False)
        if neutral_conn is not None:
            sbx_store = self._get_sandbox_state_store(create=False)
            binding = sbx_store.get_binding(tenant_id=t_tenant, session_id=sid) if sbx_store is not None else None
            is_attached = bool(binding is not None and binding['state'] == 'active' and binding['remote_workspace_id'])
            is_lost = bool(binding is not None and binding['state'] == 'workspace_lost')
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'connection_id': neutral_conn['connection_id'],
                'workspace_id': binding['remote_workspace_id'] if binding and binding['remote_workspace_id'] else ws_id,
                'attached': is_attached,
                'workspace_lost': is_lost,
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
                'workspace': None,
                'active_grant_ids': tracked_grants,
                'network_policies': [],
                'default_network_policy_ref': None,
                'sandbox': health,
                'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=False, workspace=None),
                'maturity': _honest_maturity(),
            }
        network_policies = self._safe_list_network_policies()
        default_np = self._default_network_policy_ref()
        try:
            ws = self._sandbox_provider.inspect_workspace(ws_id)
            return {
                'tenant_id': t_tenant,
                'session_id': sid,
                'workspace_id': ws_id,
                'attached': True,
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
                was_bound = self._is_session_sandbox_bound(t_tenant, sid)
                if was_bound:
                    with self._sandbox_grants_lock:
                        b = self._sandbox_bound_sessions.get((t_tenant, sid))
                        if b is not None:
                            b['state'] = 'workspace_lost'
                            b['updated_at'] = time.time()
                return {
                    'tenant_id': t_tenant,
                    'session_id': sid,
                    'workspace_id': ws_id,
                    'attached': False,
                    'workspace_lost': was_bound,
                    'workspace': None,
                    'active_grant_ids': tracked_grants,
                    'network_policies': network_policies,
                    'default_network_policy_ref': default_np,
                    'sandbox': health,
                    'neutral_view': self._build_neutral_sandbox_view(t_tenant, sid, attached=False, workspace=None),
                    'maturity': _honest_maturity(),
                }
            raise

    def _list_enabled_sandbox_capabilities(self) -> List[Dict[str, Any]]:
        if not self._sandbox_provider.is_configured():
            return []
        try:
            caps = self._sandbox_provider.list_capabilities()
        except SandboxBoundaryError:
            return []
        return [c for c in caps if isinstance(c, dict) and c.get('id') and c.get('enabled') is not False]

    def _default_sandbox_capabilities(self) -> List[str]:
        """Start minimal with lightweight `coding`; attach heavier capabilities dynamically on demand."""
        return ['coding']

    def _preferred_exec_capability(self, tenant_id: str = '', session_id: str = '') -> str:
        """Default exec slot is lightweight `coding`; heavier slots (`office`, `full`) attach on demand."""
        return 'coding'

    @staticmethod
    def _require_sandbox_capability_entitlement(
        eff: EffectiveCapabilityPolicy,
        capability: str,
    ) -> None:
        """Fail closed when a tenant/application capability policy disallows the requested slot."""
        if not eff.enforced:
            return
        if capability == 'office' and not eff.allows_sandbox_profile('document_render'):
            raise PermissionError('capability-entitlement-denied:sandbox_profile:document_render')

    def _preferred_office_capability(self, tenant_id: str = '', session_id: str = '') -> str:
        """Select on-demand `office` slot when entitled & enabled, otherwise fail closed to `coding`."""
        if tenant_id and session_id:
            try:
                eff = self._resolve_effective_capability_policy(tenant_id, session_id=session_id)
            except Exception:
                return self._preferred_exec_capability(tenant_id, session_id)
            if eff.enforced and not eff.allows_sandbox_profile('document_render'):
                return self._preferred_exec_capability(tenant_id, session_id)
        caps = self._list_enabled_sandbox_capabilities()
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
            f'[Runtime Clock Context: Authoritative current date and time is '
            f'{now.strftime("%Y-%m-%d")} ({weekday}) {now.strftime("%H:%M")} {tz_label} ({offset_fmt}). '
            f'Always use {year} and this verified date for "today", recency checks, filenames, trading status, '
            f'and reports—never default to outdated training-cutoff years.]'
        )

    def _sandbox_env_cache_state(
        self,
    ) -> Tuple[threading.Lock, OrderedDict[str, Tuple[float, Dict[str, Any]]], Dict[str, int]]:
        lock = getattr(self, '_sandbox_env_cache_lock', None)
        cache = getattr(self, '_sandbox_env_cache', None)
        gens = getattr(self, '_sandbox_env_cache_gen', None)
        if lock is None or cache is None or gens is None:
            lock = threading.Lock()
            cache = OrderedDict()
            gens = {}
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

    def _probe_sandbox_environment_summary(
        self,
        caller_tenant_id: str,
        caller_principal_id: str,
        target_tenant_id: str,
        session_id: str,
        *,
        available_capabilities: Optional[Iterable[str]] = None,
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
        if hasattr(self, '_assert_no_human_control_takeover'):
            try:
                self._assert_no_human_control_takeover(target_tenant_id, session_id)
            except Exception:
                return None
        if available_capabilities is None:
            avail_cap_ids = [str(c.get('id') or '') for c in self._list_enabled_sandbox_capabilities() if c.get('id')]
        else:
            avail_cap_ids = [str(c).strip() for c in available_capabilities if isinstance(c, str) and c.strip()]

        ws_key = derive_sandbox_workspace_id(target_tenant_id, session_id)
        now = time.monotonic()
        lock, cache, gens = self._sandbox_env_cache_state()
        with lock:
            cached = cache.get(ws_key)
            if cached is not None:
                exp, probe_data = cached
                if now < exp and isinstance(probe_data, dict):
                    cache.move_to_end(ws_key)
                    return format_sandbox_environment_summary(
                        probe_data,
                        available_capabilities=avail_cap_ids,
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
        # Parse the last JSON line in case of any shell banner
        last_line = stdout.splitlines()[-1].strip()
        try:
            parsed = json.loads(last_line)
        except ValueError:
            return None
        if not isinstance(parsed, dict) or not isinstance(parsed.get('python'), str):
            return None

        with lock:
            if gens.get(ws_key, 0) == probe_gen:
                cache[ws_key] = (now + _SANDBOX_ENV_CACHE_TTL_SECONDS, parsed)
                cache.move_to_end(ws_key)
                while len(cache) > _SANDBOX_ENV_CACHE_MAX_ENTRIES:
                    cache.popitem(last=False)
        return format_sandbox_environment_summary(
            parsed,
            available_capabilities=avail_cap_ids,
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
        if sandbox_enabled:
            has_neutral_conn = False
            try:
                has_neutral_conn = (
                    self._resolve_session_neutral_connection(
                        target_tenant_id, session_id, for_execution=False
                    )
                    is not None
                )
            except Exception:
                has_neutral_conn = False
            if not has_neutral_conn:
                avail_caps = self._list_enabled_sandbox_capabilities()
                avail_cap_ids = [str(c.get('id') or '') for c in avail_caps if c.get('id')]
                try:
                    eff = self._resolve_effective_capability_policy(target_tenant_id, session_id=session_id)
                except Exception:
                    eff = None
                if eff is None or (eff.enforced and not eff.allows_sandbox_profile('document_render')):
                    avail_cap_ids = [c for c in avail_cap_ids if c != 'office']
            env_summary = self._probe_sandbox_environment_summary(
                caller_tenant_id,
                caller_principal_id,
                target_tenant_id,
                session_id,
                available_capabilities=avail_cap_ids,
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
                other_caps = [c for c in avail_cap_ids if c not in ('coding', 'office', 'full')]
                if other_caps:
                    hint_lines.append(f'  * Additional attachable capabilities: {", ".join(other_caps)}.')
                hint_lines.append(
                    '- Do NOT spend multiple steps probing packages, NEVER `pip install playwright`, and NEVER call `sandbox_read_file` on binary `.png`/`.jpg`/`.pptx` files.'
                )
                parts.append('\n'.join(hint_lines))
        guidance = build_autonomous_execution_guidance(
            sandbox_enabled=sandbox_enabled,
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
        # Do NOT revoke existing persisted binding before validation & remote creation succeed:
        # a failed reset must preserve the previous `workspace_lost`/active binding protection!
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
            t_tenant, sid, requested_connection_id=requested_conn_id
        )
        if neutral_conn is not None:
            raw_np = (payload or {}).get('network_policy_ref')
            np_str = str(raw_np).strip() if isinstance(raw_np, str) else ''
            # P1-03: Intersect connection approved_profiles with effective tenant+app allowlist!
            eff_profiles = [
                p
                for p in (neutral_conn.get('approved_profiles') or ())
                if not eff.enforced or eff.allows_sandbox_profile(p)
            ]
            if eff.enforced and not eff_profiles:
                raise PermissionError('capability-entitlement-denied:sandbox_profiles')
            store = self._get_sandbox_state_store(create=True)
            assert store is not None
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            existing_binding = store.get_binding(tenant_id=t_tenant, session_id=sid)
            if (
                existing_binding is not None
                and existing_binding['state'] == 'active'
                and existing_binding['remote_workspace_id']
                and existing_binding['connection_id'] == neutral_conn['connection_id']
                and not reset_requested
            ):
                ws_info = adapter.inspect_workspace(existing_binding['remote_workspace_id'])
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

            # P1-7: Never silently recreate a `workspace_lost` binding unless caller explicitly passes reset=True!
            if existing_binding is not None and existing_binding['state'] == 'workspace_lost' and not reset_requested:
                raise SandboxBoundaryError(
                    409, 'sandbox-workspace-lost', 'workspace was lost after binding; explicit reset=true required'
                )

            conn_cfg_rev = int(neutral_conn.get('config_revision', neutral_conn['version']))
            need_rebind = existing_binding is not None and (
                reset_requested
                or existing_binding['state'] == 'revoked'
                or existing_binding['connection_id'] != neutral_conn['connection_id']
                or int(existing_binding['connection_revision']) != conn_cfg_rev
            )
            if need_rebind and existing_binding is not None:
                next_fence = int(existing_binding['fencing_token']) + 1
                alloc_key = f'{existing_binding["binding_id"]}:gen:{int(existing_binding["allocation_gen"]) + 1}'
                ws_info = adapter.create_workspace(
                    allocation_id=alloc_key,
                    idempotency_key=alloc_key,
                    fencing_token=next_fence,
                    profiles=eff_profiles,
                    network_policy_ref=np_str or None,
                )
                binding = store.rebind_after_reset(
                    tenant_id=t_tenant,
                    session_id=sid,
                    connection_id=neutral_conn['connection_id'],
                    connection_revision=conn_cfg_rev,
                    adapter_kind=neutral_conn['adapter_kind'],
                    approved_profiles=eff_profiles,
                    network_policy_ref=np_str,
                    guarantee_tier=neutral_conn['guarantee_tier'],
                    endpoint_fencing_proven=neutral_conn['endpoint_fencing_proven'],
                    remote_workspace_id=ws_info['remote_workspace_id'],
                )
                binding = store.update_binding_state(
                    tenant_id=t_tenant,
                    session_id=sid,
                    new_state='active',
                    expected_allocation_gen=binding['allocation_gen'],
                    remote_workspace_id=ws_info['remote_workspace_id'],
                )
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
                binding = store.update_binding_state(
                    tenant_id=t_tenant,
                    session_id=sid,
                    new_state='active',
                    expected_allocation_gen=binding['allocation_gen'],
                    remote_workspace_id=ws_info['remote_workspace_id'],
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
                deduped = ['coding', *deduped]
            caps = deduped or self._default_sandbox_capabilities()
        else:
            raise ValueError('sandbox-invalid-capabilities-list')
        for cap_item in caps:
            self._require_sandbox_capability_entitlement(eff, cap_item)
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
        created = False
        try:
            if np_ref is not None:
                ws = self._sandbox_provider.create_workspace(ws_id, caps, network_policy_ref=np_ref)
            else:
                ws = self._sandbox_provider.create_workspace(ws_id, caps)
            created = True
        except SandboxBoundaryError as exc:
            if exc.status_code == 409:
                ws = self._sandbox_provider.inspect_workspace(ws_id)
                for cap in caps:
                    self._sandbox_provider.ensure_capability(ws_id, cap)
                ws = self._sandbox_provider.inspect_workspace(ws_id)
            else:
                raise
        trusted_np = np_ref if np_ref is not None else self._default_network_policy_ref()
        self._mark_session_sandbox_bound(
            t_tenant, sid, workspace_id=ws_id, network_policy_ref=trusted_np, reset=reset_requested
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

    def ensure_session_sandbox_capability(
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
            require_active_grant=True,
            sandbox_permission='sandbox:use',
        )
        cap = validate_sandbox_capability(capability)
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        self._require_sandbox_capability_entitlement(eff, cap)
        body = payload or {}
        access_mode = validate_sandbox_access_mode(body.get('access_mode')) if body.get('access_mode') is not None else None
        if_match = body.get('if_match')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        try:
            ensured = self._sandbox_provider.ensure_capability(
                ws_id, cap, access_mode=access_mode, if_match=if_match
            )
            self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                self._fail_if_session_sandbox_lost(t_tenant, sid, workspace_id=ws_id)
                init_caps = ['full'] if cap == 'full' else list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                self._sandbox_provider.create_workspace(ws_id, init_caps)
                self._mark_session_sandbox_bound(
                    t_tenant, sid, workspace_id=ws_id, network_policy_ref=self._default_network_policy_ref()
                )
                ensured = self._sandbox_provider.ensure_capability(ws_id, cap, access_mode=access_mode)
            else:
                raise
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
        _validate_generation_guard(if_match, expected_generation)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        detach_kwargs: Dict[str, Any] = {'if_match': if_match}
        if expected_generation is not None:
            detach_kwargs['expected_generation'] = expected_generation
        detached = self._sandbox_provider.detach_capability(ws_id, cap, **detach_kwargs)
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
        if eff.enforced and not eff.allows_sandbox_profile('exec'):
            raise PermissionError('capability-entitlement-denied:sandbox_profile:exec')
        if cap is not None:
            self._require_sandbox_capability_entitlement(eff, cap)
        neutral_conn = self._resolve_session_neutral_connection(
            t_tenant, sid, requested_connection_id=eff.default_sandbox_connection_id
        )
        if neutral_conn is not None:
            if cap == 'office':
                raise SandboxBoundaryError(
                    400,
                    'sandbox-office-capability-unavailable',
                    'neutral sandbox connection does not support composable office slot routing',
                )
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
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            if not isinstance(adapter, NeutralSandboxExecPort):
                raise SandboxBoundaryError(501, 'sandbox-exec-unsupported', 'adapter does not support exec')
            # P0-3: Verify connection has `exec` profile approved!
            if 'veronica.sandbox.exec@1.0.0/exec-v1' not in (neutral_conn.get('approved_profiles') or ()):
                raise PermissionError('sandbox-connection-exec-profile-not-approved')
            # P1-6: Validate & clamp timeout BEFORE creating durable intent (prevents OverflowError / orphaned pending!)
            if timeout_seconds is not None and (isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int)):
                raise ValueError('sandbox-exec-invalid-timeout')
            eff_timeout = max(1, min(int(timeout_seconds) if timeout_seconds is not None else 30, 3600))
            req_digest = compute_exec_request_digest(command=command, cwd=cwd, timeout_seconds=eff_timeout)
            req_ref = str(payload.get('request_ref') or f'exec:{secrets.token_hex(12)}').strip()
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
                # P0-4: Never re-dispatch an unresolved/pending/unknown operation on retry!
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
                    expected_generation=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    command=command,
                    cwd=cwd,
                    timeout_seconds=eff_timeout,
                )
            except (ValueError, OverflowError) as exc:
                # P1-6: Local pre-dispatch validation failure never touched remote -> mark failed so session isn't frozen!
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
            # P0 / P1-5: Preserve `outcome_unknown` (never clear freeze as `failed`!) and `accepted`/`running`!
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
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        eff_cap = self._sync_provider_default_cap(ws_id, t_tenant, sid, cap)
        if_match = payload.get('if_match')
        expected_generation = payload.get('expected_generation')
        _validate_generation_guard(if_match, expected_generation)
        exec_guard_kw: Dict[str, Any] = {'if_match': if_match}
        if expected_generation is not None:
            exec_guard_kw['expected_generation'] = expected_generation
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
                self._fail_if_session_sandbox_lost(t_tenant, sid, workspace_id=ws_id)
                if cap is None:
                    init_caps = self._default_sandbox_capabilities()
                elif cap == 'full':
                    init_caps = ['full']
                else:
                    init_caps = list(dict.fromkeys([*self._default_sandbox_capabilities(), cap]))
                self._sandbox_provider.create_workspace(ws_id, init_caps)
                self._mark_session_sandbox_bound(
                    t_tenant, sid, workspace_id=ws_id, network_policy_ref=self._default_network_policy_ref()
                )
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
        t_tenant, sid = self._require_session_for_sandbox(
            caller_tenant_id,
            caller_principal_id,
            target_tenant_id,
            session_id,
            is_write=True,
            require_active_grant=True,
            sandbox_permission=('sandbox:takeover' if access_mode == 'control' else None),
            required_profile=('takeover' if access_mode == 'control' else None),
        )
        eff = self._resolve_effective_capability_policy(t_tenant, session_id=sid)
        self._require_sandbox_capability_entitlement(eff, cap)
        with self._sandbox_grants_lock:
            owned = self._prune_expired_sandbox_grants_locked((t_tenant, sid))
            if len(owned) >= 32:
                raise ValueError('sandbox-too-many-active-grants')
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)

        def _issue() -> dict:
            try:
                g = self._sandbox_provider.issue_slot_grant(
                    ws_id, cap, access_mode=access_mode, auto_attach=auto_attach
                )
                self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
                return g
            except SandboxBoundaryError as exc:
                if exc.status_code == 404 and auto_attach:
                    self._fail_if_session_sandbox_lost(t_tenant, sid, workspace_id=ws_id)
                    self._sandbox_provider.create_workspace(ws_id, self._default_sandbox_capabilities())
                    self._mark_session_sandbox_bound(
                        t_tenant, sid, workspace_id=ws_id, network_policy_ref=self._default_network_policy_ref()
                    )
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
            # P1-7: Scope cleanup handles strictly to current provider_id + allocation_gen!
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
                cleanup_binding_id=f'cln:{neutral_conn["connection_id"]}',
                authorization_ref=f'destroy:{t_tenant}:{sid}:{binding["allocation_gen"]}',
                resource_handles=handles or [binding['binding_id']],
            )
            ob = store.claim_cleanup_dispatch(obligation_id=ob['obligation_id'])
            adapter = self._build_neutral_adapter_for_connection(t_tenant, neutral_conn)
            try:
                destroy_res = adapter.destroy_workspace(
                    binding['remote_workspace_id'],
                    expected_generation=binding['allocation_gen'],
                    fencing_token=binding['fencing_token'],
                    operation_id=ob['obligation_id'],
                    cleanup_binding_id=ob['cleanup_binding_id'],
                )
                ob = store.mark_cleanup_outcome(
                    obligation_id=ob['obligation_id'],
                    verified_deleted=bool(destroy_res.get('verified_deleted', False)),
                    http_status=destroy_res.get('http_status'),
                    deletion_receipt_id=str(destroy_res.get('deletion_receipt_id') or ''),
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
        if cap is not None:
            self._require_sandbox_capability_entitlement(eff, cap)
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
                self._fail_if_session_sandbox_lost(t_tenant, sid, workspace_id=ws_id)
                self._sandbox_provider.create_workspace(ws_id, self._default_sandbox_capabilities())
                self._mark_session_sandbox_bound(
                    t_tenant, sid, workspace_id=ws_id, network_policy_ref=self._default_network_policy_ref()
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
        norm_path = normalize_sandbox_workspace_path(path)
        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        self._sync_provider_default_cap(ws_id, t_tenant, sid)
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
            sandbox_permission='sandbox:files:write',
            required_profile='files',
        )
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

        ws_id = derive_sandbox_workspace_id(t_tenant, sid)
        self._sync_provider_default_cap(ws_id, t_tenant, sid)
        try:
            written = self._sandbox_provider.write_workspace_file(ws_id, norm_path, content_bytes)
            self._mark_session_sandbox_bound(t_tenant, sid, workspace_id=ws_id)
        except SandboxBoundaryError as exc:
            if exc.status_code == 404:
                self._fail_if_session_sandbox_lost(t_tenant, sid, workspace_id=ws_id)
                self._sandbox_provider.create_workspace(ws_id, self._default_sandbox_capabilities())
                self._mark_session_sandbox_bound(
                    t_tenant, sid, workspace_id=ws_id, network_policy_ref=self._default_network_policy_ref()
                )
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
