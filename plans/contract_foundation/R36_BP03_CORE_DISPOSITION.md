# r36 bp03_core 剩余父语义处置

本页记录 CT363 对 bp03_core（`bp03_core_obligations.csv`）528 父的 r36 当前处置。输入是
accepted r36 的 member04 与 4 个 ADR（ADR-BP03-001-R6、002-R2、003-R1、004-R1）。原 220 source
unit 中 212 个在 r36 逐字存在、8 个改写（member04 revision、ADR R1→R6/R2 的 marker/title/
revision）。本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、
事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp03_core_obligations.csv](traceability/bp03_core_obligations.csv)，共 528 行、16 列。
处置表是 [r36_bp03_core_disposition.csv](traceability/r36_bp03_core_disposition.csv)，528 行，
保留原 16 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
工作表是 [r36_bp03_core_work.csv](traceability/r36_bp03_core_work.csv)，source 表是
[r36_bp03_core_sources.csv](traceability/r36_bp03_core_sources.csv)，guard 表是
[r36_bp03_core_guards.csv](traceability/r36_bp03_core_guards.csv)。

220 source：212 literal_equal、8 blueprint_revision_or_current_edit；DECISIONS 按 ADR block +
行号定位。current_owner 取 authority_owner，current_applicability 逐父记录
phase/binding_role/subject/applicability。本 r36 表取代 r34_authorization_core_disposition.csv
的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| credential | 127 | Credential identity reference/grant 绑定 exact current key/issuer/scope/one-use claim；不替代。 |
| authorization-lineage | 97 | Authorization lineage/contraction 保 exact parent/lineage/current 与 monotone restriction。 |
| approval | 69 | Approval/control boundary 绑定 exact finite-use reservation/current/successor；不扩权。 |
| cleanup | 53 | Scoped resource cleanup actor/authorization 使用 exact current actor/scope/authorization。 |
| commercial | 43 | Commercial source facts/projections 是 exact input，不是平台 writer authority。 |
| workorder | 43 | WorkOrder admission 使用 exact current admission decision/identity。 |
| adr-normative | 30 | BP03 ADR 的 Context/Decision/Consequences 规范内容，不是 metadata-only。 |
| fixtures | 54 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| scope | 6 | Scope/authority 每 fact 一个 owner；无 aggregate writer。 |
| ownership | 6 | Ownership/deferred surface 显式；不静默扩 scope。 |

全部 528 行仍 `c3_status=open`、`case_status=not_executed`；54 个 case_requirement 保持
not_executed，work.kind 标记为 case_requirement。

## Guard catalog

`G-bp03c-credential`（127 父）约束 credential identity/grant。
`G-bp03c-authorization-lineage`（97 父）约束 authorization lineage/contraction。
`G-bp03c-approval`（69 父）约束 approval/control boundary。
`G-bp03c-cleanup`（53 父）约束 scoped resource cleanup。
`G-bp03c-commercial`（43 父）约束 commercial source facts/projections。
`G-bp03c-workorder`（43 父）约束 WorkOrder admission。
`G-bp03c-adr-normative`（30 父）约束 ADR Context/Decision/Consequences。
`G-bp03c-fixtures`（54 父）约束 required fixtures/cases。
`G-bp03c-scope`（6 父）约束 scope/authority。
`G-bp03c-ownership`（6 父）约束 ownership/deferred surface。

10 个 guard 覆盖 528 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。

## 验证范围

CT363 验证 528 父集合、原 16 列逐值保留、220 source current_text 与 r36 字节一致（212 literal/
8 edit）、4 个 ADR block canonical 边界、source/work/parent/guard direct 列对、54 case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure，不是逐父
C3 oracle。真实 source/current、合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与
全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
