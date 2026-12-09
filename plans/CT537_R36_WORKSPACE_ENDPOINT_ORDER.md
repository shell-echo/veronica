# CT537 r36 Workspace 端点顺序与 fencing 覆盖

`accepted`（有限 C3）。承接 [CT536](CT536_R36_WORKSPACE_MERGE_ADMISSIONS.md)。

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

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 25/25，含 approval-use 的组合
151/151。两路终审从精确候选复验定向 25/25。8 条白名单路径、两组原父与工作映射、
本地链接、`git diff --check` 与候选提交空白检查通过。

审查后补齐 Resource 作用域签发者、逐端点安装位置、原准入载荷复验和本地历史读取。
后装 fence 的 generation 小于原提交时，顺序比较保留未知。相同 generation、
递增 generation 和独立历史读取按各自证据保留。语义和结构终审 P1/P2/P3 分别为
0/0/0、0/0/1。

余项为 README 中 ACK 缺席位置用 `None` 的说明，以及仓内回归对 generation 倒退的
状态和无回执直接断言。独立终审已复验倒退为 `unresolved`、无回执且零读取。
本机继续使用现有 CPython 3.13.16。两组原父、工作和案例按原表为 `open` /
`not_executed`，原矩阵为 `out`。实际端点身份、来源认证、物理安装和持久化仍待验收。
