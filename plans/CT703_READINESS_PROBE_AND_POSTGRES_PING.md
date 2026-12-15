# CT703 零 PII 就绪探针（`GET /ready`）与 PostgreSQL 16 实时探活

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A2 & A3 可观测与容器编排就绪（在 `postgres_store_boundary.py` 新增零密码泄漏的 `ping_postgres_dsn`，在 `MultiTenantPlatformRuntime`、HTTP、ASGI 与 OpenAPI 3.1（共 18 条路径）暴露零 PII `GET /ready` 就绪探针，就绪返回 `200`、存储或 PostgreSQL 不可达时 fail-closed 返回 `503`；非正式 Gate 声明）
- **基线**：`0298a561`（`main`，CT702 已合入，全仓零遗留 P3）
- **分支**：`codex/ct703-readiness-probe-and-postgres-ping`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/postgres_store_boundary.py`、`src/veronica/adapters/__init__.py`
  - `src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT703_READINESS_PROBE_AND_POSTGRES_PING.md`（本切片计划）
2. `plans/README.md`（索引 CT703）
3. `src/veronica/adapters/postgres_store_boundary.py`（新增惰性导入 `asyncpg` 的 `ping_postgres_dsn(dsn, timeout=3.0)` 执行 `SELECT 1`，异常与返回信息零密码/零 DSN 泄漏）
4. `src/veronica/adapters/__init__.py`（PEP 562 惰性导出 `ping_postgres_dsn`）
5. `src/veronica/tenant_runtime.py`（新增 `MultiTenantPlatformRuntime.readiness()`、HTTP `GET /ready`（`200`/`503`）与 OpenAPI 3.1 第 18 条路径 `/ready`）
6. `src/veronica/adapters/http_boundary.py`（在 `MultiTenantAsgiAdapter._handle_get` 暴露 `GET /ready`（`200`/`503`））
7. `tests/integration/test_asgi_adapter.py` 与 `tests/integration/test_postgres_store_adapter.py`（补齐 `GET /ready` `200`/`503`、零密码泄漏、OpenAPI 18 路径与本机 Docker `postgres:16-alpine` 实跑 `SELECT 1` 探活验证）
8. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 10 节补充 `GET /ready` 就绪探针说明）
9. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT703）
10. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不改变既有 `GET /health` 响应结构。
- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_asgi_adapter`、`test_postgres_store_adapter`、`test_multitenant_runtime` 全绿。
- 本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg` 实跑 `test_postgres_store_adapter` 全绿（实证 PostgreSQL 正常时 `/ready` 返回 `200`、不可达端口返回 `503` 且零密码泄漏，测完自动清理容器与临时环境）。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若 `/ready` 泄漏任何 DSN/密码/租户 PII、Postgres 不可达未返回 `503` 或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- **偏差**：无范围偏差；9 个修改文件全部落入白名单，`pyproject.toml: dependencies = []`、Go Witness、`.dockerignore` 与 `spec/contract/source_inputs/` 均未改动。
- **验证与审查结论**：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
  - Apple CPython `3.9.6` & `mise` CPython `3.13.16` 双版执行 `test_asgi_adapter`、`test_postgres_store_adapter`、`test_multitenant_runtime`、`test_rbac_policy` 全绿（含缺失目录、符号链接目录 `503`、非有限超时拒绝及 mocked `asyncpg` 严格 `int 1` / `conn.close()` / 零密码泄漏验证）。
  - 本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg 0.32.0` 实跑 `test_postgres_store_adapter` **4/4 OK（`0.757s`）**，实证 ASGI 运行事件循环内 `GET /ready` 执行 `SELECT 1` 返回 `200`、不可达端口返回 `503` 且零密码/零 PII 泄漏，临时容器与虚拟环境已彻底清理。
  - 未参与修改的独立只读审查者首审给出 `P1=0 / P2=0 / P3=2`（非有限超时校验与严格 `int 1`；符号链接目录与 mocked `asyncpg` 负向用例）；已于同一分支补齐并重验，终审精确 candidate Commit 给出 **`P1=0 / P2=0 / P3=0`**。
- **剩余风险**：本切片仅提供 AP00 容器/编排就绪探针能力，不改变任何正式 Gate 诚实状态（`formal_contract_gate_passed = false`，`original_parents_open = 8600`）。
