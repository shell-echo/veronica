# CT661 受治理模块审计快照离线验真 CLI（`veronica verify-module-audit-snapshot`）与实机 Docker `/modules/audit` 验真

`accepted`（阶段 D/AP00/Modules→租户级受治理模块防篡改审计快照 CLI 工具化、实机只读 Docker 多租户容器 `SIGKILL` 前后 `/modules/audit` 验真及部署手册对齐，非正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`6ba7c6ce`）的 [CT660](CT660_TENANT_MODULE_AUDIT_SNAPSHOT.md)，新增 `veronica verify-module-audit-snapshot --file` 离线验真 CLI，在 `container_verifier.py` 接入 `SIGKILL` 前后 `/modules/audit` 防篡改验真与跨租户 `403` 隔离，同步 `docs/DEPLOYMENT_PROTOTYPE.md`，并实跑双版测试与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层全链复验。

## 范围与权威

- **Scope**：
  1. `src/veronica/cli.py`：导入 `verify_module_audit_snapshot`，新增子命令 `veronica verify-module-audit-snapshot --file <path>`（读取 JSON 并调用 `verify_module_audit_snapshot` 输出规范化验真 JSON，篡改或格式非法 fail-closed 报错）。
  2. `src/veronica/container_verifier.py`：导入 `verify_module_audit_snapshot`，在 `verify_multitenant_container` 步骤 `2c`（`SIGKILL` 前）与步骤 `3b`（`SIGKILL` 后）核验 `GET /v1/tenants/tenant-alpha/modules/audit`、`GET /v1/tenants/tenant-beta/modules/audit`（`verify_module_audit_snapshot` 验真通过、`SIGKILL` 前后 `bp02_store_sha256` 与 `module_audit_snapshot_digest` 逐字节一致）及跨租户 `403`。
  3. `docs/DEPLOYMENT_PROTOTYPE.md`：在多租户受治理模块端点清单补齐 `GET /v1/tenants/<tenant_id>/modules/audit` 与离线验真命令 `veronica verify-module-audit-snapshot --file`。
  4. `tests/integration/test_multitenant_runtime.py`：在 `test_multitenant_module_audit_snapshot_endpoint_and_offline_verify` 补齐 `veronica verify-module-audit-snapshot --file` 正向（退出码 `0`）与篡改文件 fail-closed 负测。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`6ba7c6ceed0f1bfbdd59e65ef2b1cb1e96ad71f2`（从 `main` 切出的分支 `codex/ct661-module-audit-cli-and-docker-verify`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT661_MODULE_AUDIT_CLI_AND_DOCKER_VERIFY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/cli.py`
  - `src/veronica/container_verifier.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`；
  - 本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链验真；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_multitenant_runtime` + `test_container_verifier` + `test_first_loop_8_targets` — **17/17 OK**（`6.466s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **17/17 OK**（`6.939s`）。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`46s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:112473e0b680203b18860714ab5df3fd311ef9a49392501748a0ec89ca1fec1a`。
- **独立只读审查**（候选提交 `ddb0d96520e40b111f2f34b78325d827f8639172`，基线 `6ba7c6ceed0f1bfbdd59e65ef2b1cb1e96ad71f2`）：**`P1: 0, P2: 0, P3: 0`**（Approved，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成租户级受治理模块审计快照离线验真 CLI 与实机 Docker `SIGKILL` 前后验真接入，不构成正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
