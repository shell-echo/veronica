# CT657 实机 Docker 多租户容器 `GET /v1/tenants/<t>/modules` 状态核验、部署手册对齐与五层全链复验

`accepted`（阶段 D/AP00/Modules→实机只读 Docker 多租户容器验真器接入受治理模块只读状态列表端点核验与部署手册对齐，非正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`089f3355`）的 [CT656](CT656_MULTITENANT_MODULE_LIST_AND_CONCURRENCY.md)，在 `verify_multitenant_container` 中接入 `GET /v1/tenants/<t>/modules` 的吊销前后及 `SIGKILL` 恢复后状态一致性与跨租户 `403` 隔离校验，同步 `docs/DEPLOYMENT_PROTOTYPE.md`，并实跑双版测试与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层全链复验。

## 范围与权威

- **Scope**：
  1. `src/veronica/container_verifier.py`：在 `verify_multitenant_container` 步骤 `2c` 与 `3b` 接入 `GET /v1/tenants/tenant-alpha/modules`（`echo-governed-module: revoked`、`audit-summary-module: active`）、`GET /v1/tenants/tenant-beta/modules`（两模块均为 `active`）以及跨租户 `GET /v1/tenants/tenant-alpha/modules` 返回 `403` 校验（覆盖 `SIGKILL` 前后状态一致性）。
  2. `docs/DEPLOYMENT_PROTOTYPE.md`：在多租户受治理模块端点清单补齐只读 `GET /v1/tenants/<tenant_id>/modules`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`089f3355c3b7cbecdd5739dda0589c5ca7cd82e6`（从 `main` 切出的分支 `codex/ct657-docker-module-list-verify-and-docs`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT657_DOCKER_MODULE_LIST_VERIFY_AND_DOCS.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/container_verifier.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`；
  - 本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链验真；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_container_verifier` + `test_handoff_packet` + `test_first_loop_8_targets` — **11/11 OK**（`14.923s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **11/11 OK**（`18.327s`）。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`61s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:14dd6a5f465525a4239c7dc0813814a86779419709adeab8c3001cb8e09135a3`。
- **独立只读审查**（候选提交 `b2797d3152b6e80248b706744b571b9579f7a56b`，基线 `089f3355c3b7cbecdd5739dda0589c5ca7cd82e6`）：**`P1: 0, P2: 0, P3: 0`**（PASS，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片在实机只读 Docker 多租户容器验真器补齐 `GET /v1/tenants/<t>/modules` 状态与隔离核验并同步部署手册，不构成正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
