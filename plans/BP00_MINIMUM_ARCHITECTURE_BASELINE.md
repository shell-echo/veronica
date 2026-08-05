# BP00 项目权威与稳定内核基线

## 目标

建立 Veronica 自有的术语、事实所有权和稳定内核候选，为后继 Blueprint 切片提供唯一、可验收的架构起点。

## Scope

- 创建 Blueprint 阅读顺序、文档索引、架构基线和决策记录。
- 定义 Business Application、Veronica 与 Provider 的事实及控制权边界。
- 固定项目级命名规则，以及 ClientApplicationServicePrincipal、FactVersionRef、PlannedTargetRef、ExecutionIntent、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、CapabilityScopeRef、WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 等对象的最低定义；四类 CapabilityScopeRef 使用互斥谱系字段矩阵，既有事实版本与 expected-absent planned target 使用互斥信封，禁止无类型限定的 `Run` 或自由文本事实版本。
- 固定 Conversation、ConversationBranch、WorkspaceRevision、Artifact、TechnicalUsageEntry、SettlementEvidence 和 NoUsageAttestation 的权威类别与最低归属，不提前定义完整生命周期。
- 定义稳定内核纳入/排除标准、逻辑基础设施角色和技术选型 ADR 状态。
- 固定 Kernel v1 WitnessScenarioRevision 的高层输入、输出和阶段边界，不展开具体 AgentRuntime 或 Module 语义。

## Non-goals

- 不设计 Prompt 组装、ExecutionContextRevision、长期 Memory、RecoveryCheckpoint、多 Agent 协调或 Workspace 合并细节。
- 不设计 Provider、Module、Model、Tool、Skill 或 Sandbox 具体 Port。
- 不完成安全、可靠性、SLO、Evaluation 或 Extension Freeze 细节。
- 不创建或修改 Contract、Application、`modules/` 或任何实现。
- 不把 PostgreSQL、Temporal、Redis 或候选 Agent 框架直接确定为已准入依赖。

## 权威输入与就绪条件

- 根文档：`AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md`。
- 基线 Commit：`849e62e2b1fd4b380a6670d6b11f4291361b8551`。该 Commit 已将 PC01 标记为 `accepted`，并包含 BP00 就绪前的根文档、计划和索引；后继范围检查从该 Commit 开始，包含本次就绪记录。
- 当前计划、`plans/README.md` 和根文档必须位于同一个干净 HEAD；路径白名单和验证命令已经明确。进入实际 Blueprint 修改前仍需记录执行主体和开始时间。
- PC01 已完成，当前规则不再依赖仓库专用校验脚本；BP00 当前为 `ready`，但尚未开始 Blueprint 修改。
- PC00、BootstrapRevision candidate 和 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 仅为历史证据；其 validator、Manifest 与 ProjectControl Evidence 不作为当前派发条件。

## 阶段与成熟度

只产生 Blueprint Candidate 输入，不发布 Contract，不形成组件、集成、可靠性、安全、冻结或生产批准结论。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：仅 `blueprint/AGENTS.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/00_ARCHITECTURE_BASELINE.md`、`blueprint/docs/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`blueprint/docs/DECISIONS.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写交付 Commit、验证结果、审查结论、偏差和剩余风险。
- 其他根文档、任务计划、Contract、Application 和 `modules/` 全程只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将当前执行阶段基线到 `HEAD`、working、staged、untracked 的完整路径并集与本计划所有权白名单比较。
- 确认 `contract/`、`application/` 和 `modules/` 无变更。
- 检查正式术语、事实所有权、Business、Platform、Provider 边界和逻辑基础设施角色无冲突；所有跨切片中性引用使用 FactVersionRef，后继切片不能修改早期信封。
- 检查任何具体技术采用都进入 Decision 状态机，候选项未被提前写成既成事实。

## 证据

交付后记录精确 Commit、实际路径、验证命令与结果、独立架构审查结论、偏差和剩余风险。`accepted` 只关闭 BP00 仓库切片，不形成 Blueprint 冻结、Contract GateResult 或平台成熟度。

## 停止条件

- 基线 Commit、当前计划、根文档或路径白名单不明确。
- 计划要求的验证失败，或独立架构审查存在未关闭阻塞发现。
- 无法唯一解释正式术语或事实所有权。
- BusinessApplication 与 Veronica 对授权、TechnicalUsageEntry 或结算事实存在双重权威。
- 逻辑基础设施角色只能依赖某个候选产品私有对象成立。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若交付已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 后继执行、安全或可靠性设计可能暴露需要修订稳定事实边界的问题。
- 技术基础尚未完成版本、许可证、安全、供应链、升级和替代评估。
- 见证场景只有高层轮廓，必须由 BP05 聚合验证后才可进入 Contract。
