# CT707 方案 A3 多副本 PostgreSQL 按租户分布式 Fencing（`pg_advisory_lock` + `REPEATABLE READ` 审计快照）

- **状态**：`accepted`
- **阶段**：阶段 AP00 / `PlatformIntegrationGate` 多主机并发前置加固（解决多副本共享 PostgreSQL 集群下的并发竞态：为 `PostgresAgentStoreBundle` 补齐按租户 SHA-256 键派生的 `pg_advisory_lock` 分布式 fencing、DDL 冷启 `pg_advisory_xact_lock`、并发重复 `issue_grant` 确定性映射与 `REPEATABLE READ` 只读多表审计快照，并在 `GovernedAgentLlmRunner` 全部读写入口接入 `tenant_operation_lock`，保持 SQLite 与自定义 `AgentStorePort` 100% 向后兼容；非正式 Gate 声明）
- **基线**：`b57c26ca`（`main`，CT706 已合入，全仓零遗留 P3）
- **分支**：`codex/ct707-postgres-advisory-lock-fencing`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/postgres_store_boundary.py`、`src/veronica/adapters/store_boundary.py`
  - `src/veronica/governed_agent_runner.py`

## Scope（修改白名单）

1. `plans/CT707_POSTGRES_ADVISORY_LOCK_FENCING.md`（本切片计划）
2. `plans/README.md`（索引 CT707）
3. `src/veronica/adapters/postgres_store_boundary.py`（新增 `_advisory_lock_keys`、`tenant_operation_lock()` 可重入按租户 PostgreSQL 会话级 advisory lock、`_init_schemas` 事务级 `pg_advisory_xact_lock` 防冷启 DDL 竞态、`issue_grant` 唯一约束冲突映射及 `export_store_audit_stats` `REPEATABLE READ` 只读事务快照）
4. `src/veronica/adapters/store_boundary.py`（在 `SqliteAgentStoreBundle` 新增返回 `contextlib.nullcontext()` 的 `tenant_operation_lock()` 对称方法，不破坏自定义 `AgentStorePort` 兼容性）
5. `src/veronica/governed_agent_runner.py`（在 `issue_grant`、`revoke_grant`、`list_grants`、`execute_turn`、`export_audit_snapshot` 接入 `with self._lock, self._store_op_lock():`）
6. `tests/integration/test_postgres_store_adapter.py`（补齐 `_advisory_lock_keys` 确定性/租户区分单测与本机 Docker `postgres:16-alpine` 双独立连接并发屏障预算竞态、防 `turn_id` 冲突、跨租户零阻塞及双副本同摘要审计快照实跑测试）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节补充多副本按租户 `pg_advisory_lock` 分布式 fencing 说明）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT707）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不破坏 `AgentStorePort` 既有自定义实现或 SQLite 行为，不改变任何审计快照格式或正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_postgres_store_adapter`、`test_governed_agent_runner`、`test_rbac_policy` 全绿。
- 本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg 0.32.0` 实跑 `test_postgres_store_adapter` **5/5 OK**（含双独立连接并发屏障预算竞态：严格 1 成功 1 `agent-budget-exceeded`、零 `turn_id` 冲突、零超预算、跨租户零阻塞、双副本审计摘要逐字节一致，测完自动清理容器与虚拟环境）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若双副本并发出现超预算、`turn_id` 冲突、锁泄漏/死锁、或独立审查存在未关闭 P1/P2/P3，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；7 个修改文件全部落入白名单，`pyproject.toml: dependencies = []`、Go Witness、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **验证与独立审查结论**：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_postgres_store_adapter`、`test_governed_agent_runner`、`test_rbac_policy` **17/17 OK**（含裸 stdlib mocked-`asyncpg` 覆盖 `pg_advisory_xact_lock`、可重入 `pg_try_advisory_lock`、异常释放、有界超时零孤立锁、unlock 失败 `_drop_connection` + `conn.terminate()` 兜底、连接失败防自死锁、`sqlstate 23505` 与 `REPEATABLE READ` 审计事务）。
  - 本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg 0.32.0` 实跑 `test_postgres_store_adapter` **5/5 OK（`0.890s`）**，实证双独立连接并发屏障预算竞态严格 1 成功 / 1 `agent-budget-exceeded`、零 `turn_id` 冲突、零超预算、确定性 `Event` 握手证明不同租户零阻塞并行、双副本导出逐字节一致的 `REPEATABLE READ` 审计快照。
  - 独立只读审查首两轮分别拦截并闭环了有界 `pg_try_advisory_lock` 防孤立锁、`pg_advisory_unlock` fail-closed 断连 + `conn.terminate()`、`_init_lock` `RLock` 防自死锁与 `_ensure_connected()` TOCTOU；终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**（全仓零遗留 P3）。
- **剩余风险**：本切片为 `PlatformIntegrationGate` 多主机并发前置加固，不改变任何正式 Gate 诚实状态（`formal_contract_gate_passed = false`，`original_parents_open = 8600`）。
