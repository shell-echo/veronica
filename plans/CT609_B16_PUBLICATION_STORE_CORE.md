# CT609 B16 `operability_reliability_r36` 独立 `PublicationStore`（`publication_v1`/`completion_publication_v1` → `core`）

`accepted`（阶段 C/D `partial → core` 收敛，非正式 Gate 声明）。承接 [CT608](CT608_B06_CONVERSATION_STORE_AND_CT607_P3_CLOSURE.md)，在 `spec/contract/source_inputs/operability_reliability_r36/` 新增 `BP04 Publication Authority` 独立 SQLite 权威存储 `publication_store.py` 及双版测试 `test_publication_store.py`，实现通用受保护事件发布、完成发布双路路由、交付确认/死信重投状态机与冷启恢复验真，将 B16 全部 2 项 `partial`（`publication_v1`、`completion_publication_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`76 core / 25 partial / 0 pending / 7 reference_only / 2 excluded`**，B16 清零 `partial`）。

## 范围与权威

- **Scope**：
  1. 新增 `spec/contract/source_inputs/operability_reliability_r36/publication_store.py`（零裸写 `BEGIN`，复用 `open_b13_tx`/`init_b13_tables`/`load_b13_rows`，零跨 owner 联合写入）：
     - `PublicationStore`（`BP04 Publication Authority` 独立 SQLite 权威库）：支持 `publish_event`（`domain_event` / `completion_publication`，强校验 `sha256:` 64 位 hex `payload_digest`、拒绝派生投影/缓存/索引充当源事实）、`record_delivery_ack`（`published -> acknowledged | dead_lettered`）、`republish_after_dead_letter`（仅 `dead_lettered -> published`，单调递增 `attempt_count`，`acknowledged` 终态不可逆）、`read_current`、`recover`；
     - 全入口强制校验 `lineage_ref == self._lineage.principal`，回放路径执行 `_frame_consistency_problem` 校验，4 项负向边界标志全部 `init=False`（`source_fact_mutated=False`、`consumer_settled=False`、`operation_authorized=False`、`billing_settled=False`）；
  2. 新增 `spec/contract/source_inputs/operability_reliability_r36/test_publication_store.py`：覆盖通用发布、完成发布双路路由、死信重投、终态不可逆、非法源 owner/弱 digest/冲突负载/时间回退/篡改帧/跨 `lineage_ref`/`init=False` 不可覆写、冷启重开、并发竞争与落盘篡改检测；
  3. 同步更新 C4 台账：`r36_c4_candidate_selection.csv`、`r36_c4_source_inputs_inventory.csv`（`operability_reliability_r36`: `2 prod / 2 test`）与 `R36_C4_IMPLEMENTATION_SELECTION.md`（总账 `76 core / 25 partial / 0 pending`，B16 零 `partial`）。
- **Non-goals**：不引入未锁第三方依赖；不合并跨 owner 写入库；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate` 或生产批准已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`caff0177f894d0e6751cfb471c4381791b048b17`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT609_B16_PUBLICATION_STORE_CORE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/operability_reliability_r36/publication_store.py`
  - `spec/contract/source_inputs/operability_reliability_r36/test_publication_store.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `operability_reliability_r36.test_publication_store`、`operability_reliability_r36.test_ops_stores`、`shared_store_r36.test_c4_selection_integrity`、`contract_closure_r36`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、跨 owner 合并写库、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - `operability_reliability_r36`（`test_publication_store` + `test_ops_stores`）：CPython `3.9.6`（5/5 OK）与 `3.13.16`（5/5 OK）双绿；
  - `shared_store_r36` + `contract_closure_r36`：CPython `3.9.6`（19/19 OK）与 `3.13.16`（19/19 OK）双绿（含 C4 110 候选与 40 目录完整性、零裸写 `BEGIN`、跨包依赖隔离与无 Git 闭包校验）。
- **独立只读审查**（未参与修改的独立 reviewer，精确候选提交 `06e2bb32`）：一次过审 **`P1 = 0, P2 = 0, P3 = 1`**（独立双版全绿且台账复算精确匹配 `76 core / 25 partial / 0 pending`）。

## 偏差与剩余风险

- **偏差**：无。
- **剩余风险与后继（记入独立审查 P3）**：
  1. P3-1：`test_publication_store.py` 后续可补 `acknowledged` 终态再次 `record_delivery_ack` 被拒、以及路由/字段错配与 `completion_fact_ref` 非法 owner 的直接单测断言（实现层已完整校验）；
  2. 本切片推进本地规范实现至 `76 core / 25 partial / 0 pending`（B16 零 `partial`），不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
