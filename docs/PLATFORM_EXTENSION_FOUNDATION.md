# Veronica Platform Extension Foundation (Single Source of Truth)

**Scope & Honesty Boundary**: This document and its machine-checkable companion ledger ([platform_foundation_registry.py](../tools/platform_foundation_registry.py)) describe Veronica's **internal application-layer extension infrastructure** (`application_internal_prototype`). They do **not** constitute formal BP05 public extension surface freezing, ContractArtifactGate approval, Kernel Freeze, DeploymentQualificationGate approval, or ProductionApproval.

All vertical domain applications (such as WeChat article layout, Xiaohongshu content workflows, PPT creation studios, Flutter tooling, or interactive Web Coach workflows) **must** build as thin domain shells on top of the platform capabilities below instead of re-implementing streaming parsers, preview frames, authorization checks, reducer pipelines, or delivery state machines inside business plugins.

## Authoritative Capability Ledger (`CAP-01` – `CAP-13`)

The status column below is verified automatically in CI against [platform_foundation_registry.py](../tools/platform_foundation_registry.py).

| CAP ID | Capability | Status | Layer | Primary Entrypoints / Scope |
| :--- | :--- | :--- | :--- | :--- |
| `CAP-01` | Official Optional Plugin Packs & Centralized Studio Authorization | `partial` | frontend | [selection.ts](../apps/web/plugins/packs/selection.ts), [catalog.ts](../apps/web/plugins/packs/catalog.ts), [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts), [studio.config.ts](../apps/web/studio.config.ts) |
| `CAP-02` | Plugin Workspace Host SDK (Read-Only View, Safe Nav/Prefill & Fullscreen `/ext`) | `partial` | frontend | [studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts), [PluginPanelHost.tsx](../apps/web/components/workspace/PluginPanelHost.tsx), [InspectorPanelHost.tsx](../apps/web/components/workspace/InspectorPanelHost.tsx), [ExtensionSlugClient.tsx](../apps/web/app/ext/[slug]/ExtensionSlugClient.tsx) |
| `CAP-03` | Turn Action Protocol & Server-Side Action/HITL Persistence | `planned` | cross_stack | Deferred until server-side CAS, idempotency, cancellation, and server-issued HITL token endpoints exist |
| `CAP-04` | Structured Incremental Document Stream & Generic CoW Op-Log Reducer | `ready` | frontend | [structuredStream.ts](../apps/web/lib/workspace/structuredStream.ts), [structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts), [liveArtifacts.ts](../apps/web/lib/workspace/liveArtifacts.ts), [inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts) |
| `CAP-05` | Compiler-Scoped Scriptless Preview Frame (Track 2) & Shared Canvas/Export Kit | `ready` | frontend | [compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts), [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx), [LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx), [htmlCompileUtils.ts](../apps/web/lib/workspace/htmlCompileUtils.ts) |
| `CAP-06` | Governed Delivery Lifecycle & Provisional Pending-Delivery Reconciliation | `ready` | cross_stack | [artifact_delivery.py](../src/veronica/artifact_delivery.py), [artifacts.ts](../apps/web/lib/workspace/artifacts.ts), [liveDeliveries.ts](../apps/web/lib/workspace/liveDeliveries.ts) |
| `CAP-07` | B08 Self-Describing Module Manifest & Cross-Surface Tool Descriptor Consistency | `ready` | backend | [module_host.py](../src/veronica/module_host.py), [mcp_server_boundary.py](../src/veronica/adapters/mcp_server_boundary.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-08` | External Governed Skill Catalog & Publication Lifecycle | `planned` | backend | Deferred pending dedicated B07/B14 external catalog authority, revision pinning, and revocation verification |
| `CAP-09` | Three-Boundary Dedicated Preview, Native Office Studio & Governed Sharing | `ready` | cross_stack | [preview_service.py](../src/veronica/preview_service.py), [office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py), [preview_office_facade.py](../src/veronica/preview_office_facade.py), [officeSessionState.ts](../apps/web/lib/preview/officeSessionState.ts) |
| `CAP-10` | Composable Multi-Profile Sandbox & Computer/Browser Observation | `partial` | cross_stack | [sandbox_contract.py](../src/veronica/sandbox_contract.py), [sandbox_boundary.py](../src/veronica/adapters/sandbox_boundary.py), [sandbox_tools.py](../src/veronica/adapters/sandbox_tools.py), [postgres_computer_store.py](../src/veronica/adapters/postgres_computer_store.py) |
| `CAP-11` | Adapter-Originated Stream Mode Observability (`stream_mode`) | `ready` | cross_stack | [llm_provider_boundary.py](../src/veronica/adapters/llm_provider_boundary.py), [agent_stream_orchestrator.py](../src/veronica/agent_stream_orchestrator.py), [WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx) |
| `CAP-12` | Interactive Visual Overlay & Page Contract Surface | `planned` | frontend | Deferred until an active consumer validates the runtime contract |
| `CAP-13` | Zero-Dependency Internal Trace Core & Governed OTLP Export | `partial` | backend | [pipeline.py](../src/veronica/telemetry/pipeline.py), [policy.py](../src/veronica/telemetry/policy.py), [otlp_codec.py](../src/veronica/adapters/otlp_codec.py), [otlp_http_sink.py](../src/veronica/adapters/otlp_http_sink.py), [OBSERVABILITY_OTLP_LANGFUSE.md](OBSERVABILITY_OTLP_LANGFUSE.md) |

## Architectural Boundaries & Non-Negotiable Invariants

1. **Domain-Neutral Core**: `apps/web/studio.config.ts` keeps `corePlugins` strictly domain-neutral (`builtinGovernancePlugin` only). Official vertical packs (such as `wechat-article`) are opt-in via `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` (default-off, fail-closed on unknown tokens). Downstream customer repositories keep using `apps/web/extensions/index.ts` and `apps/web/extensions/policy.ts`, which remain clean empty stubs upstream.
2. **Fail-Closed Authorization**: All plugin skills, right-rail panels, artifact renderers, and structured live streams pass through [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts). Unready, errored, or revoked capability policies fail closed without showing unauthorized plugin UI.
3. **Read-Only Host Boundary (Current Wave)**: Plugins consume `StudioPluginHost` (`view` + safe navigation/prefill `actions`). CSRF tokens are stripped from extension page `sessionSummary`. Writable server actions (`requestAction`) and generic BFF `If-Match`/`Idempotency-Key` pass-through are intentionally deferred until `CAP-03` server persistence lands.
4. **Compiler-Scoped Track 2 Preview**: [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx) validates deterministic compiler-emitted scriptless HTML/SVG and renders inside `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP (`default-src 'none'; script-src 'none'; connect-src 'none'`). Never use it as a general untrusted HTML sanitizer.
5. **B08 Governance Integrity**: Self-describing B08 module manifests (`description`, `input_schema`, `annotations`, `side_effect_level`) are strictly bounded, sealed inside `manifest_digest`, and never bypass BP02 admission, dependency closure, RBAC, capability entitlement, or HITL controls.
6. **Provisional vs. Confirmed Deliveries**: In-turn `artifact_published` events update [liveDeliveries.ts](../apps/web/lib/workspace/liveDeliveries.ts) as provisional status only. Download, preview, edit, and share eligibility continue to require verified server catalog membership via [artifacts.ts](../apps/web/lib/workspace/artifacts.ts).

## Verification Scope & Open QA Follow-Ups

- `CAP-01` (`partial`): Build-time pack isolation and code-layer fail-closed session/app/permission gating are verified; automated real-browser race tests for rapid session switching and mid-flight revoke/re-grant remain follow-up QA.
- `CAP-05` (`ready`): Structural guard and `DOMParser` validation gates are covered by automated tests; automated real-browser sandboxed iframe rendering, cross-browser dual-MIME clipboard, and file-download interaction tests remain follow-up QA.
- `CAP-13` (`partial`): Unit, adversarial egress/privacy/lifecycle, and offline loopback OTLP E2E tests are verified; real Langfuse v4 container ingestion readback (`tests/integration/test_langfuse_live_smoke.py`) and authoritative BP03R2 production export authorization remain open qualification gates.

## Related Guides

- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) — concrete recipes for building thin vertical plugins, B08 modules, structured live canvases, and `/ext/<slug>` studios
- [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) — how new vertical domains request missing platform primitives instead of building private infrastructure
- [WeChat Interactive Article Pack README](../apps/web/plugins/wechat/README.md) ([中文](../apps/web/plugins/wechat/README.zh-CN.md)) — reference official optional plugin pack built on `CAP-01`/`02`/`04`/`05`
- [Business Secondary Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) — downstream zero-conflict extension layout and upstream merge SOP
- [Workspace Plugins & Security Sandbox Guide](PLUGIN_AND_SANDBOX_GUIDE.md) — `StudioPlugin` and sandbox execution basics
