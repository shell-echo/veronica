# BP05 Kernel v1 见证、Evaluation 与冻结验收

## 目标

聚合 BP00-BP04，形成可指导 Contract 的 Kernel v1 Blueprint Candidate、Witness Matrix 和 ProjectControlArchitectureAcceptanceGate。

## Scope

- 固定 Kernel v1 WitnessScenarioRevision、Witness Module build/package、ModuleTestAdmissionGate、ProviderConformanceGate、ExtensionFreezeGate、ExtensionPortQualificationDecision、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate、EvaluationGate、KernelFreezeGate 和 KernelFreezeDecision 的分阶段责任。
- 定义 WitnessScenarioRevision 的 ExecutionIntent 与 ExecutionGrant 输入；ExecutionIntentSnapshot、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、WorkOrderAdmissionRequest、WorkOrderAdmissionDecision、ExecutionOriginRef、ExecutionCapabilityResolutionDecision、ExecutionCapabilitySetRevision、WorkOrder、WorkflowRun、WorkOrderExecutionManifest；WorkOrder/WorkflowRun/AgentRun 的 ExecutionStatusRevision/TransitionDecision 及初始化字段矩阵；role=root 与 role=child 的 AgentRun、AgentRunSpawnRequest/Decision、AgentRunHandoffRequest/Decision、AgentPlanObservationRef、可选 AgentExecutionPlanRevision、AgentPlanTransitionRequest/Decision、AgentStepPlanBinding、AgentRunSubtreeControlCommand、绑定精确 CapabilityPortProfileRef 的 CapabilityInvocation、InvocationAttempt、DispatchDisposition、CapabilityInvocationOutcome、RecoveryCheckpoint、ProviderStateMigrationProfileRevision、ProviderStateMigrationRequest、ProviderStateMigrationDecision、ProviderStateMigrationResult、RecoveryResumeRequest/Decision、WorkspaceRevision、WorkspaceFork、WorkspaceMergeRequest/Decision；WorkerLeaseLifecycleDecision、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision、ModelInvocationSnapshot、ModelInvocationOutputSnapshot、ToolOfferingSnapshot 与 SandboxLifecyclePort 的 DeterministicReferenceImplementation；ExecutionContextRevision 通过 ExecutionContextSourceRef 绑定有效 SkillActivationDecision 并引用其 SkillInstallationDecision、InstalledSkill 和 SkillPackageRevision，AgentRuntime 只消费 ExecutionCapabilitySetRevision 中经 CapabilityScopeRef 授权的 Skill 内容；以及 PlatformEvent、TransactionalOutboxEntry、OutboxPublishAttempt、OutboxPublishReceipt、InboxProcessingAttempt、IdempotentInboxReceipt、PlatformTechnicalOperationRevision、PlatformTechnicalOperationOccurrence、PlatformTechnicalOperationOutcome、CapacityAdmissionDecision、CapacityReservation、CapacityReservationLifecycleDecision、BudgetLedgerSourceRef、TechnicalUsageSourceRef、TechnicalUsageAdjustmentRequest、TechnicalUsageAdjustmentDecision、TechnicalUsageEntry、UsageSettlementScope、UsageSettlementScopeClosureDecision、UsageFinalizationDecision、中性 Artifact、候选 ArtifactRevision、RuntimeRecording、可按模型结果矩阵绑定 ModelInvocationOutputSnapshot 或按其他结果类型绑定精确 ArtifactRevision 的 ExecutionResultRef、SettlementEvidence 和 NoUsageAttestation。SkillImportPort 在运行前独立处理 SkillImportRequest/SkillImportResult，并只由 succeeded Result 原子产生 SkillPackageRevision。
- 为每个精确 CapabilityPortProfileRef 的 PublicExtensionPortCandidate 定义 DeterministicReferenceImplementation、两个 IndependentRealThinImplementation，以及 KernelInternalPort 或 ExperimentalExtensionPort 保留规则；Extension Freeze 只形成同一 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 定义真实 Witness Module 必须先在不运行代码的 build/package 切片中形成精确 ModulePackageRevision、ProviderDefinition、ProviderConfigurationRevision 和非空 ProviderBindingProfilePairSetRevision，并为 Package 与各 Binding 形成唯一最新 `registered` 生命周期决定；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，每个 Binding 的 ProviderDefinition 必须由目标 Package 声明，依赖包 Provider 使用自身独立链。再由 ModuleTestAdmissionGate 对同一 PairSet 与 ModuleTestScenarioRevision 形成不得扩大的 ModuleTestAdmissionDecision。随后必须依次完成包级测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的配置级唯一最新 active ProviderConfigurationLifecycleDecision、唯一最新 `registered` ProviderBindingLifecycleDecision，以及 Pair 级 ProviderBindingActivationDecision 和调用时 OperationAuthorizationDecision，最后才能由 ProviderConformanceGate 以完整 EvidenceInputRefSetRevision 验证同一 Pair 并进入替换测试。每个通过的 Pair 进入只表示 Conformance 覆盖的 ProviderConformanceCoverageSetRevision；ModuleAdmissionGate、ModuleAdmissionDecision 与 formal 激活只能消费其非空子集 PairSet。任一 Binding、Profile、配置、信任、场景或外部服务来源变化都重新准入。测试决定和 CoverageSet 都不能承载业务或生产流量，也不能替代 ModuleAdmissionDecision。
- 将第二 BusinessApplication 及其独立 ClientApplication/Tenant/Principal、Principal 私有 Skill 与租户自带 MCP Server 纳入作用域见证；显式拒绝交叉 Intent/Grant 发行者和跨谱系输入。验证 CapabilityExposurePolicyBindingSetRevision、ModuleInstallationRequest/Decision、ModuleEnablementRequest/Decision、ProviderConfigurationRevision 与 ProviderConfigurationLifecycleDecision、ProviderBindingActivationRequest/Decision、SkillInstallationRequest/Decision、SkillActivationRequest/Decision、ExecutionCapabilityResolutionDecision 和 ExecutionCapabilitySetRevision 不会跨 CapabilityScopeRef 泄漏，并验证所有安装、启用与激活 Request/Decision 沿用同一 OperationActorRef、最终授权、幂等和 CAS，全部作用域只可沿同谱系收缩。
- 定义故障注入、升级/并存/回滚、Tenant 隔离、Credential、数据删除，以及 WorkerLeaseLifecycleDecision、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision 和由 ReconciliationRecord 提供证据的资源回收矩阵；覆盖 Inbox `reserved` 崩溃窗口、Outbox 响应丢失、平台技术操作 unknown Outcome 和配置撤销传播。
- 定义 Evaluation Fixture、Evaluator、模型、Prompt、AgentRuntime、ProviderBindingRevision、EvaluationProfile、环境、重复次数、随机性、方差、漂移和阈值治理。
- 通过 ProjectControlArchitectureAcceptanceGate 聚合验证，确认所有未决问题已关闭或明确阻塞 Contract；该 ProjectControl 结果只允许规划 CT00，不是 Veronica GateResult。Kernel Freeze 后的 ModuleAdmissionDecision 必须由绑定同一 formal ModuleAdmissionAuthorityRef 的全新安装、启用、配置 active 与激活链消费，ProductionReadinessProfile 通过 FormalProviderActivationSetRevision 证明当前运行资格，测试 authority 记录不能复用且 ProductionApprovalDecision 前不得承载生产流量。

## Non-goals

- 不创建 Contract Schema、OpenAPI、Fixture、ConformanceSuite 或 ContractManifest。
- 不实现 DeterministicReferenceImplementation、IndependentRealThinImplementation、故障 Harness 或 Benchmark Runner。
- 不形成 ModuleTestAdmissionDecision、ModuleAdmissionDecision 或任何 GateResult。
- 不生成或宣称任何任务质量、性能、成本、可靠性、安全或生产成绩。
- 不选择完整 Browser、RAG、Workbench、Marketplace 或多区域模块。

## 权威输入与就绪绑定

- 必须消费已 `accepted` 且可消费的 BP00-BP04 全部 AcceptanceRevision 与 BlueprintRevision Digest，以及本计划所在的干净 DispatchRevision。
- 上游 AcceptanceRevision 与 Digest：`PENDING_BP04_ACCEPTANCE`。存在占位符时保持 `planned`。

## 阶段与成熟度

通过后只形成聚合 Blueprint Candidate 和 Contract 输入，不等于 Contract Artifact Gate、Application Baseline Gate、Extension Freeze Gate 或 Kernel Freeze。

## 所有权边界

- `readiness_control`：仅补齐本计划的上游 AcceptanceRevision 与 Digest、将本计划及 `plans/README.md` 中 BP05 状态改为 `ready`，并更新 `STATUS.md` 中 BP05 当前状态字段。
- `dispatch_control`：仅本计划的派发状态字段、`plans/README.md` 中 BP05 状态和 `STATUS.md` 中 BP05 当前状态字段。
- `delivery_write`：`blueprint/docs/06_KERNEL_V1_WITNESS_AND_EVALUATION.md`、`blueprint/docs/13_ARCHITECTURE_ACCEPTANCE.md`、`blueprint/docs/14_EXTENSION_FREEZE_GATE.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/DECISIONS.md`。
- `control_closeout`：形成 DeliveryRevision 后，仅回写本计划 ProjectControlGateBindingSetRevision、风险记录、`plans/README.md` 中 BP05 状态和 `STATUS.md` 中 BP05 当前状态字段。
- `exception_control`：仅可回写本计划的失效输入、停止条件、ProjectControlGateResult、诊断证据、恢复条件、CorrectionRevision 和状态，以及 `plans/README.md` 与 `STATUS.md` 中 BP05 对应状态。
- `rollback_write`：仅可在 CorrectionRevision 已将 BP05 标为 `blocked` 后，按 `delivery_write` 白名单反转 BP05 的精确变更并形成 RollbackRevision。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 将 WitnessScenarioRevision 逐步追溯到 BP00-BP04 的正式事实、授权、状态、失败、EvidenceBundle 和 Rollback 规则。
- 检查 ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 和 EvaluationGate 不互相替代。
- 检查 StructuralIndependenceProbe 不是 WitnessImplementation，DeterministicReferenceImplementation 不计入两个 IndependentRealThinImplementation；见证不足的 PublicExtensionPortCandidate 明确保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 检查每个真实 Witness ModulePackageRevision 与非空 ProviderBindingProfilePairSetRevision 先由 build/package 切片冻结且不执行，并具有唯一最新 `registered` ModulePackageLifecycleDecision/ProviderBindingLifecycleDecision；PairSet 的两个投影精确相等，每个 Binding 属于目标 Package，依赖包 Provider 独立闭合。ModuleTestAdmissionGate、EvidenceManifest 与 ModuleTestAdmissionDecision 绑定同一 PairSet、ModuleTestScenarioRevision 和其他输入；之后只有依次形成获授权的包级 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的配置级唯一最新 active ProviderConfigurationLifecycleDecision，以及 Pair 级 ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision，才能使其承载列明测试流量。ProviderConformanceGate 必须将完整链和同一 Pair 纳入 EvidenceInputRefSetRevision，每个 passed Pair 必须进入 ProviderConformanceCoverageSetRevision；验证 Decision 不扩大 Gate 范围，Binding、Profile、配置、信任、场景和 ExternalProviderServiceRef 漂移会使其失效，并验证测试决定/CoverageSet 与正式 ModuleAdmissionDecision 的范围、有效期、流量资格和成熟度互不替代。
- 检查 CapabilityPortRevision、ConformanceProfile、CapabilityPortProfileRef、ProviderDefinition、ProviderBindingRevision、ModelOfferingSnapshot、ToolOfferingSnapshot、ProviderResolutionDecision、CapabilityInvocation、ProviderConformanceGate 和 EvidenceManifest 绑定同一身份链，且 CapabilityPortRevision canonical Digest 不与包含它的 ContractRevision 形成自环；ExtensionPortQualificationDecision 只形成精确绑定端口/Profile 对的 QualifiedExtensionPortCandidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 检查 ToolOfferingSnapshot 将发现、精确 CapabilityPortProfileRef、模型可见 Schema、ProviderResolutionDecision、OperationAuthorizationDecision 和 CapabilityInvocation 绑定到同一不可变身份，并覆盖动态 Tool TOCTOU 变化。
- 检查 AgentPlanTransitionRequest/Decision 的动态重规划绑定 owning AgentRun、封闭 Observation、expected-absent 或 expected-current generation、全局前序 Decision、唯一后继、transition sequence 与 CAS；先有 denied 时首个 applied initialize 的 transition sequence 可以大于 1。AgentStepPlanBinding 和 RecoveryCheckpoint 保存一致的计划/步骤水位；越界变化通过 WorkOrderContinuationRef 重准入。Handoff v1 两种模式的 target 都必须是 source 的直接 child。ExecutionStatusTransitionDecision/Revision 的三类初始化矩阵、AgentRunSpawnRequest 不引用未来 Grant、Conversation/History/Origin/Result 的同 ClientApplication/Tenant 谱系、WorkspaceMergeRequest/Decision 的同谱系与跨 Workspace Policy、RecoveryResumeRequest/Decision 与唯一成功 ProviderStateMigrationResult、恢复成功原子形成的 resume_anchor RecoveryCheckpoint、AgentRunSubtreeControlCommand 的谱系/CAS、CapabilityScopeRef 的能力隔离、CapacityReservation 的 `reserved` 初态、原子占用、唯一附着、拒绝不变与完整释放、模型 succeeded/failed/cancelled/unknown 的 Output Snapshot/ExecutionResultRef 矩阵、ArtifactRevision 结果引用，以及 TechnicalUsageAdjustmentDecision 与 TechnicalUsageEntry 无环追加式闭包均进入 Witness 与故障矩阵，且各自只有一个 Blueprint 权威来源。迁移矩阵必须证明只有 `succeeded` 结果携带可恢复消费的目标 ProviderCheckpointRef 与状态 Digest，`failed`/`unknown` 不携带目标状态。
- 检查 PlatformTechnicalOperationOccurrence/Outcome、CapabilityInvocation/Outcome、WorkerLeaseLifecycleDecision、OutboxPublishAttempt/Receipt、InboxProcessingAttempt/IdempotentInboxReceipt、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision 与 ReconciliationRecord 覆盖最终操作授权、响应丢失、未知结果、旧 FencingToken、Inbox 同事务应用和资源回收；ReconciliationRecord 只提供证据，状态改变由对应 Decision/Disposition/Outcome/Receipt 唯一后继完成。UsageSettlementScopeClosureDecision 在全部派发、两类 Outcome、用量与调整等待窗口收敛前保持 deferred，`usage_unresolved` 或关闭后的晚到事实必须先重开，UsageFinalizationDecision 不能绕过最终授权或关闭水位。
- 检查 Evaluation 阈值所有者、冻结时点、重复/方差和模型漂移规则可执行。
- 检查所有 Contract 输入具有唯一 Blueprint authority，未决项不会被留给 Application 猜测。
- 检查正式 ModuleAdmissionDecision 后依次重新形成绑定同一 formal authority 的安装、启用、配置 active 与激活链；FormalProviderActivationSetRevision 与 ProductionReadinessProfile 逐项绑定当前有效链，拒绝测试 authority 记录，且 ProductionApprovalDecision 前不能承载生产流量。

## 证据

形成 DeliveryRevision 后，由 `control_closeout` 将 ProjectControlSliceAcceptanceGate 与 ProjectControlArchitectureAcceptanceGate 各自的 ProjectControlGateDefinitionRevision、passed ProjectControlGateResult、有效 ProjectControlEvidenceBundle 和 ProjectControlEvidenceManifest 组成同一个 ProjectControlGateBindingSetRevision；该集合绑定计划 required ProjectControl GateDefinition 集合 Digest、DispatchRevision、DeliveryRevision、ProjectControlEvidenceSubjectRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence 与 ProjectControlOwnerAuthorization，并附跨文档追溯矩阵、Witness Matrix、偏差和剩余风险。只有集合恰好包含两个 required ProjectControl Gate、成员均为 passed、独立审查无阻塞发现且仓库所有者明确授权，才在 AcceptanceRevision 中写入 `accepted` 并允许规划 CT00；否则进入 `exception_control`。

## 停止条件

- 任一 BP00-BP04 未验收或绑定漂移。
- WitnessScenarioRevision 依赖完整场景 Module 才能暴露 Kernel 边界。
- PublicExtensionPortCandidate 没有两个 IndependentRealThinImplementation 且未保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 真实 Witness ModulePackageRevision 无法通过受限 ModuleTestAdmissionGate，或必须依赖正式业务/生产流量才能完成见证。
- Witness Module 必须在 ModuleTestAdmissionDecision 形成前执行，或 build/package、准入、Conformance 与替换测试无法拆成有向无环依赖。
- ModuleTestAdmissionDecision 无法锁定实际非空 ProviderBindingProfilePairSetRevision 及其精确投影，依赖包 Provider 可以借主包 Gate 获得资格，或 Artifact、恢复、子树控制与用量账本仍有重叠权威。
- 动态计划缺少唯一当前 generation、步骤绑定或恢复水位，或 TransactionalOutboxEntry/OutboxPublishAttempt、ProviderLease、ProviderInstance、SandboxAllocation 与 Usage 关闭可以绕过追加式决定和对账链。
- AgentRun 创建/交接、Workspace 合并或 WorkOrder/WorkflowRun/AgentRun 状态可以绕过 Request、最终授权、expected-current Revision、唯一 Decision 和 CAS。
- 不同 ClientApplication、Tenant 或 Principal 的 MCP、Tool、Skill 无法通过 CapabilityScopeRef 与 ExecutionCapabilitySetRevision 隔离，或自带 MCP 必须绕过 Module Admission 执行代码。
- Extension Freeze 会直接激活 PublicExtensionPort，或端口、Profile、Provider 与 ToolOfferingSnapshot 身份链仍允许漂移。
- EvaluationGate 的 EvidenceBundle 无法区分任务质量、可靠性、安全、时延、成本和运维结果。
- Contract 仍需自行决定事实所有权、权限扩大、终态或副作用重试语义。
- 实际路径超出所有权白名单。

## Rollback

尚未进入 `delivery_write` 且未触发需要审计的异常时，可以撤销当前控制阶段的未提交修改。`delivery_write` 一旦产生修改并命中停止条件或输入失效，必须先形成 FailureSubjectRevision，再由 `exception_control` 形成 CorrectionRevision；之后才可由 `rollback_write` 在原 delivery 白名单内形成 RollbackRevision。已被下游消费的 AcceptanceRevision 必须由新的已索引回滚切片处理；不得修改已验收 BP00-BP04 历史、删除失败证据或重写共享历史。

## 剩余风险

- Blueprint 一致不等于 Contract 可执行，后继 Contract 仍可能暴露 Schema 或状态机表达缺口。
- 两个 IndependentRealThinImplementation 的凭据、配额和环境成本需要在 Extension 计划中单独管理。
- ModuleTestAdmissionDecision 只降低正式准入前的测试执行风险，不证明 Module 已具备正式兼容、运维或生产成熟度。
- Evaluation 只能证明锁定数据集和 EvaluationProfile，不能推导所有业务任务质量。
