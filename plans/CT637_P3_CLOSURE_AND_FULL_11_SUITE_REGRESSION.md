# CT637 CT636 P3 全量清零与全 11 套集成套件 / C4–C6 核心双版全量回归

`accepted`（阶段 AP00→低风险 P3 清零与全量集成/核心契约双版回归基线固化，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`04589e2c`）的 [CT636](CT636_MULTITENANT_FAULT_ISOLATION_AND_P3_CLOSURE.md)，一次性关闭 CT636 全部 2 项 P3，并对全部 **11 套 `tests/integration/test_*.py`**、**5 套 C4/C5/C6 核心零依赖单测** 以及 **`veronica verify-reproducible`** 执行 CPython `3.9.6` 与 `3.13.16` 双版全量回归验收。

## 范围与权威

- **Scope**：
  1. 关闭 CT636 全部 2 项 P3：
     - `src/veronica/tenant_runtime.py`：`verify_multitenant_fault_isolation` 增加 `sigkill_rc != -int(signal.SIGKILL)` 显式 fail-closed 断言，并同步更新 `WorkOrderMetadataCorruptedError` docstring 以准确覆盖 `workorder_owner.json` 与既有工单冷启 SQLite 存储完整性错误；
     - `tests/integration/test_multitenant_runtime.py`：`test_cli_verify_multitenant_fault_isolation` 增加 `self.assertEqual(report['sigkill_returncode'], -int(signal.SIGKILL))` 断言。
  2. 执行 CPython `3.9.6` 与 `3.13.16` 双版全量回归：
     - 全部 11 套 `tests/integration/test_*.py`（含 AST 零测试导入守卫）；
     - 5 套 C4/C5/C6 零第三方依赖核心测试（`shared_store_r36.test_sqlite_tx`、`shared_store_r36.test_c4_selection_integrity`、`contract_closure_r36.test_closure_manifest`、`contract_closure_r36.test_conformance_runner`、`contract_closure_r36.test_gate_preflight`）；
     - 无 `.git` 可复现验证 `veronica verify-reproducible` 双版实跑与摘要逐字节对账。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`04589e2c7d6858fae78721e498e21475f6e82fe8`（从 `main` 切出的分支 `codex/ct637-p3-closure-and-full-11-suite-regression`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT637_P3_CLOSURE_AND_FULL_11_SUITE_REGRESSION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本全量实跑全部 11 套 `tests/integration/test_*.py`、5 套 C4/C5/C6 核心单测及 `veronica verify-reproducible`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版回归失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版全量回归（CPython `3.9.6` 与 `3.13.16` 跨版本摘要逐字节一致）**：
  - 5 套 C4/C5/C6 零第三方依赖核心单测：CPython `3.9.6` **19/19 OK**（`21.380s`）、CPython `3.13.16` **19/19 OK**（`18.681s`）；
  - 全部 11 套 `tests/integration/test_*.py`（含 AST 零测试导入守卫）：CPython `3.9.6` **37/37 OK**（`38.641s`）、CPython `3.13.16` **37/37 OK**（`38.777s`）；
  - 无 `.git` `veronica verify-reproducible`：双版 `source_tree_digest_matched = true`、`evidence_bundle_digest_matched = true`，跨版本摘要完全一致：
    - `manifest_digest`（457 文件）= `sha256:bc228eb689c5c05622cc4b2f2f2d35c881d7874da5e4df306502e55f50d3ff76`
    - `source_tree_digest` = `sha256:28f39d755908feaa3f8e2a89517d86c0a9e8565b8e50d4e1095af72b93ecb7a1`
    - `evidence_bundle_digest` = `sha256:9f5b303f10cd92507c3d884d251786cf8afe925e5eec339135f60cf004708d5a`
    - `observation_digest` = `sha256:8839bd607a46ec59b20aefc058cd0011a9d06faace5aef34f71bc9595e82efa4`
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT637 Independent Reviewer`，审查 `04589e2c..70151692`）**：**PASS（`P1=0 / P2=0 / P3=0`）**，零遗留发现。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片关闭 CT636 全部 2 项 P3 并固化全 11 套集成与 C4/C5/C6 核心双版全量回归基线，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
