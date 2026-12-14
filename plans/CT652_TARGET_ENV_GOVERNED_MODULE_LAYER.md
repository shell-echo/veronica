# CT652 目标环境五层证据链接入受治理多模块生命周期与全量双版回归封板

`accepted`（阶段 D/AP00/Modules→目标环境一体化证据采集器与移交包升级至五层、接入受治理多模块依赖闭包与吊销联动实证并执行全量双版回归，非正式 Module Admission Gate、ContractArtifactGate、Kernel Freeze 或生产批准声明）。承接已合入 `main`（`761f16f1`）的 [CT651](CT651_MULTITENANT_GOVERNED_MODULE_ENDPOINT.md)，将 `verify_module_lifecycle_prototype` 升级覆盖双模块依赖闭包与下游吊销联动阻断，并作为第五层接入 `target_env_runner.py` 与 `handoff_packet.py` 密码学绑定，最后执行 CPython `3.9.6` 与 `3.13.16` 全 12 套集成套件 + 5 套核心契约套件双版全量回归。

## 范围与权威

- **Scope**：
  1. `src/veronica/module_host.py`：扩展 `verify_module_lifecycle_prototype`，在既有 `echo_governed_module` 全生命周期实证基础上，新增依赖模块 `audit_summary_module` 缺依赖拒准入、有序准入调用、冷启摘要一致复核以及吊销 `echo_governed_module` 后上游 `audit_summary_module` 联动阻断（输出 `dependent_module_id`、`dependent_module_missing_dep_blocked`、`dependent_module_response_digest`、`cascading_revocation_blocked`）。
  2. `src/veronica/target_env_runner.py`：在 `collect_target_env_acceptance_bundle` 中接入第五层 `governed_module_lifecycle`（隔离目录 `work / 'governed_modules'`），纳入 `all_checks_passed` 与 `deterministic_evidence_digest` / `target_evidence_bundle_digest` 密码学摘要，同步顶部五层 docstring。
  3. `src/veronica/handoff_packet.py`：在 `_validate_target_env_report` 中强校验第五层 `governed_module_lifecycle`（`verified is True`、`cascading_revocation_blocked is True`、`cold_restart_invocation_verified is True`、`bp02_store_exists is True`、合法 `module_lifecycle_report_digest`，否则 fail-closed 抛 `ValueError('handoff-target-env-report-governed-module-invalid')`）并将 `governed_module_lifecycle_report_digest` 纳入绑定摘要。
  4. `tests/integration/test_module_host.py`、`tests/integration/test_target_env_runner.py`、`tests/integration/test_handoff_packet.py`：补齐第五层正向与篡改/缺失负向断言；执行全 12 套 `tests/integration/test_*.py` 与 5 套 C4/C5/C6 核心单测双版全量回归。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`Kernel Freeze` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`761f16f1781fe675517d7ea1dc83f5273f14b2e2`（从 `main` 切出的分支 `codex/ct652-target-env-governed-module-layer-and-regression`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT652_TARGET_ENV_GOVERNED_MODULE_LAYER.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/module_host.py`
  - `src/veronica/target_env_runner.py`
  - `src/veronica/handoff_packet.py`
  - `tests/integration/test_module_host.py`
  - `tests/integration/test_target_env_runner.py`
  - `tests/integration/test_handoff_packet.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本全量实跑全部 12 套 `tests/integration/test_*.py` 与 5 套核心单测；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：
  - 5 套核心契约单测：**19/19 OK**（`25.012s`）；
  - 全 12 套集成套件（`tests/integration/test_*.py`）：**46/46 OK**（`47.511s`）；`git diff --check` 通过。
- **Python 3.13.16**：
  - 5 套核心契约单测：**19/19 OK**（`18.040s`）；
  - 全 12 套集成套件（`tests/integration/test_*.py`）：**46/46 OK**（`48.643s`），跨版本 `module_lifecycle_report_digest`（`sha256:fb2d86b8...`）、`manifest_digest`（`sha256:38e9a503...`）与 `observation_digest`（`sha256:8839bd60...`）逐字节一致。
- **独立只读审查**（候选提交 `144846ce73139c8d1e6fb03d297592a7045dead2`，基线 `761f16f1781fe675517d7ea1dc83f5273f14b2e2`）：**`P1: 0, P2: 0, P3: 0`**（APPROVE，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片将受治理多模块生命周期纳入五层目标环境证据链与移交包绑定并完成全量双版回归，不构成正式 Module Admission Gate、ContractArtifactGate、PlatformIntegrationGate、Kernel Freeze 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
