# CT549 r36 Workspace 合并端点的权威输入复验

`accepted`（有限 C3）。接续 CT548，在一个 AgentRun 单次合并的前置比较末段，
核原提交者、holder Binding、当前 assignment、两类准入和目标端点顺序。
[CT548](CT548_R36_WORKSPACE_SOURCE_CURRENT_RECHECK.md)

## 范围与权威

采用 accepted r36 member02 第 211–218、246–290 行、member08 第 201–228 行、
member11 第 34、36、42 行与 ADR-BP01-010-R1、ADR-BP04-010-R1。
保持 Context、Execution、Resource Lifecycle 和选定端点各自提供其观察。
在端点验证配置中独立选定精确 BP04 Binding 来源与 BP03 holder 认证政策，要求 Context
Authority 的 assignment 观察绑定同一认证政策，比较 BP04
记录的 holder、Run ownership、Lease、作用域和政策。端点分别证明其当次认证的身份、
所用 Binding 及同一端点的安装水位和动作观察。目标端点与其验签材料由受信配置成对选择。
各签名绑定原选定动作、当次挑战、独立可信材料和各自记录的摘要。启用端点复验时必须同时
启用 CT548 扩展披露和复验。历史读取沿既有独立条件。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)

复用 CT536 准入形状、CT537 端点水位、CT548 签名挑战和信任校验。旧 Workspace
boundary 候选的本地事务继承较早发行锁，作参考。此片以注入式原来源观察限制证据范围。
BP04 原 pending 到 Binding 的实际发行、端点凭据与 Runtime 认证、物理安装与变更事务
及目标环境端到端验证归后继。各签名反映各个原来源的读取时点。实际端点需要在提交边界
复核仍适用的输入与顺序。

| 原父 | 工作 | 阶段 | 覆盖 |
|---|---|---|---|
| O-05-0320 | B5-W0273 | workspace | partial，核端点认证提交者证据与独立 BP04 Binding。 |
| O-05-0322 | B5-W0275 | workspace | partial，前置及签名输入均需满足，保留独立的拒绝。 |
| O-05-0328 | B5-W0281 | workspace | partial，配置该比较时拒绝缺失、过期或不匹配的原准入及端点证据。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/{C2_C3_COMPLETION_PATH,R36_WORKSPACE_WRITER_CASE_TRACE}.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下的
`endpoint_authority.py`、`merge_preconditions.py`、`test_endpoint_authority.py` 与 `README.md`。

CPython 3.13.16 默认断言模式执行 Workspace 定向及 approval-use 组合。
核目标端点和当次身份、同 issuer 另一端点的材料、assignment 政策替换、错误签发者、
旧证明重放、保持技术观察时权威状态漂移、
独立授权拒绝、缺失来源、扩展披露未启用和历史读取兼容性。核三组原父和工作、白名单、引用及
`git diff --check`。两位独立只读 reviewer 审精确候选。上游漂移或 P1/P2 开放时暂停接受。
回滚用新显式提交，验收记录偏差和余项。

## 验收

CPython 3.13.16 默认断言模式下，端点定向 12/12、Workspace 111/111，含 approval-use
的组合 237/237。三组原父和工作、九条白名单路径、九处相对链接和 Git 空白检查通过。
语义及结构终审分别为 P1/P2/P3 0/0/0 和 0/0/1。

首轮的三项 P2 已关闭。Context 签名的 assignment 绑定精确 holder 认证政策。
受信配置选择目标端点及其验签材料，同 issuer 的另一端点不能替换。启用本片入口须先
通过 CT548 的双来源复验。独立内存探针核对了仅改政策摘要、第二路复验失败和水位序号
单项错配。单换安装序号尚缺固定回归用例。追溯摘要的“三份准入”宜改称
“当前 assignment 与两类准入”，这是结构终审记录的措辞余项。

无实施偏差。三组原父和工作为 `open`，原矩阵为 `out`，原案例为 `not_executed`。
后继需在真正提交边界消费当前 assignment、执行工作准入、Lease-use 和端点状态，
验证同键撤销、安装水位、实际写入及恢复的顺序。
