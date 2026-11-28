# CT364 r33 Provisioning 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 r33 Provisioning
（`r33_provisioning_obligations.csv`）190 父，覆盖 member01/04/11 与 ADR-BP03-001-R6 的 original
provisioning/disclosure/commit 边界。全部行保持 C3 open 与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_PROVISIONING_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_r33_provisioning_sources.csv,
r36_r33_provisioning_disposition.csv,r36_r33_provisioning_work.csv,
r36_r33_provisioning_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member01/04/11 与 ADR-BP03-001-R6。原 119 source unit（r33 基线）中 114 个在 r36
逐字存在、5 个改写（member01 OA 行、ADR R5→R6 的 marker/revision/provisioning 段/END）。
190 父按原 phase（before_prepare、disclosure、prior_inputs、future_acceptance、provision_evaluate、
local_commit、retry/recovery、design_boundary、commit_revalidate、delivery、prepare、audit）归一。
r36 新增的 bounded commissioning profile（DECISIONS:1592-1624、member04:179-287）不在本片，
由 r36_installation_* 覆盖。

## Required behavior and completion criteria

- 保留原 17 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：114 literal、5 edit；DECISIONS 按 ADR block + 行号定位。
- 190 父按 phase 分 12 family；每父一条 work；guard 按 family 挂载。
- case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 r33 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 190 父集合、原 17 列逐值保留、119 source current_text 与 r36 字节一致、ADR-BP03-001-R6
canonical 边界、source/work/parent/guard direct 列对、case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate。

当前候选已生成：disposition 190 行×28 列、work 190 行×21 列、source 119 行×22 列、guard
12 行×14 列；12 phase（before-prepare 47、disclosure 36、prior-inputs 21、future-acceptance 21、
provision-evaluate 19、local-commit 12、retry-recovery 9、design-boundary 9、commit-revalidate 7、
delivery 4、prepare 3、audit-convergence 2）；190 行全 open/not_executed；114 literal/5 edit；
source↔work↔parent↔guard direct 列对、CSV UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `cd688e84`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（S088 1641-1649 截断、S045 957 错锚）已修复；P2（delivery rule 非 r36 推导）已修：
  “Transport/delivery carries selected original inputs … confers no domain authority”。
- 最终 candidate：190 父、17 列、119 source（114 literal/5 edit）、12 phase、12 guard、190 行全
  open/not_executed。
- Deviations：S088 扩到 1641-1651；S045 改 1015；63 个 placeholder owner 取 r34
  current_owner_boundary（已按 r36 生产者/披露边界复核）；O054 补改。
- P3 residual：guard 为 phase 级索引、A/B disclosure 在 guard 合并、63/119 source 无 direct 父、
  route_scope 同模板。均不改变集合/字节/C2。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待。
