# CT564 r36 冻结决定存储的历史引用一致性与事务回滚修复

`accepted`（有限 C3 缺陷修复）。修复 `FreezeDecisionStore` 在 `commit`、`revoke` 与 `recover` 入口丢弃历史引用集合导致同版本异摘要引用冲突漏检的问题，补齐 SQLite 事务显式 `ROLLBACK` 异常安全，并同步修正 CT563 遗留的 README 措辞 P3。

## 范围与权威

依据 accepted r36 member11 第 203–217 行、member12 第 44–72、129–141 行及 ADR-BP05-003-R1，承接 [CT562](CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md) 与 [CT563](CT563_R36_KERNEL_FREEZE_REVOCATION.md)。

- **Scope**：
  1. `FreezeDecisionStore.commit` 与 `FreezeDecisionStore.revoke`：保留 `self._history(db)` 返回的 `history_refs` 并传入 `_frame_consistency_problem`，确保新提交和撤回所使用的所有验证帧与政策/授权观察不得复用历史中已存在的 `(owner, identity, revision)` 但摘要不同的引用。
  2. `FreezeDecisionStore.recover`：在只读事务内对历史恢复证明帧与 `history_refs` 执行 `_frame_consistency_problem`，确保受保护历史恢复同样拒绝同版本异摘要引用冲突与策略变更。
  3. `FreezeDecisionStore._transaction`：补齐 `except BaseException:` 显式 `ROLLBACK`（并容错处理回滚阶段连接异常避免遮蔽原始错误）与 `PRAGMA read_uncommitted == (0,)` 隔离校验。
  4. 修正 `spec/contract/source_inputs/contract_subject_r36/README.md` 第 418–419 行关于后继冻结条件的表述（关闭 CT563 遗留 P3）：明确撤回后重新冻结需引用当前撤回记录，而当前有效冻结头仍可在精确前驱与当次授权下直接接续新基线。
  5. 为上述全部修复点补充定向单元测试（覆盖 `commit`、`revoke`、`recover` 的历史同版本异摘要冲突拒绝及合法新版本通过）。
- **Non-goals**：不改变零目标冻结范围、不扩展 BP04 实际投递或 BP02 下游消费、不改变 8,600 原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或生产成熟度。

## 所有权、验证、停止与回滚

- **Execution baseline**：`bbbb81b37537687c510845aa9d7a0186a855ffef`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT564_R36_KERNEL_FREEZE_HISTORY_CONSISTENCY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/contract_subject_r36/README.md`
  - `spec/contract/source_inputs/contract_subject_r36/kernel_freeze_decision_store.py`
  - `spec/contract/source_inputs/contract_subject_r36/test_kernel_freeze_decision_store.py`
  - `spec/contract/source_inputs/contract_subject_r36/test_kernel_freeze_revocation.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `test_kernel_freeze_revocation`、`test_kernel_freeze_decision_store`、`test_kernel_freeze_predecessors` 与 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收、偏差与剩余风险

- **验证**：本机 CPython 3.9.6 和 3.13.16 默认断言模式各通过 51/51 项相关测试（含冻结撤回 11 项、冻结决定存储 9 项、冻结前置与决定输入 24 项、受保护内联证据 7 项）。`git diff --check`、白名单路径和新增相对链接检查全部通过。
- **独立复审**：未参与实现的独立只读 reviewer 审查精确候选提交 `c3011bda`，结论 `P1/P2/P3 = 0/0/0`（无未关闭 finding）。
- **偏差**：无实施偏差。`commit` 预检历史 Gate 结果冲突保持既有 `freeze-decision-history-reference-conflict` 错误码语义并提前短路。
- **剩余风险**：8,600 原父仍为 `open`，原案例仍为 `not_executed`；跨 owner 的 BP04 受保护发布、BP02 消费、在途收窄和对账以及正式 Gate 仍待后继切片与目标环境验收。独立审查发现的 `workspace_writer_r36`（2 项 P1 + 3 项 P2）和 `evidence_trust_r36`/`approval_use_r36`（4 项 P2）转由 CT565/CT566 逐项关闭。
