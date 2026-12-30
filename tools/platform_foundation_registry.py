"""Machine-checkable Veronica platform extension & capability foundation ledger.

Lives under `tools/` (outside runtime core `src/veronica/`) so CI synchronization
checks and plugin engineering sessions share one honest, verifiable inventory without
expanding the runtime dependency or formal BP05 public extension boundary.

Honesty boundary:
  - Describes internal application-layer extension infrastructure (`application_internal_prototype`).
  - Does NOT constitute BP05 public extension target freeze, formal Contract Gate approval,
    DeploymentQualificationGate approval, or ProductionApproval.
  - Zero third-party dependencies (Python 3.14+ standard library only).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Tuple


LEDGER_FORMAT = 'veronica-platform-foundation-ledger-v1'
VALID_CAPABILITY_STATUSES: FrozenSet[str] = frozenset(('ready', 'partial', 'planned'))
VALID_CAPABILITY_LAYERS: FrozenSet[str] = frozenset(('frontend', 'backend', 'cross_stack'))
VALID_OWNER_SCOPES: FrozenSet[str] = frozenset(('application_internal_prototype',))


@dataclass(frozen=True)
class PlatformCapabilityEntry:
    """Single canonical platform foundation capability record."""

    cap_id: str
    name: str
    status: str
    layer: str
    owner_scope: str
    summary: str
    code_refs: Tuple[str, ...]
    rbac_refs: Tuple[str, ...] = ()
    sandbox_profile_refs: Tuple[str, ...] = ()
    entitlement_refs: Tuple[str, ...] = ()
    verification_refs: Tuple[str, ...] = ()
    deferred_notes: str = ''


PLATFORM_CAPABILITIES: Tuple[PlatformCapabilityEntry, ...] = (
    PlatformCapabilityEntry(
        cap_id='CAP-01',
        name='Official Optional Plugin Packs & Centralized Studio Authorization',
        status='partial',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Build-time allowlisted optional plugin packs (`NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`, default-off, '
            'fail-closed on unknown pack IDs) keeping `corePlugins` domain-neutral and empty `extensions/` stubs intact, '
            'paired with centralized fail-closed UI capability authorization across skills, panels, renderers, and live streams.'
        ),
        code_refs=(
            'apps/web/plugins/packs/selection.ts',
            'apps/web/plugins/packs/catalog.ts',
            'apps/web/lib/workspace/pluginAuthorization.ts',
            'apps/web/studio.config.ts',
            'apps/web/plugins/registry.ts',
        ),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_ui_skills', 'allowed_ui_extensions'),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/plugins-and-workspace.test.ts',
        ),
        deferred_notes=(
            'Code-layer fail-closed session/app/permission gating and build-time isolation are verified; '
            'automated real-browser end-to-end race tests for rapid session switching and mid-flight revoke/re-grant remain follow-up QA.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-02',
        name='Plugin Workspace Host SDK (Read-Only View, Safe Nav/Prefill & Fullscreen /ext)',
        status='partial',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Provides read-only `StudioPluginView`, safe navigation/composer-prefill `StudioPluginActions`, '
            'shared keepAlive/non-keepAlive panel input construction, CSRF-free `sessionSummary` projection, '
            'and `layout: "fullscreen-studio"` `/ext/<slug>` extension pages.'
        ),
        code_refs=(
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/components/workspace/PluginPanelHost.tsx',
            'apps/web/components/workspace/InspectorPanelHost.tsx',
            'apps/web/app/ext/[slug]/ExtensionSlugClient.tsx',
        ),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/plugins-and-workspace.test.ts',
        ),
        deferred_notes=(
            'Writable `host.actions.requestAction()` and cross-route writable Host mutations are deferred '
            'until CAP-03 server-side CAS, idempotency, cancellation, and HITL persistence land.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-03',
        name='Turn Action Protocol & Server-Side Action/HITL Persistence',
        status='planned',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Planned server-side turn action persistence with explicit CAS, idempotency keys, cancellation semantics, '
            'and server-issued HITL approval tokens. Existing BFF `X-Studio-Hitl-Approved: 1` interactive confirmation '
            'gate remains unchanged until upstream endpoints consume and enforce these contracts.'
        ),
        code_refs=(),
        rbac_refs=('agent:turn:execute',),
        deferred_notes=(
            'No generic BFF `If-Match`/`Idempotency-Key` pass-through or writable `requestAction` is claimed or shipped '
            'in the current wave.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-04',
        name='Structured Incremental Document Stream & Generic CoW Op-Log Reducer',
        status='ready',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Domain-neutral incremental NDJSON/JSONL fenced stream parser, six-exit prose projection '
            '(live bubble, history, tool narration, interrupted, settling, copy), structured identity-scoped live artifact store, '
            'centralized right-pane focus arbitration, and generic copy-on-write keyed-entity reducer separating fence closure from commit.'
        ),
        code_refs=(
            'apps/web/lib/workspace/structuredStream.ts',
            'apps/web/lib/workspace/structuredDocumentReducer.ts',
            'apps/web/lib/workspace/liveArtifacts.ts',
            'apps/web/lib/workspace/inspectorArbitration.ts',
        ),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/wechat-live-studio.test.ts',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-05',
        name='Compiler-Scoped Scriptless Preview Frame (Track 2) & Shared Canvas/Export Kit',
        status='ready',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Compiler-output-only scriptless HTML/SVG structural and browser-DOM safety verifier, isolated '
            'zero-capability `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP, shared dual-MIME '
            'clipboard/download helpers, and reusable `LiveCanvasShell` studio chrome.'
        ),
        code_refs=(
            'apps/web/lib/workspace/compilerOutputGuard.ts',
            'apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx',
            'apps/web/components/workspace/LiveCanvasShell.tsx',
            'apps/web/lib/workspace/htmlCompileUtils.ts',
        ),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/wechat-live-studio.test.ts',
        ),
        deferred_notes=(
            'Track 2 strictly validates deterministic compiler-emitted HTML/SVG output and is NOT a general-purpose '
            'untrusted HTML sanitizer. Structural guard and DOMParser validation gates are covered by automated tests; '
            'automated real-browser sandboxed iframe rendering, cross-browser dual-MIME clipboard, and file-download '
            'interaction tests remain follow-up QA.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-06',
        name='Governed Delivery Lifecycle & Provisional Pending-Delivery Reconciliation',
        status='ready',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Strict server-side artifact delivery catalog (`ArtifactDelivery`) with active-branch/version/entry matching '
            'preserved intact, paired with an independent client provisional pending-delivery state machine '
            '(`published_pending -> awaiting_catalog -> confirmed/unavailable -> removed`) for mid-turn visibility.'
        ),
        code_refs=(
            'src/veronica/artifact_delivery.py',
            'apps/web/lib/workspace/artifacts.ts',
            'apps/web/lib/workspace/liveDeliveries.ts',
        ),
        rbac_refs=('agent:turn:execute', 'sandbox:use'),
        sandbox_profile_refs=('files',),
        verification_refs=(
            'apps/web/tests/artifacts.test.ts',
            'apps/web/tests/extension-conformance.test.ts',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-07',
        name='B08 Self-Describing Module Manifest & Cross-Surface Tool Descriptor Consistency',
        status='ready',
        layer='backend',
        owner_scope='application_internal_prototype',
        summary=(
            'Strict bounded JSON manifest validation for optional B08 `description`, `input_schema`, `annotations`, '
            'and `side_effect_level` fields sealed inside `manifest_digest`, consumed uniformly across MCP (`tools/list`), '
            'ordinary Agent tool loops, Session Agent turns, and Streaming Session Agent turns without weakening B08 or RBAC gates.'
        ),
        code_refs=(
            'src/veronica/module_host.py',
            'src/veronica/adapters/mcp_server_boundary.py',
            'src/veronica/tenant_runtime.py',
        ),
        rbac_refs=('module:read', 'module:invoke', 'module:manage', 'module:audit'),
        entitlement_refs=('allowed_module_ids', 'allow_tenant_custom_modules'),
        verification_refs=(
            'tests/integration/test_module_host.py',
            'tests/integration/test_mcp_governed_host.py',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-08',
        name='External Governed Skill Catalog & Publication Lifecycle',
        status='planned',
        layer='backend',
        owner_scope='application_internal_prototype',
        summary=(
            'Built-in five governed delivery skills and tenant prompt skills exist today; loading external filesystem '
            'skill catalogs (`VERONICA_EXTRA_SKILLS_DIR`) is deferred pending dedicated B07/B14 catalog authority, '
            'revision pinning, revocation, and `validate_set` publication verification.'
        ),
        code_refs=(),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_skill_packages', 'allow_tenant_custom_skills'),
        verification_refs=('tests/unit/test_skills.py',),
        deferred_notes=(
            'Built-in skill discovery remains strictly at 5 built-in packages until external catalog governance lands.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-09',
        name='Three-Boundary Dedicated Preview, Native Office Studio & Governed Sharing',
        status='ready',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Three-boundary preview service across 20 formats, Collabora Online Office Studio with deterministic '
            'save/reconnect state machine and lossless pure-Python OOXML fallback patcher, dynamic watermarks, '
            'and audited governed sharing.'
        ),
        code_refs=(
            'src/veronica/preview_service.py',
            'src/veronica/office_ooxml_patch.py',
            'src/veronica/preview_office_facade.py',
            'apps/web/lib/preview/officeSessionState.ts',
        ),
        rbac_refs=('agent:turn:execute', 'sandbox:use'),
        verification_refs=(
            'apps/web/tests/officeSuiteProfessional.test.ts',
            'apps/web/tests/previewSystem.test.ts',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-10',
        name='Composable Multi-Profile Sandbox & Computer/Browser Observation',
        status='partial',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Composable sandbox slots (`coding`, dynamic `office`, `full`, `desktop`), semantic browser/computer '
            'observation and takeover leases, and PostgreSQL computer store; third-party multi-provider coordinator '
            'and pluggable non-Shell-Echo providers remain planned.'
        ),
        code_refs=(
            'src/veronica/sandbox_contract.py',
            'src/veronica/adapters/sandbox_boundary.py',
            'src/veronica/adapters/sandbox_tools.py',
            'src/veronica/adapters/postgres_computer_store.py',
        ),
        rbac_refs=(
            'sandbox:use',
            'sandbox:exec',
            'sandbox:files:write',
            'sandbox:observe',
            'sandbox:takeover',
        ),
        sandbox_profile_refs=('workspace', 'exec', 'files', 'code_interpreter', 'browser', 'observation', 'takeover'),
        entitlement_refs=('sandbox_enabled', 'allowed_sandbox_profiles', 'max_sandbox_connections'),
        verification_refs=(
            'tests/integration/test_sandbox_boundary.py',
            'tests/integration/test_autonomous_sandbox_loop.py',
            'tests/integration/test_computer_replay_and_guard.py',
        ),
        deferred_notes=(
            'Multi-provider Sandbox Execution Coordinator and third-party provider adapters are tracked separately '
            'in `docs/SANDBOX_PROVIDERS.zh-CN.md`.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-11',
        name='Adapter-Originated Stream Mode Observability (`stream_mode`)',
        status='ready',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Propagates real adapter-originated `stream_mode` (`"incremental"`, `"buffered_fallback"`, or `"unknown"`) '
            'across direct streaming, direct sync fallback, and routed internal sync fallback into `turn_start`, '
            '`turn_end`, `agent_end`, and Web Studio view state without guessing from chunk counts.'
        ),
        code_refs=(
            'src/veronica/adapters/llm_provider_boundary.py',
            'src/veronica/agent_stream_orchestrator.py',
            'apps/web/components/workspace/WorkspaceClient.tsx',
        ),
        rbac_refs=('agent:turn:execute',),
        verification_refs=(
            'tests/integration/test_realtime_streaming_and_protocols.py',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-12',
        name='Interactive Visual Overlay & Page Contract Surface',
        status='planned',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Planned visual overlay and structured page contract layer for interactive guidance workflows '
            '(for example Web Coach). Deferred until an active consumer validates the exact runtime contract.'
        ),
        code_refs=(),
        deferred_notes=(
            'Intentionally omitted from this wave to avoid speculative unconsumed UI contracts.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-13',
        name='Zero-Dependency Internal Trace Core & Governed OTLP Export',
        status='partial',
        layer='backend',
        owner_scope='application_internal_prototype',
        summary=(
            'Pure-stdlib internal trace pipeline (`src/veronica/telemetry/`), per-stream isolated ContextVar '
            'execution for non-LIFO SSE interleaving, fail-closed BP03R2 export authorization hooks, strict '
            '`prod_zero_pii` closed-domain projection, governed async OTLP/HTTP JSON exporter over '
            '`PinnedEgressHttpClient`, explicit `standard` / `langfuse_v3` / `langfuse_v4` projectors, and optional self-hosted '
            'Langfuse v4 Compose overlay.'
        ),
        code_refs=(
            'src/veronica/telemetry/model.py',
            'src/veronica/telemetry/context.py',
            'src/veronica/telemetry/policy.py',
            'src/veronica/telemetry/pipeline.py',
            'src/veronica/adapters/otlp_codec.py',
            'src/veronica/adapters/langfuse_projection.py',
            'src/veronica/adapters/otlp_http_sink.py',
        ),
        rbac_refs=('agent:turn:execute',),
        verification_refs=(
            'tests/unit/test_telemetry_otlp.py',
            'tests/integration/test_telemetry_trace_e2e.py',
            'tests/integration/test_langfuse_live_smoke.py',
        ),
        deferred_notes=(
            'Tagged `application_internal_prototype` (unissued CT37 observability contract). Built-in prototype '
            'authorizer is restricted strictly to synthetic/local-dev scopes; production export requires an '
            'authoritative BP03R2 export authorizer, and real Langfuse v4 container ingestion readback remains '
            'gated on executing `tests/integration/test_langfuse_live_smoke.py` against a live Langfuse v4 stack.'
        ),
    ),
)


def capability_map() -> Dict[str, PlatformCapabilityEntry]:
    """Return capabilities indexed by `cap_id`."""
    return {entry.cap_id: entry for entry in PLATFORM_CAPABILITIES}
