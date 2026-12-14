# CT636 多租户 `SIGKILL` 崩溃恢复与单租户落盘篡改爆炸半径隔离实证（`verify-multitenant-fault-isolation`）及 CT635 P3 清零

`accepted`（阶段 AP00→多租户故障注入、爆炸半径隔离实证与低风险 P3 清零，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`e25fb0f7`）的 [CT635](CT635_MULTITENANT_HMAC_ROTATION_AND_P3_CLOSURE.md)，一次性关闭 CT635 全部 2 项 P3，并新增多租户 `SIGKILL` 硬杀恢复与单租户 SQLite 落盘篡改爆炸半径隔离验证器 `verify_multitenant_fault_isolation` 及 `veronica verify-multitenant-fault-isolation` CLI（同步修复冷启加载损坏 SQLite 误映射 HTTP `400` 而非 `500` 的状态码缺陷）。

## 范围与权威

- **Scope**：
  1. 关闭 CT635 全部 2 项 P3：
     - `src/veronica/tenant_runtime.py`：`verify_multitenant_secret_rotation` Phase 1 增加跨租户 `observation_digest` 互异断言（`len(set(digests_phase1.values())) == len(specs)`）；
     - `tests/integration/test_multitenant_runtime.py`：在调用 `verify-multitenant-rotation` 前向宿主环境变量注入 `VERONICA_INTERSERVICE_PREVIOUS_SECRET`（旧密钥 A，结束后 `finally` 恢复），回归验证 Phase 3 仍旧正常吊销旧密钥 A 返回 `401`。
  2. `src/veronica/tenant_runtime.py`：新增 `verify_multitenant_fault_isolation(data_dir, *, python_executable=None)`，通过真实 `veronica serve-multitenant --require-hmac` 子进程端到端实证三阶段故障隔离：
     - **Phase 1（正常签名写入）**：Tenant A 与 Tenant B 分别完成签名全流程（34 独立 SQLite 库、摘要互异）；
     - **Phase 2（`SIGKILL` 硬杀冷启恢复）**：对服务进程执行 `SIGKILL`（`-9`），原地重启后双租户摘要逐字节一致且跨租户 `403` 守卫保持有效；
     - **Phase 3（Tenant A 落盘 SQLite 篡改 fail-closed + Tenant B 零受影响）**：直接篡改 Tenant A 目录下的 `bp01_execution.sqlite` 并原地重启服务，验证 Tenant A 读取 fail-closed（HTTP `500`）而 Tenant B 仍返回 HTTP `200` 且摘要与 Phase 1 逐字节一致，证明物理分目录隔离将损坏严格限制在单租户爆炸半径内。
  3. `src/veronica/cli.py`：新增 `veronica verify-multitenant-fault-isolation` CLI 子命令（`--data-dir`/`--python`/`--output`）。
  4. `tests/integration/test_multitenant_runtime.py`：新增 `verify-multitenant-fault-isolation` CLI 与非空目录 fail-closed 集成测试（随双版 CI 自动运行）。
  5. `docs/DEPLOYMENT_PROTOTYPE.md`：补充 `veronica verify-multitenant-fault-isolation` 命令说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e25fb0f7d64afff18ab6e6111facb8fababea73a`（从 `main` 切出的分支 `codex/ct636-multitenant-fault-isolation-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT636_MULTITENANT_FAULT_ISOLATION_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets` — **9/9 OK**（`5.306s`）；
  - `mise` CPython `3.13.16`：同套件 — **9/9 OK**（`5.353s`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT636 Independent Reviewer`，审查 `e25fb0f7..6b7a16e5`）**：**PASS（`P1=0 / P2=0 / P3=2`）**；独立双版复跑均 **9/9 OK**。

## 偏差与剩余风险

- **偏差**：实测阶段发现 `ExecutionLifecycleStore` 检测到落盘篡改抛出 `ValueError('execution-record-content')` 时在 `MultiTenantHandler` 会误映射 HTTP `400`，已在 `MultiTenantPlatformRuntime._get_or_create_runtime` 既有工单冷启分支包裹为 `WorkOrderMetadataCorruptedError` 正确映射 HTTP `500`（保持在白名单 `src/veronica/tenant_runtime.py` 内）。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`src/veronica/tenant_runtime.py` `verify_multitenant_fault_isolation` 与单测补充显式断言 `sigkill_rc == -int(signal.SIGKILL)`（防止提前非 `SIGKILL` 退出仍报告恢复成功）。
  - **P3-2**：更新 `WorkOrderMetadataCorruptedError` docstring，明确其覆盖 `workorder_owner.json` 与既有工单冷启 SQLite 存储完整性错误。
- **剩余风险**：本切片实证多租户 `SIGKILL` 恢复与单租户落盘篡改爆炸半径隔离并关闭 CT635 全部 2 项 P3，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
