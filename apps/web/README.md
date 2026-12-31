# Veronica Web Studio & Enterprise Control Plane

An out-of-the-box, customizable multi-SPA web suite and standalone Backend-for-Frontend (BFF) for Veronica, built on **Node.js 26 Active LTS**, **Vite 8**, **React 19**, **React Router 8**, **TypeScript 7**, **Tailwind CSS v4**, and **shadcn/ui** (New York style, OKLCH Light/Dark tokens, Radix UI primitives).

<table>
  <tr>
    <td width="50%">
      <strong>User Workspace (<code>/chat</code>)</strong><br/>
      <img src="../../docs/assets/studio-workspace.png" alt="Veronica User Workspace" />
    </td>
    <td width="50%">
      <strong>Tenant Console (<code>/tenant/preview</code>)</strong><br/>
      <img src="../../docs/assets/studio-tenant-console.png" alt="Veronica Tenant Console" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Platform Control Plane (<code>/admin/capabilities</code>)</strong><br/>
      <img src="../../docs/assets/studio-control-plane.png" alt="Veronica Platform Control Plane" />
    </td>
    <td width="50%">
      <strong>Built-In Developer Docs (<code>/tenant/api-docs</code>)</strong><br/>
      <img src="../../docs/assets/studio-developer-docs.png" alt="Veronica Built-In Developer Docs" />
    </td>
  </tr>
</table>

> **Architectural Boundary**: All JavaScript/TypeScript dependencies live exclusively inside `apps/web/`. The Veronica Python kernel (`pyproject.toml`), Go Witness (`tools/witness_go/go.mod`), and the standalone Node 26 BFF (`server/standalone/**` + `server/api/**`) carry zero third-party runtime dependencies, and the built-in zero-CDN diagnostic workbench remains available at Veronica `GET /ui`.

## Four Independently Built SPAs + Standalone Node 26 BFF

`apps/web/` compiles into **four isolated Vite 8 SPAs** mirroring the **User -> Tenant -> Platform** identity hierarchy (plus anonymous public surfaces), served behind a single pure-Node 26 BFF (`server/standalone/cli.ts`) or deployable independently across separate origins:

| Bundle | Vite Config & Entry | Output & Base | Routes | Isolation Boundary |
| :--- | :--- | :--- | :--- | :--- |
| **User Workspace SPA** | `vite.studio.config.ts` (`spa/studio/`) | `dist/studio/` + `ui-capabilities.manifest.json` (base `/`) | `/`, `/chat`, `/chat/:sessionId`, `/workspace`, `/projects`, `/projects/:projectId`, `/capabilities`, `/library`, `/ext/:slug` | Zero imports from `components/admin/**` or `components/tenant/**`; `/capabilities` is read-only discovery & launcher; `/ext/:slug` enforces fail-closed `/api/auth/session` RBAC verification before lazy-mounting extension code. |
| **Tenant Console SPA** | `vite.tenant-console.config.ts` (`spa/tenant-console/`) | `dist/tenant-console/` (base `/tenant/`, split-origin `VITE_TENANT_CONSOLE_BASE=/`, `BFF_TENANT_CONSOLE_DIST_DIR`) | `/tenant`, `/tenant/grants`, `/tenant/modules`, `/tenant/capabilities`, `/tenant/sandboxes`, `/tenant/preview`, `/tenant/applications`, `/tenant/snapshots`, `/tenant/api-docs` | Dedicated customer-facing tenant administration & self-service Developer Docs (`scope="tenant"`). Zero platform ops code, zero `/api/platform/*` calls, zero imports from `AdminConsoleClient`, `WorkspaceClient`, `studio.config.ts`, vertical plugin packs, or `MonacoCodeView`; safe to deploy on customer edges with `BFF_ENABLE_PLATFORM_API=0`. |
| **Platform Control Plane SPA** | `vite.control-plane.config.ts` (`spa/control-plane/`) | `dist/control-plane/` (base `/admin/`, split-origin `VITE_CONTROL_PLANE_BASE=/`, `BFF_CONTROL_PLANE_DIST_DIR`) | `/admin`, `/admin/tenants`, `/admin/capabilities`, `/admin/providers`, `/admin/rbac`, `/admin/budget`, `/admin/audit`, `/admin/api-docs` | Pure cross-tenant platform operations & full-scope Developer Docs (`scope="platform"`), safely lockable behind internal VPN/mTLS (`BFF_ENABLE_PLATFORM_API=1`). Zero tenant console panels and zero imports from `WorkspaceClient`, `TenantConsoleClient`, `studio.config.ts`, vertical packs, or `MonacoCodeView`; legacy `/admin/{grants,modules,tenant-capabilities,sandboxes,preview,applications,snapshots}` URLs automatically redirect to `/tenant/*`. |
| **Public Surfaces SPA** | `vite.public-surfaces.config.ts` (`spa/public-surfaces/`) | `dist/public-surfaces/` (base `/_public/`) | `/share/:token`, `/p/:token` | Ultra-thin read-only bundle with zero imports from `WorkspaceClient`, `TenantConsoleClient`, `AdminConsoleClient`, `studio.config.ts`, or `MonacoCodeView`; `/p/*` enforces strict `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`, and `X-Robots-Tag: noindex, nofollow`. |

## What Is Included

1. **Standalone Pure-Node 26 BFF (`server/standalone/` & `server/api/`)**:
   - Zero third-party runtime dependencies; executes TypeScript directly on Node 26 via `server/standalone/cli.ts`.
   - Authenticates browsers via HMAC-signed `HttpOnly; SameSite=Lax` session cookies (`Secure` enforced in production) with Origin & per-session CSRF validation on mutations and tenant/platform RBAC `policy_version` eviction (including immediate eviction on role revocation or tenant archival `410`).
   - Built-in **OIDC Authorization Code + PKCE (S256)** (`/api/auth/oidc/start`, `/api/auth/oidc/callback`) backed by a pure-Node `node:crypto` JWKS ID token verifier (`RS256`, `ES256`, `EdDSA`).
   - Signs upstream Veronica requests strictly server-side with `X-Veronica-Sig-Version: 2` (HMAC-SHA256 and Ed25519).
   - Zero-buffer SSE streaming proxy (`server/veronica/sseProxy.ts`) with abort propagation, cooperative run cancellation, and BFF HITL confirmation gating (`studio.policy.ts`).
   - Serves runtime non-secret config (`GET /api/config`), schema-validated pure-JSON UI capability manifests (`GET /api/config/ui-capabilities`), authenticated scope-clamped OpenAPI & BFF catalog discovery (`GET /api/dev/openapi` — fails closed to tenant-only OpenAPI + BFF routes + SSE events + SDK quick-start for non-platform-admins or when `BFF_ENABLE_PLATFORM_API=0`, and exposes full platform OpenAPI only to live-verified platform admins when `BFF_ENABLE_PLATFORM_API=1`), liveness probe (`GET /healthz`), static base64 Mermaid asset (`GET /diagram-library`), and optional split-origin `BFF_ENABLE_PLATFORM_API=0` hard-blocking of `/api/platform/*` while keeping `/tenant/*` accessible.

2. **End-User Workspace (`spa/studio/`)**:
   - Multi-session concurrent streaming, structured Decision Question Cards, drag/paste attachments, customizable model icons, sticky-scroll auto-follow, symmetric scroll gutters aligning the chat stream and floating composer, branch history graph, context diagnostics, and verified cryptographic session erasure.
   - **Projects Space (`/projects`)**: Multi-tenant project instructions, reference knowledge notes, default capabilities, and cross-session artifact aggregation.
   - **Unified 20-Format Preview, Office Studio & Governed Sharing**: Checkerboard stage backdrop, virtualized PDF viewer, streaming large-text and CSV/TSV viewers, Monaco CAS editor, Collabora Online / pure-Python OOXML Office Studio, dynamic watermarks, and read-only share links (`/share/:token`).
   - **Synchronous Theme & Locale Resolution**: Pure-SPA initial render resolves saved `locale` (`en` / `zh-CN`) and `theme` (`system` / `light` / `dark`) synchronously alongside pre-paint splitter CSS variables, preventing cold-load language and theme flashes.

3. **Tenant Console (`spa/tenant-console/`), Platform Control Plane (`spa/control-plane/`) & Built-In Developer Docs**:
   - **Tenant Console (`/tenant/*`)**: Dedicated self-service administration console for grants, governed modules & external MCP servers, tenant capabilities authoring, sandbox policies, preview & external storage policies, applications, audit snapshots, and tenant-scoped Developer Docs (`/tenant/api-docs`).
   - **Platform Control Plane (`/admin/*`)**: Pure cross-tenant platform operations for tenant lifecycle, platform capability entitlements, model providers/roles/offerings & dynamic routing, dynamic RBAC, budget freeze/recovery, hash-chained platform audit, and full-scope Developer Docs (`/admin/api-docs`).
   - **Zero-CDN Interactive Developer Docs ([ApiReferencePanel.tsx](components/shared/ApiReferencePanel.tsx))**: Mounted in both `/tenant/api-docs` (tenant scope, also linked from a role-gated footer shortcut in the Workspace sidebar) and `/admin/api-docs` (full platform scope), defaulting to a 4-chapter **Customization Guide** alongside the **Backend OpenAPI Reference** (instant search, tag/method filters, recursive `$ref` schema exploration, copyable Sig v2 cURL and BFF `fetch` snippets, one-click OpenAPI 3.1.0 JSON download matching `python3 -B -m veronica.cli export-openapi`) and **BFF Routes & SSE Protocol** catalog.

4. **Developer SDK & Layout-Stability Primitives**:
   - `apps/web/sdk/index.ts`: Pure-TypeScript, zero-React barrel exporting platform extension foundation primitives (host SDK, session documents/actions, scriptless preview, observability, and ZIP/media handoff), streaming continuation helpers (`streamingArtifacts`, `autoContinue`, `skillIntentRouting`), `uiCapabilityManifest`, `studioApi`, and `runtimeConfigClient`.
   - `apps/web/components/ui/stability.tsx`: Reusable `<ScrollViewport>`, `<PageCanvas>`, `<CardGrid>`, and `<MetricValue>` primitives enforcing stable scroll gutters, `minmax(0,1fr)` grids, `min-w-0` containment, and `tabular-nums`.

## Quickstart & Scripts

From `apps/web/`:

```bash
pnpm install
pnpm bootstrap
# Or boot with composable sandbox and themed Collabora Online:
node scripts/bootstrap.mjs --with-sandbox
```

Common package scripts:

| Command | Purpose |
| :--- | :--- |
| `pnpm dev` | Prepare assets + manifest, then run standalone BFF (`:3001`) + Vite SPA dev servers. |
| `pnpm dev:bff` / `pnpm dev:studio` / `pnpm dev:tenant-console` / `pnpm dev:control-plane` / `pnpm dev:public` | Start an individual BFF or SPA dev server. |
| `pnpm build` | Build `/diagram-library` asset, all 4 Vite 8 SPAs (`dist/{studio,tenant-console,control-plane,public-surfaces}`), and `dist/studio/ui-capabilities.manifest.json`. |
| `pnpm build:studio` / `pnpm build:tenant-console` / `pnpm build:control-plane` / `pnpm build:public` | Build a single isolated SPA bundle (supports split-origin `VITE_TENANT_CONSOLE_BASE=/` or `VITE_CONTROL_PLANE_BASE=/`). |
| `pnpm start` | Start the production standalone Node 26 BFF serving `/api/*`, `/healthz`, `/diagram-library`, and all mounted SPAs on `PORT` (default `3000`). |
| `pnpm typecheck` | Run TypeScript strict type checking (`tsc --noEmit`). |
| `pnpm test` | Run the full Node test suite (`node --test tests/*.test.ts`). |

## Customizing for Your Organization

1. **Downstream Extension Zone (`apps/web/extensions/`)**:
   - Register custom `StudioPlugin` entries, `/ext/<slug>` pages, branding, theme tokens, and i18n overrides in `apps/web/extensions/index.ts` (see [extensions/README.md](extensions/README.md)).
   - Add custom HITL-gated tool names in `apps/web/extensions/policy.ts` (`EXTENSION_HITL_APPROVAL_TOOLS`, zero React/DOM imports).
2. **Official Optional Plugin Packs (`apps/web/plugins/packs/`)**:
   - Opt into first-party vertical packs at build time via `VITE_VERONICA_PLUGIN_PACKS` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` remains supported as a fallback; default-off upstream). Example:
     ```bash
     VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
     ```
3. **Runtime Configuration (Zero Image Rebuilds)**:
   - Configure isolated HTML/SVG preview origin at runtime via `VERONICA_ISOLATED_PREVIEW_ORIGIN` (no build-time origin baking required; served to browsers via `GET /api/config`).
   - Deploy `node scripts/preview-server.ts` on a separate cross-site HTTPS origin with `STUDIO_ORIGIN` set to the exact Studio origin and TLS forwarding `/frame` only (never sharing cookies or auth headers).
   - Point Studio to a split-origin Control Plane via `CONTROL_PLANE_URL`. On customer-facing edges serving Studio + Tenant Console + Public Surfaces, disable `/api/platform/*` and unmount `/admin` via `BFF_ENABLE_PLATFORM_API=0` and `BFF_CONTROL_PLANE_DIST_DIR=""` (keeping `/tenant/*` and tenant-scoped `GET /api/dev/openapi` active). On internal VPN Control Plane nodes, mount only `BFF_CONTROL_PLANE_DIST_DIR` with `BFF_ENABLE_PLATFORM_API=1`.
4. **Authentication (`apps/web/server/auth/resolveAuthProvider.ts`)**:
   - Switch `STUDIO_AUTH_MODE=oidc` and configure `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI`, or provide a custom `AuthProvider`.

## Docker Compose Overlays

Run co-hosted alongside the root PostgreSQL stack without modifying root `compose.yaml`:

```bash
VERONICA_INTERSERVICE_SECRET='<at-least-16-char-secret>' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```

For enterprise split-origin isolation, run customer-facing Studio + Tenant Console + Public Surfaces with `/api/platform/*` hard-blocked and `/admin` unmounted, paired with the dedicated internal VPN Platform Control Plane overlay ([control-plane.yaml](../../deploy/compose/control-plane.yaml)):

```bash
# Customer-facing edge (dist/studio + dist/tenant-console + dist/public-surfaces on :3000)
BFF_ENABLE_PLATFORM_API=0 \
BFF_CONTROL_PLANE_DIST_DIR="" \
CONTROL_PLANE_URL='https://admin.corp.internal' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build

# Internal VPN Platform Control Plane (dist/control-plane only, BFF_ENABLE_PLATFORM_API=1, loopback :3002)
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/control-plane.yaml up --build
```

## Related Documentation

- [Web Developer Guide](../../docs/WEB_DEVELOPER_GUIDE.md) ([简体中文](../../docs/WEB_DEVELOPER_GUIDE.zh-CN.md))
- [Platform Extension Foundation](../../docs/PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md))
- [Extension SDK Guide](../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../docs/EXTENSION_SDK_GUIDE.zh-CN.md))
- [Deployment Guide](../../docs/DEPLOYMENT.md) ([简体中文](../../docs/DEPLOYMENT.zh-CN.md))
