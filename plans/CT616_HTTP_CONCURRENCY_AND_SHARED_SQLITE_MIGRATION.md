# CT616 HTTP 服务并发队列硬化（`request_queue_size=64`）与 `context_source_store.py` 共享 SQLite 事务迁移

`accepted`（阶段 AP00 可靠性硬化 + F-12 结构收债，非正式 Gate/部署资格声明）。承接 [CT615](CT615_CI_PACKAGING_AND_DEPLOY_BUNDLE.md)，修复 CT615 验证中在 macOS 暴露的 stdlib `ThreadingHTTPServer` 默认 `request_queue_size=5` 在高并发突发连接下偶发 `ConnectionResetError` 的可靠性缺陷，并将 `workspace_writer_r36/context_source_store.py` 迁移至 `shared_store_r36.sqlite_tx.open_uri_transaction`（只读 `mode=ro` 事务），收尾结构债。

## 范围与权威

- **Scope**：
  1. `src/veronica/http_server.py`：定义 `_VeronicaThreadingHTTPServer(ThreadingHTTPServer)`，设置 `request_queue_size = 64`、`daemon_threads = True`、`allow_reuse_address = True`，并在 `serve_http` 中使用该子类（零未锁第三方依赖、零 `test_*`/`unittest` 导入）。
  2. `tests/integration/test_concurrency_and_fault_injection.py`：新增 16 线程并发 HTTP 写爆发测试，验证 `16/16` 全返回 `200` 且精确收敛 `(1 fresh, 15 replays)`，零 `ConnectionResetError`。
  3. `spec/contract/source_inputs/workspace_writer_r36/context_source_store.py`：将原裸 `sqlite3.connect(self._database_uri, uri=True, isolation_level=None)` 迁移为 `shared_store_r36.sqlite_tx.open_uri_transaction(self._database_uri, write=False, create=False)`，保持原有 `OSError('workspace-context-source-unavailable')` 异常契约与全部行为 100% 兼容。
- **Non-goals**：不修改 `approval_use_r36/reservation_store.py` 或 `memory_r36/memory_tx.py`；不引入未锁第三方依赖；不声称正式 Gate、部署资格或生产批准已通过。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c56c6cae0ede729a4f3a4ba080631c0d1a14f70c`（分支 `codex/ct615-ci-packaging-and-deploy-readiness`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT616_HTTP_CONCURRENCY_AND_SHARED_SQLITE_MIGRATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `src/veronica/http_server.py`
  - `tests/integration/test_concurrency_and_fault_injection.py`
  - `spec/contract/source_inputs/workspace_writer_r36/context_source_store.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `workspace_writer_r36.test_context_source_store`、`workspace_writer_r36.test_context_disclosure`、`tests.integration.test_concurrency_and_fault_injection`、`tests.integration.test_deployment_bundle`、`tests.integration.test_first_loop_8_targets`、`shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - 定向与集成回归（`workspace_writer_r36.test_context_source_store`、`workspace_writer_r36.test_context_disclosure`、`tests.integration.test_concurrency_and_fault_injection` 含 16 线程并发爆发、`tests.integration.test_deployment_bundle`、`tests.integration.test_first_loop_8_targets`、`shared_store_r36.test_c4_selection_integrity`）：CPython `3.9.6`（39/39 OK）与 `3.13.16`（39/39 OK）双绿；
  - `workspace_writer_r36` 全量回归：CPython `3.9.6`（185/185 OK）与 `3.13.16`（185/185 OK）双绿，`git diff --check` 零告警。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 审查精确候选提交 `e77db882` 结论：**`P1 = 0, P2 = 0, P3 = 1`**（一次通过；唯一 P3 为 `context_source_store.py:91` 未显式传 `isolation_reason='workspace-context-source-isolation'`，非阻塞，上层已按 `ValueError` fail-closed 处理）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险**：`approval_use_r36/reservation_store.py` 单体拆分可按需在后续低风险维护切片处理；本切片不构成正式 Gate 或生产批准声明。
