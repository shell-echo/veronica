# Veronica 规范术语

本文固定项目级命名规则与最低语义边界，用于指导 Blueprint 和切片计划。Blueprint 负责补全领域不变量与生命周期，Contract 负责形成机器可执行定义；本文不替代二者。正式术语发生变化时，必须通过 Architecture Decision Record 记录原因、影响范围和兼容策略，并同步所有引用。

## 命名规则

- 平台事实、命令、决定、Revision 和正式接口使用无空格 PascalCase，例如 `WorkOrderAdmissionDecision`。
- 自然语言角色或行业概念可以保留空格，例如 Business Application；首次用于事实模型时必须指向对应正式术语。
- `Revision` 表示不可变版本；短期运行对象必须使用 `Instance`、`Session`、`Allocation` 或 `Lease`，不能称为 Revision。
- `Request`、`Command`、`Decision`、`Grant`、`Record`、`Receipt` 和 `Evidence` 分别表示请求、命令、决定、授权、记录、回执和证据，不得互换。
- 禁止在正式语义中单独使用 `Run`、`Branch`、`Checkpoint`、`History`、`Snapshot`、`Attestation`、`Manifest`、`Profile`、`Evidence`、`Gateway`、`Admission`、`Activation` 或 `Revision`；必须添加作用域限定。
- 外部协议保留官方名称；协议角色、Payload 与 Transport Binding 分别命名。

除非某个事实另有更严格的初始化矩阵，本文所称“前序 Decision、单调 sequence 与 CAS”统一表示：同一逻辑键的首个 Decision 必须省略前序、取 sequence=1 并执行 create-if-absent CAS；后继必须绑定唯一当前 Decision、取前序 sequence+1 并执行 compare-and-swap。Contract 必须为每种结果列出必填、省略和互斥字段，不能让首个决定引用不存在的前序。

## 系统角色与身份

| 术语 | 最低语义 |
|---|---|
| `BusinessApplication` | Veronica 之外的业务系统角色，拥有用户、组织、产品、订单、支付、Entitlement 和商业结算事实；一个 BusinessApplication 可以注册一个或多个 ClientApplication。 |
| `ClientApplication` | `BusinessApplication` 在 Veronica 内的注册调用方与产品入口投影，绑定唯一外部 BusinessApplication 身份；不复制商业事实。 |
| `ClientApplicationServicePrincipal` | 经验证、可审计的 BusinessApplication 服务身份投影，绑定且只绑定一个 ClientApplication，用于管理该 ClientApplication 作用域的共享能力与策略；不绑定或伪造 Tenant，也不自动获得任一 Tenant 内权限。 |
| `Tenant` | Veronica 的数据、资源、策略和配额隔离边界，绑定且只绑定一个 ClientApplication；跨 ClientApplication 的同一业务组织在 Veronica 中使用不同 Tenant 投影，不能隐式共享能力或数据。 |
| `Principal` | 经验证、可审计的调用主体投影，绑定且只绑定一个 Tenant，可以代表用户、服务或自动化身份；同一外部用户跨 Tenant 使用不同投影，不成为业务用户事实源。 |
| `CapabilityScopeRef` | 能力拥有、可见与激活的不可变判别联合。`scope_kind=platform` 省略 ClientApplication、Tenant 与 Principal；`client_application` 只绑定 ClientApplication 并省略 Tenant/Principal；`tenant` 绑定 ClientApplication 与从属于它的 Tenant 并省略 Principal；`principal` 绑定完整 ClientApplication/Tenant/Principal 谱系。双填、漏填或交叉谱系 fail closed。作用域转换必须满足 `target.is_same_lineage(source)` 且 `target.depth >= source.depth`：platform 是所有合法谱系的根；client_application 要求目标具有同一 ClientApplication；tenant 进一步要求同一 Tenant；principal 进一步要求同一 Principal。任何较窄作用域都不能扩大上级作用域，Business Principal 不能把私有资产提升到更宽作用域。 |
| `Veronica` | 领域系统与平台事实权威。 |
| `ControlPlane` | 获授权执行准入、解析、调度、策略和终态转换的组件，不是独立事实所有者。 |
| `Worker` | 在 Lease 与 Fencing 约束下执行操作的工作角色。 |
| `AgentRuntime` | 执行 Agent Loop、Prompt 组装和框架私有状态的运行角色。 |
| `Sandbox` | 提供隔离文件、进程、网络或桌面资源的执行环境角色。 |
| `ExternalProviderService` | Veronica 之外提供模型、工具、Sandbox 或其他能力的服务。 |
| `ExternalProviderServiceRef` | Veronica 对具体外部服务、账户、区域和 Endpoint 范围的稳定引用；不复制外部服务私有状态。 |

`Platform` 仅作为 Veronica 的普通说明词使用，不能在 Contract 中成为与 Veronica、ControlPlane 并列的事实所有者。

`Provider` 仅作为 `ProviderDefinition`、`ProviderBindingRevision`、`ProviderInstance` 与 `ExternalProviderService` 的自然语言统称，不是独立事实类型或事实所有者；规范性规则必须使用实际适用的精确类型。

## Conversation 与 Workspace

| 术语 | 最低语义 |
|---|---|
| `Conversation` | 多轮交互的持久容器；绑定且只绑定同一谱系的 ClientApplication 与 Tenant，不能跨 Tenant 或跨 ClientApplication 移动、合并或共享。 |
| `ConversationBranch` | Conversation 内有来源关系的有序交互分支；继承 Conversation 的 ClientApplication/Tenant 谱系，不得简称为 Branch。 |
| `ConversationTurn` | 一次用户请求及其平台响应的逻辑分组；继承所在 ConversationBranch 的 ClientApplication/Tenant 谱系，是否产生执行任务由准入结果决定。 |
| `ConversationMessage` | ConversationBranch 中不可变、有来源和顺序的消息事实；继承所在 Branch 的 ClientApplication/Tenant 谱系。 |
| `Workspace` | Tenant 范围内文件与工作状态的逻辑容器。 |
| `WorkspaceRevision` | Workspace 的不可变 source cut。 |
| `WorkspaceFork` | 从 WorkspaceRevision 创建的隔离可写分支。 |
| `WorkspaceSharingPolicy` | 约束 WorkspaceRevision 与 WorkspaceFork 只读共享、写入范围和可见性的不可变策略版本。 |
| `WorkspaceMergePolicy` | 约束 WorkspaceFork 合并资格、冲突处理、合并结果处理和 CAS 条件的不可变策略版本。 |
| `WorkspaceMergeRequest` | OperationActorRef 请求将精确 WorkspaceFork 的物化 head WorkspaceRevision 合并到目标 Workspace 当前 Revision 的不可变请求；绑定 OperationActorRef、CapabilityScopeRef、WorkspaceMergePolicy、源 WorkspaceFork 及其所属 Workspace、目标 Workspace、源/目标 Revision 与 Digest、payload Digest、OperationTargetRef、幂等身份和 expected-current 目标 Revision。Actor、CapabilityScopeRef、源 Fork、源 Workspace 与目标 Workspace 必须属于同一 ClientApplication/Tenant 谱系；跨 Workspace 合并只有在 WorkspaceMergePolicy 明确允许时才可请求，跨 Tenant 或跨 ClientApplication 始终拒绝。 |
| `WorkspaceMergeDecision` | 对 WorkspaceMergeRequest 作出的 `merged`、`conflicted` 或 `denied` 不可变决定；绑定同一 Request、OperationAuthorizationDecision、精确 WorkspaceMergePolicy、谱系校验、冲突与结果 Digest、前序 Decision、单调 sequence 与 CAS。只有 `merged` 原子产生目标 Workspace 的新 WorkspaceRevision；其他结果不得改变目标，也不能产生可被提升的伪结果。 |

父 `WorkspaceRevision` 可以只读共享；写入只能发生在明确授权的 `WorkspaceFork`。若后续增加其他写入模式，必须由新的 `WorkspaceSharingPolicy` 明确命名和治理；禁止无记录的共享写入和最后写入覆盖。

## 请求、准入与执行

| 术语 | 最低语义 |
|---|---|
| `ExecutionIntent` | 由 BusinessApplication 签发的不可变任务意图。 |
| `ExecutionIntentSnapshot` | Veronica 保存并验证的 ExecutionIntent 投影，不改变原始签发权。 |
| `ExecutionGrant` | BusinessApplication 签发的有版本、有效期、作用域和撤销语义的商业执行授权。 |
| `ExecutionGrantSnapshot` | Veronica 在准入时固化的已验证授权快照。 |
| `ExecutionGrantStatusSnapshot` | Veronica 在受治理操作时保存的、由 BusinessApplication 签名状态或撤销序列验证得到的时限性 Grant 状态投影；绑定 ExecutionGrantSnapshot、发行者 sequence、观测时间和 `active`、`expired` 或 `revoked`，不能把已撤销 Grant 恢复为 active。 |
| `WorkOrderAdmissionRequest` | 将 ExecutionIntent、ExecutionGrant、Tenant、ClientApplication、Principal、计划生成的 WorkOrder identity、计划生成的 UsageSettlementScope identity 和幂等身份提交给 Veronica 的准入信封；Request 与处于 `open` 初态的 UsageSettlementScope 必须以 planned Scope identity 执行 create-if-absent CAS 并原子持久化，使准入期平台技术操作具有合法计量范围。Intent 与 Grant 的签发者必须匹配 ClientApplication 绑定的唯一 BusinessApplication，Tenant 必须从属于该 ClientApplication，Principal 必须从属于该 Tenant，任一交叉谱系输入都必须拒绝。 |
| `WorkOrderAdmissionDecision` | Veronica 对准入请求作出的接受或拒绝事实；两种结果都绑定 Request 已原子创建的 UsageSettlementScope。接受结果以 planned WorkOrder identity 执行 create-if-absent CAS，并与 WorkOrder、WorkOrderCapabilityGrant 及其初始化 ExecutionStatusTransitionDecision/Revision 原子提交；拒绝结果不产生这些事实。重复 Request 必须解析为同一 Scope 与同一 Decision，不得创建第二个结算范围。 |
| `WorkOrder` | 仅在准入接受后创建的已治理任务。 |
| `FactVersionRef` | 指向已经存在的不可变事实或状态版本的中性封闭坐标；绑定目标稳定身份、目标类别、Digest，并按目标类别恰好使用 `fact_id`、`revision_id`、`snapshot_id`、`sequence` 或 `generation` 之一，不能填自由文本、同时填多个坐标、指向尚未写入权威事务视图的目标或把观测时间冒充版本。它可以指向同一原子事务中已经先写入并验证、但尚未提交的较早成员；引用者与目标必须共同提交或共同回滚，成员顺序必须无环且可重放，不能用它表达 PlannedTargetRef。拥有目标类型的 Contract 切片只增加允许类别及其坐标解析规则，不能修改本信封。 |
| `PlannedTargetRef` | 只用于 `initialize`、`create`、`allocate` 或首次 `grant` 的 expected-absent 目标信封；绑定 `target_kind`、计划生成的稳定 identity、创建 Request 身份与 payload Digest、`expected_absent=true` 和幂等身份，不伪装成 FactVersionRef。成功创建后，后继操作必须改用指向已形成事实的 FactVersionRef；其他动作不得接受 PlannedTargetRef。 |
| `ExecutionStatusCauseRef` | WorkOrder、WorkflowRun 或 AgentRun 状态转换原因的中性、不可变类型化引用；绑定 `cause_kind`、FactVersionRef 与观测时间，不导入目标 Schema。`cause_kind` 必须映射到 FactVersionRef 的同一目标类别，否则 fail closed。CT02 可以增加 AgentRuntimeStatusObservation、Outcome、Deadline 或恢复结果等允许种类；未知种类、Digest 不匹配或未收敛结果 fail closed。 |
| `ExecutionStatusTransitionRequest` | OperationActorRef 对精确 WorkOrder、WorkflowRun 或 AgentRun 请求一个列明状态转换的不可变信封；绑定 CapabilityScopeRef、OperationTargetRef、ExecutionStatusCauseRef、payload Digest、幂等身份和原因。`transition_kind=initialize` 的 OperationTargetRef 必须使用 PlannedTargetRef 并省略期望当前 ExecutionStatusRevision；其他转换必须使用 FactVersionRef 绑定它。WorkOrder 初始化原因绑定 WorkOrderAdmissionRequest，WorkflowRun 初始化原因绑定既有 WorkOrder，AgentRun 初始化原因绑定 AgentRunSpawnRequest；初始化 Request 不引用尚未形成的 Decision。 |
| `ExecutionStatusRevision` | Veronica 对精确 `subject_kind=work_order\|workflow_run\|agent_run` 拥有的不可变权威状态版本；绑定主体身份、规范状态、terminal 标志、可选前序 Revision、单调 sequence、产生它的 ExecutionStatusTransitionDecision 与 Digest。每个主体只有唯一最新 Revision；terminal Revision 不能被 Runtime Observation、重试或普通控制命令覆盖。 |
| `ExecutionStatusTransitionDecision` | 对 ExecutionStatusTransitionRequest 作出的 `applied` 或 `denied` 不可变决定；绑定同一 Request、解析后的 ExecutionStatusCauseRef、状态机 Revision、适用权威、前序 Decision、单调 sequence 与 CAS。普通转换的权威是 OperationAuthorizationDecision，列明 reduction-only 转换可以改为精确 SystemSafetyInterventionDecision；WorkOrder 初始化直接绑定接受的 WorkOrderAdmissionDecision，WorkflowRun 初始化绑定 OperationAuthorizationDecision，AgentRun 初始化绑定 AgentRunSpawnDecision 及其 OperationAuthorizationDecision。每个主体的 Decision 链首个结果才省略前序 Decision 并取 sequence=1；初始化 Request 始终省略前序 ExecutionStatusRevision，并以主体 identity 执行 create-if-absent CAS。若先前初始化被 denied，后续 applied 初始化必须绑定前序 Decision 并递增 sequence，但仍省略前序状态 Revision；成功时分别与 WorkOrder、WorkflowRun，或 AgentRun 及其 AgentRunCapabilityGrant 原子产生。其他 `applied` 结果必须绑定前序 Decision 与期望当前 Revision，并原子产生唯一后继 ExecutionStatusRevision。父级 WorkOrder 缩减、终态传播和 AgentRun 子树规则必须确定且不能被子级转换扩大。 |
| `ContinuationInputRef` | WorkOrder 继续准入可携带的中性、不可变输入引用；绑定 `input_kind`、FactVersionRef 与来源证明，不导入目标对象 Schema。CT02 为 `recovery_checkpoint` 等运行期种类补充目标解析与验证，未知种类 fail closed。 |
| `WitnessScenarioRef` | 早期 Contract 切片引用后续 WitnessScenarioRevision 的中性、不可变引用；绑定指向该 Revision 的 FactVersionRef 与用途，不导入场景 Schema。CT03 必须解析并验证目标，未解析前只能形成 blocked GateResult，不能运行 Witness。 |
| `WorkOrderContinuationRef` | 新 WorkOrderAdmissionRequest 到既有 WorkOrder 的不可变来源引用，绑定继续原因、前序终态或暂停状态、可选 ContinuationInputRef 与结果 Digest；本 Ref 不导入运行期 Manifest Schema，CT02 在新请求被接受后创建新的 WorkOrderExecutionManifest，不能原地扩大前序 WorkOrder。 |
| `WorkflowRun` | 为 WorkOrder 持久化的编排实例。 |
| `AgentRun` | Agent 执行树节点；通过 `role=root` 或 `role=child` 表达角色，不创建 Root Agent 或 Sub-agent 事实类型。 |
| `AgentRunSpawnRequest` | OperationActorRef 请求在同一 Tenant 与 WorkOrder 谱系下创建 role=root 或 role=child AgentRun 的不可变请求；绑定 WorkflowRun、计划生成的 AgentRun identity、目标与结果回传方式、从父 Grant 收缩得到的 proposed grant 输入与 Digest、Workspace source cut 的 OperationTargetRef、OperationAuthorizationContextRef、payload Digest 和幂等身份，不引用尚未形成的 AgentRunCapabilityGrant。root 必须省略父级且绑定 WorkOrder 的唯一 root slot；child 必须绑定父 AgentRun 及其 expected-current ExecutionStatusRevision。 |
| `AgentRunSpawnDecision` | 对 AgentRunSpawnRequest 作出的 `created` 或 `denied` 不可变决定；绑定 OperationAuthorizationDecision、OperationAuthorizationContextRef 中由 CT02 解析的 WorkOrderExecutionManifest 允许模式和容量输入、适用父级或 WorkflowRun 当前状态、前序 Decision、单调 spawn sequence 与 CAS。`created` 原子产生唯一 AgentRun、由 proposed grant 输入固化的 AgentRunCapabilityGrant，以及产生初始 ExecutionStatusRevision 的 ExecutionStatusTransitionDecision；`denied` 不产生三者。重复 root、跨 Tenant/WorkOrder、扩大的 Grant、未分配资源或重复 AgentRun identity 必须拒绝。 |
| `AgentRunHandoffRequest` | OperationActorRef 请求在 `child` 或 `successor` 模式下把列明执行责任从源 AgentRun 转移给既有目标 AgentRun 的不可变请求；source 与 target 必须不同且属于同一 Tenant/WorkOrder，v1 两种模式的 target 都必须是 source 的直接 child，祖先、sibling、无关后代或跨分支目标必须拒绝。`child` 绑定委派范围与结果回传到 source 的路由；`successor` 绑定 source 不再恢复的排他责任接替。Request 还绑定源/目标 expected-current ExecutionStatusRevision、收缩后的授权与资源输入、OperationAuthorizationContextRef、payload Digest、幂等身份和 expected-current handoff sequence。 |
| `AgentRunHandoffDecision` | 对 AgentRunHandoffRequest 作出的 `applied` 或 `denied` 不可变决定；绑定 OperationAuthorizationDecision、OperationAuthorizationContextRef 中由 CT02 解析的 WorkOrderExecutionManifest 允许模式和容量输入、直接父子拓扑校验、所需源/目标状态转换、授权与资源收缩、结果路由、前序 Decision、单调 sequence 与 CAS。`applied` 必须与产生源/目标唯一后继 ExecutionStatusRevision 的 ExecutionStatusTransitionDecision 同事务提交，AgentRunHandoffDecision 本身不直接改变状态。`child` 原子使 source 进入 waiting_on_child、target 进入 runnable/running，target 终结后 source 才可按显式结果继续；`successor` 原子使 source 进入不可恢复的 handed_off 终态并让 target 获得列明排他责任。相同 expected-current 只能有一个成功后继；self-handoff、非法拓扑、同时持有排他责任或扩大 Grant、Budget、容量与 Workspace 写范围必须拒绝。 |
| `AgentStep` | AgentRun 内有单调 sequence 的执行边界；模型选择、受控 fallback 和计划切换只能在明确的 AgentStep 边界发生。AgentStep 本身不依赖可选计划 Schema。 |
| `AgentPlanObservationRef` | 触发计划建立或重规划的不可变、封闭联合引用；Contract 明确枚举 PlatformEvent、CapabilityInvocationOutcome、ArtifactRevision 和其他允许种类及各自必填身份与 Digest，新增种类必须形成新 ContractRevision，不能使用自由文本或未注册对象。 |
| `AgentExecutionPlanRevision` | AgentRun 可选的不可变执行计划版本，绑定 owning AgentRun、可选前序计划、严格递增 generation、目标、前置假设、步骤或依赖图、预期结果、停止条件和来源 Digest；动态调整通过新 Revision 表达，不能原地覆盖。初始计划 generation 固定为 1，后继计划只能引用同一 AgentRun 的当前计划。它是运行期平台事实，不等同于 `plans/` 中的项目实施切片计划。 |
| `AgentPlanTransitionRequest` | OperationActorRef 在精确 AgentStep 边界请求 `initialize` 或 `replan` 的不可变信封；绑定 owning AgentRun/AgentStep、AgentPlanObservationRef 集合、计划生成的新 Plan identity 与内容 Digest、OperationAuthorizationContextRef、payload Digest 和幂等身份。initialize 必须表达 current-plan expected-absent、计划 generation=1 并省略旧计划；replan 必须绑定唯一当前旧计划 FactVersionRef、expected-current generation/Digest，并提出 generation=旧值+1 的内容。 |
| `AgentPlanTransitionDecision` | 对 AgentPlanTransitionRequest 作出的 `applied` 或 `denied` 不可变决定；绑定同一 Request、OperationAuthorizationDecision、前序 Transition Decision、全局单调 transition sequence 与 CAS。整个 Decision 链的首个结果省略前序并取 sequence=1；若此前存在 denied，后续成功 initialize 仍绑定前序并递增 sequence，但 current-plan 条件保持 expected-absent。applied initialize 原子产生 generation=1 的 AgentExecutionPlanRevision 并设置 current-plan slot；applied replan 原子产生同一 AgentRun 的 generation=旧值+1 后继并替换 current slot。denied 或 CAS 冲突不创建 PlanRevision、不改变当前计划。相同 expected-current 只能有一个 applied 后继。新计划必须保持在 WorkOrderExecutionManifest、当前 ExecutionGrantStatusSnapshot、Capability Grant、ExecutionPolicyBindingSetRevision 和 BudgetEnvelopeRevision 范围内；需要扩大任一边界时必须暂停当前 WorkOrder，由带 WorkOrderContinuationRef 的新 WorkOrderAdmissionRequest 形成后继 WorkOrder。 |
| `AgentStepPlanBinding` | CT02 在 AgentStep 开始前形成的不可变绑定；将精确 AgentStep 连接到唯一当前 AgentExecutionPlanRevision、计划节点和最近 AgentPlanTransitionDecision，绑定 expected-current generation、transition sequence 与 Digest。无计划 AgentStep 明确省略该绑定，不能用空计划伪装。 |
| `ExecutionCapabilityResolutionDecision` | 在接受 WorkOrderAdmissionRequest 后、执行开始前，对精确 CapabilityScopeRef、CapabilityExposurePolicyBindingSetRevision、ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision、ProviderBindingActivationDecision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationDecision、SkillActivationDecision、ExecutionGrantSnapshot、Capability Grant 和候选 Digest 作出的不可变解析决定；绑定唯一输出 ExecutionCapabilitySetRevision 或拒绝原因。运行时变化由 OperationAuthorizationDecision 重新取交集，不能改写本决定。 |
| `ExecutionCapabilitySetRevision` | ExecutionCapabilityResolutionDecision 产生的语义无序、不可变能力上限集合；绑定允许的 CapabilityPortProfileSetRevision、ProviderBindingRevision、InstalledModule、InstalledSkill、SkillPackageRevision、全部来源 Decision 与集合 Digest。运行中发现的 ToolOfferingSnapshot 必须来自集合内 Binding 并继续满足当前作用域策略，随后单独进入模型可见输入和操作授权；集合成员不自动授予单次操作权限，运行时仍须重验撤销和当前 ExecutionGrantStatusSnapshot。准入后的新激活不能加入既有集合，只能由新 WorkOrderAdmissionRequest 产生后继 WorkOrder；撤销、过期、策略更新和安全缩减立即使既有成员不可用，但不改写历史集合。 |
| `WorkOrderExecutionManifest` | 绑定 WorkOrder、ExecutionIntentSnapshot、ExecutionGrantSnapshot、WorkOrderAdmissionDecision、ExecutionCapabilityResolutionDecision、ExecutionCapabilitySetRevision、ProviderBindingRevisionSet、ModelRoleBindingSetRevision、ProviderResolutionPolicyRevision、ModelSelectionPolicyRevision、ExecutionPolicyBindingSetRevision、BudgetEnvelopeRevision、允许的 AgentRun Spawn/Handoff 模式和执行输入的不可变 Manifest；ProviderBindingRevisionSet 必须等于 ExecutionCapabilitySetRevision 的 Provider 子集，模型与 Skill 候选也必须是该能力集合的子集，每次实际选择由对应 Decision 固化。 |
| `CapabilityInvocation` | 一次受治理能力调用，拥有幂等、副作用和结果身份；绑定精确 CapabilityPortProfileRef、ProviderResolutionDecision、OperationAuthorizationDecision 及其中与操作时刻一致、状态为 `active` 的 ExecutionGrantStatusSnapshot。目标 ProviderBindingRevision 与 Port/Profile 必须属于 WorkOrderExecutionManifest 的 ExecutionCapabilitySetRevision。Tool 调用还必须绑定授权时使用的精确 ToolOfferingSnapshot，且该 Snapshot 声明同一 CapabilityPortProfileRef 并来源于集合内 Binding。 |
| `InvocationAttempt` | CapabilityInvocation 的一次不可变派发尝试；绑定 attempt sequence、Worker、ProviderBindingRevision、ProviderLease、FencingToken、目标 Transport、payload Digest、开始时间和幂等身份。多个 Attempt 不能改变 Invocation 的逻辑身份，同一 sequence 不同 Digest 或旧 FencingToken 必须拒绝。 |
| `DispatchDisposition` | 对精确派发主体是否离开 Veronica 派发边界的追加式知识事实；`subject_kind` 只能是 InvocationAttempt、OutboxPublishAttempt 或 PlatformTechnicalOperationOccurrence，并绑定主体身份与 Digest、`not_dispatched`、`confirmed_dispatched` 或 `possibly_dispatched`、观测证据、前序 Disposition、单调 sequence 与 CAS。相同当前知识只能有一个后继，未决状态只能由 ReconciliationRecord 支撑的后继 Disposition 收敛，不能改写原事实。 |
| `CapabilityInvocationOutcome` | 对精确 CapabilityInvocation 追加的逻辑执行结果，区分 `pending`、`succeeded`、`failed`、`cancelled` 和 `unknown`；绑定条件性 ExecutionResultRef、结果 Digest、结束时间、前序 Outcome、单调 sequence 与 CAS。pending 必须省略结束时间和结果引用；succeeded 必须绑定可消费结果；failed/cancelled 只有实际观测到部分输出时才允许绑定结果，否则必须省略；unknown 在对账收敛前必须省略可消费结果。模型调用的 succeeded 结果必须引用 `complete` ModelInvocationOutputSnapshot；failed/cancelled 只有观测到部分模型输出时才引用 `partial` Snapshot。每个 Invocation 只有唯一最新 Outcome；`unknown` 只能由 ReconciliationRecord 支撑的唯一后继 Outcome 收敛，冲突结果 fail closed，不能借新 InvocationAttempt 覆盖。 |
| `ExecutionOriginRef` | WorkOrderAdmissionRequest 到可选 ConversationTurn 的不可变来源引用；引用存在时，ConversationTurn、Request 的 ClientApplication 与 Tenant 必须属于同一谱系，跨谱系输入必须拒绝；非会话入口可以为空。 |
| `ExecutionResultRef` | ConversationMessage、精确 ArtifactRevision、ModelInvocationOutputSnapshot 或其他列明不可变输出到 WorkOrder、AgentRun 或 CapabilityInvocation 的类型化来源引用；`result_kind` 与 FactVersionRef 目标类别必须一致。模型 CapabilityInvocation 的 succeeded Outcome 必须引用精确 `complete` ModelInvocationOutputSnapshot；failed/cancelled Outcome 只有观测到部分输出时才允许引用精确 `partial` Snapshot，unknown 不得引用可消费结果。ContentPart 与 ArtifactRevision 只由该 Snapshot 按序引用；ConversationMessage 与执行目标必须属于同一 ClientApplication/Tenant 谱系，其他输出必须满足其 CapabilityScopeRef 与目标谱系约束。可以同时携带 Artifact 身份用于聚合，但不能只引用可继续产生新 Revision 的 Artifact。 |

`Spawn` 只是 AgentRun 创建行为的普通动词，正式请求与权威结果分别由 `AgentRunSpawnRequest` 和 `AgentRunSpawnDecision` 表达；`Handoff` 由 `AgentRunHandoffRequest` 和 `AgentRunHandoffDecision` 表达。BP01 Blueprint 必须定义各模式的状态转换，WorkOrderExecutionManifest 锁定允许的模式，`RuntimeCoordinationConformanceProfile` 只声明并验证实现支持的模式。Tool 调用始终是 `CapabilityInvocation`，不是 AgentRun。

Agent 可以采用预先规划、边执行边规划或纯反应式策略；平台不强制每个 AgentRun 都有 AgentExecutionPlanRevision。一旦 Runtime 向平台声明计划，后续变化必须通过 AgentPlanTransitionDecision 形成可追溯版本链。已完成的 AgentStep、CapabilityInvocation、PlatformEvent 和副作用事实不能因重规划被删除或重写。

## Context、恢复与记录

| 术语 | 最低语义 |
|---|---|
| `ExecutionContextSourceRef` | ExecutionContextRevision 成员的不可变、封闭来源引用；`source_kind` 首批只允许 `conversation_history`、`workspace_revision`、`artifact_revision` 或 `skill_package_revision`，并绑定匹配类别的 FactVersionRef、ordinal、内容或变换 Digest 与来源证明。未知 kind、重复 ordinal、类别错配或跨 CapabilityScopeRef 谱系必须拒绝。 |
| `ExecutionContextRevision` | 精确 AgentStep 可消费的、带来源和顺序的不可变上下文集合；绑定 owning WorkOrder、WorkflowRun、AgentRun、AgentStep、CapabilityScopeRef、WorkOrderExecutionManifest、其中的 ExecutionCapabilitySetRevision、BudgetEnvelopeRevision 与账本水位、按 ordinal 排序的 ExecutionContextSourceRef 集合和 Digest。可选 ConversationHistoryRevision 与 WorkspaceRevision source cut 必须通过对应 SourceRef 表达。Conversation history 只有在同谱系 ExecutionOriginRef 存在且该步骤实际消费时才允许并必须绑定；非会话入口或未消费会话历史时必须省略。纳入 Skill 内容时还绑定有效 SkillActivationDecision、InstalledSkill 和精确 SkillPackageRevision。任何 owning identity、scope 或 source cut 错配都必须拒绝。 |
| `ConversationHistoryRevision` | 从精确 ConversationBranch、消息水位与 Digest 派生的不可变交互历史视图；继承来源 Conversation 的 ClientApplication/Tenant 谱系，只能进入同谱系 WorkOrder/AgentRun 的 ExecutionContextRevision 或 RecoveryCheckpoint。 |
| `WorkflowHistory` | Durable Workflow 实现内部的历史，不替代 WorkflowRun 平台事实。 |
| `ModelInvocationSnapshot` | 模型派发前形成的可验证快照；绑定 AgentStep、模型角色、ExecutionContextRevision、请求允许的输入/输出模态、实际派发的输入 ContentPart 引用与 Digest、模型可见的精确 ToolOfferingSnapshot 集合及其 Schema Digest、ProviderBindingRevision、CapabilityPortProfileRef、ModelOfferingSnapshot、StepModelSelectionDecision、ProviderResolutionDecision 和选择理由。Snapshot 不伪造尚未产生的输出；模型调用的 CapabilityInvocationOutcome 在终结时只能通过 ExecutionResultRef 引用精确 ModelInvocationOutputSnapshot。 |
| `ModelInputAttestation` | 因数据策略不能保存完整模型输入时形成的不可逆证明；字段边界与 ModelInvocationSnapshot 一致，仍须绑定 AgentStep、模型角色、ExecutionContextRevision、请求模态、实际派发 ContentPart 的身份与输入 Digest、模型可见的精确 ToolOfferingSnapshot 集合及其 Schema Digest、ProviderBindingRevision、CapabilityPortProfileRef、ModelOfferingSnapshot、StepModelSelectionDecision、ProviderResolutionDecision、选择理由，以及证明算法和版本；不得声称保存了受策略禁止的内容。 |
| `ModelInvocationOutputSnapshot` | 模型 Provider 返回完整响应或平台实际观测到部分流式输出后形成的不可变观测；绑定 CapabilityInvocation、实际 InvocationAttempt、Provider response/stream Digest、按序输出 ContentPart、实际输出 Media Type、条件性 finish reason 以及 `complete` 或 `partial`。Provider File/Message ID 只作为私有观测输入；CapabilityInvocationOutcome 按其结果矩阵决定是否通过 ExecutionResultRef 固化该 Snapshot，未观测到输出时不得伪造空 Snapshot，Snapshot 本身不决定调用终态。 |
| `RecoveryCheckpoint` | Veronica 拥有的恢复记录，`checkpoint_kind` 为 `captured` 或 `resume_anchor`，绑定 owning AgentRun 及其可追溯 WorkOrder 与 WorkflowRun、三类主体当前 ExecutionStatusRevision、单调 Checkpoint sequence、ExecutionContextRevision、当前 AgentExecutionPlanRevision、AgentPlanTransitionDecision sequence 与 AgentStepPlanBinding 水位、命令与副作用水位、WorkspaceFork 及其物化后的 head WorkspaceRevision、ProviderBindingRevision 和 ProviderCheckpointRef。若 ExecutionContextRevision 绑定 ConversationHistoryRevision，本记录必须绑定同一 History Revision；非会话入口或 Context 未消费会话历史时必须省略。captured 记录必须绑定 `capture_provider_lease` 与 `capture_fencing_token`，省略 resume execution 字段；其 Ref 声明 `producer_kind=agent_run_checkpoint`，并与 owning AgentRun、Binding、capture Lease/Fencing generation、CapabilityScopeRef 和 checkpoint capture OperationAuthorizationDecision 完全一致。resume_anchor 只能由成功 RecoveryResumeDecision 原子产生，绑定被消费 Checkpoint、恢复后的状态 Revision、`resume_execution_provider_lease` 与 `resume_execution_fencing_token`，并省略 capture 字段；其 ProviderCheckpointRef 必须精确等于被消费 Checkpoint 的状态来源 Ref，或精确等于成功迁移结果产生的目标 Ref，保留该 Ref 原始 producer Lease/Fencing，不要求它等于新的执行 Lease/Token。Anchor 不得声称 Runtime 已产生新副作用。任一条件字段或来源错配 fail closed。无计划 AgentRun 明确省略三个计划字段。作为继续输入时通过 `input_kind=recovery_checkpoint` 的 ContinuationInputRef 绑定，不让 CT00 导入本 Schema。 |
| `ProviderStateMigrationProfileRevision` | 在执行迁移前锁定源/目标 ProviderBindingRevision、源/目标状态格式、转换实现及 Digest、验证规则、失败回滚、未知结果对账和环境约束的不可变输入；后续 EvolutionProfile 可以引用它，但其 Contract 不依赖某次 CompatibilityEvolutionGate。 |
| `ProviderStateMigrationRequest` | OperationActorRef 请求对精确 RecoveryCheckpoint 和 ProviderCheckpointRef 按 ProviderStateMigrationProfileRevision 执行一次迁移的不可变请求；绑定目标环境、允许的副作用边界、payload Digest、OperationTargetRef、幂等身份和 expected-current 状态水位。 |
| `ProviderStateMigrationDecision` | 对 ProviderStateMigrationRequest 作出的允许或拒绝不可变决定；绑定 OperationAuthorizationDecision、当前源/目标 Binding Lifecycle 状态、前序 Decision、单调 sequence 与 CAS，只表达授权与选择，不表达迁移结果。Veronica 内部安全控制只能拒绝或缩减，不能绕过本决定扩大迁移范围。 |
| `ProviderStateMigrationResult` | Veronica 对一次 ProviderStateMigrationDecision 追加记录的不可变结果；结果为 `succeeded`、`failed` 或 `unknown`，三者都绑定派发知识、观测、结果 Digest、可选前序 Result 与 CAS。只有 `succeeded` 才绑定目标 ProviderCheckpointRef 与目标状态 Digest；该 Ref 必须声明 `producer_kind=provider_state_migration`，绑定本 MigrationDecision、目标 ProviderBindingRevision、执行迁移的 ProviderLease/Fencing generation 与同一 OperationAuthorizationDecision。`failed` 和 `unknown` 必须省略任何可被恢复消费的目标状态，`unknown` 只能形成由 ReconciliationRecord 证据支撑的唯一后继 Result，未决结果不能被恢复消费。 |
| `RecoveryResumeRequest` | OperationActorRef 请求从精确 RecoveryCheckpoint 恢复 owning AgentRun 的不可变信封；绑定 CapabilityScopeRef、OperationAuthorizationContextRef、目标 ProviderBindingRevision、已独立授予的新 ProviderLease 与 FencingToken、expected-current WorkOrder/WorkflowRun/AgentRun ExecutionStatusRevision、expected-current Checkpoint sequence、副作用水位、按稳定键排序的 ReconciliationRecord 引用闭包、OperationTargetRef、payload Digest 和幂等身份。目标 Binding 等于 Checkpoint Binding 时必须省略 ProviderStateMigrationResult；不同时必须绑定唯一、最新、已对账且 `succeeded` 的结果。pending/unknown 副作用、跨谱系 Lease 或旧 Token 必须拒绝。 |
| `RecoveryResumeDecision` | 对 RecoveryResumeRequest 作出的 `resumed` 或 `denied` 不可变决定；绑定同一 Request、OperationAuthorizationDecision、全部 expected-current 状态、适用 ReconciliationRecord 集合及 Digest、前序 Decision、单调 resume sequence 与 CAS。首个决定省略前序、取 sequence=1；唯一消费键固定为 `(AgentRun, RecoveryCheckpoint sequence)`，同一 Checkpoint 只能有一个 resumed 后继，状态变化后也不能再次消费。`resumed` 必须与产生 AgentRun 唯一后继 ExecutionStatusRevision 的 ExecutionStatusTransitionDecision，以及 sequence=被消费值+1 的 `resume_anchor` RecoveryCheckpoint 原子提交；该 Anchor 将可恢复内容唯一绑定到 Request 的目标 ProviderBindingRevision、新 ProviderLease/FencingToken、恢复后状态和同一副作用水位，在 Runtime 继续执行前即可成为再次恢复的唯一候选。Decision 和 Anchor 都不改写原 Checkpoint。Record 只提供证据，恢复后的状态写入和资源操作只能使用新 Token；denied 或 CAS 冲突不得创建 Anchor，也不得使 Lease/Token 获得恢复执行资格，未消费资源进入受治理清理链。 |
| `ProviderCheckpointHandle` | Provider 或 Adapter 私有的 checkpoint ID、路径或令牌；Veronica 不解释其结构，也不能直接把它作为平台事实、授权或恢复结果。 |
| `ProviderCheckpointRef` | Veronica 保存的受治理不透明引用信封；`producer_kind` 只能是 `agent_run_checkpoint` 或 `provider_state_migration`，分别绑定 owning AgentRun 与 checkpoint capture OperationAuthorizationDecision，或 ProviderStateMigrationDecision 及其 OperationAuthorizationDecision。两类都绑定精确 ProviderBindingRevision、生成 Handle 时有效的状态来源 ProviderLease、FencingToken generation、状态格式 Revision、ProviderCheckpointHandle 的不可逆 Digest 或受保护定位信息、创建水位与时间、CapabilityScopeRef 和信封 Digest。它可以进入匹配谱系的 RecoveryCheckpoint 或成功迁移结果，但不把 Provider 私有状态提升为平台恢复语义；captured Checkpoint 必须让 Ref 的状态来源 Lease/Fencing 与 capture 字段一致，resume_anchor 则保留 Ref 的原始状态来源并另绑新的 resume execution Lease/Fencing。Binding、Actor scope、producer 或对应条件矩阵任一错配都必须拒绝。 |
| `RuntimeSession` | AgentRuntime 私有、短期的执行会话身份；只能通过 Adapter 映射，不能成为平台事实。 |
| `ProviderCursor` | Provider 私有事件流或结果流的游标；只能作为观测输入，不能替代 PlatformEvent 顺序。 |
| `RuntimeRecording` | 平台治理的不可变执行回放记录，不等同于日志、Trace 或 RuntimeSession。 |
| `AgentRuntimeStatusObservation` | AgentRuntime 返回的不可变状态观测；绑定 AgentRun、RuntimeSession 映射、观测 sequence、状态、时间与 Digest，只能解析为 ExecutionStatusCauseRef 后进入 ExecutionStatusTransitionDecision，不能直接创建 ExecutionStatusRevision 或覆盖任何终态。 |
| `PlatformEvent` | Veronica 的规范化追加式事件；绑定 event identity、CapabilityScopeRef、source FactVersionRef、聚合类别与稳定身份、聚合内单调 sequence、事件 Schema Revision、事件类型、payload Digest 或受治理 BlobObjectRef、发生时间、记录时间、幂等身份和数据分级。scope 字段矩阵与 CapabilityScopeRef 一致：platform 省略 ClientApplication/Tenant，client_application 绑定 ClientApplication 并省略 Tenant，tenant/principal 绑定同谱系 ClientApplication/Tenant。source、scope 与聚合谱系必须一致；同一聚合 sequence 的不同 Digest fail closed。Provider Event 和 ProviderCursor 只是输入观测，不能替代本事件或其顺序。 |
| `AuditRecord` | 安全、管理和权限操作的追加式审计事实；绑定 Audit identity、OperationActorRef、CapabilityScopeRef、精确 Request/Command、OperationTargetRef、OperationAuthorizationDecision 或适用 SystemSafetyInterventionDecision、结果、Schema Revision、payload Digest、发生与记录时间、聚合内单调 sequence、幂等身份和数据分级，作用域字段使用与 PlatformEvent 相同的互斥矩阵。before/after 字段按结果判别：成功 create/allocate/grant 省略 before、绑定新目标 after；成功普通转换绑定 before 与 after；成功 delete 绑定 before，并以 after 引用目标领域已经定义的不可变删除 Decision 或删除后 Revision，目标领域没有此类权威事实时禁止 delete；denied 绑定已观测 before（目标尚不存在时省略）并省略 after；read-only 绑定 before 并省略 after。所有版本字段使用 FactVersionRef，planned create 仅由 OperationTargetRef 内的 PlannedTargetRef 表达。跨谱系输入、相同幂等身份不同 Digest 或 sequence 冲突必须 fail closed；AuditRecord 不能代替被审计 Decision 或状态事实。 |
| `TransactionalOutboxEntry` | 与权威事实变更和对应 PlatformEvent 在同一事务中追加的待发布记录；绑定 CapabilityScopeRef、聚合身份、source FactVersionRef、PlatformEvent 的 FactVersionRef、事件 Schema Revision、事件类型、payload Digest、目标逻辑通道、数据分级和幂等身份，作用域字段使用与 PlatformEvent 相同的互斥矩阵。source 与 PlatformEvent 必须先写入同一事务视图，再由本 Entry 通过 FactVersionRef 引用；三者共同提交或共同回滚。它自身不保存可变发布状态，发布知识由 OutboxPublishAttempt、DispatchDisposition 与 OutboxPublishReceipt 追加表达。 |
| `WorkerLease` | Veronica 内部 Worker 对精确调度分片或消息处理职责的短期租约身份；由 WorkerLeaseLifecycleDecision 授予、续期、到期、释放或撤销，不表示 Provider、外部能力或业务资源所有权。 |
| `WorkerLeaseHeartbeatObservation` | Worker 对精确 WorkerLease 与 FencingToken 提交的时限性存活观测；只能成为 WorkerLeaseLifecycleDecision 的输入，不能单独续租或覆盖调度权威。 |
| `WorkerLeaseLifecycleDecision` | 对 LifecycleTransitionRequest 所指 WorkerLease 作出的 `granted`、`renewed`、`expired`、`released`、`revoked` 或 `denied` 不可变决定；绑定前序 Decision、单调 decision sequence、Lease generation 与 CAS。Decision 链首个结果才省略前序并取 decision sequence=1。grant 的 OperationTargetRef 必须使用 PlannedTargetRef，省略 Heartbeat 与当前 FencingToken，取 Lease generation=1，并以 planned lease identity 执行 create-if-absent CAS；若先前 grant 被 denied，后续成功 grant 绑定前序 Decision 并递增 decision sequence，但 Lease generation 仍为 1。成功 grant 原子产生 WorkerLease 与初始 FencingToken。renew 必须使用 FactVersionRef 指向当前 Lease，绑定适用 WorkerLeaseHeartbeatObservation、前序 Decision、当前 Token 与 Lease generation+1。grant/renew 必须绑定 OperationAuthorizationDecision，只有 expire/release/revoke 等强制缩减可以改为绑定精确 SystemSafetyInterventionDecision；非 grant 结果必须绑定当前 Lease generation 与 CAS，不适用 Heartbeat 时必须省略。 |
| `OutboxPublishAttempt` | 对精确 TransactionalOutboxEntry 的一次不可变发布尝试；绑定平台服务 OperationActorRef、精确发布操作的 OperationAuthorizationDecision、attempt sequence、Worker、WorkerLease、FencingToken、目标 Transport、payload Digest、开始时间和幂等身份。旧 FencingToken 或同一 sequence 不同 Digest 必须拒绝；派发知识由后继 DispatchDisposition 追加表达。 |
| `OutboxPublishReceipt` | 对精确 OutboxPublishAttempt 的追加式传输观测回执；绑定目标消息身份、`confirmed`、`failed` 或 `conflicting` 结果、观测 Digest 与时间、幂等身份、可选前序 Receipt、单调 sequence 与 CAS。同一 Attempt 和目标消息身份的相同 Digest 重复回执幂等，不同 Digest 或互斥确认形成 conflicting 并 fail closed。Receipt 本身不推进 Entry 发布状态，只能作为对应 DispatchDisposition 唯一后继的观测证据，不能修改原 Entry、Attempt 或被发布事实。 |
| `InboxProcessingAttempt` | 对精确入站消息幂等身份的一次不可变处理尝试；绑定 payload Digest、Worker、WorkerLease、FencingToken、attempt sequence、开始时间和幂等身份。旧 FencingToken 或同一 sequence 不同 Digest 必须拒绝。 |
| `IdempotentInboxReceipt` | Veronica 对一个入站消息或事件幂等身份的追加式处理记录；绑定来源、payload Digest、精确 InboxProcessingAttempt、`reserved`、`applied` 或 `failed`、前序 Receipt、单调 sequence 与 CAS，同一身份不同 Digest 必须 fail closed。`applied` 必须与全部 Veronica 权威状态变更及对应 TransactionalOutboxEntry 在同一事务提交；跨事务或外部副作用只能通过受治理派发事实执行。WorkerLease 失效后的未决 `reserved` 只能由 ReconciliationRecord 证据支撑唯一后继 Receipt 收敛，不能由 Record 直接改状态或重放副作用。 |
| `ProviderLeaseHeartbeatObservation` | Worker 或 ProviderInstance 对精确 ProviderLease 和 FencingToken 提交的时限性存活观测；只能成为 ProviderLeaseLifecycleDecision 的输入，不能单独成为资源所有权或平台状态权威。 |
| `ProviderLeaseLifecycleDecision` | 对 LifecycleTransitionRequest 所指 ProviderLease 作出的 `granted`、`renewed`、`expired`、`released`、`revoked` 或 `denied` 不可变决定；绑定前序 Decision、单调 decision sequence、Lease generation 与 CAS。Decision 链首个结果才省略前序并取 decision sequence=1。grant 的 OperationTargetRef 必须使用 PlannedTargetRef，绑定既有惰性 ProviderInstance 或 ExternalProviderServiceRef，省略 Heartbeat 与当前 FencingToken，取 Lease generation=1，并以 planned lease identity 执行 create-if-absent CAS；若先前 grant 被 denied，后续成功 grant 绑定前序 Decision 并递增 decision sequence，但 Lease generation 仍为 1。成功 grant 原子产生 ProviderLease 与初始 FencingToken。renew 必须使用 FactVersionRef 指向当前 Lease，绑定适用 ProviderLeaseHeartbeatObservation、前序 Decision、当前 Token 与 Lease generation+1。`granted` 与 `renewed` 必须绑定 OperationAuthorizationDecision，只有 `expired`、`released` 或 `revoked` 等强制缩减可以改为绑定适用 SystemSafetyInterventionDecision；非 grant 结果必须绑定当前 Lease generation 与 CAS，不适用 Heartbeat 时必须省略。只有唯一最新 granted/renewed 状态可授权 Lease；expired、released 或 revoked 阻止后继写入并触发由 ReconciliationRecord 证据支撑的资源后继决定。 |
| `ReconciliationRecord` | 获授权平台服务对一次对账追加的不可变证据记录；绑定 OperationActorRef、OperationAuthorizationDecision、作用域、权威事实水位、Provider 或基础设施观测、未决副作用、输入与结果 Digest、建议后继动作、前序 Record、单调 sequence、CAS 和幂等身份。它本身不改变被对账状态，只能支撑相应授权 Decision、Disposition、Outcome 或 Result 的唯一后继，不能删除、覆盖或伪造原事实。 |

## 授权、控制与凭据

授权链只能逐级收缩：

```text
ExecutionGrantSnapshot
  -> WorkOrderCapabilityGrant
  -> AgentRunCapabilityGrant
  -> OperationAuthorizationDecision
  -> CredentialGrant
```

| 术语 | 最低语义 |
|---|---|
| `WorkOrderCapabilityGrant` | 由接受的 WorkOrderAdmissionDecision 从 ExecutionGrantSnapshot 收缩得到的不可变能力、数据和资源上限；绑定 WorkOrder、CapabilityScopeRef、来源 Grant 与 Policy Digest。它不独立表示当前可执行资格，OperationAuthorizationDecision 仍须重验当前 Grant 状态和全部后继限制。 |
| `AgentRunCapabilityGrant` | 成功 AgentRunSpawnDecision 根据 Request 的 proposed grant 输入，从同一 WorkOrder 的 WorkOrderCapabilityGrant 或父 AgentRunCapabilityGrant 收缩并与 AgentRun 原子产生的不可变子集上限；绑定该 SpawnDecision、AgentRun、父 Grant、CapabilityScopeRef 与 Digest，child 或 handoff 只能继续收缩。它不独立表示当前可执行资格。 |
| `OperationActorRef` | 发起受治理操作的不可变判别联合；`actor_kind=tenant_principal` 绑定完整 ClientApplication/Tenant/Principal 谱系，`client_application_service` 绑定 ClientApplicationServicePrincipal 及其 ClientApplication 并省略 Tenant/Principal，`platform_service` 只绑定由 ControlAuthority 明确授权的平台服务身份并省略 Business 谱系字段。Actor 只能操作同谱系且不宽于其管理权的 CapabilityScopeRef；client_application_service 不自动获得任一 Tenant 内权限，platform_service 的普通扩权操作必须有独立管理授权，SystemSafetyInterventionDecision 仍只能缩减。它不自行授予权限，实际权限由 OperationAuthorizationDecision 或列明的 reduction-only SystemSafetyInterventionDecision 决定。 |
| `OperationTargetRef` | 对一个受治理操作目标的中性、不可变类型化引用；绑定 `target_kind`，并恰好绑定 FactVersionRef 或 PlannedTargetRef 之一，不导入目标 Schema。外层 `target_kind` 必须与所选引用的目标类别一致；只有 initialize/create/allocate/首次 grant 可以使用 PlannedTargetRef，其他操作必须使用 FactVersionRef。CT01/CT02 增加允许的目标解析规则；Tool 操作必须解析为精确 ToolOfferingSnapshot，不能只引用可变别名或 Provider Tool 名称。类别不匹配、未知种类或 Digest 不匹配 fail closed。 |
| `LifecycleTransitionRequest` | 对精确 OperationTargetRef 请求 create、allocate、grant、register、supersede、revoke、retire、drain、renew、expire、release、cleanup、close、reopen、quarantine、withdraw 或 delete 等列明生命周期动作的不可变通用信封；绑定 OperationActorRef、CapabilityScopeRef、payload Digest、幂等身份、期望当前状态或 generation 与原因。create、allocate 和首次 grant 必须使用 PlannedTargetRef 并表达 expected-absent；register 及其他已有目标动作必须使用 FactVersionRef。目标专属 Request 已存在时优先使用专属类型。 |
| `OperationAuthorizationContextRef` | 一个具体受治理操作的中性、不可变授权上下文信封；绑定 OperationActorRef、CapabilityScopeRef、精确 Request 或 Command，以及按稳定键排序的 `(input_kind, FactVersionRef)` 授权输入闭包，不导入目标 Schema。每个 `input_kind` 必须映射到 FactVersionRef 的同一目标类别，否则 fail closed。scope/actor 字段矩阵固定：platform 省略 ClientApplication/Tenant；client_application 绑定匹配的 ClientApplicationServicePrincipal 或具有显式管理授权的 platform_service，并省略 Tenant；tenant/principal 绑定同谱系 ClientApplication/Tenant，普通 Business 操作使用 tenant_principal。WorkOrder 执行类上下文必须携带 Tenant、WorkOrder、可选 AgentRun、能力集合、当前作用域策略链和操作时 Grant 状态的类型化输入。CT01/CT02 增加允许种类与解析规则，未知种类、Digest 不匹配或尚未形成的 Decision fail closed，不得伪造 Tenant 或 AgentRun。 |
| `OperationAuthorizationDecision` | 对一个具体操作的 payload Digest、精确 OperationTargetRef 和 OperationAuthorizationContextRef 作出的允许或拒绝决定；绑定已解析授权输入闭包及其 Digest，并按操作种类消费适用 Capability Grant 或非 WorkOrder 管理权限、当前 ExecutionGrantStatusSnapshot、PolicyDecision、ModuleAdmissionAuthorityRef、ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、ProviderBindingLifecycleDecision、ProviderBindingActivationDecision、SkillPackageAdmissionDecision、SkillPackageLifecycleDecision、SkillInstallationDecision、SkillActivationDecision 及 ApprovalDecision/ApprovalGrant，不能扩大上游授权。CT01/CT02 定义各输入种类的精确解析规则；不适用的类别必须省略。WorkOrder 的 execute、continue 或 resume 只接受解析为 `active` 的 Grant 状态，暂停、取消、隔离等缩减操作是否允许由显式 ControlAuthority 和策略决定。任一输入无法解析、已收缩或已漂移时必须拒绝，即使历史能力集合仍含该成员。 |
| `CredentialGrant` | 绑定适用 CapabilityScopeRef、OperationAuthorizationDecision、OperationAuthorizationContextRef、Credential 版本、受治理操作、有效期和使用次数的短时凭据授权；作用域字段遵循 CapabilityScopeRef 矩阵，client_application scope 必须省略 Tenant，tenant/principal scope 必须绑定同谱系 Tenant。WorkOrder 操作进一步绑定 AgentRun，非 WorkOrder 操作绑定精确 Request 或 Command，不伪造 Tenant/AgentRun，也不包含平台主凭据。 |
| `PolicyRevision` | 可审计、不可变的策略规则版本。 |
| `PolicyDecision` | PolicyRevision 对锁定输入产生的允许、拒绝或约束结果。 |
| `ExecutionPolicyBindingSetRevision` | 对一个 WorkOrder 适用的 PolicyRevision、scope、precedence 和组合算法形成的语义无序、不可变集合；绑定成员与集合 Digest，不依赖序列化顺序表达优先级。 |
| `CapabilityExposurePolicyRevision` | 绑定一个 CapabilityScopeRef、精确父 Policy Revision，并对可发现、安装、配置、激活和执行的 CapabilityPortProfileSetRevision、Module/Skill 来源、协议角色、ExternalProviderServiceRef、数据、网络、Credential、共享范围和默认拒绝规则形成不可变策略版本；platform 根策略没有父级。 |
| `CapabilityExposurePolicyStatusDecision` | 对 LifecycleTransitionRequest 所指 CapabilityExposurePolicyRevision 作出的 `active`、`superseded` 或 `revoked` 不可变决定；绑定 Request 的 OperationActorRef、payload Digest、OperationTargetRef、幂等身份、前序 Decision、单调 sequence 与 CAS。`active` 或 `superseded` 必须绑定 OperationAuthorizationDecision，只有 reduction-only 的 `revoked` 可以改为绑定精确 SystemSafetyInterventionDecision；同一作用域只能有唯一最新的 `active` Revision。 |
| `CapabilityExposurePolicyBindingSetRevision` | 对一次解析或授权适用的 platform -> client_application -> tenant -> principal 策略链形成的语义无序、不可变成员集合；每个成员绑定 CapabilityExposurePolicyRevision 与其唯一最新 active CapabilityExposurePolicyStatusDecision，并通过父引用和 scope depth 表达顺序。缺失 tenant 或 principal 专属策略时继承最近祖先的限制，不产生额外允许；ClientApplication 层策略必须存在。 |
| `ApprovalRequest` | OperationActorRef 向人工或外部审批权威提交的不可变操作请求；绑定 CapabilityScopeRef、精确 OperationTargetRef、操作 payload Digest、请求上下文 Digest、幂等身份、有效期和原因。 |
| `ApprovalDecision` | 审批权威对精确 ApprovalRequest 作出的允许或拒绝不可变事实；绑定请求身份与 Digest、审批主体、Policy Revision、结果、原因、前序 Decision、单调 sequence 与 CAS。它不能单独代替最终 OperationAuthorizationDecision。 |
| `ApprovalGrant` | 仅在 ApprovalDecision 明确允许复用时产生的不可变授权；绑定原 Request 与 Decision、相同 OperationTargetRef 和 payload 边界、允许次数、有效期、已消费水位与 Digest。不可复用决定只形成 ApprovalDecision。 |
| `WorkOrderControlCommand` | Principal 经显式 ControlAuthority 和 OperationAuthorizationDecision 对 WorkOrder 请求暂停、继续或取消的幂等命令；绑定同 Tenant 的 WorkOrder、当前 ExecutionGrantStatusSnapshot、期望当前 WorkOrder ExecutionStatusRevision 和 command sequence。Grant 非 active 时不得继续或恢复；暂停、取消等 reduction-only 操作是否仍允许必须由显式 ControlAuthority 与策略决定。命令本身不改变状态，只有后继 ExecutionStatusTransitionDecision 可以产生新状态。 |
| `AgentRunSubtreeControlCommand` | 经显式 ControlAuthority 和 OperationAuthorizationDecision 允许后，对目标 AgentRun 及明确传播范围请求暂停、继续或取消的幂等命令；绑定来源 Principal 或 AgentRun、目标 AgentRun、同一 Tenant 与 WorkOrder 谱系、传播模式、操作时的 ExecutionGrantStatusSnapshot、授权 Revision、期望当前 AgentRun ExecutionStatusRevision 和 command sequence。`continue` 只接受 `active` Grant；暂停或取消等缩减操作按显式策略决定。来源 AgentRun 默认必须是目标的祖先；跨 Tenant、跨 WorkOrder、child 控制祖先或兄弟必须拒绝，除非 Blueprint 定义更严格且显式的非 Agent ControlAuthority。命令本身不改变状态，子树的每个后继状态都由 ExecutionStatusTransitionDecision 唯一化。 |
| `SystemSafetyInterventionDecision` | 由 Veronica 内部安全控制权威签发的 reduction-only 不可变决定；绑定 platform scope 的 OperationActorRef、显式 ControlAuthority、精确 CapabilityScopeRef 与 OperationTargetRef、列明的 pause、cancel、isolate、revoke、drain、expire、release、quarantine 或 withdraw 动作、原因、输入 Digest、幂等身份、前序 Decision、单调 sequence 与 CAS。它不能激活、创建、重连、续期、扩权或执行不可逆内容删除，也不能充当未列明普通操作的授权。 |
| `ControlAuthority` | 描述某类主体可以发出哪些控制命令的权限类别，不是控制命令本身。 |

`Secret` 是受保护的长期材料；`Credential` 是用于访问外部系统的认证材料；`CredentialGrant` 是对其短时使用的授权。三者不得互换。

`PolicyDecision`、`ApprovalDecision` 或 `ApprovalGrant` 都不能单独代替 `OperationAuthorizationDecision`；最终操作授权必须绑定它们的适用结果，并且不能扩大上游 Capability Grant。

`WorkOrderControlCommand` 约束整个 WorkOrder，优先于其下任一 `AgentRunSubtreeControlCommand`；后者不能恢复已被 WorkOrderControlCommand 暂停或取消的子树。`SystemSafetyInterventionDecision` 的缩减结果优先于两类普通控制，任何普通命令都不能扩大或撤销其安全约束。

## Usage、预算与结算

| 术语 | 最低语义 |
|---|---|
| `ProviderUsageObservation` | Provider 返回的原始、非权威用量观测。 |
| `PlatformTechnicalOperationRevision` | 对不经过 Provider 的具名平台技术操作及其计量语义、单位和幂等边界形成的不可变版本；不能用于伪装 Provider 调用。 |
| `PlatformTechnicalOperationOccurrence` | PlatformTechnicalOperationRevision 的一次不可变运行期发生；绑定 OperationActorRef 与 OperationAuthorizationDecision，只有该操作 Revision 明确声明为 reduction-only 安全动作时才能改为绑定适用 SystemSafetyInterventionDecision，并绑定 UsageSettlementScope、幂等身份、开始时间与计量输入 Digest。相同操作 Revision 的不同执行必须有不同 occurrence 身份；派发知识由后继 DispatchDisposition 表达，结果由 PlatformTechnicalOperationOutcome 追加表达，Occurrence 不反向引用尚未形成的事实。 |
| `PlatformTechnicalOperationOutcome` | 对精确 PlatformTechnicalOperationOccurrence 追加的逻辑执行结果；区分 `pending`、`succeeded`、`failed`、`cancelled` 和 `unknown`，绑定结果 Digest、可选结束时间、前序 Outcome、单调 sequence 与 CAS。pending 必须省略结束时间和最终结果引用；其他结果必须绑定结束时间。每个 Occurrence 只有唯一最新 Outcome；`unknown` 只能由 ReconciliationRecord 支撑的唯一后继 Outcome 收敛，不能修改 Occurrence 或借新 Occurrence 覆盖。 |
| `TechnicalUsageSourceRef` | TechnicalUsageEntry 到 CapabilityInvocation 或 PlatformTechnicalOperationOccurrence 的不可变类型化来源引用；来源类别决定其必填字段，不能只引用 PlatformTechnicalOperationRevision。 |
| `TechnicalUsageAdjustmentRequest` | OperationActorRef 请求对既有 TechnicalUsageEntry 作 correction 或 reversal 的不可变请求；绑定原因、同一 UsageSettlementScope、TechnicalUsageSourceRef、计量维度与单位、目标 Entry、允许的有符号调整量、payload Digest、OperationTargetRef 和幂等身份。 |
| `TechnicalUsageAdjustmentDecision` | 对 TechnicalUsageAdjustmentRequest 作出的 allowed 或 denied 不可变决定；绑定 OperationAuthorizationDecision、前序 Decision、账本 expected-current sequence 与 CAS，不能改变请求的 Scope、来源、维度、单位或调整上限。 |
| `TechnicalUsageEntry` | Veronica 规范化并追加记录的技术用量账本项；`entry_kind` 为 `original`、`correction` 或 `reversal`。所有 Entry 绑定 UsageSettlementScope、TechnicalUsageSourceRef、幂等身份、计量维度、单位和有符号数量。Provider 来源必须绑定对应 ProviderBindingRevision，original 还必须绑定 ProviderUsageObservation 身份或 Digest；平台内部来源必须绑定 PlatformTechnicalOperationOccurrence 并省略 ProviderBindingRevision 与 ProviderUsageObservation。correction/reversal 绑定 TechnicalUsageAdjustmentDecision 和更早的目标 Entry，不伪造 Provider 观测。引用必须保持同一 Scope、来源、维度与单位并按账本 sequence 严格向后、无环；任何 Entry 不得原地覆盖。 |
| `UsageSettlementScope` | 由 WorkOrderAdmissionRequest 的 planned Scope identity 以 create-if-absent CAS 与 Request 原子创建的结算范围；绑定 Request、ClientApplication、Tenant、Principal、planned WorkOrder identity、幂等身份和 Digest，初始状态为 `open`。后继 WorkOrderAdmissionDecision 必须绑定同一 Scope；接受时再解析为该 Request 原子创建的 WorkOrder，拒绝时明确省略 WorkOrder。Scope 不因准入拒绝而消失，也不能自行关闭。 |
| `UsageSettlementScopeClosureDecision` | 对 UsageSettlementScope 关闭生命周期作出的 `closed`、`reopened`、`closure_deferred` 或 `denied` 不可变决定；绑定由获授权平台服务 OperationActorRef 发起的 LifecycleTransitionRequest、OperationAuthorizationDecision、expected-current 有效状态、关闭水位、前序 Decision、单调 sequence 与 CAS。closed 接受 `open` 或 `reopened`，必须证明范围内每个可能派发主体都具有唯一最新且已终结的 DispatchDisposition 及适用 Outcome/Result；只有曾出现 `possibly_dispatched`、`pending` 或 `unknown` 的主体必须进一步具有完整 ReconciliationRecord 证据及其支撑的权威收敛后继。reopened 只接受唯一最新 closed，并绑定晚到事实、获授权 Adjustment 或 `usage_unresolved` Finalization。closure_deferred 与 denied 只追加决定而不改变有效状态或水位。只有唯一最新 closed 允许当前最终结算；任何主体仍未终结或用量等待窗口未结束时不得关闭。重开后必须在更高水位重新关闭，不能改写原 Scope、旧关闭决定或旧结算事实；一旦 reopened，绑定被重开水位的 UsageFinalizationDecision、SettlementEvidence 或 NoUsageAttestation 立即失去当前消费资格，只能作为历史事实。 |
| `UsageFinalizationDecision` | 对唯一最新且仍有效的 closed UsageSettlementScope 作出的 `settlement_evidence_ready`、`no_usage_confirmed` 或 `usage_unresolved` 不可变决定；绑定获授权平台服务 OperationActorRef、精确最终结算操作的 OperationAuthorizationDecision、expected-current UsageSettlementScopeClosureDecision 与关闭水位、完整 TechnicalUsageEntry 引用闭包 Digest、前序 Decision、单调 sequence 与 CAS。每个 closed 水位只能有一个结果；前两种结果分别产生唯一 SettlementEvidence 或 NoUsageAttestation，`usage_unresolved` 不产生二者。Scope 重开后，旧决定只保留为历史结算事实，新的闭包水位必须形成后继决定。 |
| `SettlementEvidence` | 绑定结果为 `settlement_evidence_ready` 的精确 UsageFinalizationDecision、其 UsageSettlementScopeClosureDecision 与关闭水位，并聚合该范围内全部 TechnicalUsageEntry 及其更正、冲销引用闭包的不可变证据；与 WorkOrder 是否业务成功无关。只有所绑定 ClosureDecision 仍是唯一最新 closed 且没有 reopened 后继、FinalizationDecision 仍是该水位唯一最新结果时才具有当前消费资格；否则仅为不可变历史结算事实。 |
| `NoUsageAttestation` | 绑定结果为 `no_usage_confirmed` 的精确 UsageFinalizationDecision、其 UsageSettlementScopeClosureDecision 与关闭水位，对该已收敛水位确认真实技术用量为零的不可变证明；与 SettlementEvidence 互斥。只有所绑定 ClosureDecision 仍是唯一最新 closed 且没有 reopened 后继、FinalizationDecision 仍是该水位唯一最新结果时才具有当前消费资格；晚到用量或重开不会改写本证明，但会使其立即成为不可消费的历史事实。 |
| `Budget` | WorkOrder 与 AgentRun 资源治理的普通统称，不是可变平台事实类型。 |
| `BudgetEnvelopeRevision` | 绑定 WorkOrder 的不可变资源类别、总上限、AgentRun 子树分配规则、超限行为和计量 Revision。 |
| `BudgetLedgerSourceRef` | BudgetLedgerEntry 的不可变、封闭因果引用；`source_kind` 只能是 `work_order_admission`、`agent_run_spawn`、`agent_run_handoff`、`agent_step`、`capability_invocation`、`capability_outcome`、`platform_technical_operation`、`recovery_resume`、`control` 或 `adjustment_decision`，并绑定对应 FactVersionRef、owning WorkOrder、可选 AgentRun、资源类别与来源 Digest。kind 与目标类别必须一致，不能使用自由文本、跨 WorkOrder 来源或尚未形成的事实。 |
| `BudgetLedgerAdjustmentRequest` | OperationActorRef 请求对既有 BudgetLedgerEntry 作 correction 或 reversal 的不可变请求；绑定原因、目标 Entry、资源类别、允许的有符号调整量、父子分配来源、payload Digest、OperationTargetRef 和幂等身份。 |
| `BudgetLedgerAdjustmentDecision` | 对 BudgetLedgerAdjustmentRequest 作出的 allowed 或 denied 不可变决定；绑定 OperationAuthorizationDecision、前序 Decision、账本 expected-current sequence 与 CAS。它不能修改请求、BudgetEnvelopeRevision 或提高总上限。 |
| `BudgetLedgerEntry` | 对 BudgetEnvelopeRevision 的追加式 `allocation`、`reservation`、`consumption`、`release`、`correction` 或 `reversal` 账本项；全部 Entry 绑定 WorkOrder、条件性 AgentRun、父子分配来源、资源类别、数量、BudgetLedgerSourceRef、幂等身份、单调 sequence 与账本 expected-current CAS，不能原地覆盖。WorkOrder 级 Entry 必须省略 AgentRun，AgentRun 级 Entry 必须绑定同一 WorkOrder 的节点。root AgentRun 的 allocation 从 WorkOrder 分配并与对应 AgentRunSpawnDecision、AgentRun 及其 Grant 原子提交；child allocation 从父 AgentRun 分配并与对应 SpawnDecision、child AgentRun 及其 Grant 原子提交，两者都必须守恒。相关 FactVersionRef 只能引用同一事务视图中已经较早写入的成员。reservation 绑定精确 OperationTargetRef 与授权上限；consumption 绑定真实 Outcome/Occurrence 与可选 reservation，即使超额也必须如实追加并触发策略后继，不能通过拒绝记账伪造未消费。普通 release 绑定 OperationAuthorizationDecision、被释放 allocation/reservation/consumption Entry 与终态或取消 FactVersionRef，reduction-only 强制 release 可以改为绑定适用 SystemSafetyInterventionDecision。correction/reversal 绑定 BudgetLedgerAdjustmentDecision 和更早目标 Entry，且 reversal 不得超过尚未冲销贡献。幂等键至少覆盖 Envelope、entry kind、SourceRef canonical key、资源类别和父子来源；净 allocation/reservation/consumption 不得超过 Envelope，父子分配守恒。Contract 必须按 entry kind 固定必填、互斥字段及因果矩阵。 |
| `CapacitySubjectRef` | 容量策略与占用的中性、不可变主体引用；`subject_kind` 只能是 `scope`、`work_order` 或 `agent_run_subtree`，并绑定精确 CapabilityScopeRef。scope 必须省略额外主体；work_order 绑定不可变 WorkOrder fact_id；agent_run_subtree 绑定不可变根 AgentRun fact_id。它不引用会随 ExecutionStatusRevision 改变的“当前状态”，WorkOrder/AgentRun 必须与 CapabilityScopeRef 同谱系，也不授予能力、预算或执行权限。 |
| `CapacityPolicyRevision` | 对精确 CapacitySubjectRef、资源类别、可选 ProviderBindingRevision、窗口、硬上限、burst、公平权重、并发、排队、Deadline 与 Backpressure 规则形成的不可变容量策略；不表示商业余额或已发生用量。 |
| `CapacityPolicyStatusDecision` | 对 LifecycleTransitionRequest 所指 CapacityPolicyRevision 作出的 `active`、`superseded`、`revoked` 或 `denied` 不可变决定；active/superseded 绑定 OperationAuthorizationDecision，只有 reduction-only revoked 可以改为绑定精确 SystemSafetyInterventionDecision。Decision 链首个结果才省略前序并取 sequence=1；active 必须对完整策略键和 expected-absent/current 状态执行 CAS，先有 denied 时后续首个 active 绑定前序 Decision 并递增 sequence，但有效状态仍为 expected-absent。唯一 active 键必须完整包含 CapacitySubjectRef、资源类别和可选 ProviderBindingRevision，同一键只有唯一最新 active Revision。 |
| `CapacityPolicyBindingSetRevision` | 对一次调度、分配或派发适用的 platform -> client_application -> tenant -> principal 策略、精确 WorkOrder/AgentRun 子树 CapacitySubjectRef 约束和可选 ProviderBindingRevision 约束形成的语义无序、不可变集合；每个成员绑定 CapacityPolicyRevision 及其唯一最新 active CapacityPolicyStatusDecision，并绑定显式 precedence、组合算法、稳定成员排序与集合 Digest，只能取更严格结果。 |
| `CapacityAdmissionDecision` | 对精确 CapacitySubjectRef 的调度、资源分配或派发请求作出的 `admitted`、`deferred` 或 `denied` 不可变容量决定；绑定 OperationActorRef、OperationTargetRef、OperationAuthorizationDecision、CapabilityScopeRef、可选 ProviderBindingRevision、CapacityPolicyBindingSetRevision、请求数量、全部受影响容量桶的当前 reservation/consumption/capacity 水位及 Digest、Deadline、幂等身份、有效期、前序 Decision、单调 sequence 与跨桶 CAS。`admitted` 必须在同一事务原子产生唯一 CapacityReservation；无法同时预留全部容量时只能 deferred 或 denied。 |
| `CapacityReservation` | 由 `admitted` CapacityAdmissionDecision 原子产生的不可变容量预留；绑定 CapacitySubjectRef、可选 ProviderBindingRevision、资源类别、数量、CapacityPolicyBindingSetRevision、每个受影响容量桶的前后水位、有效期、幂等身份和 Digest，创建后的初始有效状态为 `reserved`。它只证明容量已被占用，不替代 OperationAuthorizationDecision、BudgetLedgerEntry、ProviderLease 或 FencingToken；一个 Reservation 只能完整附着到一个精确 OperationTargetRef，不支持拆分、部分消费或多个目标。需要多个目标时必须分别准入并形成数量守恒的独立 Reservation。 |
| `CapacityReservationLifecycleDecision` | 对 LifecycleTransitionRequest 所指 CapacityReservation 作出的 `attached`、`released`、`expired`、`revoked` 或 `denied` 不可变决定；有效状态矩阵固定为 `reserved -> attached -> released\|expired\|revoked`，并允许获授权取消使 `reserved -> released`、到期或强制缩减使 `reserved -> expired\|revoked`。`attached` 只接受 `reserved`，绑定唯一精确调度、资源、Lease 或派发 OperationTargetRef 及 OperationAuthorizationDecision，并与对应创建、grant 或不可变派发主体的形成原子提交。正常完成的 `released` 从 attached 状态绑定 OperationAuthorizationDecision、同一 attached 目标的终态 FactVersionRef 与结果 Digest；从 reserved 状态取消时绑定 OperationAuthorizationDecision 与取消原因。强制 released、expired 或 revoked 可以改为绑定适用 SystemSafetyInterventionDecision，并绑定使目标失效的状态 FactVersionRef。首个决定必须省略前序 Decision、取 sequence=1，并以 expected-current=`reserved` 对 Reservation 执行 CAS；后继必须绑定唯一当前 Decision、当前有效状态、递增 sequence 与 CAS。`denied` 只记录拒绝，不改变有效状态、附着目标或容量桶水位，也不阻止后续新请求；其他成功结果原子形成容量桶后继水位。attached 后不得再次 attached；released、expired 与 revoked 是终态且必须一次性释放全部容量。未决资源只能由 ReconciliationRecord 证据支撑本决定的唯一后继收敛。 |

只有范围内全部可能派发主体的唯一最新 DispatchDisposition 与适用 Outcome/Result 已终结、曾出现 `possibly_dispatched`、`pending` 或 `unknown` 的主体具有 ReconciliationRecord 证据支撑的权威收敛后继、没有任何最新 `DispatchDisposition=possibly_dispatched`、`CapabilityInvocationOutcome=pending|unknown` 或 `PlatformTechnicalOperationOutcome=pending|unknown`，且 ProviderUsageObservation 与已授权调整等待窗口均已结束时，UsageSettlementScopeClosureDecision 才能选择 `closed`，随后 UsageFinalizationDecision 才能选择 `settlement_evidence_ready` 或 `no_usage_confirmed`。正常直接终结的主体不强制产生 ReconciliationRecord。净额必须按 Contract 锁定的稳定 Entry 顺序，对 original 数量与经 TechnicalUsageAdjustmentDecision 授权的有符号 correction/reversal 数量确定求和；reversal 不得超过目标尚未冲销的贡献。前者要求已关闭范围内存在并聚合全部 TechnicalUsageEntry 引用闭包，后者要求最终确认真实技术用量为零；其他情况必须保持 `closure_deferred` 或 `usage_unresolved`，不能签发 SettlementEvidence 或 NoUsageAttestation。

## Capability、Provider 与 Module

`CapabilityPort` 是扩展治理元模型。扩展边界分类如下：

| 术语 | 最低语义 |
|---|---|
| `CapabilityPortId` | 一个 CapabilityPort 的稳定逻辑身份；不包含版本、ConformanceProfile 或 Provider 实现。 |
| `CapabilityPortRevision` | 由 CapabilityPortId、操作与 Schema、状态和结果语义、PlatformEvent、版本和自身 canonical Digest 唯一确定的、与 ConformanceProfile 和包含它的 ContractRevision 无关的不可变端口版本身份；ContractManifest 引用该身份，不能让端口 Digest 反向包含最终 ContractRevision Digest。 |
| `CapabilityPortProfileRef` | 对一个精确 CapabilityPortRevision 与一个反向绑定该 Revision 的 ConformanceProfile 的不可变复合引用；绑定二者身份、各自 Digest 与复合 Digest，是 Provider 支持、能力集合、Offering、解析、调用和 Conformance 证据共用的最小身份单元。 |
| `CapabilityPortProfileSetRevision` | 对零到多个精确 CapabilityPortProfileRef 形成的语义无序、不可变集合，绑定稳定排序后的成员与集合 Digest；集合不授予实现或运行资格。 |
| `PublicExtensionPortCandidate` | 精确 CapabilityPortProfileRef 在 Blueprint、Contract 与真实差异验证阶段的治理分类，不形成兼容承诺。 |
| `QualifiedExtensionPortCandidate` | 精确 CapabilityPortProfileRef 经 ExtensionFreezeGate 判定满足条件，并由 ExtensionPortQualificationDecision 明确获得 Kernel Freeze 资格后的治理分类；不能对外消费，也不形成兼容承诺。 |
| `PublicExtensionPort` | KernelFreezeDecision 从精确 QualifiedExtensionPortCandidate 与支持策略中激活的稳定治理分类；沿用候选已绑定的 CapabilityPortRevision 与 ConformanceProfile，只有此时才形成列明范围内的兼容承诺。 |
| `ExperimentalExtensionPort` | 精确 CapabilityPortProfileRef 可暴露给受限消费者、但不承诺稳定兼容性的实验分类。 |
| `KernelInternalPort` | 精确 CapabilityPortProfileRef 仅供 Kernel 内部替换、不对第三方实现形成兼容承诺的分类。 |

Kernel v1 预留以下 `CapabilityPortId` canonical value；括号内名称只是对应 Port family 的规范标签，不是独立 Contract 类型：

- `agent_runtime`（`AgentRuntimePort`）：Agent 执行、暂停、恢复和事件映射；
- `model_invocation`（`ModelInvocationPort`）：模型采样、流式输出、Usage 观测和取消；
- `tool_invocation`（`ToolInvocationPort`）：工具发现、调用、副作用和结果归一化；
- `skill_import`（`SkillImportPort`）：Skill Package 获取、校验、解析和规范化；
- `sandbox_lifecycle`（`SandboxLifecyclePort`）：Sandbox 创建、租约、重连、销毁和清理。

`RuntimeCoordinationConformanceProfile` 是绑定精确 AgentRuntimePort CapabilityPortRevision 的多 Agent 子 ConformanceProfile，不是独立 CapabilityPort，除非后续 Architecture Decision Record 明确提升。

| 术语 | 最低语义 |
|---|---|
| `ProviderDefinition` | Module 声明的、实现一个或多个精确 CapabilityPortRevision 的不可变实现类型。 |
| `ModulePackageRevision` | 带来源、Digest 和 ModuleManifest 的不可变 Module 交付包版本。 |
| `ModuleManifest` | 声明 Module 内容、ProviderDefinition、权限、依赖和兼容范围的不可变清单。 |
| `ModuleAdmissionAuthorityRef` | Module 生命周期可消费的中性、不可变准入权威引用；`authority_kind` 仅允许 `test` 或 `formal`，并绑定目标身份、Revision、Digest、ModulePackageRevision、作用域、流量类别、有效期、获授权 ProviderBindingProfilePairSetRevision 的 FactVersionRef/Digest 和约束 Digest，不导入目标 Decision Schema。formal 还必须携带由 CT03 解析的 ProviderConformanceCoverageSetRevision FactVersionRef 与 Digest。CT02 验证 test 目标解析为 ModuleTestAdmissionDecision 及其同一 PairSet，CT03 验证 formal 目标解析为 ModuleAdmissionDecision 及其同一 PairSet；未知或不匹配目标 fail closed。AuthorityRef 只允许物化其精确 Package，PairSet 从 Binding 激活、解析和运行开始限制能力，不能把 Package 安装、启用或 ProviderConfigurationRevision 的 active 状态解释为 Pair 资格。 |
| `ModuleInstallationRequest` | OperationActorRef 所指主体请求对精确 ModulePackageRevision 执行 install、upgrade、rollback 或 remove 的不可变请求；绑定 OperationActorRef、目标安装作用域、预期前序 InstalledModule、payload Digest、OperationTargetRef 和幂等身份。 |
| `ModuleInstallationDecision` | 对 ModuleInstallationRequest 作出的 `installed`、`upgraded`、`rolled_back`、`removed` 或 `denied` 不可变决定；绑定 Request 的 OperationActorRef 与 payload Digest、适用 ModuleAdmissionAuthorityRef、唯一最新 `registered` ModulePackageLifecycleDecision、OperationAuthorizationDecision、前序 Decision、单调 sequence 与 CAS。前三种成功结果只物化整个精确 ModulePackageRevision 并产生新的 InstalledModule，不授予任何 ProviderBindingRevision/CapabilityPortProfileRef Pair 的配置 active、激活、解析或运行资格；removed 只终止后继消费资格，不删除历史安装记录。 |
| `InstalledModule` | 由成功 ModuleInstallationDecision 产生的不可变安装记录；绑定精确 ModulePackageRevision、适用 ModuleAdmissionAuthorityRef、安装作用域、前序 InstalledModule 和记录 Digest，不表示任何 Tenant 已启用。当前安装只由唯一最新、未被 remove 且仍满足准入权威与 Lifecycle 的记录链决定，不能原地改版本或状态。 |
| `ModuleEnablementRequest` | OperationActorRef 所指主体请求在精确 CapabilityScopeRef 内启用或停用 InstalledModule 的不可变请求；绑定 OperationActorRef、用途、payload Digest、OperationTargetRef 和幂等身份，目标作用域必须与 InstalledModule 安装作用域同谱系且相同或更窄。 |
| `ModuleEnablementDecision` | 对 ModuleEnablementRequest 作出的 `enabled`、`disabled` 或 `denied` 不可变决定；绑定 Request 的 OperationActorRef、有效 InstalledModule、适用 ModuleAdmissionAuthorityRef、唯一最新 `registered` ModulePackageLifecycleDecision、OperationAuthorizationDecision、前序 Decision、单调 sequence 与 CAS。ProviderConfigurationRevision 与 ProviderBindingRevision 必须已在不运行代码的 build/package 阶段冻结；唯一最新的 `enabled` 只使同谱系且相同或更窄作用域的既有配置与 Binding 有资格进入配置 active 和 Binding activation 链，不能反向创建或改写它们。测试准入形成的 Enablement 继承其流量限制，不创建 ProviderInstance，也不替代 ProviderBindingRevision 或其作用域激活。 |
| `ProviderConfigurationRevision` | ProviderDefinition 在精确 CapabilityScopeRef 内的不可变配置，以及同作用域或更窄的 Secret/Credential 引用；私有配置不能因缓存或 Binding 复用扩大作用域。 |
| `ProviderConfigurationLifecycleDecision` | 对指向精确 ProviderConfigurationRevision 的 LifecycleTransitionRequest 作出 active、superseded、revoked、retired 或 denied 的不可变决定；`active` 必须绑定 OperationAuthorizationDecision、用途和适用 ModuleAdmissionAuthorityRef，且该中性 AuthorityRef 的作用域、ModulePackageRevision 与目标 Configuration 的 ProviderDefinition 一致；`superseded` 绑定 OperationAuthorizationDecision，revoke/retire 等强制缩减可以改为绑定精确 SystemSafetyInterventionDecision。Decision 链首个结果才省略前序并取 sequence=1；active 必须对 Configuration identity 和 expected-absent/current 状态执行 CAS，先有 denied 时后续首个 active 绑定前序 Decision 并递增 sequence，但有效状态仍为 expected-absent。后继不改写配置 Revision。test 与 formal authority 不能共享同一个 active Decision；切换 authority 必须在原状态不再可消费后形成绑定新 AuthorityRef 的后继 active Decision。CT01 只发布配置当前状态和中性 AuthorityRef，不导入其目标 Decision Schema；CT02/CT03 分别解析 test/formal 权威，Activation、Resolution、Instance、Lease 与 Lifecycle Contract 单向消费唯一最新 active 状态。supersede/revoke/retire 会立即使 CT02 消费者拒绝新操作和 Lease 续期，并由 CT02 独立形成 Binding/资源排空决定与 ReconciliationRecord 证据。 |
| `ProviderBindingRevision` | 可在准入前冻结、但自身不授予运行资格的不可变配置身份；只绑定 ModulePackageRevision 中的 ProviderDefinition、ProviderConfigurationRevision、一个或多个精确 CapabilityPortProfileRef、TrustProfile、IsolationProfile 与 platform 或 CapabilityScopeRef 目标作用域，并在调用 Veronica 信任域外服务时绑定 ExternalProviderServiceRef。目标作用域必须与 Configuration 作用域同谱系且相同或更窄；运行资格链由 CT02 的 ProviderResolutionDecision 定义，不写回本 Revision。 |
| `ProviderBindingLifecycleDecision` | 对指向精确 ProviderBindingRevision 的 LifecycleTransitionRequest 作出 `registered`、`draining`、`revoked`、`retired` 或 `denied` 不可变决定。registered 只接受 action=register，绑定 OperationAuthorizationDecision，并以 target lifecycle expected-absent CAS 建立初始有效状态；它只证明 Binding 已进入治理且未撤销，不授予准入、激活或运行资格。draining 绑定 OperationAuthorizationDecision，revoked/retired 等强制缩减可以改为绑定适用 SystemSafetyInterventionDecision。全部结果绑定前序 Decision、单调 sequence 与 CAS；Decision 链首个结果省略前序并取 sequence=1，先前 denied 不改变有效状态，后续注册仍须 expected-absent。registered 后只能进入 draining/revoked/retired，不能恢复旧 Revision；恢复必须形成新的 ProviderBindingRevision。不改写 Binding Revision。 |
| `ProviderBindingActivationRequest` | OperationActorRef 所指主体请求在 CapabilityScopeRef 内激活或停用精确 ProviderBindingRevision 的不可变请求；绑定 OperationActorRef、用途、所需 CapabilityPortProfileRef、外部服务、数据、Credential 与网络范围、payload Digest、OperationTargetRef 和幂等身份。目标作用域必须与 Binding、Configuration 和 ModuleEnablementDecision 的作用域同谱系且相同或更窄。Business 用户接入自己的 MCP Server 时，请求必须引用已准入 MCPClientAdapter 的 Binding、租户隔离的 ProviderConfigurationRevision 与 ExternalProviderServiceRef，不能上传未准入代码绕过 Module Admission。 |
| `ProviderBindingActivationDecision` | 对 ProviderBindingActivationRequest 作出的 `active`、`inactive` 或 `denied` 不可变决定；绑定 Request 的 OperationActorRef、有效 ModuleEnablementDecision、ProviderBindingRevision、所需 CapabilityPortProfileRef、唯一最新 `registered` ProviderBindingLifecycleDecision、当前 ProviderConfigurationLifecycleDecision、CapabilityExposurePolicyBindingSetRevision、PolicyDecision、OperationAuthorizationDecision、适用 ApprovalDecision 或 ApprovalGrant、前序 Decision、单调 sequence 与 CAS。`active` 时 Configuration Lifecycle、InstalledModule 和 Enablement 必须闭合到同一 ModuleAdmissionAuthorityRef，且该 Binding/Profile 对必须属于 AuthorityRef 的 ProviderBindingProfilePairSetRevision；formal authority 还必须证明同一 Pair 属于其 ProviderConformanceCoverageSetRevision，test 与 formal 权威不得混用。只有唯一最新的 `active` 使该精确 Binding/Profile 成为 ExecutionCapabilitySetRevision 的候选，不能替代调用时的新 OperationAuthorizationDecision。 |
| `ProviderInstance` | ProviderBindingRevision 的短期运行实例；只能由 RuntimeResourceLifecycleDecision 创建、排空、清理或释放。 |
| `ProviderLease` | 由成功 `granted` ProviderLeaseLifecycleDecision 产生的 ProviderInstance 或 ExternalProviderServiceRef 使用权租约；绑定该 Decision、精确 ProviderBindingRevision 与 generation，只能由后继 ProviderLeaseLifecycleDecision 续期、到期、释放或撤销，Heartbeat Observation 本身不改变资格。 |
| `FencingToken` | 由成功 grant/renew WorkerLeaseLifecycleDecision 或 ProviderLeaseLifecycleDecision 原子产生、随对应 WorkerLease 或 ProviderLease generation 单调递增的排他写入令牌；旧 Token 不能授权任何恢复后的状态写入或资源操作，但其存在不单独使历史 RecoveryCheckpoint 内容失效。 |
| `ProviderResolutionPolicyRevision` | 约束 Provider 候选、选择条件、fallback 和数据处理范围的不可变策略版本。 |
| `ProviderResolutionDecision` | 按 ProviderResolutionPolicyRevision 为 WorkOrder 或 CapabilityInvocation 选择或拒绝一个精确 ProviderBindingRevision 与 CapabilityPortProfileRef 的不可变决定；绑定 CapabilityScopeRef、ExecutionCapabilitySetRevision、当前 CapabilityExposurePolicyBindingSetRevision、候选集合 Digest，以及适用且有效的 ModuleAdmissionAuthorityRef、唯一最新 `registered` ModulePackageLifecycleDecision、ModuleInstallationDecision、ModuleEnablementDecision、ProviderConfigurationLifecycleDecision、唯一最新 `registered` ProviderBindingLifecycleDecision 和 ProviderBindingActivationDecision。被选 Binding 及其 Configuration、Enablement 与 Activation 作用域必须同谱系且不宽于请求作用域，Binding 必须声明同一 CapabilityPortProfileRef、属于能力集合和 AuthorityRef 的 ProviderBindingProfilePairSetRevision；formal authority 下还必须属于 ProviderConformanceCoverageSetRevision。模型调用还绑定 StepModelSelectionDecision。 |
| `SandboxAllocation` | 为 WorkOrder 或 AgentRun 分配的短期 Sandbox 资源身份；引用 ProviderBindingRevision 与 ProviderLease，但不复用 ProviderInstance、VM ID 或 Container ID，只能由 RuntimeResourceLifecycleDecision 创建、重连、清理或释放。 |
| `RuntimeResourceLifecycleDecision` | 对 LifecycleTransitionRequest 所指 ProviderInstance 或 SandboxAllocation 作出的 `created`、`reconnected`、`draining`、`released`、`expired`、`cleaned` 或 `denied` 不可变决定；`created` 与 `reconnected` 必须绑定 OperationAuthorizationDecision，只有 `draining`、`released`、`expired` 或 `cleaned` 等强制缩减可以改为绑定精确 SystemSafetyInterventionDecision；全部结果还绑定 ProviderBindingRevision、当前 ProviderConfigurationLifecycleDecision、前序 Decision、单调 generation 与 CAS。创建 ProviderInstance 使用计划生成的目标身份并产生不可运行的惰性实例，随后成功 lease grant 才允许工作；创建 SandboxAllocation 与任何重连必须绑定当前有效 ProviderLease 和 FencingToken。既有资源的排空、释放、到期或清理绑定当前 Token，或在 Lease 已失效时绑定使其失效的 ProviderLeaseLifecycleDecision 与安全控制。不得让 Provider 私有 VM、Container 或 Session 身份成为平台资源权威。 |
| `SkillImporter` | 实现 SkillImportPort 的实现角色，不是与 ProviderDefinition 并列的平台事实。 |
| `ModulePackageLifecycleDecision` | 对指向精确 ModulePackageRevision 的 LifecycleTransitionRequest 作出 `registered`、`revoked`、`retired` 或 `denied` 不可变决定。registered 只接受 action=register，绑定 OperationAuthorizationDecision，并以 target lifecycle expected-absent CAS 建立初始有效状态；它只证明 Package 已进入治理且未撤销，不授予测试/正式准入、安装或运行资格。revoked/retired 等强制缩减可以改为绑定适用 SystemSafetyInterventionDecision。全部结果绑定前序 Decision、单调 sequence 与 CAS；Decision 链首个结果省略前序并取 sequence=1，denied 不改变有效状态，registered 后不能恢复旧 Revision。它规定 InstalledModule、ModuleEnablementDecision、ProviderBindingActivationDecision、ProviderBindingRevision、ProviderInstance 与 ProviderLease 的失效、排空和对账传播。 |

`ModulePackageRevision`、`ProviderDefinition`、`ModuleInstallationRequest`/`ModuleInstallationDecision`、`InstalledModule`、`ModuleEnablementRequest`/`ModuleEnablementDecision`、`ProviderConfigurationRevision`、`ProviderBindingRevision`、`ProviderBindingActivationRequest`/`ProviderBindingActivationDecision` 和 `ProviderInstance` 是不同生命周期。ProviderDefinition 由不可变 ModulePackageRevision 声明；ModulePackageRevision 与 ProviderBindingRevision 可以在准入前构建和冻结，但不得安装、解析或运行。有效 ModuleTestAdmissionDecision 或 ModuleAdmissionDecision 只是安装授权前置，仍必须由最终 OperationAuthorizationDecision 允许精确 ModuleInstallationRequest，再由成功 ModuleInstallationDecision 创建匹配 InstalledModule；实际解析和运行还必须依次验证适用决定未失效，并具有匹配 CapabilityScopeRef、闭合到同一 ModuleAdmissionAuthorityRef 的有效 ModuleEnablementDecision、唯一最新 active ProviderConfigurationLifecycleDecision 与 ProviderBindingActivationDecision。

ModulePackageLifecycleDecision 的 revoked 或 retired 会阻止新 ModuleInstallationRequest、新 ModuleEnablementRequest、新 ProviderBindingActivationRequest、新 ProviderBindingRevision 和新 ProviderLease；既有安装、ModuleEnablementDecision 与 ProviderBindingActivationDecision 失去有效资格，ProviderBindingLifecycleDecision 必须驱动 Binding 排空并阻止 Lease 续期，RuntimeResourceLifecycleDecision 依据 ReconciliationRecord 证据形成 ProviderInstance 的排空、释放或清理后继。历史 Revision、Decision 和 Evidence 不得删除或改写。

Skill 内容平面独立使用以下对象：

| 术语 | 最低语义 |
|---|---|
| `SkillImportRequest` | OperationActorRef 请求 SkillImportPort 从锁定来源获取内容并归入 CapabilityScopeRef 的不可变请求；绑定来源、预期来源身份或 Digest、可见性、共享限制、数据策略、payload Digest、幂等身份，以及以 OperationTargetRef 内 PlannedTargetRef 表达的 planned SkillPackageRevision identity 与 expected-absent。实际获取必须先形成 OperationAuthorizationDecision。 |
| `SkillImportResult` | 对精确 SkillImportRequest 的获取、校验、解析与规范化形成的不可变终结结果；结果为 `succeeded` 或 `failed`，绑定同一 Request、其中的 planned Package identity、实际执行的 OperationAuthorizationDecision、锁定来源、实际来源身份与 Digest、输入/输出 Digest、校验器 Revision、结果 Digest、时间和 create-if-absent CAS。同一 Request 只能形成一个终结 Result，相同输入重试幂等返回原结果，不同输入冲突。Result 不引用尚未形成的 SkillPackageRevision FactVersionRef，也不把 Package canonical Digest 纳入自身 canonical Digest；succeeded 与恰好一个使用同一 planned identity 的 SkillPackageRevision 原子提交，Package 单向绑定 Result，failed 不产生 Package，重试失败导入必须创建新 Request。 |
| `SkillPackageRevision` | 由 succeeded SkillImportResult 原子产生的不可变 Skill 内容版本，绑定该 Result、SkillImportRequest、CapabilityScopeRef、外部来源、内容 Digest 和校验结果；私有 Package 不得因去重或缓存而扩大可见性。 |
| `SkillPackageAdmissionDecision` | 对精确 SkillPackageRevision 的来源、Digest、安全和内容策略作出的不可变准入决定；绑定同一 Package 唯一最新 `registered` SkillPackageLifecycleDecision、OperationAuthorizationDecision、适用 PolicyDecision、输入与结果 Digest、有效期和撤销条件。有效决定只形成安装资格，Lifecycle 不再是 registered、输入漂移或决定过期时立即失去消费资格；实际安装仍需 SkillInstallationRequest、独立 OperationAuthorizationDecision 与 SkillInstallationDecision。 |
| `SkillPackageLifecycleDecision` | 对指向精确 SkillPackageRevision 的 LifecycleTransitionRequest 作出 `registered`、`revoked`、`retired` 或 `denied` 不可变决定。registered 只接受 action=register，绑定 OperationAuthorizationDecision，并以 target lifecycle expected-absent CAS 建立初始有效状态；它只证明 Skill Package 已进入治理且未撤销，不替代 SkillPackageAdmissionDecision、安装或激活资格。revoked/retired 等强制缩减可以改为绑定适用 SystemSafetyInterventionDecision。全部结果绑定前序 Decision、单调 sequence 与 CAS；Decision 链首个结果省略前序并取 sequence=1，denied 不改变有效状态，registered 后不能恢复旧 Revision。它规定 InstalledSkill 与 SkillActivationDecision 的失效和停用传播。 |
| `SkillInstallationRequest` | OperationActorRef 所指主体请求在精确 CapabilityScopeRef 内对 SkillPackageRevision 执行 install、upgrade、rollback 或 remove 的不可变请求；绑定 OperationActorRef、预期前序 InstalledSkill、payload Digest、OperationTargetRef 和幂等身份，目标作用域必须与 SkillPackageRevision 来源作用域同谱系且相同或更窄。 |
| `SkillInstallationDecision` | 对 SkillInstallationRequest 作出的 `installed`、`upgraded`、`rolled_back`、`removed` 或 `denied` 不可变决定；绑定 Request 的 OperationActorRef 与 payload Digest、有效 SkillPackageAdmissionDecision、唯一最新 `registered` SkillPackageLifecycleDecision、CapabilityScopeRef、OperationAuthorizationDecision、前序 Decision、单调 sequence 与 CAS。前三种成功结果产生新的 InstalledSkill；removed 不删除历史记录。 |
| `InstalledSkill` | 由成功 SkillInstallationDecision 产生的不可变安装记录；绑定精确 SkillPackageRevision、CapabilityScopeRef、前序 InstalledSkill 和记录 Digest，不表示任何作用域已激活。当前安装只由唯一最新、未被 remove 且仍满足 SkillPackageAdmissionDecision 与唯一最新 `registered` SkillPackageLifecycleDecision 的记录链决定，不能原地改版本或状态。 |
| `SkillActivationRequest` | OperationActorRef 所指主体请求在 CapabilityScopeRef 内激活或停用精确 InstalledSkill 的不可变请求；绑定 OperationActorRef、用途、可见性、数据与 Tool 权限要求、payload Digest、OperationTargetRef 和幂等身份，目标作用域必须与 InstalledSkill 安装作用域同谱系且相同或更窄。 |
| `SkillActivationDecision` | 对 SkillActivationRequest 作出的 `active`、`inactive` 或 `denied` 不可变决定；绑定 Request 的 OperationActorRef、有效 SkillPackageAdmissionDecision、唯一最新 `registered` SkillPackageLifecycleDecision、SkillInstallationDecision、InstalledSkill、CapabilityExposurePolicyBindingSetRevision、PolicyDecision、OperationAuthorizationDecision、适用 ApprovalDecision 或 ApprovalGrant、前序 Decision、单调 sequence 与 CAS，不改变 SkillPackageRevision 内容。只有唯一最新的 `active` 可进入相同或更窄作用域的 ExecutionCapabilitySetRevision；Tenant 范围可共享，带 Principal 的范围保持用户私有。 |

`SkillImportPort` 不负责 InstalledSkill 的安装、启停、升级、回滚、移除或撤销；这些操作属于 Kernel 内容生命周期，并通过 CapabilityScopeRef、SkillInstallationRequest/Decision 与 SkillActivationRequest/Decision 治理。

Skill Import 的唯一顺序为 SkillImportRequest -> SkillImportResult；只有 succeeded Result 才原子产生 SkillPackageRevision。后续 `registered` Lifecycle、Admission、Installation 与 Activation 分别决定，任何前序成功都不能替代后序资格。

以下生命周期动词只表达最低所有权分工，具体状态机由 BP02 Blueprint 和 Contract 定义：

| 对象 | 适用生命周期类别 |
|---|---|
| ModulePackageRevision | 内容不可变；资格由 ModuleTestAdmissionDecision、ModuleAdmissionDecision 和 ModulePackageLifecycleDecision 表达 |
| ProviderDefinition | 不可变声明；资格随所属 ModulePackageRevision 的有效 Decision 变化，不独立漂移 |
| ModuleInstallationRequest、ModuleInstallationDecision、InstalledModule | install、upgrade、rollback、remove 由不可变 Request/Decision 链表达；成功安装类决定产生新记录，remove 不删除历史 |
| ModuleEnablementRequest、ModuleEnablementDecision | 不可变作用域请求与决定；后继决定表达 enable 或 disable，不原地覆盖 |
| ProviderConfigurationRevision | 内容不可变；supersede、revoke、retire 由 ProviderConfigurationLifecycleDecision 表达 |
| ProviderBindingRevision | 内容不可变；drain、revoke、retire 由 ProviderBindingLifecycleDecision 表达 |
| ProviderInstance | create、drain、release、cleanup 由 RuntimeResourceLifecycleDecision 表达 |
| ProviderLease | grant、renew、expire、release、revoke 由 ProviderLeaseLifecycleDecision 表达 |
| SandboxAllocation | create、reconnect、drain、release、expire、cleanup 由 RuntimeResourceLifecycleDecision 表达 |
| ProviderResolutionDecision | 不可变决定，无可变生命周期 |
| SkillPackageRevision | 内容不可变；资格由 SkillPackageAdmissionDecision 和 SkillPackageLifecycleDecision 表达 |
| SkillInstallationRequest、SkillInstallationDecision、InstalledSkill | install、upgrade、rollback、remove 由不可变 Request/Decision 链表达；成功安装类决定产生新记录，remove 不删除历史 |
| ProviderBindingActivationDecision | 不可变作用域决定；后继决定表达 activate 或 deactivate，不原地覆盖 |
| SkillActivationDecision | 不可变作用域决定；后继决定表达 activate 或 deactivate，不原地覆盖 |

模型能力使用以下限定术语：

- `ModelOfferingSnapshot`：平台对厂商模型标识、能力和观测版本的不可变快照，绑定来源 ProviderBindingRevision、精确 CapabilityPortProfileRef、观测时间和 Provider 返回标识；调用 Veronica 信任域外服务时还绑定 ExternalProviderServiceRef，不宣称厂商别名背后的权重不可变；
- `ModelRoleBindingSetRevision`：按用途组织的不可变候选集合；每个候选至少绑定来源一致的 ProviderBindingRevision、CapabilityPortProfileRef 与 ModelOfferingSnapshot，以及模态、区域和策略约束；
- `ModelSelectionPolicyRevision`：约束模型角色、候选排序、质量、模态、数据、成本、时延和安全 fallback 的不可变策略版本；
- `StepModelSelectionDecision`：按 ModelSelectionPolicyRevision 绑定 AgentStep、模型角色和 ModelRoleBindingSetRevision 中唯一候选项的不可变决定。

模型 CapabilityInvocation 的 ProviderResolutionDecision 必须引用 StepModelSelectionDecision，且二者的 ProviderBindingRevision 与 CapabilityPortProfileRef 必须一致；ModelOfferingSnapshot 的来源 Binding 与 Port/Profile 也必须相同。ProviderResolutionPolicyRevision 只可验证可用性、路由与准入约束，不能把该调用改选到另一候选；需要 fallback 时必须按 ModelSelectionPolicyRevision 在新的 AgentStep 边界形成来源一致的新 ModelOfferingSnapshot 绑定、StepModelSelectionDecision、ProviderResolutionDecision 和调用证据。

`ToolOfferingSnapshot` 是 Tool 发现结果的不可变平台快照，绑定精确 ProviderBindingRevision、CapabilityPortProfileRef、Provider Tool 身份、Schema Digest、观测版本与时间、副作用分类，以及调用外部服务时的 ExternalProviderServiceRef。任何 Tool 身份、Schema、副作用分类、Port/Profile、Binding 或外部服务来源变化都必须产生新 Snapshot，重新进入模型可见输入与 OperationAuthorizationDecision；动态发现结果不能原地覆盖。

多模态内容使用 `ContentPart` 表示一个带 IANA Media Type 的输入或输出单元；绑定 `representation_kind=inline_text|inline_bytes|artifact_revision|blob_object`，并恰好携带一个 inline payload 或 FactVersionRef、内容 Digest、大小、可选 charset/language/name、来源和数据分级。输入或输出方向由承载它的 ModelInvocationSnapshot、ModelInvocationOutputSnapshot 或其他具名字段决定，不写入 Part 自身。大对象通过精确 `ArtifactRevision` 或 `BlobObjectRef` 引用，不能把 Provider File ID 作为跨 Provider 事实。

## Artifact 与 Gateway

| 术语 | 最低语义 |
|---|---|
| `Artifact` | Veronica 拥有的中性逻辑内容容器与来源事实；存在 Artifact 不表示内容已获得正式交付资格。 |
| `ArtifactRevision` | Artifact 内容和元数据的不可变候选版本；Revision 本身不导入交付状态 Schema，也不原地变更状态，CT02 的唯一最新 ArtifactDeliveryEligibilityDecision 解析为 `eligible` 时才使其获得正式交付资格。 |
| `ArtifactPromotionRequest` | OperationActorRef 将带 WorkspaceRevision、AgentRun 和 CapabilityInvocation 来源的精确 ArtifactRevision 提交给正式交付状态机的不可变请求；绑定 OperationActorRef、payload Digest、OperationTargetRef 和幂等身份，请求本身不改变 Artifact 状态。 |
| `ArtifactScanDecision` | BP03 安全与数据治理 Blueprint 唯一拥有的、对精确 ArtifactRevision 的安全扫描、数据策略、来源和保留要求作出的不可变决定；绑定扫描器与规则 Revision、输入 Digest、结果、前序 Decision、单调 sequence 与 CAS，每个 ArtifactRevision 只有唯一最新扫描结果。BP02 的核心状态机只消费该决定。 |
| `ArtifactDeliveryEligibilityDecision` | 对精确 ArtifactRevision 作出的 `eligible`、`denied`、`quarantined`、`withdrawn`、`expired` 或 `deleted` 不可变决定。初始决定绑定 ArtifactPromotionRequest，后继生命周期决定绑定 LifecycleTransitionRequest；`eligible` 必须绑定唯一最新 ArtifactScanDecision、PolicyDecision 和 OperationAuthorizationDecision，只有 `quarantined`、`withdrawn` 或 `expired` 等可逆强制缩减可以改为绑定精确 SystemSafetyInterventionDecision；`deleted` 始终要求 OperationAuthorizationDecision 和受策略验证的删除结果 Digest。全部结果还绑定前序 Decision、单调 sequence 与 CAS；每个 ArtifactRevision 只有唯一最新状态，除 `eligible` 外均禁止新交付，历史事实保持不可变。 |
| `BlobObjectRef` | 指向 Object Storage 字节对象的不透明引用，不替代 Artifact。 |
| `ArtifactDeliveryContract` | ApplicationFacingContract 中下载、导出和交付 Artifact 的命令、授权与结果语义；每次交付必须重验唯一最新 ArtifactDeliveryEligibilityDecision 为 `eligible`，旧授权不能绕过 quarantine、withdraw、expiry 或 deletion。 |
| `ArtifactStorePort` | KernelInternalPort，用于保存和读取 Artifact 字节。 |
| `ArtifactDeliveryGateway` | 执行 ArtifactDeliveryContract 的 Kernel 内部策略强制与传输组件，不是 Application-facing Contract 本身。 |
| `CapabilityInvocationGateway` | 所有被 Contract 分类为 CapabilityInvocation 的能力操作必须经过的 PolicyDecision、Budget、CredentialGrant、PlatformEvent 和 TechnicalUsageEntry 边界；所属 CapabilityPort 不决定是否绕过该边界。 |
| `NetworkEgressGateway` | AgentRuntime、Module、ProviderInstance 和 Sandbox 对 Veronica 信任域外网络访问的统一策略与审计边界，覆盖模型 Adapter、Tool、MCP Client、Skill Importer 和内容获取路径。 |

`ApplicationFacingContract` 是 BusinessApplication 调用 Veronica 的版本化契约。`public` 只表示 PublicExtensionPort 的第三方实现兼容边界，不表示公开网络端点。

BP02 Blueprint 必须为五类 CapabilityPort 的每项操作定义路由：形成 CapabilityInvocation 的操作经过 CapabilityInvocationGateway；其余生命周期或控制操作使用对应的具名命令路径。两类路径都必须明确 OperationAuthorizationDecision、ProviderResolutionDecision、PolicyDecision、BudgetEnvelopeRevision/预算账本、CapacityPolicyBindingSetRevision、CapacityAdmissionDecision、当前有效且精确 attached 的 CapacityReservation/CapacityReservationLifecycleDecision、PlatformEvent、RuntimeRecording、可被后续 Gate 采集的不可变运行事实和副作用语义，不能存在未治理的默认分支。EvidenceBundle 与 EvidenceManifest 只能由适用 Gate 在运行事实形成后聚合，运行操作不得反向依赖未来 Gate 证据。所有对 Veronica 信任域外的网络访问均经过 NetworkEgressGateway；Module 只能提交受治理的 Artifact 写入或提升请求，经 ArtifactStorePort 保存字节并由 ArtifactDeliveryGateway 执行 ArtifactDeliveryContract，不能直接形成正式交付。

## 互操作协议角色

| 术语 | 最低语义 |
|---|---|
| `InteropProtocolRevisionRef` | 对外部协议规范、发布版本、来源和 Digest 的不可变引用；不把外部规范变成 Veronica 事实权威。 |
| `InteropSdkRevisionRef` | 对特定协议 SDK、语言、版本、来源和 Digest 的不可变引用；不能替代 InteropProtocolRevisionRef。 |
| `InteropRoleBindingRevision` | 将精确协议 Revision、Client/Server/Adapter/Importer/Renderer 等具名角色、CapabilityScopeRef、适用 CapabilityPortProfileRef 和实现责任绑定的不可变版本。 |
| `InteropPayloadMappingRevision` | 将外部 Payload Schema Revision 与 Veronica Contract 类型、方向、字段映射、丢失/未知字段行为和 Digest 绑定的不可变版本。 |
| `InteropTransportBindingRevision` | 将协议角色绑定到精确 Transport、Endpoint 范围、认证、流式/重连/顺序语义和 Digest 的不可变版本；支持一个 Transport 不能推导其他 Transport 兼容性。 |

- Kernel v1 只为 Witness 必需的 MCP 治理 `MCPClientAdapter`、可选 `MCPServerAdapter` 及上述协议中立引用，并锁定协议、SDK、角色、Payload Mapping 与 Transport Binding。
- Agent Skills 是外部 Skill 规范；Veronica 通过 InteropProtocolRevisionRef 与 SkillImportPort 形成 SkillImportRequest/Result，只有 succeeded Result 才产生内部 SkillPackageRevision，不能把规范、Package 和 Importer 当作同一事实。
- A2A、ACP、AG-UI 和 A2UI 当前只保留为 Kernel Freeze 后按场景评估的候选协议，不是 CT01 Contract obligation 或 Kernel v1 兼容承诺。启用任一协议前必须建立独立 Module Blueprint、Module Contract、Conformance 与 Module 切片，不修改已冻结 KernelBaselineRevision，并使用协议中立基元治理其 Client、Server、Adapter、Renderer、Payload Mapping 和 Transport Binding；需要新增 PublicExtensionPort 时进入下一 Kernel Revision 的 Extension/Freeze 流程。

## Gate、Evidence 与 Revision

本节区分两个不可互换的 authority domain：`repository_project_control` 由根 `AGENTS.md` 作为 trust root、仓库所有者作为 Authority，负责 Git-anchored 计划交付；`veronica_contract` 由 Blueprint 指导的 Contract 拥有平台 Gate 与 Evidence。前者可以只读审查后者的 Repository Artifact，但 Contract 不导入 ProjectControl Schema，任何无前缀类型都不能作为 ProjectControl 类型的别名。本地校验器和独立审查只产生 ProjectControl Evidence，不能替代仓库所有者授权。

| 术语 | 最低语义 |
|---|---|
| `ContractArtifactGate` | 验证 Contract Schema、状态机、Fixture、ContractManifest、ConformanceSuite 和各切片 ContractDependencyMatrix 自洽，并逐项覆盖 GateSubjectRef 锁定 Blueprint Revision 的事实、状态、不变量、Decision 和未决阻塞项；存在反向 import edge、重复 fact owner、未映射 Blueprint obligation 或无 Blueprint authority 的 Contract 语义时不得 passed。 |
| `AuthorityTraceMatrix` | ContractManifest 持有的双向、不可变权威追溯矩阵；将每项 Blueprint obligation 映射到精确 Contract Artifact 与验证，并反向证明每项规范 Contract 语义具有 Blueprint authority。 |
| `ContractManifest` | 绑定 `subject_kind=blueprint_revision` 的 GateSubjectRef、声明的 `contract_revision_id`、Schema、状态机、Fixture、ConformanceSuite、各 Artifact Digest、Manifest Digest 和 AuthorityTraceMatrix 的不可变清单；不嵌入最终 ContractRevision Digest，最终 Revision 身份在清单外绑定 Manifest Digest，避免自引用。 |
| `ContractRevision` | 绑定精确 Blueprint GateSubjectRef 与 ContractManifest Digest 的机器可执行 Veronica Contract 不可变版本；其身份计算不要求 ContractManifest 写回最终 ContractRevision Digest。 |
| `ApplicationFacingContract` | BusinessApplication 调用 Veronica 的版本化平台契约；只暴露经 Blueprint 与 Contract 明确拥有的请求、结果、错误和兼容边界，不暴露框架或 Provider 私有对象。 |
| `WitnessScenarioRevision` | 锁定入口、步骤、事实链、故障、预期结果、环境和 Digest 的不可变端到端见证场景；只证明列明场景，不替代任何成熟度 Gate。 |
| `ConformanceSuite` | 对实现运行的机器可执行用例集合。 |
| `ConformanceProfile` | 绑定精确 CapabilityPortRevision，并独立锁定能力子集、操作、状态、结果和预期行为的不可变 Profile；不引用 ConformanceSuite。ConformanceSuite 反向声明其覆盖的 Profile 及用例。 |
| `ProviderConformanceGate` | 针对同一精确 `(ProviderBindingRevision, CapabilityPortProfileRef)` 执行 ConformanceSuite 的 Gate；GateDefinitionRevision 和 EvidenceInputRefSetRevision 必须绑定同一 ModuleTestScenarioRevision、ModuleTestAdmissionDecision、测试 authority 的 ModuleInstallationDecision 与 InstalledModule、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、唯一最新 `registered` ProviderBindingLifecycleDecision、ProviderBindingActivationDecision、调用时 OperationAuthorizationDecision 集合及 Digest。Gate 必须证明该 Pair 属于 ModuleTestAdmissionDecision 锁定的 ProviderBindingProfilePairSetRevision、Binding 由同一 ModulePackageRevision 的 ProviderDefinition 声明，并与场景、ExternalProviderServiceRef 和完整 test authority 运行链一致。缺少、越界或漂移任一输入都必须 blocked，未经授权运行结果不能产生 passed GateResult。 |
| `ApplicationDependencyLock` | 绑定指向精确 Blueprint Revision 的 GateSubjectRef、ContractRevision、ContractArtifactGate 的 GateResult、EvidenceBundle Digest、EvidenceManifest，以及依赖版本和 Digest 的不可变 Application 输入锁。 |
| `ApplicationDependencyLockGate` | 验证 ApplicationDependencyLock 的完整性、依赖准入和漂移结果。 |
| `ApplicationBaselineGate` | 验证绑定 ApplicationDependencyLock 的最小 Application 组件链路。 |
| `PlatformIntegrationGate` | 验证锁定 DeploymentProfile 中跨进程、网络和持久化边界的集成行为。 |
| `ExtensionFreezeGate` | 聚合精确 PublicExtensionPortCandidate 的独立真实实现、替换行为和实现隔离证据，并判定哪些精确 CapabilityPortProfileRef 满足 Kernel Freeze 资格；GateResult 本身不改变分类。 |
| `ExtensionPortQualificationDecision` | 只能消费 ExtensionFreezeGate 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，并将精确 CapabilityPortProfileRef 从 PublicExtensionPortCandidate 分类提升为 QualifiedExtensionPortCandidate；不创建第二套端口身份、不允许外部消费，也不形成兼容承诺。 |
| `ModuleTestScenarioRevision` | 锁定测试目的、允许的流量类别、CapabilityPortProfileSetRevision、数据与凭据范围、ExternalProviderServiceRef 范围、环境、预期副作用、清理、停止条件和 Digest 的不可变场景输入；Extension Witness 场景还必须绑定 WitnessScenarioRef，并在 CT03 解析为精确 WitnessScenarioRevision 后才能运行。 |
| `ModuleTestAdmissionGate` | 在正式 Module Admission 前，对精确 ModulePackageRevision、其唯一最新 `registered` ModulePackageLifecycleDecision、非空 ProviderBindingProfilePairSetRevision 及其完全相等的 ProviderBindingRevisionSet/CapabilityPortProfileSetRevision 投影、ModuleTestScenarioRevision 验证来源、Digest、ModuleManifest、许可证、供应链依赖闭包、安全、权限，以及每个 ProviderDefinition、ProviderConfigurationRevision、唯一最新 `registered` ProviderBindingLifecycleDecision、TrustProfile、IsolationProfile、ExternalProviderServiceRef、环境和撤销条件。每个 Pair 的 Binding 所属 ProviderDefinition 必须由该精确 Package 声明；依赖包中的 Provider 必须以自身 Package 独立准入。本 Gate 不验证正式 Module 成熟度。 |
| `ModuleTestAdmissionDecision` | 只能消费 ModuleTestAdmissionGate 对同一精确 ModulePackageRevision、唯一最新 `registered` ModulePackageLifecycleDecision、ProviderBindingProfilePairSetRevision 及其精确投影、ModuleTestScenarioRevision 产生的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，不得增加 Gate 未验证的 Pair、场景、服务或环境；它绑定同一 PairSet，并在列明有效期内形成受限测试安装资格，但实际安装、启用、配置激活、Binding 激活和运行仍分别需要 ModuleInstallationDecision、ModuleEnablementDecision、绑定同一 test ModuleAdmissionAuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision 与调用时授权。ProviderConformanceGate 必须把完整链和同一 Pair 纳入 EvidenceInputRefSetRevision。任一 Binding、Profile、配置、信任、场景或外部服务来源变化都必须重新准入；只能用于列明的 Conformance、Extension Witness 或其他测试流量，不能用于业务或生产流量，也不形成 ModuleAdmissionDecision。 |
| `TrustProfile` | 锁定代码与服务来源、执行主体、权限、进程内加载资格和信任假设的不可变输入。 |
| `IsolationProfile` | 锁定进程、操作系统、VM、网络、文件和资源隔离要求的不可变输入。 |
| `ReliabilityGate` | 验证锁定 ReliabilityProfile 下的恢复、副作用和资源收敛行为。 |
| `ReliabilityProfile` | 锁定故障模型、测量口径、阈值、注入方法、环境和重复次数的可靠性验收输入。 |
| `SecurityGate` | 验证锁定 SecurityProfile 下的隔离、授权和数据治理行为。 |
| `SecurityProfile` | 锁定威胁模型、Tenant 与数据范围、控制要求、攻击用例和验收阈值的安全验收输入。 |
| `CompatibilityEvolutionGate` | 验证锁定 EvolutionProfile 下的升级、并存与回滚行为。 |
| `EvolutionProfile` | 锁定 Contract、Provider、配置和状态版本的升级、并存、回滚与兼容矩阵，并引用适用的 ProviderStateMigrationProfileRevision；不替代实际迁移的 Decision 或 Result。 |
| `EvaluationGate` | 验证锁定 EvaluationProfile、数据集、模型和环境下的任务质量与效率。 |
| `EvaluationProfile` | 锁定数据集、Evaluator、模型、Prompt、环境、质量、时延、成本、重复次数和统计规则的评价输入。 |
| `KernelBaselineRevision` | 等待冻结或已由 KernelFreezeDecision 冻结的 ApplicationFacingContract、精确 CapabilityPortProfileRef 到 KernelInternalPort、ExperimentalExtensionPort、PublicExtensionPortCandidate、QualifiedExtensionPortCandidate 或目标 PublicExtensionPort 分类的互斥映射、支持策略与升级策略不可变集合；同一 CapabilityPortProfileRef 必须恰好属于一个当前分类，混合或缺失分类 fail closed。 |
| `KernelFreezeGate` | 聚合全部前置 GateResult，验证 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、目标 PublicExtensionPort 集合与支持策略可否冻结。 |
| `KernelFreezeDecision` | 消费 KernelFreezeGate 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，冻结精确 KernelBaselineRevision，并将其中列明、已绑定精确 CapabilityPortProfileRef 的 QualifiedExtensionPortCandidate 激活为 PublicExtensionPort 的不可变决定。 |
| `ProviderConformanceCoverageSetRevision` | 对一个 ModulePackageRevision 已取得 Conformance 覆盖证据的精确 `(ProviderBindingRevision, CapabilityPortProfileRef)` 成员形成的语义无序、不可变集合；每个成员绑定 ModuleTestAdmissionDecision、ProviderConformanceGate 的 passed GateResult、有效 EvidenceBundle、EvidenceManifest 和成员 Digest。Binding 必须属于该测试决定的 ProviderBindingProfilePairSetRevision 且由同一 Package 的 ProviderDefinition 声明；其他 Package、Binding、Profile 或 Gate 证据不能替代。CoverageSet 只证明列明 Pair 的 Conformance 覆盖，不产生正式准入资格。 |
| `ModuleAdmissionGate` | 验证精确 ModulePackageRevision、ContractRevision、ModuleManifest、非空候选 ProviderBindingProfilePairSetRevision、ProviderConformanceCoverageSetRevision、唯一最新 `registered` ModulePackageLifecycleDecision、供应链依赖闭包、安全、TrustProfile、IsolationProfile、升级回滚和运维输入。候选 PairSet 必须是 CoverageSet 同一 Package 成员键的精确子集；每个 Pair 的 Binding 所属 ProviderDefinition 必须由该 Package 声明。依赖包中的 Provider 必须以自身 Package 独立完成 Gate 和 Admission；包内未覆盖 Pair 不得借其他成员或包级 Gate 结果获得资格。 |
| `ModuleAdmissionDecision` | 消费 ModuleAdmissionGate 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，并绑定精确 ModulePackageRevision、ContractRevision、ProviderConformanceCoverageSetRevision、Gate 验证的同一 ProviderBindingProfilePairSetRevision、兼容范围、DeploymentProfile 约束和准入条件的不可变决定。它只正式准入 PairSet 中列明的成员，不隐式准入同包其他 Binding 或 Profile。 |
| `DeploymentProfileQualificationGate` | 验证一个 DeploymentProfile 的环境能力、容量、故障域、恢复和运维边界。 |
| `DeploymentProfile` | 绑定区域、拓扑、故障域、容量类别和基础设施约束的不可变部署输入，不表示某次部署实例。 |
| `ModuleAdmissionDecisionSet` | 对零到多个 ModuleAdmissionDecision 的语义无序、不可变集合，绑定成员 Revision 和集合 Digest。 |
| `ProviderBindingRevisionSet` | 对零到多个 ProviderBindingRevision 形成的语义无序、不可变集合，绑定成员 Revision 和集合 Digest；集合本身不授予运行资格。ModuleTestAdmissionDecision 使用的集合必须非空，且每个成员的 ProviderDefinition 都由目标 ModulePackageRevision 声明；依赖包 Provider 使用自身独立集合与准入链。 |
| `ProviderBindingProfilePairSetRevision` | 对零到多个精确 `(ProviderBindingRevision, CapabilityPortProfileRef)` 成员形成的语义无序、不可变集合；每个成员键绑定 Binding Revision 身份/Digest 与 ProfileRef 复合 Digest，Binding 必须声明该 ProfileRef，集合按成员键稳定排序并绑定集合 Digest。集合本身不授予注册、准入、安装、激活、解析或运行资格；用于 ModuleTestAdmissionGate 或 ModuleAdmissionGate 时必须非空，且每个 Binding 的 ProviderDefinition 必须由目标 ModulePackageRevision 声明。ProviderBindingRevisionSet 与 CapabilityPortProfileSetRevision 若同时出现，必须分别等于 PairSet 的精确投影，不能用两个独立集合暗示未列明的笛卡尔积 Pair。 |
| `ProviderConfigurationRevisionSet` | 对目标环境部署的零到多个 ProviderConfigurationRevision 形成的语义无序、不可变集合，绑定成员 Revision 和集合 Digest；不能替代 ProviderBindingRevisionSet。 |
| `FormalProviderActivationSetRevision` | 对目标环境中零到多个正式 Provider 运行资格成员形成的语义无序、不可变集合；每个成员绑定精确 ProviderBindingRevision、CapabilityPortProfileRef、解析为 ModuleAdmissionDecision 的 formal ModuleAdmissionAuthorityRef、该决定的 ProviderBindingProfilePairSetRevision 与 ProviderConformanceCoverageSetRevision、ModuleInstallationDecision、InstalledModule、ModuleEnablementDecision、唯一最新 `registered` ProviderBindingLifecycleDecision、在该正式准入后重新形成且绑定同一 formal AuthorityRef 的唯一最新 active ProviderConfigurationLifecycleDecision、ProviderBindingActivationDecision、CapabilityScopeRef、用途和 Digest。Binding/Profile 必须同时是 PairSet 和 CoverageSet 成员；测试 authority 产生的安装、启用、配置 active 或激活不能进入本集合。任一当前状态漂移都使消费资格失效。 |
| `PolicyBindingSetRevision` | 对目标环境适用的零到多个 PolicyRevision 及其 scope、precedence、组合算法形成的不可变绑定集合；优先级只能由显式字段决定，不能依赖序列化顺序。 |
| `CredentialAndKeyVersionSet` | 对目标环境使用的 Credential 与加密密钥版本标识形成的语义无序、不可变集合，绑定成员版本和集合 Digest，不包含 Secret 材料。 |
| `ProductionEnvironmentRevision` | 对目标生产环境身份、区域、账户、集群和基础设施边界形成的不可变指纹与 Digest。 |
| `ProductionReadinessProfile` | 绑定 KernelBaselineRevision、指向精确 Application Revision 的 GateSubjectRef、ModuleAdmissionDecisionSet、ProductionEnvironmentRevision、DeploymentProfile、DeploymentProfileQualificationGate 的 passed GateResult、有效 EvidenceBundle 与 EvidenceManifest，以及 ProviderBindingRevisionSet、ProviderConfigurationRevisionSet、FormalProviderActivationSetRevision、PolicyBindingSetRevision、CredentialAndKeyVersionSet、容量与 SLO、备份恢复、回滚、监控告警和运维责任的环境级验收输入；每个生产 `(ProviderBindingRevision, CapabilityPortProfileRef)` 必须闭合追溯到 ModuleAdmissionDecisionSet 中针对该 Binding 所属 ModulePackageRevision、绑定包含同一 Pair 的 ProviderBindingProfilePairSetRevision 与 ProviderConformanceCoverageSetRevision 的正式决定，并在 FormalProviderActivationSetRevision 中具有当前有效的 formal 运行资格链。依赖包 Provider 必须追溯其自身决定，不能复用主包决定、ModuleTestAdmissionDecision、CoverageSet 外 Pair 或测试作用域安装。ProductionApprovalDecision 形成前，该集合只能用于就绪验证，不能承载生产流量。 |
| `ProductionReadinessGate` | 对锁定 ProductionReadinessProfile 执行环境级生产就绪验证，并拒绝任何无法同时闭合到 ProviderConformanceCoverageSetRevision、正式 ModuleAdmissionDecision 与 FormalProviderActivationSetRevision 当前有效运行资格链的 Binding/Profile Pair；测试 authority 记录、CoverageSet 外 Pair 或已漂移状态不得 passed。 |
| `ProductionApprovalDecision` | 获授权主体在 ProductionReadinessGate 通过后，对精确 ProductionReadinessProfile 作出的带范围和有效期的不可变生产批准。 |
| `GateSubjectRef` | Veronica Contract Gate 被验证主体的中性、不可变判别联合；全部分支的信封所有者固定为 `authority_domain=veronica_contract`，并绑定 `subject_kind` 与信封 Digest。platform fact 类别必须且只能携带 FactVersionRef，并省略 Commit、路径与 repository 内容 Digest；repository artifact 类别必须且只能直接携带 Commit、仓库相对路径与内容 Digest 标量，并省略 FactVersionRef，不导入 ProjectControl Schema。repository 来源只由 subject_kind 和这些标量表达，不得把 authority_domain 改为 `repository_project_control` 或据此导入 ProjectControl 类型。双填、漏填、kind/domain 与目标类别错配或 Digest 不一致均 fail closed。 |
| `EvidenceInputRef` | Gate 证据输入的中性、不可变类型化引用；绑定 `input_kind`、FactVersionRef 与来源证明，不导入目标对象 Schema。后继 Contract 切片只增加允许的目标解析规则，不能修改本引用结构；未知种类或 Digest 不匹配 fail closed。 |
| `EvidenceInputRefSetRevision` | 对零到多个 EvidenceInputRef 形成的语义无序、不可变集合；按稳定 `(input_kind, FactVersionRef canonical key)` 排序并绑定成员与集合 Digest。 |
| `ContractDependencyMatrix` | 对每个 Contract 切片导出的事实、Schema、引用目标与直接 import edge 形成的不可变矩阵；绑定切片 Revision、稳定排序成员、允许的更早切片集合、检测算法 Revision 与 Digest。任一 edge 指向后继切片、自环未被显式允许或事实具有多个 owner 时验证失败。 |
| `GateDefinitionRevision` | Gate 标准、输入契约、命令和判定规则的不可变版本。 |
| `GateResult` | Gate 对锁定输入的结果；`passed` 表示标准满足，`failed` 表示 Gate 已完成但标准不满足，`blocked` 表示因缺少前置输入、环境或授权而无法完成。 |
| `EvidenceBundle` | 支撑 GateResult 的语义无序、不可变证据集合；具有稳定 Bundle 身份、按 Contract 规范排序的成员身份与 Digest，以及集合 Digest。 |
| `EvidenceManifest` | 绑定 GateDefinitionRevision、EvidenceInputRefSetRevision、GateSubjectRef、精确 EvidenceBundle 身份、成员 Digest 清单、Bundle Digest 和结果 Digest 的清单；typed Profile、Suite、Dataset、Environment 与其他 Gate 输入均通过 EvidenceInputRef 表达并由拥有目标类型的后继 Contract 切片验证解析，CT00 不导入其 Schema。成员按 Contract 稳定键规范排序，不适用字段必须省略。 |

在 `veronica_contract` authority domain 中，Manifest 必须限定为 `ContractManifest`、`ModuleManifest`、`WorkOrderExecutionManifest` 或 `EvidenceManifest`；Repository ProjectControl 的 `ProjectControlEvidenceManifest` 属于独立 authority domain，不进入该平台白名单。

Profile 必须限定为 `ConformanceProfile`（包括其 `RuntimeCoordinationConformanceProfile` 子 Profile）、`ProviderStateMigrationProfileRevision`、`DeploymentProfile`、`TrustProfile`、`IsolationProfile`、`ReliabilityProfile`、`SecurityProfile`、`EvolutionProfile`、`EvaluationProfile` 或 `ProductionReadinessProfile`。Workspace 共享与合并使用 `WorkspaceSharingPolicy` 和 `WorkspaceMergePolicy`，不使用裸 Profile。

所有名称以 `Set` 或 `SetRevision` 结尾的正式类型均为语义无序集合；序列化和 Digest 计算前必须按 Contract 定义的稳定成员键规范排序，单纯重排不构成语义变化。需要顺序或优先级的类型必须使用显式 precedence 与组合规则，不能借用 Set 的序列化位置表达。

任何 passed GateResult 只有同时具有有效 EvidenceBundle 和 EvidenceManifest，才可被下游消费。只要 GateSubjectRef、Gate 输入、typed Profile、Suite、Dataset、Environment、阈值、脚本或结果发生变化，就必须重新执行 Gate 并产生新的 GateResult、EvidenceBundle 和 EvidenceManifest；Repository ProjectControl 的验证或审查证据不能复用或改变 Veronica Contract Gate 证据。

GateResult 的 `blocked` 与计划状态 `blocked` 不是同一事实：前者只说明一次 Gate 无法完成，后者说明实施切片命中停止条件。

Repository ProjectControl 使用以下独立术语，全部固定 `authority_domain=repository_project_control`，且不获得 CT00-CT03 fact owner：

| 术语 | 最低语义 |
|---|---|
| `RepositoryArtifactRef` | ProjectControl 对精确 Commit、仓库相对路径、内容 Digest、Artifact kind 与可选父 Revision 的只读引用；不能由路径别名或工作树内容替代已绑定 Commit。 |
| `ProjectControlSliceAcceptanceGate` | 验证一个已索引仓库切片的范围、权威输入、交付物、验证结果、停止条件和剩余风险；只关闭该切片，不形成平台成熟度。 |
| `ProjectControlArchitectureAcceptanceGate` | 聚合 BP00-BP05 ProjectControl 关闭结果，验证 Blueprint 候选的事实所有权、边界、决策和 Contract 输入是否完整；其 passed 结果只允许规划 CT00，不是 Veronica Contract GateResult。 |
| `ProjectControlGateDefinitionRevision` | ProjectControl Gate 标准、RepositoryArtifactRef 输入、验证命令和判定规则的不可变版本。 |
| `ProjectControlGateResult` | ProjectControl Gate 对锁定 Repository Artifact 的 `passed`、`failed` 或 `blocked` 结果；不得转换为无前缀 GateResult。 |
| `ProjectControlEvidenceSubjectRevision` | 被 ProjectControlGateResult 验证的 Git-anchored BootstrapRevision、DeliveryRevision 或其他列明 Repository Artifact 主体。 |
| `ProjectControlEvidenceBundle` | 支撑 ProjectControlGateResult 的语义无序、不可变 Repository Artifact 证据集合；成员按 ProjectControl 规范稳定排序并绑定 Digest。 |
| `ProjectControlEvidenceManifest` | 绑定 ProjectControlGateDefinitionRevision、ProjectControlEvidenceSubjectRevision、全部 RepositoryArtifactRef 输入、精确 ProjectControlEvidenceBundle、成员/集合 Digest 和 ProjectControlGateResult Digest 的不可变清单。 |
| `ProjectControlGateBindingSetRevision` | 对切片全部 required ProjectControl Gate 的 Definition、Result、Manifest 与 Bundle 绑定形成的语义无序、不可变集合；每个 required Gate 恰好一个 passed 成员，遗漏、重复、额外或跨域成员 fail closed，单 Gate 切片也形成单成员集合。 |
| `ProjectControlValidationEvidence` | 确定性本地校验器对 staged snapshot 或精确 Git Commit 产生的机械验证证据；绑定主体、校验器 Digest、稳定文件 Manifest、命令、时间、退出码和输出 Digest。它不能判断架构合理性、授予消费资格或替代仓库所有者授权。 |
| `ProjectControlIndependentReviewEvidence` | 独立只读审查者对精确 BootstrapRevision 或 DeliveryRevision 形成的验收证据；绑定计划 ID、主体 Commit、审查范围、输入与路径 Digest、发现、时间和结论。存在未关闭阻塞发现时不能形成可消费的 ReadinessRevision 或 AcceptanceRevision。 |
| `ProjectControlOwnerAuthorization` | 仓库所有者对精确计划、上游 Revision、交付范围和后继消费资格作出的显式授权记录；绑定主体、范围、来源和时间。它是 Repository ProjectControl Authority 记录，不是 Veronica 平台授权、ApprovalDecision 或生产批准。 |

以下 Git-anchored Repository Revision 同样属于 ProjectControl authority domain，不是 Veronica Contract 平台事实：

| 术语 | 最低语义 |
|---|---|
| `ReadinessRevision` | 包含已补齐计划、全部权威输入、上游 BootstrapRevision 或 AcceptanceRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization 和 `ready` 状态的干净 Revision。它终止启动或上游消费确认链，由所在 Git Commit 锚定且不记录自身 Commit SHA。 |
| `DispatchRevision` | 派发时包含计划、全部权威输入、派发主体、范围和时间的干净 Revision；由所在 Git Commit 锚定，不记录或引用自身 Commit SHA。 |
| `BootstrapRevision` | 首个 ReadinessRevision 前建立仓库根文档、计划和治理规则的干净 candidate Revision；root commit 或绑定前一 candidate 与阻塞发现的 `bootstrap_correction` Commit 都可形成 candidate。更早 candidate 保留为不可消费历史，只有被首个 ReadinessRevision 精确绑定的最新 candidate 成为启动基线。任何 candidate 都不记录自身 Commit SHA。 |
| `BlueprintRevision` | Blueprint 权威文档的不可变版本。 |
| `DeliveryRevision` | 实现或文档交付物冻结后的 Revision。 |
| `FailureSubjectRevision` | `delivery_write` 命中停止条件时，在原 delivery 白名单内冻结部分结果的不可变审查主体；不表示交付完成，不能作为 passed ProjectControlGateResult、AcceptanceRevision 或下游输入。 |
| `RollbackRevision` | `rollback_write` 在任务已由 CorrectionRevision 标记为 blocked 后，按原 delivery 白名单反转该切片精确变更形成的不可变 Revision；不删除 FailureSubjectRevision、DeliveryRevision 或 AcceptanceRevision 历史。 |
| `AcceptanceRevision` | `control_closeout` 在 DeliveryRevision 经过机械验证和独立只读审查后，写入完整 ProjectControlGateBindingSetRevision、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、风险和 `accepted` 状态的 Revision；不得用单个 Gate 结果代替计划要求的完整集合。它终止普通切片治理链并可被下游消费，由所在 Git Commit 锚定且不记录自身 Commit SHA。 |
| `CorrectionRevision` | `exception_control` 在输入失效、停止条件、恢复、替代、提交后机械验证失败或已记录审查证据失效后形成的不可变更正记录；它引用被纠正 Revision、原因、诊断证据、恢复条件和新状态，不改写既有 Revision。 |

首个 ReadinessRevision 形成前，`bootstrap_correction` 只能由 PC00 在独立审查阻塞后执行，并只能修改 PC00 白名单内的治理文件；它绑定前一 BootstrapRevision candidate、全部阻塞发现和修正范围后形成新的 candidate，不创建常规任务状态或平台事实。`readiness_control` 只能补齐当前计划的上游 BootstrapRevision 或 AcceptanceRevision、Digest、ProjectControlValidationEvidence、ProjectControlIndependentReviewEvidence、ProjectControlOwnerAuthorization、`ready` 状态，以及 `plans/README.md` 和计划明确列明的 `STATUS.md` 字段，提交后形成 ReadinessRevision。其直接父提交必须是从所绑定上游沿允许的 CorrectionRevision 或 bootstrap correction 链得到的最新干净控制 Revision；所绑定上游必须是该父提交的祖先，不要求在发生更正后改写历史。ReadinessRevision 经 `dispatch_control` 仅更新当前计划、`plans/README.md` 的派发状态和计划明确列明的 `STATUS.md` 当前状态字段后形成 DispatchRevision；DispatchRevision 由其所在 Commit 锚定，不能记录自身 SHA，并且必须是 DeliveryRevision 或 FailureSubjectRevision 的祖先。DeliveryRevision 形成后先执行机械验证和独立只读审查；只有全部 required ProjectControl Gate passed、Evidence 完整、审查无阻塞发现且仓库所有者明确授权，`control_closeout` 才能形成 AcceptanceRevision。AcceptanceRevision 必须是 DeliveryRevision 的后继，二者之间只能修改 `control_closeout` 白名单，并在提交时包含 `accepted` 状态；它形成后即可被下游消费，不要求后继 consumption decision、Ledger 或递归审计。FailureSubjectRevision 形成后只能进入 `exception_control` 并由 CorrectionRevision 标记为 `blocked`，不能进入 `control_closeout` 或直接成为新 ReadinessRevision 的输入。任何 Revision 都不能写入自身 Commit ID。

计划状态 `accepted` 表示 AcceptanceRevision 已关闭该切片并允许下游消费，但不代表 Blueprint 冻结、Contract 通过、平台成熟或生产批准。正常执行阶段依次为 `readiness_control`、`dispatch_control`、`delivery_write` 和 `control_closeout`；`exception_control` 只处理失效、阻塞、恢复、替代和证据更正，`rollback_write` 只处理已记录异常的可恢复反转，两者都不属于正常交付路径。

`ModuleAdmissionDecision` 只能消费 ModuleAdmissionGate 的 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest，并绑定精确 ModulePackageRevision、ContractRevision、ProviderConformanceCoverageSetRevision、Gate 验证的同一 ProviderBindingProfilePairSetRevision、兼容范围、DeploymentProfile 约束和准入条件，不绑定某个精确 DeploymentProfile，也不覆盖 PairSet 或 CoverageSet 外 Pair。ProductionReadinessProfile 必须验证 ModuleAdmissionDecisionSet 的全部约束均被其精确 DeploymentProfile 满足。`KernelFreezeDecision` 绑定 KernelFreezeGate 的 passed GateResult、有效 EvidenceBundle、EvidenceManifest 和一个 KernelBaselineRevision，使该基线正式冻结并激活其中列明的 PublicExtensionPort；GateResult 和 ExtensionPortQualificationDecision 本身都不产生兼容承诺。`ProductionApprovalDecision` 只能在 ProductionReadinessGate 产生 passed GateResult、有效 EvidenceBundle 和 EvidenceManifest 后，由获授权主体对指定 ProductionReadinessProfile 作出，并记录有效期。ExtensionPortQualificationDecision、ModuleAdmissionDecision、KernelFreezeDecision 与 ProductionApprovalDecision 不能互相推导。

## 见证与成熟度

- `DeterministicReferenceImplementation`：确定、低成本、可重复的基准实现；
- `StructuralIndependenceProbe`：证明公共 Contract 和 Harness 不依赖实现私有对象的结构探针；
- `IndependentRealThinImplementation`：以最小真实能力暴露实现差异的独立实现；
- `WitnessScenarioRevision`：锁定入口、步骤、事实链、故障、预期结果、环境与 Digest 的不可变端到端见证场景；
- `WitnessImplementation`：参与场景的具体实现角色，不是平台事实类型；
- Witness 运行证据必须进入 `EvidenceBundle` 与 `EvidenceManifest`，不另建 `WitnessEvidence` 事实。

DeterministicReferenceImplementation、StructuralIndependenceProbe、IndependentRealThinImplementation 与 WitnessImplementation 都是见证角色或实现分类，不获得独立 CT fact owner，只有 WitnessScenarioRevision 是稳定事实。三类 Witness 角色不能互相计数：StructuralIndependenceProbe 是 Schema、Contract 与 Harness 结构检查，不是 WitnessImplementation。IndependentRealThinImplementation 可以共享公共 Contract、Harness 和标准协议 SDK，但不得共享 CapabilityPort Adapter、Provider 私有状态模型或同一后端控制路径；仅更换配置、模型名或 Endpoint 不构成独立实现。环境不可用时，PublicExtensionPortCandidate 必须保持 KernelInternalPort 或转为 ExperimentalExtensionPort；Mock、Replay 或设计说明不能替代两个 IndependentRealThinImplementation。

统一成熟度顺序为：Blueprint Candidate、Contract Artifact Gate、Application Dependency Lock Gate、Application Baseline Gate、Platform Integration Gate、Extension Freeze Gate、Reliability Gate、Security Gate、Compatibility Evolution Gate、Evaluation Gate、Kernel Freeze、Module Admission、Deployment Profile Qualification、Production Readiness Gate、Production Approval。每一级只声明自身结论。
