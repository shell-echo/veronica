# Veronica 项目协作规则

## 适用范围

本文件适用于整个仓库。子目录可以通过自己的 `AGENTS.md` 增加更严格的规则，但不能降低根规则。

所有修改只发生在当前 Veronica 仓库。外部项目和既有资料只能作为非权威、只读的设计参考，不得成为 Veronica 的架构来源、契约事实或成熟度依据。

## Repository ProjectControl 权威域

`AGENTS.md` 是独立于 Veronica Blueprint、Contract 和 Application 的仓库协作规则。仓库所有者负责授权本地提交与外部操作；Git Commit 负责保存不可变历史。Repository ProjectControl 只管理计划、修改范围、验证记录、审查结论和当前状态，不定义 Veronica 领域事实。

仓库不要求仓库专用校验脚本、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。每个实施切片使用标准 Git 命令、与变更相关的测试或文档检查，并在计划中记录实际结果、偏差和剩余风险。跨领域、共享契约、安全、可靠性或不可逆变更需要独立审查；低风险文档维护可以由提交者自检。

PC00 和 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 是历史 Bootstrap 记录，不是当前流程模板。PC01 之后的仓库验证记录不能转换成平台 GateResult、Blueprint 冻结、Contract 通过或生产成熟度。无前缀 `GateDefinitionRevision`、`GateResult`、`EvidenceBundle`、`EvidenceManifest` 和各具名成熟度 Gate 仍只属于 Veronica Contract 权威域。

## 必读顺序

1. `AGENTS.md`
2. `README.md`
3. `docs/README.md`
4. `docs/TERMINOLOGY.md`
5. `docs/ROADMAP.md`
6. `STATUS.md`
7. `docs/REFERENCES.md`
8. `plans/README.md` 及当前切片计划
9. 对应层的 `AGENTS.md`、权威文档、ContractManifest、ModuleManifest、EvidenceManifest、适用 Gate 和 EvidenceBundle

## 文档职责

- `AGENTS.md`：仓库协作规则，独立于 Veronica Blueprint、Contract 和 Application。
- `README.md`：长期稳定的项目介绍、总体架构和边界。
- `STATUS.md`：当前已证明状态，不替代 GateResult 或 EvidenceBundle。
- `docs/README.md`：文档索引与权威等级说明，不定义领域事实或成熟度。
- `docs/TERMINOLOGY.md`：项目级规范命名与最低语义边界，不替代 Blueprint 或 Contract。
- `docs/ROADMAP.md`：阶段顺序与阶段边界，不可直接作为实施任务。
- `docs/REFERENCES.md`：候选依赖、参考项目和协议入口，不形成选型或兼容承诺。
- `plans/`：唯一可派发的实施切片计划索引与执行记录。
- `spec/blueprint/`：未来架构、领域边界、决策和验收标准的 canonical 根路径。
- `spec/contract/`：未来机器可执行契约、Fixture、ContractManifest 和 ConformanceSuite 的 canonical 根路径；目录位置本身不形成 Contract authority 或 GateResult。
- Application：独立成熟度阶段、GateSubject 和实现交付概念。仓库根是未来实现 workspace；不规定固定 `application/` 物理目录，语言原生源码目录只能由后继 AP00 在锁定上游架构、契约、Gate 和技术栈输入后决定，ApplicationDependencyLock 不决定物理目录。
- `modules/`：后续独立构建、治理和准入的可选 Module 生命周期资产。

根 `AGENTS.md`、`README.md`、`STATUS.md` 保持在仓库根目录；`plans/`、`spec/` 和 `modules/` 保持顶层生命周期资产，不移入 `docs/`。项目说明继续位于 `docs/`。目录位置不决定权威性；每份文档或资产只能承担上述职责，并继续遵守 Blueprint -> Contract -> Application 的权威顺序。Application 没有同名固定顶层目录，不改变其独立阶段、GateSubject、实现交付责任或任何成熟度 Gate。

## 变更控制

- 权威顺序固定为 Blueprint -> Contract -> ContractArtifactGate -> ApplicationDependencyLockGate -> Application -> ApplicationBaselineGate -> PlatformIntegrationGate -> Module build/package 与唯一最新 `registered` Package/Binding 生命周期决定 -> ModuleTestAdmissionGate 与绑定非空 `ProviderBindingProfilePairSetRevision` 的 ModuleTestAdmissionDecision -> 测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision=active、ProviderBindingActivationDecision 与调用时 OperationAuthorizationDecision -> ProviderConformanceGate、ProviderConformanceCoverageSetRevision 与替换测试 -> ExtensionFreezeGate 与 ExtensionPortQualificationDecision -> ReliabilityGate、SecurityGate、CompatibilityEvolutionGate -> KernelFreezeGate 与 KernelFreezeDecision -> 后续 Module build/package 与 `registered` 生命周期决定 -> ModuleTestAdmissionGate 与 ModuleTestAdmissionDecision -> 测试作用域安装、启用、配置 active、激活与调用时授权 -> ProviderConformanceGate 与 ProviderConformanceCoverageSetRevision -> ModuleAdmissionGate 与绑定 CoverageSet 子集 `ProviderBindingProfilePairSetRevision` 的 ModuleAdmissionDecision -> formal authority 的全新安装、启用、配置 active 与激活 -> 并行验收 DeploymentProfileQualificationGate -> ProductionReadinessGate -> ProductionApprovalDecision。场景/产品 EvaluationGate 不属于 KernelFreezeGate 的前置；它保留在 Kernel Freeze 后的场景、正式 Module 或 Production Readiness 消费路径，精确消费阶段由 BP05 的 ADR 决定，不能由本顺序预判或发明新 Gate 类型。依赖包可以进入供应链闭包，但依赖包中的 ProviderDefinition、Binding 或 Profile 不得借主包 Gate 获得资格，必须按其自身 ModulePackageRevision 独立完成对应生命周期、Gate 与准入链。
- Skill 内容平面独立遵循 SkillImportRequest/Result -> SkillPackageRevision -> 唯一最新 `registered` SkillPackageLifecycleDecision -> SkillPackageAdmissionDecision -> SkillInstallationDecision/InstalledSkill -> SkillActivationDecision；不得把 Import 成功、Module 准入或“尚未撤销”解释为 Skill 注册、安装或激活资格。
- 修改 Blueprint、Contract、Application 或 `modules/` 前，必须先在 `plans/README.md` 索引独立切片计划。
- 切片计划必须包含 Scope、Non-goals、权威输入或基线 Commit、阶段、所有权边界、验证、停止条件、Rollback 和剩余风险。平台 Gate 或 Evidence 只能按对应 Contract 使用，不能由仓库验证记录替代。
- `planned` 表示输入尚未补齐；`ready` 表示输入、范围和验证命令可执行；`in_progress` 表示修改已经开始；`blocked` 表示命中停止条件；`accepted` 表示交付 Commit、验证结果、必要审查、偏差和剩余风险均已记录。状态变化可以与实际变更放在同一提交中，不强制为每个状态创建独立控制 Commit。
- `readiness source commit` 与 `execution baseline commit` 是普通 Repository ProjectControl 文字字段且不可互换：前者只指向支撑 readiness 判断的已审查 closeout，后者只在计划真正 `ready -> in_progress` 时根据当时未漂移的 HEAD 锁定，并用于该切片完整 committed/working/staged/untracked 范围验证。readiness source 不得替代 execution baseline；尚未形成的 closeout Commit 不得预写 hash 或通过自引用成为任一字段。
- 开始修改前必须确认基线 Commit、工作树状态和计划所有权边界。实际变更只能落入计划白名单；同一所有权边界同时只允许一个写任务。
- 验证至少包含 `git diff --check`、实际路径核对和与改动相关的测试或文档检查。高风险或跨边界切片必须由未参与修改的审查者检查精确 Commit；低风险维护可以记录提交者自检。
- 输入、Scope、Non-goals、验证或停止条件发生实质变化时立即停止，更新计划并重新确认状态；不得用旧验证结果覆盖新输入。
- 命中停止条件时保留可审查 diff，记录原因和恢复条件。回滚已提交或已被下游消费的变更必须使用新的显式 Commit 或已索引切片，不重写共享历史。
- 发现权威缺口、锁漂移、必要审查存在未关闭发现、适用平台 `GateResult != passed`、`DispatchDisposition=possibly_dispatched`、`CapabilityInvocationOutcome=pending|unknown` 或 `PlatformTechnicalOperationOutcome=pending|unknown` 副作用时，停止受影响的后继写入。仓库状态与平台 Result 不能互相替代。
- `README.md`、`docs/ROADMAP.md` 或计划文字不能反向定义 Contract，也不能把目标描述提升为已实现事实。

## 成熟度

Blueprint Candidate、Contract Artifact Gate、Application Dependency Lock Gate、Application Baseline Gate、Platform Integration Gate、Extension Freeze Gate、Reliability Gate、Security Gate、Compatibility Evolution Gate、Kernel Freeze、Module Admission、Deployment Profile Qualification、Production Readiness Gate 和 Production Approval 分别验收。场景/产品 Evaluation Gate 也独立验收，但只在 Kernel Freeze 后由适用消费方按 BP05 ADR 使用，不阻塞 Kernel Semantics Freeze。任何 passed GateResult 只有同时具有有效 EvidenceBundle 和 EvidenceManifest 才可被下游消费；Schema 存在、单次调用成功、组件测试通过或参考项目具备某能力，都不能替代更高阶段的验收证据或正式 Decision。

KernelFreezeGate 的前置 Gate 输入精确限定为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 各自的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest；冻结主体还必须包含适用的 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略与升级策略。场景/产品 EvaluationGate 不是该 Gate 的前置。Kernel 语义、Contract、可靠性、安全和兼容性结论，与模型效果、任务质量、Artifact 场景正确性、时延、成本、人工接管和产品运维评价不得互相替代。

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
