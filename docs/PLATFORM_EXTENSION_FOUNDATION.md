<p align="right"><a href="PLATFORM_EXTENSION_FOUNDATION.md"><strong>English</strong></a> · <a href="PLATFORM_EXTENSION_FOUNDATION.zh-CN.md">简体中文</a></p>

# Veronica Platform Extension Foundation (Single Source of Truth)

> **Scope & Maturity**: This ledger and its machine-checkable companion ([platform_foundation_registry.py](../tools/platform_foundation_registry.py)) describe Veronica's **internal application-layer extension infrastructure** (`application_internal_prototype`). They do **not** represent formal kernel freeze or general production approval (`prototype_only=true`, `production_approved=false`).

**Core Rule**: All vertical domain apps (such as WeChat layout, Xiaohongshu notes, PPT studios, or custom workflows) **must** be built as thin domain shells reusing the platform primitives below. Never re-implement streaming parsers, preview sandboxes, authorization checks, CoW reducers, CAS document stores, approval state machines, offline QR encoders, or media handoff inside a business plugin.

---

## Authoritative Capability Ledger (`CAP-01` – `CAP-14`)

The `Status` column below is verified automatically in CI against [platform_foundation_registry.py](../tools/platform_foundation_registry.py) by [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py).

| CAP ID | Capability | Status | Layer | Primary Code Entrypoints |
| :--- | :--- | :--- | :--- | :--- |
| `CAP-01` | Official Optional Plugin Packs & Centralized Studio Authorization | `partial` | frontend | [selection.ts](../apps/web/plugins/packs/selection.ts), [catalog.ts](../apps/web/plugins/packs/catalog.ts), [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts), [uiCapabilityManifest.ts](../apps/web/lib/capabilities/uiCapabilityManifest.ts), [sdk/index.ts](../apps/web/sdk/index.ts), [studio.config.ts](../apps/web/studio.config.ts) |
| `CAP-02` | Plugin Workspace Host SDK (Scoped View, CAS Workspace, Actions & Fullscreen `/ext`) | `partial` | frontend | [studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts), [PluginPanelHost.tsx](../apps/web/components/workspace/PluginPanelHost.tsx), [InspectorPanelHost.tsx](../apps/web/components/workspace/InspectorPanelHost.tsx), [ExtensionSlugClient.tsx](../apps/web/components/extensions/ExtensionSlugClient.tsx), [stability.tsx](../apps/web/components/ui/stability.tsx), [minimal-app](../apps/web/templates/minimal-app/README.md) |
| `CAP-03` | Session Structured Document CAS & Server-Side Action/HITL Protocol | `partial` | cross_stack | [session_actions.py](../src/veronica/session_actions.py), [session_action_store.py](../src/veronica/adapters/session_action_store.py), [session_action_http_router.py](../src/veronica/session_action_http_router.py), [wave2_runtime_mixin.py](../src/veronica/wave2_runtime_mixin.py), [router.ts](../apps/web/server/standalone/router.ts) |
| `CAP-04` | Structured Incremental Document Stream & Generic CoW Op-Log Reducer | `ready` | frontend | [structuredStream.ts](../apps/web/lib/workspace/structuredStream.ts), [structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts), [followups.ts](../apps/web/lib/workspace/followups.ts), [liveArtifacts.ts](../apps/web/lib/workspace/liveArtifacts.ts), [inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts), [skillPromptDisplay.ts](../apps/web/lib/workspace/skillPromptDisplay.ts), [deliveryAutoRepair.ts](../apps/web/lib/workspace/deliveryAutoRepair.ts) |
| `CAP-05` | Compiler-Scoped Scriptless Preview Frame (HTML/SVG Sandbox) & Shared Canvas/Stage/QR Kit | `ready` | frontend | [compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts), [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx), [LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx), [LiveCodeStreamPane.tsx](../apps/web/components/workspace/LiveCodeStreamPane.tsx), [LiveStudioSplitPane.tsx](../apps/web/components/workspace/LiveStudioSplitPane.tsx), [PreviewDeviceFrames.tsx](../apps/web/components/workspace/PreviewDeviceFrames.tsx) (`AutoFitDeviceViewport`), [svgTextLayout.ts](../apps/web/lib/workspace/svgTextLayout.ts), [staticSvgPolicy.ts](../apps/web/lib/workspace/staticSvgPolicy.ts), [storeZip.ts](../apps/web/lib/workspace/storeZip.ts), [PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx), [qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts), [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) |
| `CAP-06` | Governed Delivery Lifecycle & Provisional Pending-Delivery Reconciliation | `ready` | cross_stack | [artifact_delivery.py](../src/veronica/artifact_delivery.py), [artifacts.ts](../apps/web/lib/workspace/artifacts.ts), [liveDeliveries.ts](../apps/web/lib/workspace/liveDeliveries.ts) |
| `CAP-07` | Governed Extension Module Self-Describing Manifest & Cross-Surface Consistency | `ready` | backend | [module_host.py](../src/veronica/module_host.py), [mcp_server_boundary.py](../src/veronica/adapters/mcp_server_boundary.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-08` | External Governed Skill Catalog & Publication Lifecycle | `partial` | backend | [external_skills.py](../src/veronica/external_skills.py), [skills.py](../src/veronica/skills.py), [tenant_runtime.py](../src/veronica/tenant_runtime.py) |
| `CAP-09` | Three-Boundary Dedicated Preview, Native Office Studio & Governed Sharing | `ready` | cross_stack | [preview_service.py](../src/veronica/preview_service.py), [office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py), [preview_office_facade.py](../src/veronica/preview_office_facade.py), [officeSessionState.ts](../apps/web/lib/preview/officeSessionState.ts) |
| `CAP-10` | Composable Multi-Profile Sandbox & Computer/Browser Observation | `partial` | cross_stack | [sandbox_contract.py](../src/veronica/sandbox_contract.py), [sandbox_boundary.py](../src/veronica/adapters/sandbox_boundary.py), [sandbox_tools.py](../src/veronica/adapters/sandbox_tools.py), [postgres_computer_store.py](../src/veronica/adapters/postgres_computer_store.py), [connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts) |
| `CAP-11` | Adapter-Originated Stream Mode Observability (`stream_mode`) | `ready` | cross_stack | [llm_provider_boundary.py](../src/veronica/adapters/llm_provider_boundary.py), [agent_stream_orchestrator.py](../src/veronica/agent_stream_orchestrator.py), [WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx) |
| `CAP-12` | Interactive Visual Overlay & Page Contract Surface | `planned` | frontend | Deferred until an active consumer validates the runtime contract |
| `CAP-13` | Zero-Dependency Internal Trace Core & Governed OTLP Export | `partial` | backend | [pipeline.py](../src/veronica/telemetry/pipeline.py), [policy.py](../src/veronica/telemetry/policy.py), [ports.py](../src/veronica/telemetry/ports.py), [observers.py](../src/veronica/telemetry/observers.py), [otlp_codec.py](../src/veronica/adapters/otlp_codec.py), [otlp_http_sink.py](../src/veronica/adapters/otlp_http_sink.py), [OBSERVABILITY_OTLP_LANGFUSE.md](OBSERVABILITY_OTLP_LANGFUSE.md) |
| `CAP-14` | Governed Multi-Artifact ZIP Bundle & Isolated Public Media Handoff | `partial` | cross_stack | [artifact_bundle.py](../src/veronica/artifact_bundle.py), [media_handoff.py](../src/veronica/media_handoff.py), [media_handoff_store.py](../src/veronica/adapters/media_handoff_store.py), [handoff_http_router.py](../src/veronica/handoff_http_router.py), [PublicHandoffClient.tsx](../apps/web/components/handoff/PublicHandoffClient.tsx), [App.tsx](../apps/web/spa/public-surfaces/App.tsx) |

---

## Core Architectural Boundaries

### 1. Domain-Neutral Core & Four-SPA Separation
- `apps/web/studio.config.ts` keeps `corePlugins` strictly domain-neutral (`builtinGovernancePlugin` only). Official packs (`wechat-article`, `xiaohongshu-note`) are default-off and opt-in via `VITE_VERONICA_PLUGIN_PACKS` (fail-closed on unknown tokens).
- `apps/web/` compiles into **four isolated Vite 8 SPAs** (`spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`) served by the zero-dep standalone Node 26 BFF (`server/standalone/cli.ts`).
- Tenant Console and Control Plane consume pure-JSON `ui-capabilities.manifest.json` via `GET /api/config/ui-capabilities` and host built-in zero-CDN **Developer Docs** ([ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)) backed by scope-clamped `GET /api/dev/openapi` ([route.ts](../apps/web/server/api/dev/openapi/route.ts)).
- Customer edges can run with `BFF_ENABLE_PLATFORM_API=0` and `/admin` unmounted while keeping `/tenant/*` active; downstream repos customize inside empty upstream stubs (`apps/web/extensions/{index,policy}.ts`) or copy [templates/minimal-app/](../apps/web/templates/minimal-app/README.md).

### 2. Centralized Fail-Closed Authorization (`CAP-01`)
- Every plugin skill, inspector panel, artifact renderer, and live stream passes through [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts).
- Unready, errored, scope-mismatched, or revoked policies fail closed synchronously without showing unauthorized UI.

### 3. Scoped Host Boundary (`CAP-02` + `CAP-03`)
- Panels and renderers receive `StudioPluginHost` (`view`, safe navigation/requester `actions`, and session-scoped `workspace` CAS document helpers).
- `StudioPluginHost` and `/ext/<slug>` `sessionSummary` strip `csrfToken`, `tenantId`, and `approval_token`; approval, SoD `approval-view`, and token consumption stay strictly in server routes and trusted Studio host flows.

### 4. Compiler-Scoped Scriptless Preview & Local Stage/QR Kit (`CAP-05`)
- [CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx) validates deterministic compiler-emitted scriptless HTML/SVG and renders inside `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP (`default-src 'none'; script-src 'none'; connect-src 'none'`). Never use it as a general untrusted HTML sanitizer.
- [PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx), [qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts), and [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx) provide offline presentation stage and ISO/IEC 18004 QR primitives with zero third-party network calls.

### 5. Governed Extension Modules & External Skill Catalogs (`CAP-07`, `CAP-08`)
- Self-describing module manifest fields (`description`, `input_schema`, `annotations`, `side_effect_level`) are bounded and sealed inside `manifest_digest`.
- Opt-in external declarative skill catalogs (`VERONICA_EXTRA_SKILLS_DIR`) require a deployment-pinned `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`, reject symlinks/FIFOs at every path segment, enforce `ext.<namespace>.<name>` anti-shadowing, and stay default-deny unless explicitly allowlisted.

### 6. Governed Export, Public Media Handoff & Session Erasure (`CAP-06`, `CAP-14`)
- Multi-artifact ZIP bundles (`POST .../artifacts/bundle.zip`) and isolated `/p/<token>` handoffs re-verify active-branch `ArtifactDelivery` membership.
- Public media handoff is default-closed under `TenantPreviewPolicy`, accepts magic-verified PNG/JPEG only, enforces live size/watermark/fetch/egress budgets, shares the active share quota with `PreviewShareService`, and clears atomically behind verified session erasure (`PRAGMA secure_delete=ON` + `wal_checkpoint(TRUNCATE)` on SQLite).

---

## Verification Scope & Open Follow-Ups

| Capability | What Is Verified Automatically | Remaining Follow-Up QA / Qualification |
| :--- | :--- | :--- |
| `CAP-01` / `CAP-02` (`partial`) | Build-time pack isolation, fail-closed gating, and stale-session write protection (`scopeEpoch` fencing) | Real-browser race tests for rapid session switching and mid-flight revoke/re-grant |
| `CAP-03` / `CAP-14` (`partial`) | SQLite ASGI, loopback HTTP, OpenAPI schemas, and offline PG store tests covering CAS, idempotency, SoD, `turn.execute`/`handoff.create` approval & payload binding, ZIP path sanitization, `TenantPreviewPolicy` limits, Range streaming, and unified SQLite erasure | Live PostgreSQL 18 multi-replica shared-quota runs; full Web UI cutover from BFF `X-Studio-Hitl-Approved: 1` confirmation header to mandatory server `action_approval` dialogs |
| `CAP-05` (`ready`) | Structural & `DOMParser` validation plus ISO/IEC 18004 QR Reed-Solomon verification across Versions 1/2/4/7/10 | Real-browser cross-engine iframe, dual-MIME clipboard, and file-download QA |
| `CAP-08` (`partial`) | Digest pinning, anti-symlink/anti-FIFO loading, namespace anti-shadowing, compat default-deny, revocation, and closed output set validation | Formal external authority signature qualification |
| `CAP-13` (`partial`) | Unit, adversarial privacy/egress/lifecycle, and offline loopback OTLP E2E suites | Live Langfuse v4 container readback ([test_langfuse_live_smoke.py](../tests/integration/test_langfuse_live_smoke.py)) and authoritative production export authorizer |

---

## Related Guides

- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) — TypeScript, HTTP, and JSON recipes for every platform primitive
- [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) ([简体中文](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)) — workflow for proposing missing domain-neutral platform capabilities
- [Official Plugin Packs](../apps/web/plugins/packs/README.md) & [Downstream Extensions](../apps/web/extensions/README.md) — reference packs: [WeChat](../apps/web/plugins/wechat/README.md) ([中文](../apps/web/plugins/wechat/README.zh-CN.md)), [Xiaohongshu](../apps/web/plugins/xiaohongshu/README.md) ([中文](../apps/web/plugins/xiaohongshu/README.zh-CN.md))
- [Business Development & Upgrade Guide](BUSINESS_DEVELOPMENT_GUIDE.md) · [Workspace Plugins & Sandbox Guide](PLUGIN_AND_SANDBOX_GUIDE.md) · [OTLP & Langfuse Guide](OBSERVABILITY_OTLP_LANGFUSE.md)
