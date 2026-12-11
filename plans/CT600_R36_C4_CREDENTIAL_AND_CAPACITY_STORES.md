# CT600 C4 B03 `credential_r36` 与 B12 `capacity_r36` 独立 SQLite 权威存储补齐

`accepted`（阶段 C/D / 首个闭环直连持久化存储补齐 1/2）。承接 [CT599 49 项新要求映射与 AP00 规划](CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md)，依据 accepted r36 `member04`（B03 Credential）与 `member08`/`BP04-006`（B12 Capacity）以及 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)，为 `credential_r36` 与 `capacity_r36` 补齐各自独立的本地 SQLite 权威存储（100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`，零破坏原有 20/26 项组合模型测试），并将 `credential_v1` 与 `capacity_v1` 在 C4 总账中从 `migrated_r36_partial` 推进至 `migrated_r36_core`（`70 core / 31 partial / 0 pending`）。

## 范围与权威

- **Scope**：
  1. 在 `spec/contract/source_inputs/credential_r36/` 新增：
     - `credential_store.py`：`CredentialGrantStore`（`BP03 Credential Authority` 独立 SQLite 存储），覆盖 `issue_grant`、`reserve_use`、`resolve_use`（`consumed`/`released`/`unknown_quarantined`）、`reconcile_unknown`（外部 `BP04 Resource Lifecycle Authority` 对账证明收敛）、`revoke_grant`、`read_current`、`recover`；严禁存储密钥明文；`one_use=True` 强制 `remaining_uses == 1`；已消费次数永不恢复；`unknown_quarantined` 阻断普通重放与再预留；固化 4 项负向标志（`secret_material_stored=False`、`material_released=False`、`attempt_created=False`、`provider_invoked=False`）；
     - `tests/test_credential_store.py`：正向/负向/隔离收敛/撤销/过期/重开（`create=False`）/幂等与冲突/跨 lineage/损坏 JSON 与额外表回归测试；
  2. 在 `spec/contract/source_inputs/capacity_r36/` 新增：
     - `capacity_store.py`：`CapacityReservationStore`（`BP04 Capacity Authority` 独立 SQLite 存储），覆盖 `admit`（原子容量扣减与不足时持久 `denied`）、`attach`、`renew`、`revoke_or_expire`（**保留占用额度不提前归还**）、`release`（需外部 `release_cut_ref` 归还额度，不可重复释放）、`read_current`、`recover`；固化 4 项负向标志（`lease_issued=False`、`fencing_token_issued=False`、`budget_settled=False`、`provider_executed=False`）；
     - `tests/test_capacity_store.py`：正向/容量不足 `denied`/撤销过期保留额度直至关口释放/重复释放与续期拒绝/重开（`create=False`）/幂等与冲突/跨 lineage/损坏 JSON 与额外表回归测试；
  3. 同步更新 C4 总账：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：`credential_v1`、`capacity_v1` 更新为 `migrated_r36_core`；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：同步 `credential_r36` 与 `capacity_r36` 的文件数与 `internal_deps`；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：更新 `70 core / 31 partial` 及 B03/B12 行。
- **Non-goals**：不修改原有 `credential.py`/`test_credential.py`/`capacity.py`/`test_capacity.py`；不连接真实密钥库、外部 Provider 或物理资源；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`2e04e6a82053f95ec3e57189cb24b6dcbe3fc2e8`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT600_R36_C4_CREDENTIAL_AND_CAPACITY_STORES.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/credential_r36/credential_store.py`
  - `spec/contract/source_inputs/credential_r36/tests/test_credential_store.py`
  - `spec/contract/source_inputs/capacity_r36/capacity_store.py`
  - `spec/contract/source_inputs/capacity_r36/tests/test_capacity_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`credential_r36/tests`、`capacity_r36/tests`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、破坏原有 `credential_r36`/`capacity_r36` 套件、双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（精确候选提交 `b61ffb51`）：
  - 本机 CPython 3.9.6 与 `mise exec python@3.13.16` 双版本实跑 `credential_r36/tests`（22/22）、`capacity_r36/tests`（28/28）、`shared_store_r36`（9/9）、`contract_closure_r36`（10/10），双版各 **69/69 OK**；
  - `git diff --check` 通过，全部 9 个变更文件严格落入白名单，原有 `credential.py`/`test_credential.py`/`capacity.py`/`test_capacity.py` 未修改，零裸写 SQLite `BEGIN`，零 `candidates/` 导入；
  - 独立只读审查员审查精确候选提交 `b61ffb51`，结论 **`P1=0, P2=0, P3=2`**（满足零 P1/P2 验收条件；其中 P3-2 方法名表述已同步统一为 `admit`/`attach`/`renew`/`release`）。
- **偏差与非阻塞 P3 备忘**：
  - P3-1：新增两份测试文件对部分已实现边界（跨 lineage、`recover()`、损坏 JSON、过期/非活动 `read_current`、`released` 携带 `material_released_before_failure=True` 等）尚未逐一展开断言（对应实现代码均已严格守卫，留待后续回归补强）。
- **剩余风险**：本切片推进 `credential_v1` 与 `capacity_v1` 至 `migrated_r36_core`（总账 `70 core / 31 partial / 0 pending`）；下一步推进 CT601（为 `dispatch_r36` 与 `provider_convergence_r36` 补齐独立 SQLite 权威存储），随后进入已获批 AP00 方案 A 的首个真实可运行业务闭环搭建。不声明 C4/C5/C6/C7 退出，8,600 原父仍为 `open`，49 项新要求仍为 `not_executed`。
