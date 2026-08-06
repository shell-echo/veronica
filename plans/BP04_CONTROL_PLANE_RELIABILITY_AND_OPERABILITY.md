# BP04 Control Plane、可靠性与运维

## 状态

`planned`。BP03 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

定义单区域 Kernel v1 的权威状态、调度、故障恢复和可运维边界，使后续实现可以证明而不是假设可靠性。

## Scope

- 定义 ControlPlane、Authoritative Store、Durable Workflow、Worker、AgentRuntime、Sandbox 和 ProviderInstance 的权威关系。
- 消费 BP00 的逻辑上下文、写入/事务/一致性矩阵和 Authoritative State、Audit、Recording、Telemetry 分层，为每层选择逻辑存储、投影、重建、保留和故障恢复责任；运维查询、Trace、Metric、Log、RuntimeRecording 或 AuditRecord 不能被提升为当前状态权威。跨上下文恢复必须沿 BP00 选择的一致性/对账模型收敛，不用基础设施产品私有事务替代平台边界。
- 消费 BP01 唯一定义的 WorkOrder、WorkflowRun 与 AgentRun ExecutionStatusRevision/TransitionDecision，并定义其权威存储与调度投影；同时定义 WorkflowHistory、TechnicalUsageEntry Ledger、TransactionalOutboxEntry、OutboxPublishAttempt、OutboxPublishReceipt、InboxProcessingAttempt、IdempotentInboxReceipt、PlatformEvent 和 BlobObjectRef 的逻辑存储角色。
- 消费 BP01 的 RecoveryCheckpoint 与 RecoveryResumeDecision 谱系约束，以及 BP02 的 ProviderLeaseLifecycleDecision 与 RuntimeResourceLifecycleDecision 身份和状态转换；作为 Provider 状态迁移、派发知识和资源收敛可靠性语义的唯一 Blueprint owner，定义幂等键、WorkerLease、WorkerLeaseHeartbeatObservation、WorkerLeaseLifecycleDecision、ProviderLeaseHeartbeatObservation、FencingToken、CAS、DispatchDisposition、CapabilityInvocationOutcome、PlatformTechnicalOperationOutcome、ReconciliationRecord、ProviderStateMigrationProfileRevision、ProviderStateMigrationRequest、ProviderStateMigrationDecision、ProviderStateMigrationResult 和孤儿资源回收，不重复定义 RecoveryCheckpoint、执行状态或 BP02 资源生命周期事实。
- 消费 BP03 的 TechnicalUsageAdjustmentDecision、TechnicalUsageEntry 与 BP01 的 BudgetLedgerAdjustmentDecision、BudgetLedgerEntry 边界，以 ADR 分别决定两类 allowed 路径的成功状态 producer、A 的执行者，以及 Decision、Entry 和账本水位之间的原子或跨事务关系；不得由根术语预选 producer，也不得让 AuditRecord 或只读 Ledger 投影代替权威追加。
- 定义 CapacitySubjectRef、CapacityPolicyRevision、CapacityPolicyStatusDecision、CapacityPolicyBindingSetRevision、CapacityAdmissionDecision、CapacityReservation、CapacityReservationLifecycleDecision、调度、公平性、Backpressure、Deadline 和降级规则；WorkOrder、AgentRun 子树与可选 ProviderBindingRevision 均可成为精确容量维度，`admitted` 必须以跨桶 CAS 原子形成初始 `reserved` Reservation，附着、取消、释放、到期与撤销只能由唯一后继 CapacityReservationLifecycleDecision 按状态矩阵收敛；容量资格与商业余额、Budget 和最终操作授权分别治理。
- 定义 PlatformEvent ID 与 Sequence、ProviderCursor、乱序、重复、缺口、回放和消费者滞后边界。
- 定义滚动升级、配置与密钥轮换、备份与恢复、故障域、可观测性、告警和单区域 DeploymentProfile。
- 定义 Availability、RTO、RPO、排队时延、恢复时延和资源回收的测量口径及候选目标。
- 将 Kernel 可靠性评价限定为故障模型、状态与副作用收敛、恢复、Fencing、资源回收和可运维性；模型效果、任务质量、Artifact 业务正确性及场景成本不在 ReliabilityProfile 中混合计分，由 BP05 的场景/产品 Evaluation 分层处理。端到端时延若同时受系统和模型影响，必须拆出可归因口径，不能用单一总分替代可靠性结论。
- 对 PostgreSQL、Temporal、Object Storage、Redis 和 OpenTelemetry 等候选形成采用、拒绝或推迟 Decision，不锁定 Application 依赖版本。

## Non-goals

- 不部署数据库、Workflow Engine、队列、Cache、Object Storage 或监控系统。
- 不承诺生产 SLO、多区域容灾或具体容量上限。
- 不创建 Contract、Application 或故障 Harness。

## 权威输入与就绪绑定

- Repository ProjectControl 必须消费状态为 `accepted` 的 BP00-BP03 计划和精确 BP03 Git 交付 Commit：`PENDING_BP03_ACCEPTED_GIT_COMMIT`。
- Blueprint 内容必须消费精确累计 BlueprintRevision identity + canonical Digest：`PENDING_BP03_CUMULATIVE_BLUEPRINT_REVISION_IDENTITY_AND_CANONICAL_DIGEST`，以及本切片实际依赖的精确 ADR Decision Revision + canonical Digest：`PENDING_BP03_ADR_DECISION_REVISIONS_AND_CANONICAL_DIGESTS`。任一占位符存在时保持 `planned`；不得用 Git Commit 替代 Blueprint 或 ADR identity。

## 阶段与成熟度

只产生可靠性和运维 Blueprint Candidate；候选目标不是 ReliabilityGate 的 passed GateResult、对应 EvidenceBundle 或 Production Approval。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：`spec/blueprint/05_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。继续使用唯一 `README.md` 入口，不创建 `START_HERE.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 为 InvocationAttempt、OutboxPublishAttempt 和 PlatformTechnicalOperationOccurrence 三类派发主体分别定义 DispatchDisposition 转换矩阵，覆盖 `not_dispatched`、`confirmed_dispatched`、`possibly_dispatched`、唯一前序、单调 sequence 与 CAS；InvocationAttempt 与 CapabilityInvocationOutcome、PlatformTechnicalOperationOccurrence 与 PlatformTechnicalOperationOutcome 分别形成 `pending`、`succeeded`、`failed`、`cancelled`、`unknown` 组合矩阵。明确非法组合、终态组合、可重试组合及 ReconciliationRecord 允许的唯一后继，并为响应丢失、重复 PlatformEvent、进程重启和旧 FencingToken 写入给出确定恢复规则。
- 检查跨 Binding 恢复先以 ProviderStateMigrationProfileRevision 锁定源/目标 Binding、状态格式、转换 Digest、验证、回滚与未知结果对账，再由 ProviderStateMigrationDecision 授权一次迁移。ProviderStateMigrationResult 的字段矩阵必须穷尽：三种结果都绑定 Decision、派发知识、观测、结果 Digest、前序结果和 CAS；只有 `succeeded` 绑定目标 ProviderCheckpointRef 与目标状态 Digest，且该 Ref 必须绑定本 MigrationDecision、同一最终授权、目标 ProviderBindingRevision、生成 Handle 的 ProviderLease/Fencing generation 与 CapabilityScopeRef；`failed` 和 `unknown` 必须省略任何可被恢复消费的目标状态，`unknown` 只能形成由 ReconciliationRecord 证据支撑的唯一后继结果。BP04 必须与 BP01 通过 ADR/Fixture 决定成功迁移/恢复路径由谁执行 A，以及 ProviderStateMigrationResult、RecoveryResumeDecision、ExecutionStatusTransitionDecision 与 RecoveryCheckpoint 的事务边界；不得从根术语推导 producer 或原子配对。获授权恢复流程仍须校验唯一、最新、已对账且 `succeeded` 的结果、RecoveryCheckpoint sequence、副作用水位、目标 ProviderBindingRevision、新 ProviderLease 和 FencingToken。旧 Token 不能授权恢复后的写入，但不单独使 Checkpoint 内容失效。
- 检查 TechnicalUsageAdjustmentDecision 与 BudgetLedgerAdjustmentDecision 的 allowed 路径分别具有 ADR：明确成功状态 producer、A 比较 expected-absent/current 的适用水位、Decision/Entry/账本水位的事务边界、幂等与失败对账；denied 不执行 A、不产生调整资格、新 Entry 或账本水位，B compare-only 与 C Decision audit sequence 分别遵循 BP01 ADR。任何 Entry producer 结论都必须来自该 ADR，不能由 `docs/TERMINOLOGY.md`、审计日志或只读投影补足。
- 检查 WorkOrder、WorkflowRun 与 AgentRun 的当前状态只来自唯一最新 ExecutionStatusRevision，AgentRuntimeStatusObservation、WorkflowHistory、BlobObjectRef、Cache 和 Provider 私有状态不存在双重权威。
- 检查每个 BP00 逻辑上下文的权威写入和事务边界都映射到 Authoritative Store 或明确的外部 authority；Audit、RuntimeRecording、Trace、Metric、Log、Cache、WorkflowHistory 和只读投影的重建/丢失不会改变平台事实。跨边界一致性故障 Fixture 覆盖提交前崩溃、局部提交、重复消息、乱序、对账和补偿，结果符合精确 ADR 而不是依赖最后写入覆盖。
- 检查 TransactionalOutboxEntry 与权威事实同事务追加且不含可变发布状态；每次 OutboxPublishAttempt 绑定平台服务 OperationActorRef、最终 OperationAuthorizationDecision、精确 Entry、attempt sequence、Worker、WorkerLease、FencingToken、Transport 与 payload Digest，后继 DispatchDisposition 绑定该 Attempt 并追加派发知识。OutboxPublishReceipt 只追加传输观测并支撑唯一后继 Disposition；同一 Attempt 的相同 Digest 重复回执幂等，不同 Digest 或互斥确认形成 conflicting 并 fail closed。同一 sequence 不同 Digest、旧 Token、重复回执或响应丢失均有确定结果，Disposition 或 Receipt 不能覆盖 Entry、Attempt 或被发布事实。每次 InboxProcessingAttempt 绑定 WorkerLease/FencingToken；IdempotentInboxReceipt 对同一身份不同 Digest fail closed，`applied` 与全部 Veronica 权威状态变更及 TransactionalOutboxEntry 同事务提交。跨事务或外部副作用只能走受治理派发链；未决 `reserved` 由 ReconciliationRecord 提供证据并经唯一后继 Receipt 收敛，不能直接重放。
- 检查 WorkerLeaseHeartbeatObservation 与 ProviderLeaseHeartbeatObservation 分别只作为 WorkerLeaseLifecycleDecision 与 ProviderLeaseLifecycleDecision 的输入，不能自行续租；两类首次 grant 都使用 planned identity。granted/renewed 及列明状态变更结果执行 state-update compare-and-write CAS，比较 planned identity expected-absent 或 expected-current 状态并写入成功后继 generation/current slot，grant/renew 还原子产生 FencingToken；grant、renew、create 与 reconnect 必须绑定最终 OperationAuthorizationDecision，只有 expire、release、revoke、drain 或 cleanup 等强制缩减可以使用列明的 reduction-only SystemSafetyInterventionDecision。denied 不执行写入 CAS，也不写入新 Lease/resource generation、current slot 或 FencingToken；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须分别消费 BP01 已接受 ADR 与并发 Fixture。Lease 失效后旧 FencingToken 不得写入，ProviderInstance 与 SandboxAllocation 的排空、释放和清理由 RuntimeResourceLifecycleDecision 完成，ReconciliationRecord 只提供收敛证据；Observation、Receipt、Record 或 WorkflowHistory 不能自行覆盖平台事实。
- 检查 CapacitySubjectRef 能精确区分 scope、WorkOrder 和 AgentRun 子树，且全部属于同一 CapabilityScopeRef 谱系；CapacityPolicyStatusDecision 的唯一 active 键包含 CapacitySubjectRef、资源类别与可选 ProviderBindingRevision。CapacityPolicyBindingSetRevision 组合 ClientApplication、Tenant、WorkOrder、AgentRun 子树和 ProviderBindingRevision 限制且只取更严格结果。CapacityAdmissionDecision 绑定最终授权，只有 `admitted` 执行 state-update compare-and-write CAS，比较全部容量桶 expected-current 水位，并同事务写入后继水位和初始状态为 `reserved` 的 CapacityReservation/current slot；attached/released/expired/revoked 分别执行同类写入 CAS 并产生 Reservation 后继状态与桶水位。`denied` 不执行写入 CAS，也不写入 Reservation 状态/current slot 或桶水位；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须分别消费 BP01 已接受 ADR 与并发 Fixture。调度、分配、Lease grant 或派发必须绑定仍有效且未被互斥消费的 Reservation，attached 与目标权威事实原子提交，终态以唯一后继一次性释放全部容量。并发超额、拒绝后水位变化、重复附着、过期后使用、资源终止未释放和 ReconciliationRecord 直接改状态的 Fixture 必须拒绝。容量事实不能替代 BudgetLedgerEntry、OperationAuthorizationDecision、Lease 或 FencingToken。
- 检查每个候选技术都有需求、替代方案、许可证/供应链、升级、并存和回滚理由。
- 检查测量口径可执行，候选目标未被表述为已经达到。
- 检查 ReliabilityProfile 只评价锁定故障模型下的可靠性和运维行为；模型效果、任务质量、场景 Artifact 正确性、模型成本与产品体验使用 BP05 分离的 EvaluationProfile。共享的端到端时延必须记录系统段、Provider/模型段和排队段的归因规则，任何一类结果不能替代另一类 Gate 或审查结论。

## 证据

交付后记录精确 Git 交付 Commit、累计 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、权威存储图、失败与恢复矩阵、候选技术 Decision、验证命令与结果、独立可靠性审查、偏差和剩余风险。审查存在阻塞发现时状态保持 `blocked`，不得标记 `accepted`。

## 停止条件

- 上游绑定未验收或漂移。
- 终态、事件顺序、派发结果或资源所有权存在双重权威。
- `DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 只能通过无条件重试有副作用操作解决。
- `PlatformTechnicalOperationOutcome=pending|unknown`、未决 Inbox `reserved` 或 Outbox 派发知识只能通过直接重放副作用解决。
- 进程故障后只能继续使用旧 FencingToken，或所有绑定旧 Token 的 RecoveryCheckpoint 都被无条件判为无效。
- ProviderCheckpointRef 的 producer、OperationAuthorizationDecision、ProviderLease、Fencing generation、CapabilityScopeRef 或 ProviderBindingRevision 可以错配，Ref 可以在缺少 ProviderStateMigrationProfileRevision、ProviderStateMigrationDecision，或只有 `failed`、`unknown`、未对账、非最新的 ProviderStateMigrationResult 时跨 ProviderBindingRevision 恢复；或 `failed`/`unknown` 结果携带可被恢复消费的目标状态。
- Provider 状态迁移/恢复或 TechnicalUsage/Budget 调整的成功 producer、A 执行者和事务边界无法由适用 BP01/BP04 ADR 与 Fixture 决定，或必须由根术语、AuditRecord、RuntimeRecording 或只读账本投影补足。
- Cache、Provider 私有状态或 Workflow Engine 私有对象必须成为唯一平台事实。
- Audit、RuntimeRecording、Trace、Metric、Log、Cache、WorkflowHistory 或只读投影必须成为当前状态写入权威，或 BP00 的事务/一致性边界只能依赖候选基础设施私有行为成立。
- TransactionalOutboxEntry 需要可变字段才能表达发布结果，或发布尝试/回执无法在重复、响应丢失与旧 FencingToken 下确定收敛。
- OutboxPublishAttempt 复用 ProviderLease，Inbox `applied` 不能与权威副作用和 TransactionalOutboxEntry 同事务提交，或 ReconciliationRecord 能直接覆盖状态而不是只支撑唯一后继决定。
- ProviderLeaseHeartbeatObservation 可以自行续租，或 ProviderInstance、ProviderLease、SandboxAllocation 能绕过最终授权、ProviderLeaseLifecycleDecision/RuntimeResourceLifecycleDecision、generation/CAS 与 ReconciliationRecord 改变状态。
- CapacityPolicy 唯一 active 键不能区分 WorkOrder、AgentRun 子树或 ProviderBindingRevision，CapacityAdmissionDecision 不能原子形成实际 CapacityReservation，Reservation 不能唯一附着和释放，或容量事实可以替代 Budget、授权、Lease 或 Fencing。
- 候选目标没有测量方法或与单区域 DeploymentProfile 冲突。
- ReliabilityProfile 必须混入模型效果、任务质量或场景成本才能通过，或场景/产品 Evaluation 可以替代可靠性、恢复和副作用收敛证据。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若 BP04 已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 候选基础设施的真实故障语义需在 Contract 和集成 Harness 中验证。
- RPO、RTO 与成本目标可能在实现实验后调整，调整必须形成新 BlueprintRevision。
- 多区域、跨云和大规模调度保持后续独立 DeploymentProfile。
