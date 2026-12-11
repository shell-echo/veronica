# CT576 r36 全域 15 成员 / 60 ADR 双向 C2 收口核验与 125 条引文差集清零

`accepted`（Repository C2 收口核验）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 B 首项任务，在阶段 A 全部 5 片（CT571–CT575）完成后，对 accepted r36 全部 15 个规范成员（8,113 个非空行）、60 项有效 ADR 与 19 张 `r36*_sources.csv` 执行全量机器复算与双向覆盖审计，逐行消解 CT459 遗留的 125 条引文差集、核验 245 条无 work_id 覆盖行（含 21 条 `dependency_open`、5 条 `new_r36_atom`、31 条 CT498 案例行与唯一 0 `direct_work_ids` 的 `ADR-BP01-010-R1`）及五项 R1→R2 替换的传递影响，并明确阶段 C（C4 实现归并）的精确入口。

## 范围与权威

依据 accepted r36 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/` 全部 15 个规范成员与 60 项有效 ADR、[CT459 原文定位](contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md)、[R36 差异路由](contract_foundation/R36_INPUT_DELTA.md) 及 19 张 `plans/contract_foundation/traceability/r36*_sources.csv`。

- **Scope**：
  1. 新建 [R36_C2_FULL_DOMAIN_CLOSEOUT_AUDIT.md](contract_foundation/R36_C2_FULL_DOMAIN_CLOSEOUT_AUDIT.md)，记录机器复算的完整覆盖口径：
     - 15 成员 8,113 非空行精确分区：`6,715` `direct_work_ids` + `229` `context_work_ids` + `799` `metadata`/`heading`/`marker`/`table_header` + `188` `context`/`metadata_only` + `31` `member11` 案例行（CT498）+ `21` `dependency_open`（锚定 CT574 & `approval_use_r36`）+ `5` `new_r36_atom`（锚定 `approval_use_r36`/`evidence_trust_r36`/`projection_classification_binding`）+ `125` CT459 差集行（`95` 纯结构标题/标记/表头 + `30` 已由 CT447/CT460/CT461/CT526/E01–E37 路由的正文/表项行）= `8,113`，**0 条未路由规范正文行**；
     - 60/60 有效 ADR 全覆盖核验（59/60 含 `direct_work_ids`，唯一例外 `ADR-BP01-010-R1` 37/37 行已在 `r36_bp01_remaining_sources.csv` 映射至 `O-01-0086..O-01-1103` 并落于 `workspace_writer_r36`）；
     - 5 项 R1→R2 替换（`ADR-BP01-004-R2`、`ADR-BP02-004-R2`、`ADR-BP03-002-R2`、`ADR-BP02R3-001-R2`、`ADR-BP05-001-R2`）及 49 项新增 M/P/A/S 案例的传递影响与模块锚点核对；
     - 阶段 A 完成后 `spec/contract/source_inputs/` 模块盘点更新（21 → 26 目录）与剩余 G7/G8（`member06` 删除/保全导出闭环、`member07` Skill 安全扫描、`member12` 后冻结链）及阶段 C（C4 统一 Python 基线与共享底层抽取）入口说明。
- **Non-goals**：不修改任何 `spec/blueprint/`、`spec/contract/` 或既有 `r36*_sources.csv` 源码，不改变 8,600 原父 `open` 或原案例 `not_executed` 状态，不声明 U2/C2 最终 Contract 冻结或正式 Gate 通过。

## 所有权、验证、停止与回滚

- **Execution baseline**：`5514b8cb16dc68ef8435dc33c58457b497d02141`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT576_R36_C2_FULL_DOMAIN_BIDIRECTIONAL_AUDIT.md`
  - `plans/contract_foundation/R36_C2_FULL_DOMAIN_CLOSEOUT_AUDIT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
- **验证**：
  - 独立复算脚本核验全部 15 成员非空行、60 ADR、19 张 `r36*_sources.csv` 与 26 个 `source_inputs/` 目录计数；
  - `git diff --check`、白名单与相对链接核对；
  - 未参与编写的独立只读 reviewer 核验精确候选提交（P1/P2 必须为 0）。
- **停止条件**：任一计数与仓库实查不符、修改越出白名单或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与独立审查记录

- **机器复算核验（2026-12-10）**：15 成员非空行合计 `8,113`，19 张 `r36*_sources.csv` 精确分区 `6,715 + 229 + 799 + 188 + 31 + 21 + 5 + 125 = 8,113`；125 条 CT459 差集确认为 95 条纯结构行 + 30 条已路由正文/表项行（0 未路由）；60 项有效 ADR 与 `source_inputs/` 26 目录计数全部核验通过。
- **Git 检查**：`git diff --check` 无告警，全部变更严格落入白名单，14 处相对链接与锚点均指向真实文件。
- **独立只读审查**：未参与编写的 `CT576 Independent Reviewer` 独立复算精确候选提交 `4338cf85`，结论为 `P1=0, P2=0, P3=2`（验收通过）；2 项 P3 精确度微调（`ADR-BP01-010-R1` 映射下界 `O-01-0086..O-01-1103` 及 60 ADR 有序清单位于 `DECISIONS.md` 顶部有效表与 `ACCEPTANCE_RECORD`）已在验收提交中顺手修正。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本报告为 Repository 层 C2 双向覆盖核验，不替代正式 Contract/Conformance 或平台 Gate；8,600 原父仍为 `open`，原架构案例与 49 项新增案例仍为 `not_executed`；下一步转入阶段 C（C4 实现归并与结构收债：统一 4 个 Python 3.10+ 目录与 22 个 3.9 目录基线、抽取共享 SQLite/JSON 底层并启动 110 个旧候选归并）。
