# CT619 目标环境一体化验收证据采集器（`veronica verify-target-env`）与 CT616/CT618 遗留 P3 清零

`accepted`（阶段 AP00→目标环境证据采集自动化与低风险 P3 清零，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`d2e7b465`）的 [CT618](CT618_MULTIPROCESS_FULL_8_TARGETS_AND_COMPOSE.md)，交付一体化目标环境验收证据采集模块 `src/veronica/target_env_runner.py` 与 CLI `veronica verify-target-env`（单命令串联 49 项 r36 映射与全 8 靶单进程证据、5 进程全 8 靶物理分库与 `bp01` `SIGKILL` 独立重启恢复、无 `.git` 部署包生成与 HTTP/`SIGTERM` 烟雾验证，产出确定性 `deterministic_evidence_digest` 与完整 `target_evidence_bundle_digest` 并固化全部诚实负向成熟度标志），同时一次性关闭 CT618 全部 3 项 P3 与 CT616 遗留 1 项 P3。

## 范围与权威

- **Scope**：
  1. 关闭 CT618 全部 3 项 P3 与 CT616 P3-1：
     - `src/veronica/multi_process_topology.py`：`_decode_ref`、`_decode_data_handling_decision`、`_decode_artifact_scan_record` 将 `(KeyError, TypeError)` 统一归一化为 `ValueError('invalid-...-payload')`（确保 HTTP 映射 `400` 而非 `500`）；`verify_multiprocess_topology` 空库观察 `404` 同步断言 `error == 'bp01-no-execution-history'`；更新模块 docstring；
     - `tests/integration/test_multiprocess_topology.py`：补齐 `MAX_NONCE_CACHE` 满载触发 `PermissionError('auth-nonce-cache-full')` 与恶意缺键 JSON 触发 `400` 单测，更新 docstring；
     - `spec/contract/source_inputs/workspace_writer_r36/context_source_store.py`：为 `open_uri_transaction` 显式传入 `isolation_reason='workspace-context-source-isolation'`。
  2. 新增 `src/veronica/target_env_runner.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - `collect_target_env_acceptance_bundle(repo_root, work_dir, *, python_executable=None, run_contract_tests=False)`：
       - 严格校验 `work_dir` 不嵌套在 `repo_root` 内且非非空目录（`target-env-work-dir-nested-in-repo` / `target-env-work-dir-not-empty`）；
       - 依次在独立子目录执行：① `collect_local_evidence_bundle`（49 项 r36 映射 + 全 8 靶单进程 17 库）；② `verify_multiprocess_topology`（5 进程全 8 靶物理分库 + HMAC `401` + `bp01` `SIGKILL` 独立恢复）；③ `stage_deployment_bundle` + `verify_deployment_bundle`（无 `.git` 部署包全树防篡改 + HTTP/`SIGTERM` 烟雾）；
       - 采集宿主指纹（`platform_system`/`platform_machine`/`python_version`），将环境元数据与确定性证据体分离计算确定性 `deterministic_evidence_digest` 与完整 `target_evidence_bundle_digest`，固化 5 项诚实负向成熟度标志。
  3. 更新 `src/veronica/cli.py` 新增 `veronica verify-target-env` 子命令，更新 `.github/workflows/veronica-ci.yml` 与 `docs/DEPLOYMENT_PROTOTYPE.md`。
  4. 新增 `tests/integration/test_target_env_runner.py`：双版 Python 覆盖端到端 `verify-target-env` CLI、跨目录 `deterministic_evidence_digest` 字节级一致、防嵌套/非空目录 fail-closed 与 5 项负向成熟度标志。
- **Non-goals**：不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`d2e7b46577a16a04518ddb5947ceb055ff645365`（从 `main` 切出的分支 `codex/ct619-target-env-evidence-runner-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT619_TARGET_ENV_EVIDENCE_RUNNER_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/workspace_writer_r36/context_source_store.py`
  - `src/veronica/multi_process_topology.py`
  - `src/veronica/target_env_runner.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multiprocess_topology.py`
  - `tests/integration/test_target_env_runner.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_target_env_runner`、`tests.integration.test_multiprocess_topology`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）、`workspace_writer_r36.test_context_source_store`、`shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_target_env_runner` + `tests.integration.test_multiprocess_topology` + `tests.integration.test_first_loop_8_targets` + `workspace_writer_r36.test_context_source_store` + `shared_store_r36.test_c4_selection_integrity` **21/21 OK**，`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **21/21 OK**。
- **独立只读审查**（精确候选提交 `b85e708149551e0a0c870f6c310df4f91a772394`）：**通过（P1=0, P2=0, P3=2）**；独立只读复核 13/13 全绿、AST 零测试导入与零未锁第三方依赖全绿、5 项诚实负向成熟度标志全为 `False`。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片提供目标环境一体化证据采集器并清零 CT616/CT618 低风险 P3，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 2 项低风险 P3 待后续迭代顺带吸收：P3-1（`src/veronica/target_env_runner.py` 对指向不存在目标的悬空符号链接 `work_dir` 在 `resolve()` 前显式 fail-closed 拒绝）；P3-2（`tests/integration/test_multiprocess_topology.py` 补一条经 HTTP role handler 返回 `400` 的端到端缺键 JSON 请求单测）。
