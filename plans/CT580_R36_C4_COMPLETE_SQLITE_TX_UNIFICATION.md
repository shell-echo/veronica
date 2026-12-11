# CT580 C4 全仓 18 个规范 `*_r36` 包 SQLite 事务层 100% 统一与裸事务禁止护栏（收尾 F-12）

`accepted`（阶段 C / C4 结构收债收尾）。承接 [CT578 共享 SQLite 事务层](CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md) 与 [CT579 C4 唯一现行实现选定](CT579_R36_C4_CANDIDATE_CONSOLIDATION_AND_SELECTION.md)，将剩余 6 个仍含独立 SQLite 事务实现的规范 `*_r36` 模块统一迁至 `shared_store_r36.sqlite_tx.existing_conn_transaction`，并在 `test_c4_selection_integrity.py` 中新增 AST/源码护栏，永久禁止 18 个 `r36_canonical` 包在 `shared_store_r36/sqlite_tx.py` 之外裸写 SQLite `BEGIN` 事务，彻底关闭独立审查结构债 F-12 中的重复事务护栏问题。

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

## 验证与审查结果

- **双版本 Python 全量实跑**：
  - `shared_store_r36`（`test_sqlite_tx.py` + `test_c4_selection_integrity.py`，含自定义 `error_factory` 4 护栏单测与 18 个 `r36_canonical` 包零裸写 `BEGIN` AST 护栏）：CPython 3.9.6 **9/9 OK**，CPython 3.13.16 **9/9 OK**；
  - `assessment_environment_r36`：CPython 3.9.6 **122/122 OK**，CPython 3.13.16 **122/122 OK**；
  - `evidence_trust_r36`：CPython 3.9.6 **61/61 OK（1 skipped）**，CPython 3.13.16 **61/61 OK**；
  - `approval_use_r36`：CPython 3.9.6 **128/128 OK**，CPython 3.13.16 **128/128 OK**；
  - `provider_r36`：CPython 3.9.6 **178/178 OK**，CPython 3.13.16 **178/178 OK**；
  - `memory_r36/tests/test_memory_tx.py`：CPython 3.13.16 **19/19 OK**（Apple Xcode Py3.9.6 `set_authorizer(None)` 为已知宿主 CPython 3.9 缺陷）；
  - CT578 旧调用方回归（`workspace_writer_r36.test_content_safety_store` 7/7、`contract_subject_r36.test_artifact_result_store` 15/15）：双版全绿。
- **Git 与白名单检查**：`git diff --check` 退出码 0，累计变更全部落入 CT580 白名单。
- **独立只读审查与闭环**：
  - 初审候选 `46628027` 发现 2 项 P1（`approval_use_r36` 丢失 `ReservationRejected`、`witness_scenario_r36` 丢失 `Rejection` 与前缀）及 2 项 P3；
  - 经 `64ee9ab2` 与 `57944765` 两轮修正并新增 `error_factory` 支持及扩展 `executescript`/`BEGIN;` AST 护栏后，原独立审查者对精确提交 `57944765` 给出终审结论：**通过（P1=0、P2=0、P3=1）**。

## 偏差与剩余风险

- **无范围偏差**。
- **宿主环境限制（审查 P3 注记）**：当前本机 Py3.9.6 / Py3.13.16 环境未安装第三方依赖 `cbor2`/`jsonschema`/`referencing`/`rfc8785`，`witness_scenario_r36/tests/` 因 `branch.py` 动态加载旧 `identity_v1/validate.py` 无法在本机直接实跑；已通过源码等价核对与 `shared_store_r36/test_sqlite_tx.py` 自定义 `error_factory` 4 护栏单测验证等价性，后续 C5 解耦 `witness_scenario_r36` 对旧 `candidates/identity_v1` 动态加载时将在完整依赖环境中补跑。
- **成熟度边界不变**：本切片关闭了全仓 18 个 `r36_canonical` 包的 SQLite 事务层重复实现债（F-12 事务护栏部分 100% 收口），不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 状态。
