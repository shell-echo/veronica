<p align="right"><a href="WEB_DEVELOPER_GUIDE.md"><strong>English</strong></a> · <a href="WEB_DEVELOPER_GUIDE.zh-CN.md">简体中文</a></p>

# Veronica Web Application Template Developer Guide

This guide is the unified engineering handbook for teams customizing Veronica Web as an application template, building vertical products on top of the platform extension foundation (`CAP-01`–`CAP-14`), operating a secure Browser-to-BFF-to-Veronica boundary, and maintaining zero-conflict upstream upgrades.

> **Honesty & Implementation Boundary**
>
> - **Implemented today**: Veronica's web frontend and Backend-for-Frontend (BFF) live under [apps/web/](../apps/web/README.md) (Node.js 26 Active LTS, Next.js 16 App Router, React 19, TypeScript 7, Tailwind CSS v4, Radix UI / shadcn). All `apps/web/server/**`, `apps/web/lib/**`, `apps/web/plugins/**`, and all 12 `apps/web/app/api/**` BFF route handlers already use standard Web Fetch `Request`/`Response` and Node.js stdlib with **zero `next/*` imports**.
> - **Planned target roadmap**: Sections marked **Planned Target Architecture** describe the target separation into standalone Vite SPAs (`apps/control-plane`, `apps/studio-template`, `apps/public-surfaces`), shared workspace packages (`@veronica/bff`, `@veronica/sdk`, `@veronica/ui`, `@veronica/preview-frame`), and a minimal starter (`templates/minimal-app`). Those packages do **not** exist in the repository yet and must not be assumed present in current checkouts.
> - **Governance & maturity**: Platform extension capabilities (`CAP-01`–`CAP-14`) operate at the internal application layer (`application_internal_prototype`; formal kernel flags remain `prototype_only=true`, `production_approved=false`). All JavaScript/TypeScript dependencies stay strictly isolated from the zero-dependency Python kernel ([pyproject.toml](../pyproject.toml)), the zero-dependency Go Witness verifier ([tools/witness_go/go.mod](../tools/witness_go/go.mod)), and the built-in zero-CDN diagnostic workbench (`GET /ui`).

---

## 1. Integration Mode Decision Tree

Choose the customization depth that fits your product lifecycle and operational model:

| Mode | Availability | Best For | Where Your Code Lives | Upgrade Cost |
| :--- | :--- | :--- | :--- | :--- |
| **Mode A: Extension Overlay on `apps/web/`** | **Available today** | Custom-branded multi-tenant Studio, vertical skills/slash commands, custom artifact/tool renderers, `/ext/<slug>` fullscreen studios, additive HITL policies | `apps/web/extensions/index.ts`, `apps/web/extensions/policy.ts`, `apps/web/extensions/**`, `extensions/modules/**`, external skills (`VERONICA_EXTRA_SKILLS_DIR`) | **Lowest** — clean `git merge upstream/main` |
| **Mode B: Official Optional Plugin Packs** | **Available today** | Opting into maintained first-party packs (e.g., `wechat-article` reference pack) without writing custom glue | Build-time `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` allowlist + runtime tenant/app entitlements | **Zero merge diff** |
| **Mode C: Independent Custom App + Trusted BFF** | **Available today** | Bespoke non-Studio UX or existing enterprise portal using Veronica strictly as a governed Agent Runtime & Control Plane | Separate frontend + your own server-side BFF signing `X-Veronica-Sig-Version: 2` (or calling OpenAI / MCP endpoints server-to-server) | **Decoupled** at HTTP/Sig v2 contract |
| **Mode D: Standalone Vite SPA Template + `@veronica/*` Packages** | **Planned roadmap** | Adopting a lean Vite SPA app template cleanly separated from `/admin` Control Plane and `/share`/`/p` public bundles | Planned `apps/studio-template` or `templates/minimal-app` consuming `@veronica/{sdk,ui,bff}` | **Low** — decoupled package & control-plane upgrades |

---

## 2. Customization Layers & Ownership Boundaries

Veronica enforces strict unidirectional architecture (`Blueprint -> Contract -> Application -> Module`) and strict upstream/downstream file ownership so business logic never leaks into platform primitives.

| Layer / Path | Owner | Rule | Verification Gate |
| :--- | :--- | :--- | :--- |
| `spec/`, `src/veronica/`, `modules/`, `tools/witness_go/` | Upstream Core | **Read-only** downstream; contribute generic fixes upstream via PR | Python + Go unit/integration tests |
| `apps/web/app/`, `apps/web/components/`, `apps/web/lib/`, `apps/web/server/`, `apps/web/studio.config.ts`, `apps/web/studio.policy.ts`, `apps/web/plugins/{builtins,starterTemplates,registry}.ts` | Upstream Core | **Read-only** downstream; never edit `studio.config.ts` or `studio.policy.ts` directly | `test_platform_foundation_sync.py` domain-neutrality & export gates |
| `apps/web/plugins/packs/{selection,catalog}.ts` & `apps/web/plugins/<pack>/` | Upstream Optional Packs | Default-off (`NEXT_PUBLIC_VERONICA_PLUGIN_PACKS=''`), fail-closed on unknown tokens; every pack requires a clean `README.md` | CI builds default + pack variants and verifies pack READMEs |
| `apps/web/extensions/index.ts` & `apps/web/extensions/policy.ts` | **Downstream Developer** | **CI-checked empty stubs upstream** (`VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1`); register branding, plugins, `/ext/<slug>` pages, theme tokens, i18n overrides, and additive HITL tool names | `pnpm typecheck` + fail-closed startup validation (`applyStudioExtension`) |
| `extensions/modules/<module_dir>/` & external skill catalogs | **Downstream Developer** | Loaded via `VERONICA_EXTRA_MODULES_DIR` (SHA-256 admission, anti-shadowing) and `VERONICA_EXTRA_SKILLS_DIR` + pinned `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` (`ext.<ns>.<name>`) | `GovernedModuleHost` + `CAP-08` digest/symlink checks |
| Runtime Control Plane (`/admin`, `/v1/platform/*`, `/v1/tenants/*`) | Platform / Tenant Admin | Manage tenants, RBAC, Model Providers, CT42 routing rules, entitlements, grants, modules, and preview/sandbox policies without code changes | Persistent SQLite / PostgreSQL 18 + hash-chained audit |

### 2.1 End-to-End Downstream Customization Recipe (Available Today)

All frontend customization belongs strictly inside `apps/web/extensions/`:

```tsx
// apps/web/extensions/index.ts
import { defineStudioExtension } from '../plugins/registry';
import { domainWorkspacePlugin } from './domainWorkspacePlugin';
import { DomainStudioPage } from './DomainStudioPage';

export const studioExtension = defineStudioExtension({
  branding: {
    productName: 'Acme Governed Studio',
    tagline: 'Multi-Tenant Governed Agent Workspace',
    logoText: 'A',
    accentColor: '#2563eb',
    accentMuted: 'rgba(37, 99, 235, 0.14)',
  },
  // Keep built-in starters enabled, or selectively replace individual starter skill IDs
  includeStarterTemplates: true,
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [domainWorkspacePlugin],
  pages: [
    {
      slug: 'domain-studio',
      title: { en: 'Domain Studio', 'zh-CN': '业务工作台' },
      description: {
        en: 'Dedicated fullscreen workflow mounted at /ext/domain-studio.',
        'zh-CN': '挂载在 /ext/domain-studio 的全屏业务工作台。',
      },
      // Mandatory fail-closed RBAC permission checked before rendering
      permission: 'agent:grant:read',
      showInNav: true,
      // Locks viewport height and removes the default outer padded header
      layout: 'fullscreen-studio',
      // Prefer sanitized `sessionSummary` (strips `csrfToken` and `tenantId`) + typed `searchParams`
      render: ({ sessionSummary, searchParams, locale }) => (
        <DomainStudioPage
          sessionSummary={sessionSummary}
          searchParams={searchParams}
          locale={locale}
        />
      ),
    },
  ],
  themeTokens: {
    '--studio-accent': '#2563eb',
  },
  i18nOverrides: {
    en: { 'shell.subtitle': 'Acme Governed Agent Platform' },
    'zh-CN': { 'shell.subtitle': 'Acme 受治理 Agent 平台' },
  },
});
```

```ts
// apps/web/extensions/policy.ts
// MUST stay strictly free of React, JSX, and browser DOM imports because it is imported by
// both server-side BFF handlers (`app/api/stream/...`, `app/api/tenant/...`) and the client UI.
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [
  'custom_publish_module',
  'custom_export_module',
];
```

Key contract guarantees enforced automatically by [registry.ts](../apps/web/plugins/registry.ts) and [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts):

- **Format & uniqueness checks**: Plugin IDs, skill IDs, slash commands, tool/artifact renderer IDs, inspector panel IDs, structured stream language tags, and `/ext/<slug>` slugs are validated fail-closed at startup.
- **Fail-closed UI authorization (`CAP-01`)**: Every plugin skill, inspector panel, artifact renderer, and structured live stream passes through `resolveAuthorizedStudioCapabilities(...)`. When capability policy state is `loading`, `error`, or scope-mismatched, every plugin surface hides synchronously.
- **Scoped Host SDK (`CAP-02`)**: Inspector panels and artifact renderers consume `StudioPluginHost` (`view`, safe `actions`, and session-scoped `workspace` CAS methods). The DTO strips `csrfToken`, `tenantId`, and `approval_token`, enforces monotonic `scopeEpoch` ABA fencing on `keepAlive` panels, and evicts panels immediately on session switch, permission change, logout, or erasure.
- **Additive HITL policy**: `EXTENSION_HITL_APPROVAL_TOOLS` and runtime `STUDIO_HITL_APPROVAL_TOOLS` can only add to `DEFAULT_HITL_APPROVAL_TOOLS` — never weaken upstream defaults.

---

## 3. Control Plane vs. Upper-Layer Application Boundaries

Veronica distinguishes **four functional surfaces** with distinct security postures, upgrade cadences, and user personas:

```mermaid
flowchart LR
    subgraph Browser["Browser Surfaces"]
        APP["Upper-Layer App Workspace (/chat, /projects, /capabilities, /library, /ext/*)"]
        CP["Control Plane (/admin: Platform Core + Tenant Governance)"]
        PUB["Public Unauthenticated Surfaces (/share/:token, /p/:token)"]
    end

    subgraph Edge["Trusted Server Edge (BFF + Isolated Preview)"]
        BFF["Node 26 BFF (/api/auth, /api/tenant, /api/platform, /api/stream, /api/share, /api/handoff)"]
        B2["Boundary-2 Cookieless Preview Frame (scripts/preview-server.ts)"]
    end

    subgraph Runtime["Veronica Core & Execution Boundaries"]
        CORE["Veronica Python ASGI Core (Sig v2 enforced, zero CORS, zero external deps)"]
        SBX["Composable Sandbox & Live Viewer (wss:// RFB/Terminal/WebRTC)"]
        OFF["Boundary-4 Office Studio (Collabora / ONLYOFFICE WOPI)"]
    end

    APP -->|"HttpOnly Cookie + CSRF"| BFF
    CP -->|"HttpOnly Cookie + CSRF"| BFF
    PUB -->|"Anonymous / Share Visitor Cookie"| BFF
    APP -.->|"Cross-Site HTTPS postMessage v2"| B2
    APP -.->|"Single-Use connection_ticket"| SBX
    APP -.->|"WOPI Form POST / Origin-Pinned postMessage"| OFF
    BFF -->|"X-Veronica-Sig-Version: 2 (HMAC / Ed25519)"| CORE
```

### 3.1 Functional Split Across Planes

| Plane / Surface | Current Modules (`apps/web/`) | API Surface | Ownership & Upgrade Profile |
| :--- | :--- | :--- | :--- |
| **Platform Core Control Plane** | `AdminConsoleClient.tsx` (`platform-*` tabs), `ModelOfferingsPanel.tsx` (roles, offerings, CT42 routing rules/analytics), `CapabilityGovernancePanel.tsx` (`PlatformEntitlementsPanel`) | `/api/platform/*` -> `/v1/platform/*` (`platform:*` RBAC) | Upstream platform infrastructure; rarely forked by business teams |
| **Tenant Governance Control Plane** | `AdminConsoleClient.tsx` (`tenant-*` tabs), `CapabilityGovernancePanel.tsx` (`TenantApplicationsPanel`, `TenantSandboxConnectionsPanel`), `PreviewPolicyCard.tsx`, `SandboxInteractionPolicyCard.tsx`, `StorageConnectionsPanel.tsx`, `ExternalMcpServersPanel.tsx` | `/api/tenant/*` -> `/v1/tenants/{tid}/*` (tenant admin RBAC) | Upstream tenant governance UI |
| **Hybrid Surface (To Split)**: Capability Hub (`/capabilities`) | `CapabilityHubClient.tsx`, `CapabilityDetailDialog.tsx`, `TenantCapabilityEditorDialog.tsx` | `/api/tenant/capabilities/*`, `/api/tenant/modules/*`, `/api/tenant/sandbox/connections/*` | Read-only catalog discovery & launcher belongs in Upper-Layer App; module admission, sandbox mutation, and `TenantCapabilityEditorDialog` authoring belong in Tenant Control Plane |
| **Upper-Layer Application (End-User Workspace)** | `WorkspaceClient.tsx`, `SandboxPanel.tsx`, `ComputerLiveViewer.tsx`, `VideoReplayPlayer.tsx`, `ArtifactsPanel.tsx`, `ProjectsHubClient.tsx`, `ArtifactsLibraryClient.tsx`, `ExtensionSlugClient.tsx`, `extensions/*`, optional packs | `/api/tenant/agent/*`, `/api/stream/*`, `/api/tenant/projects/*`, `/api/tenant/preview/*`, `/api/tenant/capabilities/catalog` | Primary developer customization surface |
| **Public Unauthenticated Surfaces** | `PublicShareViewer.tsx` (`/share/[token]`), `PublicHandoffClient.tsx` (`/p/[token]`) | `/api/share/*`, `/api/handoff/*` | Thin anonymous bundle; must never leak Workspace/Admin internals or internal IDs |

### 3.2 Known Coupling Points & Planned Target Decoupling (Planned Target Architecture)

Today, Control Plane and Upper-Layer Workspace share the `apps/web/` package. Direct component coupling is intentionally minimal (`WorkspaceClient.tsx` has zero imports from `components/admin/`, and `components/admin/` only reuses `ModelIcon.tsx`, `DynamicWatermarkOverlay.tsx`, and `layoutStorage.ts`), with **one compile-time coupling point** that must be broken before fully separating Control Plane from customizable apps:

- **Compile-time `studioConfig` import in `CapabilityGovernancePanel.tsx`**: Control Plane currently imports `studioConfig` directly at build time to populate `allowed_ui_skills` and `allowed_ui_extensions` checkboxes.
- **Governance-safe 2-stage decoupling plan**:
  1. **Stage 1 (zero `src/veronica/` change)**: Each app build emits a pure-JSON `ui-capabilities.manifest.json` (skill IDs, display names, categories, extension IDs); the standalone BFF exposes `GET /api/config/ui-capabilities` (reading mounted manifests or operator-configured lists), and Control Plane renders those items alongside a manual ID-tag input fallback.
  2. **Stage 2 (optional multi-app intake)**: Submit a domain-neutral [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) proposal to add bounded, informational-only `declared_ui_manifest` metadata on `ApplicationCapabilityProfile` via formal contract/OpenAPI updates (never widening tenant entitlements).
- **Planned Target pnpm Workspace Layout (Roadmap — Not Yet Implemented)**:
  - `packages/bff` (`@veronica/bff`): Standalone pure-Node 26 Web Fetch BFF (zero Next.js) wrapping the already Next-free `server/**`, `app/api/**`, and `studio.policy.ts`, plus `GET /api/config` and static/header serving.
  - `packages/sdk` (`@veronica/sdk`): Framework-free TypeScript client SDK (`studioApi`, SSE consumer, `CAP-01`–`CAP-06`/`CAP-11`/`CAP-14` primitives, typed API clients).
  - `packages/ui` (`@veronica/ui`): Radix/shadcn design system, OKLCH tokens, structural layout-stability primitives (`<ScrollViewport>`, `<AppShell>`, `<PageCanvas>`, `<CardGrid>`, fixed `<DataTable>`), extensible i18n, and `./preview` subpath.
  - `packages/preview-frame` (`@veronica/preview-frame`): Existing Boundary-2 cookieless HTTPS `/frame` server (`scripts/preview-server.ts`).
  - `apps/control-plane`, `apps/studio-template`, `apps/public-surfaces`, and `templates/minimal-app`: Independent Vite 8 + React 19 + React Router 8 SPAs built over the shared packages while keeping Radix UI and all `CAP-01`–`CAP-14` invariants intact.

---

## 4. BFF Architecture & HTTP / SSE Wire Contract

### 4.1 Why a Server-Side BFF Is Non-Negotiable (Even for a Pure SPA)

Browser clients **must never** talk directly to `src/veronica/` in production or enterprise deployments:

1. **Interservice Sig v2 Only**: `src/veronica/adapters/http_boundary.py` authenticates upstream traffic exclusively via server-to-server `X-Veronica-Sig-Version: 2` (HMAC-SHA256 shared secret or Ed25519 private key + 60-second clock window + anti-replay nonce + signed `X-Veronica-Tenant-Id` and `X-Veronica-Principal-Id`). Even `/v1/public/shares/*` and `/v1/public/handoff/*` enforce `force_v2=True, require_verifier=True`. Putting signing keys in browser JavaScript would allow arbitrary cross-tenant spoofing.
2. **Zero CORS / No Browser WebSocket Credentials**: Veronica core returns `405 method-not-allowed` for `OPTIONS`, emits zero `Access-Control-*` headers, requires Sig v2 headers during ASGI WebSocket upgrades, and rejects query-string secrets (`ws-query-secrets-forbidden`).
3. **Zero-Dependency Kernel Invariant**: OIDC PKCE + JWKS verification, `HttpOnly` browser cookies, CSRF enforcement, share visitor HMAC cookies, and public rate limits belong strictly in the Node 26 BFF layer so `pyproject.toml` stays zero-external-dependency.
4. **Edge Security Barriers**: The BFF enforces bounded streaming body reads (`server/http/boundedBody.ts`), strict raw-JSON byte passthrough for `CAP-03`/`CAP-14` routes (`documents`, `actions`, `handoffs`, `bundle.zip` — preventing duplicate-key normalization before upstream strict parsing), `SAFE_INLINE_PREVIEW_MIMES` blocking inline HTML/SVG/Office execution on the Studio origin, and the BFF HITL policy gate (`studio.policy.ts`).

### 4.2 BFF Route Surface (Implemented Today)

| Route Group | File (`apps/web/app/api/`) | Auth & CSRF | Core Responsibilities |
| :--- | :--- | :--- | :--- |
| `POST /api/auth/login` | `auth/login/route.ts` | Same-origin (local-dev mode only) | Mints HMAC-signed `HttpOnly; SameSite=Lax` (`Secure` in prod) `veronica_studio_session` cookie |
| `POST /api/auth/logout` | `auth/logout/route.ts` | Session + CSRF + Same-Origin | Revokes session ID in BFF revocation map and clears cookie |
| `GET /api/auth/oidc/start` & `GET /api/auth/oidc/callback` | `auth/oidc/{start,callback}/route.ts` | OIDC PKCE (S256) + `node:crypto` JWKS (`RS256`/`ES256`/`EdDSA`) | Discovery HTTPS/issuer validation, `nonce`/`azp`/`alg`/`kty`/`crv` binding, `userinfo.sub === id_token.sub`, session minting |
| `GET /api/auth/session` | `auth/session/route.ts` | Session cookie (optional) | Calls `/health`, `/ready`, `/rbac/whoami`, `/v1/platform/whoami`; returns `csrfToken`, permissions, roles, `tenantState`, `policyVersion`, `hitlApprovalTools`; **immediately evicts & clears cookie** if RBAC `policy_version` rotated or tenant returned `410` (archived); sets `Cache-Control: no-store, private` |
| `* /api/tenant/[...path]` | `tenant/[...path]/route.ts` | Session + CSRF on mutations + Same-Origin | Binds `(tenant_id, principal_id)` from verified session; signs Sig v2; preserves raw JSON bytes for `CAP-03`/`CAP-14`; enforces `SAFE_INLINE_PREVIEW_MIMES`; proxies HTTP Range streams & ZIP downloads; enforces `findGatedToolsForTenantRoute` HITL gate |
| `* /api/platform/[...path]` | `platform/[...path]/route.ts` | Session + CSRF on mutations + Same-Origin | Binds `principal_id` from verified session; signs Sig v2 to `/v1/platform/*` (Veronica enforces `platform:*` RBAC fail-closed) |
| `POST /api/stream/[...path]` | `stream/[...path]/route.ts` | Session + CSRF + Same-Origin + HITL | Allowlists strictly `/agent/sessions/{sid}/turns/stream`, `/openai/v1/chat/completions`, `/openai/v1/responses`; bounded 1 MiB JSON body; validates `X-Veronica-Grant-Id`; proxies zero-buffer `ReadableStream` with client disconnect `AbortController` propagation |
| `* /api/share/[token]/[[...path]]` | `share/[token]/[[...path]]/route.ts` | Anonymous / Passcode cookie | Signs `/v1/public/shares/*` with Sig v2; mints `HttpOnly; SameSite=Strict` visitor SID & unlock cookies; attaches `X-Veronica-Share-Visitor-Sig`; enforces 3-layer LRU rate limiter & `SAFE_INLINE_SHARE_MIMES` |
| `GET /api/handoff/[token]`, `POST /api/handoff/[token]/prepare`, `GET\|HEAD /api/handoff/media/[cap]/[filename]` | `handoff/**/route.ts` | Anonymous capability token (`X-Veronica-Handoff-Access: public`) | Signs `/v1/public/handoff/*` with Sig v2; enforces `defaultHandoffRateLimiter` & `ALLOWED_HANDOFF_MEDIA_MIMES` (verified PNG/JPEG only) |

### 4.3 HITL Tool Approval Tiers (`apps/web/studio.policy.ts`)

Both `/api/stream/[...path]` and `/api/tenant/[...path]` evaluate `resolveHitlApprovalTools(process.env.STUDIO_HITL_APPROVAL_TOOLS)` before forwarding sensitive calls:

- **Default Tier (`DEFAULT_HITL_APPROVAL_TOOLS`, always preserved additively)**: `workspace_search_module`, `json_policy_eval_module`, `sandbox_takeover`, `sandbox_web_preview_interact`.
- **Strict Sandbox Tier (`STRICT_SANDBOX_HITL_TOOLS`, opt-in via `STUDIO_HITL_APPROVAL_TOOLS=strict` or explicit tool names)**: `sandbox_exec`, `sandbox_python`, `sandbox_write_file`, `sandbox_str_replace`, `present_files`.
- **Downstream Additive Tier**: `EXTENSION_HITL_APPROVAL_TOOLS` from `apps/web/extensions/policy.ts`.
- **Honesty Note**: Today, BFF route gating checks `X-Studio-Hitl-Approved: 1` (returning `403 {"error": "hitl-approval-required", "gated_tools": [...]}` when omitted), while server-issued cryptographic `approval_token` + SoD enforcement is live on the backend (`CAP-03`: `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS` / `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL`). Completing Web UI cutover to server `action_approval` dialogs is tracked under `CAP-03` (`partial`).

### 4.4 Client SDK Helpers & SSE Event Catalog

Browser code uses `apiJson<T>(url, options)` and `consumeSseStream(response, onEvent, options)` from [studioApi.ts](../apps/web/lib/studioApi.ts):

- `apiJson` sends `credentials: 'same-origin'`, attaches `X-Studio-Csrf-Token` automatically on non-`GET` requests, distinguishes `204`/`205` empty responses from malformed JSON, and returns typed `{ ok, status, data, error, errorKind }` (`'network' | 'abort' | 'http' | 'invalid-json'`).
- `consumeSseStream` incrementally decodes UTF-8 `text/event-stream` frames without unbounded buffering (default `maxEventBytes`: 4 MiB), flushes multi-byte decoder tails on EOF, cancels the stream reader on `AbortSignal`, and triggers backend cooperative cancellation + BP03R1 budget reconciliation when the connection closes.

#### Verified SSE Event Types (`POST /api/stream/agent/sessions/{session_id}/turns/stream`)

| Event (`ev.event`) | Direction / Meaning | Key Payload Semantics |
| :--- | :--- | :--- |
| `agent_start` / `agent_end` | Run lifecycle boundaries | Run metadata, final summary, aggregated `stream_mode`, token usage receipt |
| `turn_start` / `turn_end` | Per-model-step lifecycle | `turn_id`, `execution_id`, adapter-reported `stream_mode` (`incremental` \| `buffered_fallback` \| `unknown`, `CAP-11`) |
| `text_delta` | Incremental assistant output | Appended to active message & fed into `StructuredStreamParser` (`CAP-04`) |
| `thinking_delta` | Incremental reasoning stream | Rendered inside collapsible reasoning chrome (isolated from OTLP `prod_zero_pii`) |
| `tool_call_delta` / `tool_call_start` / `tool_call_recovered` / `tool_result` | Tool execution lifecycle | Call ID, tool name, arguments, governed result payload. When `tool_name === 'ask_clarification'`, the turn halts cleanly and renders interactive structured Decision Question Cards |
| `plan_update` | Structured planner progress | Updated plan steps projected into `StudioPluginHost.view.planSteps` |
| `artifact_published` | Mid-turn provisional file delivery | `delivery_id`, `revision_id`, `pending_association: true` reconciled against authoritative deliveries (`CAP-06`) |
| `context_compacted` | Branch-scoped context compaction | Checkpoint metadata and compacted message ranges |
| `completion_gate` | End-of-turn verification gate | Artifact/delivery verification check summary |
| `loop_warning` / `loop_blocked` | Anti-loop circuit breaker | Repeated-attempt warning guidance or hard stop preventing runaway tool loops |
| `cancelled` / `error` | Cooperative cancel or terminal failure | Stable error codes (e.g., `agent-turn-cancelled`, `agent-budget-exceeded`, `agent-grant-revoked`, `agent-session-deleted`, `agent-session-cas-conflict`) |

For complete CAP-03 (`.../documents`, `.../actions`) and CAP-14 (`.../artifacts/bundle.zip`, `/v1/public/handoff/*`) HTTP schemas and error codes, see [Extension SDK Guide](EXTENSION_SDK_GUIDE.md).

---

## 5. Platform Foundation (`CAP-01`–`CAP-14`) Reuse Rules

Per [AGENTS.md](../AGENTS.md) and [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md), custom apps and plugins **must reuse** existing platform primitives instead of duplicating infrastructure:

| CAP ID | Status | Platform Primitive to Reuse | Never Re-Implement Privately |
| :--- | :--- | :--- | :--- |
| `CAP-01` | `partial` | `plugins/packs/{selection,catalog}.ts`, `pluginAuthorization.ts` | Ad-hoc feature flags or unchecked plugin mounts |
| `CAP-02` | `partial` | `StudioPluginHost`, `PluginPanelHost`, `InspectorPanelHost`, `/ext/<slug>` (`sessionSummary`, `searchParams`, `layout: 'fullscreen-studio'`) | Passing `csrfToken`/`tenantId` into plugins or hand-rolling `keepAlive` cache keys without `scopeEpoch` |
| `CAP-03` | `partial` | Session CAS Documents (`If-Match`, `expected_revision`, 512 KiB / 64 docs) & Server Action/HITL State Machine (`approval_token`, SoD) | Plugin-local approval dialogs bypassing `action_approval` or unversioned JSON blobs |
| `CAP-04` | `ready` | `StructuredStreamParser`, `reduceStructuredDocumentSnapshots`, `liveArtifacts`, `inspectorArbitration` | Custom NDJSON/JSONL fence parsers or ad-hoc CoW state reducers |
| `CAP-05` | `ready` | `CompilerOnlyScriptlessFrame` (Track 2 strict CSP), `LiveCanvasShell`, `PresentationStageChrome`, `qrSvg`, `LocalQrHandoffModal` | Unsandboxed `dangerouslySetInnerHTML`, third-party QR CDN calls, or custom full-stage chrome |
| `CAP-06` | `ready` | `ArtifactDelivery` + `liveDeliveries` provisional reconciliation | Unreconciled client-only download lists |
| `CAP-07` | `ready` | B08 self-describing `manifest.json` (`description`, `input_schema`, `annotations`, `side_effect_level`) | Divergent MCP vs. Agent tool schemas |
| `CAP-08` | `partial` | `VERONICA_EXTRA_SKILLS_DIR` + `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` (`ext.<ns>.<name>`) | Monkey-patching built-in skill discovery |
| `CAP-09` | `ready` | 3-boundary 20-format `PreviewHost`, Boundary-2 `/frame`, Boundary-4 Office Studio, `/share/[token]` | Rendering untrusted HTML/SVG/Office inline on the Studio origin |
| `CAP-10` | `partial` | Composable sandbox slots (`coding`/`office`/`full`/`desktop`), `ComputerLiveViewer`, takeover leases | Unaudited exec/browser bridges |
| `CAP-11` | `ready` | `stream_mode` (`incremental` \| `buffered_fallback` \| `unknown`) via `host.view.streamMode` | Guessing streaming fidelity from client chunk timings |
| `CAP-12` | `planned` | Deferred interactive visual overlay / page contract surface | Private cross-page DOM overlay contracts without a gap proposal |
| `CAP-13` | `partial` | Zero-dep OTLP trace core + Langfuse v3/v4 projection + BP03R2 export authz | Sending raw prompts/secrets from browser directly to external telemetry SaaS |
| `CAP-14` | `partial` | `POST .../artifacts/bundle.zip` & isolated `/p/[token]` PNG/JPEG mobile handoff | Client-side unverified ZIP hacks or bypassing `TenantPreviewPolicy` outbound quotas |

If a required generic capability is missing, submit a domain-neutral gap proposal using [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) before writing platform code. Never inject vertical business terms into `src/veronica/`, `apps/web/studio.config.ts` `corePlugins`, `apps/web/lib/workspace/`, or `apps/web/components/workspace/`.

---

## 6. UI Design System & Structural Layout Stability Rules

### 6.1 Design Tokens & Component Primitives

- **OKLCH Light/Dark Theme Tokens**: Defined in [globals.css](../apps/web/app/globals.css) (`:root` and `.dark`) and mapped into Tailwind CSS v4 via `@theme inline` (`--background`, `--foreground`, `--card`, `--muted`, `--border`, `--sidebar`, `--radius-*`).
- **Component Foundation**: Prefer the Radix UI + shadcn primitives in `apps/web/components/ui/` (and `themeTokens` overrides via `extensions/index.ts`) over raw HTML inputs or third-party widget kits so light/dark contrast, keyboard focus rings, and ARIA behavior stay uniform.
- **Bilingual i18n Parity**: Every user-visible string must live in `apps/web/lib/i18n/en.ts` and `apps/web/lib/i18n/zh-CN.ts` (or `i18nOverrides` in `extensions/index.ts`) with compile-time and unit-test key parity.

### 6.2 Five Non-Negotiable Structural Layout Stability Invariants

Auditing `apps/web/` exposed a recurring class of horizontal jumps and CLS flashes (for example, toggling status filters in Capability Hub, Library, Projects, or Admin shifting the entire centered `max-w-6xl` body left/right, or the chat stream shifting 3 px left relative to the floating composer when scrolling begins). Every new view, extension page, and the planned `@veronica/ui` shell **must** enforce these five structural invariants:

1. **Scroll Container & Gutter Reservation (Eliminates Scrollbar-Toggle Horizontal Shifts)**
   - **Root cause to avoid**: Styling `*::-webkit-scrollbar { width: 6px; height: 6px; }` forces Chromium/Edge/Safari out of macOS overlay scrollbars and allocates a real 6 px layout track (8 px in Firefox under `scrollbar-width: thin`) *only* when vertical content overflows. On centered `mx-auto max-w-*` containers, toggling filters or async results across 1 viewport height expands/shrinks `clientWidth` by 6–8 px and shifts the entire page horizontally by 3–4 px.
   - **Required rule**: Every page, modal, drawer, and inspector scroll container must reserve its gutter (`scrollbar-gutter: stable; overflow-y: auto; overflow-x: clip;`). For optically symmetric centered reading columns paired with a fixed overlay (such as Chat messages above a floating Composer), use `scrollbar-gutter: stable both-edges` so both centerlines stay locked regardless of overflow. Prefer standard `scrollbar-width: thin` + `scrollbar-gutter: stable` (or custom overlay scrollbars) instead of global layout-consuming `::-webkit-scrollbar` width overrides.

2. **Single Shell Geometry Contract & Synchronous Pre-Paint Initialization**
   - Standardize shell geometry through CSS custom properties consumed directly by layout CSS and initialized **before first paint**: consistent header height (`--shell-header-h: 2.75rem`), shared page width tokens (`--page-max-w: 72rem`, `--reading-max-w: 48rem`), and identical page padding across peer hubs/consoles (never ad-hoc `px-3.5` on one page and `px-5` or outer `p-4` on another).
   - Ensure pre-paint inline scripts write the **exact** CSS custom properties that layout CSS actually reads (avoid dead pre-paint variables such as writing `--ws-left-w`/`--ws-right-w` while CSS reads `--resized-width`).
   - Resolve persisted theme, persisted locale (`en` vs `zh-CN`), and desktop breakpoint state before first render (eliminating post-paint `en -> zh-CN` width reflows and dark-mode icon flashes). Keep shell chrome mounted with in-slot skeletons rather than replacing the full viewport with plain loading text during session/data fetches.

3. **Fixed-Track Grids, Fixed-Layout Tables, Stable Toolbars & Tabular Numbers**
   - **Card grids**: Always enforce `grid-template-columns: repeat(N, minmax(0, 1fr))` and `min-w-0 overflow-hidden` on **every** grid card (not just the first grid), so long monospace IDs, `canonical_ref` strings, or URLs truncate cleanly instead of expanding tracks.
   - **Data tables**: Use `table-layout: fixed` (`table-fixed`) with explicit column widths (`<colgroup>` or fixed utility widths) and fixed-width action columns so inline row editing (`<Input>`, icon pickers) or filtering never shifts column alignments.
   - **Filter & tab toolbars**: Keep primary tabs, status filters, and search inputs in fixed-height slots (`min-h-9`), and place optional secondary filters in a reserved strip or compact popover so switching tabs does not jump content vertically.
   - **Dynamic counters & timers**: Apply `tabular-nums` (and `min-w-*` where appropriate) on all badge counts, budget token meters, latency values, and 1-second live timers.

4. **Deterministic 4-State Async Rendering & Out-of-Flow Transient Chrome**
   - Explicitly model `loading | error | empty | ready` states. Never let `loading === true` fall through to the `empty` branch (which causes a false-empty height collapse followed by a scrollbar jump once data arrives). Preserve stale-while-revalidate content during background refreshes instead of collapsing sections to `null`.
   - Keep transient banners (turn execution bars, compaction notices, unsaved-change warnings) inside a reserved fixed-height header slot or a floating overlay/dock — never conditionally inserted in normal flex flow above a scrolling pane.
   - Ban `transition-all` on layout containers and cards; declare narrow properties (`transition-colors`, `transition-opacity`, `transition-transform`).

5. **Automated Layout-Stability Verification**
   - Enforce static checks forbidding bare `overflow-y-auto` without `scrollbar-gutter: stable`, uncontained `grid-cols-*` items without `min-w-0`, and `transition-all` on layout containers.
   - In browser E2E suites (Playwright), assert `getBoundingClientRect().x` delta `=== 0` on page headings, tab bars, filter bars, and grid edges across overflowing vs. non-overflowing filter states, plus `CLS === 0` on cold load in both `en` and `zh-CN`.

---

## 7. Deployment Topologies & Security Headers

### 7.1 Topology 1: Co-Hosted Same-Origin (Recommended Default)

A single HTTPS origin serves the Upper-Layer Workspace (`/`), Control Plane (`/admin`), Public Surfaces (`/share/*`, `/p/*`), and BFF (`/api/*`), while Boundary-2 Isolated Preview (`scripts/preview-server.ts`) runs on a **separate cross-site HTTPS origin** (never under the Studio cookie domain):

- **Strengths**: Zero CORS overhead, single OIDC client/callback (`OIDC_REDIRECT_URI`), single `STUDIO_SITE_ORIGIN` for Boundary-4 Collabora/ONLYOFFICE and Sandbox Live Viewer `[composable.live].allowed_origins`, and seamless local `pnpm bootstrap` / Docker Compose A3 startup.
- **Security Headers** (enforced via `apps/web/next.config.ts` and `apps/web/lib/security/csp.ts`, and required on the standalone BFF / ingress proxy in the planned SPA topology):
  - Global `/*`: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and CSP (`frame-ancestors 'none'`).
  - Public handoff `/p/*` (and `/share/*` private tokens): `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`, `X-Robots-Tag: noindex, nofollow`.

### 7.2 Topology 2: Enterprise Split-Origin / Network Isolation

Enterprise deployments that must isolate `/admin` from public internet traffic — or host multiple customized upper-layer applications against one shared Veronica Control Plane — deploy two distinct origins:

| Origin | Network Exposure | Served Surfaces | BFF Edge Policy |
| :--- | :--- | :--- | :--- |
| `https://admin.corp.internal` | Private VPN / mTLS only | Control Plane (`/admin`) + BFF | Platform routes (`/api/platform/*`) **enabled** (`platform:*` RBAC still enforced by Veronica); own OIDC redirect URI |
| `https://app.corp.example` | Corporate / Customer edge | Customized Upper-Layer App + `/share/*` + `/p/*` + BFF | Platform routes (`/api/platform/*`) **hard-disabled at ingress/BFF edge**; explicit `CONTROL_PLANE_URL` link (if shown); own OIDC redirect URI |
| `https://preview.corp-sandbox.example` | Isolated cookieless HTTPS origin | Boundary-2 `scripts/preview-server.ts` (`/frame`, `/healthz`) | `STUDIO_ORIGIN=https://app.corp.example`; zero shared cookies or auth headers |

### 7.3 Cross-Origin & Operational Checklist

- **Exact origin matching across auxiliary channels**:
  - Sandbox Live Viewer (`ComputerLiveViewer.tsx`): Browser connects directly via `wss://` with a single-use `connection_ticket`; the App origin must match `[composable.live].allowed_origins`.
  - Boundary-4 Office Studio (`OfficeEngineFrame.tsx`): App origin must match `STUDIO_SITE_ORIGIN`, `VERONICA_OFFICE_POSTMESSAGE_ORIGIN`, and Collabora `--o:net.frame_ancestors`.
  - Boundary-2 Isolated Preview (`IsolatedPreview.tsx` + `lib/security/csp.ts`): Today, build-time env vars must stay consistent (`NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN` for the iframe client and `NEXT_PUBLIC_PREVIEW_ORIGIN` in CSP `frame-src` — set both to the exact Boundary-2 HTTPS origin until runtime `GET /api/config` replaces build-time env baking).
- **Multi-replica BFF scaling note**: In the current `apps/web/server/` implementation, the session revocation map (`server/auth/session.ts`) and public share/handoff rate limiters (`server/share/rateLimiter.ts`, `server/handoff/rateLimiter.ts`) are process-local in-memory structures. Multi-replica BFF deployments require sticky sessions or plugging in a shared Redis/PostgreSQL backing store before scaling horizontally.

---

## 8. Upstream Upgrade SOP & Pre-Merge Verification

Follow this repeatable checklist whenever upgrading a downstream fork to a new upstream Veronica release:

1. **Fetch & review upstream contract diffs**:
   ```bash
   git fetch upstream
   git log HEAD..upstream/main --oneline
   git diff HEAD..upstream/main -- apps/web/plugins/registry.ts apps/web/lib/workspace/studioPluginHost.ts apps/web/studio.policy.ts
   ```
2. **Merge cleanly on a dedicated upgrade branch**:
   ```bash
   git checkout -b chore/upgrade-veronica
   git merge upstream/main
   ```
   Because downstream edits stay inside `apps/web/extensions/**` and `extensions/modules/**`, routine upstream merges avoid core conflicts.
3. **Run full verification across all layers**:
   ```bash
   # 1. Whitespace & diff hygiene
   git diff --check

   # 2. Platform foundation sync & governance gates (Python 3.14+ with -B)
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests/integration/test_platform_foundation_sync.py
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

   # 3. Independent Go Witness verifier
   (cd tools/witness_go && go vet ./... && go test -count=1 ./...)

   # 4. Web Studio unit tests, strict TypeScript typecheck & production build
   (cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
   ```
4. **Re-admit updated custom B08 modules & validate staging**: Recompute `manifest_digest` for any modified module under `extensions/modules/`, re-admit via `/admin` or `/v1/tenants/{tid}/modules/{module_dir}/admit`, and verify `/health`, `/ready`, `/workspace`, `/admin`, `/ext/<slug>`, HITL gating, and zero horizontal layout shift across filter states before promoting to production.

---

## 9. Related Guides

- [Business Secondary Development & Upgrade Specification](BUSINESS_DEVELOPMENT_GUIDE.md) — ownership table, downstream B08 module isolation (`VERONICA_EXTRA_MODULES_DIR`), and governance redlines
- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) — detailed TypeScript/HTTP/JSON recipes for `StudioPluginHost`, `CAP-03` CAS documents & actions, `CAP-04` CoW streams, `CAP-05` Track 2/Stage/QR, `CAP-07` B08 manifests, `CAP-08` external skills, and `CAP-14` ZIP/media handoff
- [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) — authoritative `CAP-01`–`CAP-14` capability ledger and verification scope
- [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) ([简体中文](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)) — cross-team workflow and proposal template for domain-neutral platform gaps
- [Unified Two-Mode Browser & Local Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) ([简体中文](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md)) — Mode 1 cloud sandbox browser vs. Mode 2 local MV3 user-browser connector specification and intake proposal
- [Live Demos & Runnable Examples](EXAMPLES.md) ([简体中文](EXAMPLES.zh-CN.md)) — local bootstrap, runnable Python demos, and extension customization examples
- [Deployment & Operations](DEPLOYMENT.md) ([简体中文](DEPLOYMENT.zh-CN.md)) — Option A3 Docker Compose, PostgreSQL 18 HA, Ed25519 rotation, and Kubernetes manifests
