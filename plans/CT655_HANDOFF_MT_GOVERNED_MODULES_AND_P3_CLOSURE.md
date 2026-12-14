# CT655 移交包多租户容器 `governed_modules_verified` 强校验、CT654 P3-1 清零与实机全链零 P3 封板

`accepted`（阶段 D/AP00/Modules→移交证据包密码学绑定补全多租户容器受治理模块校验、关闭 CT654 P3-1 并完成零 P3 封板，非正式 Module Admission Gate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`5f7d97f6`）的 [CT654](CT654_DEPLOY_BUNDLE_MODULES_AND_DOCS.md)，关闭 CT654 唯一可选 P3-1，在 `handoff_packet.py` `_validate_multitenant_container_report` 强校验并绑定 `governed_modules_verified is True`，补齐负向单测，并执行双版测试与本机 macOS + Docker 一键 `veronica run-full-handoff` 实跑复验。

## 范围与权威

- **Scope**：
  1. `docs/DEPLOYMENT_PROTOTYPE.md`（关闭 CT654 P3-1）：在顶部诚实成熟度声明补齐 `ModuleAdmissionGate`。
  2. `src/veronica/handoff_packet.py`：在 `_validate_multitenant_container_report` 强校验 `report.get('governed_modules_verified') is True`（否则 fail-closed 抛 `ValueError('handoff-mt-container-report-governed-modules-not-verified')`），并将 `'governed_modules_verified': True` 纳入 `attached_runtime_evidence['multitenant_container']` 绑定摘要。
  3. `tests/integration/test_handoff_packet.py`：更新 `_make_valid_mt_container_report` 包含 `'governed_modules_verified': True`，断言绑定摘要包含 `governed_modules_verified is True`，并补齐 `governed_modules_false` 与 `governed_modules_missing` 负向 `subTest`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`5f7d97f6b44032f19d35d630acb935618fcfee7c`（从 `main` 切出的分支 `codex/ct655-handoff-mt-governed-modules-binding-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT655_HANDOFF_MT_GOVERNED_MODULES_AND_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
  - `src/veronica/handoff_packet.py`
  - `tests/integration/test_handoff_packet.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_handoff_packet`、`tests.integration.test_container_verifier`、`tests.integration.test_first_loop_8_targets`；
  - 本机 macOS + Docker 实跑一键 `veronica run-full-handoff` 五层三报告全链验真；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试或实机 Docker 验真失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_handoff_packet` + `test_container_verifier` + `test_first_loop_8_targets` — **11/11 OK**（`13.453s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **11/11 OK**（`12.637s`）。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`43s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:6c5cf5bf90c63652f770dab6dfc0bcc0d7e16bd22e2108ba20990f3469da48a8`。
- **独立只读审查**（候选提交 `e50a9e5c559b6a2184254a8034d9c60850dbab91`，基线 `5f7d97f6b44032f19d35d630acb935618fcfee7c`）：**`P1: 0, P2: 0, P3: 0`**（PASS，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片完成多租户容器受治理模块移交包密码学强校验与 CT654 P3-1 清零，不构成正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
