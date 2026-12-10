# r36 全域 15 成员 / 60 ADR 双向 C2 收口核验报告

本报告为 [CT576 计划](../CT576_R36_C2_FULL_DOMAIN_BIDIRECTIONAL_AUDIT.md) 的 Repository C2 收口核验资产（非 Contract 规范或平台 Gate 结果），在阶段 A 全部 5 片（CT571–CT575）验收后，对 accepted r36 全部 15 个规范成员、60 项有效 ADR 及 19 张 `r36*_sources.csv` 执行全量机器复算与双向覆盖收口审计。
[CT459 原文定位](R36_C2_SOURCE_LOCATION_AUDIT.md) · [CT570 收口缺口总账](R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) · [R36 差异路由](R36_INPUT_DELTA.md)

---

## 一、15 规范成员 8,113 非空行精确分区（机器复算）

按 19 张 `plans/contract_foundation/traceability/r36*_sources.csv` 全部有效行区间去重复算（与 CT459 口径完全一致，`8,113 = 6,715 + 229 + 799 + 188 + 31 + 21 + 5 + 125`）：

| 分区类别 | 非空行数 | 占比 | 机器核验依据与处置状态 |
|---|---:|---:|---|
| 1. 含 `direct_work_ids` 覆盖 | 6,715 | 82.77% | 19 张 `r36*_sources.csv` 直接绑定当前工作 ID。 |
| 2. 含 `context_work_ids` 覆盖 | 229 | 2.82% | 19 张 `r36*_sources.csv` 绑定上下文工作 ID。 |
| 3. 显式 `metadata`/标题/标记/表头 | 799 | 9.85% | `disposition='metadata'` 或 `kind in ('heading','marker','table_header')`。 |
| 4. 显式 `context`/`context_only`/`metadata_only` | 188 | 2.32% | `context`（177 行）+ `context_only`（1 行）+ `metadata_only`（10 行），无遗漏规范条款。 |
| 5. `member11` 案例行（`case_required`/`case_requirement`） | 31 | 0.38% | 已由 [CT498](R36_BP05_GRANT_OAD_CASE_TRACE.md) 完成 31 个架构案例双向追溯。 |
| 6. `DECISIONS.md` `dependency_open` 行 | 21 | 0.26% | `L1485–1491`、`L1613`、`L1722–1727`、`L1729–1735`（`ADR-BP03-001-R6` 两级 Grant 与受限 OAD 源读案例），已分别锚定 **CT574**（`capability_grant_r36`）及 `approval_use_r36` / `oad_local_disposition`。 |
| 7. `DECISIONS.md` `new_r36_atom/r36_delta` 行 | 5 | 0.06% | `L2352`、`L2414–2417`（`ADR-BP03R2-001-R2` 显式受限控制/源读），已锚定 `approval_use_r36` / `evidence_trust_r36` / `projection_classification_binding`。 |
| 8. CT459 引文差集行（详见第二节） | 125 | 1.54% | **95 行纯结构标题/ADR 标记/Markdown 表头 + 30 行已路由正文/表项**，0 条未路由规范义务。 |
| **合计** | **8,113** | **100.00%** | **15 个规范成员全部非空行 100% 闭环定位与归类。** |

---

## 二、CT459 125 条引文差集逐项清零核验

经逐行读取原文核验，125 条差集行中：
- **95 条纯结构行**（57 条标题与 `<!-- ADR-CANONICAL-START/END -->`/身份/Owner 标记 + 38 条 Markdown 表头含 `DECISIONS.md:L793` Memory 概念表头），不承载独立规范义务；
- **30 条正文与表数据行**，全部已有明确权威归属与既有切片路由：

| 位置与行号 | 行数 | 原文内容类别 | 既有权威路由与锚点 |
|---|---:|---|---|
| `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md:L935` | 1 | `The following remain deliberately undecided here:` 引导语 | 已由 **CT526**（[R36_BP03_CORE_DISPOSITION.md](R36_BP03_CORE_DISPOSITION.md#ct526-职责分派与-f5-跨阶段授权)）路由至其职责正文。 |
| `DECISIONS.md:L62–63` | 2 | 继承比较表 `ADR-BP03-004-R1`、`ADR-BP04-011-R1` 两行 | 已由 **CT447**（[BLUEPRINT_INPUT_SCOPE.md](BLUEPRINT_INPUT_SCOPE.md)）完成逐身份与摘要核对。 |
| `DECISIONS.md:L132–136` | 5 | 五项显式 R1→R2 替换声明表行 | 已由 **CT447** 与 [R36_INPUT_DELTA.md](R36_INPUT_DELTA.md) E36 路由。 |
| `DECISIONS.md:L1752–1756` | 5 | `ADR-BP03-002-R2` Context 段落（有限额度与干预背景） | 已由 **CT460** 核验原始约束与案例，并由 `approval_use_r36` 实现消费。 |
| `DECISIONS.md:L1936–1940` | 5 | `ADR-BP03-003-R1` Context 段落（Credential 隔离背景） | 已由 **CT461** 核验原授权/短期 grant/使用额度，并由 `credential_r36` 覆盖。 |
| `README.md:L3–6, L8–15` | 12 | 包介绍、独立性声明与 Memory/Provider/OAD/Scenario 四域摘要 | 已由 **CT447** 与 [R36_INPUT_DELTA.md](R36_INPUT_DELTA.md) E01–E37 完整分派。 |
| **合计** | **30** | — | **未路由规范正文行 = 0。** |

---

## 三、60 项有效 ADR 与 5 项 R1→R2 传递影响核验

1. **60 项有效 ADR 全量覆盖**：
   - `DECISIONS.md` 中 `ADR-CANONICAL-START`/`END` 精确匹配 **60 项有效 ADR**（顺序与 `DECISIONS.md` 顶部有效表及 `ACCEPTANCE_RECORD` 100% 一致）。
   - **59/60** 在 19 张 `r36*_sources.csv` 中具备 `direct_work_ids`；唯一 0 `direct_work_ids` 的 **`ADR-BP01-010-R1`**（`DECISIONS.md:L3952–3996`，Single-use Workspace writer assignment and execution admission，37/37 非空行已覆盖）在 `r36_bp01_remaining_sources.csv` 中全部规范段落均已映射至 `O-01-0086..O-01-1103`（且 `L3977–3984` 同时在 `r36_execution_sources.csv` 具 `context_work_ids` 覆盖），其有限 C3 机器关系已落于 `workspace_writer_r36`。
2. **5 项 R1→R2 替换传递影响闭环**：
   - `ADR-BP01-004-R2`（Memory records/cuts，M1–M7）→ `member01/02` + `memory_r36`；
   - `ADR-BP02-004-R2` 与 `ADR-BP02R3-001-R2`（Provider 三原事实与无环配置角色，P1–P7）→ `member01/03/09` + `provider_r36`；
   - `ADR-BP03-002-R2`（Approval-use 与 OAD 同 allocation 序列化，A1–A15）→ `member01/04` + `approval_use_r36` + `oad_local_disposition`；
   - `ADR-BP05-001-R2`（Scenario 不可变精确源与无自有撤回，S1–S20）→ `member01/10` + `witness_scenario_r36`。
   - 全部 49 项新增场景（M1–M7、P1–P7、A1–A15、S1–S20）当前状态仍保持 `not_executed`（待 C6 同版 Conformance 执行）。

---

## 四、阶段 A 完成后现状与阶段 C（C4 归并）入口

- **`spec/contract/source_inputs/` 最新规模**：由 CT570 盘点时的 **21** 个目录增长至 **26** 个目录（新增 `execution_lifecycle_r36`、`technical_accounting_r36`、`resource_cleanup_r36`、`capability_grant_r36`、`artifact_eligibility_r36`，5 个新增目录全部兼容 CPython 3.9.6 与 3.13.16，且 CT573–CT575 已开始复用 `technical_accounting_r36.common` 的共享受控 SQLite/帧验证层）。
- **剩余领域补边（不阻塞首个 8 项闭环，纳入 C4/C5 前后继切片）**：
  - **G7**：`member06` 保留/保全/删除/导出 copy closure，以及 `member07` Skill 分类/安全扫描；
  - **G8**：`member12` 冻结后正式 Module 准入、部署资格、后冻结 Evaluation 与 `ProductionApprovalDecision`。
- **下一步（阶段 C：C4 实现归并与结构收债）**：
  1. 统一 Python 最低运行时基线（解决既有 4 个 Python 3.10+ 目录与 22 个 3.9 目录的割裂）；
  2. 抽取全仓共享受控 SQLite 事务与规范 JSON/摘要层（收债既有 13 套重复事务与 `reservation_store.py` 1,031 行单体债，关闭 F-12）；
  3. 对 110 个 `spec/contract/candidates/` 旧候选完成唯一当前实现选择或显式归档迁移（含 G2/G4 端到端对齐），随后进入 C5 闭包 → C6 同版 Conformance → C7 正式 Gate（并行可启动 AP00 技术栈与 workspace 规划）。

---

## 五、边界声明

- 本报告仅记录 Repository 层面的 C2 双向覆盖机器核验结果，不替代正式 Contract 规范、Conformance 执行或任何平台 Gate。
- 8,600 原父仍为 `open`，原架构案例与 49 项 r36 新增案例仍为 `not_executed`。
