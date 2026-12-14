# CT675 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签提交包生成器与离线验真器（`veronica build-gate-submission`）

- **状态**：`accepted`
- **阶段**：阶段 D / 正式 Gate 审签准备（将 C5/C6、A2 三平台候选锁与独立外部 Linux `arm64` D2 实机证据密码学绑定为防篡改审签提交包并附逐项审签清单；本切片本身不签发正式 Gate）
- **基线**：`0c48fd0c`（`main`，CT674 已合入，全仓零遗留 P3）
- **分支**：`codex/ct675-c7-and-lock-gate-submission-bundle`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`
  - `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`
  - `plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md`
  - `src/veronica/dependency_lock_verifier.py`、`src/veronica/handoff_packet.py`

## Scope（修改白名单）

1. `plans/CT675_C7_AND_LOCK_GATE_SUBMISSION_BUNDLE.md`（本切片计划）
2. `plans/README.md`（索引 CT675）
3. `src/veronica/gate_submission_bundle.py`（新增纯 stdlib 审签提交包构建器 `build_gate_submission_bundle` 与离线防篡改验真器 `verify_gate_submission_bundle`）
4. `src/veronica/cli.py`（新增 `veronica build-gate-submission` 子命令，支持 `--runtime-lock`、`--handoff-packet`、`--a2-docker-report`、`--output` 与互斥 `--verify-file`）
5. `tests/integration/test_gate_submission_bundle.py`（新增双版 Python 正/负向与 CLI 互斥集成单测）
6. `.github/workflows/veronica-ci.yml`（将 `tests.integration.test_gate_submission_bundle` 纳入双版 CI，共 16 套集成）
7. `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md`（新增面向独立审核人与仓库所有者的正式 C7 与依赖锁逐项审签总清单）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT675）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `pyproject.toml`（保持 `dependencies = []`）、`spec/` 或 `modules/`。
- 不伪造或自动签发正式 `GateResult`（固定 `formal_contract_gate_passed = false`、`contract_issued = false`、`application_dependency_lock_passed = false`、`production_approved = false`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_gate_submission_bundle.py` 全绿。
- 双版实跑 `veronica build-gate-submission` 绑定本机回传的新加坡 Linux `arm64` `handoff_packet.json` 与 `a2_docker_linux_arm64.json`，生成审签提交包并通过 `--verify-file` 跨版本摘要逐字节一致。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入与 YAML 校验通过。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任何跨版本摘要漂移、离线验真未拦截篡改/伪造、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml`、`spec/` 与 `modules/` 零变动。
- **验证与审查结论**：
  - Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_gate_submission_bundle.py` 均为 **2/2 OK**；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入；`.github/workflows/veronica-ci.yml` YAML 校验通过（共 16 套集成）。
  - 双版实跑 `veronica build-gate-submission` 绑定本机回传的新加坡 Linux `arm64` `handoff_packet.json` 与 `a2_docker_linux_arm64.json`，跨版本 `submission_bundle_digest = sha256:c2ae94484b448edad221b58ccd48712d86c45cade37aba90ea65228591ed3bec` 逐字节一致并通过 `--verify-file` 离线验真（`verified: true`）。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 本切片仅生成与验真审签提交包，不改变任何正式 Gate（C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval`）的 `not_executed` 状态；正式签发须由获授权的独立审核人与仓库所有者亲自签署。
