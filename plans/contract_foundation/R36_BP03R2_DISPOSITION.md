# r36 BP03R2 剩余父语义处置

本页记录 CT360 对 BP03R2（`bp03r2_obligations.csv`）680 父的 r36 当前处置。输入是
accepted r36 的 member06（Data/Conversation/Memory/Deletion Governance）与 4 个 BP03R2 ADR
（ADR-BP03R2-001-R2、002-R2、003-R2、004-R2）。原 148 source unit 中 142 个在 r36 逐字存在、
6 个改写（ADR-001-R1→R2 的 marker/revision/order/fixture 与 member06 授权方向句）。本页只表示
C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing 或
runtime/Gate。

## 范围与表

原父表是 [bp03r2_obligations.csv](traceability/bp03r2_obligations.csv)，共 680 行、16 列。本片
处置表是 [r36_bp03r2_disposition.csv](traceability/r36_bp03r2_disposition.csv)，680 行，保留原
16 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
对应工作表是 [r36_bp03r2_work.csv](traceability/r36_bp03r2_work.csv)，source 表是
[r36_bp03r2_sources.csv](traceability/r36_bp03r2_sources.csv)，guard 表是
[r36_bp03r2_guards.csv](traceability/r36_bp03r2_guards.csv)。

148 个原 source：142 literal_equal、6 blueprint_revision_or_current_edit；另加 3 个
`new_r36_atom` source（member06:105-144、DECISIONS:2352-2393、2414-2417），它们没有 680 原父，
登记为后继切片输入。current_owner 取 authority_owner，current_applicability 逐父记录
phase/binding_role/subject/applicability；existing_subcoverage 逐行保留 r34 原值并追加“; whole-case not executed”（无覆盖时写 none）。

## r36 新增内容（delta gap）

r36 相对 r29 新增两段规范内容，未在 680 原父内，本片只登记、不冒充已覆盖：

- member06:105-144 `## Bounded OAD source-read Handling boundary`（A/B 两条有限读取规则与
  read-cut 非事务/非 fence 声明）。
- DECISIONS:2352-2393 ADR-BP03R2-001-R2 `### Explicit bounded control/source reads`，及
  2414-2417 的 4 条新增 required fixture。

因此本片 case 集是原 37 个 case_requirement；r36 新增的 4 条 fixture（A/B 读取、敏感控制绑定、
OAD handling 替换、local cut 当前性）不在 680 父内，需后继切片建立父项与 work。不得把“151
source”读成“r36 BP03R2 语义已全覆盖”。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| consent-privacy-memory | 198 | Consent projection、privacy access、Conversation/Memory 使用 exact current consent/classification；不扩权或隐藏复用。 |
| retention-deletion | 177 | Retention/hold/deletion 按 exact current policy；restore 重放 disposition；unknown 不当作允许。 |
| classification-handling | 150 | Classification/purpose-specific handling 绑定同一完整 exact current classification sequence；不同 revision/order/不完整覆盖为 unresolved/denied。 |
| redaction-export | 86 | Redaction/export 保 exact scope/purpose/authority；无隐藏 export 或 redaction 扩权。 |
| fixtures | 37 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| authority-allocation | 28 | Authority allocation 每 type/fact 一个 owner；无 aggregate writer 或跨 authority borrow。 |
| boundary | 4 | Governance overview 与 boundary/invariants；无 cross-owner writer。 |

全部 680 行仍 `c3_status=open`、`case_status=not_executed`；37 个 case_requirement 保持
not_executed，work.kind 标记为 case_requirement。

## Guard catalog

`G-bp03r2-consent`（198 父）约束 consent projection/privacy/Conversation/Memory。
`G-bp03r2-retention`（177 父）约束 retention/hold/deletion。
`G-bp03r2-classification`（150 父）约束 classification/purpose-specific handling。
`G-bp03r2-redaction`（86 父）约束 redaction/export。
`G-bp03r2-fixtures`（37 父）约束 required fixtures/cases。
`G-bp03r2-authority`（28 父）约束 authority allocation。
`G-bp03r2-boundary`（4 父）约束 governance overview/boundary/invariants。

7 个 guard 覆盖 680 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。guard owner 对
boundary/fixtures 使用“各type原语义owner分别约束”，不把跨 owner 边界写成单一 Data Lifecycle
Authority。

## 验证范围

CT360 验证 680 父集合、原 16 列逐值保留、151 source current_text 与 r36 字节一致（142 literal/
6 edit/3 new_r36_atom）、4 个 BP03R2 ADR canonical 边界、source↔work↔parent↔guard 的 direct
列对、37 case not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。
所有结果只证明本片材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

r36 delta（member06:105-144、DECISIONS:2352-2393、2414-2417 及 4 条新 fixture）未建立父项，
属后继切片；work.normal/single_fault/unknown 逐字保留原 case_positive/negative/unknown_failure，
不是逐父 C3 oracle。真实 source/current、合法 ordinary read、持久事务、物理 fencing、
runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
