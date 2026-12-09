# CT539 r36 Workspace 合并的 Handling 分类覆盖

`accepted`（有限 C3）。承接 [CT538](CT538_R36_WORKSPACE_MERGE_PRECONDITIONS.md)。

## 范围与权威

采用 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36，按 member02
第 176–181、278–286 行、member04 第 104–138 行、member06 第 38–104 行和
member11 第 36、42 行比较一个 Workspace 合并的普通 Handling 前置。
有限样例选择同一次合并、目标 Workspace、当次表示、环境、Handling 政策及
按贡献 cut 顺序给出的分类覆盖。每个贡献使用独立选定的分类决定及其原 cut、
有序输出和当次观察，供合并入口核对。正向 OAD 引用精确 Handling 内容。
每个贡献须分类的适用性由本有限场景预选。策略签发、排序规则求值、分类原证据
和 registry、Handling 的其他原谓词、真实来源认证、合法读取、实际写入及正式
Conformance 和 Gate 由各自后继验收。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，核有效准入下同一次合并的独立 Handling 分类覆盖。 |
| O-05-0328 | B5-W0281 | workspace | partial，核与前置及端点顺序通过后仍需验证的 Handling。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md` 与
`R36_WORKSPACE_WRITER_CASE_TRACE.md`，以及 `spec/contract/source_inputs/workspace_writer_r36/`
下的 `handling_coverage.py`、`merge_preconditions.py`、`test_merge_preconditions.py` 和 `README.md`。

用 CPython 3.13.16 默认断言模式跑 Workspace 定向及 approval-use 组合。核精确表示、
环境、目的地、覆盖遗漏、重复、重排及分类输出冲突，另验不匹配原当前观察和历史重放。
核两组原父、处置、工作及原矩阵、链接、白名单和 `git diff --check`。两位独立只读
reviewer 核精确候选。输入漂移或 P1/P2 开放时暂停接受，用新显式提交回滚。
偏差、P3 和余量随验收记录。

## 验收

本机 CPython 3.13.16 默认断言模式下 Workspace 定向 44/44，含 approval-use 的
组合 170/170。语义与结构终审各自确认定向 44/44，并分别通过 21 项和 18 项
独立合成检查。九条白名单路径、两组原父与工作关系、11 处相对链接及 Git 空白检查通过。

首审的两项 P2 已关闭。最终 OAD 对每项输入核完整引用形状，分类观察的待执行动作
要求回执槽为空。两路终审均为 P1/P2/P3 0/0/1。共同 P3 为 Handling 的 `denied`
观察在正文或摘要失配时仍可能被归类为 `blocked`，仍会阻止正向比较与任何写入授权。
后继覆盖内容一致的拒绝，以及证据缺失或冲突时的 `unresolved`。

无实施偏差。两组原父和工作仍为 `open`，原案例为 `not_executed`，原矩阵为
`out`。后继核各适用原谓词、分类原证据、可信来源及合法读取。
