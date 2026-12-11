# CT612 B18 `observation_r36` 跨 owner 结果投影与按 Cut 恢复（5 项剩余 `partial` → `core`）

`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。承接 [CT611](CT611_B08_FORMAL_ADMISSION_AND_CONSUMPTION_CORE.md)，在 `spec/contract/source_inputs/observation_r36/` 新增严格只派生、零 SQLite 写入且零循环依赖的结果投影与按 Cut 重连模块 `result_projector.py` 及双版测试 `test_result_projector.py`，将 B18 剩余全部 5 项 `partial`（`result_observation_v1`、`tree_result_observation_v1`、`tree_workorder_result_v1`、`joint_tree_result_observation_v1`、`result_cut_resolution_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`87 core / 14 partial / 0 pending / 7 reference_only / 2 excluded`**，B18 清零 `partial`）。

## 范围与权威

- **Scope**：
  1. 新增 `spec/contract/source_inputs/observation_r36/result_projector.py`（严格只派生、零 SQLite 写入、不导入 `data_handling_r36` 以避免与 `data_handling_r36 -> observation_r36` 形成循环依赖）：
     - `CrossOwnerResultRecord`（自包含摘要 `result_record_digest` / `seal_result_record`，强校验 `scope`/`authority`/`lineage`/`work_order_identity`/`run_identity`/`terminal_phase`、`data_handling_outcome` 三态+脱敏 `allowed`/`redacted`/`denied`/`unresolved` 与 `redacted_fields` 耦合不变量，以及 `init=False` 负向成熟度标志）；
     - `project_result_observation`（`result_observation_v1`）：单 run 跨 owner 结果观察与按 B13 结果脱敏/阻断（`denied`/`unresolved` 强制清空负载、零敏感字段泄露）；
     - `project_tree_result_observation`（`tree_result_observation_v1`、`tree_workorder_result_v1`、`joint_tree_result_observation_v1`）：整树与任意子树终端结果聚合投影，严格区分 `observed_results`、`redacted_runs`、`denied_runs`、`unresolved_runs`、`pending_runs` 与 `work_order_convergence_status`（子树投影绝不伪装整单收敛）；
     - `resolve_result_cut_reconnect` 与 `ResultCutCheckpoint`（`result_cut_resolution_v1`）：按 Cut 增量重连、检查点摘要验真（`result-cut-digest-mismatch`）、序列回退/同位分叉/历史结果篡改检测（`result-cut-reset-detected`）与游标缺口检测（`result-cut-gap-detected`），严格保留 `is_current_cut` / `historical` 边界与全部 `init=False` 负向标志。
  2. 新增 `spec/contract/source_inputs/observation_r36/test_result_projector.py`：覆盖 5 项 B18 能力正负例、脱敏/拒绝/未知阻断、跨 lineage/跨 work_order/非终态 run 拒绝、子树与整树收敛、按 Cut 重连缺口/回退/篡改检测、`init=False` 不可变与零 SQLite 写入。
  3. 同步更新 `spec/contract/source_inputs/observation_r36/README.md` 与 C4 台账：`r36_c4_candidate_selection.csv`（5 项 B18 候选 → `migrated_r36_core`）、`r36_c4_source_inputs_inventory.csv`（`observation_r36`: `2 prod / 2 test`，不新增循环依赖）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `87 core / 14 partial / 0 pending`，B18 零 `partial`）。
- **Non-goals**：不引入未锁第三方依赖；不在 `observation_r36` 新增任何 SQLite 写入或状态权威；不导入 `data_handling_r36`；不声称正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准已执行；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`2cef1c5cfe292f1265346c72cfaad2b8ce103d23`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT612_B18_RESULT_OBSERVATION_AND_CUT_RESOLUTION_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/observation_r36/README.md`
  - `spec/contract/source_inputs/observation_r36/result_projector.py`
  - `spec/contract/source_inputs/observation_r36/test_result_projector.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `observation_r36.test_result_projector`、`observation_r36.test_observation_projector`、`shared_store_r36`、`contract_closure_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、新增 SQLite 写入或循环导入、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - 全量关联回归（`observation_r36`、`data_handling_r36`、`shared_store_r36`、`contract_closure_r36`）：CPython `3.9.6`（33/33 OK）与 `3.13.16`（33/33 OK）双绿；
  - 复审修复后重跑（`observation_r36` + `shared_store_r36.test_c4_selection_integrity`）：CPython `3.9.6`（13/13 OK）与 `3.13.16`（13/13 OK）双绿，`git diff --check` 零告警；
  - AST 守卫确认 `result_projector.py` 零 `sqlite3` 导入、零 `data_handling_r36` 导入（无循环依赖）。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `1aff9b9b` 发现 `0 P1 / 1 P2 / 2 P3`（P2-1：晚到跨 owner 结果按 `prior_seen_runs` 过滤避免从 `delta_results` 漏收；P3-1：`_validate_snapshot` 增加 `is_current_cut` 一致性与全树连通性守卫；P3-2：`work_order_phase == 'unresolved'` 与 `ObservedRunNode.phase == 'unresolved'` 覆盖）；
  - 全部修复提交至精确候选 `c7f41292` 后复审结论：**`P1 = 0, P2 = 0, P3 = 0`（0/0/0 通过）**。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片推进本地规范实现至 `87 core / 14 partial / 0 pending`（B18 零 `partial`），不构成正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
