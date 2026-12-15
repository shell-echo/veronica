# CT700（700 号里程碑封板）：RBAC 委派 Grant 应急吊销闭环、`GET /v1/tenants/<t>/rbac/whoami` 与全 21 套集成双版全量回归

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 700 号里程碑封板（完善 `tenant_admin` 跨主体应急吊销本租户内已委派 Grant 的 SQLite/PostgreSQL 双存储闭环，新增只读 `GET /v1/tenants/<t>/rbac/whoami` 权限自省端点并纳入 OpenAPI 3.1 共 17 条路径，完成全 5 套核心 + 全 21 套集成双版全量回归 + Go Witness + 真实 Docker PostgreSQL 16 实跑封板；非正式 Gate 声明）
- **基线**：`3f5cfe09`（`main`，CT699 已合入，全仓零遗留 P3）
- **分支**：`codex/ct700-rbac-emergency-revoke-whoami-and-milestone-seal`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/adapters/rbac_boundary.py`、`src/veronica/adapters/store_boundary.py`、`src/veronica/adapters/postgres_store_boundary.py`
  - `src/veronica/governed_agent_runner.py`、`src/veronica/tenant_runtime.py`、`src/veronica/adapters/http_boundary.py`

## Scope（修改白名单）

1. `plans/CT700_RBAC_EMERGENCY_REVOKE_WHOAMI_AND_MILESTONE_SEAL.md`（本切片计划）
2. `plans/README.md`（索引 CT700）
3. `src/veronica/adapters/rbac_boundary.py`（在 `RbacPolicyPort` 与 `StaticTenantRbacPolicy` 新增只读 `permissions_for(tenant_id, principal_id)`）
4. `src/veronica/adapters/store_boundary.py`、`src/veronica/adapters/postgres_store_boundary.py`、`src/veronica/governed_agent_runner.py`（`revoke_grant` 新增可选 `allow_tenant_admin_override: bool = False`，始终强校验 `tenant_id` 一致禁止跨租户吊销，仅当启用 RBAC 且已通过 `agent:grant:write` 时由 `MultiTenantPlatformRuntime` 传 `True` 实现应急吊销）
5. `src/veronica/tenant_runtime.py` 与 `src/veronica/adapters/http_boundary.py`（新增 `MultiTenantPlatformRuntime.rbac_whoami`、`GET /v1/tenants/<t>/rbac/whoami` 及 OpenAPI 3.1 第 17 条路径，`revoke_agent_grant` 在启用 RBAC 时开启 `allow_tenant_admin_override=True`）
6. `tests/integration/test_rbac_policy.py`、`tests/integration/test_asgi_adapter.py`、`tests/integration/test_governed_agent_runner.py`、`tests/integration/test_postgres_store_adapter.py`（补齐应急吊销、`/rbac/whoami`、OpenAPI 17 路径及真实 Docker PostgreSQL 16 应急吊销实跑测试）
7. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 12 节记录应急吊销与 `GET /v1/tenants/<t>/rbac/whoami`）
8. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT700）
9. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不改变未启用 RBAC 时的同主体吊销限制或任何审计快照格式。
- 不改变任何正式 Gate 诚实状态。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 本机 Docker `postgres:16-alpine` + Apache-2.0 `asyncpg` 实跑 `tests.integration.test_postgres_store_adapter` 全绿（含应急吊销与 Go Witness 验真，测完自动清理容器与临时环境）。
- 双版全量回归（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
  - 全 5 套核心 **19/19 OK**；
  - 全 21 套集成全绿；
  - `veronica verify-reproducible` 与 A2/A3 双候选锁跨版本摘要逐字节一致；
  - 隔离 A2 `tools/runtime/.venv` 全绿；
  - Go `1.26.10` Witness `go test -v -count=1 ./...` **6/6 PASS** + `test_go_witness_cross_language` **2/2 OK**。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现跨租户吊销逃逸、未启用 RBAC 时放宽同主体校验、任一全量回归失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成 700 号里程碑全量验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []`，`tools/witness_go/go.mod` 零 `require`。
  - 本机 Docker 真实 `postgres:16-alpine` + Apache-2.0 `asyncpg`：`tests.integration.test_postgres_store_adapter` **4/4 OK（`0.727s`）**，实证 PostgreSQL 16 下 `tenant_admin` 跨主体应急吊销 + Go Witness 跨语言验真全绿（测完已清理临时容器与环境）。
  - 双版全量回归（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
    - 5 套核心：**19/19 OK**；
    - 全 21 套集成：**88/88 OK**（裸环境 5 项可选依赖跳过）；
    - A2（`sha256:8e2bdcb9...`）与 A3（`sha256:a411551e...`）双候选锁跨版本摘要逐字节一致；
    - `veronica verify-reproducible`：`file_count = 475`、`source_tree_digest = sha256:97bdf7a6...`、`evidence_bundle_digest = sha256:9f5b303f...` 跨版本摘要逐字节一致；
    - 隔离 A2 `tools/runtime/.venv`：**7/7 OK（`0.729s`）**；
    - Go `1.26.10` Witness：`go test -v -count=1 ./...` **6/6 PASS（`0.406s`）** + `test_go_witness_cross_language` **2/2 OK（`1.137s`）**。
- 剩余风险：
  - 本切片为 700 号工程里程碑封板，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
