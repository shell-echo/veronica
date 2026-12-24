# 能力中心（Capability Hub）与意图驱动侧边栏设计方案

**状态：设计提案（尚未实施，不代表公开扩展或生产批准）。** 本方案是[自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md)的配套工作台交互与扩展入口方案；下游前端扩展机制基线见[业务扩展与升级指南](BUSINESS_DEVELOPMENT_GUIDE.md)与[插件与沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md)。

## 1. 背景与目标

Veronica 已具备声明式技能（Skills）、受治理模块（B08 Modules）、受控 MCP 托管、前端业务插件（`StudioPlugin`）以及正在推进的可插拔执行环境（Sandbox Providers）。但当前面向用户的信息架构仍较为分散：

- 技能入口位于工作区局部面板（[SkillHubPanel.tsx](../apps/web/components/workspace/SkillHubPanel.tsx)），仅覆盖技能卡片；
- 模块与提供方管理分散在管理台（`/admin`），普通用户无法直观了解当前会话实际具备哪些工具与执行能力；
- 沙箱能力状态、能力缺口与右侧边栏视图强耦合于既有槽位与三固定标签页（[WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx)、[SandboxPanel.tsx](../apps/web/components/workspace/SandboxPanel.tsx)）。

**核心目标**：

1. **统一用户发现与诊断入口**：新增一级导航「能力中心（`/capabilities`）」，将技能、工具与集成、执行环境（Sandboxes）、扩展插件统一呈现，并在底层**严格保持 Veronica 既有领域模型与权限边界分离**。
2. **闭环验证可插拔 Sandbox 架构**：用「能力中心 → 能力缺口诊断 → 会话级沙箱选择 → 意图驱动侧边栏」的完整用户链路，直接检验 Sandbox 抽象是否足够灵活、可靠、可扩展（覆盖零沙箱、最小第三方执行沙箱、生产级多能力沙箱与实时开发预览场景）。
3. **支持高可定制、可保活的实时侧边栏**：允许下游受审扩展与 Sandbox 能力按任务意图和运行状态动态占用侧边栏主视图，稳定承载内容创作实时渲染、沙箱实时画面以及未来的 App 开发热更新预览（如 Flutter Web / 模拟器画面），同时严守前端隔离与安全红线。

## 2. 四分区信息架构（严格映射 Veronica 领域边界）

能力中心采用统一发现视图，但明确划分为四个彼此独立的一级分区，**不将执行基础设施与声明式技能或前端扩展混为一谈**：

| 一级分区 | 对应 Veronica 底层对象 | 登记 / 启用权威 | 普通用户操作 | 架构与治理红线 |
| :--- | :--- | :--- | :--- | :--- |
| **技能（Skills）** | 声明式技能包（`extensions/skills/` 与 `StudioPlugin.skills`） | 管理员 / 下游扩展发布 | 按场景分类检索、查看能力依赖与实时缺口、收藏常用、一键带入新对话 | 技能仅表达工作流与方法论，**绝不自动授予工具、数据或沙箱执行权限**（对齐 BP02 第 09 章）。 |
| **工具与集成（Tools & Integrations）** | 受治理 B08 模块与受控 MCP 集成边界 | 管理员准入、启用或撤销 | 查看本人 RBAC 获准的可用工具清单、副作用等级（只读/写入）与 HITL 审批标记 | 未准入、已弃用或已撤销模块绝不暴露；普通用户不可自行输入外部地址绕过审批接入。 |
| **执行环境（Sandboxes）** | 获准的 `active` Sandbox Provider 连接（见[沙箱接入方案](SANDBOX_PROVIDERS.zh-CN.md)） | 平台/租户管理员登记预检与审批（单租户模式向导合一） | 查看获准沙箱支持的能力 Profile、可靠性与 fencing 等级、健康状态、数据驻留提示；设定个人或会话默认选择 | 保持独立执行基础设施地位；禁用未配置或缺失能力项；切换默认选择不影响已有活跃会话的绑定。 |
| **扩展插件（Extensions）** | 编译期受审装配的 `StudioPlugin`（侧边栏面板、内容渲染器、工具卡片、`/ext/<slug>` 页面） | 下游二次开发编译期/部署期装配（`apps/web/extensions/`） | 查看当前工作台已装配扩展、其提供的视图与权限范围 | 严守不在运行时从外部加载未知前端脚本的红线；仅展示受审已装配扩展。 |

### 2.1 分类筛选与状态维度

- **场景分类**：`全部分类`、`文档与写作`、`搜索与研究`、`数据与分析`、`工程与研发`、`合规与治理`、`自定义业务`（与既有 `SkillCategory` 对齐，不另造冲突分类枚举）。
- **状态过滤**：`全部可用`、`已就绪`（当前环境满足全部依赖）、`缺少依赖`（展示具体缺失的模块或沙箱 Profile）、`已启用/默认`。
- **对话页轻量协同**：新增独立 `/capabilities` 页面后，`/workspace` 内保留轻量的 `/` 技能快选与当前会话能力状态胶囊，避免用户在对话中途频繁跳页。

## 3. 能力中心与 Sandbox 架构的端到端联动

```mermaid
flowchart LR
    subgraph Hub["能力中心 (/capabilities)"]
        Skills["技能目录 (声明所需中立能力)"]
        Tools["工具与集成 (B08 / MCP)"]
        SbxTab["执行环境目录 (获准 Sandbox Providers)"]
        ExtTab["扩展插件 (已装配 StudioPlugin)"]
    end

    subgraph Backend["Veronica 后端聚合与治理"]
        CatAPI["零密钥能力聚合视图 (/capabilities/catalog)"]
        Match["能力交集与缺口诊断引擎"]
        Broker["Sandbox Execution Coordinator"]
    end

    subgraph Workspace["工作区 (/workspace)"]
        Chat["对话与任务意图"]
        Side["意图驱动保活侧边栏 (Workspace Inspector v2)"]
        Iso["隔离预览与按需查看器 (web_preview / observation)"]
    end

    CatAPI --> Skills
    CatAPI --> Tools
    CatAPI --> SbxTab
    Match --> CatAPI
    Broker --> Match
    SbxTab -- "选择获准连接 (会话/默认)" --> Chat
    Skills -- "带入技能并校验依赖" --> Chat
    Chat -- "意图 / liveAction / 预览事件" --> Side
    ExtTab -- "注册受审面板与渲染器" --> Side
    Broker -- "中立 sandbox_view + 短期 Ticket" --> Iso
    Iso --> Side
```

### 3.1 零密钥聚合目录与实时缺口诊断

参考现有租户路由目录模式，后端新增面向前端的零密钥只读聚合接口（意向路径：`GET /v1/tenants/{tenant_id}/capabilities/catalog`，具体契约在实施阶段固化）：

- **严格按调用者 RBAC 过滤**：仅返回当前主体获准可见的技能清单、处于 `active` 状态的 B08 模块、已批准的 MCP 工具元数据及获准的 `active` Sandbox Provider 摘要。
- **零敏感泄漏**：不返回任何凭据、宿主机路径、内部地址、未获准能力或原始诊断栈。
- **实时能力缺口判定**：对每个技能依据其声明的中立能力需求（如 `exec`、`files`、`browser`、`web_preview`、`document_render`）与当前默认或选中 Sandbox 的已批准 Profile 求交集：
  - 全部满足 → 标记为**已就绪**，允许一键发起新会话；
  - 部分缺失 → 清晰列出缺失项（例如“当前默认沙箱不支持 `web_preview`，无法实时预览 Flutter Web 热更新”），并提供两个安全动作：**切换至其他已获准且满足条件的沙箱**，或**发起管理员接入申请**；
  - 零沙箱模式 → 非沙箱技能与纯 B08 模块正常就绪，依赖沙箱的技能明确标示“未配置执行环境”，零报错、零死按钮。

### 3.2 「能力中心」与 `/admin` 的权限边界

严格继承[沙箱接入方案](SANDBOX_PROVIDERS.zh-CN.md)的三级权限模型（DR-13、DR-14）：

- **普通用户**：在「能力中心」仅拥有只读发现、能力缺口查看、个人/会话默认沙箱选择（限定在本人获准的 `active` 集合内）及提交接入申请能力。
- **平台 / 租户管理员（多租户 SaaS）**：出口白名单、宿主机/KMS 凭据登记、租户逻辑凭据分配、连接预检审批、排空与停用集中在 `/admin`；「能力中心」仅为管理员提供直达 `/admin` 对应项的快捷入口。
- **单租户自托管（`single_tenant`）**：管理员在「能力中心 → 执行环境」中可直接唤起统一配置向导完成登记、预检与激活；界面整合但底层仍分步产生完整授权事实、安全校验与审计记录。

## 4. 意图驱动、可保活的侧边栏扩展机制（Workspace Inspector v2）

为支撑内容创作实时渲染、沙箱实时画面以及未来的 App 开发热更新预览（如 Flutter Web 热更新与原生模拟器画面），同时解决当前插件面板藏在二级菜单且切换即卸载的问题，右侧边栏按以下契约演进：

### 4.1 升级 `WorkspaceInspectorPanel` 扩展契约

在[插件注册表](../apps/web/plugins/registry.ts)中向后兼容扩展 `WorkspaceInspectorPanel`：

- **展示层级（`placement`）**：支持 `'primary' | 'overflow'`，允许高相关度扩展面板提升为右侧栏一级标签页，而非固定隐藏在右上角溢出菜单中。
- **状态保活（`keepAlive`）**：支持标记需要保活的实时面板（如实时渲染画布、热更新预览壳、媒体观察视图），切换标签页时采用隐藏保活而非销毁卸载，避免断开 WebSocket/HMR 连接或丢失预览状态（同时受限于同时保活面板数量上限以防内存泄漏）。
- **意图动态调度（`match`）**：面板可声明纯函数匹配规则，根据当前会话的 `activeSkill`、运行中的 `liveAction`、最新交付物类型与当前 Sandbox 暴露的 `previewSurfaces` 返回 `{ visible, priority, autoFocus }`：
  - 普通纯文本问答 → 默认折叠侧边栏，不打扰阅读；
  - 触发内容创作/前端/文档流式生成 → 自动聚焦内容实时渲染或制品预览视图；
  - 触发命令行/浏览器自动化 → 自动展示能力驱动的沙箱活动视图；
  - 触发 App 开发且沙箱暴露 `web_preview` 或模拟器画面 → 自动提权并聚焦实时热更新预览或原生交互画面。
  - 用户手动切换标签页后，尊重用户当前锁定视角，不强制抢占焦点。
- **只读实时上下文（`ctx`）**：向面板受控透出 `sessionId`、`activeSkill`、`locale`、`streamingState`（当前回合只读增量状态）、`liveAction`、`sandboxView`（后端下发的厂商中立能力与状态视图）、`previewSurfaces` 与 `deliveries`，避免插件私自拼装未受控请求。

### 4.2 严格区分“受审扩展面板”与“不可信外部内容”

| 展示场景 | 承载机制 | 安全边界 |
| :--- | :--- | :--- |
| **内容创作实时渲染 / 业务定制控制壳** | `apps/web/extensions/` 编译期注册的 `StudioPlugin` 面板与 `ArtifactRenderer` | 经过 TypeScript 类型检查、启动期唯一性与强制 RBAC `permission` 校验；不加载运行时远程脚本。 |
| **模型生成的不可信 HTML / SVG / 前端片段** | [IsolatedPreview.tsx](../apps/web/components/workspace/IsolatedPreview.tsx) 独立 Origin + `credentialless` 沙箱 `iframe` | 与 Veronica 主域彻底隔离，无 Cookie、无父窗口 DOM 访问权。 |
| **Flutter Web / Vite / H5 热更新实时预览** | Sandbox `web_preview` Profile + 独立隔离 Origin 预览网关 + 隔离 `iframe` | 热更新流量直连沙箱隔离域网关；须满足域名白名单、短期受众限定 Ticket、零 Veronica 凭据透传与即时 403 撤销。 |
| **Flutter 原生模拟器 / 桌面实时交互** | Sandbox `observation` / `takeover` Profile + 按传输协议懒加载的内置查看器 | 仅在连接声明对应传输协议时加载查看器；人工接管与独占控制租约受后端强制仲裁并支持即时撤销。 |
| **第三方沙箱专属管理控制台** | 受控外部链接 | 强制新标签页打开、`noopener noreferrer`、零 Veronica Token 透传与显式外部域警示。 |

## 5. 与沙箱实施方案的阶段对齐与联合验收

本方案不单独立项重造控制面，而是紧密对齐[自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md)的五阶段节奏渐进落地：

| 对齐阶段 | 能力中心与侧边栏交付范围 | 联合验证的架构属性 |
| :--- | :--- | :--- |
| **阶段 1–2（收敛与最小 HA 闭环）** | 统一技能中立能力声明（退役槽位名依赖）；重构后端 `sandbox_view` 中立数据结构；上线首版只读「能力中心」（`/capabilities`，聚合现有 Skills + B08 Modules + StudioPlugins + 当前 Sandbox 能力摘要） | **灵活性与零沙箱退化**：无沙箱与单沙箱下视图准确，能力缺口提示与后端拒绝逻辑 100% 一致，无硬编码路径与槽位残留。 |
| **阶段 3（双真实独立实现验收）** | 点亮「能力中心 → 执行环境」多 Provider 列表、可靠性/fencing 徽章、缺口联动切换与会话默认选择（含 `single_tenant` 向导入口） | **真正可插拔与独立演进**：在 Shell Echo Provider v1 与独立最小执行实现间切换时，能力中心与工作区动态隐藏/展示工具和面板，升级不兼容或能力收缩立即在能力中心可见并在执行前阻断。 |
| **阶段 4（高级能力开放）** | 升级 `WorkspaceInspectorPanel`（一级提权、`keepAlive`、意图 `match`、只读流式上下文）；拆解 `SandboxPanel` 为能力驱动视图；接入 `web_preview` 隔离域预览与按需懒加载查看器 | **高可扩展性与前端安全隔离**：验证内容创作实时渲染、Flutter Web 热更新预览与原生模拟器交互均能在不破坏主域安全、不改动内核治理边界的前提下平滑接入。 |

### 端到端联合验收用例

1. **零沙箱完整性**：未配置任何 Sandbox 时，`/capabilities` 正常渲染，纯对话技能与 B08 模块标记“已就绪”，沙箱技能明确显示“需执行环境”且无报错或死按钮。
2. **最小第三方沙箱自适应**：绑定仅支持 `workspace + exec` 的独立实现后，能力中心仅将该沙箱标为具备 `exec`，需要 `files`/`browser`/`web_preview` 的技能精准显示缺项；右侧栏不出现文件树、槽位按钮或录制入口。
3. **跨 Provider 选择与权限隔离**：普通用户仅能看到本人 RBAC 获准的 `active` 连接，无法探测或选择他租户或未审批连接；切换默认沙箱不影响既有活跃会话的绑定与右侧栏画面。
4. **保活与安全隔离**：启用 `keepAlive` 的实时预览面板在切换至文件或工具视图后保持连接不中断；撤销会话或沙箱授权后，`web_preview` 与 `observation` 连接立即失效（403）；不可信预览页面与外部链接无法访问 Veronica 主域 Cookie、Storage 或父窗口 DOM。
5. **意图调度礼让**：不同任务意图自动推荐并展示对应主视图；用户手动切换标签页后系统不强制抢占焦点。
