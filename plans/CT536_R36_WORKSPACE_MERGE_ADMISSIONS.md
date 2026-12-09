# CT536 r36 Workspace 单次合并的准入引用

`in_progress`（有限 C3）。承接 [CT535](CT535_R36_WORKSPACE_WRITER_CASE_TRACE.md)。

## 范围与权威

采用 CT312 选定的 accepted r36，按 member02 第 203–235、248–313 行、
member08 第 181–237 行及 ADR-BP01-010-R1、ADR-BP04-010-R1 核同一合并的三个输入。
跨边界身份按 member00 第 127–129 行核 UTF-8 NFC。
Context 选择精确 active assignment，Execution 准入引用原 assignment 和精确合并，
Resource 使用准入引用该次 Execution 准入及相同 assignment、合并和 Lease。
选定的三个原引用及各自 cut 逐项比较。独立输入缺失、不可用、失效、外域或错配时
停止正向匹配。各 owner 的历史准入及 outstanding 可独立保留。

精确回放沿当前历史读取准入比较原 Context 提交结果，绑定完整合并、原请求幂等和
精确历史来源。回放结果仅作历史知识。各输入为合成原 owner 前置。实际生产者、
当前性认证、动作时的全部 BP03 条件、物理顺序、事务和正式 Conformance 按其阶段验收。
复用现有 Ref 和 lineage 形状。旧 W28 的 Workspace 边界依赖 r28/r27 输入锁和本地
合并执行，本片复用其因果比较，作为 r36 消费端的独立输入检查。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0317 | B5-W0270 | workspace | partial，比较 active assignment 及两条准入的同一合并因果引用。 |
| O-05-0321 | B5-W0274 | workspace | partial，拒绝精确目标、执行 ownership、命令和来源漂移。 |
| O-05-0329 | B5-W0282 | workspace | partial，核命名的精确已提交结果及读取前置的历史回放。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md`，以及
`spec/contract/source_inputs/workspace_writer_r36/` 下的
`merge_admissions.py`、`test_merge_admissions.py`、`README.md`。

使用本机默认模式运行定向 unittest，覆盖精确匹配、每条因果引用漂移、
无准入/未知/撤回、精确回放以及无合法读取准入时零读取。核实际路径、链接、
父/work/phase 及 `git diff --check`。独立语义、结构 reviewer 审精确候选。
输入漂移、P1/P2 未关闭时暂停接受并保留差异。用新显式提交回滚。
偏差、P3 和剩余风险随验收记录。
