# CT306 member12 r34 当前 source 桥接

## Scope、阶段与所有权

`in_progress / r34-member12-source-reconciliation`。Root 是唯一 writer；执行 baseline
锁定为实际 `main@1e4dd6472f9fd38b88fd6563129e39bdfe59564`。本片只处理 accepted
r34 member12 `12_EXTENSION_AND_KERNEL_FREEZE.md` 的 43 个 source 单位（M12-U0001–U0043）
与已有 `bp05_sources.csv`、`bp05_obligations.csv`、r34 当前处置入口之间的有限静态桥接。

五个区段固定为：

| 区段 | source | 当前行段 | source 统计 |
| --- | --- | --- | --- |
| Freeze eligibility / exact inputs | M12-U0001–U0017 | 1–42 | 17（12 mapped、5 metadata） |
| Freeze decision / public activation | M12-U0018–U0021 | 44–72 | 4（3 mapped、1 metadata） |
| Compatibility / support | M12-U0022–U0024 | 74–89 | 3（2 mapped、1 metadata） |
| Formal activation / deployment / production | M12-U0025–U0029 | 91–125 | 5（4 mapped、1 metadata） |
| Required consistency cases | M12-U0030–U0043 | 127–141 | 14（11 mapped、3 metadata） |

43 个 source 关联 123 个唯一 obligation；重叠引用只计一次。`bp05_sources.csv` 中
32 个 source 是 `mapped`，11 个是 `metadata`。本片只说明 source 的当前行段、已有
owner/phase/consumer 与处置入口，不能把 source 或 obligation 数当作语义完成率。

## 适用权威输入与已有证据

- accepted r34 member12 正文 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md`；与 r26–r33 对应文件均为 141 行逐字相同，仍以 r34 为当前输入。
- `plans/contract_foundation/traceability/bp05_sources.csv`、`bp05_obligations.csv` 是 source 与 obligation 的逐行入口；不复制或修改原 CSV。
- `r34_freeze_support_disposition.csv`、`r34_freeze_support_gaps.csv`、`r34_gate_input_disposition.csv`、`r34_witness_design_disposition.csv`、`r34_witness_coverage_disposition.csv` 只作为已存在的 owner/phase/consumer/gap 处置证据。
- `C2_C3_COMPLETION_PATH.md`、`ATOMIC_TRACE.md`、`SOURCE_INPUTS.md` 与 `CONTRACT_CLOSEOUT.md` 只作项目控制入口，不反向定义 Blueprint。

## Non-goals 与停止条件

不修改 accepted Blueprint、r26–r34 原文、机器/lock、任何 traceability CSV、owner 分配
或 Application/SDK/VM/安装实现；不运行 domain case、真实 source/current、密码、Gate、
SDK、VM、安装或执行。Memory6、Provider3、approval-use writer/key、真实 trust/
isolation/resource 前置以及全域 C2/C3 退出仍保持关闭。

若 r34 与 r26–r33 的 141 行比较、source 行段、obligation 反向集合或已有
owner/phase/consumer/gap 入口出现漂移，立即保留可审查 diff 并先更新本计划；不以同文、
Digest、source locator 或 Repository review 推导新的 authority、current、Gate 或成熟度。

## 验证、审查、提交与回滚

完成条件是：43 个 source 的行段与五区段无遗漏；32/11 source disposition、123 个
唯一 obligation 反向集合与原表一致；每个区段的 owner/phase/consumer/gap 只引用已有
处置；normal、single-fault、unknown、replay、phase mismatch 边界明确保持拒绝或
`unresolved`；`git diff --check`、路径和链接核对通过；两位未参与实现者对最终
candidate 完成独立只读审查且 P1/P2/P3 为 `0/0/0`。

命中停止条件或独立审查发现语义问题时保留 diff，先修正本计划或回滚未发布提交；已
发布内容使用新显式 commit 修正，不重写共享历史。接受只表示有限 C2 source bridge，
不关闭 C2/C3 或任何真实运行前置。
