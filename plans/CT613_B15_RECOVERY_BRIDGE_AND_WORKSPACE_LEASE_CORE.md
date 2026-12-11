# CT613 B15 `recovery_bridge_v1` 与 `workspace_allocation_v1`/`workspace_resource_scope_v1`/`workspace_use_v1`（4 项剩余 `partial` → `core`）

`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate/冻结声明）。承接 [CT612](CT612_B18_RESULT_OBSERVATION_AND_CUT_RESOLUTION_CORE.md)，补齐 B15 全部剩余 4 项 `partial`：在 `provider_convergence_r36/` 新增只派生、零写入的 BP01↔BP04 恢复桥接评估器 `recovery_bridge.py` 及双版测试；在 `workspace_writer_r36/` 新增基于 `shared_store_r36.sqlite_tx`（零裸写 `BEGIN`）的独立 SQLite 权威存储 `workspace_lease_store.py` 与双版测试，覆盖 Workspace 分配/持有者绑定、资源作用域声明校验与单次 Lease 使用/释放状态机，将 B15 全部 4 项 `partial` 推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`91 core / 10 partial / 0 pending / 7 reference_only / 2 excluded`**，B15 清零 `partial`，全仓仅余 B04 10 项）。

## 范围与权威

- **Scope**：
  1. 新增 `spec/contract/source_inputs/provider_convergence_r36/recovery_bridge.py` 与 `spec/contract/source_inputs/provider_convergence_r36/tests/test_recovery_bridge.py`（`recovery_bridge_v1` → `core`）：
     - 只派生、零 SQLite 写入的 `Bp01ExecutionBridgePremise`（`seal_bridge_premise` / `bridge_premise_digest`）、`evaluate_recovery_bridge` 与 `verify_recovery_bridge_transition`；
     - 强校验 `provider_convergence_record_valid`、跨 `lineage`/跨 `operation_ref`/`attempt_ref`/跨 `lease_fence_token` 拒绝、控制施加后永不恢复权限、`disagreement_unknown`/`pending` 阻断复用、单调 fence token 与终态不可逆；全部 dataclass 固化 `init=False` 负向成熟度标志。
  2. 新增 `spec/contract/source_inputs/workspace_writer_r36/workspace_lease_store.py` 与 `spec/contract/source_inputs/workspace_writer_r36/test_workspace_lease_store.py`（`workspace_allocation_v1`、`workspace_resource_scope_v1`、`workspace_use_v1` → `core`）：
     - `WorkspaceLeaseStore`（`Resource Lifecycle Authority` 独立 SQLite 存储，严格使用 `shared_store_r36.sqlite_tx.open_uri_transaction`，零裸写 `BEGIN`、零新增跨包依赖）：
       - `allocate_workspace_lease`：单活跃持有者约束、按 `(workspace, resource_key)` 单调递增 `generation`、唯一 `allocation_ref`/`lease_ref`/`fencing_token`、`request_id` 幂等与冲突拒收；
       - `verify_resource_scope_claim`：零 writer 作用域声明校验（全 lineage `Boundary`、活跃态、有效时间窗 `valid_from <= now < expires_at`、规范路径防 `..` 穿越与 `allowed_scope_prefixes` 前缀边界）；
       - `admit_single_lease_use`、`settle_lease_use`、`release_allocation` 与 `recover`：单次 Lease 使用唯一消费约束、未结算使用阻断释放（`lease-release-blocked-by-open-use`）、释放后高代次重新分配、冷启重开全量日志验真与落盘篡改检测，全部回执固化 `init=False` 负向成熟度标志。
  3. 同步更新 C4 台账：`r36_c4_candidate_selection.csv`（B15 4 项 → `migrated_r36_core`）、`r36_c4_source_inputs_inventory.csv`（`provider_convergence_r36`: `5 prod / 3 test`；`workspace_writer_r36`: `15 prod / 17 test`）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `91 core / 10 partial / 0 pending`，B15 零 `partial`）。
- **Non-goals**：不引入未锁第三方依赖；不跨 owner 合并写库；不新增循环导入或裸写 `BEGIN`；不声称正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准已执行；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`af762c6415970fdc82e6a9a3045d0e78b9665050`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT613_B15_RECOVERY_BRIDGE_AND_WORKSPACE_LEASE_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/provider_convergence_r36/recovery_bridge.py`
  - `spec/contract/source_inputs/provider_convergence_r36/tests/test_recovery_bridge.py`
  - `spec/contract/source_inputs/workspace_writer_r36/workspace_lease_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_workspace_lease_store.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `provider_convergence_r36`（`test_recovery_bridge` + `test_convergence_store`）、`workspace_writer_r36.test_workspace_lease_store`、`shared_store_r36`、`contract_closure_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、跨 owner 合并写库、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - 全量关联回归（`provider_convergence_r36`、`workspace_writer_r36.test_workspace_lease_store`、`shared_store_r36`、`contract_closure_r36`）：CPython `3.9.6`（26/26 OK）与 `3.13.16`（26/26 OK）双绿；
  - 复审修复后重跑（`provider_convergence_r36`、`workspace_writer_r36.test_workspace_lease_store`、`shared_store_r36.test_c4_selection_integrity`）：CPython `3.9.6`（11/11 OK）与 `3.13.16`（11/11 OK）双绿，`git diff --check` 零告警；
  - 核实 `recovery_bridge.py` 零 `sqlite3` 导入、`workspace_lease_store.py` 零裸写 `BEGIN` 且只读方法严格使用 `mode=ro` 事务。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `b306ae95` 发现 `0 P1 / 3 P2 / 2 P3`（P2-1：`_logical_ref_key` 逻辑槽位与唯一性判重防 `revision`/`digest` 绕过；P2-2：`pending_evidence=True` 无条件阻断复用；P2-3：`_validate_decision` 内部一致性与 `cancelling`/`cancelled` 控制联动；P3-1/P3-2：回放异常归一化与路径控制字符/代理项拦截）；
  - 全部修复提交至精确候选 `cf0fae13` 后复审结论：**`P1 = 0, P2 = 0, P3 = 0`（0/0/0 通过）**。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片推进本地规范实现至 `91 core / 10 partial / 0 pending`（B15 零 `partial`），不构成正式 `ContractArtifactGate`、`KernelFreezeGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
