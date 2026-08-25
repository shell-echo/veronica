# BP04 Control Plane、可靠性与运维

## 状态

`accepted`。r23 B1 Candidate的Blueprint Digest为
`sha256:5e6895fec2178209a0faeef8b80e66cebb122414f3003b10b9a3b7c7662f3d9c`，exact independent B1
review=`0 blocker / 1 major / 0 minor`；r23保持immutable unaccepted，不得修改、amend、repair、rebind、
accept或进入lifecycle。distinct r24三路径ProjectControl successor与r24 B1 exact independent review均为
`0 blocker / 0 major / 0 minor`。r24已成为current selected accepted input，Blueprint Digest为
`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；CandidateIntegrity、
current/no-Git self-test、四十六项ADR payload comparison与exact B1 independent review=`0 blocker / 0 major /
0 minor`均已通过。repository owner授权的D0-D4 staged lifecycle已闭合：首次D0 exact review=
`0 blocker / 1 major / 0 minor`，唯一Major是本状态段残留旧阶段措辞；successor correction统一active D0
阶段后corrected D0 review=`0/0/0`。D1 package-external tuple、D2 sole noncanonical AcceptanceRecord、D3
exact `0/0/0` review、current/no-Git strict accepted-consumption、完整负向矩阵与D4三路径closeout均已完成。
r22现为immutable historical accepted predecessor，r23保持immutable unaccepted，BP05保持`planned`且无writer。
首次 exact readiness review=`0 blocker / 2 major / 0 minor`：RP1 未给 `InboxProcessingAttempt` 分配唯一
writer，DK1/PC1 又可能同时发行 callback/poll 后的同一 convergence outcome。successor correction补齐逐事实
producer/transaction matrix，并固定 PC1 facts 单向进入 DK1 outcome；exact independent review=`0/0/0`。

r23 的唯一 B1 Major 位于 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`：其正文和故障义务把
`commit-before crash` 写成可能没有 final receipt/successor并允许重试，而同一 Candidate 的
`ADR-BP04-001-R1` 正确规定只有 `crash-before-consumer-commit` 才可能只留下 attempt；commit 后的 crash/
response loss 必须从 final receipt 收敛并禁止重复 side effect。r24 只允许闭合这一个规范矛盾及 standalone
identity/package self-description normalization，不改变其他 BP04 语义、九项 ADR payload、Scope 或 Non-goals。

## 目标

定义单区域 Kernel v1 的权威存储、调度、派发知识、故障恢复、容量和可运维边界，使后继实现能够证明而不是假设可靠性，并把 vendor-neutral end-to-end execution/capability observability 作为长期平台目标纳入可靠性与故障隔离设计；模型调用是该通用边界的一种适用扩展，不是唯一观测主体。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- 当前唯一 selected accepted Blueprint input 是
  `veronica-blueprint-kernel-v1-revision-0022`，Blueprint Digest 为
  `sha256:c39b130005333e6d4894a62d649556ddf92a279881843ba6d3dfcd1dc91d28b7`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `3887c575-bd27-4894-93eb-b828d42749d6`，record Digest 是
  `sha256:d3181769fdb802247f3490b1c3f4a5eadae1299b65fd421cb1c19d75dd2a0a18`。任何 dispatch 前必须重新通过
  filesystem-only strict accepted-consumption；r21、r23 与其他历史 package 都不是 r24 authority input。
- r22-local accepted BP00-BP03R3 累计语义；消费 BP00 权威/一致性矩阵、BP01 状态/Checkpoint、
  BP02 Lease/resource lifecycle、BP03 authorization/Credential、BP03R1 usage/adjustment、BP03R2
  data/redaction/no-export 与 BP03R3 content-security predicates。
- BP04 是派发知识、Provider 状态迁移、资源收敛、容量和运维可靠性 owner，不重复定义上游事实生命周期。

## Readiness gap matrix

| Gap | r22-local accepted foundation | Exact fact writer | Directed consumers | r24 disposition |
|---|---|---|---|---|
| RP1 state publication 与 incoming application | BP00/BP01 固定 authoritative fact、Outbox intent、Inbox claim 与 non-authority boundary，但未固定 append-only attempt/receipt、Digest conflict、crash window 和 current source-watermark收敛 | source fact owner原子写 state+`TransactionalOutboxEntry`；BP04 Publication Reliability Authority只写 publish attempt/receipt；BP04 Inbox Reliability Authority只写 `InboxProcessingAttempt`；consuming fact owner原子写 final `IdempotentInboxReceipt`、自己的authoritative successor/source watermark与其new Outbox | PlatformEvent append、projection、external delivery、reconciliation | `ADR-BP04-001-R1` |
| AA1 accepted accounting decision application | BP03R1 固定 semantic decision、Entry/watermark与 allowed/denied/unresolved；尚缺唯一 A-path executor、原子 apply、幂等与 unknown application reconciliation | BP04 Accounting Application Executor | authoritative ledger、BP03R1 closure/finalization consumer | `ADR-BP04-002-R1` |
| DK1 dispatch knowledge 与 unknown side effect | BP00/BP01 固定 Invocation/Attempt分离、possibly-dispatched no-blind-retry；BP02固定semantic completion；尚缺 disposition/outcome transition与唯一 reconciliation successor | BP04 Dispatch Reliability Authority唯一写 DispatchDisposition、normalized transport/convergence Outcome及dispatch-scoped ReconciliationRecord | BP01 execution/recovery、BP02 completion owner、BP03R1 usage closure | `ADR-BP04-003-R1` |
| LR1 Lease/resource/time/fencing | r22固定 Provider binding、runtime/resource与authorization seams，但未固定expected-absence/current、generation、FencingToken、clock uncertainty和cleanup convergence | BP04 Resource Lifecycle Authority | Worker/Runtime/Sandbox/Provider executors、capacity、recovery | `ADR-BP04-004-R1` |
| PC1 callback/poll/delivery/migration | BP02固定operation completion、Artifact eligibility与Provider binding；BP01固定resume/recovery input；尚缺callback/poll ordering、physical delivery、migration result与late/revoked convergence | BP04 Provider Convergence Authority只写protected Callback/Poll observations、physical Delivery facts及ProviderMigration Decision/Result；不得写DK1 disposition/outcome | observations单向进入DK1；migration进入BP01 recovery；delivery进入client projection与BP02 eligibility consumer | `ADR-BP04-005-R1` |
| CA1 capacity admission/reservation | BP03R1固定Budget non-substitution，BP03固定authorization non-substitution；尚缺multi-bucket atomic reserve、attach/release/expire/revoke和fairness/backpressure | BP04 Capacity Authority | dispatch admission、scheduler、resource lifecycle | `ADR-BP04-006-R1` |
| EO1 event/upgrade/recovery/operability | BP00固定PlatformEvent append-only/non-current，BP01固定checkpoint/recovery facts；尚缺sequence/cursor/gap/replay、backup/upgrade/config rotation与single-region failure-domain profile | BP04 Platform Event and Operability Authority；source fact owner仍是event payload source | clients、projections、operations、BP05 | `ADR-BP04-007-R1` |
| OT1 observability 与 telemetry non-authority | r22固定Telemetry无domain writer、BP03 redaction/no-export与usage projection单向性；尚缺跨resume/callback correlation、sampling、export isolation与latency attribution | BP04 Observability Policy Authority只写policy/profile；各producer只写自己的observation stream | operations、future TF00 T7、BP05 | `ADR-BP04-008-R1` |
| RH1 ReliabilityProfile 与 technology hypotheses | Roadmap要求RTO/RPO/availability口径、T1-T7和候选技术ADR，但尚缺profile identity/applicability/currentness、veto/unknown和feasibility non-authority contract | BP04 Reliability Profile Authority | future TF00、BP05；Application只在后继锁定依赖 | `ADR-BP04-009-R1` |

这些 writer 不能合并成一个“ControlPlane state” writer。上游 semantic fact owner保留状态/完成/授权/资格/
usage decision authority；BP04只拥有列明的可靠应用、attempt/receipt、dispatch knowledge、resource lifecycle、
capacity、transport convergence、event delivery与operability facts。Cache、WorkflowHistory、Provider私有状态、
ReconciliationRecord、Telemetry或receipt都不能因帮助恢复而取得上游authority。

## r24 standalone successor proposal

未来 B1 Candidate identity 恰为 `veronica-blueprint-kernel-v1-revision-0024`。它使用 accepted r22 protocol：

- metadata=`veronica-blueprint-standalone-successor-metadata-v1`；
- canonicalization=`veronica-blueprint-standalone-successor-c14n-v2`；
- ADR canonicalization=`veronica-adr-c14n-v2`；
- AcceptanceRecord=`veronica-blueprint-acceptance-v1`；
- canonical package path=
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024`。

十一 canonical members 的顺序恰为：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`
9. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
10. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/DECISIONS.md`
11. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/README.md`

唯一 future noncanonical helper 是同 package 下的 `verify_revision.py`。完整 future B1 writer set 因此恰为
十二条路径；不得创建第二helper、tracked fixture/tuple、symlink、nonregular member或AcceptanceRecord。
`00`-`07` 只做 r22 semantic bytes 的 r24 identity 与 eleven-member self-description normalization；`08`
独立携带完整 BP04 规范，并把两处 crash-window 分支精确写为：`crash-before-consumer-commit` 可只留下
attempt并允许后继attempt重试；`commit-before-crash/response-loss` 必须从 final receipt 收敛且禁止重复
side effect。其余 `08` BP04 normative meaning 与 r23 authoring comparison byte-identical。
`DECISIONS.md` inherited/effective declaration均恰为四十六项、replacement为空；全部四十六项ADR payload与
r23 candidate authoring comparison byte-identical，不创建新 ADR identity。该 comparison 不使 r23 成为 r24
base、dependency、authority、canonical source、Digest、verifier、record或trusted-tuple input；r24 verifier
不读取 r22、r23 或 history。

## Fact identity, append, and current-head disciplines

- `InvocationAttempt`、publish/Inbox attempt/receipt、PlatformEvent、Telemetry observation、immutable ledger
  Entry与protected callback/poll observation是append-only facts。每项绑定opaque identity、subject/source、
  payload Digest、authority、causal/idempotency identity与exact upstream revision references；same-idempotency
  same-payload是同一fact，different-payload是conflict。首次append使用完整fact key的expected-absence与
  authority-owned atomic unique claim；竞争append至多一个成功。它们没有可变“current row”，也不被后写覆盖。
- DispatchDisposition/Outcome、Lease/Lifecycle、Capacity Admission/Reservation Lifecycle、migration/recovery、
  delivery convergence、ReliabilityProfile/Status等versioned decisions使用immutable revision + single current
  head。initial issuance绑定完整decision key的expected-absence并atomic CAS；successor绑定exact predecessor
  identity/revision/Digest并expected-current CAS。stale/fork/duplicate/reordered/competing successor fail closed。
- observation、timeout、wall clock、process exit、callback、receipt、ReconciliationRecord或Telemetry不能直接
  改变current head。它们只能成为唯一semantic writer发行新immutable successor的受保护输入。multiply-current
  或损坏head停止消费与后继发行，保留冲突证据并进入独立incident/recovery，不隐式选winner。
- negative、failed、unknown、possibly-dispatched、expired、revoked、stale、conflicting或not-provably-current
  不提供grant。旧positive在policy/input/resource/authorization/eligibility drift已知后立即不再applicable；
  cache、same bytes、historical success或`latest` alias不能恢复。
- Directed order是 accepted upstream decision -> BP04 reliable application/admission/attempt -> protected
  observation -> BP04 convergence successor -> upstream semantic consumer。BP04 outcome不能反向发行BP01
  execution、BP02 completion/eligibility、BP03 authorization/security或BP03R1 accounting decision。

## Exact reliability fact producer and transaction matrix

| Fact | Unique writer | Atomic membership or predecessor | Explicit non-writers |
|---|---|---|---|
| authoritative source revision/current slot + `TransactionalOutboxEntry` | exact source fact owner | one local transaction binds source revision, current-slot CAS, immutable event identity/payload Digest and publication intent | Publication Reliability、event broker、Telemetry |
| `OutboxPublishAttempt` / `OutboxPublishReceipt` | BP04 Publication Reliability Authority | append-only under exact Outbox Entry; receipt binds attempt, destination and protected acknowledgement | source fact owner cannot infer receipt from state commit; broker cannot write platform receipt |
| `InboxProcessingAttempt` | BP04 Inbox Reliability Authority | append-only expected-absence claim per attempt under exact message identity/payload Digest/consumer | Publication Reliability、message producer、business semantic owner |
| final `IdempotentInboxReceipt` + consuming authoritative successor/source watermark + optional new Outbox Entry | exact consuming fact owner | one local transaction; same message/Digest replay resolves same receipt, different Digest conflicts; crash before commit leaves no receipt/successor and a later attempt may retry | Inbox Reliability records attempts only and cannot write consuming state |
| `DispatchDisposition`, `CapabilityInvocationOutcome`, `PlatformTechnicalOperationOutcome`, dispatch-scoped `ReconciliationRecord` | BP04 Dispatch Reliability Authority | disposition/outcome use exact-attempt/current predecessor CAS; reconciliation record is protected immutable input to one outcome successor | Provider Convergence、Provider callback/poll、BP01/BP02/BP03R1 consumers |
| `CallbackObservation` / `PollObservation` | BP04 Provider Convergence Authority | append-only protected observation with authentication/correlation, Provider binding and payload Digest | Provider/private SDK cannot write Veronica outcome; DK1 does not rewrite observation |
| physical delivery attempt/receipt/convergence decision | BP04 Provider Convergence Authority | exact ArtifactRevision/eligibility/destination/mode; own delivery current-head sequence | cannot write Artifact eligibility, operation completion or DK1 dispatch outcome |
| Provider migration request/decision/result and migration-scoped reconciliation record | BP04 Provider Convergence Authority | exact source/target Binding, state Digest, Lease/Fencing and own current-head sequence | cannot write BP01 recovery/resume decision or DK1 outcome |

Callback/poll observations required for an invocation flow only in the direction PC1 observation -> DK1 exact attempt
disposition/outcome successor -> BP02 semantic completion consumer. Delivery facts never enter that successor merely
because bytes arrived. Provider migration result enters BP01 recovery/resume decision; if it also supplies dispatch
evidence, DK1 consumes the exact immutable result only as protected input and remains the sole outcome writer.

## Scope

- 定义 ControlPlane、Authoritative Store、Durable Workflow、Worker、AgentRuntime、Sandbox 和 ProviderInstance 的权威关系；为 BP00 的 Authoritative State/Audit/Recording/Telemetry 选择逻辑存储、投影、重建、保留和恢复责任。WorkflowHistory、Cache、Trace/Metric/Log、RuntimeRecording 和 AuditRecord 不成为当前状态权威。
- 定义 ExecutionStatusRevision 调度投影、TechnicalUsageEntry ledger、TransactionalOutboxEntry、OutboxPublishAttempt/Receipt、InboxProcessingAttempt、IdempotentInboxReceipt、PlatformEvent 与 BlobObjectRef 的逻辑存储角色。
- 作为可靠性 owner 定义幂等键、WorkerLease/Heartbeat/Lifecycle、ProviderLease heartbeat、FencingToken、CAS、DispatchDisposition、CapabilityInvocationOutcome、PlatformTechnicalOperationOutcome、dispatch-scoped与migration-scoped ReconciliationRecord、ProviderStateMigration Profile/Request/Decision/Result 和孤儿资源回收。
- 定义分布式时间语义：时间观测/决定 authority、审计 wall-clock timestamp 与本地 monotonic elapsed-time 的用途、跨节点时钟不可直接建立全局顺序、skew/uncertainty bound、Deadline/expiry/renew 竞态、迟到 Heartbeat、进程暂停和时钟跳变。Lease/Reservation 的 timeout 或 wall-clock expiry 只能成为权威 LifecycleDecision 的输入，不能单独续租、到期、释放或阻止旧写入；stale writer 必须由 generation、expected-current CAS 与 FencingToken 拒绝。
- InvocationAttempt、OutboxPublishAttempt、PlatformTechnicalOperationOccurrence 分别具有 `not_dispatched`、`confirmed_dispatched`、`possibly_dispatched` 的追加式派发知识；只有Dispatch Reliability Authority发行BP04 normalized transport/convergence Outcome，覆盖 pending/succeeded/failed/cancelled/unknown，但不替代 BP01 execution 或 BP02 operation semantic completion。未决副作用只经dispatch-scoped ReconciliationRecord支撑唯一后继，不无条件重放。
- 为 BP02 选定的 callback、poll 与 reconciliation completion semantics 定义可靠性、幂等与持久化顺序：Provider Convergence Authority只记录受保护callback/poll observations；Dispatch Reliability Authority独占对应attempt disposition/normalized outcome successor。覆盖 callback authentication/correlation 的可靠记录、重复/迟到 callback、cancel 后结果、Binding revoke 后结果、callback 在 local pending 持久化前到达、poll 重叠/丢失、unknown/possibly_dispatched，以及唯一权威后继如何收敛。迟到结果不得恢复已撤销资格或覆盖终态。
- BP04 拥有 progress/partial/final 的可靠 delivery、callback/poll protected observation与DK1 outcome convergence，以及 large Artifact delivery、Backpressure、分块/续传、流控、取消和资源清理的运维可靠性；它只消费 BP02 的 operation completion 与 partial/final capability semantics，不反向决定内容语义、Capability 分类或 transformation lifecycle。任何 delivery projection、callback、poll 或 Artifact transfer receipt 都不得成为 operation completion、DK1 outcome或 Artifact 状态的第二权威。
- Provider migration 锁定源/目标 Binding、状态格式、转换 Digest、授权、验证、回滚与 unknown 对账。只有唯一最新、已对账且 `succeeded` 的 Result 携带目标 ProviderCheckpointRef/状态 Digest；failed/unknown 不携带可恢复目标状态。
- BP01/BP04 ADR 决定迁移/恢复成功 producer、A 的 expected state，以及 MigrationResult、RecoveryResumeDecision、ExecutionStatusTransitionDecision、RecoveryCheckpoint 的原子/跨事务关系；不得由项目术语、Audit 或投影补足。
- 消费 BP03R1 已决定 semantic allowed path 与唯一 producer 的 `TechnicalUsageAdjustmentDecision` 和
  `BudgetLedgerAdjustmentDecision`；BP04 ADR 只决定 accepted Decision 的可靠 A-path Entry/watermark
  application executor、事务边界、幂等、崩溃窗口与失败对账，不重新决定 adjustment 语义。denied/
  unresolved 不写 Entry/水位；B/C 继续消费 BP01 accepted ADR。
- 定义 CapacitySubjectRef、Policy Revision/Status/BindingSet、AdmissionDecision、Reservation/Lifecycle、调度、公平、Backpressure、Deadline 和降级。WorkOrder、AgentRun 子树与可选 Binding 可作为容量维度；admitted 以跨桶 CAS 原子形成 reserved，attach/release/expire/revoke 由唯一后继收敛。容量不替代 Budget、商业余额、最终授权、Lease 或 Fencing。
- 定义 PlatformEvent ID/Sequence、ProviderCursor、乱序、重复、缺口、回放和消费者滞后；定义滚动升级、配置/密钥轮换、备份恢复、故障域、可观测性、告警和单区域 DeploymentProfile。
- 定义厂商中立的端到端 execution/capability 可观测边界，覆盖 WorkOrder/AgentRun、Model/Tool/Provider CapabilityInvocation、transformation、Sandbox/resource、callback/poll/reconciliation 和 Artifact delivery 的 trace context propagation、correlation、span/link causality、跨 resume/long-wait correlation、sampling、对 BP03 redaction 决定的消费、export/backpressure/failure isolation、latency attribution 与 multidimensional usage projection。模型特有 Prompt/token/role 或 offering 观测只作为适用扩展，不得成为通用模型的必填前提。任何外部 trace/span/observation ID 只能作为受治理关联输入，不得成为 Veronica identity、状态水位或授权依据。
- TechnicalUsage telemetry 只能是 Authoritative TechnicalUsage 事实（包括 TechnicalUsageEntry）的单向 projection；Telemetry 还可以按适用数据策略投影其他权威事实、事件与记录，但任何 Telemetry 丢失、重复、采样、延迟或外部 backend 数据都不得反向创建、修正、结算或覆盖权威 TechnicalUsage，也不得成为其他平台事实的第二权威。
- 通过 ADR 与故障 Fixture 保持 Authoritative State、Audit、RuntimeRecording、PlatformEvent、TechnicalUsageEntry 与 Telemetry 不可互相替代。telemetry backend 故障不得改变、回滚或阻塞权威执行；只有未来 accepted policy 明确规定的 fail-closed 安全出口才可形成例外，本计划不预造该出口、状态或实现。
- 定义 Availability、RTO、RPO、排队/恢复时延、资源回收的可执行口径及候选目标。ReliabilityProfile 只评价故障模型、状态/副作用收敛、恢复、Fencing、资源回收和运维；模型质量、Artifact 场景正确性和产品成本由 BP05 Evaluation 分层。
- 对 PostgreSQL、Temporal、Object Storage、Redis 及 OpenTelemetry/OTLP、Langfuse、Tempo、Datadog 等可观测候选形成采用/拒绝/推迟 ADR，含需求、替代、许可证、供应链、升级、并存与回滚；BP04 ADR 与适用 future TF00 只比较候选，AL00 才能锁定 Application 依赖版本，本计划不形成选型。

### Future TF00 高风险假设输入

- T1-T7 是 BP04 整体高风险技术假设集合；其中只有 T7 是 vendor-neutral observability feasibility，其余假设保持各自事务、执行、流式、未知副作用、Provider 替换与 Sandbox 责任。
- T1 transaction + outbox：验证权威状态与 Outbox 的原子边界、发布响应丢失、重复发布、Inbox 幂等及崩溃窗口；失败条件包括必须依赖可变 Outbox 状态、无法确定收敛或必须重复外部副作用。
- T2 durable wait/timer/resume/cancel/crash/migration：验证长等待、定时、恢复、取消、进程崩溃、版本迁移、clock skew/jump、进程暂停和 expiry/renew 竞态；private workflow history 只能是实现细节，不能成为 Veronica authority。失败条件包括无法导出/验证平台事实水位、恢复必须服从私有 history 才能成立，或 timeout/clock observation 可绕过 LifecycleDecision、generation/CAS/Fencing 改变资格。
- T3 streaming lifecycle：验证 disconnect、user stop、provider/backend cancel、late usage 与 resume 的统一结果/用量收敛。失败条件包括取消边界不可证明、晚到用量无法归属或 resume 会重复副作用。
- T4 unknown side effect：验证 possibly_dispatched/unknown 的观测、等待、reconciliation 与唯一后继，禁止以盲重试假装收敛。
- T5 provider replaceability：以两个 materially different provider implementations 对同一 minimal contract 验证私有对象隔离、语义差异与替换成本；只换配置、模型名或 Endpoint 不成立。
- T6 sandbox lifecycle：验证 lease、fencing、filesystem、network、credential、destroy、reconnect 与 crash recovery；失败条件包括旧 Token 仍可操作、销毁/清理不可证明或重连绕过授权。
- T7 vendor-neutral observability feasibility：只验证 execution/capability-wide propagation、correlation、long wait/resume/callback、sampling、对 BP03 redaction/`no-export` 的消费、export failure isolation 与 Authoritative TechnicalUsage 的单向 usage projection，并至少覆盖模型调用和一种非模型 Capability 路径。失败条件包括通用关联必须依赖模型专有字段、关联无法跨列明边界保持、redaction/`no-export` 可被 exporter 绕过、export failure 影响权威执行，或 Telemetry 必须反向成为 TechnicalUsage authority。T7 不选择 OpenTelemetry/OTel、Langfuse 或其他 backend，不形成 Gate/Evidence、正式支持或成熟度。
- future TF00 对异步执行、跨等待追踪等高风险假设只能验证技术可行性并否决候选，不能形成 GateResult、正式 async support、兼容承诺或成熟度。若 async Profile 未成为 BP02 accepted target，TF00 最多证明候选未被排除并提供 non-authoritative feasibility input，不能声称已通过 Kernel 资格或形成正式支持。
- BP04 只形成上述假设、比较标准、失败/否决条件和候选技术 ADR，供 BP04 accepted 后另行索引的 future TF00 执行；不在本切片部署、构建 Harness、运行 spike 或锁定版本。TF00 报告是 BP05 的 non-authoritative feasibility input，不反向拥有可靠性或架构事实。

## Non-goals

- 不部署数据库、Workflow Engine、队列、Cache、Object Storage 或监控，不承诺生产 SLO、多区域容灾或固定容量。
- 不重复定义 BP01 RecoveryCheckpoint、BP02 Lease/resource/completion lifecycle、BP03 authorization/
  Credential、BP03R1 usage ledger、BP03R2 data governance 或 BP03R3 content-security predicates，不创建
  Contract、Application、TF00、spike 或故障 Harness，不锁定候选技术版本或最终选型。
- 不把特定 telemetry SDK/backend、外部 trace/span ID 或 future TF00 结果提升为 Veronica identity、权威执行依赖、正式 async support、Gate/Witness、兼容承诺或成熟度。

## 所有权边界

D4 closeout writable paths 恰为：

- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/README.md`
- `STATUS.md`

`spec/**`、r22 accepted package/record/helper、immutable unaccepted r23 package/helper、accepted r24 package/record/helper、
BP03R3、BP05、future TF00与其他路径全部只读。B1已闭合；repository owner已授权r24 D0-D4 lifecycle。
D4只使用上述三份ProjectControl记录已完成lifecycle与状态转换；closeout后无active writer。未授权push。

## 验证与证据

- D4 closeout candidate：branch/HEAD/三棵树、exact three-path allowlist、`git diff --check`、本地
  Markdown links、UTF-8/LF/final-LF、无新增依赖/外部副作用与`spec/**`零diff。
- 对r24 complete external tuple执行current tree与无`.git` export的strict accepted-consumption；错误
  authority、record identity/Digest、Blueprint Digest、ADR binding、record/canonical bytes必须fail closed。
- B1结构与D2 noncanonical boundary核对：r24 identity、existing protocol、eleven-member order、one helper、
  46 inherited/46 effective ADR、empty replacements、twelve exact B1 paths、sole AcceptanceRecord不进入canonical
  member/Digest且no-Git self-contained。
- r23 immutable check：exact package/helper bytes与Digest保持不变；r23无AcceptanceRecord/trusted tuple且
  independent B1 review=`0 blocker / 1 major / 0 minor`。r24只修正`08`两处crash-window wording与全包
  r24 identity/self-description；四十六项ADR payload byte-identical，不创建ADR replacement或新identity。
- identity discipline核对append-only与current-head不可混用：immutable append/idempotency conflict、initial
  expected-absence、exact predecessor identity/revision/Digest、expected-current CAS、single-current、negative/
  unknown/stale/fork/multiply-current no-grant与damaged-state no-winner均完整。
- exact producer matrix逐项核对Outbox Entry、publish attempt/receipt、InboxProcessingAttempt、final Inbox
  receipt+consumer successor、DK1 disposition/outcome/reconciliation、PC1 observation/delivery/migration facts；
  callback/poll只能PC1 observation -> DK1 outcome -> BP02 completion，禁止双重producer或反向authority。
- 三类派发主体的 Disposition/Outcome 组合矩阵明确非法/终态/可重试/唯一对账后继，并覆盖响应丢失、重复事件、进程重启和旧 FencingToken。
- Callback/Poll/Reconciliation Fixture 覆盖 authentication/correlation、重复/迟到、cancel/revoke 后结果、pending 持久化前到达、poll 重叠/丢失、unknown/possibly_dispatched 和唯一权威后继；任何结果都不能恢复资格或覆盖终态。
- Delivery Fixture 覆盖 progress/partial/final 的断连、重复、乱序、迟到、取消与恢复，以及 large Artifact 的分块、续传、Backpressure、容量耗尽、流控、清理和 delivery receipt 漂移；所有路径只收敛 BP02 operation/Artifact authority，不创建第二完成或 Artifact 状态。
- Migration Fixture 覆盖 source/target/Lease/Fencing/scope/Binding 绑定、succeeded/failed/unknown 字段、重复/unknown 对账、恢复前再次崩溃，以及与 BP01 的 producer/事务 ADR。
- Outbox Entry 与权威事实同事务追加且无可变发布状态；Attempt/Receipt/Disposition 处理相同/不同 Digest、互斥确认和旧 Token。InboxProcessingAttempt由Inbox Reliability独立append；final IdempotentInboxReceipt与消费方权威状态/source watermark及new Outbox同事务。commit前崩溃只留下attempt、没有receipt/successor；后继attempt可重试但不能重复已提交side effect。
- Worker/Provider Lease 与 Runtime resource 的首次 planned identity、expected-absent/current、A/B/C、授权、generation/Fencing、失效、排空/清理和 Observation 非权威 Fixture 完整。
- Clock Fixture 覆盖跨节点 skew、wall-clock 向前/向后跳变、monotonic timer、迟到 Heartbeat、进程暂停、Deadline/expiry/renew 同时发生和旧 Token 操作；证明时间观测不能直接改变资格，且 expiry 后旧 writer 仍由 generation/CAS/Fencing 拒绝。
- Capacity Fixture 覆盖多桶并发超额、denied 后水位、重复 attach、expire 后使用、终态释放和 ReconciliationRecord 不直接改状态；策略维度与 scope 谱系明确。
- Observability Fixture 覆盖 WorkOrder/AgentRun、模型调用、至少一种非模型 Capability、transformation/Sandbox/resource 和 Artifact delivery 中适用路径的 trace context propagation、span/link causality、同一执行链 correlation、跨 resume/long-wait 关联、sampling、BP03 redaction 输入、export backpressure/失败隔离、分段 latency attribution 与 multidimensional usage projection；负向故障注入证明通用链路不依赖模型专有字段，且 telemetry 丢失、延迟或 backend 不可用不会改变 Authoritative State、Audit、RuntimeRecording、PlatformEvent、TechnicalUsageEntry 或阻塞权威执行。
- reliability evidence 记录权威存储图、失败/恢复矩阵、producer/事务 ADR、容量/公平性、候选技术 Decision、测量口径、accepted cumulative identities/Digests、验证、独立可靠性审查、偏差和风险。
- T1-T7 每项形成可由 future TF00 执行的假设、受限环境、比较方法、预期观测、失败/否决条件、停止与清理要求及候选技术 ADR；它们是可行性输入，不是 GateDefinition、实现计划、依赖锁或成熟度证据。T7 的观测范围严格限于 propagation/correlation/long wait/resume/callback/sampling/redaction/no-export/export failure/usage projection，且不得形成 OTel/Langfuse 选型。
- historical readiness reviews依次为`0 blocker / 2 major / 0 minor`与corrected
  `0 blocker / 0 major / 0 minor`；r23 exact B1 review=`0 blocker / 1 major / 0 minor`。当前r24三路径
  successor、r24 exact B1、corrected D0与D3 independent review均=`0 blocker / 0 major / 0 minor`；所有Repository review都不是acceptance、Reliability
  Gate、Evidence或maturity。

## D0-D4 acceptance lifecycle

- D0 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`；只记录 B1 结果，并冻结下述 D1 tuple、
  D2 sole noncanonical record、D3 exact review/strict consumption 与 D4 closeout 顺序。D0 不修改 `spec/**`、
  不发行 tuple、record或acceptance。
- D1 已在可见任务上下文发行 package-external trusted tuple：revision=
  `veronica-blueprint-kernel-v1-revision-0024`、Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`、authority=
  `veronica-repository-owner`、record identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`、record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。完整五字段tuple一次发行且未写
  tracked文件，未使用Git、路径、review或ProjectControl作为trust input。
- D2 唯一 writable path 是
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD`；record 必须保持
  noncanonical，声明 `decision=accepted`，并精确绑定 D1 tuple 的 authority、record identity/Digest、r24
  revision/Blueprint Digest 与 `DECISIONS.md` 的完整有序四十六项 effective ADR identity/Digest。D2 不得
  修改十一个 canonical members、helper、r22/r23或任何 ProjectControl 文件；不得创建第二record、tracked
  tuple、signature、attestation、symlink、nonregular file或其他helper；该sole record已完成。
- D2 后由未参与修改者对 exact immutable D2 candidate 完成 D3 `0/0/0`。D3 使用 D1 完整 tuple 对当前树
  与无 Git filesystem export 执行 r24 strict accepted-consumption，并证明错误 authority、record identity、
  record Digest、Blueprint Digest、任一ADR identity/Digest/order、record bytes或canonical bytes全部fail closed；
  缺失/额外/重复record也必须fail closed。r22 accepted bytes/lifecycle、r23 immutable unaccepted bytes/lifecycle
  与r24 B1 canonical/helper bytes无漂移；D3未修改任何文件。
- D4 writable paths恰为本计划、`plans/README.md`与`STATUS.md`。D3 exact `0/0/0`、current/no-Git strict
  accepted-consumption与全部负向矩阵通过后，D4将BP04设为`accepted`、r24设为current selected accepted input、
  r22转为immutable historical accepted predecessor，并保持r23 immutable unaccepted、BP05=`planned`。
  D4未启动TF00、Contract、Application、Gate/Evidence、technology selection、Kernel freeze、Evaluation或任何maturity。

## 停止条件

- 上游未 accepted/漂移，或终态、事件顺序、派发结果、Checkpoint、资源所有权、usage/budget entry 存在双重权威。
- pending/unknown/possibly_dispatched、Outbox 响应丢失或 Inbox attempt-without-final-receipt 只能通过直接重放不安全副作用解决。
- callback/poll/reconciliation 无法在重复、迟到、cancel/revoke 后结果、pending 前到达或 unknown 窗口下形成唯一权威后继，或需要恢复已撤销资格才能收敛。
- progress/partial/final delivery 或 large Artifact/Backpressure 无法在断连、乱序、容量耗尽、取消、续传和清理失败下收敛，或 delivery receipt 必须成为 operation completion/Artifact 状态权威。
- migration/recovery producer 或其 A/事务边界无法由 ADR/Fixture 决定；accepted adjustment Decision 的
  A-path application executor、applied Entry/watermark producer 或事务边界无法在不重开 BP03R1 semantic
  producer 的前提下决定；failed/unknown 携带可恢复状态；Ref/Lease/Fencing/scope/Binding 可错配。
- Cache/Workflow/Provider 私有对象、Observation/Receipt/ReconciliationRecord 或可观测性数据必须成为状态写入权威。
- trace/span/telemetry 必须替代 Authoritative State、Audit、RuntimeRecording、PlatformEvent 或 TechnicalUsageEntry，外部 ID 必须成为 Veronica identity，redaction 无法贯穿 export，或 telemetry backend 故障会改变/阻塞权威执行且不存在 future accepted fail-closed 安全策略。
- Outbox/Inbox 无法在重复、不同 Digest、旧 Token 和崩溃窗口确定收敛；Lease/resource 能绕过授权、generation/CAS 或清理链。
- Capacity 无法唯一 reserve/attach/release、与 scope/Binding 维度冲突，或替代 Budget/授权/Lease/Fencing。
- 分布式时间需要承担全局事实顺序，wall-clock/timeout/Heartbeat Observation 可直接改变 Lease/Reservation 资格或阻止旧写入，clock skew/jump、进程暂停或 expiry/renew 竞态无法由 LifecycleDecision、generation/CAS/Fencing 收敛。
- ReliabilityProfile 必须混入模型/任务质量或场景成本，候选目标不可测量，或必须创建实现/超出所有权边界。
- T1-T7 任一缺少可执行比较标准、失败/否决条件或受限清理边界，T7 超出 vendor-neutral feasibility 范围或被用于选择 OTel/Langfuse、形成 Gate/Evidence/成熟度，候选技术 ADR 必须靠未运行实现事实成立，或 BP04 必须直接执行 TF00/锁定版本才能 accepted。
- r24必须读取r22/r23/history才能验证，四十六项ADR payload不能byte-identical保留，existing protocol必须改变，
  两处crash-window修正外还需改变BP04语义，或eleven canonical + one helper完整writer set、Scope/Non-goals/
  验证实质变化。
- readiness必须修改当前三路径外文件、选择技术、创建TF00/Contract/Application/Gate/Evidence或声称可靠性成熟。

## Rollback

当前D4三路径candidate提交前只撤销当前三路径修改；提交后使用新的显式Commit。r23保持immutable
unaccepted；r24已accepted并被选为current input，任何回滚/修正必须索引distinct successor。r22、r23、r24或任何historical
identity均不得修改、amend、repair或rebind。

## 偏差

- BP03 readiness 将原 security/data 单体上游拆为 BP03、BP03R1、BP03R2 与 BP03R3；本计划只同步等待
  BP03R3 accepted 的 dependency，以及 authorization、usage、data/redaction 和 content-security 的
  directed-consumer seam。
- readiness把旧top-level三路径Blueprint writer改为r23 standalone successor的eleven canonical + one helper
  精确边界；没有激活Blueprint writer、改变accepted protocol、选择技术、执行TF00或提升maturity。
- readiness把旧计划混合的append-only facts与versioned current decisions显式分离，并把九类事实writer逐项
  固定；这不把ReconciliationRecord、WorkflowHistory、receipt或Telemetry提升为authority。
- 首次readiness review的两个Major由successor correction闭合：InboxProcessingAttempt现由Inbox Reliability
  Authority唯一append；DK1独占dispatch disposition/outcome，PC1 observations/delivery/migration facts只按
  明确单向seam进入DK1、BP01或BP02 consumer。corrected exact review=`0/0/0`。
- r23 B1 Candidate已完整发行并保持immutable unaccepted。其exact review唯一Major是`08`两处
  `commit-before crash`错误分支与`ADR-BP04-001-R1`矛盾。r24 distinct successor保留全部九项BP04 ADR
  payload与其他规范含义，只把正文统一为crash-before-commit可重试、commit-before-crash/response-loss
  从final receipt收敛且禁止重放；这不是原位repair或identity rebind。
- r24首次D0 review的active-stage Major由successor correction闭合，corrected D0 review=`0/0/0`；D1-D3及
  strict consumption/负向矩阵随后闭合。D4仅转换三份ProjectControl状态，没有修改任何Blueprint bytes、
  启动后继工作或形成Reliability Gate/Evidence/maturity。

## 剩余风险

- 候选基础设施的真实故障语义仍需 Contract 与集成 Harness 验证。
- RPO/RTO/成本目标可能在实现实验后调整；多区域、跨云和大规模调度属于后继 DeploymentProfile。
- migration/recovery producer/事务边界，以及 accepted usage/budget adjustment Decision 的 A-path
  application executor、applied Entry/watermark producer 与事务边界，仍待 BP04 ADR 和故障注入证明；
  adjustment Decision semantic producer 已由 accepted BP03R1 决定，BP04 不得重开。
- T1-T7 尚未由 future TF00 验证；真实基础设施限制可能否决候选 Blueprint，且成功的 feasibility 结果也不能替代 Contract、Gate、Reliability 或 Security 验收。T7 仅降低 vendor-neutral observability 的列明可行性不确定性，不选择 OTel/Langfuse。
- 跨 Provider/Runtime 的 trace propagation、长等待关联、采样偏差、成本与 backend feature 差异可能限制诊断完整性；候选可观测栈与 async Profile 是否适用仍待 BP04 ADR、BP02 target 和 future TF00 非权威可行性结果共同收敛。
- large Artifact 分块/续传与 Backpressure 可能增加持久化、容量预留、清理和长尾延迟成本，且仍需 Contract 与故障 Harness 验证。
- 跨节点时间不确定性会扩大保守超时、误判失联与容量占用窗口；需要以可测 skew/uncertainty 和安全优先的 LifecycleDecision 权衡可用性，不能用更短 TTL 假装消除该成本。
