# CT610 B19 `witness_scenario_r36` 独立 `WitnessExecutionStore`（`witness_applicability_v1`/`witness_execution_v1` → `core`）与 CT609 P3 关闭

`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate 声明）。承接 [CT609](CT609_B16_PUBLICATION_STORE_CORE.md)，关闭 CT609 遗留的 1 项 P3 负向单测缺口，并在 `spec/contract/source_inputs/witness_scenario_r36/` 新增零循环依赖（仅依赖标准库、`shared_store_r36` 与 `evidence_trust_r36`）、零裸写 `BEGIN` 的 `BP05 Witness Execution Authority` 独立 SQLite 权威存储 `execution_store.py` 及双版测试 `tests/test_execution_store.py`，实现精确不可变 Scenario 适用性三值评估与受保护分支执行终态收敛，将 B19 全部 2 项 `partial`（`witness_applicability_v1`、`witness_execution_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`78 core / 23 partial / 0 pending / 7 reference_only / 2 excluded`**，B19 清零 `partial`）。

## 范围与权威

- **Scope**：
  1. 关闭 CT609 P3-1：在 `spec/contract/source_inputs/operability_reliability_r36/test_publication_store.py` 补齐 `acknowledged` 终态再次 `record_delivery_ack` 被拒、路由/字段错配与 `completion_fact_ref` 非法 owner 的直接断言；
  2. 新增 `spec/contract/source_inputs/witness_scenario_r36/execution_store.py`（仅依赖标准库 + `shared_store_r36` + `evidence_trust_r36`，零循环依赖、零裸写 `BEGIN`、零跨 owner 联合写入）：
     - `WitnessExecutionStore`（`BP05 Witness Execution Authority` 独立 SQLite 权威库）：支持 `record_applicability`（三值 `applicable`/`not_applicable`/`unresolved`、拒绝 `latest`/`head`/`*` 别名、校验有效窗）、`open_execution`（仅活跃 `applicable` 且无阶段环允许进入 `running`，过期/`not_applicable`/`unresolved` 全部 fail-closed）、`settle_execution`（`running -> passed | failed | inconclusive` 不可逆终态）、`read_current`、`recover`；
     - 全入口强制 `lineage_ref == self._lineage.principal`，真实 `verify_current` 帧验签，4 项 `init=False` 不可覆写负向标志（`formal_gate_passed=False`、`kernel_frozen=False`、`scenario_mutated=False`、`production_approved=False`）；
  3. 新增 `spec/contract/source_inputs/witness_scenario_r36/tests/test_execution_store.py`：覆盖适用性三值与过期阻断、无别名守卫、执行与终态不可逆、冲突/时间回退/篡改帧/跨 `lineage_ref`/`init=False` 不可覆写、冷启重开、并发竞争与落盘篡改检测；
  4. 同步更新 C4 台账：`r36_c4_candidate_selection.csv`、`r36_c4_source_inputs_inventory.csv`（`witness_scenario_r36`: `9 prod / 8 test`，依赖 `evidence_trust_r36;shared_store_r36`）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `78 core / 23 partial / 0 pending`，B19 零 `partial`）。
- **Non-goals**：不引入未锁第三方依赖；不反向导入 `contract_subject_r36`（零循环依赖）；不声明正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`754185e0267f61ee5c716c6965555d295e81f513`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT610_B19_WITNESS_EXECUTION_STORE_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/operability_reliability_r36/test_publication_store.py`
  - `spec/contract/source_inputs/witness_scenario_r36/execution_store.py`
  - `spec/contract/source_inputs/witness_scenario_r36/tests/test_execution_store.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `witness_scenario_r36/tests/test_execution_store.py`、`operability_reliability_r36.test_publication_store`、`shared_store_r36.test_c4_selection_integrity`、`contract_closure_r36`；
  - `tools/contract/.venv/bin/python` 实跑 `witness_scenario_r36` 全量测试（140 + 新增用例全绿）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、循环依赖、裸写 SQLite `BEGIN`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - `witness_scenario_r36/tests/test_execution_store.py`：CPython `3.9.6`（2/2 OK）与 `3.13.16`（2/2 OK）双绿；
  - 核准工具链 `tools/contract/.venv` 下 `witness_scenario_r36` 全量测试：**142/142 OK**；
  - `operability_reliability_r36.test_publication_store`（含 CT609 P3 闭环断言）：双版 2/2 OK；
  - `shared_store_r36` + `contract_closure_r36`：双版 **19/19 OK**（验证 C4 110 候选与 40 目录完整性、零循环依赖、零裸写 `BEGIN` 与无 Git 闭包）。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `4e10977d`）：一次过审 **`P1 = 0, P2 = 0, P3 = 1`**（独立双版全绿 + 142/142 全绿，复算总账 `78 core / 23 partial / 0 pending` 精确一致）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：后续切片可在 `test_execution_store.py` 补齐 `witness-request-conflict`、`witness-time-regression` 与 `witness-scenario-mismatch` 三条直接负向断言，并在 `execution_store.py` `_commit` 中增加 `_tick(now)` 防御校验；
  2. 本切片推进本地规范实现至 `78 core / 23 partial / 0 pending`（B19 零 `partial`），不构成正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
