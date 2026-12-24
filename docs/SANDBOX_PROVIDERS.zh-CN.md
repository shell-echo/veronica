# 自定义沙箱接入与独立升级方案

**状态：架构定稿提案（尚未开放公共兼容承诺）。** 当前单机可用接入方式见[插件与沙箱指南](PLUGIN_AND_SANDBOX_GUIDE.md)，下游业务二次开发边界见[业务扩展与升级指南](BUSINESS_DEVELOPMENT_GUIDE.md)，配套的用户侧统一发现与侧边栏交互设计见[能力中心与意图驱动侧边栏设计方案](CAPABILITY_HUB.zh-CN.md)。下文的配置、协议轮廓、能力组合与验收条件用于架构冻结与实施评审，不构成正式蓝图修订、公开扩展承诺、生产资格授予或兼容保证。

## 1. 目标、定位与架构红线

Veronica 的目标是提供高灵活性、高可扩展性、低耦合且安全受治理的通用 Agent 平台。Sandbox 是 Veronica 的**可选外部执行基础设施**：

- **职责分离**：Skill 描述任务需求；Veronica 拥有业务逻辑、租户与用户授权、预算与审批、操作账本、制品治理及审计权威；Sandbox（或其独立适配服务）负责物理隔离与受限执行。
- **零沙箱完整可用**：未配置任何 Sandbox 时，Veronica 的对话、规划、受治理模块、MCP 托管与企业控制面完全正常运行；缺少能力时在界面与后端同时明确拒绝对应操作。
- **独立演进与平权**：Sandbox 可独立开发、部署、更新、迭代与回滚。只要已批准的行为、身份、能力组合与安全条件不变，兼容范围内的升级无需修改或重新发布 Veronica。官方 Shell Echo Sandbox 作为默认可选实现，与第三方实现遵守同一语义契约、授权与资格标准，不享有核心特权。
- **单向架构与零强制依赖内核**：所有演进严格遵循 `Blueprint -> Contract -> Application -> Module` 单向约束；Veronica 核心运行时保持零强制外部依赖，可选传输与存储依赖严格隔离在适配器边界之后。禁止从 URL 动态加载代码、禁止进程内动态导入租户或厂商包、禁止在核心层引入厂商 SDK。
- **首期明确非目标**：每个会话同一时间仅绑定一个执行环境；首期不做跨 Provider 文件自动同步、不做运行中会话无感热迁移、不做开放式第三方扩展市场、不在 Veronica 主域页面嵌入第三方远程脚本。

## 2. 现状约束与关键耦合清点

结合现有代码与蓝图，以下历史耦合必须在演进过程中分阶段剥离，不得带入新协议：

- **传输与槽位耦合**：[适配器](../src/veronica/adapters/sandbox_boundary.py)当前对接 Shell Echo 的本地 `/composable/*` 接口，该接口在 `shell-echo/sandbox` 生产模式下 fail-closed 禁用且 `exec` 缺少持久化操作账本；[工具层](../src/veronica/adapters/sandbox_tools.py)与[执行器](../src/veronica/governed_agent_runner.py)硬编码了 `coding`/`full` 槽位、`/mnt/user-data/*` 路径与部分工具名，且命令解析存在缺失 `exit_code` 默认判为成功的漏洞，必须优先修复。
- **容器内脚本注入耦合**：文件读写（[sandbox_file_ops.py](../src/veronica/adapters/sandbox_file_ops.py)、[sandbox_file_worker.py](../src/veronica/adapters/sandbox_file_worker.py)）、分片上传（[uploads.py](../src/veronica/uploads.py)、[upload_worker.py](../src/veronica/adapters/upload_worker.py)）、制品快照（[artifact_blob_boundary.py](../src/veronica/adapters/artifact_blob_boundary.py)、[artifact_delivery.py](../src/veronica/artifact_delivery.py)）、PPT 渲染验证（[skills.py](../src/veronica/skills.py)、[slide_render_worker.py](../src/veronica/adapters/slide_render_worker.py)）和浏览器自动化（[sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py)）高度依赖在 `coding`/`full` 槽位内执行 Python 辅助脚本与特定本地工具链；制品分页快照存在重复全文件读取与摘要放大的性能问题。
- **单机状态与 HA 断层**：[租户运行时](../src/veronica/tenant_runtime.py)仅持有单一提供方，多处存在遇 404 静默重建工作区的路径，并将 Grant 索引、活跃录制与控制锁保存在进程内存字典及线程锁中；[计算机存储](../src/veronica/computer_store.py)以远端 `recording_id`/`lease_id` 直接作为主键且使用覆盖式更新；[PostgreSQL 存储边界](../src/veronica/adapters/postgres_store_boundary.py)尚未覆盖 Sandbox、Computer、上传、制品及[工具结果存储](../src/veronica/adapters/tool_result_store.py)。
- **前端与技能语义耦合**：后端技能声明依赖具体工具名，前端[插件注册表](../apps/web/plugins/registry.ts)依赖槽位名称；[沙箱面板](../apps/web/components/workspace/SandboxPanel.tsx)与[工作区主视图](../apps/web/components/workspace/WorkspaceClient.tsx)绑定了特定槽位、固定路径与内置查看器，且插件侧边栏面板位于二级菜单中、切换时会卸载。
- **蓝图与候选契约基线**：以蓝图 r36 [第 03 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)、[第 08 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)和[第 09 章](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md)为准。当前公开扩展目标为零；现有 `spec/contract/candidates/` 下相关候选契约仍属早期修订基线下的内存合成验证模型，实施前须先完成向 r36 的语义对齐。测试准入（`MinimumTestAdmissionDecision`）与正式业务准入严格分离，不可互相沿用。

## 3. 总体架构与四层领域模型

### 3.1 四层独立身份模型

严禁将外部 Provider 的容器或工作区标识直接等同于 Veronica 的逻辑工作区。系统建立四层受治理的独立映射，同时保持 Artifact Revision 的独立内容谱系与交付资格治理：

1. **Logical Workspace（Veronica 逻辑工作区）**：归属租户与会话的业务视图、逻辑路径命名空间（`workspace:/`、`uploads:/`、`outputs:/`）与状态历史。
2. **Execution Binding Revision（不可变执行绑定修订）**：关联已批准的 Provider 配置修订、允许的能力 Profile 集合、网络与数据边界。单会话同一时间仅绑定一个有效执行环境。
3. **Resource Allocation（物理资源分配实例）**：记录本次分配标识、单调 `allocation_gen`、当前持有者 `fencing_token` 与租约有效期。物理资源丢失或回收仅标记为 `workspace_lost`（严禁 404 静默重建），不等同于逻辑工作区被删除。
4. **Protected Provider Resource Reference（受保护外部句柄）**：Veronica 对外统一签发全局唯一本地不透明句柄，内部以不可变归属映射关联 `(provider_id, binding_rev, allocation_gen, resource_kind, remote_id)`；遇远端 ID 碰撞直接拒绝绑定，严禁覆盖既有记录。

### 3.2 系统整体架构

```mermaid
flowchart TB
    subgraph Clients["客户端与工作台"]
        UI["Workspace / Admin UI (意图驱动侧边栏)"]
        Viewer["按需传输查看器与隔离预览框架"]
    end

    subgraph Veronica["Veronica Core (零强制依赖内核)"]
        GW["HTTP / ASGI / OpenAI / MCP 入口 (Sig v2 + 细粒度 RBAC)"]
        CP["统一控制面底座 (双后端 / CAS / 审计链 / 租户状态 / 熔断)"]
        Coord["Sandbox Execution Coordinator (能力交集 / 动态工具 / 绑定 CAS / 操作账本 / 对账与清理)"]
        Ports["中立能力 Ports (Workspace / Exec / Files / Code / Browser / WebPreview / Obs / Recording)"]
        A1["LegacyComposableAdapter (本地兼容 · 禁 HA)"]
        A2["ShellEchoProviderV1Adapter (生产传输适配)"]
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
        LiveGW["Sandbox 实时媒体与隔离预览网关 (短期受众限定 Ticket 直连)"]
    end

    UI --> GW
    Viewer -. "独立来源校验 + 短期 Ticket" .-> LiveGW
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
| `LegacyComposableAdapter` | 兼容既有 `VERONICA_SANDBOX_*` 单机环境与本地开发 | 无 | **永久禁止**（不计入 HA 与生产可靠性资格） |
| `ShellEchoProviderV1Adapter` | 内部维护的官方生产传输适配器，优先零修改对接 Shell Echo 契约锁定的 Provider API v1 | 不作为 Veronica 公开扩展协议 | 按实测证据授予（不预授资格，须验证输出读取、去重、fencing 与清理证据） |
| `NeutralHttpSandboxAdapter` | 第三方开发者与企业内网服务的标准接入路径 | **唯一拟公开的 HTTP 扩展协议**（须经 BP02 修订、独立实现验证与 BP05 冻结） | 按实测证据授予 |

两个生产适配器共用同一套操作账本、授权、租约、清理、审计与资格判断链路；核心层禁止出现厂商名称分支、厂商 DTO 或厂商专属可靠性规则。后续第三方原则上通过中立 HTTP 协议或自行维护的外部适配服务接入。

### 4.2 原子能力 Profile 矩阵

彻底去除核心层对 `coding`/`full` 槽位与固定目录的假设。外部能力按小接口组合声明，缺项即隐藏对应工具与界面入口并在后端 fail-closed 拒绝：

| 能力 Profile | 必须证明的语义 | 缺失时的行为 |
| :--- | :--- | :--- |
| `workspace`（必选基础） | 分配或查询归属、代次与实际效果端 fencing、条件销毁、到期回收 | 不准入 |
| `exec`（可选） | 限时限量同步/异步命令执行、严格状态与退出码校验、取消意图、按声明等级提供对账与去重 | 不暴露命令执行工具 |
| `files`（可选） | 逻辑根路径（`workspace:/`、`uploads:/`、`outputs:/`）下的原生流式读写/列表、防符号链接逃逸、明确并发写入保证等级（尽力检测 / 受控条件写 / 不可变修订） | 禁用上传、文件读写及依赖文件的制品发布 |
| `code_interpreter`（可选） | 明确解释器、状态保留范围与重置语义 | 不从 `exec` 推断可用 |
| `browser`（可选） | 语义级打开/快照/交互动作（底层 CDP/Playwright 驱动迁至适配服务侧；授权、人工控制权、敏感输入保护与录制熔断留在 Veronica） | 禁用浏览器工具 |
| `web_preview`（可选） | 声明式暴露沙箱内受控 Web/App 开发热更新服务（如 Flutter Web / Vite），强制通过独立隔离 Origin 网关 + 短期受众限定 Grant/Ticket + 允许域名白名单 + 即时撤销访问 | 隐藏实时 Web 预览视图 |
| `observation` / `takeover`（可选） | 截图帧、标准传输实时流（RFB / PTY / WebRTC，可用于桌面或原生移动端模拟器交互）与独占控制租约 | 隐藏实时画面与接管入口 |
| `recording`（可选） | 旁路视频录制导出与删除归属（事件时间线回放归 Veronica 核心，不依赖厂商） | 仅保留事件时间线回放 |
| `document_render`（可选） | 幻灯片/文档视觉渲染等独立转换能力 | 跳过视觉渲染或交由独立渲染服务 |

- **最小第三方接入边界**：最小实现仅需提供 `workspace` + `exec`（含实际效果端 fencing）与清晰的能力声明，无需实现 Veronica 会话模型、槽位名称、`/mnt/user-data` 目录、Python 解释器、浏览器、录制或前端组件。
- **动态工具与统一 Skill 语义**：前后端 Skill 统一声明厂商中立的能力需求（逐步退役 `coding` 槽位名与硬编码工具名）。服务端按 `任务需求 ∩ 已批准 Profile ∩ 租户/用户 RBAC` 动态生成模型可见工具、参数约束与错误恢复提示。
- **新能力扩展边界**：符合既有 Profile 的新实现可完全独立发布；新增资源参数通过资源契约表达；新增独立计量、调度或业务语义按 BP02 扩展受治理 Profile，**禁止通过无治理的任意 `(name, payload)` 通用动作接口绕过 BP02 能力身份约束**；纯无状态外部工具可通过既有受控 MCP 边界接入。

## 5. 可靠性分级、端点 Fencing 与合规清理

### 5.1 执行保证与 Fencing 分离准入

依据 r36 BP04 第 08 章，执行可靠性保证与实际效果端 fencing 必须分开记录，最终资格取交集。**单节点部署、租户显式授权、客户端禁止重试或仅在代理入口校验令牌，均不能替代实际变更端点的 fencing：**

| 执行可靠性保证 | 实际效果端 Fencing | 允许准入范围 |
| :--- | :---: | :--- |
| `single_dispatch_attempt`（单次派发尝试） | **无** | **禁止受治理业务执行**（仅允许合规范围内的离线评估） |
| `single_dispatch_attempt`（单次派发尝试） | **已证明** | **受限执行资格**（默认关闭，须正式准入与租户显式授权） |
| `reconcilable_exec` / `durable_dedup_exec` | **无** | **禁止受保护业务写入** |
| `durable_dedup_exec`（持久去重执行） | **已证明** | **可申请 HA 生产资格**（仍须通过完整恢复、清理与独立验证） |

> **受限执行硬围栏**：限定已批准的数据敏感度与操作范围；禁止自动并发接管、故障重发、透明切换与跨 Provider 重放；调用前持久化唯一派发声明，提交后发生崩溃即使无法证明请求已发出，也按可能已派发处理。

### 5.2 执行、未知结果与对账流程

```mermaid
flowchart TD
    Req["执行请求 (校验租户/RBAC/Grant/控制租约)"] --> Claim["持久化唯一操作意图与派发声明 (op_id, args_digest, fencing_token)"]
    Claim --> Dispatch["向原绑定 Provider 发起受保护调用"]
    Dispatch --> Resp{"收到明确响应?"}
    Resp -- "是: 严格校验必填字段与状态" --> Valid{"字段完整且匹配 op_id 与代次?"}
    Valid -- "是" --> Commit["提交终态与有界结果 (缺失 exit_code 不得默认 0)"]
    Valid -- "否 (畸形或残缺)" --> Unknown
    Resp -- "否 (超时 / 断流 / 崩溃)" --> Unknown["持久记录 outcome_unknown · 冻结同作用域冲突写入"]
    Unknown --> Tier{"具备可对账或持久去重等级?"}
    Tier -- "是" --> Query["向原绑定按原 op_id 查询对账 (校验参数摘要)"]
    Query --> QRes{"取得权威终态?"}
    QRes -- "是" --> Commit
    QRes -- "否 (过期 / 失联 / 失信)" --> Quar["持续隔离等待受治理对账处置 (禁自动重发 / 禁换目标)"]
    Tier -- "否 (single_dispatch_attempt)" --> Quar
    Quar --> End["仅允许经受治理对账决定解除限制"]
    Commit --> End
```

核心约束：
- **先求交集、先持久化再调用**：首次并发创建以 `(tenant_id, session_id)` 条件写入保证仅一次分配胜出；已绑定会话遇远端 404 标记为 `workspace_lost` 并停止操作，严禁自动重建。
- **严格结果验证**：明确区分 `accepted`、`running`、`completed`、`failed`、`cancelled`、`outcome_unknown`；缺失必填字段（如 `exit_code`）一律 fail-closed，绝不默认成功。
- **不可绕过未决态**：断流仅结束前端展示；恢复回合、更换 `tool_call_id` 或进程重启均无法绕过未决操作。模型与人工可以提出处置请求，但无权直接将 `outcome_unknown` 改写为成功、失败或允许重发，必须通过受治理的对账决定解除冻结。

### 5.3 排空、停用与 BP04 合规清理

- **Provider 生命周期状态机**：`draft -> active -> draining -> disabled -> archived`。存在活跃绑定或未结清理义务时严禁物理删除。计划升级可先从新分配候选中移出；进入 `draining` 后连旧会话也不得派发新任务，仅处理在途对账与回收；`disabled` 立即阻断所有新使用并撤销接管、授权与活动执行。
- **会话删除原子落盘**：丢弃会话索引前，在同一数据库事务中原子持久化不可逆擦除围栏与最小清理义务清单（仅保留定位句柄、代次与受保护资源引用，不保留业务正文）。
- **独立清理授权与单次派发（BP04 对齐）**：清理必须使用独立 `CleanupExecutorBinding`、当前 BP03 清理授权、BP04 清理准入与唯一派发声明，**严禁复用普通 `exec` 执行清理**。
- **`destroy` 失败或超时规则**：
  - `succeeded`：核验实际清理证据并经资源生命周期权威确认后方可释放。
  - `failed` / `unknown`：保留清理义务，标记孤儿资源并持续隔离，阻止身份及作用域复用，由后台调度执行生命周期对账。
  - 迟到成功：归入原清理尝试由生命周期权威重新裁决，不恢复旧授权。
  - **严格禁止**：自动盲目重发 `destroy`、把超时或 404 直接视为清理成功、更换 ID 绕过隔离、以及依赖本地 TTL 自动释放。发起新的清理尝试须具备独立获准的重试语义与当前授权。

## 6. 共享状态与字节存储分阶段边界

- **阶段 2–3（SQLite 单机 + PostgreSQL 18 HA 最小闭环）**：
  - 权威元数据双后端同语义持久化：`ConnectionRevision`、`SessionExecutionBinding`、`ResourceAllocation`、`OperationIntent`、`DispatchAttempt`、`ResourceHandle`、`CleanupObligation`。
  - **可截断文本输出契约**：对于允许截断的普通文本执行结果，采用采集期按 UTF-8 字节预算有界截断并显式声明完整性（`truncated`、`source_truncated`、`output_complete`、`retained_bytes`、`total_bytes`、`result_ref`）。
    - 输出未超限时有界内联返回并按数据治理策略落库；采集超限保留有界前缀且标记 `truncated=true`；上游已截断标记 `source_truncated=true`；无法确认原始长度时 `total_bytes=null`。
    - 执行状态与输出完整性独立；截断不得触发命令自动重跑；业务要求完整结果但缺少完整保存能力时在派发前拒绝；Provider 仅返回引用且无法安全读取时明确标记输出不可用，禁止伪造空输出。
  - **多副本禁用本地盘溢写**：多副本且未配置共享字节存储时，现有本地临时文件实现的 `ToolResultStore` 不得参与执行链，禁止生成不可跨副本回读的 `result_ref`；上传、制品交付、截图与录制在无共享字节存储时继续诚实 fail-closed，绝不伪造 HA。
- **阶段 4（共享字节存储解锁）**：
  - 引入零强制依赖的 `ProtectedBlobStorePort` 与可选 S3 兼容适配器；须通过独立存储资格验证（租户隔离、授权读取、完整性校验、保留与擦除、孤儿对象对账与跨副本恢复）后，逐项解锁多副本大结果、上传、制品、截图与录制。
- **四类数据消费边界分离**：显式区分**安全审计事件**、**用户计算机回放**、**模型上下文/工具结果**与**故障诊断信息**，分别定义脱敏、访问权限、保留期限与 BP03R2 擦除规则。

## 7. 控制面复用、权限体系与安全交互边界

### 7.1 控制面复用与治理内化

- 复用[控制面存储边界](../src/veronica/adapters/control_plane_boundary.py)的双后端存储、CAS 并发控制、哈希链审计、租户状态联动（`suspended` 423 / `archived` 410）及健康/熔断观测底座；**不复用** Model Provider 的故障自动切换路由与直接记录删除。
- 蓝图 BP02 的定义、外部服务投影、绑定依据、绑定修订、运行配置与激活决策链由系统内部自动编排生成与校验；对管理员提供清晰的一次性登记、预检、审批、排空与停用工作流，不将内部对象复杂度直接转嫁为手工多表操作，同时不省略任何必要授权判定。

### 7.2 统一三级权限模型与两种部署体验

| 权限项 | 平台管理员 | 租户管理员 | 普通用户 |
| :--- | :---: | :---: | :---: |
| 全局出口策略（Egress Allowlist） | 管理 | 不允许 | 不允许 |
| 宿主机 / KMS 凭据登记 | 管理 | 不允许 | 不允许 |
| 租户逻辑凭据（`logical_secret_id`）分配 | 管理 | 仅使用已分配引用 | 不允许 |
| 租户连接登记、预检、审批、排空 | 按授权 | 仅在既有授权范围内 | 不允许 |
| 会话级选择 Sandbox | 按业务权限 | 按业务权限 | 仅本人获准的 `active` 连接 |

- **多租户 SaaS**：平台管理出口范围、凭据来源与租户分配；租户越界请求先走平台审批更新授权范围，再执行预检；高敏策略下禁止申请人自批。
- **单租户自托管（`single_tenant`）**：初始所有者可同时持有平台与租户管理员角色，通过统一配置向导完成出口登记、逻辑凭据绑定、预检与激活，并支持预置默认连接；**可合并操作界面与角色持有人，但各阶段授权事实、安全校验与审计记录绝不合并或省略**。

### 7.3 端到端安全、信任边界与侧边栏可扩展交互

1. **三层证据与信任边界**：
   - *Provider 自声明*仅用于发现、描述与诊断，**严禁据此扩大 Veronica 自有权限或推断隔离生效**（切断远端 `network_policy_ref` 反向影响自有研究工具的路径）；
   - *受控验证结果*用于兼容性与指定行为资格判定；
   - *受信控制边界证据*用于高风险授权、隔离、清理与计量判定。
   - 发送前明示第三方数据去向及敏感数据限制；外部返回的工具说明、输出、日志、文件与地址一律作为不可信输入处理。
2. **连接期外联安全契约与逻辑凭据红线**：
   - 目标须来自已批准的不可变修订；注册期与连接期均须执行地址校验，覆盖 DNS 解析、DNS 重绑定、IPv4/IPv6 与 IPv4-mapped IPv6 的回环/私有/链路本地/元数据地址、TLS 原始服务身份、禁止自动重定向与隐式环境代理；覆盖探测、执行、流式、下载与健康检查全路径。实现可选受控出口网关、经审查的可选网络适配器或零依赖安全连接器。
   - `logical_secret_id` 强绑定租户、目标服务身份、用途与允许认证方式，禁止跨目标复用；**严禁租户或用户侧输入 `env://`、`file://` 或任何宿主路径**。预检本身属于受治理外联，须先取得适用测试准入与独立 BP03 授权。每次实际调用均须重验当前细粒度 RBAC（`sandbox:provider:manage`、`sandbox:use`、`sandbox:exec`、`sandbox:files:write`、`sandbox:takeover`、`sandbox:cleanup`）与资源资格。
3. **意图驱动、可保活的侧边栏与能力中心协同**：
   - **能力中心统一入口（`/capabilities`）**：面向用户将技能、工具与集成（B08/MCP）、执行环境（Sandboxes）与已装配扩展插件（`StudioPlugin`）按四个独立领域分区呈现，并通过零密钥聚合目录实现“技能需求 ↔ 获准沙箱 Profile”实时缺口诊断与会话级选择（详见[能力中心与意图驱动侧边栏设计方案](CAPABILITY_HUB.zh-CN.md)）。
   - **下游受审扩展（`StudioPlugin`）**：升级[插件注册表](../apps/web/plugins/registry.ts)的 `WorkspaceInspectorPanel` 契约，支持 `placement`（一级主视图或溢出菜单）、`keepAlive`（切换面板保活实时渲染与连接）、基于任务意图/激活 Skill/实时事件与预览状态的 `match` 动态调度，以及只读实时上下文，承载内容创作实时渲染、业务画布或 App 开发控制壳，同时保持强制 RBAC 门禁。
   - **外部 Sandbox 实时预览与媒体直连**：浏览器侧直连实时流（`observation`/`takeover`）与开发热更新预览（`web_preview`，如 Flutter Web / Vite）独立实施允许来源白名单、短期受众限定 Ticket、即时 403 撤销与零 Veronica Cookie 透传；通过[隔离预览边界](../apps/web/components/workspace/IsolatedPreview.tsx)或独立隔离 Origin 网关 iframe 渲染，绝不在 Veronica 主域加载外部脚本；现有内置传输查看器下沉为按传输协议懒加载组件；第三方专属管理面板仅允许经受控外链（`noopener noreferrer`、零凭据透传、外部跳转警示）访问。

## 8. 最终收敛决策表（Decision Record）

| ID | 决策事项 | 最终决定 | 核心约束 |
| :--- | :--- | :--- | :--- |
| DR-01 | 核心架构 | 中立能力 Port + 四层身份模型 | 厂商对象与受保护引用不得泄漏至核心公共语义 |
| DR-02 | 传输适配 | 长期保留 `ShellEchoProviderV1Adapter` 与 `NeutralHttpSandboxAdapter` | 共用治理链路，无官方资格豁免，不扩张内置厂商适配器 |
| DR-03 | Legacy 定位 | `/composable/*` 永久限定本地兼容 | 禁止 HA 与生产可靠性资格 |
| DR-04 | 公开协议 | 仅中立 HTTP Profile 作为拟公开扩展目标 | r36 公开目标保持为零，须经 BP02 修订与 BP05 冻结 |
| DR-05 | 弱保证准入 | `single_dispatch_attempt` 可申请受限执行资格 | 须具备已证明的实际效果端 fencing、正式准入与租户显式授权 |
| DR-06 | 无 Fencing | 禁止受治理业务执行 | 单节点、租户授权与禁重试均不能替代端点 fencing |
| DR-07 | HA 资格 | `durable_dedup_exec + endpoint_fencing` 为必要条件 | 完整治理、恢复、清理与独立验证通过后方可授予 |
| DR-08 | 未知结果 | 持久记录 `outcome_unknown` 并冻结冲突操作 | 禁止自动重发、透明切换及绕过受治理对账改写事实 |
| DR-09 | 清理销毁 | 独立清理绑定、授权、准入、单次派发与对账 | 失败或未知持续隔离，禁止伪造不存在或盲目重发 |
| DR-10 | 阶段 2–3 存储 | PG 18 存治理元数据与受限内联结果 | 无共享字节存储时禁止跨副本本地文件依赖 |
| DR-11 | 超限输出 | 可截断文本采集期有界返回，显式声明完整性 | 不生成虚假引用，不自动重跑，完整结果需求派发前拒绝 |
| DR-12 | 阶段 4 存储 | `ProtectedBlobStorePort` + 可选 S3 兼容适配器 | 通过独立存储资格验证后逐项解锁大对象能力 |
| DR-13 | 权限管理 | 平台、租户、用户三级授权模型 | 出口范围与逻辑凭据共同匹配，连接期重验，禁租户输入宿主路径 |
| DR-14 | 单租户模式 | 允许角色合并与统一配置向导 | 授权事实、预检准入、安全校验与审计义务不合并、不省略 |
| DR-15 | 生产对接 | 优先零修改对接现有 Shell Echo Provider API v1 | 按实测能力与证据定开放范围，不预授生产资格 |

## 9. 分阶段实施、独立升级、迁移与验收

### 9.1 五阶段交付与退出条件

| 阶段 | 核心范围 | 退出与验收证据 | 回滚策略 |
| :--- | :--- | :--- | :--- |
| **阶段 0：契约差距闭合** | 完成 r27/r28 候选契约至 r36 对齐分析、Shell Echo Provider v1 逐项语义映射、四层模型与中立 Port 定义 | 交付机器可读语义差距表与责任归属矩阵，明确缺项关闭策略 | 纯文档与契约草案，零运行时影响 |
| **阶段 1：收敛现有执行链** | 单 Provider 下修复缺失 `exit_code` 默认 0 漏洞；切断远端 `network_policy_ref` 反向授权；消除 6 处 404 自动重建；剥离清理与普通 `exec` 耦合；解除执行器与守卫对旧工具名与固定路径的硬编码 | 畸形或缺失退出码响应被拒；既有绑定 404 转 `workspace_lost`；未知结果不重发；既有测试零回归 | 按模块局部开关回退 |
| **阶段 2：最小 HA 执行闭环** | 落地 SQLite + PG 18 共享元数据与本地不透明句柄（禁覆盖）；接入连接期外联安全与逻辑凭据；实现端点 fencing、有界内联输出、`outcome_unknown` 隔离与 BP04 清理对账 | 双副本共享 PG 18 通过并发首次分配、迟到请求被端点 fencing 拒绝、同名远端 ID 隔离、崩溃后清理对账、多副本无本地盘依赖验证 | 关闭新分配开关，保留对账与清理消费通道排空后回退 |
| **阶段 3：双真实独立实现验收** | 交付 `ShellEchoProviderV1Adapter`、`NeutralHttpSandboxAdapter`、离线一致性校验器（CTK）及独立维护的第二个最小执行服务（无槽位、无 Python、无 `/mnt/user-data`、具备端点 fencing） | 同一 Veronica 构建完成双实现最小算例、响应丢失对账、独立原地升级与回退、能力收缩拒绝与条件回收 | 管理员将试点连接设为 `draining -> disabled`，旧会话排空清理 |
| **阶段 4：逐项开放高级能力** | 落地 `ProtectedBlobStorePort` 与可选 S3 适配；依次开放原生流式 `files`、上传/制品、Python、`browser`（迁出容器内 CDP 驱动）、`web_preview`、观察/接管与录制；升级意图驱动保活侧边栏；按 BP02/BP05 推进公开目标治理 | 各高级能力独立通过权限、边界、跨副本恢复与浏览器安全验收；缺失能力在前后端一致隐藏并拒绝 | 按能力 Profile 与前端面板独立开关回退 |

### 9.2 独立升级与迁移回退

- **独立升级**：分开记录服务实现版本、协议版本与获准能力修订。兼容原地升级固定协议与行为修订，允许经核验的构建版本变化；实现、来源、配置或能力组合变化时重新核对原资格证据，禁止默默扩大权限。旧会话读回仅适用于身份与授权持续有效的兼容升级；无法保留工作区或操作账本时须先排空结清再切换新绑定。
- **迁移与回退**：现有环境变量映射为 `LegacyComposableAdapter` 旧连接以保持向后兼容；对历史无绑定会话仅在可验证旧目标与归属时补绑定，无法证明则冻结隔离。正式迁移采用 Expand-and-Contract 双读过渡，先影子比对选择结果（禁止双写或双执行）；回退时仅关闭新分配，保留对既有新绑定的对账与清理路径，待全部排空后方可退回单服务旧版本。

### 9.3 关键发布验收场景

须在受限测试环境对两个真实独立实现与双副本部署共同验证（故障注入用于验证异常处理，不能替代真实服务验证）：

- **隔离与越权**：零配置聊天正常；越权指定连接、伪造能力、过期授权、跨租户句柄、不可信 Provider 自报网络策略、未批准外联/DNS 重绑定/重定向及浏览器侧不可信授权地址均零副作用拒绝。
- **并发与 Fencing**：并发首次使用仅分配一次；副本 A 迟到请求在新副本 B 接管后被实际变更端点拒绝；两个 Provider 返回同名工作区、租约或录制 ID 互不覆盖、互不影响。
- **异常与恢复**：缺失 `exit_code` 不得判成功；命令已生效但响应丢失，重启后对账不重复执行；结果保存期已过保持未知不重发；模型更换调用 ID 无法绕过未决命令；大输出截断如实标记且不重跑、不落多副本本地盘；工具大结果跨副本可恢复或明确告知不可用。
- **生命周期、制品与清理**：切换默认值不影响旧会话；`draining` 阻断旧会话新命令；升级改变能力组合强制重核；删除意图落盘后进程崩溃，重启恢复清理义务且不盲目重发未知破坏性操作；执行租约失效时仅允许已批准的独立清理动作；文件 API 与终端并发修改同一文件按声明写入等级处理冲突；Provider 返回成功但制品资格不成立时仍不可交付。
