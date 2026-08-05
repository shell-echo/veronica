# BP01 Agent 执行、Context、Workspace 与多 Agent

## 目标

定义可审计、可恢复且框架中立的 Agent 执行语义，使单 Agent 与 role=root、role=child 的 AgentRun 共享同一平台事实模型。

## Scope

- 定义 WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 和 WorkOrderExecutionManifest 的关系与生命周期责任；消费 BP00 的 FactVersionRef，以 ExecutionStatusCauseRef、ExecutionStatusTransitionRequest、ExecutionStatusTransitionDecision 和 ExecutionStatusRevision 作为 WorkOrder、WorkflowRun 与 AgentRun 当前状态和终态的唯一权威链，并为三类主体分别固定初始化 planned identity、create-if-absent CAS、直接权威和原子创建字段矩阵。Decision 链首个结果才省略前序并取 sequence=1；先有 denied 时后续 applied 初始化绑定前序 Decision 并递增 sequence，但仍省略前序状态 Revision。CapabilityInvocation 必须绑定 ProviderResolutionDecision、OperationAuthorizationDecision 和精确 CapabilityPortProfileRef。
- 区分 AgentRunSpawnRequest、AgentRunSpawnDecision、AgentRunHandoffRequest、AgentRunHandoffDecision、Tool CapabilityInvocation 和 ConversationMessage；定义 role=root 与 role=child 的 AgentRun、PlatformEvent 谱系和结果回传。SpawnRequest 只携带 planned AgentRun identity 与 proposed grant 输入，不引用尚未形成的 AgentRunCapabilityGrant；成功 SpawnDecision 才原子产生 AgentRun、收缩后的 Grant 和初始状态链。创建 child 必须绑定父级 expected-current ExecutionStatusRevision、Workspace source cut、幂等和 CAS；Handoff 必须拒绝 self-handoff，v1 的 `child` 与 `successor` 两种模式都只允许 source 把责任交给自己的直接 child，并锁定 Manifest 允许模式、源/目标状态、授权与资源收缩以及排他责任转移；祖先、sibling、无关后代和跨分支目标全部拒绝。
- 定义 WorkOrderCapabilityGrant 到 AgentRunCapabilityGrant 的收缩，以及 BudgetEnvelopeRevision、BudgetLedgerSourceRef 与追加式 BudgetLedgerEntry 对树预算预留、消耗、归还、调整、超限、并发和深度的约束；按 entry kind 固定 Spawn、Handoff、AgentStep、CapabilityInvocation、Outcome、恢复或控制来源、最终授权、幂等与释放因果矩阵。
- 定义 ExecutionOriginRef、可类型化绑定精确 ArtifactRevision 或 ModelInvocationOutputSnapshot 的 ExecutionResultRef、AgentRunSubtreeControlCommand、子树暂停、继续、取消、失败传播和孤儿回收；模型 CapabilityInvocation 的结果只通过 Output Snapshot 路径消费。命令绑定显式 ControlAuthority、OperationAuthorizationDecision、同 Tenant 与 WorkOrder 谱系、祖先/后代约束、期望当前 ExecutionStatusRevision 和 command sequence，并明确其与 WorkOrderControlCommand、SystemSafetyInterventionDecision 的优先级；命令只请求转换，不能直接改变状态。
- 定义 Prompt 组装、ExecutionContextSourceRef、ExecutionContextRevision、ConversationHistoryRevision、可选长期 Memory、AgentStep、AgentPlanObservationRef、可选 AgentExecutionPlanRevision、AgentPlanTransitionRequest、AgentPlanTransitionDecision、AgentStepPlanBinding 与 RecoveryCheckpoint 的 Veronica 和 AgentRuntime 权威边界。ExecutionContextRevision 绑定 owning WorkOrder/WorkflowRun/AgentRun/AgentStep、CapabilityScopeRef、Workspace source cut 与可选同谱系 Conversation history。initialize Request 使用 expected-absent 并提出 generation=1；replan Request 才绑定唯一当前旧计划与 expected-current generation。Transition Decision 始终沿全局前序链和单调 sequence 追加，因此先前 initialize 被拒绝时，后续首个成功计划可以具有大于 1 的 transition sequence，不能把计划 generation 与 Decision sequence 混为一谈。
- 定义实际模型可见输入和精确 ToolOfferingSnapshot 集合的 ModelInvocationSnapshot 或 ModelInputAttestation、请求模态、派发 ContentPart、CapabilityPortProfileRef 与选择理由；Provider 完整响应或已观测部分流先形成 ModelInvocationOutputSnapshot，绑定精确 Attempt、响应/流 Digest、实际输出 ContentPart/ArtifactRevision、complete/partial 状态和条件性结束原因。CapabilityInvocationOutcome 按结果矩阵消费：succeeded 必须引用 complete Snapshot，failed/cancelled 只有观测到部分输出时才引用 partial Snapshot，未观测输出或 unknown 不伪造可消费结果；敏感内容处理不能省略非敏感身份与 Digest。
- 定义 child AgentRun 的 WorkspaceRevision source cut、只读共享、隔离 WorkspaceFork、WorkspaceMergeRequest/Decision、OperationAuthorizationDecision、精确 WorkspaceMergePolicy、冲突和 CAS；Actor、CapabilityScopeRef、源 Fork/Workspace 与目标 Workspace 必须属于同一 ClientApplication/Tenant 谱系，跨 Workspace 仅在 Policy 显式允许时成立，跨 ClientApplication 或 Tenant 始终拒绝。只有成功 Decision 能原子产生目标 Workspace 的新 WorkspaceRevision。只定义 Workspace 与 AgentRun 产生的 ArtifactRevision 来源和 ArtifactPromotionRequest，不定义 Artifact 核心状态机。
- 作为 RecoveryCheckpoint、RecoveryResumeRequest 与 RecoveryResumeDecision 谱系约束的唯一 Blueprint owner，定义 Checkpoint 对 owning AgentRun 及其 WorkOrder 与 WorkflowRun、三类主体当前 ExecutionStatusRevision、单调 sequence、ExecutionContextRevision、条件性 ConversationHistoryRevision、命令、当前 AgentExecutionPlanRevision generation、AgentPlanTransitionDecision sequence、AgentStepPlanBinding 与副作用水位、WorkspaceFork 及其物化 head WorkspaceRevision、ProviderBindingRevision 和 ProviderCheckpointRef 的绑定；captured Checkpoint 的 capture Lease/Fencing 与 Ref 状态来源一致，resume_anchor 保留原始状态来源 Ref 并另绑恢复后执行 Lease/Fencing。非会话或 Context 未消费 History 时必须省略 History，无计划 AgentRun 明确省略全部计划字段。RecoveryResumeRequest 绑定 actor、最终授权上下文、expected-current 主体状态/Checkpoint sequence、副作用水位、目标 Binding、新 Lease/Token、幂等和 CAS；RecoveryResumeDecision 以唯一 resume sequence 形成同一 Checkpoint 的唯一成功后继，并与 AgentRun 的 ExecutionStatusTransitionDecision 及更高 sequence 的 resume_anchor RecoveryCheckpoint 原子提交，使 Runtime 继续前再次崩溃时仍有唯一合法恢复点。目标 Binding 必须与 Checkpoint 一致，或消费 BP04 唯一定义的、按 ProviderStateMigrationProfileRevision 执行后形成的唯一、最新、已对账且 `succeeded` 的 ProviderStateMigrationResult；BP01 只定义该类型化消费挂点，不重复定义迁移生命周期。Record 本身不改变状态，旧 Token 只能禁止恢复后的写入，不能单独使 Checkpoint 内容失效。
- 定义 AgentRunHandoffDecision 的 `child` 与 `successor` 模式及状态转换；RuntimeCoordinationConformanceProfile 只声明实现支持范围。

## Non-goals

- 不定义具体 Runtime 框架、Prompt 模板、Agent Loop 算法或长期 Memory 实现。
- 不定义 Module Package 安装、模型厂商 Schema、Sandbox 后端或互操作协议。
- 不创建 Contract、Application 或模块实现。

## 权威输入与就绪绑定

- 必须消费已 `accepted` 且可消费的 BP00 AcceptanceRevision、BlueprintRevision Digest、Architecture Decision Record Digest 和本计划所在的干净 DispatchRevision。
- BP00 AcceptanceRevision 与 Digest：`PENDING_BP00_ACCEPTANCE`。存在占位符时保持 `planned`。

## 阶段与成熟度

只产生 Agent 执行 Blueprint Candidate，不形成 AgentRuntimePort ProviderConformanceGate、可恢复实现或多 Agent 产品能力声明。

## 所有权边界

- `readiness_control`：仅补齐本计划的上游 AcceptanceRevision 与 Digest、将本计划及 `plans/README.md` 中 BP01 状态改为 `ready`，并更新 `STATUS.md` 中 BP01 当前状态字段。
- `dispatch_control`：仅本计划的派发状态字段、`plans/README.md` 中 BP01 状态和 `STATUS.md` 中 BP01 当前状态字段。
- `delivery_write`：`blueprint/docs/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/DECISIONS.md`。
- `control_closeout`：形成 DeliveryRevision 后，仅回写本计划 ProjectControlGateBindingSetRevision、风险记录、`plans/README.md` 中 BP01 状态和 `STATUS.md` 中 BP01 当前状态字段。
- `exception_control`：仅可回写本计划的失效输入、停止条件、ProjectControlGateResult、诊断证据、恢复条件、CorrectionRevision 和状态，以及 `plans/README.md` 与 `STATUS.md` 中 BP01 对应状态。
- `rollback_write`：仅可在 CorrectionRevision 已将 BP01 标为 `blocked` 后，按 `delivery_write` 白名单反转 BP01 的精确变更并形成 RollbackRevision。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 检查 WorkOrder、WorkflowRun 与 AgentRun 的每个状态与控制操作只由 ExecutionStatusTransitionDecision 产生唯一后继 ExecutionStatusRevision；初始化 Fixture 分别证明 planned identity、expected-absent、create-if-absent CAS、WorkOrderAdmissionDecision/OperationAuthorizationDecision/AgentRunSpawnDecision 权威和原子创建字段矩阵。Decision 链首个结果省略前序并取 sequence=1；先有 denied 时后续 applied 初始化绑定前序 Decision、递增 sequence 且仍省略前序状态 Revision。重复成功初始化必须拒绝。AgentRuntimeStatusObservation 只能成为类型化原因输入，Runtime 私有 Graph、Thread、Session 不进入平台事实或覆盖终态。
- 检查 AgentRunSpawnRequest、AgentRunSpawnDecision、AgentRunHandoffRequest、AgentRunHandoffDecision、Tool CapabilityInvocation、授权收缩、树预算、Conversation 与执行来源、Workspace 并发、RecoveryCheckpoint、RecoveryResumeRequest、RecoveryResumeDecision 与副作用水位具有可执行的不变量和失败结果；Conversation、ConversationBranch、ConversationTurn、ConversationMessage、ExecutionOriginRef、ExecutionResultRef 与 ConversationHistoryRevision 全部绑定同一 ClientApplication/Tenant 谱系，跨谱系历史不能进入 ExecutionContextRevision 或 RecoveryCheckpoint；ExecutionContextRevision 不能跨 WorkOrder/AgentRun/AgentStep、CapabilityScopeRef 或 Workspace source cut 复用。SpawnRequest 不引用未来 Grant，成功 SpawnDecision 原子产生 AgentRunCapabilityGrant；Handoff Fixture 拒绝 self-handoff、非法跨分支和双重排他责任；Workspace 合并拒绝跨谱系和未经 Policy 明示的跨 Workspace 输入。
- 检查 AgentExecutionPlanRevision 可选且框架中立；initialize Request 省略旧计划并以 expected-absent CAS 提出 generation=1，replan Request 才绑定同一 owning AgentRun 的唯一当前计划、expected-current generation，并提出新 generation=旧值+1。AgentPlanTransitionDecision 的首个结果才省略前序并取 sequence=1；所有 denied/applied 结果共享全局前序链，因而先有 denied 时首个 applied initialize 必须绑定前序且 sequence 大于 1。相同 expected-current 只能有一个成功后继。AgentStepPlanBinding 在步骤开始前锁定唯一当前计划节点、generation 与 transition 水位，无计划步骤明确省略。扩大 WorkOrderExecutionManifest、当前 ExecutionGrantStatusSnapshot、Capability Grant、ExecutionPolicyBindingSetRevision 或 BudgetEnvelopeRevision 的计划变化必须暂停当前 WorkOrder，并由带 WorkOrderContinuationRef 的新 WorkOrderAdmissionRequest 创建后继 WorkOrder 与 WorkOrderExecutionManifest，不能原地扩权。
- 检查 RecoveryCheckpoint 的 ConversationHistoryRevision 与 ExecutionContextRevision 使用一致并具有会话/非会话条件字段矩阵，保存当前计划 generation、AgentPlanTransitionDecision sequence 和 AgentStepPlanBinding 水位。captured 分支验证 ProviderCheckpointRef 的 producer、AgentRun、capture OperationAuthorizationDecision、ProviderBindingRevision、状态来源 ProviderLease/Fencing generation 与 CapabilityScopeRef 完全一致；resume_anchor 分支验证 Ref 精确来自被消费 Checkpoint 或唯一成功 MigrationResult、保留原始状态来源 Lease/Fencing，并另绑新 resume execution Lease/Fencing。RecoveryResumeRequest/Decision 绑定 actor、最终授权、expected-current 三类状态、Checkpoint sequence、新 Lease/Token、幂等、前序、resume sequence 与 CAS；同一水位只有一个 resumed 后继，并与 ExecutionStatusTransitionDecision 及 sequence+1 的 resume_anchor RecoveryCheckpoint 原子提交。故障 Fixture 必须覆盖 resumed 提交后、Runtime 继续前再次崩溃，并从该 Anchor 恢复；来源错配、计划链不连续、旧 Checkpoint、未决副作用或并发恢复必须拒绝。
- 检查 AgentRunSubtreeControlCommand 绑定显式 ControlAuthority、OperationAuthorizationDecision、来源、目标、传播范围、同 Tenant/WorkOrder 谱系、祖先/后代约束、幂等身份、期望当前 ExecutionStatusRevision 和 CAS/command sequence；跨 Tenant、跨 WorkOrder、child 控制祖先或兄弟必须拒绝，且不能恢复已被 WorkOrderControlCommand 暂停或取消的子树，也不能扩大 SystemSafetyInterventionDecision 的缩减结果；命令只通过 ExecutionStatusTransitionDecision 生效。
- 检查 ExecutionResultRef 的 `result_kind` 与 FactVersionRef 目标类别一致：Artifact 输出绑定精确 ArtifactRevision；模型 succeeded Outcome 绑定精确 complete ModelInvocationOutputSnapshot，failed/cancelled 只有观测到部分输出时才绑定 partial Snapshot，未观测输出或 unknown 省略结果引用；BP01 只产生 ArtifactPromotionRequest，不定义扫描、交付资格或交付状态转换。
- 检查 ModelInvocationSnapshot 与 ModelInputAttestation 都能证明 AgentStep、模型角色、ExecutionContextRevision、请求输入/输出模态、实际派发 ContentPart、模型可见的精确 ToolOfferingSnapshot 集合及其 Schema Digest、模型选择、Provider 解析、选择理由和与 CapabilityInvocation 一致的 CapabilityPortProfileRef；ModelInvocationOutputSnapshot 绑定实际 InvocationAttempt、Provider response/stream Digest、有序输出 ContentPart、精确 ArtifactRevision、实际 media types、条件性 finish reason 和 complete/partial 状态，模型 CapabilityInvocationOutcome 只能按上述结果矩阵通过 ExecutionResultRef 引用该精确 Output Snapshot，不建立绕过 Snapshot 的 ContentPart/Artifact 结果路径，也不为派发前失败、无响应失败或无输出取消伪造 Snapshot。Attestation 路径只省略受策略保护的敏感输入内容，不省略身份与 Digest，也不默认扩大 RuntimeRecording 范围。
- 确认 Contract、Application、`modules/` 和未列明 Blueprint 文件无变更。

## 证据

形成 DeliveryRevision 后，由 `control_closeout` 将 ProjectControlSliceAcceptanceGate 的 ProjectControlGateDefinitionRevision、passed ProjectControlGateResult、有效 ProjectControlEvidenceBundle 与 ProjectControlEvidenceManifest 组成单成员 ProjectControlGateBindingSetRevision，绑定 DispatchRevision、DeliveryRevision、ProjectControlEvidenceSubjectRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、状态与控制矩阵、Workspace 并发矩阵、偏差与剩余风险，才可在 AcceptanceRevision 中写入 `accepted` 并允许后继切片消费；ProjectControlGateResult 非 passed、集合不穷尽、审查存在阻塞发现或缺少授权时进入 `exception_control`。

## 停止条件

- BP00 未验收或绑定漂移。
- Veronica 与 AgentRuntime 对 AgentRun 树、终态、ExecutionContextRevision、RecoveryCheckpoint 或副作用水位存在双重权威。
- WorkOrder、WorkflowRun 或 AgentRun 缺少唯一最新 ExecutionStatusRevision，初始化 planned identity/expected-absent/Decision 全局前序链/直接权威/原子创建矩阵无法构造，SpawnRequest 必须引用未来 AgentRunCapabilityGrant，或 Runtime Observation、控制命令、Spawn/Handoff 能绕过 ExecutionStatusTransitionDecision 直接改变状态。
- Workspace 并发只能依赖无记录的共享写入或最后写入覆盖。
- Workspace 合并可以绕过 WorkspaceMergeRequest、最终授权、精确 WorkspaceMergePolicy、幂等或 CAS，允许跨 ClientApplication/Tenant 谱系，或跨 Workspace 不需要 Policy 明示。
- Conversation、ConversationHistoryRevision、ExecutionOriginRef 或 ExecutionResultRef 可以跨 ClientApplication/Tenant 谱系进入执行上下文、结果回写或恢复。
- 子树控制无法与 WorkOrderControlCommand 或 SystemSafetyInterventionDecision 形成唯一优先级和状态转换。
- Runtime 声明计划后仍可原地覆盖或删除计划历史，或可借重规划扩大授权、能力、数据范围、预算或副作用边界。
- 首个计划无法以 expected-absent CAS 建立，非会话任务必须伪造 ConversationHistoryRevision，ExecutionContextRevision 可跨执行主体或 source cut 误挂，或 Handoff 允许 self-handoff、非法拓扑与双重排他责任。
- 恢复只能通过旧 FencingToken 写入，或无法在保留 RecoveryCheckpoint 审计身份的同时绑定新 ProviderLease。
- RecoveryResumeRequest/Decision 缺少 actor、最终授权、expected-current 主体状态/Checkpoint sequence、幂等、前序、resume sequence 或 CAS，可以并发消费同一 Checkpoint，或可把来源 AgentRun/MigrationDecision、ProviderLease、Fencing generation、CapabilityScopeRef 错配的 ProviderCheckpointRef 绑定到不兼容 ProviderBindingRevision。
- BudgetLedgerEntry 缺少封闭 BudgetLedgerSourceRef、最终授权、按 kind 的因果矩阵或确定幂等键，释放可以超过原贡献或跨 WorkOrder。
- AgentRunSubtreeControlCommand 无法拒绝跨 Tenant、跨 WorkOrder、非祖先控制或并发状态漂移。
- `DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 的外部副作用无法经对账形成权威收敛后继，只能依赖重新派发。
- 实际路径超出所有权白名单。

## Rollback

尚未进入 `delivery_write` 且未触发需要审计的异常时，可以撤销当前控制阶段的未提交修改。`delivery_write` 一旦产生修改并命中停止条件或输入失效，必须先形成 FailureSubjectRevision，再由 `exception_control` 形成 CorrectionRevision；之后才可由 `rollback_write` 在原 delivery 白名单内形成 RollbackRevision。已被下游消费的 AcceptanceRevision 必须由新的已索引回滚切片处理；不得修改已验收 BP00 内容、删除失败证据或重写共享历史。

## 剩余风险

- 具体框架可能无法导出足够的 ModelInvocationSnapshot、ModelInputAttestation 或 ProviderCheckpointRef。
- 长期 Memory 的一致性和删除能力可能需要保持实验性模块边界。
- Workspace 合并策略需要在 Contract Fixture 和真实文件后端中继续验证。
