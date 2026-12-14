# CT654 无 `.git` 部署包与可复现运行集纳入 `modules/` 及原型部署手册五层对齐

`accepted`（阶段 AP00/Modules→无 `.git` 部署包与可复现校验纳入 `modules/` 防篡改覆盖及原型运维手册五层对齐，非正式 Module Admission Gate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`1d2d3d31`）的 [CT653](CT653_DOCKER_MULTITENANT_GOVERNED_MODULES.md)，将 `modules` 纳入 `reproducible_check._REQUIRED_RELATIVE_DIRS`（自动覆盖无 `.git` 可复现验证与 `deployment_bundle.py` 全树防篡改打包），补齐 `test_deployment_bundle.py` 与 `test_reproducible_no_git.py` 断言，并同步 `docs/DEPLOYMENT_PROTOTYPE.md` 至最新五层验证与受治理模块 HTTP 运维能力。

## 范围与权威

- **Scope**：
  1. `src/veronica/reproducible_check.py`：在 `_REQUIRED_RELATIVE_DIRS` 新增 `'modules'`，使无 `.git` 隔离可复现验证与无 `.git` 部署包自动完整拷贝并对 `modules/` 执行全树 SHA-256 防篡改验真。
  2. `tests/integration/test_deployment_bundle.py` 与 `tests/integration/test_reproducible_no_git.py`：断言无 `.git` 部署包内包含 `modules/echo_governed_module/manifest.json` 与 `modules/audit_summary_module/manifest.json`，篡改打包后的 `modules/echo_governed_module/module.py` 触发 `deploy-bundle-tree-tampered` fail-closed 拦截，并同步 `test_reproducible_no_git.py` 合成仓库夹具包含 `modules/`。
  3. `docs/DEPLOYMENT_PROTOTYPE.md`：同步无 `.git` 部署包包含 `modules/`、新增受治理模块生命周期 CLI（`veronica verify-module-lifecycle`）与多租户受治理模块 HTTP 端点（`POST /v1/tenants/<t>/modules/<m>/{admit,invoke,revoke}`）运维说明、更新 `verify-target-env` 与 `run-full-handoff` 为五层说明及 `verify-multitenant-container` 受治理模块校验说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`1d2d3d31a65792cc44f1afb767ed0d6c467423b8`（从 `main` 切出的分支 `codex/ct654-deploy-bundle-modules-and-prototype-manual`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT654_DEPLOY_BUNDLE_MODULES_AND_DOCS.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/reproducible_check.py`
  - `tests/integration/test_deployment_bundle.py`
  - `tests/integration/test_reproducible_no_git.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_deployment_bundle`、`tests.integration.test_reproducible_no_git`、`tests.integration.test_first_loop_8_targets` 与 `veronica verify-reproducible`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_deployment_bundle` + `test_reproducible_no_git` + `test_first_loop_8_targets` — **10/10 OK**（`4.342s`）；`veronica verify-reproducible` 通过（`file_count = 463`、`source_tree_digest = sha256:acdc0b9b...`、`manifest_digest = sha256:baeaf91a...`）；`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **10/10 OK**（`4.362s`）；`veronica verify-reproducible` 跨版本 `source_tree_digest` / `evidence_bundle_digest` / `manifest_digest` 逐字节一致。
- **独立只读审查**（候选提交 `6fa6aa0aef40a538bfaa4fa5c9f9a843c43d7c56`，基线 `1d2d3d31a65792cc44f1afb767ed0d6c467423b8`）：**`P1: 0, P2: 0, P3: 1`**（APPROVE；可选 P3-1 为在 `docs/DEPLOYMENT_PROTOTYPE.md:3` 顶部免责声明补充 `ModuleAdmissionGate` 名称，记入后继切片 CT655 关闭）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完善无 `.git` 部署包/可复现校验的 `modules/` 覆盖与原型部署手册对齐，不构成正式 Module Admission Gate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
