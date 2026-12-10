# CT586 C4 B18 客户端执行观察与恢复派生视图（`observation_r36`）与四阶段首个业务闭环贯通

`accepted`（阶段 C/D / B18 补齐与首个业务闭环四阶段贯通）。承接 [CT581 B02 `admission_r36`](CT581_R36_C4_BP03_WORKORDER_ADMISSION_STORE.md) 与 [CT585 C6 并发基线](CT585_R36_C6_SHARDED_CONFORMANCE_AND_ZERO_FAIL.md)，依据 accepted r36 `member02`/`member08` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A08` / `B18`），新建第 21 个 `r36_canonical` 包 `spec/contract/source_inputs/observation_r36/`，实现严格只派生、绝不新增 state writer 的客户端执行/整树/结果/保护性暂停观察与按 cut 重连恢复投影器，同步推进 B18 全部 10 项旧候选迁至规范 `r36`（`pending_c4_r36_migration` 从 44 降至 34），并端到端串联 `WorkOrderAdmissionStore (B02) → TwoTierGrantStore (B03) → ExecutionLifecycleStore (B04) → ClientObservationProjector (B18)`。

## 范围与权威

依据 accepted r36 `member02`/`member08` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A08`、`B18`：观察器只派生、不新增 state writer、保留源与 `current`/`history` 区分、不可见字段过滤、ack 不等于事实或 cleanup 结算）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/observation_r36/`（兼容 CPython 3.9 与 3.13，100% 只读派生、零 SQLite 写入、零裸写 `BEGIN`）：
     - `projector.py`：
       - `project_execution_observation(...)`：消费经受保护读取得到的 BP01 `ExecutionReceipt` 历史序列，强校验全部事件同 `(scope, authority, lineage)`、单调时间戳、有效 `publication` 负载及负向不变量，重构完整 `WorkOrder` + `AgentRun` 整树快照（区分 `root`/`child`、显式保留 `unresolved_runs` 与 `protective_intents`）；
       - 支持按 `after_sequence` 增量重连（`delta_events`）与按 `as_of_sequence` 历史切面重建，严格区分 `is_current_cut` 与历史切面；
       - 支持字段可见性过滤（`VisibilityPolicy`）与客户端 `ack` 记录（`record_client_ack`，显式固化 `fact_settled=False`、`cleanup_settled=False`、`billing_settled=False`）；
       - 全部输出对象显式固化不可变负向标志：`authoritative_writer_created=False`、`execution_mutated=False`、`cleanup_settled=False`、`billing_settled=False`、`operation_authorization_created=False`。
     - `test_observation_projector.py`：覆盖整树观察、按 cut 重连增量、历史 cut vs current cut 区分、未知结果 `unresolved` 不伪装终态、保护性暂停/取消 intent 投影、跨 lineage/跨 scope/篡改 publication/越界 `after_sequence`/`as_of_sequence` fail-closed 拒绝、字段可见性过滤、client ack 非结算不变量，以及 **4 阶段首个业务闭环端到端测试**（`B02 Admission → B03 TwoTierGrant → B04 ExecutionLifecycle → B18 ClientObservation`）。
     - `README.md`：记录 B18 只派生边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：B18 全部 10 项旧候选从 `pending_c4_r36_migration` 推进为 `migrated_r36_core` / `migrated_r36_partial`（`selected_r36_module = observation_r36`；总计更新为 `34 core / 33 partial / 34 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `observation_r36` 为第 21 个 `r36_canonical` 包；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数（30 目录 / `21 r36_canonical`）、B18 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `21`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `21`。
- **Non-goals**：不新增任何 SQLite state writer 或持久化观察表；不修改 BP01 `execution_lifecycle_r36`、BP02/BP03 `admission_r36`/`capability_grant_r36` 生产代码；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c0232561c928bf34f3215709b287c16099a9ed1b`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT586_R36_C4_B18_CLIENT_OBSERVATION_PROJECTOR.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/observation_r36/README.md`
  - `spec/contract/source_inputs/observation_r36/projector.py`
  - `spec/contract/source_inputs/observation_r36/test_observation_projector.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`observation_r36.test_observation_projector`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）、`admission_r36`、`execution_lifecycle_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、新增 state writer 或越界写 SQLite、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 8 个受影响套件（`observation_r36.test_observation_projector`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件、`admission_r36`、`execution_lifecycle_r36`），均 **40/40 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮发现 1 项 P1（receipt 历史连续性/乱序/截断/终态与 `unresolved` 互斥未重放校验）、3 项 P2（命令/事件摘要、publication 未知键注入与 `bool`/`int` 混淆、`record_client_ack` 未验 `observation_digest` 及切面字段）与 1 项 P3（`cmd.request` 去重与越 cut 事件 `work_order_identity` 校验）；修复后经独立复审确认 **P1=0, P2=0, P3=0**。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包实跑基线，待后续增量刷新全 21+ 包基线。
- **剩余风险**：
  - B18 的 5 项结果侧候选（`result_observation_v1`、`result_cut_resolution_v1`、`tree_result_observation_v1`、`joint_tree_result_observation_v1`、`tree_workorder_result_v1`）当前为 `migrated_r36_partial`（完整跨 owner 结果载荷与 B13 数据脱敏待 B13 DataHandling 迁入后合流）；
  - 全仓剩余 `pending_c4_r36_migration` 为 34 项；8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
