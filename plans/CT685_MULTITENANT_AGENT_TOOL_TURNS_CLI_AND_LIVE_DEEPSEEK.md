# CT685 多租户 HTTP/ASGI 受治理 Agent Tool-Calling 端点、CLI、CT684 P3 清零与真实 DeepSeek + Go Witness 跨语言实跑封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 受治理 Agent Tool-Calling 闭环封板（关闭 CT684 全部 3 项 P3，将 `execute_agent_tool_loop` 绑定真实 B08 `invoke_module` 接入多租户 HTTP/ASGI `POST /v1/tenants/<t>/agent/tool-turns` 与 `veronica run-agent-tool-demo` CLI，并实跑真实 DeepSeek API 多轮调用受治理模块 + Go Witness 跨语言验真；非正式 Gate 声明）
- **基线**：`e9af0733`（`main`，CT684 已合入）
- **分支**：`codex/ct685-multitenant-agent-tool-turns-cli-and-live-deepseek`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `plans/CT684_GOVERNED_AGENT_TOOL_CALLING_LOOP.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/http_boundary.py`
  - `src/veronica/cli.py`

## Scope（修改白名单）

1. `plans/CT685_MULTITENANT_AGENT_TOOL_TURNS_CLI_AND_LIVE_DEEPSEEK.md`（本切片计划）
2. `plans/README.md`（索引 CT685）
3. `src/veronica/governed_agent_runner.py`（关闭 CT684 P3-1 与 P3-2：`step_idx >= max_steps` 在触发 `tool_executor` 前即失败退出避免未入账副作用；`execute_turn` `req_digest` 在存在工具定义/`tool_call_id`/`tool_calls` 时条件纳入，保持非工具摘要完全兼容）
4. `src/veronica/tenant_runtime.py`（在 `MultiTenantPlatformRuntime` 新增 `execute_agent_tool_loop` 绑定 `tool_executor` 至 `self.invoke_module` 实现 BP03 Grant + B08 Module 双重门控，在 `_make_multitenant_handler` 暴露 `POST /v1/tenants/<t>/agent/tool-turns` 并计入 `metrics.record_agent_turn()` 与 `record_module_invocation()`）
5. `src/veronica/adapters/http_boundary.py`（在 `MultiTenantAsgiAdapter` 同步暴露 `POST /v1/tenants/<t>/agent/tool-turns`，受 HMAC/Ed25519 与租户/主体头绑定保护）
6. `src/veronica/cli.py`（新增 `veronica run-agent-tool-demo` CLI：准入 `echo_governed_module` → 签发 Grant → 执行多轮受治理工具调用 → 导出并离线验真 Agent 与 Module 双审计快照，默认离线 stub、配置 `VERONICA_LLM_BASE_URL` 时走真实 OpenAI 兼容端点且零密钥泄漏）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（补充 `POST /v1/tenants/<t>/agent/tool-turns` 与 `veronica run-agent-tool-demo` 用法）
8. `tests/integration/test_governed_agent_runner.py`（关闭 CT684 P3-3：补齐第 2 步累计超预算 `agent-budget-exceeded`、`LlmToolDefinition`/`LlmToolCall`/`LlmMessage(role='tool')`/重名工具负向单测、ASGI `/agent/tool-turns` 集成测试及 `run-agent-tool-demo` CLI 集成测试）
9. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT685）
10. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不将任何真实 LLM API Key 写入任何代码、测试、计划或产物文件（仅通过临时环境变量做一次真实 DeepSeek 多轮工具调用实证）。
- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，全仓密钥扫描清零。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_llm_provider_adapter`、`tests.integration.test_governed_agent_runner`、`tests.integration.test_asgi_adapter`、`tests.integration.test_go_witness_cross_language` 全绿；隔离 A2 `tools/runtime/.venv` 执行 `test_governed_agent_runner` + `test_a2_live_uvicorn_ed25519` 全绿。
- 使用临时环境变量实机运行 `veronica run-agent-tool-demo` 对接真实 DeepSeek API（`https://api.deepseek.com/v1`, `deepseek-chat`），实证真实多轮调用 B08 `echo_governed_module`，并同时用 Python CLI 与独立 Go Witness 二进制跨语言离线验真导出的 Agent 与 Module 双审计快照（全仓与输出零 API Key 泄漏）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现 API Key 泄漏、双重门控任一路径失效、双版/A2/Go 测试失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_llm_provider_adapter`、`test_governed_agent_runner`、`test_asgi_adapter`、`test_go_witness_cross_language` 均为 **16 项 OK（1 项隔离 A2 预期跳过）**；隔离 A2 `tools/runtime/.venv` 执行 `test_governed_agent_runner` + `test_a2_live_uvicorn_ed25519` **14/14 OK（`3.05s`）**。
  - 使用临时环境变量实机运行 `veronica run-agent-tool-demo` 对接真实 DeepSeek API（`https://api.deepseek.com/v1`, `deepseek-chat`），实证 2 轮受治理调用真实 B08 准入模块 `echo_governed_module` 并返回 `"VERONICA_DEEPSEEK_TOOL_OK"`（累计入账 `1,045` tokens），且 Python CLI 与独立 Go Witness 二进制离线跨语言验真 `agent_audit.json`（`sha256:717cca15...`）与 `module_audit.json`（`sha256:d9957fae...`）全部 `verified: true`，全仓密钥扫描清零。
  - 未参与修改的独立只读审查者（`CT685 Independent Reviewer`）审查精确候选 commit `a6fc0bcdb2ba5c77ff784e0ea189107723c79463`，确认 CT684 全部 3 项 P3 已关闭，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；多轮受治理 Agent Tool-Calling 闭环（BP03 Grant + B08 Module 双重门控）零 P3 封板。正式 C7 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate` 与 `ProductionApproval` 仍保持诚实 `not_executed`。
