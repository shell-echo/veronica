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
0029→0036）；DECISIONS 按 ADR block + 行号定位。current_owner 取 authority_owner，
current_applicability 逐父记录 phase/binding_role/subject/applicability。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| shared-identity-lineage | 79 | Usage/Budget/Settlement 共享 exact accounting identity/lineage；每 fact 一个 owner。 |
| usage-recognition | 62 | Usage recognition/Entry application 使用 exact current inputs 与一个 immutable result。 |
| usage-correction | 36 | Correction/reversal 保留 prior usage，追加 immutable correction，不重写。 |
| budget-authority | 133 | Budget authority/separation：每 budget fact 一个 owner，不跨 bucket borrow。 |
| settlement-closure | 100 | Settlement scope/closure/finalization 一个 immutable terminal result。 |
| platform-observation | 46 | Platform technical operation/source observation 只观察，不写 accounting fact。 |
| bp04-application | 25 | BP04 directed application/reconciliation 消费 exact current decisions，无隐藏跨 owner transaction。 |
| business-evidence | 19 | BusinessApplication evidence 只是输入，不是 accounting authority。 |
| failure-obligations | 16 | Required failure obligations fail closed；unknown 保持 unresolved。 |
| revision-authority | 13 | Revision content/authority exact；不借旧 revision。 |
| accounting-authority-map | 10 | Usage/Budget/Settlement owners 分离，无 aggregate writer。 |
| acceptance-obligations | 8 | Acceptance obligations 在边界检查；不提升 maturity。 |
| deferred-non-goals | 5 | Deferred concerns/non-goals 显式；不静默扩 scope。 |
| adr-metadata | 27 | BP03R1 ADR identity/canonical payload/declaration metadata；不读 earlier package。 |

全部 579 行仍 `c3_status=open`、`case_status=not_executed`；28 个 case_requirement 保持
not_executed。

## Guard catalog

`G-bp03r1-shared-identity`（107 父）约束 shared identity/lineage、revision authority、accounting map 与 deferred。
`G-bp03r1-usage`（98 父）约束 usage recognition/Entry 与 correction/reversal。
`G-bp03r1-budget`（133 父）约束 budget authority/separation。
`G-bp03r1-settlement`（100 父）约束 settlement scope/closure/finalization。
`G-bp03r1-bp04-application`（90 父）约束 platform observation、BP04 application 与 business evidence。
`G-bp03r1-failure-acceptance`（24 父）约束 required failure 与 acceptance obligations。

6 个 guard 是 6 类实际消费条件；adr-metadata 27 父未建立跨域 guard，按来源保留。guard 是条件
索引，不是 phase 覆盖证明。

## 验证范围

CT359 验证 579 父集合、原 16 列逐值保留、181 source current_text 与 r36 字节一致（180 literal/
1 edit）、3 个 BP03R1 ADR canonical 边界、source/work/parent/guard direct 双向、28 case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure（normal 仅
5 个不同值，属原表模板）；它们不是逐父 C3 oracle。真实 source/current、合法 ordinary read、
持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
