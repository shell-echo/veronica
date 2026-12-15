# CT692 方案 A3 运行时环境变量接入（`VERONICA_AGENT_POSTGRES_DSN`）、`compose.a3.yaml` 与全量回归封板

- **状态**：`accepted`
- **阶段**：阶段 AP00 / 方案 A3 运行时集成与全量回归封板（将 `VERONICA_AGENT_POSTGRES_DSN` 接入 `MultiTenantPlatformRuntime`，新增只读容器编排 `compose.a3.yaml`，本机 Docker 实跑多租户 HTTP/ASGI + PostgreSQL 16 + Go Witness 跨语言验真，并完成全 5 套核心 + 全 20 套集成双版全量回归封板；非正式 Gate 声明）
- **基线**：`d113470a`（`main`，CT691 已合入，全仓零遗留 P3）
- **分支**：`codex/ct692-a3-runtime-wiring-compose-and-full-regression`
- **适用权威输入**：
  - 根 `AGENTS.md`、`STATUS.md`
  - `src/veronica/tenant_runtime.py`
  - `src/veronica/adapters/postgres_store_boundary.py`
  - `compose.a2.yaml`、`docs/DEPLOYMENT_PROTOTYPE.md`

## Scope（修改白名单）

1. `plans/CT692_A3_RUNTIME_WIRING_COMPOSE_AND_FULL_REGRESSION.md`（本切片计划）
2. `plans/README.md`（索引 CT692）
3. `src/veronica/tenant_runtime.py`（新增 `AGENT_POSTGRES_DSN_ENV_VAR = 'VERONICA_AGENT_POSTGRES_DSN'` 与 `MultiTenantPlatformRuntime(..., agent_postgres_dsn=None)` 可选参数；当显式传参或设置环境变量时，初始化期即 fail-closed 校验 DSN 格式且零密码泄漏，并在 `_get_or_create_agent_runner` 自动构造 `PostgresAgentStoreBundle` 注入 `GovernedAgentLlmRunner`；未设置时 100% 保持默认 SQLite 行为）
4. `compose.a3.yaml`（新增方案 A3 只读多租户容器编排：只读非 root `veronica-a3` + `postgres:16-alpine` 含健康检查与 `VERONICA_AGENT_POSTGRES_DSN` 注入，诚实标明非正式 Gate 声明与 `asyncpg` Apache-2.0 运行时前置）
5. `tests/integration/test_postgres_store_adapter.py`（新增 `MultiTenantPlatformRuntime` `VERONICA_AGENT_POSTGRES_DSN` 环境变量与构造参数校验/零密码泄漏/缺 `asyncpg` 守卫、`compose.a3.yaml` 只读安全契约校验，以及当设置 `VERONICA_TEST_POSTGRES_DSN` 且安装 `asyncpg` 时的真实 PostgreSQL 16 + `MultiTenantAsgiAdapter` 多租户 HTTP/ASGI `/agent/{grants,turns,audit}` 双租户隔离 + Go Witness 跨语言实跑测试）
6. `docs/DEPLOYMENT_PROTOTYPE.md`（更新第 11 节，记录 `VERONICA_AGENT_POSTGRES_DSN` 与 `compose.a3.yaml` 启动方式）
7. `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`（验收时记录 CT692）
8. `STATUS.md`（验收时更新顶表与阶段进展）

## Non-goals

- 不向 `pyproject.toml` 写入任何第三方运行时依赖（保持 `dependencies = []`）。
- 不修改 `Dockerfile`、`Dockerfile.a2`、根 `.dockerignore`、`spec/` 或任何正式 Gate 诚实状态。
- 不改变未设置 `VERONICA_AGENT_POSTGRES_DSN` 时的任何默认 SQLite 行为与响应结构。

## 所有权边界

- 单一 writer 仅修改白名单内文件。

## 验证

- `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入。
- 本机 Docker 启动真实 `postgres:16-alpine` 容器 + 临时隔离环境 Apache-2.0 `asyncpg`，实跑 `tests.integration.test_postgres_store_adapter` 全绿（含 `MultiTenantPlatformRuntime` + `MultiTenantAsgiAdapter` 双租户 HTTP/ASGI `/agent/{grants,turns,audit}` + 冷启重建运行时 + Go Witness 跨语言验真，测完自动清理容器与临时环境）。
- 双版全量回归（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
  - 全 5 套核心测试全绿；
  - 全 20 套集成测试全绿；
  - `veronica verify-reproducible` 跨版本摘要逐字节一致；
  - `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json` 跨版本摘要逐字节一致；
  - 隔离 A2 环境 `tools/runtime/.venv/bin/python` `test_a2_live_uvicorn_ed25519` 全绿；
  - Go `1.26.10` Witness `go test ./...` 全绿。
- 未参与修改的独立只读审查者审查精确 candidate Commit（要求 `P1=0, P2=0, P3=0`）。

## 停止条件

- 若出现 DSN 密码泄漏、未设置环境变量时破坏既有 SQLite 行为、任一全量回归失败或独立审查发现未关闭 P1/P2，立即停止修复并重验。

## Rollback

- 回滚本切片只需在 `main` 上以显式 revert commit 撤销合入，不重写共享历史。

## 偏差与剩余风险

- 无偏离白名单与设计目标；独立只读审查首审 **`0/0/0`**（`P1=0, P2=0, P3=0`，全仓零遗留 P3）。
- 已完成验证：
  - `git diff --check` 零错误，`src/veronica/` 零 `unittest`/`pytest`/`test_` 导入，`pyproject.toml: dependencies = []` 保持零默认第三方依赖。
  - 本机 Docker 真实 `postgres:16-alpine` 容器 + 临时隔离环境 Apache-2.0 `asyncpg`：`tests.integration.test_postgres_store_adapter` **4/4 OK（`0.685s`）**，实证 `MultiTenantPlatformRuntime`（`VERONICA_AGENT_POSTGRES_DSN`）+ `MultiTenantAsgiAdapter` 双租户 HTTP/ASGI `/agent/{grants,turns,audit}`、跨租户 `403`、全新空数据目录冷启重连保持 `agent_audit_snapshot_digest` 一致，以及独立 **Go `1.26.10` Witness** 跨语言离线验真 `verified: true`（测完已清理临时容器与环境）。
  - 双版全量回归（Apple CPython `3.9.6` & `mise` CPython `3.13.16`）：
    - 全 5 套核心测试：**19/19 OK**（双版全绿）；
    - 全 20 套集成测试：**85/85 OK**（裸环境 5 项可选依赖跳过，双版全绿）；
    - `veronica verify-reproducible`：跨版本摘要逐字节一致（`file_count = 474`、`source_tree_digest = sha256:25e3f237...`、`evidence_bundle_digest = sha256:9f5b303f...`）；
    - `veronica verify-lock-baseline --require-artifacts --runtime-lock tools/runtime/requirements.a2.lock.json`：跨版本摘要逐字节一致（`lock_baseline_digest = sha256:b58dbb40...`、`runtime_lock_summary_digest = sha256:8e2bdcb9...`）；
    - 隔离 A2 环境 `tools/runtime/.venv/bin/python`：`test_a2_live_uvicorn_ed25519` **5/5 OK（`0.884s`）**；
    - Go `1.26.10` Witness：`go test -v ./...` **5/5 PASS（`0.431s`）** + `test_go_witness_cross_language` **2/2 OK（`1.061s`）**。
- 剩余风险：
  - 方案 A3 多主机 PostgreSQL 运行镜像仍需在正式 `ApplicationDependencyLockGate` 核准后将 Apache-2.0 `asyncpg` 纳入锁定运行集（默认 `Dockerfile.a2` 保持精简 A2 锁）。
  - 本切片为应用层方案 A3 运行时接入与双版全量回归封板，不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate`、`PlatformIntegrationGate`、`DeploymentQualificationGate` 或 `ProductionApproval`。
