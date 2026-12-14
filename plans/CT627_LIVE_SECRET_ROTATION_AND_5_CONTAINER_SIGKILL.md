# CT627 5 进程实时零停机密钥滚动轮换实证、全 5/5 容器 `SIGKILL` 恢复与 CT626 P3 清零

`accepted`（阶段 AP00→跨进程零停机密钥滚动轮换端到端实证、全 5/5 容器故障恢复与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`09de2e76`）的 [CT626](CT626_HMAC_SECRET_ROTATION_AND_P3_CLOSURE.md)，新增 5 进程实时零停机滚动轮换实证（`secret_v1` 运行 → 4 后端先滚动切换 `v2+v1` 而 `gateway` 保持 `v1` 零中断 → `gateway` 切换 `v2+v1` 双键互通 → 全 5 进程吊销 `v1` 后旧密钥 `401`、新密钥 `200` 且 `observation_digest` 一致），将 5 容器实时编排 `SIGKILL` 恢复扩展覆盖无状态 `gateway` 容器（全 5/5 容器），并一次性关闭 CT626 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT626 全部 2 项 P3：
     - `src/veronica/multi_process_topology.py`：`verify_multiprocess_topology` 启动子进程前显式 `env.pop(PREVIOUS_SECRET_ENV_VAR, None)` 隔离宿主残留环境变量；
     - `docs/DEPLOYMENT_PROTOTYPE.md`：零停机轮换步骤显式注明先滚动重启 `bp03`/`bp02`/`bp01`/`bp04` 4 个后端、再重启 `gateway`。
  2. 5 进程实时零停机滚动轮换实证：
     - `src/veronica/multi_process_topology.py`：新增 `verify_live_secret_rotation_multiprocess(data_dir, *, python_executable=None)`，实测完整 4 阶段滚动轮换（Phase 1 `v1` 全 8 靶 → Phase 2 4 后端切换 `v2+v1` 而 `gateway` 仍在 `v1` 期间调用持续 `200` → Phase 3 `gateway` 切换 `v2+v1` 后 `v1` 与 `v2` 均 `200` → Phase 4 全 5 进程仅保留 `v2` 后 `v1` 被 `401` 拒绝、`v2` 持续 `200` 且全过程 `observation_digest` 逐字节一致）；
     - `tests/integration/test_multiprocess_topology.py`：新增端到端实时 5 进程零停机密钥轮换集成测试。
  3. 全 5/5 容器 `SIGKILL` 恢复扩展：
     - `src/veronica/container_verifier.py`：`verify_container_stack` 将容器硬杀循环扩展至全部 5 服务（`bp01`、`bp03`、`bp02`、`bp04`、`gateway`），保留 `stateful_containers_sigkill_recovery_verified`（4 有状态容器）并新增 `all_containers_sigkill_recovery_verified`（5 容器），并在本机 Docker `29.9.2` 实跑验真。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`09de2e766c2da4cb69fb6f3b631211c37cfdaffe`（从 `main` 切出的分支 `codex/ct627-live-secret-rotation-and-5-container-sigkill`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT627_LIVE_SECRET_ROTATION_AND_5_CONTAINER_SIGKILL.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/container_verifier.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机 Docker `29.9.2` 实跑 `veronica verify-container-stack`（验证全 5/5 容器 `SIGKILL` 恢复）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或本机 Docker 实跑失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multiprocess_topology` + `tests.integration.test_container_verifier` + `tests.integration.test_first_loop_8_targets` **9/9 OK**（含 5 进程 4 阶段零停机密钥滚动轮换实证），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **9/9 OK**。
- **本机 Docker `29.9.2` 实时 5/5 容器 `SIGKILL` 实跑**（`veronica verify-container-stack`，耗时 `31s`）：
  - `all_containers_sigkill_recovery_verified = ['bp01', 'bp03', 'bp02', 'bp04', 'gateway']`、`stateful_containers_sigkill_recovery_verified = ['bp01', 'bp03', 'bp02', 'bp04']`、`gateway_read_only_rootfs_verified = true`；
  - `observation_digest = sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4`、`container_stack_digest = sha256:cb584dd58d9114befeb3096d91ed2fbfe6989273fed70e337e3e4bc721935f04`；5 项负向成熟度标志全为 `false`。
- **独立只读审查**（精确候选提交 `ff3e9eee50be9b2292449ba45313ab723e7734e6`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片实证 5 进程零停机密钥滚动轮换与全 5/5 容器 `SIGKILL` 恢复并清零 CT626 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`container_verifier.py` `verify_container_stack` 复制 `os.environ` 后同步 `env.pop('VERONICA_INTERSERVICE_PREVIOUS_SECRET', None)`）；P3-2（`container_verifier.py` 顶部 docstring 与 `docs/DEPLOYMENT_PROTOTYPE.md` 注释同步更新为全 5 容器 `SIGKILL`）。
