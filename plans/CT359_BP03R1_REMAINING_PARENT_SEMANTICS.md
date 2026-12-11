# CT359 BP03R1 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 BP03R1（`bp03r1_obligations.csv`）579 父，
覆盖 member05 Usage/Budget/Settlement 与 3 个 BP03R1 ADR。全部行保持 C3 open 与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP03R1_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp03r1_sources.csv,r36_bp03r1_disposition.csv,
r36_bp03r1_work.csv,r36_bp03r1_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member05（05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md）与 3 个 BP03R1 ADR
（ADR-BP03R1-001-R1、002-R1、003-R1）。原 181 source unit 中 180 个在 r36 逐字存在、1 个
revision identity 改写（M05-U0003）；DECISIONS 按 ADR block 定位。579 父按 section 分
shared identity/usage/budget/settlement/platform observation/BP04 application/business evidence/
failure/revision/accounting map/acceptance/deferred/ADR metadata。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：180 literal、1 edit（M05-U0003 revision 0029→0036）；DECISIONS 按 ADR
  block + 行号定位。
- 579 父按 section 分 phase；每父一条 work；仅在父项实际消费条件时建立 guard。
- 28 个 case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 bp03r1 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 579 父集合、原 16 列逐值保留、181 source current_text 与 r36 字节一致、3 个 BP03R1 ADR
canonical 边界、source/work/parent/guard direct 双向、28 case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate，先从原规范推场景，
再核 owner/phase/适用性、反例和 C3 边界。

当前候选已生成：disposition 579 行×27 列、work 579 行×21 列、source 181 行×22 列、guard
12 行×14 列；13 phase 合计 579（shared 79、usage-recognition 53、usage-correction 38、
budget 141、settlement 107、platform 47、bp04 40、business 22、failure 16、revision 13、
accounting 10、acceptance 8、deferred 5）；28 case not_executed；579 行全 open/not_executed；180 literal/
1 edit；source↔work↔parent↔guard direct 双向、CSV UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `a68c4807`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（27 个 adr-metadata 行含 12 个 C3 case）已按 r36 语义重分到 usage/budget/settlement/
  platform/bp04/business，adr-metadata 消失；P2（12 个 BP04 应用行、guard phase 并集、
  O-0568/0575/0579/0538）已修正。
- 最终 candidate：579 父、16 列、181 source（180 literal/1 edit）、13 phase、12 guard（574 父）、
  28 case not_executed、579 行全 open/not_executed；existing_subcoverage 逐行保留 r34 partial。
- P3 residual：revision-authority 13 行语义偏宽、guard owner 为 family 标签、O-0525/0569 边界、
  context_work_ids 空、STATUS 历史快照。均不改变集合、字节或 C2 状态。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待，不能以 579 行
或文档验证宣称全域完成。
