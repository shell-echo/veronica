# CT641 多租户工单级防篡改审计快照接口（`GET /v1/tenants/<t>/workorders/<w>/audit`）与离线验真

`accepted`（阶段 AP00→多租户运行时可审计性与防篡改快照导出，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`a8ddd423`）的 [CT640](CT640_P3_CLOSURE_AND_C6_C7_REVERIFY.md)，为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增只读工单级防篡改审计快照接口 `GET /v1/tenants/<tenant_id>/workorders/<wo_id>/audit` 及离线验真器 `verify_audit_snapshot`，在严格租户/主体隔离（`401`/`403`/`404`）与强制 HMAC 保护下导出绑定 17 个独立 SQLite 权威库 SHA256、`workorder_owner.json` 归属摘要及 B18 观测摘要的确定性审计快照。

## 范围与权威

- **Scope**：
  1. `src/veronica/tenant_runtime.py`：
     - 新增常量 `WORKORDER_AUDIT_SNAPSHOT_FORMAT = 'veronica-ap00-workorder-audit-snapshot-v1'`；
     - 为 `MultiTenantPlatformRuntime` 新增只读方法 `get_audit_snapshot(caller_tenant_id, caller_principal_id, target_tenant_id, work_order_id)`：复核归属元数据 `owner_digest`、派生实时 B18 `observation_digest`、逐库计算 17 个 `.sqlite` 权威库 SHA256（拒绝符号链接并强校验 17 库完整）、嵌入诚实负向成熟度标志并生成 `audit_snapshot_digest`；
     - 在 `MultiTenantHandler.do_GET` 挂载 `GET /v1/tenants/<tenant_id>/workorders/<wo_id>/audit`（受 `--require-hmac` 与调用方主体头强制校验保护）；
     - 新增离线防篡改验真函数 `verify_audit_snapshot(snapshot)`（校验格式、64-hex 摘要、17 库映射、canonical 摘要防篡改与全部 5 项负向成熟度标志及 `8600`/`not_executed`）。
  2. `tests/integration/test_multitenant_runtime.py`：新增 `test_multitenant_audit_snapshot_isolation_and_anti_tamper`（覆盖强制 HMAC 签名读 `200`、跨租户 `403`、跨主体 `403`、伪造主体头 `401`、未签名 `401`、不存在工单 `404`、重复读确定性以及 `verify_audit_snapshot` 篡改/伪造成熟度/库数量缺失 fail-closed）。
  3. `docs/DEPLOYMENT_PROTOTYPE.md`：补充 `/audit` 审计快照接口说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`a8ddd4239bdb7b9584408cd69bd5a0ec252c3cd0`（从 `main` 切出的分支 `codex/ct641-workorder-audit-snapshot-endpoint`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT641_WORKORDER_AUDIT_SNAPSHOT_ENDPOINT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败、或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版 Python 集成测试 + AST 守卫**：
  - Apple CPython `3.9.6`：`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets` — **10/10 OK**（`5.435s`）；
  - `mise` CPython `3.13.16`：同套件 — **10/10 OK**（`5.556s`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT641 Independent Reviewer`，审查 `a8ddd423..b254d623`）**：**PASS（`P1=0 / P2=0 / P3=2`）**。

## 偏差与剩余风险

- **偏差**：无。
- **独立审查遗留 P3（留待后续切片收口）**：
  - **P3-1**：`get_audit_snapshot` 将 `meta`、`derive_work_order_observation()` 与 17 库哈希包裹在 `with rt._lock:` 内防止并发写偏斜，并校验 `meta['principal_id'] == rt.principal_identity` 及精确 17 库文件名集合。
  - **P3-2**：`verify_audit_snapshot` 校验精确 17 库文件名集合、`type(original_parents_open) is int` 与 `owner_digest` 复算，并在单测补齐 `.sqlite` 符号链接/缺失返回 HTTP `500` 用例。
- **剩余风险**：本切片为多租户原型提供工单级防篡改审计快照与离线验真能力，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
