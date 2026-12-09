# CT537 r36 Workspace 端点顺序与 fencing 覆盖

`in_progress`（有限 C3）。承接 [CT536](CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md)。

## 范围与权威

采用 CT312 选定的 accepted r36。member08 第 217–242 行、member02 第 278–305 行、
member11 第 41–42 行及 ADR-BP04-010-R1 约束作用域、端点覆盖和实际动作次序。
比较独立选定的作用域内全部可变更端点、逐端点安装确认引用和 cut、generation/token
与各端点自己的顺序值。新动作比较 CT536 的三条准入、精确端点观察、holder Binding
及其安装水位。
缺少端点确认或顺序等于安装值时保留未知，旧 generation 或错 token 阻止新动作。
已提交的较早动作通过 CT536 的独立历史读取核原回执与因果来源。

本片用合成输入验证机器关系。实际端点认证、权威端点枚举、物理安装与持久化顺序、
所有适用 BP03 复验、全树静止证明及正式 Conformance 分别留在相应阶段。
复用 CT536 的类型、准入比较和历史读取。旧 W28 的本地 fence 窗口提供测试参考。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0327 | B5-W0280 | workspace | partial，核选定端点集合、动作/安装次序及较早提交回执。 |
| O-05-0328 | B5-W0281 | workspace | partial，缺少 CT536 准入、端点确认、holder 或有效顺序时停止匹配。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md`，及
`spec/contract/source_inputs/workspace_writer_r36/` 下的
`README.md`、`endpoint_order.py`、`test_endpoint_order.py`。

本机 CPython 3.13.16 默认模式运行 Workspace 定向组合。覆盖多端点缺项及错配、
动作被先行 fence 阻止、确认的较早结果、相同顺序值、已撤回 assignment、提交者
错配和历史读取拒绝。核两组原父与工作、路径、链接和 `git diff --check`。
两位独立只读 reviewer 审精确候选。输入漂移、P1/P2 未关闭时暂停接受并保留差异。
回滚采用新显式提交。偏差、P3 与剩余风险随验收记录。
