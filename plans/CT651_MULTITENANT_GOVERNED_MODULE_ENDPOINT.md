# CT651 多租户 HTTP 运行时集成受治理模块调用端点（`POST /v1/tenants/<t>/modules/<m>/{admit,invoke,revoke}`）

`accepted`（阶段 AP00/Modules→多租户 HTTP 运行时接入 B08 受治理模块生命周期与跨租户隔离实证，非正式 Module Admission Gate、Kernel Freeze 或生产批准声明）。承接已合入 `main`（`2b43deb0`）的 [CT650](CT650_MULTI_MODULE_DEPENDENCY_CLOSURE.md)，将 `GovernedModuleHost` 按租户物理隔离目录（`tenants/<tenant_id>/modules/`）集成至 `MultiTenantPlatformRuntime` 与 `serve-multitenant` HTTP 服务，新增受 `--require-hmac` + 租户/主体头签名绑定的受治理模块准入、调用与吊销端点，实证跨租户隔离、零跨租户状态污染、多模块依赖闭包与吊销联动阻断及冷启恢复。

## 范围与权威

- **Scope**：
  1. `src/veronica/tenant_runtime.py`：
     - 扩展 `MultiTenantPlatformRuntime.__init__(data_dir, *, modules_root=None)`，新增按租户隔离的 `_module_hosts` 与 `_get_or_create_module_host`（每个租户独立持有 `tenants/<tenant_id>/modules/bp02_formal_admission.sqlite` 与 `module_admission_pointers.json`，拒绝符号链接并强校验 `caller_tenant_id == target_tenant_id`）；
     - 新增 `admit_module`、`invoke_module`、`revoke_module` 三个租户作用域方法，并在 `close()` 中关闭全部 `_module_hosts`；
     - 在 `_MultiTenantMetrics` 新增零 PII 计数 `module_invocations_total`；
     - 在 `MultiTenantHandler.do_POST` 新增三个受 `--require-hmac`（含主体头签名绑定）与 `_require_caller_headers()` 保护的端点：
       - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/admit`
       - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/invoke`
       - `POST /v1/tenants/<tenant_id>/modules/<module_dir>/revoke`
     - 将不存在模块目录的 `FileNotFoundError` 映射为 HTTP `404`（不破坏既有 `401`/`403`/`400`/`500` 异常映射）。
  2. `tests/integration/test_multitenant_runtime.py`：新增 `test_multitenant_governed_module_endpoints_isolation_and_revocation`，在真实 `--require-hmac` HTTP 服务上实证：
     - 未签名 `401`、伪造主体头 `401`、跨租户调用 `403`、不存在模块 `404`；
     - Tenant A 未准入调用被 `403` 阻断，依赖未就绪时准入 `audit_summary_module` 被 `403` 阻断；
     - Tenant A 先后准入 `echo_governed_module` 与 `audit_summary_module` 并成功调用（HTTP `200` + `response_digest`），同时 Tenant B 仍未准入（HTTP `403`，零跨租户状态泄漏）；
     - Tenant B 独立准入并调用成功，随后 Tenant A 吊销 `echo_governed_module`：Tenant A 调用 `echo_governed_module` 与 `audit_summary_module` 立即 fail-closed 阻断（HTTP `400` `formal-lifecycle-state-blocked`），而 Tenant B 仍正常返回 HTTP `200`；
     - 关服冷启恢复后，Tenant B 仍可调用、Tenant A 仍保持吊销阻断，且 `/metrics` 正确统计 `module_invocations_total` 且零租户/主体 PII 泄漏。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `Module Admission Gate`、`ContractArtifactGate`、`Kernel Freeze` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`2b43deb0aa5064de4ca2120271e1b4300cf02097`（从 `main` 切出的分支 `codex/ct651-multitenant-governed-module-endpoint`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT651_MULTITENANT_GOVERNED_MODULE_ENDPOINT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.integration.test_multitenant_runtime tests.integration.test_module_host tests.integration.test_first_loop_8_targets` — **15/15 OK**（`5.790s`），`git diff --check` 通过。
- **Python 3.13.16**：`PYTHONPATH=src:spec/contract/source_inputs mise exec python@3.13.16 -- python3 -B -m unittest tests.integration.test_multitenant_runtime tests.integration.test_module_host tests.integration.test_first_loop_8_targets` — **15/15 OK**（`6.014s`）。
- **独立只读审查**：
  - 首审（候选 `6320e384`）：发现 P1=1（`do_GET` 误重复模块路由绕过 HMAC）、P2=2（并发时钟推进顺序竞态、损坏 `.module_clock.json` 误返 `400`）、P3=2；已全部修复于候选 `11a533a205e5195ceaed9c6c626179fb47917ea9`。
  - 终审（候选 `11a533a205e5195ceaed9c6c626179fb47917ea9`，基线 `2b43deb0aa5064de4ca2120271e1b4300cf02097`）：**`P1: 0, P2: 0, P3: 0`**（APPROVED，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片实证多租户 HTTP 运行时集成受治理模块端点与跨租户物理隔离，不构成正式 Module Admission Gate、PlatformIntegrationGate、Kernel Freeze 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
