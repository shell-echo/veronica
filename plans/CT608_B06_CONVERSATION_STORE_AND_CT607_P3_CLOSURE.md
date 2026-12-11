# CT608 B06 `memory_r36` 独立 `ConversationStore`（`conversation_v1`/`conversation_governance_v1` → `core`）与 CT607 P3 关闭

`accepted`（阶段 C/D `partial → core` 收敛 + AP00 P3 硬化，非正式 Gate 声明）。承接 [CT607](CT607_AP00_REPRODUCIBLE_NO_GIT_AND_P3_CLOSURE.md)，一方面关闭 CT607 遗留的全部 2 项 P3（`reproducible_check.py` 相对路径 `__pycache__` 过滤、`test_reproducible_no_git.py` 缓存忽略不变性与缺失文件/目录 fail-closed 单测）；另一方面在 `spec/contract/source_inputs/memory_r36/` 新增 `BP01 Conversation Authority` 独立 SQLite 权威存储 `conversation_store.py` 及双版测试 `tests/test_conversation_store.py`，实现会话线程/不可变轮次推进与消费 B13 `PrivacyAccessDecision` 受保护治理读取，将 B06 全部 2 项 `partial`（`conversation_v1`、`conversation_governance_v1`）推进至 `migrated_r36_core`（110 项旧候选总账更新为 **`74 core / 27 partial / 0 pending / 7 reference_only / 2 excluded`**，B06 清零 `partial`）。

## 范围与权威

- **Scope**：
  1. 关闭 CT607 全部 2 项 P3：
     - `src/veronica/reproducible_check.py`：`_iter_runtime_files` 先计算 `rel_path = path.relative_to(root)` 再过滤 `'__pycache__' in rel_path.parts or rel_path.suffix in ('.pyc', '.pyo')`；
     - `tests/integration/test_reproducible_no_git.py`：补齐 `__pycache__`/`.pyc`/`.pyo` 忽略不变性与缺失必需文件/目录 fail-closed 单测；
  2. 新增 `spec/contract/source_inputs/memory_r36/conversation_store.py`（零裸写 `BEGIN`，复用 `shared_store_r36.sqlite_tx` 与 `data_handling_r36.common`）：
     - `ConversationStore`（`BP01 Conversation Authority` 独立 SQLite 权威库）：支持 `open_conversation`、`append_turn`（单调 `expected_previous` 与 `source_cut_ref` 绑定）、`govern_conversation_read`（消费受保护 B13 `PrivacyAccessDecision` + 验签帧，拒 `denied`/`unresolved`/已撤销/过期/跨租户）、`read_current`、`recover`；
     - 固化负向边界标志：`memory_record_mutated=False`、`privacy_policy_issued=False`、`execution_mutated=False`、`billing_settled=False`；
  3. 新增 `spec/contract/source_inputs/memory_r36/tests/test_conversation_store.py`：覆盖开会话、单调追加、幂等回放与冲突拒收、B13 隐私决策消费（`permitted` 通过、`denied`/`unresolved`/撤销/过期/跨主体/篡改帧均 fail-closed）、冷启重开、并发竞争最多一胜者与落盘篡改检测；
  4. 同步更新 C4 台账：`plans/contract_foundation/traceability/r36_c4_candidate_selection.csv` 与 `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`（`conversation_v1`、`conversation_governance_v1` → `migrated_r36_core`，总账 `74 core / 27 partial / 0 pending`）。
- **Non-goals**：不引入未锁第三方依赖；不合并跨 owner 写入库；不声明正式 `ContractArtifactGate`、`ApplicationDependencyLockGate` 或生产批准已通过；不改变 8,600 原父 `open` 或 49 项 r36 新要求 `not_executed` 正式状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`3d84ea5f9c8f0915379de3f1adb76f9339ffb2cb`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT608_B06_CONVERSATION_STORE_AND_CT607_P3_CLOSURE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `src/veronica/reproducible_check.py`
  - `tests/integration/test_reproducible_no_git.py`
  - `spec/contract/source_inputs/memory_r36/conversation_store.py`
  - `spec/contract/source_inputs/memory_r36/tests/test_conversation_store.py`
- **验证**：
  - CPython `3.9.6` 与 `3.13.16` 双版本实跑 `memory_r36/tests/test_conversation_store.py`、`shared_store_r36.test_c4_selection_integrity`、`contract_closure_r36` 及 `tests/integration/` 全部集成测试；
  - `tools/contract/.venv/bin/python` 实跑 `memory_r36` 全量测试（105 + 新增用例全绿）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、跨 owner 合并写库、任一双版测试失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证结果与独立审查

- **双版本 Python 测试**：
  - `memory_r36/tests/test_conversation_store.py`：CPython `3.9.6`（2/2 OK）与 `3.13.16`（2/2 OK）双绿；
  - 核准工具链 `tools/contract/.venv` 下 `memory_r36` 全量测试：**107/107 OK**；
  - `shared_store_r36` + `contract_closure_r36`：19/19 OK（含 C4 110 候选与 40 目录完整性、零裸写 `BEGIN`、跨包依赖隔离校验）；
  - `tests/integration/` 全套集成测试：CPython `3.9.6`（15/15 OK）与 `3.13.16`（15/15 OK）双绿。
- **独立只读审查**（未参与修改的独立 reviewer）：
  - 初审精确候选提交 `58c97894` 发现 `1 P1 / 2 P2 / 2 P3`（跨主体 `subject_ref` 隐私决策绕过、4 入口 `lineage_ref` 绑定校验、`ConversationReceipt` 负向标志 `init=False`、回放帧一致性及负向测试补齐）；
  - 全部修复提交至精确候选 `5d288144` 后复审结论：**`P1 = 0, P2 = 0, P3 = 0`（0/0/0 通过）**。

## 偏差与剩余风险

- **偏差**：实施中同步更新了 `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv` 中 `memory_r36` 的文件计数（`11 prod / 10 test`）与允许跨包依赖清单，并已预先纳入本计划白名单。
- **剩余风险**：本切片推进本地规范实现至 `74 core / 27 partial / 0 pending`（B06 零 `partial`），不构成正式 `ContractArtifactGate`、`ApplicationDependencyLockGate` 或生产批准；8,600 原父仍为 `open`，49 项 r36 新要求仍为 `not_executed`。
