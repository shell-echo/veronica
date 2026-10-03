# BP05 Kernel v1 见证、冻结与后继 Evaluation 验收

## 状态

`planned`。BP01-BP04 已依次 `accepted`；current selected accepted Blueprint input 为 r24。
当前可行性来源按 [剩余可行性与 BP05 汇总](../feasibility/tf00/remaining_v1/REPORT.md) 逐项选择，
不再将旧 TF00 v2 的 `2 pass / 5 unknown` 当作当前总状态。旧报告及失败记录保持不变。
T1-T7 的独立正向支持均已接受；最终资格汇总独立审查为 `0/0/0`，本轮四项已收口。
每项 pass 只在其有界范围成立。
每项当前结果及其精确来源以该汇总为入口，报告仍是 non-authoritative feasibility support。

BP05 尚未接受，架构设计尚未完成。可行性正向支持只解除对应的可行性输入缺口，不能代替
分层 Witness、exact target applicability、freeze-input matrix、post-freeze Evaluation 消费点
及独立架构完整性验收。精确范围现已在下述两个 proposal 索引，两个 proposal 最终独立审查各为 0/0/0，当前进入精确 owner issuance/acceptance 边界；canonical writer 尚未激活，CT00/Contract 与 Application 仍未开始。
既有 [结论无关 readiness](BP05_CONCLUSION_INDEPENDENT_READINESS.md) 的结构性准备可以复用；
其中旧 unknown 表属于当时输入快照，当前可行性向量由上述汇总替代。

当前后继：[BP02 补全与 BP05 交付](BP02_COMPLETION_AND_BP05_DELIVERY.md) 已索引两个独立 owner proposal；
具体规范路径以该方案中 reviewed/owner-issued 的精确集合为准。非权威预览及独立审查已完成，
r24 仍是唯一 accepted 架构，原 prospective 路径未激活，BP05 未接受。

## 目标

聚合 BP00-BP04，形成可指导 Contract 的 Kernel v1 Blueprint Candidate、分层 Witness Matrix、Kernel Freeze 输入与架构完整性审查记录。Kernel/Core Witness 必须覆盖 accepted Kernel obligations，且不依赖 BP02 target PublicExtensionPort Profile 集合是否为空；Extension replacement/qualification Witness 只覆盖 BP02 accepted target PublicExtensionPort Profiles，不把长期能力目标自动变成 Kernel v1 义务。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted BP00-BP04 累计 BlueprintRevision及适用 ADR；每项共享事实只消费其唯一上游 owner，不在本切片重新定义。
- [当前可行性汇总](../feasibility/tf00/remaining_v1/REPORT.md) 逐项选择已审查的 TF00 v2、
  T2/T3 bounded runtime 和 remaining_v1 T5/T6/T7 报告；身份、完整性、输入绑定和失败项
  自包含验证，不能用 Git provenance 代替内容身份。报告不是平台 Evidence，不形成
  技术选型、具体 target qualification 或 BP05 writer 授权；待审结果不能提前接受。
- [受影响结论评估](BP05_AFFECTED_CONCLUSION_SUCCESSOR_ASSESSMENT.md) 是已审查的
  ProjectControl 范围输入；具体语义 owner 和 applicability 仍以 accepted r24 为权威。

## Scope

### 当前可规划范围与受影响结论

下表按当前汇总解释可行性输入对本计划的影响，不定义新的 Blueprint/Contract enum 或事实 owner。
每项适用 T1-T7 都绑定唯一当前 report。`pass` 是非权威支持，`unknown` 不是失败、通过或豁免。

| 假设 | 当前结果 | 受影响的 BP05 结论与 accepted owner 边界 |
|---|---|---|
| T1 | `pass` | source fact 的实际 owner 写权威 successor；BP04 写 publication/inbox 可靠性事实。durable publication 与 receipt Witness 可消费非权威支持。 |
| T2 | `pass` | BP01 recovery/checkpoint 与 BP04 lifecycle/fencing/migration 分别获得有界非权威支持；正式 Witness 待设计。 |
| T3 | `pass` | BP01 client-visible state/outcome/snapshot/event、BP03R1 late usage/settlement、BP04 delivery/gap/cursor/reconnect 分别获得有界支持；不合并 owner。 |
| T4 | `pass` | BP04 dispatch uncertainty、no-blind-retry 与 reconciliation Witness 可消费非权威支持。 |
| T5 | `pass` | 支持 Kernel portability/structural independence 的见证设计；不等于任何精确 target Profile 已完成双真实实现资格。两类义务仍分开。 |
| T6 | `pass` | BP01 Workspace、BP03 Credential/isolation、BP04 Resource Lifecycle Authority 分别获得有界支持；正式隔离/Lease/cleanup Witness 仍待设计。 |
| T7 | `pass` | 支持 BP04 Observability Policy、BP03R2 data governance 与 BP03R1 accounting 边界下的见证设计；target set 为空时仍相关。 |

后继 BP05 candidate 应复用已审查的分层 Witness 结构、更新当前 consumption matrix，并只从
accepted BP00-BP04 obligations 推导 runtime composition classification。可行性输入的 pass
不接受 Witness/BP05，不规划 CT00，也不自动派发本计划列出的 prospective Blueprint 路径。
新候选写入前必须独立索引精确 ownership、输入和验收。失败/否决不能由另一份正向报告覆盖，
须交由精确上游 owner 形成 accepted Blueprint/ADR revision 或经授权明确移除假设。
缺失的 applicability mapping 不能推断 `not_applicable`。

### 分层 Witness

- 形成分层 Witness Matrix；当前解释性覆盖视角包括 `Core` 的 admission/执行状态/事件/Artifact 基础闭环、`Multi-agent` 的 Spawn/Handoff/授权收缩/Context/Workspace/父子结果、`Extension` 的 target PublicExtensionPort 差异/受限测试/替换、`Recovery` 的派发不确定性/幂等/Fencing/Checkpoint/迁移/对账、`Isolation-Security` 的第二 BusinessApplication 及独立 ClientApplication/Tenant/Principal/Credential/网络/文件/进程/数据，以及 `Settlement-Usage` 的能力/平台用量/调整/关闭/重开/最终结算。这些视角不是固定 Witness enum。
- Kernel/Core、Multi-agent、Recovery、Isolation-Security 与 Settlement-Usage 等适用 Witness 由 accepted Kernel obligations 驱动；BP02 target PublicExtensionPort Profile 集合为空只表示没有 Extension replacement/qualification Witness，不得取消、降级或自动豁免其他适用 Kernel Witness。
- 每个 BP02 accepted target PublicExtensionPort Profile 只证明其 applicable obligations；其中 replacement/qualification 由 target PublicExtensionPort classification 按定义强制适用。除该共同硬资格外，Profile 不因同属 target 集合而继承其他 Profile 的 modality、completion、security、reliability、usage 或 observability 义务。applicability semantics 必须由 accepted Blueprint 明确授权，再由 Contract 编码；Contract 不得自行发明、扩大或默认继承 applicability。unknown/missing applicability fail closed，不得用 `not_applicable` 掩盖缺失映射或 mandatory replacement/qualification。
- 本计划中的 Profile/Witness 表和分层示例仅用于解释候选矩阵结构，不形成固定 Profile/Witness enum、永久 taxonomy 或具体 target modalities；正式成员与 applicable obligations 只能追溯 accepted upstream identities/Digests。
- 每个适用覆盖视角列出输入、唯一事实 owner、事实链、授权、故障、环境、预期结果、停止条件、Rollback 和跨视角依赖；一个视角可以引用一个或多个 WitnessScenarioRevision，但不要求新正式实体或单次运行覆盖全部视角。
- 禁止单一巨型 Witness 以“被场景引用”证明大量候选的 Kernel 纳入。候选先通过 BP00 Kernel Admission 和责任 BP 审计；所有 retain/merge/demote/rename/remove 分类结果都必须逐项追溯 accepted 上游依据，禁止设置或保留“必须删除若干候选”的删除配额。
- BP02 accepted target PublicExtensionPort Profiles 均要求两个实现/状态模型独立的 IndependentRealThinImplementation 和替换 Witness；DeterministicReferenceImplementation、StructuralIndependenceProbe 不计入两个真实实现。具体 video/image/audio 的 modality-specific Witness 只有在对应 Profile 成为 BP02 accepted target PublicExtensionPort Profile 且相应非替换义务适用时才必需；target 的双实现/替换 Witness 始终必需，非目标保持内部、实验、移除或延后。
- 每个 target Witness 只证明 accepted Blueprint 授权、Contract 编码的 applicable obligations。多模态内容与模型选择 lineage、模型 CapabilityInvocation/InvocationAttempt/CapabilityInvocationOutcome、TechnicalUsageEntry、telemetry correlation、Tenant/Principal 隔离，以及 telemetry backend 故障不改变权威事实或执行结果，都只在对应义务适用时证明；该 Witness 不向其他 target、模态、模型或 Provider 外推结论。
- Extension witness 消费 BP02 对 compatibility qualification、minimum test execution admission、formal Module governance 的分界；真实实现执行前锁定来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络/文件/进程、资源、测试流量、清理和证据，测试资格不得扩展到业务/生产。

### Freeze 与 Evaluation

- KernelFreezeGate 的前置 Gate 精确为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 的 passed GateResult 与有效 EvidenceBundle/EvidenceManifest；冻结主体还绑定 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、target PublicExtensionPort、支持与升级策略。
- 场景/产品 EvaluationGate 不属于 Kernel Freeze 前置。建立不可替代的两层评价矩阵：Kernel 语义/架构、Contract、Reliability、Security、Compatibility；Freeze 后场景/产品的模型效果、任务质量、Artifact 正确性、端到端时延、模型/Tool 成本、人工接管和运维效率。
- 场景 Evaluation 锁定 EvaluationProfile、Fixture、Evaluator、模型、Prompt、AgentRuntime、ProviderBinding、环境、重复次数、随机性、方差、漂移、阈值和时延归因。BP05 ADR 决定其由场景、正式 Module 或 Production Readiness 路径中的哪个精确阶段消费，不发明新 Gate 类型或恢复为 Freeze 前置。
- 验证 CapabilityPort/Profile、Provider/Binding、Offering、Resolution、Invocation、Conformance、EvidenceManifest 的同一身份链；ExtensionPortQualificationDecision 只形成 Qualified candidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 将第二 BusinessApplication、四级 CapabilityScopeRef、Tenant-shared MCP、Principal-private MCP、Tenant-shared Skill、Principal-private Skill、Request/Decision actor/authorization/idempotency、cross-lineage 拒绝、配置撤销、资源回收、Outbox/Inbox/unknown 和 Usage closure/reopen 纳入对应 Witness，不重新拥有上游状态。
- 独立架构完整性审查只确认 BP00-BP05 输入无未决 authority gap并允许规划 CT00；它不是 Veronica GateResult。未决项必须明确阻塞 Contract，不得留给 Application 猜测。
- Kernel Freeze 后，formal Module 重新形成绑定同一 formal authority 的安装、启用、configuration active 与 activation 链；ProductionReadinessProfile 通过 FormalProviderActivationSetRevision 证明当前资格。测试 authority 不可复用，ProductionApprovalDecision 前不得承载生产流量。

### Technology Feasibility 消费

- 任何 future TF00 successor 只能按另行索引和授权的计划执行；BP05 不执行 TF00、不拥有其
  实现资产。BP05 对当前及未来报告只核对 BP04 指定的 T1-T7 适用假设、比较标准、
  失败/否决条件、报告当前性和输入漂移。报告始终只是 non-authoritative feasibility input，
  不得作为平台 Evidence 或 EvidenceBundle/EvidenceManifest 成员来提升结论。
- TF00 失败可以证明候选 Blueprint 在列明条件下不可实现，并触发精确 owner 的新 Blueprint/ADR Revision；修订必须回到 BP00-BP04 中拥有该架构事实的切片，BP05 不直接补写。TF00 无权拥有架构事实，也不替代 Contract、Gate/Evidence、Application、Reliability、Security 或任何成熟度。
- 缺失、过期、范围不符或不确定的适用 TF00 输入只阻塞受影响结论，除非 accepted
  applicability mapping 要求更广阻塞。否决阻塞 BP05 与 CT00，直到精确上游 owner
  形成 accepted 修订或经授权明确移除假设。当前 T1-T7 均有已接受的有界 pass 支持，
  只关闭对应可行性输入缺口；BP05 最终接受与 CT00 仍需 BP05 自身的完整设计及验收。
  TF00 不是 KernelFreezeGate、Witness layer 或场景 Evaluation。
- 非 BP02 accepted target 的 future capability 不阻塞 Kernel Freeze；它只能由 future TF00 提供 non-authoritative feasibility input，或在 post-freeze Module/Evaluation 中另行验收。任何路径都不得把 TF00 提升为 Gate、Witness、平台 Evidence、兼容承诺、正式支持或成熟度结论。

### Runtime composition 完整性处置

- BP05 readiness 只从 accepted BP00-BP04 obligations 审计 runtime service composition、dependency activation、durable event/live hook 分界、scoped registration/lifetime ownership、effective configuration projection、Capability Definition/Provider/Consumer 完整性与 Workspace/Sandbox/filesystem/process coherence；外部参考项目和 `docs/REFERENCES.md` 不是 authority input。
- 每项关注必须唯一归类为 `accepted_covered`、`implementation_private`、`post_freeze_deferred` 或 `upstream_revision_required`，并记录 accepted owner、理由、Contract/Application 边界和停止条件。这四类只用于 BP05 Repository/readiness 审计，不形成 Blueprint/Contract enum、平台事实或成熟度。unknown、冲突分类、无 owner 或把 Adapter 私有对象提升为平台事实均不得进入 BP05 writer。
- `accepted_covered` 不复制上游事实；`implementation_private` 不创建 canonical identity 或兼容承诺；`post_freeze_deferred` 不得隐藏 accepted Kernel obligation；`upstream_revision_required` 必须停止 BP05，并返回精确 BP00-BP04 owner 的 distinct successor，不能由 BP05、Contract 或 Application 补写。
- 本处置不选择 Cordis、DI container、plugin framework、event bus、registry、配置格式或名为 `ExecutionWorld` 的新平台对象，也不要求原始模型输入无条件永久持久化。

## Non-goals

- 不创建 Contract Schema/OpenAPI/Fixture/ConformanceSuite/Manifest，不实现 reference/thin implementations、故障 Harness 或 Benchmark Runner。
- 不形成 Module admission、任何 GateResult、任务质量、性能、成本、可靠性、安全或生产成绩。
- 不创建、运行或修补 TF00，不把 feasibility 报告提升为 Blueprint/Contract/Gate/Evidence/Application 或成熟度，也不把它纳入 KernelFreezeGate 或场景 Evaluation。
- 不用计划修正直接派发 BP05 canonical writer、接受 BP05、规划 CT00 或解除
  T2/T3/T5/T6/T7 的受影响结论阻塞。
- 不要求非 target 的 video/image/audio、async 或其他 future capability 提供 Extension replacement/qualification Witness，也不以“能力中立”为由扩大 freeze target；该豁免不影响 accepted Kernel obligations 自身的 Core、Recovery、Isolation-Security、Settlement-Usage 或其他适用 Witness。
- 不把 Profile/Witness 示例表固化为 enum，不让 Contract 发明 applicability，也不以 unknown/missing applicability 推导豁免。除 target PublicExtensionPort 固有的 mandatory replacement/qualification 外，不把一个 target Profile 的其他义务外推给其他 Profile。
- 不选择完整 Browser、RAG、Workbench、Marketplace 或多区域模块，不复制 BP00-BP04 的事实/状态机。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Current accepted Blueprint input is the explicitly selected r24 standalone package under
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/`, resolved by the tuple in `STATUS.md`; its
  13 paths remain read-only. Prospective BP05 Blueprint output paths are
  `spec/blueprint/06_KERNEL_V1_WITNESS_AND_EVALUATION.md`, `spec/blueprint/13_ARCHITECTURE_ACCEPTANCE.md` and
  `spec/blueprint/14_EXTENSION_FREEZE_GATE.md`; they are not materialized or current inputs, and any future writer
  must first index an exact BP05 candidate. The root `spec/blueprint/` package and revision-0003..0023 packages are
  Repository provenance only and are not read or consumed by BP05.
- 当前和未来 TF00 报告仅是只读输入；后继获授权的 BP05 canonical candidate 才可在上述
  Blueprint 路径记录消费、停止或上游修订结论。当前计划修正不创建、修改或接管 TF00
  执行资产与报告，也不授权这些 Blueprint 路径的 writer。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

- 分层矩阵的适用覆盖视角逐项追溯到唯一 BP00-BP04 authority、输入、授权、状态、故障、证据和 Rollback；共享事实不复制，跨视角依赖显式，解释性视角不形成固定 enum；全部 retain/merge/demote/rename/remove 结果具有 accepted 上游依据，且不存在删除配额。
- 即使 BP02 accepted target PublicExtensionPort Profile 集合为空，Kernel/Core 及其他 accepted Kernel obligation Witness 仍完整闭合；Extension replacement/qualification Witness 的成员集合精确等于 BP02 accepted targets，不向非 target 扩大。
- Freeze matrix 精确绑定八个 Gate 的 passed 结果/有效证据及完整冻结主体；EvaluationGate 明确排除。Port/Profile/Provider/Offering/Invocation/Conformance/Evidence identity 链和 Qualified -> Public 激活边界无漂移。
- Extension test safety 全部 fail closed；每个 BP02 accepted target PublicExtensionPort Profile 都必须证明 mandatory replacement/qualification、双实现独立性和 replacement 覆盖，非目标不被该要求反向保留。
- Recovery 层覆盖 dispatch uncertainty、Outbox/Inbox、unknown、Fencing、Checkpoint/migration、reconciliation 和再次崩溃；Settlement 层覆盖来源、adjustment、deferred/closed/reopened 与 finalization，两层不可替代。
- Isolation 层覆盖跨 BusinessApplication/ClientApplication/Tenant/Principal、四种 MCP/Skill、Credential 与资源/数据路径；Core/Multi-agent 只覆盖各自最小义务。
- Evaluation evidence 为每个结论记录 owner、Profile、环境、阈值冻结时点、重复/方差、漂移、时延归因和禁止替代；ADR 给出唯一 Freeze 后消费点。
- TF00 consumption matrix 将每项适用 T1-T7 假设追溯到唯一当前报告、BP04 输入、
  报告观测、比较标准和 pass/fail/unknown 结论；所有正向结果只提供非权威支持，
  待审或 unknown 单元保持 blocked。T3 和 T6 的各 owner 边界分开记录，
  T5 Kernel 与 exact-target Extension 分开，T7 在空 target set 下仍相关。报告不是
  平台 Evidence；缺失、unknown、输入漂移或未修订否决项不得以 `not_applicable` 掩盖。
- Runtime composition completeness disposition 对每项关注给出唯一分类、accepted owner 与 Contract/Application 边界；正负检查证明实现私有 service key、ScopeKey、plugin row、event listener、session log、configuration patch 或 execution-world object 不会成为 identity、authority、authorization、current state、Lease/fencing、compatibility 或 maturity shortcut。
- target Witness matrix 逐项绑定 BP02 accepted target PublicExtensionPort Profiles 中的成员及其由 accepted Blueprint 授权、Contract 编码的 applicable obligations，并只证明对应义务；每个 target 都包含 mandatory replacement/qualification，其他义务保持 Profile-specific。正负 Fixture 证明 Contract 没有发明/扩大 applicability，unknown/missing mapping fail closed，且 Profile/Witness 表不形成固定 enum。其他适用义务可包含多模态/模型选择 lineage、CapabilityInvocation/InvocationAttempt/CapabilityInvocationOutcome、Usage、telemetry correlation、隔离及 telemetry backend 故障隔离；非 target future capability 明确不阻塞 Freeze，也不借 TF00 取得正式支持或 Kernel 资格。
- 记录最终 BlueprintRevision、适用 ADR identities/Digests、Freeze 输入矩阵、分层 Witness、删减结果、评价矩阵、验证、独立架构审查、偏差和风险。只有无 authority gap 且审查无阻塞，BP05 才可 `accepted` 并允许规划 CT00。

## 停止条件

- 任一 BP00-BP04 未 accepted/漂移，或共享事实、Artifact、恢复、控制、用量存在重叠 owner。
- 受影响 Witness/freeze 结论所需的适用 TF00 报告缺失、过期、范围不符、`unknown`，
  或与 BP04 accepted 假设漂移时，停止该结论的闭合；不得以其他单元的 `pass` 推导通过。
  报告被当作平台 Evidence，或失败/否决尚未由精确上游 owner 的 accepted
  Blueprint/ADR Revision 或经授权移除假设处理时，停止 BP05 最终接受与 CT00。
  结论无关的 ProjectControl 准备工作只能在另行索引、授权且输入边界完整时继续。
- 任一 Witness 依赖完整场景 Module 或巨型单场景才能证明 Kernel；target 集合为空被用于取消或豁免 Kernel/Core 及其他 accepted Kernel obligation Witness；任一 target PublicExtensionPort Profile 缺 mandatory replacement/qualification 或双真实实现且不能删除/降级；测试必须依赖业务/生产流量或绕过安全闭包。
- target Witness 无法闭合 accepted Blueprint 授权、Contract 编码的 applicable obligations；或在对应义务适用时无法闭合多模态/模型选择 lineage、CapabilityInvocation/InvocationAttempt/CapabilityInvocationOutcome、Usage、telemetry correlation、隔离或 backend 故障不改变权威事实；或非 target future capability/删除配额被错误用来阻塞 Kernel Freeze。
- target PublicExtensionPort Profile 的 applicable obligations 未由 accepted Blueprint 授权而由 Contract/示例表自行发明或扩大，replacement/qualification 未被强制适用，unknown/missing applicability 未 fail closed，Profile/Witness 示例形成固定 enum/taxonomy，或除 mandatory replacement/qualification 外的一个 Profile 义务被外推为全部 target 的证明要求。
- compatibility qualification、minimum test admission、formal Module governance 无法形成有向依赖，或 Extension Freeze 直接激活 PublicExtensionPort。
- 执行/Workspace/Capability scope、Port/Profile identity、派发/恢复、资源/usage closure 可以绕过上游 Request/Decision/authorization/CAS/对账链。
- KernelFreezeGate 不精确消费八个 Gate 或冻结主体不完整；场景 Evaluation 仍阻塞 Freeze、替代 Kernel/Contract/Reliability/Security/Compatibility，或没有 ADR 决定 Freeze 后消费点。
- Contract 仍需决定事实 owner、权限扩大、终态或副作用重试语义，或必须创建 Contract/实现/超出所有权边界才能交付。
- Runtime composition 关注项缺少唯一处置/accepted owner，分类为 unknown/冲突，`implementation_private` 或 `post_freeze_deferred` 隐藏 accepted Kernel obligation，或任何 DI/plugin/event/config/runtime 私有对象必须成为平台事实才能成立。
- TF00 必须拥有架构事实、替代 Contract/Gate/Evidence/Application/可靠性/安全验收、成为 KernelFreezeGate/Evaluation，或 BP05 必须执行实现试验才能成立。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不修改 accepted BP00-BP04 或重写历史。

## 偏差

旧 TF00 v2 的 `2 pass / 5 unknown` 和结论无关 readiness 仍是保留的历史输入快照。
本次只同步后继可行性报告的当前选择、受影响单元与下一步；不改变 r24 意义、比较/否决标准、
本计划的 prospective Witness/freeze/Evaluation 设计或 canonical writer 边界。

## 剩余风险

- Blueprint 一致不等于 Contract 可执行；后继 Contract 可能暴露 Schema/状态机表达缺口。
- 双真实实现需要凭据、配额与环境成本；minimum test admission 不证明正式兼容、运维或生产成熟度。
- 当前可行性仅在锁定环境、候选、合成数据与有界操作中成立，不等于真实 target qualification、
  正式可靠性/安全/兼容证据或生产成熟度。输入漂移、待审结果或架构否决仍停止受影响结论。
- Evaluation 只覆盖锁定数据集/Profile，不能外推全部业务；解释性覆盖视角的组合、运行次数和共享 Fixture 仍待 accepted Blueprint 决定。
- BP02 target PublicExtensionPort Profiles 仍未决定；因此具体多模态与 async Witness 范围、telemetry 关联深度和 post-freeze 验收成本都不能提前视为 Kernel v1 承诺。
- 除 target PublicExtensionPort 固有的 mandatory replacement/qualification 外，其他 Profile-specific applicability semantics 仍待 accepted Blueprint 授权和 Contract 编码；未知/缺失映射将 fail closed，可能增加 Witness 拆分、Fixture 与审查成本。
