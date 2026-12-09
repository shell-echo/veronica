# CT539 r36 Workspace 合并的 Handling 分类覆盖

`in_progress`（有限 C3）。承接 [CT538](CT538_R36_WORKSPACE_MERGE_PRECONDITIONS.md)。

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
