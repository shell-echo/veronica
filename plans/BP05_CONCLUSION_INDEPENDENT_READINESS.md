# BP05 conclusion-independent ProjectControl readiness

## Status and bounded result

`accepted / reviewed-route-closed`。本切片由仓库所有者授权，只形成 BP05 的结论无关准备材料。它没有
Blueprint canonical writer，不能接受 BP05、规划 CT00 或把 TF00 的未知项改为通过。
本切片只有 **1 个宏观步骤**：完成下列三张准备表、验证、独立 exact-Commit 审查和收口；
审查修正若仍在同一所有权范围内，不增加步骤。本步骤已完成，剩余 **0 个宏观步骤**。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [BP05 当前计划](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) 与本计划。
- 当前 selected accepted Blueprint r24：`veronica-blueprint-kernel-v1-revision-0024`，
  Blueprint Digest `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，
  authority `veronica-repository-owner`，AcceptanceRecord
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / Digest
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
  以下引用的 `00`、`01`、`02`、`03`、`04`、`05`、`06`、`08` 均为此 [r24 package](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/README.md)
  中的成员；精确语义以其 accepted 内容和适用 ADR 为准。
- 当前已审查 TF00 v2 [REPORT](../feasibility/tf00/REPORT.md) Digest
  `sha256:75e704d14f8cb1f7520e385aec5d843051fd7a34c09e9d53331a2d9f3e6530a4`、
  [REPORT_INPUTS](../feasibility/tf00/REPORT_INPUTS.json) Digest
  `sha256:b78537b79c9fcf3af3948a28ff8da31c11b394aed19393cabd9a946661ab22f6`、
  [TF00_RESULT](../feasibility/tf00/TF00_RESULT.json) Digest
  `sha256:d11e6fa7304cf4a55dba29e22f9bdf79911cb74ff6e359e5a9a22c738655c6f7`。
  当前 `T1/T4=pass`，`T2/T3/T5/T6/T7=unknown`，`tf00_state=blocked-terminal`，
  `bp05_authorized=false`。报告只提供非权威可行性输入。

本文简写的可核对来源为 r24 的
[`00` architecture baseline](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/00_ARCHITECTURE_BASELINE.md)、
[`01` fact ownership / Kernel admission / Witness boundary](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)、
[`02` execution / Workspace / recovery](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)、
[`03` Capability / Provider](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)、
[`04` authorization / Credential](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)、
[`05` BP03R1 technical usage / settlement](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md)、
[`06` BP03R2 data / export governance](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)
及 [`08` reliability / T1-T7](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)。

## Scope and ownership boundary

可写路径恰为本计划、`plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`、
`plans/README.md`、`STATUS.md`。r24、TF00、Blueprint、Contract、Application、Module
和其他路径只读。下表是 Repository readiness 检查清单，不是新的 Blueprint/Contract
类型、Witness enum、Gate/Evidence、技术选型或运行结果；其中 owner 名称只引用 r24。

## Layered Witness structure, without blocked conclusions

每一行是解释性覆盖视角，可由未来一个或多个精确 WitnessScenarioRevision 覆盖；不能
以单一场景引用替代每项 Kernel admission 与事实链证明。未来正式成员、适用义务、
Fixture、运行次数、阈值及 Evidence 只能由 accepted Blueprint 与后继 Contract 决定。

| 覆盖视角 | accepted owner 和结构性事实链 | 后继需要绑定的输入、观察与停止点 | 当前受影响单元 |
|---|---|---|---|
| Core | `01` Admission/Execution/Dispatch/Artifact/Accounting/Authorization 各逻辑 authority；BP01 执行与 Context、BP02 Capability 与 Artifact、BP03 授权、BP03R1 `05` 用量/结算、BP04 publication/application。 | 精确 intent/grant、lineage、source cut、WorkOrder、AgentRun、Invocation/Attempt/Outcome、PlatformEvent、Artifact 或明确无 Artifact、usage closure 或明确未决；逐环检查授权、故障、回滚与不可由 telemetry/private state 替代。 | T1 publication 支持仅非权威；T5 Kernel portability、T7 observability 相关单元仍 blocked。 |
| Multi-agent | BP01 Execution/Context Authority，BP03 Authorization Authority；`01` 的 parent/child 与 source-cut 边界。 | 绑定 Spawn/Handoff、父子状态、授权收缩、Context/Workspace 分支和合并、结果传播、拒绝跨 lineage；缺失当前授权或源切片即停。 | 与 T2 recovery、T6 Workspace 隔离相关的结论 blocked。 |
| Recovery | BP01 checkpoint/source cut 与 client observation；BP04 dispatch knowledge、Outbox/Inbox、Lease/fencing、delivery/reconnect。 | 绑定 crash/wait/cancel/migration、可能已派发、幂等与对账、再次崩溃；private workflow history 或 session cursor 不能作 authoritative watermark。 | T2、T3 的 BP01/BP04 单元及 T4 的非权威支持分开消费。 |
| Isolation-Security | BP03 `04` authorization/Credential；BP03R2 `06` data policy；BP01 Workspace；BP04 Resource Lifecycle Authority。 | 第二 BusinessApplication、独立 ClientApplication/Tenant/Principal、Credential、网络/文件/进程和 Sandbox Lease/cleanup/destroy；过期 token、跨 lineage 或清理不明即停。 | T6 三个 owner 单元 blocked。 |
| Settlement-Usage | BP03R1 `05` Usage/Settlement Accounting Authorities，BP04 `08` Accounting Application Executor 与 dispatch convergence。 | TechnicalUsageEntry 来源、late usage、调整、关闭/重开、最终结算或明确未决；不能从 telemetry 或 timeout 推导零用量。 | T3 late-usage 单元 blocked；T4 仅给对账非权威支持。 |
| Extension | BP00 `01` 保留 Kernel/Extension 高层边界；BP02 `03` 拥有 Capability/Provider 与 accepted exact target Port/Profile 语义；BP05 拥有 exact WitnessScenarioRevision、portability/structural-independence 及 target Witness evidence。 | 先锁每个 target 的精确 Profile 与 applicability；mandatory replacement/qualification 要两个独立真实 thin implementation；其他模态/usage/security/observability 只按该 Profile 的 accepted 义务适用。缺失映射 fail closed。 | T5 Kernel portability 与 exact-target Extension qualification 分开 blocked；目标集合若为空，仅后者无成员。 |
| Cross-cutting observability | BP04 `08` Observability Policy Authority，BP03R2 `06` redaction/export/data governance，BP03R1 `05` usage accounting；telemetry 没有 domain fact writer。 | 绑定 correlation、采样/不导出、redaction、export failure 不改执行、one-way usage projection；原始 fact/recording 与 telemetry 分层。 | T7 仍 blocked，包括 target set 为空的情形。 |

每个视角的 Contract 候选只能编码对应 accepted owner 已授权的语义；Application
只消费锁定契约。各视角之间复用事实引用，不复制 writer。结构表本身不能给出 Witness
通过、Kernel Freeze 输入有效性或场景 Evaluation 结论。

## TF00 consumption matrix

本表每一行只消费上面唯一的当前 TF00 v2 report。`pass` 不证明架构、Gate 或成熟度；
`unknown` 既不是失败也不是豁免。比较标准和否决条件来自 r24 `08` T1-T7 表，
观测结果来自该 report；任一输入失效时相应单元停止消费。

| 假设 | 当前报告观测、比较/否决边界 | 对应 BP05 单元与 owner | 当前可用结论 |
|---|---|---|---|
| T1 | PostgreSQL 18.6 三次声明运行通过；比较 source+Outbox 原子性、响应丢失、重复投递和 receipt；mutable truth/无法收敛/必须重复副作用是否决。 | BP04 durable publication/Inbox；source fact 仍由其各自 owner 写。 | `pass`，只能作为对应 Witness 设计的非权威支持。 |
| T2 | 无 admitted Temporal candidate、无 run；比较 wait/skew/pause/cancel/crash/migration 的可导出 watermark；private history 成权威或绕过 lifecycle/fencing 是否决。 | BP01 recovery/checkpoint 与 BP04 lifecycle/fencing/migration 分开。 | `unknown`；两个受影响结论 blocked。 |
| T3 | streaming route 在 run 前终止；比较断线、stop/cancel、late usage、partial/final/resume 收敛；ownership 不可证明或恢复重复效应是否决。 | BP01 client-visible state/outcome/snapshot/event；BP03R1 late usage/settlement；BP04 delivery/gap/cursor/reconnect，三个单元分开。 | `unknown`；三个受影响结论 blocked。 |
| T4 | PostgreSQL 18.6 三次声明运行通过；比较 possibly-dispatched 证据与唯一 reconciliation successor；需要 blind retry 是否决。 | BP04 dispatch uncertainty/reconciliation。 | `pass`，仅非权威支持；不替代正式恢复 Witness。 |
| T5 | Provider pair 未执行；比较两个 materially different implementation 的同一 normalized boundary；private object 泄漏或仅换 endpoint/model 名称是否决。 | Kernel 单元：BP00 `01` 高层边界 + BP05 exact scenario/portability/structural-independence evidence；target 单元：BP02 `03` 每个 exact accepted Port/Profile/Provider 语义 + BP05 replacement/qualification Witness evidence。 | `unknown`；Kernel 单元 blocked；target 单元逐成员 blocked，空集合不解除 Kernel 阻塞。 |
| T6 | 四个 candidate summary 中成熟候选未满足 pass rule；比较 Lease/fencing、文件/网络/Credential、destroy/reconnect/crash；stale token、清理不明或绕过授权是否决。 | BP01 Workspace；BP03 Credential/isolation；BP04 Resource Lifecycle Authority 的 Sandbox Lease/activation/cleanup/destroy/recovery，三个单元分开。 | `unknown`；三个受影响结论 blocked，reference pass 不提升成熟候选。 |
| T7 | 官方稳定版无匹配 Darwin arm64 native asset，执行停在 pre-admission；比较 correlation、wait/resume/callback、sampling、redaction/no-export、export isolation、one-way usage；model-specific 必需字段、绕过策略、export failure 改执行或 telemetry 成 usage authority 是否决。 | BP04 `08` Observability Policy、BP03R2 `06` Data/Export Governance 与 BP03R1 `05` Usage Accounting 边界。 | `unknown`；vendor-neutral observability 结论 blocked，target set 为空仍相关。 |

当前没有可据此标为 `not_applicable` 的未知单元。将来只能在独立授权和精确当前报告
下按 accepted applicability 消费新的正向输入；失败/否决必须返回精确上游 owner
形成 accepted Blueprint/ADR revision 或明确移除假设，不能被另一份正向报告覆盖。

## Runtime composition classification

分类仅供本次 Repository 审计，逐行唯一；将语义义务与实现机制拆开后，不要求
同一关注点只有一个混合标签。`accepted_covered` 表示 r24 已有架构 owner，并不表示
实现或验证通过；`implementation_private` 无独立平台事实/兼容承诺。当前无
`post_freeze_deferred` 行：不能把已接受的 Kernel 义务以推迟名义移走。也未发现必须
在本范围内宣告 `upstream_revision_required` 的语义缺口；若后继需要新增 owner 或
平台 identity，必须停下并回到对应 BP00-BP04 owner。

| 精确关注点 | 唯一分类、accepted 来源/owner | Contract/Application 边界与停止条件 |
|---|---|---|
| source fact + Outbox、Inbox claim/receipt、event append/cursor/gap/replay | `accepted_covered`；`01` cross-context pattern 与 BP04 `08` publication/platform event owner。 | Contract 仅编码 accepted durability 和因果语义；Application 可选 transport。不能用 live hook 或 listener 成功取代 durable intent/receipt。 |
| in-process live hook、event listener、event bus 对象 | `implementation_private`；`01` private mechanism/Telemetry exclusion，BP04 `08` 不授予其事实 writer。 | Application 内部可替换；若要成为 current state、official delivery 或 compatibility identity，即停止并返回 BP04/BP00。 |
| ProviderBinding 生命周期、exact Port/Profile、scope、不可变配置引用与授权激活 | `accepted_covered`；BP02 `03` Capability Governance/Lifecycle，BP03 `04` 授权边界。 | Contract 只编码 accepted identity/decision；进程、配置文件、网络或 credential 的存在不能激活 binding。 |
| DI activation order、scoped registration/lifetime、service key、plugin registry row 与 local config patch | `implementation_private`；`00` role/topology、`01` Adapter-private audit。 | Application 可选实现；不能成为 ProviderBindingRef、ScopeRef、authority、Lease 或 compatibility 的来源。若需求迫使此类 promotion，即停并返回 BP00/BP02/BP03。 |
| Capability Definition/Provider/Consumer 的规范 identity、eligibility/applicability 与 invocation/dispatch | `accepted_covered`；`01` Capability Governance/Dispatch，BP02 `03` exact Port/Profile/Provider refs。 | 后继 Contract 只编码 accepted normalized boundary；实际 registry/consumer lookup 可变，presence/discovery 不推导 permission/dispatchability。 |
| Workspace immutable source cut/merge、recovery checkpoint，Sandbox Lease/fencing/cleanup，Credential scope | `accepted_covered`；BP01 `02`、BP03 `04`、BP04 `08` 分别拥有。 | Contract 分别编码各 owner 的语义；Application 可组合 filesystem/process/container。私人文件、session、container ID 不作 source cut、Lease 或授权事实。 |
| ControlPlane/Worker/Gateway 进程拓扑、RuntimeSession/WorkflowHistory、thread/pod/VM/container ID | `implementation_private`；`00` roles 与 `01` Kernel Admission Matrix。 | Application 可拆分/组合；若要求这些 ID 或 private history 成平台 current/identity/fencing/compatibility，停并交 BP00 及相应 BP01/BP04 owner。 |
| Observability policy 与 telemetry-to-usage 单向边界 | `accepted_covered`；BP04 `08` policy，BP03R2 `06` Data/Export Governance，BP03R1 `05` Usage Accounting；telemetry 无 domain writer。 | Contract 可编码 policy/归一化关联；Application 可选 exporter/backend。T7 未知仍阻塞相应 BP05 结论。 |
| telemetry backend、trace span、session log、exporter callback | `implementation_private`；`01` information layers 与 BP04 `08` telemetry non-authority。 | 只能提供观察；不得改变 execution、usage、authorization 或作为 Witness/Gate 通过的捷径。 |

负向检查：service key、ScopeKey、plugin row、event listener、session log、configuration
patch、`ExecutionWorld` 对象、framework workflow ID、container ID 均不能仅凭存在变成
平台 identity、事实 writer、授权、current state、Lease/fencing 或兼容承诺。若任何
`accepted_covered` 行仅靠这些私有对象才能成立，此分类即无效并停止 BP05 writer。

## Non-goals

- 不修改 Blueprint/Contract/Application/Module/TF00，不执行、重试、下载、安装、联网、
  读取凭据或启动 runtime。
- 不选定 Cordis、DI container、plugin framework、event bus、registry、配置格式、
  workflow engine、Sandbox 或名为 `ExecutionWorld` 的新平台对象。
- 不关闭五项 unknown、形成正式 Witness/Fixture/Gate/Evidence、Kernel Freeze、
  场景 Evaluation、技术选型、成熟度或 BP05 canonical writer 授权。

## Validation and review

- 对完整 trusted tuple 运行 r24 accepted-consumption verifier，运行 TF00 portable report
  verifier 与 23 项 report tests；核对七项 disposition 和三个 report Digests。
- 对照 accepted r24 `00/01/02/03/04/05/06/08` 检查结构、各 owner 分离、T1-T7
  一一映射、runtime 分类唯一性和负向检查。
- 核对四路径 allowlist、相对链接、UTF-8/LF/final LF、尾随空格、`git diff --check`
  与 candidate `git show --check`。
- 未参与写入的 reviewer 审查精确 candidate Commit；blocker/major 未关闭即保持
  `blocked`，不得把本准备材料当作 BP05 writer dispatch。

最终四路径交付的独立审查为 `0 blocker / 0 major / 0 minor`。r24 accepted-consumption、
TF00 portable report verifier、23 项 report tests、
四路径范围、格式/新增链接和 Git diff/Commit 检查均通过。审查只接受本 ProjectControl
准备材料，不证明 BP05 Witness、技术可行性或平台成熟度。

## Stop conditions

输入 Digest/accepted status 漂移、任一 owner 映射无法由 r24 支持、T1/T4 被提升为
架构权威、T2/T3/T5/T6/T7 被当作通过/豁免、缺失 applicability 被填成
`not_applicable`、private 对象被提升为事实/授权/兼容、需要四路径外写入或 reviewer
留下 blocker/major，均立即停止受影响结论。保留可审查 diff 和精确恢复条件；
不自动增加阶段。

## Rollback

提交前只撤销本切片四路径差异；提交或被下游消费后通过新显式修订切片回滚，
不修改 accepted r24、TF00 或重写共享历史。

## Deviation

本次没有偏离 accepted r24 或已审查 TF00 disposition。T5 的 BP05 Witness evidence
owner、BP03R1 用量和 BP03R2 数据治理 owner 均按 accepted r24 区分。现有 BP05 计划
是 planned；本材料只把其已允许的结论无关准备工作落实为可检查的结构和分类，
不改变停止边界。

## Remaining risk and next action

五项 TF00 unknown 及其受影响结论仍未关闭；具体 target Profile、applicability、
Witness 分解/运行成本和实现依赖仍需后继 accepted 输入及独立验证。runtime 分类是
架构审计而非实证；后续 Contract 表达或 Application 组合若暴露 owner 缺口，须回到
精确 BP00-BP04 owner。完成本切片后，下一步应先解决五项受影响结论的可用输入和
精确 owner，再判断是否能另行索引 BP05 canonical candidate；不能直接进入 CT00。
