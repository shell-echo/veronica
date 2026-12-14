# CT629 5 进程按 Owner 分库落盘篡改 Fail-Closed 实证、`veronica verify-burst` CLI 与 CT628 P3 清零

`accepted`（阶段 AP00→多进程持久化完整性防篡改实证、并发压测 CLI 与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`e25f540c`）的 [CT628](CT628_MULTIPROCESS_16THREAD_BURST_AND_ROTATION_CLI.md)，在 5 进程物理分库拓扑上新增落盘篡改启动期 fail-closed 实证（停止 `bp01` 并直接篡改 `bp01/bp01_execution.sqlite` 落盘记录后独立重启 `bp01`，实证 `bp01` 在冷启重放校验即以非零退出码与 `execution-record-content` 拒绝启动、其余 4 角色保持存活、`gateway` 路由返回非 `200`），新增 `veronica verify-burst` CLI 暴露 16 并发爆发压测入口，并一次性关闭 CT628 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT628 全部 2 项 P3：
     - `tests/integration/test_multiprocess_topology.py`：清理未使用的 `verify_live_secret_rotation_multiprocess` 导入，并补齐 `verify_multiprocess_concurrent_burst` 的 `invalid-burst-concurrency`（`1`/`True`/`65`）与非空 `data_dir` fail-closed 负向断言；
     - `docs/DEPLOYMENT_PROTOTYPE.md`：为行内 `verify-secret-rotation` 示例补全 `PYTHONPATH=src:spec/contract/source_inputs` 前缀，并补充 `veronica verify-burst` 说明。
  2. 5 进程分库落盘篡改 Fail-Closed 实证：
     - `src/veronica/multi_process_topology.py`：新增 `verify_multiprocess_disk_tamper_fail_closed(data_dir, *, python_executable=None)`（启动 5 进程跑通全 8 靶 → 仅停止 `bp01` → 直接篡改 `bp01/bp01_execution.sqlite` 持久内容 → 仅重启 `bp01` 且断言其余 4 角色保持存活 → 签名请求 `/v1/bp01/observation` 与 `/v1/topology/run` 均 fail-closed 拒绝并返回非 `200` 及篡改错误码，绝不静默返回损坏状态）；
     - `tests/integration/test_multiprocess_topology.py`：新增 `test_five_process_bp01_disk_tamper_fails_closed` 集成测试。
  3. 新增 `veronica verify-burst` CLI（`src/veronica/cli.py`）：暴露 `--data-dir`、`--concurrency`（默认 `16`）、`--python`、`--output` 串联 `verify_multiprocess_concurrent_burst`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e25f540ce121f21b5fc0bb1a57d83f4f08d4dfbf`（从 `main` 切出的分支 `codex/ct629-multiprocess-disk-tamper-and-burst-cli`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT629_MULTIPROCESS_DISK_TAMPER_AND_BURST_CLI.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multiprocess_topology` + `tests.integration.test_first_loop_8_targets` **9/9 OK**（含 5 进程 `bp01` 落盘篡改冷启 fail-closed、`veronica verify-burst` CLI 与全部负例守卫），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **9/9 OK**。
- **独立只读审查**（精确候选提交 `9d92a12741cdd7145e5f48ca99b72c0cda807bfa`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿。

## 偏差与剩余风险

- **偏差**：初稿 Scope 描述为对重启后 `/v1/bp01/observation` 与 `/v1/topology/run` 断言拒绝，实际行为为更严格的启动期 fail-closed——`bp01` 在重启初始化历史重放验真即以非零退出码及 `execution-record-content` 拒绝启动（绝不开放端口服务损坏库），随后验证 4 peer 存活且 `gateway` `/v1/topology/run` 返回非 `200`（已同步回应复审 P3-1）。
- **剩余风险**：
  1. 本切片实证 5 进程落盘篡改启动期 fail-closed、暴露 `verify-burst` CLI 并清零 CT628 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录低风险 P3-2：`verify_multiprocess_disk_tamper_fail_closed` 执行 `UPDATE` 后可显式断言 `cur.rowcount == 1`，并在单测补非空 `tamper_dir` 抛 `multiprocess-data-dir-not-empty` 负例。
