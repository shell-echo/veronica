# CT656 多租户只读受治理模块状态查询端点（`GET /v1/tenants/<t>/modules`）与并发调用压测

`accepted`（阶段 AP00/Modules→多租户只读受治理模块状态查询端点与多线程并发安全实证，非正式 Module Admission Gate、ContractArtifactGate、PlatformIntegrationGate 或生产批准声明）。承接已合入 `main`（`7b8d1c20`）的 [CT655](CT655_HANDOFF_MT_GOVERNED_MODULES_AND_P3_CLOSURE.md)，为 `GovernedModuleHost` 与 `MultiTenantPlatformRuntime` / `serve-multitenant` 新增受 `--require-hmac` + 主体头签名绑定的只读受治理模块状态列表接口 `GET /v1/tenants/<tenant_id>/modules`，并在真实多线程并发下实证跨租户隔离、每租户串行操作锁零时钟竞态与零 `500`。

## 范围与权威

- **Scope**：
  1. `src/veronica/module_host.py`：新增只读方法 `list_modules(self, *, now: int = 25) -> list`，在 `with self._lock, self.trust.frame_scope():` 内扫描 `self.modules_root` 全部受治理模块目录（拒绝符号链接、调用 `load_manifest` 防篡改校验），对已准入模块从权威 BP02 `FormalAdmissionStore` 读取当前状态并校验 `current.module_ref == self._module_ref(manifest)`，返回按 `module_dir` 排序的状态列表（`unadmitted` / `active` / `revoked` 等）。
  2. `src/veronica/tenant_runtime.py`：
     - `MultiTenantPlatformRuntime` 新增 `list_modules(caller_tenant_id, caller_principal_id, target_tenant_id)`（强制 `caller_tenant_id == target_tenant_id`、持有每租户 `op_lock` 读取只读时钟并返回含诚实成熟度标志的模块列表）；
     - `MultiTenantHandler.do_GET` 新增 `GET /v1/tenants/<tenant_id>/modules` 路由（受 `_verify_hmac_if_required('GET', b'')` 主体头绑定与 `_require_caller_headers()` 保护）。
  3. `tests/integration/test_multitenant_runtime.py`：新增 `test_multitenant_module_list_endpoint_and_concurrent_burst`，实证未签名 `401`、伪造主体头 `401`、跨租户 `403`、双租户不同生命周期状态互不污染（Tenant A `revoked`/`active` vs Tenant B `active`/`active`）以及 8 线程 `Barrier` 并发混合 `POST /invoke` + `GET /modules` 全部 `200` 且摘要一致零竞态。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`PlatformIntegrationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`7b8d1c207475c3a459cf7ba631e2371e5aea86d3`（从 `main` 切出的分支 `codex/ct656-multitenant-module-list-endpoint-and-concurrency`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT656_MULTITENANT_MODULE_LIST_AND_CONCURRENCY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/module_host.py`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_multitenant_runtime` + `test_module_host` + `test_first_loop_8_targets` — **16/16 OK**（`6.083s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **16/16 OK**（`6.065s`）。
- **独立只读审查**（候选提交 `63bd00a8a55a61964f1f3bea4847eddab2c363ed`，基线 `7b8d1c207475c3a459cf7ba631e2371e5aea86d3`）：**`P1: 0, P2: 0, P3: 0`**（PASS / APPROVE，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片为多租户原型服务补齐受治理模块只读状态查询端点与并发安全实证，不构成正式 ModuleAdmissionGate、ContractArtifactGate、PlatformIntegrationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
