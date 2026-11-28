# r36 BP03R1 剩余父语义处置

本页记录 CT359 对 BP03R1（`bp03r1_obligations.csv`）579 父的 r36 当前处置。输入是
accepted r36 的 member05（Technical Usage/Budget/Settlement）与 3 个 BP03R1 ADR
（ADR-BP03R1-001-R1、002-R1、003-R1）。原 181 source unit 中 180 个在 r36 逐字存在、1 个
revision identity 改写（M05-U0003）。本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、
真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp03r1_obligations.csv](traceability/bp03r1_obligations.csv)，共 579 行、16 列。本片
处置表是 [r36_bp03r1_disposition.csv](traceability/r36_bp03r1_disposition.csv)，579 行，保留原
16 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
对应工作表是 [r36_bp03r1_work.csv](traceability/r36_bp03r1_work.csv)，source 表是
[r36_bp03r1_sources.csv](traceability/r36_bp03r1_sources.csv)，guard 表是
[r36_bp03r1_guards.csv](traceability/r36_bp03r1_guards.csv)。

181 source：180 literal_equal、1 blueprint_revision_or_current_edit（M05-U0003 revision
0029→0036）；DECISIONS 按 ADR block + 行号定位。current_owner 逐值取 authority_owner；27 个 ADR 行先按 r36 ADR Owner、再按 subject family
校正（4 行例外：O-0568/0575→BP04，O-0579/0538→BusinessApplication）；
current_applicability 逐父记录 phase/binding_role/subject/applicability。原 r34 表记录的
partial machine subcoverage 保留在 `existing_subcoverage` 说明，不当作 whole-case 执行。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| shared-identity-lineage | 79 | Usage/Budget/Settlement 共享 exact accounting identity/lineage；每 fact 一个 owner。 |
| usage-recognition | 53 | Usage recognition/Entry application 使用 exact current inputs 与一个 immutable result。 |
| usage-correction | 38 | Correction/reversal/unknown adjustment 保留 prior usage，追加 immutable correction 或 fail closed。 |
| budget-authority | 141 | Budget authority/separation：每 budget fact 一个 owner，不跨 boundary borrow。 |
| settlement-closure | 107 | Settlement scope/closure/finalization 与 reopen 各自 immutable decision；无 silent reopen。 |
| platform-observation | 47 | PlatformTechnicalOperation 是 Usage-owned accounting projection；TechnicalUsageSourceObservation 是 protected immutable evidence；两者都不写其他 accounting fact。 |
| bp04-application | 40 | BP04 directed application 消费一个 exact current semantic decision 并可靠应用；无隐藏跨 owner transaction。 |
| business-evidence | 22 | BusinessApplication evidence 只是输入，不是 accounting authority。 |
| failure-obligations | 16 | Required failure obligations fail closed；unknown 保持 unresolved。 |
| revision-authority | 13 | Revision content/authority exact；不借旧 revision。 |
| accounting-authority-map | 10 | Usage/Budget/Settlement owners 分离，无 aggregate writer。 |
| acceptance-obligations | 8 | Acceptance obligations 在边界检查；不提升 maturity。 |
| deferred-non-goals | 5 | Deferred concerns/non-goals 显式，由 BP03R2/R3/BP04/BP05 拥有；不静默扩 scope。 |

全部 579 行仍 `c3_status=open`、`case_status=not_executed`；28 个 case_requirement 保持
not_executed，work.kind 标记为 case_requirement。

## Guard catalog

`G-bp03r1-shared-identity`（79 父）约束 shared accounting identity/lineage。
`G-bp03r1-usage-recognition`（53 父）约束 usage recognition/Entry application。
`G-bp03r1-usage-correction`（38 父）约束 correction/reversal/unknown adjustment。
`G-bp03r1-budget`（141 父）约束 budget authority/separation。
`G-bp03r1-settlement`（107 父）约束 settlement scope/closure/finalization/reopen。
`G-bp03r1-platform-observation`（47 父）约束 PlatformTechnicalOperation 是 Usage projection、TechnicalUsageSourceObservation 是 protected evidence，两者不写其他 accounting fact。
`G-bp03r1-bp04-application`（40 父）约束 BP04 directed application/reconciliation。
`G-bp03r1-business-evidence`（22 父）约束 BusinessApplication evidence 只是输入。
`G-bp03r1-failure`（16 父）约束 required failure obligations。
`G-bp03r1-revision-authority`（13 父）约束 revision content/authority。
`G-bp03r1-accounting-map`（10 父）约束 accounting authority map。
`G-bp03r1-acceptance`（8 父）约束 acceptance obligations。

12 个 guard 覆盖 574 父；deferred-non-goals 5 父为跨 owner 边界，未建立跨域 guard，按来源保留。
guard 是条件索引，不是 phase 覆盖证明。

## 验证范围

CT359 验证 579 父集合、原 16 列逐值保留、181 source current_text 与 r36 字节一致（180 literal/
1 edit）、3 个 BP03R1 ADR canonical 边界、source/work/parent/guard direct 双向、28 case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure（normal 仅
5 个不同值，属原表模板）；它们不是逐父 C3 oracle。真实 source/current、合法 ordinary read、
持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
