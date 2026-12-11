# CT568 r36 内容安全 WAL 快照隔离与 Outbox 读取结算隔离修复

`accepted`（有限 C3 缺陷修复）。关闭独立审查表剩余最后 2 项 P2：`ContentSafetyStore` 文件库读取在 WAL 模式下复用外部连接导致的旧快照钉死与表集合校验缺口（F-06），以及 `ContextMergeStore.history` 绕过 `outbox_history` 和 `CompletionStore.settle` 未阻断复用 outbox 授权决策的缺口（F-05 剩余子项）。

## 范围与权威

依据 accepted r36 BP01/BP03/BP04 内容安全当前读取与 Outbox/结算授权独立性边界，承接 [CT544](CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md)、[CT552](CT552_R36_WORKSPACE_COMPLETION_SETTLEMENT.md) 与 [CT556](CT556_R36_WORKSPACE_CONTEXT_OUTBOX.md)–[CT557](CT557_R36_WORKSPACE_OUTBOX_DESTINATIONS.md)。

- **Scope**：
  1. `workspace_writer_r36/content_safety_store.py`：
     - `read_head_payload` 在底层数据库为文件型 SQLite 时通过独立只读连接读取最新快照（同时仍通过 `self._db` 检查连接存活），根除 WAL 未关闭游标钉死旧快照的风险；
     - `_state` 补齐 `sqlite_master` `type='table'` 表集合校验（`{'binding', 'events'}`）；
     - `_transaction` 补齐 `ROLLBACK` 异常容错，防止遮蔽原始异常。
  2. `workspace_writer_r36/context_merge_store.py`：
     - 拆出内部 `_history` 给 `outbox_history` 调用；公开 `history` 在 `requires_outbox=True` 时拒绝 `Publication Reliability Authority` / `PUBLICATION_READ_PURPOSE` 绕过 `outbox_history` 的直接读取，以及拒绝复用 `_outbox_authorizations()` 中的授权决策。
  3. `workspace_writer_r36/completion_store.py`：
     - `settle` 在 `self._context.requires_outbox` 为真时拒绝 `selected.authorization` 或 `selected.context_read.authorization` 复用 `self._context._outbox_authorizations()` 中的授权决策。
  4. 补充定向单元测试覆盖 WAL 未耗尽游标下的最新 head 读取、额外表注入拒绝、`history()` 绕过 `outbox_history` 拒绝及 `settle()` 复用 outbox 授权拒绝。
- **Non-goals**：不改变 `read_head_payload` 面向 CT543 授权读取适配器的分层签名，不改变单路由既有测试契约，不改变原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`c9860163fe119007afdcc88222c291640e78c16e`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT568_R36_SAFETY_WAL_AND_OUTBOX_ISOLATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/workspace_writer_r36/content_safety_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/context_merge_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/completion_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_content_safety_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_context_outbox.py`
- **验证**：
  - 本机 CPython 3.13.16 默认断言模式实跑 `workspace_writer_r36` 全部 16 个测试模块。
  - `git diff --check`、白名单核对、新增链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：本机 CPython 3.13.16 默认断言模式实跑 `workspace_writer_r36` 全部 16 个测试模块，182/182 项全部通过（含 WAL 未关闭游标读取、额外表注入拦截、直接发布历史读取拦截及结算复用 outbox 授权拦截）。`git diff --check`、白名单路径和引用链接检查通过。
- **独立复审**：未参与实现的独立只读 reviewer 审查精确候选提交 `38fc2500`，结论 `P1/P2/P3 = 0/0/2`（无 P1/P2 阻断项）。
- **偏差**：无实施偏差。
- **剩余风险**：独立审查记录 2 项非阻塞 P3 建议（`settle()` `context_read.authorization` 与变体测试补充，以及 `CompletionStore.history`/`ContextMergeStore.history` 的对称性后续统一评估）。至此本轮独立审查全部确凿 P1/P2 真正归零；原父仍为 `open`，原案例仍为 `not_executed`。
