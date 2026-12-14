# CT631 参数化多租户 / 多工单动态运行时（`MultiTenantPlatformRuntime`）与跨租户并发隔离/冷启恢复实证

`accepted`（阶段 AP00→多租户/多工单真实参数化运行时演进，非正式 Gate/部署资格/生产批准声明）。承接已合入 `main`（`c12a3f08`）的 [CT630](CT630_DOCS_NAV_ALIGNMENT_P3_AND_FULL_REGRESSION.md)，打破单固定 Fixture 限制：将 `FirstLoopPlatformRuntime` 扩展支持参数化 `(tenant_identity, principal_identity, work_order_identity)`（完全向后兼容），交付多租户/多工单动态编排运行时与 HTTP Adapter `src/veronica/tenant_runtime.py` 及 `veronica serve-multitenant` / `veronica verify-multitenant` CLI，在真实子进程 HTTP 服务上实证多租户多工单并发交错执行、跨租户/跨主体 `403` 强隔离、非法标识防穿越 `400`、每工单 17 独立 SQLite 库物理隔离与 `SIGTERM` 冷启全量恢复。

## 范围与权威

- **Scope**：
  1. `src/veronica/first_loop_runtime.py`：为 `FirstLoopPlatformRuntime.__init__` 增加向后兼容的可选参数 `tenant_identity='tenant-1'`、`principal_identity='principal-1'`、`business_application_identity='biz-app-1'`、`client_application_identity='client-app-1'`（默认行为与摘要 100% 不变），并将 `other_data_lineage` 显式构造为与当前租户不同的异租户标识（防止 `tenant_identity == 'tenant-2'` 时负向跨租户测试失效）。
  2. 新增 `src/veronica/tenant_runtime.py`（零未锁第三方依赖、零 `test_*`/`unittest` 导入）：
     - 严格标识校验（`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z`，拒绝路径穿越、通配符与控制字符）；
     - `MultiTenantPlatformRuntime(data_dir)`：按 `tenants/<tenant_id>/workorders/<work_order_id>/` 物理分目录管理每个工单的 17 个独立 SQLite 权威库；基于持久权威状态记录/校验 `(tenant_id, principal_id, work_order_id)` 归属；对跨租户与跨主体读写执行 fail-closed 拒绝（`PermissionError` → HTTP `403`）；支持多工单并发读写与冷启自动重发现；
     - `serve_multitenant_http(data_dir, *, host, port)`：基于 `_VeronicaThreadingHTTPServer` 提供多租户 REST 接口（`GET /health`、`GET /v1/tenants/<tenant_id>/workorders`、`POST /v1/tenants/<tenant_id>/workorders/<work_order_id>/run`、`GET /v1/tenants/<tenant_id>/workorders/<work_order_id>/observation`，强制校验 `X-Veronica-Tenant-Id` 与 `X-Veronica-Principal-Id` 请求头）；
     - `verify_multitenant_isolation(data_dir, *, python_executable=None)`：真实子进程端到端实证 2 租户 × 2 工单（4 工单并发 `Barrier` 执行、68 个独立 SQLite 库）、跨租户/跨主体 `403`、非法标识 `400`、`SIGTERM` 退出码 `0` 与冷启全量摘要一致恢复，固化全部 5 项诚实负向成熟度标志。
  3. 更新 `src/veronica/cli.py` 新增 `veronica serve-multitenant` 与 `veronica verify-multitenant` 子命令。
  4. 新增 `tests/integration/test_multitenant_runtime.py`，接入 `.github/workflows/veronica-ci.yml` 并更新 `docs/DEPLOYMENT_PROTOTYPE.md`。
- **Non-goals**：不修改 `spec/contract/source_inputs/`；不引入未锁第三方依赖；不改变既有 `FirstLoopPlatformRuntime` 默认摘要或单固定 Fixture 8 靶接口；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c12a3f08ca8dd99555a15a7ec99885bda12e66be`（从 `main` 切出的分支 `codex/ct631-multitenant-dynamic-runtime`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT631_MULTITENANT_DYNAMIC_RUNTIME.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/first_loop_runtime.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/cli.py`
  - `tests/integration/test_multitenant_runtime.py`
  - `.github/workflows/veronica-ci.yml`
  - `docs/DEPLOYMENT_PROTOTYPE.md`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets`（含 AST 零测试导入守卫）、`tests.integration.test_reproducible_no_git`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、误改 `spec/contract/source_inputs/`、引入未锁第三方依赖、`src/veronica/` 导入 `test_*`/`unittest`、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **CPython `3.9.6`**（`python3 -B`）：`tests.integration.test_multitenant_runtime` + `tests.integration.test_first_loop_8_targets` + `tests.integration.test_reproducible_no_git` **9/9 OK**（`4.41s`；2 租户 × 2 工单并发 `Barrier` 执行、68 个独立 SQLite 库、4 个独立 `observation_digest`、缺头 `401`、跨租户/跨主体 `403`、非法标识 `400`、`workorder_owner.json` 篡改 fail-closed、`SIGTERM` 退出码 `[0, 0]` 与冷启全量摘要一致恢复），`git diff --check` 退出码 `0`。
- **CPython `3.13.16`**（`mise exec python@3.13.16 -- python3 -B`）：上述全套 **9/9 OK**（`3.50s`）。
- **独立只读审查**（精确候选提交 `e855926ee02ae4f707894fb4d393630bbc720b3b`）：**通过（P1=0, P2=0, P3=3）**；`spec/contract/source_inputs/` 零改动、AST 零测试导入与零未锁第三方依赖全绿、原子元数据封签与并发锁序全绿。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：
  1. 本切片将 AP00 原型扩展为参数化多租户/多工单动态运行时并实证跨租户并发隔离与冷启恢复，不构成正式 `ContractArtifactGate` 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
  2. 记录 3 项低风险 P3 待后续迭代顺带吸收：P3-1（`_discover_existing()` 显式拒绝符号链接目录）；P3-2（惰性重开元数据篡改校验失败采用独立异常映射 HTTP `500` 而非 `400`）；P3-3（`verify_multitenant_isolation` 子进程兜底清理改用 `except BaseException:` 覆盖 `KeyboardInterrupt`）。
