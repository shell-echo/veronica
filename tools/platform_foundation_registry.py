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
            'Build-time allowlisted optional plugin packs (`VITE_VERONICA_PLUGIN_PACKS`, with legacy '
            '`NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback; default-off, fail-closed on unknown pack IDs) '
            'keeping `corePlugins` domain-neutral and empty `extensions/` stubs intact, paired with '
            'pure-JSON `ui-capabilities.manifest.json` (`GET /api/config/ui-capabilities`) decoupling '
            'the Control Plane SPA from customizable Studio builds, centralized fail-closed UI capability '
            'authorization across skills, panels, renderers, and live streams, and the pure-TS developer SDK barrel.'
        ),
        code_refs=(
            'apps/web/plugins/packs/selection.ts',
            'apps/web/plugins/packs/catalog.ts',
            'apps/web/lib/workspace/pluginAuthorization.ts',
            'apps/web/lib/capabilities/uiCapabilityManifest.ts',
            'apps/web/scripts/generate-ui-manifest.mjs',
            'apps/web/sdk/index.ts',
            'apps/web/studio.config.ts',
            'apps/web/plugins/registry.ts',
        ),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_ui_skills', 'allowed_ui_extensions'),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/plugins-and-workspace.test.ts',
            'apps/web/tests/ui-capability-manifest.test.ts',
            'apps/web/tests/spa-architecture.test.ts',
        ),
        deferred_notes=(
            'Code-layer fail-closed session/app/permission gating and build-time isolation are verified; '
            'automated real-browser end-to-end race tests for rapid session switching and mid-flight revoke/re-grant remain follow-up QA.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-02',
        name='Plugin Workspace Host SDK (Scoped View, CAS Workspace, Requester Actions & Fullscreen /ext)',
        status='partial',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Provides read-only `StudioPluginView`, safe navigation/composer-prefill `StudioPluginActions`, '
            'session-scoped staleness-guarded `host.workspace` document CAS methods (`listDocuments`, `getDocument`, `saveDocument`), '
            'requester-only action requests (`listActions`, `requestAction`, `cancelAction` without approval/consume privileges), '
            'shared keepAlive/non-keepAlive panel input construction, CSRF-free `sessionSummary` projection, '
            'fail-closed client RBAC-guarded `layout: "fullscreen-studio"` `/ext/<slug>` pages across the four '
            'independently built Vite 8 SPAs (`spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`), '
            'built-in zero-CDN developer API reference (`components/shared/ApiReferencePanel.tsx`), reusable '
            'structural layout-stability primitives (`components/ui/stability.tsx`), and the copyable `templates/minimal-app/` starter.'
        ),
        code_refs=(
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/components/workspace/PluginPanelHost.tsx',
            'apps/web/components/workspace/InspectorPanelHost.tsx',
            'apps/web/components/extensions/ExtensionSlugClient.tsx',
            'apps/web/vite.tenant-console.config.ts',
            'apps/web/spa/studio/App.tsx',
            'apps/web/spa/tenant-console/index.html',
            'apps/web/spa/tenant-console/main.tsx',
            'apps/web/spa/tenant-console/App.tsx',
            'apps/web/spa/control-plane/App.tsx',
            'apps/web/components/tenant/TenantConsoleClient.tsx',
            'apps/web/components/shared/ApiReferencePanel.tsx',
            'apps/web/components/ui/stability.tsx',
            'apps/web/templates/minimal-app/src/veronicaClient.ts',
        ),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/plugins-and-workspace.test.ts',
            'apps/web/tests/wave2-studio-primitives.test.ts',
            'apps/web/tests/ui-stability.test.ts',
            'apps/web/tests/spa-architecture.test.ts',
        ),
        deferred_notes=(
            'Approval and sensitive execution consumption remain strictly inside trusted Studio host UI and server routes; '
            'real-browser end-to-end tests for concurrent document saves across keepAlive panels remain follow-up QA.'
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-03',
        name='Session Structured Document CAS & Server-Side Turn Action/HITL Protocol',
        status='partial',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Server-side session-scoped structured document persistence with strict JSON validation, monotonic CAS '
            '(`expected_revision` + strong `If-Match`), bounded idempotency replay, and server-governed Action/HITL '
            'state machine (`awaiting_approval | approved -> consumed | execution_failed | rejected | cancelled | expired`) '
            'with one-time SHA-256 `approval_token`, optional RBAC-gated SoD with minimal redacted `approval-view`, '
            'server-enforced `turn.execute` / `handoff.create` approval binding (type, session target, effective tool set, '
            'canonical payload digest), and WAL-checked SQLite BP03R2 erasure barriers.'
        ),
        code_refs=(
            'src/veronica/session_actions.py',
            'src/veronica/adapters/session_action_store.py',
            'src/veronica/session_action_http_router.py',
            'src/veronica/wave2_runtime_mixin.py',
            'apps/web/server/api/tenant/[...path]/route.ts',
            'apps/web/server/api/dev/openapi/route.ts',
            'apps/web/server/standalone/router.ts',
            'apps/web/server/standalone/server.ts',
            'apps/web/server/standalone/cli.ts',
            'apps/web/server/standalone/bffApiCatalog.ts',
            'apps/web/server/standalone/runtimeConfig.ts',
            'apps/web/server/standalone/securityHeaders.ts',
        ),
        rbac_refs=('agent:turn:execute', 'agent:grant:read', 'agent:grant:write'),
        verification_refs=(
            'tests/integration/test_wave2_platform_foundation.py',
            'apps/web/tests/wave2-studio-primitives.test.ts',
            'apps/web/tests/standalone-bff.test.ts',
        ),
        deferred_notes=(
            'Mandatory server-side `action_approval` enforcement on `turn.execute` / `handoff.create` is opt-in via '
            '`VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS` and `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL` while default '
            'Studio UI cutover from BFF `X-Studio-Hitl-Approved: 1` remains follow-up work. PostgreSQL 18 store parity '
            'uses `PostgresRuntimeLoop` and `pg_advisory_xact_lock` (offline fake-pool DDL and lock-order tests verified); '
            'live PostgreSQL 18 multi-replica execution remains pending qualification in a live PostgreSQL environment.'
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
            '(live bubble, history, tool narration, interrupted, settling, copy), bounded line-based internal '
            '`veronica-followup` fence extraction/stripping, structured identity-scoped live artifact store '
            'with anti-flicker flush coalescing and normalized live-to-history handoff, centralized right-pane '
            'focus arbitration, generic copy-on-write keyed-entity reducer with single-pass O(N) lineage scope '
            'keys separating fence closure from commit, unambiguous skill-turn prompt envelope & clean display '
            'parser (`skillPromptDisplay.ts`), and bounded post-generation delivery quality gate & auto-repair '
            'engine (`deliveryAutoRepair.ts`).'
        ),
        code_refs=(
            'apps/web/lib/workspace/structuredStream.ts',
            'apps/web/lib/workspace/structuredDocumentReducer.ts',
            'apps/web/lib/workspace/followups.ts',
            'apps/web/lib/workspace/liveArtifacts.ts',
            'apps/web/lib/workspace/inspectorArbitration.ts',
            'apps/web/lib/workspace/skillPromptDisplay.ts',
            'apps/web/lib/workspace/deliveryAutoRepair.ts',
        ),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/wechat-live-studio.test.ts',
            'apps/web/tests/creative-platform-primitives.test.ts',
            'apps/web/tests/skill-prompt-display.test.ts',
            'apps/web/tests/delivery-auto-repair.test.ts',
            'apps/web/tests/streaming-and-continuation.test.ts',
        ),
    ),
    PlatformCapabilityEntry(
        cap_id='CAP-05',
        name='Compiler-Scoped Scriptless Preview Frame (Track 2) & Shared Canvas/Stage/QR Kit',
        status='ready',
        layer='frontend',
        owner_scope='application_internal_prototype',
        summary=(
            'Compiler-output-only scriptless HTML/SVG structural and browser-DOM safety verifier, isolated '
            'zero-capability `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP, shared dual-MIME '
            'clipboard/binary-download helpers, Unicode/CJK SVG typography engine (`svgTextLayout.ts`), live JSONL '
            'stream projector (`liveJsonlView.ts`), non-relaxable static SVG raster policy (`staticSvgPolicy.ts`), '
            'pure-TS PKZIP Store archive builder (`storeZip.ts`), browser SVG-to-PNG rasterizer '
            '(`svgRasterize.browser.ts`), reusable `LiveCanvasShell`, `LiveCodeStreamPane`, `LiveStudioSplitPane`, '
            '`PreviewDeviceFrames` (`AutoFitDeviceViewport`, `computeAutoFitScale`, `PreviewDotGridStage`, '
            '`PhoneDeviceFrame`, `DesktopBrowserFrame`, `PreviewLightboxModal`), `useStudioTransientState`, '
            'domain-neutral `PresentationStageChrome`, and zero-dependency offline QR SVG encoder (`qrSvg.ts`) '
            '+ `LocalQrHandoffModal`.'
        ),
        code_refs=(
            'apps/web/lib/workspace/compilerOutputGuard.ts',
            'apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx',
            'apps/web/components/workspace/LiveCanvasShell.tsx',
            'apps/web/components/workspace/LiveCodeStreamPane.tsx',
            'apps/web/components/workspace/LiveStudioSplitPane.tsx',
            'apps/web/components/workspace/PreviewDeviceFrames.tsx',
            'apps/web/components/workspace/useStudioTransientState.ts',
            'apps/web/components/workspace/PresentationStageChrome.tsx',
            'apps/web/lib/workspace/qrSvg.ts',
            'apps/web/components/workspace/LocalQrHandoffModal.tsx',
            'apps/web/lib/workspace/htmlCompileUtils.ts',
            'apps/web/lib/workspace/svgTextLayout.ts',
            'apps/web/lib/workspace/liveJsonlView.ts',
            'apps/web/lib/workspace/staticSvgPolicy.ts',
            'apps/web/lib/workspace/storeZip.ts',
            'apps/web/lib/workspace/asyncExportGuard.ts',
            'apps/web/lib/workspace/svgRasterize.browser.ts',
        ),
        entitlement_refs=('allowed_ui_extensions',),
        verification_refs=(
            'apps/web/tests/extension-conformance.test.ts',
            'apps/web/tests/wechat-live-studio.test.ts',
            'apps/web/tests/wave2-studio-primitives.test.ts',
            'apps/web/tests/creative-platform-primitives.test.ts',
        ),
        deferred_notes=(
            'Track 2 strictly validates deterministic compiler-emitted HTML/SVG output and is NOT a general-purpose '
            'untrusted HTML sanitizer. Structural guard, DOMParser validation, and independent ISO/IEC 18004 QR syndrome '
            'gates are covered by automated tests; automated real-browser sandboxed iframe rendering, cross-browser '
            'dual-MIME clipboard, and file-download interaction tests remain follow-up QA.'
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
        status='partial',
        layer='backend',
        owner_scope='application_internal_prototype',
        summary=(
            'Opt-in external declarative skill catalog (`VERONICA_EXTRA_SKILLS_DIR`) anchored by mandatory '
            'deployment-pinned `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`, POSIX `O_NOFOLLOW` + `dir_fd` anti-symlink '
            'file closure, `ext.<namespace>.<name>` anti-shadowing prefix, `revoked_revisions` re-checked at '
            'discover/activate/publish, default-deny entitlement gating (never opened in compat mode), B07/B14 '
            '`authorize_revision` binding explicit `catalog_source` and `catalog_digest`, and strict closed-set '
            '`validate_set` output verification while leaving built-in five skills and `CATALOG_DIGEST` untouched.'
        ),
        code_refs=(
            'src/veronica/external_skills.py',
            'src/veronica/skills.py',
            'src/veronica/tenant_runtime.py',
        ),
        rbac_refs=('agent:turn:execute',),
        entitlement_refs=('allowed_skill_packages',),
        verification_refs=(
            'tests/unit/test_skills.py',
            'tests/integration/test_wave2_platform_foundation.py',
        ),
        deferred_notes=(
            'Uses local prototype trust (`LocalHmacTrustRuntime`) and static deployment-pinned catalog digest; '
            'signed remote catalog distribution and formal B07/B14 external authority qualification remain future milestones.'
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
            'observation and takeover leases, PostgreSQL computer store, and the default-off opt-in BFF '
            'browser-connector channel foundation (`apps/web/server/standalone/connectorChannel.ts`, '
            'pinned extension-ID CORS + HMAC Bearer + `501` upstream placeholders); third-party multi-provider '
            'coordinator, pluggable non-Shell-Echo providers, and the experimental local MV3 browser connector '
            'BP02 port remain planned.'
        ),
        code_refs=(
            'src/veronica/sandbox_contract.py',
            'src/veronica/adapters/sandbox_boundary.py',
            'src/veronica/adapters/sandbox_tools.py',
            'src/veronica/adapters/postgres_computer_store.py',
            'apps/web/server/standalone/connectorChannel.ts',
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
            'apps/web/tests/connector-channel.test.ts',
        ),
        deferred_notes=(
            'Multi-provider Sandbox Execution Coordinator and third-party provider adapters are tracked separately '
            'in `docs/SANDBOX_PROVIDERS.zh-CN.md`. Mode 2 local user-browser connector (`/api/connector/events` and '
            '`/api/connector/actions`) returns fail-closed `501 connector-upstream-not-configured` until the formal '
            'experimental BP02 port `veronica.client.browser_connector@1.0.0/mv3-agent-v1` is ratified '
            '(see `docs/BROWSER_CONNECTOR_ARCHITECTURE.md`).'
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
            'execution for non-LIFO SSE interleaving, fail-closed BP03R2 export authorization hooks with '
            'post-TLS pre-write verification, strict typed `prod_zero_pii` closed-domain projection covering '
            'multi-protocol LLM calls (`openai_chat`/`openai_responses`/`anthropic_messages`/`gemini_generate`), '
            'prompt-cache accounting (`gen_ai.usage.cache_read.input_tokens` and mutually exclusive Langfuse '
            '`input_cache_read` usage buckets), nested subagent tool spans, deterministic verifier and '
            'completion-gate telemetry, governed async OTLP/HTTP JSON exporter over `PinnedEgressHttpClient`, '
            'explicit `standard` / `langfuse_v3` / `langfuse_v4` projectors, optional self-hosted Langfuse v4 '
            'Compose overlay, backend-free external OTLP overlay, and zero-dependency runnable demo.'
        ),
        code_refs=(
            'src/veronica/telemetry/model.py',
            'src/veronica/telemetry/context.py',
            'src/veronica/telemetry/policy.py',
            'src/veronica/telemetry/ports.py',
            'src/veronica/telemetry/pipeline.py',
            'src/veronica/telemetry/observers.py',
            'src/veronica/adapters/otlp_codec.py',
            'src/veronica/adapters/langfuse_projection.py',
            'src/veronica/adapters/otlp_http_sink.py',
            'src/veronica/tenant_runtime.py',
            'deploy/compose/observability.langfuse.yaml',
            'deploy/compose/observability.otlp.yaml',
            'examples/governed_otlp_langfuse_demo.py',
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
    PlatformCapabilityEntry(
        cap_id='CAP-14',
        name='Governed Multi-Artifact ZIP Bundle & Isolated Public External Media Handoff',
        status='partial',
        layer='cross_stack',
        owner_scope='application_internal_prototype',
        summary=(
            'Pure-stdlib governed multi-artifact ZIP export (`POST .../artifacts/bundle.zip`) reusing active-branch '
            '`ArtifactDelivery` verification with zip-slip/reserved-name neutralization and ID-redacted sanitized manifests, '
            'plus an isolated `auth_tier = "public_handoff"` mobile media handoff surface (`/p/<token>`, `/api/handoff/*`) '
            'inheriting default-closed `TenantPreviewPolicy` outbound rules (including live size limits), watermark-aware '
            'raw export denial, strict PNG/JPEG verification, parent-bound prepare/fetch/egress budgets, single-range '
            'serving, cross-origin media CORP headers, revocation, and WAL-checked SQLite BP03R2 erasure barriers.'
        ),
        code_refs=(
            'src/veronica/artifact_bundle.py',
            'src/veronica/media_handoff.py',
            'src/veronica/adapters/media_handoff_store.py',
            'src/veronica/handoff_http_router.py',
            'apps/web/server/handoff/rateLimiter.ts',
            'apps/web/server/api/handoff/[token]/route.ts',
            'apps/web/server/api/handoff/[token]/prepare/route.ts',
            'apps/web/server/api/handoff/media/[cap]/[filename]/route.ts',
            'apps/web/components/handoff/PublicHandoffClient.tsx',
            'apps/web/spa/public-surfaces/App.tsx',
        ),
        rbac_refs=('agent:grant:read', 'agent:turn:execute'),
        verification_refs=(
            'tests/integration/test_wave2_platform_foundation.py',
            'apps/web/tests/wave2-studio-primitives.test.ts',
        ),
        deferred_notes=(
            'External media handoff is default-closed until tenant/app outbound `TenantPreviewPolicy` explicitly '
            'permits external public image preview & download without share watermarking (inheriting `max_file_bytes`, '
            '`max_share_total_bytes`, and single-node bidirectional atomic `max_active_shares_per_tenant` shared with '
            '`PreviewShareService`), and initially admits verified PNG/JPEG only (WebP/MP4 deferred until '
            '`artifact_acceptance.py` and scanner support land). PostgreSQL 18 store offline fake-pool DDL and lock-order '
            'tests are verified; live PostgreSQL 18 multi-replica execution and cross-replica shared quota remain pending qualification.'
        ),
    ),
)


def capability_map() -> Dict[str, PlatformCapabilityEntry]:
    """Return capabilities indexed by `cap_id`."""
    return {entry.cap_id: entry for entry in PLATFORM_CAPABILITIES}
