# CT577 C4 全仓 `source_inputs/` Python 3.9 与 3.13 双版本运行基线统一

`in_progress`（阶段 C / C4 运行时基线统一）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C 首项任务，消除 `spec/contract/source_inputs/` 中仅存 4 个目录（`approval_use_r36`、`memory_r36`、`provider_r36`、`workspace_writer_r36`）对 Python 3.10+ 专属注解语法（`X | Y` 无 `from __future__ import annotations`）与 `zip(..., strict=True)` 的隐式依赖，在不改变任何领域语义的前提下，使全部 26 个 `source_inputs/` 目录均可在 CPython 3.9.6 与 3.13.16 双版本下完整实跑通过。

## 范围与权威

依据 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C（C4 实现归并）与 [CT576 全域 C2 收口核验](contract_foundation/R36_C2_FULL_DOMAIN_CLOSEOUT_AUDIT.md)。

- **Scope**：
  1. 为 12 个含 Python 3.10+ 运行时 `BitOr` 注解的生产模块顶部补充 `from __future__ import annotations`（保持全部 dataclass/函数语义、类型含义与错误码 100% 不变）：
     - `approval_use_r36/{allocation.py,consumer.py,reservation_store.py,restriction.py}`
     - `memory_r36/memory_tx.py`
     - `provider_r36/projection_source_binding.py`
     - `workspace_writer_r36/{completion_store.py,endpoint_order.py,handling_coverage.py,merge_admissions.py,merge_preconditions.py,safety_source_access.py}`
  2. 将 `workspace_writer_r36` 中 3 处 `zip(..., strict=True)`（`context_merge_store.py`、`delivery_observations.py`、`test_outbox_destinations.py`）改为显式等长断言 + `zip(...)`，严格保持长度不等时 fail-closed 行为不变。
  3. 在 CPython 3.9.6 与 CPython 3.13.16 双版本下实跑受影响全部 4 个目录的全量测试套件（`approval_use_r36`、`memory_r36`、`provider_r36`、`workspace_writer_r36`），确认双版零语法/运行时错误且 100% 通过。
- **Non-goals**：不改变任何领域语义、错误码、SQLite schema 或测试断言；不合并重复 SQLite 事务层（留待后继 CT578 共享底层抽取）；不修改 110 个旧候选或原父/原案例状态；不声明正式 Gate。

## 所有权、验证、停止与回滚

- **Execution baseline**：`7f4853f03a79293ac5c42256c78049fb9b96ab40`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT577_R36_C4_PYTHON_BASELINE_UNIFICATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/approval_use_r36/allocation.py`
  - `spec/contract/source_inputs/approval_use_r36/consumer.py`
  - `spec/contract/source_inputs/approval_use_r36/reservation_store.py`
  - `spec/contract/source_inputs/approval_use_r36/restriction.py`
  - `spec/contract/source_inputs/memory_r36/memory_tx.py`
  - `spec/contract/source_inputs/provider_r36/projection_source_binding.py`
  - `spec/contract/source_inputs/workspace_writer_r36/completion_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/context_merge_store.py`
  - `spec/contract/source_inputs/workspace_writer_r36/delivery_observations.py`
  - `spec/contract/source_inputs/workspace_writer_r36/endpoint_order.py`
  - `spec/contract/source_inputs/workspace_writer_r36/handling_coverage.py`
  - `spec/contract/source_inputs/workspace_writer_r36/merge_admissions.py`
  - `spec/contract/source_inputs/workspace_writer_r36/merge_preconditions.py`
  - `spec/contract/source_inputs/workspace_writer_r36/safety_source_access.py`
  - `spec/contract/source_inputs/workspace_writer_r36/test_outbox_destinations.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `approval_use_r36`、`memory_r36`、`provider_r36`、`workspace_writer_r36` 全量单测；
  - `git diff --check`、白名单核对、AST 扫描确认 26 个目录 0 项 Python 3.9 不兼容语法；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单文件改动、任何领域语义漂移、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- 待实施与验收后记录。
