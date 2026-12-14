# CT650 多模块依赖闭包与激活集吊销联动阻断实证（`modules/audit_summary_module/`）及 CT649 P3 清零

`accepted`（阶段 AP00/Modules→多模块 B08 激活集依赖闭包实证与低风险 P3 清零，非正式 Module Admission Gate、Kernel Freeze 或生产批准声明）。承接已合入 `main`（`945e0355`）的 [CT649](CT649_FIRST_GOVERNED_MODULE_PROTOTYPE.md)，一次性关闭 CT649 全部 2 项 P3，新增第二个声明依赖 `echo-governed-module` 的受治理原型模块 `modules/audit_summary_module/`，并在 `src/veronica/module_host.py` 中实现基于真实 BP02 `FormalAdmissionStore` 的多模块依赖解析、传递闭包激活集校验与下游吊销联动阻断。

## 范围与权威

- **Scope**：
  1. 新增 `modules/audit_summary_module/`（`module.py` + `manifest.json`，声明 `dependency_ids: ['echo-governed-module']`，带 `manifest_digest` 与 `entrypoint_sha256`）并更新 `modules/README.md`。
  2. `src/veronica/module_host.py`（关闭 CT649 P3-1 & P3-2）：
     - `load_manifest` 强校验 `dependency_ids` 为去重合法模块标识列表（禁止自依赖）；
     - `admit_and_activate` 按 `manifest['dependency_ids']` 解析每个依赖模块的权威 BP02 当前记录并校验其处于 `active` 态，组装真实 `dependency_refs` 写入 `IssueFormalAdmissionCommand`（缺失或非活跃依赖 fail-closed 抛 `PermissionError('module-dependency-not-active:...')`）；
     - `revoke_module` 读取 `current` 后强校验 `current.module_ref == self._module_ref(manifest)`（防止篡改指针文件跨模块误吊销，抛 `ValueError('module-revoke-pointer-mismatch')`）；
     - `invoke_module` 沿 `dependency_refs` 递归收集传递闭包全部权威记录并整体传入 `fa.verify_formal_activation_set_consumption`，确保任一依赖被吊销后上游模块立即 fail-closed 阻断。
  3. `tests/integration/test_module_host.py`：新增 `test_multi_module_dependency_closure_and_cascading_revocation`，覆盖依赖未就绪拒准入、两模块先后准入激活调用、冷启恢复一致、篡改指针误吊销阻断、以及吊销下游 `echo-governed-module` 后上游 `audit-summary-module` 立即被 B08 守卫阻断。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`Kernel Freeze` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`945e0355b5c13ce1e18f09aca19916f8c11187d8`（从 `main` 切出的分支 `codex/ct650-multi-module-dependency-closure-and-p3-closure`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT650_MULTI_MODULE_DEPENDENCY_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `modules/README.md`
  - `modules/audit_summary_module/module.py`
  - `modules/audit_summary_module/manifest.json`
  - `src/veronica/module_host.py`
  - `tests/integration/test_module_host.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_module_host tests.integration.test_first_loop_8_targets` — **7/7 OK**（`0.855s`），`git diff --check` 通过。
- **Python 3.13.16**：`PYTHONPATH=src:spec/contract/source_inputs mise exec python@3.13.16 -- python3 -B -m unittest tests.integration.test_module_host tests.integration.test_first_loop_8_targets` — **7/7 OK**（`0.934s`），跨版本 `module_lifecycle_report_digest`（`sha256:63658902...`）与 `response_digest`（`sha256:878938ce...`）逐字节一致。
- **独立只读审查**（候选提交 `4da7b5c4bb00887b27b01d80eeb7bf9be82394bb`，基线 `945e0355b5c13ce1e18f09aca19916f8c11187d8`）：**`P1: 0, P2: 0, P3: 0`**（Approve，无阻塞项、零 P3 遗留）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片实证多模块 B08 激活集依赖闭包与吊销联动阻断并关闭 CT649 全部 2 项 P3，不构成正式 Module Admission Gate、Kernel Freeze 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
