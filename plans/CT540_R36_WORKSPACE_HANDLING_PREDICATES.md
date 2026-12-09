# CT540 r36 Workspace 合并的 Handling 谓词

`accepted`（有限 C3）。承接 [CT539](CT539_R36_WORKSPACE_HANDLING_COVERAGE.md)。

## 范围与权威

按 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36，采用 member02
第 278–286 行、member04 第 104–138、444–449 行、member06 第 11–27、69–104 行、
member07 第 92–108 行和 member11 第 36、42 行。
在 CT539 的同一普通 Workspace 合并中，分别比较预选的 privacy、lifecycle、export 和
适用的 content-safety 原谓词。有限场景采用分类依赖分支。每项比较绑定原规则、原决定
及 cut、当次动作、表示、目的地、环境和有序分类覆盖。分别核原决定的发行者角色。
content-safety 的不适用项须由
独立选择以精确规则明确占位。普通 Handling 仍是最终 OAD 的上游输入。

先核 Handling 正文、结果及其 SHA-256，再核当前分类和谓词。当前且相符的完整谓词组
可支持同一 Handling 的 `allowed` 或 `denied`。缺失、过时、冲突及未知保留 `unresolved`。
本片比较归一化合成来源。适用性规则求值、各谓词执行、分类证据、可信来源认证、合法读取、
实际写入以及正式 Conformance 和 Gate 由后继验收。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，核独立谓词相符的拒绝与证据未知。 |
| O-05-0328 | B5-W0281 | workspace | partial，合并动作同时核精确 Handling、适用谓词及原分类覆盖。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md` 与 `R36_WORKSPACE_WRITER_CASE_TRACE.md`，
以及 `spec/contract/source_inputs/workspace_writer_r36/` 下的 `handling_coverage.py`、
`merge_preconditions.py`、`test_merge_preconditions.py`、`README.md`。

用 CPython 3.13.16 默认断言模式运行 Workspace 定向和 approval-use 组合。验证每项原谓词的
作用域、独立结果、旧观察、错引用、覆盖漂移、缺失以及 content-safety 的适用与不适用。
核两组原父、处置、工作和矩阵、白名单、链接及 `git diff --check`。两位独立只读 reviewer 审
精确候选。权威漂移或 P1/P2 开放时暂停接受。用新显式提交回滚，验收记录偏差与余项。

## 验收

本机 CPython 3.13.16 默认断言模式下 Workspace 定向 50/50，含 approval-use 的组合
176/176。独立语义与结构终审均复核定向 50/50，语义另通过 61 项独立合成断言。九条
白名单路径、两组源与工作映射、12 处相对链接及 Git 空白检查通过。

首审 P2 已关闭。四个角色核原决定和原 cut 的各自发行者，即使 Handling 与最终 OAD
同步引用错误发行者仍返回 `unresolved`。两路终审各为 P1/P2/P3 0/0/1。
CT539 的过早 `blocked` 余项已关闭。相符的当前完整拒绝返回 `blocked`，失配或缺证为
`unresolved`。

语义 P3 为原谓词类型、结果映射及其适用前驱的说明，README 已补边界，原生载荷仍待验。
结构 P3 为仓内尚缺重算 Handling 摘要、同步 OAD 且沿用旧原谓词摘要的独立作用域回归。
终审另以环境、表示、分类顺序三个变体验证均返回 `unresolved`。

无实施偏差。两组原父和工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
