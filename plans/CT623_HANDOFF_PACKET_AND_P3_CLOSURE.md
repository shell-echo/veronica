# CT623 正式 Gate 移交证据包生成器（`veronica build-handoff-packet`）与 CT622 P3-2 互斥参数硬化

`accepted`（阶段 D/AP00→正式 Gate 移交证据包机器汇总与防漂移校验，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`01c4ebfd`）的 [CT622](CT622_GATE_PREFLIGHT_CLI_AND_C6_REFRESH.md)，交付零未锁第三方依赖的移交证据包生成器与防篡改校验器 `src/veronica/handoff_packet.py` 及 `veronica build-handoff-packet` CLI（单命令核验 `tools/contract/requirements.lock` 全量 SHA256 与许可证、`pyproject.toml` 零未锁运行时依赖、实时 C5 `manifest_digest` 与 `R36_C6_C7_PREFLIGHT_BASELINE.md` 零漂移对账、49 项 r36 要求路径映射、容器打包安全契约，输出自包含防篡改 `veronica-handoff-packet-v1` 与显式未通过正式 Gate 阻断清单），同时关闭 CT622 P3-2（`--manifest-only` 与 `--packages` 互斥 fail-closed）。

## 范围与权威

- **Scope**：
  1. 关闭 CT622 P3-2：
     - `src/veronica/gate_preflight_cli.py`：当 `manifest_only=True` 且 `package_names is not None` 时 fail-closed 抛出 `ValueError('manifest-only-cannot-combine-with-packages')`；
     - `tests/integration/test_gate_preflight_cli.py`：补齐互斥参数单测。
  2. 新增 `src/veronica/handoff_packet.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - `build_handoff_packet(repo_root: Path) -> dict`：
       - 解析并强校验 `tools/contract/requirements.lock`（`runtime.sha256` 及每个 wheel 的 64 hex `sha256`、`version`、`license`）与 `pyproject.toml`（强制 `dependencies = []`）；
       - 实时调用 `build_closure_manifest(root)` 并将 `manifest_digest` 与 `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md` 中的基线记录精确比对（发现漂移立即抛 `ValueError('handoff-baseline-manifest-digest-drift')`）；
       - 调用 `parse_r36_49_requirements_map(root)` 与 `validate_container_packaging_contracts(root)` 汇入 49 项 r36 映射摘要与容器打包契约摘要；
       - 产出确定性 `handoff_packet_digest`、显式剩余正式 Gate 清单（C7 `ContractArtifactGate` 3 项阻断 + `ApplicationDependencyLockGate`/`PlatformIntegrationGate`/`DeploymentQualificationGate`/`ProductionApproval`）与全部诚实负向成熟度标志。
     - `verify_handoff_packet(packet: dict) -> dict`：重新计算 `handoff_packet_digest` 并强校验全部负向成熟度标志，篡改即 fail-closed 抛出 `ValueError`。
  3. 更新 `src/veronica/cli.py` 新增 `veronica build-handoff-packet` 子命令（`--repo-root`、`--output`、`--verify-file`）。
  4. 新增 `tests/integration/test_handoff_packet.py`（双版 Python 覆盖端到端 CLI、跨调用确定性摘要、基线 `manifest_digest` 漂移 fail-closed、证据包篡改 fail-closed 与全部负向成熟度标志），接入 `.github/workflows/veronica-ci.yml` 并更新 `docs/DEPLOYMENT_PROTOTYPE.md`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`01c4ebfde7028480c4b83ad507d83b568a03a9aa`（从 `main` 切出的分支 `codex/ct623-handoff-packet-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT623_HANDOFF_PACKET_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/gate_preflight_cli.py`
  - `src/veronica/handoff_packet.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_gate_preflight_cli.py`
  - `tests/integration/test_handoff_packet.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_gate_preflight_cli`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_handoff_packet` + `tests.integration.test_gate_preflight_cli` + `tests.integration.test_first_loop_8_targets` **8/8 OK**，`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **8/8 OK**。
- **独立只读审查**（精确候选提交 `e9ead453a71f0c76fe45f2a7aac455b6829f706a`）：**通过（P1=0, P2=0, P3=3）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、双版复核 8/8 全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片提供面向独立 Gate 执行者与仓库所有者的机器可验移交证据包并关闭 CT622 P3-2，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 3 项低风险 P3 待后续迭代顺带吸收：P3-1（`test_handoff_packet.py` 显式补测 `handoff-baseline-manifest-digest-drift` 漂移触发路径）；P3-2（`_audit_pyproject_zero_runtime_deps` 限定 `[project]` 节并校验 `runtime.name`/`version` 非空）；P3-3（CLI `--verify-file` 与 `--output` 互斥报错提示）。
