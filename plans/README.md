# 实施切片计划索引

只有本索引中的任务可以修改 Blueprint、Contract、Application 或 `modules/`。同一所有权边界只允许一个写任务；只读研究可以并行，但不能修改交付物或权威输入。

当前项目级文档导航、职责与权威边界见 [文档索引](../docs/README.md)。`plans/`、未来 `spec/` 和 `modules/` 保持顶层生命周期资产，不移入 `docs/`；未来 Blueprint 与机器 Contract 的 canonical 根路径分别为 `spec/blueprint/` 和 `spec/contract/`。Application 继续作为独立阶段、GateSubject 和实现交付概念，仓库根作为未来实现 workspace，不绑定固定 `application/` 目录。

## Bootstrap 历史

[PC00 Git-native Repository ProjectControl 启动解锁](PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md) 只记录初始 Bootstrap 过程。其自定义校验器、Manifest 和多段控制 Revision 在 PC01 后不再作为当前流程。

## Repository ProjectControl 维护

| ID | 状态 | 目标 | 计划 |
|---|---|---|---|
| `PC01` | `accepted` | 已删除仓库专用校验脚本，并以标准 Git 检查、相关验证和按风险审查替代旧流程 | [简化 Repository ProjectControl](PC01_SIMPLIFY_REPOSITORY_PROJECT_CONTROL.md) |
| `PC02` | `accepted` | closeout Git Commit `e707ebc3177427dcee4c6b11b9a681eff0ca802e` 记录第四版候选 `7ad7a0b22c7d8e956c66d25237e504c41abbb25b` 的验证和 blocker=`0`、major=`0`、minor=`0` 普通独立审查；ROADMAP finding 与 4 类 producer/事务问题仍留给责任 BP | [加固架构切片计划](PC02_HARDEN_ARCHITECTURE_PLANS.md) |
| `PC03` | `accepted` | delivery Git Commit `84e6f98e7a5e1abcd9b59390c4959970274ef78f` 已在非权威参考目录补充 OpenCode，并同步 README 摘要；普通独立审查 blocker=`0`、major=`0`、minor=`0` | [维护参考项目目录](PC03_REFERENCE_CATALOG_MAINTENANCE.md) |
| `PC04` | `accepted` | 计划提交 `7e5606b756c83ca80ed43cd2a9afbef9ec64f274`、候选交付 `45a94aa8e945a55e0c786872d25d3520da1adfc0`、closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 已形成；独立只读审查 blocker=`0`、major=`0`、minor=`0`，三个 P1 finding 均关闭 | [重新验证 BP00 Readiness](PC04_REVALIDATE_BP00_READINESS.md) |
| `PC05` | `accepted` | 原候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 审查为 0/1/0；replan `c6c1f0b5b1987ec070a583f5f2a16290b82d0e81` 后的修正候选 `355df87dfceee08b7b8e79f753a21ba0d92b6cdb` 重新独立审查为 0/0/0，原 BP04 路径 finding 已关闭。closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 已冻结，并在 PC06 撤回 readiness 前作为 BP00 readiness source | [文档权威与 Blueprint 语言治理](PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md) |
| `PC06` | `accepted` | 计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3`、候选 Commit `1c1cd343980fdb9c95885ca31db33feb31cb7780`、closeout Commit `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 已形成；独立只读审查 blocker=`0`、major=`0`、minor=`0`，Specification 与实现布局治理已关闭 | [Specification 与实现布局治理](PC06_SPECIFICATION_AND_IMPLEMENTATION_LAYOUT.md) |
| `PC07` | `accepted` | 计划 `39259899851a466e630979f9753888bf77a1866b`、原 candidate `990b72ff348a06c8f1a1a17876fd4fecf2866ec4`、replan `b9a5cb0260d285ff9bc6a76582374663832d3c23`、corrected candidate `7f15ba8b0bd08b87ab7f6ff15485daca51411e98` 与 closeout `ba07f578d16dcba10450bcab1f629ca6797dd71c` 已形成并冻结；同一 reviewer 的两次精确审查依次为 0/1/0、0/0/0，原 Major 已关闭且无未关闭 finding | [Repository authority synchronization and BP00 readiness repair](PC07_REPOSITORY_AUTHORITY_SYNCHRONIZATION_AND_BP00_READINESS_REPAIR.md) |
| `PC08` | `accepted` | 计划 `95eac946b36012aa59cff04da4028f807e2c271c`、候选 `734c07db41cddcc279a06ae94b2d01683f36cee0` 与 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 已形成并冻结；reviewer `019fdb4b-be7e-71e1-b9d6-3dc74312f3c0@local` 对精确候选独立只读审查为 0/0/0 | [Capability evolution scope and execution eligibility](PC08_CAPABILITY_EVOLUTION_SCOPE_AND_EXECUTION_ELIGIBILITY.md) |
| `PC09` | `accepted` | 计划 `1154eeecc240c43a7ca008156968f76825946145` 与候选 `a0ad345ecd7fc7b941d1a8b6b9fb6d86899dfe45` 已形成并冻结；reviewer `019fdb9b-5a5f-7c82-a601-425024c011b6@local` 对精确候选独立只读审查为 0/0/0，无未关闭 finding | [Clarify BP02 capability scope and test admission](PC09_CLARIFY_BP02_CAPABILITY_SCOPE_AND_TEST_ADMISSION.md) |
| `PC10` | `accepted` | 计划 `cfd63ec7cb186ad8d1813867b948fc5f300a7a25`、原 candidate `55e2f6c662416e226dcc79a4576ce0977f45fe9c`、replan `a5b869af3149015dcff60ea8286880ab12f9a3b3`、corrected candidate `31626222ba1344361ada4bbca56a6f69d3b8dab0` 与 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0` 已形成并冻结；同一 reviewer 的两次审查依次为 0/1/0、0/0/0，原 Major 已关闭且无新增 finding | [Git-independent Blueprint identity and Digest verification hardening](PC10_GIT_INDEPENDENT_BLUEPRINT_VERIFICATION.md) |

## 状态规则

- `planned`：计划已索引，但上游输入、范围或验证尚未全部就绪。
- `ready`：基线 Commit、输入、所有权边界和验证命令明确，可以开始修改。
- `in_progress`：修改已经开始；只有计划白名单内的路径可以写入。
- `blocked`：命中停止条件，停止继续写入并记录原因、当前 diff 和恢复条件。
- `accepted`：交付已提交，验证结果、必要审查、偏差和剩余风险已记录，可由后继计划引用。
- `superseded`：由新的已索引计划替代，不得继续执行。

允许的主要状态转换：

| 起点 | 终点 | 必须记录 |
|---|---|---|
| `planned` | `ready` | 基线 Commit、上游输入、路径白名单和验证命令 |
| `ready` | `in_progress` | 开始时间或执行主体，以及仍然有效的基线和范围 |
| `planned`、`ready` 或 `in_progress` | `blocked` | 停止原因、当前 diff、恢复条件和未证明风险 |
| `blocked` | `planned` 或 `ready` | 恢复条件已满足的证据和更新后的输入 |
| `in_progress` | `accepted` | Git 交付 Commit、验证命令与结果、审查结论、偏差和剩余风险 |
| `planned`、`blocked` 或 `accepted` | `superseded` | 替代计划及其基线 Commit |

状态可以与实际修改放在同一个 Git Commit 中，不要求为 readiness、dispatch、delivery 或 closeout 分别创建控制提交。Scope、Non-goals、输入、验证或停止条件发生实质变化时必须停止并更新计划，旧验证结果不得复用。

`readiness source commit` 与 `execution baseline commit` 是普通文字字段，不是新 Schema 或 Revision。前者只记录哪一个已审查 closeout 支撑后继 readiness 判断；后者只在任务真正 `ready -> in_progress` 时按当时未漂移 HEAD 锁定，并用于该任务完整 committed/working/staged/untracked 范围验证。两者不得互换，不得预写尚未形成的 Commit，也不得制造自引用。当前 BP00 readiness source 精确为 PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0`；PC08 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3`、PC02 closeout `e707ebc3177427dcee4c6b11b9a681eff0ca802e`、PC04 closeout `284632ead1e841e4b10cbc19e244a902d15a14b4`、PC05 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed`、PC06 closeout `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 与 PC07 closeout `ba07f578d16dcba10450bcab1f629ca6797dd71c` 继续保留为历史 source。PC01-PC10=`accepted`，BP00 当前为 `ready`；本 readiness Commit 不预写自身 SHA，Blueprint 尚未开始且 BP00 execution baseline 未锁定。未来必须由仓库所有者另行明确派发 BP00，并在实际 `ready -> in_progress` 时按当时未漂移 HEAD 锁定；任何历史 source 或 readiness Commit 均不得替代该 execution baseline。

## 统一范围验证

将计划记录的基线 Commit 赋给 `SLICE_BASE_REV`。以下标准命令覆盖已提交、working、staged 和 untracked 内容；输出路径必须全部落入计划白名单：

```bash
test -n "$SLICE_BASE_REV"
git rev-parse --verify "$SLICE_BASE_REV^{commit}"
git merge-base --is-ancestor "$SLICE_BASE_REV" HEAD
git diff --check "$SLICE_BASE_REV" HEAD
git diff --check
git diff --cached --check
{
  git diff --name-only --no-renames "$SLICE_BASE_REV" HEAD
  git diff --name-only --no-renames
  git diff --cached --name-only --no-renames
  git ls-files --others --exclude-standard
} | LC_ALL=C sort -u
```

任务还必须执行计划列明的语义验证或测试，并确认禁止目录和只读输入无变更。跨领域、共享契约、安全、可靠性或不可逆变更需要独立审查；其他切片按风险决定。提交后的验证失败必须将任务标为 `blocked`，修复或回滚使用新的显式 Commit。

## Blueprint 基线切片

BP00-BP05 依次形成 Blueprint Candidate。Repository ProjectControl 调度只消费已 `accepted` 的上游计划和精确 Git 交付 Commit；Blueprint 内容依赖另行绑定精确 BlueprintRevision identity 与 canonical Digest，并按实际需要绑定精确 ADR Decision Revision 与 canonical Digest。BP00 必须在首次形成二者前定义可重复执行的 canonical 规则，覆盖成员集合、稳定仓库相对路径排序、编码与换行、规范化、Digest 算法、identity 生成与绑定、自引用规避、ADR 独立身份及其是否属于 BlueprintRevision 成员的明确规则，并提供重复计算命令或 Fixture；机器可读 Manifest 是可选方案，不由计划强制。仓库状态不替代 Blueprint 或 Contract 成熟度 Gate，Git Commit、BlueprintRevision identity + canonical Digest 和 ADR Decision Revision + canonical Digest 三类消费类型互不替代。

BlueprintRevision 的规范成员文本与 ADR Decision Revision 的规范文本使用英文。未来 Blueprint 交付扁平化到 `spec/blueprint/`，其中 `README.md` 是唯一阅读入口，不保留职责重复的 `START_HERE.md`。Blueprint 交付路径白名单只约束 Repository 写入所有权，不等于 BlueprintRevision 成员集合；BP00 仍须决定精确成员集合、ADR 是否属于该集合及两类独立 identity/canonical Digest。翻译与本地化延期到未来独立计划，不属于 BP00 交付或 acceptance 条件。

| ID | 阶段 | 状态 | 交付边界 | 计划 | 依赖 |
|---|---|---|---|---|---|
| `BP00` | Blueprint Candidate | `ready` | 项目权威与稳定内核基线 | [项目权威与稳定内核基线](BP00_MINIMUM_ARCHITECTURE_BASELINE.md) | PC01-PC10=`accepted`；当前 readiness source 为 PC10 closeout `09dd85e45d62b666d12c581e93337b5f6fb78ac0`；PC08 及更早 source 仅保留为历史；Blueprint 未开始，execution baseline 未锁定，未来派发需另行授权 |
| `BP01` | Blueprint Candidate | `planned` | Agent 执行、Context、Workspace、多 Agent | [Agent 执行与多 Agent](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) | BP00=`accepted`；精确 BP00 Git 交付 Commit；精确 BP00 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest |
| `BP02` | Blueprint Candidate | `planned` | Extension、Provider、Module、Model | [扩展与 Provider 模型](BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP01=`accepted`；精确 BP01 Git 交付 Commit；精确累计 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest |
| `BP03` | Blueprint Candidate | `planned` | Business、安全、多租户、数据治理 | [安全与数据治理](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP02=`accepted`；精确 BP02 Git 交付 Commit；精确累计 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest |
| `BP04` | Blueprint Candidate | `planned` | ControlPlane、可靠性、运维 | [可靠性与运维](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP03=`accepted`；精确 BP03 Git 交付 Commit；精确累计 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest |
| `BP05` | Blueprint Candidate | `planned` | WitnessScenarioRevision、Kernel Freeze、后继 Evaluation 与架构验收 | [见证与冻结验收](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) | BP04=`accepted`；精确 BP04 Git 交付 Commit；精确累计 BlueprintRevision identity + canonical Digest；适用 ADR Decision Revision + canonical Digest |

Blueprint 交付顺序执行，因为各切片会更新共同索引和 Architecture Decision Record。若后继调研不写 Blueprint，可在不改变任何权威输入的前提下并行准备。

## 后继任务拓扑

以下只定义依赖和最小边界，不是可派发任务。每个后继切片必须在上游计划 `accepted`、Git 交付 Commit 与验证记录完整且没有未关闭阻塞发现后建立独立计划并加入索引。该箭头只表达仓库实施顺序；Veronica 平台 Gate 只能消费 Contract 定义的 GateSubjectRef、EvidenceInputRefSetRevision、GateResult、EvidenceBundle、EvidenceManifest 及具名平台 Decision。

CT00-CT03 的机器 Contract 交付统一位于 `spec/contract/`。AL00 只生成和验证 ApplicationDependencyLock，不选择实现物理目录；AP00 才能在精确 accepted BlueprintRevision、ContractRevision、passed ContractArtifactGate、passed ApplicationDependencyLockGate、锁定 ApplicationDependencyLock 和已批准技术栈输入下，在仓库根实现 workspace 中决定语言原生源码目录、进程边界与实现拓扑。

```text
BP00  项目权威、术语与稳定事实
  |
BP01  Agent 执行、Context、Workspace 与多 Agent
  |
BP02  Extension、Provider、Module 与 Model
  |
BP03  Business、安全、多租户与数据治理
  |
BP04  Control Plane、可靠性与运维
  |
BP05  Kernel 见证、Evaluation 与架构验收
  |
CT00  Identity + Conversation/Workspace + Admission + Agent tree +
      Authorization/Control + PlatformEvent/Audit + Evidence foundation Contract
  |
CT01  CapabilityPort/Profile + Provider/Module package/config + scoped policy +
      Model/Tool/Skill offering + Artifact foundation Contract
  |
CT02  Operational install/enable/activate + test admission/conformance +
      Execution capability/resolution/manifest + Invocation/Gateway + dynamic plan +
      Context/Recovery + Budget/Usage + Artifact delivery + Runtime recording Contract
  |
CT03  Contract authority/aggregation + Witness resolution + frozen classifications +
      typed maturity Gate/Profile/Decision 与完整 Contract 一致性
  |
AL00  ApplicationDependencyLock + ApplicationDependencyLockGate
  |
AP00  在仓库根实现 workspace 中绑定 ApplicationDependencyLock 的
      Application 骨架与最小权威存储，并决定语言原生源码目录
  |
AP01  Kernel v1 WitnessScenarioRevision + DeterministicReferenceImplementation +
      StructuralIndependenceProbe
  |
AB00  ApplicationBaselineGate
  |
IG00  PlatformIntegrationGate
  |
  +--------------------+
  |                    |
XB00  AgentRuntimePort +     XB01  ToolInvocationPort + SkillImportPort +
      ModelInvocationPort          SandboxLifecyclePort
      双真实薄实现 build/package   双真实薄实现 build/package
  |                    |
TA00  精确 Package/Binding   TA01  精确 Package/Binding
      受限测试准入             受限测试准入
  |                    |
TI00  测试作用域安装/启用/     TI01  测试作用域安装/启用/
      配置 active、Binding 激活       配置 active、Binding 激活
      与调用时授权                    与调用时授权
  |                    |
EX00  Conformance +          EX01  Conformance +
      Replacement                  Replacement
  |                    |
  +----------+---------+
             |
EF00  ExtensionFreezeGate + ExtensionPortQualificationDecision
      （形成精确 QualifiedExtensionPortCandidate）
  |
RL00  ReliabilityGate + ReliabilityProfile + 恢复与副作用对账
  |
SC00  SecurityGate + SecurityProfile + 租户隔离与数据治理
  |
CE00  CompatibilityEvolutionGate + EvolutionProfile + 升级与回滚
  |
KF00  KernelFreezeGate + KernelFreezeDecision + KernelBaselineRevision +
      PublicExtensionPort 激活
  |
  +--> EVAL00 Post-freeze EvaluationGate + EvaluationProfile
  |           质量、时延、成本、人工接管与产品运维
  |           （精确消费点由 BP05 ADR 决定，不是 KF00 前置）
  |
  +------------------------------+
  |                              |
MODxx Module build/package       DPxx DeploymentProfileQualificationGate
  |                              |
MTxx  ModuleTestAdmissionGate +  |
      ModuleTestAdmissionDecision |
  |                              |
TIxx  测试作用域安装、启用、       |
      配置 active、激活与调用时授权 |
  |                              |
MCxx  ProviderConformanceGate    |
  |                              |
MAxx  ModuleAdmissionGate +      |
      ModuleAdmissionDecision    |
  |                              |
FIxx  formal authority 的安装、  |
      启用、配置 active 与激活   |
  |                              |
  +--------------+---------------+
                 |
PRxx  ProductionReadinessGate + ProductionReadinessProfile +
      ModuleAdmissionDecisionSet + ProviderBindingRevisionSet +
      FormalProviderActivationSetRevision +
      ProductionEnvironmentRevision + DeploymentProfileQualificationGate
      GateResult + EvidenceBundle + EvidenceManifest
  |
PGxx  ProductionApprovalDecision
```

### Contract 稳定事实所有权

下表是 CT00-CT03 的穷尽式事实覆盖矩阵。`docs/TERMINOLOGY.md` 新增、重命名或删除稳定事实时，必须同步本表，并确保每个事实恰好有一个 Contract owner；角色别名、普通说明词和外部协议官方名称不重复成为平台事实。

| Contract 切片 | 唯一拥有的稳定事实与契约 |
|---|---|
| `CT00` | `ClientApplication`、`ClientApplicationServicePrincipal`、`Tenant`、`Principal`、`CapabilityScopeRef`、`FactVersionRef`、`PlannedTargetRef`；`Conversation`、`ConversationBranch`、`ConversationTurn`、`ConversationMessage`、`Workspace`、`WorkspaceRevision`、`WorkspaceFork`、`WorkspaceSharingPolicy`、`WorkspaceMergePolicy`、`WorkspaceMergeRequest`、`WorkspaceMergeDecision`；`ExecutionIntent`/`ExecutionIntentSnapshot`、`ExecutionGrant`/`ExecutionGrantSnapshot`/`ExecutionGrantStatusSnapshot`、`WorkOrderAdmissionRequest`/`WorkOrderAdmissionDecision`、`WorkOrder`、`UsageSettlementScope`、`ExecutionStatusCauseRef`、`ExecutionStatusTransitionRequest`、`ExecutionStatusRevision`、`ExecutionStatusTransitionDecision`、`ContinuationInputRef`、`WitnessScenarioRef`、`WorkOrderContinuationRef`、`WorkflowRun`、`AgentRun`、`AgentRunSpawnRequest`/`AgentRunSpawnDecision`、`AgentRunHandoffRequest`/`AgentRunHandoffDecision`、`AgentStep`、`ExecutionOriginRef`；`WorkOrderCapabilityGrant`、`AgentRunCapabilityGrant`、`OperationActorRef`、`OperationTargetRef`、`LifecycleTransitionRequest`、`OperationAuthorizationContextRef`、`OperationAuthorizationDecision`、`CredentialGrant`、`PolicyRevision`、`PolicyDecision`、`ExecutionPolicyBindingSetRevision`、`ApprovalRequest`、`ApprovalDecision`、`ApprovalGrant`、`ControlAuthority`、`WorkOrderControlCommand`、`AgentRunSubtreeControlCommand`、`SystemSafetyInterventionDecision`；`PlatformEvent`、`AuditRecord`；`GateSubjectRef`、`EvidenceInputRef`、`EvidenceInputRefSetRevision`、`ContractDependencyMatrix`、`GateDefinitionRevision`、`GateResult`、`EvidenceBundle` 与 `EvidenceManifest`。 |
| `CT01` | `CapabilityPortId`、`CapabilityPortRevision`、`CapabilityPortProfileRef`、`CapabilityPortProfileSetRevision`、`ProviderBindingProfilePairSetRevision`、`ConformanceProfile`、`PublicExtensionPortCandidate`、`ExperimentalExtensionPort`、`KernelInternalPort`；`CapabilityExposurePolicyRevision`、`CapabilityExposurePolicyStatusDecision`、`CapabilityExposurePolicyBindingSetRevision`；`ExternalProviderServiceRef`、`ProviderDefinition`、`ModulePackageRevision`、`ModuleManifest`、`ModuleAdmissionAuthorityRef`、`ProviderConfigurationRevision`、`ProviderConfigurationLifecycleDecision`、`ProviderBindingRevision`/`ProviderBindingRevisionSet`、`ProviderResolutionPolicyRevision`；`SkillImportRequest`、`SkillImportResult`、`SkillPackageRevision`；`ModelOfferingSnapshot`、`ModelRoleBindingSetRevision`、`ModelSelectionPolicyRevision`、`StepModelSelectionDecision`、`ToolOfferingSnapshot`、`ContentPart`；`Artifact`、`ArtifactRevision`、`ArtifactScanDecision`、`BlobObjectRef`、`ArtifactStorePort`；`ModuleTestScenarioRevision`、`TrustProfile`、`IsolationProfile`；`InteropProtocolRevisionRef`、`InteropSdkRevisionRef`、`InteropRoleBindingRevision`、`InteropPayloadMappingRevision` 与 `InteropTransportBindingRevision`。MCP 与 Agent Skills 只通过这些协议中立事实及其具名 Adapter/Importer 角色治理。AgentRuntimePort、ModelInvocationPort、ToolInvocationPort、SkillImportPort 与 SandboxLifecyclePort 是 CapabilityPortId 预留值对应的 Port family 标签，不是额外事实类型。 |
| `CT02` | `ModulePackageLifecycleDecision`、`ModuleInstallationRequest`/`ModuleInstallationDecision`、`InstalledModule`、`ModuleEnablementRequest`/`ModuleEnablementDecision`、`ProviderBindingLifecycleDecision`、`ProviderBindingActivationRequest`/`ProviderBindingActivationDecision`、`ProviderInstance`、`ProviderLease`、`FencingToken`、`ProviderLeaseHeartbeatObservation`、`ProviderLeaseLifecycleDecision`、`SandboxAllocation`、`RuntimeResourceLifecycleDecision`；`SkillPackageLifecycleDecision`、`SkillPackageAdmissionDecision`、`SkillInstallationRequest`/`SkillInstallationDecision`、`InstalledSkill`、`SkillActivationRequest`/`SkillActivationDecision`；`ModuleTestAdmissionGate`、`ModuleTestAdmissionDecision`、`ConformanceSuite`、`ProviderConformanceGate`；`ExecutionCapabilityResolutionDecision`、`ExecutionCapabilitySetRevision`、`ProviderResolutionDecision`、`WorkOrderExecutionManifest`、`CapabilityInvocation`、`InvocationAttempt`、`DispatchDisposition`、`CapabilityInvocationOutcome`、`ExecutionResultRef`、`CapabilityInvocationGateway`、`NetworkEgressGateway`；`AgentPlanObservationRef`、`AgentExecutionPlanRevision`、`AgentPlanTransitionRequest`、`AgentPlanTransitionDecision`、`AgentStepPlanBinding`、`ExecutionContextSourceRef`、`ExecutionContextRevision`、`ConversationHistoryRevision`、`ModelInvocationSnapshot`、`ModelInvocationOutputSnapshot`、`ModelInputAttestation`；`ArtifactPromotionRequest`、`ArtifactDeliveryEligibilityDecision`、`ArtifactDeliveryContract`、`ArtifactDeliveryGateway`；`RecoveryCheckpoint`、`ProviderStateMigrationProfileRevision`、`ProviderStateMigrationRequest`、`ProviderStateMigrationDecision`、`ProviderStateMigrationResult`、`RecoveryResumeRequest`、`RecoveryResumeDecision`、`ProviderCheckpointRef`、`AgentRuntimeStatusObservation`、`RuntimeRecording`、`WorkerLease`、`WorkerLeaseHeartbeatObservation`、`WorkerLeaseLifecycleDecision`、`TransactionalOutboxEntry`、`OutboxPublishAttempt`、`OutboxPublishReceipt`、`InboxProcessingAttempt`、`IdempotentInboxReceipt`、`ReconciliationRecord`，以及 Adapter 私有 `WorkflowHistory`、`RuntimeSession`、`ProviderCursor`、`ProviderCheckpointHandle` 的隔离契约；`BudgetEnvelopeRevision`、`BudgetLedgerSourceRef`、`BudgetLedgerAdjustmentRequest`、`BudgetLedgerAdjustmentDecision`、`BudgetLedgerEntry`、`CapacitySubjectRef`、`CapacityPolicyRevision`、`CapacityPolicyStatusDecision`、`CapacityPolicyBindingSetRevision`、`CapacityAdmissionDecision`、`CapacityReservation`、`CapacityReservationLifecycleDecision`、`ProviderUsageObservation`、`PlatformTechnicalOperationRevision`、`PlatformTechnicalOperationOccurrence`、`PlatformTechnicalOperationOutcome`、`TechnicalUsageSourceRef`、`TechnicalUsageAdjustmentRequest`、`TechnicalUsageAdjustmentDecision`、`TechnicalUsageEntry`、`UsageSettlementScopeClosureDecision`、`UsageFinalizationDecision`、`SettlementEvidence` 和 `NoUsageAttestation`。 |
| `CT03` | `AuthorityTraceMatrix`、`ContractManifest`、`ContractRevision`、`ApplicationFacingContract`、`ContractArtifactGate`、`WitnessScenarioRevision`；`ApplicationDependencyLock`/`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`；`QualifiedExtensionPortCandidate`、`PublicExtensionPort`、`ExtensionFreezeGate`、`ExtensionPortQualificationDecision`；`ReliabilityProfile`/`ReliabilityGate`、`SecurityProfile`/`SecurityGate`、`EvolutionProfile`/`CompatibilityEvolutionGate`、`EvaluationProfile`/`EvaluationGate`；`KernelBaselineRevision`、`KernelFreezeGate`、`KernelFreezeDecision`；`ProviderConformanceCoverageSetRevision`、`ModuleAdmissionGate`、`ModuleAdmissionDecision`/`ModuleAdmissionDecisionSet`；`DeploymentProfile`、`DeploymentProfileQualificationGate`；`ProviderConfigurationRevisionSet`、`FormalProviderActivationSetRevision`、`PolicyBindingSetRevision`、`CredentialAndKeyVersionSet`、`ProductionEnvironmentRevision`、`ProductionReadinessProfile`/`ProductionReadinessGate` 与 `ProductionApprovalDecision`。 |

`BusinessApplication`、`Veronica`、`ControlPlane`、`Worker`、`AgentRuntime`、`Sandbox`、`ExternalProviderService`、`MCPClientAdapter`、`MCPServerAdapter`、`SkillImporter`、`DeterministicReferenceImplementation`、`StructuralIndependenceProbe`、`IndependentRealThinImplementation` 和 `WitnessImplementation` 是角色或实现分类而非另建事实类型；`Provider` 是多个精确 Provider 类型的普通统称。其行为契约归入拥有对应事实或 Port 的切片。`Budget` 只是 `BudgetEnvelopeRevision` 与 `BudgetLedgerEntry` 的普通统称，Witness 运行证据归入 `EvidenceBundle` 与 `EvidenceManifest`。它们因此不获得第二个 CT fact owner。A2A、ACP、AG-UI 与 A2UI 只作为 Kernel Freeze 后的候选协议，不形成当前 CT01 事实或 Kernel v1 Contract obligation。

CT 依赖严格为 `CT00 -> CT01 -> CT02 -> CT03`。CT00 的 FactVersionRef 为既有 singleton fact、Revision、Snapshot、sequence 或 generation 提供封闭版本坐标，PlannedTargetRef 单独表示 initialize/create/allocate/首次 grant 的 expected-absent identity；ContinuationInputRef、WitnessScenarioRef、OperationTargetRef、OperationAuthorizationContextRef 和 EvidenceInputRef 只组合稳定种类、上述中性信封与 Digest，不导入后继 Schema。外层 kind 必须与内层目标类别一致；CT01/CT02/CT03 只能增加各自拥有目标的允许种类和解析规则，不能修改早期信封，目标解析失败必须 fail closed。CT01 只定义可在执行前独立成立的 Port/Profile、PairSet、Package/配置、作用域策略、Offering、Skill Package 与 Artifact 基础事实；安装、启用、激活、运行实例、Skill Package lifecycle/admission、Module test admission、Conformance、解析、调用、计划、恢复、Budget、Capacity、Usage、Artifact 交付和 Gateway 契约统一由 CT02 拥有，使 SkillPackageAdmissionDecision 可以单向消费唯一最新 `registered` SkillPackageLifecycleDecision。CT03 解析 WitnessScenarioRef 与 formal ModuleAdmissionAuthorityRef，拥有聚合 Contract、Qualified/Public 分类和更高成熟度 Gate/Decision。每个切片必须生成 `ContractDependencyMatrix`，逐项证明其 schema/type imports 只指向自身或更早切片；发现反向引用时 ContractArtifactGate 必须 blocked，不能用自然语言声明替代机器校验。ConformanceProfile 在 CT01 不引用 CT02 的 ConformanceSuite；ConformanceSuite 反向声明覆盖 Profile。ProviderStateMigrationProfileRevision 在 CT02 先形成 Contract，CT03 EvolutionProfile 只引用它，不反向定义恢复语义。

`AL00` 只生成并验证 ApplicationDependencyLock，不得同时写 Application 实现或决定其物理目录；`AP00` 必须绑定该 ApplicationDependencyLock，并在锁定技术栈输入后才决定仓库根实现 workspace 中的语言原生源码目录、进程边界与实现拓扑。`XB00` 与 `XB01` 只构建和冻结尚不可运行的 ModulePackageRevision、ProviderDefinition、ProviderConfigurationRevision 与非空 ProviderBindingProfilePairSetRevision，形成唯一最新 `registered` Package/Binding 生命周期决定但不执行 Provider 代码；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，每个 Binding 的 ProviderDefinition 必须由目标 Package 声明，依赖包 Provider 使用自身独立链。`TA00` 与 `TA01` 的 ModuleTestAdmissionGate 必须分别锁定精确 Package、PairSet 和 ModuleTestScenarioRevision，ModuleTestAdmissionDecision 不得扩大 Gate 或 EvidenceManifest 的范围；`TI00` 与 `TI01` 再依次完成包级测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、配置级 ProviderConfigurationLifecycleDecision=active，以及 Pair 级 ProviderBindingActivationDecision 与调用时授权，随后 `EX00` 与 `EX01` 的 ProviderConformanceGate 才能把完整运行资格链纳入 EvidenceInputRefSetRevision、执行替换测试，并把每个 passed Pair 聚合为只表示 Conformance 覆盖的 ProviderConformanceCoverageSetRevision。各分支可以并行但写边界不得重叠。Repository 调度上，EF00 依赖 EX00/EX01 已 `accepted` 的仓库切片及其精确 Git 交付 Commit，RL00 依赖 EF00 已 `accepted` 的仓库切片及其精确 Git 交付 Commit；这些仓库记录不进入平台 Gate。平台语义上，ExtensionFreezeGate 只通过 EvidenceInputRefSetRevision 聚合 ModuleTestAdmissionDecision、ProviderConformanceCoverageSetRevision、替换测试和 StructuralIndependenceProbe 的具名事实及对应 GateResult/EvidenceBundle/EvidenceManifest，再由 ExtensionPortQualificationDecision 形成精确 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate；ReliabilityGate 同样只消费 EF00 形成的具名平台结果和证据。DeterministicReferenceImplementation 和 StructuralIndependenceProbe 都不计入 PublicExtensionPortCandidate 所需的两个 IndependentRealThinImplementation。KernelFreezeGate 的前置 Gate 精确限定为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate 和 CompatibilityEvolutionGate 的 passed GateResult、有效 EvidenceBundle/EvidenceManifest，并绑定适用 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合、支持策略与升级策略；场景/产品 EvaluationGate（`EVAL00`）明确排除在该集合外。`RL00`、`SC00`、`CE00`、`KF00` 和 Kernel Freeze 后的 `EVAL00` 不能互相替代成熟度结论，只有 KF00 的 KernelFreezeDecision 能激活 PublicExtensionPort；EVAL00 的精确场景、正式 Module 或 Production Readiness 消费点由 BP05 ADR 决定。Kernel Freeze 后严格按 `MODxx build/package -> MTxx test admission -> TIxx test-scoped install/enable/configure-active/activate/authorize -> MCxx provider conformance -> MAxx formal admission -> FIxx formal-authority install/enable/configure-active/activate` 执行；A2A、ACP、AG-UI 与 A2UI 按场景建立 Module Blueprint、Module Contract、Conformance 与 Module 切片，不修改已冻结 KernelBaselineRevision；需要新 PublicExtensionPort 时进入下一 Kernel Revision 的 Extension/Freeze 流程。MAxx 只准入 CoverageSet 的非空子集 PairSet；FIxx 依次形成绑定同一 formal ModuleAdmissionAuthorityRef 的全新安装、启用、配置 active 和激活链，测试 authority 的记录不能复用；ProductionApprovalDecision 形成前，该链不得承载生产流量。PRxx 必须显式绑定 KernelBaselineRevision、指向精确 Application Revision 的 GateSubjectRef、由所需 MAxx 构成的 ModuleAdmissionDecisionSet、ProviderBindingRevisionSet、ProviderConfigurationRevisionSet、FormalProviderActivationSetRevision、PolicyBindingSetRevision、CredentialAndKeyVersionSet、ProductionEnvironmentRevision、DPxx 的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest，以及容量和运维输入；只有 BP05 ADR 将精确 post-freeze Evaluation 消费点设为 PRxx 时，PRxx 才消费对应结果。每个生产 Pair 都必须追溯到同一 ProviderConformanceCoverageSetRevision、针对其 Binding 所属 Package 且绑定包含该 Pair 的 ProviderBindingProfilePairSetRevision 的正式 ModuleAdmissionDecision，以及当前有效 formal 运行资格链。依赖包 Provider 不能借主包决定获得资格。PGxx 只能消费 PRxx 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，不能从 Kernel、Module 实现、ModuleTestAdmissionDecision、Evaluation 结果或 DeploymentProfile 自动推导。
