# 实施切片计划索引

只有本索引中的任务可以修改 Blueprint、Contract、Application 或 `modules/`。同一所有权边界只允许一个写任务；只读研究可以并行，但不能修改交付物或权威输入。

## Bootstrap 治理解锁

首个 ReadinessRevision 形成前，只有仓库所有者明确授权的 [PC00 Git-native Repository ProjectControl 启动解锁](PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md) 可以修改根治理规则。root commit 形成首个 BootstrapRevision candidate；独立审查阻塞时，PC00 可在同一白名单内执行 `bootstrap_correction`，绑定前一 candidate、阻塞发现和修正范围后形成新的 candidate。更早 candidate 永久保持不可消费；只有最新 candidate 通过机械验证与独立审查后才能由首个 ReadinessRevision 绑定。该例外不属于常规任务状态，也不能形成任何 Veronica 平台成熟度声明，并在首个 ReadinessRevision 形成后永久终止。

## Repository ProjectControl 维护

| ID | 状态 | 目标 | 计划 |
|---|---|---|---|
| `PC01` | `planned` | 删除自定义校验脚本并简化当前仓库治理 | [简化 Repository ProjectControl](PC01_SIMPLIFY_REPOSITORY_PROJECT_CONTROL.md) |

## 状态规则

- `planned`：计划可评审，允许存在明确的上游 AcceptanceRevision 与 Digest 占位符，不可派发。
- `ready`：计划和全部输入位于同一个干净、不可变 ReadinessRevision，不含占位符，路径白名单和验证命令可执行。
- `in_progress`：`dispatch_control` 已形成由 Git Commit 锚定的 DispatchRevision；只有当前执行阶段所有权内的路径可以修改。
- `blocked`：命中停止条件，交付物停止写入并保持可审查，等待计划列明的上游 Revision、Architecture Decision Record、环境、授权或其他恢复条件满足。
- `accepted`：AcceptanceRevision 已记录 DeliveryRevision、ProjectControlEvidenceSubjectRevision、覆盖全部适用 ProjectControl Gate 的 ProjectControlGateBindingSetRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization 和剩余风险；单 Gate 切片也使用单成员集合。它由所在 Git Commit 锚定，声明切片关闭并允许下游消费，但不形成任何 Veronica 平台成熟度。
- `superseded`：由新的已索引计划替代，不得继续执行。

状态转换只能按下表发生：

| 起点 | 终点 | 控制阶段 | 必须记录 |
|---|---|---|---|
| `planned` | `ready` | `readiness_control` | 上游 Revision、全部权威绑定与 Digest、路径白名单、验证命令、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence 和 ProjectControlOwnerAuthorization |
| `ready` | `in_progress` | `dispatch_control` | ReadinessRevision、派发主体、范围和时间；DispatchRevision 由当前 Commit 锚定且不记录自身 SHA |
| `ready` 或 `in_progress` | `planned` | `exception_control` | delivery 路径无修改；失效输入、原 Revision、退回原因和 CorrectionRevision；之后必须重新执行 `readiness_control` |
| `ready` 或 `in_progress` | `blocked` | `exception_control` | 命中的停止条件、最新不可变主体、诊断证据、恢复条件和 CorrectionRevision；delivery 路径有修改时先形成 FailureSubjectRevision；ProjectControl Gate 已运行时记录其 ProjectControlGateResult、ProjectControlEvidenceBundle 和 ProjectControlEvidenceManifest，适用平台 Gate 另以无前缀类型记录 |
| `blocked` | `planned` | `exception_control` | 已满足的恢复条件、新上游 Revision 或 Architecture Decision Record，以及记录恢复的 CorrectionRevision；不得以未回滚的 FailureSubjectRevision 为新 Readiness 输入 |
| `in_progress` | `accepted` | `control_closeout` | DeliveryRevision、ProjectControlEvidenceSubjectRevision、覆盖全部 required ProjectControlGateDefinitionRevision 的 ProjectControlGateBindingSetRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization 和剩余风险 |
| `accepted` | `blocked` | `exception_control` | 提交后机械验证失败、已记录 Evidence/Authorization 失效、被纠正 AcceptanceRevision 和 CorrectionRevision |
| `blocked` | `blocked` | `rollback_write` 后接 `exception_control` | 被反转 Revision、精确路径、RollbackRevision、验证结果和仍未满足的恢复条件 |
| `planned`、`blocked` 或 `accepted` | `superseded` | `exception_control` | 替代计划 ID、其已索引 Revision 和 CorrectionRevision；若原状态为 `accepted`，不撤销其历史证据 |

`ready` 或 `in_progress` 任务的 Scope、Non-goals、输入、验证、停止条件或 Rollback 变化时，原派发立即失效。delivery 路径无修改时可以由 CorrectionRevision 退回 `planned`；已有修改时必须先形成 FailureSubjectRevision，再由 CorrectionRevision 标为 `blocked`，不能直接重新就绪。`readiness_control` 只可补齐当前计划的权威绑定、Digest、`ready` 状态，以及本索引和计划明确列明的 `STATUS.md` 字段；`dispatch_control`、`control_closeout` 与 `exception_control` 只可修改各自允许的当前计划字段、本索引状态和计划明确列明的 `STATUS.md` 当前状态字段；`rollback_write` 只可按原 delivery 白名单反转被记录 Revision 的精确变更。所有 Scope 检查必须合并对应基线到当前 `HEAD` 的已提交路径，以及 working、staged、untracked 三类路径。

## 统一范围验证

`readiness_control` 先将其开始时的干净上游或 Bootstrap Revision 赋给 `SLICE_SCOPE_BASE_REV`；`dispatch_control` 使用 ReadinessRevision；`delivery_write` 和 `control_closeout` 使用 DispatchRevision；`exception_control` 与 `rollback_write` 使用进入对应阶段前的最新干净 Revision。以下命令阻止在错误分支上拼接无关 diff，覆盖已提交、working、staged 和 untracked 内容，并输出基线到当前 `HEAD` 的完整路径并集；结果必须逐项落入当前执行阶段的所有权白名单：

```bash
test -n "$SLICE_SCOPE_BASE_REV"
git rev-parse --verify "$SLICE_SCOPE_BASE_REV^{commit}"
git merge-base --is-ancestor "$SLICE_SCOPE_BASE_REV" HEAD
git diff --check "$SLICE_SCOPE_BASE_REV" HEAD
git diff --check
git diff --cached --check
untracked_check_output=$(
  while IFS= read -r -d '' untracked_file
  do
    git diff --no-index --check -- /dev/null "$untracked_file"
    untracked_diff_status=$?
    test "$untracked_diff_status" -le 1 || exit "$untracked_diff_status"
  done < <(git ls-files --others --exclude-standard -z)
)
untracked_check_status=$?
test "$untracked_check_status" -eq 0
test -z "$untracked_check_output"
{
  git diff --name-only --no-renames "$SLICE_SCOPE_BASE_REV" HEAD
  git diff --name-only --no-renames
  git diff --cached --name-only --no-renames
  git ls-files --others --exclude-standard
} | LC_ALL=C sort -u
```

任务还必须按计划执行语义验证，并确认禁止目录和只读权威输入无变更。`readiness_control` 提交前确认所绑定的 BootstrapRevision candidate 或 AcceptanceRevision 是当前父提交的祖先，且当前父提交是沿允许的 `bootstrap_correction` 或 CorrectionRevision 链得到的最新干净控制 Revision；提交后形成由 Git Commit 锚定的 ReadinessRevision，不要求更正后改写历史。`dispatch_control` 提交后确认其唯一父提交为 ReadinessRevision，再形成由当前 Commit 锚定且不记录自身 SHA 的 DispatchRevision；`delivery_write` 和 `control_closeout` 均以该 DispatchRevision 重新运行范围检查。`delivery_write` 中途停止且交付路径有修改时，先在 delivery 白名单内形成 FailureSubjectRevision；该 Revision 不能进入 `control_closeout`。`exception_control` 提交后确认其唯一父提交为进入异常控制前的最新干净 Revision 并形成 CorrectionRevision；`rollback_write` 提交后形成 RollbackRevision，再由新的 `exception_control` 记录回滚结果。DeliveryRevision 形成后必须运行确定性机械验证和独立只读审查；AcceptanceRevision 在提交时写入 `accepted`，并绑定完整 ProjectControlGateBindingSetRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization 和剩余风险。AcceptanceRevision 是终止控制记录并可被下游直接消费，不要求后继 consumption decision、Ledger 或递归审计。已被下游消费的 AcceptanceRevision 只能由新的已索引回滚切片处理。

## Blueprint 基线切片

BootstrapRevision candidate 包含 `AGENTS.md`、根文档、当前计划和本地校验器，但不能记录自身 Commit SHA。root commit 或受限 `bootstrap_correction` 形成 candidate 后，对该精确 Commit 运行机械验证和独立只读审查；`readiness_control` 只选择最新且无阻塞发现的 candidate，记录其精确 Commit、稳定文件 Manifest、校验器 Digest、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence 和 ProjectControlOwnerAuthorization，同步更新 `STATUS.md` 与任务状态后形成 ReadinessRevision。`dispatch_control` 再形成 DispatchRevision。后继切片在上游 AcceptanceRevision 已形成并可消费后补齐精确 Revision 与 Digest。

| ID | 阶段 | 状态 | `delivery_write` 边界 | 计划 | 依赖 |
|---|---|---|---|---|---|
| `BP00` | Blueprint Candidate | `planned` | 项目权威与稳定内核基线 | [项目权威与稳定内核基线](BP00_MINIMUM_ARCHITECTURE_BASELINE.md) | ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 因 PC01 前向修改治理输入而停止消费；待 PC01 完成后重新建立就绪依据 |
| `BP01` | Blueprint Candidate | `planned` | Agent 执行、Context、Workspace、多 Agent | [Agent 执行与多 Agent](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) | BP00 AcceptanceRevision 与 Digest |
| `BP02` | Blueprint Candidate | `planned` | Extension、Provider、Module、Model | [扩展与 Provider 模型](BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | BP01 AcceptanceRevision 与 Digest |
| `BP03` | Blueprint Candidate | `planned` | Business、安全、多租户、数据治理 | [安全与数据治理](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | BP02 AcceptanceRevision 与 Digest |
| `BP04` | Blueprint Candidate | `planned` | ControlPlane、可靠性、运维 | [可靠性与运维](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | BP03 AcceptanceRevision 与 Digest |
| `BP05` | Blueprint Candidate | `planned` | WitnessScenarioRevision、Evaluation、架构验收 | [见证与冻结验收](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) | BP04 AcceptanceRevision 与 Digest |

Blueprint `delivery_write` 顺序执行，因为各切片会更新共同索引和 Architecture Decision Record。若后继调研不写 Blueprint，可在不改变任何权威输入的前提下并行准备。

## 后继任务拓扑

以下只定义依赖和最小边界，不是可派发任务。每个后继仓库切片必须在上游 AcceptanceRevision 已绑定完整 ProjectControl Gate/Evidence、独立只读审查、仓库所有者授权且没有未关闭阻塞发现后，建立独立计划并加入索引；该箭头只表达 Repository ProjectControl 的调度顺序。Veronica 平台 Gate 不能消费 AcceptanceRevision 或其他 ProjectControl Schema，只能消费 GateSubjectRef、EvidenceInputRefSetRevision、GateResult、EvidenceBundle、EvidenceManifest 及具名平台 Decision。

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
AP00  绑定 ApplicationDependencyLock 的 Application 骨架与最小权威存储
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
EVAL00 EvaluationGate + EvaluationProfile + 质量、时延、成本与运维
  |
KF00  KernelFreezeGate + KernelFreezeDecision + KernelBaselineRevision +
      PublicExtensionPort 激活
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

下表是 CT00-CT03 的穷尽式事实覆盖矩阵。`TERMINOLOGY.md` 新增、重命名或删除稳定事实时，必须同步本表，并确保每个事实恰好有一个 Contract owner；角色别名、普通说明词和外部协议官方名称不重复成为平台事实。

| Contract 切片 | 唯一拥有的稳定事实与契约 |
|---|---|
| `CT00` | `ClientApplication`、`ClientApplicationServicePrincipal`、`Tenant`、`Principal`、`CapabilityScopeRef`、`FactVersionRef`、`PlannedTargetRef`；`Conversation`、`ConversationBranch`、`ConversationTurn`、`ConversationMessage`、`Workspace`、`WorkspaceRevision`、`WorkspaceFork`、`WorkspaceSharingPolicy`、`WorkspaceMergePolicy`、`WorkspaceMergeRequest`、`WorkspaceMergeDecision`；`ExecutionIntent`/`ExecutionIntentSnapshot`、`ExecutionGrant`/`ExecutionGrantSnapshot`/`ExecutionGrantStatusSnapshot`、`WorkOrderAdmissionRequest`/`WorkOrderAdmissionDecision`、`WorkOrder`、`UsageSettlementScope`、`ExecutionStatusCauseRef`、`ExecutionStatusTransitionRequest`、`ExecutionStatusRevision`、`ExecutionStatusTransitionDecision`、`ContinuationInputRef`、`WitnessScenarioRef`、`WorkOrderContinuationRef`、`WorkflowRun`、`AgentRun`、`AgentRunSpawnRequest`/`AgentRunSpawnDecision`、`AgentRunHandoffRequest`/`AgentRunHandoffDecision`、`AgentStep`、`ExecutionOriginRef`；`WorkOrderCapabilityGrant`、`AgentRunCapabilityGrant`、`OperationActorRef`、`OperationTargetRef`、`LifecycleTransitionRequest`、`OperationAuthorizationContextRef`、`OperationAuthorizationDecision`、`CredentialGrant`、`PolicyRevision`、`PolicyDecision`、`ExecutionPolicyBindingSetRevision`、`ApprovalRequest`、`ApprovalDecision`、`ApprovalGrant`、`ControlAuthority`、`WorkOrderControlCommand`、`AgentRunSubtreeControlCommand`、`SystemSafetyInterventionDecision`；`PlatformEvent`、`AuditRecord`；`GateSubjectRef`、`EvidenceInputRef`、`EvidenceInputRefSetRevision`、`ContractDependencyMatrix`、`GateDefinitionRevision`、`GateResult`、`EvidenceBundle` 与 `EvidenceManifest`。 |
| `CT01` | `CapabilityPortId`、`CapabilityPortRevision`、`CapabilityPortProfileRef`、`CapabilityPortProfileSetRevision`、`ProviderBindingProfilePairSetRevision`、`ConformanceProfile`、`PublicExtensionPortCandidate`、`ExperimentalExtensionPort`、`KernelInternalPort`；`CapabilityExposurePolicyRevision`、`CapabilityExposurePolicyStatusDecision`、`CapabilityExposurePolicyBindingSetRevision`；`ExternalProviderServiceRef`、`ProviderDefinition`、`ModulePackageRevision`、`ModuleManifest`、`ModuleAdmissionAuthorityRef`、`ProviderConfigurationRevision`、`ProviderConfigurationLifecycleDecision`、`ProviderBindingRevision`/`ProviderBindingRevisionSet`、`ProviderResolutionPolicyRevision`；`SkillImportRequest`、`SkillImportResult`、`SkillPackageRevision`；`ModelOfferingSnapshot`、`ModelRoleBindingSetRevision`、`ModelSelectionPolicyRevision`、`StepModelSelectionDecision`、`ToolOfferingSnapshot`、`ContentPart`；`Artifact`、`ArtifactRevision`、`ArtifactScanDecision`、`BlobObjectRef`、`ArtifactStorePort`；`ModuleTestScenarioRevision`、`TrustProfile`、`IsolationProfile`；`InteropProtocolRevisionRef`、`InteropSdkRevisionRef`、`InteropRoleBindingRevision`、`InteropPayloadMappingRevision` 与 `InteropTransportBindingRevision`。MCP 与 Agent Skills 只通过这些协议中立事实及其具名 Adapter/Importer 角色治理。AgentRuntimePort、ModelInvocationPort、ToolInvocationPort、SkillImportPort 与 SandboxLifecyclePort 是 CapabilityPortId 预留值对应的 Port family 标签，不是额外事实类型。 |
| `CT02` | `ModulePackageLifecycleDecision`、`ModuleInstallationRequest`/`ModuleInstallationDecision`、`InstalledModule`、`ModuleEnablementRequest`/`ModuleEnablementDecision`、`ProviderBindingLifecycleDecision`、`ProviderBindingActivationRequest`/`ProviderBindingActivationDecision`、`ProviderInstance`、`ProviderLease`、`FencingToken`、`ProviderLeaseHeartbeatObservation`、`ProviderLeaseLifecycleDecision`、`SandboxAllocation`、`RuntimeResourceLifecycleDecision`；`SkillPackageLifecycleDecision`、`SkillPackageAdmissionDecision`、`SkillInstallationRequest`/`SkillInstallationDecision`、`InstalledSkill`、`SkillActivationRequest`/`SkillActivationDecision`；`ModuleTestAdmissionGate`、`ModuleTestAdmissionDecision`、`ConformanceSuite`、`ProviderConformanceGate`；`ExecutionCapabilityResolutionDecision`、`ExecutionCapabilitySetRevision`、`ProviderResolutionDecision`、`WorkOrderExecutionManifest`、`CapabilityInvocation`、`InvocationAttempt`、`DispatchDisposition`、`CapabilityInvocationOutcome`、`ExecutionResultRef`、`CapabilityInvocationGateway`、`NetworkEgressGateway`；`AgentPlanObservationRef`、`AgentExecutionPlanRevision`、`AgentPlanTransitionRequest`、`AgentPlanTransitionDecision`、`AgentStepPlanBinding`、`ExecutionContextSourceRef`、`ExecutionContextRevision`、`ConversationHistoryRevision`、`ModelInvocationSnapshot`、`ModelInvocationOutputSnapshot`、`ModelInputAttestation`；`ArtifactPromotionRequest`、`ArtifactDeliveryEligibilityDecision`、`ArtifactDeliveryContract`、`ArtifactDeliveryGateway`；`RecoveryCheckpoint`、`ProviderStateMigrationProfileRevision`、`ProviderStateMigrationRequest`、`ProviderStateMigrationDecision`、`ProviderStateMigrationResult`、`RecoveryResumeRequest`、`RecoveryResumeDecision`、`ProviderCheckpointRef`、`AgentRuntimeStatusObservation`、`RuntimeRecording`、`WorkerLease`、`WorkerLeaseHeartbeatObservation`、`WorkerLeaseLifecycleDecision`、`TransactionalOutboxEntry`、`OutboxPublishAttempt`、`OutboxPublishReceipt`、`InboxProcessingAttempt`、`IdempotentInboxReceipt`、`ReconciliationRecord`，以及 Adapter 私有 `WorkflowHistory`、`RuntimeSession`、`ProviderCursor`、`ProviderCheckpointHandle` 的隔离契约；`BudgetEnvelopeRevision`、`BudgetLedgerSourceRef`、`BudgetLedgerAdjustmentRequest`、`BudgetLedgerAdjustmentDecision`、`BudgetLedgerEntry`、`CapacitySubjectRef`、`CapacityPolicyRevision`、`CapacityPolicyStatusDecision`、`CapacityPolicyBindingSetRevision`、`CapacityAdmissionDecision`、`CapacityReservation`、`CapacityReservationLifecycleDecision`、`ProviderUsageObservation`、`PlatformTechnicalOperationRevision`、`PlatformTechnicalOperationOccurrence`、`PlatformTechnicalOperationOutcome`、`TechnicalUsageSourceRef`、`TechnicalUsageAdjustmentRequest`、`TechnicalUsageAdjustmentDecision`、`TechnicalUsageEntry`、`UsageSettlementScopeClosureDecision`、`UsageFinalizationDecision`、`SettlementEvidence` 和 `NoUsageAttestation`。 |
| `CT03` | `AuthorityTraceMatrix`、`ContractManifest`、`ContractRevision`、`ApplicationFacingContract`、`ContractArtifactGate`、`WitnessScenarioRevision`；`ApplicationDependencyLock`/`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`；`QualifiedExtensionPortCandidate`、`PublicExtensionPort`、`ExtensionFreezeGate`、`ExtensionPortQualificationDecision`；`ReliabilityProfile`/`ReliabilityGate`、`SecurityProfile`/`SecurityGate`、`EvolutionProfile`/`CompatibilityEvolutionGate`、`EvaluationProfile`/`EvaluationGate`；`KernelBaselineRevision`、`KernelFreezeGate`、`KernelFreezeDecision`；`ProviderConformanceCoverageSetRevision`、`ModuleAdmissionGate`、`ModuleAdmissionDecision`/`ModuleAdmissionDecisionSet`；`DeploymentProfile`、`DeploymentProfileQualificationGate`；`ProviderConfigurationRevisionSet`、`FormalProviderActivationSetRevision`、`PolicyBindingSetRevision`、`CredentialAndKeyVersionSet`、`ProductionEnvironmentRevision`、`ProductionReadinessProfile`/`ProductionReadinessGate` 与 `ProductionApprovalDecision`。 |

`BusinessApplication`、`Veronica`、`ControlPlane`、`Worker`、`AgentRuntime`、`Sandbox`、`ExternalProviderService`、`MCPClientAdapter`、`MCPServerAdapter`、`SkillImporter`、`DeterministicReferenceImplementation`、`StructuralIndependenceProbe`、`IndependentRealThinImplementation` 和 `WitnessImplementation` 是角色或实现分类而非另建事实类型；`Provider` 是多个精确 Provider 类型的普通统称。其行为契约归入拥有对应事实或 Port 的切片。`Budget` 只是 `BudgetEnvelopeRevision` 与 `BudgetLedgerEntry` 的普通统称，Witness 运行证据归入 `EvidenceBundle` 与 `EvidenceManifest`。它们因此不获得第二个 CT fact owner。A2A、ACP、AG-UI 与 A2UI 只作为 Kernel Freeze 后的候选协议，不形成当前 CT01 事实或 Kernel v1 Contract obligation。

CT 依赖严格为 `CT00 -> CT01 -> CT02 -> CT03`。CT00 的 FactVersionRef 为既有 singleton fact、Revision、Snapshot、sequence 或 generation 提供封闭版本坐标，PlannedTargetRef 单独表示 initialize/create/allocate/首次 grant 的 expected-absent identity；ContinuationInputRef、WitnessScenarioRef、OperationTargetRef、OperationAuthorizationContextRef 和 EvidenceInputRef 只组合稳定种类、上述中性信封与 Digest，不导入后继 Schema。外层 kind 必须与内层目标类别一致；CT01/CT02/CT03 只能增加各自拥有目标的允许种类和解析规则，不能修改早期信封，目标解析失败必须 fail closed。CT01 只定义可在执行前独立成立的 Port/Profile、PairSet、Package/配置、作用域策略、Offering、Skill Package 与 Artifact 基础事实；安装、启用、激活、运行实例、Skill Package lifecycle/admission、Module test admission、Conformance、解析、调用、计划、恢复、Budget、Capacity、Usage、Artifact 交付和 Gateway 契约统一由 CT02 拥有，使 SkillPackageAdmissionDecision 可以单向消费唯一最新 `registered` SkillPackageLifecycleDecision。CT03 解析 WitnessScenarioRef 与 formal ModuleAdmissionAuthorityRef，拥有聚合 Contract、Qualified/Public 分类和更高成熟度 Gate/Decision。每个切片必须生成 `ContractDependencyMatrix`，逐项证明其 schema/type imports 只指向自身或更早切片；发现反向引用时 ContractArtifactGate 必须 blocked，不能用自然语言声明替代机器校验。ConformanceProfile 在 CT01 不引用 CT02 的 ConformanceSuite；ConformanceSuite 反向声明覆盖 Profile。ProviderStateMigrationProfileRevision 在 CT02 先形成 Contract，CT03 EvolutionProfile 只引用它，不反向定义恢复语义。

`AL00` 只生成并验证 ApplicationDependencyLock，不得同时写 Application 实现；`AP00` 必须绑定该 ApplicationDependencyLock。`XB00` 与 `XB01` 只构建和冻结尚不可运行的 ModulePackageRevision、ProviderDefinition、ProviderConfigurationRevision 与非空 ProviderBindingProfilePairSetRevision，形成唯一最新 `registered` Package/Binding 生命周期决定但不执行 Provider 代码；ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 必须是 PairSet 的精确投影，每个 Binding 的 ProviderDefinition 必须由目标 Package 声明，依赖包 Provider 使用自身独立链。`TA00` 与 `TA01` 的 ModuleTestAdmissionGate 必须分别锁定精确 Package、PairSet 和 ModuleTestScenarioRevision，ModuleTestAdmissionDecision 不得扩大 Gate 或 EvidenceManifest 的范围；`TI00` 与 `TI01` 再依次完成包级测试作用域 ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、配置级 ProviderConfigurationLifecycleDecision=active，以及 Pair 级 ProviderBindingActivationDecision 与调用时授权，随后 `EX00` 与 `EX01` 的 ProviderConformanceGate 才能把完整运行资格链纳入 EvidenceInputRefSetRevision、执行替换测试，并把每个 passed Pair 聚合为只表示 Conformance 覆盖的 ProviderConformanceCoverageSetRevision。各分支可以并行但写边界不得重叠。Repository 调度上，EF00 依赖 EX00/EX01 的 consumable AcceptanceRevision，RL00 依赖 EF00 的 consumable AcceptanceRevision；这些 Revision 不进入平台 Gate。平台语义上，ExtensionFreezeGate 只通过 EvidenceInputRefSetRevision 聚合 ModuleTestAdmissionDecision、ProviderConformanceCoverageSetRevision、替换测试和 StructuralIndependenceProbe 的具名事实及对应 GateResult/EvidenceBundle/EvidenceManifest，再由 ExtensionPortQualificationDecision 形成精确 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate；ReliabilityGate 同样只消费 EF00 形成的具名平台结果和证据。DeterministicReferenceImplementation 和 StructuralIndependenceProbe 都不计入 PublicExtensionPortCandidate 所需的两个 IndependentRealThinImplementation。`RL00`、`SC00`、`CE00`、`EVAL00` 和 `KF00` 不能互相替代成熟度结论，只有 KF00 的 KernelFreezeDecision 能激活 PublicExtensionPort。Kernel Freeze 后严格按 `MODxx build/package -> MTxx test admission -> TIxx test-scoped install/enable/configure-active/activate/authorize -> MCxx provider conformance -> MAxx formal admission -> FIxx formal-authority install/enable/configure-active/activate` 执行；A2A、ACP、AG-UI 与 A2UI 按场景建立 Module Blueprint、Module Contract、Conformance 与 Module 切片，不修改已冻结 KernelBaselineRevision；需要新 PublicExtensionPort 时进入下一 Kernel Revision 的 Extension/Freeze 流程。MAxx 只准入 CoverageSet 的非空子集 PairSet；FIxx 依次形成绑定同一 formal ModuleAdmissionAuthorityRef 的全新安装、启用、配置 active 和激活链，测试 authority 的记录不能复用；ProductionApprovalDecision 形成前，该链不得承载生产流量。PRxx 必须显式绑定 KernelBaselineRevision、指向精确 Application Revision 的 GateSubjectRef、由所需 MAxx 构成的 ModuleAdmissionDecisionSet、ProviderBindingRevisionSet、ProviderConfigurationRevisionSet、FormalProviderActivationSetRevision、PolicyBindingSetRevision、CredentialAndKeyVersionSet、ProductionEnvironmentRevision、DPxx 的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest，以及容量和运维输入；每个生产 Pair 都必须追溯到同一 ProviderConformanceCoverageSetRevision、针对其 Binding 所属 Package 且绑定包含该 Pair 的 ProviderBindingProfilePairSetRevision 的正式 ModuleAdmissionDecision，以及当前有效 formal 运行资格链。依赖包 Provider 不能借主包决定获得资格。PGxx 只能消费 PRxx 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，不能从 Kernel、Module 实现、ModuleTestAdmissionDecision 或 DeploymentProfile 自动推导。
