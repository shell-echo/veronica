"""Protocol-agnostic declarative HTTP route table and shared tenant dispatcher (P2-02).

Single source of truth shared by:
  1. stdlib HTTP handler (`_make_multitenant_handler` in `veronica.tenant_runtime`),
  2. ASGI adapter (`MultiTenantAsgiAdapter` in `veronica.adapters.http_boundary`),
  3. OpenAPI 3.1.0 contract generator (`build_openapi_schema` in `veronica.openapi_schema`).

Zero external dependencies (Python 3.14+ stdlib only) and zero imports from
`veronica.tenant_runtime` or `veronica.adapters.http_boundary` (strictly acyclic).

Streaming, SSE, Range, binary download, WebSocket, and security-header framing remain
explicitly owned by each transport adapter while all standard JSON tenant routes execute
through the exact same protocol-agnostic dispatcher here.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse

from veronica.uploads import upload_route


@dataclass(frozen=True)
class RouteSpec:
    """Declarative route contract shared across HTTP/ASGI routing and OpenAPI generation."""

    path_template: str
    method: str
    summary: str
    tag: str
    auth_tier: str = 'tenant'  # public | tenant | platform | public_share | office_protocol
    request_body_schema: Optional[str] = None
    request_body_required: bool = True
    response_profile: str = 'tenant_auth'
    require_caller_headers: bool = True
    streaming: bool = False
    delegated_router: Optional[str] = None  # platform | preview | project | public_share | office_protocol | None
    query_params: Tuple[Dict[str, Any], ...] = ()


def _qp(name: str, schema: Dict[str, Any], description: str, *, required: bool = False) -> Dict[str, Any]:
    return {'name': name, 'in': 'query', 'required': required, 'description': description, 'schema': schema}


def _parse_single_optional_query_param(query_str: str, name: str, err_code: str) -> Optional[str]:
    """Parse at most one non-blank query parameter value; fail closed on duplicates or blank values."""
    qs = urlparse.parse_qs(query_str, keep_blank_values=True)
    vals = qs.get(name)
    if vals is None:
        return None
    if len(vals) != 1 or not vals[0].strip():
        raise ValueError(err_code)
    return vals[0].strip()


def _parse_single_int_query_param(
    query_str: str,
    name: str,
    *,
    default: int,
    minimum: int,
    maximum: int,
    err_code: str,
) -> int:
    raw = _parse_single_optional_query_param(query_str, name, err_code)
    if raw is None:
        return default
    try:
        val = int(raw)
    except ValueError as exc:
        raise ValueError(err_code) from exc
    if val < minimum or val > maximum:
        raise ValueError(err_code)
    return val


@dataclass(frozen=True)
class MatchedRoute:
    """Result of matching an incoming `(method, path)` against the declarative route table."""

    spec: RouteSpec
    path_params: Dict[str, str]


@dataclass(frozen=True)
class RouterDispatchResult:
    """Transport-agnostic response returned by `TenantHttpRouter` JSON/binary dispatchers."""

    status_code: int
    payload: Any = None
    extra_headers: Tuple[Tuple[str, str], ...] = ()
    is_empty: bool = False
    raw_body: Optional[bytes] = None
    content_type: Optional[str] = None


def _r(
    path_template: str,
    method: str,
    summary: str,
    tag: str,
    *,
    auth_tier: str = 'tenant',
    request_body_schema: Optional[str] = None,
    request_body_required: bool = True,
    response_profile: Optional[str] = None,
    require_caller_headers: bool = True,
    streaming: bool = False,
    delegated_router: Optional[str] = None,
    query_params: Tuple[Dict[str, Any], ...] = (),
) -> RouteSpec:
    m = method.upper()
    if response_profile is None:
        if auth_tier == 'public':
            response_profile = 'public_200'
        elif auth_tier == 'platform':
            response_profile = 'platform'
        elif auth_tier == 'public_share':
            response_profile = 'public_share'
        elif auth_tier == 'public_handoff':
            response_profile = 'public_handoff'
        elif auth_tier == 'office_protocol':
            response_profile = 'office_protocol'
        else:
            response_profile = 'tenant_auth'
    # Enforce OpenAPI schema invariant: every POST/DELETE operation declares a valid requestBody schema
    if m in ('POST', 'DELETE') and request_body_schema is None:
        request_body_schema = 'EmptyObjectRequest'
        request_body_required = False
    return RouteSpec(
        path_template=path_template,
        method=m,
        summary=summary,
        tag=tag,
        auth_tier=auth_tier,
        request_body_schema=request_body_schema,
        request_body_required=request_body_required,
        response_profile=response_profile,
        require_caller_headers=require_caller_headers,
        streaming=streaming,
        delegated_router=delegated_router,
        query_params=query_params,
    )


# ── Single Declarative Route Table (Core + Tenant + Sandbox + Computer + Projects + Preview + Share + Office + Storage + Platform) ──

TENANT_HTTP_ROUTES: Tuple[RouteSpec, ...] = (
    # ── 1. Public / Health / Observability / UI ──
    _r('/health', 'GET', 'Runtime liveness and honest maturity metadata', 'system', auth_tier='public', response_profile='public_200', require_caller_headers=False),
    _r('/ready', 'GET', 'Runtime readiness probe (returns 503 during drain/close or shared store failure)', 'system', auth_tier='public', response_profile='ready', require_caller_headers=False),
    _r('/openapi.json', 'GET', 'Machine-readable OpenAPI 3.1.0 contract (zero PII)', 'system', auth_tier='public', response_profile='public_200', require_caller_headers=False),
    _r('/ui', 'GET', 'Built-in zero-CDN interactive Veronica Workbench HTML UI', 'system', auth_tier='public', response_profile='ui', require_caller_headers=False),
    _r('/metrics', 'GET', 'Zero-PII operational metrics (JSON or Prometheus text exposition)', 'system', auth_tier='tenant', response_profile='metrics', require_caller_headers=False),

    # ── 2. WorkOrders ──
    _r('/v1/tenants/{tenant_id}/workorders', 'GET', 'List tenant work orders', 'workorders'),
    _r('/v1/tenants/{tenant_id}/workorders/{work_order_id}/run', 'POST', 'Run full governed 8-target work order', 'workorders', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/workorders/{work_order_id}/steps/{step}', 'POST', 'Execute a single work-order lifecycle step', 'workorders', request_body_schema='WorkOrderStepRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/workorders/{work_order_id}/observation', 'GET', 'Inspect work-order observation projection', 'workorders'),
    _r('/v1/tenants/{tenant_id}/workorders/{work_order_id}/audit', 'GET', 'Export tamper-evident per-work-order audit snapshot', 'workorders'),

    # ── 3. Governed Modules (B08) ──
    _r('/v1/tenants/{tenant_id}/modules', 'GET', 'List admitted tenant governed modules', 'modules'),
    _r('/v1/tenants/{tenant_id}/modules/audit', 'GET', 'Export tamper-evident per-tenant module audit snapshot', 'modules'),
    _r('/v1/tenants/{tenant_id}/modules/{module_id}/{action}', 'POST', 'Admit, invoke, deprecate, or revoke a governed module', 'modules', request_body_schema='ModuleActionRequest', request_body_required=False),

    # ── 4. Tenant RBAC & Routing ──
    _r('/v1/tenants/{tenant_id}/rbac/whoami', 'GET', 'Inspect effective caller RBAC roles and permissions for tenant', 'rbac'),
    _r('/v1/tenants/{tenant_id}/routing/catalog', 'GET', 'List tenant-visible routing roles, offerings, and rules catalog', 'routing'),
    _r('/v1/tenants/{tenant_id}/routing/explain', 'POST', 'Pre-flight explain model routing resolution without dispatching LLM', 'routing', request_body_schema='TenantRoutingExplainRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/routing/decisions', 'GET', 'List zero-PII tenant routing decision ledger entries', 'routing'),
    _r('/v1/tenants/{tenant_id}/routing/analytics', 'GET', 'Aggregate zero-PII tenant routing analytics snapshot', 'routing'),

    # ── 5. Tenant Applications & Capability Catalog ──
    _r('/v1/tenants/{tenant_id}/applications', 'GET', 'List tenant application capability profiles', 'capabilities'),
    _r('/v1/tenants/{tenant_id}/applications', 'POST', 'Create or update a tenant application capability profile', 'capabilities', request_body_schema='UpsertApplicationRequest'),
    _r('/v1/tenants/{tenant_id}/applications/{app_id}/state', 'POST', 'Transition tenant application lifecycle state', 'capabilities', request_body_schema='TransitionStateRequest'),
    _r('/v1/tenants/{tenant_id}/capabilities/catalog', 'GET', 'Inspect effective tenant capability catalog', 'capabilities'),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions', 'GET', 'List tenant custom capability definitions', 'capabilities'),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions/{kind}/{resource_id}', 'GET', 'Get tenant capability definition detail and revisions', 'capabilities'),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions/{kind}/{resource_id}/draft', 'POST', 'Save tenant capability definition draft revision', 'capabilities', request_body_schema='CapabilityDraftRequest'),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions/{kind}/{resource_id}/publish', 'POST', 'Publish tenant capability definition revision', 'capabilities', request_body_schema='CapabilityLifecycleRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions/{kind}/{resource_id}/disable', 'POST', 'Disable published tenant capability definition', 'capabilities', request_body_schema='CapabilityLifecycleRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/capabilities/definitions/{kind}/{resource_id}/archive', 'POST', 'Archive tenant capability definition', 'capabilities', request_body_schema='CapabilityLifecycleRequest', request_body_required=False),

    # ── 6. Governed Agent Grants, Turns, Sessions, Context, Plan, Uploads, Artifacts ──
    _r('/v1/tenants/{tenant_id}/agent/grants', 'GET', 'List caller agent grants', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/grants', 'POST', 'Issue a BP03 agent grant', 'agent', request_body_schema='IssueAgentGrantRequest'),
    _r('/v1/tenants/{tenant_id}/agent/grants/{grant_id}/revoke', 'POST', 'Revoke an agent grant and cascade-revoke dependent leases', 'agent', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/turns', 'POST', 'Execute a single governed agent LLM turn', 'agent', request_body_schema='AgentTurnRequest'),
    _r('/v1/tenants/{tenant_id}/agent/tool-turns', 'POST', 'Execute a governed multi-step agent tool-calling loop', 'agent', request_body_schema='AgentToolTurnRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions', 'GET', 'List caller agent sessions', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/sessions', 'POST', 'Create an agent session bound to a grant', 'agent', request_body_schema='CreateAgentSessionRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}', 'GET', 'Get agent session detail and history', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}', 'DELETE', 'Erase agent session (BP03R2 tombstone + cascade teardown)', 'agent', request_body_schema='DeleteAgentSessionRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns', 'POST', 'Execute an agent session turn (JSON or SSE when stream=true)', 'agent', request_body_schema='AgentSessionTurnRequest', response_profile='tenant_stream'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns/stream', 'POST', 'Stream an agent session turn over Server-Sent Events (SSE)', 'agent', request_body_schema='AgentSessionTurnRequest', response_profile='tenant_stream', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/tree', 'GET', 'Inspect branching session entry tree', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/branch', 'POST', 'Create or switch session branch head with CAS', 'agent', request_body_schema='BranchAgentSessionRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/plan', 'GET', 'Inspect structured session plan progress projection', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/context', 'GET', 'Inspect session context budget, insights, and checkpoint status', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/context/compact', 'POST', 'Compact session context history and persist checkpoint', 'agent', request_body_schema='ContextCompactRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/context/checkpoint', 'DELETE', 'Clear session context compaction checkpoint', 'agent', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/runs/{run_id}/cancel', 'POST', 'Request cancellation of an in-flight agent run', 'agent', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/audit', 'GET', 'Export tamper-evident per-tenant agent audit snapshot', 'agent'),
    _r(
        '/v1/tenants/{tenant_id}/agent/capabilities/diagnostics',
        'GET',
        'Inspect tenant agent capability readiness, model profiles, and budget preflight',
        'agent',
        query_params=(
            _qp('session_id', {'type': 'string'}, 'Optional session ID for session-scoped capability and grant preflight'),
            _qp('model', {'type': 'string'}, 'Optional target model ID for budget preflight'),
        ),
    ),
    _r(
        '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/runs',
        'GET',
        'List sanitized crash-safe run execution logs for a session',
        'agent',
        query_params=(
            _qp('limit', {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20}, 'Maximum run logs to return'),
        ),
    ),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/runs/{run_id}', 'GET', 'Inspect a single sanitized run execution log for a session', 'agent'),
    _r(
        '/v1/tenants/{tenant_id}/agent/memories',
        'GET',
        'List or search caller isolated principal/project long-term memories',
        'agent',
        query_params=(
            _qp('project_id', {'type': 'string'}, 'Optional active project ID owned by caller'),
            _qp('scope', {'type': 'string', 'enum': ['principal', 'project']}, 'Optional memory scope filter'),
            _qp('category', {'type': 'string', 'enum': ['preference', 'deliverable_standard', 'workspace_fact', 'terminology']}, 'Optional memory category filter'),
            _qp('q', {'type': 'string'}, 'Optional keyword search query'),
            _qp('limit', {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20}, 'Maximum memories to return'),
        ),
    ),
    _r('/v1/tenants/{tenant_id}/agent/memories', 'POST', 'Save an isolated principal/project long-term memory entry', 'agent', request_body_schema='SaveLongTermMemoryRequest'),
    _r('/v1/tenants/{tenant_id}/agent/memories', 'DELETE', 'Clear all personal (principal-scoped) long-term memories for caller without affecting project memories', 'agent', request_body_schema='ErasePrincipalMemoriesRequest', response_profile='tenant_delete'),
    _r(
        '/v1/tenants/{tenant_id}/agent/memories/{scope}/{memory_key}',
        'DELETE',
        'Delete a single caller-owned long-term memory entry',
        'agent',
        request_body_schema='DeleteLongTermMemoryRequest',
        request_body_required=False,
        response_profile='tenant_delete',
        query_params=(
            _qp('project_id', {'type': 'string'}, 'Required when scope is project'),
        ),
    ),
    _r('/v1/tenants/{tenant_id}/agent/memories/drain-erasures', 'POST', 'Drain pending recoverable project memory erasures for tenant (requires module:manage)', 'agent', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/mcp-servers', 'GET', 'List registered governed external MCP servers for tenant (zero secrets)', 'agent'),
    _r('/v1/tenants/{tenant_id}/agent/mcp-servers', 'POST', 'Register a governed HTTPS external MCP server for tenant', 'agent', request_body_schema='RegisterExternalMcpServerRequest'),
    _r('/v1/tenants/{tenant_id}/agent/mcp-servers/{server_id}', 'DELETE', 'Unregister an external MCP server for tenant', 'agent', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),

    # Session Uploads
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads', 'POST', 'Initiate a chunked session file upload', 'uploads', request_body_schema='UploadInitRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads/{upload_id}/chunks', 'POST', 'Upload a base64-encoded file chunk', 'uploads', request_body_schema='UploadChunkRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads/{upload_id}/complete', 'POST', 'Complete and install a chunked session upload', 'uploads', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads/{upload_id}', 'DELETE', 'Abort or delete an uploaded session artifact', 'uploads', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),

    # Artifact Delivery
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts', 'GET', 'List delivered session artifacts', 'artifacts'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/{revision}', 'GET', 'Inspect delivered artifact revision metadata', 'artifacts'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/{revision}/content', 'GET', 'Download delivered artifact revision bytes', 'artifacts', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/{revision}/preview', 'GET', 'Fetch delivered artifact preview payload', 'artifacts', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/{revision}/assets/{asset_id}', 'GET', 'Fetch delivered artifact derived asset bytes', 'artifacts', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip', 'POST', 'Download governed multi-artifact ZIP bundle for active-branch verified revisions', 'artifacts', request_body_schema='ArtifactBundleRequest', response_profile='zip_binary', delegated_router='handoff'),

    # ── 7b. Session Structured Documents & Server-Side Action/HITL Protocol (CAP-03) ──
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents', 'GET', 'List persisted session structured documents', 'session_documents', response_profile='session_document_read', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents/{doc_id}', 'GET', 'Get persisted session structured document by doc_id', 'session_documents', response_profile='session_document_read', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents/{doc_id}', 'PUT', 'Upsert session structured document with optimistic CAS and idempotency', 'session_documents', request_body_schema='SessionDocumentPutRequest', response_profile='session_document_write', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions', 'GET', 'List persisted session actions and approval state', 'session_actions', response_profile='session_action_read', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions', 'POST', 'Create a server-governed session action with idempotency and optional CAS', 'session_actions', request_body_schema='SessionActionCreateRequest', response_profile='session_action_create', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/approval-view', 'GET', 'Inspect redacted minimal approval view for SoD review', 'session_actions', response_profile='session_action_read', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/approve', 'POST', 'Approve awaiting session action and mint one-time approval_token', 'session_actions', request_body_schema='SessionActionDecisionRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/reject', 'POST', 'Reject awaiting session action', 'session_actions', request_body_schema='SessionActionDecisionRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/cancel', 'POST', 'Cancel non-terminal session action and invalidate any minted token', 'session_actions', request_body_schema='SessionActionDecisionRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='session_action'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/consume', 'POST', 'Atomically verify and consume an approved session action', 'session_actions', request_body_schema='SessionActionConsumeRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='session_action'),

    # ── 7c. Isolated External Media Handoff (CAP-14) ──
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs', 'GET', 'List session external media handoffs', 'media_handoff', response_profile='session_action_read', delegated_router='handoff'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs', 'POST', 'Create an isolated external media handoff under outbound governance policy', 'media_handoff', request_body_schema='MediaHandoffCreateRequest', response_profile='handoff_create', delegated_router='handoff'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/revoke', 'POST', 'Revoke an external media handoff and invalidate all issued media caps', 'media_handoff', request_body_schema='SessionActionDecisionRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='handoff'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/confirm', 'POST', 'Record caller self-reported completion of external media handoff', 'media_handoff', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='session_action_mutate', delegated_router='handoff'),
    _r('/v1/public/handoff/{token}', 'GET', 'Fetch redacted public external media handoff metadata (Sig v2 BFF-signed)', 'public_handoff', auth_tier='public_handoff', response_profile='public_handoff_meta', require_caller_headers=False, delegated_router='public_handoff'),
    _r('/v1/public/handoff/{token}/prepare', 'POST', 'Mint short-lived per-slot media caps bounded by parent handoff budget', 'public_handoff', auth_tier='public_handoff', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='public_handoff_meta', require_caller_headers=False, delegated_router='public_handoff'),
    _r('/v1/public/handoff/media/{cap}/{filename}', 'GET', 'Fetch verified PNG/JPEG handoff media with single-range support and CORP cross-origin', 'public_handoff', auth_tier='public_handoff', response_profile='public_handoff_media', require_caller_headers=False, streaming=True, delegated_router='public_handoff'),
    _r('/v1/public/handoff/media/{cap}/{filename}', 'HEAD', 'Probe verified PNG/JPEG handoff media headers without debiting GET fetch count', 'public_handoff', auth_tier='public_handoff', response_profile='public_handoff_head', require_caller_headers=False, streaming=True, delegated_router='public_handoff'),

    # ── 7. OpenAI-Compatible Gateway & MCP Host ──
    _r('/v1/tenants/{tenant_id}/openai/v1/models', 'GET', 'List OpenAI-compatible tenant models', 'openai'),
    _r('/v1/tenants/{tenant_id}/openai/v1/chat/completions', 'POST', 'OpenAI Chat Completions governed endpoint (JSON or SSE)', 'openai', request_body_schema='OpenAiChatCompletionsRequest', response_profile='tenant_stream'),
    _r('/v1/tenants/{tenant_id}/openai/v1/responses', 'POST', 'OpenAI Responses governed endpoint (JSON or SSE)', 'openai', request_body_schema='OpenAiResponsesRequest', response_profile='tenant_stream'),
    _r('/v1/tenants/{tenant_id}/mcp', 'POST', 'Governed MCP JSON-RPC 2.0 endpoint', 'mcp', request_body_schema='McpJsonRpcRequest'),

    # ── 8. Sandbox Connections, Policies, Secrets, Session Sandbox & Files ──
    _r('/v1/tenants/{tenant_id}/sandbox/connections', 'GET', 'List tenant sandbox provider connections', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/sandbox/connections', 'POST', 'Create or update a tenant sandbox provider connection', 'sandbox', request_body_schema='UpsertSandboxConnectionRequest'),
    _r('/v1/tenants/{tenant_id}/sandbox/connections/{connection_id}/probe', 'POST', 'Probe sandbox connection health and CTK readiness', 'sandbox', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/sandbox/connections/{connection_id}/state', 'POST', 'Transition sandbox connection lifecycle state', 'sandbox', request_body_schema='TransitionStateRequest'),
    _r('/v1/tenants/{tenant_id}/sandbox/interaction-policy', 'GET', 'Get tenant or app sandbox interaction policy', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/sandbox/interaction-policy', 'PUT', 'Update tenant or app sandbox interaction policy with CAS', 'sandbox', request_body_schema='SandboxInteractionPolicyRequest'),
    _r('/v1/tenants/{tenant_id}/sandbox/secrets', 'GET', 'List registered logical sandbox secret metadata (no plaintext)', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/sandbox/capabilities', 'GET', 'List tenant sandbox capabilities and provider bindings', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox', 'GET', 'Get session sandbox status and bindings', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox', 'POST', 'Provision or ensure session sandbox workspace', 'sandbox', request_body_schema='EnsureSandboxRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox', 'DELETE', 'Destroy session sandbox workspace', 'sandbox', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/capabilities/{capability_id}/ensure', 'POST', 'Ensure a specific sandbox capability slot for session', 'sandbox', request_body_schema='EnsureSandboxRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/capabilities/{capability_id}', 'DELETE', 'Detach a sandbox capability slot from session', 'sandbox', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/exec', 'POST', 'Execute command or script inside session sandbox', 'sandbox', request_body_schema='SandboxExecRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files', 'GET', 'List files in session sandbox workspace directory', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files', 'POST', 'Write a file inside session sandbox workspace', 'sandbox', request_body_schema='SandboxWriteFileRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files/content', 'GET', 'Read file content from session sandbox workspace', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/grants', 'POST', 'Issue ephemeral sandbox slot access grant', 'sandbox', request_body_schema='SandboxGrantRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/grants/{grant_id}', 'DELETE', 'Revoke a session sandbox slot access grant', 'sandbox', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/operations', 'GET', 'List durable session sandbox operations', 'sandbox'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/operations/{operation_id}/reconcile', 'POST', 'Reconcile an unknown/pending sandbox operation', 'sandbox', request_body_schema='EmptyObjectRequest', request_body_required=False),

    # ── 9. Computer Live Viewer, Control Leases, Timeline & Replay ──
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer', 'GET', 'Get session computer live status, connections, and control lease', 'computer'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/timeline', 'GET', 'List session computer timeline events', 'computer'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/assets/{asset_id}', 'GET', 'Fetch session computer captured frame asset bytes', 'computer', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/replay', 'GET', 'Get session computer replay manifest and recordings', 'computer'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/recordings/{recording_id}/video', 'GET', 'Stream session computer recording video (HTTP Range)', 'computer', response_profile='preview_stream', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/recordings/{recording_id}/video', 'HEAD', 'Probe session computer recording video headers and byte length', 'computer', response_profile='preview_stream', streaming=True),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/frame', 'POST', 'Capture a live frame from session computer surface', 'computer', request_body_schema='ComputerFrameRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/connections', 'POST', 'Issue a live computer viewer connection lease', 'computer', request_body_schema='ComputerConnectionRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/connections/{connection_id}/mode', 'POST', 'Switch computer connection mode (view/control) with takeover fencing', 'computer', request_body_schema='ComputerConnectionModeRequest'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/connections/{connection_id}', 'DELETE', 'Revoke a live computer viewer connection', 'computer', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/control', 'POST', 'Acquire exclusive human control lease on session computer', 'computer', request_body_schema='ComputerControlRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/control/{lease_id}/renew', 'POST', 'Renew an active human control lease (requires active agent grant)', 'computer', request_body_schema='EmptyObjectRequest', request_body_required=False),
    _r('/v1/tenants/{tenant_id}/agent/sessions/{session_id}/computer/control/{lease_id}', 'DELETE', 'Release a human control lease on session computer', 'computer', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete'),

    # ── 10. Projects ──
    _r('/v1/tenants/{tenant_id}/projects', 'GET', 'List tenant projects', 'projects', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects', 'POST', 'Create a tenant project', 'projects', request_body_schema='ProjectCreateRequest', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects/{project_id}', 'GET', 'Get tenant project detail', 'projects', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects/{project_id}', 'PATCH', 'Update tenant project metadata with CAS', 'projects', request_body_schema='ProjectPatchRequest', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects/{project_id}', 'DELETE', 'Delete or archive a tenant project', 'projects', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects/{project_id}/sessions', 'POST', 'Attach a session to project', 'projects', request_body_schema='ProjectSessionLinkRequest', delegated_router='project'),
    _r('/v1/tenants/{tenant_id}/projects/{project_id}/sessions/{session_id}', 'DELETE', 'Detach a session from project', 'projects', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete', delegated_router='project'),

    # ── 11. Unified Preview, Annotations, Office Editing & Erasure ──
    _r('/v1/tenants/{tenant_id}/preview/policy', 'GET', 'Get effective tenant/app preview & editing governance policy', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/policy', 'PUT', 'Update tenant/app preview & editing governance policy', 'preview', request_body_schema='PreviewPolicyRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/audit', 'GET', 'List tenant preview and editing audit events', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/reconciliations', 'GET', 'List pending preview edit idempotency reconciliations', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/reconciliations/{idempotency_key}', 'POST', 'Reconcile a pending preview edit idempotency record', 'preview', request_body_schema='PreviewReconcileRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/office-engine/probe', 'POST', 'Probe configured Boundary-4 Office engine availability', 'office', request_body_schema='OfficeEngineProbeRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/resolve', 'POST', 'Resolve governed preview descriptor for any allowed source', 'preview', request_body_schema='PreviewResolveRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}', 'GET', 'Get governed preview descriptor', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/content', 'GET', 'Stream governed preview content with HTTP Range/ETag', 'preview', response_profile='preview_stream', streaming=True, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/content', 'HEAD', 'Probe governed preview content headers and ETag', 'preview', response_profile='preview_stream', streaming=True, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/office-session', 'POST', 'Create Boundary-4 Office engine session (Collabora/ONLYOFFICE/WPS)', 'office', request_body_schema='OfficeSessionRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/office-edit-model', 'GET', 'Extract structured Office OOXML edit model', 'office', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/office-patch', 'POST', 'Apply structured OOXML patch with CAS and idempotency', 'office', request_body_schema='OfficePatchRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/pages/{page_num}', 'GET', 'Fetch rendered PDF/Office page image or text layer', 'preview', streaming=True, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/text-window', 'GET', 'Read UTF-8 aligned bounded text window', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/search', 'POST', 'Search literal text within previewed document', 'preview', request_body_schema='PreviewSearchRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/edit-source', 'GET', 'Fetch editable source text and version baseline', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/edit', 'PUT', 'Apply direct text/source edit with optimistic CAS', 'preview', request_body_schema='PreviewEditRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/save-as', 'POST', 'Save edited text/source as a new copy or revision with optimistic CAS', 'preview', request_body_schema='PreviewEditRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/sheets/{sheet_index}', 'GET', 'Fetch paginated spreadsheet or delimited table rows', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/poster', 'GET', 'Fetch derived media poster image', 'preview', streaming=True, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/presentation-scene', 'GET', 'Fetch governed PPTX presentation scene projection', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations', 'GET', 'List document annotations for preview descriptor', 'annotations', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations', 'POST', 'Create a document annotation', 'annotations', request_body_schema='AnnotationCreateRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations/{annotation_id}', 'PATCH', 'Update a document annotation with CAS', 'annotations', request_body_schema='AnnotationPatchRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/descriptors/{representation_id}/annotations/{annotation_id}', 'DELETE', 'Delete a document annotation', 'annotations', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/jobs/{job_id}', 'GET', 'Get async preview conversion job status', 'preview', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/jobs/{job_id}/cancel', 'POST', 'Cancel an in-flight preview conversion job', 'preview', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/sessions/{session_id}/erase', 'POST', 'Trigger BP03R2 cryptographic erasure for session previews', 'preview', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/erasure/{scope_id}', 'GET', 'Inspect BP03R2 erasure verification status for scope', 'preview', delegated_router='preview'),

    # ── 12. Preview External Shares (Tenant Management) ──
    _r('/v1/tenants/{tenant_id}/preview/shares', 'GET', 'List tenant external share grants', 'shares', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/shares', 'POST', 'Create an external task/artifact share grant', 'shares', request_body_schema='ShareGrantCreateRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/shares/audit-summary', 'GET', 'Aggregate tenant external share audit & anomaly summary', 'shares', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/shares/{share_id}', 'GET', 'Get external share grant summary', 'shares', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/shares/{share_id}/access-logs', 'GET', 'List external share visitor access audit logs', 'shares', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/preview/shares/{share_id}/revoke', 'POST', 'Revoke an external share grant and destroy share key', 'shares', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='preview'),

    # ── 13. Governed External Storage Connections ──
    _r('/v1/tenants/{tenant_id}/storage/connections', 'GET', 'List tenant external object-storage and cloud-fs connections', 'storage', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections', 'POST', 'Create a governed external storage connection', 'storage', request_body_schema='StorageConnectionUpsertRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}', 'GET', 'Get external storage connection detail', 'storage', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}', 'PATCH', 'Update external storage connection configuration with CAS', 'storage', request_body_schema='StorageConnectionUpsertRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}', 'DELETE', 'Archive an external storage connection with CAS', 'storage', request_body_schema='EmptyObjectRequest', request_body_required=False, response_profile='tenant_delete', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}/probe', 'POST', 'Probe external storage connection reachability and credentials', 'storage', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}/transition', 'POST', 'Transition external storage connection lifecycle state', 'storage', request_body_schema='TransitionStateRequest', delegated_router='preview'),
    _r('/v1/tenants/{tenant_id}/storage/connections/{connection_id}/browse', 'GET', 'Browse allowlisted bucket prefix or cloud-fs directory', 'storage', delegated_router='preview'),

    # ── 14. Public External Share Visitor Routes ──
    _r('/v1/public/shares/{token}', 'GET', 'View external share metadata and sanitized transcript/items', 'public_shares', auth_tier='public_share', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/unlock', 'POST', 'Verify passcode to unlock a protected external share', 'public_shares', auth_tier='public_share', request_body_schema='ShareUnlockRequest', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/descriptor', 'GET', 'Get shared item preview descriptor', 'public_shares', auth_tier='public_share', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/content', 'GET', 'Stream shared item content with HTTP Range', 'public_shares', auth_tier='public_share', require_caller_headers=False, streaming=True, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/content', 'HEAD', 'Probe shared item content headers', 'public_shares', auth_tier='public_share', require_caller_headers=False, streaming=True, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/pages/{page_num}', 'GET', 'Fetch shared item rendered page image or filtered text layer', 'public_shares', auth_tier='public_share', require_caller_headers=False, streaming=True, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/text-window', 'GET', 'Read shared item bounded text window', 'public_shares', auth_tier='public_share', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/search', 'POST', 'Search literal text within shared item', 'public_shares', auth_tier='public_share', request_body_schema='PreviewSearchRequest', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/sheets/{sheet_index}', 'GET', 'Fetch shared spreadsheet or delimited table rows', 'public_shares', auth_tier='public_share', require_caller_headers=False, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/poster', 'GET', 'Fetch shared media item poster image', 'public_shares', auth_tier='public_share', require_caller_headers=False, streaming=True, delegated_router='public_share'),
    _r('/v1/public/shares/{token}/items/{item_id}/presentation-scene', 'GET', 'Fetch sanitized shared presentation scene', 'public_shares', auth_tier='public_share', require_caller_headers=False, delegated_router='public_share'),

    # ── 15. Boundary-4 Office Engine Protocol Endpoints (WOPI & ONLYOFFICE) ──
    _r('/v1/office/wopi/files/{file_id}', 'GET', 'MS-WOPI CheckFileInfo endpoint', 'office_protocol', auth_tier='office_protocol', require_caller_headers=False, delegated_router='office_protocol'),
    _r('/v1/office/wopi/files/{file_id}', 'POST', 'MS-WOPI LOCK/UNLOCK/REFRESH_LOCK/PUT_RELATIVE operations', 'office_protocol', auth_tier='office_protocol', request_body_schema='EmptyObjectRequest', request_body_required=False, require_caller_headers=False, delegated_router='office_protocol'),
    _r('/v1/office/wopi/files/{file_id}/contents', 'GET', 'MS-WOPI GetFile binary download endpoint', 'office_protocol', auth_tier='office_protocol', require_caller_headers=False, streaming=True, delegated_router='office_protocol'),
    _r('/v1/office/wopi/files/{file_id}/contents', 'POST', 'MS-WOPI PutFile binary writeback endpoint', 'office_protocol', auth_tier='office_protocol', request_body_schema='EmptyObjectRequest', request_body_required=False, require_caller_headers=False, streaming=True, delegated_router='office_protocol'),
    _r('/v1/office/onlyoffice/files/{file_id}', 'GET', 'ONLYOFFICE Docs source file fetch endpoint', 'office_protocol', auth_tier='office_protocol', require_caller_headers=False, streaming=True, delegated_router='office_protocol'),
    _r('/v1/office/onlyoffice/callback/{file_id}', 'POST', 'ONLYOFFICE Docs JWT-verified save callback endpoint', 'office_protocol', auth_tier='office_protocol', request_body_schema='OnlyOfficeCallbackRequest', require_caller_headers=False, delegated_router='office_protocol'),

    # ── 16. Platform Control Plane Administration ──
    _r('/v1/platform/whoami', 'GET', 'Inspect platform caller identity and permissions', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/health', 'GET', 'Platform control plane health and aggregate counts', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants', 'GET', 'List registered tenants', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants', 'POST', 'Create and register a new tenant', 'platform', auth_tier='platform', request_body_schema='CreateTenantRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}', 'GET', 'Get tenant detail, quota, and lifecycle state', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}', 'PATCH', 'Update tenant metadata or quota with CAS', 'platform', auth_tier='platform', request_body_schema='TenantPatchRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/suspend', 'POST', 'Suspend an active tenant', 'platform', auth_tier='platform', request_body_schema='TenantLifecycleRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/resume', 'POST', 'Resume a suspended tenant (atomic admin anti-lockout verified)', 'platform', auth_tier='platform', request_body_schema='TenantLifecycleRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/archive', 'POST', 'Archive a tenant permanently', 'platform', auth_tier='platform', request_body_schema='TenantLifecycleRequest', delegated_router='platform'),
    _r('/v1/platform/rbac/policy', 'GET', 'Get platform-tier dynamic RBAC policy', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/rbac/policy', 'PUT', 'Update platform-tier dynamic RBAC policy with CAS and anti-lockout', 'platform', auth_tier='platform', request_body_schema='RbacPolicyUpdateRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/rbac/policy', 'GET', 'Get tenant-tier dynamic RBAC policy', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/rbac/policy', 'PUT', 'Update tenant-tier dynamic RBAC policy with atomic platform admin verification', 'platform', auth_tier='platform', request_body_schema='RbacPolicyUpdateRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/capabilities/entitlements', 'GET', 'Get platform-governed tenant capability entitlements', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/capabilities/entitlements', 'PUT', 'Update platform-governed tenant capability entitlements', 'platform', auth_tier='platform', request_body_schema='TenantCapabilityEntitlementRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/budget/reservations', 'GET', 'List tenant BP03R1 budget reservations', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/budget/grants/{grant_id}/freeze', 'POST', 'Freeze or unfreeze a tenant agent grant budget', 'platform', auth_tier='platform', request_body_schema='GrantFreezeRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/budget/reservations/{turn_id}/reconcile', 'POST', 'Reconcile an unresolved budget reservation', 'platform', auth_tier='platform', request_body_schema='BudgetReconcileRequest', delegated_router='platform'),
    _r('/v1/platform/tenants/{tenant_id}/sessions/{session_id}', 'DELETE', 'Platform-initiated BP03R2 session erasure', 'platform', auth_tier='platform', request_body_schema='DeleteAgentSessionRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/audit', 'GET', 'List hash-chained platform control-plane audit events', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/providers', 'GET', 'List configured LLM model providers', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/providers', 'POST', 'Register a new LLM model provider', 'platform', auth_tier='platform', request_body_schema='CreateModelProviderRequest', delegated_router='platform'),
    _r('/v1/platform/providers/{provider_id}', 'GET', 'Get LLM model provider detail', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/providers/{provider_id}', 'PATCH', 'Update LLM model provider with CAS', 'platform', auth_tier='platform', request_body_schema='UpdateModelProviderRequest', delegated_router='platform'),
    _r('/v1/platform/providers/{provider_id}', 'DELETE', 'Delete LLM model provider', 'platform', auth_tier='platform', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/providers/{provider_id}/health', 'POST', 'Probe LLM model provider health via SafeEgressPolicy', 'platform', auth_tier='platform', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/providers/{provider_id}/circuit/reset', 'POST', 'Manually reset LLM provider circuit breaker', 'platform', auth_tier='platform', request_body_schema='ResetProviderCircuitRequest', delegated_router='platform'),
    _r('/v1/platform/model-roles', 'GET', 'List extensible model roles', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/model-roles', 'POST', 'Create an extensible model role', 'platform', auth_tier='platform', request_body_schema='CreateModelRoleRequest', delegated_router='platform'),
    _r('/v1/platform/model-roles/{role_id}', 'GET', 'Get model role detail', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/model-roles/{role_id}', 'PATCH', 'Update model role with CAS', 'platform', auth_tier='platform', request_body_schema='UpdateModelRoleRequest', delegated_router='platform'),
    _r('/v1/platform/model-roles/{role_id}', 'DELETE', 'Delete model role', 'platform', auth_tier='platform', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/model-offerings', 'GET', 'List model offerings', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/model-offerings', 'POST', 'Create a model offering', 'platform', auth_tier='platform', request_body_schema='CreateModelOfferingRequest', delegated_router='platform'),
    _r('/v1/platform/model-offerings/resolve', 'POST', 'Resolve best model offering for role and guardrails', 'platform', auth_tier='platform', request_body_schema='ResolveModelOfferingRequest', delegated_router='platform'),
    _r('/v1/platform/model-offerings/{offering_id}', 'GET', 'Get model offering detail', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/model-offerings/{offering_id}', 'PATCH', 'Update model offering with CAS', 'platform', auth_tier='platform', request_body_schema='UpdateModelOfferingRequest', delegated_router='platform'),
    _r('/v1/platform/model-offerings/{offering_id}', 'DELETE', 'Delete model offering', 'platform', auth_tier='platform', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/routing-rules', 'GET', 'List platform routing rules', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/routing-rules', 'POST', 'Create a platform routing rule', 'platform', auth_tier='platform', request_body_schema='CreateRoutingRuleRequest', delegated_router='platform'),
    _r('/v1/platform/routing-rules/evaluate', 'POST', 'Evaluate platform routing rules for a candidate request', 'platform', auth_tier='platform', request_body_schema='EvaluateRoutingRulesRequest', delegated_router='platform'),
    _r('/v1/platform/routing-rules/{rule_id}', 'GET', 'Get platform routing rule detail', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/routing-rules/{rule_id}', 'PATCH', 'Update platform routing rule with CAS', 'platform', auth_tier='platform', request_body_schema='UpdateRoutingRuleRequest', delegated_router='platform'),
    _r('/v1/platform/routing-rules/{rule_id}', 'DELETE', 'Delete platform routing rule', 'platform', auth_tier='platform', request_body_schema='EmptyObjectRequest', request_body_required=False, delegated_router='platform'),
    _r('/v1/platform/routing-decisions', 'GET', 'List platform-wide zero-PII routing decisions', 'platform', auth_tier='platform', delegated_router='platform'),
    _r('/v1/platform/routing-analytics', 'GET', 'Aggregate platform-wide zero-PII routing analytics', 'platform', auth_tier='platform', delegated_router='platform'),
)


def _compile_template(path_template: str) -> re.Pattern[str]:
    # Compile `{param}` segments into named single-segment capture groups; literal routes sort before param routes.
    parts = path_template.split('/')
    regex_parts: List[str] = []
    for seg in parts:
        if seg.startswith('{') and seg.endswith('}'):
            name = seg[1:-1]
            regex_parts.append(f'(?P<{name}>[^/]+)')
        else:
            regex_parts.append(re.escape(seg))
    return re.compile('^' + '/'.join(regex_parts) + r'\Z')


def _route_specificity_key(spec: RouteSpec) -> Tuple[int, int, str]:
    segs = [s for s in spec.path_template.split('/') if s]
    param_count = sum(1 for s in segs if s.startswith('{') and s.endswith('}'))
    return (param_count, -len(segs), spec.path_template)


class TenantHttpRouter:
    """Protocol-agnostic declarative route matcher and shared tenant JSON dispatcher."""

    def __init__(self, routes: Sequence[RouteSpec] = TENANT_HTTP_ROUTES) -> None:
        self._routes: Tuple[RouteSpec, ...] = tuple(routes)
        ordered = sorted(self._routes, key=_route_specificity_key)
        self._compiled: Tuple[Tuple[RouteSpec, re.Pattern[str]], ...] = tuple(
            (spec, _compile_template(spec.path_template)) for spec in ordered
        )

    @property
    def routes(self) -> Tuple[RouteSpec, ...]:
        return self._routes

    def match(self, method: str, path: str) -> Optional[MatchedRoute]:
        path_only = path.split('?', 1)[0]
        m = method.upper()
        for spec, pattern in self._compiled:
            if spec.method != m:
                continue
            hit = pattern.match(path_only)
            if hit is not None:
                return MatchedRoute(spec=spec, path_params=dict(hit.groupdict()))
        return None

    def allowed_methods_for_path(self, path: str) -> Tuple[str, ...]:
        path_only = path.split('?', 1)[0]
        found: List[str] = []
        for spec, pattern in self._compiled:
            if pattern.match(path_only) is not None and spec.method not in found:
                found.append(spec.method)
        return tuple(sorted(found))

    @staticmethod
    def is_known_tenant_get_route(parts: Sequence[str]) -> bool:
        if len(parts) < 4 or parts[0] != 'v1' or parts[1] != 'tenants':
            return False
        n = len(parts)
        if n == 4 and parts[3] in ('workorders', 'modules', 'applications'):
            return True
        if n == 5 and parts[3] == 'modules' and parts[4] == 'audit':
            return True
        if n == 5 and parts[3] == 'rbac' and parts[4] == 'whoami':
            return True
        if n == 5 and parts[3] == 'agent' and parts[4] in ('grants', 'sessions', 'audit', 'memories', 'mcp-servers'):
            return True
        if n == 6 and parts[3] == 'agent' and parts[4] == 'capabilities' and parts[5] == 'diagnostics':
            return True
        if n == 5 and parts[3] == 'sandbox' and parts[4] in ('connections', 'interaction-policy', 'secrets', 'capabilities'):
            return True
        if n == 5 and parts[3] == 'capabilities' and parts[4] in ('catalog', 'definitions'):
            return True
        if n == 7 and parts[3] == 'capabilities' and parts[4] == 'definitions':
            return True
        if n == 6 and parts[3] == 'openai' and parts[4] == 'v1' and parts[5] == 'models':
            return True
        if n == 5 and parts[3] == 'routing' and parts[4] in ('catalog', 'decisions', 'analytics'):
            return True
        if n == 6 and parts[3] == 'workorders' and parts[5] in ('observation', 'audit'):
            return True
        if n >= 6 and parts[3] == 'agent' and parts[4] == 'sessions':
            if n == 6:
                return True
            if n == 7 and parts[6] in ('tree', 'plan', 'context', 'sandbox', 'computer', 'runs'):
                return True
            if n == 8 and parts[6] == 'runs':
                return True
            if n == 8 and parts[6] == 'sandbox' and parts[7] in ('operations', 'files'):
                return True
            if n == 9 and parts[6] == 'sandbox' and parts[7] == 'files' and parts[8] == 'content':
                return True
            if n == 8 and parts[6] == 'computer' and parts[7] in ('replay', 'timeline'):
                return True
            if n == 9 and parts[6] == 'computer' and parts[7] == 'assets':
                return True
        return False

    @staticmethod
    def is_known_tenant_post_route(parts: Sequence[str]) -> bool:
        if len(parts) < 4 or parts[0] != 'v1' or parts[1] != 'tenants':
            return False
        if upload_route(list(parts)):
            return True
        n = len(parts)
        if n == 4 and parts[3] in ('applications', 'mcp'):
            return True
        if n == 5 and parts[3] == 'agent' and parts[4] in ('grants', 'turns', 'tool-turns', 'sessions', 'memories', 'mcp-servers'):
            return True
        if n == 6 and parts[3] == 'agent' and parts[4] == 'memories' and parts[5] == 'drain-erasures':
            return True
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'connections':
            return True
        if n == 5 and parts[3] == 'routing' and parts[4] == 'explain':
            return True
        if n == 6 and parts[3] == 'workorders' and parts[5] == 'run':
            return True
        if n == 6 and parts[3] == 'modules' and parts[5] in ('admit', 'deprecate', 'invoke', 'revoke'):
            return True
        if n == 6 and parts[3] == 'applications' and parts[5] == 'state':
            return True
        if n == 7 and parts[3] == 'workorders' and parts[5] == 'steps':
            return True
        if n == 7 and parts[3] == 'agent' and parts[4] == 'grants' and parts[6] == 'revoke':
            return True
        if n == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] in ('branch', 'sandbox'):
            return True
        if n == 7 and parts[3] == 'agent' and parts[4] == 'runs' and parts[6] == 'cancel':
            return True
        if n == 7 and parts[3] == 'sandbox' and parts[4] == 'connections' and parts[6] in ('probe', 'state'):
            return True
        if n == 8 and parts[3] == 'capabilities' and parts[4] == 'definitions' and parts[7] in ('draft', 'publish', 'disable', 'archive'):
            return True
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions':
            if parts[6] == 'context' and parts[7] == 'compact':
                return True
            if parts[6] == 'sandbox' and parts[7] in ('exec', 'files', 'grants'):
                return True
            if parts[6] == 'computer' and parts[7] in ('frame', 'connections', 'control'):
                return True
        if n == 10 and parts[3] == 'agent' and parts[4] == 'sessions':
            if parts[6] == 'sandbox' and parts[7] == 'capabilities' and parts[9] == 'ensure':
                return True
            if parts[6] == 'sandbox' and parts[7] == 'operations' and parts[9] == 'reconcile':
                return True
            if parts[6] == 'computer' and parts[7] == 'connections' and parts[9] == 'mode':
                return True
            if parts[6] == 'computer' and parts[7] == 'control' and parts[9] == 'renew':
                return True
        return False

    @staticmethod
    def is_known_tenant_put_route(parts: Sequence[str]) -> bool:
        return (
            len(parts) == 5
            and parts[0] == 'v1'
            and parts[1] == 'tenants'
            and parts[3] == 'sandbox'
            and parts[4] == 'interaction-policy'
        )

    @staticmethod
    def is_known_tenant_delete_route(parts: Sequence[str]) -> bool:
        if len(parts) < 5 or parts[0] != 'v1' or parts[1] != 'tenants':
            return False
        if upload_route(list(parts)) and len(parts) == 8:
            return True
        if parts[3] != 'agent':
            return False
        if len(parts) == 5 and parts[4] == 'memories':
            return True
        if len(parts) == 7 and parts[4] == 'memories' and parts[5] in ('principal', 'project'):
            return True
        if len(parts) == 6 and parts[4] == 'mcp-servers':
            return True
        if parts[4] != 'sessions':
            return False
        if len(parts) == 6:
            return True
        if len(parts) == 7 and parts[6] == 'sandbox':
            return True
        if len(parts) == 8 and parts[6] == 'context' and parts[7] == 'checkpoint':
            return True
        if len(parts) == 9 and parts[6] == 'sandbox' and parts[7] in ('grants', 'capabilities'):
            return True
        if len(parts) == 9 and parts[6] == 'computer' and parts[7] in ('connections', 'control'):
            return True
        return False

    def dispatch_tenant_get(
        self,
        runtime: Any,
        parts: Sequence[str],
        raw_path: str,
        c_tenant: str,
        c_principal: str,
        *,
        metrics: Any = None,
    ) -> Optional[RouterDispatchResult]:
        """Dispatch standard tenant GET routes (returns None for streaming/unmatched routes)."""
        if len(parts) < 4 or parts[0] != 'v1' or parts[1] != 'tenants':
            return None
        tenant_id = parts[2]
        n = len(parts)
        query_str = raw_path.split('?', 1)[1] if '?' in raw_path else ''

        if n == 4 and parts[3] == 'workorders':
            return RouterDispatchResult(200, runtime.list_work_orders(c_tenant, c_principal, tenant_id))
        if n == 4 and parts[3] == 'modules':
            return RouterDispatchResult(200, runtime.list_modules(c_tenant, c_principal, tenant_id))
        if n == 4 and parts[3] == 'applications':
            return RouterDispatchResult(200, runtime.list_tenant_applications(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'modules' and parts[4] == 'audit':
            snap = runtime.get_module_audit_snapshot(c_tenant, c_principal, tenant_id)
            if metrics is not None:
                metrics.record_audit_snapshot()
            return RouterDispatchResult(200, snap)
        if n == 5 and parts[3] == 'rbac' and parts[4] == 'whoami':
            return RouterDispatchResult(200, runtime.rbac_whoami(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'agent' and parts[4] == 'grants':
            return RouterDispatchResult(200, runtime.list_agent_grants(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'agent' and parts[4] == 'sessions':
            return RouterDispatchResult(200, runtime.list_agent_sessions(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'agent' and parts[4] == 'audit':
            snap = runtime.get_agent_audit_snapshot(c_tenant, c_principal, tenant_id)
            if metrics is not None:
                metrics.record_audit_snapshot()
            return RouterDispatchResult(200, snap)
        if n == 6 and parts[3] == 'agent' and parts[4] == 'capabilities' and parts[5] == 'diagnostics':
            q_sid = _parse_single_optional_query_param(query_str, 'session_id', 'diagnostics-invalid-session-id')
            q_model = _parse_single_optional_query_param(query_str, 'model', 'diagnostics-invalid-model')
            return RouterDispatchResult(
                200,
                runtime.get_agent_capability_diagnostics(
                    c_tenant, c_principal, tenant_id, session_id=q_sid, model=q_model
                ),
            )
        if n == 5 and parts[3] == 'agent' and parts[4] == 'memories':
            proj_q = _parse_single_optional_query_param(query_str, 'project_id', 'memory-invalid-project-id')
            scope_q = _parse_single_optional_query_param(query_str, 'scope', 'memory-invalid-scope')
            cat_q = _parse_single_optional_query_param(query_str, 'category', 'memory-invalid-category')
            q_text = _parse_single_optional_query_param(query_str, 'q', 'memory-invalid-query') or ''
            lim_val = _parse_single_int_query_param(
                query_str, 'limit', default=20, minimum=1, maximum=100, err_code='memory-invalid-limit'
            )
            if q_text:
                rows = runtime.search_long_term_memories(
                    c_tenant,
                    c_principal,
                    tenant_id,
                    query=q_text,
                    project_id=proj_q,
                    scope=scope_q,
                    category=cat_q,
                    limit=lim_val,
                )
            else:
                rows = runtime.list_long_term_memories(
                    c_tenant,
                    c_principal,
                    tenant_id,
                    project_id=proj_q,
                    scope=scope_q,
                    category=cat_q,
                    limit=lim_val,
                )
            return RouterDispatchResult(200, {'memories': rows, 'count': len(rows)})
        if n == 5 and parts[3] == 'agent' and parts[4] == 'mcp-servers':
            servers = runtime.list_external_mcp_servers(c_tenant, c_principal, tenant_id)
            return RouterDispatchResult(200, {'servers': servers, 'count': len(servers)})
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'connections':
            return RouterDispatchResult(200, runtime.list_tenant_sandbox_connections(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'interaction-policy':
            qs = urlparse.parse_qs(query_str, keep_blank_values=True)
            app_vals = qs.get('app_id')
            q_app_id = None
            if app_vals is not None:
                if len(app_vals) != 1 or not app_vals[0].strip():
                    raise ValueError('sandbox-interaction-invalid-app-id')
                q_app_id = app_vals[0].strip()
            return RouterDispatchResult(
                200,
                runtime.get_tenant_sandbox_interaction_policy(c_tenant, c_principal, tenant_id, app_id=q_app_id),
            )
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'secrets':
            return RouterDispatchResult(200, runtime.list_tenant_sandbox_secrets(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'capabilities':
            return RouterDispatchResult(200, runtime.list_tenant_sandbox_capabilities(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'capabilities' and parts[4] == 'catalog':
            qs = urlparse.parse_qs(query_str, keep_blank_values=True)
            app_vals = qs.get('app_id')
            app_id_q: Optional[str] = None
            if app_vals is not None:
                if len(app_vals) != 1 or not app_vals[0].strip():
                    raise ValueError('capability-policy-invalid-identifier:app_id')
                app_id_q = app_vals[0]
            return RouterDispatchResult(
                200,
                runtime.get_tenant_capabilities_catalog(c_tenant, c_principal, tenant_id, app_id=app_id_q),
            )
        if n == 5 and parts[3] == 'capabilities' and parts[4] == 'definitions':
            qs = urlparse.parse_qs(query_str, keep_blank_values=True)
            kind_vals = qs.get('kind')
            kind_q: Optional[str] = None
            if kind_vals is not None:
                if len(kind_vals) != 1 or not kind_vals[0].strip():
                    raise ValueError('capability-catalog-invalid-kind')
                kind_q = kind_vals[0].strip()
            inc_raw = (qs.get('include_archived') or ['false'])[0].strip().lower()
            include_archived = inc_raw in ('1', 'true', 'yes')
            return RouterDispatchResult(
                200,
                runtime.list_tenant_capability_definitions(
                    c_tenant, c_principal, tenant_id, kind=kind_q, include_archived=include_archived,
                ),
            )
        if n == 7 and parts[3] == 'capabilities' and parts[4] == 'definitions':
            return RouterDispatchResult(
                200,
                runtime.get_tenant_capability_definition(c_tenant, c_principal, tenant_id, parts[5], parts[6]),
            )
        if n == 6 and parts[3] == 'openai' and parts[4] == 'v1' and parts[5] == 'models':
            return RouterDispatchResult(200, runtime.list_openai_models(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'routing' and parts[4] == 'catalog':
            return RouterDispatchResult(200, runtime.get_tenant_routing_catalog(c_tenant, c_principal, tenant_id))
        if n == 5 and parts[3] == 'routing' and parts[4] == 'decisions':
            qs = urlparse.parse_qs(query_str)
            raw_lim = qs.get('limit', [None])[0]
            lim_val = 50
            if raw_lim is not None:
                try:
                    lim_val = int(raw_lim)
                except ValueError as exc:
                    raise ValueError('control-plane-routing-decision-invalid-limit') from exc
            outcome_f = qs.get('outcome', [None])[0]
            return RouterDispatchResult(
                200,
                runtime.list_tenant_routing_decisions(
                    c_tenant, c_principal, tenant_id, outcome=outcome_f, limit=lim_val,
                ),
            )
        if n == 5 and parts[3] == 'routing' and parts[4] == 'analytics':
            qs = urlparse.parse_qs(query_str)
            raw_wh = qs.get('window_hours', [None])[0]
            wh_val: Optional[int] = None
            if raw_wh is not None:
                try:
                    wh_val = int(raw_wh)
                except ValueError as exc:
                    raise ValueError('control-plane-analytics-invalid-window-hours') from exc
            return RouterDispatchResult(
                200,
                runtime.get_tenant_routing_analytics(c_tenant, c_principal, tenant_id, window_hours=wh_val),
            )
        if n == 6 and parts[3] == 'workorders' and parts[5] == 'observation':
            return RouterDispatchResult(200, runtime.get_observation(c_tenant, c_principal, tenant_id, parts[4]))
        if n == 6 and parts[3] == 'workorders' and parts[5] == 'audit':
            snap = runtime.get_audit_snapshot(c_tenant, c_principal, tenant_id, parts[4])
            if metrics is not None:
                metrics.record_audit_snapshot()
            return RouterDispatchResult(200, snap)

        # Session-scoped GET routes
        if n >= 6 and parts[3] == 'agent' and parts[4] == 'sessions':
            session_id = parts[5]
            if n == 6:
                return RouterDispatchResult(200, runtime.get_agent_session(c_tenant, c_principal, tenant_id, session_id))
            if n == 7 and parts[6] == 'tree':
                return RouterDispatchResult(200, runtime.get_agent_session_tree(c_tenant, c_principal, tenant_id, session_id))
            if n == 7 and parts[6] == 'plan':
                return RouterDispatchResult(200, runtime.get_agent_session_plan(c_tenant, c_principal, tenant_id, session_id))
            if n == 7 and parts[6] == 'context':
                qs = urlparse.parse_qs(query_str)
                q_model = qs.get('model', [''])[0].strip() or None
                return RouterDispatchResult(
                    200,
                    runtime.get_agent_session_context(c_tenant, c_principal, tenant_id, session_id, model=q_model),
                )
            if n == 7 and parts[6] == 'runs':
                lim_val = _parse_single_int_query_param(
                    query_str, 'limit', default=20, minimum=1, maximum=100, err_code='run-log-invalid-limit'
                )
                runs = runtime.list_session_run_logs(
                    c_tenant, c_principal, tenant_id, session_id, limit=lim_val
                )
                return RouterDispatchResult(200, {'runs': runs, 'count': len(runs)})
            if n == 8 and parts[6] == 'runs':
                run_obj = runtime.get_agent_run_log(
                    c_tenant, c_principal, tenant_id, session_id, parts[7]
                )
                if run_obj is None:
                    return RouterDispatchResult(404, {'error': 'agent-run-log-not-found'})
                return RouterDispatchResult(200, run_obj)
            if n == 7 and parts[6] == 'sandbox':
                return RouterDispatchResult(200, runtime.get_session_sandbox(c_tenant, c_principal, tenant_id, session_id))
            if n == 8 and parts[6] == 'sandbox' and parts[7] == 'operations':
                return RouterDispatchResult(
                    200,
                    runtime.list_session_sandbox_operations(c_tenant, c_principal, tenant_id, session_id),
                )
            if n == 8 and parts[6] == 'sandbox' and parts[7] == 'files':
                qs = urlparse.parse_qs(query_str)
                fpath = qs.get('path', ['/mnt/user-data/workspace'])[0]
                return RouterDispatchResult(
                    200,
                    runtime.list_session_sandbox_files(c_tenant, c_principal, tenant_id, session_id, path=fpath),
                )
            if n == 9 and parts[6] == 'sandbox' and parts[7] == 'files' and parts[8] == 'content':
                qs = urlparse.parse_qs(query_str)
                fpath = qs.get('path', [''])[0]
                return RouterDispatchResult(
                    200,
                    runtime.read_session_sandbox_file(c_tenant, c_principal, tenant_id, session_id, path=fpath),
                )
            if n == 7 and parts[6] == 'computer':
                return RouterDispatchResult(200, runtime.get_session_computer(c_tenant, c_principal, tenant_id, session_id))
            if n == 8 and parts[6] == 'computer' and parts[7] == 'replay':
                return RouterDispatchResult(200, runtime.get_session_computer_replay(c_tenant, c_principal, tenant_id, session_id))
            if n == 8 and parts[6] == 'computer' and parts[7] == 'timeline':
                qs = urlparse.parse_qs(query_str)
                try:
                    after_seq = int(qs.get('after_seq', ['0'])[0])
                    limit_val = int(qs.get('limit', ['200'])[0])
                except ValueError:
                    return RouterDispatchResult(400, {'error': 'computer-timeline-invalid-query-params'})
                q_text = qs.get('q', [''])[0] or None
                return RouterDispatchResult(
                    200,
                    runtime.list_session_computer_timeline(
                        c_tenant,
                        c_principal,
                        tenant_id,
                        session_id,
                        after_seq=after_seq,
                        limit=limit_val,
                        query=q_text,
                    ),
                )
            if n == 9 and parts[6] == 'computer' and parts[7] == 'assets':
                raw_img, ct, meta = runtime.read_session_computer_asset(
                    c_tenant, c_principal, tenant_id, session_id, parts[8],
                )
                return RouterDispatchResult(
                    200,
                    raw_body=raw_img,
                    content_type=ct,
                    extra_headers=(
                        ('cache-control', 'no-store, private'),
                        ('x-content-type-options', 'nosniff'),
                        ('x-veronica-asset-sha256', str(meta.get('sha256') or '')),
                    ),
                )
        return None

    def dispatch_tenant_post(
        self,
        runtime: Any,
        parts: Sequence[str],
        c_tenant: str,
        c_principal: str,
        payload: Dict[str, Any],
        raw_body_len: int,
        raw_headers: Any,
        *,
        metrics: Any = None,
        signature_verifier_configured: bool = False,
    ) -> Optional[RouterDispatchResult]:
        """Dispatch non-streaming tenant POST routes (returns None for streaming SSE or unmatched routes)."""
        if len(parts) < 4 or parts[0] != 'v1' or parts[1] != 'tenants':
            return None
        tenant_id = parts[2]
        n = len(parts)

        if upload_route(list(parts)):
            if not signature_verifier_configured:
                return RouterDispatchResult(401, {'error': 'upload-signature-required'})
            if raw_body_len >= 65536:
                return RouterDispatchResult(413, {'error': 'request-body-too-large'})
            return RouterDispatchResult(200, runtime.session_upload(c_tenant, c_principal, list(parts), payload))

        if n == 6 and parts[3] == 'workorders' and parts[5] == 'run':
            res = runtime.run_work_order(c_tenant, c_principal, tenant_id, parts[4])
            if metrics is not None:
                metrics.record_work_order_run()
            return RouterDispatchResult(200, res)
        if n == 7 and parts[3] == 'workorders' and parts[5] == 'steps':
            raw_ct = payload.get('cross_tenant', False)
            raw_unk = payload.get('attempt_reuse_while_unknown', False)
            if type(raw_ct) is not bool or type(raw_unk) is not bool:
                return RouterDispatchResult(400, {'error': 'invalid-boolean-flag'})
            return RouterDispatchResult(
                200,
                runtime.execute_step(
                    c_tenant,
                    c_principal,
                    tenant_id,
                    parts[4],
                    parts[6],
                    cross_tenant=raw_ct,
                    attempt_reuse_while_unknown=raw_unk,
                ),
            )
        if n == 6 and parts[3] == 'modules' and parts[5] in ('admit', 'deprecate', 'invoke', 'revoke'):
            action = parts[5]
            if action == 'admit':
                res = runtime.admit_module(c_tenant, c_principal, tenant_id, parts[4])
            elif action == 'deprecate':
                res = runtime.deprecate_module(c_tenant, c_principal, tenant_id, parts[4])
            elif action == 'invoke':
                res = runtime.invoke_module(c_tenant, c_principal, tenant_id, parts[4], payload)
                if metrics is not None:
                    metrics.record_module_invocation()
            else:
                res = runtime.revoke_module(c_tenant, c_principal, tenant_id, parts[4])
            return RouterDispatchResult(200, res)
        if n == 5 and parts[3] == 'agent' and parts[4] == 'grants':
            return RouterDispatchResult(200, runtime.issue_agent_grant(c_tenant, c_principal, tenant_id, payload))
        if n == 7 and parts[3] == 'agent' and parts[4] == 'grants' and parts[6] == 'revoke':
            return RouterDispatchResult(200, runtime.revoke_agent_grant(c_tenant, c_principal, tenant_id, parts[5]))
        if n == 5 and parts[3] == 'agent' and parts[4] == 'turns':
            res = runtime.execute_agent_turn(c_tenant, c_principal, tenant_id, payload)
            if metrics is not None:
                metrics.record_agent_turn()
            return RouterDispatchResult(200, res)
        if n == 5 and parts[3] == 'agent' and parts[4] == 'tool-turns':
            res = runtime.execute_agent_tool_loop(c_tenant, c_principal, tenant_id, payload)
            if metrics is not None:
                for _ in range(int(res.get('step_count', 1))):
                    metrics.record_agent_turn()
                for _ in range(len(res.get('tool_invocations', ()))):
                    metrics.record_module_invocation()
            return RouterDispatchResult(200, res)
        if n == 5 and parts[3] == 'agent' and parts[4] == 'sessions':
            return RouterDispatchResult(200, runtime.create_agent_session(c_tenant, c_principal, tenant_id, payload))
        if n == 5 and parts[3] == 'agent' and parts[4] == 'memories':
            raw_pid = payload.get('project_id', '')
            if raw_pid is None:
                raw_pid = ''
            if not isinstance(raw_pid, str):
                raise ValueError('memory-invalid-project-id')
            saved = runtime.save_long_term_memory(
                c_tenant,
                c_principal,
                tenant_id,
                scope=payload.get('scope', ''),
                memory_key=payload.get('memory_key', ''),
                category=payload.get('category', ''),
                value=payload.get('value', ''),
                project_id=raw_pid.strip(),
                tags=payload.get('tags'),
            )
            return RouterDispatchResult(200, {'ok': True, 'memory': saved})
        if n == 6 and parts[3] == 'agent' and parts[4] == 'memories' and parts[5] == 'drain-erasures':
            return RouterDispatchResult(
                200,
                runtime.drain_pending_memory_erasures(c_tenant, c_principal, tenant_id),
            )
        if n == 5 and parts[3] == 'agent' and parts[4] == 'mcp-servers':
            summary = runtime.register_external_mcp_server_from_payload(
                c_tenant, c_principal, tenant_id, payload
            )
            return RouterDispatchResult(200, {'ok': True, 'server': summary})
        if n == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'branch':
            return RouterDispatchResult(200, runtime.branch_agent_session(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 7 and parts[3] == 'agent' and parts[4] == 'runs' and parts[6] == 'cancel':
            return RouterDispatchResult(200, runtime.cancel_agent_run(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 7 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox':
            return RouterDispatchResult(200, runtime.ensure_session_sandbox(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 10 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox' and parts[7] == 'capabilities' and parts[9] == 'ensure':
            return RouterDispatchResult(
                200,
                runtime.ensure_session_sandbox_capability(c_tenant, c_principal, tenant_id, parts[5], parts[8], payload),
            )
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'context' and parts[7] == 'compact':
            return RouterDispatchResult(
                200,
                runtime.compact_agent_session_context(c_tenant, c_principal, tenant_id, parts[5], payload),
            )
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox' and parts[7] == 'exec':
            return RouterDispatchResult(200, runtime.exec_session_sandbox(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox' and parts[7] == 'files':
            return RouterDispatchResult(200, runtime.write_session_sandbox_file(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'computer' and parts[7] == 'frame':
            return RouterDispatchResult(200, runtime.capture_session_computer_frame(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 10 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'computer' and parts[7] == 'connections' and parts[9] == 'mode':
            return RouterDispatchResult(
                200,
                runtime.update_session_computer_connection_mode(c_tenant, c_principal, tenant_id, parts[5], parts[8], payload),
            )
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'computer' and parts[7] == 'connections':
            return RouterDispatchResult(
                200,
                runtime.issue_session_computer_connection(c_tenant, c_principal, tenant_id, parts[5], payload),
            )
        if n == 10 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'computer' and parts[7] == 'control' and parts[9] == 'renew':
            return RouterDispatchResult(
                200,
                runtime.renew_session_computer_control(c_tenant, c_principal, tenant_id, parts[5], parts[8], payload),
            )
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'computer' and parts[7] == 'control':
            return RouterDispatchResult(
                200,
                runtime.acquire_session_computer_control(c_tenant, c_principal, tenant_id, parts[5], payload),
            )
        if n == 4 and parts[3] == 'applications':
            return RouterDispatchResult(200, runtime.upsert_tenant_application(c_tenant, c_principal, tenant_id, payload))
        if n == 6 and parts[3] == 'applications' and parts[5] == 'state':
            return RouterDispatchResult(
                200,
                runtime.transition_tenant_application_state(c_tenant, c_principal, tenant_id, parts[4], payload),
            )
        if n == 8 and parts[3] == 'capabilities' and parts[4] == 'definitions' and parts[7] in ('draft', 'publish', 'disable', 'archive'):
            action = parts[7]
            if action == 'draft':
                res = runtime.save_tenant_capability_draft(c_tenant, c_principal, tenant_id, parts[5], parts[6], payload)
            elif action == 'publish':
                res = runtime.publish_tenant_capability_revision(c_tenant, c_principal, tenant_id, parts[5], parts[6], payload)
            elif action == 'disable':
                res = runtime.disable_tenant_capability(c_tenant, c_principal, tenant_id, parts[5], parts[6], payload)
            else:
                res = runtime.archive_tenant_capability(c_tenant, c_principal, tenant_id, parts[5], parts[6], payload)
            return RouterDispatchResult(200, res)
        if n == 5 and parts[3] == 'sandbox' and parts[4] == 'connections':
            return RouterDispatchResult(200, runtime.upsert_tenant_sandbox_connection(c_tenant, c_principal, tenant_id, payload))
        if n == 7 and parts[3] == 'sandbox' and parts[4] == 'connections' and parts[6] == 'probe':
            return RouterDispatchResult(200, runtime.probe_tenant_sandbox_connection(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 7 and parts[3] == 'sandbox' and parts[4] == 'connections' and parts[6] == 'state':
            return RouterDispatchResult(
                200,
                runtime.transition_tenant_sandbox_connection_state(c_tenant, c_principal, tenant_id, parts[5], payload),
            )
        if n == 10 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox' and parts[7] == 'operations' and parts[9] == 'reconcile':
            return RouterDispatchResult(
                200,
                runtime.reconcile_session_sandbox_operation(c_tenant, c_principal, tenant_id, parts[5], parts[8], payload),
            )
        if n == 8 and parts[3] == 'agent' and parts[4] == 'sessions' and parts[6] == 'sandbox' and parts[7] == 'grants':
            return RouterDispatchResult(200, runtime.issue_session_sandbox_grant(c_tenant, c_principal, tenant_id, parts[5], payload))
        if n == 5 and parts[3] == 'routing' and parts[4] == 'explain':
            return RouterDispatchResult(200, runtime.explain_tenant_routing(c_tenant, c_principal, tenant_id, payload))
        if n == 4 and parts[3] == 'mcp':
            mcp_resp, reply_ver = runtime.resolve_mcp_http_request(
                c_tenant, c_principal, tenant_id, payload, headers=raw_headers,
            )
            mcp_hdrs = (('mcp-protocol-version', reply_ver),)
            if mcp_resp is None:
                return RouterDispatchResult(202, is_empty=True, extra_headers=mcp_hdrs)
            if (
                isinstance(payload, dict)
                and payload.get('method') == 'tools/call'
                and isinstance(mcp_resp.get('result'), dict)
                and mcp_resp['result'].get('isError') is False
                and metrics is not None
            ):
                metrics.record_module_invocation()
            return RouterDispatchResult(200, mcp_resp, extra_headers=mcp_hdrs)
        return None

    def dispatch_tenant_put(
        self,
        runtime: Any,
        parts: Sequence[str],
        raw_path: str,
        c_tenant: str,
        c_principal: str,
        payload: Dict[str, Any],
    ) -> Optional[RouterDispatchResult]:
        if not self.is_known_tenant_put_route(parts):
            return None
        query_str = raw_path.split('?', 1)[1] if '?' in raw_path else ''
        qs = urlparse.parse_qs(query_str, keep_blank_values=True)
        app_vals = qs.get('app_id')
        q_app_id = None
        if app_vals is not None:
            if len(app_vals) != 1 or not app_vals[0].strip():
                raise ValueError('sandbox-interaction-invalid-app-id')
            q_app_id = app_vals[0].strip()
        res = runtime.put_tenant_sandbox_interaction_policy(
            c_tenant, c_principal, parts[2], payload, query_app_id=q_app_id,
        )
        return RouterDispatchResult(200, res)

    def dispatch_tenant_delete(
        self,
        runtime: Any,
        parts: Sequence[str],
        c_tenant: str,
        c_principal: str,
        payload: Optional[Dict[str, Any]],
        *,
        raw_path: str = '',
        signature_verifier_configured: bool = False,
    ) -> Optional[RouterDispatchResult]:
        if not self.is_known_tenant_delete_route(parts):
            return None
        tenant_id = parts[2]
        n = len(parts)
        if upload_route(list(parts)):
            if not signature_verifier_configured:
                return RouterDispatchResult(401, {'error': 'upload-signature-required'})
            return RouterDispatchResult(
                200,
                runtime.session_upload(c_tenant, c_principal, list(parts), payload or {}, delete=True),
            )
        if n == 5 and parts[3] == 'agent' and parts[4] == 'memories':
            if not isinstance(payload, dict) or payload.get('confirm_erase_all') is not True:
                return RouterDispatchResult(400, {'error': 'memory-erase-confirmation-required'})
            cleared_n = runtime.clear_personal_long_term_memories(c_tenant, c_principal, tenant_id)
            return RouterDispatchResult(200, {'ok': True, 'erased_count': cleared_n, 'scope': 'principal'})
        if n == 7 and parts[3] == 'agent' and parts[4] == 'memories':
            scope = parts[5]
            mem_key = urlparse.unquote(parts[6])
            query_str = raw_path.split('?', 1)[1] if '?' in raw_path else ''
            proj_q = _parse_single_optional_query_param(query_str, 'project_id', 'memory-invalid-project-id') or ''
            body_pid = ''
            if isinstance(payload, dict) and payload.get('project_id') not in (None, ''):
                if not isinstance(payload.get('project_id'), str):
                    raise ValueError('memory-invalid-project-id')
                body_pid = payload['project_id'].strip()
            if proj_q and body_pid and proj_q != body_pid:
                raise ValueError('memory-ambiguous-project-id')
            eff_pid = proj_q or body_pid
            removed = runtime.delete_long_term_memory(
                c_tenant,
                c_principal,
                tenant_id,
                scope=scope,
                memory_key=mem_key,
                project_id=eff_pid,
            )
            return RouterDispatchResult(200, {'ok': True, 'deleted': bool(removed)})
        if n == 6 and parts[3] == 'agent' and parts[4] == 'mcp-servers':
            srv_id = urlparse.unquote(parts[5])
            removed = runtime.unregister_external_mcp_server(c_tenant, c_principal, tenant_id, srv_id)
            return RouterDispatchResult(200, {'ok': True, 'removed': bool(removed), 'server_id': srv_id})
        session_id = parts[5]
        if n == 6:
            return RouterDispatchResult(200, runtime.delete_agent_session(c_tenant, c_principal, tenant_id, session_id, payload))
        if n == 7 and parts[6] == 'sandbox':
            return RouterDispatchResult(200, runtime.destroy_session_sandbox(c_tenant, c_principal, tenant_id, session_id, payload))
        if n == 8 and parts[6] == 'context' and parts[7] == 'checkpoint':
            return RouterDispatchResult(
                200,
                runtime.clear_agent_session_context_checkpoint(c_tenant, c_principal, tenant_id, session_id, payload),
            )
        if n == 9 and parts[6] == 'sandbox' and parts[7] == 'capabilities':
            return RouterDispatchResult(
                200,
                runtime.detach_session_sandbox_capability(c_tenant, c_principal, tenant_id, session_id, parts[8], payload),
            )
        if n == 9 and parts[6] == 'computer' and parts[7] == 'connections':
            return RouterDispatchResult(
                200,
                runtime.revoke_session_computer_connection(c_tenant, c_principal, tenant_id, session_id, parts[8]),
            )
        if n == 9 and parts[6] == 'computer' and parts[7] == 'control':
            return RouterDispatchResult(
                200,
                runtime.release_session_computer_control(c_tenant, c_principal, tenant_id, session_id, parts[8]),
            )
        return RouterDispatchResult(
            200,
            runtime.revoke_session_sandbox_grant(c_tenant, c_principal, tenant_id, session_id, parts[8]),
        )


DEFAULT_TENANT_HTTP_ROUTER = TenantHttpRouter()

__all__ = (
    'DEFAULT_TENANT_HTTP_ROUTER',
    'MatchedRoute',
    'RouteSpec',
    'RouterDispatchResult',
    'TENANT_HTTP_ROUTES',
    'TenantHttpRouter',
)
