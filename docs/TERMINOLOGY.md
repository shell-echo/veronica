# Veronica 项目级术语

本文只固定项目级规范命名、最低防冲突边界和文档导航，不替代 Blueprint 或 Contract。BP00、BP00R1、BP00R2、BP00R3 与 BP00R4 均已通过各自的 AcceptanceRecord 与 package-external trusted tuple 被接受。当前 selected accepted BlueprintRevision 是 `veronica-blueprint-kernel-v1-revision-0011`，record identity/trusted record ID 为 `61e38343-a3fc-46ea-9d88-c6c9dc166405`，record Digest 为 `sha256:3f69e0caae878730a4164b5976d4483f73b182248e43e26ff83f6c5d09f135a0`。r5、r6、r8、r9 与 r10 保持 immutable unaccepted history；r7 是历史 accepted revision，不是当前 downstream selection。BP01 当前为 `in_progress`，reconciliation、exact review、readiness transition 与 separate dispatch 已完成，successor proposal preparation 正在进行，Blueprint implementation 尚未开始；BP02-BP05 仍为 `planned`。Canonical writer 仍需独立授权与新的 writer-time baseline；D4、历史 verdict 或本 proposal 均不替代这些步骤。Contract、Application、TF00、Gate/Evidence 和后继平台成熟度均未开始。后继 Contract 不得直接从本文补齐字段、状态机、CAS、并发、Gate 或兼容语义。

正式架构含义以 accepted BlueprintRevision 与适用 ADR Decision Revision 为准，机器编码以其授权的 ContractRevision 为准。项目术语变化必须由精确上游 owner 形成新 Revision，并同步本文的导航性摘要。

## 命名规则

- 平台事实、命令、决定、Revision 和正式接口使用无空格 PascalCase，例如 `WorkOrderAdmissionDecision`。
- 自然语言角色可以保留空格；首次进入规范语义时必须指向正式名称，例如 Business Application 指向 `BusinessApplication`。
- `Revision` 表示不可变版本；短期运行对象使用 `Instance`、`Session`、`Allocation` 或 `Lease`，不能称为 Revision。
- `Request`、`Command`、`Decision`、`Grant`、`Record`、`Receipt`、`Observation` 和 `Evidence` 分别表示请求、命令、决定、授权、记录、回执、观测和证据，不得互换。
- 禁止在规范文本中单独使用 `Run`、`Branch`、`Checkpoint`、`History`、`Snapshot`、`Profile`、`Manifest`、`Evidence`、`Gateway`、`Admission`、`Activation` 或 `Revision`；必须增加作用域限定。
- 外部协议保留官方名称，但规范 Revision、SDK Revision、实现 Revision、角色、Payload Mapping 与 Transport Binding 分别治理。
- 代码类型、表、API、Schema、service、目录或文件位置不自动成为同名规范概念，也不决定其权威或稳定性。

## 最低项目词汇

下表是导航性摘要。精确字段、状态和生命周期只在 canonical Blueprint/Contract 中定义。

| 术语 | 最低防冲突边界 |
|---|---|
| `BusinessApplication` | Veronica 之外的业务系统角色，保留业务与商业事实权威。 |
| `ClientApplication` | BusinessApplication 在 Veronica 内的产品/入口投影；不是 BusinessApplication 本身。 |
| `ClientApplicationServicePrincipal` | 绑定一个 ClientApplication 的可审计服务主体；不自动获得任一 Tenant 权限。 |
| `Tenant` | 一个 ClientApplication 下的产品作用域隔离投影；精确 lineage 见 ADR-BP00-001。 |
| `Principal` | 一个 Tenant 下的可审计主体投影；不是业务用户事实源。 |
| `Veronica` | 平台领域和自身事实权威。`Platform` 只作普通说明词，不是并列事实所有者。 |
| `CapabilityScopeRef` | 表达归属、可见或激活目标 lineage；不授予 discovery、resolution、installation、activation、dispatch 或数据访问。 |
| `OperationActorRef` | 表达已认证操作主体；不自行授予权限。 |
| `FactVersionRef` | 指向已经存在的不可变事实/版本；不能表达尚未创建目标。 |
| `PlannedTargetRef` | 表达 expected-absent 的计划目标；成功创建后不能继续冒充既有事实引用。 |
| `WorkOrder` | 经平台准入后形成的受治理任务。普通 WorkOrder identity 不是开放扩展 namespace。 |
| `AgentRun` | 受治理 Agent 执行节点；root/child 等角色不创建平行事实类型。 |
| `CapabilityInvocation` | 一次逻辑受治理能力操作；不等于某次网络或 Provider 尝试。 |
| `InvocationAttempt` | 一个 CapabilityInvocation 的一次不可变派发尝试；不能改变逻辑调用身份。 |
| `PlatformEvent` | 从平台事实归一化的追加式事件；不能覆盖当前状态。 |
| `Artifact` / `ArtifactRevision` | 逻辑内容身份与不可变内容版本；内容存在不等于具有交付资格。 |
| `AuditRecord` | 安全/管理操作的追加式审计记录；不能替代被审计的权威事实或决定。 |
| `RuntimeRecording` | 受治理回放/调试记录；不是当前状态、Audit 或 Telemetry。 |
| `Telemetry` | Trace、Metric、Log、health 等非权威观测层的统称。 |
| `WitnessScenarioRevision` | 锁定见证场景的不可变输入身份；一次运行或 Repository review 不能替代平台 Gate/Evidence。 |

`WorkflowRun`、Conversation/Workspace/Context/Memory、Recovery、Capability Port/Profile、Provider/Module/Skill、Model、Artifact lifecycle、policy/approval/credential、usage/budget/capacity、Gate/Evidence 等详细候选概念分别由 BP01-BP05 处理。除 accepted BP00 BlueprintRevision 已明确 retain 的最低边界外，它们在对应上游被 accepted 前不能由本文提升为稳定 Kernel 事实。

`Provider` 只可作为未来精确 ProviderDefinition、Binding、Instance 或 ExternalProviderService 等概念的自然语言统称，不是独立事实所有者。`ControlPlane`、Worker、AgentRuntime、Sandbox、Adapter 和 Gateway 是可被 Application 拆分或合并的角色；角色不因执行或保存数据而获得领域权威。

RuntimeSession、WorkflowHistory、ProviderCheckpointHandle、ProviderCursor、Provider 文件/消息 ID、Thread ID、Pod ID、VM ID 和 Container ID 默认属于框架、Provider 或 Adapter 私有观察。平台可以保存受保护引用或 Digest，但不能让私有值决定授权、终态、Artifact 交付、技术用量或成熟度。

## 必须分离的判断

| 判断 | 只回答 | 不自动产生 |
|---|---|---|
| identity | 这是谁/哪个不可变版本 | scope、eligibility、authorization、applicability 或 trust |
| scope | 属于/可见于哪个 lineage | discovery、resolution、dispatch 或权限 |
| Discoverability | 是否可观察候选存在 | resolution、installation 或 invocation |
| Resolvability | 是否可绑定精确实现/Profile | dispatch 或操作授权 |
| Dispatchability | 精确操作当前是否可派发 | 成功、重试安全或成熟度 |
| applicability | accepted 规则是否要求精确 obligation | subject 自报豁免或 Gate 通过 |
| integrity | canonical/content Digest 是否一致 | authenticity、acceptance、release authority 或 supply-chain trust |

未知、缺失、冲突、过期、跨 lineage 或不可解析输入 fail closed。Provider、Module、Application 或被测 subject 不能自行声明 accepted obligation 为 `not_applicable`。

## 信息分层

- **Authoritative State**：由唯一逻辑 authority 通过受治理决定和并发边界形成当前事实。
- **Audit**：追加记录安全、管理和权限操作，不覆盖 Authoritative State。
- **Recording**：用于回放、调试或质量分析的受治理执行表示，不冒充状态或 Audit。
- **Telemetry**：可以采样、聚合、丢失和过期的运行观测，不承担权威状态。

四层的精确来源、不可变性、保留、删除和消费限制见 canonical Blueprint；数据与访问策略由 BP03 细化。

## Revision、稳定性与成熟度

`BlueprintRevision identity + canonical Digest` 与 `ADR Decision Revision identity + canonical Digest` 是独立的 VCS-neutral 内容身份。Git commit、branch、tag、路径和 working tree 只可作为可选 Repository provenance/location，不能成为内容 identity、canonical Digest、必填验证输入或 applicability 输入。accepted BP00 BlueprintRevision 的成员、canonicalization、自引用规避和无 Git Fixture 见 [Blueprint 入口](../spec/blueprint/README.md) 与 ADR-BP00-003。

Contract Stability 使用六个候选 Tier：`application_facing_stable`、`public_extension_stable`、`internal_governed`、`persistent_internal`、`experimental`、`adapter_private`。它们是兼容/迁移承诺类别，不是成熟度顺序；精确 consumer、owner、versioning、promotion/demotion/removal 规则见 ADR-BP00-002。

Blueprint Candidate、Contract、Application input lock、Application baseline、platform integration、extension qualification、reliability、security、compatibility evolution、kernel freeze、Evaluation、module admission、deployment qualification、production readiness 和 production approval 是不可互换的层级。正式名称、顺序、输入、Evidence 和 Decision 只能由 future accepted Blueprint/Contract 固定。Repository 计划状态、提交或审查不能提升为其中任一结论。

## 仓库路径职责

| 路径 | 职责 |
|---|---|
| `spec/blueprint/` | Blueprint、架构边界、ADR 与验收 obligation 的 canonical 根路径 |
| `spec/contract/` | future machine Contract、Fixture 和 Conformance 资产根路径；目录存在不形成 Contract authority |
| 仓库根实现 workspace | future Application 实现位置；不预设固定 `application/` 目录 |
| `modules/` | future 可独立准入的 Module 生命周期资产 |
| `plans/` | 唯一可派发实施切片索引；不是平台事实或 Gate/Evidence |

目录位置不决定权威。Blueprint -> Contract -> Application 的单向顺序始终适用。
