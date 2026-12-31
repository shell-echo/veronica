<p align="right"><a href="WEB_DEVELOPER_GUIDE.md"><strong>English</strong></a> · <a href="WEB_DEVELOPER_GUIDE.zh-CN.md">简体中文</a></p>

# Veronica Web Application Template Developer Guide

This guide is the unified engineering handbook for teams customizing Veronica Web as an application template, building vertical products on top of the platform extension foundation (`CAP-01`–`CAP-14`), operating a secure Browser-to-BFF-to-Veronica boundary, and maintaining zero-conflict upstream upgrades.

> **Honesty & Implementation Boundary**
>
> - **Implemented today**: Veronica's web frontend and Backend-for-Frontend (BFF) live under [apps/web/](../apps/web/README.md) as a **zero-Next.js** multi-SPA suite (**Node.js 26 Active LTS**, **Vite 8**, **React 19**, **React Router 8**, **TypeScript 7**, **Tailwind CSS v4**, **Radix UI / shadcn**). `apps/web/` compiles into **four isolated SPAs** matching the **User -> Tenant -> Platform** identity model (`spa/studio` -> `dist/studio`, `spa/tenant-console` -> `dist/tenant-console`, `spa/control-plane` -> `dist/control-plane`, `spa/public-surfaces` -> `dist/public-surfaces`) served by a standalone pure-Node 26 Web Fetch BFF ([cli.ts](../apps/web/server/standalone/cli.ts) mounting all route handlers under `apps/web/server/api/**` including authenticated scope-clamped `GET /api/dev/openapi`, plus `/healthz`, `/diagram-library`, `/api/config`, and `/api/config/ui-capabilities` with zero third-party runtime dependencies). The repository also ships the pure-TS SDK barrel ([sdk/index.ts](../apps/web/sdk/index.ts)), reusable layout-stability primitives ([stability.tsx](../apps/web/components/ui/stability.tsx)), build-time `ui-capabilities.manifest.json` generation ([generate-ui-manifest.mjs](../apps/web/scripts/generate-ui-manifest.mjs)), a zero-CDN interactive **Developer Docs** panel ([ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)) mounted in both `/tenant/api-docs` (also linked from a role-gated footer shortcut in the Workspace sidebar) and `/admin/api-docs`, deterministic zero-dependency CLI OpenAPI 3.1.0 export (`python3 -B -m veronica.cli export-openapi`), a copyable minimal SPA starter ([templates/minimal-app/](../apps/web/templates/minimal-app/README.md)), and the default-off opt-in `/api/connector/*` BFF security channel foundation ([connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts)).
> - **Planned future packaging**: Optional future extraction into independently published npm workspace packages (`@veronica/bff`, `@veronica/sdk`, `@veronica/ui`, `@veronica/preview-frame`) and Stage-2 backend `declared_ui_manifest` metadata on `ApplicationCapabilityProfile` remain roadmap items and are clearly marked **Planned** below.
> - **Governance & maturity**: Platform extension capabilities (`CAP-01`–`CAP-14`) operate at the internal application layer (`application_internal_prototype`; formal kernel flags remain `prototype_only=true`, `production_approved=false`). All JavaScript/TypeScript dependencies stay strictly isolated from the zero-dependency Python kernel ([pyproject.toml](../pyproject.toml)), the zero-dependency Go Witness verifier ([tools/witness_go/go.mod](../tools/witness_go/go.mod)), the zero-dependency standalone Node 26 BFF runtime, and the built-in zero-CDN diagnostic workbench (`GET /ui`).

---

## 1. Integration Mode Decision Tree

Choose the customization depth that fits your product lifecycle and operational model:

| Mode | Availability | Best For | Where Your Code Lives | Upgrade Cost |
| :--- | :--- | :--- | :--- | :--- |
| **Mode A: Extension Overlay on `apps/web/`** | **Available today** | Custom-branded multi-tenant Studio, vertical skills/slash commands, custom artifact/tool renderers, `/ext/<slug>` fullscreen studios, additive HITL policies | `apps/web/extensions/index.ts`, `apps/web/extensions/policy.ts`, `apps/web/extensions/**`, `extensions/modules/**`, external skills (`VERONICA_EXTRA_SKILLS_DIR`) | **Lowest** — clean `git merge upstream/main` |
| **Mode B: Official Optional Plugin Packs** | **Available today** | Opting into maintained first-party packs (`wechat-article`, `xiaohongshu-note`) without writing custom glue | Build-time `VITE_VERONICA_PLUGIN_PACKS` allowlist (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback) + runtime tenant/app entitlements | **Zero merge diff** |
| **Mode C: Independent Custom App + Trusted BFF** | **Available today** | Bespoke non-Studio UX or existing enterprise portal using Veronica strictly as a governed Agent Runtime & Control Plane | Separate frontend + your own server-side BFF signing `X-Veronica-Sig-Version: 2` (or calling OpenAI / MCP endpoints server-to-server) | **Decoupled** at HTTP/Sig v2 contract |
| **Mode D: Copyable Minimal Vite SPA Starter + Standalone BFF** | **Available today** | Adopting a lean Vite 8 SPA starter cleanly separated from `/tenant` Tenant Console, `/admin` Platform Control Plane, and `/share`/`/p` public bundles | Copy [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.md) (or consume [apps/web/sdk/index.ts](../apps/web/sdk/index.ts)) behind the standalone Node 26 BFF (`apps/web/server/standalone/cli.ts`) | **Low** — decoupled app, tenant-console & control-plane upgrades |

---

## 2. Customization Layers & Ownership Boundaries

Veronica enforces strict unidirectional architecture (`Blueprint -> Contract -> Application -> Module`) and strict upstream/downstream file ownership so business logic never leaks into platform primitives.

| Layer / Path | Owner | Rule | Verification Gate |
| :--- | :--- | :--- | :--- |
| `spec/`, `src/veronica/`, `modules/`, `tools/witness_go/` | Upstream Core | **Read-only** downstream; contribute generic fixes upstream via PR | Python + Go unit/integration tests |
| `apps/web/spa/`, `apps/web/styles/`, `apps/web/components/`, `apps/web/lib/`, `apps/web/sdk/`, `apps/web/server/`, `apps/web/studio.config.ts`, `apps/web/studio.policy.ts`, `apps/web/plugins/{builtins,starterTemplates,registry}.ts` | Upstream Core | **Read-only** downstream; never edit `studio.config.ts` or `studio.policy.ts` directly | `test_platform_foundation_sync.py` zero-Next, domain-neutrality & export gates |
| `apps/web/plugins/packs/{selection,catalog}.ts` & `apps/web/plugins/<pack>/` | Upstream Optional Packs | Default-off (`VITE_VERONICA_PLUGIN_PACKS=''`), fail-closed on unknown tokens; every pack requires a clean `README.md` | CI builds default + pack variants and verifies pack READMEs |
| `apps/web/extensions/index.ts` & `apps/web/extensions/policy.ts` | **Downstream Developer** | **CI-checked empty stubs upstream** (`VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1`); register branding, plugins, `/ext/<slug>` pages, theme tokens, i18n overrides, and additive HITL tool names | `pnpm typecheck` + fail-closed startup validation (`applyStudioExtension`) |
| `extensions/modules/<module_dir>/` & external skill catalogs | **Downstream Developer** | Loaded via `VERONICA_EXTRA_MODULES_DIR` (SHA-256 admission, anti-shadowing) and `VERONICA_EXTRA_SKILLS_DIR` + pinned `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` (`ext.<ns>.<name>`) | `GovernedModuleHost` + `CAP-08` (Declarative External Skill Catalog) digest/symlink checks |
| Runtime Consoles (`/tenant`, `/admin`, `/v1/tenants/*`, `/v1/platform/*`) | Tenant / Platform Admin | Manage grants, modules, tenant capabilities, sandboxes, preview/storage policies, and tenant API docs (`/tenant`), plus cross-tenant lifecycle, RBAC, Model Providers, dynamic model routing rules, entitlements, budgets, and platform API docs (`/admin`) without code changes | Persistent SQLite / PostgreSQL 18 + hash-chained audit |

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
// both server-side BFF handlers (`server/api/stream/...`, `server/api/tenant/...`) and the client UI.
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

## 3. Control Plane, Tenant Console & Upper-Layer Application Boundaries

Veronica cleanly separates **four isolated browser SPAs** aligned with its **User -> Tenant -> Platform** identity hierarchy (plus anonymous public surfaces), giving each plane its own security posture, bundle boundary, and deployment cadence:

```mermaid
flowchart LR
    subgraph Browser["Browser Surfaces (4 Isolated Vite 8 SPAs)"]
        APP["User Workspace SPA (/chat, /projects, /capabilities, /library, /ext/*)"]
        TC["Tenant Console SPA (/tenant/*, incl. /tenant/api-docs)"]
        CP["Platform Control Plane SPA (/admin/*, incl. /admin/api-docs)"]
        PUB["Public Surfaces SPA (/share/:token, /p/:token)"]
    end

    subgraph Edge["Trusted Server Edge (BFF + Isolated Preview)"]
        BFF["Node 26 BFF (/api/auth, /api/tenant, /api/platform, /api/stream, /api/dev/openapi, /api/share, /api/handoff)"]
        B2["Cookieless Isolated Preview Frame (scripts/preview-server.ts)"]
    end

    subgraph Runtime["Veronica Core & Execution Boundaries"]
        CORE["Veronica Python ASGI Core (Sig v2 enforced, zero CORS, zero external deps)"]
        SBX["Composable Sandbox & Live Viewer (wss:// RFB/Terminal/WebRTC)"]
        OFF["Pluggable Office Studio (Collabora / ONLYOFFICE WOPI)"]
    end

    APP -->|"HttpOnly Cookie + CSRF"| BFF
    TC -->|"HttpOnly Cookie + CSRF (Zero /api/platform/*)"| BFF
    CP -->|"HttpOnly Cookie + CSRF (VPN / Platform RBAC)"| BFF
    PUB -->|"Anonymous / Share Visitor Cookie"| BFF
    APP -.->|"Cross-Site HTTPS postMessage v2"| B2
    APP -.->|"Single-Use connection_ticket"| SBX
    APP -.->|"WOPI Form POST / Origin-Pinned postMessage"| OFF
    BFF -->|"X-Veronica-Sig-Version: 2 (HMAC / Ed25519)"| CORE
```

### 3.1 Functional Split Across Planes

| Plane / Surface | SPA & Key Modules (`apps/web/`) | Routes & API Surface | Ownership & Isolation Profile |
| :--- | :--- | :--- | :--- |
| **Platform Control Plane SPA (`spa/control-plane`)** | `AdminConsoleClient.tsx` (`platform-*` tabs), `ModelOfferingsPanel.tsx` (roles, offerings, dynamic model routing rules & analytics), `CapabilityGovernancePanel.tsx` (`PlatformEntitlementsPanel`), `ApiReferencePanel.tsx` (`scope="platform"`) | `/admin`, `/admin/tenants`, `/admin/capabilities`, `/admin/providers`, `/admin/rbac`, `/admin/budget`, `/admin/audit`, `/admin/api-docs` -> `/api/platform/*`, `/api/dev/openapi?scope=platform` (`platform:*` RBAC) | Pure cross-tenant platform operations (`dist/control-plane/`, base `/admin/`, split-origin `VITE_CONTROL_PLANE_BASE=/`, `BFF_CONTROL_PLANE_DIST_DIR`); lockable behind internal VPN (`BFF_ENABLE_PLATFORM_API=1`). Zero tenant console panels, zero imports from `WorkspaceClient`, `TenantConsoleClient`, `studio.config.ts`, optional packs, or Monaco. Legacy `/admin/{grants,modules,tenant-capabilities,sandboxes,preview,applications,snapshots}` URLs redirect automatically to `/tenant/*`. |
| **Tenant Console SPA (`spa/tenant-console`)** | `TenantConsoleClient.tsx` (7 tenant views + API docs), `TenantCapabilitiesPanel.tsx`, `TenantCapabilityEditorDialog.tsx`, `PreviewPolicyCard.tsx`, `SandboxInteractionPolicyCard.tsx`, `StorageConnectionsPanel.tsx`, `ExternalMcpServersPanel.tsx`, `ApiReferencePanel.tsx` (`scope="tenant"`) | `/tenant`, `/tenant/grants`, `/tenant/modules`, `/tenant/capabilities`, `/tenant/sandboxes`, `/tenant/preview`, `/tenant/applications`, `/tenant/snapshots`, `/tenant/api-docs` -> `/api/tenant/*`, `/api/dev/openapi?scope=tenant` (tenant admin RBAC) | Dedicated customer-facing tenant administration (`dist/tenant-console/`, base `/tenant/`, split-origin `VITE_TENANT_CONSOLE_BASE=/`, `BFF_TENANT_CONSOLE_DIST_DIR`). Zero platform ops code, zero `/api/platform/*` calls, zero imports from `AdminConsoleClient`, `WorkspaceClient`, `studio.config.ts`, optional packs, or Monaco; safe to deploy on customer edges with `BFF_ENABLE_PLATFORM_API=0`. |
| **Capability Hub Split (`/capabilities` vs `/tenant/capabilities`)** | Read-only catalog discovery & launcher (`CapabilityHubClient.tsx`, `CapabilityDetailDialog.tsx`) in `spa/studio/`; tenant capability authoring & module/sandbox mutations (`TenantCapabilitiesPanel.tsx`, `TenantCapabilityEditorDialog.tsx`) in `spa/tenant-console/` | `/api/tenant/capabilities/*`, `/api/tenant/modules/*`, `/api/tenant/sandbox/connections/*` | Read-only discovery stays in the User Workspace SPA while tenant authoring lives in the Tenant Console SPA (`/tenant/capabilities`), cleanly separated from platform entitlements (`/admin/capabilities`). |
| **User Workspace SPA (`spa/studio`)** | `WorkspaceClient.tsx`, `SandboxPanel.tsx`, `ComputerLiveViewer.tsx`, `VideoReplayPlayer.tsx`, `ArtifactsPanel.tsx`, `ProjectsHubClient.tsx`, `ArtifactsLibraryClient.tsx`, `ExtensionSlugClient.tsx`, `extensions/*`, optional packs | `/`, `/chat`, `/chat/:sessionId`, `/workspace`, `/projects`, `/projects/:projectId`, `/capabilities`, `/library`, `/ext/:slug` -> `/api/tenant/agent/*`, `/api/stream/*`, `/api/tenant/projects/*`, `/api/tenant/preview/*` | Primary developer customization surface (`dist/studio/`, base `/`; zero imports from `components/admin/**` or `components/tenant/**`). Role-aware navigation links Tenant/Platform Admins to `/tenant` and Platform Admins to `/admin` (only when `platformApiEnabled` is true). |
| **Public Surfaces SPA (`spa/public-surfaces`)** | `PublicShareViewer.tsx` (`/share/:token`), `PublicHandoffClient.tsx` (`/p/:token`) | `/share/:token`, `/p/:token` -> `/api/share/*`, `/api/handoff/*` | Ultra-thin anonymous bundle (`dist/public-surfaces/`, base `/_public/`); zero imports from `WorkspaceClient`, `TenantConsoleClient`, `AdminConsoleClient`, `studio.config.ts`, or Monaco. |

### 3.2 Implemented Four-SPA & Manifest Decoupling (Plus Planned Packaging Roadmap)

User Workspace, Tenant Console, Platform Control Plane, and Public Surfaces are **independently compiled Vite 8 SPAs** verified by transitive import-graph tests (`apps/web/tests/spa-architecture.test.ts` and `tests/integration/test_platform_foundation_sync.py`):

- **Implemented Stage 1 Decoupling (Zero `studioConfig` Import in Tenant Console & Control Plane)**:
  - `apps/web/scripts/generate-ui-manifest.mjs` emits a schema-validated pure-JSON `dist/studio/ui-capabilities.manifest.json` (`UiCapabilityManifestV1`, skill IDs, display names, categories, and extension IDs reflecting enabled packs).
  - The standalone Node 26 BFF serves `GET /api/config/ui-capabilities` (reading inline env JSON, an explicit regular-file manifest path with symlink & 256 KiB guards, the auto-discovered `dist/studio/ui-capabilities.manifest.json`, or a safe empty default).
  - Both Tenant Console and Platform Control Plane consume `GET /api/config/ui-capabilities` via [uiCapabilityManifest.ts](../apps/web/lib/capabilities/uiCapabilityManifest.ts) with a manual ID-tag input fallback — zero compile-time import of `studio.config.ts` or `@/plugins/registry`.
- **Implemented Internal Module Boundaries (`apps/web/`)**:
  - `apps/web/server/standalone/` + `apps/web/server/api/`: Zero-external-dep Node 26 Web Fetch BFF (`cli.ts`, `router.ts`, `server.ts`, `runtimeConfig.ts`, `securityHeaders.ts`, `connectorChannel.ts`, `bffApiCatalog.ts`), serving `/api/*` (including scope-clamped `GET /api/dev/openapi`), `/healthz`, `/diagram-library`, and all 4 static SPA bundles (`BFF_STUDIO_DIST_DIR`, `BFF_TENANT_CONSOLE_DIST_DIR`, `BFF_CONTROL_PLANE_DIST_DIR`, `BFF_PUBLIC_SURFACES_DIST_DIR`).
  - `apps/web/components/shared/ApiReferencePanel.tsx`: Zero-CDN monochrome interactive Developer Docs (4-chapter Customization Guide + Backend OpenAPI Reference + BFF/SSE Protocol) mounted in both `/tenant/api-docs` (`scope="tenant"`) and `/admin/api-docs` (`scope="platform"`) with zero coupling to `WorkspaceClient`, `studio.config.ts`, vertical packs, or Monaco.
  - `apps/web/sdk/index.ts`: Pure-TS, zero-React/zero-Router developer barrel exporting `CAP-01`–`CAP-06`/`CAP-11`/`CAP-14`, streaming continuation helpers, `uiCapabilityManifest`, `studioApi`, and `runtimeConfigClient`.
  - `apps/web/components/ui/stability.tsx`: Reusable `<ScrollViewport>`, `<PageCanvas>`, `<CardGrid>`, and `<MetricValue>` structural layout-stability primitives.
  - `apps/web/scripts/preview-server.ts`: Existing cookieless HTTPS `/frame` isolated preview server.
  - `apps/web/spa/{studio,tenant-console,control-plane,public-surfaces}/` and [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.md): Four isolated Vite 8 + React 19 + React Router 8 SPAs plus a copyable minimal custom starter.
- **Planned Future Packaging & Stage-2 Intake (Roadmap — Not Yet Implemented)**:
  - Extracting internal `server/standalone`, `sdk`, `components/ui`, and `preview-server` modules into independently published workspace packages (`@veronica/bff`, `@veronica/sdk`, `@veronica/ui`, `@veronica/preview-frame`).
  - Submitting a domain-neutral [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) proposal if multi-app deployments need bounded, informational-only `declared_ui_manifest` metadata persisted on `ApplicationCapabilityProfile` via formal contract/OpenAPI updates (never widening tenant entitlements).

---

## 4. BFF Architecture & HTTP / SSE Wire Contract

### 4.1 Why a Server-Side BFF Is Non-Negotiable (Even for a Pure SPA)

Browser clients **must never** talk directly to `src/veronica/` in production or enterprise deployments:

1. **Interservice Sig v2 Only**: `src/veronica/adapters/http_boundary.py` authenticates upstream traffic exclusively via server-to-server `X-Veronica-Sig-Version: 2` (HMAC-SHA256 shared secret or Ed25519 private key + 60-second clock window + anti-replay nonce + signed `X-Veronica-Tenant-Id` and `X-Veronica-Principal-Id`). Even `/v1/public/shares/*` and `/v1/public/handoff/*` enforce `force_v2=True, require_verifier=True`. Putting signing keys in browser JavaScript would allow arbitrary cross-tenant spoofing.
2. **Zero CORS / No Browser WebSocket Credentials**: Veronica core returns `405 method-not-allowed` for `OPTIONS`, emits zero `Access-Control-*` headers, requires Sig v2 headers during ASGI WebSocket upgrades, and rejects query-string secrets (`ws-query-secrets-forbidden`).
3. **Zero-Dependency Kernel Invariant**: OIDC PKCE + JWKS verification, `HttpOnly` browser cookies, CSRF enforcement, share visitor HMAC cookies, and public rate limits belong strictly in the Node 26 BFF layer so `pyproject.toml` stays zero-external-dependency.
4. **Edge Security Barriers**: The BFF enforces bounded streaming body reads (`server/http/boundedBody.ts`), strict raw-JSON byte passthrough for `CAP-03`/`CAP-14` routes (`documents`, `actions`, `handoffs`, `bundle.zip` — preventing duplicate-key normalization before upstream strict parsing), `SAFE_INLINE_PREVIEW_MIMES` blocking inline HTML/SVG/Office execution on the Studio origin, and the BFF HITL policy gate (`studio.policy.ts`).

### 4.2 BFF Route Surface (Implemented Today — Standalone Node 26 BFF)

| Route Group | File (`apps/web/server/`) | Auth & CSRF | Core Responsibilities |
| :--- | :--- | :--- | :--- |
| `GET\|HEAD /healthz` & `GET /diagram-library` | `standalone/router.ts` & `scripts/prepare-assets.mjs` | Public read-only | Standalone BFF liveness probe (`/healthz`) and build-time base64 Mermaid asset (`text/plain`, immutable cache) for sandboxed diagram iframes |
| `GET /api/config` & `GET /api/config/ui-capabilities` | `api/config/{route,ui-capabilities/route}.ts` & `standalone/runtimeConfig.ts` | Public read-only (zero secrets) | Serves non-secret runtime config (`isolatedPreviewOrigin`, `allowSandboxedHtmlInteraction`, `controlPlaneUrl`, `platformApiEnabled`) and schema-validated pure-JSON `UiCapabilityManifestV1` |
| `POST /api/auth/login` | `api/auth/login/route.ts` | Same-origin (local-dev mode only) | Mints HMAC-signed `HttpOnly; SameSite=Lax` (`Secure` in prod) `veronica_studio_session` cookie |
| `POST /api/auth/logout` | `api/auth/logout/route.ts` | Session + CSRF + Same-Origin | Revokes session ID in BFF revocation map and clears cookie |
| `GET /api/auth/oidc/start` & `GET /api/auth/oidc/callback` | `api/auth/oidc/{start,callback}/route.ts` | OIDC PKCE (S256) + `node:crypto` JWKS (`RS256`/`ES256`/`EdDSA`) | Discovery HTTPS/issuer validation, `nonce`/`azp`/`alg`/`kty`/`crv` binding, `userinfo.sub === id_token.sub`, session minting |
| `GET /api/auth/session` | `api/auth/session/route.ts` | Session cookie (optional) | Calls `/health`, `/ready`, `/rbac/whoami`, `/v1/platform/whoami`; returns `csrfToken`, permissions, roles, `tenantState`, `policyVersion`, `hitlApprovalTools`; **immediately evicts & clears cookie** if RBAC `policy_version` rotated or tenant returned `410` (archived); sets `Cache-Control: no-store, private` |
| `* /api/tenant/[...path]` | `api/tenant/[...path]/route.ts` | Session + CSRF on mutations + Same-Origin | Binds `(tenant_id, principal_id)` from verified session; signs Sig v2; preserves raw JSON bytes for `CAP-03`/`CAP-14`; enforces `SAFE_INLINE_PREVIEW_MIMES`; proxies HTTP Range streams & ZIP downloads; enforces `findGatedToolsForTenantRoute` HITL gate |
| `* /api/platform/[...path]` | `api/platform/[...path]/route.ts` | Session + CSRF on mutations + Same-Origin | Binds `principal_id` from verified session; signs Sig v2 to `/v1/platform/*` (Veronica enforces `platform:*` RBAC fail-closed); hard-blocked (`403 platform-api-disabled`) at edge when `BFF_ENABLE_PLATFORM_API=0` |
| `POST /api/stream/[...path]` | `api/stream/[...path]/route.ts` | Session + CSRF + Same-Origin + HITL | Allowlists strictly `/agent/sessions/{sid}/turns/stream`, `/openai/v1/chat/completions`, `/openai/v1/responses`; bounded 1 MiB JSON body; validates `X-Veronica-Grant-Id`; proxies zero-buffer `ReadableStream` with client disconnect `AbortController` propagation |
| `* /api/share/[token]/[[...path]]` | `api/share/[token]/[[...path]]/route.ts` | Anonymous / Passcode cookie | Signs `/v1/public/shares/*` with Sig v2; mints `HttpOnly; SameSite=Strict` visitor SID & unlock cookies; attaches `X-Veronica-Share-Visitor-Sig`; enforces 3-layer LRU rate limiter & `SAFE_INLINE_SHARE_MIMES` |
| `GET /api/handoff/[token]`, `POST /api/handoff/[token]/prepare`, `GET\|HEAD /api/handoff/media/[cap]/[filename]` | `api/handoff/**/route.ts` | Anonymous capability token (`X-Veronica-Handoff-Access: public`) | Signs `/v1/public/handoff/*` with Sig v2; enforces `defaultHandoffRateLimiter` & `ALLOWED_HANDOFF_MEDIA_MIMES` (verified PNG/JPEG only) |
| `GET\|HEAD /api/dev/openapi` | `api/dev/openapi/route.ts` & `standalone/bffApiCatalog.ts` | Authenticated Studio session (`401` if unauthenticated) | Fail-closed scope-clamped API discovery (`?scope=tenant\|platform\|all`): forces `effective_scope='tenant'` (stripping `/v1/platform/*` paths, platform tags, and unreferenced platform-only schemas) unless caller holds live platform RBAC via Sig v2 `GET /v1/platform/whoami` AND `BFF_ENABLE_PLATFORM_API=1`; returns `{ effective_scope, platform_api_enabled, connector_channel_enabled, backend_openapi, bff_routes, sse_events, developer_surfaces }` with `Cache-Control: no-store, private` |
| `/api/connector/*` (Opt-in, default-off) | `standalone/connectorChannel.ts` | Pinned `chrome-extension://<32-char>` origin + HMAC Bearer (zero cookies) | Default-off foundation (`BFF_ENABLE_BROWSER_CONNECTOR=1` + `BFF_ALLOWED_EXTENSION_IDS`); handles `/health`, `/session`, `/revoke-all`, and fail-closed `501` placeholders for `/events` & `/actions` until the experimental capability contract port is ratified |

### 4.3 HITL Tool Approval Tiers (`apps/web/studio.policy.ts`)

Both `/api/stream/[...path]` and `/api/tenant/[...path]` evaluate `resolveHitlApprovalTools(process.env.STUDIO_HITL_APPROVAL_TOOLS)` before forwarding sensitive calls:

- **Default Tier (`DEFAULT_HITL_APPROVAL_TOOLS`, always preserved additively)**: `workspace_search_module`, `json_policy_eval_module`, `sandbox_takeover`, `sandbox_web_preview_interact`.
- **Strict Sandbox Tier (`STRICT_SANDBOX_HITL_TOOLS`, opt-in via `STUDIO_HITL_APPROVAL_TOOLS=strict` or explicit tool names)**: `sandbox_exec`, `sandbox_python`, `sandbox_write_file`, `sandbox_str_replace`, `present_files`.
- **Downstream Additive Tier**: `EXTENSION_HITL_APPROVAL_TOOLS` from `apps/web/extensions/policy.ts`.
- **Honesty Note**: Today, BFF route gating checks `X-Studio-Hitl-Approved: 1` (returning `403 {"error": "hitl-approval-required", "gated_tools": [...]}` when omitted), while server-issued cryptographic `approval_token` + SoD enforcement is live on the backend (`CAP-03`: `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS` / `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL`). Completing Web UI cutover to server `action_approval` dialogs is tracked under `CAP-03` (`partial`).

### 4.4 Client SDK Helpers & SSE Event Catalog

Browser code uses `apiJson<T>(url, options)` and `consumeSseStream(response, onEvent, options)` from [studioApi.ts](../apps/web/lib/studioApi.ts):

- `apiJson` sends `credentials: 'same-origin'`, attaches `X-Studio-Csrf-Token` automatically on non-`GET` requests, distinguishes `204`/`205` empty responses from malformed JSON, and returns typed `{ ok, status, data, error, errorKind }` (`'network' | 'abort' | 'http' | 'invalid-json'`).
- `consumeSseStream` incrementally decodes UTF-8 `text/event-stream` frames without unbounded buffering (default `maxEventBytes`: 4 MiB), flushes multi-byte decoder tails on EOF, cancels the stream reader on `AbortSignal`, and triggers backend cooperative cancellation + budget freeze reconciliation when the connection closes.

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

### 4.5 Built-In Developer Docs & CLI OpenAPI Export

Veronica exposes three complementary, zero-CDN developer API discovery workflows:

1. **Zero-Dependency CLI OpenAPI 3.1.0 Export** ([cli.py](../src/veronica/cli.py)):
   ```bash
   # Pretty OpenAPI 3.1.0 JSON to stdout
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi

   # Atomic symlink-safe export to a file (emits JSON summary with path_count, schema_count, digests)
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json

   # Compact single-line JSON for CI contract diffing or codegen
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
   ```
2. **Authenticated Scope-Clamped BFF Endpoint (`GET /api/dev/openapi`)** ([route.ts](../apps/web/server/api/dev/openapi/route.ts), [bffApiCatalog.ts](../apps/web/server/standalone/bffApiCatalog.ts)):
   - Requires an authenticated Studio session (`401` otherwise) and accepts `?scope=tenant|platform|all`.
   - Enforces **fail-closed scope clamping**: non-platform callers, or any node running with `BFF_ENABLE_PLATFORM_API=0`, always receive `effective_scope: "tenant"` with `/v1/platform/*` routes and platform-only schemas stripped, alongside live BFF route availability, verified SSE event definitions, and SDK quick-start metadata.
   - Live-verified platform admins (via Sig v2 `GET /v1/platform/whoami`) on a node with `BFF_ENABLE_PLATFORM_API=1` receive the full `effective_scope: "platform"` OpenAPI 3.1.0 specification.
3. **Built-In Interactive Developer Docs UI** ([ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)):
   - Mounted directly in **both** the Tenant Console (`/tenant/api-docs`, tenant scope — also reachable via a role-gated Workspace sidebar footer shortcut) and Platform Control Plane (`/admin/api-docs`, full platform scope) with zero external CDNs.
   - Defaults to a 4-chapter **Customization Guide** (Customization Architecture, Workspace Plugins & Extensions, Customizing Catalog i18n, and Standalone Custom App Starter), alongside the **Backend OpenAPI Reference** (real-time search, HTTP method and tag filters, cycle-safe recursive `$ref` schema inspection, copyable Sig v2 cURL and BFF `fetch` snippets, one-click `veronica-openapi-3.1-{effectiveScope}.json` download) and live **BFF Routes & SSE Protocol** tables.

---

## 5. Platform Foundation (`CAP-01`–`CAP-14`) Reuse Rules

Per [AGENTS.md](../AGENTS.md) and [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md), custom apps and plugins **must reuse** existing platform primitives instead of duplicating infrastructure:

| CAP ID | Status | Platform Primitive to Reuse | Never Re-Implement Privately |
| :--- | :--- | :--- | :--- |
| `CAP-01` | `partial` | `plugins/packs/{selection,catalog}.ts`, `pluginAuthorization.ts` | Ad-hoc feature flags or unchecked plugin mounts |
| `CAP-02` | `partial` | `StudioPluginHost`, `PluginPanelHost`, `InspectorPanelHost`, `/ext/<slug>` (`sessionSummary`, `searchParams`, `layout: 'fullscreen-studio'`) | Passing `csrfToken`/`tenantId` into plugins or hand-rolling `keepAlive` cache keys without `scopeEpoch` |
| `CAP-03` | `partial` | Session CAS Documents (`If-Match`, `expected_revision`, 512 KiB / 64 docs) & Server Action/HITL State Machine (`approval_token`, SoD) | Plugin-local approval dialogs bypassing `action_approval` or unversioned JSON blobs |
| `CAP-04` | `ready` | `StructuredStreamParser`, `reduceStructuredDocumentSnapshots`, `liveArtifacts`, `inspectorArbitration` | Custom NDJSON/JSONL fence parsers or ad-hoc CoW state reducers |
| `CAP-05` | `ready` | `CompilerOnlyScriptlessFrame` (compiler-scoped scriptless HTML/SVG sandbox with strict CSP), `LiveCanvasShell`, `PresentationStageChrome`, `qrSvg`, `LocalQrHandoffModal` | Unsandboxed `dangerouslySetInnerHTML`, third-party QR CDN calls, or custom full-stage chrome |
| `CAP-06` | `ready` | `ArtifactDelivery` + `liveDeliveries` provisional reconciliation | Unreconciled client-only download lists |
| `CAP-07` | `ready` | Governed extension module self-describing `manifest.json` (`description`, `input_schema`, `annotations`, `side_effect_level`) | Divergent MCP vs. Agent tool schemas |
| `CAP-08` | `partial` | `VERONICA_EXTRA_SKILLS_DIR` + `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST` (`ext.<ns>.<name>`) | Monkey-patching built-in skill discovery |
| `CAP-09` | `ready` | Multi-tier 20-format `PreviewHost`, isolated cookieless `/frame`, pluggable Office Studio, `/share/[token]` | Rendering untrusted HTML/SVG/Office inline on the Studio origin |
| `CAP-10` | `partial` | Composable sandbox slots (`coding`/`office`/`full`/`desktop`), `ComputerLiveViewer`, takeover leases | Unaudited exec/browser bridges |
| `CAP-11` | `ready` | `stream_mode` (`incremental` \| `buffered_fallback` \| `unknown`) via `host.view.streamMode` | Guessing streaming fidelity from client chunk timings |
| `CAP-12` | `planned` | Deferred interactive visual overlay / page contract surface | Private cross-page DOM overlay contracts without a gap proposal |
| `CAP-13` | `partial` | Zero-dep OTLP trace core + Langfuse v3/v4 projection + privacy-gated export authorization | Sending raw prompts/secrets from browser directly to external telemetry SaaS |
| `CAP-14` | `partial` | `POST .../artifacts/bundle.zip` & isolated `/p/[token]` PNG/JPEG mobile handoff | Client-side unverified ZIP hacks or bypassing `TenantPreviewPolicy` outbound quotas |

If a required generic capability is missing, submit a domain-neutral gap proposal using [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) before writing platform code. Never inject vertical business terms into `src/veronica/`, `apps/web/studio.config.ts` `corePlugins`, `apps/web/lib/workspace/`, or `apps/web/components/workspace/`.

---

## 6. UI Design System & Structural Layout Stability Rules

### 6.1 Design Tokens & Component Primitives

- **OKLCH Light/Dark Theme Tokens**: Defined in [globals.css](../apps/web/styles/globals.css) (`:root` and `.dark`) and mapped into Tailwind CSS v4 via `@theme inline` (`--background`, `--foreground`, `--card`, `--muted`, `--border`, `--sidebar`, `--radius-*`).
- **Component Foundation & Layout-Stability Primitives**: Prefer the Radix UI + shadcn primitives in `apps/web/components/ui/` and the structural stability wrappers in [stability.tsx](../apps/web/components/ui/stability.tsx) (`<ScrollViewport>`, `<PageCanvas>`, `<CardGrid>`, `<MetricValue>`) over raw HTML inputs or ad-hoc scroll containers so light/dark contrast, keyboard focus rings, ARIA behavior, and zero-shift geometry stay uniform.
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

A single HTTPS origin serves all four SPAs — User Workspace (`/`), Tenant Console (`/tenant`), Platform Control Plane (`/admin`), Public Surfaces (`/share/*`, `/p/*`) — and the BFF (`/api/*`) via [deploy/compose/studio.yaml](../deploy/compose/studio.yaml), while the isolated preview service (`scripts/preview-server.ts`) runs on a **separate cross-site HTTPS origin** (never under the Studio cookie domain):

- **Strengths**: Zero CORS overhead, single OIDC client/callback (`OIDC_REDIRECT_URI`), single `STUDIO_SITE_ORIGIN` for Collabora/ONLYOFFICE Office Studio and Sandbox Live Viewer `[composable.live].allowed_origins`, and seamless local `pnpm bootstrap` / containerized Docker Compose startup.
- **Security Headers** (enforced on every response by [securityHeaders.ts](../apps/web/server/standalone/securityHeaders.ts) and [csp.ts](../apps/web/lib/security/csp.ts), and preserved across reverse proxies):
  - Global `/*`: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and CSP (`frame-ancestors 'none'`).
  - Public handoff `/p/*` (and `/share/*` private tokens): `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`, `X-Robots-Tag: noindex, nofollow`.

### 7.2 Topology 2: Enterprise Split-Origin / Network Isolation

Because the Tenant Console SPA (`dist/tenant-console`) carries zero platform operations code or `/api/platform/*` calls, enterprise deployments can isolate `/admin` completely behind an internal VPN/mTLS network while keeping customer-facing Tenant self-service (`/tenant/*` including `/tenant/api-docs`) available on the customer edge:

| Origin | Network Exposure | Served Surfaces & Compose Overlay | BFF Edge Policy |
| :--- | :--- | :--- | :--- |
| `https://admin.corp.internal` | Private VPN / mTLS only | Platform Control Plane (`dist/control-plane`, base `/admin/` or `VITE_CONTROL_PLANE_BASE=/`) + BFF ([deploy/compose/control-plane.yaml](../deploy/compose/control-plane.yaml)) | `BFF_ENABLE_PLATFORM_API=1`, `BFF_CONTROL_PLANE_DIST_DIR=/app/dist/control-plane`, `BFF_STUDIO_DIST_DIR=""`, `BFF_TENANT_CONSOLE_DIST_DIR=""`, `BFF_PUBLIC_SURFACES_DIST_DIR=""`; own OIDC redirect URI |
| `https://app.corp.example` | Corporate / Customer edge | User Workspace (`dist/studio`) + Tenant Console (`dist/tenant-console`, `/tenant/*`) + Public Surfaces (`dist/public-surfaces`) + BFF ([deploy/compose/studio.yaml](../deploy/compose/studio.yaml)) | `BFF_ENABLE_PLATFORM_API=0` (`/api/platform/*` hard-blocked with `403 platform-api-disabled` and `/api/dev/openapi` clamped to tenant scope), `BFF_CONTROL_PLANE_DIST_DIR=""` (`/admin` unmounted); optional separate origin for Tenant Console via `VITE_TENANT_CONSOLE_BASE=/` and `BFF_TENANT_CONSOLE_DIST_DIR`; own OIDC redirect URI |
| `https://preview.corp-sandbox.example` | Isolated cookieless HTTPS origin | Isolated preview server `scripts/preview-server.ts` (`/frame`, `/healthz`) | `STUDIO_ORIGIN=https://app.corp.example`; zero shared cookies or auth headers |

### 7.3 Cross-Origin & Operational Checklist

- **Exact origin matching across auxiliary channels**:
  - Sandbox Live Viewer (`ComputerLiveViewer.tsx`): Browser connects directly via `wss://` with a single-use `connection_ticket`; the App origin must match `[composable.live].allowed_origins`.
  - Pluggable Office Studio (`OfficeEngineFrame.tsx`): App origin must match `STUDIO_SITE_ORIGIN`, `VERONICA_OFFICE_POSTMESSAGE_ORIGIN`, and Collabora `--o:net.frame_ancestors`.
  - Isolated Preview (`IsolatedPreview.tsx` + `lib/security/csp.ts` + `server/standalone/runtimeConfig.ts`): Configure `VERONICA_ISOLATED_PREVIEW_ORIGIN` at container runtime (zero image rebuilds required); the standalone BFF serves it via `GET /api/config` and aligns CSP `frame-src` automatically (legacy `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN` and `NEXT_PUBLIC_PREVIEW_ORIGIN` remain supported as lower-precedence fallbacks).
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
4. **Re-admit updated custom governed extension modules & validate staging**: Recompute `manifest_digest` for any modified module under `extensions/modules/`, re-admit via `/tenant/modules` or `/v1/tenants/{tid}/modules/{module_dir}/admit`, and verify `/health`, `/ready`, `/workspace`, `/tenant`, `/tenant/api-docs`, `/admin`, `/admin/api-docs`, `/ext/<slug>`, HITL gating, and zero horizontal layout shift across filter states before promoting to production.

---

## 9. Related Guides

- [Business Secondary Development & Upgrade Specification](BUSINESS_DEVELOPMENT_GUIDE.md) — ownership table, downstream governed extension module isolation (`VERONICA_EXTRA_MODULES_DIR`), and governance redlines
- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) — detailed TypeScript/HTTP/JSON recipes for `StudioPluginHost`, `CAP-03` CAS documents & actions, `CAP-04` CoW streams, `CAP-05` compiler-scoped scriptless preview/Stage/QR, `CAP-07` governed module manifests, `CAP-08` declarative external skills, and `CAP-14` ZIP/media handoff
- [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) — authoritative `CAP-01`–`CAP-14` capability ledger and verification scope
- [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) ([简体中文](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)) — cross-team workflow and proposal template for domain-neutral platform gaps
- [Unified Two-Mode Browser & Local Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) ([简体中文](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md)) — Mode 1 cloud sandbox browser vs. Mode 2 local MV3 user-browser connector specification and intake proposal
- [Live Demos & Runnable Examples](EXAMPLES.md) ([简体中文](EXAMPLES.zh-CN.md)) — local bootstrap, runnable Python demos, and extension customization examples
- [Deployment & Operations](DEPLOYMENT.md) ([简体中文](DEPLOYMENT.zh-CN.md)) — containerized Docker Compose, PostgreSQL 18 HA, Ed25519 rotation, and Kubernetes manifests
