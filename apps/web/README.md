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

## Workspace components

The workspace adapts [Sidebar 08](https://ui.shadcn.com/blocks/sidebar#sidebar-08) and the Radix versions of [shadcn AI Elements](https://ui.shadcn.com/docs/ai-elements/radix/chat). Prefer the registry components in `components/ui` for new views. Conversation rows use Message and Bubble, suggestions use Button, and the floating composer uses Input Group. Trace handles plans, tool output, sources and [subagent reviews](https://ui.shadcn.com/docs/ai-elements/radix/subagent). Reviews expose the returned text and optional token count. The read-only child has no nested tool calls.

The workspace keeps its own stream, branch history, segmented context breakdown and interactive sandbox terminal. These depend on Veronica session data and authorization. The UI components do not require a separate chat transport.

## What Is Included

1. **Secure Server-Side BFF (`server/`)**:
   - Browser authenticates via HMAC-signed `HttpOnly; SameSite=Lax` session cookie (`Secure` enforced in production) with Origin & per-session CSRF token validation on all mutations and independent tenant/platform RBAC `policy_version` session eviction (including immediate eviction on role revocation or tenant archival `410`).
   - Built-in **OIDC Authorization Code + PKCE (S256)** routes (`/api/auth/oidc/start`, `/api/auth/oidc/callback`) backed by a pure-Node `node:crypto` **JWKS ID token verifier** (`RS256`, `ES256`, `EdDSA`) with strict `alg`/`kty`/`crv`/`jwk.alg`/`azp`/`nonce` binding, discovery issuer/HTTPS checks, and `userinfo.sub === id_token.sub` verification.
   - Upstream Veronica requests are signed strictly server-side with `X-Veronica-Sig-Version: 2` (supports both **HMAC-SHA256** and **Ed25519** using Node's built-in `node:crypto`).
   - Browser-supplied `X-Veronica-*` identity headers are never trusted; `(tenant_id, principal_id)` is bound from the verified session.
   - Zero-buffer SSE streaming proxy (`server/veronica/sseProxy.ts`) with disconnect abort propagation, cooperative cancellation (`/agent/runs/{run_id}/cancel`), and BFF route gating (`studio.policy.ts`) for client-confirmed HITL tool and takeover actions (`X-Studio-Hitl-Approved: 1`; authenticated session, CSRF, and Veronica RBAC remain enforced server-side, while server-issued cryptographic approval tokens are tracked separately).

2. **End-User Workspace (`/chat`, `/chat/[sessionId]`, `/projects`, `/capabilities`, `/library`, `/share/[token]`)**:
   - Session management with **multi-session concurrent streaming** (switch conversations freely while background turns keep streaming), interactive structured **Decision Question Cards** (`ask_clarification` v2), composer drag/paste file attachments with governed sandbox upload, customizable model icons, sticky-scroll auto-follow, persistent right-panel view state, automatic first-turn semantic title generation, rename/pin/archive, `⌘K` global command palette, unified Toast notifications, responsive mobile drawer navigation, and BP03R2 cryptographic session erasure.
   - **Projects Space (`/projects`)**: Multi-tenant project isolation with project-scoped system instructions, reference knowledge notes, default capabilities, and cross-session artifact aggregation.
   - **Unified 20-Format Preview, Minimalist Office Studio & Governed Sharing**: Unified **16×16 checkerboard studio backdrop** across all centered-stage viewers (Image, SVG, PDF, Video, Audio, Word/ODT, and PPT/ODP); Chrome-style continuous vertical scroll PDF viewer with pixel/byte/count-budgeted LRU page cache and DOM virtualization (>24 pages); `LargeTextWindowViewer` (server-side UTF-8 byte windows, Head/Tail, resumable `POST /search`, and large-JSON read-only degradation); bounded streaming CSV/TSV server-paged grid with scope-encrypted deep-jump checkpoints; `ProImageViewer` pinch-to-zoom/pan/reset for both raster images and sandboxed `image/svg+xml` SVGs; `ProMediaPlayer` Range streaming with ETag-bound HEAD version-drift probing; Monaco CAS inline editor (`<= 2 MiB` in-browser edit / `4 MiB` API transactional chunked sandbox writeback); unified single-entry Office Studio across `docx`/`xlsx`/`pptx`/`odt`/`ods`/`odp` (Veronica Zinc-themed Collabora Online with deterministic zero-reload in-place Dark/Light sync across Preview & Edit modes, doc-type-aware dark spreadsheet grid vs WYSIWYG document/slide canvas, readonly caret suppression, and deterministic save/reconnect state machine `officeSessionState.ts`, or zero-dep lossless OOXML fallback without a separate "Quick Edit" split); unified consensus `FileTypeIcon` badges; and read-only external share links (`/share/[token]`).
   - Live SSE streaming conversation with stop/cancel, **safe Markdown + Mermaid diagrams + syntax-highlighted code blocks + tables**, explicit model or **Auto-Route (Control Plane Rules + dynamically discovered `task_tag` + pre-flight route preview)** selector with live execution receipts, admitted B08 governed module tool toggles, and a session-scoped **Human-in-the-Loop (HITL) Client Confirmation Gate** checked in UI (`studio.config.ts`) and gated at BFF routes (`/api/stream/[...path]` and `/api/tenant/[...path]`, returning `403 hitl-approval-required` without `X-Studio-Hitl-Approved: 1`, configured via `studio.policy.ts` / `STUDIO_HITL_APPROVAL_TOOLS`, including computer control and connection mode takeover routes; note this gate relies on a client-supplied confirmation header rather than a server-issued single-use approval token, while session auth, CSRF, and Veronica RBAC remain server-enforced).
   - Tabbed DeerFlow-style Inspector: **Visual Branching Tree Graph** (`/tree` + `/branch` CAS fork/switch), **Artifacts Panel** (automatic extraction, `sandbox=""` + `referrerPolicy="no-referrer"` + strict CSP `default-src 'none'` HTML/SVG preview, one-click file download), live **BP03 budget meter**, and **plugin-extensible tool result inspector**.

3. **Three-Tier Architecture (`User -- Tenant (Business Layer) -- Platform Core Layer`) & Control Plane (`/admin`)**:
   - **User Layer** (`/chat`, `/projects`, `/capabilities`, `/library`, `/share/[token]`): End-users (`principal_id`) operating within their authorized tenant boundary.
   - **Tenant Business Layer** (`/v1/tenants/{tenant_id}/*`): Tenant-scoped administration including tenant RBAC, BP03 Agent Grants issuance/revocation, B08 Governed Module lifecycle (`admit` / `deprecate` / `revoke`), preview/share/storage policies, and tamper-evident Audit Snapshot downloads.
   - **Platform Core Layer** (`/v1/platform/*`, strictly fail-closed & Sig v2 enforced): Tenant Registry & Lifecycle (`active` / `suspended` HTTP 423 / `archived` HTTP 410), **Model Providers (with durable multi-replica circuit-breaker badges & audited one-click reset), Extensible Model Role Registry, Model Offerings Catalog (`tier`/cost/latency + multi-replica converged live P50/P95 telemetry), Governed Deterministic Auto-Routing Rules (with inline CAS editing) + Evaluator, Zero-PII Routing Analytics KPIs & Decision Ledger, & CT42 Multi-Dimensional Role Routing Simulator** (OpenAI / DeepSeek / vLLM / Ollama / stub, env-var API key references only + live health probes + built-in 6 positioning roles + unlimited dynamic custom roles + deterministic policy/fallback simulation), Dynamic RBAC Policy Editor (version CAS + anti-lockout guards), BP03R1 Budget Recovery & Freeze controls, and Hash-Chained Platform Audit Ledger + Health telemetry.

4. **Multi-Language i18n & System-Following Theme**:
   - Built-in **English (`en`)** and **Simplified Chinese (`zh-CN`)** localization (`lib/i18n/`) with browser language auto-detection, one-click header toggle persisted in `localStorage`, compile-time key parity, and automated unit-test parity verification. Adding another locale only requires adding a typed catalog file under `lib/i18n/` and registering it in `lib/i18n/index.ts`.
   - **System-following Light/Dark theme** (`lib/theme/ThemeProvider.tsx`) defaulting to OS `prefers-color-scheme` with a zero-flash pre-hydration script, live OS theme change tracking, and a 3-state manual toggle (`System` / `Light` / `Dark`) persisted in `localStorage`.

## One-Command Local Quickstart (Dev Mode)

From `apps/web/`:

```bash
pnpm install
pnpm bootstrap
# Or boot with minimal-start composable sandbox (coding + dynamic office capability) and themed Collabora Online:
node scripts/bootstrap.mjs --with-sandbox
```

`pnpm bootstrap` starts a local Veronica runtime with an ephemeral HMAC secret and demo Platform/Tenant RBAC policies, seeds demo tenant `acme`, admits all 4 built-in B08 modules, issues starter grants, and starts the Web Studio on `http://127.0.0.1:3000`. Press `Ctrl+C` to stop and clean up all temporary state.

## Customizing for Your Organization

To minimize upstream merge conflicts, customize your organization's plugins, `/ext/<slug>` pages, branding, and additive HITL policies inside the upgrade-safe extension zone instead of patching core studio files:

1. **Downstream Extension Zone (`apps/web/extensions/`)**:
   - Edit `apps/web/extensions/index.ts` to register custom `StudioPlugin` entries, `/ext/<slug>` pages, starter-skill overrides (`disabledStarterSkillIds`), branding, and copy overrides (see [apps/web/extensions/README.md](extensions/README.md)).
   - Edit `apps/web/extensions/policy.ts` (`EXTENSION_HITL_APPROVAL_TOOLS`, server-safe without React/DOM imports) to add custom HITL-gated tools.
2. **Official Optional Plugin Packs (`apps/web/plugins/packs/`)**:
   - Opt into first-party vertical packs at build time via `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` (default-off upstream; see [apps/web/plugins/packs/README.md](plugins/packs/README.md)).
3. **Authentication (`apps/web/server/auth/resolveAuthProvider.ts`)**:
   - Switch `STUDIO_AUTH_MODE=oidc` and configure `OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, and `OIDC_REDIRECT_URI` (or plug in a custom `AuthProvider` implementation).

See [Extension SDK Guide](../../docs/EXTENSION_SDK_GUIDE.md) ([简体中文](../../docs/EXTENSION_SDK_GUIDE.zh-CN.md)) and [Business Development & Upgrade Guide](../../docs/BUSINESS_DEVELOPMENT_GUIDE.md) for complete development and upgrade workflows.

## Docker Compose Overlay

Run alongside the root Option A3 PostgreSQL stack without modifying root `compose.yaml`:

```bash
VERONICA_INTERSERVICE_SECRET='<at-least-16-char-secret>' \
STUDIO_SESSION_SECRET='<at-least-16-char-secret>' \
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```

### 隔离预览

默认仅提供静态预览。构建时可指定独立 HTTPS 站点 `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN`。在该站点独立部署 `node scripts/preview-server.ts`，设置 `STUDIO_ORIGIN` 为 Studio 精确来源、`PORT` 为本地端口。TLS 入口仅转发 /frame，不共享 Cookie 域或添加鉴权头。不要将它挂在 Studio 域下。

运行时还需由服务集成方注入 `preview_policy(tenant, principal, revision, closure_digest)`，仅对已审批的低敏闭包返回 True。默认入口未接入审批，浏览器缺少 credentialless 支持时也保持静态。交互限原生折叠组件和指向本页元素 ID 的 data-toggle 按钮，不执行文件脚本。Mermaid 使用独立的无网络沙箱渲染，无法解析时保留源码。

### 服务端能力与授权

以下能力由服务集成方在创建 `MultiTenantPlatformRuntime` 时配置。浏览器请求不能授予权限。

- 公开资料调研通过 `research_providers` 按租户绑定网络策略引用和 `PublicResearch` 实例。工作区策略必须匹配。部署方需在受信任的出站服务执行 DNS 地址固定、TLS 校验和凭据隔离。
- 视觉验收需要控制面准入的 `vision_understand` 模型。通过 `vision_policy` 按租户、主体、文件版本、内容摘要、供应商和模型逐次批准图像披露。未获批准时禁止发送图片。
- 只读子任务需要本地 SQLite、启用规划和固定的流式路由。`delegation_parent` 必须从受信任的父执行取得 `ParentAuthority`，提供实时父子状态查询、提案授权和预算依据。仅打开规划开关不会启用子任务。

交付存储目前使用本地 SQLite。使用 PostgreSQL 的部署在接入共享交付存储前拒绝此类交付，不能依赖各实例的本地副本。

### 上下文与每轮用量

步骤面板按调用顺序排列工具和每次规划更新。正在执行的工具会展开，完成后自动收起，点击可查看结果和网页来源。整轮结束后面板默认折叠。耗时从本轮构建上下文计至会话提交，包含模型与工具执行时间。没有计时记录时省略耗时。

如果工具多次尝试没有新进展，运行时会停止本轮执行。工作区会在对话内保留本次请求、收到的步骤和中断原因。输入框为空时可点「重新编辑」，确认后自行发送。未提交的中断记录只保存在当前工作区页面内，切换会话再返回仍可查看，刷新页面后会清除。后续模型请求不会自动包含这段记录。

回复下方的 Tokens 行汇总本轮输入、输出和总量。悬停可查看已结算调用次数。生成中的 ≈ 表示对当前请求和可见输出的估算，收到模型调用回执后更新。工具循环、自动摘要及同步嵌套调用按调用身份累计。断流时仅显示客户端收到的结算数据。账务仍以技术用量账本为准。

输入框下方可选择模型，点击路由可查看模型档位和延迟。普通聊天没有联网能力时，模型应说明限制。回复中的原始 DSML 调用标记不会触发执行，界面会标记未执行的请求，保留实际结算用量。

点击上下文按钮可查看输入窗口的估算构成。运行时按实际请求统计工具定义，会话重新加载时按分支历史估算，文件仅计入已读入上下文的内容。预览范围采用本地规则，不调用模型或保存检查点。执行时模型摘要的长度可能不同，短对话可能不节省空间。展开记录可查看被处理的消息和允许追溯的原文，引用只会填入草稿。

本地诊断按租户和会话保存最近 40 条记录和 12 个检查点或恢复标记，每个压缩事件最多列出 96 项变更。切换分支时只展示当前路径上的记录。Studio 恢复完整上下文时校验分支版本、叶节点与检查点，保留历史用量。旧客户端不带请求体的清除操作仍重置整个会话。缺少分支依据的旧摘要不会自动使用。多副本部署不能依赖本地诊断库提供跨实例一致性。
