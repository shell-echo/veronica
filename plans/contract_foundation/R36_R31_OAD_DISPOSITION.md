# r36 r31 OAD 剩余父语义处置

本页记录 CT365 对 r31 OAD（`r31_oad_obligations.csv`）379 父的 r36 当前处置。输入是
accepted r36 的 member01/04/06/11 与 ADR-BP03-001-R6、ADR-BP03R2-001-R2。原 162 source unit
（r31 基线）中 157 个在 r36 逐字存在、5 个改写（member01 OA 行、member11 R3→R6 段、ADR R3→R6 的
marker/revision/END）。R6 新增的 1592-1624/1641-1662 两段不在本片 162 source 内，由
r36_installation_*/r36_r33_provisioning_* 覆盖。本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、
读取、事务、fencing 或 runtime/Gate。

## 范围与表

原父表是 [r31_oad_obligations.csv](traceability/r31_oad_obligations.csv)，共 379 行、17 列。
处置表是 [r36_r31_oad_disposition.csv](traceability/r36_r31_oad_disposition.csv)，379 行，保留原
17 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
工作表是 [r36_r31_oad_work.csv](traceability/r36_r31_oad_work.csv)，source 表是
[r36_r31_oad_sources.csv](traceability/r36_r31_oad_sources.csv)，guard 表是
[r36_r31_oad_guards.csv](traceability/r36_r31_oad_guards.csv)。

162 source：157 literal_equal、5 blueprint_revision_or_current_edit；S130/S132/S145/S150/S151
重锚到 ADR-BP03R2-001-R2 的 2287/2294/2395/2406/2407（+282）。current_owner 取 fact_owner，
22 个未解析 owner 加 `UNRESOLVED-OWNER:` 前缀（含 4 个未在本片命名），43 个按 type 参数化
role owner 保留；62 个 fact≠
original-source 行加 original-source 注记；current_applicability 逐父记录 phase/binding_role/subject/required_when。本 r36 表取代 r34_oad_disposition.csv 的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| disclosure | 145 | A/B disclosure 携带 exact refs/current 与 lawful disclosure；不扩权。 |
| classification | 53 | Classification issue/consume 绑定 exact current DCA decision sequence；不替代。 |
| ordinary-operation | 43 | Ordinary operation dependency 使用 exact current OAD；不重用 stale。 |
| handling | 41 | Handling issue/consume 绑定 exact current DHA decision；不扩权。 |
| provision | 34 | OAD provisioning 使用 exact current provision inputs；不自供。 |
| original-proof | 30 | Original proof 绑定 exact source/current/owner；不伪造。 |
| own-disposition | 16 | OAD own-disposition 保 exact current decision/lineage。 |
| retained-grant | 11 | Retained grant dependency 保 exact current grant；不扩权。 |
| initial-create | 2 | Initial WO/root 创建顺序不增加 second OAD/future-execution 前置；bounded initial installation 不是 bootstrap 例外。 |
| trace-proof | 3 | S053 原文：每个独立 input 在真实 consumer 依赖前可追溯到 original owner/current scope/lawful path。 |
| c3-meta | 1 | 单一 C3/not-executed 规划行；不是 r36 predicate，不挂 guard。 |

全部 379 行仍 `c3_status=open`、`case_status=not_executed`。

## Guard catalog

`G-r31-disclosure`（145 父）、`G-r31-classification`（53）、`G-r31-ordinary-operation`（43）、
`G-r31-handling`（41）、`G-r31-provision`（34）、`G-r31-original-proof`（30）、
`G-r31-own-disposition`（16）、`G-r31-retained-grant`（11）、`G-r31-initial-create`（2）、
`G-r31-trace-proof`（3）。

10 个 guard 覆盖 378 父；c3-meta 1 父未挂 guard。guard 是 phase 级条件索引（guard 父集合与
phase 相等），不覆盖多 binding_role 的次条件；混合 family 的 guard owner 写“各type原语义owner
分别约束”，不冒充单一 writer。

## 验证范围

CT365 验证 379 父集合、原 17 列逐值保留、162 source current_text 与 r36 字节一致（157 literal/
5 edit）、ADR canonical 边界、source/work/parent/guard direct 列对、case not_executed、CSV
UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片材料一致性，不证明
C3 case 执行或真实运行前提。

## 剩余风险

work.normal 有 2 种取值（371/379 相同）、single_fault 有 8 种（361/379 相同），属模板化；
unknown/replay/phase_error/remaining/existing_subcoverage 各只有 1 种取值；phase 是 r31 phase 列的字符串归一，不是 r36 重新
判定。work 不是逐父 C3 oracle。真实 source/current、合法 ordinary read、持久事务、物理 fencing、runtime/Gate
与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。
