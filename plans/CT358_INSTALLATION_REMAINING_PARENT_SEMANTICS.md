# CT358 原安装 214 父当前语义处置

`accepted`（C2 处置；C3 全 open）。目标：按 accepted r36 当前规范处置原安装（`r34_installation_obligations.csv`）
214 父，覆盖 16 个安装 lifecycle phase（before_seed、owner_closure、handoff、lineage_write、
bp03_write、actual_consumption、input_read、resume、review、audit_append、recovery、rotation、
bp03_prepare、after_handoff、handoff_read、claim_terminal）与 226 个 cases。全部行保持 C3 open
与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_DISPOSITION.md,ATOMIC_TRACE.md,
C2_C3_COMPLETION_PATH.md,R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
plans/contract_foundation/traceability/{r36_installation_sources.csv,r36_installation_disposition.csv,
r36_installation_work.csv,r36_installation_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member00/01/04/11 与 DECISIONS：原安装 88 个 source unit（r34 行号）在 r36
中 87 个逐字存在、1 个表行改写（IN34-S026 → member01:27）。原安装表 17 列（obligation_id、
source_ids、subject、fact_owner、original_source_owner、enforcer、phase、binding_role、
field_or_predicate、consumer、surfaces、required_when、on_failure、case_ids、
implementation_status、followup、notes）逐值保留。
r34_installation_cases.csv 的 226 个 case 保留 not_executed。

## Required behavior and completion criteria

- 保留原 17 列；追加 current owner、phase、phase rule、applicability、source、work、guard 与
  C3 状态。current_owner 取 fact_owner；current_phase 取原安装 phase；current_applicability 逐父
  记录 phase/binding_role/subject/required_when。
- source 逐 unit 重锚 r36：57 个 DECISIONS 按 ADR block + 行号定位，30 个按 member + 行号定位
  （非唯一文本）；IN34-S026 映射 member01:27 并标 edit。
- guard 按 case_family 条件族挂载：external mandate 56、lineage/BP03 25、handoff 28、
  claim/current 70、recovery/retry 20、audit/maturity 15；覆盖 214 父。
- 214 父各一条 work；work.normal/single_fault 逐父取自对应 case 的 expected_oracle/single_fault；
  226 case 保持 not_executed，不提升为 C6、Gate 或 runtime。

## Non-goals and stop conditions

不改 Blueprint、原安装 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、物理 fencing、runtime/Gate 和全域 C2/C3 继续未闭。无法精确定位、需要新 owner 或
语义变化时保留 unknown 并停止受影响结论。

## Verification and acceptance

核 214 父集合、原 17 列逐值保留、88 source current_text 与 r36 字节一致、source/work/parent/guard
direct 双向、226 case not_executed、CSV UTF-8/LF/列宽/round-trip、路径与 `git diff --check`。
两位未参与写入者审查精确 candidate，先从原规范推场景，再核 owner/phase/适用性、反例和 C3 边界。

当前候选已生成：disposition 214 行×28 列、work 214 行×21 列、source 88 行×22 列、guard
6 行×14 列；16 phase 合计 214；226 case 全部 not_executed；214 行全 open/not_executed；
87 literal/1 edit；work normal 26 distinct/single_fault 162 distinct；source↔work↔parent↔guard
direct 双向、CSV UTF-8/LF/列宽/round-trip 均通过。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `037ead60`：语义 P1/P2=0/0；
  结构 P1=0，两处同步 P2（work.applicability、STATUS/README 4→6 guard）已在 acceptance commit
  修正。
- 最终 candidate 的 C2 处置接受：214 = 17 列原父、88 source（87 literal/1 edit）、16 phase、
  6 case_family guard 覆盖 214 父、226 case not_executed、214 行全 open/not_executed；
  work.normal/single_fault 取自 226 case 的 oracle/fault（26/162 distinct）。
- P3 residual：work.applicability 已同步但仍是逐父元数据组合；8 个 review/maturity 父的 normal
  取自 N12 fixture 免责句；64/88 source 无 work 链接；guard owner 部分为角色。均为文本/具体化
  事项，不改变集合、字节或 C2 状态。
- C3 全 open；真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。原子穷尽、跨域传递闭包、
全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate 与 C4–C7 仍待，不能以 214 行
或文档验证宣称全域完成。
