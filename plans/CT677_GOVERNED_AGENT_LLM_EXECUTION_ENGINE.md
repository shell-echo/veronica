# CT677 受治理 Agent LLM 执行引擎（Grant/预算门控 + 独立三库落盘 + 防篡改审计快照）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方向 2（真实 LLM Provider 与受治理 Agent 业务闭环第二步：将 `LlmProviderPort` 接入独立三库 Grant 鉴权、调用前预算阻断、调用后不可变用量账务与防篡改审计；非正式 Gate 声明）
- **基线**：`a0bd9dc0`（`main`，CT676 已合入，全仓零遗留 P3）
- **分支**：`codex/ct677-governed-agent-llm-execution-engine`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/llm_provider_boundary.py`

## Scope（修改白名单）

1. `plans/CT677_GOVERNED_AGENT_LLM_EXECUTION_ENGINE.md`（本切片计划）
2. `plans/README.md`（索引 CT677）
3. `src/veronica/governed_agent_runner.py`（新增纯 stdlib `GovernedAgentLlmRunner` 与 `verify_agent_audit_snapshot`：每租户物理隔离 3 个独立 WAL+FULL SQLite 库 `bp03_agent_grant.sqlite`、`bp03r1_llm_usage_ledger.sqlite`、`bp01_agent_turn_log.sqlite`，零跨 owner 联合事务，调用前强制校验租户/主体/Grant 状态/模型白名单/剩余预算，调用后落盘不可变用量账务与轮次收据，支持冷启恢复与离线防篡改审计验真）
4. `tests/integration/test_governed_agent_runner.py`（新增双版 Python 集成测试：覆盖 `OpenAICompatibleHttpAdapter` 环回真实 HTTP 协议、`DeterministicStubLlmAdapter`、跨租户/吊销 Grant/越权模型/超预算前置阻断（确认零上游调用）、冷启持久化累计用量与 `/audit` 快照防篡改验真）
5. `.github/workflows/veronica-ci.yml`（将 `tests.integration.test_governed_agent_runner` 纳入双版 CI，共 18 套集成）
6. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT677）
7. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误。
- Apple CPython `3.9.6` & CPython `3.13.16` 双版执行 `tests/integration/test_governed_agent_runner.py` 全绿。
- 检查 `src/veronica/` 零 `unittest`/`pytest`/`test_` 导入与 `.github/workflows/veronica-ci.yml` YAML 校验通过。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0`）。

## 停止条件

- 若超预算或吊销 Grant 仍触发上游 LLM 调用、或双版测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_governed_agent_runner` 均为 **2/2 OK**（覆盖 `DeterministicStubLlmAdapter`、环回真实 HTTP `OpenAICompatibleHttpAdapter`、跨租户/跨主体/越权模型/单次上限/超预算前置阻断且零上游调用、冷启持久累计、吊销 Grant、上游 `503` 失败溯源与离线审计快照篡改拦截）。
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`.github/workflows/veronica-ci.yml` 已纳入第 18 套集成测试。
  - 未参与修改的独立只读审查者（`CT677 Independent Reviewer`）审查精确候选 commit `a66a7a8a03a4ddb38a24d14d263ac1844f5f22eb`，结论 **APPROVE（`P1=0, P2=0, P3=4`）**。
- **剩余低风险 P3（统一转入 CT678 闭环清零）**：
  1. `execute_turn` 校验自定义 duck-typed `LlmProviderPort.complete()` 返回值类型（`LlmCompletionResponse` / `LlmUsageRecord`）。
  2. `issue_grant(allowed_models=...)` 显式拒绝裸 `str`/`bytes` 以防误拆分为单字符模型名。
  3. `_next_turn_id` 同时读取 `agent_turn_log` 与 `llm_usage_ledger` 最大序号，避免极端半途崩溃后 `turn_id` 冲突。
  4. 移除未使用的 `Optional` 导入并在 `__init__` 打开三库失败时清理已打开连接。
- **成熟度诚实边界**：本切片仅交付 AP00 受治理 Agent LLM 执行引擎与双版集成测试，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate` 或 `ProductionApproval` 签发。
