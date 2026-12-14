# CT640 CT639 P3-1 清零与全 31 包同版本 C5/C6/C7 零漂移核准工具链复验

`in_progress`（阶段 D/AP00→低风险 P3 清零与全 31 包同版本 C5/C6/C7 核准工具链零漂移复验，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`54945ec2`）的 [CT639](CT639_HANDOFF_MT_CONTAINER_BINDING_AND_P3_CLOSURE.md)，一次性关闭 CT639 唯一 1 项 P3-1，并使用仓库核准锁定工具链 `tools/contract/.venv/bin/python` 复跑全部 **31 个 `r36_canonical` 包** `veronica verify-gate-preflight --max-workers 8`，确认零漂移同版本全绿基线（31/31 `passed`、1,355/1,355 全绿、`manifest_digest` 与基线逐字节一致）。

## 范围与权威

- **Scope**：
  1. 关闭 CT639 P3-1（`tests/integration/test_handoff_packet.py`）：
     - 增加 `--verify-file` 与 `--multitenant-container-report` 互斥 CLI 负向单测（断言非零退出码及 `verify-file-cannot-combine-with-build-options`）；
     - 增加 `_validate_multitenant_container_report` 细粒度负向 `subTest`：`sigkill_cold_recovery_verified=False`、`auth_and_isolation_verified.forged_principal_rejected_401=False`、`maturity.original_parents_open=0`、以及非整数 `tenants_verified`（`2.0`/`True`）与 `work_orders_verified`（`2.0`/`True`）。
  2. 使用核准锁定工具链 `tools/contract/.venv/bin/python` 实跑全 31 包 `veronica verify-gate-preflight --max-workers 8`，复核 `manifest_digest` 与 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md` 零漂移。
  3. CPython `3.9.6` 与 `3.13.16` 双版实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 或生产源码；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`54945ec225d0392877e90ab7560a7a1df1e301bd`（从 `main` 切出的分支 `codex/ct640-p3-closure-and-c6-c7-zero-drift-reverify`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT640_P3_CLOSURE_AND_C6_C7_REVERIFY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `tests/integration/test_handoff_packet.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`；
  - 核准锁定工具链 `tools/contract/.venv/bin/python` 全 31 包实跑 `veronica verify-gate-preflight --max-workers 8`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、任一双版测试或全 31 包 C6/C7 预检失败/漂移、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片关闭 CT639 P3-1 并复验全 31 包同版本 C5/C6/C7 零漂移全绿基线，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
