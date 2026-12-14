# CT668 CI 接入依赖锁基线与 ASGI 隔离层测试及全 14 套集成 / 5 套核心双版全量回归封板

- **状态**：`in_progress`
- **阶段**：阶段 D / AP00 / 方案 A2 工程封板（CI 双版流水线补全 + 全 14 套集成 / 5 套核心 + 无 `.git` 复现 + 依赖锁预检双版回归，非正式 Gate 声明）
- **基线**：`b2eeb867`（`main`，CT667 已合入，全仓零遗留 P3）
- **分支**：`codex/ct668-ci-lock-baseline-and-full-regression`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `.github/workflows/veronica-ci.yml`
  - `tools/runtime/requirements.a2.lock.json`、`src/veronica/dependency_lock_verifier.py`、`src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT668_CI_LOCK_BASELINE_AND_FULL_REGRESSION.md`（本切片计划）
2. `plans/README.md`（索引 CT668）
3. `.github/workflows/veronica-ci.yml`（双版 `verify` job 补齐 `tests.integration.test_dependency_lock_verifier`、`tests.integration.test_asgi_adapter` 及 `veronica verify-lock-baseline --runtime-lock tools/runtime/requirements.a2.lock.json` 步骤）
4. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT668）
5. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `src/`、`tests/`、`spec/`、`modules/`、`pyproject.toml` 或 `tools/runtime/requirements.a2.lock.json`。
- 不签发任何正式 Gate（`ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval` 均保持 `not_executed`）。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版全量实跑：
  1. 5 套核心 C4/C5/C6/C7 单元测试（`19/19 OK`）；
  2. 全 14 套 AP00/Modules/Lock/ASGI 集成测试（`58/58 OK`）；
  3. `veronica verify-reproducible`（跨版本 `tree_digest` 与 `evidence_bundle_digest` 逐字节一致）；
  4. `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json`（跨版本摘要逐字节一致）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任一双版套件失败、跨版本摘要漂移、或独立审查发现未关闭 P1/P2，立即停止排查。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 待执行与独立审查后如实记录。
