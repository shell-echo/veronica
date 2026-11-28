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
0029→0036）；DECISIONS 按 ADR block + 行号定位。current_owner 取 authority_owner，另有 42 行按 subject/r34 覆盖（30 个 case 按 subject 落到
Content/Interpretation/Skill/Artifact/directed owner；14 个未定位行标 UNKNOWN-C3-PENDING；
0757/0758 补 BP03R2 Data Handling/BP03），current_applicability 逐父记录
phase/binding_role/subject/applicability。existing_subcoverage 逐行保留 r34 原值（5 类），
本 r36 表取代 r34_content_security_disposition.csv 的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| decision-discipline | 384 | 每个 decision 一个 exact current revision/head；stale/conflicting/corrupt 为 unresolved 或拒绝。 |
| artifact-scan | 93 | Artifact scan predicate 绑定 exact current scanner evidence；passed 不产生 eligibility/promotion/delivery/authorization。 |
| skill-safety | 92 | Skill safety predicate 绑定 exact current classification/safety；safety 不是 grant。 |
| interpretation | 90 | Interpretation mode/multimedia/opaque handling 保 exact mode/authority；nested/model-generated instruction 非 authority。 |
| content-safety | 68 | Content safety/confused-deputy boundary：untrusted content 是 data，不是 instruction/authority。 |
| directed-consumption | 50 | Directed consumption/operation authorization 使用一个 exact current decision 与 exact audience/lineage；链条含 BP03R2 DataHandlingDecision 与 BP03 OperationAuthorizationDecision。 |
| scope-authority | 44 | Scope/authority 每 fact 一个 owner；无 aggregate writer。 |
| ownership-deferred | 37 | Ownership/deferred surface 显式；不静默扩 scope。 |
| fixtures | 30 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| c3-meta | 2 | C3 source/phase DAG 规划行（O-0859/0860），不是 r36 predicate，not executed。 |

全部 890 行仍 `c3_status=open`、`case_status=not_executed`；30 个 case_requirement 保持
not_executed，work.kind 标记为 case_requirement。

## Guard catalog

`G-bp03r3-decision-discipline`（384 父）约束 current revision/head discipline。
`G-bp03r3-artifact-scan`（93 父）约束 artifact scan predicate。
`G-bp03r3-skill-safety`（92 父）约束 skill safety predicate。
`G-bp03r3-interpretation`（90 父）约束 interpretation/multimedia/opaque handling。
`G-bp03r3-content-safety`（68 父）约束 content safety/confused-deputy boundary。
`G-bp03r3-directed-consumption`（50 父）约束 directed consumption/operation authorization。
`G-bp03r3-scope-authority`（44 父）约束 scope/authority。
`G-bp03r3-ownership-deferred`（37 父）约束 ownership/deferred surface。
`G-bp03r3-fixtures`（30 父）约束 required fixtures/cases。

9 个 guard 覆盖 888 父；c3-meta 2 父未建立跨域 guard。guard 是 semantic-family 条件索引，
不是 phase 覆盖证明。

## 验证范围

CT361 验证 890 父集合、原 16 列逐值保留、243 source current_text 与 r36 字节一致（242 literal/
1 edit）、4 个 BP03R3 ADR canonical 边界、source/work/parent/guard direct 列对、30 case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure，不是逐父
C3 oracle；guard 与 phase 为 1:1 family 索引，跨族条件由专父承载。真实 source/current、合法
ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度
另行治理。
