# CT628 5 进程拓扑 16 并发签名爆发压测、`veronica verify-secret-rotation` CLI 与 CT627 P3 清零

`accepted`（阶段 AP00→多进程拓扑高并发可靠性实证、零停机轮换 CLI 与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`1afa4c4c`）的 [CT627](CT627_LIVE_SECRET_ROTATION_AND_5_CONTAINER_SIGKILL.md)，在 5 进程物理分库拓扑上实证 **16 线程 `Barrier` 并发签名 HTTP 爆发**（零 `500`、零 `ConnectionResetError`、nonce 锁安全、16 路收敛同一 `observation_digest` 且 5 进程 `SIGTERM` 退出码 `0`），将 4 阶段零停机密钥轮换暴露为 `veronica verify-secret-rotation` CLI，并一次性关闭 CT627 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT627 全部 2 项 P3：
     - `src/veronica/container_verifier.py`：`verify_container_stack` 复制宿主 `os.environ` 后显式 `env.pop('VERONICA_INTERSERVICE_PREVIOUS_SECRET', None)` 防止宿主残留环境变量泄漏进 5 容器验真，并同步顶部 docstring 为全 5 容器（含 `gateway`）`SIGKILL` 恢复；
     - `docs/DEPLOYMENT_PROTOTYPE.md`：同步 5 容器注释为全 5/5 容器 `SIGKILL` 恢复，并补充 `veronica verify-secret-rotation` CLI 说明。
  2. 新增 `veronica verify-secret-rotation` CLI（`src/veronica/cli.py`）：暴露 `--data-dir`、`--python`、`--output` 串联 `verify_live_secret_rotation_multiprocess`。
  3. 5 进程拓扑 16 线程并发签名爆发压测：
     - `src/veronica/multi_process_topology.py`：新增 `verify_multiprocess_concurrent_burst(data_dir, *, concurrency=16, python_executable=None)`（启动 5 进程 → 16 线程 `threading.Barrier` 并发发送独立 nonce 签名的 `POST /v1/topology/run` → 断言 16/16 返回 HTTP `200`、零连接错误、16 个 `observation_digest` 逐字节一致、17 库分目录隔离与 5 进程 `SIGTERM` 退出码 `0`）；
     - `tests/integration/test_multiprocess_topology.py`：以 `veronica verify-secret-rotation` CLI 覆盖 4 阶段轮换，并新增 `test_five_process_16_thread_signed_http_burst` 端到端并发压测。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`1afa4c4c9870e705a055a730c1b939e4535da744`（从 `main` 切出的分支 `codex/ct628-multiprocess-16thread-burst-and-rotation-cli`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT628_MULTIPROCESS_16THREAD_BURST_AND_ROTATION_CLI.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/container_verifier.py`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multiprocess_topology` + `tests.integration.test_container_verifier` + `tests.integration.test_first_loop_8_targets` **10/10 OK**（含 5 进程 16 线程 `Barrier` 并发签名爆发 16/16 HTTP `200` 与 `veronica verify-secret-rotation` CLI 端到端实测），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **10/10 OK**。
- **独立只读审查**（精确候选提交 `7fbb7a993d7045c386117a5c5337f4df49c094e5`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、独立复跑 10/10 全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片实证 5 进程拓扑 16 并发签名爆发、暴露 `verify-secret-rotation` CLI 并清零 CT627 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`test_multiprocess_topology.py` 清理未使用导入 `verify_live_secret_rotation_multiprocess` 并补 `invalid-burst-concurrency`/非空 `data_dir` 负例断言）；P3-2（`docs/DEPLOYMENT_PROTOTYPE.md` 行内 `verify-secret-rotation` 示例补全 `PYTHONPATH=src:spec/contract/source_inputs` 前缀）。
