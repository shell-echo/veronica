# CT643 CT642 P3-1 清零、全 11 套集成 / C4–C6 核心双版全量回归与跨 OS 三报告实跑链复验

`in_progress`（阶段 AP00→低风险 P3 清零、双版全量回归与跨 OS 三报告移交链复验，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`6a54068b`）的 [CT642](CT642_AUDIT_SNAPSHOT_HARDENING_CLI_AND_CONTAINER.md)，关闭 CT642 唯一 1 项低风险 P3-1，并对全部 **11 套 `tests/integration/test_*.py`**、**5 套 C4/C5/C6 零依赖核心单测** 与本机真实 macOS + Docker `29.9.2` **三报告完整移交链**（含实时容器 `/audit` 验真）执行全量回归验收。

## 范围与权威

- **Scope**：
  1. 关闭 CT642 P3-1（`tests/integration/test_multitenant_runtime.py`）：
     - 补齐磁盘缺失 `.sqlite` 文件时 `GET /v1/tenants/<t>/workorders/<w>/audit` 返回 HTTP `500`（`workorder-store-set-invalid`）的负向单测；
     - 补齐篡改快照文件通过 `cli_main(['verify-audit-snapshot', '--file', ...])` 触发 fail-closed（`audit-snapshot-digest-tampered`）的 CLI 负向单测。
  2. 执行 CPython `3.9.6` 与 `3.13.16` 双版全量回归（5 套 C4/C5/C6 核心 + 全部 11 套 `tests/integration/test_*.py`）。
  3. 本机真实 macOS + Docker `29.9.2` 端到端实跑三报告移交链（`verify-target-env` + `verify-container-stack` + `verify-multitenant-container`（含 `/audit`）→ `build-handoff-packet` → `--verify-file`）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`src/veronica/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`6a54068bb0cd5028bcc9bd24b89d39047d9e8a46`（从 `main` 切出的分支 `codex/ct643-p3-closure-full-regression-and-live-chain`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT643_P3_CLOSURE_FULL_REGRESSION_AND_LIVE_CHAIN.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本全量实跑 5 套 C4/C5/C6 核心单测与全部 11 套 `tests/integration/test_*.py`；
  - 本机真实 macOS + Docker `29.9.2` 实跑三报告完整移交链；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、任一双版回归或实机三报告链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片关闭 CT642 P3-1 并完成双版全量回归与跨 OS 三报告实跑链复验，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
