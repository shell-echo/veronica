# CT684 受治理多轮 Agent Tool-Calling 闭环（归一化工具协议 + BP03 Grant / B08 Module 双重门控）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 受治理 Agent Tool-Calling 闭环第一步（扩展框架无关 `LlmProviderPort` 与 `OpenAICompatibleHttpAdapter` 支持归一化 `tool_calls`，并在 `GovernedAgentLlmRunner` 实现受 BP03 Grant 预算/模型/工具白名单与外部 B08 `GovernedModuleHost` 双重门控的多轮工具执行循环；非正式 Gate 声明）
- **基线**：`7712dae5`（`main`，CT683 已合入，全仓零遗留 P3）
- **分支**：`codex/ct684-governed-agent-tool-calling-loop`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/llm_provider_boundary.py`
  - `src/veronica/governed_agent_runner.py`
  - `src/veronica/module_host.py`

## Scope（修改白名单）

1. `plans/CT684_GOVERNED_AGENT_TOOL_CALLING_LOOP.md`（本切片计划）
2. `plans/README.md`（索引 CT684）
3. `src/veronica/adapters/llm_provider_boundary.py`（新增不可变 `LlmToolDefinition`、`LlmToolCall`，向后兼容扩展 `LlmMessage` 支持 `role='tool'`/`tool_call_id`/`tool_calls`、`LlmCompletionRequest.tools` 与 `LlmCompletionResponse.tool_calls`；`OpenAICompatibleHttpAdapter` 完整收发 OpenAI/DeepSeek 标准 `tools` 与 `tool_calls`；`DeterministicStubLlmAdapter` 支持离线确定性多轮工具调用）
4. `src/veronica/adapters/__init__.py`（惰性导出 `LlmToolDefinition` 与 `LlmToolCall`）
5. `src/veronica/governed_agent_runner.py`（新增 `GovernedAgentLlmRunner.execute_tool_loop`：每轮走 `execute_turn` 强制 BP03 Grant 累计预算/模型/吊销门控，调用工具前校验工具白名单与声明集并委托 `tool_executor`（如 B08 `GovernedModuleHost.invoke_module`），受 `max_steps` 上限保护并输出含 `tool_invocations` 摘要的防篡改 `loop_receipt_digest`）
6. `tests/integration/test_governed_agent_runner.py`（新增多轮 Tool-Calling 集成测试：覆盖离线 stub 与真实 B08 `GovernedModuleHost` `echo_governed_module` 双重门控调用、模块吊销/弃用阻断、未授权工具阻断、多轮累计超预算阻断、`max_steps` 上限保护及环回 OpenAI 兼容 HTTP `tool_calls` 协议实测）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT684）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不破坏既有 `veronica-governed-agent-audit-snapshot-v1` 审计快照格式（保持与 Go Witness 100% 兼容）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_llm_provider_adapter`、`tests.integration.test_governed_agent_runner`、`tests.integration.test_go_witness_cross_language` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若吊销模块、未授权工具或超预算轮次未被阻断，或既有单轮测试回归失败，或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_llm_provider_adapter`、`test_governed_agent_runner`、`test_go_witness_cross_language` 均为 **13 项 OK（1 项隔离 A2 预期跳过）**，`git diff --check` 零错误，`src/veronica/` 零测试导入。
  - 未参与修改的独立只读审查者（`CT684 Independent Reviewer`）审查精确候选 commit `ec2f02d51fa18458678dca5e0d3757463a0b3d29`，结论 **APPROVE（`P1=0, P2=0, P3=3`）**。
- **剩余低风险 P3（统一转入 CT685 闭环清零）**：
  1. `execute_tool_loop` 在 `step_idx >= max_steps` 且模型仍返回 `tool_calls` 时，在触发 `tool_executor` 之前即抛出 `agent-tool-loop-max-steps-exceeded`，避免耗尽步数后再产生未入账工具副作用。
  2. `execute_turn` 的 `req_digest` 在存在工具定义/`tool_call_id`/`tool_calls` 时条件纳入，向后兼容既有非工具请求摘要并补全工具调用溯源绑定。
  3. 补齐多轮第 2 步累计超预算 `agent-budget-exceeded` 及 `LlmToolDefinition`/`LlmToolCall` DTO 负向单测。
- **成熟度诚实边界**：本切片仅交付 AP00 受治理多轮工具调用闭环，不构成正式 Gate 签发或 `ProductionApproval`。
