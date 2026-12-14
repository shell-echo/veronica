# CT642 工单审计快照原子锁与精确 17 库校验硬化、`veronica verify-audit-snapshot` CLI 与实时容器 `/audit` 验真

`in_progress`（阶段 AP00→工单审计快照并发一致性硬化、离线验真 CLI 与实机容器端到端接入，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`96b1934f`）的 [CT641](CT641_WORKORDER_AUDIT_SNAPSHOT_ENDPOINT.md)，一次性关闭 CT641 全部 2 项 P3，新增离线验真 CLI `veronica verify-audit-snapshot --file <path>`，并将 `/audit` 快照验真接入实时 Docker 容器验证器 `verify_multitenant_container`。

## 范围与权威

- **Scope**：
  1. 关闭 CT641 全部 2 项 P3（`src/veronica/tenant_runtime.py`、`tests/integration/test_multitenant_runtime.py`）：
     - `get_audit_snapshot` 将 `meta` 复核、`derive_work_order_observation()` 与 17 库哈希统一包裹在 `with rt._lock:`（`threading.RLock`）内防止并发写时间点偏斜，同时强校验 `meta['principal_id'] == rt.principal_identity` 与 `set(store_digests.keys()) == set(FirstLoopPlatformRuntime.STORE_FILES)`；
     - `verify_audit_snapshot` 强校验 `set(stores.keys()) == set(FirstLoopPlatformRuntime.STORE_FILES)`、`type(maturity.get('original_parents_open')) is int and == 8600`，并复算 `owner_digest` 与 `veronica-workorder-owner-v1` 归属摘要一致；
     - 在 `tests/integration/test_multitenant_runtime.py` 补齐 `.sqlite` 符号链接/缺失返回 HTTP `500`、以及 `verify_audit_snapshot` 拒收 `8600.0`、伪造库名与伪造 `owner_digest` 的回归单测。
  2. `src/veronica/cli.py`：新增 `veronica verify-audit-snapshot --file <path>` 离线验真 CLI 子命令并在 `tests/integration/test_multitenant_runtime.py` 覆测。
  3. `src/veronica/container_verifier.py`：在 `verify_multitenant_container` 实机容器验真中增加 `SIGKILL` 前后调用 `/audit` 并经 `verify_audit_snapshot` 验真及跨租户 `/audit` 返回 `403` 校验（保持报告向后兼容现有 `handoff_packet.py` 校验字段），并在本机 Docker `29.9.2` 实跑验证。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose.yaml`、`.dockerignore`、`compose.multitenant.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`96b1934f4473ec7e123b53d841868d5123aa9bf2`（从 `main` 切出的分支 `codex/ct642-audit-snapshot-hardening-cli-and-container`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT642_AUDIT_SNAPSHOT_HARDENING_CLI_AND_CONTAINER.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/cli.py`
  - `src/veronica/container_verifier.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`；
  - 本机真实 Docker `29.9.2` 实跑 `veronica verify-multitenant-container`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成工单审计快照原子锁与精确 17 库校验硬化、交付离线验真 CLI 并接入实时容器验真，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
