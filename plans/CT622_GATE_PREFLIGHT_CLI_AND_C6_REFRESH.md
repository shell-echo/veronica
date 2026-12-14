# CT622 统一 C5/C6/C7 同版本预检 CLI（`veronica verify-gate-preflight`）与全 31 包 C6/C7 基线刷新

`in_progress`（阶段 D→C7 预检自动化与同版本基线刷新，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`88de0424`）的 [CT621](CT621_ALL_OWNER_SIGKILL_AND_CONTAINER_CI.md)，因 CT616/CT619 将 `workspace_writer_r36/context_source_store.py` 迁移至 `shared_store_r36.sqlite_tx`，当前 31 个 `r36_canonical` 包的 C5 `manifest_digest` 已更新为 `sha256:5f8fe47107439d7b6259c3082d000a450cc2acccb5c7149242d68fd5e811cad8`；本切片新增零未锁第三方依赖的 `src/veronica/gate_preflight_cli.py` 与 `veronica verify-gate-preflight` CLI（单命令串联 C5 `build_closure_manifest` + C6 `run_conformance` + C7 `evaluate_gate_preflight`，支持 `--manifest-only`、子集 `--packages` 与全量 31 包模式），并使用核准锁定工具链 `tools/contract/.venv/bin/python` 实跑全 31 包刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)。

## 范围与权威

- **Scope**：
  1. 新增 `src/veronica/gate_preflight_cli.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - `run_gate_preflight_report(repo_root, *, manifest_only=False, package_names=None, python_executable=None, timeout_seconds=180, max_workers=8)`：
       - 调用 `contract_closure_r36.closure_manifest.build_closure_manifest(root)` 构建并校验无 `.git` C5 `ContractManifest`；
       - 若 `manifest_only=True` 则仅输出 C5 闭包摘要与诚实负向标志；否则调用 `conformance_runner.run_conformance` 与 `gate_preflight.evaluate_gate_preflight` 输出同版本绑定 `manifest_digest`、`conformance_bundle_digest`、`preflight_digest`、逐包明细与显式 C7 阻断清单；
       - 固化 `ready_for_formal_gate: False`、`formal_gate_passed: False`、`contract_issued: False`、`deployment_qualified: False`、`production_approved: False`、`original_parents_open: 8600`、`r36_49_formal_status: 'not_executed'`；
       - 不改动 `spec/contract/source_inputs/` 下任何文件，保证本次实跑的 `manifest_digest` 与最终提交完全同版本绑定。
  2. 更新 `src/veronica/cli.py` 新增 `veronica verify-gate-preflight` 子命令（`--repo-root`、`--manifest-only`、`--packages`、`--python`、`--max-workers`、`--timeout`、`--output`）。
  3. 新增 `tests/integration/test_gate_preflight_cli.py`（双版 Python 覆盖 `--manifest-only` 确定性摘要、定向子集包 `run_conformance + evaluate_gate_preflight` 端到端链路、诚实负向标志与无效包名 fail-closed），接入 `.github/workflows/veronica-ci.yml` 并更新 `docs/DEPLOYMENT_PROTOTYPE.md`。
  4. 使用仓库核准工具链 `tools/contract/.venv/bin/python` 实跑 `veronica verify-gate-preflight` 全 31 个 `r36_canonical` 包并刷新 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`88de0424d0c74c35d67aa3c3e6abd0a9bb82e0a2`（从 `main` 切出的分支 `codex/ct622-gate-preflight-cli-and-c6-refresh`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT622_GATE_PREFLIGHT_CLI_AND_C6_REFRESH.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `src/veronica/gate_preflight_cli.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_gate_preflight_cli.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_gate_preflight_cli`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - 核准工具链 `tools/contract/.venv/bin/python` 实跑全 31 包 `veronica verify-gate-preflight --max-workers 8` 确认 `31/31 passed / 0 failed / 0 blocked` 且 `manifest_digest` 一致；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/` 导致 `manifest_digest` 漂移、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或全 31 包 Conformance 失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- 待执行。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片提供统一 C5/C6/C7 预检 CLI 并刷新全 31 包同版本基线，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`，正式 C7 仍保持 3 项显式阻断。
