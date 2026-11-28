# CT367 bp05 剩余父当前语义处置

`in_progress`。目标：按 accepted r36 当前规范处置 bp05 的 805 个仅早期父（`bp05_obligations.csv`
860 父中不在 `r36_scenario_disposition.csv` 的 805 个），覆盖 Gate catalog/applicability/subject
branches、Evaluation、Assessment environment、Evidence、Gate definitions、Execution、Independence、
Freeze/activation、Cleanup、Fixtures、freeze-input、workspace allocation、compatibility、runtime
等 16 个 section family。全部行保持 C3 open 与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP05_REMAINING_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp05_remaining_sources.csv,
r36_bp05_remaining_disposition.csv,r36_bp05_remaining_work.csv,r36_bp05_remaining_guards.csv,
r36_parent_disposition_inventory.csv}。其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member00/01/04/11 与 4 个 BP05 ADR（BP05-001-R2、002-R1、003-R1、004-R1）。
原 240 source unit（r29 基线）中 237 个在 r36 逐字存在、3 个改写（ADR-001 R1→R2 的 marker/
revision/END）。805 父按 section 归一为 16 family。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：237 literal、3 edit；DECISIONS 按 ADR block + 行号定位。
- 805 父按 section 分 17 phase；每父一条 work；guard 按 family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 bp05 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 805 父集合、原 16 列逐值保留、240 source current_text 与 r36 字节一致、4 个 ADR block
canonical 边界、source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 805 行×27 列、work 805 行×21 列、source 240 行×21 列、guard
16 行×14 列；17 phase（applicability 141、gate-catalog 128、subject-branches 86、freeze-activation 58、
evaluation 59、assessment-env 53、evidence 47、fixtures 46、gate-definitions 36、execution 31、
independence 27、cleanup 26、freeze-input 22、workspace 19、compatibility 12、runtime 10、
adr-normative 4）；805 行
全 open/not_executed；237 literal/3 edit；source↔work↔parent↔guard direct 列对、CSV UTF-8/LF/
列宽/round-trip 均通过。独立审查尚未完成，CT367 仍不能 accepted。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
