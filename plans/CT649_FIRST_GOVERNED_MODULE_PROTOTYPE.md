# CT649 `modules/` 首个受治理可插拔业务模块原型（`echo_governed_module`）与 B08 `FormalAdmissionStore` 生命周期闭环

`accepted`（阶段 AP00/Modules→首个受治理可插拔模块原型与真实 B08 准入/激活/吊销闭环，非正式 Module Admission Gate、Kernel Freeze 或生产批准声明）。承接已合入 `main`（`f2cdd8d4`）的 [CT648](CT648_P3_CLOSURE_AND_FINAL_ZERO_P3_SEAL.md)，按根 `AGENTS.md` 建立顶层 `modules/` 生命周期目录与首个纯标准库可插拔模块 `modules/echo_governed_module/`，并交付 `src/veronica/module_host.py`（直接消费真实 r36 B08 `FormalAdmissionStore` 独立 SQLite 库与三项零 writer 消费守卫）及 `veronica verify-module-lifecycle` CLI，接入双版 CI。

## 范围与权威

- **Scope**：
  1. `modules/README.md`：明确 `modules/` 遵循 Blueprint → Contract → Application → Module 权威顺序与原型诚实边界。
  2. `modules/echo_governed_module/`：
     - `module.py`：纯标准库、零网络、零磁盘写入的确定性模块入口 `handle(payload: dict) -> dict`；
     - `manifest.json`：声明 `module_id`、`version`、`entrypoint`、`entrypoint_sha256`、`capabilities`、`dependency_ids`、`prototype_only: true` 与 canonical `manifest_digest`。
  3. `src/veronica/module_host.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - `GovernedModuleHost`：持有独立 BP02 `FormalAdmissionStore`（`bp02_formal_admission.sqlite`）与 `LocalHmacTrustRuntime` `frame_scope()`，实现防符号链接与防路径穿越的 `load_manifest`（校验 `manifest_digest` 与 `entrypoint_sha256`）、`admit_and_activate`（提交 `IssueFormalAdmissionCommand` + `TransitionFormalLifecycleCommand(active)`）、`revoke_module`（提交 `TransitionFormalLifecycleCommand(revoked)`）及 `invoke_module`（每次调用前强消费 B08 `verify_formal_admission_consumption`、`verify_formal_lifecycle_consumption(required_states=('active',))` 与 `verify_formal_activation_set_consumption`，未准入/已吊销/篡改全部 fail-closed）；
     - `verify_module_lifecycle_prototype(repo_root, data_dir)`：端到端实证未准入拒收 → 准入激活调用成功 → 冷启重开 `bp02_formal_admission.sqlite` 恢复调用摘要一致 → 吊销后立即拦截，内嵌诚实负向成熟度标志（含 `module_formally_admitted_for_production: False`）。
  4. `src/veronica/cli.py`：新增 `veronica verify-module-lifecycle --data-dir <dir> [--repo-root ...] [--output ...]`。
  5. `tests/integration/test_module_host.py` 与 `.github/workflows/veronica-ci.yml`：补齐双版集成测试（含 CLI、冷启恢复、吊销阻断、`manifest.json` 篡改、`module.py` 篡改、符号链接拦截、非空 `data_dir` fail-closed）并接入双版 CI。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`Kernel Freeze` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`f2cdd8d45f8ca1ecb16a5e157fcad553d2e9f14b`（从 `main` 切出的分支 `codex/ct649-first-governed-module-prototype`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT649_FIRST_GOVERNED_MODULE_PROTOTYPE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `modules/README.md`
  - `modules/echo_governed_module/module.py`
  - `modules/echo_governed_module/manifest.json`
  - `src/veronica/module_host.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_module_host.py`
  - `.github/workflows/veronica-ci.yml`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets` — **6/6 OK**（`1.201s`）；
  - `mise` CPython `3.13.16`：同套件 — **6/6 OK**（`1.079s`）；
  - 跨版本逐字节一致：`module_lifecycle_report_digest = sha256:63658902d7da921a1415d5ffd922237b585170227a53fa37a9025a3836cb7be9`、`response_digest = sha256:878938cec3f3d5cc0ee65cc14b5fe752b7b689285228ed986581c8ea37c7a796`。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT649 Independent Reviewer`，审查 `f2cdd8d4..dd1739c3`）**：**PASS（`P1=0 / P2=0 / P3=2`）**，独立双版复跑均 **6/6 OK**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`src/veronica/module_host.py` `admit_and_activate` 在引入依赖解析前显式校验 `manifest.get('dependency_ids') == []`（或实现真实多模块依赖闭包与 3-color DFS 环检测）。
  - **P3-2**：`revoke_module` 读取 `current` 后显式断言 `current.module_ref == self._module_ref(manifest)`，防止篡改指针文件跨模块误吊销。
- **剩余风险**：本切片建立 `modules/` 首个受治理可插拔模块原型并实证 B08 `FormalAdmissionStore` 生命周期闭环，不构成正式 Module Admission Gate、Kernel Freeze 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
