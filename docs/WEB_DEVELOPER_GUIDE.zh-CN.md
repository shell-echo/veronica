<p align="right"><a href="WEB_DEVELOPER_GUIDE.md">English</a> · <a href="WEB_DEVELOPER_GUIDE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica Web 应用模板开发指南

本指南面向将 Veronica Web 作为应用模板进行二次开发与定制的工程团队，统一说明分层定制边界、控制平面与上层应用解耦架构、BFF 与 HTTP/SSE 线协议契约、`CAP-01`–`CAP-14` 底座复用规范、UI 设计系统与防抖动布局不变量、部署拓扑及上游升级 SOP。

> **诚实性与实现状态边界**
>
> - **当前已实现状态**：Veronica Web 前端与 BFF 位于 [apps/web/](../apps/web/README.md)，已完成**零 Next.js** 的纯多 SPA 化架构（**Node.js 26 Active LTS**、**Vite 8**、**React 19**、**React Router 8**、**TypeScript 7**、**Tailwind CSS v4**、**Radix UI / shadcn**）。`apps/web/` 独立构建为**四个隔离 SPA**，精准匹配 **用户（User） -> 租户（Tenant） -> 平台（Platform）** 三级身份架构（`spa/studio` -> `dist/studio`、`spa/tenant-console` -> `dist/tenant-console`、`spa/control-plane` -> `dist/control-plane`、`spa/public-surfaces` -> `dist/public-surfaces`），由零第三方运行时依赖的独立 Node 26 Web Fetch BFF（[cli.ts](../apps/web/server/standalone/cli.ts)，挂载 `apps/web/server/api/**` 下全部路由处理器——含带 fail-closed 视角裁剪的 `GET /api/dev/openapi`——以及 `/healthz`、`/diagram-library`、`/api/config`、`/api/config/ui-capabilities`）统一托管。同时已交付纯 TS 开发者 SDK 出口（[sdk/index.ts](../apps/web/sdk/index.ts)）、可复用防抖动布局原语（[stability.tsx](../apps/web/components/ui/stability.tsx)）、构建期纯 JSON 清单生成（[generate-ui-manifest.mjs](../apps/web/scripts/generate-ui-manifest.mjs)）、挂载于 `/tenant/api-docs`（工作区侧栏底部同时提供按权限显示的快捷入口）与 `/admin/api-docs` 的零 CDN 交互式 **开发文档**（[ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)）、零外部依赖 CLI OpenAPI 3.1.0 导出命令（`python3 -B -m veronica.cli export-openapi`）、可直接复制的极简起步模板（[templates/minimal-app/](../apps/web/templates/minimal-app/README.zh-CN.md)）以及默认关闭的可选 `/api/connector/*` BFF 安全通道底座（[connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts)）。
> - **规划中的后续分包路线**：将内部模块进一步拆分为独立发布的 npm 工作区包（`@veronica/bff`、`@veronica/sdk`、`@veronica/ui`、`@veronica/preview-frame`）以及阶段 2 在 `ApplicationCapabilityProfile` 上持久化 `declared_ui_manifest` 元数据仍属路线图规划项，文中会明确标注**规划中**。
> - **治理与成熟度边界**：平台扩展底座能力（`CAP-01`–`CAP-14`）位于应用层内部原型边界（`application_internal_prototype`；正式内核标志保持 `prototype_only=true`、`production_approved=false`）。所有 JavaScript/TypeScript 依赖严格隔离在 Web 目录内，不污染零外部依赖的 Python 内核（[pyproject.toml](../pyproject.toml)）、Go Witness 离线校验器（[tools/witness_go/go.mod](../tools/witness_go/go.mod)）、零外部运行时依赖的独立 Node 26 BFF 以及内置零 CDN 诊断工作台（`GET /ui`）。

---

## 1. 集成模式决策矩阵

根据团队的定制深度与运维方式选择最合适的集成模式：

| 集成模式 | 当前可用性 | 适用场景 | 业务代码存放位置 | 升级维护成本 |
| :--- | :--- | :--- | :--- | :--- |
| **模式 A：在 `apps/web/` 上叠加下游扩展区** | **当前可用** | 定制品牌多租户工作台、垂直业务技能与斜杠命令、自定义制品/工具渲染器、`/ext/<slug>` 全屏工作台、增量 HITL 策略 | `apps/web/extensions/index.ts`、`apps/web/extensions/policy.ts`、`apps/web/extensions/**`、`extensions/modules/**`、外部技能目录（`VERONICA_EXTRA_SKILLS_DIR`） | **最低**：可直接干净执行 `git merge upstream/main` |
| **模式 B：启用官方可选插件包** | **当前可用** | 按需启用官方维护的可选垂直插件包（`wechat-article`、`xiaohongshu-note`），无需自写接入胶水 | 构建期白名单 `VITE_VERONICA_PLUGIN_PACKS`（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）+ 运行期租户/应用能力授权 | **零合并冲突** |
| **模式 C：独立前端应用 + 受信任服务端 BFF** | **当前可用** | 自建完全独立的交互体验或接入既有企业门户，仅将 Veronica 作为受治理的 Agent 运行时与控制平面 | 独立前端仓库 + 自建服务端 BFF 签名 `X-Veronica-Sig-Version: 2`（或服务端直调 OpenAI / MCP 协议） | **在 HTTP / Sig v2 契约层完全解耦** |
| **模式 D：独立极简 Vite SPA 起步模板 + 独立 BFF** | **当前可用** | 采用与 `/tenant` 租户管理台、`/admin` 平台控制平面及 `/share`/`/p` 公开页面彻底解耦的轻量 Vite 8 SPA 应用模板 | 复制 [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.zh-CN.md)（或消费 [apps/web/sdk/index.ts](../apps/web/sdk/index.ts)），对接独立 Node 26 BFF（`apps/web/server/standalone/cli.ts`） | **低**：应用模板、租户台与平台控制面可独立升级 |

---

## 2. 定制分层与代码所有权边界

Veronica 严格遵循单向架构权威（`Blueprint -> Contract -> Application -> Module`）与明确的上游/下游文件所有权边界，确保垂直业务逻辑不会反向侵入平台核心。

| 层级 / 路径 | 所有者 | 修改规则 | 自动化门禁 |
| :--- | :--- | :--- | :--- |
| `spec/`、`src/veronica/`、`modules/`、`tools/witness_go/` | 上游核心 | 下游**只读**；通用修复通过 PR 回馈上游 | Python + Go 单测与集成回归 |
| `apps/web/spa/`、`apps/web/styles/`、`apps/web/components/`、`apps/web/lib/`、`apps/web/sdk/`、`apps/web/server/`、`apps/web/studio.config.ts`、`apps/web/studio.policy.ts`、`apps/web/plugins/{builtins,starterTemplates,registry}.ts` | 上游核心 | 下游**只读**；**严禁直接编辑** `studio.config.ts` 或 `studio.policy.ts` | `test_platform_foundation_sync.py` 零 Next、领域无关与导出符号门禁 |
| `apps/web/plugins/packs/{selection,catalog}.ts` 与 `apps/web/plugins/<pack>/` | 官方可选插件包 | 上游默认关闭（`VITE_VERONICA_PLUGIN_PACKS=''`），遇到未知包名 fail-closed；每个插件包必须附带干净的 `README.md` | CI 验证默认构建与插件包构建，并校验插件包 README 卫生 |
| `apps/web/extensions/index.ts` 与 `apps/web/extensions/policy.ts` | **下游业务开发者** | **上游 CI 强制检查为空桩**（`VERONICA_ASSERT_EMPTY_EXTENSION_STUBS=1`）；用于注册品牌、插件、`/ext/<slug>` 页面、主题变量、文案覆盖与增量 HITL 工具名 | `pnpm typecheck` + 启动期 fail-closed 契约校验（`applyStudioExtension`） |
| `extensions/modules/<module_dir>/` 与外部声明式技能目录 | **下游业务开发者** | 通过 `VERONICA_EXTRA_MODULES_DIR`（SHA-256 准入、反遮蔽）与 `VERONICA_EXTRA_SKILLS_DIR` + 钉扎 `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`（`ext.<ns>.<name>`）加载 | `GovernedModuleHost` 与 `CAP-08`（声明式外部技能清单）摘要/符号链接防护 |
| 运行期管理台与控制平面（`/tenant`、`/admin`、`/v1/tenants/*`、`/v1/platform/*`） | 租户 / 平台管理员 | 免改代码动态管理租户授权、模块、能力编排、沙箱、预览/存储策略与租户 API 参考（`/tenant`），以及跨租户生命周期、RBAC、模型 Provider、动态模型路由规则、能力授权、预算与全量平台 API 参考（`/admin`） | SQLite / PostgreSQL 18 持久化 + 哈希链审计 |

### 2.1 端到端下游定制实战配方（当前可用）

所有前端定制统一收口在 `apps/web/extensions/` 目录内：

```tsx
// apps/web/extensions/index.ts
import { defineStudioExtension } from '../plugins/registry';
import { domainWorkspacePlugin } from './domainWorkspacePlugin';
import { DomainStudioPage } from './DomainStudioPage';

export const studioExtension = defineStudioExtension({
  branding: {
    productName: 'Acme 受治理工作台',
    tagline: '企业级多租户受治理 Agent 应用工作区',
    logoText: 'A',
    accentColor: '#2563eb',
    accentMuted: 'rgba(37, 99, 235, 0.14)',
  },
  // 保留内置示例技能，或按 ID 精准隐藏/替换单个内置技能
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
      // 必填 fail-closed RBAC 权限键，渲染前强制校验
      permission: 'agent:grant:read',
      showInNav: true,
      // 锁定视口高度并隐藏默认外层标题栏，适合全屏创作型/工作流型界面
      layout: 'fullscreen-studio',
      // 优先使用已剥离 csrfToken 与 tenantId 的 sessionSummary 与结构化 searchParams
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
// 严禁引入 React、JSX 或浏览器 DOM API，因为服务端 BFF 路由（server/api/stream/...、
// server/api/tenant/...）与客户端 UI 会同时导入该文件。
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [
  'custom_publish_module',
  'custom_export_module',
];
```

由 [registry.ts](../apps/web/plugins/registry.ts) 与 [pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts) 自动强制执行的核心约束：

- **格式与唯一性 fail-closed 校验**：插件 ID、技能 ID、斜杠命令、工具/制品渲染器 ID、侧边检查面板 ID、结构化流语言标签及 `/ext/<slug>` 路由均在启动期执行格式与全局唯一性校验。
- **集中式 fail-closed UI 授权裁剪（`CAP-01`）**：所有插件技能、右侧面板、制品渲染器与结构化实时流均经过 `resolveAuthorizedStudioCapabilities(...)`。策略处于 `loading`、`error` 或作用域不匹配时，同步隐藏所有未授权插件界面。
- **作用域隔离的 Host SDK（`CAP-02`）**：右侧面板与制品渲染器消费 `StudioPluginHost`（只读 `view`、安全导航/预填/发起方动作 `actions` 及会话级 CAS `workspace` 客户端）。DTO 严格剥离 `csrfToken`、`tenantId` 与 `approval_token`，对 `keepAlive` 面板强制单调 `scopeEpoch` ABA 防护，并在切换会话、权限变更、登出或擦除时立即卸载。
- **严格增量叠加的 HITL 策略**：`EXTENSION_HITL_APPROVAL_TOOLS` 与运行期 `STUDIO_HITL_APPROVAL_TOOLS` 只能在 `DEFAULT_HITL_APPROVAL_TOOLS` 基础上累加，永不削弱上游默认保护。

---

## 3. 平台控制平面、租户管理台与上层应用边界

Veronica 将浏览器端清晰拆分为**四个隔离构建的 Vite 8 SPA**，与 **用户（User） -> 租户（Tenant） -> 平台（Platform）** 身份架构一一对应（另附独立公开免登录包），使每个平面拥有独立的打包边界、安全姿态与网络隔离能力：

```mermaid
flowchart LR
    subgraph Browser["浏览器界面层（4 个隔离 Vite 8 SPA）"]
        APP["用户工作区 SPA (/chat, /projects, /capabilities, /library, /ext/*)"]
        TC["租户管理台 SPA (/tenant/*, 含 /tenant/api-docs)"]
        CP["平台控制平面 SPA (/admin/*, 含 /admin/api-docs)"]
        PUB["公开免登录界面 SPA (/share/:token, /p/:token)"]
    end

    subgraph Edge["受信任服务端边缘 (BFF + 隔离预览)"]
        BFF["Node 26 BFF (/api/auth, /api/tenant, /api/platform, /api/stream, /api/dev/openapi, /api/share, /api/handoff)"]
        B2["无 Cookie 隔离预览帧 (scripts/preview-server.ts)"]
    end

    subgraph Runtime["Veronica 核心与隔离执行边界"]
        CORE["Veronica Python ASGI 内核 (强制 Sig v2、无 CORS、零外部依赖)"]
        SBX["可组合沙箱与实时画面 (wss:// RFB/终端/WebRTC)"]
        OFF["可插拔原生 Office 套件 (Collabora / ONLYOFFICE WOPI)"]
    end

    APP -->|"HttpOnly Cookie + CSRF"| BFF
    TC -->|"HttpOnly Cookie + CSRF (零 /api/platform/*)"| BFF
    CP -->|"HttpOnly Cookie + CSRF (内网 VPN / 平台 RBAC)"| BFF
    PUB -->|"匿名 / 访客 Cookie"| BFF
    APP -.->|"跨站 HTTPS postMessage v2"| B2
    APP -.->|"一次性 connection_ticket"| SBX
    APP -.->|"WOPI Form POST / 精确源校验 postMessage"| OFF
    BFF -->|"X-Veronica-Sig-Version: 2 (HMAC / Ed25519)"| CORE
```

### 3.1 各平面的职责与隔离边界对照

| 平面 / SPA | 核心源码模块（`apps/web/`） | 路由与 API 面 | 所有权与隔离特征 |
| :--- | :--- | :--- | :--- |
| **平台控制平面 SPA（`spa/control-plane`）** | `AdminConsoleClient.tsx`（6 个平台运维页签）、`ModelOfferingsPanel.tsx`（模型角色、Offering、动态模型路由规则与分析）、`CapabilityGovernancePanel.tsx`（`PlatformEntitlementsPanel`）、`ApiReferencePanel.tsx`（`scope="platform"`） | `/admin`、`/admin/tenants`、`/admin/capabilities`、`/admin/providers`、`/admin/rbac`、`/admin/budget`、`/admin/audit`、`/admin/api-docs` -> `/api/platform/*`、`/api/dev/openapi?scope=platform`（`platform:*` RBAC） | 纯粹跨租户平台运维面（`dist/control-plane/`，基础路径 `/admin/`，分源支持 `VITE_CONTROL_PLANE_BASE=/` 与 `BFF_CONTROL_PLANE_DIST_DIR`），可安全封锁在内网 VPN/mTLS 后方（`BFF_ENABLE_PLATFORM_API=1`）。零冗余租户管理面板，零导入 `WorkspaceClient`、`TenantConsoleClient`、`studio.config.ts`、可选插件包或 Monaco；历史书签 `/admin/{grants,modules,tenant-capabilities,sandboxes,preview,applications,snapshots}` 自动重定向至 `/tenant/*`。 |
| **租户管理台 SPA（`spa/tenant-console`）** | `TenantConsoleClient.tsx`（7 个租户治理页签 + API 文档）、`TenantCapabilitiesPanel.tsx`、`TenantCapabilityEditorDialog.tsx`、`PreviewPolicyCard.tsx`、`SandboxInteractionPolicyCard.tsx`、`StorageConnectionsPanel.tsx`、`ExternalMcpServersPanel.tsx`、`ApiReferencePanel.tsx`（`scope="tenant"`） | `/tenant`、`/tenant/grants`、`/tenant/modules`、`/tenant/capabilities`、`/tenant/sandboxes`、`/tenant/preview`、`/tenant/applications`、`/tenant/snapshots`、`/tenant/api-docs` -> `/api/tenant/*`、`/api/dev/openapi?scope=tenant`（租户管理 RBAC） | 独立面向客户的租户自助治理与租户视角 API 参考（`dist/tenant-console/`，基础路径 `/tenant/`，分源支持 `VITE_TENANT_CONSOLE_BASE=/` 与 `BFF_TENANT_CONSOLE_DIST_DIR`）。零平台运维代码、零 `/api/platform/*` 调用、零导入 `AdminConsoleClient`、`WorkspaceClient`、`studio.config.ts`、可选插件包或 Monaco，可安全部署在客户侧边缘节点（`BFF_ENABLE_PLATFORM_API=0`）。 |
| **能力中心解耦（`/capabilities` 与 `/tenant/capabilities`）** | 只读能力目录与启动入口（`CapabilityHubClient.tsx`、`CapabilityDetailDialog.tsx`）留在 `spa/studio/`；租户能力编排与模块/沙箱变更（`TenantCapabilitiesPanel.tsx`、`TenantCapabilityEditorDialog.tsx`）归属 `spa/tenant-console/` | `/api/tenant/capabilities/*`、`/api/tenant/modules/*`、`/api/tenant/sandbox/connections/*` | 上层工作区保留只读发现与启动，租户级编排归口至租户管理台（`/tenant/capabilities`），与跨租户平台授权（`/admin/capabilities`）彻底分离。 |
| **用户工作区 SPA（`spa/studio`）** | `WorkspaceClient.tsx`、`SandboxPanel.tsx`、`ComputerLiveViewer.tsx`、`VideoReplayPlayer.tsx`、`ArtifactsPanel.tsx`、`ProjectsHubClient.tsx`、`ArtifactsLibraryClient.tsx`、`ExtensionSlugClient.tsx`、`extensions/*` 与可选插件包 | `/`、`/chat`、`/chat/:sessionId`、`/workspace`、`/projects`、`/projects/:projectId`、`/capabilities`、`/library`、`/ext/:slug` -> `/api/tenant/agent/*`、`/api/stream/*`、`/api/tenant/projects/*`、`/api/tenant/preview/*` | 开发者核心二次定制区域（`dist/studio/`，基础路径 `/`；零导入 `components/admin/**` 或 `components/tenant/**`）。导航栏按角色动态显示：租户/平台管理员可见 `/tenant`，仅平台管理员在 `platformApiEnabled` 开启时可见 `/admin`。 |
| **公开免登录界面 SPA（`spa/public-surfaces`）** | `PublicShareViewer.tsx`（`/share/:token`）、`PublicHandoffClient.tsx`（`/p/:token`） | `/share/:token`、`/p/:token` -> `/api/share/*`、`/api/handoff/*` | 轻量匿名包（`dist/public-surfaces/`，基础路径 `/_public/`）；零导入 `WorkspaceClient`、`TenantConsoleClient`、`AdminConsoleClient`、`studio.config.ts` 或 Monaco。 |

### 3.2 已落地的四 SPA 与清单解耦（及后续分包规划）

用户工作区、租户管理台、平台控制平面与公开页面现已拆分为**四个独立编译的 Vite 8 SPA**，并受传递导入图测试（`apps/web/tests/spa-architecture.test.ts` 与 `tests/integration/test_platform_foundation_sync.py`）持续门禁保护：

- **已落地的阶段 1 解耦（租户管理台与平台控制平面彻底消除 `studioConfig` 编译期依赖）**：
  - `apps/web/scripts/generate-ui-manifest.mjs` 在构建期生成经 Schema 校验的纯 JSON 清单 `dist/studio/ui-capabilities.manifest.json`（`UiCapabilityManifestV1`，包含已启用插件包在内的技能 ID、名称、分类与扩展 ID）。
  - 独立 Node 26 BFF 暴露 `GET /api/config/ui-capabilities`（支持环境变量内联 JSON、显式常规文件路径——带符号链接与 256 KiB 校验、自动发现 `dist/studio/ui-capabilities.manifest.json` 或安全空默认值）。
  - 租户管理台与平台控制平面均通过 [uiCapabilityManifest.ts](../apps/web/lib/capabilities/uiCapabilityManifest.ts) 消费 `GET /api/config/ui-capabilities` 并保留手动 ID 输入兜底，零导入 `studio.config.ts` 或 `@/plugins/registry`。
- **已落地的内部模块边界（`apps/web/`）**：
  - `apps/web/server/standalone/` 与 `apps/web/server/api/`：零第三方运行时依赖的纯 Node 26 Web Fetch BFF（`cli.ts`、`router.ts`、`server.ts`、`runtimeConfig.ts`、`securityHeaders.ts`、`connectorChannel.ts`、`bffApiCatalog.ts`），统一托管 `/api/*`（含视角裁剪 `GET /api/dev/openapi`）、`/healthz`、`/diagram-library` 与四套静态 SPA 产物（`BFF_STUDIO_DIST_DIR`、`BFF_TENANT_CONSOLE_DIST_DIR`、`BFF_CONTROL_PLANE_DIST_DIR`、`BFF_PUBLIC_SURFACES_DIST_DIR`）。
  - `apps/web/components/shared/ApiReferencePanel.tsx`：挂载于 `/tenant/api-docs`（`scope="tenant"`）与 `/admin/api-docs`（`scope="platform"`）的零 CDN 黑白极简交互式 **开发文档**（含 4 章定制开发指南、后端 OpenAPI 参考与 BFF/SSE 协议），零耦合 `WorkspaceClient`、`studio.config.ts`、可选插件包或 Monaco。
  - `apps/web/sdk/index.ts`：纯 TS、零 React/Router 开发者出口，统一导出 `CAP-01`–`CAP-06`/`CAP-11`/`CAP-14`、流式续写工具、`uiCapabilityManifest`、`studioApi` 与 `runtimeConfigClient`。
  - `apps/web/components/ui/stability.tsx`：可复用的 `<ScrollViewport>`、`<PageCanvas>`、`<CardGrid>` 与 `<MetricValue>` 结构化防抖动组件。
  - `apps/web/scripts/preview-server.ts`：现有无 Cookie HTTPS `/frame` 隔离预览服务。
  - `apps/web/spa/{studio,tenant-console,control-plane,public-surfaces}/` 与 [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.zh-CN.md)：四套隔离 Vite 8 + React 19 + React Router 8 SPA 及可直接复制的极简自定义模板。
- **规划中的后续分包与阶段 2 提案（路线图，尚未实施）**：
  - 将 `server/standalone`、`sdk`、`components/ui` 与 `preview-server` 进一步抽离为独立发布的 npm 工作区包（`@veronica/bff`、`@veronica/sdk`、`@veronica/ui`、`@veronica/preview-frame`）。
  - 如多应用部署需要在后端持久化有界、仅作展示用途的 `declared_ui_manifest` 元数据，按 [PLATFORM_REQUIREMENT_INTAKE.zh-CN.md](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) 提交领域无关缺口提案并经正式契约/OpenAPI 评审落地（绝不借此放宽租户授权）。

---

## 4. BFF 架构与 HTTP / SSE 线协议契约

### 4.1 为什么即使纯 SPA 也必须保留服务端 BFF

在任何生产或企业环境中，浏览器前端都**禁止**直连 `src/veronica/`：

1. **纯服务端间 Sig v2 认证**：`src/veronica/adapters/http_boundary.py` 仅接受服务端间 `X-Veronica-Sig-Version: 2` 签名（HMAC-SHA256 共享密钥或 Ed25519 私钥 + 60 秒时间窗 + 防重放 Nonce + 参与签名的 `X-Veronica-Tenant-Id` 与 `X-Veronica-Principal-Id`）。即便 `/v1/public/shares/*` 与 `/v1/public/handoff/*` 也强制要求 `force_v2=True, require_verifier=True`。将签名密钥下发至浏览器会直接导致跨租户身份伪造。
2. **零 CORS 且禁止浏览器 WebSocket 查询串鉴权**：Veronica 内核对 `OPTIONS` 返回 `405 method-not-allowed`，不输出任何 `Access-Control-*` 响应头；ASGI WebSocket 升级握手同样要求 Sig v2 签名头，并拒绝在查询参数中传递凭据（`ws-query-secrets-forbidden`）。
3. **零外部依赖 Python 内核红线**：OIDC PKCE + JWKS 验签、`HttpOnly` 会话 Cookie、CSRF 校验、公开分享访客 HMAC 与限流必须留在 Node 26 BFF 边界，确保 `pyproject.toml` 保持零外部依赖。
4. **边缘安全屏障**：BFF 统一承担有界流式请求体读取（`server/http/boundedBody.ts`）、针对 `CAP-03`/`CAP-14` 路由（`documents`、`actions`、`handoffs`、`bundle.zip`）的原始 UTF-8 JSON 字节直通（避免反序列化吞掉重复键后再透传给后端严格解析器）、`SAFE_INLINE_PREVIEW_MIMES`（阻止 Studio 同源内联执行 HTML/SVG/Office）以及 HITL 策略门禁（`studio.policy.ts`）。

### 4.2 BFF 路由清单（当前已实现 —— 独立 Node 26 BFF）

| 路由组 | 源码位置（`apps/web/server/`） | 鉴权与 CSRF 要求 | 核心职责 |
| :--- | :--- | :--- | :--- |
| `GET\|HEAD /healthz` 与 `GET /diagram-library` | `standalone/router.ts` 与 `scripts/prepare-assets.mjs` | 公开只读 | 独立 BFF 存活探针（`/healthz`）及构建期生成的 base64 Mermaid 资产（`text/plain`、不可变缓存），供隔离图表 iframe 使用 |
| `GET /api/config` 与 `GET /api/config/ui-capabilities` | `api/config/{route,ui-capabilities/route}.ts` 与 `standalone/runtimeConfig.ts` | 公开只读（零密钥） | 返回非敏感运行期配置（`isolatedPreviewOrigin`、`allowSandboxedHtmlInteraction`、`controlPlaneUrl`、`platformApiEnabled`）及经 Schema 校验的纯 JSON `UiCapabilityManifestV1` |
| `POST /api/auth/login` | `api/auth/login/route.ts` | 同源校验（仅本地开发模式） | 签发 HMAC 保护的 `HttpOnly; SameSite=Lax`（生产强制 `Secure`）`veronica_studio_session` Cookie |
| `POST /api/auth/logout` | `api/auth/logout/route.ts` | 会话 + CSRF + 同源 | 将会话 ID 写入 BFF 吊销表并清除 Cookie |
| `GET /api/auth/oidc/start` 与 `GET /api/auth/oidc/callback` | `api/auth/oidc/{start,callback}/route.ts` | OIDC PKCE (S256) + `node:crypto` JWKS（`RS256`/`ES256`/`EdDSA`） | 校验 Discovery HTTPS/Issuer、`nonce`/`azp`/`alg`/`kty`/`crv` 绑定及 `userinfo.sub === id_token.sub`，签发会话 |
| `GET /api/auth/session` | `api/auth/session/route.ts` | 会话 Cookie（可选） | 汇总 `/health`、`/ready`、`/rbac/whoami`、`/v1/platform/whoami`，返回 `csrfToken`、权限、角色、`tenantState`、`policyVersion`、`hitlApprovalTools`；若 RBAC `policy_version` 轮换或租户已归档（`410`）则**立即驱逐会话并清 Cookie**；固定 `Cache-Control: no-store, private` |
| `* /api/tenant/[...path]` | `api/tenant/[...path]/route.ts` | 会话 + 写操作 CSRF + 同源 | 严格由已验证会话绑定 `(tenant_id, principal_id)`；补签 Sig v2；`CAP-03`/`CAP-14` 原始 JSON 透传；强制 `SAFE_INLINE_PREVIEW_MIMES`；零缓冲代理 HTTP Range 与 ZIP；执行 `findGatedToolsForTenantRoute` HITL 检查 |
| `* /api/platform/[...path]` | `api/platform/[...path]/route.ts` | 会话 + 写操作 CSRF + 同源 | 严格由已验证会话绑定 `principal_id`；补签 Sig v2 转发至 `/v1/platform/*`（Veronica 内核强制 fail-closed `platform:*` RBAC）；当 `BFF_ENABLE_PLATFORM_API=0` 时在边缘硬阻断（`403 platform-api-disabled`） |
| `POST /api/stream/[...path]` | `api/stream/[...path]/route.ts` | 会话 + CSRF + 同源 + HITL | 仅白名单放行 `/agent/sessions/{sid}/turns/stream`、`/openai/v1/chat/completions`、`/openai/v1/responses`；限制 1 MiB 请求体；校验 `X-Veronica-Grant-Id`；零缓冲 `ReadableStream` 透传并向后端联动传播客户端断连 `AbortController` |
| `* /api/share/[token]/[[...path]]` | `api/share/[token]/[[...path]]/route.ts` | 匿名 / 口令解锁 Cookie | 使用强制 Sig v2 转发 `/v1/public/shares/*`；签发 `HttpOnly; SameSite=Strict` 访客 SID 与口令 Cookie 及 `X-Veronica-Share-Visitor-Sig`；强制三层 LRU 限流与 `SAFE_INLINE_SHARE_MIMES` |
| `GET /api/handoff/[token]`、`POST /api/handoff/[token]/prepare`、`GET\|HEAD /api/handoff/media/[cap]/[filename]` | `api/handoff/**/route.ts` | 匿名能力令牌（`X-Veronica-Handoff-Access: public`） | 使用强制 Sig v2 转发 `/v1/public/handoff/*`；强制 `defaultHandoffRateLimiter` 与 `ALLOWED_HANDOFF_MEDIA_MIMES`（仅验真 PNG/JPEG） |
| `GET\|HEAD /api/dev/openapi` | `api/dev/openapi/route.ts` 与 `standalone/bffApiCatalog.ts` | 已认证 Studio 会话（未登录返回 `401`） | 带 fail-closed 视角收窄的 API 发现端点（`?scope=tenant\|platform\|all`）：非平台管理员或 `BFF_ENABLE_PLATFORM_API=0` 时强制 `effective_scope='tenant'`（剔除 `/v1/platform/*` 路径、平台标签及未引用的平台专属 Schema）；仅当调用方经 Sig v2 `GET /v1/platform/whoami` 实时验证具备平台权限且 `BFF_ENABLE_PLATFORM_API=1` 时返回全量平台 OpenAPI，同时返回 `bff_routes`、`sse_events`、`developer_surfaces`（固定 `Cache-Control: no-store, private`） |
| `/api/connector/*`（按需开启，默认关闭） | `standalone/connectorChannel.ts` | 精确钉扎 `chrome-extension://<32位ID>` 源 + HMAC Bearer（零 Cookie） | 默认关闭底座（`BFF_ENABLE_BROWSER_CONNECTOR=1` + `BFF_ALLOWED_EXTENSION_IDS`）；处理 `/health`、`/session`、`/revoke-all`，`/events` 与 `/actions` 在实验性能力契约端口批准前保持 fail-closed `501` |

### 4.3 HITL 工具审批分层策略（`apps/web/studio.policy.ts`）

`/api/stream/[...path]` 与 `/api/tenant/[...path]` 在转发敏感调用前均通过 `resolveHitlApprovalTools(process.env.STUDIO_HITL_APPROVAL_TOOLS)` 计算门禁集合：

- **默认分层（`DEFAULT_HITL_APPROVAL_TOOLS`，始终增量保留）**：`workspace_search_module`、`json_policy_eval_module`、`sandbox_takeover`、`sandbox_web_preview_interact`。
- **严格沙箱分层（`STRICT_SANDBOX_HITL_TOOLS`，通过 `STUDIO_HITL_APPROVAL_TOOLS=strict` 或显式工具名按需开启）**：`sandbox_exec`、`sandbox_python`、`sandbox_write_file`、`sandbox_str_replace`、`present_files`。
- **下游增量分层**：来自 `apps/web/extensions/policy.ts` 的 `EXTENSION_HITL_APPROVAL_TOOLS`。
- **诚实性边界**：当前 BFF 路由门禁校验客户端确认头 `X-Studio-Hitl-Approved: 1`（缺失时返回 `403 {"error": "hitl-approval-required", "gated_tools": [...]}`），同时服务端继续强制校验会话、CSRF 与 Veronica RBAC；后端已实现带 SoD 与一次性密码学 `approval_token` 的服务端审批门禁（`CAP-03`：`VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS` / `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL`），Web UI 向服务端 `action_approval` 弹窗的全面切换作为 `CAP-03`（`partial`）后续验收项继续推进。

### 4.4 客户端 SDK 辅助函数与 SSE 事件目录

浏览器侧通过 [studioApi.ts](../apps/web/lib/studioApi.ts) 的 `apiJson<T>(url, options)` 与 `consumeSseStream(response, onEvent, options)` 访问 BFF：

- `apiJson` 固定携带 `credentials: 'same-origin'`，在非 `GET` 请求自动附加 `X-Studio-Csrf-Token`，准确区分 `204`/`205` 空响应与非法 JSON，并返回结构化 `{ ok, status, data, error, errorKind }`（`'network' | 'abort' | 'http' | 'invalid-json'`）。
- `consumeSseStream` 以增量流方式解析 UTF-8 `text/event-stream`（默认单事件上限 `maxEventBytes` 为 4 MiB），在 EOF 刷新多字节 UTF-8 尾字节，并在 `AbortSignal` 触发时立即取消 reader，联动后端协同取消与预算冻结对账。

#### 已核实的 SSE 事件类型（`POST /api/stream/agent/sessions/{session_id}/turns/stream`）

| 事件名（`ev.event`） | 语义阶段 | 关键负载约定 |
| :--- | :--- | :--- |
| `agent_start` / `agent_end` | 整轮执行起止边界 | 运行元数据、终态汇总、汇聚后的 `stream_mode` 与用量回执 |
| `turn_start` / `turn_end` | 单步模型推理起止边界 | `turn_id`、`execution_id`、适配器上报的 `stream_mode`（`incremental` \| `buffered_fallback` \| `unknown`，`CAP-11`） |
| `text_delta` | 增量文本输出 | 追加至当前消息，并送入 `StructuredStreamParser`（`CAP-04`） |
| `thinking_delta` | 增量思考流 | 渲染在折叠思考区内（在 OTLP `prod_zero_pii` 模式下严格隔离） |
| `tool_call_delta` / `tool_call_start` / `tool_call_recovered` / `tool_result` | 工具调用全生命周期 | 调用 ID、工具名、参数与受治理结果。当 `tool_name === 'ask_clarification'` 时，本轮干净停顿并渲染结构化决策问题卡片 |
| `plan_update` | 规划步骤更新 | 最新规划步骤，实时投影至 `StudioPluginHost.view.planSteps` |
| `artifact_published` | 回合中临时制品交付 | `delivery_id`、`revision_id`、`pending_association: true`，与后端权威交付表自动对账（`CAP-06`） |
| `context_compacted` | 分支上下文压缩事件 | 检查点元数据与被压缩消息范围 |
| `completion_gate` | 回合结束验证门禁 | 制品/交付验收检查摘要 |
| `loop_warning` / `loop_blocked` | 防死循环熔断 | 重复无进展时的提醒或硬阻断 |
| `cancelled` / `error` | 协同取消或终态错误 | 稳定错误码（如 `agent-turn-cancelled`、`agent-budget-exceeded`、`agent-grant-revoked`、`agent-session-deleted`、`agent-session-cas-conflict`） |

`CAP-03`（`.../documents`、`.../actions`）与 `CAP-14`（`.../artifacts/bundle.zip`、`/v1/public/handoff/*`）的完整 HTTP Schema 与错误码请查阅 [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md)。

### 4.5 内置开发文档与 CLI OpenAPI 导出

Veronica 提供三套零 CDN、互补协同的自助 API 发现与契约导出入口：

1. **零依赖 CLI OpenAPI 3.1.0 导出**（[cli.py](../src/veronica/cli.py)）：
   ```bash
   # 向标准输出导出格式化 OpenAPI 3.1.0 JSON
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi

   # 原子、防符号链接写出到文件（标准输出返回含 path_count、schema_count、摘要的状态 JSON）
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json

   # 紧凑单行 JSON，适合 CI 契约比对或自动生成客户端 SDK
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
   ```
2. **带鉴权与视角收窄的 BFF 发现接口（`GET /api/dev/openapi`）**（[route.ts](../apps/web/server/api/dev/openapi/route.ts)、[bffApiCatalog.ts](../apps/web/server/standalone/bffApiCatalog.ts)）：
   - 仅限已登录 Studio 会话访问（未认证返回 `401`），支持 `?scope=tenant|platform|all`。
   - 强制执行 **fail-closed 视角收窄**：非平台管理员或运行在 `BFF_ENABLE_PLATFORM_API=0` 的边缘节点一律收到 `effective_scope: "tenant"`（完整剔除 `/v1/platform/*` 路径与平台专属 Schema），同时附带实时 BFF 路由状态、SSE 事件目录与 SDK 入口；仅当节点开启 `BFF_ENABLE_PLATFORM_API=1` 且调用方经 Sig v2 `GET /v1/platform/whoami` 实时验权通过时，才返回全量 `effective_scope: "platform"` OpenAPI 3.1.0 规范。
3. **内置零 CDN 交互式开发文档**（[ApiReferencePanel.tsx](../apps/web/components/shared/ApiReferencePanel.tsx)）：
   - 同时挂载在租户管理台（`/tenant/api-docs`，租户视角；工作区侧栏底部同时为具备权限的开发者提供快捷入口）与平台控制平面（`/admin/api-docs`，平台全量视角），零第三方 CDN 依赖。
   - 默认展示 4 章 **定制开发指南**（定制架构与扩展分层、插件与扩展开发、目录多语言覆盖、独立自定义应用模板），同时提供 **后端 OpenAPI 参考**（路径/标签/HTTP 方法检索、防环递归 `$ref` Schema 展开、可复制后端 Sig v2 cURL 与 BFF `fetch` 片段、一键下载 `veronica-openapi-3.1-{effectiveScope}.json`）以及 **BFF 路由与 SSE 协议** 目录。

---

## 5. 平台底座（`CAP-01`–`CAP-14`）复用规范

依据 [AGENTS.md](../AGENTS.md) 与 [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)，定制应用与垂直插件**必须优先复用**平台底座原语，严禁重复造轮子：

| CAP 编号 | 状态 | 应复用的平台底座原语 | 严禁私下重复实现 |
| :--- | :--- | :--- | :--- |
| `CAP-01` | `partial` | `plugins/packs/{selection,catalog}.ts`、`pluginAuthorization.ts` | 未经授权检查的私自开关或绕过白名单挂载插件 |
| `CAP-02` | `partial` | `StudioPluginHost`、`PluginPanelHost`、`InspectorPanelHost`、`/ext/<slug>`（`sessionSummary`、`searchParams`、`layout: 'fullscreen-studio'`） | 向插件透传 `csrfToken`/`tenantId` 或不带 `scopeEpoch` 的手写 `keepAlive` 缓存 |
| `CAP-03` | `partial` | 会话 CAS 文档（`If-Match`、`expected_revision`、512 KiB / 64 文档）与服务端 Action/HITL 状态机（`approval_token`、SoD） | 绕过 `action_approval` 的插件本地审批框或无版本控制的 JSON 写入 |
| `CAP-04` | `ready` | `StructuredStreamParser`、`reduceStructuredDocumentSnapshots`、`liveArtifacts`、`inspectorArbitration` | 私有 NDJSON/JSONL 流式解析器或独立 CoW 状态归约器 |
| `CAP-05` | `ready` | `CompilerOnlyScriptlessFrame`（编译器级无脚本 HTML/SVG 隔离沙箱与严格 CSP）、`LiveCanvasShell`、`PresentationStageChrome`、`qrSvg`、`LocalQrHandoffModal` | 未隔离的 `dangerouslySetInnerHTML`、第三方二维码 CDN 或自建演示放映壳 |
| `CAP-06` | `ready` | `ArtifactDelivery` + `liveDeliveries` 临时交付对账 | 未经权威对账的前端自维护下载列表 |
| `CAP-07` | `ready` | 受治理扩展模块自描述 `manifest.json`（`description`、`input_schema`、`annotations`、`side_effect_level`） | MCP 与 Agent 侧两套不一致的工具 Schema |
| `CAP-08` | `partial` | `VERONICA_EXTRA_SKILLS_DIR` + `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`（`ext.<ns>.<name>`） | monkey-patch 内置技能发现逻辑 |
| `CAP-09` | `ready` | 多层隔离 20 格式 `PreviewHost`、无 Cookie 隔离 `/frame`、可插拔 Office 套件、`/share/[token]` | 在 Studio 同源内联渲染不可信 HTML/SVG/Office |
| `CAP-10` | `partial` | 可组合沙箱能力槽（`coding`/`office`/`full`/`desktop`）、`ComputerLiveViewer`、接管租约 | 未经治理的命令执行或浏览器桥接 |
| `CAP-11` | `ready` | 通过 `host.view.streamMode` 透出的 `stream_mode`（`incremental` \| `buffered_fallback` \| `unknown`） | 仅靠前端分片时间猜测流式状态 |
| `CAP-12` | `planned` | 规划中的交互式视觉叠加层 / 页面契约面 | 未提交缺口提案即私自引入跨页面 DOM 叠加契约 |
| `CAP-13` | `partial` | 零依赖 OTLP 链路核 + Langfuse v3/v4 投影 + 隐私合规导出授权 | 浏览器直接向外部观测 SaaS 上报明文 Prompt 或密钥 |
| `CAP-14` | `partial` | `POST .../artifacts/bundle.zip` 与隔离的 `/p/[token]` 手机端 PNG/JPEG 交接 | 客户端未验真打包或绕过 `TenantPreviewPolicy` 外发配额 |

发现底座无法覆盖的通用能力缺口时，必须先按 [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) 提炼为领域无关提案并沉淀至底座；严禁向 `src/veronica/`、`apps/web/studio.config.ts` 的 `corePlugins`、`apps/web/lib/workspace/` 或 `apps/web/components/workspace/` 注入垂直行业术语。

---

## 6. UI 设计系统与结构化防抖动布局规范

### 6.1 设计令牌与组件基座

- **OKLCH 亮/暗主题令牌**：统一定义在 [globals.css](../apps/web/styles/globals.css)（`:root` 与 `.dark`），通过 Tailwind CSS v4 `@theme inline` 映射为语义颜色与圆角变量（`--background`、`--foreground`、`--card`、`--muted`、`--border`、`--sidebar`、`--radius-*`）。
- **组件基座与防抖动原语**：新页面优先复用 `apps/web/components/ui/` 中的 Radix UI + shadcn 原语以及 [stability.tsx](../apps/web/components/ui/stability.tsx) 提供的结构化防抖动组件（`<ScrollViewport>`、`<PageCanvas>`、`<CardGrid>`、`<MetricValue>`），并通过 `extensions/index.ts` 的 `themeTokens` 调整品牌色，确保暗色模式对比度、键盘焦点环、ARIA 语义与零抖动布局一致。
- **双语词条一致性**：所有面向用户的文本须同时维护在 `apps/web/lib/i18n/en.ts` 与 `apps/web/lib/i18n/zh-CN.ts`（或扩展区的 `i18nOverrides`），并保持编译期与单测键集完全一致。

### 6.2 五项不可违背的布局稳定性不变量

对现有 `apps/web/` 的专项审计定位了一类系统性水平抖动与 CLS 闪烁问题（例如在能力中心、制品库、项目空间或控制平面切换状态筛选条件时，居中 `max-w-6xl` 主体左右跳动，或对话消息超过一屏后相对底部悬浮输入框左偏 3 px）。所有新建页面、扩展页面以及规划中的 `@veronica/ui` 壳层**必须**从结构上满足以下五条不变量：

1. **滚动容器槽位预留（根治滚动条显隐引发的水平偏移）**
   - **根因机制**：全局样式设置 `*::-webkit-scrollbar { width: 6px; height: 6px; }` 会让 Chromium/Edge/Safari 退出 macOS 原生悬浮滚动条模式，改为仅在发生纵向溢出时临时挤占 6 px 布局宽度（Firefox `scrollbar-width: thin` 为约 8 px）。在居中对齐（`mx-auto max-w-*`）页面中，筛选或异步加载一旦跨过单屏高度阈值，`clientWidth` 立即增减 6–8 px，导致整页内容水平跳动 3–4 px。
   - **强制规则**：所有页面主体、弹窗、抽屉与右侧检查面板的滚动容器必须显式预留滚动条槽位（`scrollbar-gutter: stable; overflow-y: auto; overflow-x: clip;`）。对于对话流与底部悬浮输入框这类需要严格对齐中轴线的居中阅读列，应使用 `scrollbar-gutter: stable both-edges` 锁定双侧中线。优先采用标准 `scrollbar-width: thin` + `scrollbar-gutter: stable`（或真正的悬浮滚动条组件），避免用全局 `::-webkit-scrollbar` 固定宽度破坏悬浮滚动条。

2. **统一壳层几何令牌与首帧渲染前同步初始化**
   - 通过单一 CSS 自定义属性契约统一所有页面骨架：一致的顶栏高度（`--shell-header-h: 2.75rem`）、一致的内容宽度档位（`--page-max-w: 72rem`、`--reading-max-w: 48rem`）与一致的同级页面内外边距（禁止不同子页面分别硬编码 `px-3.5`、`px-5` 或外层 `p-4`）。
   - 首帧前内联脚本写入的 CSS 变量名必须与布局样式实际读取的变量名严格一致（避免诸如脚本写入 `--ws-left-w`/`--ws-right-w` 而 CSS 实际读取 `--resized-width` 的死变量失配）。
   - 在首帧绘制前同步解析持久化的主题、语言（`en` / `zh-CN`）与桌面端断点，彻底消除中文用户在首帧后的 `en -> zh-CN` 宽度重排及暗色模式图标闪白。认证与数据加载期间保持壳层框架挂载并在槽位内渲染骨架屏，禁止用整页纯文本加载态替换整个视口。

3. **定宽轨道网格、固定列宽表格、稳定筛选栏与等宽数字**
   - **卡片网格**：统一强制 `grid-template-columns: repeat(N, minmax(0, 1fr))`，并在**每一类**卡片节点上同时设置 `min-w-0 overflow-hidden`，防止超长等宽字体 ID、`canonical_ref` 或 URL 撑破网格轨道。
   - **数据表格**：凡支持行内编辑（`<Input>`、图标选择器）或筛选的表格一律采用 `table-layout: fixed`（`table-fixed`）并声明显式列宽（`<colgroup>` 或固定宽度操作列），防止点击编辑或筛选行时全表列宽跳动。
   - **筛选与页签工具栏**：主页签、状态筛选胶囊与搜索框使用固定最小高度槽位（`min-h-9`）；二级筛选条采用预留槽位或紧凑弹层，避免切换页签时内容区纵向跳动。
   - **动态计数与计时器**：所有徽章计数、预算 Token 读数、延迟数值与每秒跳动的计时器一律启用 `tabular-nums`。

4. **确定性四态异步渲染与脱离文档流的瞬态状态条**
   - 严格区分 `loading | error | empty | ready` 四态，严禁让 `loading === true` 落入 `empty` 分支（消除目录加载/刷新时的「伪空态高度塌陷 -> 数据返回后滚动条再现」抖动）；后台刷新期间保留上一次有效数据（stale-while-revalidate），不要把区块塌陷为 `null`。
   - 瞬态执行进度条、上下文压缩提示与未保存警告应放入预留定高顶栏槽位或浮动层，不要条件性地插入到滚动区域上方的普通 flex 文档流中。
   - 禁止在布局容器与卡片上使用宽泛的 `transition-all`，须改为精确属性（`transition-colors`、`transition-opacity`、`transition-transform`）。

5. **自动化防抖动回归门禁**
   - 通过静态规则禁止未经 `scrollbar-gutter: stable` 保护的裸 `overflow-y-auto`、缺少 `min-w-0` 约束的网格卡片及布局容器上的 `transition-all`。
   - 在浏览器端到端测试（Playwright）中断言：在能力中心、制品库、项目空间、控制平面与对话区切换各筛选/页签状态（覆盖溢出与非溢出边界）时，标题、页签栏、筛选栏与网格左右边界的 `getBoundingClientRect().x` 偏移量恒为 `0`，且 `en` / `zh-CN` 冷启动 `CLS === 0`。

---

## 7. 部署拓扑与安全响应头

### 7.1 拓扑一：同源共置部署（推荐默认）

单个 HTTPS 源站同时承载四套 SPA —— 用户工作区（`/`）、租户管理台（`/tenant`）、平台控制平面（`/admin`）、公开免登录页（`/share/*`、`/p/*`）与 BFF（`/api/*`），对应 [deploy/compose/studio.yaml](../deploy/compose/studio.yaml)；同时将无 Cookie 隔离预览服务（`scripts/preview-server.ts`）部署在**独立的跨站 HTTPS 源站**（绝不与 Studio 共享 Cookie 域）：

- **优势**：零 CORS 复杂度、单一 OIDC 回调地址（`OIDC_REDIRECT_URI`）、统一的 `STUDIO_SITE_ORIGIN`（供 Collabora/ONLYOFFICE 专业 Office 套件与沙箱实时流 `[composable.live].allowed_origins` 校验），并与本地 `pnpm bootstrap` 及容器化 Docker Compose 开箱即用对齐。
- **必备安全响应头**（由 [securityHeaders.ts](../apps/web/server/standalone/securityHeaders.ts) 与 [csp.ts](../apps/web/lib/security/csp.ts) 在所有响应上强制下发，并在入口反代保持一致）：
  - 全局 `/*`：`X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: strict-origin-when-cross-origin` 以及 CSP（`frame-ancestors 'none'`）。
  - 公开媒体交接 `/p/*`（及私有分享令牌页）：`Referrer-Policy: no-referrer`、`Cache-Control: no-store, private`、`X-Robots-Tag: noindex, nofollow`。

### 7.2 拓扑二：企业级分源与网络隔离部署

由于租户管理台 SPA（`dist/tenant-console`）不含任何平台运维代码与 `/api/platform/*` 调用，企业环境可以将 `/admin` 完全隔离在内网 VPN / mTLS 后方，同时在客户侧边缘继续安全提供用户工作区与租户自助管理台（`/tenant/*`，含租户视角 `/tenant/api-docs`）：

| 源站 | 网络可达范围 | 承载界面面与 Compose 叠加层 | BFF 边缘策略 |
| :--- | :--- | :--- | :--- |
| `https://admin.corp.internal` | 仅限内网 VPN / mTLS | 平台控制平面（`dist/control-plane`，基础路径 `/admin/` 或分源 `VITE_CONTROL_PLANE_BASE=/`）+ BFF（[deploy/compose/control-plane.yaml](../deploy/compose/control-plane.yaml)） | `BFF_ENABLE_PLATFORM_API=1`、`BFF_CONTROL_PLANE_DIST_DIR=/app/dist/control-plane`、`BFF_STUDIO_DIST_DIR=""`、`BFF_TENANT_CONSOLE_DIST_DIR=""`、`BFF_PUBLIC_SURFACES_DIST_DIR=""`；独立 OIDC 回调 |
| `https://app.corp.example` | 企业内网 / 客户侧边缘 | 用户工作区（`dist/studio`）+ 租户管理台（`dist/tenant-console`，`/tenant/*`）+ 公开页面（`dist/public-surfaces`）+ BFF（[deploy/compose/studio.yaml](../deploy/compose/studio.yaml)） | `BFF_ENABLE_PLATFORM_API=0`（边缘硬阻断 `/api/platform/*` 并返回 `403 platform-api-disabled`，同时 `/api/dev/openapi` 收窄为租户视角）、`BFF_CONTROL_PLANE_DIST_DIR=""`（卸载 `/admin`）；亦可将租户台单独拆源（`VITE_TENANT_CONSOLE_BASE=/` 与 `BFF_TENANT_CONSOLE_DIST_DIR`）；独立 OIDC 回调 |
| `https://preview.corp-sandbox.example` | 独立无 Cookie HTTPS 源站 | 隔离预览服务 `scripts/preview-server.ts`（`/frame`、`/healthz`） | 设置 `STUDIO_ORIGIN=https://app.corp.example`；不共享 Cookie 或鉴权头 |

### 7.3 跨源契约与多副本运维核查

- **辅助通道精确源站绑定**：
  - 沙箱实时画面（`ComputerLiveViewer.tsx`）：浏览器持一次性 `connection_ticket` 直连沙箱 `wss://` 网关，应用源站必须精确列入 `[composable.live].allowed_origins`。
  - 专业 Office 套件（`OfficeEngineFrame.tsx`）：应用源站必须与 `STUDIO_SITE_ORIGIN`、`VERONICA_OFFICE_POSTMESSAGE_ORIGIN` 及 Collabora `--o:net.frame_ancestors` 一致。
  - 无 Cookie 隔离预览（`IsolatedPreview.tsx` + `lib/security/csp.ts` + `server/standalone/runtimeConfig.ts`）：在容器运行时设置 `VERONICA_ISOLATED_PREVIEW_ORIGIN` 即可生效（无需重构建镜像），独立 BFF 通过 `GET /api/config` 下发并自动对齐 CSP `frame-src`（旧变量 `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN` 与 `NEXT_PUBLIC_PREVIEW_ORIGIN` 仍保留低优先级向后兼容）。
- **BFF 多副本扩展注意**：当前 `apps/web/server/` 中的会话吊销表（`server/auth/session.ts`）与公开分享/媒体交接限流器（`server/share/rateLimiter.ts`、`server/handoff/rateLimiter.ts`）为进程内内存实现；横向扩展多副本 BFF 前需启用粘性会话或接入共享 Redis/PostgreSQL 存储。

---

## 8. 上游升级 SOP 与合入前验证清单

下游分叉仓库升级到新的 Veronica 上游版本时，按以下可重复步骤执行：

1. **拉取并审阅上游契约变更**：
   ```bash
   git fetch upstream
   git log HEAD..upstream/main --oneline
   git diff HEAD..upstream/main -- apps/web/plugins/registry.ts apps/web/lib/workspace/studioPluginHost.ts apps/web/studio.policy.ts
   ```
2. **在独立升级分支干净合入**：
   ```bash
   git checkout -b chore/upgrade-veronica
   git merge upstream/main
   ```
   只要下游改动严格收口在 `apps/web/extensions/**` 与 `extensions/modules/**`，常规升级可避免核心文件冲突。
3. **运行全链路回归验证**：
   ```bash
   # 1. 空白与格式检查
   git diff --check

   # 2. 平台底座防漂移与集成回归（Python 3.14+ 统一使用 -B）
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests/integration/test_platform_foundation_sync.py
   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

   # 3. 独立 Go Witness 离线校验器
   (cd tools/witness_go && go vet ./... && go test -count=1 ./...)

   # 4. Web Studio 单测、严格 TypeScript 类型检查与生产构建
   (cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
   ```
4. **重新准入自定义受治理扩展模块并验证预发环境**：若更新了 `extensions/modules/` 下的自定义模块，请重新计算 `manifest_digest` 并经 `/tenant/modules` 或 `/v1/tenants/{tid}/modules/{module_dir}/admit` 重新准入；在预发环境逐项确认 `/health`、`/ready`、`/workspace`、`/tenant`、`/tenant/api-docs`、`/admin`、`/admin/api-docs`、`/ext/<slug>`、HITL 门禁以及各筛选态零水平抖动后再发布生产。

---

## 9. 关联文档

- [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md)：所有权边界表、下游受治理扩展模块隔离（`VERONICA_EXTRA_MODULES_DIR`）与治理红线
- [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md)（[English](EXTENSION_SDK_GUIDE.md)）：`StudioPluginHost`、`CAP-03` CAS 文档与动作、`CAP-04` CoW 流式归约、`CAP-05` 编译器级无脚本预览/放映舞台/二维码、`CAP-07` 受治理扩展模块清单、`CAP-08` 声明式外部技能与 `CAP-14` ZIP/媒体交接完整配方
- [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)（[English](PLATFORM_EXTENSION_FOUNDATION.md)）：`CAP-01`–`CAP-14` 权威能力状态与验证边界
- [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)（[English](PLATFORM_REQUIREMENT_INTAKE.md)）：跨团队提交领域无关底座缺口的标准模板与红线
- [统一双模式浏览器与本地浏览器连接器架构规范](BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md)（[English](BROWSER_CONNECTOR_ARCHITECTURE.md)）：模式 1 云端沙箱浏览器与模式 2 本地 MV3 浏览器连接器的架构设计与底座准入提案
- [实机演示与可运行示例](EXAMPLES.zh-CN.md)（[English](EXAMPLES.md)）：一键启动脚本、零依赖 Python 演示与扩展区定制示例
- [部署与运维指南](DEPLOYMENT.zh-CN.md)（[English](DEPLOYMENT.md)）：容器化 Docker Compose、PostgreSQL 18 高可用、Ed25519 轮换与 Kubernetes 清单
