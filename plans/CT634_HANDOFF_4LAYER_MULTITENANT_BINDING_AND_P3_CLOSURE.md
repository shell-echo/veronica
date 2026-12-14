# CT634 移交包四层多租户证据链绑定、实跑跨 OS 复验与 CT633 P3 清零

`accepted`（阶段 D/AP00→移交包四层多租户隔离证据绑定、跨 OS 实跑复验与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`e0181d97`）的 [CT633](CT633_HMAC_PRINCIPAL_BINDING_AND_TARGET_ENV_MT.md)，将 `target-env` 报告新增的第四层多租户隔离证据（`multitenant_isolation`：2 租户 × 2 工单、68 独立 SQLite 库与冷启恢复）纳入 `src/veronica/handoff_packet.py` 密码学验真与摘要绑定，在本机真实 macOS + Docker `29.9.2` 5 容器复跑完整四层跨 OS 移交证据链，并一次性关闭 CT633 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT633 全部 2 项 P3：
     - `src/veronica/target_env_runner.py`：顶部 docstring 同步更新为 4 层说明（纳入多租户 68 独立 SQLite 库隔离层）；
     - `tests/integration/test_multitenant_runtime.py`：补齐 `steps` 路由缺调用方头且携带非法布尔参数优先返回 `401` 而非 `400` 的回归单测。
  2. `src/veronica/handoff_packet.py`：`_validate_target_env_report` 校验并绑定 `multitenant_isolation`（要求 `verified is True`、`total_sqlite_stores == 68`、`cold_restart_recovery_verified is True`，将 `multitenant_total_sqlite_stores` 与 `multitenant_work_orders_verified` 纳入 `attached_runtime_evidence.target_env`）。
  3. 更新 `tests/integration/test_handoff_packet.py`（补齐 4 层 `target_env_report` 绑定与缺失/未通过 `multitenant_isolation` fail-closed 单测），并在本机真实 macOS + Docker `29.9.2` 5 容器实跑四层全链路 `verify-target-env` + `verify-container-stack` → `build-handoff-packet` → `--verify-file`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e0181d97d4dffd626a2303bd2474a6eee1757bc5`（从 `main` 切出的分支 `codex/ct634-handoff-4layer-multitenant-binding-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT634_HANDOFF_4LAYER_MULTITENANT_BINDING_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/target_env_runner.py`
  - `src/veronica/handoff_packet.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `tests/integration/test_handoff_packet.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机真实 macOS + Docker `29.9.2` 5 容器端到端实跑四层 `verify-target-env` + `verify-container-stack` → `build-handoff-packet` → `--verify-file`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实跑链失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_handoff_packet`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets` — **10/10 OK**（`6.089s`）；
  - `mise` CPython `3.13.16`：同套件 — **10/10 OK**（`5.276s`）。
- **本机真实 macOS + Docker `29.9.2` 5 容器四层跨 OS 移交证据链实跑（`36s`）**：
  - `veronica verify-target-env` + `veronica verify-container-stack` → `veronica build-handoff-packet` → `veronica build-handoff-packet --verify-file` 全链路退出码 `0`；
  - `cross_report_observation_digest_matched = True`；
  - `multitenant_work_orders_verified = 4`、`multitenant_total_sqlite_stores = 68`；
  - 跨 OS `observation_digest = sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4`；
  - `handoff_packet_digest = sha256:f9b698757ce1ef5a23b56eb0bfb74dc595f6c4a7dc40fe1d3d549006ceade2ce`（`verified: true`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT634 Independent Reviewer`，审查 `e0181d97..21282d5e`）**：**PASS（`P1=0 / P2=0 / P3=2`）**；独立复跑 10/10 OK。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`src/veronica/handoff_packet.py` `_validate_target_env_report` 中对 `total_sqlite_stores` 改用 `type(...) is int` 拒收 `68.0`（`float`），并对 `work_orders_verified` 显式校验 `type(...) is int and == 4`（防止缺失/非整数抛裸 `TypeError`/`ValueError` 而非 `handoff-target-env-report-multitenant-invalid`）。
  - **P3-2**：`tests/integration/test_handoff_packet.py` 补齐 `verified: False`、`total_sqlite_stores != 68`（含 `68.0`）、`cold_restart_recovery_verified: False`、`work_orders_verified` 非法值等子用例负向单测。
- **剩余风险**：本切片将四层多租户证据链绑定至移交包并完成跨 OS 实跑复验，清零 CT633 全部 2 项 P3，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
