# CT711：方案 A3 `PostgresAgentStoreBundle` PostgreSQL 重启/断连透明自愈重连（Failover Auto-Reconnect）

## 1. 背景与根因

在真实阿里云新加坡双主机 `linux/amd64` VPC 跨机联调（Stage 8：节点 1 `postgres:16-alpine` 停服→节点 2 `/ready` 降级 `503`→节点 1 重启 PostgreSQL→节点 2 `/ready` 恢复 `200`）中，暴露出 `PostgresAgentStoreBundle` 的两项真实生产恢复缺陷：

1. `_ensure_connected()` 仅判断 `self._conn is not None`，未检查 `self._conn.is_closed()`，且 `tenant_operation_lock()` 首次获取锁遇到陈旧/已断连 socket 时仅调用 `_drop_connection()` 并向外抛错（导致数据库恢复后的首个请求返回瞬时 `500`，直到第二次请求才新建连接恢复）。
2. `_ensure_connected()` 连接失败时调用了 `self.close()`（永久将 `self._closed = True`），而非 `self._drop_connection()`；若在数据库短暂停服窗口收到请求，会将该租户实例永久锁死在 `postgres-store-closed`，即使数据库随后恢复也无法自动重连。

## 2. Scope

- 仅修改 `src/veronica/adapters/postgres_store_boundary.py`：
  - 新增纯 stdlib 连接状态与陈旧断连判别辅助函数 `_is_conn_closed()` 与 `_is_stale_connection_error()`（显式排除 `TimeoutError`，避免将 `postgres-advisory-lock-timeout` 误判为断连）。
  - 加固 `_ensure_connected()`：
    - 当 `self._advisory_lock_depth > 0` 且连接已失效/关闭时，**严禁静默重连丢失会话级分布式锁**，立即 fail-closed 抛出 `ConnectionError('postgres-advisory-lock-connection-lost')`。
    - 当 `self._advisory_lock_depth == 0` 且已有连接已关闭时，先调用 `_drop_connection()` 再建立新连接。
    - 建连或 `_init_schemas()` 失败时调用 `_drop_connection()` 清理事件循环与线程，**不得**设置 `self._closed = True`（`self._closed` 仅在显式调用 `close()` 时置为 `True`）。
  - 加固 `tenant_operation_lock()`：在 `self._advisory_lock_depth == 0`（尚未持有锁且尚未执行任何业务读/写）获取会话级 advisory lock 阶段，若命中陈旧断连错误，调用 `_drop_connection()` 后透明重连并**最多重试 1 次**；非断连错误或锁等待超时保持原 fail-closed 语义。
  - 新增 `_run_db_op()` 供全部直接端口方法统一使用：锁外幂等只读操作（`get_grant`/`list_grants`/`used_tokens_for_grant`/`next_turn_seq`/`export_store_audit_stats`）命中陈旧断连时可丢弃旧连接并透明重连重试 1 次；锁外写操作仅丢弃死连接并原样向上抛错（绝不静默重放可能已提交的写操作）；持有锁期间（`depth > 0`）绝不静默重连。
- 在 `tests/integration/test_postgres_store_adapter.py` 补齐裸 stdlib mocked-`asyncpg` 回归测试，覆盖：
  - 建连失败清理资源但保持 `_closed == False`，随后数据库恢复时同一实例透明成功；
  - `is_closed() == True` 触发主动重建连接；
  - `tenant_operation_lock()` 半开陈旧断连透明 1 次重连自愈（且 `TimeoutError` 不误重试）；
  - 锁内（`depth > 0`）断连严格 fail-closed 抛 `postgres-advisory-lock-connection-lost`（绝不静默丢失分布式锁）；
  - 直接读操作陈旧断连透明自愈与直接写操作丢弃死连接但不静默重试。

## 3. Non-goals

- 不新增任何第三方依赖（保持 `pyproject.toml: dependencies = []` 与惰性导入 `asyncpg`）。
- 不引入连接池重构或变更既有 SQL Schema、公开 CLI/HTTP 接口或诚实成熟度标志。
- 不修改 `spec/contract/source_inputs/`、`tools/witness_go/` 或 `.dockerignore`。
- 不声明正式 `PlatformIntegrationGate` / `DeploymentQualificationGate` / `ProductionApproval` 通过。

## 4. 适用权威输入与所有权边界

- 执行基线：`main` @ `b1220fbc`（分支 `codex/ct711-postgres-auto-reconnect-on-failover`）。
- 权威输入：根 `AGENTS.md`、`STATUS.md`、`plans/README.md`、`plans/CT707_POSTGRES_ADVISORY_LOCK_FENCING.md`。
- 修改白名单：
  - `plans/README.md`
  - `plans/CT711_POSTGRES_AUTO_RECONNECT_ON_FAILOVER.md`
  - `STATUS.md`
  - `src/veronica/adapters/postgres_store_boundary.py`
  - `tests/integration/test_postgres_store_adapter.py`

## 5. 状态 / 阶段

- 当前状态：`accepted`
- 所属阶段：AP00 / 方案 A3 多主机 PostgreSQL 故障恢复加固（非正式 Gate 声明）

## 6. 验证计划

1. `git diff --check` 与白名单核对。
2. 零测试库泄漏检查（`src/veronica/` 不得导入 `unittest`/`pytest`/`test_`）。
3. 双版 Python（Apple CPython `3.9.6` 与 `mise` Python `3.13.16`）执行 `tests/integration/test_postgres_store_adapter.py` 与 `tests/integration/test_governed_agent_runner.py`。
4. 独立只读 reviewer 审查精确 candidate Commit，要求 `P1=0, P2=0, P3=0`。

## 7. 停止条件与 Rollback

- 停止条件：任何锁安全性回归（如持有锁期间静默重连或写操作静默重试）、双版测试失败或独立审查存在未关闭 finding。
- Rollback：未合入前可直接废弃本分支；已合入则通过新显式回滚 Commit 恢复，不重写共享历史。

## 8. 偏差与剩余风险

- **验证结论**：
  - 双版 Python（Apple CPython `3.9.6` 与 `mise` Python `3.13.16`）执行 `tests/integration/test_postgres_store_adapter.py` + `tests/integration/test_governed_agent_runner.py` 均为 **15/15（11 OK, 4 skipped）**；`git diff --check` 无告警，`src/veronica/` 零测试库导入与零新增外部依赖。
  - 独立只读审查首轮发现 2 项 P2 与 1 项 P3（排除 `PermissionError` 等非网络 `OSError` 子类、Python 3.9 `socket.timeout` 纳入 `_TIMEOUT_ERRORS`、补齐分类矩阵与锁内半开断连测试），修正后二轮独立复审通过 **`P1=0, P2=0, P3=0`**。
- **剩余风险**：真实跨主机 VPC PostgreSQL 停服恢复后的首请求 `200` 自愈将在随后的阿里云新加坡双主机 `linux/amd64` 实机 8 阶段联调（CT712）中实证闭环；本切片不构成正式 `PlatformIntegrationGate` / `ProductionApproval` 声明。
