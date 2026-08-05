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

## 权威输入与就绪绑定

- 根文档：`AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md`。
- 本计划与 `plans/README.md` 必须存在于同一个干净、不可变的 BootstrapRevision candidate。
- BootstrapRevision candidate 由 root commit 或受限 `bootstrap_correction` Commit 形成；candidate 不记录自身 Commit SHA。`readiness_control` 只能精确绑定最新且无阻塞发现的 candidate，更早 candidate 保留为不可消费历史。
- `readiness_control` 必须对所选 BootstrapRevision candidate 运行确定性校验，绑定稳定文件 Manifest、校验器 Digest、ProjectControlValidationEvidence 和无阻塞发现的 ProjectControlIndependentReviewEvidence。
- ProjectControlOwnerAuthorization 必须记录仓库所有者、BP00 就绪范围、授权来源和时间。缺少任一证据、授权、Digest 或精确所选 BootstrapRevision candidate 时，本任务保持 `planned`，不得派发。
- `readiness_control` 同步更新本计划、`plans/README.md`、`STATUS.md` 与 PC00 完成记录后形成 ReadinessRevision；`dispatch_control` 再形成 DispatchRevision。任一 Revision 都不得记录自身 Commit SHA。

以下根文档 Digest 绑定所选 BootstrapRevision candidate `fd4cf121cd44b0a4ac0cfda7d2c05c90a2734666`：

| 文件 | SHA-256 |
|---|---|
| `AGENTS.md` | `185063eae9d821a5af03817fa12a695f62686d2136789b55e96ad30c8bef5e9d` |
| `README.md` | `1f9b38fb5f84a5e59436239a1e77cd5332d1bec7de17177c17267c641c9bf3b1` |
| `TERMINOLOGY.md` | `d65b719a0b26cdd11ac8245bcb6f60b972091483fe1436c4779b0f8279cf2405` |
| `ROADMAP.md` | `38bc58b51fc95704e193c2c8b27eb9af45e26c3ba4e04a72bb4dfdad67cbbf8e` |
| `STATUS.md` | `c8e151fd80823f5dbe32dea3ad079911eab57263f106ce1f192f4e303dee7ffd` |
| `REFERENCES.md` | `01fb330f0519eaf0dc7ef36c332100d10f98f0d9db146f1ff2e94a04251cbeab` |

### Readiness control 记录

| 记录 | 绑定 |
|---|---|
| 所选 BootstrapRevision candidate | Commit `fd4cf121cd44b0a4ac0cfda7d2c05c90a2734666`；tree `b290fc6427fc9736f22b67dd1453d505efecc7a9`；parent `65f60f4df05c1567ac31f6b909afd3fd64e1d45c`。更早 candidates `9aeafd9874c04b713125ad2a9edb8807a72b1923` 与 `65f60f4df05c1567ac31f6b909afd3fd64e1d45c` 保留为不可消费历史。 |
| ProjectControlValidationEvidence | `authority_domain=repository_project_control`；主体为所选 candidate；命令 `bash scripts/validate-project-control.sh revision fd4cf121cd44b0a4ac0cfda7d2c05c90a2734666`；记录时间 `2026-08-05T16:28:56+08:00`；exit `0`；validator SHA-256 `bd91a6e6bbccae613ed6b55f6812352ebdf51df4b978eb7e152c73ca15cbde82`；稳定文件 Manifest SHA-256 `fac66e22bdda691300931d0ab9ba7fd752cf2af35938082f0e5dd89fad973497`；输出 SHA-256 `97aec83db0372bd073a6a08d61c5eda0e535ff5abbb0ac113e0b767117c36368`。 |
| ProjectControlIndependentReviewEvidence | `authority_domain=repository_project_control`；审查者为独立只读 Codex 任务 `/root/governance_terms`；计划 `PC00`；主体为所选 candidate 及同一 Manifest；范围覆盖 PC00-01 至 PC00-10、Revision 终止性、自引用、路径、authority domain、成熟度和 Evidence；完成时间 `2026-08-05T16:31:13+08:00`；结论 `passed`，PC00 阻塞发现为空。延后的 Blueprint/Contract 问题不由本结论关闭。 |
| ProjectControlOwnerAuthorization | `authority_domain=repository_project_control`；主体为当前 Codex 任务中的仓库所有者；计划 `PC00` 与 `BP00`；上游为所选 candidate；范围仅限直接在 `main` 形成必要本地提交、完成 Repository ProjectControl bootstrap 并使 BP00 进入 `ready`；来源为用户消息“直接在main分支修改即可”、提交授权及本轮“可以”；授权日期 `2026-08-05`，消息级秒值未由会话界面暴露，记录时间 `2026-08-05T16:31:13+08:00`；不授权 push、PR、部署、生产写入或外部发布。 |
| ReadinessRevision | 本记录所在 Commit 以所选 candidate 为直接父提交并自然锚定 ReadinessRevision，不记录自身 SHA。BP00 状态为 `ready`；DispatchRevision 尚未形成，`delivery_write` 尚未开始。 |

### PC01 治理更正

仓库所有者随后决定移除自定义校验器并简化 Repository ProjectControl。该变更会修改 BP00 的治理输入，因此 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 自 PC01 计划提交形成后停止后继消费；BP00 退回 `planned`，且从未形成 DispatchRevision 或进入 `delivery_write`。PC01 完成后必须基于新的当前规则重新记录 BP00 就绪依据。

## 阶段与成熟度

只产生 Blueprint Candidate 输入，不发布 Contract，不形成组件、集成、可靠性、安全、冻结或生产批准结论。

## 所有权边界

- `readiness_control`：仅补齐本计划的 BootstrapRevision、根文档/计划/校验器 Digest、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence 和 ProjectControlOwnerAuthorization，将本计划及 `plans/README.md` 中 BP00 状态改为 `ready`，更新 `STATUS.md` 中 BP00 的就绪绑定字段，并填写 `plans/PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md` 的完成记录。
- `dispatch_control`：仅本计划的派发状态字段、`plans/README.md` 中 BP00 状态和 `STATUS.md` 中 BP00 当前状态字段。
- `delivery_write`：仅 `blueprint/AGENTS.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/00_ARCHITECTURE_BASELINE.md`、`blueprint/docs/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`blueprint/docs/DECISIONS.md`。
- `control_closeout`：形成 DeliveryRevision 后，仅可回写本计划的 ProjectControlGateBindingSetRevision、风险记录、`plans/README.md` 中 BP00 状态和 `STATUS.md` 中 BP00 当前状态字段。
- `exception_control`：仅可回写本计划的失效输入、停止条件、ProjectControlGateResult、诊断证据、恢复条件、CorrectionRevision 和状态，以及 `plans/README.md` 与 `STATUS.md` 中 BP00 对应状态。
- `rollback_write`：仅可在 CorrectionRevision 已将 BP00 标为 `blocked` 后，按 `delivery_write` 白名单反转 BP00 的精确变更并形成 RollbackRevision。
- 其他根文档、任务计划、Contract、Application 和 `modules/` 全程只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将当前执行阶段基线到 `HEAD`、working、staged、untracked 的完整路径并集与本计划所有权白名单比较。
- 确认 `contract/`、`application/` 和 `modules/` 无变更。
- 检查正式术语、事实所有权、Business、Platform、Provider 边界和逻辑基础设施角色无冲突；所有跨切片中性引用使用 FactVersionRef，后继切片不能修改早期信封。
- 检查任何具体技术采用都进入 Decision 状态机，候选项未被提前写成既成事实。

## 证据

`readiness_control`、`dispatch_control` 和 `delivery_write` 不得修改本节。形成 DeliveryRevision 后，由 `control_closeout` 将 ProjectControlSliceAcceptanceGate 的 ProjectControlGateDefinitionRevision、passed ProjectControlGateResult、有效 ProjectControlEvidenceBundle 与 ProjectControlEvidenceManifest 组成单成员 ProjectControlGateBindingSetRevision，绑定 DispatchRevision、DeliveryRevision、ProjectControlEvidenceSubjectRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、最终路径并集、偏差和剩余风险，才可在 AcceptanceRevision 中将状态写为 `accepted` 并允许后继切片消费；ProjectControlGateResult 非 passed、集合不穷尽、审查存在阻塞发现或缺少授权时进入 `exception_control`。

## 停止条件

- `readiness_control` 形成提交前，最新 BootstrapRevision candidate、ProjectControlValidationEvidence、无阻塞发现的 ProjectControlIndependentReviewEvidence 或 ProjectControlOwnerAuthorization 不存在或不匹配。
- `dispatch_control` 形成提交前，ReadinessRevision 不存在或不满足派发要求；`delivery_write` 或 `control_closeout` 开始前，DispatchRevision 不存在或不满足对应阶段要求。
- 任一阶段绑定的根文档、计划、Manifest 或校验器 Digest 不匹配。
- 无法唯一解释正式术语或事实所有权。
- BusinessApplication 与 Veronica 对授权、TechnicalUsageEntry 或结算事实存在双重权威。
- 逻辑基础设施角色只能依赖某个候选产品私有对象成立。
- 实际路径超出所有权白名单。

## Rollback

尚未进入 `delivery_write` 且未触发需要审计的异常时，可以撤销当前控制阶段的未提交修改。`delivery_write` 一旦产生修改并命中停止条件或输入失效，必须先形成 FailureSubjectRevision，再由 `exception_control` 形成 CorrectionRevision；之后才可由 `rollback_write` 在原 delivery 白名单内形成 RollbackRevision。已被下游消费的 AcceptanceRevision 必须由新的已索引回滚切片处理；任何路径都不得删除失败证据或重写共享历史。

## 剩余风险

- 后继执行、安全或可靠性设计可能暴露需要修订稳定事实边界的问题。
- 技术基础尚未完成版本、许可证、安全、供应链、升级和替代评估。
- 见证场景只有高层轮廓，必须由 BP05 聚合验证后才可进入 Contract。
