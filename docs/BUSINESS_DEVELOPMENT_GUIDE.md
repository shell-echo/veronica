# Business Secondary Development & Upstream Upgrade Specification

This guide defines the official engineering contract for teams building custom vertical products or enterprise applications on top of Veronica while keeping **upstream upgrades low-friction** and preserving customizations across releases.

---

## 1. Core vs. Extension Ownership Boundaries

Veronica separates **Upstream Core** (maintained by the Veronica project) from **Downstream Extension Zones** (owned by your team). Keeping downstream modifications strictly inside the extension zones minimizes merge conflicts during `git merge upstream/main`.

| Path / Layer | Owner | Modification Rule | Upgrade Expectation |
| :--- | :--- | :--- | :--- |
| `spec/`, `src/veronica/`, `modules/`, `tools/witness_go/` | Upstream Core | **Read-only** in downstream repos (contribute generic fixes upstream via PR) | Clean upstream merges |
| `apps/web/spa/`, `apps/web/styles/`, `apps/web/components/`, `apps/web/sdk/`, `apps/web/server/`, `apps/web/plugins/`, `apps/web/studio.config.ts`, `apps/web/studio.policy.ts` | Upstream Core | **Read-only** in downstream repos | Clean upstream merges when upgrading Web Studio |
| `apps/web/extensions/index.ts` | Downstream | **CI-checked empty stub upstream**: register branding, plugins, skills, artifact renderers, custom pages, theme tokens, and copy overrides | Upstream CI tests assert this stub stays empty; TypeScript typechecking and startup validation catch any contract changes |
| `apps/web/extensions/policy.ts` | Downstream | **CI-checked empty stub upstream**: declare server-enforced additive HITL tool names (`EXTENSION_HITL_APPROVAL_TOOLS`) | Imported by both BFF route handlers and client UI; strictly additive over core defaults |
| `apps/web/extensions/**` | Downstream | Place all custom business plugins, UI components, renderers, and extension pages here | Reserved for downstream code |
| `extensions/modules/<name>/` | Downstream | Place custom governed Python extension modules here and load via `VERONICA_EXTRA_MODULES_DIR` | Reserved for downstream code; fail-closed anti-shadowing protects built-in `modules/` and peer roots |
| Runtime Control Plane (SQLite / PostgreSQL + env vars) | Operations / Tenant Admin | Manage tenants, RBAC bindings, Model Provider Registry, dynamic model routing rules, budget grants, and module admissions dynamically via `/v1/platform/*` and `/admin` | Zero code changes required; survives upgrades via persistent state |

---

## 2. Choosing an Integration & Upgrade Mode

Pick the integration depth that matches your requirements:

### Mode A: Fork + Extension Overlay (Recommended for Custom Branded Products)

Best when you want a custom-branded Web Studio, custom skills/slash commands, custom artifact preview renderers, extra `/ext/<slug>` pages, and custom governed backend extension modules while continuously pulling upstream improvements.

1. Fork or clone Veronica and configure the upstream remote:
   ```bash
   git remote add upstream <upstream-veronica-repo-url>
   git fetch upstream
   ```
2. Put all frontend customizations strictly inside `apps/web/extensions/**`.
3. Put all custom governed backend extension modules strictly inside `extensions/modules/**` and set `VERONICA_EXTRA_MODULES_DIR=./extensions/modules` (or an absolute container mount path).
4. Configure models, routing policies, RBAC, and tenants via environment variables and Control Plane APIs (`/admin` or `/v1/platform/*`).

### Mode B: Zero-Fork Runtime Mount (Recommended for Operations-Driven Deployments)

Best when you run upstream Veronica container images unchanged and only inject capabilities at runtime:

- Mount custom governed extension modules read-only into the container (for example `/opt/veronica/ext-modules`) and set `VERONICA_EXTRA_MODULES_DIR=/opt/veronica/ext-modules`.
- Attach external tools via MCP (`HTTP` or `stdio`) without modifying Veronica source code.
- Configure providers, dynamic model routing rules, tenant budgets, and RBAC through `/v1/platform/*`.
- Upgrade by bumping the upstream container image tag.

### Mode C: Independent Application via Governed APIs

Best when you maintain a completely separate frontend or backend service and treat Veronica as a governed Agent Runtime & Control Plane:

- Call Veronica over `X-Veronica-Sig-Version: 2` (Ed25519 or HMAC), OpenAI Chat Completions (`/v1/tenants/{tenant}/openai/v1/chat/completions`), OpenAI Responses (`/v1/tenants/{tenant}/openai/v1/responses`), or MCP JSON-RPC.
- Upgrades happen independently on the Veronica service boundary with no shared frontend source tree.

---

## 3. Frontend Customization Contract (`StudioExtension`)

Do **not** edit `apps/web/studio.config.ts`, `apps/web/studio.policy.ts`, `apps/web/spa/**`, or `apps/web/server/**`. Instead, edit only the extension entry points under `apps/web/extensions/` (or copy the standalone starter in `apps/web/templates/minimal-app/` for a completely bespoke SPA).

### 3.1 Registering Plugins, Branding, Copy, and Custom Pages (`apps/web/extensions/index.ts`)

```tsx
import { defineStudioExtension } from '@/plugins/registry';
import { customDomainPlugin } from './customDomainPlugin';
import { CustomExtensionView } from './CustomExtensionView';

export const studioExtension = defineStudioExtension({
  branding: {
    productName: 'Example Governed Studio',
    tagline: 'Governed Multi-Tenant Agent Workspace',
    logoText: 'E',
    accentColor: '#2563eb',
    accentMuted: 'rgba(37, 99, 235, 0.14)',
  },
  // Set to false to hide all upstream starter templates, or use `disabledStarterSkillIds`
  // (e.g. `['skill.template.deck']`) to replace individual built-in starter skills selectively.
  includeStarterTemplates: true,
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [customDomainPlugin],
  pages: [
    {
      slug: 'overview',
      title: { en: 'Overview', 'zh-CN': '扩展总览' },
      description: { en: 'Tenant summary and workflow status.', 'zh-CN': '租户摘要与工作流运行状态。' },
      // Mandatory fail-closed RBAC permission key checked before rendering
      permission: 'agent:grant:read',
      showInNav: true,
      // Optional: use `'fullscreen-studio'` to lock viewport height and remove the default outer header
      layout: 'fullscreen-studio',
      // Prefer the sanitized `sessionSummary` DTO (strips `csrfToken` and `tenantId`) + typed `searchParams`
      render: ({ sessionSummary, searchParams, locale }) => (
        <CustomExtensionView
          sessionSummary={sessionSummary}
          searchParams={searchParams}
          locale={locale}
        />
      ),
    },
  ],
  i18nOverrides: {
    en: { 'shell.subtitle': 'Example Governed Harness' },
    'zh-CN': { 'shell.subtitle': '示例受治理工作台' },
  },
  themeTokens: {
    '--studio-accent': '#2563eb',
  },
});
```

#### Automatic Validation & Fail-Closed Rules

- **Compile-Time & Startup Contract Validation**: `defineStudioExtension` and `applyStudioExtension` leverage TypeScript typechecking (`pnpm typecheck`) plus fail-closed startup validation so any incompatible field or schema change fails fast during build or startup.
- **Fail-Closed RBAC-Gated Custom Pages (`/ext/<slug>`)**: Every entry in `pages` is automatically mounted at `/ext/<slug>` inside the Studio SPA (`apps/web/spa/studio/App.tsx`). Before lazy-loading or mounting the extension component (`apps/web/components/extensions/ExtensionSlugClient.tsx` with an isolated `ExtensionPageErrorBoundary`), the route guard verifies live `/api/auth/session` permissions (backed by BFF Sig v2 `/rbac/whoami` + `/v1/platform/whoami`) and fails closed on missing or unverified permissions. Slugs must match `^[a-z0-9][a-z0-9_-]{0,47}$`, must be unique, and **must declare a non-empty `permission`**. Extension pages should consume `sessionSummary` (`StudioPageSessionSummary`, which strips `csrfToken` and `tenantId`) and `searchParams` (`sessionId`, `branchLeafId`, `artifactId`, `raw`); legacy `sessionInfo` remains passed solely for backward compatibility. Note: never embed secrets or static confidential data in client component bundles; all sensitive data must still be fetched through authorized backend APIs.
- **Plugin Uniqueness**: Plugin IDs, skill IDs, slash commands, artifact renderer IDs, tool renderer IDs, and inspector panel IDs are validated fail-closed for safe formats and global uniqueness.

### 3.2 Server-Enforced HITL Tool Policy (`apps/web/extensions/policy.ts`)

To require explicit Human-in-the-Loop approval before a custom tool or governed extension module executes, add its tool name to `apps/web/extensions/policy.ts`:

```ts
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [
  'custom_write_module',
  'custom_export_module',
];
```

Keep `apps/web/extensions/policy.ts` strictly free of React, JSX, or browser DOM imports. The server-side stream proxy (`apps/web/server/api/stream/[...path]/route.ts`), the non-streaming tenant BFF proxy (`apps/web/server/api/tenant/[...path]/route.ts` covering `/turns`, `/openai/v1/*`, `/modules/{module_dir}/invoke`, `/mcp`, `/sandbox/exec`, `/sandbox/files`, `/uploads`, `/sandbox/capabilities/{cap}/ensure` and `/sandbox/grants` with `access_mode: 'control'`, and `/computer/connections`, `/computer/connections/{cid}/mode`, and `/computer/control`), the session endpoint (`GET /api/auth/session`), and the client UI (`apps/web/studio.config.ts`) all resolve the active gate via `resolveHitlApprovalTools()`.

Upstream `apps/web/studio.policy.ts` separates tiered defaults from the optional strict sandbox profile:

- **`DEFAULT_HITL_APPROVAL_TOOLS` (always preserved additively)**: `workspace_search_module`, `json_policy_eval_module`, `sandbox_takeover`, `sandbox_web_preview_interact`.
- **`STRICT_SANDBOX_HITL_TOOLS` (opt-in via `STUDIO_HITL_APPROVAL_TOOLS=strict` or individual tool names)**: `sandbox_exec`, `sandbox_python`, `sandbox_write_file`, `sandbox_str_replace`, `present_files`.

Even when `STUDIO_HITL_APPROVAL_TOOLS` is set at runtime, `DEFAULT_HITL_APPROVAL_TOOLS` and `EXTENSION_HITL_APPROVAL_TOOLS` are always merged additively.

> **Honesty Boundary**: The current BFF HITL route gate checks the `X-Studio-Hitl-Approved: 1` client confirmation header alongside server-enforced session auth, CSRF, and Veronica RBAC. Server-issued single-use cryptographic `approval_token` enforcement with SoD is implemented at the backend (`CAP-03`, `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS` / `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL`), while full Web UI cutover from the BFF confirmation header to server `action_approval` dialogs remains an open qualification item (see [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md)).

---

## 4. Backend Custom Governed Modules (`VERONICA_EXTRA_MODULES_DIR`)

Do **not** place downstream custom modules inside the upstream `modules/` directory. Place them in `extensions/modules/<module_dir>/` (or an external mounted directory) and pass the directory via `VERONICA_EXTRA_MODULES_DIR`.

### 4.1 Directory Layout & Configuration

```text
extensions/
  modules/
    custom_example_module/
      manifest.json
      module.py
```

Multiple directories may be provided using the platform path separator (`:` on Linux/macOS, `;` on Windows):

```bash
export VERONICA_EXTRA_MODULES_DIR="/app/extensions/modules"
```

### 4.2 Security & Isolation Invariants

`GovernedModuleHost` enforces the exact same security invariants on extension modules as on built-in modules:

1. **Cross-Root Anti-Shadowing (Fail-Closed)**: No extension module may share a directory name or `module_id` with any built-in module in `modules/` or with another directory across any `VERONICA_EXTRA_MODULES_DIR` root. Collisions fail closed during both `load_manifest()` (blocking direct `admit_and_activate()`) and `list_modules()`.
2. **Symlink & Path-Traversal Rejection**: Symlinked `VERONICA_EXTRA_MODULES_DIR` root entries, module directories, `manifest.json` files, or entrypoints — as well as any module path escaping its root directory after canonical resolution — are rejected fail-closed. Module entrypoints are compiled directly from SHA-256-verified source bytes (never loaded from `.pyc` bytecode caches).
3. **SHA-256 Digest Admission**: Extension modules are **never auto-admitted**. A tenant administrator must explicitly admit the module via `POST /v1/tenants/{tenant_id}/modules/{module_dir}/admit` (or `/admin`), which verifies `manifest.json`'s canonical `manifest_digest` and `entrypoint_sha256` server-side and commits the admitted digest to the capability contract `FormalAdmissionStore` before any Agent turn or WorkOrder can invoke it.
4. **Provenance Visibility**: `GET /v1/tenants/{tenant_id}/modules` labels every discovered module with `"source": "builtin"` or `"source": "extension"`.
5. **Subprocess Isolation Default**: Extension modules run in stripped-environment subprocess isolation with timeouts, output caps, and process-group reaping by default. Hostile untrusted third-party code still requires an external container or microVM boundary (such as `shell-echo/sandbox`).

---

## 5. Upstream Upgrade SOP

Follow this repeatable procedure whenever a new upstream Veronica release is available:

### Step 1: Review Upstream Changes & Contracts

```bash
git fetch upstream
git log HEAD..upstream/main --oneline
```

Review any interface changes in `apps/web/plugins/registry.ts` or `spec/contract/`.

### Step 2: Merge Upstream Cleanly

```bash
git checkout -b chore/upgrade-veronica
git merge upstream/main
```

Keeping downstream edits isolated inside `apps/web/extensions/**` and `extensions/modules/**` prevents edits to upstream core paths and avoids routine merge conflicts. Run `pnpm typecheck` immediately after merging to catch any updated extension types.

### Step 3: Verify Compatibility & Run Full Regressions

1. **Backend Python Suite** (with `-B` to avoid bytecode pollution):
   ```bash
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"
   ```
2. **Go Offline Witness Suite**:
   ```bash
   (cd tools/witness_go && go vet ./... && go test -count=1 ./...)
   ```
3. **Web Studio Tests, Typecheck & Production Build**:
   ```bash
   (cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
   ```
4. **Module Admission Check**: If any custom governed extension module under `extensions/modules/` was updated, recompute its manifest digest and re-admit via the tenant governance API.
5. **Staging Rollout**: Verify `/health`, `/ready`, `/workspace`, `/admin`, all custom `/ext/<slug>` routes, and HITL gating before promoting to production.

---

## 6. Governance & Security Redlines

Downstream customizations **must never** violate Veronica's core authority and governance invariants:

- **Never weaken HITL defaults**: `EXTENSION_HITL_APPROVAL_TOOLS` and `STUDIO_HITL_APPROVAL_TOOLS` are strictly additive. Upstream sandbox and policy-evaluation tools remain enforced in both the server BFF and Workspace UI.
- **Never bypass RBAC or Sig v2**: Custom pages (`/ext/<slug>`), inspector panels, and plugin navigation items must always declare explicit permissions checked fail-closed; server-to-runtime calls must always flow through the authenticated Sig v2 BFF or signed client.
- **Never bypass Agent Grant & Budget Governance or Verified Session Erasure**: All custom Agent turns and skills must execute through Veronica's governed turn endpoints so pre-call budget reservations, circuit breaking, and full-tree erasure tombstones remain intact.
- **Never tamper with governance or maturity markers**: Keep formal governance artifacts under `plans/` and honest runtime maturity flags untouched.
- **Keep upstream core domain-neutral**: Generic harness improvements belong in upstream PRs; vertical domain logic, proprietary prompts, and custom branding belong exclusively in your downstream extension zones.

---

## Related Guides

- [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) ([简体中文](WEB_DEVELOPER_GUIDE.zh-CN.md)) — complete developer manual for customizing Veronica Web as an application template, Control Plane vs. App boundaries, BFF + SSE wire protocol, UI layout stability invariants, and co-hosted vs. split-origin deployment.
- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) — TypeScript/HTTP/JSON recipes for `StudioPluginHost` (`CAP-02`), CAS documents & server HITL actions (`CAP-03`), CoW streaming (`CAP-04`), compiler-scoped scriptless preview & QR primitives (`CAP-05`), governed extension modules (`CAP-07`), declarative external skills (`CAP-08`), and ZIP/media handoff (`CAP-14`).
- [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) — authoritative ledger of `CAP-01`–`CAP-14` platform capabilities and verification scope.
- [Unified Two-Mode Browser & Local Browser Connector Architecture](BROWSER_CONNECTOR_ARCHITECTURE.md) ([简体中文](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md)) — architecture specification and platform intake proposal for Mode 1 cloud sandbox browsing vs. Mode 2 local MV3 user-browser connector.
- [Extensible Workspace Plugins & Security Sandbox Guide](PLUGIN_AND_SANDBOX_GUIDE.md) — `StudioPlugin` authoring, `veronica-followup` protocol, `shell-echo/sandbox` integration, and autonomous sandbox tool loops.
- [Architecture](ARCHITECTURE.md) — System layers, RBAC permission matrix, and persistence boundaries.
- [Deployment & Operations](DEPLOYMENT.md) — Containerized deployments, PostgreSQL 18 HA, Ed25519 key rotation, and Kubernetes manifests.
