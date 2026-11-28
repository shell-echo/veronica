# r36 bp03_core 剩余父语义处置

本页记录 CT363 对 bp03_core（`bp03_core_obligations.csv`）中 **400 个仅早期父** 的 r36 当前处置。
bp03_core 的 128 个 r36 有行父已由 accepted **CT315**（`r36_oad_use_disposition.csv`）覆盖，本片
不重复处置；本页只补 400 个仅早期父。输入是 accepted r36 的 member04 与 4 个 ADR
（ADR-BP03-001-R6、002-R2、003-R1、004-R1）。本页只表示 C2 当前处置与 C3 缺口登记，不表示
C3 执行、真实 source/current、读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [bp03_core_obligations.csv](traceability/bp03_core_obligations.csv)，共 528 行、16 列；
本片只取 400 个不在 CT315 的父。处置表是 [r36_bp03_core_disposition.csv](traceability/r36_bp03_core_disposition.csv)，
400 行，保留原 16 列并追加 current owner、phase、phase rule、applicability、source、work、guard
和状态。工作表是 [r36_bp03_core_work.csv](traceability/r36_bp03_core_work.csv)，source 表是
[r36_bp03_core_sources.csv](traceability/r36_bp03_core_sources.csv)，guard 表是
[r36_bp03_core_guards.csv](traceability/r36_bp03_core_guards.csv)。

120 source：115 个原 unit 的 r36 重锚（114 literal/1 edit）+ **5 个 C-S221–C-S225 current-source
supplement**（从 r34 恢复，补 BP03 两 Grant issuer/current、namespace/key/slots）；69 个父挂
supplement，supplement 行有反向 obligation_ids。current_owner 取
authority_owner，并对 O-03C-0394/O-03C-0395 改为 BP03 Authorization Authority（ADR-001-R6:1537-1547
sole issuer；其 legacy predicate/notes 保留原值，C3 只剩 source/current proof）。approval 18 行保留其混合 owner（Approval/Control Authority 12、已认证 WorkOrder
control 请求 source 5、BP01 Execution Authority 1）；r36 只把 **ApprovalUseReservation 链** 的
sole writer 定为 BP03 Authorization Authority（该链的行在 CT315，不在本片）。本片的 128 个 r36
有行父以 CT315 为 current，CT363 不覆盖。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| credential | 127 | Credential identity/grant 绑定 exact current key/issuer/scope/finite-use limit 与 protected resolver release。 |
| cleanup | 69 | Scoped resource cleanup actor/authorization 使用 exact current actor/scope/authorization。 |
| commercial | 44 | Commercial source facts/projections 是 exact input，不是平台 writer authority。 |
| workorder | 43 | WorkOrder admission 使用 exact current admission decision/identity。 |
| authorization-lineage | 39 | Authorization lineage/contraction 保 exact parent/lineage/current 与 monotone restriction。 |
| fixtures | 38 | Required fixtures/cases 定义 normal/negative/unknown；not executed。 |
| approval | 18 | Approval/Control Authority 是 ApprovalDecision/ApprovalGrant/SystemSafetyInterventionDecision 的 sole issuer；WorkOrder control command 是 BP01 execution input；ApprovalUseReservation 链的 sole writer 是 BP03 Authorization Authority（在 CT315）。 |
| adr-normative | 10 | BP03 ADR-001/002/003 的 Decision/Consequences 与 ADR-004 cleanup Decision/Consequences 规范内容；not metadata-only。 |
| scope | 6 | Scope/authority 每 fact 一个 owner；无 aggregate writer。 |
| ownership | 6 | Ownership/deferred surface 显式；不静默扩 scope。 |

全部 400 行仍 `c3_status=open`、`case_status=not_executed`；38 个 case_requirement 保持
not_executed。

## Guard catalog

`G-bp03c-credential`（127 父）约束 credential identity/grant。
`G-bp03c-cleanup`（69 父）约束 scoped resource cleanup。
`G-bp03c-commercial`（44 父）约束 commercial source facts/projections。
`G-bp03c-workorder`（43 父）约束 WorkOrder admission。
`G-bp03c-authorization-lineage`（39 父）约束 authorization lineage/contraction。
`G-bp03c-fixtures`（38 父）约束 required fixtures/cases。
`G-bp03c-approval`（18 父，owner 为 Approval/Control / WorkOrder control source / BP01 混合）约束 approval/control boundary；ApprovalUseReservation 链的 sole writer 是 BP03 Authorization Authority（该链在 CT315）。
`G-bp03c-adr-normative`（10 父）约束 ADR Decision/Consequences。
`G-bp03c-scope`（6 父）约束 scope/authority。
`G-bp03c-ownership`（6 父）约束 ownership/deferred surface。

10 个 guard 覆盖 400 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。guard owner 对
混合 family 写“各type原语义owner分别约束”，不冒充单一 writer。

## 验证范围

CT363 验证 400 父集合、原 16 列逐值保留、120 source current_text 与 r36 字节一致（114 literal/
1 edit/5 supplement）、4 个 ADR block canonical 边界、source/work/parent/guard direct 列对（含
supplement 反向 obligation_ids）、
38 case not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只
证明本片材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

current_owner 392/400 从 authority_owner 继承；8 行例外为 O-03C-0394/0395（sole issuer）与
O-03C-0194–0199（BP02 CapabilityPort/Provider Binding owner）。work 的 requirement/title/
normal/single_fault/unknown 逐字沿用原父；guard 是 phase 级条件索引。因此本片只做 r36 锚点
重定位 + phase/guard 标注，不记作重新推导的 current 语义。C-S221–C-S225 是 supplement。真实 source/current、合法 ordinary read、持久事务、物理 fencing、
runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
