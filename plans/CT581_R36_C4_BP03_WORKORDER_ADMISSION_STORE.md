# CT581 C4 B02 BP03 `WorkOrderAdmissionStore`（`admission_r36`）与首个业务闭环前置链贯通

`in_progress`（阶段 C→D / C4 首个业务闭环缺失域补齐）。承接 [CT580 共享 SQLite 事务层收口](CT580_R36_C4_COMPLETE_SQLITE_TX_UNIFICATION.md) 与 [C4 选定报告](contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md)，依据 accepted r36 `04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`（WorkOrder admission）与 `ADR-BP00-009-R1`（Admission to execution sole-writer interface），建立 B02 规范 `spec/contract/source_inputs/admission_r36/` 独立 SQLite 存储，完成 `admission_v1` 向 r36 的正式迁移，并端到端串联 `WorkOrderAdmissionStore (BP03 B02) → TwoTierGrantStore (BP03 B03) → ExecutionLifecycleStore (BP01 B04)` 首个业务闭环前置链。

## 范围与权威

依据 accepted r36 `member04`（`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md:45-105`）、`ADR-BP00-009-R1`（`DECISIONS.md:3855-3888`）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B02`）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/admission_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx` 事务护栏，无裸写 `BEGIN`）：
     - `admission_store.py`：实现 `WorkOrderAdmissionStore`（BP03 Authorization Authority 本地 SQLite 存储），覆盖：
       - `WorkOrderAdmissionRequest` 不可变请求（绑定 `CommercialIntentSnapshot`、`CommercialGrantSnapshot`、`CommercialGrantStatusSnapshot`、`AdmissionPolicyRecord`、完整 4 元 `AccountingLineage`、authenticated `actor`、`planned_work_order_identity`、`requested_bounds`、`idempotency_key` 与自验证摘要）；
       - 全部上游快照与策略均经受保护 `VerificationFrame` 当前性验签（`verify_protected_frame`），拒绝跨 issuer / 跨 lineage / 过期 / 篡改 / 重复引用；
       - 严格三值结果 `admitted` / `rejected` / `unresolved`：仅当全部上游正项有效且 `requested_bounds` 严格收缩于 intent、grant 与 policy 三方边界内才发出 `admitted`；策略拒绝、商业撤销/过期/替代或越界收缩发出 `rejected`；上游 `unavailable` 发出 `unresolved`；
       - 同 `idempotency_key` 同负载幂等重放、同 `idempotency_key` 异负载冲突拒绝、同一 `planned_work_order_identity` 竞争准入拒绝；
       - 显式 `RevokeAdmissionCommand` 撤回已准入决定；受保护 `read_current_admitted(...)` 拒绝未准入/已撤回/已过期/跨 lineage 消费；受保护 `read_history(...)` / `recover(...)` 恢复完整历史；
       - 显式负向不变量：BP03 绝不创建 `WorkOrder`、执行 Grant、Capacity 预留或 `CredentialGrant`。
     - `test_admission_store.py`：覆盖 `admitted`/`rejected`/`unresolved`、三方边界收缩、跨 lineage/跨 issuer 拒绝、幂等重放与负载冲突、竞争 `planned_work_order_identity` 拒绝、撤回阻断当前读取、过期阻断当前读取、事务回滚/重启恢复、以及 **3 独立 SQLite 存储端到端闭环测试**（`WorkOrderAdmissionStore` → `TwoTierGrantStore` → `ExecutionLifecycleStore`）。
     - `README.md`：记录边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：`admission_v1` 从 `pending_c4_r36_migration` 更新为 `migrated_r36_core`（`selected_r36_module = admission_r36`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `admission_r36` 为第 19 个 `r36_canonical` 包；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新 B02 行与汇总计数（`29 core / 28 partial / 44 pending / 7 reference / 2 excluded`、`19 r36_canonical`）；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `19`。
- **Non-goals**：不修改 `execution_lifecycle_r36` 或 `capability_grant_r36` 已有生产代码；不删除旧 `spec/contract/candidates/admission_v1/`；不伪造真实外部商业系统、时钟或正式 Gate 结论；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`b4f223ac5b8d81ebe00eed7d0511a40a3cf671a9`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT581_R36_C4_BP03_WORKORDER_ADMISSION_STORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/admission_r36/README.md`
  - `spec/contract/source_inputs/admission_r36/admission_store.py`
  - `spec/contract/source_inputs/admission_r36/test_admission_store.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`admission_r36.test_admission_store`、`shared_store_r36.test_sqlite_tx`、`shared_store_r36.test_c4_selection_integrity`、`capability_grant_r36.test_grant_store`、`execution_lifecycle_r36.test_execution_store`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、越界写入 BP01 执行状态、绕过 `shared_store_r36` 裸写 `BEGIN`、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
