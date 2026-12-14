# CT621 全 4 有状态 Owner（`bp01`/`bp03`/`bp02`/`bp04`）独立 `SIGKILL` 恢复、5 容器 CI 与 CT620 P3 清零

`accepted`（阶段 AP00→全角色故障注入可靠性实证、容器 CI 与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`c37bb3dd`）的 [CT620](CT620_CONTAINER_STACK_VERIFIER_AND_P3_CLOSURE.md)，将多进程拓扑（`multi_process_topology.py`）与 5 容器编排验证器（`container_verifier.py`）的硬杀恢复覆盖从单一 `bp01` 扩展至全部 **4 个有状态 owner（`bp01` 2 库、`bp03` 8 库、`bp02` 1 库、`bp04` 6 库）** 逐一独立 `SIGKILL` + 其余 4 角色存活校验 + 单角色独立重启全 8 靶幂等重放，在 GitHub Actions 增加实时 5 容器编排验证任务，并一次性关闭 CT620 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT620 全部 2 项 P3：
     - `src/veronica/container_verifier.py`：同步顶部 docstring（移除 `empty observation 404` 遗留表述，准确描述 `/v1/topology/health` 与全 4 有状态容器 `SIGKILL` 恢复）；
     - `src/veronica/container_verifier.py`：将 `gateway` `read_only: true` 探针改为写入 `/tmp/ro_probe.txt`（容器内常规 `1777` 可写目录，仅当 `read_only: true` 生效时必然报错）并显式断言 `returncode != 0` 且 `stderr` 含 `Read-only file system`。
  2. 全 4 有状态 Owner 独立 `SIGKILL` 故障注入扩展：
     - `src/veronica/multi_process_topology.py`：在 `verify_multiprocess_topology` 中依次对 `bp01`、`bp03`、`bp02`、`bp04` 逐一执行 `SIGKILL` → 校验其余 4 进程存活 → 仅重启被杀角色 → 通过 `gateway` 重放全 8 靶并断言 `observation_digest` 逐字节一致；返回 `stateful_roles_sigkill_recovery_verified: ['bp01', 'bp03', 'bp02', 'bp04']`（保留 `bp01_sigkill_isolated_recovery_verified: True` 向后兼容）。
     - `src/veronica/container_verifier.py`：在 `verify_container_stack` 中依次对 `bp01`、`bp03`、`bp02`、`bp04` 4 个有状态容器逐一执行 `docker compose kill -s SIGKILL <role>` → 校验其余 4 容器 `running` → `up -d <role>` 等待 `healthy` → 重放全 8 靶并断言 `observation_digest` 逐字节一致；返回 `stateful_containers_sigkill_recovery_verified: ['bp01', 'bp03', 'bp02', 'bp04']`。
  3. 更新 `tests/integration/test_multiprocess_topology.py`、`tests/integration/test_container_verifier.py`、`.github/workflows/veronica-ci.yml`（新增 `container-stack` job 在 `ubuntu-latest` 运行 `veronica verify-container-stack`）与 `docs/DEPLOYMENT_PROTOTYPE.md`。
- **Non-goals**：不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c37bb3dd5685fddccf6d21e1dd3254b611a50033`（从 `main` 切出的分支 `codex/ct621-all-owner-sigkill-and-container-ci`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT621_ALL_OWNER_SIGKILL_AND_CONTAINER_CI.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/container_verifier.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `tests/integration/test_container_verifier.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multiprocess_topology`、`tests.integration.test_container_verifier`、`tests.integration.test_target_env_runner`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 本机 Docker `29.9.2` 实跑 `veronica verify-container-stack`（验证全 4 有状态容器 `SIGKILL` 独立重启恢复与 `/tmp` `Read-only file system` 探针）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或本机 Docker 实跑失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multiprocess_topology` + `tests.integration.test_container_verifier` + `tests.integration.test_target_env_runner` + `tests.integration.test_first_loop_8_targets` **10/10 OK**（`stateful_roles_sigkill_recovery_verified = ['bp01', 'bp03', 'bp02', 'bp04']`），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **10/10 OK**。
- **本机 Docker `29.9.2` 实时 5 容器编排实跑**（`veronica verify-container-stack`，耗时 `28s`）：
  - `mode = 'live_5_containers'`、`verified = true`、`stateful_containers_sigkill_recovery_verified = ['bp01', 'bp03', 'bp02', 'bp04']`、`gateway_read_only_rootfs_verified = true`（实测写 `/tmp/ro_probe.txt` 触发 `Read-only file system`）；
  - Linux 容器内 `observation_digest = sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4` 与 macOS 宿主逐字节一致；`container_stack_digest = sha256:2c23bd5ac842be487aee4e9beb1a3370c90bda283bcd5283932adf42bcbba210`；5 项诚实负向成熟度标志全部为 `false`。
- **独立只读审查**（精确候选提交 `d8cd0da1efaf554580e511d04c42178b6f53aed8`）：**通过（P1=0, P2=0, P3=1）**；AST 零测试导入与零未锁第三方依赖全绿；唯一 P3（说明 `tests/integration/test_container_verifier.py` 仅覆盖 `--contracts-only` 静态模式故无需改动）已在下方偏差项同步记明。

## 偏差与剩余风险

- **偏差**：`tests/integration/test_container_verifier.py` 覆盖无 Docker 依赖的 `--contracts-only` 静态契约与防篡改守卫，本次全 4 角色 `SIGKILL` 与 `/tmp` 只读探针属于实时容器路径（已由本机 Docker `29.9.2` 实跑及新增 `container-stack` CI 覆盖），故无需修改该单测文件（已回填关闭复审 P3-1）。
- **剩余风险**：本切片扩展全 4 有状态 owner 独立 `SIGKILL` 恢复实证、接入 5 容器 CI 并清零 CT620 P3，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
