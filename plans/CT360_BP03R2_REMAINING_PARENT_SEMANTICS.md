# CT360 BP03R2 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 BP03R2（`bp03r2_obligations.csv`）680 父，
覆盖 member06 Data/Conversation/Memory/Deletion Governance 与 4 个 BP03R2 ADR。全部行保持 C3 open
与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP03R2_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp03r2_sources.csv,r36_bp03r2_disposition.csv,
r36_bp03r2_work.csv,r36_bp03r2_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member06（06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md）与 4 个
BP03R2 ADR（ADR-BP03R2-001-R2、002-R2、003-R2、004-R2）。原 148 source unit 中 142 个在 r36
逐字存在、6 个改写（ADR-001-R1→R2 的 marker/revision/order/fixture 与 member06 授权方向句）。
r36 另新增 member06:105-144、DECISIONS:2352-2393/2414-2417 与 4 条 fixture，登记为 3 个
new_r36_atom，属后继切片。680 父按 section 分 consent/privacy/memory、retention/deletion、
classification/handling、redaction/export、fixtures、authority allocation、boundary。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：142 literal、6 edit、3 new_r36_atom；ADR-001-R1 unit 映射 R2 block，
  DECISIONS 按 ADR block + 行号定位。
- 680 父按 section 分 7 phase（consent/retention/classification/redaction/fixtures/authority/
  boundary）；每父一条 work；guard 按 semantic family 挂载。
- 37 个 case_requirement 保持原 case 语义，不提升 C6/Gate/runtime；r36 新增 4 条 fixture 属后继切片。

## Non-goals and stop conditions

不改 Blueprint、原 bp03r2 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 680 父集合、原 16 列逐值保留、151 source current_text 与 r36 字节一致（148 原 + 3 delta）、4 个 BP03R2 ADR
canonical 边界、source/work/parent/guard direct 列对、37 case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate，先从原规范推场景，
再核 owner/phase/适用性、反例和 C3 边界。

当前候选已生成：disposition 680 行×27 列、work 680 行×21 列、source 151 行×22 列（148 原 +
3 r36 delta）、guard 7 行×14 列；7 phase 合计 680（consent 198、retention 177、classification 150、
redaction 86、fixtures 37、authority 28、boundary 4）；37 case not_executed；680 行全
open/not_executed；142 literal/6 edit/3 delta；source↔work↔parent↔guard direct 列对、CSV
UTF-8/LF/列宽/round-trip 均通过。r36 delta（member06:105-144、DECISIONS:2352-2393、2414-2417
及 4 条新 fixture）已登记、未建父项，属后继切片。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `b86ca392`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（r36 delta 缺失、subcoverage 虚假）已修复：3 个 new_r36_atom 逐字节登记、无父；
  existing_subcoverage 680 行逐行取 r34 原值。P2（4 case 错 phase、boundary owner、20 行
  applicability、retention rule 分裂）已修复。
- 最终 candidate：680 父、16 列、151 source（142 literal/6 edit/3 delta）、7 phase、7 guard
  （198/177/150/86/37/28/4）、37 case not_executed、680 行全 open/not_executed。
- r36 delta（member06:105-144、DECISIONS:2352-2393/2414-2417 与 4 条新 fixture）未建父项，
  属后继切片；不得把 151 source 读成 r36 BP03R2 语义已全覆盖。
- P3 residual：boundary rule 非 r36 原文、O-0617 归 boundary 可争议、guard owner 为 family 标签、
  work replay/phase_error 单常量。均不改变集合、字节或 C2 状态。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待，不能以 680 行
或文档验证宣称全域完成。
