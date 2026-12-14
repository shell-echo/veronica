# CT687 机器可读 OpenAPI 3.1 契约端点（`GET /openapi.json`）、CT686 P3 清零与方案 A2 可观测运维封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 可观测性与运维封装封板（关闭 CT686 全部 2 项低风险 P3，新增纯 stdlib `build_openapi_schema()` 与 `GET /openapi.json` 暴露全部多租户工单/模块/Agent 端点及鉴权头规范，并同步运维手册；非正式 Gate 声明）
- **基线**：`2879a317`（`main`，CT686 已合入）
- **分支**：`codex/ct687-openapi-contract-and-ct686-p3-closure`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/CT686_PROMETHEUS_METRICS_AND_A2_CONTAINER_AGENT_VERIFY.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT687_OPENAPI_CONTRACT_AND_CT686_P3_CLOSURE.md`（本切片计划）
2. `plans/README.md`（索引 CT687）
3. `src/veronica/tenant_runtime.py`（关闭 CT686 P3-2：将 `gauge` 指标 `veronica_tenants_total`/`veronica_work_orders_total` 规范为 OpenMetrics 1.0 兼容的 `veronica_tenants_count`/`veronica_work_orders_count`；新增纯 stdlib `build_openapi_schema()` 并在 `_make_multitenant_handler` 暴露只读零 PII `GET /openapi.json`）
4. `src/veronica/adapters/http_boundary.py`（在 `MultiTenantAsgiAdapter` 同步暴露 `GET /openapi.json`）
5. `docs/DEPLOYMENT_PROTOTYPE.md`（补充 Prometheus `/metrics?format=prometheus` 与 `GET /openapi.json` 文档）
6. `tests/integration/test_asgi_adapter.py`（关闭 CT686 P3-1：将 Prometheus 测试整理为独立测试方法并覆盖 ASGI `__call__` `query_string=b'format=prometheus'`，同时校验 `GET /openapi.json` 全端点完整度、诚实 `x-veronica-maturity` 与零 PII）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT687）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_asgi_adapter`、`tests.integration.test_governed_agent_runner`、`tests.integration.test_a2_live_uvicorn_ed25519`、`tests.integration.test_go_witness_cross_language` 全绿；隔离 A2 `tools/runtime/.venv` 执行全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 `GET /openapi.json` 遗漏现有端点或泄漏租户 PII、或双版/A2 测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_asgi_adapter`、`test_governed_agent_runner`、`test_a2_live_uvicorn_ed25519`、`test_go_witness_cross_language` 均为 **19 项 OK（3 项隔离 A2 预期跳过）**；隔离 A2 `tools/runtime/.venv` 执行 **17/17 OK（`3.24s`）**；修复 P3-1 后双版 `test_asgi_adapter` **3/3 OK**。
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - 未参与修改的独立只读审查者（`CT687 Independent Reviewer`）首审指出 1 项 P3（OpenAPI 3.1.0 §4.7.8 模板路径参数与受保护路由 `security`/`$ref` 绑定）；修复提交至精确候选 commit `459b05a73f4468601b924acb6ae3d441f06766ff` 后终审 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；方案 A2 可观测性与运维封装（Prometheus `0.0.4` / OpenMetrics 1.0 + OpenAPI `3.1.0` + 只读 Docker `SIGKILL` + Go Witness 跨语言验真）零 P3 封板。正式 Gate 仍保持诚实 `not_executed`。
