# CT678 多租户 HTTP/ASGI 受治理 Agent LLM 端点接入与 CT677 P3 清零

- **状态**：`in_progress`
- **阶段**：阶段 AP00 / 方向 2（真实 LLM Provider 与受治理 Agent 业务闭环第三步：关闭 CT677 全部 4 项 P3，并将 `GovernedAgentLlmRunner` 接入 `MultiTenantPlatformRuntime` 与 `MultiTenantAsgiAdapter` 暴露 HMAC/Ed25519 受保护多租户端点；非正式 Gate 声明）
- **基线**：`f479023d`（`main`，CT677 已合入）
- **分支**：`codex/ct678-multitenant-agent-llm-endpoints-and-p3-closure`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/governed_agent_runner.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT678_MULTITENANT_AGENT_LLM_ENDPOINTS_AND_P3_CLOSURE.md`（本切片计划）
2. `plans/README.md`（索引 CT678）
3. `src/veronica/governed_agent_runner.py`（关闭 CT677 全部 4 项 P3：移除未使用 `Optional` 导入、`__init__` 打开三库失败时清理已打开连接、`issue_grant` 拒绝裸 `str`/`bytes` 的 `allowed_models`、`_next_turn_id` 取 `agent_turn_log` 与 `llm_usage_ledger` 最大序号、`execute_turn` 校验 `LlmProviderPort.complete()` 返回的 `LlmCompletionResponse`/`LlmUsageRecord` 类型与合法性）
4. `src/veronica/tenant_runtime.py`（在 `MultiTenantPlatformRuntime` 中按租户隔离目录 `tenants/<t>/agent/` 集成 `GovernedAgentLlmRunner`，支持注入 `llm_provider` 或由 `VERONICA_LLM_BASE_URL`/`VERONICA_LLM_API_KEY` 构造默认适配器，新增 `issue_agent_grant`/`revoke_agent_grant`/`execute_agent_turn`/`get_agent_audit_snapshot` 与 `_MultiTenantMetrics.record_agent_turn`，并在 `_make_multitenant_handler` 暴露 `POST /v1/tenants/<t>/agent/grants`、`POST /v1/tenants/<t>/agent/grants/<g>/revoke`、`POST /v1/tenants/<t>/agent/turns`、`GET /v1/tenants/<t>/agent/audit`，将 `LlmProviderError` 映射为 `502`）
5. `src/veronica/adapters/http_boundary.py`（在 `MultiTenantAsgiAdapter` 中同步暴露上述 4 个受 HMAC/Ed25519 签名与租户/主体头绑定保护的端点并保持 `502` 与 `/metrics` 对齐）
6. `tests/integration/test_governed_agent_runner.py`（补齐 CT677 4 项 P3 负向单测，并新增 `MultiTenantPlatformRuntime` + `MultiTenantAsgiAdapter` 端到端 HTTP/ASGI 多租户 Agent 集成测试，覆盖跨租户 `403`、预算/吊销前置阻断、上游 `502` 失败溯源、冷启恢复、`/agent/audit` 离线验真及隔离 A2 下实机 `uvicorn` + Ed25519 验证）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT678）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests.integration.test_governed_agent_runner`、`tests.integration.test_asgi_adapter`、`tests.integration.test_tenant_runtime`、`tests.integration.test_a2_live_uvicorn_ed25519` 全绿。
- 隔离 A2 `tools/runtime/.venv/bin/python` 实跑 `tests.integration.test_governed_agent_runner`（真实 `uvicorn` + `httpx` + Ed25519 端到端 Agent 路由验真）与 `tests.integration.test_a2_live_uvicorn_ed25519` 全绿。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若跨租户访问、未验签访问或超预算请求未阻断，或双版/隔离 A2 测试失败，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 待执行与独立审查后如实记录。
