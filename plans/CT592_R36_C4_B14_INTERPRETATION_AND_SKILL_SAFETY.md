# CT592 C4 B14 内容解释安全与 Skill 安全独立存储（`safety_guards_r36`）

`accepted`（阶段 C/D / B14 补齐）。承接 [CT591 B08 `module_lifecycle_r36`](CT591_R36_C4_B08_MODULE_SKILL_LIFECYCLE_AND_TEST_QUALIFICATION.md)，依据 accepted r36 `member07`（`BP03R3`）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B14`），新建第 27 个 `r36_canonical` 包 `spec/contract/source_inputs/safety_guards_r36/`，按原 owner 分离建立两个独立 SQLite 权威存储，一次性迁移 B14 剩余全部 2 项旧候选（`interpretation_safety_v1`、`skill_safety_v1`，将全仓 `pending_c4_r36_migration` 从 9 降至 7，B14 零 `pending`）。

## 范围与权威

依据 accepted r36 `member07` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B14`：`Content Interpretation Safety Authority` 与 `Skill Safety Authority` 分别独立写各自决定；绝不替代 `B03` 授权或 `B13` 数据处理；解释/加载精确消费者分别消费对应当前决定）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/safety_guards_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `safety_stores.py`：两个严格独立的本地 SQLite 权威存储（独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `ContentInterpretationSafetyStore`（`BP03R3 Content Interpretation Safety Authority`，迁移 `interpretation_safety_v1`）：签发/撤销/受保护读取/恢复 `InterpretationSafetyDecision`（`safe` / `blocked` / `unresolved`），禁止自发扫描证据、`risk_flags` 非空时禁止签发 `safe`、撤销/过期/非 `safe` 阻断 `read_current`；
       2. `SkillSafetyStore`（`BP03R3 Skill Safety Authority`，迁移 `skill_safety_v1`）：消费受保护 B07 `SkillDefinition`（`skill_definition_valid` + `verify_frame`），签发/撤销/受保护读取/恢复 `SkillSafetyDecision`（`safe` / `blocked` / `unresolved`），强制 `allowed_operations` 为 `skill_def.declared_operations` 子集、禁止自发扫描证据、`risk_flags` 非空时禁止签发 `safe`、撤销/过期/非 `safe` 阻断 `read_current`；
     - 全部收据与 outbox publication 固化不可变负向标志：`authorization_granted=False`、`data_handling_substituted=False`、`skill_activated=False`、`execution_mutated=False`、`billing_settled=False`；
     - `test_safety_stores.py`：覆盖两权威正向签发/受保护读取/撤销/过期/历史恢复、`risk_flags` 非空禁止 `safe`、自发扫描证据拒绝、Skill 越界 `allowed_operations` 拒绝、内存篡改 `SkillDefinition` 拦截、跨 lineage 隔离、幂等/请求冲突、损坏 JSON 解码与额外表拒绝；
     - `README.md`：说明 B14 两权威独立边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `interpretation_safety_v1`、`skill_safety_v1` 至 `migrated_r36_core`（`selected_r36_module = safety_guards_r36`；总计更新为 `61 core / 33 partial / 7 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `safety_guards_r36` 为第 27 个 `r36_canonical` 包（总计 36 目录 / `27 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B14 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `27`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `27`。
- **Non-goals**：不合并两个 B14 权威为单一 SQLite 文件或单一聚合 writer；不替代 B03 授权或 B13 数据处理；不修改 `artifact_eligibility_r36`/`workspace_writer_r36`/`capability_governance_r36` 生产代码；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`9629052e748de15dd639fb18c4401989f7974ab2`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT592_R36_C4_B14_INTERPRETATION_AND_SKILL_SAFETY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/safety_guards_r36/README.md`
  - `spec/contract/source_inputs/safety_guards_r36/safety_stores.py`
  - `spec/contract/source_inputs/safety_guards_r36/test_safety_stores.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`safety_guards_r36.test_safety_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 6 个受影响套件（`safety_guards_r36.test_safety_stores`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件），均 **21/21 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮直接通过：**P1=0, P2=0**（2 项非阻塞 P3 建议已记录：`SkillSafetyStore.issue_decision` 可前置 `_check_scope` 将畸形 `allowed_operations` 收敛为 `ValueError`；单测可补充有效 `safe` 决定的正向 `read_current` 断言）。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包基线，待剩余 C4 缺口清零时统一刷新全量基线。
- **剩余风险**：
  - 全仓剩余 `pending_c4_r36_migration` 仅剩 **7 项**（B15 `resource_handoff_v1` 1 项、B16 `reliability_v1` 1 项、B17 `observability_v1`/`operability_v1` 2 项、B20 `compatibility_v1`/`evaluation_v1`/`production_v1` 3 项）；
  - 8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
