# CT697 受治理 Agent 只读 Grant 与实时剩余预算查询端点（`GET /v1/tenants/<t>/agent/grants`）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 受治理 Agent 控制面与方案 A3 双存储（在 `AgentStorePort`、`SqliteAgentStoreBundle`、`PostgresAgentStoreBundle` 与 `GovernedAgentLlmRunner` 新增按租户/主体严格隔离的只读 `list_grants`，在多租户 HTTP / ASGI 运行时与 OpenAPI 3.1 契约新增 `GET /v1/tenants/<t>/agent/grants`，并完成双版 Python + 隔离 A2 + 本机 Docker `postgres:16-alpine` 实跑验真；非正式 Gate 声明）
- **基线**：`338f5a34`（`main`，CT696 已合入，全仓零遗留 P3）
- **分支**：`codex/ct697-agent-list-grants-dual-store-and-openapi`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/store_boundary.py`、`src/veronica/adapters/postgres_store_boundary.py`
  - `src/veronica/governed_agent_runner.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT697_AGENT_LIST_GRANTS_DUAL_STORE_AND_OPENAPI.md`（本切片计划）
2. `plans/README.md`（索引 CT697）
3. `src/veronica/adapters/store_boundary.py`（在 `AgentStorePort` 与 `SqliteAgentStoreBundle` 新增 `list_grants(principal_id)`，严格按 `tenant_id` 与 `principal_id` 过滤并按 `grant_id ASC` 确定性排序）
4. `src/veronica/adapters/postgres_store_boundary.py`（在 `PostgresAgentStoreBundle` 实现 `list_grants(principal_id)`，严格按 `tenant_id` 与 `principal_id` 过滤并按 `grant_id ASC` 确定性排序）
5. `src/veronica/governed_agent_runner.py`（新增 `GovernedAgentLlmRunner.list_grants(caller_tenant_id, caller_principal_id)`，实时聚合每条 Grant 的 `used_tokens` 与 `remaining_tokens`）
6. `src/veronica/tenant_runtime.py`（新增 `MultiTenantPlatformRuntime.list_agent_grants`，在 `serve_multitenant_http` 暴露 `GET /v1/tenants/<t>/agent/grants` 并在 `build_openapi_schema` 补充 `/v1/tenants/{tenant_id}/agent/grants` 的 `get` 操作）
7. `src/veronica/adapters/http_boundary.py`（在 `MultiTenantAsgiAdapter._handle_get` 暴露 `GET /v1/tenants/<t>/agent/grants`，受 HMAC/Ed25519 + 主体头签名绑定保护）
8. `tests/integration/test_governed_agent_runner.py`、`tests/integration/test_asgi_adapter.py`、`tests/integration/test_postgres_store_adapter.py`（补齐双主体/跨租户隔离、`used_tokens`/`remaining_tokens` 实时计算、`revoked` 状态、HTTP/ASGI/OpenAPI 与真实 Docker PostgreSQL 16 实跑测试）
9. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 8 节，补充 `GET /v1/tenants/<tenant_id>/agent/grants` 说明）
10. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT697）
11. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改任何审计快照格式或摘要算法（保持 Python/Go Witness 100% 兼容）。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_governed_agent_runner`、`test_multitenant_runtime`、`test_asgi_adapter`、`test_postgres_store_adapter` 全绿。
- 隔离 A2 环境 `tools/runtime/.venv/bin/python` `test_a2_live_uvicorn_ed25519` 全绿。
- 本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg` 实跑 `tests.integration.test_postgres_store_adapter` 全绿（含 `GET /v1/tenants/<t>/agent/grants` 双租户/双主体隔离与实时余额验真，测完自动清理容器与临时环境）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现跨主体/跨租户 Grant 泄漏、双存储行为不一致、审计快照摘要漂移或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`。
  - 双版 Python（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：`test_governed_agent_runner` + `test_multitenant_runtime` + `test_asgi_adapter` + `test_postgres_store_adapter` 全绿（27 项 OK）。
  - 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`test_a2_live_uvicorn_ed25519` + `test_asgi_adapter` **8/8 OK（`0.948s`）**。
  - 本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg`：`test_postgres_store_adapter` **4/4 OK（`1.971s`）**，实证 PostgreSQL 16 下 `GET /v1/tenants/<t>/agent/grants` 实时 `used_tokens`/`remaining_tokens` 计算、同租户跨主体零泄漏、跨租户 `403` 与 Go Witness 跨语言验真（测完已自动清理临时容器与环境）。
- 剩余风险：
  - 本切片为受治理 Agent 控制面只读查询能力增强，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
