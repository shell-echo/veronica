# CT663 移交包多租户容器 `module_audit_verified` 密码学强校验与全链复验

`accepted`（阶段 D/AP00/Modules→移交证据包密码学绑定补全多租户容器 `/modules/audit` 验真标志强校验，非正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准声明）。承接已合入 `main`（`c0975b78`）的 [CT662](CT662_31PKG_C5_C6_C7_REVERIFY_AND_FULL_REGRESSION.md)，在 `verify_multitenant_container` 报告中显式输出 `module_audit_verified: true`，并在 `handoff_packet.py` `_validate_multitenant_container_report` 强校验并纳入绑定摘要，补齐负向单测并实跑双版测试与本机 macOS + Docker 一键 `veronica run-full-handoff` 五层全链复验。

## 范围与权威

- **Scope**：
  1. `src/veronica/container_verifier.py`：在 `verify_multitenant_container` 返回体 `body` 新增 `'module_audit_verified': True`（纳入 `multitenant_container_digest`）。
  2. `src/veronica/handoff_packet.py`：在 `_validate_multitenant_container_report` 强校验 `report.get('module_audit_verified') is True`（缺失或 `False` fail-closed 抛 `ValueError('handoff-mt-container-report-module-audit-not-verified')`），并将 `'module_audit_verified': True` 纳入 `attached_runtime_evidence['multitenant_container']` 绑定摘要。
  3. `tests/integration/test_handoff_packet.py`：更新 `_make_valid_mt_container_report` 包含 `'module_audit_verified': True`，断言绑定摘要包含 `module_audit_verified is True`，并补齐 `module_audit_false` 与 `module_audit_missing` 负向 `subTest`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c0975b786f2cf0937d42c1eb9f1bd9eb72072fc6`（从 `main` 切出的分支 `codex/ct663-handoff-module-audit-verified-binding`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT663_HANDOFF_MODULE_AUDIT_VERIFIED_BINDING.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/container_verifier.py`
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

- **Python 3.9.6**：`tests.integration.test_handoff_packet` + `test_container_verifier` + `test_first_loop_8_targets` — **11/11 OK**（`13.338s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **11/11 OK**（`15.560s`）。
- **本机 macOS + Docker 实跑一键五层三报告全链**（`veronica run-full-handoff`）：**`77s` 退出码 `0`**，`mode = full_cross_os`、`verified = true`、`cross_report_observation_digest_matched = true`、`handoff_packet_digest = sha256:88494a050511ba2a56ea285e4c7a349f621e109f97a225114db89c23526b868a`。
- **独立只读审查**（候选提交 `abc73ecc5ecd5ee777c8afbca28e4b3e8717d998`，基线 `c0975b786f2cf0937d42c1eb9f1bd9eb72072fc6`）：**`P1: 0, P2: 0, P3: 0`**（PASS，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片将多租户容器 `/modules/audit` 验真标志密码学绑定进移交证据包，不构成正式 ModuleAdmissionGate、ContractArtifactGate、DeploymentQualificationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
