# BP05 Kernel v1 见证、冻结与后继 Evaluation 验收

## 状态

`planned`。等待 BP04 `accepted` 及其 accepted 累计 BlueprintRevision/适用 ADR identities 与 canonical Digests。

## 目标

聚合 BP00-BP04，形成可指导 Contract 的 Kernel v1 Blueprint Candidate、分层 Witness Matrix、Kernel Freeze 输入与架构完整性审查记录。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- accepted BP00-BP04 累计 BlueprintRevision及适用 ADR；每项共享事实只消费其唯一上游 owner，不在本切片重新定义。

## Scope

### 分层 Witness

- 建立六层 Witness Matrix。`Core`：admission、执行状态、事件、Artifact 基础闭环；`Multi-agent`：Spawn/Handoff、授权收缩、Context/Workspace、父子结果；`Extension`：target PublicExtensionPort 差异、受限测试、替换；`Recovery`：派发不确定性、幂等、Fencing、Checkpoint、迁移/对账；`Isolation-Security`：第二 BusinessApplication 及独立 ClientApplication/Tenant/Principal、Credential、网络/文件/进程/数据；`Settlement-Usage`：能力/平台用量、调整、关闭/重开和最终结算。
- 每层列出输入、唯一事实 owner、事实链、授权、故障、环境、预期结果、停止条件、Rollback 和跨层依赖；层可以引用一个或多个 WitnessScenarioRevision，但不要求新正式实体或单次运行覆盖全部层。
- 禁止单一巨型 Witness 以“被场景引用”证明大量候选的 Kernel 纳入。候选先通过 BP00 Kernel Admission 和责任 BP 审计；未覆盖项删除、降级、延后或 blocked。
- 只有 BP02 target Profile 要求两个实现/状态模型独立的 IndependentRealThinImplementation 和替换 Witness；DeterministicReferenceImplementation、StructuralIndependenceProbe 不计入两个真实实现。非目标保持内部、实验、移除或延后。
- Extension witness 消费 BP02 对 compatibility qualification、minimum test execution admission、formal Module governance 的分界；真实实现执行前锁定来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络/文件/进程、资源、测试流量、清理和证据，测试资格不得扩展到业务/生产。

### Freeze 与 Evaluation

- KernelFreezeGate 的前置 Gate 精确为 ContractArtifactGate、ApplicationDependencyLockGate、ApplicationBaselineGate、PlatformIntegrationGate、ExtensionFreezeGate、ReliabilityGate、SecurityGate、CompatibilityEvolutionGate 的 passed GateResult 与有效 EvidenceBundle/EvidenceManifest；冻结主体还绑定 ApplicationFacingContract、KernelBaselineRevision、QualifiedExtensionPortCandidate、target PublicExtensionPort、支持与升级策略。
- 场景/产品 EvaluationGate 不属于 Kernel Freeze 前置。建立不可替代的两层评价矩阵：Kernel 语义/架构、Contract、Reliability、Security、Compatibility；Freeze 后场景/产品的模型效果、任务质量、Artifact 正确性、端到端时延、模型/Tool 成本、人工接管和运维效率。
- 场景 Evaluation 锁定 EvaluationProfile、Fixture、Evaluator、模型、Prompt、AgentRuntime、ProviderBinding、环境、重复次数、随机性、方差、漂移、阈值和时延归因。BP05 ADR 决定其由场景、正式 Module 或 Production Readiness 路径中的哪个精确阶段消费，不发明新 Gate 类型或恢复为 Freeze 前置。
- 验证 CapabilityPort/Profile、Provider/Binding、Offering、Resolution、Invocation、Conformance、EvidenceManifest 的同一身份链；ExtensionPortQualificationDecision 只形成 Qualified candidate，KernelFreezeDecision 才激活 PublicExtensionPort。
- 将第二 BusinessApplication、四级 CapabilityScopeRef、Principal-private Skill、tenant MCP、Request/Decision actor/authorization/idempotency、cross-lineage 拒绝、配置撤销、资源回收、Outbox/Inbox/unknown 和 Usage closure/reopen 纳入对应 Witness，不重新拥有上游状态。
- 独立架构完整性审查只确认 BP00-BP05 输入无未决 authority gap并允许规划 CT00；它不是 Veronica GateResult。未决项必须明确阻塞 Contract，不得留给 Application 猜测。
- Kernel Freeze 后，formal Module 重新形成绑定同一 formal authority 的安装、启用、configuration active 与 activation 链；ProductionReadinessProfile 通过 FormalProviderActivationSetRevision 证明当前资格。测试 authority 不可复用，ProductionApprovalDecision 前不得承载生产流量。

## Non-goals

- 不创建 Contract Schema/OpenAPI/Fixture/ConformanceSuite/Manifest，不实现 reference/thin implementations、故障 Harness 或 Benchmark Runner。
- 不形成 Module admission、任何 GateResult、任务质量、性能、成本、可靠性、安全或生产成绩。
- 不选择完整 Browser、RAG、Workbench、Marketplace 或多区域模块，不复制 BP00-BP04 的事实/状态机。

## 所有权边界

- 状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- Blueprint：`spec/blueprint/06_KERNEL_V1_WITNESS_AND_EVALUATION.md`、`spec/blueprint/13_ARCHITECTURE_ACCEPTANCE.md`、`spec/blueprint/14_EXTENSION_FREEZE_GATE.md`、`spec/blueprint/README.md`、`spec/blueprint/DECISIONS.md`。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

- 六层矩阵逐项追溯到唯一 BP00-BP04 authority、输入、授权、状态、故障、证据和 Rollback；共享事实不复制，跨层依赖显式，候选产生删除/降级结果。
- Freeze matrix 精确绑定八个 Gate 的 passed 结果/有效证据及完整冻结主体；EvaluationGate 明确排除。Port/Profile/Provider/Offering/Invocation/Conformance/Evidence identity 链和 Qualified -> Public 激活边界无漂移。
- Extension test safety 全部 fail closed；target 双实现独立性和 replacement 覆盖明确，非目标不被双实现要求反向保留。
- Recovery 层覆盖 dispatch uncertainty、Outbox/Inbox、unknown、Fencing、Checkpoint/migration、reconciliation 和再次崩溃；Settlement 层覆盖来源、adjustment、deferred/closed/reopened 与 finalization，两层不可替代。
- Isolation 层覆盖跨 BusinessApplication/ClientApplication/Tenant/Principal、四种 MCP/Skill、Credential 与资源/数据路径；Core/Multi-agent 只覆盖各自最小义务。
- Evaluation evidence 为每个结论记录 owner、Profile、环境、阈值冻结时点、重复/方差、漂移、时延归因和禁止替代；ADR 给出唯一 Freeze 后消费点。
- 记录最终 BlueprintRevision、适用 ADR identities/Digests、Freeze 输入矩阵、六层 Witness、删减结果、评价矩阵、验证、独立架构审查、偏差和风险。只有无 authority gap 且审查无阻塞，BP05 才可 `accepted` 并允许规划 CT00。

## 停止条件

- 任一 BP00-BP04 未 accepted/漂移，或共享事实、Artifact、恢复、控制、用量存在重叠 owner。
- 任一 Witness 依赖完整场景 Module 或巨型单场景才能证明 Kernel；target 缺双真实实现且不能删除/降级；测试必须依赖业务/生产流量或绕过安全闭包。
- compatibility qualification、minimum test admission、formal Module governance 无法形成有向依赖，或 Extension Freeze 直接激活 PublicExtensionPort。
- 执行/Workspace/Capability scope、Port/Profile identity、派发/恢复、资源/usage closure 可以绕过上游 Request/Decision/authorization/CAS/对账链。
- KernelFreezeGate 不精确消费八个 Gate 或冻结主体不完整；场景 Evaluation 仍阻塞 Freeze、替代 Kernel/Contract/Reliability/Security/Compatibility，或没有 ADR 决定 Freeze 后消费点。
- Contract 仍需决定事实 owner、权限扩大、终态或副作用重试语义，或必须创建 Contract/实现/超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不修改 accepted BP00-BP04 或重写历史。

## 剩余风险

- Blueprint 一致不等于 Contract 可执行；后继 Contract 可能暴露 Schema/状态机表达缺口。
- 双真实实现需要凭据、配额与环境成本；minimum test admission 不证明正式兼容、运维或生产成熟度。
- Evaluation 只覆盖锁定数据集/Profile，不能外推全部业务；六层组合、运行次数和共享 Fixture 仍待 accepted Blueprint 决定。
