# CT716：持久化受治理多轮 Agent 会话与 BP03R2 显式删除留痕（SQLite A2 + PostgreSQL A3 双存储、HTTP/ASGI 与 OpenAPI 3.1）

## 1. Scope

- 在 `src/veronica/adapters/store_boundary.py` 新增框架无关协议 `AgentSessionStorePort`（保持既有 `AgentStorePort` 与 3 库审计快照 `AGENT_STORE_FILENAMES` 100% 向后兼容），并在 `SqliteAgentStoreBundle` 落地独立第 4 个 WAL+FULL SQLite 存储 `bp01_agent_sessions.sqlite`（含 `agent_sessions` 与 `agent_session_messages` 表，防符号链接校验）。
- 在 `src/veronica/adapters/postgres_store_boundary.py` 为 `PostgresAgentStoreBundle` 实现对等 `AgentSessionStorePort`（`bp01_agent_sessions` 与 `bp01_agent_session_messages` 按 `tenant_id` 严格隔离，复用 `_SCHEMA_INIT_LOCK_KEYS` 建表互斥、CT707 `tenant_operation_lock()` 分布式 fencing 与 CT711 断连自愈）。
- 实现 **BP03R2 显式删除治理**：删除会话物理擦除 `system_prompt` 与全部历史消息行，仅保留最小不可变墓碑（`state = 'deleted'`、`erased_message_count`、`deleted_by_principal_id`、`deleted_reason`、`tombstone_digest = sha256(...)`），且禁止向已删除会话继续执行轮次（`403 agent-session-deleted`）。
- 在 `src/veronica/governed_agent_runner.py` 新增 `create_session`、`list_sessions`、`get_session`、`delete_session` 与 `execute_session_turn`（支持单轮对话及带 `tools`/`allowed_tools` 的 B08 受治理工具循环，自动加载并持久化多轮消息上下文，仅在 LLM 轮次成功后落盘新消息，受同一把租户分布式锁保护）。
- 在 `src/veronica/tenant_runtime.py`（HTTP `GET`/`POST`/`DELETE` + OpenAPI 3.1 共 21 路径）与 `src/veronica/adapters/http_boundary.py`（ASGI `GET`/`POST`/`DELETE`）暴露：
  - `POST /v1/tenants/<t>/agent/sessions`
  - `GET /v1/tenants/<t>/agent/sessions`
  - `GET /v1/tenants/<t>/agent/sessions/<sid>`
  - `DELETE /v1/tenants/<t>/agent/sessions/<sid>`
  - `POST /v1/tenants/<t>/agent/sessions/<sid>/turns`
- RBAC 职责分离：复用既有权限集合零破坏升级（`agent_operator` 仅可读写/删除本人会话，`tenant_admin` 支持跨主体应急删除会话，`auditor` 仅可见非 PII 墓碑/元数据且禁止读取会话正文或写入）。
- 新增/扩展集成测试覆盖 SQLite A2、mocked PostgreSQL A3（及可选真实 Docker Postgres 16）、ASGI/HTTP `DELETE`、RBAC 职责分离、跨重启持久化、BP03R2 物理擦除验证与 OpenAPI 3.1（21 路径）。

## 2. Non-goals

- 不破坏既有 3 库 `veronica-governed-agent-audit-snapshot-v1` 格式与 Go Witness 验真契约。
- 不引入第三方依赖（保持 `pyproject.toml: dependencies = []`）。
- 不修改 `spec/contract/source_inputs/` 或任何诚实成熟度标志。

## 3. 适用权威输入与所有权边界

- 执行基线：CT715 合入后的 `main` 基线（分支 `codex/ct716-governed-agent-sessions-bp03r2-deletion`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT716_GOVERNED_AGENT_SESSIONS_AND_BP03R2_DELETION.md`
  - `STATUS.md`
  - `src/veronica/adapters/__init__.py`
  - `src/veronica/adapters/store_boundary.py`
  - `src/veronica/adapters/postgres_store_boundary.py`
  - `src/veronica/adapters/http_boundary.py`
  - `src/veronica/governed_agent_runner.py`
  - `src/veronica/tenant_runtime.py`
  - `tests/integration/test_governed_agent_runner.py`
  - `tests/integration/test_asgi_adapter.py`
  - `tests/integration/test_postgres_store_adapter.py`
  - `tests/integration/test_rbac_policy.py`

## 4. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 受治理 Agent 产品闭环（CT716–CT719 第 1 片，非正式 Gate 声明）

## 5. 验证计划

1. `git diff --check`、白名单核对与 `src/veronica/` 零测试库导入检查。
2. 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`）执行 `test_governed_agent_runner`、`test_asgi_adapter`、`test_postgres_store_adapter`、`test_rbac_policy`、`test_go_witness_cross_language` 全绿。
3. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 6. 停止条件与 Rollback

- 停止条件：任何 BP03R2 擦除残留、跨主体/跨租户泄漏、既有审计快照或 Go Witness 破坏、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前废弃分支；已合入则通过显式新 Commit 回滚。

## 7. 偏差与剩余风险

- **验证结论**：
  - 双版 Python（Apple CPython `3.9.6` & `mise` Python `3.13.16`，`-W default` 零警告）：5 套定向集成（`test_governed_agent_runner`、`test_asgi_adapter`、`test_postgres_store_adapter`、`test_rbac_policy`、`test_go_witness_cross_language`）**23/23 OK（4 skipped）** + `test_multitenant_runtime` **10/10 OK**；实证 SQLite `PRAGMA secure_delete = ON` 下 `.sqlite` 与 `-wal` 原始字节零残留擦除、OpenAPI 3.1 共 21 路径、HTTP/ASGI `DELETE` 一致（`405`/`413`/`401`/`200`）与 RBAC 零 PII 职责分离。
  - `git diff --check` 无告警，`src/veronica/` 零测试库导入，`AGENT_STORE_FILENAMES` 与 3 库审计快照/Go Witness 100% 向后兼容。
  - 独立只读审查首轮提出 1 项 P1（`PRAGMA secure_delete = ON` 物理字节擦除）、3 项 P2（`allowed_tools=None` 对齐、HTTP `do_DELETE` `405`/`MAX_BODY_BYTES` 对齐、`wal_checkpoint` 移出 rollback 块）与 3 项 P3，全部修正后二轮终审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：真实 PostgreSQL 16 容器对 `bp01_agent_sessions` 表的实跑复验纳入 CT719 全栈实机封板；本切片不构成正式 Gate 声明。
