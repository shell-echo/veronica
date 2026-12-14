# CT666 方案 A2 拍板登记与三平台完整传递依赖候选锁（`tools/runtime/requirements.a2.lock.json`）及校验器

- **状态**：`accepted`
- **阶段**：阶段 D / AP00 准备（记录仓库所有者 D1=A2、D3=三平台全覆盖拍板决定，生成三平台完整传递依赖候选锁并扩展依赖锁基线校验器；非正式 `ApplicationDependencyLockGate` 通过声明）
- **基线**：`1cc1ad2f`（`main`，CT665 已合入，全仓零遗留 P3）
- **分支**：`codex/ct666-a2-triplatform-candidate-lock`
- **适用权威输入**：
  - 根 `AGENTS.md`（外部依赖与协议：版本锁定、许可证、来源、安全、升级与供应链审查）
  - 仓库所有者明确拍板决定：`D1 = 方案 A2（最小审计 ASGI + 独立 SQLite WAL：uvicorn + starlette + httpx + cryptography，严格隔离在 src/veronica/adapters/）`，`D3 = 三平台全覆盖（linux/amd64 + linux/arm64 + darwin/arm64）`
  - `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`、`plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`

## Scope（修改白名单）

1. `plans/CT666_A2_TRIPLATFORM_CANDIDATE_LOCK.md`（本切片计划）
2. `plans/README.md`（索引 CT666）
3. `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`（在决策表 D1/D3 登记仓库所有者拍板结论，保持 D2 与所有正式 Gate 为待签发/`not_executed`）
4. `plans/contract_foundation/AP00_APPLICATION_PLANNING.md`（同步 D1=A2、D3=三平台选型登记与 `tools/runtime/requirements.a2.lock.json` 入口）
5. `tools/runtime/requirements.a2.lock.json`（新增方案 A2 在 CPython `3.13` 下的 13 个直接+传递包三平台完整 SHA256/体积/许可证/来源候选锁，显式标记 `lock_status = "candidate_locked_pending_gate"` 与 `application_dependency_lock_passed = false`）
6. `src/veronica/dependency_lock_verifier.py`（新增纯 stdlib `verify_runtime_candidate_lock` 校验器，fail-closed 校验三平台覆盖矩阵、直接+传递依赖闭包、允许许可证集合、64-hex SHA256/体积及诚实成熟度标志）
7. `src/veronica/cli.py`（为 `veronica verify-lock-baseline` 增加 `--runtime-lock` 可选校验入口）
8. `tests/integration/test_dependency_lock_verifier.py`（新增三平台候选锁正/负向双版集成测试）
9. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT666）
10. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 暂不修改 `pyproject.toml`（保持 `dependencies = []` 直至 A2 `adapters/` 隔离层落地并通过正式依赖准入，不引入未锁定或未验收的运行时依赖）。
- 不签发正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`ApplicationBaselineGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_dependency_lock_verifier.py` 全绿。
- 双版实跑 `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json` 跨版本摘要逐字节一致。
- 检查 `pyproject.toml` 仍为 `dependencies = []`，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若任何 PyPI wheel 缺失三平台覆盖、出现未审查 copyleft 许可证、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`。
- **验证与审查结论**：
  - Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_dependency_lock_verifier.py` 均为 **7/7 OK**；`git diff --check` 零错误；`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - 双版实跑 `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json` 跨版本摘要逐字节一致（`lock_baseline_digest = sha256:b58dbb40...`，`runtime_lock_summary_digest = sha256:8e2bdcb9...`，13/13 包、3/3 平台全覆盖、零 GPL/LGPL）。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**。
- **剩余风险与诚实边界**：
  - `tools/runtime/requirements.a2.lock.json` 为 `candidate_locked_pending_gate` 候选锁，不替代正式 `ApplicationDependencyLockGate` 或 C7 `ContractArtifactGate` 签发；D2（正式 C7 目标评估环境与独立执行者）仍保持 `pending_owner_decision`。
