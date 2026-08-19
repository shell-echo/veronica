# BP01 Agent 执行、Context、Workspace 与多 Agent

## 状态

`blocked`。当前 selected accepted upstream 是 `veronica-blueprint-kernel-v1-revision-0007`；E1 readiness reconciliation candidate 的独立 review 与环境恢复复核均为 0 blocker / 0 major / 0 minor，E2 已完成 blocked -> ready ProjectControl sync，仓库所有者随后已明确 dispatch。此前 pre-writer B0 发现 r4 的 `base_plus_delta` resolution 缺少 recursive successor semantics；BP00R3 已以 r7 standalone snapshot 闭合该问题。新的 BP00-owned stop condition 是：r7 的 package path、four-member canonical list、metadata 与 canonicalization 只绑定 r7 本身，未定义 future successor 如何发行不同的 package/member topology。BP01 不得自行推断该 authority。该状态不撤销 E1/E2 或 dispatch 的历史事实，但此前 execution baseline 不再授予继续 writer 权限。BP01 canonical content 和 implementation 从未开始，没有 bytes 需要 rollback。只有 BP00R4 accepted、后续 BP01 reconciliation 闭合并取得新的 owner dispatch 后才可恢复。本次未形成新 BlueprintRevision、ADR、Contract、Gate/Evidence 或成熟度。

## 目标

定义可审计、可恢复且框架中立的 Agent 执行语义，使单 Agent 与 role=root/child AgentRun 共享同一平台事实模型，并把 modality-neutral multimodal AI execution 作为长期平台目标纳入内容与执行边界决策。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 [Blueprint 子目录规则](../spec/blueprint/AGENTS.md)。
- accepted BP00 canonical 包：[Blueprint 入口](../spec/blueprint/README.md)、[架构基线](../spec/blueprint/00_ARCHITECTURE_BASELINE.md)、[稳定 Kernel 与事实所有权](../spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)、[ADR Decision Revisions](../spec/blueprint/DECISIONS.md) 与 [AcceptanceRecord](../spec/blueprint/ACCEPTANCE_RECORD)；accepted BP00R3 的 r7 [snapshot README](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/README.md)、[Decision Revisions](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/DECISIONS.md)、revision-scoped [AcceptanceRecord](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/ACCEPTANCE_RECORD) 与非权威 [verifier](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0007/verify_revision.py) 作为当前 selected input。

| 上游语义输入 | 精确 identity | 精确 Digest |
|---|---|---|
| BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0007` | `sha256:b9ced7debc0b6e9350e0215f0f54827405d8a84a3bbc7314d1452b363c814fd2` |
| AcceptanceRecord / trusted record | `9f02210e-3a17-45ce-a542-21fc30eed1f5` | `sha256:308e823b9066ffbb0fb3bd21d2973113ce32cc3fa9a7145e47586021565499a9` |

AcceptanceRecord 的 authority identity 是 `veronica-repository-owner`。同包 Blueprint、ADR 与 AcceptanceRecord 值只证明完整性和内部绑定；accepted consumption 必须额外匹配仓库所有者提供的 package-external trusted authority identity、record identity 与 expected record Digest tuple，不得把 integrity 当作 authenticity。当前 tuple 精确为 `veronica-repository-owner` / `9f02210e-3a17-45ce-a542-21fc30eed1f5` / `sha256:308e823b9066ffbb0fb3bd21d2973113ce32cc3fa9a7145e47586021565499a9`。r7 的 complete ordered effective ADR binding 为 `ADR-BP00-001-R2` 至 `ADR-BP00-006-R2`，随后为 `ADR-BP00-007-R2`；其完整 identity/Digest sequence 只由 selected package、AcceptanceRecord 与 trusted tuple 验证，不在 ProjectControl 复制。任一输入缺失、冲突、重排、无法验证或漂移时，当前 readiness 前提失效，BP01 不得进入 `in_progress`，并停止受影响的后继写入。

### 当前 selection、BP00R4 blocker 与 future reconciliation

- 当前只选择 accepted `veronica-blueprint-kernel-v1-revision-0007`。r7 是 complete standalone snapshot，没有 base revision、recursive dependency closure、inherited member 或 inherited ADR input；revision-0002 至 revision-0006 均不是 BP01 当前 effective/base input。`ADR-BP00-006-R1` 与 `ADR-BP00-007-R1` 均不进入当前 effective ADR set。
- r7 的 `veronica-blueprint-snapshot-metadata-v1` 与 `veronica-blueprint-snapshot-c14n-v1` 为 r7 自身固定其 package path、four-member canonical list 与 physical resolution。它们不授权 BP01 建立 future successor revision identity、package path、canonical-member set、metadata version、canonicalization identity、verifier mapping 或 future ADR Decision Revision identity。
- BP00R4 必须先以 BP00-owned architecture authority 定义 successor standalone snapshot 的 issuance and verification semantics。BP01 不得在 reconciliation 中把 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md` 或任何其他新 member/path 当作已授权 canonical boundary，也不得预定 revision number、ADR identity、metadata 或 canonicalization version。
- BP00R4 accepted 后，BP01 才重新核对 Scope、Non-goals、ownership、validation/evidence、stop conditions、Rollback、deviations/remaining risks，以及 BP01 与 BP02/BP03/BP04/BP05 的责任边界。既有边界保持：WorkflowRun 默认 Adapter-private-or-removed；Conversation/Workspace/Context/Memory 只在 accepted Platform Governance 类别内精化；BP01 不拥有 Accounting Authority 的 ledger 生命周期；Context Engineering 的 selection/order/projection/allocation/pruning/truncation/compaction/offloading/retrieval/invalidation/recovery/quality 与 BP02-BP05 ownership compatible。
- future reconciliation candidate 只记录当时已验证输入与 reconciliation 结果，不把 candidate、历史 readiness 0/0/0、Git Commit、Status、review 或 verifier output 提升为 lifecycle authority；candidate 形成时 BP01 保持 `blocked`，不锁定 execution baseline。只有 independent review 通过后，owner 才可单独同步 `ready`；`ready` 仍不构成 dispatch 或 baseline。

## Scope

- 首先对 `WorkflowRun` 形成 consumer/authority/write/transaction/compatibility 证据 ADR。accepted BP00 将其默认置于 Adapter-private-or-removed；BP01 不得直接把它当作平台执行主体、不得使其与 WorkOrder/AgentRun 共用一条既定状态链。无充分独立 consumer 和 authority 证据时保持 Adapter-private-or-removed；如果证明必须成为稳定平台事实或跨 Kernel Admission 类别移动，立即停止并转交新的 BP00-owned Revision。
- 定义 WorkOrder 与 AgentRun 的执行状态、控制、因果和事务边界，但不预设两者必须共用一个类型或状态机。若保留通用 transition envelope，必须保持每个事实的权威、唯一 writer、验证、兼容和迁移边界；初始成功路径使用 planned identity/expected-absent，后继成功路径使用 expected-current，只有已应用的 state-update compare-and-write CAS 产生新状态/current slot。
- 通过 ADR 与并发 Fixture 分开决定：A 成功/应用路径的 state-update；B denied 是否执行不写状态的 compare-only expected-current；C denied 是否进入及如何排序 Decision audit sequence。B/C 不合并，Decision audit sequence 不默认等于 State Revision/generation sequence，denied 不伪造已应用状态。
- `CapabilityInvocation`/`InvocationAttempt` 的逻辑身份分离只作为 accepted 上游输入。BP01 只定义执行和 Context 如何消费这些界面；BP02 拥有 operation completion/capability lifecycle，BP04 拥有 attempt、派发不确定性与可靠收敛，BP01 不复制其状态机。
- 定义活跃 WorkOrder 澄清/追加输入：请求回复关联、来源/权限、接受拒绝、幂等冲突、并发排序、Context/Plan 可见水位、恢复条件、终态处理和 WorkOrderContinuationRef 后继边界；不得原地扩大 Grant、Accounting Authority-issued 预算/容量引用、数据或副作用范围。
- 定义 root/child AgentRun、Spawn/Handoff Request/Decision、PlatformEvent 谱系、结果回传和排他责任。SpawnRequest 不引用未来 Grant；成功 SpawnDecision 原子产生 child、收缩 Grant 与初始状态。Handoff 的 child/successor 模式只允许 source 的直接 child，拒绝 self、ancestor、sibling、无关后代和跨分支目标。
- 定义 WorkOrderCapabilityGrant -> AgentRunCapabilityGrant 收缩，以及 AgentRun 树如何绑定并消费由 BP03/BP04 选择的 Accounting Authority 产生的不可变预算/容量授权或预留引用。引用必须绑定同一 WorkOrder/AgentRun lineage、Grant 收缩、执行责任与 operation dispatch，且只能继承或缩小已授权边界。子 Agent/操作不得扩大、伪造、跨 WorkOrder 复用这些引用，不得仅凭本地计数推断可用预算/容量；派发必须消费当前有效的上游引用/决定，未知或不可解析状态 fail closed。
- 预算 envelope/字段、ledger source/entry、预留/消耗/归还/调整/释放决定、并发、technical usage、settlement、correction/reversal 与 closure/finalization 生命周期继续由 BP03/BP04 选择的 Accounting Authority 唯一拥有；BP01 不预造其类型名、字段或状态机。BP01 可向 Accounting Authority 提供 AgentRun 树 lineage、执行责任、需求与消费上下文，但不写 ledger 事实。若任一 ledger 事实必须转交 BP01 才能成立，立即停止并请求 BP00-owned 新 Revision。
- 定义 AgentRunSubtreeControlCommand、精确状态操作与 reduction-only 取消意图。两类请求均绑定 ControlAuthority、最终授权、同 Tenant/WorkOrder 谱系和幂等；精确操作遇状态漂移拒绝/重授权，取消只能单调收缩，并与 WorkOrderControlCommand、SystemSafetyInterventionDecision 形成唯一优先级。
- accepted BP00 已将 Conversation、Workspace、Context 和 Memory exact candidate type sets 置于 Platform Governance。BP01 对 conversation context、WorkOrder execution context、Agent scratch/working memory、Principal long-term memory、Tenant-shared memory 等候选形成 ADR 与矩阵，可在该类别内 retain/merge/rename/remove/defer exact types，并决定事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费和 cross-session reuse 语义；不预造最终 Schema、字段或类型名。任何提升为 Kernel Core，或降到 Post-freeze/Adapter-private-or-removed 等跨类别移动，必须停止并请求 BP00-owned 新 Revision。BP01 向 BP03 提供已决定的对象/动作/复用语义，并消费 BP03 的数据分类、consent、retention/deletion、deletion proof、cross-scope isolation、retrieval authorization、导出和审计谓词，不复制数据治理 authority。
- 形成 Conversation ownership/participation/visibility matrix，但不预造 ConversationScopeRef 或最终字段：至少决定创建者/owner、participants、visibility policy、ConversationMessage author/actor，以及 read、append、branch、share、revoke 权限；决定 ConversationHistoryRevision 进入 ExecutionContextRevision 的授权、同 Tenant 跨 Principal 的允许与拒绝、分享与追加的幂等/并发边界，以及撤销后既有 History/Context/Checkpoint 的后继消费边界。Tenant lineage 只证明租户归属，不自动授予同 Tenant 全部 Principal 读取、追加、分支或分享资格；BusinessApplication 不能成为唯一兜底授权层。BP01 保持 Conversation 与 execution/context 语义 owner，并向 BP03 提供已决定的对象、动作和撤销边界以消费安全/数据谓词。
- 决定 ConversationMessage 到 ConversationHistoryRevision、ExecutionContextRevision、ModelInvocationSnapshot 的规范多模态内容语义，至少覆盖内容顺序、来源、Digest、Media Type/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用、lineage，并使每次派发能够追溯实际消费的不可变内容 source cut。不得预造 `ConversationMessage.parts`、`ContentPart[]`、`MessageContentRevision` 或最终字段；BP01 必须通过 authority、immutability 与 reference ADR/矩阵在 accepted Platform Governance 类别内精化候选内容概念。任何跨 Kernel Admission 类别结论都必须停止并请求 BP00-owned 新 Revision；未来能力中立性不能据此把任一具体未来模态自动提升为 Kernel v1 义务。
- 明确 representation（encoding、container、reference form）与 content semantics/modality 相互分离；相同 representation 不证明相同 content semantics/modality，Media Type 或 modality 也不单独决定执行能力。对 derived/transformed content，BP01 消费并保留 transformation owner 形成的 source/output lineage，但不拥有 transformation operation 或 lifecycle。opaque content 可以按 BP03 显式 policy 保留受治理的字节、引用、Digest 与最小元数据，但这种保留不自动授予 parse、render、execute、model-consume 或其他解释能力。
- 定义 instruction/context source semantics、来源 provenance、信任分类引用和 precedence/conflict 边界。Prompt、Conversation/History、Memory、检索内容、Tool/Provider 输出、模型输出、Skill/Artifact 和外部内容均不能仅因进入 Context 或由模型生成就取得控制权威；模型生成的 action intent 不是 OperationAuthorizationDecision，任何 Tool/Capability 副作用在派发时仍必须消费当前有效的最终授权，并重新验证所有适用的 Grant、Policy、Credential、scope 与 Accounting Authority-issued 预算/容量引用/决定，冲突或未知来源 fail closed。BP01 拥有 instruction/context 的来源与优先级语义，BP03 拥有 indirect prompt injection、confused-deputy 与不可信内容安全谓词及攻击 Fixture。
- 定义 Context Engineering 的 selection、ordering/precedence、projection 和 allocation：selection 精确记录本次 active context 消费的不可变 sources；ordering 保留 instruction provenance 并对冲突 fail closed；projection 只把 source 转换为选定 model/Runtime 可消费的表示，representation 不等于 semantics/modality；allocation 拥有 context-window/token/segment 组装配额，并与商业费用及 Accounting Authority-owned Budget/执行 capacity 分离。BP02 提供精确 target offering/window/compatibility 约束，不取代 BP01 的组装与分配 authority。
- 定义 pruning、explicit truncation 与 compaction。禁止静默丢弃；超限或变换失败必须显式拒绝、按已授权策略降级、请求 BP02 换目标，或缩小任务。必须区分 lossless compaction、lossy compaction、selection、truncation 和 format projection；派生结果不覆盖原始 source，记录覆盖范围、遗漏、不确定性、完整 lineage、压缩深度和依据，不得扩大权限、信任或 instruction precedence。
- 定义 offloading/retrieval、invalidation、派生结果 recovery 与 quality validation。移出 active context 的内容保留可授权的 Artifact/Blob/source 引用与可恢复定位，多模态内容不得被强制降维为文本。来源撤销/删除、Authorization/Policy/Grant 变化、数据分类变化或 target/model/window 变化时重新判断可消费性，派生结果不能恢复已撤销的可见性。恢复默认复用已锁定且仍有效的派生结果；若授权重算，创建新派生结果并记录原因/差异，不无记录重生，不形成不可追溯的 summary-of-summary。quality 验收/Fixture 覆盖内容保真、关键约束保留、遗漏/不确定性、任务适用性和失败门槛，但不是 BP05 产品 Evaluation。
- 定义 dynamic routing 消费接口：BP02 独立拥有 selection/reselection/fallback 和精确 target 约束，BP01 只消费该结果并组装 Context。target/model/window 改变可以要求新 projection/compaction 结果，但不得无记录改变原 source cut。
- 定义 ExecutionContext source/revision、Conversation history、Prompt、可选 plan/step 与 Recovery checkpoint 的平台/Runtime 权威边界，不预造最终 Schema/字段/类型名。initialize/replan 的成功路径分别验证 expected-absent/current generation，重规划不得扩权或覆盖计划历史。
- 定义 ModelInvocationSnapshot 或 ModelInputAttestation 与 ModelInvocationOutputSnapshot。输出 Snapshot 绑定精确 Attempt、响应/流 Digest、由上述 ADR 保留的内容或 ArtifactRevision 引用和 complete/partial；succeeded 只引用 complete，failed/cancelled 仅在观察到部分输出时引用 partial，unknown 或无输出不伪造结果。BP02 拥有 operation completion 及 partial/final capability semantics；BP01 消费该决定，并拥有 Context 是否以及在何种授权、policy 和 source-cut 条件下可消费 complete 或 partial immutable output 的 execution/context 责任，不把“已观察到”推导为“可消费”。
- 定义 Workspace source cut、只读共享、WorkspaceFork、Merge Request/Decision/Policy 与冲突。只有 `merged` 写入 expected-current 后继 Revision；跨 ClientApplication/Tenant 永远拒绝，跨 Workspace 需要 Policy 明示。BP01 只产生 ArtifactRevision 来源和 ArtifactPromotionRequest，不定义 Artifact 核心状态机。
- 作为 RecoveryCheckpoint/RecoveryResume 谱系约束 owner，绑定执行主体状态、Context/History、Plan/Step 水位、副作用水位、Workspace head、ProviderBindingRevision、ProviderCheckpointRef、原始状态来源 Lease/Fencing 与恢复后新 Lease/Fencing。非会话/无计划字段明确省略。
- BP01 与 BP04 的 ADR/故障 Fixture 决定恢复成功路径 producer、A 的比较方式，以及 RecoveryResumeDecision、ExecutionStatusTransitionDecision、resume_anchor Checkpoint、ProviderStateMigrationResult 的原子或跨事务关系；同一 Checkpoint 只能有一个成功后继并覆盖继续前再次崩溃。BP01 只消费 BP04 的唯一最新、已对账且 succeeded MigrationResult，不复制迁移生命周期。
- 明确 Runtime/Sandbox portability 接口：平台执行、Context、Workspace、Recovery、结果和 source-cut 事实不得使用 RuntimeSession、private workflow history、opaque summary、Sandbox handle 等私有对象作为 authority。BP01 定义可导出/验证的语义与受保护引用边界；BP04 拥有迁移/恢复可靠收敛，BP05 拥有后继 portability Witness，空 PublicExtensionPort target 集合不取消该义务。
- 明确 client observation/reconnect 分工。BP01 拥有客户端可观察的执行语义、授权边界、snapshot/event source 关系以及终态/当前状态含义；client cursor 或 transport receipt 不得成为状态 authority。BP04 拥有 delivery、ordering、gap/replay、cursor、disconnect/reconnect 与 reconciliation 可靠性。重连必须重新授权、检测 gap，并通过受治理 snapshot/event 链收敛，不静默跳过进度或重复副作用。
- 明确 authority/responsibility topology 与 collaboration/dependency topology 不可混用。v1 AgentRun 树继续唯一承载 Grant、Accounting Authority-issued 预算/容量引用的消费责任、cancel、排他责任和结果归属；该树和 BP01 都不拥有预算/容量 ledger。是否需要额外协作图必须由 ADR 与 consumer/use-case evidence 决定，可 defer 或 remove，且不要求 v1 实现。协作或依赖边不得隐式授予 authority、控制、预算/容量引用、Workspace 写入或结果所有权。

## Non-goals

- 不选择 Runtime 框架、Prompt 模板、Agent Loop、长期 Memory 实现、模型厂商 Schema、Module 安装、Sandbox 后端或互操作协议；不选择 Context/Memory 算法、质量阈值、模型、tokenizer、向量库或具体实现框架，也不要求实现协作图。
- 不把 WorkflowRun 预设为平台事实，不由 BP01 将其或 Conversation/Workspace/Context/Memory 跨 Kernel Admission 类别移动。
- 不锁定 ConversationMessage 或多模态内容的最终字段/类型，不以 text-only Schema 作为默认基线，也不因平台保持模态中立而承诺任一具体模态进入 Kernel v1。
- 不把 representation、Media Type 或 opaque retention 等同于 content semantics、解释能力或 Context 可消费性，不定义 BP02 的 transformation operation/lifecycle/completion semantics 或 BP03 的 transformation authorization/data-safety 谓词。
- 不预造 ConversationScopeRef、Conversation 最终字段或最终共享产品模型，不定义 BP03 拥有的 Conversation/History authorization、privacy、retention/deletion、audit、sharing/revocation、indirect prompt injection 或 confused-deputy 安全谓词。
- 不定义 BP02 的 Artifact/Provider/Module 核心生命周期、model/provider selection/reselection/fallback 或 operation completion；不定义 BP03 的安全与数据治理谓词；不定义 BP04 的派发/迁移/恢复/reconnect 可靠收敛；不执行 BP05 portability Witness 或产品 Evaluation。
- 不定义 Budget/Capacity ledger、source/entry、adjustment、reservation/release、consumption/return、concurrency、technical usage、settlement、correction/reversal 或 closure/finalization 事实/生命周期，不与 BP03/BP04 选择的 Accounting Authority 形成双 owner。
- 不创建或修改 Contract、Application、Module、TF00、Gate/Evidence 或实现代码，不形成平台成熟度。

## 所有权边界

- 这次 BP00R4 plan-only synchronization 的 writer boundary 严格限于 `STATUS.md`、`plans/README.md`、本计划和 BP00R4 plan；它只更新 current selected r7 input、BP00-owned blocker、recovery dependency、偏差和剩余风险。BP01 Scope、Non-goals、架构语义、Fixtures、future Blueprint writer allowlist 和领域 authority 不被改写。
- BP01 当前为 `blocked`。owner dispatch 与当时 execution baseline 都是历史事实，但不能提供继续 writer 权限。旧 root-path writer allowlist 与 accepted revision packaging 不兼容：修改 root `README.md` 或 `DECISIONS.md` 会改写 accepted r2 canonical bytes，而根 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md` 目前不存在且不能被假定为 successor canonical member。r7 的 fixed package/member boundary 也不能被 BP01 延伸为 future path。恢复顺序严格为：BP00R4 accepted -> BP01 reconciliation candidate -> 未参与 reconciliation writer 对该次产生并冻结的 exact reconciliation candidate 进行 independent read-only readiness review -> 0 blocker / 0 major / 0 minor -> owner-authorized ProjectControl blocked -> ready -> separate owner dispatch -> ready -> in_progress -> writer-time clean/no-lock/no-drift baseline -> BP01 canonical writer。review 的唯一对象是该次 reconciliation 的 exact candidate；不得用一般 reconciliation state、current mutable worktree 或其他 successor state 替代，具体 immutable review target identity 只在执行时任务上下文和 Repository review provenance 中提供。reconciliation 本身不恢复 `ready`、不得自审；历史 E1/E2 review 不替代新的 post-BP00R4 review，review verdict 本身不执行状态转换，blocked -> ready 不构成 dispatch，旧 baseline 不得恢复。只有该链闭合后，独立 reconciliation 才能消费 BP00R4 已锁定的 revision-scoped exact writer boundary。
- accepted BP00、BP02-BP05、README/docs、Contract、Application 和 `modules/` 全部只读；不创建 `START_HERE.md`。

## 验证与证据

- 从无 `.git` 的自包含导出重算 r7 Blueprint 与其完整有序 effective ADR binding，并用 package-external trusted authority/record/expected-Digest tuple 验证 accepted consumption；r7 不读取 base、dependency、historical revision 或 historical trusted tuple。缺失或错配 trust 必须非零拒绝。
- WorkflowRun 证据 ADR/Fixture 覆盖独立 consumer、authority、writer、transaction 和 compatibility；无证据时保持 Adapter-private-or-removed，不得进入 WorkOrder/AgentRun 状态链。WorkOrder/AgentRun 分别覆盖 expected-absent/current、A/B/C、重复、并发拒绝/成功、Runtime observation 与唯一后继 Fixture。
- CapabilityInvocation/InvocationAttempt Fixture 只验证 BP01 的执行/Context 消费接口，不复制 BP02 completion/lifecycle 或 BP04 attempt/reconciliation 状态机。
- 活跃输入、Spawn/Handoff、树 Grant 与 Accounting Authority-issued 不可变预算/容量引用的绑定、控制优先级和 reduction-only 取消均有授权、谱系、当前性、幂等与负向 Fixture。跨 WorkOrder、超出父引用、伪造/过期/撤销引用、仅靠本地计数、重复消费或未知结果全部 fail closed；ledger 事实与收敛只引用 BP03/BP04 权威结果，不由 BP01 验收其内部状态机。
- Context/History/Plan/Step、Workspace merge、ExecutionOriginRef/ResultRef 和 Model input/output Snapshot 全部绑定同一 ClientApplication/Tenant 与执行 source cut；跨谱系、过期 generation、绕过 Snapshot 和无记录共享写入被拒绝。
- Conversation ownership/participation/visibility matrix 覆盖创建者/owner、participants、visibility policy、Message author/actor、read/append/branch/share/revoke、History 进入 ExecutionContext 的授权、同 Tenant 跨 Principal 分享与拒绝、幂等/并发及撤销后消费；正负 Fixture 证明 Tenant lineage 不等于 Principal 授权，且 BusinessApplication 不是唯一授权检查层。
- 多模态消息/History/Context 正负 Fixture 覆盖有序混合内容、representation 与 content semantics/modality 分离、来源与 Digest、Media Type/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用、transformation lineage、不可变 source cut、opaque retention 不授予解释能力、篡改与跨谱系拒绝，并证明 ConversationMessage -> ConversationHistoryRevision -> ExecutionContextRevision -> ModelInvocationSnapshot 链不存在 text-only Schema 假设；complete/partial immutable output 分别覆盖可消费、拒绝和 policy/authorization 漂移，且验证显式绑定 accepted Platform Governance 类别与上游依据，不由 BP01 产生跨类别结论。
- Conversation/Workspace/Context/Memory 分类矩阵逐项覆盖事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费与 cross-session reuse，并记录在 accepted Platform Governance 类别内的 retain/merge/rename/remove/defer 结果。consent、retention/deletion、deletion proof、cross-scope isolation、retrieval authorization、导出和审计逐项引用 BP03 谓词，不形成双 owner；跨类别候选必须记录为 BP00 stop/escalation，不由 BP01 通过。
- Instruction provenance/precedence Fixture 覆盖可信控制输入与不可信 Prompt、Conversation/History、Memory、检索内容、Tool/Provider/模型输出、Skill/Artifact 和外部内容的混合、嵌套与冲突；正负路径证明内容不能自我提升为控制指令，模型生成 action intent 不能替代最终授权，且每个有副作用的 Tool/Capability 派发都会按当前 source cut 重新验证适用 Grant、Policy、Credential、scope 与 Accounting Authority-issued 当前预算/容量引用/决定。
- Context Engineering 架构 Fixture 覆盖长对话、长任务、多 Agent、多模态、model/window/target 变化、来源撤销/删除、权限/数据分类漂移、恢复重放、压缩失败和 summary-depth。每个案例验证 selection/order/projection/allocation/pruning/truncation/compaction/offloading/retrieval/invalidation/recovery/quality 的 source cut、lineage、遗漏/不确定性、授权和显式失败边界；多模态不被强制降维，派生结果不覆盖 source 或恢复已撤销可见性。
- Dynamic-routing Fixture 验证 BP01 只消费 BP02 的 exact offering/window/compatibility 和 selection/reselection/fallback 结果；target 改变要求的新 projection/compaction 不得无记录改变原 source cut。
- authority/responsibility topology Fixture 只证明 AgentRun 树承载 Grant、Accounting Authority-issued 预算/容量引用的消费责任、cancel 与 responsibility，不声称 AgentRun 树或 BP01 拥有预算/容量 ledger；协作图 ADR 记录 consumer evidence 与 implement/defer/remove 结果，并证明任何协作/依赖边不能扩权。
- Recovery evidence 记录 Checkpoint 条件字段矩阵、ProviderCheckpointRef 来源、旧/新 Lease/Fencing、副作用水位、迁移消费、producer/事务 ADR 与再次崩溃 Fixture；未决副作用只能对账，不能重发。
- Runtime/Sandbox 替换 Fixture 验证执行、Context、Workspace、Recovery、结果和 source-cut 语义可导出/验证，私有 session/history/summary/handle 只能作受保护观察引用；空 PublicExtensionPort target 集合仍保留 BP05 portability Witness 义务。
- Client disconnect/reconnect 正负 Fixture 覆盖重新授权、gap 检测、snapshot/event source 收敛、重复/乱序/缺口，并证明 cursor/receipt 不是状态 authority、断线恢复不静默丢进度或重复副作用；BP04 可靠性责任不被 BP01 复制。
- 记录精确 accepted upstream identity/Digest、AcceptanceRecord/trusted tuple、standalone selection、完整 ADR binding、BP01 Scope/Non-goals/ownership/validation/stop conditions/Rollback/deviations、状态/控制/Context/Workspace/Recovery/portability/client-observation 矩阵、验证结果和风险。历史 E1 candidate 仅验证其当时的精确三路径、Markdown links、`git diff --check`、状态/成熟度负向边界与无漂移环境；其独立 review 与环境恢复复核均为 0 blocker / 0 major / 0 minor。E2 只同步 `ready`；owner dispatch 曾同步 `in_progress` 并在任务上下文建立 baseline。历史 pre-writer B0 的 1 blocker / 1 major / 0 minor 发现使 BP01 停止；BP00R3、BP00R4、new reconciliation 与新的 dispatch 均不能由这些历史验证替代。

## 停止条件

- accepted r7 package、完整 ordered effective ADR set、AcceptanceRecord 或 package-external trusted tuple 缺失/错配/漂移，或后继必须修改 accepted BP00 authority 才能成立。
- revision-0002 至 revision-0006 被选为 r7 base/effective member/ADR/Digest/verifier/trust input，`ADR-BP00-006-R1` 或 `ADR-BP00-007-R1` 混入当前 set，或发生 ADR 混用、重复、遗漏、重排、substitution、隐式 discovery 或 lineage ambiguity。
- WorkflowRun 只有在稳定平台事实中才能满足 consumer/authority/write/transaction/compatibility 需求，或其他结论要求它跨 Kernel Admission 类别；该情况必须转交 BP00-owned 新 Revision，不由 BP01 提升。
- Conversation/Workspace/Context/Memory exact candidates 必须移入 Kernel Core、Post-freeze 或 Adapter-private-or-removed 才能交付；该跨类别变更必须停止并由 BP00-owned 新 Revision 决定。
- 执行状态、AgentRun 树、Context、Workspace、Checkpoint、结果或副作用水位存在双重权威。
- A/B/C 无法分离，denied 必须写状态，Runtime/命令/Spawn/Handoff 能绕过 TransitionDecision，或同一 expected state/checkpoint 可形成多个成功后继。
- 活跃输入可扩权；Workspace/Conversation/Result/Recovery 可跨谱系；控制/取消无法保持收缩；Accounting Authority-issued 预算/容量引用无法绑定同一 WorkOrder/AgentRun lineage、可超出父引用、可伪造/过期/撤销/跨 WorkOrder 复用，或必须仅靠本地计数推断可用边界。
- BP01 必须拥有或验收预算/容量 ledger、entry、adjustment、reservation/release、concurrency、technical usage、settlement、correction/reversal 或 closure/finalization 事实/生命周期，或与 Accounting Authority 形成双 owner；任一 ledger 事实若需转交 BP01，必须停止并请求 BP00-owned 新 Revision。
- Conversation 的 ownership、participation、visibility、Message author/actor、read/append/branch/share/revoke 或 History-to-ExecutionContext 授权无法形成唯一责任，Tenant lineage 被当作同 Tenant 全部 Principal 的默认授权，或撤销后消费只能由 BusinessApplication 入口过滤。
- 多模态内容的顺序、来源、Digest、representation 与 content semantics/modality、Artifact/Blob 引用、BP03 数据分类/访问授权引用或 lineage 无法形成唯一语义，必须依赖 text-only Schema，representation/opaque retention 被当作解释能力，transformation lineage 无法保留，complete/partial output 的 Context 消费责任无法唯一归属，或必须在 authority/immutability/reference 与 accepted Platform Governance 约束精化前预造最终字段/规范类型或跨 Kernel Admission 类别。
- 任一 Memory 候选缺少事实 authority、scope 含义、provenance、execution/context 角色、source-cut 消费或 cross-session reuse 语义，BP01 复制拥有 BP03 的 consent/retention/deletion/retrieval authorization，或必须由 BP03 反向定义 execution/context 语义。
- instruction/context 来源或 precedence 无法形成唯一语义，不可信内容或模型生成 action intent 可取得控制权威、扩大 Grant/Policy/Credential/Capability，或有副作用派发可绕过当前最终授权与 source-cut 重验。
- Context Engineering 必须静默丢弃/截断、将 summary/projection/retrieval 提升为 source 或权威、无法记录 lineage/遗漏/不确定性/summary-depth，或无法在来源撤销/授权漂移/target 变化后 fail closed。
- Runtime/Sandbox/private workflow object 必须成为平台执行、Context、Workspace、Recovery、结果或 source-cut authority，或无法定义可导出/验证的替换边界。
- Client cursor/receipt 必须成为当前/终态 authority，或 BP01/BP04 无法唯一分工 observation semantics 与 delivery/gap/replay/reconnect/reconciliation 可靠性。
- collaboration/dependency edge 必须承载 Grant、Accounting Authority-issued 预算/容量引用的消费责任、cancel、排他责任或结果归属，或无法与 authority/responsibility tree 明确分离。
- Recovery producer/事务边界无法由 BP01/BP04 ADR 与 Fixture 决定，来源/Lease/Fencing/scope/Binding 可错配，或未决副作用只能重新派发。
- 必须修改 accepted BP00、BP02-BP05、README/docs、创建实现，或超出本次精确三路径所有权边界才能完成 readiness reconciliation。
- BP00R4 未接受，或 r7-specific standalone snapshot authority 仍是唯一 package/member/canonicalization boundary；任一情况均阻止 BP01 canonical writer。未经 BP00R4 acceptance、independent reconciliation candidate、未参与 writer 对该 exact reconciliation candidate 的 independent read-only readiness review 达到 0 blocker / 0 major / 0 minor、owner-authorized blocked -> ready、separate owner dispatch 以及新的 writer-time clean/no-lock/no-drift baseline，即恢复 `ready`/`in_progress`、修改 Blueprint canonical content、开始 Blueprint implementation，或宣称新 Blueprint/ADR/Contract/Gate/Evidence/成熟度，均必须停止。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不修改 accepted BP00 或重写历史。

## 偏差

- 原 readiness reconciliation Candidate 已修正 WorkflowRun 默认 Adapter-private-or-removed 与 Conversation/Workspace/Context/Memory 的 Platform Governance 类别内精化边界；这些修正及 Context Engineering 等其他边界未被本次窄修复改变。
- 未参与修改者对原 Candidate 的独立审查结果为 0 blocker / 1 major / 0 minor。唯一 major 是 BP01 直接定义预算 ledger 事实/生命周期并验收其内部状态机，越过 accepted BP00 分配给 BP03/BP04 选择的 Accounting Authority 之唯一 writer 边界；修复将 BP01 收缩为不可变预算/容量引用的非扩张绑定/消费接口，未参与修改者对该修复 Candidate 的独立复审结果为 0 blocker / 0 major / 0 minor，原 finding 已关闭。
- 除唯一 major 直接涉及的 Budget/Accounting 子句外，原 Candidate 已审的 WorkflowRun/Kernel Admission 修正、Context Engineering 等其他 11 项边界保持不变。本次未形成 BP01 架构决定、BlueprintRevision 或 ADR，未改变 accepted BP00 或 BP02-BP05，也未超出精确三路径维护边界。
- 历史 readiness decision 曾把 BP01 从 `planned` 更新为 `ready`，但其前提已因 BP00-owned revision packaging/evolution blocker 失效，随后计划保持 `blocked`。E1 曾按 accepted revision-0004 重新 reconciliation 并通过独立 review；E2 才将当时状态恢复为 `ready`。owner 随后完成独立 dispatch，将状态同步为 `in_progress` 并在任务上下文建立 execution baseline。pre-writer B0 后发现 r4 recursive successor-resolution authority 缺失及旧 root-path allowlist Major，故 BP01 再次转为 `blocked`；BP00R3 后 r7 standalone snapshot 又暴露 future successor package/member authority 未定义的新的 BP00-owned blocker。这不删除 E1/E2/dispatch 历史事实，也不授权或启动 Blueprint implementation、不形成 Contract、Gate/Evidence 或任何成熟度。未来恢复必须使用新的 post-BP00R4 reconciliation candidate 和对该 exact candidate 的 independent 0/0/0 readiness review；两者均不复用历史结论，且 blocked -> ready 与 owner dispatch 必须分离。

## 剩余风险

- BP01 当前为 `blocked`，此前 execution baseline 不再具有继续 writer 权限，Blueprint implementation 尚未开始；E1 已按其当时 r4 input 通过独立 review，E2 只同步 ready 状态，dispatch 是保留的历史事实。BP00R4 必须先以新的 BP00-owned authority 闭合 successor standalone snapshot gap；随后必须依次完成 independent reconciliation candidate、对该 exact candidate 的独立 0/0/0 readiness review、owner-authorized blocked -> ready、独立 dispatch 与新的 writer-time baseline。旧 root-path allowlist 与 r7 fixed package boundary 均不可用于绕过该顺序。
- Accounting Authority-issued 预算/容量引用的当前性、撤销、重复消费和未知结果仍可能阻止操作派发；BP01 只能 fail closed 或向 Accounting Authority 提供上下文，不能靠本地计数、自建 ledger 或推断收敛来解除阻塞。
- 部分框架可能无法导出足够的 model invocation、Context、source-cut 或 checkpoint 证明；这是 portability 约束的候选否定证据，不是把 Runtime 私有对象提升为 authority 的理由。
- Long-term Memory 的 exact types 可能在 Platform Governance 内被 retain/merge/rename/remove/defer；任何跨 Kernel Admission 类别结论都需要 BP00-owned 新 Revision。分类前的产品预期、检索质量和存储便利不能替代 authority、consent、retention/deletion 与授权证据。
- 可选协作图可能缺少足够 consumer evidence 而被 defer/remove；Workspace merge 仍需 Contract Fixture 和真实文件后端验证。
- Recovery 与 Provider migration 的跨 BP 事务边界仍待 ADR 和故障注入证明。
- 同 Tenant 协作价值可能与 Principal privacy 冲突；分享/追加并发、撤销竞态及已经物化的 ExecutionContext/RecoveryCheckpoint 与后继消费之间的边界仍待 ADR 和 Fixture 决定。
- 多模态内容的大小、流式边界、Provider 表达差异、Blob 生命周期与细粒度授权可能迫使 exact candidates 在 Platform Governance 类别内被 merge/remove/defer；如果必须跨类别才能成立，这是 BP00-owned 新 Revision 的停止/升级条件。
- transformation lineage 跨 Provider/representation 后可能不完整；即使 immutable output 已保留，Context 对 partial output 的安全消费仍可能因上游 completion、authorization 或 freshness 不足而被拒绝。
- Instruction provenance 与 precedence 只能降低混淆风险，不能单独证明模型会忽略恶意内容；仍需 BP03 threat model、负向攻击 Fixture、运行时最小权限和逐操作授权共同闭合。
- Context quality 与费用/容量取舍、lossy compaction 的遗漏和 summary-depth 风险尚待架构 Fixture；BP01 不能用单一算法、阈值或模型测试替代语义验收，也不能把它提升为 BP05 Evaluation。
- Runtime/Sandbox 可导出性、BP04 迁移/恢复收敛和 BP05 portability Witness 仍需后继独立闭合；空 PublicExtensionPort target 集合不会消除风险。
- Client reconnect 的授权漂移、gap/replay 与 snapshot/event 冲突可能导致误导性当前状态或重复副作用；BP01 只能固定可观察语义，需 BP04 可靠性设计和故障注入闭合传递与重连。
