# CT571 r36 F01 WorkOrder 与 AgentRun 创建、终态及取消控制收敛

`accepted`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 首位空白（G1 BP01 侧与 G5），建立 BP01 `Execution Authority` 独立的本地 SQLite 执行生命周期存储 `execution_lifecycle_r36/execution_store.py`，覆盖 `WorkOrder` / `AgentRun` 独立事实边界、同主体创建与跨主体拒绝、expected-absent/expected-current CAS、子树派生、单调取消控制传播、终态/显式未决收敛、同事务发布意图与受保护恢复。

## 范围与权威

依据 accepted r36 `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md` 第 16–65 行与第 353–636 行（WorkOrder/AgentRun 状态矩阵、暂停/恢复/取消、树形收敛与终态规则）及 [r36 执行处置表](contract_foundation/traceability/r36_execution_disposition.csv)。

> **相位映射边界（有限 C3 fixture）**：本切片为 `WorkOrder` 与 `AgentRun` 提供统一的有限相位集合（`created`/`active`/`suspended`/`cancelling`/`unresolved`/`succeeded`/`failed`/`cancelled`）外加不可逆单调 `cancellation_requested` 标记；其中 `WorkOrder` 的 `created`/`active`/`suspended` 对应 r36 规范 `open` 子态、`cancelling`/`unresolved` 对应 `closing`/未决收敛态、终态对应 `closed`，`AgentRun` 的 `active` 对应规范 `running`。完整协议枚举与外部状态机映射由后继 C4/C5 契约收敛锁定。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/execution_lifecycle_r36/execution_store.py`（兼容 CPython 3.9 与 3.13），实现 `ExecutionLifecycleStore`：
     - 独立 SQLite 表（`binding`、`events`、`outbox`）与受控事务（`PRAGMA read_uncommitted == (0,)`、`synchronous=FULL`、`BEGIN IMMEDIATE`、`journal_mode` 校验、容错 `ROLLBACK`、`sqlite_master` 表集合校验）；
     - `create_work_order`：仅消费 `admitted` 决定、同 `ExecutionLineage`（`business_application`/`client_application`/`tenant`/`principal`）、expected-absent 原子创建独立的 `WorkOrder` 与 `root AgentRun` 及发布意图，拒绝跨主体输入；
     - `activate_run` 与 `spawn_child`：expected-current CAS 推进、唯一树 topology（拒绝自引用、跨 WorkOrder、重复 identity、已取消/终态节点下新工作）；
     - `apply_control`（`cancel`/`suspend`/`resume`）：绑定 `ControlAuthority`、BP03 final 授权、完整 `lineage`、幂等身份与精确前驱；取消单调收窄（以持久 `cancellation_requested` 标记保留，不可被 `unresolved` 覆写清除）并向子树及 `root -> WorkOrder` 传播，阻断新工作与 `resume`/`succeeded`、不抹除历史、不复活终态；`suspend`/`resume` 受祖先链与取消标记约束；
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

## 验证与独立审查记录

- **双版 Python 实跑（2026-12-10）**：
  - CPython 3.9.6：`python3 -B -m unittest -v execution_lifecycle_r36.test_execution_store evidence_trust_r36.test_authenticated_inline` -> `17/17 OK`（8 项 CT571 测试 + 9 项共享内联证据回归）。
  - CPython 3.13.16：`mise exec python@3.13.16 -- python3 -B -m unittest -v execution_lifecycle_r36.test_execution_store evidence_trust_r36.test_authenticated_inline` -> `17/17 OK`。
- **Git 检查**：`git diff --check` 无空白/换行问题；全部修改严格落入白名单；新增相对链接已核验。
- **独立只读审查**：未参与实现的 `CT571 Independent Reviewer` 首轮发现 `P1=4, P2=3, P3=1`（取消标记被 `unresolved` 覆写、取消 `root` 未同步 `WorkOrder` 且 `close_work_order` 未绑定 `root` 终态、子孙/祖先链校验缺口、`created`/`suspended` 非法跃迁及 `resume` 缺失、重放授权与访问帧冲突、测试覆盖盲区与文档行号说明）；逐项修复并补测后复审结果 `P1=0, P2=0, P3=0`，满足验收条件。

## 偏差与剩余风险

- **偏差**：在独立审查建议下，将 `ControlCommand` 动作集由 `('cancel', 'suspend')` 扩充为 `('cancel', 'suspend', 'resume')` 以闭环 `suspended` 状态机，并增加持久 `cancellation_requested` 标记，均在白名单与 r36 第 353–636 行语义范围内。
- **剩余风险**：
  1. 本切片仅覆盖 BP01 本地 SQLite 执行生命周期 fixture，不含 BP03 两级 Grant 发行/收缩事务（单列后继子片）、F04 技术用量/账务（CT572）或 F07 资源清理（CT573）。
  2. 本地 SQLite 与 HMAC 合成证据不替代正式 ContractArtifactGate、目标环境认证/持久化证据或原父关闭；原父仍为 `open`，原案例仍为 `not_executed`。
