# CT573 r36 F07 资源清理、受授权执行、独立释放证据与未知清理阻复用

`in_progress`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 第三项空白（G6，`member08` 资源清理执行与结算在 `spec/contract/source_inputs/` 当前为 0 文件空白），在 `spec/contract/source_inputs/resource_cleanup_r36/` 建立 BP04 `Resource Lifecycle Authority` 与 `Dispatch Reliability Authority` 两个独立本地 SQLite 存储，覆盖负向清理生命周期、独立 `CleanupExecutorBinding` 发行、两阶段 BP03 授权分隔、唯一 `CleanupExecutionAdmission`、单次派发意图与观察记录、独立充分释放证据对账、义务结算及未知清理阻断作用域复用。

## 范围与权威

依据 accepted r36 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 第 151–340 行（Resource lifecycle/Lease/fencing、Workspace-scoped allocation 及 Scoped cleanup executor, admission and protected effect）及 CT462 有限 C2 追溯。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/resource_cleanup_r36/`（兼容 CPython 3.9 与 3.13）：
     - `cleanup_store.py`：
       - `ResourceLifecycleCleanupStore`（`BP04 Resource Lifecycle Authority` 独立 SQLite 存储，绑定稳定 `resource_key`、唯一作用域与 `CleanupLineage`）：
         - `record_negative_lifecycle`：在稳定 `resource_key` 下记录负向清理生命周期决定与孤儿义务（`orphan_obligation_open=True`、`reuse_blocked=True`、`generation`/`fencing_token`）；
         - `issue_executor_binding`：独立本地事务发行 `CleanupExecutorBinding`（引用原分配/holder 仅作因果溯源，原 holder 不获清理权限；强制校验 BP03 binding-creation 授权与受治理 Cleanup Capability Port/Profile + Provider Binding/Config；不授予执行效果、不解除孤儿义务）；
         - `issue_cleanup_admission`：独立本地事务序列化唯一 `CleanupExecutionAdmission`（强制校验位于 Binding 之后的独立 BP03 final cleanup-effect 授权且与 binding-creation 授权不同、精确当前负向生命周期头与已发行 Binding；同一 `cleanup_attempt_identity` 至多一次准入，变更载荷/配置/请求 ID 均无法获取二次准入）；
         - `reconcile_cleanup`：仅 `Resource Lifecycle Authority` 发行清理对账后继，显式区分 `succeeded`/`failed`/`unknown`；`succeeded` 必须同时满足物理结果成功、`fence_acknowledged=True`、`all_endpoints_covered=True` 且无冲突副作用，否则阻断释放证明；`failed`/`unknown` 保留孤儿义务与复用阻断、绝不伪造 expected absence；
         - `authorize_scope_reuse`：仅当 `phase == 'released_reusable'` 且孤儿义务已结算、复用阻断已解除时允许作用域后继复用，任何 `cleanup_required`/`cleanup_failed`/`cleanup_unknown` 均 fail-closed 阻断；
         - 受保护 `read_current` 与 `recover`。
       - `CleanupDispatchStore`（`BP04 Dispatch Reliability Authority` 独立 SQLite 存储，各自独立的 fact identity 与幂等命名空间）：
         - `commit_dispatch_attempt`：在任何可能调用之前原子提交唯一 `cleanup_attempt_identity` 认领与 `possibly_dispatched`（未知）状态；精确重放返回历史记录而不二次派发，变更身份/actor/endpoint/载荷无法绕过认领；
         - `record_dispatch_observation`：区分传输确认、端点接收与物理清理结果，超时/丢响应/无日志不得证明未派发；
         - 受保护 `read_current` 与 `recover`。
       - 所有回执与 outbox 显式保持 `workspace_content_mutated=False`、`positive_lease_created=False`、`business_work_created=False`、`former_holder_authority_granted=False`、`expected_absence_fabricated=False`。
     - `test_cleanup_store.py` 与 `README.md`：覆盖完整清理闭环、原 holder 越权拒绝、同 BP03 授权复用拒绝、同一 attempt 二次准入/派发拒绝、并发准入竞争、部分端点覆盖/缺少 fence 确认阻断 `succeeded`、超时/丢响应保留 `possibly_dispatched`、未知清理阻断复用、幂等重放冲突、SQLite 故障回滚、多余表篡改拒绝与冷重启受保护恢复。
- **Non-goals**：不修改权威 Workspace 内容/头、不重映射 `resource_key` 或创建正向 Lease、不替代 BP03 两级 Grant 发行/收缩事务或 Artifact 资格消费、不改变原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或目标环境物理 fence/清理证明。

## 所有权、验证、停止与回滚

- **Execution baseline**：`b8e79303e058c676e7df7d262cda020c68ddf0f4`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT573_R36_RESOURCE_CLEANUP_AND_RELEASE_PROOF.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/resource_cleanup_r36/README.md`
  - `spec/contract/source_inputs/resource_cleanup_r36/cleanup_store.py`
  - `spec/contract/source_inputs/resource_cleanup_r36/test_cleanup_store.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `resource_cleanup_r36.test_cleanup_store` 及共享底层 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 规范节 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| member08 L151–245 | Resource lifecycle, Lease, fencing & Workspace-scoped allocation | negative lifecycle & reuse block | partial | 稳定 `resource_key` 下负向清理生命周期、generation/fencing token 绑定、未知清理禁止伪造 expected absence 并阻断复用。 |
| member08 L246–340 | Scoped cleanup executor, admission & protected effect | two-tx binding/admission, dispatch & reconciliation | partial | Binding 与 Admission 两独立本地事务与双阶段 BP03 授权分隔、单次派发认领与 `possibly_dispatched` 保护、全端点覆盖+fence 确认方允许释放与复用。 |

原父为 `open`，原案例为 `not_executed`。

## 偏差与剩余风险

- 待实施与验收后记录。
