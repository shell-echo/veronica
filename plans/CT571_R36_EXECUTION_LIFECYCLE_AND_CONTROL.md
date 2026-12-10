# CT571 r36 F01 WorkOrder 与 AgentRun 创建、终态及取消控制收敛

`in_progress`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 首位空白（G1 BP01 侧与 G5），建立 BP01 `Execution Authority` 独立的本地 SQLite 执行生命周期存储 `execution_lifecycle_r36/execution_store.py`，覆盖 `WorkOrder` / `AgentRun` 独立事实边界、同主体创建与跨主体拒绝、expected-absent/expected-current CAS、子树派生、单调取消控制传播、终态/显式未决收敛、同事务发布意图与受保护恢复。

## 范围与权威

依据 accepted r36 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md` 第 16–65 行及 [r36 执行处置表](contract_foundation/traceability/r36_execution_disposition.csv)。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/execution_lifecycle_r36/execution_store.py`（兼容 CPython 3.9 与 3.13），实现 `ExecutionLifecycleStore`：
     - 独立 SQLite 表（`binding`、`events`、`outbox`）与受控事务（`PRAGMA read_uncommitted == (0,)`、`synchronous=FULL`、`BEGIN IMMEDIATE`、`journal_mode` 校验、容错 `ROLLBACK`、`sqlite_master` 表集合校验）；
     - `create_work_order`：仅消费 `admitted` 决定、同 `ExecutionLineage`（`business_application`/`client_application`/`tenant`/`principal`）、expected-absent 原子创建独立的 `WorkOrder` 与 `root AgentRun` 及发布意图，拒绝跨主体输入；
     - `activate_run` 与 `spawn_child`：expected-current CAS 推进、唯一树 topology（拒绝自引用、跨 WorkOrder、重复 identity、已取消/终态节点下新工作）；
     - `apply_control`（`cancel`/`suspend`）：绑定 `ControlAuthority`、BP03 final 授权、完整 `lineage`、幂等身份与精确前驱；取消单调收窄并向子树传播，阻断新工作且不抹除历史、不复活终态；
     - `settle_run` 与 `close_work_order`：显式区分确定终态与 `unresolved`（存在未知副作用/未决子项时阻断伪造 `succeeded` 终态），回执显式保持 `billing_settled=False`、`artifact_delivered=False`、`cleanup_completed=False`、`operation_authorization_created=False`；
     - `read_current` 与 `recover`：先验受保护 `VerificationFrame` 再读库，并核 `history_refs` 版本一致性。
  2. 新建 `spec/contract/source_inputs/execution_lifecycle_r36/test_execution_store.py` 与 `README.md`，覆盖正常创建/激活/派生/终态闭环、跨主体拒绝、单调取消与树传播、显式未决阻断伪终态、同载荷幂等重放与冲突拒绝、SQLite 故障回滚、冷重启恢复及并发竞争。
- **Non-goals**：不替代 BP03 两级 Grant 发行/收缩事务（单列后继子片）、不替代 F04 技术用量/账务（CT572）或 F07 资源清理（CT573）、不改变原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或目标环境运行证据。

## 所有权、验证、停止与回滚

- **Execution baseline**：`36dfbc49881b3750d9a03def5a45c3dbbb4d4a95`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT571_R36_EXECUTION_LIFECYCLE_AND_CONTROL.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/execution_lifecycle_r36/README.md`
  - `spec/contract/source_inputs/execution_lifecycle_r36/execution_store.py`
  - `spec/contract/source_inputs/execution_lifecycle_r36/test_execution_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `execution_lifecycle_r36.test_execution_store` 及共享底层 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-01-0008 | EX36-K02 / EX36-K04 | admitted WorkOrder/root create | partial | 仅消费 `admitted` 决定创建 WorkOrder 与 root AgentRun，拒绝非 admitted 与跨主体输入。 |
| O-01-0009 | EX36-K02 / EX36-K04 | admitted WorkOrder/root create | partial | 显式保留确定终态与 `unresolved` 分支，存在未知副作用时阻断伪终态写入。 |
| O-01-0010 | EX36-K01 | execution fact/observation boundary | partial | WorkOrder 与 AgentRun 保持独立 identity、revision 与状态转换边界。 |
| O-01-0011 | EX36-K01 | execution fact/observation boundary | partial | AgentRun 在执行树内唯一绑定 `root` 或唯一 `parent` 的 `child`，拒绝重复与跨树复用。 |
| O-01-0041 | EX36-K01 | execution application | partial | WorkOrder、root 与 child 创建均强制 expected-absent 语义。 |
| O-01-0042 | EX36-K01 | execution application | partial | 后继状态变更、控制与终态收敛均强制 expected-current CAS 并同事务记录发布意图。 |
| O-01-0074–0078 | EX36-K02 / EX36-K07 | control command | partial | 控制命令精确绑定 final authorization、ControlAuthority、完整 lineage、幂等身份与 exact payload。 |
| O-01-0079–0085 | EX36-K02 / EX36-K07 | cancellation | partial | 取消单调收窄并向子树传播，阻断新工作且不扩大任何范围/权限/延续权、不复活终态。 |

原父为 `open`，原案例为 `not_executed`。

## 偏差与剩余风险

- 待实施与验收后记录。
