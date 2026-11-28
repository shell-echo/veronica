# r36 r33 Provisioning 剩余父语义处置

本页记录 CT364 对 r33 Provisioning（`r33_provisioning_obligations.csv`）190 父的 r36 当前处置。
输入是 accepted r36 的 member01/04/11 与 ADR-BP03-001-R6。原 119 source unit（r33 基线）中 114 个
在 r36 逐字存在、5 个改写（member01 OA 行、ADR R5→R6 的 marker/revision/provisioning 段/END）。
本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing
或 runtime/Gate。

## 范围与表

原父表是 [r33_provisioning_obligations.csv](traceability/r33_provisioning_obligations.csv)，共 190
行、17 列。处置表是 [r36_r33_provisioning_disposition.csv](traceability/r36_r33_provisioning_disposition.csv)，
190 行，保留原 17 列并追加 current owner、phase、phase rule、applicability、source、work、guard
和状态。工作表是 [r36_r33_provisioning_work.csv](traceability/r36_r33_provisioning_work.csv)，
source 表是 [r36_r33_provisioning_sources.csv](traceability/r36_r33_provisioning_sources.csv)，
guard 表是 [r36_r33_provisioning_guards.csv](traceability/r36_r33_provisioning_guards.csv)。

119 source：114 literal_equal、5 blueprint_revision_or_current_edit；DECISIONS 按
ADR-BP03-001-R6 block + 行号定位。current_owner 取 fact_owner，其中 62 个 placeholder 行改用
r34 current_owner_boundary（已按 r36 member04:336-341 生产者边界复核）；current_applicability 逐父记录 phase/binding_role/subject/
required_when + route_scope（只在本原供给 route 及本叶 phase 适用，不把缺 prior root 扩大为独立
commissioning）。本 r36 表取代 r34_provisioning_disposition.csv 的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| before-prepare | 47 | Provisioning preparation 前存在 exact prior roots/authority/source inputs；不自供。 |
| disclosure | 36 | A/B disclosure 保 exact refs/current 与 lawful disclosure；不扩权。 |
| prior-inputs | 21 | Prior inputs 由 exact current owner 提供；不替代/不伪造。 |
| future-acceptance | 21 | Future acceptance 是独立显式 decision；不被 provisioning 假定。 |
| provision-evaluate | 19 | Provision/evaluate 使用 exact current inputs 与一个 immutable result。 |
| local-commit | 12 | Local commit 原子且 owner-scoped；无隐藏跨 owner transaction。 |
| retry-recovery | 9 | Retry/rotation/recovery 保 committed facts 与 exact current；不重放 effect。 |
| design-boundary | 9 | Design boundary 分离 Contract/fixture 与实际实现；不提升 maturity。 |
| commit-revalidate | 7 | Commit 前重验 exact current；stale/unknown 阻断。 |
| delivery | 4 | Transport/delivery 只把 selected original inputs 交给 exact provisioning consumer；不授领域 authority。 |
| prepare | 3 | Prepare 只写自己的 preparation facts；不 admission。 |
| audit-convergence | 2 | Audit convergence 保 observed facts；不转移 authority。 |

全部 190 行仍 `c3_status=open`、`case_status=not_executed`。

## Guard catalog

`G-r33-before-prepare`（47 父）、`G-r33-disclosure`（36）、`G-r33-prior-inputs`（21）、
`G-r33-future-acceptance`（21）、`G-r33-provision-evaluate`（19）、`G-r33-local-commit`（12）、
`G-r33-retry-recovery`（9）、`G-r33-design-boundary`（9）、`G-r33-commit-revalidate`（7）、
`G-r33-delivery`（4）、`G-r33-prepare`（3）、`G-r33-audit-convergence`（2）。

12 个 guard 覆盖 190 父；它们是 semantic-family 条件索引，不是 phase 覆盖证明。12 条 guard
owner 均写“各type原语义owner分别约束”，不冒充单一 writer；A/B disclosure 在 guard 层合并为
一个 family，per-parent 行仍保留 original_phase 与 A/B 专属谓词。

## 验证范围

CT364 验证 190 父集合、原 17 列逐值保留、119 source current_text 与 r36 字节一致（114 literal/
5 edit；S088=1641-1651、S045=1015）、ADR-BP03-001-R6 canonical 边界、source/work/parent/guard
direct 列对、case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work.normal/single_fault 取 required_when/on_failure；unknown/replay/phase_error/remaining 为模板，
不是逐父 C3 oracle。r36 新增的 bounded commissioning profile（DECISIONS:1592-1624、member04:179-287）
不在本片，由 r36_installation_* 覆盖。真实 source/current、
合法 ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产
成熟度另行治理。
