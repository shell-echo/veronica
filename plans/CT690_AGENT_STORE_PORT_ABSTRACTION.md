# CT690 方案 A3 存储可移植基座：框架无关 `AgentStorePort` 与纯 stdlib `SqliteAgentStoreBundle` 解耦

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 存储可移植层第一步（在 `src/veronica/adapters/store_boundary.py` 建立框架无关的三库持久化端口 `AgentStorePort` 与纯 stdlib `SqliteAgentStoreBundle`，将 `GovernedAgentLlmRunner` 彻底与 `sqlite3` 解耦以支持后续无痛切换多主机 PostgreSQL 适配器，保持 100% 向后兼容与审计摘要逐字节一致；非正式 Gate 声明）
- **基线**：`697653fc`（`main`，CT689 已合入，全仓零遗留 P3）
- **分支**：`codex/ct690-agent-store-port-abstraction`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/governed_agent_runner.py`
  - `src/veronica/adapters/__init__.py`

## Scope（修改白名单）

1. `plans/CT690_AGENT_STORE_PORT_ABSTRACTION.md`（本切片计划）
2. `plans/README.md`（索引 CT690）
3. `src/veronica/adapters/store_boundary.py`（新增纯 stdlib `AgentStorePort` 协议与 `SqliteAgentStoreBundle` 独立三库 WAL+FULL 适配器，零驱动私有对象泄漏，保持精确 3 库文件名、防符号链接、失败清理与 WAL 截断检查点行为）
4. `src/veronica/adapters/__init__.py`（PEP 562 惰性导出 `AgentStorePort` 与 `SqliteAgentStoreBundle`）
5. `src/veronica/governed_agent_runner.py`（移除 `sqlite3` 直接耦合，支持注入 `store: Optional[AgentStorePort] = None`，未传入时默认构造 `SqliteAgentStoreBundle(data_dir)`，保持 100% 向后兼容与 `veronica-governed-agent-audit-snapshot-v1` 摘要逐字节不变）
6. `tests/integration/test_governed_agent_runner.py`（新增 `AgentStorePort` 端口合规与自定义注入存储后端解耦验证单测）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT690）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不引入任何第三方运行时依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，且 `src/veronica/governed_agent_runner.py` 零 `sqlite3` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_governed_agent_runner`、`tests.integration.test_asgi_adapter`、`tests.integration.test_go_witness_cross_language` 全绿；隔离 A2 `tools/runtime/.venv` 执行 `test_governed_agent_runner` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若既有审计快照格式与 Go Witness 出现任何不兼容、或双版/A2 测试失败、或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **验证记录**：
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_governed_agent_runner`、`test_asgi_adapter`、`test_go_witness_cross_language` 均为 **15 项 OK（1 项隔离 A2 预期跳过）**；隔离 A2 `tools/runtime/.venv` 执行 `test_governed_agent_runner` **10/10 OK（`2.49s`）**。
  - `src/veronica/governed_agent_runner.py` 确认零 `sqlite3` 直接导入，`git diff --check` 零错误。
  - 未参与修改的独立只读审查者（`CT690 Independent Reviewer`）审查精确候选 commit `68f97f3a14a77b5672c630f3793028b012f2cea1`，结论 **APPROVE（`P1=0, P2=0, P3=0`）**。
- **剩余风险**：全仓零遗留 P3；正式 Gate 仍保持诚实 `not_executed`。下一步自动推进 CT691（Apache-2.0 `asyncpg` 惰性隔离 PostgreSQL 适配器与本机 Docker Postgres 实测）。
