# `observation_r36` — r36 B18 客户端执行观察与按 Cut 恢复派生投影器

本目录承载 CT586 实现的 accepted r36 B18 客户端观察与恢复模块（第 21 个 `r36_canonical` 包），承接旧 `spec/contract/candidates/` 下全部 10 项 B18 观察候选，与 `admission_r36`（B02）、`capability_grant_r36`（B03）、`execution_lifecycle_r36`（B04）共同贯通首个业务闭环的前四阶段。

## 核心不变量（依据 `CONTRACT_DECLARATION.md` A08 / B18）

- **只派生、绝不新增 state writer**：本模块不包含任何 SQLite 写入或权威状态存储，仅消费经 BP01 受保护读取返回的 `ExecutionReceipt` 历史序列与发布负载。
- **严格区分 `current` 与 `history`**：仅当 `as_of_sequence == latest_sequence` 且与调用方独立提供的 `current_head_ref` 一致时 `is_current_cut = True`；任意历史切面或无 `current_head_ref` 的回放均标记 `historical = True`。
- **完整整树、保护性意图与未知结果保留**：重构 `WorkOrder` + 全量 `AgentRun` 树（`root`/`child`），显式保留 `unresolved_runs` 与 `protective_intents`（suspend/cancel/resume），支持按 `after_sequence` 增量重连与 `VisibilityPolicy` 字段过滤。
- **Ack 不等于结算**：`record_client_ack` 显式写死 `fact_settled=False`、`cleanup_settled=False`、`billing_settled=False`、`authoritative_writer_created=False`。
