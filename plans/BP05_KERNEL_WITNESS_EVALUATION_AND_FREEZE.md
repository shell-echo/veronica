# BP05 Kernel v1 见证、冻结与后继 Evaluation 验收

## 状态

`planned`。BP04 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

聚合 BP00-BP04，形成可指导 Contract 的 Kernel v1 Blueprint Candidate、Witness Matrix 和架构完整性审查记录。

## Scope

- 固定 Kernel v1 WitnessScenarioRevision、Witness Module build/package、ModuleTestAdmissionGate、ProviderConformanceGate、ExtensionFreezeGate、ExtensionPortQualificationDecision、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate、KernelFreezeGate、KernelFreezeDecision，以及 Kernel Freeze 后场景/产品 EvaluationGate 的分阶段责任。
- 定义 WitnessScenarioRevision 的 ExecutionIntent 与 ExecutionGrant 输入；ExecutionIntentSnapshot、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、WorkOrderAdmissionRequest、WorkOrderAdmissionDecision、ExecutionOriginRef、ExecutionCapabilityResolutionDecision、ExecutionCapabilitySetRevision、WorkOrder、WorkflowRun、WorkOrderExecutionManifest；WorkOrder/WorkflowRun/AgentRun 的 ExecutionStatusRevision/TransitionDecision 及初始化字段矩阵；role=root 与 role=child 的 AgentRun、AgentRunSpawnRequest/Decision、AgentRunHandoffRequest/Decision、AgentPlanObservationRef、可选 AgentExecutionPlanRevision、AgentPlanTransitionRequest/Decision、AgentStepPlanBinding、AgentRunSubtreeControlCommand、绑定精确 CapabilityPortProfileRef 的 CapabilityInvocation、InvocationAttempt、DispatchDisposition、CapabilityInvocationOutcome、RecoveryCheckpoint、ProviderStateMigrationProfileRevision、ProviderStateMigrationRequest、ProviderStateMigrationDecision、ProviderStateMigrationResult、RecoveryResumeRequest/Decision、WorkspaceRevision、WorkspaceFork、WorkspaceMergeRequest/Decision；WorkerLeaseLifecycleDecision、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision、ModelInvocationSnapshot、ModelInvocationOutputSnapshot、ToolOfferingSnapshot 与 SandboxLifecyclePort 的 DeterministicReferenceImplementation；ExecutionContextRevision 通过 ExecutionContextSourceRef 绑定有效 SkillActivationDecision 并引用其 SkillInstallationDecision、InstalledSkill 和 SkillPackageRevision，AgentRuntime 只消费 ExecutionCapabilitySetRevision 中经 CapabilityScopeRef 授权的 Skill 内容；以及 PlatformEvent、TransactionalOutboxEntry、OutboxPublishAttempt、OutboxPublishReceipt、InboxProcessingAttempt、IdempotentInboxReceipt、PlatformTechnicalOperationRevision、PlatformTechnicalOperationOccurrence、PlatformTechnicalOperationOutcome、CapacityAdmissionDecision、CapacityReservation、CapacityReservationLifecycleDecision、BudgetLedgerSourceRef、TechnicalUsageSourceRef、TechnicalUsageAdjustmentRequest、TechnicalUsageAdjustmentDecision、TechnicalUsageEntry、UsageSettlementScope、UsageSettlementScopeClosureDecision、UsageFinalizationDecision、中性 Artifact、候选 ArtifactRevision、RuntimeRecording、可按模型结果矩阵绑定 ModelInvocationOutputSnapshot 或按其他结果类型绑定精确 ArtifactRevision 的 ExecutionResultRef、SettlementEvidence 和 NoUsageAttestation。SkillImportPort 在运行前独立处理 SkillImportRequest/SkillImportResult，并只由 succeeded Result 原子产生 SkillPackageRevision。
- 为每个精确 CapabilityPortProfileRef 的 PublicExtensionPortCandidate 定义 DeterministicReferenceImplementation、两个 IndependentRealThinImplementation，以及 KernelInternalPort 或 ExperimentalExtensionPort 保留规则；Extension Freeze 只形成同一 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 明确 KernelFreezeGate 的前置 Gate 输入精确且穷尽为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 各自的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest；冻结主体输入还必须包含适用的 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略和升级策略。场景/产品 EvaluationGate 明确排除在该前置集合外。
- 定义真实 Witness Module 必须先在不运行代码的 build/package 切片中形成精确 ModulePackageRevision、ProviderDefinition、ProviderConfigurationRevision 和非空 ProviderBindingProfilePairSetRevision，并为 Package 与各 Binding 形成唯一最新 `registered` 生命周期决定；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，每个 Binding 的 ProviderDefinition 必须由目标 Package 声明，依赖包 Provider 使用自身独立链。再由 ModuleTestAdmissionGate 对同一 PairSet 与 ModuleTestScenarioRevision 形成不得扩大的 ModuleTestAdmissionDecision。随后必须依次完成包级测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的配置级唯一最新 active ProviderConfigurationLifecycleDecision、唯一最新 `registered` ProviderBindingLifecycleDecision，以及 Pair 级 ProviderBindingActivationDecision 和调用时 OperationAuthorizationDecision，最后才能由 ProviderConformanceGate 以完整 EvidenceInputRefSetRevision 验证同一 Pair 并进入替换测试。每个通过的 Pair 进入只表示 Conformance 覆盖的 ProviderConformanceCoverageSetRevision；ModuleAdmissionGate、ModuleAdmissionDecision 与 formal 激活只能消费其非空子集 PairSet。任一 Binding、Profile、配置、信任、场景或外部服务来源变化都重新准入。测试决定和 CoverageSet 都不能承载业务或生产流量，也不能替代 ModuleAdmissionDecision。
- 将第二 BusinessApplication 及其独立 ClientApplication/Tenant/Principal、Principal 私有 Skill 与租户自带 MCP Server 纳入作用域见证；显式拒绝交叉 Intent/Grant 发行者和跨谱系输入。验证 CapabilityExposurePolicyBindingSetRevision、ModuleInstallationRequest/Decision、ModuleEnablementRequest/Decision、ProviderConfigurationRevision 与 ProviderConfigurationLifecycleDecision、ProviderBindingActivationRequest/Decision、SkillInstallationRequest/Decision、SkillActivationRequest/Decision、ExecutionCapabilityResolutionDecision 和 ExecutionCapabilitySetRevision 不会跨 CapabilityScopeRef 泄漏，并验证所有安装、启用与激活 Request/Decision 沿用同一 OperationActorRef、最终授权和幂等身份。成功状态变更结果执行 state-update compare-and-write CAS，比较 expected-absent/current 状态并写入新 State Revision、generation 或 current slot；denied 不执行写入 CAS 或写入新状态，其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须分别消费 BP01 已接受 ADR 与并发 Fixture，本计划不预判。全部作用域只可沿同谱系收缩。
- 定义故障注入、升级/并存/回滚、Tenant 隔离、Credential、数据删除，以及 WorkerLeaseLifecycleDecision、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision 和由 ReconciliationRecord 提供证据的资源回收矩阵；覆盖 Inbox `reserved` 崩溃窗口、Outbox 响应丢失、平台技术操作 unknown Outcome 和配置撤销传播。
- 建立两层不可互换的评价矩阵。Kernel 层分别追溯语义与架构完整性、Contract authority/可执行性、ReliabilityProfile、SecurityProfile 和 EvolutionProfile/兼容性结果；场景/产品层在 Kernel Freeze 后通过锁定的 EvaluationProfile 评价模型效果、任务完成质量、Artifact 场景正确性、端到端时延、模型/Tool 成本、人工接管和产品运维效率。场景层仍需定义 Evaluation Fixture、Evaluator、模型、Prompt、AgentRuntime、ProviderBindingRevision、环境、重复次数、随机性、方差、漂移和阈值治理。BP05 必须形成 ADR Decision Revision，决定 EvaluationGate 由场景、正式 Module 或 Production Readiness 路径中的哪个精确阶段消费；不得提前发明新 Gate 类型，也不得把它恢复为 KernelFreezeGate 前置。不是删除 Evaluation，而是禁止任何一层或综合总分替代另一层结论。
- 通过独立架构完整性审查确认所有未决问题已关闭或明确阻塞 Contract；该仓库审查结论只允许规划 CT00，不是 Veronica GateResult。Kernel Freeze 后的 ModuleAdmissionDecision 必须由绑定同一 formal ModuleAdmissionAuthorityRef 的全新安装、启用、配置 active 与激活链消费，ProductionReadinessProfile 通过 FormalProviderActivationSetRevision 证明当前运行资格，测试 authority 记录不能复用且 ProductionApprovalDecision 前不得承载生产流量。

## Non-goals

- 不创建 Contract Schema、OpenAPI、Fixture、ConformanceSuite 或 ContractManifest。
- 不实现 DeterministicReferenceImplementation、IndependentRealThinImplementation、故障 Harness 或 Benchmark Runner。
- 不形成 ModuleTestAdmissionDecision、ModuleAdmissionDecision 或任何 GateResult。
- 不生成或宣称任何任务质量、性能、成本、可靠性、安全或生产成绩。
- 不选择完整 Browser、RAG、Workbench、Marketplace 或多区域模块。

## 权威输入与就绪绑定

- Repository ProjectControl 必须消费状态为 `accepted` 的 BP00-BP04 计划和精确 BP04 Git 交付 Commit：`PENDING_BP04_ACCEPTED_GIT_COMMIT`。
- Blueprint 内容必须消费精确累计 BlueprintRevision identity + canonical Digest：`PENDING_BP04_CUMULATIVE_BLUEPRINT_REVISION_IDENTITY_AND_CANONICAL_DIGEST`，以及本切片实际依赖的精确 ADR Decision Revision + canonical Digest：`PENDING_BP04_ADR_DECISION_REVISIONS_AND_CANONICAL_DIGESTS`。任一占位符存在时保持 `planned`；不得用 Git Commit 替代 Blueprint 或 ADR identity。

## 阶段与成熟度

通过后只形成聚合 Blueprint Candidate 和 Contract 输入，不等于 Contract Artifact Gate、Application Baseline Gate、Extension Freeze Gate 或 Kernel Freeze。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：`spec/blueprint/06_KERNEL_V1_WITNESS_AND_EVALUATION.md`、`spec/blueprint/13_ARCHITECTURE_ACCEPTANCE.md`、`spec/blueprint/14_EXTENSION_FREEZE_GATE.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。继续使用唯一 `README.md` 入口，不创建 `START_HERE.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、独立架构审查、偏差和剩余风险。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 将 WitnessScenarioRevision 逐步追溯到 BP00-BP04 的正式事实、授权、状态、失败、EvidenceBundle 和 Rollback 规则。
- 检查 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest 恰好构成 KernelFreezeGate 的前置 Gate 集合，并检查适用 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略和升级策略作为冻结主体输入完整绑定；场景/产品 EvaluationGate 不在该集合内。
- 检查 StructuralIndependenceProbe 不是 WitnessImplementation，DeterministicReferenceImplementation 不计入两个 IndependentRealThinImplementation；见证不足的 PublicExtensionPortCandidate 明确保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 检查每个真实 Witness ModulePackageRevision 与非空 ProviderBindingProfilePairSetRevision 先由 build/package 切片冻结且不执行，并具有唯一最新 `registered` ModulePackageLifecycleDecision/ProviderBindingLifecycleDecision；PairSet 的两个投影精确相等，每个 Binding 属于目标 Package，依赖包 Provider 独立闭合。ModuleTestAdmissionGate、EvidenceManifest 与 ModuleTestAdmissionDecision 绑定同一 PairSet、ModuleTestScenarioRevision 和其他输入；之后只有依次形成获授权的包级 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的配置级唯一最新 active ProviderConfigurationLifecycleDecision，以及 Pair 级 ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision，才能使其承载列明测试流量。ProviderConformanceGate 必须将完整链和同一 Pair 纳入 EvidenceInputRefSetRevision，每个 passed Pair 必须进入 ProviderConformanceCoverageSetRevision；验证 Decision 不扩大 Gate 范围，Binding、Profile、配置、信任、场景和 ExternalProviderServiceRef 漂移会使其失效，并验证测试决定/CoverageSet 与正式 ModuleAdmissionDecision 的范围、有效期、流量资格和成熟度互不替代。
- 检查 CapabilityPortRevision、ConformanceProfile、CapabilityPortProfileRef、ProviderDefinition、ProviderBindingRevision、ModelOfferingSnapshot、ToolOfferingSnapshot、ProviderResolutionDecision、CapabilityInvocation、ProviderConformanceGate 和 EvidenceManifest 绑定同一身份链，且 CapabilityPortRevision canonical Digest 不与包含它的 ContractRevision 形成自环；ExtensionPortQualificationDecision 只形成精确绑定端口/Profile 对的 QualifiedExtensionPortCandidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 检查 ToolOfferingSnapshot 将发现、精确 CapabilityPortProfileRef、模型可见 Schema、ProviderResolutionDecision、OperationAuthorizationDecision 和 CapabilityInvocation 绑定到同一不可变身份，并覆盖动态 Tool TOCTOU 变化。
- 检查 AgentPlanTransitionRequest/Decision 的动态重规划绑定 owning AgentRun 和封闭 Observation；只有 applied initialize/replan 执行 state-update compare-and-write CAS，比较 expected-absent/current generation 并写入唯一 PlanRevision/current-plan slot，denied 不执行该写入 CAS 或写入 Plan 状态。denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须作为两个独立问题精确消费 BP01 已接受 ADR 和并发 Fixture，本聚合计划不另作结论。AgentStepPlanBinding 和 RecoveryCheckpoint 保存一致的计划/步骤水位；越界变化通过 WorkOrderContinuationRef 重准入。Handoff v1 两种模式的 target 都必须是 source 的直接 child。ExecutionStatusTransitionDecision/Revision 的三类初始化矩阵、AgentRunSpawnRequest 不引用未来 Grant、Conversation/History/Origin/Result 的同 ClientApplication/Tenant 谱系、WorkspaceMergeRequest/Decision 的同谱系与跨 Workspace Policy、RecoveryResumeRequest/Decision 与唯一成功 ProviderStateMigrationResult、恢复成功原子形成的 resume_anchor RecoveryCheckpoint、AgentRunSubtreeControlCommand 的谱系/CAS、CapabilityScopeRef 的能力隔离、CapacityReservation 的 `reserved` 初态、原子占用、唯一附着、拒绝不变与完整释放、模型 succeeded/failed/cancelled/unknown 的 Output Snapshot/ExecutionResultRef 矩阵、ArtifactRevision 结果引用，以及 TechnicalUsageAdjustmentDecision 与 TechnicalUsageEntry 无环追加式闭包均进入 Witness 与故障矩阵，且各自只有一个 Blueprint 权威来源。迁移矩阵必须证明只有 `succeeded` 结果携带可恢复消费的目标 ProviderCheckpointRef 与状态 Digest，`failed`/`unknown` 不携带目标状态。
- 检查 PlatformTechnicalOperationOccurrence/Outcome、CapabilityInvocation/Outcome、WorkerLeaseLifecycleDecision、OutboxPublishAttempt/Receipt、InboxProcessingAttempt/IdempotentInboxReceipt、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision 与 ReconciliationRecord 覆盖最终操作授权、响应丢失、未知结果、旧 FencingToken、Inbox 同事务应用和资源回收；ReconciliationRecord 只提供证据，状态改变由对应 Decision/Disposition/Outcome/Receipt 唯一后继完成。UsageSettlementScopeClosureDecision 在全部派发、两类 Outcome、用量与调整等待窗口收敛前保持 deferred，`usage_unresolved` 或关闭后的晚到事实必须先重开，UsageFinalizationDecision 不能绕过最终授权或关闭水位。
- 检查评价追溯矩阵为每个结论列出 owner、输入 Profile、环境、阈值冻结时点、运行证据和禁止替代关系。Kernel 语义/架构完整性审查、ContractArtifactGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 和 Kernel Freeze 后的场景/产品 EvaluationGate 分别给出自身结论；场景 Evaluation 的任务质量、Artifact 场景正确性、时延、成本、接管和产品运维结果不得合成为 Kernel 正确性，Kernel 组件/契约/可靠性结果也不得伪装为模型或任务质量。EvaluationProfile 的重复/方差、模型漂移和端到端时延归因规则必须可执行；适用 ADR 必须唯一决定其场景、正式 Module 或 Production Readiness 消费阶段，不新增 Gate 类型。
- 检查所有 Contract 输入具有唯一 Blueprint authority，未决项不会被留给 Application 猜测。
- 检查正式 ModuleAdmissionDecision 后依次重新形成绑定同一 formal authority 的安装、启用、配置 active 与激活链；FormalProviderActivationSetRevision 与 ProductionReadinessProfile 逐项绑定当前有效链，拒绝测试 authority 记录，且 ProductionApprovalDecision 前不能承载生产流量。

## 证据

交付后记录精确 Git 交付 Commit、最终 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、KernelFreezeGate 精确前置/冻结主体输入矩阵、场景/产品 Evaluation 的 Kernel Freeze 后精确消费阶段 ADR、跨文档追溯矩阵、Witness Matrix、分层评价矩阵、验证命令与结果、独立架构完整性审查、偏差和剩余风险。只有审查无阻塞发现且所有 Contract 输入具有明确 Blueprint authority，BP05 才可标记 `accepted` 并允许规划 CT00。

## 停止条件

- 任一 BP00-BP04 未标记 `accepted`、Git 交付 Commit 缺失或绑定漂移。
- WitnessScenarioRevision 依赖完整场景 Module 才能暴露 Kernel 边界。
- PublicExtensionPortCandidate 没有两个 IndependentRealThinImplementation 且未保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 真实 Witness ModulePackageRevision 无法通过受限 ModuleTestAdmissionGate，或必须依赖正式业务/生产流量才能完成见证。
- Witness Module 必须在 ModuleTestAdmissionDecision 形成前执行，或 build/package、准入、Conformance 与替换测试无法拆成有向无环依赖。
- ModuleTestAdmissionDecision 无法锁定实际非空 ProviderBindingProfilePairSetRevision 及其精确投影，依赖包 Provider 可以借主包 Gate 获得资格，或 Artifact、恢复、子树控制与用量账本仍有重叠权威。
- 动态计划缺少唯一当前 generation、步骤绑定或恢复水位，或 TransactionalOutboxEntry/OutboxPublishAttempt、ProviderLease、ProviderInstance、SandboxAllocation 与 Usage 关闭可以绕过追加式决定和对账链。
- AgentRun 创建/交接、Workspace 合并或 WorkOrder/WorkflowRun/AgentRun 状态可以绕过 Request、最终授权、expected-current Revision、唯一 Decision 和 CAS。
- 不同 ClientApplication、Tenant 或 Principal 的 MCP、Tool、Skill 无法通过 CapabilityScopeRef 与 ExecutionCapabilitySetRevision 隔离，或自带 MCP 必须绕过 Module Admission 执行代码。
- Extension Freeze 会直接激活 PublicExtensionPort，或端口、Profile、Provider 与 ToolOfferingSnapshot 身份链仍允许漂移。
- KernelFreezeGate 的前置不是精确八个具名 Gate 的 passed GateResult + 有效 EvidenceBundle/EvidenceManifest，冻结主体输入不完整，场景/产品 EvaluationGate 仍阻塞 Kernel Freeze，或必须发明新 Gate 类型才能表达后继消费。
- Kernel 语义/架构、Contract、可靠性、安全、兼容性与场景/产品 Evaluation 无法分别归属，EvaluationGate 的场景结果被用来替代其他结论，为了分层而无条件删除模型效果、任务质量、时延、成本和运维评价，或没有 ADR 明确其 Kernel Freeze 后的场景/正式 Module/Production Readiness 精确消费阶段。
- Contract 仍需自行决定事实所有权、权限扩大、终态或副作用重试语义。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若 BP05 已被后继计划引用，则必须建立新的已索引回滚切片，不修改已验收 BP00-BP04 历史、删除失败证据或重写共享历史。

## 剩余风险

- Blueprint 一致不等于 Contract 可执行，后继 Contract 仍可能暴露 Schema 或状态机表达缺口。
- 两个 IndependentRealThinImplementation 的凭据、配额和环境成本需要在 Extension 计划中单独管理。
- ModuleTestAdmissionDecision 只降低正式准入前的测试执行风险，不证明 Module 已具备正式兼容、运维或生产成熟度。
- Evaluation 只能证明锁定数据集和 EvaluationProfile，不能推导所有业务任务质量；其精确后继消费阶段仍需 BP05 ADR 决定，且不能反向阻塞 Kernel Freeze。
