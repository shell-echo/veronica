# r36 bp05 剩余父语义处置

本页记录 CT367 对 bp05 的 805 个仅早期父（`bp05_obligations.csv` 860 父中不在
`r36_scenario_disposition.csv` 的 805 个）的 r36 当前处置。输入是 accepted r36 的
member00/01/04/11 与 4 个 BP05 ADR（BP05-001-R2、002-R1、003-R1、004-R1）。原 240 source unit
（r29 基线）中 237 个在 r36 逐字存在、3 个改写（ADR-001 R1→R2 的 marker/revision/END）。本页只
表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing 或
runtime/Gate。

## 范围与表

处置表是 [r36_bp05_remaining_disposition.csv](traceability/r36_bp05_remaining_disposition.csv)，
805 行，保留原 16 列并追加 current owner、phase、phase rule、applicability、source、work、guard
和状态。工作表是 [r36_bp05_remaining_work.csv](traceability/r36_bp05_remaining_work.csv)，source
表是 [r36_bp05_remaining_sources.csv](traceability/r36_bp05_remaining_sources.csv)（240 行），
guard 表是 [r36_bp05_remaining_guards.csv](traceability/r36_bp05_remaining_guards.csv)。

240 source：237 literal_equal、3 blueprint_revision_or_current_edit；DECISIONS 按 4 个 BP05
canonical ADR block + 行号定位。158 个有 805 父的 unit 填 direct_work_ids；82 个无 805 work 的 unit 保持空（75 metadata、
4 context、3 仅 55-scenario 父）。
current_owner 取 authority_owner：315/805 是显式占位（Gate Result issuer、各 type owner、Witness
producer、Evidence producer、support owner、上游 issuer 待 C3 证明），须按未定 owner 读。
current_applicability 逐父记录 phase/binding_role/subject/applicability。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| applicability | 141 | Obligation applicability/coverage 绑定 exact subject/action 与 GateDefinition scope；unknown 非 N/A。 |
| gate-catalog | 128 | Closed Gate catalog/directed dependencies exact 且 acyclic。 |
| subject-branches | 86 | Closed Gate subject branches exact 且互斥；不扩 branch。 |
| freeze-activation | 58 | Freeze decision/activation/deployment/maturity exact；eligibility 不是 activation。 |
| evaluation | 59 | Post-freeze scenario/product Evaluation 使用 exact current evidence 与一个 immutable result。 |
| assessment-env | 53 | Assessment environment ownership/exact matching exact；不替代环境。 |
| evidence | 47 | Evidence integrity/authenticity/current use exact 且 current。 |
| fixtures | 46 | Required adversarial/negative/consistency/check fixtures；not executed。 |
| gate-definitions | 36 | Gate definitions/applicability/results exact；无 self-declared Gate。 |
| execution | 31 | Execution/result integrity 保 exact result/owner。 |
| independence | 27 | Independence/replacement proof exact；无 collusion/substitution。 |
| cleanup | 26 | Scoped cleanup executor acceptance 使用 exact actor/scope，无 residue。 |
| freeze-input | 22 | Exact freeze-input matrix 绑定每个 input/owner/current。 |
| workspace | 19 | Workspace writer allocation acceptance 保 exact writer ownership。 |
| compatibility | 12 | Compatibility/support commitments 显式且有界。 |
| runtime | 10 | Runtime composition/architecture completeness 只 disposition，不声明 runtime/Gate。 |
| adr-normative | 4 | BP05 ADR Alternatives/tradeoffs 规范内容；rejected alternatives 显式。 |

O-05-0842 归 runtime 的理由：其 subject 是 C3 producer source pending branch verdict issuer，
属 architecture-completeness disposition 桶，不是 runtime section 直推。

全部 805 行仍 `c3_status=open`、`case_status=not_executed`。

[CT499 的 Gate 必需案例追溯](R36_BP05_REQUIRED_GATE_CASE_TRACE.md) 逐项细化
member11 第 408–418 行的拒绝和正向边界，关联 20 个既有原父与工作及后继验收输入。

[CT523 Witness 执行证据完整性追溯](R36_WITNESS_EXECUTION_INTEGRITY_TRACE.md) 核 member10
第 193–212 行、32 项直接工作及已有局部证据范围。

[CT535 Workspace 单次合并验收追溯](R36_WORKSPACE_WRITER_CASE_TRACE.md) 核 member11
第 22–27、31–48 行、19 项直接工作，以及旧版候选断言和 r36 迁移与实际验收所缺证据。

## Guard catalog

17 个 guard 与 17 phase 一一对应（applicability 141、gate-catalog 128、subject-branches 86、
freeze-activation 58、evaluation 59、assessment-env 53、evidence 47、fixtures 46、gate-definitions 36、
execution 31、independence 27、cleanup 26、freeze-input 22、workspace 19、compatibility 12、
runtime 10、adr-normative 4）。guard 是 semantic-family 条件索引，不是 phase 覆盖证明。

## 验证范围

CT367 验证 805 父集合、原 16 列逐值保留、240 source current_text 与 r36 字节一致（237 literal/
3 edit）、4 个 BP05 ADR canonical 边界、source/work/parent/guard direct 列对、case not_executed、
CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片材料一致性，不
证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case 字段，不是逐父 C3 oracle。真实 source/current、
合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产
成熟度另行治理。
