# BP05 Kernel v1 见证、冻结与后继 Evaluation 验收

## 状态

`planned`。BP04 尚未 `accepted`，精确 Git/BlueprintRevision/ADR 输入均未形成。

## 目标

聚合 BP00-BP04，形成可指导 Contract 的 Kernel v1 Blueprint Candidate、Witness Matrix 和架构完整性审查记录。

## Scope

- 固定 Kernel v1 的分层 Witness Matrix、目标 Extension witness、适用成熟度 Gate 与 Kernel Freeze 后场景/产品 Evaluation 的分阶段责任。分层矩阵可以引用一个或多个既有 WitnessScenarioRevision，但不要求为每层新建正式实体，也不预判场景组合 Schema。
- 将 Witness 覆盖拆成六层，每层只证明最小边界、故障和禁止替代关系：`Core` 覆盖准入、执行状态、事件与 Artifact 基础闭环；`Multi-agent` 覆盖 Spawn/Handoff、授权收缩、Context/Workspace 与父子结果边界；`Extension` 覆盖 BP02 目标 PublicExtensionPort 集合的真实差异、受限测试和替换；`Recovery` 覆盖派发不确定性、幂等、Fencing、Checkpoint、对账与恢复；`Isolation-Security` 覆盖第二 BusinessApplication、ClientApplication/Tenant/Principal 谱系、Credential、网络/文件/进程与数据边界；`Settlement-Usage` 覆盖技术操作与能力调用用量、调整、关闭、重开和最终结算。每层必须列出输入、事实链、故障、环境、预期结果、停止条件和对其他层的依赖。
- 禁止单一巨型 Witness 通过“被场景引用”替既有 200+ 候选对象证明 Kernel 纳入必要性。每个候选必须先通过 BP00 Kernel Admission Matrix 和适用责任计划的纳入审计；Witness 只验证被列明的最小义务，未覆盖对象必须删除、降级、延后或保持 blocked，不能用场景规模掩盖 authority gap。
- 只有 BP02 决定的目标 PublicExtensionPort 集合需要两个真实、实现与状态模型独立的薄实现和替换 Witness；非目标候选按 accepted Blueprint 保持内部、实验、移除或延后。Extension qualification 只形成后续冻结可消费的输入，正式兼容承诺仍由适用冻结决定形成。
- 明确 KernelFreezeGate 的前置 Gate 输入精确且穷尽为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 各自的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest；冻结主体输入还必须包含适用的 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略和升级策略。场景/产品 EvaluationGate 明确排除在该前置集合外。
- Extension 层消费 BP02 已接受的 compatibility qualification、minimum test execution admission 与 formal Module operational governance 分界。真实薄实现执行前必须锁定来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、销毁清理和证据追溯；测试证据不得扩大为业务/生产资格，也不得为了运行最小 Witness 而先验要求与兼容验证无关的完整 formal Module 运维生命周期。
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
- 将六层 Witness 的每项最小义务分别追溯到 BP00-BP04 的唯一 authority、输入、授权、状态、失败、证据和 Rollback 规则；跨层依赖显式列出，不能由一个巨型场景隐式兜底。
- 检查 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest 恰好构成 KernelFreezeGate 的前置 Gate 集合，并检查适用 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略和升级策略作为冻结主体输入完整绑定；场景/产品 EvaluationGate 不在该集合内。
- 检查 StructuralIndependenceProbe 不是 WitnessImplementation，DeterministicReferenceImplementation 不计入两个 IndependentRealThinImplementation；双真实实现要求只覆盖 BP02 已决定的目标 PublicExtensionPort 集合，非目标候选具有明确删除、降级、内部、实验或延后结果。
- 检查 Extension 层的 minimum test execution admission 对来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、销毁清理和证据追溯逐项 fail closed，并与 compatibility qualification 和 formal Module operational governance 分别记录范围、有效期、撤销、流量和禁止替代关系。
- 检查 CapabilityPortRevision、ConformanceProfile、CapabilityPortProfileRef、ProviderDefinition、ProviderBindingRevision、ModelOfferingSnapshot、ToolOfferingSnapshot、ProviderResolutionDecision、CapabilityInvocation、ProviderConformanceGate 和 EvidenceManifest 绑定同一身份链，且 CapabilityPortRevision canonical Digest 不与包含它的 ContractRevision 形成自环；ExtensionPortQualificationDecision 只形成精确绑定端口/Profile 对的 QualifiedExtensionPortCandidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 检查 ToolOfferingSnapshot 将发现、精确 CapabilityPortProfileRef、模型可见 Schema、ProviderResolutionDecision、OperationAuthorizationDecision 和 CapabilityInvocation 绑定到同一不可变身份，并覆盖动态 Tool TOCTOU 变化。
- 检查 `Multi-agent` 层只覆盖 Spawn/Handoff、授权收缩、Context/Workspace、父子状态和结果回传的最小义务；动态计划、会话历史或其他可选候选只有通过 BP00 Admission Matrix 后才进入适用 Witness，不因巨型场景引用而自动进入 Kernel。
- 检查 `Recovery` 层分别覆盖派发不确定性、幂等、Fencing、Checkpoint、迁移、对账和再次崩溃窗口，并保持未决副作用 fail closed；`Settlement-Usage` 层分别覆盖用量来源、调整、关闭/重开和最终结算，不能用恢复成功替代结算闭包或反向替代。
- 检查 `Core`、`Isolation-Security` 与其他层之间的共享事实只由唯一 Blueprint authority 定义；分层矩阵不创建新正式实体，不复制事实所有权，也不要求单次运行覆盖全部层。
- 检查 PlatformTechnicalOperationOccurrence/Outcome、CapabilityInvocation/Outcome、WorkerLeaseLifecycleDecision、OutboxPublishAttempt/Receipt、InboxProcessingAttempt/IdempotentInboxReceipt、ProviderLeaseLifecycleDecision、RuntimeResourceLifecycleDecision 与 ReconciliationRecord 覆盖最终操作授权、响应丢失、未知结果、旧 FencingToken、Inbox 同事务应用和资源回收；ReconciliationRecord 只提供证据，状态改变由对应 Decision/Disposition/Outcome/Receipt 唯一后继完成。UsageSettlementScopeClosureDecision 在全部派发、两类 Outcome、用量与调整等待窗口收敛前保持 deferred，`usage_unresolved` 或关闭后的晚到事实必须先重开，UsageFinalizationDecision 不能绕过最终授权或关闭水位。
- 检查评价追溯矩阵为每个结论列出 owner、输入 Profile、环境、阈值冻结时点、运行证据和禁止替代关系。Kernel 语义/架构完整性审查、ContractArtifactGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 和 Kernel Freeze 后的场景/产品 EvaluationGate 分别给出自身结论；场景 Evaluation 的任务质量、Artifact 场景正确性、时延、成本、接管和产品运维结果不得合成为 Kernel 正确性，Kernel 组件/契约/可靠性结果也不得伪装为模型或任务质量。EvaluationProfile 的重复/方差、模型漂移和端到端时延归因规则必须可执行；适用 ADR 必须唯一决定其场景、正式 Module 或 Production Readiness 消费阶段，不新增 Gate 类型。
- 检查所有 Contract 输入具有唯一 Blueprint authority，未决项不会被留给 Application 猜测。
- 检查正式 ModuleAdmissionDecision 后依次重新形成绑定同一 formal authority 的安装、启用、配置 active 与激活链；FormalProviderActivationSetRevision 与 ProductionReadinessProfile 逐项绑定当前有效链，拒绝测试 authority 记录，且 ProductionApprovalDecision 前不能承载生产流量。

## 证据

交付后记录精确 Git 交付 Commit、最终 BlueprintRevision identity + canonical Digest、本切片形成或消费的精确 ADR Decision Revision + canonical Digest、Kernel Freeze 精确前置/冻结主体输入矩阵、场景/产品 Evaluation 的 Kernel Freeze 后精确消费阶段 ADR、跨文档追溯矩阵、六层 Witness Matrix、候选删减/降级结果、分层评价矩阵、验证命令与结果、独立架构完整性审查、偏差和剩余风险。只有审查无阻塞发现、各层最小义务具有唯一 Blueprint authority 且没有巨型 Witness 兜底，BP05 才可标记 `accepted` 并允许规划 CT00。

## 停止条件

- 任一 BP00-BP04 未标记 `accepted`、Git 交付 Commit 缺失或绑定漂移。
- 任一 Witness 层依赖完整场景 Module 才能暴露 Kernel 边界，或必须由单一巨型 Witness 覆盖既有 200+ 候选对象才能成立。
- 目标 PublicExtensionPort 集合成员没有两个 IndependentRealThinImplementation，且无法从目标集合删除或降级；或非目标候选被错误要求以双实现证明保留。
- 真实薄实现无法通过带来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、销毁清理和证据追溯的最小测试执行准入，或必须依赖正式业务/生产流量才能完成见证。
- compatibility qualification、minimum test execution admission 与 formal Module operational governance 无法拆成有向无环依赖，或最小 Witness 被迫先完成无关的完整 formal Module 运维生命周期。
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
- 六层 Witness 的组合、运行次数与共享 Fixture 尚待 accepted Blueprint 决定；分层降低审查耦合，但不自动减少真实环境、故障注入和跨层追溯成本。
