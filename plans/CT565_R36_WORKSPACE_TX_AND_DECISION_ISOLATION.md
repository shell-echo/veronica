# CT565 r36 Workspace 事务回滚与交付授权决策隔离修复

`accepted`（有限 C3 缺陷修复）。补齐 `workspace_writer_r36` 共享 SQLite 事务封装的显式 `ROLLBACK` 与 `PRAGMA read_uncommitted` 隔离校验，并在 `CompletionDeliveryStore` 的发布与收件写入边界禁止跨尝试/跨阶段复用同一 `OperationAuthorizationDecision`。

## 范围与权威

依据 accepted r36 BP01/BP03/BP04 授权独立性与本地事务边界，承接 [CT550](CT550_R36_WORKSPACE_CONTEXT_MERGE_COMMIT.md)–[CT558](CT558_R36_WORKSPACE_DELIVERY_OBSERVATIONS.md)。

- **Scope**：
  1. `context_merge_store._sqlite_transaction`：补齐 `PRAGMA read_uncommitted == (0,)` 校验与 `except BaseException:` 显式 `ROLLBACK`（容错防遮蔽原异常），统一 `ContextMergeStore`、`CompletionDeliveryStore`、`CompletionStore` 与 `DeliveryCheckpointStore` 的事务回滚和隔离保证。
  2. `completion_delivery.CompletionDeliveryStore`：将 `_stored_decision_reused` 泛化为按 `(kind, identity)` 排除合法幂等重放；在 `record_publication` 和 `record_inbox` 中强制拒绝复用已存储的 `OperationAuthorizationDecision` 或复用 `context_read` 授权决策。
  3. 补充定向单元测试，覆盖跨发布尝试、发布与收件之间、以及非 outbox 模式复用 `context_read` 授权决策的拒绝与合法独立决策/合法重放通过。
- **Non-goals**：不改变 CT555 刻意设计的 fail-closed 检查点提交序（`test_delivery_checkpoint.py:192-216` 已验证），不改变 CT550/CT551 本地 slot/head/fence 先于外部读取的阻断顺序（`test_context_merge_store.py:93-110, 217-245` 已验证），不改变原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`f6caecb2ce0c5e55d019d4ed4259261fca843dff`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT565_R36_WORKSPACE_TX_AND_DECISION_ISOLATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/workspace_writer_r36/context_merge_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/completion_delivery.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_completion_delivery.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_context_merge_store.py`
- **验证**：
  - 本机 CPython 3.13.16 默认断言模式实跑 `workspace_writer_r36` 全部 16 个测试模块。
  - `git diff --check`、白名单核对、新增链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：本机 CPython 3.13.16 默认断言模式实跑 `workspace_writer_r36` 全部 16 个测试模块，180/180 项全部通过（含新增发布/收件授权决策隔离测试）。`git diff --check`、白名单路径和新增链接检查通过。
- **独立复审**：未参与实现的独立只读 reviewer 审查精确候选提交 `97aec43d`，结论 `P1/P2/P3 = 0/0/1`（无 P1/P2 阻断项）。
- **偏差**：无实施偏差。同 `attempt.identity` 载荷冲突（`prior.state == 'blocked'`）在 `_stored_decision_reused` 之前优先返回 `workspace-delivery-attempt-conflict`，保留既有语义。
- **剩余风险**：独立审查记录 1 项 P3 测试补充建议（`_sqlite_transaction` 的 `read_uncommitted` 与 `ROLLBACK` 异常分支、跨收件尝试复用决策的定向断言，留后续测试切片按需补充）。原父仍为 `open`，原案例仍为 `not_executed`。
