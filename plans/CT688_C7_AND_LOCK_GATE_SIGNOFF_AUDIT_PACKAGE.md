# CT688 正式 C7 `ContractArtifactGate` 与 `ApplicationDependencyLockGate` 独立审签核对报告与所有者签发决议单

- **状态**：`accepted`
- **阶段**：阶段 D / C7 & `ApplicationDependencyLockGate` 正式审签准备（基于当前零 P3 `main` 基线与新加坡 Linux `arm64` 实机证据，用 Python + Go 双语言复验审签提交包，由独立只读审计者核验四大支柱，产出面向仓库所有者的可签发审签决议单；本切片不越权签发任何正式 Gate）
- **基线**：`3b564c1e`（`main`，CT687 已合入，全仓零遗留 P3）
- **分支**：`codex/ct688-c7-and-lock-gate-signoff-audit-package`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/contract_foundation/C7_AND_LOCK_GATE_SUBMISSION_CHECKLIST.md`
  - `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`
  - `plans/contract_foundation/D2_LINUX_ARM64_TARGET_ENV_EVIDENCE.md`
  - `plans/contract_foundation/R36_C6_C7_PREFLIGHT_BASELINE.md`

## Scope（修改白名单）

1. `plans/CT688_C7_AND_LOCK_GATE_SIGNOFF_AUDIT_PACKAGE.md`（本切片计划）
2. `plans/README.md`（索引 CT688）
3. `plans/contract_foundation/C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md`（新增：面向仓库所有者与独立 Gate 审签人的四大支柱逐项核验表、Python + Go 双语言复验摘要、C7 三项显式阻断正式处置选项及所有者签发决议栏；所有正式 Gate 标志在所有者正式签发前保持 `not_executed`）
4. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT688）
5. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不在未经仓库所有者与正式 Gate 权威签发的情况下将 `FORMAL_CONTRACT_GATE_PASSED`、`APPLICATION_DEPENDENCY_LOCK_PASSED` 或任何正式 Gate 标志改为 `True`。
- 不修改任何源码、依赖锁、`spec/`、`Dockerfile` 或 `.dockerignore`。

## 所有权边界

- 单一 writer 仅修改白名单内文档。

## 验证

- `git diff --check` 零错误。
- 在当前 `main` 基线实跑 `veronica build-gate-submission`（绑定新加坡 Linux `arm64` `handoff_packet.json` 与 `a2_docker_linux_arm64.json`），并分别使用 Python CLI（`--verify-file`）与独立 Go Witness 二进制（`verify-gate-submission`）双语言离线复验 `verified: true`。
- 核对 `C7_AND_LOCK_GATE_OWNER_SIGNOFF_RECORD.md` 内全部相对路径链接有效、摘要与实测一致、无越权成熟度声明。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 Python 与 Go 双语言复验摘要不一致、或出现任何越权 Gate 通过声明、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - 在 `main` 基线以 Apple CPython `3.9.6` & `mise` CPython `3.13.16` 实时重建绑定新加坡 Linux `arm64` 实机证据的审签提交包（双版逐字节一致，`submission_bundle_digest = sha256:c2ae9448...` 零漂移），并经 Python CLI（`--verify-file`）与独立 Go `1.26.10` Witness 二进制（`verify-gate-submission`、`verify-handoff-packet`）双语言离线复验全部 `verified: true`。
  - 全部 12 处相对路径链接核验有效，`git diff --check` 零错误。
  - 未参与修改的独立只读审查者（`CT688 Independent Reviewer`）审查精确候选 commit `37737c139a74f4a65a6232d6f3e55a9ac0eda4ed`，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；所有正式 Gate 标志（`formal_contract_gate_passed`、`contract_issued`、`application_dependency_lock_passed`、`production_approved`）在仓库所有者正式批示 G1/G2 决议前保持严格 `False` / `not_executed`。
