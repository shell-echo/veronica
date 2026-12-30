<p align="right"><a href="BROWSER_CONNECTOR_ARCHITECTURE.md">English</a> · <a href="BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md"><strong>简体中文</strong></a></p>

# 统一双模式浏览器与本地浏览器连接器架构规范

本文档定义 Veronica 的**统一双模式浏览器架构（Unified Two-Mode Browser Architecture）**，并严格按照 [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) 提交平台能力缺口提案，说明如何将基于 `shell-echo/browser-client-monorepo`（Chrome/Edge Manifest V3 扩展与 `@browser-client/{browser-agent,extension-sdk}`）的本地用户浏览器连接器接入 Veronica 受治理运行时，同时 100% 保持现有沙箱、BFF、CSRF、出站安全策略、HITL 与 BP03R2 擦除不变量不受削弱。

> **诚实性与实现状态边界**
>
> - **当前已实现（模式 1 + 可选 BFF 通道底座）**：Veronica 已在 `CAP-10`（`partial`）下实现受治理的服务端沙箱浏览与实时人工接管能力：`veronica.sandbox.browser@1.0.0/browser-semantic-v1`、`veronica.sandbox.observation@1.0.0/observation-v1`、`veronica.sandbox.takeover@1.0.0/takeover-v1`、`veronica.sandbox.recording@1.0.0/recording-v1`（[sandbox_contract.py](../src/veronica/sandbox_contract.py)）、[sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py)、[sandbox_interaction.py](../src/veronica/sandbox_interaction.py)、[computer_service.py](../src/veronica/computer_service.py) 及 [ComputerLiveViewer.tsx](../apps/web/components/workspace/ComputerLiveViewer.tsx)，并已提供默认关闭的 BFF `/api/connector/*` 安全通道底座（[connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts)，强制 32 位扩展 ID 钉扎、常量时间 HMAC Bearer 验签、吊销注册表，以及 `/events` 与 `/actions` 的 fail-closed `501 connector-upstream-not-configured` 占位响应）。
> - **规划提案（模式 2 后端端口与 MV3 客户端）**：下文所述的后端 BP02 端口 `veronica.client.browser_connector@1.0.0/mv3-agent-v1`、将 `/api/connector/{events,actions}` 接入 Veronica 上游执行路由以及 MV3 扩展客户端集成仍属于**架构设计规范与平台能力缺口提案**，目前**尚未**在本仓库中实现。
> - **治理与信任边界分级**：后续落地的模式 2 端口在通过正式 BP02/BP05 冻结评审前，必须诚实标注为 `experimental`（`application_internal_prototype`、`prototype_only=true`、`production_approved=false`）；绝不可将不受信任的客户端本地浏览器与服务端隔离容器/微虚拟机沙箱混为一谈。

---

## 1. 统一双模式浏览器模型

企业级与开发者 Agent 场景需要两种信任边界截然不同的浏览器执行模式，二者必须在契约与治理层面严格隔离：

| 对比维度 | 模式 1：云端沙箱浏览器（当前已实现，`CAP-10`） | 模式 2：本地用户浏览器连接器（规划提案） |
| :--- | :--- | :--- |
| **执行宿主** | 服务端隔离容器 / 微虚拟机（`shell-echo/sandbox` 或已准入的第三方沙箱 Provider） | 用户本机 Chrome / Edge 浏览器内的受加固 MV3 扩展（基于 `shell-echo/browser-client-monorepo`） |
| **BP02 端口标识** | `veronica.sandbox.browser@1.0.0/browser-semantic-v1`（`internal`）+ `observation` / `takeover` / `recording` | `veronica.client.browser_connector@1.0.0/mv3-agent-v1`（`experimental`，提案） |
| **信任边界** | 服务端强制容器隔离、出站白名单与独立文件系统 | **非受信任客户端宿主**：客户端自声明仅用于发现与诊断，严禁扩大服务端权限或冒充容器隔离 |
| **用户 Cookie 与登录态** | 临时沙箱配置目录；需在接管时显式登录 | **永不离开 Chrome**：直接在用户已授权标签页内协作，并保持无痕/常规分上下文隔离 |
| **实时画面与人工接管** | `ComputerLiveViewer.tsx`（`product-rfb.v1` / WebRTC）配合独占 `control_lease_id` + `control_fence` 热切换 | **原生无缝**：用户直接在侧边栏旁观看真实标签页并随时介入操作，侧边栏内置一键 `control.pause` / `control.revokeAll` 急停 |
| **典型适用场景** | 无人值守公开调研、预发/公开站点自动化测试、可复现制品采集、隔离下载 | 已登录企业内网门户与 SaaS 系统操作、禁止导出 Cookie 的人机协同审批与表单/文档流转 |

```mermaid
flowchart TD
    CORE["Veronica Python ASGI 内核 (BP02 / BP03 / BP04 / HITL / 审计 / BP03R2)"]

    subgraph Mode1["模式 1：云端沙箱浏览器 (当前已实现 - CAP-10)"]
        SBX_AD["沙箱边界与 Computer Service"]
        SBX_VM["隔离沙箱容器 / 微虚拟机 (CDP + RFB / WebRTC)"]
        LIVE["Studio ComputerLiveViewer (control_lease_id + control_fence)"]
        CORE -->|"Sig v2 / 受治理工具"| SBX_AD
        SBX_AD --> SBX_VM
        LIVE -.->|"一次性 connection_ticket"| SBX_VM
    end

    subgraph Mode2["模式 2：本地用户浏览器连接器 (规划提案 - Experimental 端口)"]
        BFF_CONN["BFF 可选 /api/connector/* (OIDC PKCE Bearer + BFF_ALLOWED_EXTENSION_IDS)"]
        SIDEPANEL["路径 2A：MV3 扩展侧边栏 (ui 上下文, sidepanel.html)"]
        LOCAL_MCP["路径 2B：本地显式开启的 Native MCP 适配器 (stdio, createMcpBrowserAgentServer)"]
        NATIVE_HOST["Native Messaging Host (createNativeHostPort, 4 字节小端 JSON)"]
        SW["MV3 Service Worker Broker (sites.allow, documentId 授权, 速率限制)"]
        DOM["隔离世界 DOM Agent (mountDomPageAgent + page-policy)"]
        CORE -->|"Sig v2"| BFF_CONN
        BFF_CONN <-->|"HTTPS + SSE/流式通道 (Bearer 存于 chrome.storage.session)"| SIDEPANEL
        SIDEPANEL -->|"chromeTransport()"| SW
        CORE -.->|"仅限本地自托管显式开启"| LOCAL_MCP
        LOCAL_MCP -->|"stdio JSON-RPC"| NATIVE_HOST
        NATIVE_HOST -->|"broker.attachNative (nativeHosts 白名单)"| SW
        SW -->|"仅限用户授权标签页"| DOM
    end
```

### 1.1 为什么选择混合集成模式而非整库替换

对 `shell-echo/browser-client-monorepo` 的核查表明，该仓库提供了高严谨度的 MV3 浏览器连接底座（`apps/extension`、零运行时依赖的 `@browser-client/browser-agent` 与 `@browser-client/extension-sdk`），且明确不包含服务端 BFF、RFB/WebRTC 推流、CDP 调试器或任意脚本执行；同时其 `packages/ui` 基于 `@base-ui/react`（21 个组件），与 Veronica 现有的 Radix UI 组件体系（28+ 原语及 Monaco、xterm、Mermaid、PreviewHost、ComputerLiveViewer）不直接兼容。

因此采用**混合集成模式（Hybrid Integration）**：
- Veronica 保持 Python 优先的零依赖内核以及基于 Radix UI 的 Web 工作台与控制平面架构。
- 模式 2 直接基于 `shell-echo/browser-client-monorepo` 派生独立的 MV3 浏览器连接器客户端（移除无关的 `web`/`admin` 模板应用，保留 `apps/extension` 与 SDK 工具链），并消费冻结的 `apiVersion: 1` 契约及经 SHA-256 校验的 SDK 发布产物（`release-manifest.json` + `SHA256SUMS.txt`）。

---

## 2. BP02 能力端口、Broker 作用域约束与三层信任模型

### 2.1 诚实的 BP02 端口标识

模式 2 必须作为独立于 `veronica.sandbox.browser` 的新端口声明：

- **规范引用（Canonical Ref）**：`veronica.client.browser_connector@1.0.0/mv3-agent-v1`
- **成熟度分级（Classification）**：`experimental`（默认关闭，须经平台/租户显式授权与 RBAC 准入；不改变 `production_approved=false`，不代表 Kernel-v1 冻结）
- **三层信任边界（遵循 [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) §7.3）**：
  1. **客户端 / 扩展自声明**（扩展版本、宣称能力、标签页标题）：仅作发现与诊断信息，**严禁**据此扩大 Veronica 服务端权限、绕过租户能力边界或推断容器隔离。
  2. **受控验证证据**：协议版本协商、固定扩展 ID 白名单校验、OIDC PKCE Bearer 令牌绑定与 Schema 校验。
  3. **受信控制边界证据**：Veronica 服务端 RBAC、`CAP-03` HITL 审批记录、BP04 操作意图与派发账本及哈希链审计记录。

### 2.2 `@browser-client/extension-sdk` Broker 的关键作用域约束

`@browser-client/extension-sdk`（`broker.mts`）将连接会话严格划分为三类上下文：

| Broker 上下文 | 传输来源 | 跨源多标签页控制 | `editor.*` 能力 | 对 Veronica 架构的直接影响 |
| :--- | :--- | :--- | :--- | :--- |
| **`web`** | 普通网页调用 `chromeTransport(extensionId)` | **禁止**（严格限制在自身已批准源站的文档作用域内） | 仅在已批准源站允许 | 普通 Veronica Studio 网页标签页**无法**列举、切换、打开或操作任意第三方站点标签页 |
| **`ui`** | 已打包的 MV3 扩展**侧边栏** / 弹窗 / 设置页（`sidepanel.html`） | **允许**（仅限用户显式授权的站点：`sites.allow` + `optional_host_permissions`） | 当前不向 `ui` 暴露 | **云端/企业部署默认传输路径（路径 2A）** |
| **`native`** | 本地 Native Messaging 宿主进程（`broker.attachNative` + 精确 `nativeHosts` 白名单） | **允许**（仅限用户显式授权的站点：`sites.allow` + `optional_host_permissions`） | 当前不向 `native` 暴露 | **本地 CLI / 桌面 / 自托管显式开启路径（路径 2B）** |

正因 `web` 上下文无法跨源操控第三方网页，模式 2 明确采用**路径 2A（Chrome 侧边栏）**作为云端/企业默认方案，采用**路径 2B（Native Messaging -> MCP）**作为本地自托管可选方案。

---

## 3. 传输拓扑 2A：Chrome/Edge MV3 侧边栏 + 可选 `/api/connector/*` 通道（云端/企业默认）

### 3.1 为何不能直接复用现有 Studio `/api/*` Cookie 路由或 `<iframe>` 嵌套

经源码核查，Veronica 现有 BFF 安全策略必然阻止这两种捷径：

1. **Cookie 与 CSRF 拒绝**：`apps/web/server/auth/session.ts` 签发的会话 Cookie 为 `HttpOnly; SameSite=Lax; Secure`（跨站 `chrome-extension://<ext-id>` 的 POST/SSE 请求不会携带），且 `verifySameOrigin` 严格拒绝非 `http:`/`https:` 或非同源的 `Origin` 请求头（返回 `403 csrf-origin-invalid` / `csrf-origin-mismatch`）。
2. **禁止内嵌且破坏 `ui` 上下文**：`apps/web/server/standalone/securityHeaders.ts` 下发 `X-Frame-Options: DENY`，`apps/web/lib/security/csp.ts` 下发 `frame-ancestors 'none'`。放宽防点击劫持头既不可接受，也会导致侧边栏内嵌的 Studio `<iframe>` 退化为 **`web` 上下文**而非扩展 **`ui` 上下文**，依旧被 `broker.mts` 阻止跨源标签页控制。

### 3.2 专用可选 `/api/connector/*` 通道设计

路径 2A **100% 保持现有 Studio 全部路由的安全响应头与 Cookie 约束不变**（`SameSite=Lax`、`verifySameOrigin`、`X-Frame-Options: DENY` 与 `frame-ancestors 'none'` 零放宽），在 BFF 上增加默认关闭、独立隔离的 `/api/connector/*` 通道：

- **默认关闭且精确钉扎扩展源（`BFF_ALLOWED_EXTENSION_IDS`）**：
  - 未配置 `BFF_ALLOWED_EXTENSION_IDS` 时默认关闭；配置后仅接受精确匹配的 `Origin === chrome-extension://<pinned-id>`。
  - 仅在 `/api/connector/*` 输出精确源 CORS 响应头（`Access-Control-Allow-Origin: chrome-extension://<pinned-id>`、`Vary: Origin`、`Access-Control-Allow-Headers: Authorization, Content-Type`），绝不使用通配符 `*`、绝不开启 Cookie 凭证、绝不影响 `/api/tenant/*`、`/api/platform/*` 或 `/api/auth/*`。
- **OIDC PKCE Bearer 认证（零环境 Cookie、零 CSRF 暴露面）**：
  - MV3 侧边栏通过 OAuth/OIDC Authorization Code + PKCE（`chrome.identity.launchWebAuthFlow` 或短时效 BFF 授权码交接）换取短时效 Connector Bearer 令牌。
  - 令牌**仅存于 `chrome.storage.session`**（纯内存、浏览器关闭即销毁，严禁写入 `localStorage` 或 `chrome.storage.local`）。由于请求仅凭 `Authorization: Bearer <token>` 鉴权、不依赖浏览器自动携带的 Cookie，因此无需降级为 `SameSite=None`，也不引入环境 Cookie CSRF 风险。
  - BFF 服务端将 Connector 令牌密码学绑定到 `(tenant_id, principal_id, ext_id, policy_version, connector_epoch)`，并以 `X-Veronica-Sig-Version: 2` 签名转发至 Veronica 内核。
- **即时撤销与主动断流**：
  - 一旦发生 RBAC `policy_version` 轮换、用户登出、租户冻结（`423`）、租户归档（`410`）、扩展急停（`control.revokeAll`）或 BP03R2 会话擦除，BFF 立即吊销 Connector 令牌并主动关闭所有已建立的 `/api/connector/*` SSE/流式连接。
- **云端友好出站拓扑**：
  - 侧边栏主动向外发起 HTTPS/SSE 连接到 BFF，云端部署的 Veronica 无需反向访问用户办公机，也完全不触发 `mcp_client_boundary.py` 的私网/回环出口拦截。

---

## 4. 传输拓扑 2B：本地 Native Messaging -> MCP 桥接（本地/桌面显式开启）

面向本机 CLI Agent、桌面开发工具或与 Chrome/Edge 运行在同一台主机上的自托管环境：

1. MV3 扩展按需开启可选权限 `nativeMessaging`，并通过 `broker.attachNative` 绑定精确的 `nativeHosts` 白名单。
2. 本地 Native Messaging Host 封装 4 字节小端定长 JSON 帧协议（`createNativeHostPort` / `nativeMessagingTransport`），并挂载 `@browser-client/browser-agent` 提供的零外部依赖 JSON-RPC 2.0 MCP 服务端（`createMcpBrowserAgentServer`，强制 128 KiB 请求 / 144 KiB 响应上限，并将 `browser_page_observe` 视口截图自动拆分为原生 MCP `image` + `text` 内容块）。
3. **严格保持 `SafeEgressPolicy` 与 `mcp_client_boundary.py` 不变量**：
   - Veronica 的远端 HTTP MCP 客户端（`src/veronica/adapters/mcp_client_boundary.py`）有意强制执行 `SafeEgressPolicy` + `PinnedEgressHttpClient`（`mcp-endpoint-private-host-forbidden`，禁止回环与私网地址）并默认 `require_read_only=True`。
   - 路径 2B **严禁**全局放宽 `SafeEgressPolicy` 或在远端 HTTP MCP 客户端上开放回环出口；如需接入 Veronica，必须通过独立的、运维显式开启的本地 `stdio` 适配器边界，配合固定宿主清单、显式 RBAC 权限与写操作准入策略。

---

## 5. 治理映射：双门禁 HITL、隐私隔离、`outcome_unknown` 围栏与 BP03R2 审计擦除

### 5.1 能力映射与细粒度 RBAC

`@browser-client/browser-agent`（`apiVersion: 1`）的 16 项能力可清晰划分为只读观测与状态变更两类权限面：

| 能力分组 | `@browser-client/browser-agent` 方法 | 建议 Veronica RBAC 权限 | 默认门禁要求 |
| :--- | :--- | :--- | :--- |
| **只读 / 观测** | `workspace.read`、`page.read`、`page.observe`、`page.wait`、`tabs.read` | `browser_connector:observe` | 经扩展 `sites.allow` 授权后允许（返回内容统一包裹为不可信内容） |
| **变更 / 导航 / 标签页控制** | `page.click`、`page.scroll`、`page.type`、`page.keypress`、`page.navigate`、`tabs.control` | `browser_connector:observe` + `browser_connector:act` | 高影响动作强制**双门禁 HITL**（仅在 Veronica 审批通过后才由服务端/宿主附带 `confirm: true`） |
| **结构化编辑器（仅 `web` 上下文）** | `editor.state.read`、`editor.selection.read`、`editor.content.read`、`editor.content.insert`、`editor.content.replace` | `browser_connector:observe`（读）/ `browser_connector:act`（写） | 扩展内 `editor.write.decide` 预览审批 + Veronica HITL 门禁；在 `ui`/`native` 上下文默认不可用 |

### 5.2 纵深防御双门禁 HITL

所有高影响浏览器写操作必须先后通过**两道彼此独立的审批边界**：

1. **第一道门禁（Veronica 服务端与 BFF 策略）**：变更类浏览器连接器工具纳入 Veronica HITL 策略（`apps/web/studio.policy.ts` 及后端 `CAP-03` `action_approval`，具备一次性 SHA-256 `approval_token` 与可选 SoD）。在审批验证通过前，Veronica 拒绝派发工具调用，且绝不提前设置 `confirm: true`。
2. **第二道门禁（MV3 扩展本地授权与急停）**：扩展独立校验按源站生效的 `sites.allow` + `optional_host_permissions`、存于 `chrome.storage.session` 的精确 `(origin, tabId, documentId, incognito)` 会话授权（最长 1 小时，发生导航或吊销立即失效）、扩展内编辑器写入预览审批（`editor.write.decide`），以及侧边栏/弹窗常驻的一键 `control.pause` / `control.revokeAll` 急停按钮。

### 5.3 隐私、敏感字段抑制与不可信内容隔离

- **零 Cookie 外泄**：浏览器 Cookie、IndexedDB 与站点登录凭据始终留在 Chrome/Edge 本机。
- **扩展侧隐私策略（`page-policy`）**：自动从快照、等待与动作中屏蔽密码、一次性验证码（OTP）、银行卡与密钥输入字段；检测到敏感字段或顶层 `<iframe>` 时自动禁止截图；强制 Shadow DOM 深度上限（8）、WeakRef 快照引用、常规/无痕双上下文严格隔离（`regular` vs `private`），以及本地限流与体积上限（128 KiB 帧、深度 12、4096 节点、每连接 8 并发、视口 JPEG 截图上限 1280 px / 100k 字符）。
- **Veronica 不可信内容与脱敏屏障**：模式 2 返回的全部 DOM 文本、URL、结构化快照与截图在进入模型上下文前一律标记 `untrusted_content: true` 并经现有密钥脱敏过滤器处理。

### 5.4 `outcome_unknown` 围栏与禁自动重放对齐

`@browser-client/extension-sdk` 对不确定结果（`TIMEOUT`、`DISCONNECTED`、`EDITOR_RESULT_UNKNOWN`，由 `classifyBridgeError().requiresReread === true` 标识）严格禁止自动重放。Veronica 将其与 BP04 对账纪律（[自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) §5.2）直接对齐：

- 每次派发浏览器操作前先在 Veronica 操作账本持久化意图记录 `(tenant_id, session_id, op_id, args_digest, connector_epoch)`。
- 发生断连、用户暂停（`PAUSED` / `DISCONNECTED`）、超时或 `EDITOR_RESULT_UNKNOWN` 时，Veronica 将该操作标记为 `outcome_unknown`、冻结同作用域冲突写入、**严禁自动重试或静默重发**，必须执行全新的 `page.observe` 并经受治理对账处置后方可继续。

### 5.5 哈希链审计轨迹与 BP03R2 加密擦除

- **零 PII 诊断遥测**：扩展 `createClient({ onDiagnostic })` 仅上报连接状态、Worker 代次、方法名、规范结果码（38 项 `browserAgentErrorCodes`）与耗时，保证不含页面 HTML、截图、URL 或表单载荷。
- **控制平面审计账本**：Veronica 将工具调用参数摘要、HITL 审批 ID、`connector_epoch`、目标源站（按租户审计策略脱敏）及结果码写入哈希链审计日志。
- **临时截图与 BP03R2 擦除**：原始视口截图默认纯临时（`extension-sdk` 不做持久化）；若用户或工作流显式将截图保存为会话制品，则纳入 Veronica 受治理制品生命周期，并随 BP03R2 会话擦除屏障（`sqlite-secure-delete-and-wal-checkpoint` / 合规擦除）一并原子清除。

---

## 6. 平台底座能力缺口提案（符合 `PLATFORM_REQUIREMENT_INTAKE.zh-CN.md`）

以下提案严格遵循 [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md) 第三步模板，用于跨团队评审前置准入：

### 平台能力缺口提案（Platform Capability Gap Proposal）

- **需求来源业务**：
  1. 主消费业务：企业受治理 Web 运维与协作 Agent（在用户既有已登录浏览器会话内操作内部 SaaS、审批后台与业务门户，且满足零 Cookie 导出红线）。
  2. 第二通用消费方：自托管研发与测试验证 Agent（通过本机 CLI 或桌面工作流对受鉴权预发环境或本机开发服务器执行人机协同浏览器验证）。
- **目标 CAP 编号**：扩展 `CAP-10`（增设客户端浏览器连接器通道）或新立 `CAP-15`（**本地用户浏览器连接器端口与可选扩展通道**），并可为后续 `CAP-12`（`planned`）交互式视觉叠加层提供受控底座。
- **现有原语无法满足的原因**：
  - [sandbox_contract.py](../src/veronica/sandbox_contract.py)（`veronica.sandbox.browser@1.0.0/browser-semantic-v1`）与 [sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py) 建模的是服务端隔离容器/微虚拟机浏览器；将客户端本地浏览器复用为该端口会直接违背 [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md) §7.3 的三层信任边界。
  - [mcp_client_boundary.py](../src/veronica/adapters/mcp_client_boundary.py) 有意拦截回环与私网地址（`mcp-endpoint-private-host-forbidden`）并默认 `require_read_only=True`，无法在不破坏 `SafeEgressPolicy` 的前提下直接让云端 Veronica 访问用户本地浏览器。
  - [session.ts](../apps/web/server/auth/session.ts)（`SameSite=Lax` Cookie + `verifySameOrigin` 拒绝 `chrome-extension://`）与 [securityHeaders.ts](../apps/web/server/standalone/securityHeaders.ts)（`X-Frame-Options: DENY`）正当阻止了 MV3 侧边栏复用 Studio Cookie 路由或以 `<iframe>` 嵌套 Studio，因此必须引入独立可选、精确源钉扎的 Bearer 通道（`/api/connector/*`，其 fail-closed 底座位于 [connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts)）。
- **领域无关契约设计**：
  - **端口标识**：`veronica.client.browser_connector@1.0.0/mv3-agent-v1`，分级 `experimental`，执行可靠性等级 `single_dispatch_attempt`（强制 `outcome_unknown` 冻结与 `page.observe` 对账，禁止自动重放）。
  - **输入**：作用域绑定的 `(tenant_id, principal_id, session_id, connector_epoch, op_id, method, args_digest, approval_token?)`，按 `apiVersion: 1` 的 16 项领域无关能力 Schema（`workspace.read`、`page.*`、`tabs.*`）校验。
  - **输出**：有界 `untrusted_content: true` 包装结果，包含结构化 DOM 快照/文本、受策略限幅的可选临时视口图像、规范终态（`completed | failed | cancelled | outcome_unknown`）与零 PII 诊断元数据。
  - **操作生命周期状态机**：
    ```mermaid
    stateDiagram-v2
        [*] --> pending: 持久化意图 (op_id, args_digest, connector_epoch)
        pending --> awaiting_hitl: 变更类能力触发门禁 1 HITL
        pending --> dispatched: 只读观测能力已授权
        awaiting_hitl --> dispatched: CAP-03 approval_token 验真通过 (confirm=true)
        awaiting_hitl --> cancelled: 拒绝 / 取消 / 过期
        dispatched --> completed: 收到有界且验真的终态响应
        dispatched --> failed: 确定性非歧义桥接错误
        dispatched --> outcome_unknown: TIMEOUT / DISCONNECTED / PAUSED / EDITOR_RESULT_UNKNOWN
        outcome_unknown --> reconciled: 新鲜 page.observe + 受治理对账处置 (禁自动重放)
        completed --> [*]
        failed --> [*]
        cancelled --> [*]
        reconciled --> [*]
    ```
  - **失败语义**：扩展未连接（`DISCONNECTED`）、用户触发急停（`PAUSED` / `REVOKED`）、站点未授权（`SITE_NOT_ALLOWED`）、敏感字段/顶层 iframe 截图抑制、载荷或限流超限、以及 RBAC/策略驱逐（`401`/`403`）。
- **安全、RBAC 与权限边界**：
  - 细粒度 RBAC 权限：`browser_connector:observe` 与 `browser_connector:act`，并受租户/应用能力授权默认关闭约束。
  - 双门禁 HITL：派发前须经 Veronica `studio.policy.ts` + `CAP-03` `action_approval` 校验，执行前再经 MV3 扩展 `sites.allow` / `(origin, tabId, documentId, incognito)` 授权与一键急停。
  - BFF 通道隔离：`/api/connector/*` 默认关闭，仅在显式配置 `BFF_ALLOWED_EXTENSION_IDS` 时开启；仅接受存于 `chrome.storage.session` 的 OIDC PKCE 短时效 Bearer 令牌；既有 Studio 的 `SameSite=Lax`、`verifySameOrigin`、`X-Frame-Options: DENY`、`frame-ancestors 'none'` 与 `SafeEgressPolicy` 保持 100% 不变。
  - BP03R2 擦除：会话擦除或策略轮换立即吊销 Connector 令牌并断开活跃流；任何显式保存为会话制品的截图均受 BP03R2 擦除屏障覆盖。
- **诚实性与兼容性影响**：
  - 保持 Python 内核（`pyproject.toml`）与 Go Witness（`tools/witness_go/go.mod`）零外部依赖；不改动内置 B08 清单、内置 5 项技能与现有模式 1 沙箱契约。
  - 端口分级保持 `experimental`（`prototype_only=true`、`production_approved=false`），实施时同步登记至 `tools/platform_foundation_registry.py` 并纳入 `tests/integration/test_platform_foundation_sync.py` 门禁。
- **验收标准**：
  1. **单元与契约测试**：端口注册与分级检查、RBAC fail-closed 校验、双门禁 HITL 强制拦截、`outcome_unknown` 冻结与禁自动重放状态机测试、不可信内容包裹与脱敏测试、零 PII 诊断字段核验。
  2. **对抗性 BFF 安全测试**：验证未配置或扩展 ID 不匹配时 `/api/connector/*` 返回 `403`/`404`；验证 Studio `/api/tenant/*` 与 `/api/platform/*` 继续拒绝 `chrome-extension://` 源并保留 `SameSite=Lax` + `X-Frame-Options: DENY`；验证 `policy_version` 轮换、租户冻结（`423`）、归档（`410`）与 BP03R2 擦除时立即驱逐令牌并断流；验证远端 HTTP MCP 的 `SafeEgressPolicy` 依旧阻断回环与私网地址。
  3. **真实浏览器 / MV3 端到端测试**：通过 Playwright Chromium 加载打包后的 MV3 侧边栏扩展对接真实 BFF + Veronica 运行时，端到端验证 OIDC/令牌绑定、`sites.allow` 授权、`page.observe`、双门禁 HITL `page.click`、`control.pause` 触发 `outcome_unknown` 围栏以及 `control.revokeAll` 即时断流。

---

## 7. 关联文档

- [Web 应用模板开发指南](WEB_DEVELOPER_GUIDE.zh-CN.md)（[English](WEB_DEVELOPER_GUIDE.md)）：Web 定制分层、BFF 与 SSE 线协议、UI 布局稳定性不变量与部署拓扑
- [平台底座需求准入与协同协议](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)（[English](PLATFORM_REQUIREMENT_INTAKE.md)）：所有新增平台原语必须遵循的准入流程与红线
- [平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)（[English](PLATFORM_EXTENSION_FOUNDATION.md)）：`CAP-01`–`CAP-14` 权威能力台账
- [自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md)：BP04 执行保证、§5.2 `outcome_unknown` 对账纪律与 §7.3 三层信任模型
- [扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.zh-CN.md)（[English](EXTENSION_SDK_GUIDE.md)）：`CAP-03` 服务端 `action_approval` 协议与 `StudioPluginHost` 契约
