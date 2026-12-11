# CT589 C4 B05 Context 修订、History Cut 发行与父子联合源绑定存储（`context_r36`）

`accepted`（阶段 C/D / B05 补齐）。承接 [CT588 B00 `foundation_r36`](CT588_R36_C4_B00_FOUNDATION_PRIMITIVES_AND_SURFACES.md)，依据 accepted r36 `member02`（`BP01` 含 `010`）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A03` / `B05`），新建第 24 个 `r36_canonical` 包 `spec/contract/source_inputs/context_r36/`，在 `BP01 Context Authority` 唯一事实写入边界下实现 `ContextHistoryStore` 本地 SQLite 存储，一次性迁移 B05 剩余全部 7 项旧候选（`context_v1`、`context_guard_v1`、`context_revision_issuance_v1`、`history_cut_issuance_v1`、`parent_context_binding_v1`、`parent_joint_source_binding_v1`、`parent_workspace_binding_v1`，将全仓 `pending_c4_r36_migration` 从 25 降至 18）。

## 范围与权威

依据 accepted r36 `member02` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A03`、`B05`：`BP01 Context Authority` 独占 Context/History/Parent binding 事实写入，绝不写 Execution/Resource/Authorization 事实；消费 `B03` 授权与 `B13` DataHandling 受保护当前决策；所有状态对象自包含摘要封存并强绑定 `lineage_ref == self._lineage.principal`）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/context_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `context_store.py`：
       - `IssueHistoryCutCommand` → 不可变 `HistoryCut`（`cut_identity`、`work_order_identity`、`source_refs` 规范有序去重、`watermark_sequence` 严格正整数、`valid_from`/`expires_at`、自包含摘要）；
       - `IssueContextRevisionCommand` → 不可变递增 `ContextRevision`（首版或按 `expected_previous` 推进 revision；受 `context_guard` 保护，必须消费有效未撤销未过期的 `B13 DataHandlingDecision` 与受保护帧；可选引用已提交同工单 `HistoryCut`）；
       - `BindParentJointSourceCommand` → 不可变 `ParentJointBinding`（将 `parent_run_ref`、`child_run_ref`、`parent_context_ref`、`history_cut_ref`、`workspace_assignment_ref` 在同一 `work_order_identity` 与 `lineage` 下原子联合绑定，强制 `parent_context_ref` 与 `history_cut_ref` 均为本存储已提交同工单实体，禁止跨工单拼装或覆写）；
       - `read_current`（支持 `history_cut` / `context_revision` / `parent_joint_binding` 三类受保护当前读取）与 `recover`（受保护历史收据恢复）；
       - 自包含摘要验真函数：`history_cut_valid`、`context_revision_valid`、`parent_joint_binding_valid`；
       - 全部 `ContextReceipt` 与 outbox publication 固化不可变负向标志：`execution_mutated=False`、`resource_mutated=False`、`workspace_merged=False`、`read_policy_issued=False`、`billing_settled=False`。
     - `test_context_store.py`：覆盖 HistoryCut 发行、ContextRevision 首版与递增修订、B13 DataHandling 门控（拒绝 denied/revoked/expired/内存篡改）、ParentJointBinding 联合绑定与跨工单拒绝、幂等重放与请求冲突、跨 lineage `read_current`/`recover` 拒绝、自包含摘要验真、损坏 JSON 解码拒绝及额外表拒绝；
     - `README.md`：记录 B05 `BP01 Context Authority` 独立边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 B05 剩余 7 项旧候选至 `migrated_r36_core`（`selected_r36_module = context_r36`；总计更新为 `50 core / 33 partial / 18 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `context_r36` 为第 24 个 `r36_canonical` 包（总计 33 目录 / `24 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B05 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `24`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `24`。
- **Non-goals**：不修改 `workspace_writer_r36`、`execution_lifecycle_r36` 或 `data_handling_r36` 生产代码；不越界写 Execution/Resource/Workspace merge 事实；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`7148c7d69a83e2bd61332494a3c25975776110b2`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT589_R36_C4_B05_CONTEXT_AND_HISTORY_CUT_STORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/context_r36/README.md`
  - `spec/contract/source_inputs/context_r36/context_store.py`
  - `spec/contract/source_inputs/context_r36/test_context_store.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`context_r36.test_context_store`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）、`data_handling_r36.test_data_handling_stores`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、越界写 Execution/Resource 事实、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 7 个受影响套件（`context_r36.test_context_store`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件、`data_handling_r36.test_data_handling_stores`），均 **27/27 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮检出 `0 P1 / 1 P2 / 2 P3`（`IssueContextRevisionCommand` 与 `BindParentJointSourceCommand` 写路径引用 `HistoryCut` 时补齐 `window_active(..., command.issued_at)`、`IssueHistoryCutCommand` 禁止在签发时刻签发已过期切面、独立验真函数补齐 `revision`/`previous_ref` 约束）；全部修复并补齐回归用例后，独立复审确认 **P1=0, P2=0, P3=0**。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包基线，待后续集中刷新全 24+ 包基线。
- **剩余风险**：
  - 全仓剩余 `pending_c4_r36_migration` 已压减至 **18 项**（集中在 B07 Capability/Skill 6 项、B08 Module/Skill 3 项、B20 后置规则 3 项、B14 安全 2 项、B17 运维 2 项、B15 交接 1 项、B16 可靠性 1 项）；
  - 8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
