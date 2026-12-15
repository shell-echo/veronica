# CT720：OpenAI 兼容受治理代理网关端点（`openai/v1/chat/completions` & `openai/v1/models`）

## 1. Scope

- 新增纯 stdlib 协议映射适配边界 `src/veronica/adapters/openai_gateway_boundary.py`：
  - 将标准 OpenAI Chat Completions 请求（`model`、`messages` 含 `system`/`user`/`assistant`/`tool` 及 `tool_calls`/`tool_call_id`、可选 OpenAI `function` 形态 `tools`、`max_tokens`/`max_completion_tokens`、`temperature`）严格校验并归一化为 Veronica `LlmCompletionRequest`。
  - 显式且 fail-closed 绑定 BP03 `grant_id`（支持 `X-Veronica-Grant-Id` 头、`Authorization: Bearer <grant_id>` 或请求体 `grant_id`；缺省或任两处冲突均 fail-closed 拒收返回 `400`）与 `work_order_id`（支持 `X-Veronica-Work-Order-Id`、请求体 `work_order_id` 或受校验的 `user`，冲突返回 `400`，缺省回退至确定性有界 `openai-gw-<grant_id>`）。
  - 显式拒绝 `stream: true`（`openai-gateway-streaming-not-supported`，HTTP `400`）与 `n != 1`（`openai-gateway-invalid-n`，HTTP `400`），确保每轮严格同步计费与原子落盘。
  - 将 `GovernedAgentLlmRunner.execute_turn()` 结果映射为标准 OpenAI `chat.completion` JSON 响应（`id`、`object`、`created`、`model`、`choices[0].message`、`finish_reason`、`usage`）并附带 `x_veronica` 防篡改回执摘要（`turn_id`、`usage_entry_digest`、`receipt_digest`、`remaining_budget_tokens` 与诚实 r36 `maturity`）。
  - 实现 `GET /v1/tenants/<tenant_id>/openai/v1/models` 标准 OpenAI `list` 响应，仅返回调用主体当前处于 `active` 状态的 BP03 Grant 允许模型并集（吊销 Grant 后模型立即不可见，零跨主体泄漏）。
- 将上述两处受保护端点同时接入 `MultiTenantPlatformRuntime`（`src/veronica/tenant_runtime.py`）、stdlib HTTP、ASGI 3.0（`src/veronica/adapters/http_boundary.py`）与 OpenAPI 3.1.0 契约（路径数 `22 -> 24`），完整继承租户/主体隔离、HMAC/Ed25519 验签与 RBAC 权限控制（`/models` 需 `agent:grant:read`，`/chat/completions` 需 `agent:turn:execute`）。
- 新增集成测试 `tests/integration/test_openai_governed_gateway.py`，更新 `tests/integration/test_asgi_adapter.py` OpenAPI 路径数断言，并接入 `.github/workflows/veronica-ci.yml`（第 24 套集成测试）。

## 2. Non-goals

- 不引入任何第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不允许跳过任何租户隔离、HMAC/Ed25519 验签或 RBAC 边界（`Authorization: Bearer <grant_id>` 仅用于携带 Grant 标识，绝不替代 HMAC/Ed25519 签名或调用方身份头）。
- 不支持流式 SSE 分片返回（`stream: true` 显式 fail-closed 拒收，避免半程计费漂移）。
- 不修改既有 3 库审计快照格式、Go Witness 或 8 项诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT719 合入后的 `main` 基线（分支 `codex/ct720-openai-compatible-governed-gateway`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`src/veronica/adapters/llm_provider_boundary.py`、`src/veronica/governed_agent_runner.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT720_OPENAI_COMPATIBLE_GOVERNED_GATEWAY.md`
  - `STATUS.md`
  - `src/veronica/adapters/openai_gateway_boundary.py`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`
  - `tests/integration/test_openai_governed_gateway.py`
  - `tests/integration/test_asgi_adapter.py`
  - `tests/integration/test_workbench_ui.py`
  - `.github/workflows/veronica-ci.yml`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 开放生态受治理网关（CT720–CT723 第 1 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对、`src/veronica/` 零测试导入核对。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_openai_governed_gateway`、`test_asgi_adapter`、`test_rbac_policy`、`test_governed_agent_runner`、`test_workbench_ui` 全绿零警告。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何鉴权/RBAC/预算熔断绕过、Grant 冲突未拦截、OpenAI 格式不兼容、3 库审计快照与 Go Witness 漂移、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证记录**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-B -W default`）执行 `test_openai_governed_gateway`、`test_asgi_adapter`、`test_rbac_policy`、`test_governed_agent_runner`、`test_workbench_ui` 全部 19/19 OK 零警告；`git diff --check` 与零测试导入检查全绿。
  - 独立只读安全审查首轮发现 `P1=0, P2=2, P3=4`（重复请求头折叠绕过冲突检、超大整型 `temperature` `OverflowError`、`allow_nan=False`、`parameters: null`/空 `description`、`..` 工单号与成熟度描述措辞），复审发现一次性迭代器耗尽 `P3=1`，全部关闭后独立终审 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：
  - 按显式设计拒绝 `stream: true`（HTTP `400`），流式分片计费不在本切片范围内；`Authorization: Bearer <grant_id>` 仅携带 Grant ID，不替代 HMAC/Ed25519 验签与调用方身份头；诚实成熟度标志保持未变更。
