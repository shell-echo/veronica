# CT644 多租户只读结构化运维指标接口（`GET /metrics`）与零跨租户 PII 泄漏双版验真

`accepted`（阶段 AP00→多租户运行时可观测性与零敏感信息泄漏运维指标，非正式 Gate/冻结/生产批准声明）。承接已合入 `main`（`595ca041`）的 [CT643](CT643_P3_CLOSURE_FULL_REGRESSION_AND_LIVE_CHAIN.md)，为 `MultiTenantPlatformRuntime` 与 `serve-multitenant` 新增线程安全只读结构化运维指标接口 `GET /metrics`（`format: veronica-ap00-multitenant-metrics-v1`），在 `--require-hmac` 模式下强制 HMAC-SHA256 验签（未签名/重放返回 `401`），仅输出聚合计数与诚实成熟度标志，绝不暴露任何租户、主体或工单标识。

## 范围与权威

- **Scope**：
  1. `src/veronica/tenant_runtime.py`：
     - 新增常量 `MULTITENANT_METRICS_FORMAT = 'veronica-ap00-multitenant-metrics-v1'`；
     - 为 `MultiTenantPlatformRuntime` 新增只读 `runtime_counts()`（线程安全返回 `tenant_count`、`work_order_count`、`loaded_runtime_count`）；
     - 新增线程安全 `_MultiTenantMetrics` 计数器（`requests_total`、`requests_by_status`、`auth_rejections_401`、`isolation_rejections_403`、`integrity_errors_500`、`work_order_runs_total`、`audit_snapshots_total`、`uptime_seconds`）；
     - 在 `MultiTenantHandler._send_json` 统一记账，在 `do_GET` 新增 `GET /metrics`（`--require-hmac` 下强制 HMAC-SHA256 验签，无需租户头；零跨租户 PII 泄漏，内嵌 `_honest_maturity()`）。
  2. `tests/integration/test_multitenant_runtime.py`：新增 `test_multitenant_metrics_endpoint_counts_and_hmac_guard`，覆盖未签名 `401`、签名读 `200`、精确状态码/业务计数、防重放 `401`、诚实负向成熟度标志及严格零租户/主体/工单标识泄漏断言。
  3. `docs/DEPLOYMENT_PROTOTYPE.md`：补充 `GET /metrics` 运维指标端点说明。
- **Non-goals**：不修改 `spec/contract/source_inputs/`、`pyproject.toml` 或锁文件；不引入未锁第三方依赖；不声称正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval` 已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`595ca0417380ce60902b89f554bc76b756386d72`（从 `main` 切出的分支 `codex/ct644-multitenant-metrics-endpoint`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT644_MULTITENANT_METRICS_ENDPOINT.md`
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
  - Apple CPython `3.9.6`：`tests.integration.test_multitenant_runtime`、`tests.integration.test_first_loop_8_targets` — **11/11 OK**（`5.265s`）；
  - `mise` CPython `3.13.16`：同套件 — **11/11 OK**（`5.209s`）。
- **仓库卫生与白名单**：`git diff --check` 通过；`spec/contract/source_inputs/`、`pyproject.toml`、`tools/contract/requirements.lock` 零修改；`src/veronica/` 零 `test_*`/`unittest` 导入。
- **独立只读审查（`CT644 Independent Reviewer`，审查 `595ca041..bf7cef96`）**：**PASS（`P1=0 / P2=0 / P3=0`）**，独立复跑 **11/11 OK**，全仓零遗留 P3。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：本切片为多租户原型提供只读聚合运维指标端点，不构成正式 Gate 通过或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
