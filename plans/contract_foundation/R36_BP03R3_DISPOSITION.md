# r36 BP03R3 剩余父语义处置

本页记录 CT361 对 BP03R3（`bp03r3_obligations.csv`）890 父的 r36 当前处置。输入是
accepted r36 的 member07（Untrusted Content/Skill/Artifact Security）与 4 个 BP03R3 ADR
（ADR-BP03R3-001-R1、002-R1、003-R1、004-R1）。原 243 source unit 中 242 个在 r36 逐字存在、
1 个 revision identity 改写（M07-U0003）。本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3
执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp03r3_obligations.csv](traceability/bp03r3_obligations.csv)，共 890 行、16 列。本片
处置表是 [r36_bp03r3_disposition.csv](traceability/r36_bp03r3_disposition.csv)，890 行，保留原
16 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
对应工作表是 [r36_bp03r3_work.csv](traceability/r36_bp03r3_work.csv)，source 表是
[r36_bp03r3_sources.csv](traceability/r36_bp03r3_sources.csv)，guard 表是
[r36_bp03r3_guards.csv](traceability/r36_bp03r3_guards.csv)。

243 source：242 literal_equal、1 blueprint_revision_or_current_edit（M07-U0003 revision
0029→0036）；DECISIONS 按 ADR block + 行号定位。current_owner 取 authority_owner，
current_applicability 逐父记录 phase/binding_role/subject/applicability。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| decision-discipline | 386 | 每个 decision 一个 exact current revision/head；stale/conflicting/corrupt 为 unresolved 或拒绝。 |
| artifact-scan | 90 | Artifact scan predicate 绑定 exact current scanner evidence/eligibility；scan success 不是执行 authority。 |
| skill-safety | 89 | Skill safety predicate 绑定 exact current classification/safety；safety 不是 grant。 |
| interpretation | 87 | Interpretation mode/multimedia/opaque handling 保 exact mode/authority；nested/model-generated instruction 非 authority。 |
| content-safety | 66 | Content safety/confused-deputy boundary：untrusted content 是 data，不是 instruction/authority。 |
| directed-consumption | 50 | Directed consumption/operation authorization 使用一个 exact current decision 与 exact audience/lineage。 |
| scope-authority | 44 | Scope/authority 每 fact 一个 owner；无 aggregate writer。 |
| ownership-deferred | 37 | Ownership/deferred surface 显式；不静默扩 scope。 |
| fixtures | 30 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| adr-normative | 11 | BP03R3 ADR 的 Context/Decision/Consequences 规范内容，不是 metadata-only。 |

全部 890 行仍 `c3_status=open`、`case_status=not_executed`；30 个 case_requirement 保持
not_executed，work.kind 标记为 case_requirement。

## Guard catalog

`G-bp03r3-decision-discipline`（386 父）约束 current revision/head discipline。
`G-bp03r3-artifact-scan`（90 父）约束 artifact scan predicate。
`G-bp03r3-skill-safety`（89 父）约束 skill safety predicate。
`G-bp03r3-interpretation`（87 父）约束 interpretation/multimedia/opaque handling。
`G-bp03r3-content-safety`（66 父）约束 content safety/confused-deputy boundary。
`G-bp03r3-directed-consumption`（50 父）约束 directed consumption/operation authorization。
`G-bp03r3-scope-authority`（44 父）约束 scope/authority。
`G-bp03r3-ownership-deferred`（37 父）约束 ownership/deferred surface。
`G-bp03r3-fixtures`（30 父）约束 required fixtures/cases。
`G-bp03r3-adr-normative`（11 父）约束 ADR Context/Decision/Consequences。

10 个 guard 覆盖 890 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。

## 验证范围

CT361 验证 890 父集合、原 16 列逐值保留、243 source current_text 与 r36 字节一致（242 literal/
1 edit）、4 个 BP03R3 ADR canonical 边界、source/work/parent/guard direct 列对、30 case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure，不是逐父
C3 oracle。真实 source/current、合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与
全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
