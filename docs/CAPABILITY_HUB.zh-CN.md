# 能力中心（Capability Hub）与意图驱动侧边栏设计方案

**状态：部分已落地（应用层原型基线，不代表正式治理批准、生产发布公开扩展面冻结或生产承诺）。** 能力中心（`/capabilities`）、意图驱动保活侧边栏、集中式 UI 权限裁剪与平台扩展底座能力已分阶段落地，当前已实现与待规划边界请以[平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.md)为准；外部多提供方沙箱演进提案见[自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md)，下游前端扩展机制基线见[业务扩展与升级指南](BUSINESS_DEVELOPMENT_GUIDE.md)与[扩展开发 SDK 指南](EXTENSION_SDK_GUIDE.md)。

## 1. 背景与目标

Veronica 已具备后端受治理技能包（`SkillPackageRevision`）、前端任务模板（`WorkspaceSkill`）、受治理扩展模块（Governed Extension Modules）、受控 MCP 托管、前端业务插件（`StudioPlugin`）以及正在推进的可插拔执行环境（Sandbox Providers）。但当前面向用户的信息架构仍较分散：

- 技能入口位于工作区局部面板（[SkillHubPanel.tsx](../apps/web/components/workspace/SkillHubPanel.tsx)），仅覆盖前端模板卡片；
- 模块与提供方管理分散在管理台（`/admin`），不同角色难以清晰获知自己获准使用的能力范围；
- 沙箱能力状态、缺口诊断与右侧边栏强耦合于既有槽位与三固定标签页（[WorkspaceClient.tsx](../apps/web/components/workspace/WorkspaceClient.tsx)、[SandboxPanel.tsx](../apps/web/components/workspace/SandboxPanel.tsx)）。

**核心目标**：

1. **统一用户发现与状态投影入口**：新增一级导航「能力中心（`/capabilities`）」，按四个独立领域分区呈现能力目录，并在底层严格保持能力契约与授权治理的权威、身份与权限分离。
2. **端到端检验可插拔 Sandbox 架构**：用「只读能力中心 → 受控缺口诊断 → 会话级沙箱选择 → 能力驱动与保活侧边栏」的完整消费链，检验 Sandbox 抽象在零沙箱、最小第三方沙箱、多能力生产沙箱与实时开发预览场景下的灵活性、可靠性与安全性。
3. **构建安全可控的意图驱动侧边栏**：允许下游受审扩展与 Sandbox 能力按任务意图和运行状态提升展示优先级并有界保活，同时严防敏感数据泄漏、跨会话串数据与主域脚本注入。

## 2. 四分区信息架构与底层身份边界

能力中心作为统一发现入口，严格划分为四个独立的一级分区；**展示层统一不意味着底层合并身份或共享权限**：

| 一级分区 | 对应 Veronica 底层对象 | 登记 / 启用权威 | 首版只读范围（普通用户） | 架构与治理红线 |
| :--- | :--- | :--- | :--- | :--- |
| **技能（Skills）** | 分离呈现两类对象：<br>① 后端受治理技能包（[skills.py](../src/veronica/skills.py) `SkillPackageRevision`）<br>② 前端任务模板（[registry.ts](../apps/web/plugins/registry.ts) `WorkspaceSkill`） | 后端技能由服务端准入与安全判定；前端模板由下游编译期注册 | 分类检索、查看状态与可披露依赖、一键带入新会话（执行前重新鉴权） | **严禁按名称、斜杠命令或相同 ID 自动合并前后端技能**；前端模板含可执行 `buildPrompt`，不得冒充后端已准入技能或展示后端准入徽章，仅可显式引用精确后端技能身份与修订；必需依赖与推荐工具分开表达。 |
| **工具与集成（Tools & Integrations）** | 受治理扩展模块与 MCP 暴露投影（当前 MCP 复用受治理扩展模块底层权威，记录暴露方式而不重复计数） | 管理员准入、启用或撤销 | 查看本人获准发现的模块与工具清单、副作用等级（只读/写入）与 HITL 审批标记 | 未准入、已弃用或已撤销模块绝不暴露；不得把“可发现”与“可调用”混为一谈。 |
| **执行环境（Sandboxes）** | 获准的 `active` Sandbox Provider 投影（见[沙箱接入方案](SANDBOX_PROVIDERS.zh-CN.md)） | 平台/租户管理员登记预检与审批（单租户模式向导合一） | 查看获准沙箱的能力 Profile、可靠性与 fencing 等级、健康快照、数据驻留提示；受控试点及开放阶段支持会话级选择 | 保持独立执行基础设施地位；禁止未配置或无 fencing 实现进入受治理业务选择；切换默认选择不影响已有活跃会话绑定。 |
| **扩展插件（Extensions）** | 编译期装配的 `StudioPlugin`（按实际扩展类型分别展示侧边栏面板、自定义页、渲染器与工具卡片） | 下游二次开发编译期/部署期装配（`apps/web/extensions/`） | 查看当前工作台已装配扩展清单及其提供的视图类型 | 按真实权限模型披露（`workspacePanels`、`nav`、`extensionPages` 具强制 `permission`，`StudioPlugin` 整体与 `ArtifactRenderer` 无统一必填权限）；严禁运行时从外部加载未知前端脚本。 |

### 2.1 状态语义（严格对齐能力契约检查点）

严禁把“技能静态需求匹配沙箱 Profile”笼统标为“已就绪”。能力中心统一使用四个精确状态，清晰分离 **Discoverability（可发现）**、**Resolvability（依赖可解析）** 与 **Dispatchability / 最终操作授权**：

| 展示状态 | 精确语义 |
| :--- | :--- |
| **可发现** | 当前主体经权限过滤后允许看到该条目元数据（不代表已满足依赖或有权执行） |
| **依赖满足** | 当前候选环境满足已知静态必需依赖（模块/工具/精确沙箱 `CapabilityPortProfileRef`），**真正执行前仍须重新完成当前授权、准入、预算、模型限制、审批与控制租约判定** |
| **需要配置 / 审批** | 存在可安全披露的待满足条件（例如缺少某一获准能力 Profile 或尚未配置执行环境） |
| **暂不可用** | 关联健康快照过期、不可达、资格不足或状态无法确认 |

> **布局协同与首版范围克制**：`/capabilities` 页面直接复用工作台与管理台已统一的 `shadcn/ui sidebar-08` Inset 卡片布局与左下角 `UserAccountMenu`（`SidebarFooter`），并将 `/workspace` 左侧 `SidebarMenu` 平滑衔接至「能力中心」（对话页内仍保留轻量的 `/` 模板快选与会话状态胶囊）。首版能力中心严格定位为**只读发现与诊断视图**；收藏、个人默认偏好持久化、用户向管理员提交接入申请工单等涉及新写入表、保留周期与新权限流程的功能推迟至后续阶段，避免首期范围膨胀。

## 3. 零密钥聚合读模型与权限隔离

```mermaid
flowchart LR
    subgraph Hub["能力中心 (/capabilities)"]
        Skills["技能与模板 (身份分离)"]
        Tools["工具与集成 (受治理模块 / MCP)"]
        SbxTab["执行环境 (获准 Sandboxes)"]
        ExtTab["扩展插件 (已装配 StudioPlugin)"]
    end

    subgraph ReadModel["Veronica 只读投影层 (零同步外部探测)"]
        CatAPI["GET /capabilities/catalog (按分区与条目独立鉴权)"]
        Proj["本地授权投影 + 有时效健康快照"]
        BgProbe["受控后台探针 (限流 / 并发上限 / 独立授权)"]
    end

    subgraph Workspace["工作区 (/workspace)"]
        Chat["对话与任务意图"]
        Side["意图驱动保活侧边栏 (Workspace Inspector)"]
        Iso["隔离预览与按需查看器"]
    end

    BgProbe -. "异步刷新健康快照" .-> Proj
    Proj --> CatAPI
    CatAPI --> Skills
    CatAPI --> Tools
    CatAPI --> SbxTab
    SbxTab -- "获准连接选择 (受控阶段)" --> Chat
    Skills -- "带入模板/技能 (执行前重验授权)" --> Chat
    Chat -- "最小枚举 match 上下文" --> Side
    ExtTab -- "受审面板 (字段级授权 render 投影)" --> Side
    Iso --> Side
```

### 3.1 分区独立鉴权与信息最小化

聚合只读接口（意向路径：`GET /v1/tenants/{tenant_id}/capabilities/catalog`，具体契约随实施固化）必须遵守以下权限与脱敏规则：

1. **禁止单一粗粒度权限汇总全部数据**：现有[RBAC 边界](../src/veronica/adapters/rbac_boundary.py)中 `auditor` 具备 `module:read` 但无 `module:invoke`，`agent_operator` 具备 `module:invoke` 与 `agent:grant:read` 但无 `module:read`。聚合接口必须定义入口权限及**各分区、各条目的独立发现策略**，确保同租户内审计员、执行员与管理员各自只看到授权范围内的元数据，既不越权披露，也不误伤合法执行用户。
2. **严格身份与作用域隔离**：从签名身份取得调用租户与主体，校验目标租户状态与会话所有权；同租户内继续区分主体私有、租户共享与平台授权范围；权限收缩或撤销后立即使相关视图失效。
3. **缺口诊断防侧信道泄漏**：仅披露当前主体有权得知的抽象能力缺口（如“缺少 `files` 能力”），严禁向无权主体暴露未授权模块名、未授权连接名、连接数量或内部拒绝原因；不返回任何凭据、宿主机路径、内部地址或原始错误栈。

### 3.2 零同步外联读模型契约

- **硬性约束：单次目录 GET 请求产生零次同步外部 Sandbox 调用。** 严禁通过普通 GET 触发上游探测、预检、资源分配、凭据解析或执行。
- 目录请求只读取本地已授权的治理投影与**有时效的健康快照**（由受控后台探针按限流与并发上限异步更新），并明确区分四种健康态：`healthy`、`unhealthy`、`stale`（过期）、`unknown`（未知）。
- 禁止跨用户共享聚合响应缓存；若做短时视图投影，必须按 `(tenant_id, principal_id, auth_revision, scope)` 严格隔离，且权限变更立即失效。

## 4. 意图驱动、可保活的侧边栏扩展机制（Workspace Inspector）

### 4.1 两级分级上下文与严格数据隔离

现有 `LiveHudAction`（[visualSession.ts](../apps/web/lib/workspace/visualSession.ts)）已承载 `command`、`code`、`path`、`stdout`、`stderr` 等潜在敏感内容，**严禁直接透传给插件面板**（TypeScript `readonly` 无法防止插件读取、复制、缓存或外发）。扩展后的 `WorkspaceInspectorPanel` 必须将上下文拆分为两级，并保持新增字段全部可选（向后兼容默认：`placement='overflow'`、`keepAlive=false`、不自动聚焦）：

| 上下文级别 | 允许透出的内容 | 严禁透出的内容 |
| :--- | :--- | :--- |
| **`match` 上下文**（仅做展示优先级计算） | 意图类别、动作类型、回合阶段、制品类型枚举、已授权视图类型枚举、当前会话是否具备对应能力标志 | 任何正文、命令参数、代码片段、路径明细、工具输出、用户信息与连接详情 |
| **`render` 上下文**（面板实际渲染） | 经主体、用途与字段级授权过滤后的最小展示投影（受控按需拉取经后端鉴权的正文） | 默认禁止传递原始提示词、完整流式事件、命令参数、敏感输入、完整输出、Cookie、Ticket、签名 URL、远端资源标识及未授权交付物正文 |

### 4.2 调度仲裁、优先级提升与保活生命周期边界

1. **先鉴权、再匹配、后挂载**：先校验面板 `permission` 与当前会话策略，通过后才调用 `match`；**`match` 仅决定可见性与展示优先级提升（`autoFocus` 建议），绝不触发权限提升、凭证签发或远端执行**。
2. **统一焦点状态、真全屏兼容与礼让规则**：优先复用工作区既有面板状态、`FollowPolicy` 与右侧栏真全屏模式（`Esc` 退出，使保活实时画布与 `web_preview` 原生支持全屏浏览），不并行维护两套焦点状态机；明确 `match` 冲突仲裁（固定优先级 + 注册稳定序）、异常边界隔离（单个插件 `match`/`render` 抛错不影响主工作台与内置视图）、高频流式事件节流合并，以及用户手动切换标签页后的锁定礼让期限。
3. **保活实例强隔离与即时销毁（对齐会话级彻底擦除与隐私隔离）**：
   - 沿用并扩展既有客户端按 `(tenant_id, principal_id)` 隔离未提交回合与会话标题缓存的实践，`keepAlive` 实例必须至少按 `(tenant_id, principal_id, session_id, binding_rev, auth_gen, panel_id)` 复合键隔离（将现有 `SandboxPanel` 的 `key={selectedSessionId}` 隔离语义泛化并强化至所有保活面板），并设置同时保活上限与淘汰策略。
   - **触发切换会话、授权撤销、会话彻底擦除、登出或绑定失效时，必须立即卸载保活实例**（不能仅隐藏 DOM），同时取消在途请求、主动关闭连接、释放 Worker / 对象 URL / 订阅与前端内存缓存；任何迟到异步事件必须校验所属会话与授权代次，不匹配直接丢弃。
   - 不可信第三方扩展禁止进入与工作台同一 JavaScript 执行环境。

### 4.3 五类实时展示场景的隔离边界

| 展示场景 | 承载机制 | 安全与生命周期要求 |
| :--- | :--- | :--- |
| **内容创作实时渲染 / 业务控制壳** | `apps/web/extensions/` 编译期注册的受审 `StudioPlugin` 面板与 `ArtifactRenderer` | 遵循两级上下文与即时卸载规则，不加载运行时远程脚本。 |
| **模型生成 HTML / SVG 预览** | [IsolatedPreview.tsx](../apps/web/components/workspace/IsolatedPreview.tsx) 独立 Origin + `credentialless` 沙箱 `iframe` | 独立源隔离，无 Cookie、无父窗口 DOM 访问权。 |
| **Flutter Web / Vite 热更新实时预览** | Sandbox `web_preview` Profile + 独立站点隔离 Origin 预览网关 + 隔离 `iframe` | 完整遵循[沙箱接入方案](SANDBOX_PROVIDERS.zh-CN.md)第 4.3 节七项约束与 `web_preview:view` / `web_preview:interact` 独立授权；撤销时网关主动断开已建 WS/HMR 连接。 |
| **Flutter 原生模拟器 / 桌面实时交互** | Sandbox `observation` / `takeover` Profile + 按传输协议懒加载查看器 | 独立观察与接管权限；人工接管受后端独占控制租约仲裁，撤销时主动断连。 |
| **第三方沙箱专属管理台** | 受控外部链接 | 独立新标签页、`noopener noreferrer`、零 Veronica 凭据透传与外部跳转警示。 |

## 5. 与沙箱实施方案的联合阶段对齐与验收

紧密对齐[自定义沙箱接入与独立升级方案](SANDBOX_PROVIDERS.zh-CN.md)的五阶段框架，消除前置条件倒置：

| 阶段 | 能力中心与侧边栏交付范围 | 关键退出条件 |
| :--- | :--- | :--- |
| **阶段 0：契约对齐** | 确定前后端技能身份映射、聚合目录分区权限矩阵、只读健康快照契约与两级面板上下文契约 | 关闭全部关键安全与身份歧义，明确上游待批准事项 |
| **阶段 1：中立投影准备** | 保留旧 UI，建立中立 `sandbox_view` 展示投影与既有工具/HITL 名称兼容层 | 不提前拆散旧面板导致失稳，既有 HITL 门禁零削弱 |
| **阶段 2：上线只读能力中心** | 上线 `/capabilities` 只读四分区页面与 `/capabilities/catalog`（严格基于本地授权投影与健康快照） | **单次目录读取零同步外联**，各角色权限与后端完全一致 |
| **阶段 3：受限试点多 Provider 验证** | 在受限测试范围内验证多 Provider 选择、缺口提示与最小无槽位执行沙箱的面板自适应 | 测试身份与业务身份严格隔离；最小沙箱不显示无关文件/图形入口 |
| **阶段 4：侧边栏 v2 与高级预览渐进开放** | 按依赖顺序依次交付：**中立面板 → 意图匹配 → 有界保活 → 实时媒体（`observation`/`takeover`） → 交互式 Web 预览（`web_preview`）** | 每项能力独立完成权限、隔离、断连与擦除验收，`web_preview` 具备独立开关与独立回滚 |

### 联合反向验收用例

1. **角色与越权隔离**：同租户 `auditor` 与 `agent_operator` 访问 `/capabilities/catalog` 时各自仅获得授权范围内的分区与条目元数据，零未授权名称/数量泄漏。
2. **零同步外联弹性**：某个外部 Sandbox Provider 持续超时或不可达时，能力中心页面仍毫秒级返回受限健康快照（`stale`/`unhealthy`），产生零次同步外部探测。
3. **技能身份防冒充**：前端 `WorkspaceSkill` 模板与已被撤销的后端 `SkillPackageRevision` 同名或同斜杠命令时，不恢复后端激活资格，且界面不展示后端准入徽章。
4. **保活跨会话与擦除隔离**：会话 A 的保活预览面板运行期间切换至会话 B，或触发会话 A 权限撤销 / 会话彻底擦除时，会话 A 实例立即卸载、连接主动断开、缓存清空，迟到事件绝不进入会话 B。
5. **交互与预览撤销闭环**：授权撤销时已建立的 WS / HMR 连接被网关主动断开且旧 Ticket 无法重连；预览服务尝试访问宿主、他租户或未批准网络目标时在实际边界被拒并留存审计；会话擦除期间存在预览缓存与录制时阻止继续访问且不提前宣布删除完成。
