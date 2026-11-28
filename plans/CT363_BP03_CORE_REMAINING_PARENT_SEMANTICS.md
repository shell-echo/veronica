# CT363 bp03_core 剩余父当前语义处置

`in_progress`。目标：按 accepted r36 当前规范处置 bp03_core（`bp03_core_obligations.csv`）中
**400 个仅早期父**；128 个 r36 有行父由 accepted CT315 覆盖，本片不重复。全部行保持 C3 open
与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP03_CORE_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp03_core_sources.csv,r36_bp03_core_disposition.csv,
r36_bp03_core_work.csv,r36_bp03_core_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member04 与 4 个 ADR（ADR-BP03-001-R6、002-R2、003-R1、004-R1）。原 220 source
unit 中 212 个在 r36 逐字存在、8 个改写（member04 revision、ADR R1→R6/R2 的 marker/title/
revision）。400 个仅早期父按 section 分 credential、authorization-lineage、approval、cleanup、commercial、
workorder、adr-normative、fixtures、scope、ownership。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：212 literal、8 edit；DECISIONS 按 ADR block + 行号定位。
- 400 个仅早期父按 section 分 10 phase；每父一条 work；guard 按 semantic family 挂载。
- 38 个 case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 bp03_core CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 400 父集合、原 16 列逐值保留、120 source current_text 与 r36 字节一致、4 个 ADR block
canonical 边界、source/work/parent/guard direct 列对、38 case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 400 行×27 列、work 400 行×21 列、source 122 行×22 列、guard
10 行×14 列；10 phase（credential 127、cleanup 69、commercial 44、workorder 43、authorization 39、
fixtures 38、approval 18、adr 10、scope 6、ownership 6）；38 case not_executed；400 行全
open/not_executed；114 literal/1 edit/7 C-S supplement；source↔work↔parent↔guard direct 列对、
CSV UTF-8/LF/列宽/round-trip 均通过。独立审查尚未完成，CT363 仍不能 accepted。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
