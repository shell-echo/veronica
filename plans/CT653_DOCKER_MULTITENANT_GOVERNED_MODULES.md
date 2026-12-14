# CT653 实机 Docker 多租户容器受治理模块隔离/吊销/`SIGKILL` 实证与 `run-full-handoff` 五层全链复验

`accepted`（阶段 D/AP00/Modules→容器镜像打包只读 `modules/`、实机 Docker 多租户容器接入受治理模块跨租户隔离/吊销/`SIGKILL` 恢复校验及一键跨 OS 五层三报告移交链复验，非正式 Module Admission Gate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`a25cdea5`）的 [CT652](CT652_TARGET_ENV_GOVERNED_MODULE_LAYER.md)，在 `Dockerfile` 中只读打包 `modules/` 至 `/app/modules`，在 `verify_multitenant_container` 中新增实机 Docker 容器内多租户受治理模块准入/调用/跨租户 `403` 隔离/吊销联动阻断与 `SIGKILL` 恢复校验，并本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层全链验真。

## 范围与权威

- **Scope**：
  1. `Dockerfile`：新增 `COPY modules /app/modules`（保持 `root:root` 只读所有权、`USER veronica` 非 root、`pip install` 零第三方依赖不变）。
  2. `src/veronica/container_verifier.py`：
     - 在 `validate_container_packaging_contracts` 校验 `COPY modules /app/modules` 存在于 `Dockerfile`；
     - 在 `verify_multitenant_container` 中新增步骤 `2c`（`SIGKILL` 前）与步骤 `3b`（`SIGKILL` 后）：
       - 在真实 `read_only: true` Docker 容器内为 `tenant-alpha` 准入 `echo_governed_module` 与 `audit_summary_module` 并调用验证 `200`；
       - 验证 `tenant-beta` 未准入调用返回 `403`（零跨租户状态泄漏），`tenant-beta` 跨租户访问 `tenant-alpha` 模块返回 `403`；
       - 为 `tenant-beta` 独立准入两模块并调用验证同摘要 `200`；
       - 吊销 `tenant-alpha` 的 `echo_governed_module`，验证 `tenant-alpha` 调用 `audit_summary_module` 立即 `400`（`formal-lifecycle-state-blocked`）而 `tenant-beta` 仍返回 `200`；
       - `SIGKILL` 硬杀重启容器后，验证 `tenant-alpha` 仍保持吊销阻断 `400`、`tenant-beta` 仍可调用返回同一 `response_digest`；并在步骤 `5b` 切主轮换至 `secret_b` 重建容器后，以 `secret_b` 调用 `tenant-beta` 的 `audit_summary_module` 并核验 `/metrics` `module_invocations_total == 1` 且零 PII 泄漏；
       - 在 `verify_multitenant_container` 报告新增 `'governed_modules_verified': True`。
  3. `tests/integration/test_container_verifier.py`：补齐 `COPY modules /app/modules` 静态契约校验断言。
  4. 本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链验真，以及 CPython `3.9.6` & `3.13.16` 双版测试。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`a25cdea572fe0ebeaf6b850d385e5791d35e836b`（从 `main` 切出的分支 `codex/ct653-docker-multitenant-governed-modules-and-handoff`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT653_DOCKER_MULTITENANT_GOVERNED_MODULES.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `Dockerfile`
  - `src/veronica/container_verifier.py`
  - `tests/integration/test_container_verifier.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`；
  - 本机 macOS + Docker 实跑 `veronica run-full-handoff`（五层 target-env + 5 容器全 `SIGKILL` + 多租户容器受治理模块/轮换/`/audit`/`/metrics` → 三报告绑定移交包回读验真）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_container_verifier tests.integration.test_handoff_packet tests.integration.test_first_loop_8_targets` — **11/11 OK**（`11.190s`），`git diff --check` 通过。
- **Python 3.13.16**：`PYTHONPATH=src:spec/contract/source_inputs mise exec python@3.13.16 -- python3 -B -m unittest tests.integration.test_container_verifier tests.integration.test_handoff_packet tests.integration.test_first_loop_8_targets` — **11/11 OK**（`11.244s`）。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`48s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:d5c347fba12b61f0ba9d920a9ea3bb6edd574f2f02969e70d476d6a71afba783`。
- **独立只读审查**（候选提交 `852099bebfa246be0ae248abe562d2cbc2d39257`，基线 `a25cdea572fe0ebeaf6b850d385e5791d35e836b`）：**`P1: 0, P2: 0, P3: 1`**（唯一 P3 为本计划第 16 行 `/metrics` 计数文案与步骤 `5b` 重建容器后 `== 1` 实测表述不一致，已在本次验收同步修正）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片实证本地/Docker 单机多租户容器内受治理模块隔离、吊销与 `SIGKILL` 恢复及一键五层三报告移交链，不构成正式 Module Admission Gate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
