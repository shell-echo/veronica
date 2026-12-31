<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Minimal Custom App Starter

A self-contained, copyable Vite 8 + React 19 + TypeScript single-page application (SPA) starter built directly against the Veronica Backend-for-Frontend (BFF) HTTP and Server-Sent Events (SSE) contract.

Use this template when you want a bespoke frontend shell outside the full Studio workspace while preserving Veronica's security boundaries (server-side Sig v2 signing, `HttpOnly` session cookies, CSRF protection, and runtime config discovery).

## Quick Start

1. Copy this directory into your own project workspace:
   ```bash
   cp -r apps/web/templates/minimal-app my-veronica-app
   cd my-veronica-app
   ```
2. Install dependencies with Node.js 26 and pnpm 12:
   ```bash
   pnpm install
   ```
3. Ensure the Veronica backend and standalone BFF are running (for example on `http://127.0.0.1:3000`), then start the Vite dev server:
   ```bash
   VERONICA_BFF_URL=http://127.0.0.1:3000 pnpm dev
   ```
4. Verify TypeScript and build a production static bundle:
   ```bash
   pnpm typecheck
   pnpm build
   ```
   Serve the resulting `dist/` directory behind the Veronica standalone BFF (`studioDir`) or an ingress proxy that routes `/api/*` and `/healthz` to the BFF on the same origin.

## BFF Contract Consumed

All requests stay same-origin against the Veronica BFF (`credentials: 'same-origin'`). Signing keys (`X-Veronica-Sig-Version: 2`) never enter browser code.

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/api/config` | `GET` | Load non-secret runtime configuration (`tenantConsoleUrl`, `controlPlaneUrl`, `platformApiEnabled`, `isolatedPreviewOrigin`) |
| `/api/auth/session` | `GET` | Inspect session status, active persona/OIDC provider, CSRF token, and BFF health |
| `/api/auth/login` | `POST` | Authenticate a local-dev persona (or redirect to `/api/auth/oidc/start` in OIDC mode) |
| `/api/auth/logout` | `POST` | Revoke the current BFF session (`X-Studio-Csrf-Token` required) |
| `/api/tenant/agent/grants` | `GET` | Discover an active budget grant for creating sessions |
| `/api/tenant/agent/sessions` | `GET`, `POST` | List or create governed agent sessions (`X-Studio-Csrf-Token` required on `POST`) |
| `/api/stream/agent/sessions/:sid/turns/stream` | `POST` | Stream real-time SSE turn events (`turn_start`, `text_delta`, `error`) with cooperative `AbortController` cancellation |

> **Development proxy note**: `vite.config.ts` sets `changeOrigin: false` when proxying `/api` to `VERONICA_BFF_URL`. Keeping the original `Host` aligned with the browser `Origin` preserves the BFF's `verifySameOrigin` CSRF guard without weakening production security headers.

## Structural UI Stability Built In

This starter implements the structural layout stability invariants documented in [Web Developer Guide](../../../../docs/WEB_DEVELOPER_GUIDE.md):

- **Synchronous pre-mount theme & locale**: `index.html` resolves persisted theme (`light`/`dark`) and locale (`en`/`zh-CN`) before React mounts, avoiding cold-load icon flashes and text-width reflows.
- **Reserved scroll gutters**: `.scroll-viewport` (`scrollbar-gutter: stable`) and `.scroll-viewport-symmetric` (`scrollbar-gutter: stable both-edges`) prevent horizontal layout shifts when content crosses viewport height.
- **Contained grid tracks & tabular counters**: `minmax(0, ...)` grid tracks, `min-w-0` + `overflow: hidden` containers, `tabular-nums` live status counters, explicit `loading | error | ready` states, and narrow CSS property transitions (zero `transition-all`).

## Directory Layout

- `index.html` — HTML shell with synchronous pre-mount theme and locale bootstrap
- `vite.config.ts` — Vite 8 config using native Oxc automatic JSX and same-origin BFF dev proxy
- `tsconfig.json` — Strict TypeScript configuration (`noEmit: true`, `moduleResolution: "bundler"`)
- `src/veronicaClient.ts` — Framework-free Web Fetch + incremental SSE client on the Veronica BFF contract
- `src/App.tsx` — Minimal bilingual session and streaming turn UI
- `src/styles.css` — Light/dark OKLCH tokens and layout-stability styles
- `src/main.tsx` — React 19 entry point

## Related Documentation

- [Web Developer Guide](../../../../docs/WEB_DEVELOPER_GUIDE.md) ([简体中文](../../../../docs/WEB_DEVELOPER_GUIDE.zh-CN.md))
- [Extension SDK Guide](../../../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../../../docs/EXTENSION_SDK_GUIDE.zh-CN.md))
- [Unified Two-Mode Browser & Local Browser Connector Architecture](../../../../docs/BROWSER_CONNECTOR_ARCHITECTURE.md) ([简体中文](../../../../docs/BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md))
