# CT605 49 项 r36 新要求与全 8 靶机器可执行证据采集器（`evidence_harness.py` + `veronica verify-evidence`）

`accepted`（阶段 AP00→C7/目标环境证据采集准备，非正式 Gate 声明）。承接 [CT604](CT604_AP00_RUNTIME_HARDENING_AND_PACKAGING.md) 与 [R36_49_REQUIREMENTS_COVERAGE_MAP.md](contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md)，交付零未锁第三方依赖、零 `test_*` 运行时耦合的机器可执行证据采集器 `src/veronica/evidence_harness.py` 与 `veronica verify-evidence` CLI 子命令：自动解析并校验全部 49 项 r36 新增架构要求（`M1–M7`/`P1–P7`/`A1–A15`/`S1–S20`）及 97 处映射契约测试路径，端到端执行 `FirstLoopPlatformRuntime` 全部 8 项固定功能靶子（17 独立 SQLite 库 + 跨租户拒绝 + `cleanup-unknown-blocks-reuse` + `frame_scope` 零泄漏），支持按需子进程实跑关联契约测试并生成确定性 `bundle_digest`，同时严格固化所有诚实负向成熟度标志（不伪造正式 Gate 通过或目标环境验收）。

## 范围与权威

- **Scope**：
  1. 新增 `src/veronica/evidence_harness.py`（仅标准库 + `veronica` 内部模块，零 `test_*`/`unittest` 导入）：
     - `parse_r36_49_requirements_map(repo_root)`：严格解析 `plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md`，核验恰好 49 个唯一 ID（`M1..M7`、`P1..P7`、`A1..A15`、`S1..S20`）、解析每条要求的全部测试文件并校验文件存在且位于 `spec/contract/source_inputs/` 内（防路径逃逸）；
     - `collect_local_evidence_bundle(repo_root, data_dir, *, run_contract_tests=False, test_module_limit=None, python_executable=None, timeout_seconds=180)`：执行 49 项映射核验、全 8 靶正负闭环（跨租户拒绝、`cleanup-unknown-blocks-reuse` 专用守卫、17 独立 SQLite 文件、零泄漏）及可选子进程契约单测，输出确定性 `bundle_digest` 与诚实负向成熟度字段（`formal_contract_gate_passed=False`、`target_environment_verified=False`、`original_parents_open=8600`、`r36_49_formal_status='not_executed'`）；
  2. 更新 `src/veronica/cli.py`：新增 `verify-evidence` 子命令（`--data-dir`、`--repo-root`、`--run-contract-tests`、`--output`）；
  3. 更新 `tests/integration/test_first_loop_8_targets.py`：将 AST 守卫由 `glob('*.py')` 升级为 `rglob('*.py')`（关闭 CT604 P3-1）；
  4. 新增 `tests/integration/test_evidence_harness.py`：验证 49/49 ID 解析与 97 处路径全存在、确定性 `bundle_digest`、所有负向成熟度标志、`veronica.cli verify-evidence` 端到端输出（含子进程实跑契约模块）与路径逃逸/残缺映射 fail-closed。
- **Non-goals**：不修改任何 `spec/contract/` 规范包源码；不引入任何未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate` 或 `PlatformIntegrationGate` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`a8f76d621596a974b9d4ddc3ec1848121d46bb66`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT605_AP00_EVIDENCE_HARNESS_AND_49_REQ_RUNNER.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/evidence_harness.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_first_loop_8_targets.py`
  - `tests/integration/test_evidence_harness.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests/integration/test_first_loop_8_targets.py` 与 `tests/integration/test_evidence_harness.py`；
  - `veronica.cli verify-evidence` 端到端实跑通过；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、残留 `test_*`/`unittest` 运行时导入、越权成熟度声明、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 全量集成测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest -v tests/integration/test_first_loop_8_targets.py tests/integration/test_evidence_harness.py`）：
  - Apple CPython `3.9.6`：`Ran 9 tests — OK`；
  - `mise exec python@3.13.16`：`Ran 9 tests — OK`；
  - 验证 49/49 唯一 ID 与 97 处路径全存在、确定性 `bundle_digest`、全部 7 项诚实负向成熟度标志、17 独立 SQLite 文件 + 跨租户拒绝 + `cleanup-unknown-blocks-reuse` + `frame_scope` 零泄漏、`veronica.cli verify-evidence` 端到端输出、路径穿越与残缺 ID fail-closed、以及升级为 `rglob('*.py')` 的 AST 零测试导入守卫。
- **核准工具链全量 `verify-evidence --run-contract-tests` 实跑**（`tools/contract/.venv/bin/python`，耗时 `3m38s`）：
  - 全部 49 项 r36 新要求映射的 **97 处路径 / 48 个唯一测试模块** 达成 **48/48 `passed` / 0 `failed`**；
  - 确定性 `bundle_digest = sha256:dbed264ae8b686ad1c7d07ca7ac56510a112a90874027f73dcd6a122120bf7c2`；
  - 全部 7 项诚实成熟度标志保持负向/未执行状态。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `cf33777e`）：一次过审 **`P1 = 0, P2 = 0, P3 = 3`**（独立实测双版 9/9、符号链接逃逸、重复/缺失/额外 ID 与核准工具链 `tests_subdir`/`top_level` 模块全绿）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：`parse_r36_49_requirements_map` 可在解析阶段以 `candidate.relative_to(source_root).as_posix()` 规范化去重并提前校验 `.endswith('.py')`；
  2. P3-2：`veronica verify-evidence` CLI 后续可暴露 `--python` 透传 `python_executable` 并提示全量 48 模块需核准工具链；
  3. P3-3：集成测试可进一步补强 `top_level` 布局、失败退出码 `1` 传播及符号链接逃逸单测，并约束 `--data-dir` 为全新隔离目录；
  4. 本证据包仍属本地可复现工程证据，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、目标环境验收或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
