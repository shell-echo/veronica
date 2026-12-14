# CT626 跨进程 HMAC 双密钥零停机轮换、`gateway` `SIGKILL` 全 5 进程恢复与 CT625 P3 清零

`accepted`（阶段 AP00→跨进程安全运维零停机密钥轮换、全 5 进程故障恢复与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`bc44973d`）的 [CT625](CT625_LIVE_HANDOFF_CHAIN_CI_AND_P3_CLOSURE.md)，为 5 进程/5 容器跨服务鉴权增加零停机双密钥轮换支持（`VERONICA_INTERSERVICE_PREVIOUS_SECRET`），将多进程 `SIGKILL` 恢复实证扩展覆盖无状态 `gateway`（达成全 5/5 进程逐一 `SIGKILL` 恢复），并一次性关闭 CT625 全部 2 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT625 全部 2 项 P3：
     - `src/veronica/handoff_packet.py`：`_HEX64_RE` 改用 `\Z` 锚点防止末尾换行符被 `.match()` 放行；Python 3.9/3.10 TOML 兜底拆分为独立 `_TABLE_HEADER_RE`（`[name]`）与 `_ARRAY_TABLE_HEADER_RE`（`[[name]]`），严格拒绝 `[[project]]` 充当 `[project]` 表头；
     - `tests/integration/test_handoff_packet.py`：补齐末尾 `\n` 摘要拒收单测与 `[[project]]` 数组表头拒收单测。
  2. 跨进程 HMAC 双密钥零停机轮换与全 5 进程 `SIGKILL` 恢复：
     - `src/veronica/multi_process_topology.py`：`InterserviceAuthVerifier` 新增可选 `previous_secret` 参数（非空时强校验 `>=16` 字符，`interservice-previous-secret-invalid`），验签时以恒定时间 `hmac.compare_digest` 依次校验当前密钥与旧密钥，且两套密钥共享 `±60s` 时间窗与 nonce 防重放缓存；`serve_role` 读取可选环境变量 `VERONICA_INTERSERVICE_PREVIOUS_SECRET`；`verify_multiprocess_topology` 扩展在 4 个有状态角色后继续对 `gateway` 执行 `SIGKILL` 独立重启恢复并断言 `gateway` 零落盘目录；
     - `compose.yaml`：为全部 5 服务透传可选环境变量 `VERONICA_INTERSERVICE_PREVIOUS_SECRET: ${VERONICA_INTERSERVICE_PREVIOUS_SECRET:-}`；
     - `tests/integration/test_multiprocess_topology.py`：补齐双密钥轮换验签、旧密钥重放 `PermissionError('auth-nonce-replayed')`、第三未知密钥拒收、过短旧密钥 fail-closed 与 `gateway` `SIGKILL` 恢复断言；
     - `docs/DEPLOYMENT_PROTOTYPE.md`：补充零停机密钥轮换操作说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`bc44973de3123a50360aa5d31dd16ec47e067376`（从 `main` 切出的分支 `codex/ct626-hmac-secret-rotation-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT626_HMAC_SECRET_ROTATION_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `compose.yaml`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/multi_process_topology.py`
  - `tests/integration/test_handoff_packet.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_handoff_packet` + `tests.integration.test_multiprocess_topology` + `tests.integration.test_container_verifier` + `tests.integration.test_first_loop_8_targets` **11/11 OK**（`all_roles_sigkill_recovery_verified = ['bp01', 'bp03', 'bp02', 'bp04', 'gateway']`），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **11/11 OK**。
- **独立只读审查**（精确候选提交 `d33a721252b1a3da40607e006d27d566a8195129`）：**通过（P1=0, P2=0, P3=2）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、恒定时间双密钥验签无侧信道、独立复跑 11/11 全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片提供跨进程 HMAC 双密钥零停机轮换与全 5 进程 `SIGKILL` 恢复实证并清零 CT625 P3，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`verify_multiprocess_topology` 启动子进程前 `env.pop(PREVIOUS_SECRET_ENV_VAR, None)` 避免继承宿主残留环境变量）；P3-2（`docs/DEPLOYMENT_PROTOTYPE.md` 零停机轮换步骤显式注明先滚动重启 4 后端、再重启 `gateway`）。
