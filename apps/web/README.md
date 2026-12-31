# Veronica Web Studio & Enterprise Control Plane

An out-of-the-box, customizable four-SPA web suite and standalone Backend-for-Frontend (BFF) for Veronica — built on **Node.js 26 Active LTS**, **Vite 8**, **React 19**, **React Router 8**, **TypeScript 7**, **Tailwind CSS v4**, and **shadcn/ui** (OKLCH Light/Dark tokens + Radix UI).

<table>
  <tr>
    <td width="50%">
      <strong>User Workspace (<code>/chat</code>)</strong><br/>
      <img src="../../docs/assets/studio-workspace.png" alt="Veronica User Workspace" />
    </td>
    <td width="50%">
      <strong>Tenant Console (<code>/tenant</code>)</strong><br/>
      <img src="../../docs/assets/studio-tenant-console.png" alt="Veronica Tenant Console" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Platform Control Plane (<code>/admin</code>)</strong><br/>
      <img src="../../docs/assets/studio-control-plane.png" alt="Veronica Platform Control Plane" />
    </td>
    <td width="50%">
      <strong>Built-In Developer Docs (<code>/tenant/api-docs</code>)</strong><br/>
      <img src="../../docs/assets/studio-developer-docs.png" alt="Veronica Built-In Developer Docs" />
    </td>
  </tr>
</table>

> **Architectural Boundary**: All JavaScript/TypeScript dependencies live exclusively inside `apps/web/`. The Veronica Python kernel (`pyproject.toml`), Go Witness (`tools/witness_go/go.mod`), and standalone Node 26 BFF (`server/standalone/**` + `server/api/**`) carry zero third-party runtime dependencies, and the built-in zero-CDN workbench remains available at `GET /ui`.

---

## Four Isolated SPAs + Standalone Node 26 BFF

`apps/web/` compiles into **four independent Vite 8 SPAs** matching the **User → Tenant → Platform** identity hierarchy (plus anonymous public surfaces). Serve them co-hosted behind one Node 26 BFF (`server/standalone/cli.ts`) or deploy them across separate origins:

| SPA Bundle | Config & Entry | Base & Output | Primary Routes | Isolation Rule |
| :--- | :--- | :--- | :--- | :--- |
| **User Workspace** | `vite.studio.config.ts` (`spa/studio/`) | `/` (`dist/studio/` + `ui-capabilities.manifest.json`) | `/`, `/chat`, `/workspace`, `/projects`, `/capabilities`, `/library`, `/ext/:slug` | Zero imports from `components/admin/**` or `components/tenant/**`; `/ext/:slug` enforces RBAC before lazy-mounting. |
| **Tenant Console** | `vite.tenant-console.config.ts` (`spa/tenant-console/`) | `/tenant/` (`dist/tenant-console/`, split-origin `VITE_TENANT_CONSOLE_BASE=/`) | `/tenant`, `/tenant/{grants,modules,capabilities,sandboxes,preview,applications,snapshots,api-docs}` | Zero platform ops code or `/api/platform/*` calls; safe on customer edges with `BFF_ENABLE_PLATFORM_API=0`. |
| **Platform Control Plane** | `vite.control-plane.config.ts` (`spa/control-plane/`) | `/admin/` (`dist/control-plane/`, split-origin `VITE_CONTROL_PLANE_BASE=/`) | `/admin`, `/admin/{tenants,capabilities,providers,rbac,budget,audit,api-docs}` | Pure cross-tenant ops lockable behind internal VPN (`BFF_ENABLE_PLATFORM_API=1`); legacy `/admin/*` tenant URLs redirect to `/tenant/*`. |
| **Public Surfaces** | `vite.public-surfaces.config.ts` (`spa/public-surfaces/`) | `/_public/` (`dist/public-surfaces/`) | `/share/:token`, `/p/:token` | Ultra-thin anonymous bundle; `/p/*` enforces `no-referrer`, `no-store`, and `noindex`. |

---

## What Is Included

### 1. Standalone Pure-Node 26 BFF (`server/standalone/` & `server/api/`)
- **Zero Runtime Dependencies**: Executes TypeScript directly on Node 26 (`server/standalone/cli.ts`).
- **Session, CSRF & OIDC**: HMAC-signed `HttpOnly; SameSite=Lax` cookies, per-session CSRF checks, OIDC PKCE + native `node:crypto` JWKS (`RS256`/`ES256`/`EdDSA`), and immediate eviction on RBAC `policy_version` rotation or tenant archival (`410`).
- **Upstream Signing & Streaming**: Signs every Veronica call server-side with `X-Veronica-Sig-Version: 2` (HMAC or Ed25519), proxies zero-buffer SSE with disconnect cancellation, and enforces BFF HITL tool gating (`studio.policy.ts`).
- **Runtime Config & API Discovery**: Serves `GET /api/config`, pure-JSON `GET /api/config/ui-capabilities`, scope-clamped `GET /api/dev/openapi` (stripping `/v1/platform/*` for non-platform callers or when `BFF_ENABLE_PLATFORM_API=0`), `/healthz`, and `/diagram-library`.

### 2. End-User Workspace (`spa/studio/`)
- Multi-session concurrent SSE streaming, interactive decision cards, drag/paste attachments, branch history graph, verifiable session erasure, and synchronous theme/locale initialization (zero cold-load flash).
- **Projects (`/projects`)**: Project instructions, knowledge notes, default skills, and cross-session artifact aggregation.
- **20-Format Preview & Office Studio**: Unified checkerboard stage, virtualized PDF viewer, large-text/CSV viewers, Monaco CAS editor, Collabora Online / pure-Python OOXML editing, watermarks, and read-only sharing (`/share/:token`).

### 3. Tenant Console, Control Plane & Built-In Developer Docs
- **Tenant Console (`/tenant/*`)**: Grants, modules & external MCP, tenant capabilities, sandboxes, preview/storage policies, applications, snapshots, and tenant-scoped Developer Docs (`/tenant/api-docs`).
- **Platform Control Plane (`/admin/*`)**: Tenant lifecycle, platform capability entitlements, model providers/roles/offerings & dynamic routing, dynamic RBAC, budgets, audit ledger, and full-scope Developer Docs (`/admin/api-docs`).
- **Zero-CDN Developer Docs ([ApiReferencePanel.tsx](components/shared/ApiReferencePanel.tsx))**: Opens on a 4-chapter **Customization Guide** alongside the interactive **Backend OpenAPI Reference** (search, recursive `$ref` schemas, copyable cURL/BFF snippets, JSON export matching `veronica.cli export-openapi`) and **BFF Routes & SSE Protocol** catalog.

### 4. Developer SDK & Layout-Stability Primitives
- `apps/web/sdk/index.ts`: Pure-TypeScript, zero-React barrel exporting extension foundation primitives, streaming helpers, `uiCapabilityManifest`, `studioApi`, and `runtimeConfigClient`.
- `apps/web/components/ui/stability.tsx`: Reusable `<ScrollViewport>`, `<PageCanvas>`, `<CardGrid>`, and `<MetricValue>` primitives preventing horizontal scrollbar jumps and layout shift.

---

## Quickstart & Scripts

From `apps/web/`:

```bash
pnpm install
pnpm bootstrap
# Or boot with composable sandbox and themed Collabora Online:
node scripts/bootstrap.mjs --with-sandbox
```

| Command | Purpose |
| :--- | :--- |
| `pnpm dev` | Prepare assets + manifest, then run standalone BFF (`:3001`) + Vite SPA dev servers. |
| `pnpm dev:bff` / `pnpm dev:studio` / `pnpm dev:tenant-console` / `pnpm dev:control-plane` / `pnpm dev:public` | Start a single BFF or SPA dev server. |
| `pnpm build` | Build `/diagram-library`, all 4 Vite 8 SPAs, and `dist/studio/ui-capabilities.manifest.json`. |
| `pnpm build:studio` / `pnpm build:tenant-console` / `pnpm build:control-plane` / `pnpm build:public` | Build one isolated SPA (supports split-origin `VITE_TENANT_CONSOLE_BASE=/` or `VITE_CONTROL_PLANE_BASE=/`). |
| `pnpm start` | Start the production standalone Node 26 BFF on `PORT` (default `3000`). |
| `pnpm typecheck` / `pnpm test` | Run strict TypeScript typecheck and Node unit tests (`node --test tests/*.test.ts`). |

---

## Customizing for Your Organization

1. **Extension Zone (`apps/web/extensions/`)**: Register custom plugins, `/ext/<slug>` pages, branding, theme tokens, and i18n overrides in `extensions/index.ts` ([guide](extensions/README.md)), and add HITL-gated tool names in `extensions/policy.ts` (zero React/DOM imports).
2. **Official Optional Plugin Packs (`apps/web/plugins/packs/`)**: Default-off upstream; opt in at build time via `VITE_VERONICA_PLUGIN_PACKS`:
   ```bash
   VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note pnpm build
   ```
3. **Runtime Config (Zero Rebuilds)**: Set `VERONICA_ISOLATED_PREVIEW_ORIGIN` (serving `node scripts/preview-server.ts` on a separate cookieless HTTPS origin with matching `STUDIO_ORIGIN`), `CONTROL_PLANE_URL`, and `BFF_ENABLE_PLATFORM_API` at container runtime.
4. **Enterprise SSO**: Switch `STUDIO_AUTH_MODE=oidc` and configure `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI` (see `server/auth/resolveAuthProvider.ts`).

---

## Docker Compose Overlays

### Co-Hosted Same-Origin (Default)

```bash
VERONICA_INTERSERVICE_SECRET='<at-least-16-char-secret>' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```

### Split-Origin Enterprise Isolation (Customer Edge + Internal VPN Control Plane)

```bash
# Customer edge (Studio + Tenant Console + Public Surfaces; /api/platform/* hard-blocked, /admin unmounted)
BFF_ENABLE_PLATFORM_API=0 \
BFF_CONTROL_PLANE_DIST_DIR="" \
CONTROL_PLANE_URL='https://admin.corp.internal' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build

# Internal VPN Control Plane (dist/control-plane only, loopback :3002)
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/control-plane.yaml up --build
```

---

## Related Documentation

- [Web Developer Guide](../../docs/WEB_DEVELOPER_GUIDE.md) ([简体中文](../../docs/WEB_DEVELOPER_GUIDE.zh-CN.md))
- [Platform Extension Foundation](../../docs/PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](../../docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md))
- [Extension SDK Guide](../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../docs/EXTENSION_SDK_GUIDE.zh-CN.md))
- [Deployment Guide](../../docs/DEPLOYMENT.md) ([简体中文](../../docs/DEPLOYMENT.zh-CN.md))
