# BP01 Agent 执行、Context、Workspace 与多 Agent

## 状态

`planned`。BP00 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

定义可审计、可恢复且框架中立的 Agent 执行语义，使单 Agent 与 role=root、role=child 的 AgentRun 共享同一平台事实模型。

## Scope

- 定义 WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 和 WorkOrderExecutionManifest 的关系与生命周期责任；消费 BP00 的 FactVersionRef，以 ExecutionStatusCauseRef、ExecutionStatusTransitionRequest、ExecutionStatusTransitionDecision 和 ExecutionStatusRevision 作为 WorkOrder、WorkflowRun 与 AgentRun 当前状态和终态的唯一权威链，并为三类主体分别固定初始化 planned identity、create-if-absent CAS、直接权威和原子创建字段矩阵。`applied` 必须执行 state-update compare-and-write CAS，比较 expected-absent/current 状态并原子写入新 ExecutionStatusRevision/current slot；`denied` 绝不执行该写入 CAS 或写入新状态。Blueprint 必须通过 ADR 和并发 Fixture 分别决定 denied 形成拒绝结论时是否必须或允许执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence；计划不预判 shared sequence 正确或错误。CapabilityInvocation 必须绑定 ProviderResolutionDecision、OperationAuthorizationDecision 和精确 CapabilityPortProfileRef。
- 定义活跃 WorkOrder 的澄清与追加输入协议。Blueprint 必须明确请求与回复关联、输入来源和权限、接受/拒绝结果、幂等身份、并发排序与冲突、对执行 Context/Plan/状态的可见边界、原任务何时恢复、何时必须创建带 WorkOrderContinuationRef 的后继 WorkOrder，以及暂停、完成、失败、取消等终态或准终态收到输入时的确定处理；追加输入不得原地扩大既有 ExecutionGrant、Capability Grant、Budget、数据或副作用边界。
- 区分 AgentRunSpawnRequest、AgentRunSpawnDecision、AgentRunHandoffRequest、AgentRunHandoffDecision、Tool CapabilityInvocation 和 ConversationMessage；定义 role=root 与 role=child 的 AgentRun、PlatformEvent 谱系和结果回传。SpawnRequest 只携带 planned AgentRun identity 与 proposed grant 输入，不引用尚未形成的 AgentRunCapabilityGrant；成功 SpawnDecision 才原子产生 AgentRun、收缩后的 Grant 和初始状态链。创建 child 必须绑定父级 expected-current ExecutionStatusRevision、Workspace source cut、幂等和 CAS；Handoff 必须拒绝 self-handoff，v1 的 `child` 与 `successor` 两种模式都只允许 source 把责任交给自己的直接 child，并锁定 Manifest 允许模式、源/目标状态、授权与资源收缩以及排他责任转移；祖先、sibling、无关后代和跨分支目标全部拒绝。
- 定义 WorkOrderCapabilityGrant 到 AgentRunCapabilityGrant 的收缩，以及 BudgetEnvelopeRevision、BudgetLedgerSourceRef 与追加式 BudgetLedgerEntry 对树预算预留、消耗、归还、调整、超限、并发和深度的约束；按 entry kind 固定 Spawn、Handoff、AgentStep、CapabilityInvocation、Outcome、恢复或控制来源、最终授权、幂等与释放因果矩阵。
- 定义 ExecutionOriginRef、可类型化绑定精确 ArtifactRevision 或 ModelInvocationOutputSnapshot 的 ExecutionResultRef、AgentRunSubtreeControlCommand、子树暂停、继续、取消、失败传播和孤儿回收；模型 CapabilityInvocation 的结果只通过 Output Snapshot 路径消费。Blueprint 必须区分绑定 expected-current ExecutionStatusRevision 的精确状态操作，与只允许权限/可执行性单调收缩的 reduction-only 取消意图：前者在状态漂移后拒绝或重新授权，后者不得因漂移失效后转为扩权操作，并必须定义重复提交、并发排序、传播、确认和对账规则。两类请求都绑定显式 ControlAuthority、OperationAuthorizationDecision 或适用安全权威、同 Tenant 与 WorkOrder 谱系、幂等身份，并明确其与 WorkOrderControlCommand、SystemSafetyInterventionDecision 的优先级；命令或意图只请求转换，不能直接改变状态。
- 定义 Prompt 组装、ExecutionContextSourceRef、ExecutionContextRevision、ConversationHistoryRevision、可选长期 Memory、AgentStep、AgentPlanObservationRef、可选 AgentExecutionPlanRevision、AgentPlanTransitionRequest、AgentPlanTransitionDecision、AgentStepPlanBinding 与 RecoveryCheckpoint 的 Veronica 和 AgentRuntime 权威边界。ExecutionContextRevision 绑定 owning WorkOrder/WorkflowRun/AgentRun/AgentStep、CapabilityScopeRef、Workspace source cut 与可选同谱系 Conversation history。applied initialize/replan 执行 state-update compare-and-write CAS：initialize 比较 expected-absent 并写入 generation=1 的 PlanRevision/current-plan slot，replan 比较唯一 current generation 并写入后继 PlanRevision/current slot；denied 不执行该写入 CAS 或写入 PlanRevision/generation/current slot。Blueprint ADR 必须分别决定 denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，并用并发 Fixture 证明拒绝、重试和 applied 后继不会误占或跳过 current plan；Decision audit sequence 与 Plan generation/current slot 分离是必须评估的候选解释，不是本计划预设的结论。
- 定义实际模型可见输入和精确 ToolOfferingSnapshot 集合的 ModelInvocationSnapshot 或 ModelInputAttestation、请求模态、派发 ContentPart、CapabilityPortProfileRef 与选择理由；Provider 完整响应或已观测部分流先形成 ModelInvocationOutputSnapshot，绑定精确 Attempt、响应/流 Digest、实际输出 ContentPart/ArtifactRevision、complete/partial 状态和条件性结束原因。CapabilityInvocationOutcome 按结果矩阵消费：succeeded 必须引用 complete Snapshot，failed/cancelled 只有观测到部分输出时才引用 partial Snapshot，未观测输出或 unknown 不伪造可消费结果；敏感内容处理不能省略非敏感身份与 Digest。
- 定义 child AgentRun 的 WorkspaceRevision source cut、只读共享、隔离 WorkspaceFork、WorkspaceMergeRequest/Decision、OperationAuthorizationDecision、精确 WorkspaceMergePolicy 和冲突；Actor、CapabilityScopeRef、源 Fork/Workspace 与目标 Workspace 必须属于同一 ClientApplication/Tenant 谱系，跨 Workspace 仅在 Policy 显式允许时成立，跨 ClientApplication 或 Tenant 始终拒绝。只有 `merged` 执行 state-update compare-and-write CAS，比较目标 Workspace expected-current Revision 并原子写入新 WorkspaceRevision/current slot；denied 不执行该写入 CAS，也不写入新目标状态。denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由本计划 ADR 与并发 Fixture 决定。只定义 Workspace 与 AgentRun 产生的 ArtifactRevision 来源和 ArtifactPromotionRequest，不定义 Artifact 核心状态机。
- 作为 RecoveryCheckpoint、RecoveryResumeRequest 与 RecoveryResumeDecision 谱系约束的唯一 Blueprint owner，定义 Checkpoint 对 owning AgentRun 及其 WorkOrder 与 WorkflowRun、三类主体当前 ExecutionStatusRevision、单调 sequence、ExecutionContextRevision、条件性 ConversationHistoryRevision、命令、当前 AgentExecutionPlanRevision generation、AgentPlanTransitionDecision sequence、AgentStepPlanBinding 与副作用水位、WorkspaceFork 及其物化 head WorkspaceRevision、ProviderBindingRevision 和 ProviderCheckpointRef 的绑定；captured Checkpoint 的 capture Lease/Fencing 与 Ref 状态来源一致，resume_anchor 保留原始状态来源 Ref 并另绑恢复后执行 Lease/Fencing。非会话或 Context 未消费 History 时必须省略 History，无计划 AgentRun 明确省略全部计划字段。RecoveryResumeRequest 绑定 actor、最终授权上下文、expected-current 主体状态/Checkpoint sequence、副作用水位、目标 Binding、新 Lease/Token、幂等和 CAS。BP01 必须与 BP04 通过 ADR 和故障 Fixture 决定恢复成功路径由谁执行 A，以及 RecoveryResumeDecision、ExecutionStatusTransitionDecision、resume_anchor RecoveryCheckpoint 与 ProviderStateMigrationResult 的事务边界；计划不预选 producer 或原子配对结论，但必须保证同一 Checkpoint 不能形成多个成功恢复后继，并覆盖 Runtime 继续前再次崩溃。目标 Binding 必须与 Checkpoint 一致，或消费 BP04 唯一定义的、按 ProviderStateMigrationProfileRevision 执行后形成的唯一、最新、已对账且 `succeeded` 的 ProviderStateMigrationResult；BP01 只定义该类型化消费挂点，不重复定义迁移生命周期。Record 本身不改变状态，旧 Token 只能禁止恢复后的写入，不能单独使 Checkpoint 内容失效。
- 定义 AgentRunHandoffDecision 的 `child` 与 `successor` 模式及状态转换；RuntimeCoordinationConformanceProfile 只声明实现支持范围。

## Non-goals

- 不定义具体 Runtime 框架、Prompt 模板、Agent Loop 算法或长期 Memory 实现。
- 不定义 Module Package 安装、模型厂商 Schema、Sandbox 后端或互操作协议。
- 不创建 Contract、Application 或模块实现。

## 权威输入与就绪绑定

- Repository ProjectControl 必须消费状态为 `accepted` 的 BP00 计划和精确 BP00 Git 交付 Commit：`PENDING_BP00_ACCEPTED_GIT_COMMIT`。
- Blueprint 内容必须消费 BP00 形成的精确 BlueprintRevision identity + canonical Digest：`PENDING_BP00_BLUEPRINT_REVISION_IDENTITY_AND_CANONICAL_DIGEST`，以及本切片实际依赖的精确 ADR Decision Revision + canonical Digest：`PENDING_BP00_ADR_DECISION_REVISIONS_AND_CANONICAL_DIGESTS`。任一占位符存在时保持 `planned`；Git Commit、BlueprintRevision 和 ADR Decision Revision 不能互相替代。

## 阶段与成熟度

只产生 Agent 执行 Blueprint Candidate，不形成 AgentRuntimePort ProviderConformanceGate、可恢复实现或多 Agent 产品能力声明。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：`spec/blueprint/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。继续使用 BP00 建立的唯一 `README.md` 入口，不创建 `START_HERE.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 检查 WorkOrder、WorkflowRun 与 AgentRun 的每个新状态只由 `applied` ExecutionStatusTransitionDecision 执行 state-update compare-and-write CAS 并产生唯一后继 ExecutionStatusRevision/current slot；初始化 Fixture 分别证明 planned identity、expected-absent、create-if-absent CAS、WorkOrderAdmissionDecision/OperationAuthorizationDecision/AgentRunSpawnDecision 权威和原子创建字段矩阵。`denied` 必须证明不执行该写入 CAS、不写入新状态。明确 ADR 必须分别比较 denied 是否执行 compare-only expected-current check，以及 denied 是否进入、如何排序 Decision audit sequence；Fixture 覆盖先拒绝后成功、同一 expected-current 的并发拒绝/成功、重复成功和重试。ADR 必须说明 Decision audit sequence 与 State Revision/generation 是否分离及其后继绑定，不能用本计划预判 shared sequence 错误。AgentRuntimeStatusObservation 只能成为类型化原因输入，Runtime 私有 Graph、Thread、Session 不进入平台事实或覆盖终态。
- 检查活跃 WorkOrder 澄清/追加输入协议覆盖：请求与回复一一或多重关联、接受与拒绝原因、相同幂等身份不同 payload 冲突、多个输入并发排序、输入与 AgentStep/Context/Plan 的可见水位、原 WorkOrder 恢复条件、需要扩大授权/预算/数据/副作用边界时的新 WorkOrder 分界，以及终态后输入的拒绝、只读归档或后继准入三者中的明确选择。任何路径都不能原地改写已完成事实。
- 检查 AgentRunSpawnRequest、AgentRunSpawnDecision、AgentRunHandoffRequest、AgentRunHandoffDecision、Tool CapabilityInvocation、授权收缩、树预算、Conversation 与执行来源、Workspace 并发、RecoveryCheckpoint、RecoveryResumeRequest、RecoveryResumeDecision 与副作用水位具有可执行的不变量和失败结果；Conversation、ConversationBranch、ConversationTurn、ConversationMessage、ExecutionOriginRef、ExecutionResultRef 与 ConversationHistoryRevision 全部绑定同一 ClientApplication/Tenant 谱系，跨谱系历史不能进入 ExecutionContextRevision 或 RecoveryCheckpoint；ExecutionContextRevision 不能跨 WorkOrder/AgentRun/AgentStep、CapabilityScopeRef 或 Workspace source cut 复用。SpawnRequest 不引用未来 Grant，成功 SpawnDecision 原子产生 AgentRunCapabilityGrant；Handoff Fixture 拒绝 self-handoff、非法跨分支和双重排他责任；Workspace 合并拒绝跨谱系和未经 Policy 明示的跨 Workspace 输入。
- 检查 AgentExecutionPlanRevision 可选且框架中立；applied initialize/replan 分别以 expected-absent/current generation 执行 state-update compare-and-write CAS，并写入 generation=1 或旧值+1 的 PlanRevision/current-plan slot；denied 不执行该写入 CAS 或创建、替换 PlanRevision/current slot。ADR 和 Fixture 必须分别决定 denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，并说明该审计序列与 current-plan generation/current slot 的关系；无论选择哪种设计，相同 expected-current 只能有一个 applied 后继。AgentStepPlanBinding 在步骤开始前锁定唯一当前计划节点、generation 与适用 Decision 水位，无计划步骤明确省略。扩大 WorkOrderExecutionManifest、当前 ExecutionGrantStatusSnapshot、Capability Grant、ExecutionPolicyBindingSetRevision 或 BudgetEnvelopeRevision 的计划变化必须暂停当前 WorkOrder，并由带 WorkOrderContinuationRef 的新 WorkOrderAdmissionRequest 创建后继 WorkOrder 与 WorkOrderExecutionManifest，不能原地扩权。
- 检查 RecoveryCheckpoint 的 ConversationHistoryRevision 与 ExecutionContextRevision 使用一致并具有会话/非会话条件字段矩阵，保存当前计划 generation、AgentPlanTransitionDecision sequence 和 AgentStepPlanBinding 水位。captured 分支验证 ProviderCheckpointRef 的 producer、AgentRun、capture OperationAuthorizationDecision、ProviderBindingRevision、状态来源 ProviderLease/Fencing generation 与 CapabilityScopeRef 完全一致；resume_anchor 分支验证 Ref 精确来自被消费 Checkpoint 或唯一成功 MigrationResult、保留原始状态来源 Lease/Fencing，并另绑新 resume execution Lease/Fencing。RecoveryResumeRequest/Decision 绑定 actor、最终授权、已观测三类状态、Checkpoint sequence、新 Lease/Token 与幂等身份；BP01/BP04 ADR 必须明确成功路径由哪个事实执行 A、比较 expected-current 或适用 expected-absent，以及 Transition/Anchor/MigrationResult 的原子或跨事务关系，并以故障 Fixture 证明同一水位只有一个成功后继且 Runtime 继续前再次崩溃仍可收敛。denied 不执行 A 或写入新状态/Anchor/恢复资格；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由本计划 ADR 与并发 Fixture 决定。来源错配、计划链不连续、旧 Checkpoint、未决副作用或并发恢复必须拒绝。
- 检查 AgentRunSubtreeControlCommand 绑定显式 ControlAuthority、OperationAuthorizationDecision、来源、目标、传播范围、同 Tenant/WorkOrder 谱系、祖先/后代约束、幂等身份、期望当前 ExecutionStatusRevision 和 CAS/command sequence；跨 Tenant、跨 WorkOrder、child 控制祖先或兄弟必须拒绝，且不能恢复已被 WorkOrderControlCommand 暂停或取消的子树，也不能扩大 SystemSafetyInterventionDecision 的缩减结果；命令只通过 ExecutionStatusTransitionDecision 生效。
- 检查每项 ControlAuthority 都绑定签发主体、允许动作、目标范围、优先级和撤销条件；精确状态操作在 expected-current 漂移后必须拒绝或重新授权，reduction-only 取消意图在并发漂移、重复和部分传播后仍保持单调收缩，并由状态转换/对账事实确认收敛，不因“目标状态已变化”被静默丢弃或变成恢复/扩权。
- 检查 ExecutionResultRef 的 `result_kind` 与 FactVersionRef 目标类别一致：Artifact 输出绑定精确 ArtifactRevision；模型 succeeded Outcome 绑定精确 complete ModelInvocationOutputSnapshot，failed/cancelled 只有观测到部分输出时才绑定 partial Snapshot，未观测输出或 unknown 省略结果引用；BP01 只产生 ArtifactPromotionRequest，不定义扫描、交付资格或交付状态转换。
- 检查 ModelInvocationSnapshot 与 ModelInputAttestation 都能证明 AgentStep、模型角色、ExecutionContextRevision、请求输入/输出模态、实际派发 ContentPart、模型可见的精确 ToolOfferingSnapshot 集合及其 Schema Digest、模型选择、Provider 解析、选择理由和与 CapabilityInvocation 一致的 CapabilityPortProfileRef；ModelInvocationOutputSnapshot 绑定实际 InvocationAttempt、Provider response/stream Digest、有序输出 ContentPart、精确 ArtifactRevision、实际 media types、条件性 finish reason 和 complete/partial 状态，模型 CapabilityInvocationOutcome 只能按上述结果矩阵通过 ExecutionResultRef 引用该精确 Output Snapshot，不建立绕过 Snapshot 的 ContentPart/Artifact 结果路径，也不为派发前失败、无响应失败或无输出取消伪造 Snapshot。Attestation 路径只省略受策略保护的敏感输入内容，不省略身份与 Digest，也不默认扩大 RuntimeRecording 范围。
- 确认 `spec/contract/`、`modules/`、未列入本计划白名单的仓库根 Application 实现路径和未列明 `spec/blueprint/` 文件无变更。

## 证据

交付后记录精确 Git 交付 Commit、累计 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、状态与控制矩阵、Workspace 并发矩阵、验证命令与结果、独立架构审查、偏差和剩余风险。审查存在阻塞发现时状态保持 `blocked`，不得标记 `accepted`。

## 停止条件

- BP00 未验收或绑定漂移。
- Veronica 与 AgentRuntime 对 AgentRun 树、终态、ExecutionContextRevision、RecoveryCheckpoint 或副作用水位存在双重权威。
- WorkOrder、WorkflowRun 或 AgentRun 缺少唯一最新 ExecutionStatusRevision，初始化 planned identity/expected-absent/直接权威/原子创建矩阵无法构造，无法证明 denied 不执行 state-update compare-and-write CAS 或写入新状态，denied 的 compare-only expected-current check 与 Decision audit sequence 未作为两个独立问题形成明确 ADR 与并发 Fixture，SpawnRequest 必须引用未来 AgentRunCapabilityGrant，或 Runtime Observation、控制命令、Spawn/Handoff 能绕过 ExecutionStatusTransitionDecision 直接改变状态。
- 活跃 WorkOrder 的澄清/追加输入缺少请求回复关联、接受/拒绝、幂等、并发排序、Context 可见水位、原任务恢复/后继 WorkOrder 分界或终态处理，或可以借追加输入原地扩大授权、预算、数据与副作用边界。
- Workspace 并发只能依赖无记录的共享写入或最后写入覆盖。
- Workspace 合并可以绕过 WorkspaceMergeRequest、最终授权、精确 WorkspaceMergePolicy、幂等或 CAS，允许跨 ClientApplication/Tenant 谱系，或跨 Workspace 不需要 Policy 明示。
- Conversation、ConversationHistoryRevision、ExecutionOriginRef 或 ExecutionResultRef 可以跨 ClientApplication/Tenant 谱系进入执行上下文、结果回写或恢复。
- 子树控制无法与 WorkOrderControlCommand 或 SystemSafetyInterventionDecision 形成唯一优先级和状态转换。
- 精确状态操作和 reduction-only 取消意图无法区分，状态漂移后只能无条件重放、静默丢弃取消或把取消转换为可能扩权的恢复操作。
- Runtime 声明计划后仍可原地覆盖或删除计划历史，或可借重规划扩大授权、能力、数据范围、预算或副作用边界。
- 首个计划无法以 expected-absent CAS 建立，非会话任务必须伪造 ConversationHistoryRevision，ExecutionContextRevision 可跨执行主体或 source cut 误挂，或 Handoff 允许 self-handoff、非法拓扑与双重排他责任。
- 恢复只能通过旧 FencingToken 写入，或无法在保留 RecoveryCheckpoint 审计身份的同时绑定新 ProviderLease。
- RecoveryResumeRequest/Decision 缺少 actor、最终授权、已观测主体状态/Checkpoint sequence 或幂等身份，BP01/BP04 ADR 无法决定成功路径 producer、A 的 expected-absent/current 比较和 Transition/Anchor/MigrationResult 事务边界，无法证明 denied 不执行 A 或写入新状态/Anchor，denied 的 compare-only expected-current check 与 Decision audit sequence 未由 ADR 与并发 Fixture 分别决定，可以并发消费同一 Checkpoint，或可把来源 AgentRun/MigrationDecision、ProviderLease、Fencing generation、CapabilityScopeRef 错配的 ProviderCheckpointRef 绑定到不兼容 ProviderBindingRevision。
- BudgetLedgerEntry 缺少封闭 BudgetLedgerSourceRef、最终授权、按 kind 的因果矩阵或确定幂等键，释放可以超过原贡献或跨 WorkOrder。
- AgentRunSubtreeControlCommand 无法拒绝跨 Tenant、跨 WorkOrder、非祖先控制或并发状态漂移。
- `DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 的外部副作用无法经对账形成权威收敛后继，只能依赖重新派发。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若 BP01 已被后继计划引用，则必须建立新的已索引回滚切片，不修改已验收 BP00、删除失败证据或重写共享历史。

## 剩余风险

- 具体框架可能无法导出足够的 ModelInvocationSnapshot、ModelInputAttestation 或 ProviderCheckpointRef。
- 长期 Memory 的一致性和删除能力可能需要保持实验性模块边界。
- Workspace 合并策略需要在 Contract Fixture 和真实文件后端中继续验证。
