# BP02 Extension、Provider、Module 与 Model

## 状态

`planned`。BP01 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

定义可安装、可替换、可撤销的扩展模型，并明确 PublicExtensionPortCandidate 如何取得 Extension Freeze 资格，以及 Kernel Freeze 后成为 PublicExtensionPort 的条件。

## Scope

- 区分 CapabilityPort 扩展治理元模型、CapabilityPortId、CapabilityPortRevision、CapabilityPortProfileRef、CapabilityPortProfileSetRevision、ProviderBindingProfilePairSetRevision、ModulePackageRevision、ModuleInstallationRequest、ModuleInstallationDecision、InstalledModule、ModuleEnablementRequest、ModuleEnablementDecision、ProviderDefinition、ProviderConfigurationRevision、ProviderConfigurationLifecycleDecision、ProviderBindingRevision、ProviderBindingActivationRequest、ProviderBindingActivationDecision、ProviderInstance、ProviderLease、ProviderLeaseLifecycleDecision、ProviderResolutionPolicyRevision、ProviderResolutionDecision、SandboxAllocation 和 RuntimeResourceLifecycleDecision。
- 将提供 Skill Importer 的 Module 交付平面，与 SkillImportRequest、SkillImportResult、SkillPackageRevision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationRequest、SkillInstallationDecision、InstalledSkill、SkillActivationRequest、SkillActivationDecision 构成的受治理内容平面分开建模；同一 Import Request 只能形成一个终结 Result，只有 succeeded Result 才原子产生唯一 Package Revision。
- 为 ModulePackageRevision、ModuleTestAdmissionDecision、ModulePackageLifecycleDecision、ProviderDefinition、ModuleInstallationRequest/Decision、InstalledModule、ModuleEnablementRequest/Decision、ProviderConfigurationRevision、ProviderConfigurationLifecycleDecision、ProviderBindingRevision、ProviderBindingLifecycleDecision、ProviderBindingActivationRequest/Decision、ProviderInstance、ProviderLease、ProviderLeaseLifecycleDecision、ProviderResolutionDecision、SandboxAllocation、RuntimeResourceLifecycleDecision、SkillPackageRevision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationRequest/Decision、InstalledSkill 和 SkillActivationRequest/Decision 分别定义适用生命周期矩阵；ModulePackageLifecycleDecision、ProviderBindingLifecycleDecision 与 SkillPackageLifecycleDecision 的首个 `registered` 以及其他成功状态变更结果执行 state-update compare-and-write CAS，比较 expected-absent/current 状态并写入新生命周期状态/current slot。denied 不执行该写入 CAS 或写入新状态；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须分别消费 BP01 已接受 ADR 并由本切片生命周期并发 Fixture 验证，本计划不预判。`registered` 只证明内容进入治理，不授予 Admission、安装、启用、配置 active、激活或运行资格。Revision 内容不可变，安装、升级、回滚、移除、准入、撤销、退役、排空和传播只能由独立 Request/Decision 链表达。
- 消费 BP00 唯一定义的 CapabilityScopeRef 基础谱系与字段矩阵；作为能力暴露、安装、启用、配置、激活与解析生命周期的唯一 Blueprint owner，定义 CapabilityExposurePolicyRevision、CapabilityExposurePolicyStatusDecision、CapabilityExposurePolicyBindingSetRevision、ModuleEnablementDecision、ProviderBindingActivationDecision、SkillActivationDecision、ExecutionCapabilityResolutionDecision 和 ExecutionCapabilitySetRevision 的边界，使不同 ClientApplication、Tenant 与可选 Principal 能拥有互不泄漏的 ProviderDefinition、Binding、MCP Tool 与 Skill 集合。所有 install、enable、configure、bind、activate 与 resolve 转换都必须满足同一 CapabilityScopeRef 谱系且目标相同或更窄；ProviderConfigurationRevision 自身绑定作用域，supersede/revoke/retire 会立即阻止新解析与 Lease 续期并驱动既有资源排空。Business 用户接入自己的 MCP Server 时，只复用已准入 MCPClientAdapter 并创建作用域隔离的 ProviderConfigurationRevision、ExternalProviderServiceRef 与 ProviderBindingRevision；不能借配置入口上传未准入代码。BP03 只定义其安全、数据和隔离谓词。
- 明确 ProviderBindingActivationDecision 与 ProviderResolutionDecision 的首次激活/首次解析边界：首次 active 执行 state-update compare-and-write CAS，比较 expected-absent 激活状态并写入唯一 active current slot，同时锁定精确 Binding/Profile、Configuration active 状态、Enablement、ModuleAdmissionAuthorityRef、scope、用途和最终授权；并发首次激活只能形成一个当前有效 active 后继。ProviderResolution 只能消费已经成立且仍为唯一最新的 active 决定，不能在解析过程中隐式创建、修复或提升激活资格。首次激活 denied 不执行写入 CAS 或写入 active 状态；其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别由 BP01 的通用 ADR 约束和 BP02 的生命周期 Fixture 验证。
- 定义五类 CapabilityPortRevision 的共同治理信封、错误与结果分类和版本规则；`agent_runtime`、`model_invocation`、`tool_invocation`、`skill_import`、`sandbox_lifecycle` 是 CapabilityPortId 的预留 canonical value，AgentRuntimePort、ModelInvocationPort、ToolInvocationPort、SkillImportPort、SandboxLifecyclePort 只是对应 Port family 标签，不是独立 Contract 类型。CapabilityPortRevision 不包含 ConformanceProfile，ConformanceProfile 反向绑定精确 Port Revision，CapabilityPortProfileRef 是二者唯一复合身份；ProviderDefinition、ProviderBindingRevision 和 ProviderConformanceGate 必须闭合到同一 CapabilityPortProfileRef，并分别定义五类 Port 的操作、状态机、副作用、取消、Backpressure、PlatformEvent 和对账语义。
- 定义 Port 操作路由矩阵：哪些操作形成 CapabilityInvocation 并经过 CapabilityInvocationGateway，哪些使用具名生命周期或控制命令；逐项绑定 OperationAuthorizationDecision、ProviderResolutionDecision、PolicyDecision、BudgetEnvelopeRevision/预算账本、CapacityPolicyBindingSetRevision、CapacityAdmissionDecision、当前有效且精确 attached 的 CapacityReservation/CapacityReservationLifecycleDecision、PlatformEvent、RuntimeRecording、可被 Gate 采集的不可变运行事实和副作用规则。EvidenceBundle 与 EvidenceManifest 由适用 Gate 事后聚合，不成为运行操作的前置输入。
- 作为唯一 Blueprint 所有者定义中性 Artifact 容器、候选 ArtifactRevision、ArtifactPromotionRequest、ArtifactDeliveryEligibilityDecision 与 ArtifactDeliveryContract 的核心状态机、操作、授权、版本和兼容语义；以不可变后继决定覆盖 eligible、denied、quarantined、withdrawn、expired 与 deleted，并让每次交付重验唯一最新状态。只消费 BP03 唯一定义的 ArtifactScanDecision，不重复定义其安全谓词。定义 ArtifactStorePort、ArtifactDeliveryGateway 和 NetworkEgressGateway 的 KernelInternalPort 边界。
- 定义 ExternalProviderServiceRef、ModelOfferingSnapshot、ModelRoleBindingSetRevision、ModelSelectionPolicyRevision、StepModelSelectionDecision、ToolOfferingSnapshot、多模态 ContentPart 与安全 fallback；ModelOfferingSnapshot 和 ToolOfferingSnapshot 均必须绑定来源 ProviderBindingRevision 与精确 CapabilityPortProfileRef，并在调用外部服务时绑定 ExternalProviderServiceRef。模型调用的 ProviderResolutionDecision 必须引用并执行同一 StepModelSelectionDecision，不能独立改选；Tool CapabilityInvocation 绑定授权时的精确 Snapshot。
- 定义进程内、进程外、ExternalProviderService 和隔离后端的 TrustProfile 与 IsolationProfile 接口。
- 为每个精确 CapabilityPortProfileRef 形成候选分类，并通过 ADR 明确首个 Kernel 的目标 PublicExtensionPort 集合、消费者、稳定性必要性、差异证据、成本和排除理由。只有进入目标集合的精确 Profile 才要求 DeterministicReferenceImplementation 与两个实现及状态模型相互独立的 IndependentRealThinImplementation；未进入目标集合的候选必须按 accepted Blueprint/Contract 保持内部、实验、移除或延后，不能因名称存在、已有一个实现或延后状态获得 compatibility qualification、公共兼容承诺或成熟度。Extension qualification 只形成后继 Kernel Freeze 可消费的资格输入，公共兼容承诺仍只能由后续正式冻结决定形成。
- 消费 BP00 的 Kernel Core、Platform Governance、Post-freeze 与 Adapter-private-or-removed 四类候选能力归属，逐项说明它与 KernelInternalPort、ExperimentalExtensionPort、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 和 PublicExtensionPort 的不同维度：前者是架构责任与删减归属，后者是精确 Port/Profile 兼容分类。KernelInternalPort 只表示内核内部消费且不形成第三方兼容承诺，不得被“当前有一个实现”或“名称出现在根文档”自动提升；Adapter-private-or-removed 也不能被误写为平台 Port 分类。
- 明确区分三种责任：Extension compatibility qualification 证明目标 PublicExtensionPort 集合的真实差异与替换边界；minimum test execution admission 只为形成该证据开放受限、可销毁的测试执行；formal Module operational governance 只处理后继正式安装、启用、配置、激活、解析、运行和撤销。最小测试执行不得借“尚未正式准入”绕过安全边界，也不得被迫先完成与证明兼容无关的完整正式 Module 运维生命周期；三者的精确复用关系只能由本切片 Blueprint 和后续 Contract 决定，本计划不新增 PascalCase 类型或预判状态机。
- minimum test execution admission 必须锁定并验证来源与 Digest、许可证、供应链依赖闭包、Trust、Isolation、Credential、网络、文件、进程、资源上限、允许的测试流量、销毁与清理、停止/撤销条件及证据追溯。输入漂移必须重新准入；测试结果只服务列明的 compatibility/conformance evidence，不能扩大为业务或生产流量，也不能替代 formal Module operational governance。

## Non-goals

- 不选择或实现具体 Agent 框架、模型厂商、MCP Client、Skill Importer 或 Sandbox 后端。
- 不建立 Marketplace、商业计费或完整模块管理 UI。
- 不创建 Contract、Application 或模块实现。
- 不形成 ModuleTestAdmissionDecision、正式 ModuleAdmissionDecision 或任何生产准入结论。

## 权威输入与就绪绑定

- Repository ProjectControl 必须消费状态为 `accepted` 的 BP00、BP01 计划和精确 BP01 Git 交付 Commit：`PENDING_BP01_ACCEPTED_GIT_COMMIT`。
- Blueprint 内容必须消费精确累计 BlueprintRevision identity + canonical Digest：`PENDING_BP01_CUMULATIVE_BLUEPRINT_REVISION_IDENTITY_AND_CANONICAL_DIGEST`，以及本切片实际依赖的精确 ADR Decision Revision + canonical Digest：`PENDING_BP01_ADR_DECISION_REVISIONS_AND_CANONICAL_DIGESTS`。任一占位符存在时保持 `planned`；不得用 Git Commit 替代 Blueprint 或 ADR identity。

## 阶段与成熟度

只产生扩展模型 Blueprint Candidate，不形成依赖准入、Provider 可运行、协议兼容或稳定可插拔声明。

## 所有权边界

- 状态与记录：本计划、`plans/README.md` 和 `STATUS.md`。
- Blueprint 交付：`spec/blueprint/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。继续使用唯一 `README.md` 入口，不创建 `START_HERE.md`。
- 关闭记录：本计划、`plans/README.md` 和 `STATUS.md`，用于填写 Git 交付 Commit、验证结果、审查结论、偏差和剩余风险。
- 其他路径只读。

## 验证

- 运行 `plans/README.md` 的统一范围验证，逐项将完整路径并集与本计划所有权白名单比较。
- 检查 ModulePackageRevision、ProviderDefinition、ModuleInstallationRequest/Decision、InstalledModule、ModuleEnablementRequest/Decision、ProviderConfigurationRevision、ProviderBindingRevision、ProviderBindingActivationRequest/Decision、ProviderInstance、ProviderLease、ProviderResolutionDecision、SandboxAllocation、SkillInstallationRequest/Decision 和 InstalledSkill 不能共用可变身份。安装、升级、回滚、移除和其他状态变更成功结果执行 state-update compare-and-write CAS，比较 expected-absent/current 状态并写入新 State Revision、generation 或 current slot；denied 不执行写入 CAS 或写入新状态，其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，必须分别消费 BP01 已接受 ADR 并由本切片 Fixture 验证。成功安装类决定产生新的 InstalledModule 或 InstalledSkill，remove 不删除历史。ModulePackageLifecycleDecision、ProviderBindingLifecycleDecision 与 SkillPackageLifecycleDecision 必须分别以获授权 `registered` 正向初态证明对象已进入治理，缺少初始 Decision 不能按“尚未撤销”推导有效；撤销或退役后如需恢复必须形成新 Revision。ProviderConfigurationLifecycleDecision 的唯一最新 active 状态是激活、解析、Instance 与 Lease 的必要条件，supersede/revoke/retire 会使既有 Activation 失效并阻止 Lease 续期。ProviderLease 只能由 ProviderLeaseLifecycleDecision 授予、续期或终止；首次 grant 使用计划生成的 lease identity 并原子产生 ProviderLease 与初始 FencingToken。ProviderInstance 与 SandboxAllocation 只能由 RuntimeResourceLifecycleDecision 创建、重连、排空、释放或清理；创建 ProviderInstance 先产生不可运行的惰性身份，SandboxAllocation 创建和任何重连绑定当前有效 Lease/Token。grant、renew、create 与 reconnect 必须绑定最终 OperationAuthorizationDecision，只有 expire、release、revoke、drain 或 cleanup 等强制缩减可以使用列明的 reduction-only SystemSafetyInterventionDecision；状态变更结果还绑定精确 LifecycleTransitionRequest。解析和执行必须同时验证 ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision 与 ProviderBindingActivationDecision 的精确当前链。SandboxAllocation 不复用 ProviderInstance、VM ID 或 Container ID。
- 检查 CapabilityPortRevision 的 canonical Digest 不反向包含最终 ContractRevision Digest；ConformanceProfile 与 ConformanceSuite 无依赖环，CapabilityPortProfileRef 唯一绑定精确 Port/Profile，ProviderDefinition 声明精确 Port Revision，ProviderBindingRevision 声明精确 CapabilityPortProfileRef，ModelOfferingSnapshot、ToolOfferingSnapshot、ProviderResolutionDecision、CapabilityInvocation、ProviderConformanceGate 与 EvidenceManifest 闭合到同一 `(ProviderBindingRevision, CapabilityPortProfileRef)` 身份链。
- 检查五类 CapabilityPortRevision 的每项操作都进入唯一的 CapabilityInvocationGateway 或具名命令路径，两者绑定当前有效、唯一附着到该精确目标的 CapacityReservationLifecycleDecision，并使授权、解析、容量、事件、RuntimeRecording、不可变运行事实与副作用语义完整且不存在默认绕过；适用 Gate 只能在这些事实形成后聚合 EvidenceBundle 与 EvidenceManifest。
- 检查 AgentRuntime、Module、ProviderInstance 与 Sandbox 的外连无法绕过 NetworkEgressGateway；Module 无法绕过 PolicyDecision、Budget、CredentialGrant、CapabilityInvocationGateway、ArtifactStorePort、ArtifactDeliveryGateway、ArtifactDeliveryContract、PlatformEvent、RuntimeRecording、Artifact 或其他适用运行事实，也不能直接写入正式 Object Storage 位置或自行形成正式交付。
- 检查目标 PublicExtensionPort 集合具有逐项 ADR 理由、消费者与成本边界；只有目标集合成员要求两个真实独立薄实现和替换证据。非目标候选具有内部、实验、移除或延后结果，不因现有类型、单实现、组件测试或延后状态被提升；延后不产生 compatibility qualification、公共兼容承诺或成熟度，qualification 资格和后续正式冻结/兼容承诺保持分离。
- 检查 Extension compatibility qualification、minimum test execution admission 与 formal Module operational governance 的目标、输入、流量、有效期、撤销、证据和禁止替代关系分别闭合。最小测试矩阵逐项锁定来源、Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、销毁清理和证据追溯，证明输入漂移会重新准入、未授权结果不被消费、测试流量不能扩大为业务/生产；同时证明没有仅为运行薄见证而先验复制完整 formal Module 运维状态机，也没有发明未经 Blueprint 授权的新 PascalCase 类型。
- 检查 CapabilityExposurePolicyStatusDecision 由 LifecycleTransitionRequest 和最终 OperationAuthorizationDecision 驱动，只有列明 reduction-only revoke 可以绑定 SystemSafetyInterventionDecision；CapabilityExposurePolicyBindingSetRevision 按 platform -> client_application -> tenant -> principal 当前有效策略链只取交集。Module/Skill Package、安装、Enablement、Configuration、Binding、Activation 与 Resolution 的每次作用域转换都满足同谱系且目标相同或更窄，跨 ClientApplication、跨 Tenant 和从 principal 向上提升的 Fixture 全部拒绝。ExecutionCapabilityResolutionDecision 只把有效 ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision、ProviderBindingActivationDecision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationDecision 与 SkillActivationDecision 共同允许的成员纳入 ExecutionCapabilitySetRevision。ProviderResolutionDecision 必须绑定同一 CapabilityScopeRef、能力集合、当前策略链和这些有效状态。租户自带 MCP 和 Principal 私有 Skill 在发现、缓存、调用、事件、用量和审计路径均不能跨作用域泄漏。
- 检查 SkillPackageRevision 必须先形成唯一最新 `registered` SkillPackageLifecycleDecision，SkillPackageAdmissionDecision 再绑定该状态；Admission 与获授权的 SkillInstallationDecision 是形成 InstalledSkill 的强制前置。Lifecycle 失效时 Admission、安装与激活资格随之失效，SkillImportResult 不授予注册、安装或激活资格。
- 检查 CapabilityExposurePolicyStatusDecision、ModuleInstallationRequest/Decision、ModuleEnablementRequest/Decision、ProviderConfigurationLifecycleDecision、ProviderBindingActivationRequest/Decision、SkillInstallationRequest/Decision 和 SkillActivationRequest/Decision 均沿用同一 Request 的 OperationActorRef、payload Digest、OperationTargetRef 与幂等身份；Decision 绑定对该精确 Request 作出的 OperationAuthorizationDecision。成功状态变更结果执行 state-update compare-and-write CAS，比较适用 expected-absent/current 状态并写入新状态/current slot；denied 不执行写入 CAS 或写入新状态，其是否执行 compare-only expected-current check，以及是否进入、如何排序 Decision audit sequence，分别消费 BP01 已接受 ADR。授权先绑定 Request 再形成 Decision，不能产生自引用；PolicyDecision、ApprovalDecision 或 ApprovalGrant 不能单独替代最终授权。
- 检查 Provider 首次激活 Fixture 覆盖 expected-absent 成功、先 denied 后重新请求、同一目标并发 active、不同 payload 复用幂等身份、Configuration/Enablement/AuthorityRef 在决策前漂移和 active 后撤销；每次 ProviderResolution 都必须证明其消费的是同一 Binding/Profile/scope 下唯一最新且仍有效的 active 决定，不允许首次解析隐式激活。active 执行 state-update compare-and-write CAS 并写入唯一 active current slot；denied 不执行该写入 CAS 或写入 active 状态。denied 的 compare-only expected-current check 与 Decision audit sequence 必须作为两个独立问题遵循 BP01 已接受 ADR，BP02 不另造冲突规则。
- 检查 Kernel Core、Platform Governance、Post-freeze 与 Port/Profile 兼容分类分别完整且不互相推导；KernelInternalPort 的消费者、可见范围、替换责任和禁止兼容承诺明确，任何对外分类变化只能走 Extension/Freeze 链。
- 检查 ModelOfferingSnapshot 的 ProviderBindingRevision、CapabilityPortProfileRef 与 ExternalProviderServiceRef 来源可追溯，且与 StepModelSelectionDecision、ProviderResolutionDecision 和 CapabilityInvocation 一致；fallback 会形成新的来源一致证据链。
- 检查 ToolOfferingSnapshot 将发现结果、精确 CapabilityPortProfileRef、模型可见 Schema、OperationAuthorizationDecision、ProviderResolutionDecision 和 CapabilityInvocation 连接到同一不可变身份；Schema、Port/Profile、Binding、ExternalProviderServiceRef 或副作用分类变化会拒绝旧授权并形成新 Snapshot。
- 检查 Model 切换只发生在 AgentStep 边界；`DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 时禁止 fallback 重发。
- 确认未声明 MCP、Skill Package 或任何 ProviderConformanceGate 已通过。

## 证据

交付后记录精确 Git 交付 Commit、累计 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、目标 PublicExtensionPort 集合决定与排除理由、身份与生命周期矩阵、CapabilityPort Witness Matrix、compatibility qualification/minimum test execution/formal Module governance 责任矩阵、最小测试安全控制与证据追溯矩阵、验证命令与结果、独立架构审查、偏差和剩余风险。审查存在阻塞发现时状态保持 `blocked`，不得标记 `accepted`。

## 停止条件

- 上游绑定未验收或漂移。
- 模块只能通过不受治理的任意进程内代码获得所需能力。
- Provider 私有 RuntimeSession、File ID、ProviderCursor、ProviderCheckpointHandle、VM ID 或 Container ID 必须直接进入平台事实，或 ProviderCheckpointRef 未将私有 Handle 归一化为绑定 ProviderBindingRevision、状态格式、作用域和 Digest 的受治理信封。
- 目标 PublicExtensionPort 集合无法逐项证明稳定兼容必要性和两个状态模型独立的 IndependentRealThinImplementation，且无法从目标集合移出并明确为内部、实验、移除或延后候选。
- minimum test execution admission 无法与 formal Module operational governance 分离，或必须绕过来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、销毁清理和证据追溯才能运行真实薄见证。
- ModelOfferingSnapshot、StepModelSelectionDecision、ProviderResolutionDecision 与 CapabilityInvocation 无法证明 ProviderBindingRevision、CapabilityPortProfileRef 或 ExternalProviderServiceRef 来源一致。
- CapabilityPortRevision、ConformanceProfile、ProviderDefinition、ProviderBindingRevision 与 ProviderConformanceGate 无法绑定同一身份链，或 Extension Freeze 会直接产生 PublicExtensionPort。
- ProviderResolution 可以在缺少唯一最新 active ProviderBindingActivationDecision 时隐式首次激活，首次激活无法区分 expected-absent、denied audit 和当前有效状态，或并发请求可形成多个 active 后继。
- KernelInternalPort 与 Kernel Core/Platform Governance/Post-freeze 责任分类互相替代，或一个内部实现、根文档术语和组件测试足以形成外部兼容承诺。
- ModulePackageRevision、ProviderConfigurationRevision、ProviderBindingRevision、SkillPackageRevision、InstalledModule 或 InstalledSkill 必须原地改变才能表达安装、升级、回滚、移除、撤销、退役或排空，或撤销传播无法收敛现有实例与租约。
- ProviderInstance、ProviderLease 或 SandboxAllocation 可以在缺少最终 OperationAuthorizationDecision、适用 SystemSafetyInterventionDecision、唯一 ProviderLeaseLifecycleDecision/RuntimeResourceLifecycleDecision 链或 CAS 的情况下创建、续期、重连、释放或清理。
- 动态 Tool 发现结果无法通过 ToolOfferingSnapshot 防止 Schema 或副作用分类 TOCTOU 漂移。
- CapabilityScopeRef、CapabilityExposurePolicyRevision 与 ExecutionCapabilitySetRevision 无法阻止不同 ClientApplication、Tenant 或 Principal 的 MCP、Tool 与 Skill 互相可见，或用户自带 MCP 必须运行未准入代码。
- ProviderConfigurationRevision 缺少精确 CapabilityScopeRef，作用域转换可以跨谱系或扩大，或配置撤销后既有 Activation、Instance 与 Lease 仍可继续解析、续期或执行。
- Artifact 核心状态机需要由 BP01 或 BP03 另行定义，Artifact 被误写为天然正式交付物，或 ArtifactDeliveryEligibilityDecision 无法绑定精确候选 ArtifactRevision、全部前置决定、唯一最新状态与撤销交付资格的后继链。
- 实际路径超出所有权白名单。

## Rollback

提交前可以撤销本切片未提交修改。提交后使用新的显式 Commit 回滚；若 BP02 已被后继计划引用，则必须建立新的已索引回滚切片，不删除失败证据或重写共享历史。

## 剩余风险

- 真实模型可能只公开可漂移别名，无法提供不可变底层版本。
- 不同 Module 供应链、配置和隔离模型可能迫使部分 PublicExtensionPortCandidate 保持 KernelInternalPort 或 ExperimentalExtensionPort。
- 真实双实现见证依赖凭据、配额和外部环境，需在后续计划中提供替代证据路径。
- 目标集合的稳定性收益必须覆盖双实现、凭据、环境和长期兼容成本；无法证明收益的候选应删除、降级或延后，而不是由既有清单默认保留。
