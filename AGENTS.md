# Veronica 项目协作规则

## 适用范围

本文件适用于整个仓库。子目录可以通过自己的 `AGENTS.md` 增加更严格的规则，但不能降低根规则。

所有修改只发生在当前 Veronica 仓库。外部项目和既有资料只能作为非权威、只读的设计参考，不得成为 Veronica 的架构来源、契约事实或成熟度依据。

## Repository ProjectControl 权威域

`AGENTS.md` 是独立于 Veronica Blueprint、Contract 和 Application 的 Repository ProjectControl trust root。它只治理仓库 Revision、派发、范围、关闭和消费资格，不定义 Veronica 领域事实。当前 Repository ProjectControl Authority 是仓库所有者；授权必须在适用计划以及 ReadinessRevision 或 AcceptanceRevision 中记录主体、范围、来源和时间。Git Commit 提供不可变锚点，本地校验器只产生机械验证证据，独立只读审查只产生验收证据，三者都不能替代 Authority。

首个 BootstrapRevision 不能记录自身最终 Commit SHA；后继 ReadinessRevision 必须绑定该 Commit、稳定文件 Manifest、校验器 Digest、独立审查证据和仓库所有者授权，才可使 BP00 进入 `ready`。普通切片由 DispatchRevision 锁定派发输入，DeliveryRevision 冻结交付物，AcceptanceRevision 绑定 DeliveryRevision、完整 ProjectControl Gate/Evidence 集合、独立审查证据、剩余风险和仓库所有者授权后终止治理链并允许下游消费。ReadinessRevision 和 AcceptanceRevision 都由其所在 Git Commit 自然锚定，不记录自身 SHA，也不要求另一个消费决定、Ledger 或对审查结果继续审查。

首个 ReadinessRevision 形成前，PC00 可以在独立审查阻塞时执行受限 `bootstrap_correction`：它只能修改 PC00 所有权白名单内的治理文件，必须绑定前一 BootstrapRevision candidate、全部阻塞发现和精确修正范围，并形成新的 candidate。更早 candidate 保留为不可消费历史；只有最新 candidate 通过机械验证与独立审查后，`readiness_control` 才能选择并绑定它。首个 ReadinessRevision 形成后，该例外永久终止。

BP00-BP05 及后续仓库切片只能使用带 `ProjectControl` 前缀的 Gate、Result 和 Evidence 类型完成项目控制。无前缀 `GateDefinitionRevision`、`GateResult`、`EvidenceBundle`、`EvidenceManifest` 和各具名成熟度 Gate 属于 Veronica Contract 权威域，在相应 Contract 形成前不得实例化。两域都必须记录 `authority_domain`，禁止省略前缀、建立别名或把 `ProjectControlGateResult=passed` 转换成平台 GateResult、Blueprint 冻结、Contract 通过或生产成熟度。跨域只允许 ProjectControl 以 Commit、路径与 Digest 只读审查 Contract/Application Artifact；Contract 不导入 ProjectControl Schema。未来只有出现独立消费者、跨仓库治理、自动化派发或外部审计等真实需求时，才可通过独立 ADR 评估外部 ProjectControl；它不是预设目标或 Veronica Kernel 默认组成部分，且只能前向采用，不得追溯否定既有 Git Revision。

## 必读顺序

1. `AGENTS.md`
2. `README.md`
3. `TERMINOLOGY.md`
4. `ROADMAP.md`
5. `STATUS.md`
6. `REFERENCES.md`
7. `plans/README.md` 及当前切片计划
8. 对应层的 `AGENTS.md`、权威文档、ContractManifest、ModuleManifest、EvidenceManifest、适用 Gate 和 EvidenceBundle

## 文档职责

- `README.md`：长期稳定的项目介绍、总体架构和边界。
- `TERMINOLOGY.md`：项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract。
- `ROADMAP.md`：阶段顺序与阶段边界，不可直接作为实施任务。
- `STATUS.md`：当前已证明状态，不替代 GateResult 或 EvidenceBundle。
- `REFERENCES.md`：候选依赖、参考项目和协议入口，不形成选型或兼容承诺。
- `plans/`：唯一可派发的实施切片计划索引与执行记录。
- `blueprint/`：架构、领域边界、决策和验收标准。
- `contract/`：机器可执行契约、Fixture、ContractManifest 和 ConformanceSuite。
- `application/`：锁定指向精确 Blueprint Revision 的 GateSubjectRef 和 ContractRevision 后的实现与 EvidenceBundle。

## 变更控制

- 权威顺序固定为 Blueprint -> Contract -> ContractArtifactGate -> ApplicationDependencyLockGate -> Application -> ApplicationBaselineGate -> PlatformIntegrationGate -> Module build/package 与唯一最新 `registered` Package/Binding 生命周期决定 -> ModuleTestAdmissionGate 与绑定非空 `ProviderBindingProfilePairSetRevision` 的 ModuleTestAdmissionDecision -> 测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision=active、ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision -> ProviderConformanceGate、ProviderConformanceCoverageSetRevision 与替换测试 -> ExtensionFreezeGate 与 ExtensionPortQualificationDecision -> ReliabilityGate、SecurityGate、CompatibilityEvolutionGate、EvaluationGate -> KernelFreezeGate 与 KernelFreezeDecision -> 后续 Module build/package 与 `registered` 生命周期决定 -> ModuleTestAdmissionGate 与 ModuleTestAdmissionDecision -> 测试作用域安装、启用、配置 active、激活与调用时授权 -> ProviderConformanceGate 与 ProviderConformanceCoverageSetRevision -> ModuleAdmissionGate 与绑定 CoverageSet 子集 `ProviderBindingProfilePairSetRevision` 的 ModuleAdmissionDecision -> formal authority 的全新安装、启用、配置 active 与激活 -> 并行验收 DeploymentProfileQualificationGate -> ProductionReadinessGate -> ProductionApprovalDecision。依赖包可以进入供应链闭包，但依赖包中的 ProviderDefinition、Binding 或 Profile 不得借主包 Gate 获得资格，必须按其自身 ModulePackageRevision 独立完成对应生命周期、Gate 与准入链。
- Skill 内容平面独立遵循 SkillImportRequest/Result -> SkillPackageRevision -> 唯一最新 `registered` SkillPackageLifecycleDecision -> SkillPackageAdmissionDecision -> SkillInstallationDecision/InstalledSkill -> SkillActivationDecision；不得把 Import 成功、Module 准入或“尚未撤销”解释为 Skill 注册、安装或激活资格。
- 修改 Blueprint、Contract、Application 或 `modules/` 前，必须先在 `plans/README.md` 索引独立切片计划。
- 切片计划必须包含 Scope、Non-goals、权威输入及精确 Revision 与 Digest、阶段、所有权边界、验证、ProjectControlEvidenceBundle、ProjectControlEvidenceManifest、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、停止条件、Rollback 和剩余风险；若交付阶段另有平台 Gate，必须以无前缀类型单独列出，不能混用。
- `planned` 任务可以保留待上游验收后填写的绑定。`readiness_control` 只能补齐当前计划的权威绑定、Digest、`ready` 状态，以及 `plans/README.md` 和计划明确列明的 `STATUS.md` 字段；提交后形成包含全部输入、计划和索引的干净、不可变 ReadinessRevision。不存在 `HEAD`、工作树/暂存区有未绑定变更或计划内容发生变化时，不得派发。
- 正常执行阶段依次为 `readiness_control`、`dispatch_control`、`delivery_write` 和 `control_closeout`。`readiness_control`、`dispatch_control`、`control_closeout` 与 `exception_control` 只可更新计划明确列明的 `STATUS.md` 当前状态字段。`dispatch_control` 只能修改当前计划、`plans/README.md` 的派发状态和对应状态字段并形成 DispatchRevision；`delivery_write` 只能修改计划列明的交付物；形成 DeliveryRevision 后，只有机械验证通过、独立只读审查无阻塞发现且仓库所有者明确授权，`control_closeout` 才可修改该计划中的 ProjectControlGateBindingSetRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、风险记录、索引状态和对应状态字段，并在 AcceptanceRevision 中写入 `accepted`；单 Gate 切片也必须形成单成员集合。`exception_control` 可以中断正常阶段，但只能在当前计划、索引和对应状态字段中记录输入失效、停止条件、ProjectControlGateResult、诊断证据、恢复条件和状态转换，并形成 CorrectionRevision；不得修改交付物或其他权威输入。若 `delivery_write` 中途停止且交付路径有修改，必须先在原 delivery 白名单内形成不可消费的 FailureSubjectRevision，使工作树恢复干净，再进入 `exception_control` 并将任务标为 `blocked`。
- `rollback_write` 只能在 CorrectionRevision 已将任务标为 `blocked` 后，按原 delivery 白名单反转该切片的精确变更并形成 RollbackRevision；随后由 `exception_control` 记录回滚结果。已被下游消费的 AcceptanceRevision 必须使用新的已索引回滚切片，不能在原计划中回退。
- `ready` 或 `in_progress` 任务的 Scope、Non-goals、权威输入、验证、停止条件或 Rollback 发生变化时，原派发立即失效。交付路径尚无修改时由 `exception_control` 形成 CorrectionRevision 并退回 `planned`；交付路径已有修改时必须先形成 FailureSubjectRevision，再由 CorrectionRevision 标记为 `blocked`，完成 `rollback_write` 或建立新的已索引替代切片后方可重新就绪。
- 同一所有权边界同时只允许一个写任务。不得并行修改重叠文件。
- 发现权威缺口、锁漂移、`ProjectControlGateResult != passed`、ProjectControl Evidence 不完整、独立审查存在未关闭发现、仓库所有者未授权、适用平台 `GateResult != passed`、`DispatchDisposition=possibly_dispatched`、`CapabilityInvocationOutcome=pending|unknown` 或 `PlatformTechnicalOperationOutcome=pending|unknown` 副作用时，停止受影响的后继写入。任一 Result 为 `failed` 时记录未满足标准，为 `blocked` 时记录缺少的前置输入、环境或授权；两者都不能被后继消费，也不能跨 authority domain 替代。
- `readiness_control` 验证覆盖其开始时的干净上游或 Bootstrap Revision；`dispatch_control` 验证覆盖 ReadinessRevision；`delivery_write` 和 `control_closeout` 验证覆盖 DispatchRevision；`exception_control` 与 `rollback_write` 验证覆盖进入对应阶段前的最新干净 Revision。各阶段都必须合并基线到当前 `HEAD` 的已提交变更，以及工作树、暂存区和未跟踪文件，不能只使用单次 `git diff` 推导完整变更范围。DeliveryRevision 形成后，独立只读审查必须绑定其精确 Commit、路径与 Digest；`control_closeout` 只有在全部 required ProjectControl Gate passed、Evidence 完整、审查无阻塞发现且仓库所有者明确授权时，才可形成 AcceptanceRevision。AcceptanceRevision 是该切片的终止控制记录并可被下游直接消费；它不得记录自身 Commit SHA，也不需要后继消费决定或递归审计。提交后的机械验证失败或已记录输入漂移时，必须以 CorrectionRevision 阻塞下游。
- README、ROADMAP 或计划文字不能反向定义 Contract，也不能把目标描述提升为已实现事实。

## 成熟度

Blueprint Candidate、Contract Artifact Gate、Application Dependency Lock Gate、Application Baseline Gate、Platform Integration Gate、Extension Freeze Gate、Reliability Gate、Security Gate、Compatibility Evolution Gate、Evaluation Gate、Kernel Freeze、Module Admission、Deployment Profile Qualification、Production Readiness Gate 和 Production Approval 分别验收。任何 passed GateResult 只有同时具有有效 EvidenceBundle 和 EvidenceManifest 才可被下游消费；Schema 存在、单次调用成功、组件测试通过或参考项目具备某能力，都不能替代更高阶段的验收证据或正式 Decision。

Kernel v1 正式冻结前必须通过独立的 Extension Freeze Gate。DeterministicReferenceImplementation 和 StructuralIndependenceProbe 只能证明最小链路及边界洁净度，不能计作真实可替换性见证；每个精确 CapabilityPortProfileRef 的 PublicExtensionPortCandidate 必须有两个实现和状态模型相互独立的 IndependentRealThinImplementation，ExtensionFreezeGate 才能判定其满足条件，再由 ExtensionPortQualificationDecision 提升为绑定同一 CapabilityPortProfileRef、不可外部消费的 QualifiedExtensionPortCandidate。只有后续 KernelFreezeDecision 可以将该精确 QualifiedExtensionPortCandidate 激活为 PublicExtensionPort 并形成兼容承诺。若只能完成 DeterministicReferenceImplementation + 一个 IndependentRealThinImplementation，该候选必须保持 KernelInternalPort 或转为 ExperimentalExtensionPort。薄实现只覆盖用来暴露边界差异的最小能力，不等于提前完成全部业务模块。

任何正式 ModuleAdmissionDecision 形成前需要运行真实 Provider Module 时，必须先为 Package 与 Binding 形成唯一最新 `registered` 生命周期决定，再形成 ModuleTestAdmissionDecision；该决定只能消费 ModuleTestAdmissionGate 对同一精确 ModulePackageRevision、非空 ProviderBindingProfilePairSetRevision 及其精确 ProviderBindingRevisionSet/CapabilityPortProfileSetRevision 投影、ModuleTestScenarioRevision 产生的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest，不得扩大 Gate 验证范围。Pair 中每个 Binding 的 ProviderDefinition 必须由该精确 ModulePackageRevision 声明；依赖包 Provider 必须独立准入。任一 Binding、Profile、配置、信任、场景或外部服务来源漂移都必须重新准入。实际执行前还必须依次形成测试作用域的 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 和调用时 OperationAuthorizationDecision；Package 安装和启用只物化并开放包级后继资格，不授予任何 Pair 运行资格。ProviderConformanceGate 必须把完整链与同一 CapabilityPortProfileRef 纳入 EvidenceInputRefSetRevision，缺少任一步不得运行或 passed。每个 passed Pair 必须进入 ProviderConformanceCoverageSetRevision；该测试链和 CoverageSet 只能承载隔离的 Conformance、Extension Witness 或其他列明测试流量，不能替代 ModuleAdmissionDecision，也不能承载业务或生产流量。ModuleAdmissionGate 与 ModuleAdmissionDecision 只能覆盖 CoverageSet 列明的 Binding/Profile Pair；正式决定形成后，业务或生产候选必须依次重新形成绑定同一 formal ModuleAdmissionAuthorityRef 的安装、启用、配置 active 与激活链，测试 authority 记录不得复用，ProductionApprovalDecision 前不得承载生产流量。

## 外部依赖与协议

- 优先复用适用且成熟的框架能力，不重复实现已有的通用机制。
- 引入 package、源码、镜像、服务或 SDK 前，必须锁定版本并完成许可证、来源、安全、升级和供应链审查。
- 框架私有对象不得成为平台事实、ApplicationFacingContract、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 或 PublicExtensionPort。
- 协议规范 Revision、SDK Revision 与实现 Revision 分别锁定；Client、Server、Adapter、Importer、Renderer、Payload Mapping 和带作用域的网关角色分别治理。

## Git 与外部操作

- 保留用户已有修改，不覆盖无关工作。
- 本地提交需要用户明确授权；提交不代表允许 push。
- 未经明确授权，不执行 push、PR、部署、生产写入或外部发布。
