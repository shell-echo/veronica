# CT580 C4 全仓 18 个规范 `*_r36` 包 SQLite 事务层 100% 统一与裸事务禁止护栏（收尾 F-12）

`in_progress`（阶段 C / C4 结构收债收尾）。承接 [CT578 共享 SQLite 事务层](CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md) 与 [CT579 C4 唯一现行实现选定](CT579_R36_C4_CANDIDATE_CONSOLIDATION_AND_SELECTION.md)，将剩余 6 个仍含独立 SQLite 事务实现的规范 `*_r36` 模块统一迁至 `shared_store_r36.sqlite_tx.existing_conn_transaction`，并在 `test_c4_selection_integrity.py` 中新增 AST/源码护栏，永久禁止 18 个 `r36_canonical` 包在 `shared_store_r36/sqlite_tx.py` 之外裸写 SQLite `BEGIN` 事务，彻底关闭独立审查结构债 F-12 中的重复事务护栏问题。

## 范围与权威

依据 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C、[CT578](CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md) 与 [R36_C4_IMPLEMENTATION_SELECTION.md](contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md)。

- **Scope**：
  1. 在 `spec/contract/source_inputs/shared_store_r36/sqlite_tx.py` 中为 `existing_conn_transaction` 增加 3 个显式布尔开关（保持默认向后兼容）：
     - `check_durability_on_read=False`（允许对读事务同样核验耐久/日志模式，兼容 `approval_use_r36`、`provider_r36`、`witness_scenario_r36`）；
     - `synchronous_first=False`（允许保持先校验 `synchronous` 再校验 `journal_mode` 的原有错误码优先级）；
     - `check_synchronous_on_memory=True`（允许 `:memory:` 连接跳过 `synchronous` 核验，兼容 `evidence_trust_r36/policy_store.py` 与 `memory_r36/memory_tx.py`）。
     同步在 `test_sqlite_tx.py` 补充对应单测。
  2. 将其余 6 个 `r36_canonical` SQLite 模块迁移至 `shared_store_r36.sqlite_tx.existing_conn_transaction`（严格保留原有错误码与全部领域语义）：
     - `approval_use_r36/reservation_store.py`
     - `assessment_environment_r36/lifecycle.py`
     - `evidence_trust_r36/policy_store.py`
     - `memory_r36/memory_tx.py`
     - `provider_r36/definition_issuance.py`
     - `witness_scenario_r36/registration.py`
  3. 同步更新 `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv` 中这 6 个包的 `internal_deps`，并在 `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py` 中新增测试，校验 18 个 `r36_canonical` 包的所有生产源码在 `shared_store_r36/sqlite_tx.py` 之外零裸写 `BEGIN` / `BEGIN IMMEDIATE` / `BEGIN DEFERRED`。
- **Non-goals**：不修改任何领域语义、错误码或表结构；不拆分 `approval_use_r36/reservation_store.py` 业务逻辑；不改动 9 个旧版非规范目录或 110 个旧候选；不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`57e8724115c32e8787f7976d1e81ab8252a372fd`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT580_R36_C4_COMPLETE_SQLITE_TX_UNIFICATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/shared_store_r36/sqlite_tx.py`
  - `spec/contract/source_inputs/shared_store_r36/test_sqlite_tx.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/approval_use_r36/reservation_store.py`
  - `spec/contract/source_inputs/assessment_environment_r36/lifecycle.py`
  - `spec/contract/source_inputs/evidence_trust_r36/policy_store.py`
  - `spec/contract/source_inputs/memory_r36/memory_tx.py`
  - `spec/contract/source_inputs/provider_r36/definition_issuance.py`
  - `spec/contract/source_inputs/witness_scenario_r36/registration.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`shared_store_r36`、`approval_use_r36`（128 项）、`assessment_environment_r36`、`evidence_trust_r36`、`provider_r36`（178 项）、`witness_scenario_r36`、`memory_r36/tests/test_memory_tx.py`（Py3.13 全绿，注记 Py3.9 Apple `set_authorizer(None)` 已知宿主限制）及 `workspace_writer_r36` 关键回归；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、错误码或领域语义漂移、任一受影响套件回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
