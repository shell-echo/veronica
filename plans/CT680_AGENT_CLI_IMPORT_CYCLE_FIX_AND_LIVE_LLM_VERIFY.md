# CT680 消除 `adapters` 导入环、新增 Agent 运维 CLI 与真实 DeepSeek LLM 端到端实跑验真

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 2 运维工具化与真实外部 LLM 实证（修复独立导入 `veronica.tenant_runtime` 时的隐式循环导入，新增 `veronica verify-agent-audit-snapshot` / `veronica run-agent-demo` CLI 与部署手册同步，并实机跑通真实 DeepSeek OpenAI 兼容端点受治理闭环；非正式 Gate 声明）
- **基线**：`4eb7c07f`（`main`，CT679 已合入，全仓零遗留 P3）
- **分支**：`codex/ct680-agent-cli-import-cycle-fix-and-live-llm-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/__init__.py`
  - `src/veronica/cli.py`
  - `docs/DEPLOYMENT_PROTOTYPE.md`

## Scope（修改白名单）

1. `plans/CT680_AGENT_CLI_IMPORT_CYCLE_FIX_AND_LIVE_LLM_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT680）
3. `src/veronica/adapters/__init__.py`（采用 PEP 562 `__getattr__` 惰性导出，彻底消除先导入 `veronica.tenant_runtime` 再触发 `veronica.adapters.http_boundary` 的循环导入）
4. `src/veronica/cli.py`（新增 `veronica verify-agent-audit-snapshot --file <path>` 离线防篡改验真 CLI 与 `veronica run-agent-demo` 受治理 Agent 端到端演示 CLI，默认离线 stub、配置 `VERONICA_LLM_BASE_URL` 时走真实 OpenAI 兼容端点且零密钥泄漏）
5. `docs/DEPLOYMENT_PROTOTYPE.md`（补充 `/agent/{grants,turns,audit,revoke}` 端点、`VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY` 配置与 `verify-agent-audit-snapshot` / `run-agent-demo` CLI 用法）
6. `tests/integration/test_governed_agent_runner.py`（新增双序独立子进程导入回归测试与 `verify-agent-audit-snapshot` / `run-agent-demo` CLI 集成测试）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT680）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不将任何真实 LLM API Key 写入任何代码、测试、计划或产物文件（仅通过临时环境变量做一次实时外部端点实证）。
- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests.integration.test_governed_agent_runner`、`tests.integration.test_llm_provider_adapter`、`tests.integration.test_asgi_adapter`、`tests.integration.test_a2_live_uvicorn_ed25519` 全绿，且子进程先导入 `veronica.tenant_runtime` 与先导入 `veronica.adapters` 双序均无循环导入。
- 使用临时环境变量实机运行 `veronica run-agent-demo` 对接真实 DeepSeek API（`https://api.deepseek.com/v1`, `deepseek-chat`），验证真实回复、真实 Token 账务、超预算/吊销拦截、离线 `verify-agent-audit-snapshot` 验真通过且输出与落盘文件零 API Key 泄漏。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若出现 API Key 泄漏、循环导入未解、双版测试失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_governed_agent_runner`、`test_llm_provider_adapter`、`test_asgi_adapter`、`test_a2_live_uvicorn_ed25519` 均为 **17 项 OK（3 项隔离 A2 预期跳过）**；隔离 A2 `tools/runtime/.venv` 执行 `test_governed_agent_runner` + `test_a2_live_uvicorn_ed25519` **12/12 OK（`2.35s`）**。
  - 双序独立子进程导入回归测试（`tenant_runtime -> adapters` 与 `adapters -> tenant_runtime`）双版全绿。
  - 临时环境变量实机运行 `veronica run-agent-demo` 对接真实 DeepSeek OpenAI 兼容 HTTPS 端点（`https://api.deepseek.com/v1`），获得真实回复 `"VERONICA_DEEPSEEK_OK"`、真实 Token 账务（`prompt=16, completion=8, total=24`，剩余预算 `96`）、三库落盘与离线 `veronica verify-agent-audit-snapshot` 验真 `verified: true`（`audit_digest = sha256:0c35f2e2...`），全仓与输出零 API Key 泄漏。
  - 未参与修改的独立只读审查者（`CT680 Independent Reviewer`）审查精确候选 commit `b30540953d6b2cdee786ad8da1f059b1a1fd5aaf`，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；正式 Gate 仍保持诚实 `not_executed`。
