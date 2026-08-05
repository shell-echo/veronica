# BP02 Extension、Provider、Module 与 Model

## 目标

定义可安装、可替换、可撤销的扩展模型，并明确 PublicExtensionPortCandidate 如何取得 Extension Freeze 资格，以及 Kernel Freeze 后成为 PublicExtensionPort 的条件。

## Scope

- 区分 CapabilityPort 扩展治理元模型、CapabilityPortId、CapabilityPortRevision、CapabilityPortProfileRef、CapabilityPortProfileSetRevision、ProviderBindingProfilePairSetRevision、ModulePackageRevision、ModuleInstallationRequest、ModuleInstallationDecision、InstalledModule、ModuleEnablementRequest、ModuleEnablementDecision、ProviderDefinition、ProviderConfigurationRevision、ProviderConfigurationLifecycleDecision、ProviderBindingRevision、ProviderBindingActivationRequest、ProviderBindingActivationDecision、ProviderInstance、ProviderLease、ProviderLeaseLifecycleDecision、ProviderResolutionPolicyRevision、ProviderResolutionDecision、SandboxAllocation 和 RuntimeResourceLifecycleDecision。
- 将提供 Skill Importer 的 Module 交付平面，与 SkillImportRequest、SkillImportResult、SkillPackageRevision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationRequest、SkillInstallationDecision、InstalledSkill、SkillActivationRequest、SkillActivationDecision 构成的受治理内容平面分开建模；同一 Import Request 只能形成一个终结 Result，只有 succeeded Result 才原子产生唯一 Package Revision。
- 为 ModulePackageRevision、ModuleTestAdmissionDecision、ModulePackageLifecycleDecision、ProviderDefinition、ModuleInstallationRequest/Decision、InstalledModule、ModuleEnablementRequest/Decision、ProviderConfigurationRevision、ProviderConfigurationLifecycleDecision、ProviderBindingRevision、ProviderBindingLifecycleDecision、ProviderBindingActivationRequest/Decision、ProviderInstance、ProviderLease、ProviderLeaseLifecycleDecision、ProviderResolutionDecision、SandboxAllocation、RuntimeResourceLifecycleDecision、SkillPackageRevision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationRequest/Decision、InstalledSkill 和 SkillActivationRequest/Decision 分别定义适用生命周期矩阵；ModulePackageLifecycleDecision、ProviderBindingLifecycleDecision 与 SkillPackageLifecycleDecision 的首个正向状态统一为 `registered`，由 `action=register` Request、最终授权和 create-if-absent CAS 产生。Decision 链首个结果才省略前序并取 sequence=1；先有 denied 时后续成功 registered 必须绑定前序并递增 sequence，但目标生命周期仍保持 expected-absent。`registered` 只证明内容进入治理，不授予 Admission、安装、启用、配置 active、激活或运行资格。Revision 内容不可变，安装、升级、回滚、移除、准入、撤销、退役、排空和传播只能由独立 Request/Decision 链表达。
- 消费 BP00 唯一定义的 CapabilityScopeRef 基础谱系与字段矩阵；作为能力暴露、安装、启用、配置、激活与解析生命周期的唯一 Blueprint owner，定义 CapabilityExposurePolicyRevision、CapabilityExposurePolicyStatusDecision、CapabilityExposurePolicyBindingSetRevision、ModuleEnablementDecision、ProviderBindingActivationDecision、SkillActivationDecision、ExecutionCapabilityResolutionDecision 和 ExecutionCapabilitySetRevision 的边界，使不同 ClientApplication、Tenant 与可选 Principal 能拥有互不泄漏的 ProviderDefinition、Binding、MCP Tool 与 Skill 集合。所有 install、enable、configure、bind、activate 与 resolve 转换都必须满足同一 CapabilityScopeRef 谱系且目标相同或更窄；ProviderConfigurationRevision 自身绑定作用域，supersede/revoke/retire 会立即阻止新解析与 Lease 续期并驱动既有资源排空。Business 用户接入自己的 MCP Server 时，只复用已准入 MCPClientAdapter 并创建作用域隔离的 ProviderConfigurationRevision、ExternalProviderServiceRef 与 ProviderBindingRevision；不能借配置入口上传未准入代码。BP03 只定义其安全、数据和隔离谓词。
- 定义五类 CapabilityPortRevision 的共同治理信封、错误与结果分类和版本规则；`agent_runtime`、`model_invocation`、`tool_invocation`、`skill_import`、`sandbox_lifecycle` 是 CapabilityPortId 的预留 canonical value，AgentRuntimePort、ModelInvocationPort、ToolInvocationPort、SkillImportPort、SandboxLifecyclePort 只是对应 Port family 标签，不是独立 Contract 类型。CapabilityPortRevision 不包含 ConformanceProfile，ConformanceProfile 反向绑定精确 Port Revision，CapabilityPortProfileRef 是二者唯一复合身份；ProviderDefinition、ProviderBindingRevision 和 ProviderConformanceGate 必须闭合到同一 CapabilityPortProfileRef，并分别定义五类 Port 的操作、状态机、副作用、取消、Backpressure、PlatformEvent 和对账语义。
- 定义 Port 操作路由矩阵：哪些操作形成 CapabilityInvocation 并经过 CapabilityInvocationGateway，哪些使用具名生命周期或控制命令；逐项绑定 OperationAuthorizationDecision、ProviderResolutionDecision、PolicyDecision、BudgetEnvelopeRevision/预算账本、CapacityPolicyBindingSetRevision、CapacityAdmissionDecision、当前有效且精确 attached 的 CapacityReservation/CapacityReservationLifecycleDecision、PlatformEvent、RuntimeRecording、可被 Gate 采集的不可变运行事实和副作用规则。EvidenceBundle 与 EvidenceManifest 由适用 Gate 事后聚合，不成为运行操作的前置输入。
- 作为唯一 Blueprint 所有者定义中性 Artifact 容器、候选 ArtifactRevision、ArtifactPromotionRequest、ArtifactDeliveryEligibilityDecision 与 ArtifactDeliveryContract 的核心状态机、操作、授权、版本和兼容语义；以不可变后继决定覆盖 eligible、denied、quarantined、withdrawn、expired 与 deleted，并让每次交付重验唯一最新状态。只消费 BP03 唯一定义的 ArtifactScanDecision，不重复定义其安全谓词。定义 ArtifactStorePort、ArtifactDeliveryGateway 和 NetworkEgressGateway 的 KernelInternalPort 边界。
- 定义 ExternalProviderServiceRef、ModelOfferingSnapshot、ModelRoleBindingSetRevision、ModelSelectionPolicyRevision、StepModelSelectionDecision、ToolOfferingSnapshot、多模态 ContentPart 与安全 fallback；ModelOfferingSnapshot 和 ToolOfferingSnapshot 均必须绑定来源 ProviderBindingRevision 与精确 CapabilityPortProfileRef，并在调用外部服务时绑定 ExternalProviderServiceRef。模型调用的 ProviderResolutionDecision 必须引用并执行同一 StepModelSelectionDecision，不能独立改选；Tool CapabilityInvocation 绑定授权时的精确 Snapshot。
- 定义进程内、进程外、ExternalProviderService 和隔离后端的 TrustProfile 与 IsolationProfile 接口。
- 为每个精确 CapabilityPortProfileRef 分类为 PublicExtensionPortCandidate、KernelInternalPort 或 ExperimentalExtensionPort；PublicExtensionPortCandidate 指定 DeterministicReferenceImplementation 与两个 IndependentRealThinImplementation。ExtensionPortQualificationDecision 只能形成绑定同一 CapabilityPortProfileRef、不可外部消费的 QualifiedExtensionPortCandidate，PublicExtensionPort 只能由 KernelFreezeDecision 激活。
- 定义 ModuleTestScenarioRevision、ModuleTestAdmissionGate 与 ModuleTestAdmissionDecision，使任何正式 Module Admission 前需要运行的 ModulePackageRevision 及其非空 ProviderBindingProfilePairSetRevision 只能在 Gate 验证的相同 Pair、ExternalProviderServiceRef 范围、环境、有效期和撤销条件内运行；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须分别等于 PairSet 的精确投影。Gate 与 Decision 都必须绑定 Package 唯一最新 `registered` ModulePackageLifecycleDecision，每个 Pair 的 Binding 所属 ProviderDefinition 必须由该 Package 声明；依赖包 Provider 必须以自身 Package 独立准入。Decision 不得扩大 Gate、EvidenceBundle 或 EvidenceManifest 的范围，任一 Binding、Profile、配置、信任、场景或外部服务来源变化都重新准入。Package 安装/启用不授予 Pair 资格；测试运行还必须依次形成 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、唯一最新 `registered` ProviderBindingLifecycleDecision、ProviderBindingActivationDecision 和调用时 OperationAuthorizationDecision；ProviderConformanceGate 的 EvidenceInputRefSetRevision 绑定完整链与同一 Pair，并对每个通过的 Pair 形成可聚合到 ProviderConformanceCoverageSetRevision 的成员证明。明确测试链和 CoverageSet 都不能替代 ModuleAdmissionDecision，也不能承载业务或生产流量。

## Non-goals

- 不选择或实现具体 Agent 框架、模型厂商、MCP Client、Skill Importer 或 Sandbox 后端。
- 不建立 Marketplace、商业计费或完整模块管理 UI。
- 不创建 Contract、Application 或模块实现。
- 不形成 ModuleTestAdmissionDecision、正式 ModuleAdmissionDecision 或任何生产准入结论。

## 权威输入与就绪绑定

- 必须消费已 `accepted` 且可消费的 BP00、BP01 AcceptanceRevision 与 BlueprintRevision Digest，以及本计划所在的干净 DispatchRevision。
- 上游 AcceptanceRevision 与 Digest：`PENDING_BP01_ACCEPTANCE`。存在占位符时保持 `planned`。

## 阶段与成熟度

只产生扩展模型 Blueprint Candidate，不形成依赖准入、Provider 可运行、协议兼容或稳定可插拔声明。

## 所有权边界

- `readiness_control`：仅补齐本计划的上游 AcceptanceRevision 与 Digest、将本计划及 `plans/README.md` 中 BP02 状态改为 `ready`，并更新 `STATUS.md` 中 BP02 当前状态字段。
- `dispatch_control`：仅本计划的派发状态字段、`plans/README.md` 中 BP02 状态和 `STATUS.md` 中 BP02 当前状态字段。
- `delivery_write`：`blueprint/docs/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/DECISIONS.md`。
- `control_closeout`：形成 DeliveryRevision 后，仅回写本计划 ProjectControlGateBindingSetRevision、风险记录、`plans/README.md` 中 BP02 状态和 `STATUS.md` 中 BP02 当前状态字段。
- `exception_control`：仅可回写本计划的失效输入、停止条件、ProjectControlGateResult、诊断证据、恢复条件、CorrectionRevision 和状态，以及 `plans/README.md` 与 `STATUS.md` 中 BP02 对应状态。
- `rollback_write`：仅可在 CorrectionRevision 已将 BP02 标为 `blocked` 后，按 `delivery_write` 白名单反转 BP02 的精确变更并形成 RollbackRevision。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 检查 ModulePackageRevision、ProviderDefinition、ModuleInstallationRequest/Decision、InstalledModule、ModuleEnablementRequest/Decision、ProviderConfigurationRevision、ProviderBindingRevision、ProviderBindingActivationRequest/Decision、ProviderInstance、ProviderLease、ProviderResolutionDecision、SandboxAllocation、SkillInstallationRequest/Decision 和 InstalledSkill 不能共用可变身份。安装、升级、回滚或移除形成带前序、sequence 与 CAS 的不可变 Request/Decision 链；成功安装类决定产生新的 InstalledModule 或 InstalledSkill，remove 不删除历史。ModulePackageLifecycleDecision、ProviderBindingLifecycleDecision 与 SkillPackageLifecycleDecision 必须分别以获授权 `registered` 正向初态证明对象已进入治理，缺少初始 Decision 不能按“尚未撤销”推导有效；撤销或退役后如需恢复必须形成新 Revision。ProviderConfigurationLifecycleDecision 的唯一最新 active 状态是激活、解析、Instance 与 Lease 的必要条件，supersede/revoke/retire 会使既有 Activation 失效并阻止 Lease 续期。ProviderLease 只能由 ProviderLeaseLifecycleDecision 授予、续期或终止；首次 grant 使用计划生成的 lease identity 并原子产生 ProviderLease 与初始 FencingToken。ProviderInstance 与 SandboxAllocation 只能由 RuntimeResourceLifecycleDecision 创建、重连、排空、释放或清理；创建 ProviderInstance 先产生不可运行的惰性身份，SandboxAllocation 创建和任何重连绑定当前有效 Lease/Token。grant、renew、create 与 reconnect 必须绑定最终 OperationAuthorizationDecision，只有 expire、release、revoke、drain 或 cleanup 等强制缩减可以使用列明的 reduction-only SystemSafetyInterventionDecision；全部结果还绑定精确 LifecycleTransitionRequest、前序状态、单调 generation 与 CAS。解析和执行必须同时验证 ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision 与 ProviderBindingActivationDecision 的精确当前链。SandboxAllocation 不复用 ProviderInstance、VM ID 或 Container ID。
- 检查 CapabilityPortRevision 的 canonical Digest 不反向包含最终 ContractRevision Digest；ConformanceProfile 与 ConformanceSuite 无依赖环，CapabilityPortProfileRef 唯一绑定精确 Port/Profile，ProviderDefinition 声明精确 Port Revision，ProviderBindingRevision 声明精确 CapabilityPortProfileRef，ModelOfferingSnapshot、ToolOfferingSnapshot、ProviderResolutionDecision、CapabilityInvocation、ProviderConformanceGate 与 EvidenceManifest 闭合到同一 `(ProviderBindingRevision, CapabilityPortProfileRef)` 身份链。
- 检查五类 CapabilityPortRevision 的每项操作都进入唯一的 CapabilityInvocationGateway 或具名命令路径，两者绑定当前有效、唯一附着到该精确目标的 CapacityReservationLifecycleDecision，并使授权、解析、容量、事件、RuntimeRecording、不可变运行事实与副作用语义完整且不存在默认绕过；适用 Gate 只能在这些事实形成后聚合 EvidenceBundle 与 EvidenceManifest。
- 检查 AgentRuntime、Module、ProviderInstance 与 Sandbox 的外连无法绕过 NetworkEgressGateway；Module 无法绕过 PolicyDecision、Budget、CredentialGrant、CapabilityInvocationGateway、ArtifactStorePort、ArtifactDeliveryGateway、ArtifactDeliveryContract、PlatformEvent、RuntimeRecording、Artifact 或其他适用运行事实，也不能直接写入正式 Object Storage 位置或自行形成正式交付。
- 检查各 PublicExtensionPortCandidate 与 QualifiedExtensionPortCandidate 都精确绑定同一 CapabilityPortProfileRef，IndependentRealThinImplementation 数量、实现独立性和未冻结分类明确；每个 KernelBaselineRevision 中同一 CapabilityPortProfileRef 恰好属于 KernelInternalPort、ExperimentalExtensionPort、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 或已激活 PublicExtensionPort 中的一种当前分类。Extension Freeze 只形成 QualifiedExtensionPortCandidate，Kernel Freeze 前不出现 PublicExtensionPort 或兼容承诺。
- 检查每个真实 IndependentRealThinImplementation 的 ModulePackageRevision 与非空 ProviderBindingProfilePairSetRevision 在不执行代码的 build/package 切片中先冻结；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，集合本身不授予运行资格。每个 Pair 的 Binding 所属 ProviderDefinition 必须由目标 Package 声明；依赖包 Provider 必须以其自身 Package、Lifecycle、Gate 和 Admission 独立闭合。ModuleTestAdmissionGate、EvidenceManifest 与 ModuleTestAdmissionDecision 必须绑定同一 PairSet 和 ModuleTestScenarioRevision，Decision 不得增加 Pair 或其他输入；ProviderDefinition、ProviderConfigurationRevision、TrustProfile、IsolationProfile、场景或 ExternalProviderServiceRef 漂移会使决定失效。ProviderConformanceGate 必须以同一 Pair 依次绑定测试 Admission、Installation、InstalledModule、Enablement、绑定同一 test ModuleAdmissionAuthorityRef 的 Configuration active、唯一最新 `registered` ProviderBindingLifecycleDecision、Activation、调用授权和场景的完整 EvidenceInputRefSetRevision，不能消费未经授权的运行结果。ProviderConformanceCoverageSetRevision 的每个成员必须同时绑定精确 Package、Pair、ModuleTestAdmissionDecision、passed ProviderConformanceGate、EvidenceManifest、EvidenceBundle 与 Digest；CoverageSet 不产生正式资格，ModuleAdmissionGate、ModuleAdmissionDecision 和 formal 激活只能覆盖其列明 Pair。
- 检查 CapabilityExposurePolicyStatusDecision 由 LifecycleTransitionRequest 和最终 OperationAuthorizationDecision 驱动，只有列明 reduction-only revoke 可以绑定 SystemSafetyInterventionDecision；CapabilityExposurePolicyBindingSetRevision 按 platform -> client_application -> tenant -> principal 当前有效策略链只取交集。Module/Skill Package、安装、Enablement、Configuration、Binding、Activation 与 Resolution 的每次作用域转换都满足同谱系且目标相同或更窄，跨 ClientApplication、跨 Tenant 和从 principal 向上提升的 Fixture 全部拒绝。ExecutionCapabilityResolutionDecision 只把有效 ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision、ProviderBindingActivationDecision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationDecision 与 SkillActivationDecision 共同允许的成员纳入 ExecutionCapabilitySetRevision。ProviderResolutionDecision 必须绑定同一 CapabilityScopeRef、能力集合、当前策略链和这些有效状态。租户自带 MCP 和 Principal 私有 Skill 在发现、缓存、调用、事件、用量和审计路径均不能跨作用域泄漏。
- 检查 SkillPackageRevision 必须先形成唯一最新 `registered` SkillPackageLifecycleDecision，SkillPackageAdmissionDecision 再绑定该状态；Admission 与获授权的 SkillInstallationDecision 是形成 InstalledSkill 的强制前置。Lifecycle 失效时 Admission、安装与激活资格随之失效，SkillImportResult 不授予注册、安装或激活资格。
- 检查 CapabilityExposurePolicyStatusDecision、ModuleInstallationRequest/Decision、ModuleEnablementRequest/Decision、ProviderConfigurationLifecycleDecision、ProviderBindingActivationRequest/Decision、SkillInstallationRequest/Decision 和 SkillActivationRequest/Decision 均沿用同一 Request 的 OperationActorRef、payload Digest、OperationTargetRef 与幂等身份；Decision 绑定对该精确 Request 作出的 OperationAuthorizationDecision，以及适用的前序 Decision、sequence 与 CAS。授权先绑定 Request 再形成 Decision，不能产生自引用；PolicyDecision、ApprovalDecision 或 ApprovalGrant 不能单独替代最终授权。
- 检查 ModelOfferingSnapshot 的 ProviderBindingRevision、CapabilityPortProfileRef 与 ExternalProviderServiceRef 来源可追溯，且与 StepModelSelectionDecision、ProviderResolutionDecision 和 CapabilityInvocation 一致；fallback 会形成新的来源一致证据链。
- 检查 ToolOfferingSnapshot 将发现结果、精确 CapabilityPortProfileRef、模型可见 Schema、OperationAuthorizationDecision、ProviderResolutionDecision 和 CapabilityInvocation 连接到同一不可变身份；Schema、Port/Profile、Binding、ExternalProviderServiceRef 或副作用分类变化会拒绝旧授权并形成新 Snapshot。
- 检查 Model 切换只发生在 AgentStep 边界；`DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 时禁止 fallback 重发。
- 确认未声明 MCP、Skill Package 或任何 ProviderConformanceGate 已通过。

## 证据

形成 DeliveryRevision 后，由 `control_closeout` 将 ProjectControlSliceAcceptanceGate 的 ProjectControlGateDefinitionRevision、passed ProjectControlGateResult、有效 ProjectControlEvidenceBundle 与 ProjectControlEvidenceManifest 组成单成员 ProjectControlGateBindingSetRevision，绑定 DispatchRevision、DeliveryRevision、ProjectControlEvidenceSubjectRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、身份与生命周期矩阵、CapabilityPort Witness Matrix、偏差与风险，才可在 AcceptanceRevision 中写入 `accepted` 并允许后继切片消费；ProjectControlGateResult 非 passed、集合不穷尽、审查存在阻塞发现或缺少授权时进入 `exception_control`。

## 停止条件

- 上游绑定未验收或漂移。
- 模块只能通过不受治理的任意进程内代码获得所需能力。
- Provider 私有 RuntimeSession、File ID、ProviderCursor、ProviderCheckpointHandle、VM ID 或 Container ID 必须直接进入平台事实，或 ProviderCheckpointRef 未将私有 Handle 归一化为绑定 ProviderBindingRevision、状态格式、作用域和 Digest 的受治理信封。
- PublicExtensionPortCandidate 无法指定两个状态模型独立的 IndependentRealThinImplementation，且未保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 真实 Provider Module 无法在正式 Module Admission 前通过通用受限测试准入且不扩大为业务或生产使用。
- ModelOfferingSnapshot、StepModelSelectionDecision、ProviderResolutionDecision 与 CapabilityInvocation 无法证明 ProviderBindingRevision、CapabilityPortProfileRef 或 ExternalProviderServiceRef 来源一致。
- CapabilityPortRevision、ConformanceProfile、ProviderDefinition、ProviderBindingRevision 与 ProviderConformanceGate 无法绑定同一身份链，或 Extension Freeze 会直接产生 PublicExtensionPort。
- ModulePackageRevision、ProviderConfigurationRevision、ProviderBindingRevision、SkillPackageRevision、InstalledModule 或 InstalledSkill 必须原地改变才能表达安装、升级、回滚、移除、撤销、退役或排空，或撤销传播无法收敛现有实例与租约。
- ProviderInstance、ProviderLease 或 SandboxAllocation 可以在缺少最终 OperationAuthorizationDecision、适用 SystemSafetyInterventionDecision、唯一 ProviderLeaseLifecycleDecision/RuntimeResourceLifecycleDecision 链或 CAS 的情况下创建、续期、重连、释放或清理。
- 动态 Tool 发现结果无法通过 ToolOfferingSnapshot 防止 Schema 或副作用分类 TOCTOU 漂移。
- CapabilityScopeRef、CapabilityExposurePolicyRevision 与 ExecutionCapabilitySetRevision 无法阻止不同 ClientApplication、Tenant 或 Principal 的 MCP、Tool 与 Skill 互相可见，或用户自带 MCP 必须运行未准入代码。
- ProviderConfigurationRevision 缺少精确 CapabilityScopeRef，作用域转换可以跨谱系或扩大，或配置撤销后既有 Activation、Instance 与 Lease 仍可继续解析、续期或执行。
- Artifact 核心状态机需要由 BP01 或 BP03 另行定义，Artifact 被误写为天然正式交付物，或 ArtifactDeliveryEligibilityDecision 无法绑定精确候选 ArtifactRevision、全部前置决定、唯一最新状态与撤销交付资格的后继链。
- 实际路径超出所有权白名单。

## Rollback

尚未进入 `delivery_write` 且未触发需要审计的异常时，可以撤销当前控制阶段的未提交修改。`delivery_write` 一旦产生修改并命中停止条件或输入失效，必须先形成 FailureSubjectRevision，再由 `exception_control` 形成 CorrectionRevision；之后才可由 `rollback_write` 在原 delivery 白名单内形成 RollbackRevision。已被下游消费的 AcceptanceRevision 必须由新的已索引回滚切片处理；不得删除失败证据或重写共享历史。

## 剩余风险

- 真实模型可能只公开可漂移别名，无法提供不可变底层版本。
- 不同 Module 供应链、配置和隔离模型可能迫使部分 PublicExtensionPortCandidate 保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 真实双实现见证依赖凭据、配额和外部环境，需在后续计划中提供替代证据路径。
