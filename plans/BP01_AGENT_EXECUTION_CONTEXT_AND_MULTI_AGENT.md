# BP01 Agent 执行、Context、Workspace 与多 Agent

## 状态

`planned`。等待 BP00 `accepted` 及其 accepted BlueprintRevision/适用 ADR identities 与 canonical Digests。

## 目标

定义可审计、可恢复且框架中立的 Agent 执行语义，使单 Agent 与 role=root/child AgentRun 共享同一平台事实模型，并把 modality-neutral multimodal AI execution 作为长期平台目标纳入内容与执行边界决策。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted BP00 BlueprintRevision、适用 ADR Decision Revisions，以及 BP00 固定的事实信封、CapabilityScopeRef、权威/事务矩阵和 Kernel admission 结果。
- 任一上游 identity/Digest 缺失、冲突或漂移时保持 `planned` 或停止。

## Scope

- 定义 WorkOrder、WorkflowRun、AgentRun、CapabilityInvocation、InvocationAttempt 与 WorkOrderExecutionManifest。三类执行主体的唯一状态链为 ExecutionStatusTransitionRequest/Decision -> ExecutionStatusRevision；初始化使用 planned identity/expected-absent，后继使用 expected-current。只有 `applied` 执行 state-update compare-and-write CAS 并产生新状态/current slot，`denied` 不写状态。
- 通过通用 ADR 与并发 Fixture 分开决定：A 成功/应用路径的 state-update；B denied 是否执行不写状态的 compare-only expected-current；C denied 是否进入及如何排序 Decision audit sequence。B/C 不合并，Decision audit sequence 不默认等于 State Revision/generation sequence。
- 定义活跃 WorkOrder 澄清/追加输入：请求回复关联、来源/权限、接受拒绝、幂等冲突、并发排序、Context/Plan 可见水位、恢复条件、终态处理和 WorkOrderContinuationRef 后继边界；不得原地扩大 Grant、预算、数据或副作用范围。
- 定义 root/child AgentRun、Spawn/Handoff Request/Decision、PlatformEvent 谱系、结果回传和排他责任。SpawnRequest 不引用未来 Grant；成功 SpawnDecision 原子产生 child、收缩 Grant 与初始状态。Handoff 的 child/successor 模式只允许 source 的直接 child，拒绝 self、ancestor、sibling、无关后代和跨分支目标。
- 定义 WorkOrderCapabilityGrant -> AgentRunCapabilityGrant 收缩，以及 BudgetEnvelopeRevision、BudgetLedgerSourceRef、追加式 BudgetLedgerEntry 的树预算预留、消耗、归还、调整、超限、并发/深度、幂等和释放因果矩阵。
- 定义 AgentRunSubtreeControlCommand、精确状态操作与 reduction-only 取消意图。两类请求均绑定 ControlAuthority、最终授权、同 Tenant/WorkOrder 谱系和幂等；精确操作遇状态漂移拒绝/重授权，取消只能单调收缩，并与 WorkOrderControlCommand、SystemSafetyInterventionDecision 形成唯一优先级。
- 对 conversation context、WorkOrder execution context、Agent scratch/working memory、Principal long-term memory、Tenant-shared memory 等候选分类形成 ADR 与矩阵，逐项决定事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费、cross-session reuse 语义，以及 Kernel ContextSource、Capability、Experimental、Post-freeze 或 removed 等结果；不预判 Long-term Memory 必然进入或退出 Kernel。BP01 单向向 BP03 提供已决定的数据对象、访问动作与复用语义，并消费 BP03 的数据分类、consent、retention/deletion、deletion proof、cross-scope isolation、retrieval authorization、导出和审计谓词；这些数据治理决定不由 BP01 重复拥有。
- 形成 Conversation ownership/participation/visibility matrix，但不预造 ConversationScopeRef 或最终字段：至少决定创建者/owner、participants、visibility policy、ConversationMessage author/actor，以及 read、append、branch、share、revoke 权限；决定 ConversationHistoryRevision 进入 ExecutionContextRevision 的授权、同 Tenant 跨 Principal 的允许与拒绝、分享与追加的幂等/并发边界，以及撤销后既有 History/Context/Checkpoint 的后继消费边界。Tenant lineage 只证明租户归属，不自动授予同 Tenant 全部 Principal 读取、追加、分支或分享资格；BusinessApplication 不能成为唯一兜底授权层。BP01 保持 Conversation 与 execution/context 语义 owner，并向 BP03 提供已决定的对象、动作和撤销边界以消费安全/数据谓词。
- 决定 ConversationMessage 到 ConversationHistoryRevision、ExecutionContextRevision、ModelInvocationSnapshot 的规范多模态内容语义，至少覆盖内容顺序、来源、Digest、Media Type/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用、lineage，并使每次派发能够追溯实际消费的不可变内容 source cut。不得预造 `ConversationMessage.parts`、`ContentPart[]`、`MessageContentRevision` 或最终字段；BP01 必须通过 authority、immutability、reference 与 Kernel Admission 的 ADR/矩阵，决定候选内容概念属于 Kernel Core、Platform Governance、Post-freeze 或 removed/deferred。未来能力中立性是一项架构属性，不能据此把任一具体未来模态自动提升为 Kernel v1 义务。
- 明确 representation（encoding、container、reference form）与 content semantics/modality 相互分离；相同 representation 不证明相同 content semantics/modality，Media Type 或 modality 也不单独决定执行能力。对 derived/transformed content，BP01 消费并保留 transformation owner 形成的 source/output lineage，但不拥有 transformation operation 或 lifecycle。opaque content 可以按 BP03 显式 policy 保留受治理的字节、引用、Digest 与最小元数据，但这种保留不自动授予 parse、render、execute、model-consume 或其他解释能力。
- 定义 instruction/context source semantics、来源 provenance、信任分类引用和 precedence/conflict 边界。Prompt、Conversation/History、Memory、检索内容、Tool/Provider 输出、模型输出、Skill/Artifact 和外部内容均不能仅因进入 Context 或由模型生成就取得控制权威；模型生成的 action intent 不是 OperationAuthorizationDecision，任何 Tool/Capability 副作用在派发时仍必须消费当前有效的最终授权，并重新验证所有适用的 Grant、Policy、Credential、scope、Budget/Capacity 约束，冲突或未知来源 fail closed。BP01 拥有 instruction/context 的来源与优先级语义，BP03 拥有 indirect prompt injection、confused-deputy 与不可信内容安全谓词及攻击 Fixture。
- 定义 ExecutionContextSourceRef/Revision、ConversationHistoryRevision、Prompt、AgentStep、可选 AgentExecutionPlanRevision、Plan Transition/Binding 与 RecoveryCheckpoint 的平台/Runtime 权威边界。initialize/replan 分别使用 expected-absent/current generation；重规划不得扩权或覆盖计划历史。
- 定义 ModelInvocationSnapshot 或 ModelInputAttestation 与 ModelInvocationOutputSnapshot。输出 Snapshot 绑定精确 Attempt、响应/流 Digest、由上述 ADR 保留的内容或 ArtifactRevision 引用和 complete/partial；succeeded 只引用 complete，failed/cancelled 仅在观察到部分输出时引用 partial，unknown 或无输出不伪造结果。BP02 拥有 operation completion 及 partial/final capability semantics；BP01 消费该决定，并拥有 Context 是否以及在何种授权、policy 和 source-cut 条件下可消费 complete 或 partial immutable output 的 execution/context 责任，不把“已观察到”推导为“可消费”。
- 定义 Workspace source cut、只读共享、WorkspaceFork、Merge Request/Decision/Policy 与冲突。只有 `merged` 写入 expected-current 后继 Revision；跨 ClientApplication/Tenant 永远拒绝，跨 Workspace 需要 Policy 明示。BP01 只产生 ArtifactRevision 来源和 ArtifactPromotionRequest，不定义 Artifact 核心状态机。
- 作为 RecoveryCheckpoint/RecoveryResume 谱系约束 owner，绑定执行主体状态、Context/History、Plan/Step 水位、副作用水位、Workspace head、ProviderBindingRevision、ProviderCheckpointRef、原始状态来源 Lease/Fencing 与恢复后新 Lease/Fencing。非会话/无计划字段明确省略。
- BP01 与 BP04 的 ADR/故障 Fixture 决定恢复成功路径 producer、A 的比较方式，以及 RecoveryResumeDecision、ExecutionStatusTransitionDecision、resume_anchor Checkpoint、ProviderStateMigrationResult 的原子或跨事务关系；同一 Checkpoint 只能有一个成功后继并覆盖继续前再次崩溃。BP01 只消费 BP04 的唯一最新、已对账且 succeeded MigrationResult，不复制迁移生命周期。
- 明确 authority/responsibility topology 与 collaboration/dependency topology 不可混用。v1 AgentRun 树继续唯一承载 Grant、Budget、cancel、排他责任和结果归属；是否需要额外协作图必须由 ADR 与 consumer/use-case evidence 决定，可 defer 或 remove，且不要求 v1 实现。协作或依赖边不得隐式授予 authority、控制、预算、Workspace 写入或结果所有权。

## Non-goals

- 不选择 Runtime 框架、Prompt 模板、Agent Loop、长期 Memory 实现、模型厂商 Schema、Module 安装、Sandbox 后端或互操作协议；不预判任一 Memory 候选的 Kernel 归属，也不要求实现协作图。
- 不锁定 ConversationMessage 或多模态内容的最终字段/类型，不以 text-only Schema 作为默认基线，也不因平台保持模态中立而承诺任一具体模态进入 Kernel v1。
- 不把 representation、Media Type 或 opaque retention 等同于 content semantics、解释能力或 Context 可消费性，不定义 BP02 的 transformation operation/lifecycle/completion semantics 或 BP03 的 transformation authorization/data-safety 谓词。
- 不预造 ConversationScopeRef、Conversation 最终字段或最终共享产品模型，不定义 BP03 拥有的 Conversation/History authorization、privacy、retention/deletion、audit、sharing/revocation、indirect prompt injection 或 confused-deputy 安全谓词。
- 不定义 BP02 的 Artifact/Provider/Module 核心生命周期、BP03 的安全谓词或 BP04 的状态迁移可靠性生命周期。
- 不创建 Contract、Application 或 Module 实现。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Blueprint：`spec/blueprint/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

- 三类执行状态的 expected-absent/current、A/B/C、重复、并发拒绝/成功、Runtime observation 与唯一后继 Fixture 完整；Runtime 私有 Graph/Thread/Session 不进入平台事实。
- 活跃输入、Spawn/Handoff、树 Grant/Budget、控制优先级和 reduction-only 取消均有授权、谱系、幂等、并发和负向 Fixture。
- Context/History/Plan/Step、Workspace merge、ExecutionOriginRef/ResultRef 和 Model input/output Snapshot 全部绑定同一 ClientApplication/Tenant 与执行 source cut；跨谱系、过期 generation、绕过 Snapshot 和无记录共享写入被拒绝。
- Conversation ownership/participation/visibility matrix 覆盖创建者/owner、participants、visibility policy、Message author/actor、read/append/branch/share/revoke、History 进入 ExecutionContext 的授权、同 Tenant 跨 Principal 分享与拒绝、幂等/并发及撤销后消费；正负 Fixture 证明 Tenant lineage 不等于 Principal 授权，且 BusinessApplication 不是唯一授权检查层。
- 多模态消息/History/Context 正负 Fixture 覆盖有序混合内容、representation 与 content semantics/modality 分离、来源与 Digest、Media Type/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用、transformation lineage、不可变 source cut、opaque retention 不授予解释能力、篡改与跨谱系拒绝，并证明 ConversationMessage -> ConversationHistoryRevision -> ExecutionContextRevision -> ModelInvocationSnapshot 链不存在 text-only Schema 假设；complete/partial immutable output 分别覆盖可消费、拒绝和 policy/authorization 漂移，且验证同时记录内容概念的 Kernel Admission 分类及 accepted 上游依据。
- Memory 分类矩阵逐项覆盖事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费与 cross-session reuse 语义，并给出 Kernel ContextSource/Capability/Experimental/Post-freeze/removed 结果；consent、retention/deletion、deletion proof、cross-scope isolation、retrieval authorization、导出和审计逐项引用 BP03 谓词，不形成双 owner。
- Instruction provenance/precedence Fixture 覆盖可信控制输入与不可信 Prompt、Conversation/History、Memory、检索内容、Tool/Provider/模型输出、Skill/Artifact 和外部内容的混合、嵌套与冲突；正负路径证明内容不能自我提升为控制指令，模型生成 action intent 不能替代最终授权，且每个有副作用的 Tool/Capability 派发都会按当前 source cut 重新验证适用 Grant、Policy、Credential、scope、Budget/Capacity。
- authority/responsibility topology Fixture 证明只有 AgentRun 树承载 Grant/Budget/cancel/responsibility；协作图 ADR 记录 consumer evidence 与 implement/defer/remove 结果，并证明任何协作/依赖边不能扩权。
- Recovery evidence 记录 Checkpoint 条件字段矩阵、ProviderCheckpointRef 来源、旧/新 Lease/Fencing、副作用水位、迁移消费、producer/事务 ADR 与再次崩溃 Fixture；未决副作用只能对账，不能重发。
- 记录 accepted 累计 BlueprintRevision、适用 ADR identities/Digests、状态/控制/Workspace/Recovery 矩阵、验证结果、偏差、风险和独立架构审查。

## 停止条件

- BP00 未 accepted、绑定漂移或后继必须修改 BP00 事实信封才能成立。
- 执行状态、AgentRun 树、Context、Workspace、Checkpoint、结果或副作用水位存在双重权威。
- A/B/C 无法分离，denied 必须写状态，Runtime/命令/Spawn/Handoff 能绕过 TransitionDecision，或同一 expected state/checkpoint 可形成多个成功后继。
- 活跃输入可扩权；Workspace/Conversation/Result/Recovery 可跨谱系；控制/取消无法保持收缩；预算释放可跨 WorkOrder 或超过原贡献。
- Conversation 的 ownership、participation、visibility、Message author/actor、read/append/branch/share/revoke 或 History-to-ExecutionContext 授权无法形成唯一责任，Tenant lineage 被当作同 Tenant 全部 Principal 的默认授权，或撤销后消费只能由 BusinessApplication 入口过滤。
- 多模态内容的顺序、来源、Digest、representation 与 content semantics/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用或 lineage 无法形成唯一语义，必须依赖 text-only Schema，representation/opaque retention 被当作解释能力，transformation lineage 无法保留，complete/partial output 的 Context 消费责任无法唯一归属，或必须在 authority/immutability/reference/Kernel Admission 决定前预造最终字段或规范类型。
- 任一 Memory 候选缺少事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费或 cross-session reuse 语义，BP01 复制拥有 BP03 的 consent/retention/deletion/retrieval authorization，或必须由 BP03 反向定义 execution/context 语义。
- instruction/context 来源或 precedence 无法形成唯一语义，不可信内容或模型生成 action intent 可取得控制权威、扩大 Grant/Policy/Credential/Capability，或有副作用派发可绕过当前最终授权与 source-cut 重验。
- collaboration/dependency edge 必须承载 Grant、Budget、cancel、排他责任或结果归属，或无法与 authority/responsibility tree 明确分离。
- Recovery producer/事务边界无法由 BP01/BP04 ADR 与 Fixture 决定，来源/Lease/Fencing/scope/Binding 可错配，或未决副作用只能重新派发。
- 必须修改 BP02-BP05、创建实现或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不修改 accepted BP00 或重写历史。

## 剩余风险

- 部分框架可能无法导出足够的 ModelInvocationSnapshot、ModelInputAttestation 或 ProviderCheckpointRef。
- Long-term Memory 可能进入 Kernel、保持实验性、推迟或删除；分类前的产品预期、检索质量和存储便利不能替代 authority、consent、retention/deletion 与授权证据。
- 可选协作图可能缺少足够 consumer evidence 而被 defer/remove；Workspace merge 仍需 Contract Fixture 和真实文件后端验证。
- Recovery 与 Provider migration 的跨 BP 事务边界仍待 ADR 和故障注入证明。
- 同 Tenant 协作价值可能与 Principal privacy 冲突；分享/追加并发、撤销竞态及已经物化的 ExecutionContext/RecoveryCheckpoint 与后继消费之间的边界仍待 ADR 和 Fixture 决定。
- 多模态内容的大小、流式边界、Provider 表达差异、Blob 生命周期与细粒度授权可能迫使部分候选保持 Platform Governance、Post-freeze 或 removed/deferred，而不是进入 Kernel Core。
- transformation lineage 跨 Provider/representation 后可能不完整；即使 immutable output 已保留，Context 对 partial output 的安全消费仍可能因上游 completion、authorization 或 freshness 不足而被拒绝。
- Instruction provenance 与 precedence 只能降低混淆风险，不能单独证明模型会忽略恶意内容；仍需 BP03 threat model、负向攻击 Fixture、运行时最小权限和逐操作授权共同闭合。
