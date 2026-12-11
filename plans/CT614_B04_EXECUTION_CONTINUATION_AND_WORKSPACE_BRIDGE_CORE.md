# CT614 B04 最后 10 项 `partial` → `core` 收口（达成 101/101 全仓 C4 零 `partial`）与全 31 包 C6 基线刷新

`accepted`（阶段 C/D `partial → core` 全仓收口与 C6 基线刷新，非正式 Gate/冻结声明）。承接 [CT613](CT613_B15_RECOVERY_BRIDGE_AND_WORKSPACE_LEASE_CORE.md)，补齐全仓最后 10 项 `migrated_r36_partial`（全部位于 B04）：在 `execution_lifecycle_r36/` 新增只派生、零写入的 `continuation_bridge.py` 与双版测试（覆盖 8 项父子结果消费、继续矩阵、父自有结果、撤销/暂停、B15 资源围栏与检查点回放恢复），在 `workspace_writer_r36/` 新增只派生、零写入的 `execution_bridge.py` 与双版测试（覆盖 `workspace_work_v1` 与 `execution_completion_v1`），将全仓 110 项旧候选总账推进至 **`101 core / 0 partial / 0 pending / 7 reference_only / 2 excluded`**（全仓 C4 100% 零 `partial`），并使用核准工具链刷新全 31 包 C6 Conformance 与 C7 预检基线（**31/31 `passed`，1,355/1,355 全绿**）。

## 范围与权威

- **Scope**：
  1. 新增 `spec/contract/source_inputs/execution_lifecycle_r36/continuation_bridge.py` 与 `spec/contract/source_inputs/execution_lifecycle_r36/test_continuation_bridge.py`（严格只派生、零 SQLite 写入、零新增跨包依赖，覆盖 8 项 B04 候选：`child_result_consumption_v1`、`execution_result_consumption_v1`、`parent_own_result_v1`、`parent_result_continuation_v1`、`parent_terminal_continuation_v1`、`parent_revocation_suspension_v1`、`parent_resource_fencing_v1`、`execution_recovery_v1`）；
  2. 新增 `spec/contract/source_inputs/workspace_writer_r36/execution_bridge.py` 与 `spec/contract/source_inputs/workspace_writer_r36/test_execution_bridge.py`（严格只派生、零 SQLite 写入、零新增跨包依赖，覆盖 2 项 B04 候选：`workspace_work_v1`、`execution_completion_v1`）；
  3. 同步更新 C4 台账：`r36_c4_candidate_selection.csv`（10 项 B04 → `migrated_r36_core`）、`r36_c4_source_inputs_inventory.csv`（`execution_lifecycle_r36`: `2 prod / 2 test`；`workspace_writer_r36`: `16 prod / 18 test`）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `101 core / 0 partial / 0 pending`，全仓 B00–B20 零 `partial`）；
  4. 独立审查通过后，使用核准本地工具链 `tools/contract/.venv/bin/python` 刷新全 31 包同版本 C6 Conformance 与 C7 预检报告 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`。
- **Non-goals**：不引入未锁第三方依赖；不新增 SQLite 写入或循环导入；不声称正式 `ContractArtifactGate`、`KernelFreezeGate`、`ApplicationDependencyLockGate` 或生产批准已执行；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`cecd0f486bcca920702d859deb632f2be0251b71`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT614_B04_EXECUTION_CONTINUATION_AND_WORKSPACE_BRIDGE_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/execution_lifecycle_r36/continuation_bridge.py`
  - `spec/contract/source_inputs/execution_lifecycle_r36/test_continuation_bridge.py`
  - `spec/contract/source_inputs/workspace_writer_r36/execution_bridge.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_execution_bridge.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `execution_lifecycle_r36`、`workspace_writer_r36.test_execution_bridge`、`workspace_writer_r36.test_workspace_lease_store`、`shared_store_r36`、`contract_closure_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）；
  - 核准工具链 `tools/contract/.venv/bin/python` 全 31 包同版本 C6 Conformance 零失败零阻塞实跑。
- **停止条件**：出现非白名单改动、新增 SQLite 写入或循环导入、任一双版或全 31 包 C6 测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - 全量关联回归（`execution_lifecycle_r36`、`workspace_writer_r36.test_execution_bridge`、`workspace_writer_r36.test_workspace_lease_store`、`shared_store_r36`、`contract_closure_r36`）：CPython `3.9.6`（33/33 OK）与 `3.13.16`（33/33 OK）双绿；
  - 复审修复后重跑（`execution_lifecycle_r36.test_continuation_bridge`、`workspace_writer_r36.test_execution_bridge`、`shared_store_r36.test_c4_selection_integrity`）：CPython `3.9.6`（8/8 OK）与 `3.13.16`（8/8 OK）双绿，`git diff --check` 零告警；
  - 核准工具链 `tools/contract/.venv/bin/python`（CPython `3.13.16`，`max_workers=8`）全 **31 个 `r36_canonical` 包**同版本 C6 Conformance 与 C7 预检实跑（耗时 `358.66s`）：**31/31 `passed`（1,355/1,355 全绿）/ 0 `failed` / 0 `blocked`**，C7 显式阻断保持 3 项，已刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `7b8e77a0` 发现 `0 P1 / 4 P2 / 3 P3`（验真入口字段复验、终态/未决态父运行门控、过时文档半句与测试覆盖补强）；
  - 全部修复提交至精确候选 `f27c81ff` 后复审结论：**`P1 = 0, P2 = 0, P3 = 0`（0/0/0 通过）**。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片达成全仓 C4 `101 core / 0 partial / 0 pending` 并刷新全 31 包 C6 基线，但仍不构成正式 `ContractArtifactGate`、`KernelFreezeGate`、`ApplicationDependencyLockGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
