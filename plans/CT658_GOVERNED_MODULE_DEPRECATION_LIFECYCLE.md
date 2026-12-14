# CT658 受治理模块 `deprecated` 生命周期阶段与优雅下线支持（`POST /v1/tenants/<t>/modules/<m>/deprecate`）

`accepted`（阶段 AP00/Modules→补齐真实 B08 `FormalAdmissionStore` 完整单调状态机 `admitted -> active -> deprecated -> revoked`，非正式 ModuleAdmissionGate、ContractArtifactGate、PlatformIntegrationGate 或生产批准声明）。承接已合入 `main`（`e002bce6`）的 [CT657](CT657_DOCKER_MODULE_LIST_VERIFY_AND_DOCS.md)，新增 `GovernedModuleHost.deprecate_module` 与多租户 HTTP 端点 `POST /v1/tenants/<tenant_id>/modules/<module_dir>/deprecate`，实证完整单调生命周期与阻断回退不变量。

## 范围与权威

- **Scope**：
  1. `src/veronica/module_host.py`：新增 `GovernedModuleHost.deprecate_module(self, module_dir_name: str, *, now: int = 28) -> dict`，读取 BP02 当前权威记录并强校验 `current.module_ref == self._module_ref(manifest)`（防止篡改指针跨模块误弃用，抛 `ValueError('module-deprecate-pointer-mismatch')`），向 `FormalAdmissionStore.transition_formal_lifecycle` 提交 `target_state='deprecated'` 并原子更新指针文件。
  2. `src/veronica/tenant_runtime.py`：
     - `MultiTenantPlatformRuntime` 新增 `deprecate_module(caller_tenant_id, caller_principal_id, target_tenant_id, module_dir_name)`（持有每租户 `op_lock`、推进持久化单调逻辑时钟、调用 `host.deprecate_module`）；
     - `MultiTenantHandler.do_POST` 将模块动作扩展为 `('admit', 'deprecate', 'invoke', 'revoke')`（仅限 `POST`，受 `--require-hmac` + 主体头签名绑定与跨租户 `403` 保护）。
  3. `tests/integration/test_module_host.py` 与 `tests/integration/test_multitenant_runtime.py`：实证 `unadmitted -> active -> deprecated -> revoked` 全单调生命周期：`deprecated` 在 `GET /v1/tenants/<t>/modules` 准确可见、阻断依赖该模块的新准入（`403` `module-dependency-not-active`）、阻断直接/级联调用（`400` `formal-lifecycle-state-blocked`）、允许有序迁移至 `revoked`、阻断 `revoked -> deprecated` 逆向回退（`400`），且 `GET .../deprecate` 返回 `404`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`PlatformIntegrationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`e002bce65acbae535d2a3f80790505c34aaa206f`（从 `main` 切出的分支 `codex/ct658-governed-module-deprecation-lifecycle`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT658_GOVERNED_MODULE_DEPRECATION_LIFECYCLE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/module_host.py`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_module_host.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_module_host`、`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_module_host` + `test_multitenant_runtime` + `test_first_loop_8_targets` — **17/17 OK**（`6.210s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **17/17 OK**（`6.336s`）。
- **独立只读审查**（候选提交 `e1930cf34cdc38afde10c56278b9dd0cc844c8cc`，基线 `e002bce65acbae535d2a3f80790505c34aaa206f`）：**`P1: 0, P2: 0, P3: 0`**（APPROVE，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片补齐原型宿主与多租户 HTTP 服务的 B08 `deprecated` 生命周期阶段，不构成正式 ModuleAdmissionGate、ContractArtifactGate、PlatformIntegrationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
