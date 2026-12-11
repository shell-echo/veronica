# CT601 C4 B09 `dispatch_r36` 与 B15 `provider_convergence_r36` 独立 SQLite 权威存储补齐

`in_progress`（阶段 C/D / 首个闭环直连持久化存储补齐 2/2）。承接 [CT600 `credential_r36` 与 `capacity_r36`](CT600_R36_C4_CREDENTIAL_AND_CAPACITY_STORES.md)，依据 accepted r36 `member08`（BP04 Dispatch Reliability & Provider Convergence）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B09` 与 `B15`），为 `dispatch_r36` 与 `provider_convergence_r36` 补齐各自独立的本地 SQLite 权威存储（100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`，零破坏原有 23/14 项组合模型测试），并将 `dispatch_v1` 与 `provider_convergence_v1` 在 C4 总账中从 `migrated_r36_partial` 推进至 `migrated_r36_core`（`72 core / 29 partial / 0 pending`）。完成后，首个可运行闭环 8 项靶子直连的全部核心 owner 持久化存储即 100% 就绪。

## 范围与权威

- **Scope**：
  1. 在 `spec/contract/source_inputs/dispatch_r36/` 新增：
     - `dispatch_store.py`：`DispatchKnowledgeStore`（`BP04 Dispatch Reliability Authority` 独立 SQLite 存储），覆盖 `begin_attempt`（初始 `possibly_dispatched`/`unknown`）、`record_observation`（冲突与丢响应保持 `unknown`，迟到观察使未消费 `retry` 失效并置 `pending_evidence=True`）、`reconcile`（需完整观察 cut，仅明确 `not_dispatched` 允许 `safe_action='retry'`）、`read_current`、`recover`；固化 4 项负向标志（`network_called=False`、`provider_invoked=False`、`semantic_completed=False`、`resource_settled=False`）；
     - `tests/test_dispatch_store.py`：正向/冲突保持 `unknown`/迟到观察使 `retry` 失效/漏观察 cut 拒绝/重开（`create=False`）/幂等与冲突/跨 lineage/损坏 JSON 与额外表回归测试；
  2. 在 `spec/contract/source_inputs/provider_convergence_r36/` 新增：
     - `convergence_store.py`：`ProviderConvergenceStore`（`BP04 Provider Convergence Authority` 独立 SQLite 存储），覆盖 `open_convergence`、`record_observation`（同 `(source_id, source_sequence)` 变内容冲突、终态分歧保持 `unknown`、控制施加后迟到 `succeeded` 不恢复权限）、`apply_control`（`cancel`/`revoke`/`disconnect`）、`reconcile`（需完整观察与控制 cut，已控禁止收敛为 `reconciled_succeeded`）、`read_current`、`recover`；固化 4 项负向标志（`bp02_completed=False`、`resource_settled=False`、`dispatch_mutated=False`、`permission_restored=False`）；
     - `tests/test_convergence_store.py`：正向/同序号冲突/终态分歧/控制后迟到成功不恢复/重开（`create=False`）/幂等与冲突/跨 lineage/损坏 JSON 与额外表回归测试；
  3. 同步更新 C4 总账：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：`dispatch_v1`、`provider_convergence_v1` 更新为 `migrated_r36_core`；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：同步 `dispatch_r36` 与 `provider_convergence_r36` 的文件数与 `internal_deps`；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：更新 `72 core / 29 partial` 及 B09/B15 行。
- **Non-goals**：不修改原有 `dispatch.py`/`test_dispatch.py`/`convergence.py`/`test_convergence.py`；不发起真实网络调用、不写 BP02 完成或 B15 资源结算；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或 49 项新要求 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`9590c70e00c3f0a4b2dc2b53482ab56d37fba361`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT601_R36_C4_DISPATCH_AND_CONVERGENCE_STORES.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/dispatch_r36/dispatch_store.py`
  - `spec/contract/source_inputs/dispatch_r36/tests/test_dispatch_store.py`
  - `spec/contract/source_inputs/provider_convergence_r36/convergence_store.py`
  - `spec/contract/source_inputs/provider_convergence_r36/tests/test_convergence_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`dispatch_r36/tests`、`provider_convergence_r36/tests`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、破坏原有 `dispatch_r36`/`provider_convergence_r36` 套件、双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
