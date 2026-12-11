# CT578 C4 抽取全仓共享受控 SQLite 事务与规范 JSON/摘要层（收债 F-12）

`accepted`（阶段 C / C4 结构收债）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C 第二项任务，建立全仓统一的共享底层 `spec/contract/source_inputs/shared_store_r36/sqlite_tx.py`（兼容 CPython 3.9 与 3.13），将 7 个核心 r36 SQLite 存储模块（同时覆盖依赖 `technical_accounting_r36.common` 的 CT572–CT575 全部 4 个包）迁移至统一事务/隔离/耐久/容错回滚实现，并在 `test_content_safety_store.py` 补齐 WAL 下显式 `PRAGMA main.synchronous = FULL`，使 `workspace_writer_r36` 在 CPython 3.9.6 与 3.13.16 下均达成 182/182 全绿。

## 范围与权威

依据 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C（关闭独立审查 F-12 结构债）及 [CT577 基线统一](CT577_R36_C4_PYTHON_BASELINE_UNIFICATION.md)。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/shared_store_r36/`（兼容 CPython 3.9 与 3.13）：
     - `sqlite_tx.py`：提供 `canonical_json`、`sha256_digest`、`open_uri_transaction`、`existing_conn_transaction`、`init_event_outbox_tables`、`load_event_outbox_rows`，统一封装 `PRAGMA read_uncommitted == (0,)`、`PRAGMA main.synchronous = FULL`（及 `(2, 3)` 核验）、`journal_mode` 校验、`BEGIN IMMEDIATE`/`BEGIN DEFERRED`、异常容错 `ROLLBACK` 与 `sqlite_master` 表集合校验。
     - `test_sqlite_tx.py` 与 `README.md`：直接验证 `canonical_json`、`sha256_digest`、URI 事务与已有连接事务的隔离/耐久/日志模式/故障回滚及多余表拒绝。
  2. 将以下 7 个核心 r36 SQLite 事务实现迁移至 `shared_store_r36.sqlite_tx`（严格保持原有错误码与全部领域语义不变）：
     - `technical_accounting_r36/common.py`（联动 `usage_store`、`budget_settlement_store`、`resource_cleanup_r36`、`capability_grant_r36`、`artifact_eligibility_r36`）
     - `execution_lifecycle_r36/execution_store.py`
     - `contract_subject_r36/kernel_freeze_decision_store.py`
     - `contract_subject_r36/kernel_freeze_publication.py`
     - `contract_subject_r36/artifact_result_store.py`
     - `workspace_writer_r36/context_merge_store.py`
     - `workspace_writer_r36/content_safety_store.py`
  3. 在 `workspace_writer_r36/test_content_safety_store.py` WAL 测试中补齐 `writer_conn.execute('PRAGMA main.synchronous = FULL')`，修复 Apple Xcode Python 3.9.6 系统 `libsqlite3` 下 WAL 默认 `synchronous=NORMAL(1)` 导致的 1 项宿主测试失败。
- **Non-goals**：不改变任何领域语义、错误码或表结构；不拆分 `approval_use_r36/reservation_store.py` 单体或归并 110 个旧候选（留待阶段 C 后继切片）；不改变原父 `open` 或原案例 `not_executed` 状态；不声明正式 Gate。

## 所有权、验证、停止与回滚

- **Execution baseline**：`111b5951ae6955800df578e9f705d6bb14e06c36`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/shared_store_r36/README.md`
  - `spec/contract/source_inputs/shared_store_r36/sqlite_tx.py`
  - `spec/contract/source_inputs/shared_store_r36/test_sqlite_tx.py`
  - `spec/contract/source_inputs/technical_accounting_r36/common.py`
  - `spec/contract/source_inputs/execution_lifecycle_r36/execution_store.py`
  - `spec/contract/source_inputs/contract_subject_r36/kernel_freeze_decision_store.py`
  - `spec/contract/source_inputs/contract_subject_r36/kernel_freeze_publication.py`
  - `spec/contract/source_inputs/contract_subject_r36/artifact_result_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/context_merge_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/content_safety_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_content_safety_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`shared_store_r36`、`execution_lifecycle_r36`、`technical_accounting_r36`、`resource_cleanup_r36`、`capability_grant_r36`、`artifact_eligibility_r36`、`contract_subject_r36`（freeze & artifact result 套件）以及 `workspace_writer_r36` 全量 182 项单测；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、错误码或领域语义漂移、任一受影响套件在任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **双版本 Python 全量实跑**：
  - 核心 10 个套件（`shared_store_r36.test_sqlite_tx`、`execution_lifecycle_r36.test_execution_store`、`technical_accounting_r36.test_technical_accounting`、`resource_cleanup_r36.test_cleanup_store`、`capability_grant_r36.test_grant_store`、`artifact_eligibility_r36.test_eligibility_store`、`contract_subject_r36` 冻结与结果存储 4 个套件）：CPython 3.9.6 **68/68 OK**，CPython 3.13.16 **68/68 OK**；
  - `workspace_writer_r36` 全量 16 个测试模块：CPython 3.9.6 **182/182 OK**，CPython 3.13.16 **182/182 OK**（修复了 Apple Xcode Python 3.9.6 WAL 默认 `synchronous=NORMAL` 的测试夹具差异）；
  - 双版本合计各 **250/250 OK**。
- **Git 与白名单检查**：`git diff --check` 退出码 0，全部修改严格落入 CT578 白名单。
- **独立只读审查**：未参与实现的独立审查者审查候选提交 `1f9d532a`，结论 **P1=0、P2=0、P3=4**；4 项 P3 建议（`open_uri_transaction` / `existing_conn_transaction` 防御性参数校验、移除冗余 `event_limit` 参数、补齐共享层单测 `record_size_reason` 与 `history_count_reason` 边界断言）已全部吸收并双版本复测通过。

## 偏差与剩余风险

- **无范围偏差**。
- **剩余结构债（留待阶段 C 后继切片）**：其余仍保有独立 SQLite 事务实现的旧模块（如 `approval_use_r36/reservation_store.py` 等）、`reservation_store.py` 单体拆分与 `spec/contract/candidates/` 下 110 个旧候选归并留待阶段 C 后继切片处理。
- **成熟度边界不变**：本切片属于 C4 结构收债，不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 尚未执行的事实。
