<p align="right"><a href="EXAMPLES.md">English</a> · <a href="EXAMPLES.zh-CN.md"><strong>简体中文</strong></a></p>

# 实机演示与可运行示例

本文档展示 Veronica 实际运行时的界面效果，并提供可直接复制执行、零第三方依赖的端到端示例代码，帮助开发者在几分钟内直观体验完整能力。

---

## 1. 界面实机效果：四 SPA 工作区、租户管理台、平台控制平面与开发文档

在 **Node.js 26+（Active LTS）** 与 **pnpm 12+** 环境下，一条命令即可启动完整演示环境：

```bash
cd apps/web && pnpm install && pnpm bootstrap
# 启动完整本地开发栈（极简按需可组合沙箱 + 动态 office 能力槽 + 主题化 Collabora 专业 Office 套件）：
node scripts/bootstrap.mjs --with-sandbox
```

### 用户工作区 SPA（`/chat`、`/workspace`）

![Veronica 用户工作区实机截图](assets/studio-workspace.png)

界面核心亮点：
- **左侧导航栏**：中性单色工作区导航（新建对话、项目空间、能力中心、产物库）、按角色动态显示的三平面切换器（工作区 / 租户管理 / 平台运维，跨 SPA 零闪烁过渡），以及面向有权限开发者的底部 **开发文档** 快捷入口（直达 `/tenant/api-docs?view=guide`）。
- **中间主舞台**：技能启动卡片（启用 `VITE_VERONICA_PLUGIN_PACKS` 时自动呈现官方可选包）、由零依赖 BFF 服务端签名驱动的实时 SSE 流式对话、拖拽/粘贴附件上传与结构化交互决策卡片。

### 租户管理台 SPA（`/tenant`）

![Veronica 租户管理台实机截图](assets/studio-tenant-console.png)

界面核心亮点：
- **独立客户侧租户自助治理（`spa/tenant-console`）**：默认进入 **Agent 预算授权**首页（`/tenant`，支持预算预设、模型白名单签发与一键吊销），左侧覆盖受治理模块与外部 MCP、租户技能与扩展编排、沙箱连接、预览与存储治理（20 种格式中 15 种支持在线编辑——含 OOXML 与纯标准库预写安检的 ODF `odt`/`ods`/`odp`，5 种只读格式配 `<CircleHelp>` 说明提示，全站统一单色 `<FileTypeIcon>`）、应用配置、审计快照与租户视角开发文档——零平台运维代码，可在 `BFF_ENABLE_PLATFORM_API=0` 的边缘安全运行。

### 平台控制平面 SPA（`/admin`）

![Veronica 平台控制平面实机截图](assets/studio-control-plane.png)

界面核心亮点：
- **纯粹跨租户平台运维（`spa/control-plane`）**：默认进入 **租户注册与生命周期管理**首页（`/admin`，多租户注册、配额查看与 CAS 校验的 `active` / 冻结 `423` / 归档 `410` 状态流转），左侧覆盖平台能力授权（4 层向后兼容目录多语言驱动的双列卡片）、多模型 Provider 注册与动态路由、动态 RBAC 策略、预算冻结与恢复、哈希链平台审计账本与全量开发文档——可独立隔离在内网 VPN/mTLS 后方。

### 内置零 CDN 开发文档（`/tenant/api-docs`、`/admin/api-docs`）

![Veronica 内置开发文档实机截图](assets/studio-developer-docs.png)

界面核心亮点：
- **自助定制指南与 API 发现**：默认展示 4 章交互式 **定制开发指南**（定制架构与扩展分层、插件与扩展开发、目录多语言覆盖、独立自定义应用模板），同时内置 **后端 OpenAPI 参考**（实时检索、标签/方法筛选、防环递归 `$ref` 模型展开、可复制后端 cURL 与 BFF `fetch` 代码片段、一键下载与 `python3 -B -m veronica.cli export-openapi` 一致的 OpenAPI 3.1.0 JSON）以及 **BFF 路由与 SSE 协议** 目录。

---

## 2. 可运行示例一：受治理 OpenAI SSE 流式网关 + 硬预算熔断 + 加密擦除

纯 Python 3.14+ 标准库实现（零外部依赖），一条命令即可完整跑通：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py
```

源码路径：[examples/governed_openai_sse_demo.py](../examples/governed_openai_sse_demo.py)

实测关键输出：

```text
=== 1. Tenant Admin (alice) issues Agent Grant for Bob ===
HTTP 200: {"allowed_models": ["gpt-4o-mini"], "budget_token_limit": 120, ...}

=== 2. Bob runs governed OpenAI Chat Completions SSE stream ===
HTTP 200 (first 4 SSE lines):
  data: {"id":"chatcmpl-openai-gw-grant-demo-01-turn-0001","object":"chat.completion.chunk",...}
  data: {"id":"chatcmpl-openai-gw-grant-demo-01-turn-0001","choices":[{"delta":{"content":"[veronica-stub-llm:gpt-4o-mini]"}}]}
  ...

=== 3. Model allowlist violation fails closed (403) ===
HTTP 403: {"error": "agent-model-not-allowed:unapproved-model-xl"}

=== 4. Hard token budget circuit breaker fails closed (403) ===
HTTP 403: {"error": "agent-budget-exceeded"}

=== 5. Governed branching session + v2 cryptographic erasure ===
HTTP 200: {"deletion_state": "deleted", "erasure_guarantee": "sqlite-secure-delete-and-wal-checkpoint", "erasure_proof_version": 2, ...}

=== 6. Read-only Auditor (carol) exports & offline-verifies Agent audit snapshot ===
Offline verifier result: verified=True tenant=acme

DEMO_PASSED: Sig v2 + SSE + budget circuit breaker + cryptographic erasure + offline audit verified.
```

---

## 3. 可运行示例二：多模型动态路由 + 租户级覆盖 + 租户冻结（423）+ 哈希链审计

演示平台控制平面注册租户、拦截禁止的内部环境变量密钥外泄（`400`）、注册全局 OpenAI 兼容 Provider 并实时探测 `/models`、用租户级无密钥本地 Provider 覆盖路由、冻结租户（`423`）以及验证哈希链平台审计账本：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/provider_routing_and_rbac_demo.py
```

源码路径：[examples/provider_routing_and_rbac_demo.py](../examples/provider_routing_and_rbac_demo.py)

实测输出：

```text
=== 1. Register tenant `acme` in Platform Control Plane ===
HTTP 201: state=active version=1

=== 2. Reject internal secret exfiltration & register global provider (env-var ref only) ===
Forbidden env var rejected -> HTTP 400: control-plane-forbidden-api-key-env-var
Global provider health probe -> HTTP 200: reachable=True models=2

=== 3. Execute tenant turn routed to global provider, then override with keyless tenant provider ===
Turn 1 routed to provider=deepseek-global: Served via authenticated-global provider.
Turn 2 routed to provider=acme-ollama-override: Served via keyless-local-override provider.

=== 4. Suspend tenant (HTTP 423) & inspect hash-chained Platform Audit Ledger ===
Suspended tenant turn blocked -> HTTP 423: tenant-suspended:acme
Platform audit ledger -> HTTP 200: items=4 latest_action=tenant.transition.suspended hash_chain_linked=True

DEMO_PASSED: Provider routing, tenant override, suspension (423), and audit chain verified.
```

---

## 4. 可运行示例三：Office 套件主题契约、按需 `office` 能力槽与受控只读分享

零第三方依赖纯 Python 3.14+ 验证按需加载的 `office` 沙箱能力清单（`deploy/sandbox/plugins/office/`）、默认 fail-closed 预览策略与 Office 套件预设、按文档类型区分的 Collabora WOPI 启动参数（`v_doctype=spreadsheet|presentation|text`、只读与编辑权限围栏），以及不泄露租户/会话/路径的受控对外只读分享：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/office_and_preview_studio_demo.py
```

源码路径：[examples/office_and_preview_studio_demo.py](../examples/office_and_preview_studio_demo.py)

---

## 5. 可运行示例四：零依赖 OTLP 链路追踪与 Langfuse v4 隐私/授权边界

无需启动容器或连接外部服务，纯 Python 3.14+ 演示 Veronica 内部链路追踪与 OTLP 导出管线：验证未注入导出授权器时对接外部 Langfuse Cloud 默认 fail-closed 拦截（`DenyAllExportAuthorizer`）、向进程内回环 Collector 导出完整的 Langfuse v4 因果链路树（`x-langfuse-ingestion-version: 4`、Basic Auth、Token 统计与白名单模型），并在最终线协议字节上验证 `prod_zero_pii` 闭集隔离与 `dev_whitebox` 的 URL 凭据剥离及 `reasoning_content` 阻断：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

源码路径：[examples/governed_otlp_langfuse_demo.py](../examples/governed_otlp_langfuse_demo.py)

预期终端输出：

```text
=== 1. Fail-Closed Default Governance (External Langfuse Cloud Without Export Authorizer) ===
  Verified fail-closed external runtime export: enabled=1 authorizer_configured=0 auth_denied_total=1 exported=0

=== 2. Offline Loopback Langfuse v4 Trace Tree (`prod_zero_pii`) ===
  Exported trace_id=... spans=9 header(x-langfuse-ingestion-version)=4 model=veronica-stub-v1 wire=gemini_generate usage_details={"input":62,"input_cache_read":80,"output":58,"total":200} exported_total=9

=== 3. `dev_whitebox` URL Credential Stripping & Reasoning Isolation ===
  Exported redacted dev_whitebox trace_id=... verified URL credentials stripped ([REDACTED_QUERY]) and zero secret/reasoning leaks.

DEMO_PASSED: Governed OTLP/Langfuse v4 trace tree, redaction boundaries, and fail-closed authorization verified.
```

如需同时针对运行中的本地或私网 VPC Langfuse v4 实例验证实时合成链路写入与 `/api/public/v2/observations` 回读，可附加 `--live` 并设置 `VERONICA_DEMO_LANGFUSE_URL`、`VERONICA_DEMO_LANGFUSE_PUBLIC_KEY` 与 `VERONICA_DEMO_LANGFUSE_SECRET_KEY`（详见 [OTLP 遥测与 Langfuse 集成指南](OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)）。

---

## 6. 在免冲突扩展区完成 Web Studio 二次定制（`apps/web/extensions/`）

**请勿直接修改** `apps/web/studio.config.ts` 或 `apps/web/studio.policy.ts`。业务团队应在上游保留为空桩的下游扩展区（`apps/web/extensions/index.ts` 与 `apps/web/extensions/policy.ts`）中定制品牌视觉、自定义插件、`/ext/<slug>` 页面与服务端 HITL 审批门禁工具，无需触碰 BFF 认证、Sig v2 签名或上游核心代码：

```ts
// apps/web/extensions/index.ts
import { defineStudioExtension } from '../plugins/registry';

export const studioExtension = defineStudioExtension({
  branding: {
    productName: 'Acme AI 工作台',
    tagline: '受治理的企业级多租户 Agent 平台',
    logoText: 'A',
    accentColor: '#0ea5e9',
    accentMuted: 'rgba(14, 165, 233, 0.14)',
  },
  // 无需改动 studio.config.ts 即可按需隐藏指定内置示例技能
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [/* 自定义 StudioPlugin 列表 */],
  pages: [/* 可选 /ext/<slug> 扩展页面定义 */],
});
```

```ts
// apps/web/extensions/policy.ts（严禁引入 React / JSX / 浏览器 DOM 依赖）
// 在上游 apps/web/studio.policy.ts 的 DEFAULT_HITL_APPROVAL_TOOLS 基础上严格增量叠加，
// 并同时在 BFF 服务端路由与 Workspace UI 中强制生效。
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [
  'custom_write_module',
];
```

官方可选插件包（`wechat-article`、`xiaohongshu-note`）在上游默认关闭，可通过构建期环境变量 `VITE_VERONICA_PLUGIN_PACKS` 按需启用（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`，详见 [官方可选插件包目录](../apps/web/plugins/packs/README.zh-CN.md)）。如需从零构建基于 Veronica BFF 契约的自定义 SPA，可直接复制 [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.zh-CN.md) 起步模板。完整的分层定制架构、多 SPA 解耦、BFF/SSE 线协议与上游升级 SOP，请参阅 [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md) 与 [业务二次开发与升级规范](BUSINESS_DEVELOPMENT_GUIDE.md)。

如需切换为企业 OIDC 单点登录（Okta、Entra ID、Keycloak、Google Workspace），直接通过环境变量启用即可，无需改代码：

```bash
export STUDIO_AUTH_MODE=oidc
export OIDC_ISSUER_URL=https://idp.example.com
export OIDC_CLIENT_ID=veronica-studio
export OIDC_CLIENT_SECRET='<oidc-client-secret>'
export OIDC_REDIRECT_URI=https://studio.example.com/api/auth/oidc/callback
```

---

## 7. 离线 OpenAPI 导出与 Python + Go 跨语言审计验真示例

零外部依赖离线导出确定性 OpenAPI 3.1.0 规范（与 `GET /openapi.json`、`GET /api/dev/openapi` 保持一致）：

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json
```

通过 `/ui`、`/tenant/snapshots` 或 `GET /v1/tenants/{tenant}/agent/audit` 导出任意租户审计快照后，可在完全断网环境下使用双语言独立复核：

```bash
# Python 3.14+ 离线校验（零外部依赖）
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli \
  verify-agent-audit-snapshot --file agent_audit.json

# 独立 Go 1.26+ Witness 离线校验（零外部依赖）
(cd tools/witness_go && go run . verify-agent-audit /path/to/agent_audit.json)
```

校验通过均返回 `"verified": true`；任何字段篡改、计数篡改或成熟度标志伪造都会立即以非零退出码拒绝（fail-closed）。
