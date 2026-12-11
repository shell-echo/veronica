# CT603 AP00 方案 A 补全全部 8 项固定功能靶子（17 独立 SQLite 库）与全 31 包 C6 基线刷新

`accepted`（阶段 AP00→首个可运行闭环原型全 8 靶补齐 + C6 基线刷新，非正式 Application/Contract Gate 声明）。承接 [CT602](CT602_AP00_FIRST_RUNNABLE_LOOP_PROTOTYPE.md) 交付的 10 库骨架原型，在 `src/veronica/` 严格按原 owner 分库补齐最后 7 个独立 SQLite 权威存储（合计 **17 个独立 SQLite 权威文件**，零共享写库、零跨 owner 联合事务、零未锁第三方依赖），完成 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md#首个可运行闭环的固定功能靶子) 全部 **8 项固定功能靶子**（新增 **Target 4 产物扫描/准入与技术用量/预算/结算** 与 **Target 8 未知清理结果阻断资源复用**）及真实子进程 `SIGTERM` 重启恢复实证，并同步使用核准本地工具链 `tools/contract/.venv` 刷新全 31 包同版本 C6 Conformance 与 C7 预检基线报告（纳入 CT600/CT601 新增持久化存储测试）。

## 范围与权威

- **Scope**：
  1. 在 `src/veronica/first_loop_runtime.py` 接入 7 个原 owner 独立 SQLite 权威存储（合计 17 独立文件）：
     - `bp02_artifact_scan.sqlite`（`ArtifactScanStore`）与 `bp02_artifact_eligibility.sqlite`（`ArtifactEligibilityStore`）：Target 4 产物扫描与资格准入；
     - `bp03_technical_usage.sqlite`（`UsageLedgerStore`）、`bp03_budget_ledger.sqlite`（`BudgetLedgerStore`）与 `bp03_settlement.sqlite`（`SettlementStore`）：Target 4 技术用量记账、预算预留/消费/释放与结算关账；
     - `bp04_resource_cleanup.sqlite`（`ResourceLifecycleCleanupStore`）与 `bp04_cleanup_dispatch.sqlite`（`CleanupDispatchStore`）：Target 8 受保护资源清理与 **未知清理结果 fail-closed 阻断资源复用**；
     - 新增 `step4_artifact_eligibility_and_accounting()` 方法，完善 `step8_handoff_and_protected_release()` 覆盖资源交接 + 清理全链 + 未知清理阻复用负例，并全部包裹在 `frame_scope()` 内保证零连接/密钥泄漏；
  2. 在 `src/veronica/http_server.py` 新增 `POST /v1/first-loop/step4` 路由，并在 `POST /v1/first-loop/step8` 支持布尔开关 `attempt_reuse_while_unknown`（严格类型校验，非法返回 400）；
  3. 扩充 `tests/integration/test_first_loop_8_targets.py`：
     - 实证全部 **8 项固定功能靶子**（Target 1–8）、17 个独立 SQLite 文件落盘、`frame_scope()` 零泄漏；
     - 实证 Target 4 产物资格准入 + 技术用量/预算/结算闭环；
     - 实证 Target 8 **未知清理结果 fail-closed 阻断资源复用**（`unknown` 清理状态拒绝复用，清理明确完成前绝不放行）；
     - 实证真实子进程 `SIGTERM` 重启恢复后 `step1`/`step2`/`step3`/`step4`/`step6-7`/`step8` 全步骤幂等回放（`historical=True`）及 `returncode == 0`；
  4. 使用仓库核准且 SHA256 锁定的 `tools/contract/.venv/bin/python`（CPython `3.13.16`）刷新 [R36_C6_C7_PREFLIGHT_BASELINE.md](contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md)，纳入 CT600/CT601 新增测试并核实全 31 包 **31/31 `passed` / 0 `failed` / 0 `blocked`**。
- **Non-goals**：不修改任何 `spec/contract/` 规范包源码；不引入未锁第三方依赖；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate` 或 `PlatformIntegrationGate` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`58eac158d7e6ae0fe500799fb3aecdf60eb653eb`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT603_AP00_COMPLETE_8_TARGETS_AND_C6_REFRESH.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `src/veronica/first_loop_runtime.py`
  - `src/veronica/http_server.py`
  - `tests/integration/test_first_loop_8_targets.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests/integration/test_first_loop_8_targets.py` 与 `python3 -B -m veronica.cli demo-first-loop`；
  - `tools/contract/.venv/bin/python` 实跑全 31 包同版本 C6 Conformance & C7 预检，验证 31/31 `passed`（0 失败、0 阻塞）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、合并跨 owner 写库、未锁第三方依赖、越权成熟度声明、任一双版/全 31 包测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 全 8 靶集成测试**（`PYTHONPATH=src:spec/contract/source_inputs ... -m unittest -v tests/integration/test_first_loop_8_targets.py`）：
  - Apple CPython `3.9.6`：`Ran 3 tests in 1.026s — OK`；
  - `mise exec python@3.13.16`：`Ran 3 tests in 1.013s — OK`；
  - 实证全部 **8 项固定功能靶子**、**17 个独立 SQLite 权威文件**落盘、`frame_scope()` 零 `:memory:` 连接与密钥泄漏、Target 4 产物扫描/资格准入与技术用量/预算/结算闭环、Target 8 未知清理结果 fail-closed 阻断资源复用（`cleanup-obligation-open`）及释放证明后放行复用（`reused`）、HTTP 畸形输入 400 拒绝、以及真实子进程 `SIGTERM` 优雅退出（`returncode == 0`）+ 重启后 `step1`/`step2`/`step3`/`step4`/`step6-7`/`step8` 全步骤幂等回放（`historical=True`）。
- **CLI 端到端演练**（`python3 -B -m veronica.cli demo-first-loop --data-dir ...`）：CPython 3.13.16 输出全部 17 库就绪、4 项正式 Gate/生产标志全部 `false`、8 项靶子全链路输出一致。
- **全 31 包 C6 Conformance & C7 预检刷新**（`tools/contract/.venv/bin/python`，CPython `3.13.16`，`max_workers=6`，耗时 `256.60s`）：
  - **31/31 `passed`（1,333/1,333 全绿，纳入 CT600/CT601 新增 8 项测试）/ 0 `failed` / 0 `blocked`**；
  - `manifest_digest`：`sha256:7fedcd380857fe61ba87d2644d7136f3e1cfcee39c7c6e9232f745ac5f8462d5`（`verify_preflight_report = verified`）；
  - C7 显式阻断保持 3 项（`original_parents_open:8600`、`r36_new_architecture_requirements_unexecuted:49`、`target_environment_evidence_missing`），`ready_for_formal_gate = false`。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `a8ee9fa7`）：首审结论 **`P1 = 0, P2 = 0, P3 = 2`**（独立复跑双版 Python 3/3 全绿并复算 `manifest_digest` 与 31 包之和 `1,333` 精确匹配），通过验收门控。

## 偏差与剩余风险

- **偏差**：初稿曾估算总库数为 14，实施中按原 owner 严格分库拆分为 17 个独立 SQLite 权威文件（零合并跨 owner 写库），已同步对齐计划、索引与测试断言。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：Target 8 `timeout` 观测目前在 `cleanup_lc_store` 命中 `cleanup-obligation-open` 通用阻复用守卫，后续可在 `obs_to` 后显式调用 `reconcile_cleanup(outcome='unknown')` 推进至 `cleanup_unknown` 态以覆盖专用 `cleanup-unknown-blocks-reuse` 分支；
  2. P3-2：`bp02_artifact_scan.sqlite` 文件名前缀可于后续命名整理时对齐为 `bp03r3_artifact_scan.sqlite`，并连同 CT602 P3-2 将运行时与 `r36_canonical` 内部 `test_*` 辅助模块解耦；
  3. 本原型不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
