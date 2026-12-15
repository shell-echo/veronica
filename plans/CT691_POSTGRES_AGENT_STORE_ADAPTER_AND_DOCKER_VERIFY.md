# CT691 方案 A3 PostgreSQL 隔离适配层（`PostgresAgentStoreBundle`）与本机 Docker PostgreSQL 16 实跑验真

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 多主机存储适配层（新增惰性导入 Apache-2.0 `asyncpg` 的 `PostgresAgentStoreBundle` 实现 `AgentStorePort`，保持 `pyproject.toml: dependencies = []` 零默认第三方依赖，并在本机 Docker 启动真实 `postgres:16-alpine` 容器实跑双租户隔离、预算门控、冷启重连与 Go Witness 跨语言验真；非正式 Gate 声明）
- **基线**：`0de2305f`（`main`，CT690 已合入，全仓零遗留 P3）
- **分支**：`codex/ct691-postgres-agent-store-adapter-and-docker-verify`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/store_boundary.py`
  - `src/veronica/governed_agent_runner.py`
  - `plans/contract_foundation/C7_AND_DEPENDENCY_LOCK_DECISION_PACKAGE.md`

## Scope（修改白名单）

1. `plans/CT691_POSTGRES_AGENT_STORE_ADAPTER_AND_DOCKER_VERIFY.md`（本切片计划）
2. `plans/README.md`（索引 CT691）
3. `src/veronica/adapters/postgres_store_boundary.py`（新增惰性导入 Apache-2.0 `asyncpg` 的 `PostgresAgentStoreBundle` 实现 `AgentStorePort`：严格校验 `postgres://`/`postgresql://` DSN 且 `__repr__`/错误零密码泄漏、独立事件循环线程兼容 `uvicorn`、每租户隔离查询三逻辑表 `bp03_agent_grants`/`bp03r1_llm_usage_ledger`/`bp01_agent_turn_log`、规范行快照 SHA-256 摘要完全兼容 Python 与 Go Witness 验真）
4. `src/veronica/adapters/__init__.py`（PEP 562 惰性导出 `PostgresAgentStoreBundle`）
5. `tests/integration/test_postgres_store_adapter.py`（新增双版零依赖单测：DSN 校验、零密码泄漏、`AgentStorePort` 合规、缺 `asyncpg` 守卫，以及当设置 `VERONICA_TEST_POSTGRES_DSN` 且安装 `asyncpg` 时自动执行真实 PostgreSQL 双租户隔离/预算/吊销/冷启/Go Witness 实跑）
6. `.github/workflows/veronica-ci.yml`（纳入 `tests.integration.test_postgres_store_adapter` 为第 20 套集成测试）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（补充方案 A3 `AgentStorePort` 与 `PostgresAgentStoreBundle` 隔离边界说明）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT691）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`），不引入任何 GPL/LGPL 驱动。
- 不修改 `spec/`、`Dockerfile`、根 `.dockerignore`。
- 不改变任何正式 Gate 的 `not_executed` 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `tests.integration.test_postgres_store_adapter` 全绿（裸环境零依赖兼容）。
- 本机 Docker 启动真实 `postgres:16-alpine` 容器，配合临时隔离环境中的 Apache-2.0 `asyncpg` 实跑 `tests.integration.test_postgres_store_adapter`（双租户零串扰、预算阻断、吊销、冷启重连与 Go Witness 跨语言验真全绿，测完自动清理容器与临时环境）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现 DSN 密码泄漏、跨租户数据串扰、双版/Docker Postgres 测试失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []` 保持零未锁第三方运行时依赖。
  - 裸环境双版（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：`tests.integration.test_postgres_store_adapter` 全绿（`Ran 2 tests ... OK (skipped=1)`，无 `asyncpg` 时零依赖兼容且明确守卫失败）。
  - 本机 Docker 真实 `postgres:16-alpine` 容器 + 临时隔离环境 Apache-2.0 `asyncpg`：`tests.integration.test_postgres_store_adapter` **2/2 OK（`1.381s`）**，实证单 PostgreSQL 集群双租户隔离（同 `grant_id` 零串扰）、超预算阻断、吊销、冷启重连保持 `agent_audit_snapshot_digest` 一致，以及独立 **Go `1.26.10` Witness** 跨语言离线验真 PostgreSQL 审计快照 `verified: true`（测完已清理临时容器与临时虚拟环境）。
- 剩余风险：
  - `MultiTenantPlatformRuntime` 与 `compose.a3.yaml` 尚未将 `VERONICA_AGENT_POSTGRES_DSN` 接入运行时自动切换（留待后继切片 CT692 落地）。
  - 本切片仅为方案 A3 存储隔离适配层与应用级原型验真，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate` 或生产批准声明。
