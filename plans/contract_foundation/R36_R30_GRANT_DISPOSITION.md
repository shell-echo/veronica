# r36 r30 Grant 剩余父语义处置

本页记录 CT362 对 r30 Grant（`r30_grant_obligations.csv`）268 父的 r36 当前处置。输入是
accepted r36 的 member01/02/04/11 与 ADR-BP03-001-R6。原 102 source unit（r30 基线）中 97 个在
r36 逐字存在、5 个改写（member01 OA 行、member04 559-568、ADR R2→R6 的 marker/revision/END）。
本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing
或 runtime/Gate。

## 范围与表

原父表是 [r30_grant_obligations.csv](traceability/r30_grant_obligations.csv)，共 268 行、17 列。
处置表是 [r36_r30_grant_disposition.csv](traceability/r36_r30_grant_disposition.csv)，268 行，
保留原 17 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
工作表是 [r36_r30_grant_work.csv](traceability/r36_r30_grant_work.csv)，source 表是
[r36_r30_grant_sources.csv](traceability/r36_r30_grant_sources.csv)，guard 表是
[r36_r30_grant_guards.csv](traceability/r36_r30_grant_guards.csv)。

102 source：97 literal_equal、5 blueprint_revision_or_current_edit；DECISIONS 按
ADR-BP03-001-R6 block + 行号定位。原 17 列中的 phase 是 multi-value 原始阶段集，保留在
`phase` 列；current_phase 取 semantic family，current_applicability 记录 family + 原始 phase。
current_owner 取 fact_owner。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| create-spawn | 174 | Creation/spawn 绑定 exact proposal、root/child identity、writer exclusion 与 one-use claim。 |
| derive | 39 | Grant/root/child/successor derivation 保 exact identity/lineage/parent/acyclic authority。 |
| source-read | 26 | Protected source read 使用 exact current source/currentness/disclosure；不替代。 |
| admission | 25 | Grant admission 使用 exact current admission/authorization decision；不自授/绕过。 |
| reconcile | 4 | Reconcile/replay/authorization 保 committed facts 与 one exact current result；不二次 claim。 |

全部 268 行仍 `c3_status=open`、`case_status=not_executed`；case_requirement 保持 not_executed。

## Guard catalog

`G-r30-create-spawn`（174 父）约束 creation/spawn。
`G-r30-derive`（39 父）约束 grant/root/child/successor derivation。
`G-r30-source-read`（26 父）约束 protected source read。
`G-r30-admission`（25 父）约束 grant admission。
`G-r30-reconcile`（4 父）约束 reconcile/replay/authorization。

5 个 guard 覆盖 268 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。

## 验证范围

CT362 验证 268 父集合、原 17 列逐值保留、102 source current_text 与 r36 字节一致（97 literal/
5 edit）、ADR-BP03-001-R6 canonical 边界、source/work/parent/guard direct 列对、case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault 取 required_when/on_failure，不是逐父 C3 oracle；原 phase 是
multi-value，current_phase 是 semantic family 映射，二者都保留。真实 source/current、合法
ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度
另行治理。
