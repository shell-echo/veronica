# CT587 C4 B13 数据处理、隐私访问、数据生命周期与导出治理规范实现（`data_handling_r36`）

`in_progress`（阶段 C/D / B13 补齐）。承接 [CT586 B18 `observation_r36`](CT586_R36_C4_B18_CLIENT_OBSERVATION_PROJECTOR.md)，依据 accepted r36 `member04`/`member06`（`BP03R2-001-R2`）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A06` / `B13`），新建第 22 个 `r36_canonical` 包 `spec/contract/source_inputs/data_handling_r36/`，严格按原 owner 分离建立四个独立 SQLite 本地权威存储，迁移 B13 全部 4 项旧候选（`data_handling_v1`、`privacy_v1`、`lifecycle_v1`、`export_v1`，将全仓 `pending_c4_r36_migration` 从 34 降至 30）。

## 范围与权威

依据 accepted r36 `member04`/`member06` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A06`、`B13`：Data Handling、Privacy Access、Data Lifecycle、Export Governance 各自独立权威写入自身事实；不代写 BP03 read policy、OAD disposition 或其它原源 current；调用方不能自发 issuer 决定；删除/导出完成须独立充分证明，证据失效停止消费）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/data_handling_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `common.py`：B13 共享不可变引用/范围校验、受保护帧校验与通用本地事件日志辅助；
     - `handling_store.py`：
       - `DataHandlingStore`（`BP03R2 Data Handling Authority`，迁移 `data_handling_v1`）：签发、撤销、受保护读取与历史恢复 `DataHandlingDecision`（三值 `permitted`/`denied`/`unresolved`，分类标签、允许目的集、脱敏字段集、有效期窗 `[valid_from, expires_at)`）；
       - `PrivacyAccessStore`（`BP03R2 Privacy Access Authority`，迁移 `privacy_v1`）：消费受保护的 `ConsentProjection` 与 `DataHandlingDecision`，签发、撤销、受保护读取 `PrivacyAccessDecision`（Consent 缺失/过期/撤销/目的不覆盖强制阻断，不以投影替代原 Consent current）；
     - `lifecycle_export_store.py`：
       - `DataLifecycleStore`（`BP03R2 Data Lifecycle Authority`，迁移 `lifecycle_v1`）：管理 `retention`、`legal_hold` 施加/解除与 `deletion` 决定；活跃 `legal_hold` 阻断删除完成，删除完成必须提供独立充分证明，未知/不充分证明保持 `unresolved`；
       - `ExportGovernanceStore`（`BP03R2 Export Governance Authority`，迁移 `export_v1`）：消费受保护的 `DataHandlingDecision`、`PrivacyAccessDecision` 与 `DataLifecycleSnapshot`，签发导出治理决定与独立充分导出完成证明记录，上游任一证据失效/过期/撤销即阻断消费；
     - 全部四个权威存储均固化不可变负向标志（`read_policy_issued=False`、`oad_disposition_issued=False`、`deletion_executed_locally=False`、`export_transmitted_locally=False`、`billing_settled=False`）；
     - `test_data_handling_stores.py`：覆盖四个独立权威的正向/负向/撤销/过期/幂等/请求冲突/未知结果 `unresolved`/`legal_hold` 阻断/删除与导出独立充分证明/跨 lineage 隔离/提交前 `_history` 校验/额外表拒绝，以及四权威协作 + 与 `observation_r36` 脱敏字段合流的端到端测试；
     - `README.md`：说明 B13 四权威独立边界、负向不变量与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `data_handling_v1`、`privacy_v1`、`lifecycle_v1`、`export_v1` 为 `migrated_r36_core`（`selected_r36_module = data_handling_r36`；总计更新为 `38 core / 33 partial / 30 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `data_handling_r36` 为第 22 个 `r36_canonical` 包（总计 31 目录 / `22 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B13 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `22`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `22`。
- **Non-goals**：不合并四个 B13 权威为单一 SQLite 文件或单一聚合 writer；不修改已验收的 `artifact_eligibility_r36`/`observation_r36`/`admission_r36` 生产代码；不取代 `r34` 旧目录 `operation_payload_binding`/`projection_classification_binding`（其 OAD payload/projection 分类绑定升级待专门切片收口）；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`f4596b10ca5870faf48b055aa73a928c8534ca30`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT587_R36_C4_B13_DATA_HANDLING_PRIVACY_LIFECYCLE_EXPORT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/data_handling_r36/README.md`
  - `spec/contract/source_inputs/data_handling_r36/common.py`
  - `spec/contract/source_inputs/data_handling_r36/handling_store.py`
  - `spec/contract/source_inputs/data_handling_r36/lifecycle_export_store.py`
  - `spec/contract/source_inputs/data_handling_r36/test_data_handling_stores.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`data_handling_r36.test_data_handling_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）、`observation_r36.test_observation_projector`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
