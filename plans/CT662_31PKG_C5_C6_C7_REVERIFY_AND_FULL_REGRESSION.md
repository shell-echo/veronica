# CT662 全 31 包同版本 C5/C6/C7 核准工具链零漂移复验与全 12 套集成 / 5 套核心双版全量回归封板

`accepted`（阶段 D/AP00/Modules→CT649–CT661 受治理模块完整交付后的全 31 包 C5/C6/C7 核准工具链零漂移复验与双版全量回归零 P3 封板，非正式 C7 `ContractArtifactGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或生产批准声明）。承接已合入 `main`（`28b32518`）的 [CT661](CT661_MODULE_AUDIT_CLI_AND_DOCKER_VERIFY.md)，使用仓库核准锁定工具链 `tools/contract/.venv/bin/python` 复跑全 31 包 `veronica verify-gate-preflight --max-workers 8` 核验 `manifest_digest` 零漂移，并执行 CPython `3.9.6` 与 `3.13.16` 全 12 套集成套件 + 5 套核心契约套件 + `verify-reproducible` 双版全量回归。

## 范围与权威

- **Scope**：
  1. 使用仓库核准锁定工具链 `tools/contract/.venv/bin/python` 复跑全 31 包 `veronica verify-gate-preflight --max-workers 8`，核验 **31/31 `passed`（0 失败 / 0 阻塞）** 且 `manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8` 与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 逐字节零漂移。
  2. 执行 CPython `3.9.6` 与 `3.13.16` 双版全量回归：5 套核心契约单测 + 全 12 套 `tests/integration/test_*.py` + `veronica verify-reproducible`（跨版本摘要逐字节一致）。
  3. 记录完整复验结果与零 P3 封板状态。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`src/`、`modules/`、`tests/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`28b325188e53199714538edd0100be078fbc79ec`（从 `main` 切出的分支 `codex/ct662-31pkg-c5-c6-c7-reverify-and-full-regression`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT662_31PKG_C5_C6_C7_REVERIFY_AND_FULL_REGRESSION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
- **验证**：
  - `tools/contract/.venv/bin/python -B -m veronica.cli verify-gate-preflight --max-workers 8`（31/31 `passed`，`manifest_digest` 零漂移）；
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 5 套核心单测 + 全部 12 套集成套件 + `veronica verify-reproducible`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、`manifest_digest` 漂移、任一包或双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **全 31 包同版本 C5/C6/C7 核准工具链预检**（`tools/contract/.venv/bin/python -B -m veronica.cli verify-gate-preflight --max-workers 8`）：**`4m48s` 退出码 `0`**，**31/31 `passed`（0 失败 / 0 阻塞）**，`manifest_digest = sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`（与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 逐字节零漂移）。
- **Python 3.9.6**：
  - 5 套核心契约单测：**19/19 OK**（`83.887s`）；
  - 全 12 套集成套件（`tests/integration/test_*.py`）：**49/49 OK**（`154.967s`）；
  - `veronica verify-reproducible` 通过（`file_count = 463`、`source_tree_digest = sha256:b7899ab8...`、`manifest_digest = sha256:af98401b...`、`evidence_bundle_digest = sha256:9f5b303f...`）；`git diff --check` 通过。
- **Python 3.13.16**：
  - 5 套核心契约单测：**19/19 OK**（`63.343s`）；
  - 全 12 套集成套件：**49/49 OK**（`172.773s`）；
  - `veronica verify-reproducible` 跨版本 `source_tree_digest` / `manifest_digest` / `evidence_bundle_digest` / `module_lifecycle_report_digest` / `observation_digest` 逐字节一致。
- **独立只读审查**（候选提交 `ecf6f21f0dc421fee8ef150d0910485450459833`，基线 `28b325188e53199714538edd0100be078fbc79ec`）：**`P1: 0, P2: 0, P3: 0`**（Approved，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片复验全 31 包同版本 C5/C6/C7 零漂移基线与双版全量回归，不构成正式 ContractArtifactGate、ApplicationDependencyLockGate、PlatformIntegrationGate、ModuleAdmissionGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
