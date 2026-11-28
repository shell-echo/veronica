# CT365 r31 OAD 剩余父当前语义处置

`in_progress`。目标：按 accepted r36 当前规范处置 r31 OAD（`r31_oad_obligations.csv`）379 父，
覆盖 member01/04/06/11 与 ADR-BP03-001-R6/BP03R2-001-R2 的 OAD 边界。全部行保持 C3 open 与
case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R31_OAD_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_r31_oad_sources.csv,r36_r31_oad_disposition.csv,
r36_r31_oad_work.csv,r36_r31_oad_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member01/04/06/11 与 ADR-BP03-001-R6、ADR-BP03R2-001-R2。原 162 source unit
（r31 基线）中 157 个在 r36 逐字存在、5 个改写（member01 OA 行、member11 R3→R6 段、ADR R3→R6 的
marker/revision/END）。379 父按 phase 组合归一为 classification、handling、provision、
own-disposition、original-proof、ordinary-operation、retained-grant、initial-create、disclosure、
c3-meta。

## Required behavior and completion criteria

- 保留原 17 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：157 literal、5 edit；DECISIONS 按 ADR block + 行号定位。
- 379 父按 semantic family 分 phase；每父一条 work；guard 按 family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 r31 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 379 父集合、原 17 列逐值保留、162 source current_text 与 r36 字节一致、ADR canonical 边界、
source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/round-trip、路径与
`git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 379 行×28 列、work 379 行×21 列、source 162 行×22 列、guard
10 行×14 列；11 phase（disclosure 145、classification 53、ordinary-operation 43、handling 41、
provision 34、original-proof 30、own-disposition 16、retained-grant 11、initial-create 2、
trace-proof 3、c3-meta 1）；379 行全 open/not_executed；157 literal/5 edit；source↔work↔parent↔
guard direct
列对、CSV UTF-8/LF/列宽/round-trip 均通过。独立审查尚未完成，CT365 仍不能 accepted。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
