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
| 22–27 | M11-U0006 | O-05-0316 | B5-W0269 | 每个原 producer 独立提供认证引用、当前性与本地事务。合并端核实物理执行顺序，缺必需证据则阻止写入。 | 核 Context、Execution、Resource、BP03 与端点各自的 source、消费和缺失结果。 |
| 31 | M11-U0009 | O-05-0317 | B5-W0270 | Context 提交 pending，Resource 对此 pending 提交 allocation，Context 引用该 allocation 提交 active。运行中的 Run 先取得当次 Execution 准入，再取得当次 Lease 使用准入。全部独立 guard 有效且 CAS 和 fencing 允许时，Context 只消耗一次 assignment。每个 owner 经发布收敛自己的义务。 | 观察同一操作因果链、本地原子提交成员、逐 owner 发布与重放，将动作结果绑定到精确端点顺序。 |
| 32 | M11-U0010 | O-05-0318 | B5-W0271 | 激活竞争失败或崩溃且激活提交缺失时，Context 无活动 grant。已提交的 BP04 allocation 留为其 owner 的 orphan 义务。 | 在激活提交两侧注入故障，按恢复后事实区分未激活与已提交回放。 |
| 33 | M11-U0011 | O-05-0319 | B5-W0272 | Resource 使用权威 scope key 解析撤回后的生命周期。单独更换配置、载荷或 holder 后出现的新正向 journal 仍拒绝。 | 以权威已撤回 key 为对照，逐变体提交不同 journal。验证 remapping 仅走同键合法后继并收敛旧义务。 |
| 34 | M11-U0012 | O-05-0320 | B5-W0273 | 实际端点认证提交者及其到精确 Run ownership 和作用域的 Binding。Worker 标签、对象相等或 Runtime attempt 均不能单独通过。 | 正向核被授权的原 Binding，分别替换三类身份材料，断言无写入。 |
| 35 | M11-U0013 | O-05-0321 | B5-W0274 | 同一 Run 的 ownership 变更、外部 lineage、不同 purpose、贡献/目标 head/命令变更或 assignment 前驱过时均拒绝。 | 各字段单独漂移。核同键前驱比较及对隐式重绑、通配和新 expected-absence slot 的拒绝。 |
| 36 | M11-U0014 | O-05-0322 | B5-W0275 | 技术 allocation 与 assignment 有效时，实际合并仍独立消费授权、sharing、Credential、coverage 及合并策略。任一拒绝即阻止写入。 | 用同一正向 assignment 和 Lease 单独否定或移除各项必需谓词，核 head 及 assignment 未消耗。 |
| 37 | M11-U0015 | O-05-0323 | B5-W0276 | Execution 只在当次 running、ownership 匹配、祖先和 WorkOrder can-start 均允许时发行合并 work admission。 | 用同一正向技术 Lease 和历史 running cut 检查 waiting、suspending、suspended、closed 以及祖先或 WorkOrder 限制。 |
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
| Context 合并、撤回与本地 fence 顺序 | 旧候选核精确当前 assignment、work/use 引用、独立否定和本地 fault 窗口。测试显式检查 `physical_fenced=False`。见 [合并](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L169)、[顺序](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L276)、[谓词](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L332) 和 [故障](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L473)。 | C3 定义受保护消费对活跃 assignment、两条准入、BP03 与端点顺序证据的绑定和未知语义。实际端点认证、跨进程持久性及所有端点安装/覆盖证据由对应实现与验收提供。 |
| 历史读取与义务收敛 | 旧候选检查受保护的历史读取、提交后重放和 Resource 单独结算，保留 orphan。见 [读取](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L363)、[回放](../../spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py#L443) 和 [结算](../../spec/contract/candidates/resource_completion_v1/tests/test_completion.py#L84)。 | C3 核 Context 原 completion/nonapplication 引用对 Execution 与 Resource 各自的精确消费。C6 验完整同版重试、真实验收阶段核实际持久化、投递与恢复。 |

C3 接续优先锁定原 Context assignment、Execution work admission 和 Resource Lease-use 对同一
merge 的精确引用与失败关系，再编码端点可消费的顺序输入及对应反例。每个实际端点的认证、
fence acknowledgement 和明确的未知效果保持独立验收。正式场景按完整同版 Conformance 的
输入推进。 [CT535](../CT535_R36_WORKSPACE_WRITER_CASE_TRACE.md) ·
[全域退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)
