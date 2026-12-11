# CT361 BP03R3 剩余父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置 BP03R3（`bp03r3_obligations.csv`）890 父，
覆盖 member07 Untrusted Content/Skill/Artifact Security 与 4 个 BP03R3 ADR。全部行保持 C3 open
与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP03R3_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_bp03r3_sources.csv,r36_bp03r3_disposition.csv,
r36_bp03r3_work.csv,r36_bp03r3_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member07（07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md）与 4 个 BP03R3 ADR
（ADR-BP03R3-001-R1、002-R1、003-R1、004-R1）。原 243 source unit 中 242 个在 r36 逐字存在、
1 个 revision identity 改写（M07-U0003）；DECISIONS 按 ADR block + 行号定位。890 父按 section 分
decision-discipline、artifact-scan、skill-safety、interpretation、content-safety、
directed-consumption、scope-authority、ownership-deferred、fixtures、c3-meta（2 父 C3 规划行）。

## Required behavior and completion criteria

- 保留原 16 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与状态。
- source 逐 unit 重锚 r36：242 literal、1 edit（M07-U0003 revision 0029→0036）；DECISIONS 按
  ADR block + 行号定位。
- 890 父按 section 分 10 phase；每父一条 work；guard 按 semantic family 挂载。
- 30 个 case_requirement 保持原 case 语义，不提升 C6/Gate/runtime。

## Non-goals and stop conditions

不改 Blueprint、原 bp03r3 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、physical fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 890 父集合、原 16 列逐值保留、243 source current_text 与 r36 字节一致、4 个 BP03R3 ADR
canonical 边界、source/work/parent/guard direct 列对、30 case not_executed、CSV UTF-8/LF/列宽/
round-trip、路径与 `git diff --check`。两位未参与写入者审查精确 candidate，先从原规范推场景，
再核 owner/phase/适用性、反例和 C3 边界。

当前候选已生成：disposition 890 行×27 列、work 890 行×21 列、source 243 行×22 列、guard
9 行×14 列；10 phase 合计 890（decision 384、artifact 93、skill 92、interpretation 90、
content 68、directed 50、scope 44、ownership 37、fixtures 30、c3-meta 2）；30 case not_executed；
890 行全 open/not_executed；242 literal/1 edit；source↔work↔parent↔guard direct 列对、CSV
UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `6e6c93d0`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（890 行 subcoverage 统一虚假）已修复：逐行取 r34 原值（5 类，171 行无覆盖）。
- P2（11 行 ADR phase、30 case owner、0757/0758 Data Handling、guard 覆盖、0856 UNKNOWN、
  artifact 93 行、c3-meta）已修复。
- 最终 candidate：890 父、16 列、243 source（242 literal/1 edit）、10 phase、9 guard（888 父，
  c3-meta 2 未挂）、30 case not_executed、890 行全 open/not_executed。
- P3 residual：0757/0758 owner 为整链、guard fixtures 分类、CT360 历史快照措辞。均不改变集合、
  字节或 C2 状态。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待，不能以 890 行
或文档验证宣称全域完成。
