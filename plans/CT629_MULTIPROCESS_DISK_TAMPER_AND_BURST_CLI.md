# CT629 5 进程按 Owner 分库落盘篡改 Fail-Closed 实证、`veronica verify-burst` CLI 与 CT628 P3 清零

`in_progress`（阶段 AP00→多进程持久化完整性防篡改实证、并发压测 CLI 与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`e25f540c`）的 [CT628](CT628_MULTIPROCESS_16THREAD_BURST_AND_ROTATION_CLI.md)，在 5 进程物理分库拓扑上新增落盘篡改 fail-closed 实证（停止 `bp01` 并直接篡改 `bp01/bp01_execution.sqlite` 落盘记录后独立重启 `bp01`，实证受影响读取/重放 fail-closed 拒绝而绝不返回 `200`，同时其余 4 角色保持健康），新增 `veronica verify-burst` CLI 暴露 16 并发爆发压测入口，并一次性关闭 CT628 全部 2 项 P3。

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

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片实证 5 进程落盘篡改 fail-closed、暴露 `verify-burst` CLI 并清零 CT628 P3，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
