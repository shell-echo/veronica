# r36 Workspace 单次合并验收追溯

本表适用于 AgentRun 发起的一个精确 `merged` 操作。Context 管 Workspace 及 assignment，
Execution 管工作准入与执行限制，Resource Lifecycle 管资源键、Lease、holder Binding 及
使用准入。实际端点执行物理约束。各原 owner 保持独立，Workspace 合并端消费各自适用的当前输入。
[member11 验收原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md#L20) ·
[member02](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L192) ·
[member08](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md#L180) ·
[BP01 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L3952) ·
[BP04 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L3997)

工作阶段均为 `workspace`。每行的来源、原父和工作是一条双向直接关系。现有工作均为
`open`，原案例为 `not_executed`。后两列定义本组的验收预期和取证点。
[r36 来源](traceability/r36_bp05_remaining_sources.csv) · [原父](traceability/bp05_obligations.csv) ·
[当前处置](traceability/r36_bp05_remaining_disposition.csv) · [工作](traceability/r36_bp05_remaining_work.csv)

| member11 行 | 来源 | 原父 | 工作 | 预期行为与消费者 | 后继验证 |
|---|---|---|---|---|---|
| 22–27 | M11-U0006 | O-05-0316 | B5-W0269 | 每个原 producer 独立提供认证引用、当前性与本地事务。当前性未知时拒绝受影响的新准入，动作关口缺少必需证据时停止写入。 | 核 Context、Execution、Resource、BP03 与端点各自的 source、消费和缺失结果。 |
| 31 | M11-U0009 | O-05-0317 | B5-W0270 | Context 提交 pending，Resource 对此 pending 提交 allocation，Context 引用该 allocation 提交 active。运行中的 Run 先取得当次 Execution 准入，再取得当次 Lease 使用准入。全部独立 guard 有效且 CAS 和 fencing 允许时，Context 只消耗一次 assignment。每个 owner 经发布收敛自己的义务。 | 对照下方逐 owner 提交及消费成员，逐项断言精确引用、共同提交与失败回滚。将提交结果绑定到精确端点顺序。 |
| 32 | M11-U0010 | O-05-0318 | B5-W0271 | 激活竞争失败或崩溃且激活提交缺失时，Context 无活动 grant。已提交的 BP04 allocation 留为其 owner 的 orphan 义务。 | 在激活提交两侧注入故障，按恢复后事实区分未激活与已提交回放。 |
| 33 | M11-U0011 | O-05-0319 | B5-W0272 | Resource 使用权威 scope key 解析撤回后的生命周期。单独更换配置、载荷或 holder 后出现的新正向 journal 仍拒绝。 | 以权威已撤回 key 为对照，逐变体提交不同 journal。验证 remapping 仅走同键合法后继并收敛旧义务。 |
| 34 | M11-U0012 | O-05-0320 | B5-W0273 | 实际端点认证提交者及其到精确 Run ownership 和作用域的 Binding。Worker 标签、对象相等或 Runtime attempt 均不能单独通过。 | 正向核被授权的原 Binding，分别替换三类身份材料，断言无写入。 |
| 35 | M11-U0013 | O-05-0321 | B5-W0274 | 同一 Run 的 ownership 变更、外部 lineage、不同 purpose、贡献/目标 head/命令变更或 assignment 前驱过时均拒绝。 | 各字段单独漂移。核同键前驱比较及对隐式重绑、通配和新 expected-absence slot 的拒绝。 |
| 36 | M11-U0014 | O-05-0322 | B5-W0275 | 技术 allocation 与 assignment 有效时，实际合并仍按下方两组前置独立核当前授权与 Workspace 合并条件。 | 用同一正向 assignment 和 Lease 逐项检查拒绝、缺失与未知，核 head 保持原值及 assignment 未消耗。 |
| 37 | M11-U0015 | O-05-0323 | B5-W0276 | Execution 只在当次 running、ownership 匹配、祖先与 WorkOrder can-start 以及独立当前操作授权均允许时发行合并 work admission。 | 用同一正向技术 Lease 和历史 running cut 检查 waiting、suspending、suspended、closed 以及祖先或 WorkOrder 限制。单独检查授权拒绝、缺失和未知。 |
| 38 | M11-U0016 | O-05-0324 | B5-W0277 | WorkOrder authority key 决定 suspend 与 work admission 的序。限制先行拒新准入，准入先行保留在途义务。 | 分别检验两种本地提交次序与恢复，核执行限制和 outstanding 记录一致。 |
| 39 | M11-U0017 | O-05-0325 | B5-W0278 | Resource authority key 排序 Lease revoke 与 Lease-use admission。撤回先行拒新 use，准入先行保留原在途事实。 | 比较同键两序，核后续撤回不删除已记录准入和待收敛义务。 |
| 40 | M11-U0018 | O-05-0326 | B5-W0279 | Context authority key 排序 assignment 撤回与合并消耗。撤回先行保留 head，合并先行保留已提交消耗。 | 比较同键两序，核 Workspace revision、current slot 与 assignment 在失败及恢复后相符。 |
| 41 | M11-U0019 | O-05-0327 | B5-W0280 | 物理边界按实际顺序保留 fence 前已提交写入，拒绝 fence 后的旧写入和延迟包。缺失或部分端点确认时 fencing 保持未知。 | 在所有可写端点验证 scoped watermark、精确 generation/token、乱序和迟到写入，记录真实提交与确认顺序。 |
| 42 | M11-U0020 | O-05-0328 | B5-W0281 | 协调器已有正向 Lease 时，端点仍须证明执行当前 assignment 和 scoped fencing。任一不可证时阻止写入。 | 分别断开端点两项检查，并核实际动作入口失败闭合。 |
| 43 | M11-U0021 | O-05-0329 | B5-W0282 | Context 原子提交事实及发布意图。回复或投递丢失后保留原写入，合法的精确回放仅恢复历史。 | 在动作提交、回复及发布各边界注入故障。核恢复、当次读取授权、各 owner 幂等收敛及零第二次写入。 |
| 44 | M11-U0022 | O-05-0330 | B5-W0283 | 消失的已准入操作、含混清理或效果观察保留 unknown outstanding，禁止推断 absence、reuse、retry 或暂停完成。 | 分别检查操作失联、缺证与矛盾证据，保持原义务直至原 owner 明确收敛。 |
| 45 | M11-U0023 | O-05-0331 | B5-W0284 | active assignment、匹配的 Lease cut 或 scoped fence 均不能单独满足 full-tree old_owner_fenced 或 checkpoint。 | Execution 消费端逐个替代完整集合，断言缺任一必需证据时不完成暂停。 |
| 46 | M11-U0024 | O-05-0332 | B5-W0285 | 本组 grant 仅对受保护的 AgentRun 单次合并有效。其他 Workspace 操作、其他 profile、直接入口或非 AgentRun writer 各自适用其授权和动作边界。 | 单独改变操作、profile、入口和 writer，检查当前证明不可跨用。 |
| 47 | M11-U0025 | O-05-0333 | B5-W0286 | assignment 与两条 admission 归 Platform Governance。Kernel Core、公共 Port 和稳定承诺消费各自独立且适用的前置。 | 用 schema 或单次成功作替代输入时拒绝对应提升。 |
| 48 | M11-U0026 | O-05-0334 | B5-W0287 | 候选完整性、自测及仓库审查仅给出仓库证据。Blueprint 接受、Contract Conformance、物理 fencing、Gate、Application 与生产分别消费自己的正式证据。 | 逐类核验仓库证据无法充当正式前置，缺证时保留待验状态。 |

## 各 owner 的提交及消费成员

- Context 共同提交 pending revision、请求幂等和发布意图，绑定精确将执行的操作及 Resource
  前驱或有依据的 expected absence。Resource 消费 pending 并在原键发行 lifecycle decision、
  Lease、holder Binding、generation 和 token。Context 激活引用该 allocation、Lease 和
  Binding，保留原 operation bounds，核当次 Workspace、assignment、Run eligibility 与 ownership。
- Execution 在 WorkOrder authority key 记录一条针对同一 assignment/operation 的准入、
  outstanding 和耐久发布，引用原 assignment source 和当次执行来源。Resource 随后在其
  自有键绑定同一 execution admission、active assignment 和 command，核精确正向 Lease、
  generation、token、scope、Binding、holder 及独立当前授权。重放只恢复各自历史准入。
- Context 在一次授权的 `merged` 事务共同提交 merge revision、Workspace current slot、
  `consumed` assignment、请求幂等 claim、因果准入引用及发布意图。CAS 败者保留原 head
  且无成功消耗。Context 按精确准入发布 completion/nonapplication，Execution 和 Resource
  各自幂等收敛自己的 outstanding。提交后崩溃保留已提交事实和发布意图。
  [三段提交](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L220) ·
  [两条准入](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L246) ·
  [合并与收敛](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L294)

实际写入时，执行端独立核适用的 BP03 当前 grant、policy、approval、credential、purpose、
sharing 和 data handling，并核提交者、两条准入和物理端点顺序。Context 单独核 Workspace
head/CAS、coverage 与 merge policy。按受影响阶段逐项注入拒绝、缺失和未知，断言对应的
Execution work admission、Resource Lease-use admission 或实际写入被阻止。某个后继失败时，
原 owner 明确收敛或保留已准入的 outstanding，保持原始记录。
[动作关口与独立谓词](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L270)

## 可复用的候选验证及当前缺口

W28 指定 Scope 候选直接锁 r28、消费原 Context r27，后继候选沿既有 launcher 继承
输入。下列测试定位已有候选断言，迁移需按 r36 精确锁和相同场景重验。Resource
completion 候选还含 r29 范围，其 Workspace use 收敛路径保留上游锁。
[候选处置](CANDIDATE_DISPOSITION.md) ·
[Resource completion 范围](../../spec/contract/candidates/resource_completion_v1/README.md)

| 边界 | 已有候选断言 | 当前必需工作 |
|---|---|---|
| BP04 scope、Context pending、BP04 allocation、Context active | 旧候选核同键竞争、原 pending 与 holder、当前来源及激活前后故障。见 [scope](../../spec/contract/candidates/workspace_resource_scope_v1/tests/test_workspace_scope.py#L199)、[pending](../../spec/contract/candidates/workspace_pending_v1/tests/test_pending.py#L426)、[allocation](../../spec/contract/candidates/workspace_allocation_v1/tests/test_allocation.py#L220) 和 [active](../../spec/contract/candidates/workspace_active_v1/tests/test_active.py#L409)。 | C3 核精确前驱或权威 absence、独立可验证 issuer/current、实际 actor 和 holder 来源。C4 按原 owner 迁移三段提交与同键 orphan 路由。 |
| Execution work admission 与 BP04 Lease-use | 旧候选在各自完整本地 journal 中核限制先行与准入先行，并保留已准入义务。见 [Execution](../../spec/contract/candidates/workspace_work_v1/tests/test_work.py#L310) 和 [Resource](../../spec/contract/candidates/workspace_use_v1/tests/test_use.py#L292)。 | C3 明确当次完整 WorkOrder/Run/祖先、原限制水位、有界授权及精确 Lease/current 输入。C4 接同 owner 唯一生命周期写入入口。 |
| Context 合并、撤回与本地 fence 顺序 | 旧候选核精确当前 assignment、work/use 引用、独立否定和本地 fault 窗口。测试显式检查 `physical_fenced=False`。见 [合并](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L169)、[本地 fence 顺序](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L276)、[谓词](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L332) 和 [故障](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L473)。 | C3 定义受保护消费对活跃 assignment、两条准入、BP03 与端点顺序证据的绑定和未知语义。C4 在 B05 原 Context 事务归并合并消耗与同键撤回。实际端点认证、跨进程持久性及所有端点安装/覆盖证据由对应实现与验收提供。 |
| 历史读取与义务收敛 | 旧候选检查受保护的历史读取、提交后重放、双路发布的部分故障及各自精确结算。见 [读取](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L363)、[回放](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L443)、[发布](../../spec/contract/candidates/completion_publication_v1/tests/test_completion.py#L425)、[Execution 结算](../../spec/contract/candidates/execution_completion_v1/tests/test_settlement.py#L84) 和 [Resource 结算](../../spec/contract/candidates/resource_completion_v1/tests/test_completion.py#L84)。 | C3 核 Context 原 completion/nonapplication 引用对 Execution 与 Resource 各自的精确消费。C4 将 B16 双路转交归并至 Outbox/Inbox，B04 在 Execution 归并 work 义务结算，B15 按 C29 路由在 Resource 归并 use 结算及独立 orphan 保留。C6 验完整同版重试，实际验收核持久化、投递与恢复。 |

C3 接续优先锁定原 Context assignment、Execution work admission 和 Resource Lease-use 对同一
merge 的精确引用与失败关系，再编码端点可消费的顺序输入及对应反例。每个实际端点的认证、
fence acknowledgement 和明确的未知效果保持独立验收。正式场景按完整同版 Conformance 的
输入推进。 [CT535](../CT535_R36_WORKSPACE_WRITER_CASE_TRACE.md) ·
[全域退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)

[CT536](../CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md) 对 O-05-0317、O-05-0321
及 O-05-0329 增加有限机器校验。比较三条独立选定的原引用、合并和 Lease 精确边界，
以及受当前读取准入约束的历史回放。

[CT537](../CT537_R36_WORKSPACE_ENDPOINT_ORDER.md) 对 O-05-0327 及 O-05-0328 核
选定范围内各端点的合成安装确认、当前动作顺序，以及单端点较早提交的历史回执。

[CT538](../CT538_R36_WORKSPACE_MERGE_PRECONDITIONS.md) 对 O-05-0322 及 O-05-0328
比较同一次合并的最终 OAD、独立谓词、Context head/coverage/merge policy
及端点顺序。合成校验范围及实际来源缺口见计划。

[CT539](../CT539_R36_WORKSPACE_HANDLING_COVERAGE.md) 对 O-05-0322 及 O-05-0328 增加
选定表示、目的地、环境及每个贡献 cut 的有序分类覆盖比较。实际来源及分类原证据待验。

[CT540](../CT540_R36_WORKSPACE_HANDLING_PREDICATES.md) 对同两项原父补适用原谓词、同一
分类覆盖及有据拒绝与未知的比较。原规则选择、来源证明和真实动作证据仍待各 owner 验收。

[CT541](../CT541_R36_WORKSPACE_CONTENT_SAFETY.md) 对同两项原父核适用 `ContentSafetyDecision`
的 `satisfied` 结果、同一分类覆盖，以及三项原决定和各自切点的精确绑定。

[CT542](../CT542_R36_WORKSPACE_CONTENT_SAFETY_CURRENT.md) 对同两项原父核 BP01 原角色、
指令优先级、动作时间和 Content Safety 决定头的独立观察。

[CT543](../CT543_R36_WORKSPACE_SAFETY_SOURCE_READS.md) 对同两项原父加两条独立受保护
读取及返回证据的比较。实际来源服务和动作事务仍待验。

[CT544](../CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md) 对同两项原父核 Content Safety
当前头的持久提交、精确替换及合并端受保护读取，另交叉追溯六项 BP03R3 决定纪律工作。

[CT545](../CT545_R36_WORKSPACE_CONTEXT_SOURCE_TRACE.md) 核对 BP01 贡献切点、治理头、
角色及优先级与本组验收的原文及工作关系。后继需把 BP01 查询取得的原事实接入受保护读取，
并在已选环境与实际动作关口验证。

[CT546](../CT546_R36_WORKSPACE_CONTEXT_DISCLOSURE.md) 在限定配置核同一次 BP01 受保护响应
提供的有序贡献、源治理头、角色及优先级。组合入口仍独立核目标治理头、各项合并前置和端点观察。

[CT547](../CT547_R36_WORKSPACE_CONTEXT_SOURCE_STORE.md) 将扩展披露接到可重开的本地来源。
已准入披露的切点须等于持久快照中的唯一当前切点，载荷须通过摘要和逐记录检查。
目标环境原服务和实际动作关口继续单独验收。

[CT548](../CT548_R36_WORKSPACE_SOURCE_CURRENT_RECHECK.md) 在扩展披露路径分别复读 BP01 和
Content Safety 原库。合并前置的正向比较要求两份当次签名和原读准入仍有效。

[CT549](../CT549_R36_WORKSPACE_ENDPOINT_AUTHORITY_CHECKS.md) 在该组合入口核原 holder Binding、
三份准入及端点的认证与顺序。当次证明各自绑定该动作。实际端点读取和写入按对应阶段验收。

[CT550](../CT550_R36_WORKSPACE_CONTEXT_MERGE_COMMIT.md) 对 O-05-0326 和 O-05-0329
限定一个 Context 本地提交。写事务内核当前 head 和 assignment 及 CT549 前置，
序列化同键撤回，保留提交成员和发布意图。历史回放走独立读取准入。

[CT551](../CT551_R36_WORKSPACE_LOCAL_FENCE_ORDER.md) 对 O-05-0327 和 O-05-0328
在同一 SQLite 写边界核一个端点的安装和待提交动作。持久较新水位阻止延迟动作，
较早提交可继续通过原历史读取准入恢复。全作用域物理安装和跨端点约束待实证。

[CT552](../CT552_R36_WORKSPACE_COMPLETION_SETTLEMENT.md) 对 O-05-0329 和 O-05-0330
用各自授权的 Context 持久读取核 Execution 与 Resource 的精确原准入。各方分别
提交结算、最终回执、来源水位和后继发布意图。Context 提交依据缺失或不匹配时，
原对应义务保留。真实发布、投递与原 owner 生命周期归后继验收。

[CT553](../CT553_R36_WORKSPACE_DELIVERY_EVIDENCE.md) 对 O-05-0329 和 O-05-0330
核两条路由上的原 Context 消息、独立发布观察和接收观察。入账前故障保留接收尝试，
入账后仅恢复原回执。实际传输和原 owner 生命周期继续取证。

[CT554](../CT554_R36_WORKSPACE_PUBLICATION_RECEIPTS.md) 对 O-05-0329 和 O-05-0330
核发布确认的独立 append、未知及冲突知识、丢响应后从本地收件文件恢复，以及
Inbox 和业务结算各自消费其原证据。

[CT555](../CT555_R36_WORKSPACE_DELIVERY_CHECKPOINT.md) 对 O-04-0612 和 O-05-0330
核独立检查点对发布日志的精确绑定。旧快照或两库提交不一致时阻止受影响复用，
已提交的最终回执仍按消费方的独立历史准入读取。真实恢复授权、操作记录和所有
受影响权威的收敛仍需后继验证。

[CT556](../CT556_R36_WORKSPACE_CONTEXT_OUTBOX.md) 对 O-04-0055 至 O-04-0071 和 O-05-0329
核 Context 提交中一条选定 Outbox 的精确字段、原子写入、发布读取准入和尝试绑定。
分别运行 Execution 与 Resource 目的地的有限组合。两路同源的完整发布、实际传输和
各 owner 的真实生命周期仍待验收。

[CT557](../CT557_R36_WORKSPACE_OUTBOX_DESTINATIONS.md) 对 O-05-0317、O-05-0329 和 O-05-0330
核一条 Context Outbox 绑定两条精确原准入及目的地。两路以同次合并为源分别发布、收件和
结算。一路缺失保留其原义务，另一方可以结算。目标环境的原证据和完整故障收敛继续取证。

[CT558](../CT558_R36_WORKSPACE_DELIVERY_OBSERVATIONS.md) 对 O-04-0074、O-04-0081、O-04-0092、
O-05-0329 与 O-05-0330 核精确传输、确认和收件观察。两路载荷经过本机独立进程写入 SQLite。
一次收件进程在提交后退出，后续以原观察绑定核回执和各自结算。真实发行方和读取授权、
目标环境故障域以及各 owner 生命周期继续取证。
