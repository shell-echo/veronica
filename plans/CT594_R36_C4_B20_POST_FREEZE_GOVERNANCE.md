# CT594 C4 B20 兼容演进、场景评估与生产治理独立存储（`post_freeze_governance_r36`）

`accepted`（阶段 C/D / B20 补齐，清零全仓 C4 `pending`）。承接 [CT593 B15–B17 `operability_reliability_r36`](CT593_R36_C4_B15_B16_B17_OPERABILITY_AND_RELIABILITY.md)，依据 accepted r36 `member10`/`member11`/`member12`（`BP05`：Compatibility evolution、Scenario/Product evaluation、Deployment qualification & Production readiness）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B20`），新建第 29 个 `r36_canonical` 包 `spec/contract/source_inputs/post_freeze_governance_r36/`，按原 owner 分离建立三个独立 SQLite 权威存储，一次性迁移 B20 剩余全部 3 项旧候选（`compatibility_v1`、`evaluation_v1`、`production_v1`），将全仓 110 项旧候选的 `pending_c4_r36_migration` 从 3 降至 **0**（`68 core / 33 partial / 0 pending / 7 reference_only / 2 excluded`）。

## 范围与权威

依据 accepted r36 `BP05` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B20`：`BP05` 适用决策 owner 各自独立，`KernelFreezeAuthority` 与生产批准 owner 保持独立；B19/B20 规范类型不等于真实 Gate 已执行、Kernel 已冻结或获得生产批准）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/post_freeze_governance_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `governance_stores.py`：三个严格独立的本地 SQLite 权威存储（各自独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `CompatibilityEvolutionStore`（`BP05 Compatibility Evolution Authority`，迁移 `compatibility_v1`）：签发/撤销 `CompatibilityAssessmentRecord`，强制 C1 90 天弃用窗口与全 consumer 迁移双条件（`sunset_eligible=True` 需 `deprecation_window_days >= 90` 且 `all_registered_consumers_migrated=True`），禁止就地重绑旧版本摘要；
       2. `ScenarioEvaluationStore`（`BP05 Scenario Evaluation Authority`，迁移 `evaluation_v1`）：签发/撤销 `EvaluationDecisionRecord`，强校验独立 `freeze_decision_ref`（`BP05 Kernel Freeze Authority`）与外部 `witness_evidence_ref`，`passed` 时要求 `blocking_findings == ()`、`executed_cases >= 1`、`failed_cases == 0`、`unresolved_cases == 0`；
       3. `ProductionGovernanceStore`（`BP05 Production Governance Authority`，与 `BP05 Kernel Freeze Authority` 严格独立，迁移 `production_v1`）：签发/撤销 `ProductionQualificationRecord`，消费自包含验真、同 lineage、未撤销且活动窗内的 `EvaluationDecisionRecord`（`outcome == 'passed'`）与 `CompatibilityAssessmentRecord`（非 `breaking_blocked`/`unresolved`），`qualified` 时要求 `open_blockers == ()`；
     - 全部收据与 outbox publication 固化不可变负向成熟度标志：`kernel_frozen=False`、`formal_gate_executed=False`、`deployment_executed=False`、`production_ready=False`、`production_approved=False`；
     - `test_governance_stores.py`：覆盖三权威独立性、正向/负向/撤销/过期/重启重开（`create=False`）/跨 store 验真与篡改阻断/`bool` 冒充 `int` 拒绝/跨 lineage 隔离/幂等与请求冲突/损坏 JSON 与额外表拒绝；
     - `README.md`：说明 B20 三权威独立边界与严格非成熟度声明。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `compatibility_v1`、`evaluation_v1`、`production_v1` 至 `migrated_r36_core`（`selected_r36_module = post_freeze_governance_r36`；总计 `68 core / 33 partial / 0 pending / 7 reference_only / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `post_freeze_governance_r36` 为第 29 个 `r36_canonical` 包（总计 38 目录 / `29 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B20 行与 C4 状态分布表（`pending = 0`）；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `29`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `29`。
- **Non-goals**：不合并三个权威或与 `KernelFreezeDecisionStore` 共库；不执行或声称正式 `ContractArtifactGate`/`KernelFreezeGate` 已通过、不声称 Kernel 已冻结或生产已批准；不修改 `contract_subject_r36` 生产代码；不声明 C4/C5/C6/C7 退出（仍有 5 个 `r34_unique_pending_r36_upgrade` 与部分 `partial` 边待后续收口）；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`234e3bc2bd469143f5746cb641c036c2e986964f`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT594_R36_C4_B20_POST_FREEZE_GOVERNANCE.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/post_freeze_governance_r36/README.md`
  - `spec/contract/source_inputs/post_freeze_governance_r36/governance_stores.py`
  - `spec/contract/source_inputs/post_freeze_governance_r36/test_governance_stores.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`post_freeze_governance_r36.test_governance_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、越权声明正式 Gate/冻结/生产批准、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（精确候选提交 `a413cedf`）：
  - 本机 CPython 3.9.6 与 `mise exec python@3.13.16` 双版本实跑 `post_freeze_governance_r36.test_governance_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件），双版各 **21/21 OK**；
  - `git diff --check` 通过，变更严格落入白名单，零裸写 SQLite `BEGIN`，零 `candidates/` 导入；
  - 独立只读审查员审查精确候选提交 `a413cedf`，结论 **P1=0, P2=0, P3=2**（满足零 P1/P2 验收条件）。
- **偏差与非阻塞 P3 备忘**：
  1. `test_governance_stores.py:536-552` 中 `qualified` + 非空 `open_blockers` 用例传入了 `e_failed`，提前命中 `qualified-requires-eval-passed` 而未触发 `_prod_rules_valid`（实现本身完整）；
  2. `test_governance_stores.py:363-577` 已覆盖额外篡改表，但未显式构造损坏 JSON 落库用例及部分跨 store 负向分支（上游撤销/过期/subject 不匹配/breaking_blocked/回滚，实现本身均已守卫，留待后续补齐）。
- **剩余风险**：全仓 110 项旧候选的 `pending_c4_r36_migration` 已归零（`68 core / 33 partial / 0 pending / 7 reference_only / 2 excluded`），但本切片不声明 C4/C5/C6/C7 退出（仍有 5 个 `r34_unique_pending_r36_upgrade` 与部分 `partial` 边待后续收口）；8,600 原父仍为 `open`，原案例为 `not_executed`，正式 `ContractArtifactGate` 尚未执行，Kernel 未冻结，生产未批准。
