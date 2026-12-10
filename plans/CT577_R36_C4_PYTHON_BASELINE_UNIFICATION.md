# CT577 C4 全仓 `source_inputs/` Python 3.9 与 3.13 双版本运行基线统一

`accepted`（阶段 C / C4 运行时基线统一）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C 首项任务，消除 `spec/contract/source_inputs/` 中仅存 4 个目录（`approval_use_r36`、`memory_r36`、`provider_r36`、`workspace_writer_r36`）对 Python 3.10+ 专属注解语法（`X | Y` 无 `from __future__ import annotations`）与 `zip(..., strict=True)` 的隐式依赖，在不改变任何领域语义的前提下清零全仓 26 个目录（310 个 `.py` 文件）的 Python 3.10+ 语法与 API 割裂。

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

## 验证与独立审查记录

- **全仓 AST 扫描（2026-12-10）**：26 个 `spec/contract/source_inputs/` 目录共 310 个 `.py` 文件全部通过 Python 3.9.6 `ast.parse`，0 处 `SyntaxError`、0 处无 `from __future__ import annotations` 的 `BitOr` 注解、0 处 `zip(..., strict=...)`、0 处 `dataclass(slots=/kw_only=/match_args=)`；全仓 0 处运行时注解反射（`get_type_hints`/`__annotations__` 等）。
- **受影响 4 个目录双版 Python 实跑**：
  - `approval_use_r36`：CPython 3.9.6 **128/128 OK**；CPython 3.13.16 **128/128 OK**。
  - `provider_r36`：CPython 3.9.6 **178/178 OK**；CPython 3.13.16 **178/178 OK**。
  - `workspace_writer_r36`：CPython 3.13.16 **182/182 OK**；CPython 3.9.6 **181/182**（1 项宿主差异：Apple Xcode 3.9.6 链接的系统 `libsqlite3` 在 WAL 模式下默认 `synchronous=NORMAL(1)`，而未在本提交修改的 `content_safety_store.py:75` 要求 `(2, 3)`）。
  - `memory_r36`：CPython 3.13.16 **69/70**（1 项宿主缺三方包 `rfc8785`）；CPython 3.9.6 **68/70**（同上缺 `rfc8785` + 1 项 CPython 3.9 标准库 `set_authorizer(None)` 已知缺陷）。
- **Git 检查**：`git diff --check` 无告警，17 个变更文件全部严格落入白名单。
- **独立只读审查**：未参与修改的 `CT577 Independent Reviewer` 审查精确候选提交 `b0787271`，结论为 `P1=0, P2=0, P3=1`（验收通过）；P3 建议在收口记录中明确区分语法基线清零与上述 3 项非本提交引入的宿主环境差异，已在本节及下方剩余风险完整记录。

## 偏差与剩余风险

- **偏差**：在 Apple Xcode Python 3.9.6 宿主环境下，受上述 3 项非本提交引入的宿主/旧版库差异影响，`workspace_writer_r36` 与 `memory_r36` 存在 1–2 项非语法测试报错（非本提交引入；CPython 3.13.16 除缺可选包 `rfc8785` 外全绿）。
- **剩余风险**：
  1. `content_safety_store.py` 在 WAL 模式下未先显式 `PRAGMA main.synchronous = FULL` 的跨 SQLite 发行版兼容问题，将于下一步 **CT578（阶段 C：抽取全仓共享受控 SQLite 事务与规范 JSON/摘要层，关闭 F-12 结构债）** 中一并收口。
  2. 原父仍为 `open`，原案例仍为 `not_executed`，本切片不替代正式 Gate。
