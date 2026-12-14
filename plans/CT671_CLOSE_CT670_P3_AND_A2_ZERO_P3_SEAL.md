# CT671 关闭 CT670 全部 2 项 P3 与方案 A2 零 P3 封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 零 P3 封板（低风险 P3 清零与 Ed25519 边界补测，非正式 Gate 声明）
- **基线**：`981f31ec`（`main`，CT670 已合入）
- **分支**：`codex/ct671-close-ct670-p3-and-a2-zero-p3-seal`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/ed25519_boundary.py`、`tests/integration/test_a2_live_uvicorn_ed25519.py`

## Scope（修改白名单）

1. `plans/CT671_CLOSE_CT670_P3_AND_A2_ZERO_P3_SEAL.md`（本切片计划）
2. `plans/README.md`（索引 CT671）
3. `src/veronica/adapters/ed25519_boundary.py`（关闭 CT670 P3-2：`verify_request` 内部对 `headers` 做大小写不敏感归一化查找，支持直接传入普通小写 `dict`）
4. `tests/integration/test_a2_live_uvicorn_ed25519.py`（关闭 CT670 P3-1：实机 TCP 全链补齐 `deprecate`/`revoke`，并新增独立小写 `dict`、时间戳超窗、篡改 body、篡改绑定头负向断言）
5. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT671）
6. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不修改 `pyproject.toml`（保持 `dependencies = []`），不改变任何正式 Gate 的 `not_executed` 状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- 裸 Apple CPython `3.9.6`、裸 CPython `3.13.16` 及隔离 A2 环境 `tools/runtime/.venv/bin/python` 三环境全绿执行 `tests/integration/test_a2_live_uvicorn_ed25519.py`。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若任一环境失败或独立审查发现未关闭问题，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏差；全部改动严格落在白名单内，`pyproject.toml` 保持 `dependencies = []`。
- **验证与审查结论**：
  - 裸 Apple CPython `3.9.6`、裸 CPython `3.13.16` 及隔离 A2 环境 `tools/runtime/.venv/bin/python` 三环境全绿（隔离 A2 实机 TCP 2/2 OK `0.489s`）；`git diff --check` 零错误。
  - 独立只读审查首审 **PASS（`P1: 0, P2: 0, P3: 0`）**，全仓达成零遗留 P3 封板。
- **剩余风险与诚实边界**：
  - 全部正式 Gate（C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`ModuleAdmissionGate`、`DeploymentQualificationGate`、`ProductionApproval`）仍保持 `not_executed`；剩余 D2（正式 C7 独立目标评估环境与签发路径）待仓库所有者确认。
