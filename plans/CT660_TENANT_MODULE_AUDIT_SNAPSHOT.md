# CT660 租户级受治理模块防篡改审计快照接口（`GET /v1/tenants/<t>/modules/audit`）与离线验真

`accepted`（阶段 AP00/Modules→多租户受治理模块可审计性与防篡改审计快照导出，非正式 ModuleAdmissionGate、ContractArtifactGate、PlatformIntegrationGate 或生产批准声明）。承接已合入 `main`（`f8c8fbb2`）的 [CT659](CT659_DOCS_SYNC_AND_FULL_REGRESSION_SEAL.md)，复用工单级 `/audit` 范式，为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增只读租户级受治理模块防篡改审计快照端点 `GET /v1/tenants/<tenant_id>/modules/audit` 与离线验真器 `verify_module_audit_snapshot`。

## 范围与权威

- **Scope**：
  1. `src/veronica/tenant_runtime.py`：
     - 新增常量 `MODULE_AUDIT_SNAPSHOT_FORMAT = 'veronica-ap00-module-audit-snapshot-v1'`；
     - 在 `MultiTenantPlatformRuntime` 新增 `get_module_audit_snapshot(caller_tenant_id, caller_principal_id, target_tenant_id)`：在每租户 `op_lock` 下原子调用 `host.list_modules(now=now)`、计算 `bp02_formal_admission.sqlite` 与 `module_admission_pointers.json` SHA-256（拒绝符号链接或缺失库，抛出 `WorkOrderMetadataCorruptedError` 映射 HTTP `500`），绑定诚实成熟度标志并产出 canonical `module_audit_snapshot_digest`；
     - 新增离线防篡改验真函数 `verify_module_audit_snapshot(snapshot)`（强校验格式、租户/主体标识、canonical 摘要、`bp02_store_sha256`、`pointer_index_sha256`、`module_count` 与全部 5 项负向成熟度标志及 `int` `8600`/`not_executed`）；
     - 在 `MultiTenantHandler.do_GET` 新增受 `--require-hmac` + 主体头签名绑定与 `_require_caller_headers()` 保护的 `GET /v1/tenants/<tenant_id>/modules/audit` 路由。
  2. `tests/integration/test_multitenant_runtime.py`：新增 `test_multitenant_module_audit_snapshot_endpoint_and_offline_verify`，覆盖重复读确定性、双租户状态独立快照、未签名/伪造主体头 `401`、跨租户 `403`、符号链接 SQLite 库返回 HTTP `500` 以及离线防篡改全部负向断言。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`Dockerfile`、`compose*.yaml`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ModuleAdmissionGate`、`ContractArtifactGate`、`PlatformIntegrationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`f8c8fbb29e28c79f49ddb9f186c2b841d2928473`（从 `main` 切出的分支 `codex/ct660-tenant-module-audit-snapshot`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT660_TENANT_MODULE_AUDIT_SNAPSHOT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_multitenant_runtime.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_module_host`、`tests.integration.test_first_loop_8_targets`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **Python 3.9.6**：`tests.integration.test_multitenant_runtime` + `test_module_host` + `test_first_loop_8_targets` — **18/18 OK**（`6.109s`），`git diff --check` 通过。
- **Python 3.13.16**：同三套测试 **18/18 OK**（`6.285s`）。
- **独立只读审查**：
  - 首审（候选 `fd70fbb4`）：发现 P2=1（冷启构造 `GovernedModuleHost` 前需前置拦截 `bp02_formal_admission.sqlite` 与指针文件符号链接防悬空逃逸建库）与 P3=2（复用 `_is_valid_sha256_digest`、显式拒绝缺失 `pointer_index_sha256` 键）；已全部修复于候选 `ea0023f282d5b821052ca2430d9d50de9b03476f`。
  - 终审（候选 `ea0023f282d5b821052ca2430d9d50de9b03476f`，基线 `f8c8fbb29e28c79f49ddb9f186c2b841d2928473`）：**`P1: 0, P2: 0, P3: 0`**（PASS，全仓零遗留 P3）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片为多租户原型服务补齐受治理模块防篡改审计快照与离线验真能力，不构成正式 ModuleAdmissionGate、ContractArtifactGate、PlatformIntegrationGate 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
