# CT639 移交证据包多租户容器实跑绑定（`--multitenant-container-report`）、三报告跨 OS 实跑链与 CT638 P3 清零

`accepted`（阶段 D/AP00→移交包三报告密码学绑定、CI 全链路升级与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`c05cc6b9`）的 [CT638](CT638_MULTITENANT_CONTAINER_STACK.md)，一次性关闭 CT638 全部 2 项 P3，将 `compose.multitenant.yaml` 静态契约与实时 `veronica verify-multitenant-container` 报告纳入 `veronica build-handoff-packet` 密码学防篡改绑定与 CI 全链路，并在本机 macOS + Docker `29.9.2` 实跑三报告全链路验真。

## 范围与权威

- **Scope**：
  1. 关闭 CT638 全部 2 项 P3：
     - `src/veronica/container_verifier.py`：`verify_multitenant_container` 对齐 `verify_container_stack`，增加前置 `docker compose version` 可用性检查并在 `docker compose up` 失败时抛出含 `stderr`/`stdout` 诊断的 `RuntimeError`；
     - `tests/integration/test_container_verifier.py`：`test_multitenant_container_contracts_cli_and_fail_closed` 对称断言全部 5 项负向成熟度标志及 `original_parents_open == 8600`、`r36_49_formal_status == 'not_executed'`。
  2. `src/veronica/handoff_packet.py`：
     - 在 `build_handoff_packet` 静态证据区纳入 `multitenant_container_contracts`（`validate_multitenant_container_contracts`）；
     - 新增可选参数 `multitenant_container_report` 与 `_validate_multitenant_container_report`（强校验格式、`live_multitenant_container` 模式、`verified`/`sigkill_cold_recovery_verified`/`read_only_rootfs_verified`、`auth_and_isolation_verified` 全 `True`、`type(...) is int` 校验 `tenants_verified == 2`/`work_orders_verified == 2`、防篡改复算 `multitenant_container_digest`、`contract_digests` 零漂移与成熟度负向标志），挂载至 `attached_runtime_evidence.multitenant_container`。
  3. `src/veronica/cli.py`：`veronica build-handoff-packet` 新增 `--multitenant-container-report`（与 `--verify-file` 互斥 fail-closed）。
  4. `tests/integration/test_handoff_packet.py`：补齐三报告（`--target-env-report` + `--container-stack-report` + `--multitenant-container-report`）CLI 绑定验真及篡改/契约漂移/非只读/互斥参数负向单测。
  5. `.github/workflows/veronica-ci.yml`：调整 `container-stack` 顺序，将 `verify-multitenant-container` 报告一并传入 `build-handoff-packet` → `--verify-file`。
  6. 在本机真实 macOS + Docker `29.9.2` 端到端实跑完整三报告链路（`verify-target-env` + `verify-container-stack` + `verify-multitenant-container` → `build-handoff-packet` → `--verify-file`）。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose.yaml`、`.dockerignore` 或 `compose.multitenant.yaml`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c05cc6b9e6ce2b77c8d4102428a77321f8d71edf`（从 `main` 切出的分支 `codex/ct639-handoff-mt-container-binding-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT639_HANDOFF_MT_CONTAINER_BINDING_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/container_verifier.py`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_container_verifier.py`
  - `tests/integration/test_handoff_packet.py`
  - `.github/workflows/veronica-ci.yml`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机真实 macOS + Docker `29.9.2` 实跑三报告全链路 `verify-target-env` + `verify-container-stack` + `verify-multitenant-container` → `build-handoff-packet` → `--verify-file`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机三报告链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_container_verifier`、`tests.integration.test_handoff_packet`、`tests.integration.test_first_loop_8_targets` — **10/10 OK**（`4.988s`）；
  - `mise` CPython `3.13.16`：同套件 — **10/10 OK**（`4.875s`）。
- **本机真实 macOS + Docker `29.9.2` 三报告完整实跑链路（`37s`）**：
  - `veronica verify-target-env` + `veronica verify-container-stack` + `veronica verify-multitenant-container` → `veronica build-handoff-packet`（三报告同时绑定）→ `veronica build-handoff-packet --verify-file` 全绿；
  - `cross_report_observation_digest_matched = True`、`multitenant_total_sqlite_stores = 68`、`multitenant_container.tenants_verified = 2`、`read_only_rootfs_verified = True`；
  - `handoff_packet_digest = sha256:7aedcbb12d5bfffdb8c7528816a66c7335e07905c70c2919c2df23960001b92e`（`verified: true`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`Dockerfile`、`compose.yaml`、`.dockerignore`、`compose.multitenant.yaml`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT639 Independent Reviewer`，审查 `c05cc6b9..2069b514`）**：**PASS（`P1=0 / P2=0 / P3=1`）**；独立双版复跑均 **10/10 OK**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`tests/integration/test_handoff_packet.py` 补齐 `--verify-file` 与 `--multitenant-container-report` 互斥 CLI 单测，并补充 `sigkill_cold_recovery_verified=False`/`auth_and_isolation_verified`/`maturity` 伪造及非整数 `2.0` 计数的细粒度负向单测。
- **剩余风险**：本切片将多租户容器实跑报告密码学绑定进移交包与 CI 全链路并关闭 CT638 全部 2 项 P3，不构成正式 Gate、部署资格或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
