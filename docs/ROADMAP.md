# Veronica 路线图

> 最后更新：2026-08-10

本文件只描述阶段顺序、阶段边界和当前候选交付清单，不是可直接派发的实施计划。当前尚未形成 BlueprintRevision；下文稳定事实清单、字段/状态示例、Witness 约束和带“必须”的详细语句是供 BP00-BP05 审核的候选 obligation 与风险清单，不是已接受 Blueprint 或 Contract authority。项目定位与总体架构以 `README.md` 为准，当前进度以 `STATUS.md` 为准；每个可执行切片必须在 `plans/README.md` 中索引，并拥有独立计划。Contract 只能追溯到精确 BlueprintRevision 和适用 ADR Decision Revision，不能直接以本路线图补齐语义。

## 治理顺序

```text
Blueprint Candidate
 -> Contract
 -> Contract Artifact Gate
 -> Application Dependency Lock Gate
 -> Application Baseline Gate
 -> Platform Integration
 -> Extension Freeze
 -> Reliability + Security + Compatibility Evolution Gates
 -> Kernel Freeze
 -> Post-freeze paths selected by BP05 ADR
    + Scenario/product Evaluation consumption point
    + Module Admission + Deployment Profile Qualification
 -> Production Readiness Gate
 -> Production Approval
```

Application 不能反向定义 Blueprint 或 Contract。发现权威缺口时，先修正上游文档和机器契约。

Blueprint Candidate、Contract Artifact Gate、Application Dependency Lock Gate、Application Baseline Gate、Platform Integration Gate、Extension Freeze Gate、Reliability Gate、Security Gate、Compatibility Evolution Gate、Kernel Freeze、Module Admission、Deployment Profile Qualification、Production Readiness Gate 和 Production Approval 分别验收，不能互相替代。场景/产品 Evaluation Gate 也独立验收，但只在 Kernel Freeze 后进入场景、正式 Module 或 Production Readiness 消费路径；精确消费阶段由 BP05 ADR 决定，不是 KernelFreezeGate 前置。

任何阶段的 passed GateResult 只有同时具有有效 EvidenceBundle 和 EvidenceManifest 才可被下游消费；需要产生 Decision 的阶段还必须形成独立、不可变且绑定上述证据的正式决定。

## 交付策略

Veronica 先建立稳定内核和受治理扩展边界，再扩充场景模块，但不能只根据一个实现推测抽象。平台采用“最小 WitnessScenarioRevision + IndependentRealThinImplementation”的方式验证设计：

- 最小 WitnessScenarioRevision 证明核心事实、授权、执行、事件、用量、结算和终态能够闭环；
- DeterministicReferenceImplementation 提供确定、低成本、可重复的基准行为；
- StructuralIndependenceProbe 证明 ApplicationFacingContract、PublicExtensionPortCandidate 和测试 Harness 未暴露框架私有类型；
- IndependentRealThinImplementation 以最小真实能力暴露不同框架、ExternalProviderService、外部协议和隔离后端之间的差异；
- 故障与演进测试证明替换、升级、回滚和恢复不会破坏平台事实。

IndependentRealThinImplementation 不是完整产品模块。它只实现通过 Extension Freeze Gate 所需的最小 ConformanceProfile；Browser、Workbench、Marketplace 等完整能力仍在 Kernel Freeze 后按场景交付。

Blueprint Candidate 内部的当前规划依赖为 `BP00 -> BP01 -> BP02 -> BP03 -> BP04 -> future TF00 -> BP05 -> CT00`。future TF00 只能在 BP04 accepted 后、BP05 acceptance 前按未来另行索引的完整计划执行，用于验证 BP04 给出的高风险技术假设；它可以否决候选，但报告只是 BP05 消费的 non-authoritative feasibility evidence，不拥有架构事实，不是平台 Gate/Evidence、Application、成熟度或选型锁，也不改变下述正式平台 Gate 顺序。缺失适用结果、关键假设未验证，或结果已否决上游而精确 Blueprint/ADR owner 尚未修订时，BP05 停止且不得进入 CT00。本路线图不预定义 TF00 文件路径、技术版本或最终选型。

## 交付阶段

| 阶段 | 主要交付 | 退出条件 | 不能据此声称 |
|---|---|---|---|
| 1. Blueprint Candidate | 稳定内核边界、事实所有权、Agent 执行语义、CapabilityPortRevision 与 Module 模型、信任边界、运维目标、WitnessScenarioRevision 和冻结规则 | BP00-BP05 均为 `accepted`，各切片交付已提交，验证结果、必要独立审查、偏差和剩余风险完整，且不存在未关闭的阻塞发现 | Veronica GateResult、Contract 已形成或架构已冻结 |
| 2. Contract Artifact Gate | Schema、OpenAPI、状态机、Fixture、语义约束、ContractManifest、AuthorityTraceMatrix、ConformanceSuite、ConformanceProfile | ContractArtifactGate 对指向精确 Blueprint Revision 的 GateSubjectRef、ContractRevision 与校验脚本 Digest 验证双向权威闭包并产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；无未映射 Blueprint obligation 或无权威 Contract 语义 | Application 可运行或 Provider 已通过 ProviderConformanceGate |
| 3. Application Dependency Lock Gate | 仅生成并验证绑定 Blueprint GateSubjectRef、ContractRevision、ContractArtifactGate GateResult、EvidenceBundle Digest 与 EvidenceManifest 的 ApplicationDependencyLock | ApplicationDependencyLockGate 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，依赖准入与漂移检查通过 | Application 组件已实现 |
| 4. Application Baseline Gate | 绑定 ApplicationDependencyLock 的单节点 Application 骨架、权威存储、编排、CapabilityInvocationGateway、DeterministicReferenceImplementation、StructuralIndependenceProbe | ApplicationBaselineGate 对基础路径产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | Platform Integration、Reliability 或 Kernel Freeze |
| 5. Platform Integration Gate | 在锁定 DeploymentProfile 中联调 ControlPlane、Worker、存储、CapabilityInvocationGateway 和 DeterministicReferenceImplementation 路径 | PlatformIntegrationGate 对跨进程、网络和持久化边界产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | 真实可替换性、Reliability 或 Security |
| 6. Extension Freeze Gate | Witness Module build/package、受限 ModuleTestAdmissionDecision、测试作用域安装/启用/配置 active/激活、两个 IndependentRealThinImplementation、同 ConformanceProfile 替换测试、差异与采用记录 | 未运行的真实 Witness Module 先构建为精确 ModulePackageRevision 和非空 ProviderBindingProfilePairSetRevision，并形成唯一最新 `registered` Package/Binding 生命周期决定；ModuleTestAdmissionGate 对同一 PairSet 与 ModuleTestScenarioRevision 通过后才形成不得扩大的 ModuleTestAdmissionDecision；之后依次形成测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 和调用时授权。ProviderConformanceGate 将完整链与同一 Pair 纳入 EvidenceInputRefSetRevision，每个 passed Pair 进入只表示 Conformance 覆盖的 ProviderConformanceCoverageSetRevision 后才可聚合；ExtensionFreezeGate 聚合全部 Conformance 与替换结果并产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；ExtensionPortQualificationDecision 形成精确 QualifiedExtensionPortCandidate 集合 | PublicExtensionPort、兼容承诺、正式 ModuleAdmissionDecision、全部 Provider 或业务模块已完成 |
| 7. Reliability Gate | DispatchDisposition、CapabilityInvocationOutcome、重启、对账、Fencing、恢复和资源回收 | ReliabilityGate 对锁定 ReliabilityProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | Security、Evaluation 或 Production Approval |
| 8. Security Gate | Tenant 隔离、CredentialGrant、恶意输入、数据生命周期和运维访问 | SecurityGate 对锁定 SecurityProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | 合规认证或 Production Approval |
| 9. Compatibility Evolution Gate | ContractRevision 与 ProviderBindingRevision 升级、并存、配置与密钥轮换和回滚 | CompatibilityEvolutionGate 对锁定 EvolutionProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | 未来版本自动兼容 |
| 10. Kernel Freeze | ApplicationFacingContract、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 分类、支持策略、升级策略、受保护 Gate、人工审查 | KernelFreezeGate 只消费 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest 及适用冻结主体输入；通过后由 KernelFreezeDecision 冻结精确 KernelBaselineRevision，并激活其中列明的 PublicExtensionPort 与兼容承诺 | 场景/产品 Evaluation 或生产环境已经批准 |
| 11E. Post-freeze Evaluation track | 模型效果、任务完成质量、Artifact 场景正确性、时延、成本、人工接管和产品运维指标 | Kernel Freeze 后，EvaluationGate 对锁定数据集、模型、环境和 EvaluationProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；BP05 ADR 决定其由场景、正式 Module 或 Production Readiness 的哪个精确阶段消费，本行不是统一线性前置 | Kernel 语义、Contract、可靠性、安全、兼容性、未测试场景或模型具有同等质量 |
| 12. Module Admission | Browser、Desktop、Workbench、更多 Provider 与互操作角色等 Module，以及 formal authority 运行准备 | ModuleAdmissionGate 对精确 ModulePackageRevision、ProviderConformanceCoverageSetRevision 及其非空子集 ProviderBindingProfilePairSetRevision 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest 后，形成绑定同一 PairSet 的 ModuleAdmissionDecision；依赖包 Provider 使用自身独立决定。业务或生产候选依次重新形成绑定同一 formal ModuleAdmissionAuthorityRef 的安装、启用、配置 active 与激活链，测试 authority 记录不得复用 | 同包其他 Binding/Profile、其他 Module 自动成熟或生产流量已获批准 |
| 13. Deployment Profile Qualification | 单区域演进、多区域、跨云或新容量与故障域配置 | DeploymentProfileQualificationGate 对精确 DeploymentProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | 任一 Module 或生产环境已批准 |
| 14. Production Readiness Gate | 指定 KernelBaselineRevision、指向 Application Revision 的 GateSubjectRef、ModuleAdmissionDecisionSet、ProviderBindingRevisionSet、FormalProviderActivationSetRevision、ProductionEnvironmentRevision、已验收 DeploymentProfile、配置、策略、密钥、容量和运维责任 | ProductionReadinessGate 拒绝任何不能逐项追溯到 ModuleAdmissionDecisionSet、ProviderConformanceCoverageSetRevision 和当前有效 formal 运行资格链的生产 Binding/Profile，并对精确 ProductionReadinessProfile 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest | 已形成生产批准或其他环境已就绪 |
| 15. Production Approval | 获授权主体对已通过 ProductionReadinessGate 的精确 ProductionReadinessProfile 作出批准 | 形成带主体、范围和有效期的 ProductionApprovalDecision | 其他版本、环境或 Module 已获批准 |

Repository 协作、Git project management/history/provenance、写边界与授权只按根 [AGENTS.md](../AGENTS.md) 管理，不属于本路线图的阶段定义。

阶段 2 至 9 是 Kernel Freeze 前的受控学习闭环，不是假设首次设计永远正确。IndependentRealThinImplementation 发现边界错误时，必须形成新的 BlueprintRevision 与 ContractRevision 并重跑受影响 Gate，不能在 Application 中增加私有例外；未受影响的事实和 EvidenceBundle 按 EvidenceManifest 依赖保留。Kernel v1 冻结后才对列明的 ConformanceProfile 作兼容承诺；场景/产品 Evaluation 在冻结后形成自己的独立结论。

## 稳定内核范围

首个 Kernel 候选只包含跨场景且需要统一治理的事实和机制：

- ClientApplication、ClientApplicationServicePrincipal、Tenant、Principal、CapabilityScopeRef、FactVersionRef、PlannedTargetRef、PolicyRevision、PolicyDecision、ExecutionPolicyBindingSetRevision、CapabilityExposurePolicyRevision、CapabilityExposurePolicyStatusDecision、CapabilityExposurePolicyBindingSetRevision、AuditRecord、WorkOrderCapabilityGrant、AgentRunCapabilityGrant、OperationActorRef、OperationTargetRef、LifecycleTransitionRequest、OperationAuthorizationContextRef、OperationAuthorizationDecision、CredentialGrant、ApprovalRequest、ApprovalDecision 和 ApprovalGrant；
- Conversation、ConversationBranch、ConversationTurn、ConversationMessage、Workspace、WorkspaceRevision、WorkspaceFork、WorkspaceSharingPolicy、WorkspaceMergePolicy、WorkspaceMergeRequest 和 WorkspaceMergeDecision；
- ExecutionIntentSnapshot、ExecutionGrantSnapshot、ExecutionGrantStatusSnapshot、WorkOrderAdmissionRequest、WorkOrderAdmissionDecision、ExecutionStatusCauseRef、ExecutionStatusTransitionRequest、ExecutionStatusRevision、ExecutionStatusTransitionDecision、ContinuationInputRef、WitnessScenarioRef、WorkOrderContinuationRef、ExecutionOriginRef、ExecutionResultRef、ExecutionCapabilityResolutionDecision、ExecutionCapabilitySetRevision 和 WorkOrder；
- WorkflowRun、AgentRun、AgentRunSpawnRequest、AgentRunSpawnDecision、AgentRunHandoffRequest、AgentRunHandoffDecision、AgentStep、AgentPlanObservationRef、AgentExecutionPlanRevision、AgentPlanTransitionRequest、AgentPlanTransitionDecision、AgentStepPlanBinding、ExecutionContextSourceRef、ExecutionContextRevision、ConversationHistoryRevision、WorkOrderControlCommand、AgentRunSubtreeControlCommand、SystemSafetyInterventionDecision、WorkOrderExecutionManifest、CapabilityInvocation、InvocationAttempt、DispatchDisposition、CapabilityInvocationOutcome、RecoveryCheckpoint、ProviderCheckpointRef、ProviderStateMigrationProfileRevision、ProviderStateMigrationRequest、ProviderStateMigrationDecision、ProviderStateMigrationResult、RecoveryResumeRequest 和 RecoveryResumeDecision；
- CapabilityPortId、CapabilityPortRevision、CapabilityPortProfileRef、CapabilityPortProfileSetRevision、ProviderBindingProfilePairSetRevision、ModulePackageRevision、ModuleManifest、ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationRequest、ModuleInstallationDecision、InstalledModule、ModuleEnablementRequest、ModuleEnablementDecision、ProviderDefinition、ProviderConfigurationRevision、ProviderConfigurationLifecycleDecision、ProviderBindingRevision、ProviderBindingLifecycleDecision、ProviderBindingActivationRequest、ProviderBindingActivationDecision、ProviderResolutionPolicyRevision、ProviderResolutionDecision、ProviderInstance、ProviderLease、ProviderLeaseLifecycleDecision、SandboxAllocation、RuntimeResourceLifecycleDecision 和 ExternalProviderServiceRef；
- SkillImportRequest、SkillImportResult、SkillPackageRevision、SkillPackageLifecycleDecision、SkillPackageAdmissionDecision、SkillInstallationRequest、SkillInstallationDecision、InstalledSkill、SkillActivationRequest 和 SkillActivationDecision；InteropProtocolRevisionRef、InteropSdkRevisionRef、InteropRoleBindingRevision、InteropPayloadMappingRevision 和 InteropTransportBindingRevision；
- ModelOfferingSnapshot、ModelRoleBindingSetRevision、ModelSelectionPolicyRevision、StepModelSelectionDecision、ToolOfferingSnapshot、ModelInvocationSnapshot、ModelInvocationOutputSnapshot、ModelInputAttestation 和 ContentPart；
- FencingToken、WorkerLease、WorkerLeaseHeartbeatObservation、WorkerLeaseLifecycleDecision、TransactionalOutboxEntry、OutboxPublishAttempt、OutboxPublishReceipt、InboxProcessingAttempt、IdempotentInboxReceipt、ProviderLeaseHeartbeatObservation 和 ReconciliationRecord；
- PlatformEvent、Artifact、ArtifactRevision、ArtifactPromotionRequest、ArtifactScanDecision、ArtifactDeliveryEligibilityDecision、PlatformTechnicalOperationRevision、PlatformTechnicalOperationOccurrence、PlatformTechnicalOperationOutcome、TechnicalUsageSourceRef、TechnicalUsageAdjustmentRequest、TechnicalUsageAdjustmentDecision、TechnicalUsageEntry、UsageSettlementScope、UsageSettlementScopeClosureDecision、UsageFinalizationDecision、SettlementEvidence、NoUsageAttestation、BudgetEnvelopeRevision、BudgetLedgerSourceRef、BudgetLedgerAdjustmentRequest、BudgetLedgerAdjustmentDecision、BudgetLedgerEntry、CapacitySubjectRef、CapacityPolicyRevision、CapacityPolicyStatusDecision、CapacityPolicyBindingSetRevision、CapacityAdmissionDecision、CapacityReservation、CapacityReservationLifecycleDecision 和 RuntimeRecording；
- `agent_runtime`、`model_invocation`、`tool_invocation`、`skill_import`、`sandbox_lifecycle` 五个预留 CapabilityPortId value（规范标签分别为 AgentRuntimePort、ModelInvocationPort、ToolInvocationPort、SkillImportPort、SandboxLifecyclePort）下精确 CapabilityPortProfileRef 的 PublicExtensionPortCandidate，以及 QualifiedExtensionPortCandidate 与 PublicExtensionPort 分类转换；这些标签不成为独立 Contract 类型；
- ArtifactDeliveryContract，以及 ArtifactStorePort、CapabilityInvocationGateway、ArtifactDeliveryGateway 和 NetworkEgressGateway 的 KernelInternalPort 治理边界；
- ApplicationFacingContract、ContractRevision、Contract validator、ContractDependencyMatrix、AuthorityTraceMatrix、兼容性检查、ConformanceSuite、GateSubjectRef、EvidenceInputRef、EvidenceInputRefSetRevision、GateDefinitionRevision、GateResult、EvidenceBundle、EvidenceManifest、ModuleTestScenarioRevision、ModuleTestAdmissionGate、ModuleTestAdmissionDecision、ProviderConformanceCoverageSetRevision 和 FormalProviderActivationSetRevision 绑定。

只有满足至少两个独立消费者、权威事实一致性或跨模块治理需求的能力，才进入稳定内核。只服务单一 Provider、框架或场景的行为保留在 Adapter 或 `modules/`；尚无真实差异证据的扩展点保持内部，不提前承诺公共兼容性。

正式文档不得使用无类型限定的 `Run` 指代平台事实。WorkOrder 表示已准入任务，WorkflowRun 表示平台持久化的编排实例，AgentRun 表示 Agent 执行树节点，CapabilityInvocation 表示一次能力调用，InvocationAttempt 表示其派发尝试；底层 Workflow ID、Thread ID、RuntimeSession、Pod ID、VM ID 等只保留为 Adapter 私有映射。

### Kernel v1 见证场景

Kernel v1 以一个受治理的长任务作为 WitnessScenarioRevision：BusinessApplication 提交版本化 ExecutionIntent 与 ExecutionGrant；Veronica 固化 ExecutionIntentSnapshot 和 ExecutionGrantSnapshot，产生接受的 WorkOrderAdmissionDecision、ExecutionCapabilitySetRevision、WorkOrder 与 WorkOrderExecutionManifest；WorkOrder、WorkflowRun 与 AgentRun 的状态只由 ExecutionStatusTransitionDecision 形成的 ExecutionStatusRevision 表达。role=root 的 AgentRun 在隔离 WorkspaceFork 中执行，并可通过 AgentRunSpawnRequest/Decision 和收缩后的 AgentRunCapabilityGrant 创建 role=child 的 AgentRun。SkillImportPort 在运行前处理 SkillImportRequest；只有 succeeded SkillImportResult 才原子产生 SkillPackageRevision，随后依次形成唯一最新 `registered` Lifecycle、Admission、Installation 与 Activation。ExecutionContextRevision 绑定有效 SkillActivationDecision 并引用其 InstalledSkill 和 SkillPackageRevision，AgentRuntime 只消费 ExecutionCapabilitySetRevision 中经作用域授权的 Skill 内容。五类 CapabilityPort 的操作按 BP02 路由矩阵进入 CapabilityInvocationGateway 或具名生命周期与控制命令路径。执行持续产生 PlatformEvent、PlatformTechnicalOperationOccurrence/Outcome、TechnicalUsageEntry、Artifact 与 RuntimeRecording。UsageSettlementScope 只有在两类派发和 Outcome、Inbox/Outbox 及用量都经不可变后继链收敛后，才由 UsageSettlementScopeClosureDecision 关闭，随后 UsageFinalizationDecision 才能产生 SettlementEvidence 或 NoUsageAttestation。真实 Sandbox、进程重启恢复、暂停、继续和取消分别由 ExtensionFreezeGate 与 ReliabilityGate 证明。

WitnessScenarioRevision 只覆盖暴露内核边界所需的最小能力，不要求 Browser、Desktop、RAG、Workbench 或 Marketplace 完整实现。冻结前还必须以第二 BusinessApplication 及其独立 ClientApplication/Tenant/Principal、Tenant-shared MCP、Principal-private MCP、Tenant-shared Skill、Principal-private Skill、替换 Provider 实现和故障注入分别验证发行者/作用域隔离、可替换性与副作用安全。Kernel Freeze 后，任务完成质量、时延和成本由锁定的 EvaluationProfile 评价，不能只证明请求成功；其精确后继消费阶段由 BP05 ADR 决定。

### Agent 执行与多 Agent 边界

- Veronica 通过 ExecutionStatusRevision/TransitionDecision 拥有 WorkOrder、WorkflowRun 与 AgentRun 的当前状态和终态，并拥有 AgentRun 树、父子关系、授权、Budget 和 PlatformEvent 谱系；AgentRuntime 私有 Plan、Graph、Prompt 模板、状态字符串和循环对象不能成为平台事实或覆盖终态。
- 每次 Spawn 必须形成 AgentRunSpawnRequest/Decision；`created` 与配对的 ExecutionStatusTransitionDecision 才执行 state-update compare-and-write CAS，比较 expected-current 父级/WorkflowRun 状态与 expected-absent AgentRun slot，并原子写入可审计的 role=child AgentRun、AgentRunCapabilityGrant 和初始 ExecutionStatusRevision/current slot，同时固化 actor、最终授权、目标、输入引用、Budget/容量分配、并发/深度限制、Workspace 访问范围、幂等身份和结果回传方式。`denied` 不执行该写入 CAS，不产生 AgentRun、Grant、新状态或资源资格；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由 BP01 ADR 与并发 Fixture 决定，本路线图不预判。
- AgentRunSpawnRequest/Decision、AgentRunHandoffRequest/Decision 和 Tool CapabilityInvocation 分别建模；BP01 Blueprint 定义 AgentRunHandoffDecision 的 `child` 与 `successor` 模式和状态转换，v1 两种模式都只允许把责任交给 source 的直接 child，祖先、sibling、无关后代和跨分支目标必须拒绝。WorkOrderExecutionManifest 锁定允许模式，RuntimeCoordinationConformanceProfile 只声明和验证实现支持范围。
- WorkOrderControlCommand 控制整个 WorkOrder；AgentRunSubtreeControlCommand 只控制同 Tenant、同 WorkOrder 内的目标 AgentRun 及明确传播范围，绑定显式 ControlAuthority、OperationAuthorizationDecision 和 CAS/command sequence。来源 AgentRun 默认只能控制其后代；跨 Tenant、跨 WorkOrder、child 控制祖先或兄弟必须拒绝。子树命令不能恢复被 WorkOrderControlCommand 暂停或取消的子树；SystemSafetyInterventionDecision 的缩减结果优先于两类普通控制。
- AgentRuntime 可以不声明计划，也可以在 AgentStep 边界提交 AgentPlanTransitionRequest。applied initialize/replan 执行 state-update compare-and-write CAS：前者比较 expected-absent 并写入 generation=1 的 PlanRevision/current-plan slot，后者比较唯一 current generation 并写入后继 PlanRevision/current slot；denied 不执行该写入 CAS，也不写入 PlanRevision、generation 或 current slot。BP01 必须通过 ADR 与并发 Fixture 分别决定 denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence；本路线图不预判。AgentStepPlanBinding 将每一步连接到唯一当前计划节点；重规划不能删除历史事实，也不能扩大 WorkOrderExecutionManifest、当前 ExecutionGrantStatusSnapshot、Capability Grant、ExecutionPolicyBindingSetRevision 或 BudgetEnvelopeRevision。超出边界必须暂停当前 WorkOrder，并以带 WorkOrderContinuationRef 的新 WorkOrderAdmissionRequest 创建后继 WorkOrder 与新 WorkOrderExecutionManifest。
- role=child AgentRun 默认从父 AgentRun 的不可变 WorkspaceRevision source cut 开始；父 WorkspaceRevision 只能只读共享，写入发生在隔离 WorkspaceFork。WorkspaceSharingPolicy、WorkspaceMergePolicy 和冲突必须显式；只有 `merged` WorkspaceMergeDecision 执行 state-update compare-and-write CAS，比较目标 Workspace expected-current Revision 并原子写入新目标 Revision/current slot。denied 不执行写入 CAS 或写入新目标状态；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由 BP01 ADR 与并发 Fixture 决定。BP01 只定义 Workspace 与 AgentRun 产生的 ArtifactRevision 来源及 ArtifactPromotionRequest，不拥有 Artifact 核心状态机。
- ExecutionContextRevision 通过有序 ExecutionContextSourceRef 表达带来源、Budget 水位与 Revision 的受治理执行输入；Prompt 组装可以由 AgentRuntime 实现，但派发前必须生成 ModelInvocationSnapshot 或受数据策略约束的 ModelInputAttestation。Provider 完整响应或已观测部分流先形成 ModelInvocationOutputSnapshot；succeeded Outcome 必须引用 complete Snapshot，failed/cancelled 只有观测到部分输出时才引用 partial Snapshot，未观测输出或 unknown 不伪造可消费结果。
- Conversation、ConversationBranch、ConversationMessage，Workspace 与 WorkspaceRevision，AgentRun 临时 ExecutionContextRevision，以及可选长期 Memory 分层治理。ExecutionOriginRef 与 ExecutionResultRef 连接可选会话入口与执行结果；非会话入口不伪造 ConversationTurn。长期 Memory 不隐式成为所有 AgentRun 的共享事实。
- RecoveryCheckpoint 必须绑定 owning AgentRun 及其 WorkOrder 与 WorkflowRun 谱系、三类主体当前 ExecutionStatusRevision、单调 Checkpoint sequence、ExecutionContextRevision、条件性 ConversationHistoryRevision、当前 AgentExecutionPlanRevision、AgentPlanTransitionDecision sequence 与 AgentStepPlanBinding 水位、已知副作用、WorkspaceFork 及其物化 head WorkspaceRevision、ProviderBindingRevision 和 ProviderCheckpointRef；非会话或 Context 未消费历史时必须省略 ConversationHistoryRevision。captured Checkpoint 的 capture Lease/Fencing 必须等于 Ref 生成 Handle 时的状态来源；resume_anchor 保留被消费或成功迁移 Ref 的原始来源，另以 resume execution Lease/Fencing 表达恢复后的执行资格。恢复必须拒绝跨 AgentRun、来源错配或已被更高 sequence 取代的 RecoveryCheckpoint；旧 FencingToken 不能授权恢复后的状态写入或资源操作，但不单独使 Checkpoint 内容失效。跨 Binding 迁移必须由 ProviderStateMigrationRequest、OperationAuthorizationDecision 与 ProviderStateMigrationDecision 锁定 actor、payload、目标和幂等身份；BP04 迁移 ADR 与 BP01 恢复 ADR/Fixture 必须决定允许/成功路径由谁执行 A，以及 ProviderStateMigrationResult、RecoveryResumeDecision、ExecutionStatusTransitionDecision 和 RecoveryCheckpoint 等配对事实的事务边界，本路线图不指定 producer 或原子配对结论。拒绝不执行 A，不产生迁移资格或新状态；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由 BP01 ADR 与并发 Fixture 决定。获授权恢复流程仍必须依据 ReconciliationRecord 证据处理迁移结果、目标 ProviderBindingRevision、新 ProviderLease/FencingToken 和再次崩溃窗口；具体提交边界由上述 ADR 和故障 Fixture 验收。Record 本身不改变状态。不得重复已完成、`DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 的外部副作用。

### 扩展与模块生命周期

CapabilityPort 是扩展治理元模型；CapabilityPortRevision 由 CapabilityPortId、操作与 Schema、状态和结果语义、PlatformEvent、版本与自身 canonical Digest 唯一确定，不包含 ConformanceProfile 或包含它的 ContractRevision Digest，ContractManifest 只引用该身份。ConformanceProfile 独立锁定能力与预期行为；CapabilityPortProfileRef 将二者固化为 Provider 支持、Offering、解析、调用与 Conformance 共用的精确身份，ConformanceSuite 反向声明覆盖关系。ProviderDefinition 声明实现的精确 Port Revision，ProviderBindingRevision 声明支持的 CapabilityPortProfileRef，ProviderConformanceGate 只能验证同一身份链。一个不可变 ModulePackageRevision 可以交付零到多个 ProviderDefinition；Adapter、Importer、Renderer 和网关实现必须使用带作用域的具名角色，不是与 ProviderDefinition 并列的平台身份。ModuleInstallationRequest/Decision 与 InstalledModule、ModuleEnablementRequest 与 ModuleEnablementDecision、ProviderConfigurationRevision、ProviderBindingRevision、ProviderBindingActivationRequest 与 ProviderBindingActivationDecision、ProviderInstance 和 ProviderLease 是不同事实，不能共用身份或可变版本号。Blueprint 与 Contract 必须定义来源、ModuleManifest、能力声明、配置 Schema、权限、依赖、ConformanceProfile、状态所有权和 TrustProfile，并分别覆盖准入、安装、启用、解析、排空、升级、回滚、撤销、退役和移除生命周期。

ModulePackageRevision、ProviderConfigurationRevision、ProviderBindingRevision 和 SkillPackageRevision 的内容始终不可变。ModulePackageLifecycleDecision、ProviderBindingLifecycleDecision 与 SkillPackageLifecycleDecision 必须先以获授权、create-if-absent 的 `registered` 正向初态证明对象进入治理；没有 revoke 不能反向推导对象已经有效。`registered` 不授予测试/正式 Admission、安装、启用、配置 active、激活或运行资格。Module 与 Skill 的 install、upgrade、rollback 和 remove 分别由 ModuleInstallationDecision 与 SkillInstallationDecision 的不可变链表达，成功安装类决定产生新的 InstalledModule 或 InstalledSkill，remove 不删除历史。所有策略状态、安装、启用、配置生命周期和激活 Request 都绑定 OperationActorRef、payload Digest、OperationTargetRef 与幂等身份，对应 Decision 绑定同一 Request 与最终 OperationAuthorizationDecision；成功/状态变更结果执行 state-update compare-and-write CAS，比较适用 expected-absent/current 状态并写入新 State Revision、generation 或 current slot，denied 不执行该写入 CAS 或写入新状态。denied 是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由 BP01 ADR 与并发 Fixture 决定，本路线图不预判。ProviderLease 只能由 ProviderLeaseLifecycleDecision 通过 planned lease identity 授予、续期或终止，并在成功 grant/renew 时原子产生 FencingToken；ProviderInstance 与 SandboxAllocation 只能由 RuntimeResourceLifecycleDecision 创建、重连、排空、释放或清理。Module 或 ProviderConfiguration 撤销/退役会阻止新安装、Enablement、Activation、解析、Instance、Lease 与 Lease 续期，使既有资格失效，并要求 ProviderBindingLifecycleDecision 驱动现存 Binding 和资源排空；ReconciliationRecord 只提供收敛证据。Skill 撤销或退役会阻止安装与激活，并使现有 SkillActivationDecision 失效；恢复必须形成新 Revision。历史 Revision、Decision 和 Evidence 保留。

Module 交付平面与 Skill 内容平面必须分开：实现 SkillImportPort 的 SkillImporter ProviderDefinition 可以由 ModulePackageRevision 提供；被导入的 SkillImportRequest、SkillImportResult、SkillPackageRevision、SkillPackageLifecycleDecision、SkillPackageAdmissionDecision、SkillInstallationRequest、SkillInstallationDecision、InstalledSkill、SkillActivationRequest 和 SkillActivationDecision 是另一组受不可信内容策略约束的事实，不能与 Importer Module 或 ProviderBindingRevision 共用身份、生命周期或成熟度。只有 succeeded SkillImportResult 才原子产生 SkillPackageRevision；该 Revision 必须先由唯一最新 `registered` SkillPackageLifecycleDecision 纳入治理，SkillPackageAdmissionDecision 再消费该状态。ExtensionFreezeGate 验证 SkillImportPort 的获取、校验、解析、规范化和成功/失败结果矩阵，SkillInstallationRequest/Decision、InstalledSkill 与 SkillActivationDecision 由 Kernel 内容生命周期独立验证。

不同 BusinessApplication 的能力差异不通过复制内核或建立私有代码分支实现。`BusinessApplication -> ClientApplication -> Tenant -> Principal` 的复合谱系形成 platform、client_application、tenant 或 principal CapabilityScopeRef；CapabilityExposurePolicyStatusDecision 经最终授权产生唯一当前 active 策略，CapabilityExposurePolicyBindingSetRevision 对各层有效策略取交集。Module/Skill 安装、Enablement、ProviderConfiguration、Binding、Activation 与 Resolution 的目标作用域都必须与来源同谱系且相同或更窄。ModuleEnablementDecision、ProviderBindingActivationDecision 和 SkillActivationDecision 分别激活代码包、具体 Binding 与 Skill 内容，ExecutionCapabilityResolutionDecision 将其确定解析为 ExecutionCapabilitySetRevision。ProviderResolutionDecision 必须在调用时重验同一 CapabilityScopeRef、能力集合、当前策略链以及 ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision、ProviderBindingActivationDecision 与 SkillActivationDecision。用户自带 MCP Server 复用已准入 MCPClientAdapter，并以受治理 ExternalProviderServiceRef、Credential、ProviderConfigurationRevision 与 ProviderBindingRevision 表达连接；目标 ProviderConfigurationRevision 与 ProviderBindingRevision 绑定有效 CapabilityScopeRef：个人私有连接可以是 principal scope，Tenant 管理员授权的共享连接可以是 tenant scope。ExternalProviderServiceRef 的 identity、equivalence、visibility 与 cross-scope reuse 仍由 BP02 ADR 决定，不能据此默认共享或跨 scope 复用。用户自带 Skill 通过 SkillImportRequest、SkillPackageAdmissionDecision、SkillInstallationDecision 与作用域激活进入。任何缓存、去重、发现或共享都不能扩大 CapabilityScopeRef。准入后新增能力只进入后继 WorkOrder，撤销与安全缩减则立即阻止既有成员继续使用而不改写历史集合。

BP02 是 Artifact 核心状态机与 ArtifactDeliveryContract 的唯一 Blueprint 所有者。BP01 只提供 Workspace、AgentRun 与 CapabilityInvocation 来源并产生 ArtifactPromotionRequest；BP03 只定义 ArtifactScanDecision、数据策略和安全 Decision，作为 BP02 状态转换的前置输入。ArtifactDeliveryEligibilityDecision 以不可变后继链表达 eligible、denied、quarantined、withdrawn、expired 与 deleted；ArtifactDeliveryContract 每次都重验唯一最新状态，后续安全发现或保留期结束可以撤销交付资格而不改写 ArtifactRevision。

Kernel v1 的 PublicExtensionPortCandidate 仅限 ExtensionFreezeGate Witness Matrix 列明的边界。Artifact 与 ArtifactRevision 是平台事实，ArtifactDeliveryContract 属于 ApplicationFacingContract；ArtifactStorePort、CapabilityInvocationGateway、ArtifactDeliveryGateway 和 NetworkEgressGateway 保持 KernelInternalPort。后续若公开内部 Port，必须建立新的 PublicExtensionPortCandidate、独立计划、ConformanceProfile 和两个 IndependentRealThinImplementation。

Module 不能通过注册任意代码绕过 CapabilityInvocationGateway、NetworkEgressGateway、ArtifactStorePort、ArtifactDeliveryGateway、ArtifactDeliveryContract、PolicyDecision、Budget、CredentialGrant、PlatformEvent、RuntimeRecording 或其他适用运行事实。Module 只能提交受治理的 Artifact 写入或提升请求，不能直接写入正式 Object Storage 位置或自行形成正式交付；适用 Gate 在运行事实形成后再聚合 EvidenceBundle 与 EvidenceManifest，运行操作不反向依赖未来 Gate 证据。是否允许进程内加载必须由 TrustProfile 和 IsolationProfile 明确决定；ExtensionPortQualificationDecision 只形成 QualifiedExtensionPortCandidate，PublicExtensionPort 的兼容承诺只覆盖 KernelFreezeDecision 明确激活且由 ProviderConformanceGate 验证的精确 CapabilityPortProfileRef，不因 Module 可安装而自动成立。

Kernel v1 只用协议中立的 InteropProtocolRevisionRef、InteropSdkRevisionRef、InteropRoleBindingRevision、InteropPayloadMappingRevision 与 InteropTransportBindingRevision 治理 MCP 和 Agent Skills 的必要角色。A2A、ACP、AG-UI 与 A2UI 在 Kernel Freeze 后按场景分别建立 Module Blueprint、Module Contract、Conformance 与 Module 切片，不修改已冻结 KernelBaselineRevision；需要新增 PublicExtensionPort 时进入下一 Kernel Revision 的 Extension/Freeze 流程。它们不构成当前 Kernel Freeze 的前置条件，也不因共享互操作基元而自动形成兼容声明。

### 安全、多租户与数据治理

BusinessApplication 拥有商业 Entitlement，并通过有版本、有效期、作用域和撤销语义的 ExecutionGrant 授权一次 WorkOrderAdmissionRequest。Veronica 固化 ExecutionIntentSnapshot 和 ExecutionGrantSnapshot，作出 WorkOrderAdmissionDecision，并拥有 UsageSettlementScope、追加式 TechnicalUsageEntry 和 UsageFinalizationDecision；商业扣减与退款仍由 BusinessApplication 决定。拒绝路径绑定 WorkOrderAdmissionRequest 与 WorkOrderAdmissionDecision，接受路径进一步绑定 WorkOrder；晚到用量、重复准入、授权过期、执行中撤销和结算重放必须有确定结果。

- 明确 BusinessApplication、ControlPlane、Worker、AgentRuntime、Sandbox、ProviderInstance 和 ExternalProviderService 之间的信任区与身份传播边界。
- Tenant 隔离覆盖权威数据库、队列、Cache、Object Storage、Workspace、Sandbox、日志、RuntimeRecording 和运维访问，不能只依赖 API 过滤。
- Secret、Credential 与 CredentialGrant 分别治理；CredentialGrant 必须最小权限、短时并绑定 Tenant、OperationAuthorizationContextRef 与 OperationAuthorizationDecision。WorkOrder 操作进一步绑定 AgentRun，导入、安装、启用、激活、生命周期和对账等非 WorkOrder 操作绑定精确受治理 Request、Decision 或 Record，不伪造 AgentRun。模型、Tool、Skill 和 Sandbox 不直接读取平台主凭据。
- Prompt、模型输出、Tool 结果、SkillPackageRevision、Artifact 和外部内容均按不可信输入处理，并保留来源、PolicyDecision、ApprovalDecision 和必要的 ApprovalGrant。
- Principal 只能经 ControlAuthority、OperationAuthorizationDecision 和当前 active 的 ExecutionGrantStatusSnapshot 发送 WorkOrderControlCommand；由 Veronica 内部安全控制权威签发的 SystemSafetyInterventionDecision 独立建模，只能执行列明的 reduction-only 动作。ApprovalRequest 与 ApprovalDecision 必须绑定操作 payload Digest 及 OperationTargetRef；可复用时才产生带有效期和使用次数的 ApprovalGrant。
- PlatformEvent、RuntimeRecording、EvidenceBundle、日志和调试导出必须执行数据分级、字段级脱敏、Secret 检测、加密和访问审计；需要证明完整模型输入时，保存策略必须在加密 ModelInvocationSnapshot 和不可逆 ModelInputAttestation 之间明确选择。
- TechnicalUsageEntry 区分 original、correction 与 reversal，并绑定 UsageSettlementScope、TechnicalUsageSourceRef、计量维度、单位和有符号数量；外部能力来源必须绑定 ProviderBindingRevision，original 还绑定 ProviderUsageObservation 身份或 Digest；平台内部来源必须绑定一次精确 PlatformTechnicalOperationOccurrence 并省略 Provider 字段。correction/reversal 绑定 TechnicalUsageAdjustmentDecision 和更早的同范围同维度 Entry。同一观测或 Occurrence 幂等归一化，引用严格向后且无环，reversal 不超过尚未冲销贡献。只有 UsageSettlementScopeClosureDecision 证明全部 DispatchDisposition、CapabilityInvocationOutcome、PlatformTechnicalOperationOutcome、对账和等待窗口收敛后，UsageFinalizationDecision 才能使 SettlementEvidence 或 NoUsageAttestation 成立。
- 数据分级、区域约束、加密、保留、删除、导出和审计策略进入 Tenant 与 WorkOrder 准入；扩大数据范围或权限必须重新准入。
- CapacitySubjectRef、CapacityPolicyBindingSetRevision/CapacityAdmissionDecision、Budget、并发、公平调度和 Backpressure 同时限制 ClientApplication、Tenant、WorkOrder、AgentRun 子树和 ProviderBindingRevision，避免噪声租户耗尽共享容量；`admitted` 必须以跨容量桶 CAS 原子形成 CapacityReservation，调度、资源、Lease 或派发只消费仍有效且唯一附着的 Reservation，并由 CapacityReservationLifecycleDecision 确定释放或过期。容量资格和预留都不能替代预算、授权、Lease 或 Fencing。

### 控制面与运维边界

Veronica 是事实权威；ControlPlane 执行准入、调度、ProviderResolutionDecision、PolicyDecision 和 ExecutionStatusTransitionDecision。Worker、AgentRuntime、Sandbox 与 ProviderInstance 在各自 WorkerLease 或 ProviderLease 及 FencingToken 约束下操作，不能单独提升权限或覆盖平台事实。WorkerLeaseHeartbeatObservation 与 ProviderLeaseHeartbeatObservation 分别只输入 WorkerLeaseLifecycleDecision 与 ProviderLeaseLifecycleDecision，ProviderInstance 与 SandboxAllocation 的变化只由 RuntimeResourceLifecycleDecision 表达；ReconciliationRecord 只提供证据，状态收敛由相应 Decision、Disposition、Outcome 或 Receipt 的唯一后继完成。TransactionalOutboxEntry 不保存可变发布状态；OutboxPublishAttempt 使用 WorkerLease，DispatchDisposition 与 OutboxPublishReceipt 追加表达发布知识。InboxProcessingAttempt 也使用 WorkerLease，IdempotentInboxReceipt 的 `applied` 与全部 Veronica 权威变更及 TransactionalOutboxEntry 同事务提交。Cache、Presence 和 Wakeup 不承担权威状态。

Kernel v1 可以只实现单区域 DeploymentProfile，但 Blueprint 必须定义故障域、容量与排队、滚动升级、配置与密钥轮换、备份恢复、可观测性、告警和降级边界。Blueprint 先固定 Availability、RTO、RPO、排队时延和孤儿资源回收的测量口径及候选目标；RL00 使用独立校准实验形成锁定 ReliabilityProfile，再以分离的验收试验验证最终阈值。阈值变化会使原 Reliability EvidenceBundle 失效并要求重跑 RL00。EVAL00 只锁定任务质量、时延、成本和运维评价阈值，不反向修改 ReliabilityProfile。多区域是后续 DeploymentProfile，不得从单区域 EvidenceBundle 推导。

### 分层评价与竞争力证据

Kernel 语义与架构完整性、Contract authority/可执行性、Provider Conformance、Reliability、Security 和 Compatibility Evolution 分别由其适用审查或 Gate 验收；它们不以模型效果或任务得分替代。EvaluationGate 保留在 Kernel Freeze 后，专门验证锁定场景下的模型效果、任务完成率、Artifact 场景正确性、人工接管次数、端到端时延、模型与工具成本和产品运维效率；BP05 ADR 必须决定它由场景、正式 Module 或 Production Readiness 的哪个精确阶段消费，而不是把它恢复成 KernelFreezeGate 前置。恢复成功率、重复副作用数和资源清理由 ReliabilityGate 使用独立 ReliabilityProfile 验证；EvaluationGate 可以引用该结果作上下文，但不能重新定义阈值或合成一个替代性 Kernel 正确性总分。

场景/产品评价 Fixture、Evaluator、模型、Prompt、AgentRuntime、ProviderBindingRevision、数据集和环境必须可追溯，并定义重复次数、随机性、方差、模型漂移和端到端时延归因。DeterministicReferenceImplementation 用于确定性验证，IndependentRealThinImplementation 用于差异验证；任何单次演示、组件测试、Kernel Gate 结果或未锁定模型的公开分数都不能替代另一层评价结论。

### 模型选择与多模态边界

Model 不能被建模为 AgentRun 上一个可变的厂商模型字符串。Blueprint 与 Contract 必须区分模型 ProviderBindingRevision、ModelOfferingSnapshot、ModelRoleBindingSetRevision、ModelSelectionPolicyRevision，以及每次采样实际使用的 StepModelSelectionDecision 和与其一致的 ProviderResolutionDecision。

- BusinessApplication 通过 ExecutionIntent 提交能力、模态、质量、时延、成本、区域与数据策略要求，不直接控制 Provider 私有路由；
- WorkOrderExecutionManifest 固化已准入的 ExecutionCapabilitySetRevision、ModelRoleBindingSetRevision、ModelSelectionPolicyRevision、ProviderResolutionPolicyRevision、ExecutionPolicyBindingSetRevision 和 BudgetEnvelopeRevision；一个模型可以承担多个角色，一个角色也可以拥有多个候选；
- Tool 发现结果先形成绑定 ProviderBindingRevision、CapabilityPortProfileRef、Provider Tool 身份、Schema Digest、观测版本与时间、副作用分类和适用 ExternalProviderServiceRef 的 ToolOfferingSnapshot；任何身份、Schema、副作用分类、Port/Profile 或来源变化都产生新 Snapshot 并重新授权；
- ModelInvocationSnapshot 固化该次采样的角色、精确 ModelOfferingSnapshot、ProviderBindingRevision 与 CapabilityPortProfileRef、输入输出模态、ExecutionContextRevision、模型可见的 ToolOfferingSnapshot 集合、StepModelSelectionDecision、ProviderResolutionDecision 和选择理由；ModelInputAttestation 路径仍须保存这些非敏感绑定及输入与 Tool Schema Digest；
- 同一 AgentRun 只允许在预先准入的 ModelRoleBindingSetRevision 中于 AgentStep 边界切换。DispatchDisposition=not_dispatched 或 CapabilityInvocationOutcome=failed 且已证明无副作用时，可以按锁定策略 fallback；DispatchDisposition=possibly_dispatched 或 CapabilityInvocationOutcome=pending|unknown 时禁止换模型重发；
- 多模态输入输出使用受治理的 ContentPart、IANA Media Type、ArtifactRevision 或 BlobObjectRef 表达，由 Adapter 映射为 Provider 私有格式；RuntimeSession、Provider File ID、Provider Message ID 或缓存句柄不能成为跨 Provider 的平台事实。

新增未准入模型、扩大权限或数据处理范围必须重新准入并形成新的不可变执行绑定，不能原地修改正在执行的 AgentStep。

## ExtensionFreezeGate

ExtensionFreezeGate 前必须完成以下最小 Witness Matrix。具体框架和 ExternalProviderService 在后续 Architecture Decision Record 中选择并锁定版本，不能由本路线图提前选型。

每个提供 IndependentRealThinImplementation 的真实 ModulePackageRevision 及其非空 ProviderBindingProfilePairSetRevision 都必须先在不执行代码的 build/package 切片中冻结，并分别形成唯一最新 `registered` ModulePackageLifecycleDecision 与每个 Binding 的 ProviderBindingLifecycleDecision；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，集合本身不授予运行资格。每个 Pair 的 Binding 所属 ProviderDefinition 必须由目标 Package 声明；依赖包 Provider 必须独立完成自身 Lifecycle、Gate 与 Admission。ModuleTestAdmissionGate 必须锁定同一 PairSet 和精确 ModuleTestScenarioRevision；Extension Witness 场景还绑定 WitnessScenarioRevision。ModuleTestAdmissionDecision 只能消费 Gate 验证的相同输入，不得增加 Pair、服务或环境；之后还必须依次形成获授权的 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision，才能运行见证。Package 安装和启用不授予 Pair 资格。ProviderConformanceGate 必须把完整链和同一 Pair 纳入 EvidenceInputRefSetRevision；每个 passed Pair 形成 ProviderConformanceCoverageSetRevision 成员。任一 Binding、Profile、配置、信任、场景或外部服务来源变化都必须重新准入；测试链和 CoverageSet 只允许列明的测试流量，不能承载业务或生产流量，也不能替代 ModuleAdmissionDecision。

| PublicExtensionPortCandidate 的精确 `CapabilityPortProfileRef` | DeterministicReferenceImplementation | IndependentRealThinImplementation | 必须暴露并验证的差异 |
|---|---|---|---|
| AgentRuntimePort | DeterministicReferenceImplementation | 两个执行模型独立的 IndependentRealThinImplementation | RuntimeSession 与 ProviderCheckpointHandle 隔离、受治理 ProviderCheckpointRef 信封、暂停恢复、PlatformEvent 映射、Tool dispatch、`DispatchDisposition=possibly_dispatched` 与 `CapabilityInvocationOutcome=pending\|unknown` |
| ModelInvocationPort | DeterministicReferenceImplementation | 两个协议或实现独立的远程 IndependentRealThinImplementation | ProviderBindingRevision 与 ExternalProviderServiceRef 来源、来源一致的 ModelOfferingSnapshot、ModelRoleBindingSetRevision、文本与至少一种非文本模态、StepModelSelectionDecision、ProviderResolutionDecision 与 ModelInvocationOutputSnapshot、流式输出、ProviderUsageObservation 到 TechnicalUsageEntry 的归一化、限流、超时、错误归一化、取消与安全 fallback |
| RuntimeCoordinationConformanceProfile | AgentRuntimePort 的 DeterministicReferenceImplementation 与 role=root、role=child Fixture | 上述两个 AgentRuntime 分别运行 RuntimeCoordinationConformanceProfile | Spawn 与 Handoff、授权收缩、树 Budget、并发与深度限制、PlatformEvent 谱系、子树控制、RecoveryCheckpoint 与结果回传 |
| ToolInvocationPort | DeterministicReferenceImplementation | 原生 Tool Provider；锁定协议与 SDK Revision 的 MCPClientAdapter，加独立真实 MCP Server 和 Tool backend | ToolOfferingSnapshot、发现到模型可见 Schema 与 OperationAuthorizationDecision 的身份链、TOCTOU 拒绝、幂等、副作用、取消和结果归一化；EvidenceManifest 绑定 Server 实现 Revision、Transport、Capability 集合和后端状态模型 |
| SkillImportPort | SkillImportPort 的 DeterministicReferenceImplementation 与锁定的多来源 Skill Package Fixture corpus | 两个状态模型独立的 SkillImporter IndependentRealThinImplementation，运行同一 corpus | CapabilityScopeRef、来源、版本、校验、解析、规范化和 SkillImportResult；SkillInstallationDecision、InstalledSkill 与 SkillActivationDecision 由独立 Kernel 生命周期验证 |
| SandboxLifecyclePort | DeterministicReferenceImplementation | 两个隔离机制或控制模型独立的 IndependentRealThinImplementation | SandboxAllocation 与 ProviderLease、文件与进程、NetworkEgressGateway、失联、重连、销毁和清理 |

每组实现必须依次具有适用的唯一最新 `registered` Package/Binding 生命周期决定、ModuleTestAdmissionDecision、ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision，再由 ProviderConformanceGate 将这些运行资格输入、同一锁定 CapabilityPortProfileRef 和 ConformanceSuite 纳入 EvidenceInputRefSetRevision 后验证，并至少完成一次不修改内核领域模型的替换。每个 passed Pair 都进入 ProviderConformanceCoverageSetRevision；后续 ModuleAdmissionGate 和 formal 激活只能选择集合成员。Model Witness 还必须证明每次 ModelOfferingSnapshot、StepModelSelectionDecision、ProviderResolutionDecision、ModelInvocationOutputSnapshot 与 CapabilityInvocation 指向同一 ProviderBindingRevision、CapabilityPortProfileRef 和 ExternalProviderServiceRef 来源；fallback 必须形成新的来源一致证据链。若替换观察到框架私有对象泄漏、治理绕过或终态与副作用语义改变，GateResult 必须取值 `failed` 并回到 Blueprint 与 Contract 修正；只有缺少前置输入、环境或授权时 GateResult 才取值 `blocked`。

StructuralIndependenceProbe 不是 WitnessImplementation，DeterministicReferenceImplementation 也不能计入两个 IndependentRealThinImplementation。第二个实现可以共享公共 Contract、Harness 和标准协议 SDK，但不能共享 CapabilityPort Adapter、Provider 私有状态模型或同一后端控制路径；只换配置、模型名或 Endpoint 不算独立实现。见证不足的 PublicExtensionPortCandidate 保持 KernelInternalPort 或转为 ExperimentalExtensionPort。

## ReliabilityGate

至少覆盖：

- InvocationAttempt、OutboxPublishAttempt 与 PlatformTechnicalOperationOccurrence 三类派发主体的 DispatchDisposition 追加式知识链；InvocationAttempt 与 CapabilityInvocationOutcome、PlatformTechnicalOperationOccurrence 与 PlatformTechnicalOperationOutcome 分别形成 pending、succeeded、failed、cancelled、unknown 组合矩阵，并具有对应重试/对账规则；
- 重复请求、重复事件、响应丢失、限流、超时、乱序和部分流；
- Worker、Adapter、ProviderInstance、ExternalProviderService 和控制面重启；WorkerLease/ProviderLease 旧 FencingToken 写入拒绝；跨 Binding 时按 ProviderStateMigrationProfileRevision 形成 ProviderStateMigrationDecision。只有唯一、最新、已对账且 `succeeded` 的 ProviderStateMigrationResult 才携带并允许 RecoveryResumeDecision 消费目标 ProviderCheckpointRef 与目标状态 Digest；`failed` 或 `unknown` 禁止携带可被恢复消费的目标状态，unknown 继续对账；
- role=root 与 role=child 的 AgentRun 并发、子树取消、父子失败传播、孤儿 child AgentRun 回收和部分结果保留；
- Pause、Resume、Cancel、Deadline、Backpressure 和孤儿资源回收；
- ClientApplication、Tenant、WorkOrder、AgentRun 子树 CapacityPolicy 耗尽、公平调度、ProviderBindingRevision 容量不足、并发预留竞争、Reservation 重复附着/泄漏和持续 Backpressure；

## SecurityGate

至少覆盖：

- 跨 ClientApplication、Tenant 与 Principal 越权，以及 Conversation/History、缓存、队列、Object Storage、Workspace、Sandbox、RuntimeRecording、AuditRecord 和日志串读；
- CredentialGrant 泄漏、撤销、重放和错误作用域；
- 恶意 Prompt、模型输出、Tool 结果、SkillPackageRevision、Artifact 和外部内容；
- 数据分级、区域、加密、脱敏、保留、删除、导出和运维访问审计。

## CompatibilityEvolutionGate

至少覆盖：

- ProviderBindingRevision 升级、不同 ProviderBindingRevision 并存、ProviderConfigurationRevision 与密钥轮换、状态格式演进与失败回滚；
- Contract 向后兼容、未知字段/事件和消费者滞后。

ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 分别出具 GateResult、EvidenceBundle 和有效 EvidenceManifest，不能互相替代。任何 GateSubjectRef、EvidenceInputRefSetRevision、Profile、Suite、Dataset、Environment、阈值、脚本或结果变化都必须重跑对应 Gate；Repository ProjectControl 的验证或审查证据不能复用或改变 Veronica Contract Gate 证据。任何未证明的副作用、不可逆状态变更、锁漂移或 Contract authority gap 都会阻塞 Kernel Freeze。

## 计划中的仓库边界

| 目录 | 职责 |
|---|---|
| `spec/blueprint/` | 未来架构、边界、决策和验收标准的 canonical 根路径 |
| `spec/contract/` | 未来机器 Contract、Schema、OpenAPI、状态机、Fixture 和 ConformanceSuite 的 canonical 根路径；目录位置不形成 Contract authority 或 GateResult |
| `scripts/` | 非权威 Contract 校验和 Gate 工具 |
| 仓库根实现 workspace | Application 仍是独立阶段、GateSubject 和实现交付概念；不规定固定 `application/` 目录。语言原生源码目录、进程和实现拓扑只由后继 AP00 在锁定上游架构、契约、Gate、ApplicationDependencyLock 和技术栈输入后决定 |
| `modules/` | 后续可选 Provider、Importer 和 Adapter |

`spec/blueprint/`、`spec/contract/`、语言原生源码目录和 `modules/` 只在对应阶段创建，不为填充结构而提前创建占位资产。ApplicationDependencyLock 只锁定 Application 输入，不决定实现物理目录。

## 实施顺序

Veronica 按自身目标和治理边界从零设计。参考项目只用于识别可复用思想、风险和备选技术，不提供可直接复制的平台事实。

1. 固定项目目标、治理规则和边界；
2. 设计最小 Blueprint，明确 Extension Freeze Gate；
3. 形成并验收稳定内核所需 ContractRevision，通过 ContractArtifactGate；
4. 形成并通过 ApplicationDependencyLockGate 验证 ApplicationDependencyLock；
5. 让 Application 骨架绑定该 ApplicationDependencyLock，通过 ApplicationBaselineGate 和 StructuralIndependenceProbe；
6. 通过 PlatformIntegrationGate；先在不运行代码的 build/package 切片中构建并冻结 IndependentRealThinImplementation 的 ModulePackageRevision、ProviderDefinition、ProviderConfigurationRevision 和非空 ProviderBindingProfilePairSetRevision，形成唯一最新 `registered` Package/Binding 生命周期决定，再由独立准入切片形成绑定同一 PairSet 的 ModuleTestAdmissionDecision；随后依次完成测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 与调用时授权，最后让 ProviderConformanceGate 绑定完整运行资格链并运行替换测试，将 passed Pair 聚合为 ProviderConformanceCoverageSetRevision，再由 ExtensionPortQualificationDecision 形成 QualifiedExtensionPortCandidate；
7. 分别通过 ReliabilityGate、SecurityGate、CompatibilityEvolutionGate；KernelFreezeGate 再精确消费 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate 和上述三个 Gate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest，以及适用 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持与升级策略等冻结主体输入，由 KernelFreezeDecision 冻结 KernelBaselineRevision；场景/产品 EvaluationGate 不在该前置集合中；
8. 按独立 ContractRevision 和 ModuleAdmissionGate 对精确 ProviderConformanceCoverageSetRevision 逐个形成绑定其非空子集 ProviderBindingProfilePairSetRevision 的 ModuleAdmissionDecision，再为需要运行的正式 Module 依次形成绑定同一 formal ModuleAdmissionAuthorityRef 的全新安装、启用、配置 active 和激活链；依赖包 Provider 使用自身独立链。A2A、ACP、AG-UI 与 A2UI 在此阶段按场景分别建立 Module Blueprint、Module Contract、Conformance 与 Module 切片，不修改已冻结 KernelBaselineRevision；若协议能力需要新的 PublicExtensionPort，必须进入下一 Kernel Revision 的 Extension/Freeze 流程；
9. 由 DeploymentProfileQualificationGate 独立验证目标 DeploymentProfile；
10. 在上述 Kernel Freeze 后路径中，按 BP05 ADR 选择场景、正式 Module 或 Production Readiness 的精确消费点执行适用 EvaluationGate；该条件分支不是本清单的统一线性步骤，不成为全部后继路径的前置，也不产生 Kernel 正确性结论；
11. ProductionReadinessGate 通过 ProductionReadinessProfile 绑定 KernelBaselineRevision、指向精确 Application Revision 的 GateSubjectRef、ModuleAdmissionDecisionSet、ProviderBindingRevisionSet、ProviderConfigurationRevisionSet、FormalProviderActivationSetRevision、PolicyBindingSetRevision、CredentialAndKeyVersionSet、ProductionEnvironmentRevision、DeploymentProfileQualificationGate 的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest，以及容量和运维输入；每个生产 `(ProviderBindingRevision, CapabilityPortProfileRef)` 都必须逐项闭合到 ProviderConformanceCoverageSetRevision、针对该 Binding 所属 ModulePackageRevision 且其 ProviderBindingProfilePairSetRevision 包含同一 Pair 的正式 ModuleAdmissionDecision，并具有当前有效的 formal 安装、启用、配置 active 和激活链。依赖包 Provider 必须使用自身决定；只有 ModuleTestAdmissionDecision、CoverageSet 外 Pair、主包决定代替依赖包决定或测试 authority 安装的 Binding 必须拒绝。只有 BP05 ADR 将 Evaluation 消费点设为 Production Readiness 时，本阶段才额外消费对应 EvaluationGate 结果。产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest 后，才允许获授权主体形成 ProductionApprovalDecision；此前 formal 运行准备不得承载生产流量。

每项架构决策必须由 Veronica 的需求、约束和验证目标独立论证；不得整仓复制参考项目，也不得继承其私有对象、阶段编号、Gate 或成熟度结论。

## Kernel v1 冻结边界

只有同时满足以下条件，才允许冻结 Kernel v1：

- Blueprint 与 Contract 边界稳定，ContractArtifactGate 和 ApplicationDependencyLockGate 分别产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；
- ApplicationBaselineGate 与 PlatformIntegrationGate 分别产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；
- Kernel v1 WitnessScenarioRevision 能从 WorkOrderAdmissionDecision、role=root 与 role=child 的 AgentRun、PlatformEvent、CapabilityInvocation 和 PlatformTechnicalOperationOccurrence 到终态、UsageSettlementScopeClosureDecision 与 UsageFinalizationDecision 完整运行；SettlementEvidence 或 NoUsageAttestation 与已关闭 UsageSettlementScope 完整绑定，closure_deferred 或 usage_unresolved 不被伪装为零用量；
- 重复请求、响应丢失、进程重启和旧 FencingToken 写入不产生重复副作用，RecoveryResumeDecision 不会把未决副作用误判为可重试；
- StructuralIndependenceProbe 证明 ApplicationFacingContract、PublicExtensionPortCandidate、Fixture 和 ConformanceSuite 未暴露特定框架私有类型或标识；
- 五类 PublicExtensionPortCandidate 及 RuntimeCoordinationConformanceProfile 的真实实现先被构建和冻结，并具有唯一最新 `registered` Package/Binding 生命周期决定，再分别依次绑定有效 ModuleTestAdmissionDecision、测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 与调用时授权，并由 ProviderConformanceGate 以完整运行资格链对同一 `(ProviderBindingRevision, CapabilityPortProfileRef)` 身份验证；每个 passed Pair 进入 ProviderConformanceCoverageSetRevision。ExtensionFreezeGate 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，ExtensionPortQualificationDecision 形成精确 QualifiedExtensionPortCandidate 集合；
- ProviderBindingRevision 升级、旧 ProviderBindingRevision 并存、失败回滚和 Contract 兼容演进有 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；
- Provider 私有对象不进入平台事实、授权或 EvidenceBundle 语义；
- Tenant 隔离、CredentialGrant、CapacityPolicy/公平调度、数据保留与删除边界通过 SecurityGate；
- ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 分别产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest；场景/产品 EvaluationGate 明确排除在 Kernel Freeze 前置之外；
- EvidenceManifest 按 GateDefinitionRevision 绑定精确 GateSubjectRef、全部 Gate 输入、适用 typed Profile、Suite、Dataset、Environment 和结果 Digest；
- KernelFreezeGate 精确绑定 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest，以及适用 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略与升级策略；KernelFreezeDecision 再消费其 passed 结果与有效证据，冻结精确 KernelBaselineRevision，并将其中列明、已绑定精确 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate 激活为 PublicExtensionPort。

Kernel v1 冻结只承诺已列明公共 ConformanceProfile 的兼容边界，不代表所有模块已实现，不证明模型效果、任务质量、时延、成本、人工接管或产品运维结果，也不自动形成 ProductionApprovalDecision。场景/产品 Evaluation 在冻结后按 BP05 ADR 的精确消费阶段独立验收。
