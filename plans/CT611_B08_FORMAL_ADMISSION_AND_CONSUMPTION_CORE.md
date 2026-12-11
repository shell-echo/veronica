# CT611 B08 `module_lifecycle_r36` 独立 `FormalAdmissionStore` 与三消费校验器（4 项 `formal_*` → `core`）及 CT610 P3 关闭

`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。承接 [CT610](CT610_B19_WITNESS_EXECUTION_STORE_CORE.md)，关闭 CT610 遗留的 P3-1（`execution_store.py` `_tick(now)` 防御校验与 `test_execution_store.py` 3 条负向断言），并在 `spec/contract/source_inputs/module_lifecycle_r36/` 新增 `BP02 Formal Admission Authority` 独立 SQLite 权威存储 `formal_admission_store.py` 与双版测试 `test_formal_admission.py`，实现正式准入/生命周期单调状态机与三项零 writer 消费校验器（准入消费、生命周期消费、激活集闭合与无环消费），将 B08 全部 4 项 `partial`（`formal_admission_v1`、`formal_admission_consumption_v1`、`formal_lifecycle_consumption_v1`、`formal_activation_set_consumption_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`82 core / 19 partial / 0 pending / 7 reference_only / 2 excluded`**，B08 清零 `partial`）。

## 范围与权威

- **Scope**：
  1. 关闭 CT610 P3-1：
     - `spec/contract/source_inputs/witness_scenario_r36/execution_store.py`：`_commit` 增加 `_require(_tick(now), 'witness-authorization')`；
     - `spec/contract/source_inputs/witness_scenario_r36/tests/test_execution_store.py`：补齐 `witness-request-conflict`、`witness-time-regression`、`witness-scenario-mismatch` 与非 `int` `now` 负向断言；
  2. 新增 `spec/contract/source_inputs/module_lifecycle_r36/formal_admission_store.py`（零裸写 `BEGIN`，复用 `open_b13_tx`/`init_b13_tables`/`load_b13_rows`，零跨 owner 联合写入）：
     - `FormalAdmissionStore`（`BP02 Formal Admission Authority` 独立 SQLite 权威库）：支持 `issue_formal_admission`（三值 `admitted`/`rejected`/`unresolved`、绑定 `kernel_freeze_ref` 与 `gate_decision_ref`、拒自依赖与重复依赖）、`transition_formal_lifecycle`（`admitted -> active -> deprecated -> revoked` 单调不可逆）、`read_current`、`recover`；全入口强校验 `lineage_ref == self._lineage.principal` 与 `_tick(now)`，回放路径执行 `_frame_consistency_problem`，4 项负向成熟度标志全部 `init=False`；
     - 零 writer 消费校验器：`verify_formal_admission_consumption`、`verify_formal_lifecycle_consumption`、`verify_formal_activation_set_consumption`（校验集合非空、无重复模块、单一 `kernel_freeze_ref` 一致、依赖图闭合且无有向环 `formal-activation-set-cycle`）；
  3. 新增 `spec/contract/source_inputs/module_lifecycle_r36/test_formal_admission.py`：覆盖全路径正负例、三消费校验器（含环检测与跨冻结混用）、冲突/时间回退/篡改帧/跨 `lineage_ref`/`init=False`、冷启重开、并发竞争与落盘篡改检测；
  4. 同步更新 C4 台账：`r36_c4_candidate_selection.csv`、`r36_c4_source_inputs_inventory.csv`（`module_lifecycle_r36`: `2 prod / 2 test`）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `82 core / 19 partial / 0 pending`，B08 零 `partial`）。
- **Non-goals**：不引入未锁第三方依赖；不声称正式 `KernelFreezeGate`、正式模块激活或生产批准已执行；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`713946df76c7aa29390a81fe9482d2b514324389`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT611_B08_FORMAL_ADMISSION_AND_CONSUMPTION_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/witness_scenario_r36/execution_store.py`
  - `spec/contract/source_inputs/witness_scenario_r36/tests/test_execution_store.py`
  - `spec/contract/source_inputs/module_lifecycle_r36/formal_admission_store.py`
  - `spec/contract/source_inputs/module_lifecycle_r36/test_formal_admission.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `module_lifecycle_r36`（`test_formal_admission` + `test_module_lifecycle`）、`witness_scenario_r36/tests/test_execution_store.py`、`shared_store_r36.test_c4_selection_integrity`、`contract_closure_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、跨 owner 合并写库、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - `module_lifecycle_r36`（`test_formal_admission` + `test_module_lifecycle`）：CPython `3.9.6`（4/4 OK）与 `3.13.16`（4/4 OK）双绿；
  - `witness_scenario_r36/tests/test_execution_store.py`（含 CT610 P3 闭环断言）：双版 2/2 OK；
  - `shared_store_r36` + `contract_closure_r36`：双版 **19/19 OK**（验证 C4 110 候选与 40 目录完整性、零裸写 `BEGIN`、跨包依赖隔离与无 Git 闭包）。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `ec966a19` 发现 `0 P1 / 1 P2 / 2 P3`（`outcome <-> state` 耦合校验、`required_states` 元素校验与负向断言补齐）；
  - 全部修复提交至精确候选 `7b41b9a8` 后复审结论：**`P1 = 0, P2 = 0, P3 = 0`（0/0/0 通过）**。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片推进本地规范实现至 `82 core / 19 partial / 0 pending`（B08 零 `partial`），不构成正式 `ContractArtifactGate`、`KernelFreezeGate`、正式模块激活或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
