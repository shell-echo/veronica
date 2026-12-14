# CT635 多租户强制 HMAC 双密钥零停机滚动轮换实证（`verify-multitenant-rotation`）与 CT634 P3 全量清零

`accepted`（阶段 AP00→多租户零停机密钥轮换安全实证与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`1afc8d1b`）的 [CT634](CT634_HANDOFF_4LAYER_MULTITENANT_BINDING_AND_P3_CLOSURE.md)，一次性关闭 CT634 全部 2 项 P3，并为多租户运行时新增真实子进程三阶段零停机 HMAC 双密钥滚动轮换与主体头防篡改实证验证器 `verify_multitenant_secret_rotation` 及 `veronica verify-multitenant-rotation` CLI。

## 范围与权威

- **Scope**：
  1. 关闭 CT634 全部 2 项 P3：
     - `src/veronica/handoff_packet.py`：`_validate_target_env_report` 中对 `multitenant_isolation.total_sqlite_stores` 与 `multitenant_isolation.work_orders_verified` 改用严格 `type(...) is int` 校验（分别要求 `== 68` 与 `== 4`，拒收 `float`/`bool`/`None`/非整数并统一抛出 `ValueError('handoff-target-env-report-multitenant-invalid')`）；
     - `tests/integration/test_handoff_packet.py`：补齐 `verified: False`、`total_sqlite_stores: 68.0`/`67`、`cold_restart_recovery_verified: False`、`work_orders_verified: 0`/`None`/`True`/`4.0` 等细粒度负向单测。
  2. `src/veronica/tenant_runtime.py`：新增 `verify_multitenant_secret_rotation(data_dir, *, python_executable=None)`，通过真实 `veronica serve-multitenant --require-hmac` 子进程实证完整三阶段双密钥滚动轮换：
     - **Phase 1（单主密钥 A）**：双租户签名执行工单（34 独立 SQLite 库），验证未签名 `401`、伪造 `X-Veronica-Principal-Id` `401`、跨租户 `403`；
     - **Phase 2（双密钥重叠：主 B + 前置 A）**：旧密钥 A 与新密钥 B 签名读均返回 `200` 且摘要一致，重放 A 签名请求 `401`，B 下伪造主体头 `401`；
     - **Phase 3（切换单主密钥 B，吊销 A）**：新密钥 B 签名读返回 `200` 且与 Phase 1 摘要逐字节一致，旧密钥 A 立即吊销 `401`；三阶段 `SIGTERM` 退出码均为 `0`。
  3. `src/veronica/cli.py`：新增 `veronica verify-multitenant-rotation` CLI 子命令（`--data-dir`/`--python`/`--output`）。
  4. `tests/integration/test_multitenant_runtime.py`：新增 `verify_multitenant_secret_rotation`（含 CLI 路径与非空目录 fail-closed）双版集成测试（自动随既有双版 CI 运行）。
  5. `docs/DEPLOYMENT_PROTOTYPE.md`：补充 `veronica verify-multitenant-rotation` 命令说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`1afc8d1b65afd01a916c0f88cb3cffe9febf17c2`（从 `main` 切出的分支 `codex/ct635-multitenant-hmac-rotation-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT635_MULTITENANT_HMAC_ROTATION_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_handoff_packet.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_handoff_packet`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets` — **11/11 OK**（`7.666s`）；
  - `mise` CPython `3.13.16`：同套件 — **11/11 OK**（`7.833s`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT635 Independent Reviewer`，审查 `1afc8d1b..64aa8b52`）**：**PASS（`P1=0 / P2=0 / P3=2`）**；独立双版复跑均 **11/11 OK**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`src/veronica/tenant_runtime.py` `verify_multitenant_secret_rotation` Phase 1 补充跨租户 `observation_digest` 互异断言（`len(set(digests_phase1.values())) == len(specs)`）。
  - **P3-2**：`tests/integration/test_multitenant_runtime.py` 补充宿主环境变量注入 `VERONICA_INTERSERVICE_PREVIOUS_SECRET` 时 Phase 3 仍旧正常吊销旧密钥 A 返回 `401` 的防泄漏回归单测。
- **剩余风险**：本切片实证多租户强制 HMAC 双密钥零停机滚动轮换并关闭 CT634 全部 2 项 P3，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
