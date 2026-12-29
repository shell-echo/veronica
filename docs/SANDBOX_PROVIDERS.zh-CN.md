# 自定义沙箱接入与独立升级方案

**状态：部分已落地（当前已实现中性能力契约 `sandbox_contract.py`、多租户能力授权裁剪、`coding`/`office`/`full`/`desktop` 可组合槽位与 `postgres_computer_store.py`；多提供方协调器与非 Shell Echo 第三方 Provider 适配仍为架构评审提案，不构成治理批准或公共兼容承诺）。** 当前已落地能力状态总览见[平台扩展底座能力台账](PLATFORM_EXTENSION_FOUNDATION.md)，单机可用接入方式见[插件与沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md)，下游业务二次开发边界见[业务扩展与升级指南](BUSINESS_DEVELOPMENT_GUIDE.md)，配套的用户侧统一发现与侧边栏交互设计见[能力中心与意图驱动侧边栏设计方案](CAPABILITY_HUB.zh-CN.md)。下文尚未实施的多提供方协议与验收条件仅用于架构评审与阶段规划，不代表正式蓝图修订、公开扩展承诺、生产资格授予或兼容保证。

## 1. 目标、定位与架构红线

Veronica 的目标是提供高灵活性、高可扩展性、低耦合且安全受治理的通用 Agent 平台。Sandbox 是 Veronica 的**可选外部执行基础设施**：

- **职责分离**：Skill 描述任务需求；Veronica 拥有业务逻辑、租户与用户授权、预算与审批、操作账本、制品治理及审计权威；Sandbox（或其独立适配服务）负责物理隔离与受限执行。
- **零沙箱完整可用**：未配置任何 Sandbox 时，Veronica 的对话、规划、受治理模块（须满足各自有效准入与调用资格）、MCP 托管与企业控制面正常运行；缺少能力时在界面与后端同时明确拒绝对应操作。
- **独立演进与平权**：Sandbox 可独立开发、部署、更新、迭代与回滚。只要已批准的行为、身份、能力组合与安全条件不变，兼容范围内的升级无需修改或重新发布 Veronica。官方 Shell Echo Sandbox 作为默认可选实现，与第三方实现遵守同一语义契约、授权与资格标准，不享有核心特权。
- **单向架构与零强制依赖内核**：所有演进严格遵循 `Blueprint -> Contract -> Application -> Module` 单向约束；Veronica 核心运行时保持零强制外部依赖，可选传输与存储依赖严格隔离在适配器边界之后。禁止从 URL 动态加载代码、禁止进程内动态导入租户或厂商包、禁止在核心层引入厂商 SDK。
- **首期明确非目标**：每个会话同一时间仅绑定一个执行环境；首期不做跨 Provider 文件自动同步、不做运行中会话无感热迁移、不做开放式第三方扩展市场、不在 Veronica 主域页面嵌入第三方远程脚本。

## 2. 现状约束与关键耦合清点

结合现有代码与蓝图，以下历史耦合必须在演进过程中分阶段剥离，不得带入新协议：

- **传输与槽位耦合**：[适配器](../src/veronica/adapters/sandbox_boundary.py)当前对接 Shell Echo 的本地 `/composable/*` 接口，该接口在 `shell-echo/sandbox` 生产模式下 fail-closed 禁用且 `exec` 缺少持久化操作账本；[工具层](../src/veronica/adapters/sandbox_tools.py)（含 `_ensure_slot`）、[租户运行时](../src/veronica/tenant_runtime.py)（含 `_default_sandbox_capabilities` 热路径探测 `list_capabilities`）与[执行器](../src/veronica/governed_agent_runner.py)仍绑定 `coding`/`full` 槽位、`/mnt/user-data/*` 路径与部分工具名，且命令解析存在缺失 `exit_code` 默认判为成功的漏洞，必须优先修复（既有对 `enabled: false` 能力条目的过滤可作为中立投影基础保留）。
- **容器内脚本注入耦合**：文件读写（[sandbox_file_ops.py](../src/veronica/adapters/sandbox_file_ops.py)、[sandbox_file_worker.py](../src/veronica/adapters/sandbox_file_worker.py)）、分片上传（[uploads.py](../src/veronica/uploads.py)、[upload_worker.py](../src/veronica/adapters/upload_worker.py)）、制品快照（[artifact_blob_boundary.py](../src/veronica/adapters/artifact_blob_boundary.py)、[artifact_delivery.py](../src/veronica/artifact_delivery.py)）、PPT 渲染验证（[skills.py](../src/veronica/skills.py)、[slide_render_worker.py](../src/veronica/adapters/slide_render_worker.py)）和浏览器自动化（[sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py)）高度依赖在 `coding`/`full` 槽位内执行 Python 辅助脚本与特定本地工具链；制品分页快照存在重复全文件读取与摘要放大的性能问题。
- **单机状态与 HA 断层**：[租户运行时](../src/veronica/tenant_runtime.py)仅持有单一提供方，多处存在遇 404 静默重建工作区的路径，并将 Grant 索引、活跃录制与控制锁保存在进程内存字典及线程锁中；[计算机存储](../src/veronica/computer_store.py)以远端 `recording_id`/`lease_id` 直接作为主键且使用覆盖式更新；[PostgreSQL 存储边界](../src/veronica/adapters/postgres_store_boundary.py)尚未覆盖 Sandbox、Computer、上传、制品、[工具结果存储](../src/veronica/adapters/tool_result_store.py)及[上下文存储](../src/veronica/adapters/context_store.py)。
- **前端、技能与 HITL 耦合**：后端受治理技能包（`SkillPackageRevision`）与前端任务模板（`WorkspaceSkill`）属于两类不同对象；既有[前端审批策略](../apps/web/studio.policy.ts)依赖 `sandbox_exec`、`sandbox_python`、`sandbox_write_file` 等固定工具名称，演进动态工具时不得削弱或绕过默认与下游追加的 HITL 门禁。
- **蓝图与候选契约基线**：以蓝图 r36 [第 03 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)、[第 06 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)、[第 08 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)和[第 09 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md)为准。当前公开扩展目标为零；`spec/contract/candidates/` 下相关候选契约（分别锁定在不同上游修订，如 r27、r28 及清理契约涉及的 r29）仍属有限内存验证模型，须在阶段 0 按各候选契约实际基线逐项建立向 r36 的差距映射。测试准入（`MinimumTestAdmissionDecision`）与正式业务准入严格分离，不可互相沿用。

## 3. 总体架构与四层领域模型

### 3.1 四层独立身份模型

严禁将外部 Provider 的容器或工作区标识直接等同于 Veronica 的逻辑工作区。系统建立四层受治理的独立映射，同时保持 Artifact Revision 的独立内容谱系与交付资格治理：

1. **Logical Workspace（Veronica 逻辑工作区）**：归属租户与会话的业务视图、逻辑路径命名空间（`workspace:/`、`uploads:/`、`outputs:/`）与状态历史。
2. **Execution Binding Revision（不可变执行绑定修订）**：关联精确的 `CapabilityPortProfileRef`、`CapabilityScopeRef`、已批准的 Provider 配置修订、网络与数据边界。单会话同一时间仅绑定一个有效执行环境。
3. **Resource Allocation（物理资源分配实例）**：记录本次分配标识、单调 `allocation_gen`、当前持有者 `fencing_token` 与租约有效期。物理资源丢失或回收仅标记为 `workspace_lost`（严禁 404 静默重建），不等同于逻辑工作区被删除。
4. **Protected Provider Resource Reference（受保护外部句柄）**：Veronica 对外统一签发全局唯一本地不透明句柄，内部以不可变归属映射关联 `(provider_id, binding_rev, allocation_gen, resource_kind, remote_id)`。允许不同 Provider 独立使用相同外部 ID 互不干扰；但同一受保护命名空间内若发生冲突映射，必须直接拒绝绑定，严禁覆盖既有记录。

### 3.2 系统整体架构

```mermaid
flowchart TB
    subgraph Clients["客户端与工作台"]
        UI["Workspace / Capability Hub / Admin UI"]
        Viewer["按需传输查看器与独立域预览框"]
    end

    subgraph Veronica["Veronica Core (零强制依赖内核)"]
        GW["HTTP / ASGI / OpenAI / MCP 入口 (Sig v2 + 细粒度 RBAC + HITL)"]
        CP["统一控制面底座 (双后端 / CAS / 审计链 / 租户状态 / 熔断)"]
        Coord["Sandbox Execution Coordinator (精确能力交集 / 绑定 CAS / 派发记录 / 对账与清理)"]
        Ports["中立能力 Ports (Workspace / Exec / Files / Code / Browser / WebPreview / Obs / Recording)"]
        A1["LegacyComposableAdapter (本地兼容 · 禁 HA)"]
        A2["ShellEchoProviderAdapter (生产传输适配)"]
        A3["NeutralHttpSandboxAdapter (唯一拟公开中立 HTTP 协议)"]
        Egress["外联安全边界 (连接期 DNS/IP 校验 + TLS 身份 + 禁重定向 + 逻辑凭据解析)"]
    end

    subgraph Storage["共享持久化层"]
        Meta[("SQLite 单机 / PostgreSQL 18 HA (治理元数据 + 受限内联结果)")]
        Blob[("ProtectedBlobStorePort (单机受限目录 / 阶段 4 可选 S3)")]
    end

    subgraph External["外部 Sandbox 生态 (独立部署与升级)"]
        SELocal["Shell Echo Local (/composable/*)"]
        SEProd["Shell Echo Production (Provider API v1)"]
        Third["第三方独立实现 / 适配服务 (Docker / K8s / 云沙箱 / 企业内网)"]
        LiveGW["Sandbox 实时媒体与独立 Origin 预览网关 (受限 Ticket + 主动断连)"]
    end

    UI --> GW
    Viewer -. "独立站点隔离 + 绑定 Ticket" .-> LiveGW
    GW --> CP
    GW --> Coord
    CP --> Meta
    Coord --> Meta
    Coord --> Blob
    Coord --> Ports
    Ports --> A1
    Ports --> A2
    Ports --> A3
    A1 --> Egress
    A2 --> Egress
    A3 --> Egress
    Egress --> SELocal
    Egress --> SEProd
    Egress --> Third
    SEProd --- LiveGW
```

## 4. 双适配器、单一公开协议与能力分层

### 4.1 传输适配定位

Veronica 核心应用层只依赖厂商中立的能力 Port；外部传输层长期收敛为以下三个适配器，**不继续扩张内核内置厂商适配器目录**：

| 适配器 | 长期定位 | 公开兼容承诺 | HA / 生产资格 |
| :--- | :--- | :---: | :--- |
| `LegacyComposableAdapter` | 兼容既有 `VERONICA_SANDBOX_*` 单机环境与本地开发引导（含[本地启动脚本](../apps/web/scripts/bootstrap.mjs)） | 无 | **永久禁止**（受 DR-06 约束，不计入 HA 与生产可靠性资格） |
| `ShellEchoProviderAdapter` | 内部维护的官方生产传输适配器，优先零修改对接 Shell Echo 契约锁定的 Provider API v1 | 不作为 Veronica 公开扩展协议 | 按实测证据授予（不预授资格，须验证输出读取、去重、fencing 与清理证据） |
| `NeutralHttpSandboxAdapter` | 第三方开发者与企业内网服务的标准接入路径 | **唯一拟公开的 HTTP 扩展协议**（须经 BP02 修订、独立实现验证与 BP05 冻结） | 按实测证据授予 |

两个生产适配器共用同一套操作账本、授权、租约、清理、审计与资格判断链路；核心层禁止出现厂商名称分支、厂商 DTO 或厂商专属可靠性规则。后续第三方原则上通过中立 HTTP 协议或自行维护的外部适配服务接入。

### 4.2 原子能力 Profile 矩阵与 BP02 身份边界

下表中的短名称（`workspace`、`exec`、`files`、`web_preview` 等）仅为文档与界面展示别名；**后端治理判定与能力交集必须使用不可变、精确的 BP02 `CapabilityPortProfileRef` 与 `CapabilityScopeRef`**，禁止以任意字符串名称替代能力身份。外部能力按小接口组合声明，缺项即隐藏对应工具与入口并在后端 fail-closed 拒绝：

| 展示别名 | 必须证明的语义 | 缺失时的行为 |
| :--- | :--- | :--- |
| `workspace`（必选基础） | 分配或查询归属、代次与实际效果端 fencing、条件销毁、到期回收 | 不准入 |
| `exec`（可选） | 限时限量同步/异步命令执行、严格状态与退出码校验、取消意图、按声明等级提供对账与去重 | 不暴露命令执行工具 |
| `files`（可选） | 逻辑根路径（`workspace:/`、`uploads:/`、`outputs:/`）下的原生流式读写/列表、防符号链接逃逸、明确并发写入保证等级（尽力检测 / 受控条件写 / 不可变修订） | 禁用上传、文件读写及依赖文件的制品发布 |
| `code_interpreter`（可选） | 明确解释器、状态保留范围与重置语义 | 不从 `exec` 推断可用 |
| `browser`（可选） | 语义级打开/快照/交互动作（底层 CDP/Playwright 驱动迁至适配服务侧；授权、人工控制权、敏感输入保护与录制熔断留在 Veronica） | 禁用浏览器工具 |
| `web_preview`（可选 · 阶段 0 分类前保持实验关闭） | 暴露沙箱内受控 Web/App 开发热更新服务（如 Flutter Web / Vite），须完整满足第 4.3 节安全与权限协议 | 隐藏并后端拒绝实时 Web 预览 |
| `observation` / `takeover`（可选） | 独立分离的只读媒体观察（`observation`）与经独占控制租约授权的交互控制（`takeover`），支持标准传输流（RFB / PTY / WebRTC） | 分项隐藏并在后端拒绝 |
| `recording`（可选） | 旁路视频录制导出与删除归属（事件时间线回放归 Veronica 核心，不依赖此能力） | 仅保留事件时间线回放 |
| `document_render`（可选） | 幻灯片/文档视觉渲染等独立转换能力 | 禁止依赖视觉渲染验证的交付通过（如 PPT 强制视觉核验缺失则拒绝交付），或交由独立受治理渲染服务 |

- **最小第三方接入边界**：最小实现仅需提供 `workspace` + `exec`（含实际效果端 fencing）与清晰的能力声明，无需实现 Veronica 会话模型、槽位名称、`/mnt/user-data` 目录、Python 解释器、浏览器、录制或前端组件。
- **动态工具、HITL 门禁与 Skill 边界**：
  - 区分后端受治理技能包（`SkillPackageRevision`）与前端任务模板（`WorkspaceSkill`），统一通过精确中立能力引用表达必需依赖与推荐工具（逐步退役 `coding` 槽位名）。
  - 服务端按精确能力交集与当前授权动态生成模型可见工具与参数约束。演进动态工具前必须先建立**受治理操作身份、副作用类别与既有 HITL 策略名称的显式映射**，保持旧工具名兼容层直至迁移验收完成；主管理策略与下游追加 HITL 策略共同生效，无法确定风险或策略映射的新操作 fail-closed 拒绝执行。
- **新能力扩展边界**：符合既有 Profile 的新实现可独立发布；既有 Profile 下的兼容演进按 BP02 兼容关系治理；新增独立计量、调度或业务语义须建立新的 `CapabilityPortId` 与独立 Decision Revision，**禁止通过无治理的任意 `(name, payload)` 通用动作接口绕过 BP02 能力身份约束**；纯无状态外部工具可通过既有受控 MCP 边界接入。

### 4.3 `web_preview` 专项安全与权限协议

能够执行任意开发代码并维持双向热更新（HMR/WebSocket）的预览服务属于高风险扩展面，**须拥有独立开关、独立安全验收与独立回滚能力**，且在阶段 0 完成 BP02 能力分类前保持关闭：

1. **权限四分（严禁与观察/接管混用）**：
   - `observation`：仅观察媒体输出，禁止输入；
   - `takeover`：经独占控制租约授权的桌面/浏览器/模拟器控制；
   - `web_preview:view`：访问授权预览内容，限制可产生副作用的交互（若某框架无法可靠保证只读语义，则拒绝授予 `web_preview:view`，禁止降级冒充）；
   - `web_preview:interact`：经独立授权的应用交互，按实际副作用判断是否需要独占控制租约、HITL 审批与审计；明确 HMR 上行消息及应用写入的授权、计量与审计归属。
   - 明确工作台会话 Grant、Sandbox 资源授权、预览 Ticket 与控制租约之间的派生和撤销关系；任何下游凭证不得扩大上游授权，意图匹配仅影响展示优先级，绝不触发权限提升或签发凭证。
2. **七项强制安全约束**：
   - **Origin 隔离**：预览服务必须部署在与工作台完全隔离的站点（Site），每个受保护预览实例使用独立 Origin，禁止跨租户、跨分配代次复用浏览器存储边界。
   - **Cookie 与存储隔离**：禁止工作台 Cookie、`Authorization` 头及任何上游凭据透传；限制预览侧 Cookie Domain、持久化 Storage、Service Worker 与浏览器缓存残留。
   - **受限 Ticket**：绑定租户、主体、会话、绑定修订、分配代次、预览实例、用途、受众与短期有效期；禁止预览 Ticket、Bearer 及其他认证凭据出现在 URL 的任何组成部分（包括路径、查询串与片段）。
   - **受控网关路由**：网关仅允许转发至当前分配内经过授权登记的指定服务端口，禁止任意 URL、Host 覆盖、目标地址重定向与通用代理能力。
   - **全链路 SSRF 防护**：覆盖“预览网关 → 开发服务”“开发服务自身代理”及“浏览器侧外联”三段边界，禁止访问其他租户、宿主控制面、云元数据服务及未经批准的内外网目标。
   - **浏览器执行策略**：显式定义 CSP、`iframe sandbox`、Permissions Policy、顶层导航、弹窗、文件下载、`postMessage` 严格来源验证及 WebSocket `Origin` 校验；若某开发框架依赖超出安全策略的放宽权限，则直接标记为不支持，禁止自动降级隔离。
   - **即时撤销与主动断连**：权限撤销、会话切换/擦除或连接停用时，除拒绝新 HTTP 请求与新 WS 握手外，**必须由网关主动断开所有已建立的 WebSocket / HMR / SSE / 媒体连接**，禁止旧 Ticket 重连，并在多副本间同步失效。

## 5. 可靠性分级、端点 Fencing 与合规清理

### 5.1 执行保证与 Fencing 完整准入矩阵

依据 r36 BP04 第 08 章，执行可靠性保证与实际效果端 fencing 分别记录、取交集准入。**单节点部署、Legacy/本地单机、直接媒体通道、租户显式授权、客户端禁止重试或仅在代理入口校验令牌，均不能替代实际变更端点的 fencing：**

| 执行可靠性保证 | 无端点 Fencing | 已证明端点 Fencing |
| :--- | :--- | :--- |
| `single_dispatch_attempt`（单次派发尝试） | **禁止受治理业务执行**（仅允许合规离线评估） | **受限执行资格**（默认关闭，须正式准入与租户显式授权） |
| `reconcilable_exec`（可对账执行） | **禁止受治理业务执行**（仅允许合规离线评估） | **受限执行资格**（默认关闭，须独立对账验证、正式准入与租户显式授权） |
| `durable_dedup_exec`（持久去重执行） | **禁止受治理业务执行**（仅允许合规离线评估） | **可申请 HA 生产资格**（仍须通过完整治理、恢复、清理与独立验收） |

> **Fencing 覆盖红线**：单调 `fencing_token` 与代次校验必须覆盖所有可产生对应副作用的实际端点，包括异步任务、文件写入、交互控制、预览写入与清理路径。受限执行限定已批准的数据敏感度与操作范围，禁止自动并发接管、故障重发、透明切换与跨 Provider 重放；派发声明提交后若发生崩溃，即使无法证明请求已发出也按可能已派发处理。

### 5.2 分层结果判定与对账流程

严格分离四层权威，避免将传输响应直接等同于业务完成：

```text
Provider 受保护观测（accepted / running / 终态 / 异常）
        ↓
BP04 派发事实与归一化执行结果（校验 op_id / args_digest / 代次 / 必填字段）
        ↓
BP02 能力语义完成判定（completed / failed / cancelled / unresolved）
        ↓
BP01 执行终态 与 独立 Artifact 交付资格判定
```

```mermaid
flowchart TD
    Req["执行请求 (校验租户/RBAC/Grant/控制租约/HITL)"] --> Claim["持久化唯一操作意图与派发声明 (op_id, args_digest, fencing_token)"]
    Claim --> Dispatch["向原绑定 Provider 发起受保护调用"]
    Dispatch --> Obs{"收到受保护观测?"}
    Obs -- "accepted / running" --> Poll["保持在途状态 · 继续受控观测或显式取消"]
    Obs -- "终态响应: 严格校验必填字段" --> Valid{"字段完整且匹配 op_id 与代次?"}
    Valid -- "是" --> BP04Res["记录 BP04 归一化结果 (缺失或非法 exit_code 绝不默认 0)"]
    BP04Res --> BP02Comp["交由 BP02 能力完成判定 → BP01 执行态与独立制品资格"]
    Valid -- "否 (畸形或冲突证据)" --> Unknown
    Obs -- "超时 / 断流 / 崩溃" --> Unknown["持久记录未知派发态 (应用展示 outcome_unknown) · 冻结同作用域冲突写入"]
    Unknown --> Tier{"具备可对账或持久去重等级?"}
    Tier -- "是" --> Query["向原绑定按原 op_id 查询对账 (校验参数摘要)"]
    Query --> QRes{"取得权威终态观测?"}
    QRes -- "是" --> BP04Res
    QRes -- "否 (过期 / 失联 / 失信)" --> Quar["持续隔离等待受治理对账处置 (禁自动重发 / 禁换目标)"]
    Tier -- "否 (single_dispatch_attempt)" --> Quar
    Quar --> End["仅允许经受治理对账决定解除限制"]
    BP02Comp --> End
```

关键约束：
- **先求交集、先持久化再调用**：首次并发创建以 `(tenant_id, session_id)` 条件写入保证仅一次分配胜出；已绑定会话遇远端 404 标记为 `workspace_lost` 并停止操作，严禁自动重建。
- **不可绕过未决态**：断流仅结束展示；恢复回合、更换 `tool_call_id` 或进程重启均无法绕过未决操作。模型与人工仅可提出处置申请，无权直接将未知态改写为成功、失败或允许重发，必须通过受治理的对账决定解除冻结。

### 5.3 状态分层、排空与 BP04 完整清理授权链

- **四类状态严格分离**：明确区分**产品连接管理状态**（`draft` / `active` / `draining` / `disabled` / `archived`）、**BP02 配置与激活状态**、**BP04 资源生命周期状态**与**租户治理状态**。`disabled` 仅表示禁止新使用并触发撤销，不代表远端物理资源已停止或已清理；存在活跃绑定或未结清理义务时严禁物理删除连接。
- **会话删除与 BP03R2 约束**：会话擦除须遵循 BP03R2 的保留策略、法律保全与语义删除授权。丢弃会话索引前，在同一本地事务原子落盘删除围栏与最小清理义务清单（不含业务正文），但**本地事务提交不代表跨系统物理擦除完成**；清理覆盖清单必须完整涵盖工作区、预览存储、网关缓存、录制、工具结果与上下文派生投影（`ContextStore`）。
- **BP04 独立清理授权链（严禁复用普通 `exec`）**：
  ```text
  已有清理义务与当前负向生命周期决定
    → BP03 授权创建清理绑定
    → BP04 签发 CleanupExecutorBinding
    → BP03 最终清理效果授权
    → BP04 清理准入（唯一准入声明）
    → 唯一派发声明
    → 实际端点验证与执行（校验绑定、代次与 fencing）
    → 生命周期权威对账确认
  ```
- **`destroy` 失败或超时规则**：
  - `succeeded`：核验实际清理证据并经资源生命周期权威确认后方可释放；
  - `failed` / `unknown`：保留清理义务，标记孤儿资源并持续隔离，阻止身份及作用域复用，后台仅负责对账调度；
  - 迟到成功：归入原清理尝试由生命周期权威重新裁决，不恢复旧授权；
  - **严格禁止**：自动盲目重发 `destroy`、把超时或 404 直接视为清理成功、更换 ID 绕过隔离、以及依赖本地 TTL 自动释放。发起新清理尝试须具备独立获准的重试语义与当前授权。

## 6. 共享状态与字节存储分阶段边界

- **阶段 2–3（SQLite 单机 + PostgreSQL 18 HA 最小闭环）**：
  - 权威元数据双后端同语义持久化：`ConnectionRevision`、`SessionExecutionBinding`、`ResourceAllocation`、`OperationIntent`、`DispatchAttempt`、`ResourceHandle`、`CleanupObligation`。
  - **可截断文本输出契约**：对于允许截断的普通文本执行结果，复用并收口采集期 UTF-8 字符边界对齐的字节预算截断机制，显式返回 `truncated`、`source_truncated`、`output_complete`、`retained_bytes`、`total_bytes`、`result_ref`。执行状态与输出完整性独立；截断不得触发命令自动重跑；业务要求完整结果但缺少完整保存能力时派发前拒绝；Provider 仅返回引用且无法安全读取时明确标记输出不可用，禁止伪造空输出。
  - **多副本禁用本地盘溢写**：多副本且未配置共享字节存储时，本地临时文件实现的 `ToolResultStore` 不得参与执行链，禁止生成不可跨副本回读的 `result_ref`；上传、制品交付、截图与录制继续诚实 fail-closed，绝不伪造 HA。
- **阶段 4（共享字节存储解锁）**：
  - 引入零强制依赖的 `ProtectedBlobStorePort` 与可选 S3 兼容适配器；须通过独立存储资格验证（租户隔离、授权读取、完整性校验、保留与擦除、孤儿对象对账与跨副本恢复）后，逐项解锁多副本大结果、上传、制品、截图与录制。
- **四类数据消费边界分离**：显式区分**安全审计事件**、**用户计算机回放**、**模型上下文/工具结果**与**故障诊断信息**，分别定义脱敏、访问权限、保留期限与 BP03R2 擦除覆盖规则。

## 7. 控制面复用、权限体系与安全交互边界

### 7.1 控制面复用与治理内化

- 复用[控制面存储边界](../src/veronica/adapters/control_plane_boundary.py)的双后端存储、CAS 并发控制、哈希链审计、租户状态联动（如租户 `suspended` 阻断写操作与受保护执行、`archived` 终止访问）及健康/熔断观测底座；**不复用** Model Provider 的故障自动切换路由与直接记录删除。
- BP02 定义、外部服务投影、绑定依据、绑定修订、运行配置与激活决策链由系统内部自动编排生成与校验；对管理员提供清晰的登记、预检、审批、排空与停用工作流，不省略任何必要授权判定。

### 7.2 统一三级权限模型与两种部署体验

| 权限项 | 平台管理员 | 租户管理员 | 普通用户 |
| :--- | :---: | :---: | :--- |
| 全局出口策略（Egress Allowlist） | 管理 | 不允许 | 不允许 |
| 宿主机 / KMS 凭据登记 | 管理 | 不允许 | 不允许 |
| 租户逻辑凭据（`logical_secret_id`）分配 | 管理 | 仅使用已分配引用 | 不允许 |
| 租户连接登记、预检、审批、排空 | 按授权 | 仅在既有授权范围内 | 不允许 |
| 会话级选择 Sandbox | 按业务权限 | 按业务权限 | 仅本人获准的 `active` 连接 |

- **多租户 SaaS**：平台管理出口范围、凭据来源与租户分配；越界请求须先经平台审批更新授权范围再执行预检；高敏策略下禁止申请人自批。
- **单租户自托管（`single_tenant`）**：初始所有者可同时持有平台与租户管理员角色，通过统一配置向导完成出口登记、逻辑凭据绑定、预检与激活；**可合并操作界面与角色持有人，但各阶段授权事实、预检准入、安全校验与审计记录绝不合并或省略**。

### 7.3 端到端安全、细粒度 RBAC 与三层信任模型

1. **三层证据与信任边界**：
   - *Provider 自声明*仅用于发现、描述与诊断，**严禁据此扩大 Veronica 自有权限或推断隔离生效**（切断远端 `network_policy_ref` 反向影响自有研究工具的路径）；
   - *受控验证结果*用于兼容性与指定行为资格判定；
   - *受信控制边界证据*用于高风险授权、隔离、清理与计量判定。
   - 发送前明示第三方数据去向及敏感数据限制；外部返回的工具说明、输出、日志、文件与地址一律作为不可信输入处理。
2. **连接期外联安全契约与逻辑凭据红线**：
   - 目标须来自已批准的不可变修订；注册期与连接期均须执行地址校验，覆盖 DNS 解析、DNS 重绑定、IPv4/IPv6 与 IPv4-mapped IPv6 的回环/私有/链路本地/元数据地址、TLS 原始服务身份、禁止自动重定向与隐式环境代理，覆盖探测、执行、流式、下载与健康检查全路径。实现可选受控出口网关、经审查的可选网络适配器或零依赖安全连接器。
   - `logical_secret_id` 强绑定租户、目标服务身份、用途与允许认证方式，禁止跨目标复用；**严禁租户或用户侧输入 `env://`、`file://` 或任何宿主路径**。预检本身属于受治理外联，须先取得适用测试准入与独立 BP03 授权。
3. **完整细粒度 RBAC 集合（实施前置落入后端角色映射）**：
   - 治理与执行权限：`sandbox:provider:manage`、`sandbox:catalog:discover`、`sandbox:use`、`sandbox:exec`、`sandbox:files:write`、`sandbox:cleanup`；
   - 观察、接管与预览独立权限：`sandbox:observe`、`sandbox:takeover`、`sandbox:web_preview:view`、`sandbox:web_preview:interact`。
   - 每次实际调用均须重验当前权限、租户状态与资源资格（`active` 仅是连接状态）。
4. **能力中心与侧边栏交互协同**：面向用户的统一发现视图、零同步外联读模型、受审插件分级上下文及保活生命周期隔离规则，详见配套[能力中心与意图驱动侧边栏设计方案](CAPABILITY_HUB.zh-CN.md)。

## 8. 最终收敛决策表（Decision Record）

| ID | 决策事项 | 最终决定 | 核心约束 |
| :--- | :--- | :--- | :--- |
| DR-01 | 核心架构 | 中立能力 Port + 四层身份模型 | 精确 `CapabilityPortProfileRef` 与作用域引用；厂商对象不得泄漏至核心公共语义 |
| DR-02 | 传输适配 | 长期保留 `ShellEchoProviderAdapter` 与 `NeutralHttpSandboxAdapter` | 共用治理链路，无官方资格豁免，不扩张内置厂商适配器 |
| DR-03 | Legacy 定位 | `/composable/*` 永久限定本地兼容 | 禁止 HA 与生产可靠性资格，且受 DR-06 约束 |
| DR-04 | 公开协议 | 仅中立 HTTP Profile 作为拟公开扩展目标 | r36 公开目标保持为零，须经 BP02 修订与 BP05 冻结 |
| DR-05 | 弱保证准入 | `single_dispatch_attempt` / `reconcilable_exec` 可申请受限执行资格 | 须具备已证明的实际效果端 fencing、正式准入与租户显式授权 |
| DR-06 | 无 Fencing | **任何无实际效果端 fencing 的实现一律禁止受治理业务执行** | 单节点、Legacy、直接媒体通道、租户授权与禁重试均不能替代端点 fencing |
| DR-07 | HA 资格 | `durable_dedup_exec + endpoint_fencing` 为必要条件 | 完整治理、恢复、清理与独立验证通过后方可授予 |
| DR-08 | 未知结果 | 持久记录未知派发态并冻结冲突操作，分离派发结果与语义完成 | 禁止自动重发、透明切换及绕过受治理对账改写事实 |
| DR-09 | 清理销毁 | BP04 完整清理链（两次 BP03 授权 + 清理绑定 + 准入 + 单次派发 + 端点验证 + 对账） | 失败或未知持续隔离，覆盖预览/缓存/录制，禁止伪造不存在或盲目重发 |
| DR-10 | 阶段 2–3 存储 | PG 18 存治理元数据与受限内联结果 | 无共享字节存储时禁止跨副本本地文件依赖 |
| DR-11 | 超限输出 | 可截断文本采集期有界返回，显式声明完整性 | 不生成虚假引用，不自动重跑，缺少完整保存能力时对完整结果需求派发前拒绝 |
| DR-12 | 阶段 4 存储 | `ProtectedBlobStorePort` + 可选 S3 兼容适配器 | 通过独立存储资格验证后逐项解锁大对象能力 |
| DR-13 | 权限管理 | 平台/租户/用户三级管理 + 独立观察/接管/预览/发现细粒度权限 | 出口范围与逻辑凭据共同匹配，连接期重验，禁租户输入宿主路径 |
| DR-14 | 单租户模式 | 允许角色合并与统一配置向导 | 授权事实、预检准入、安全校验与审计义务不合并、不省略 |
| DR-15 | 生产对接 | 优先零修改对接现有 Shell Echo Provider API v1 | 按实测能力与证据定开放范围，不预授生产资格 |

## 9. 分阶段联合实施、独立升级与验收

### 9.1 五阶段交付与退出条件（区分内部验证 / 受限试点 / 正式业务开放）

| 阶段 | Sandbox 交付范围 | 退出与验收证据 | 回滚策略 |
| :--- | :--- | :--- | :--- |
| **阶段 0：契约差距闭合** | 完成各候选契约按实际基线（r27/r28/r29）向 r36 的差距映射、BP02 精确能力身份与 `web_preview` 分类威胁模型、Shell Echo Provider v1 逐项语义映射 | 关闭全部 P0 架构歧义，交付机器可读差距表与责任归属矩阵 | 纯文档与契约草案，零运行时影响 |
| **阶段 1：收敛现有执行链** | 修复缺失 `exit_code` 默认 0 漏洞；切断远端 `network_policy_ref` 反向授权；消除 6 处 404 自动重建；隔离清理与普通 `exec`；建立动态工具与既有 HITL 门禁的显式映射兼容层 | 畸形或缺失退出码响应被拒；既有绑定 404 转 `workspace_lost`；重命名或动态生成工具不削弱既有 HITL 策略；既有回归全绿 | 局部功能开关回退，**安全修复项不可通过回滚重新放开** |
| **阶段 2：最小 HA 执行闭环（内部验证）** | 落地 SQLite + PG 18 共享元数据与本地不透明句柄；接入连接期外联安全、逻辑凭据与细粒度 RBAC；实现受限真实端点 fencing、有界内联输出、未知态隔离与 BP04 完整清理链 | 双副本共享 PG 18 通过并发首次分配、迟到请求被端点 fencing 拒绝、跨 Provider 同名 ID 隔离、崩溃后清理对账、多副本无本地盘依赖验证 | 关闭新分配开关，保留对账与清理消费通道排空后回退 |
| **阶段 3：双真实独立实现验收（受限试点）** | 交付 `ShellEchoProviderAdapter`、`NeutralHttpSandboxAdapter`、离线一致性校验器（CTK）及独立维护的第二个最小执行服务（无槽位、无 Python、无 `/mnt/user-data`、具备端点 fencing） | 同一 Veronica 构建完成双实现最小算例、响应丢失对账、独立原地升级与回退、能力收缩阻断；测试身份与业务身份严格隔离 | 试点连接转 `draining -> disabled`，旧会话排空清理 |
| **阶段 4：逐项开放高级能力（正式业务渐进开放）** | 落地 `ProtectedBlobStorePort` 与可选 S3 适配；按顺序渐进开放原生流式 `files`、上传/制品、Python、`browser`（迁出容器内 CDP 驱动）、`observation`/`takeover`、`recording` 与独立开关的 `web_preview`；按 BP02/BP05 推进公开目标治理 | 各高级能力独立通过权限、边界、跨副本恢复与安全验收；双实现验证不自动授予正式业务开放资格 | 按能力 Profile、前端面板与 `web_preview` 独立开关回退 |

### 9.2 独立升级与迁移回退

- **独立升级**：分开记录服务实现版本、协议版本与获准能力修订。兼容原地升级固定协议与行为修订，允许经核验的构建版本变化；实现、来源、配置或能力组合变化时重新核对原资格证据，禁止默默扩大权限。旧会话读回仅适用于身份与授权持续有效的兼容升级；无法保留工作区或操作账本时须先排空结清再切换新绑定。
- **迁移与回退**：现有环境变量映射为 `LegacyComposableAdapter` 旧连接以保持向后兼容；对历史无绑定会话仅在可验证旧目标与归属时补绑定，无法证明则冻结隔离。正式迁移采用 Expand-and-Contract 双读过渡，先影子比对选择结果（禁止双写或双执行）；回退时仅关闭新分配，保留既有新绑定的对账与清理路径，待全部排空后方可退回单服务旧版本。

### 9.3 关键发布与反例验收场景

须在受限测试环境对两个真实独立实现与双副本部署共同验证（故障注入用于验证异常处理，不能替代真实服务验证）：

- **准入、Fencing 与隔离**：无 Fencing 的 Provider 即使宣称支持持久去重，任何受治理业务执行均被拒绝；零配置聊天正常；越权选连接、伪造能力、过期授权、跨租户句柄、不可信自报网络策略、未批准外联/DNS 重绑定/重定向及浏览器侧不可信地址均零副作用拒绝；并发首次分配仅创建一次；副本 A 迟到请求在新副本 B 接管后被实际变更端点拒绝；双 Provider 同名资源 ID 互不干扰，同命名空间冲突映射被拒绝。
- **异常、对账与 HITL**：缺失或非整型 `exit_code` 判定失败/未知；命令已生效但响应丢失，重启后对账不重复执行；结果保存期已过保持未知不重发；模型换调用 ID 无法绕过未决命令；大输出截断如实标记且不重跑、不落多副本本地盘；工具大结果跨副本可恢复或明确不可用；重命名高风险 Sandbox 工具后既有 HITL 门禁持续生效。
- **生命周期、制品、预览与清理**：切换默认值不影响旧会话；`draining` 阻断旧会话新命令；升级改变能力组合强制重核；删除意图落盘后进程崩溃，重启恢复清理义务且不盲目重发未知破坏性操作；执行租约失效时仅允许独立清理动作；文件 API 与终端并发改同一文件按声明等级处理冲突；Provider 报成功但制品资格不成立（含缺少必需视觉渲染验证）仍不可交付；授权撤销时已建立的 WS/HMR 连接被主动断开且旧 Ticket 无法重连；预览服务请求宿主、他租户或未批准目标在实际访问边界被拒并留存审计；会话擦除期间存在预览缓存与录制时阻止访问、保留清理义务，不提前宣布删除完成。
