# CT604 运行时去测试耦合硬化、专用 `cleanup-unknown-blocks-reuse` 分支与标准库 `pyproject.toml` 打包准备

`accepted`（阶段 AP00→首个可运行闭环原型工程硬化，非正式 Application/Contract Gate 声明）。承接 [CT603](CT603_AP00_COMPLETE_8_TARGETS_AND_C6_REFRESH.md)，系统关闭 CT602 与 CT603 独立审查遗留的全部 P3 工程债，并建立零未锁第三方依赖的标准库 `pyproject.toml` 打包入口：
1. 彻底解耦 `src/veronica/` 对 `r36_canonical` 内部 `test_*` 模块的依赖（移除 `test_authenticated_inline`、`test_model`、`test_kernel_freeze_predecessors` 导入），改用 `evidence_trust_r36` 正式非测试模块与运行时自有 `make_ref` / `seal_with` 辅助函数；
2. 补齐 Target 8 `timeout` 观测后的显式 `reconcile_cleanup(outcome='unknown')` 推进至 `cleanup_unknown` 态，使 `attempt_reuse_while_unknown=True` 精准命中 `cleanup-unknown-blocks-reuse` 专用阻断分支，并将扫描存储文件名对齐为 `bp03r3_artifact_scan.sqlite`；
3. 建立仓库根 `pyproject.toml`（标准 PEP 621 元数据、`dependencies = []` 零未锁第三方依赖、`veronica` CLI 入口点），并在集成测试中新增 AST 守卫断言 `src/veronica/` 零导入任何 `test_*` 模块。

## 范围与权威

- **Scope**：
  1. `src/veronica/trust_runtime.py`：新增运行时自有 `make_ref()` 与 `seal_with()` 纯函数；`LocalHmacTrustRuntime.make_frame()` 改为直接调用 `evidence_trust_r36.{authenticated_inline,current_verification,model,policy_store}` 正式非测试 API 构造与签发 `VerificationFrame`，彻底移除 `test_authenticated_inline` / `test_model` 及 `unittest.TestCase` 耦合；
  2. `src/veronica/first_loop_runtime.py`：
     - 移除 `test_kernel_freeze_predecessors` 与 `test_model` 导入，改用 `trust_runtime.{make_ref, seal_with}`；
     - `STORE_FILES` 中 `bp02_artifact_scan.sqlite` 对齐为 `bp03r3_artifact_scan.sqlite`；
     - 在 `step8_handoff_and_protected_release` 的 `timeout` 观测后显式调用 `reconcile_cleanup(outcome='unknown')` 推进至 `cleanup_unknown` 态，使 `attempt_reuse_while_unknown=True` 精准触发 `cleanup-unknown-blocks-reuse`，并从 `cleanup_unknown` 衔接 `physical_succeeded` → `released_reusable` → `reused`；
  3. `pyproject.toml`：标准 PEP 621 打包元数据（`dependencies = []`，`requires-python = ">=3.9"`，`veronica = "veronica.cli:main"`），诚实注释当前非正式 Gate / 非生产批准状态；
  4. `tests/integration/test_first_loop_8_targets.py`：
     - 新增 `test_runtime_zero_test_module_imports_and_pyproject_stdlib_only` AST 守卫，静态验证 `src/veronica/*.py` 零导入 `test_*` 或 `unittest` 模块；
     - 更新 Target 8 负例断言精确匹配 `cleanup-unknown-blocks-reuse`（本地与 HTTP 400 双验证）；
     - 校验 `pyproject.toml` 声明零第三方依赖（`dependencies = []`）且入口点指向 `veronica.cli:main`。
- **Non-goals**：不修改任何 `spec/contract/` 规范包源码；不引入任何未锁第三方依赖；不执行 `pip install` 联网下载；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate` 或 `PlatformIntegrationGate` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`f2c76028e4f5713f64c24244d12364ef9556af68`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT604_AP00_RUNTIME_HARDENING_AND_PACKAGING.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `pyproject.toml`
  - `src/veronica/trust_runtime.py`
  - `src/veronica/first_loop_runtime.py`
  - `tests/integration/test_first_loop_8_targets.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests/integration/test_first_loop_8_targets.py`（4 项测试全绿）与 `python3 -B -m veronica.cli demo-first-loop`；
  - `shared_store_r36` + `contract_closure_r36` 双版本回归确认零影响；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、残留 `test_*` 导入、合并跨 owner 写库、引入未锁第三方依赖、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 全 8 靶 + 去测试耦合硬化集成测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest -v tests/integration/test_first_loop_8_targets.py`）：
  - Apple CPython `3.9.6`：`Ran 4 tests in 0.783s — OK`；
  - `mise exec python@3.13.16`：`Ran 4 tests in 0.726s — OK`；
  - 实证 `src/veronica/` 零 `test_*` / `unittest` 模块导入、`pyproject.toml` 声明 `dependencies = []` 与 `veronica = "veronica.cli:main"`、Target 8 精准触发专用 `cleanup-unknown-blocks-reuse` 分支后从 `cleanup_unknown` 经 `physical_succeeded` 顺利放行 `reused`、`bp03r3_artifact_scan.sqlite` 命名对齐及 17 独立 SQLite 权威库隔离。
- **CLI 与核心回归**：双版本 Python 下 `veronica.cli demo-first-loop` 通过（`17 / reused / eligible`，4 项正式 Gate/生产标志全为 `false`）；`shared_store_r36`（9/9）与 `contract_closure_r36`（10/10）双版全绿；`git diff --check` 零告警。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `814fd730`）：一次过审 **`P1 = 0, P2 = 0, P3 = 2`**（独立实测双版本 Python 4/4、demo 与 19/19 回归全绿）。

## 偏差与剩余风险

- **偏差**：初版计划所写测试方法名 `test_runtime_has_zero_test_module_imports` 已对齐为实际实现的 `test_runtime_zero_test_module_imports_and_pyproject_stdlib_only`。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：AST 零测试导入守卫当前使用 `glob('*.py')`，后续若在 `src/veronica/` 下新增子包可升级为 `rglob('*.py')`；
  2. P3-2：`pyproject.toml` 当前仅用于仓库内/editable 原型入口，非 editable wheel 独立安装至外部 `site-packages` 时的契约包打包或受控路径解析机制，留待正式 `ApplicationDependencyLockGate` 与可复现构建阶段显式治理；
  3. 本原型不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
