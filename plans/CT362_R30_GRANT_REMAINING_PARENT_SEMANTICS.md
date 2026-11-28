# CT362 r30 Grant 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 r30 Grant（`r30_grant_obligations.csv`）268 父，
覆盖 member01/02/04/11 与 ADR-BP03-001-R6 的 grant/creation/spawn 边界。全部行保持 C3 open 与
case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R30_GRANT_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_r30_grant_sources.csv,r36_r30_grant_disposition.csv,
r36_r30_grant_work.csv,r36_r30_grant_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member01/02/04/11 与 ADR-BP03-001-R6。原 102 source unit（r30 基线）中 97 个在
r36 逐字存在、5 个改写（member01 OA 行、member04 559-570、ADR R2→R6 的 marker/标题/revision/END）。
268 父按原 phase（admission/derive_root/derive_child/grant_successor/source_read/create/spawn/
postcreate_use/replay/authorization/reconcile/all）保留，current_phase 按 disposition 文档的显式优先级
归一为 family，current_owner 取 fact_owner。

## Required behavior and completion criteria

- 保留原 17 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：97 literal、5 edit；DECISIONS 按 ADR block + 行号定位。
- 268 父各一条 work；guard 按 grant/creation/spawn 的 semantic family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 r30 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 268 父集合、原 17 列逐值保留、102 source current_text 与 r36 字节一致、ADR-BP03-001-R6
canonical 边界、source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 268 行×28 列、work 268 行×21 列、source 102 行×22 列、guard
7 行×14 列；9 phase（create-spawn 141、derive 41、postcreate 25、source-read 26、admission 25、
authorization 5、reconcile 1、boundary 2、c3-meta 2）；
268 行全 open/not_executed；97 literal/5 edit；source↔work↔parent↔guard direct 列对、CSV
UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer：结构在 `264be477` 判 P1/P2=0；语义在 `dbb46eaf`
  判 P1/P2=0（268/268 复现，并复验 268×28/102 source/17 列/disp↔work/CSV）。
- P1（family 规则不可复现、10 行 root/child 错归）已修复：root/child 回 derive（41）；reconcile
  只留 replay 1 行；O236/O237 单列 boundary（2，不挂 guard）。
- P2（guard 单挂/owner/leaf/audience/issuance、work 文案）已修复：7 guard 覆盖 264 父，
  boundary 2 + c3-meta 2 未挂；guard catalog 标“仅主 family”。
- 最终 candidate：268 父、17 列、102 source（97 literal/5 edit）、9 phase、7 guard、268 行全
  open/not_executed。
- P3 residual：O110/O236 未加前缀、boundary 为显式例外、边界说明措辞。均不改变集合/字节/C2。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
