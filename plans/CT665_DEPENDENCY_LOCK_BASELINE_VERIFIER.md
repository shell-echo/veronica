# CT665 自动化依赖锁基线预检器与 CLI（`veronica verify-lock-baseline`）

- **状态**：`accepted`
- **阶段**：阶段 D / AP00 准备（`ApplicationDependencyLockGate` 自动化只读基线预检工具，非正式 Gate 声明）
- **基线**：`46ed0936`（`main`，CT664 已合入，全仓零遗留 P3）
- **分支**：`codex/ct665-dependency-lock-baseline-verifier`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议、成熟度诚实边界）
  - `STATUS.md`、`plans/contract_foundation/AP00_APPLICATION_PLANNING.md`、`plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`
  - `pyproject.toml`、`tools/contract/requirements.lock`、`spec/contract/source_inputs/contract_closure_r36/closure_manifest.py`

## Scope（修改白名单）

1. `plans/CT665_DEPENDENCY_LOCK_BASELINE_VERIFIER.md`（本切片计划）
2. `plans/README.md`（索引 CT665）
3. `src/veronica/dependency_lock_verifier.py`（新增纯 stdlib 依赖锁基线预检与离线防篡改验真器）
4. `src/veronica/cli.py`（新增 `veronica verify-lock-baseline` 子命令，支持生成预检报告、`--require-artifacts`、`--output` 与 `--verify-file` 离线验真）
5. `tests/integration/test_dependency_lock_verifier.py`（新增双版 Python 正/负向集成单测）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT665）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`），不修改 `tools/contract/requirements.lock` 或 `spec/`。
- 不签发正式 `ContractArtifactGate` 或 `ApplicationDependencyLockGate` 通过结果（固定 `formal_gate_passed = false`、`contract_artifact_gate_passed = false`、`dependency_lock_gate_passed = false`、`production_approval = false`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` (`python3 -B`) 与 `mise exec python@3.13.16 -- python3 -B` 双版全绿执行 `tests/integration/test_dependency_lock_verifier.py`。
- 双版实跑 `veronica verify-lock-baseline --require-artifacts` 验证本机全部 9 个锁定制品（CPython 3.13.16 tarball + 8 个 wheel）SHA256 与体积全绿、跨版本 `lock_baseline_digest` 逐字节一致。
- 检查 `src/veronica/` 零 `test_*`/`unittest`/`pytest` 导入与零未锁定第三方依赖。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任何锁定制品 SHA256/体积不匹配、双版摘要漂移、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内。
- **验证与审查结论**：
  - Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_dependency_lock_verifier.py` 均为 **6/6 OK**；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入与零未锁定第三方依赖。
  - 双版实跑 `veronica verify-lock-baseline --require-artifacts` 验证本机全部 **9/9** 锁定制品（CPython `3.13.16` tarball + 8 个 wheel）SHA256 与体积全绿，跨版本 `lock_baseline_digest = sha256:b58dbb404a99296edb459a10c8a33977f7d19d0b2abde3c69fdaa9b8d614e6ee` 逐字节一致，`manifest_digest = sha256:5f8fe471...` 零漂移。
  - 独立只读审查首审检出 2 P2 + 3 P3，于提交 `9c8a76cd` 全部闭环后复审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - 本工具为只读基线预检器，不替代正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`；上述正式 Gate 仍为 `not_executed`。
