# CT524 r36 Witness 混合判定回归

`accepted`（有限 C3）。

## 范围与权威

accepted r36 member10 第 193–199 行及 CT523 对 B5-W0176–0179 的追溯。
补 CT522 现有合成判定的定向回归，验证跨覆盖行的失败和未知同时存在时，
总判定保留失败，且剩余通过分支不能覆盖失败或未知。验证精确候选的错误判定被拒绝。
仅使用现存合成夹具，正式分支判定及实际源证据按原退出条件验收。

| 原父 | 工作 | 阶段 | 覆盖 | 本片证据 |
|---|---|---|---|---|
| O-05-0222 | B5-W0176 | execution | partial | 其余通过分支的比例不能覆盖所选失败和未知。 |
| O-05-0223 | B5-W0177 | execution | partial | 其余分支的通过数量不能覆盖所选失败和未知。 |
| O-05-0224 | B5-W0178 | execution | partial | 所选合成多数通过时仍保留确定失败。 |
| O-05-0225 | B5-W0179 | execution | out | 本次未增加独立参考结果证据。 |

## 所有权与验证

主会话唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_WITNESS_EXECUTION_INTEGRITY_TRACE.md` 和
`spec/contract/source_inputs/contract_subject_r36/test_integration_assessment.py`。
两版本机 CPython 3.9/3.13 默认模式运行受影响回归，核四项原表、路径、链接及
`git diff --check`。独立只读审查精确候选。出现失败、范围漂移或 P1/P2 停止接受。
提交后通过新提交回滚。偏差与 P3 随验收记录。

## 验收

本机 CPython 3.9.6 和 3.13.16 默认模式的 `test_integration_assessment`
各通过 9/9，含新增混合判定测试的两种分支顺序。四项原表映射、六条白名单路径、
本片链接及 `git diff --check` 通过。独立语义审查 P1/P2/P3 为 0/0/0，结构为 0/0/1。
P3 为候选 STATUS 未同步已完成的回归，随验收关闭。无实施偏差。
原工作保持 `open`，案例保持 `not_executed`，全域 C2/C3 仍 `in_progress`。
