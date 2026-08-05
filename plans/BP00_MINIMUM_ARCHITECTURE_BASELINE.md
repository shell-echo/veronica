# BP00 项目权威与稳定内核基线

## 状态

`ready`。PC01 与 PC02 均为 `accepted`，本计划已精确绑定 PC02 closeout Git Commit `e707ebc3177427dcee4c6b11b9a681eff0ca802e`，输入、范围和验证命令可执行；Blueprint 尚未开始，只有用户明确派发后才能进入 `in_progress`。

## 目标

建立 Veronica 自有的术语、事实所有权和稳定内核候选，为后继 Blueprint 切片提供唯一、可验收的架构起点。

## Scope

- 创建 Blueprint 阅读顺序、文档索引、架构基线和决策记录。
- 定义 Business Application、Veronica 与 Provider 的事实及控制权边界。
- 固定项目级命名规则，以及 ClientApplicationServicePrincipal、FactVersionRef、PlannedTargetRef、ExecutionIntent、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、CapabilityScopeRef、WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 等对象的最低定义；四类 CapabilityScopeRef 使用互斥谱系字段矩阵，既有事实版本与 expected-absent planned target 使用互斥信封，禁止无类型限定的 `Run` 或自由文本事实版本。
- 固定 Conversation、ConversationBranch、WorkspaceRevision、Artifact、TechnicalUsageEntry、SettlementEvidence 和 NoUsageAttestation 的权威类别与最低归属，不提前定义完整生命周期。
- 定义稳定内核纳入/排除标准、逻辑基础设施角色和技术选型 ADR 状态。
- 为核心事实形成可验证的逻辑上下文与权威矩阵：每个逻辑上下文列出唯一权威写入者、允许的读模型/投影、原子事务成员和禁止跨越的写边界；跨上下文关系必须选择并说明同步事务、追加式事件、Outbox/Inbox、Saga/补偿或显式对账等一致性模型及失败收敛方式。Blueprint 可以采用最适合 Veronica 的名称，不强制使用 DDD Bounded Context 或 Aggregate Root。
- 区分 Authoritative State、Audit、Recording 与 Telemetry：分别固定其权威性、写入来源、可变/追加规则、可重建性、保留/删除边界和消费限制，明确 Audit、Recording、Telemetry 均不得反向覆盖 Authoritative State。
- 将候选能力按 Kernel Core、Platform Governance 与 Post-freeze 三类归属：Kernel Core 只包含跨场景执行必需的稳定语义，Platform Governance 包含准入、策略、证据和生命周期治理，Post-freeze 保留尚无冻结必要性或真实差异证据的场景/产品能力；分类不能替代 BP02 的精确 Port/Profile 分类和后续正式冻结决定。
- 审计 `ROADMAP.md` 与 `TERMINOLOGY.md` 的现有内容，将项目级阶段、职责、规范命名和最低防冲突边界与应由 Blueprint/Contract 拥有的事实所有权、字段矩阵、状态转换和并发语义分开；根文档不得成为 Contract authority。
- 固定 Kernel v1 WitnessScenarioRevision 的高层输入、输出和阶段边界，不展开具体 AgentRuntime 或 Module 语义。

## Non-goals

- 不设计 Prompt 组装、ExecutionContextRevision、长期 Memory、RecoveryCheckpoint、多 Agent 协调或 Workspace 合并细节。
- 不设计 Provider、Module、Model、Tool、Skill 或 Sandbox 具体 Port。
- 不完成安全、可靠性、SLO、Evaluation 或 Extension Freeze 细节。
- 不创建或修改 Contract、Application、`modules/` 或任何实现。
- 不把 PostgreSQL、Temporal、Redis 或候选 Agent 框架直接确定为已准入依赖。
- 不要求采用 DDD Bounded Context、Aggregate Root 或其他特定建模流派的术语；只要求权威、写入、事务和一致性边界可验证。
- 不把计划中的逻辑上下文划分、Kernel 分类或根文档审计结论写成已接受 Blueprint 事实。

## 权威输入与就绪条件

- 根文档：`AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md`。
- PC01 已完成且保持 `accepted`；当前规则不依赖仓库专用校验脚本。
- PC02 已经普通独立审查确认无阻塞并标记为 `accepted`。Repository ProjectControl 基线 Git Commit：`e707ebc3177427dcee4c6b11b9a681eff0ca802e`；该 Commit 是本 readiness 记录的精确父基线，只锚定仓库计划治理，不形成 Blueprint 或 Contract authority。
- BP00 是首个 Blueprint 切片，不消费此前不存在的 BlueprintRevision。其交付必须首次形成精确 BlueprintRevision identity + canonical Digest，并为实际作出的架构决定形成精确 ADR Decision Revision + canonical Digest；Git Commit 只锚定仓库交付，不替代两类架构身份。
- 当前计划、`plans/README.md` 和根文档在 PC02 closeout 父基线 `e707ebc3177427dcee4c6b11b9a681eff0ca802e` 上一致；本独立 readiness 记录重新确认路径白名单和验证命令。进入实际 Blueprint 修改前仍需由用户明确派发，并记录执行主体、开始时间及未漂移的 readiness 基线。
- PC00、BootstrapRevision candidate 和 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 仅为历史证据；其 validator、Manifest 与 ProjectControl Evidence 不作为当前派发条件。

## 阶段与成熟度

只产生 Blueprint Candidate 输入，不发布 Contract，不形成组件、集成、可靠性、安全、冻结或生产批准结论。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：仅 `blueprint/AGENTS.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/00_ARCHITECTURE_BASELINE.md`、`blueprint/docs/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`blueprint/docs/DECISIONS.md`。
- 根文档同步：仅在 Blueprint 已形成对应权威内容后，允许同步修改 `ROADMAP.md` 与 `TERMINOLOGY.md`，删除或降级其越界的 Blueprint/Contract 规范语义并保留项目级阶段、职责、规范命名和最低防冲突边界；不得用根文档反向补充 Blueprint 或 Contract。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- `AGENTS.md`、`README.md`、`REFERENCES.md`、其他任务计划、Contract、Application 和 `modules/` 全程只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将当前执行阶段基线到 `HEAD`、working、staged、untracked 的完整路径并集与本计划所有权白名单比较。
- 确认 `contract/`、`application/` 和 `modules/` 无变更。
- 检查正式术语、事实所有权、Business、Platform、Provider 边界和逻辑基础设施角色无冲突；所有跨切片中性引用使用 FactVersionRef，后继切片不能修改早期信封。
- 检查每个核心事实都唯一映射到逻辑上下文、权威写入者、事务边界和跨边界一致性/对账模型；同一事实不能由两个上下文独立提交当前状态，跨边界失败不能依靠最后写入覆盖。
- 检查 Authoritative State、Audit、Recording、Telemetry 四层具有明确的写入来源、可重建性、保留/删除与消费矩阵，后三者不能充当状态转换权威。
- 检查 Kernel Core、Platform Governance、Post-freeze 分类覆盖候选能力且互不混淆；分类标准可验证，但不伪造 BP02 的精确 Port/Profile 分类或 KernelFreezeDecision。
- 对 `ROADMAP.md` 与 `TERMINOLOGY.md` 逐节形成权威审计：项目级阶段/职责/命名可保留，事实所有权、字段矩阵、状态转换、CAS 和并发语义必须追溯到精确 BlueprintRevision 和适用 ADR；根文档无权威的详细陈述必须删除、降级为候选问题或明确转交 Blueprint，不得直接成为 Contract 输入。
- 检查 OperationActorRef 的每个 actor kind 都有唯一身份来源、作用域谱系、管理权边界和允许写入的逻辑上下文；平台服务身份不能因 actor 类型本身自动扩权。
- 检查任何具体技术采用都进入 Decision 状态机，候选项未被提前写成既成事实。

## 证据

交付后分别记录精确 Git 交付 Commit、首次 BlueprintRevision identity + canonical Digest、适用 ADR Decision Revision + canonical Digest、实际路径、验证命令与结果、独立架构审查结论、偏差和剩余风险。`accepted` 只关闭 BP00 仓库切片并提供 Blueprint Candidate 输入，不形成 Blueprint 冻结、Contract GateResult 或平台成熟度。

## 停止条件

- PC02 未 `accepted`、PC02 closeout Git Commit 未精确绑定、当前计划、根文档或路径白名单不明确。
- 计划要求的验证失败，或独立架构审查存在未关闭阻塞发现。
- 无法唯一解释正式术语或事实所有权。
- BusinessApplication 与 Veronica 对授权、TechnicalUsageEntry 或结算事实存在双重权威。
- 逻辑基础设施角色只能依赖某个候选产品私有对象成立。
- 任一核心事实无法唯一归属逻辑上下文和权威写入者，原子事务成员不明，或跨边界一致性只能依赖无记录共享写入、分布式事务假设或最后写入覆盖。
- Authoritative State、Audit、Recording 与 Telemetry 无法区分，或后三者可以覆盖当前状态。
- 根 `ROADMAP.md`、`TERMINOLOGY.md` 或本计划必须直接定义 Contract 字段/状态机才能弥补 Blueprint authority 缺口。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若交付已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 后继执行、安全或可靠性设计可能暴露需要修订稳定事实边界的问题。
- 技术基础尚未完成版本、许可证、安全、供应链、升级和替代评估。
- 见证场景只有高层轮廓，必须由 BP05 聚合验证后才可进入 Contract。
