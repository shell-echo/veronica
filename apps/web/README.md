# Veronica Web Studio & Enterprise Control Plane Template

An out-of-the-box, customizable Web Studio and Enterprise Multi-Tenant Control Plane template built on **Node.js 26 Active LTS**, Next.js 16 App Router, React 19, TypeScript 7, Tailwind CSS v4, and **shadcn/ui** (New York style, OKLCH Light/Dark theme tokens, Radix UI primitives, and `components.json` ready for `npx shadcn@latest add`).

<table>
  <tr>
    <td width="50%">
      <strong>Governed Agent Workspace (<code>/workspace</code>)</strong><br/>
      <img src="../../docs/assets/studio-workspace.png" alt="Veronica Web Studio Workspace" />
    </td>
    <td width="50%">
      <strong>Enterprise Control Plane (<code>/admin</code>)</strong><br/>
      <img src="../../docs/assets/studio-control-plane.png" alt="Veronica Enterprise Control Plane" />
    </td>
  </tr>
</table>

> **Architectural Boundary**: All JavaScript/TypeScript dependencies live exclusively inside `apps/web/`. The Veronica Python kernel (`pyproject.toml`) and Go Witness (`tools/witness_go/go.mod`) remain strictly zero-external-dependency, and the built-in zero-CDN diagnostic workbench remains available at Veronica `GET /ui`.

## What Is Included

1. **Secure Server-Side BFF (`server/`)**:
   - Browser authenticates via HMAC-signed `HttpOnly; SameSite=Lax` session cookie (`Secure` enforced in production) with Origin & per-session CSRF token validation on all mutations and independent tenant/platform RBAC `policy_version` session eviction (including immediate eviction on role revocation or tenant archival `410`).
   - Built-in **OIDC Authorization Code + PKCE (S256)** routes (`/api/auth/oidc/start`, `/api/auth/oidc/callback`) backed by a pure-Node `node:crypto` **JWKS ID token verifier** (`RS256`, `ES256`, `EdDSA`) with strict `alg`/`kty`/`crv`/`jwk.alg`/`azp`/`nonce` binding, discovery issuer/HTTPS checks, and `userinfo.sub === id_token.sub` verification.
   - Upstream Veronica requests are signed strictly server-side with `X-Veronica-Sig-Version: 2` (supports both **HMAC-SHA256** and **Ed25519** using Node's built-in `node:crypto`).
   - Browser-supplied `X-Veronica-*` identity headers are never trusted; `(tenant_id, principal_id)` is bound from the verified session.
   - Zero-buffer SSE streaming proxy (`server/veronica/sseProxy.ts`) with disconnect abort propagation, cooperative cancellation (`/agent/runs/{run_id}/cancel`), and fail-closed server-side HITL tool approval enforcement (`studio.policy.ts`).

2. **End-User Workspace (`/workspace`)**:
   - Session management (create, search, BP03R2 cryptographic session erasure).
   - Live SSE streaming conversation with stop/cancel, **safe Markdown + syntax-highlighted code blocks + tables**, explicit model or **Auto-Route (Control Plane Rules + dynamically discovered `task_tag` + pre-flight route preview)** selector with live execution receipts, admitted B08 governed module tool toggles, and a session-scoped **Human-in-the-Loop (HITL) Tool Approval Gate** enforced both in UI (`studio.config.ts`) and fail-closed server-side in `/api/stream/[...path]` (`403 hitl-approval-required` without `X-Studio-Hitl-Approved: 1`, configured via `studio.policy.ts` / `STUDIO_HITL_APPROVAL_TOOLS`).
   - Tabbed DeerFlow-style Inspector: **Visual Branching Tree Graph** (`/tree` + `/branch` CAS fork/switch), **Artifacts Panel** (automatic extraction, `sandbox=""` + `referrerPolicy="no-referrer"` + strict CSP `default-src 'none'` HTML/SVG preview, one-click file download), live **BP03 budget meter**, and **plugin-extensible tool result inspector**.

3. **Two-Tier Enterprise Control Plane (`/admin`)**:
   - **Platform Plane** (`/v1/platform/*`, strictly fail-closed & Sig v2 enforced): Tenant Registry & Lifecycle (`active` / `suspended` HTTP 423 / `archived` HTTP 410), **Model Providers (with durable multi-replica circuit-breaker badges & audited one-click reset), Extensible Model Role Registry, Model Offerings Catalog (`tier`/cost/latency + multi-replica converged live P50/P95 telemetry), Governed Deterministic Auto-Routing Rules (with inline CAS editing) + Evaluator, Zero-PII Routing Analytics KPIs & Decision Ledger, & CT42 Multi-Dimensional Role Routing Simulator** (OpenAI / DeepSeek / vLLM / Ollama / stub, env-var API key references only + live health probes + built-in 6 positioning roles + unlimited dynamic custom roles + deterministic policy/fallback simulation), Dynamic RBAC Policy Editor (version CAS + anti-lockout guards), BP03R1 Budget Recovery & Freeze controls, and Hash-Chained Platform Audit Ledger + Health telemetry.
   - **Tenant Plane** (`/v1/tenants/{tenant_id}/*`): BP03 Agent Grants issuance/revocation, B08 Governed Module lifecycle (`admit` / `deprecate` / `revoke`), and tamper-evident Audit Snapshot downloads.

4. **Multi-Language i18n & System-Following Theme**:
   - Built-in **English (`en`)** and **Simplified Chinese (`zh-CN`)** localization (`lib/i18n/`) with browser language auto-detection, one-click header toggle persisted in `localStorage`, compile-time key parity, and automated unit-test parity verification. Adding another locale only requires adding a typed catalog file under `lib/i18n/` and registering it in `lib/i18n/index.ts`.
   - **System-following Light/Dark theme** (`lib/theme/ThemeProvider.tsx`) defaulting to OS `prefers-color-scheme` with a zero-flash pre-hydration script, live OS theme change tracking, and a 3-state manual toggle (`System` / `Light` / `Dark`) persisted in `localStorage`.

## One-Command Local Quickstart (Dev Mode)

From `apps/web/`:

```bash
pnpm install
pnpm bootstrap
```

`pnpm bootstrap` starts a local Veronica runtime with an ephemeral HMAC secret and demo Platform/Tenant RBAC policies, seeds demo tenant `acme`, admits all 4 built-in B08 modules, issues starter grants, and starts the Web Studio on `http://127.0.0.1:3000`. Press `Ctrl+C` to stop and clean up all temporary state.

## Customizing for Your Organization

Most teams only need to edit two files:

1. **`apps/web/studio.config.ts`**:
   - Change `branding` (`productName`, `tagline`, `logoText`, `accentColor`).
   - Register custom `plugins` (custom navigation tabs with required RBAC permissions, custom tool-result renderers with runtime schema validation, and theme tokens).
2. **`apps/web/server/auth/resolveAuthProvider.ts`**:
   - Switch `STUDIO_AUTH_MODE=oidc` and configure `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI` (or plug in a custom `AuthProvider` implementation).

## Docker Compose Overlay

Run alongside the root Option A3 PostgreSQL stack without modifying root `compose.yaml`:

```bash
VERONICA_INTERSERVICE_SECRET='<at-least-16-char-secret>' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```
