# CT590 C4 B07 Capability/Offering/Selection/Skill/Transformation 规范治理存储（`capability_governance_r36`）

`accepted`（阶段 C/D / B07 补齐）。承接 [CT589 B05 `context_r36`](CT589_R36_C4_B05_CONTEXT_AND_HISTORY_CUT_STORE.md)，依据 accepted r36 `member03`/`member09`（`BP02`：Interop、Offerings and deterministic selection、Generic capability semantic completion、独立 Transformation 语义权威）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A04`/`A05` / `B07`），新建第 25 个 `r36_canonical` 包 `spec/contract/source_inputs/capability_governance_r36/`，严格按原 owner 分离建立五个独立 SQLite 权威存储，一次性迁移 B07 剩余全部 6 项旧候选（`capability_v1`、`capability_completion_v1`、`offering_selection_v1`、`selection_consumption_v1`、`skill_v1`、`transformation_v1`，将全仓 `pending_c4_r36_migration` 从 18 降至 12，B07 零 `pending`）。

## 范围与权威

依据 accepted r36 `member03`/`member09` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A04`、`A05`、`B07`：`Capability Governance Authority`、`Transformation Semantics Authority`、`Offering Authority`、`Selection Authority`、`Capability Operation Authority` 分别独立写自身事实，绝不合并；零公开扩展 target 激活；不代写生命周期/Artifact/Dispatch/Provider 事实；全部状态对象自包含摘要封存并在消费端验真）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/capability_governance_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `definitions.py`：五个独立 owner 常量、不可变状态记录与自包含摘要验真函数（`capability_definition_valid`、`skill_definition_valid`、`transformation_definition_valid`、`offering_declaration_valid`、`selection_decision_valid`、`completion_record_valid`）及确定性候选决胜与 `verify_selection_consumption` 消费守卫；
     - `governance_stores.py`：五个严格独立的本地 SQLite 权威存储（各自独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `CapabilityRegistryStore`（`Capability Governance Authority`，迁移 `capability_v1`、`skill_v1`）；
       2. `TransformationAuthorityStore`（`Transformation Semantics Authority`，迁移 `transformation_v1`）；
       3. `OfferingStore`（`Offering Authority`，迁移 `offering_selection_v1` 供给侧，消费受保护 `CapabilityDefinition`）；
       4. `SelectionStore`（`Selection Authority`，迁移 `offering_selection_v1` 选择侧与 `selection_consumption_v1`，按 `(priority, offering_identity)` 确定性选定并支持撤销与消费校验）；
       5. `CapabilityOperationStore`（`Capability Operation Authority`，迁移 `capability_completion_v1`，消费受保护且未撤销未过期的 `SelectionDecision`，未知外部效应强制记为 `unresolved`）；
     - 全部收据与 outbox publication 固化不可变负向标志：`public_extension_activated=False`、`lifecycle_mutated=False`、`artifact_mutated=False`、`provider_invoked=False`、`billing_settled=False`；
     - `test_capability_governance.py`：覆盖五权威独立端到端协作（`Capability → Offering → Deterministic Selection → Consumption Check → Completion` 与独立 `TransformationAuthority`）、撤销/过期阻断、未知外部效应禁止伪装 `succeeded`、内存篡改自包含摘要拦截、跨 lineage 隔离、幂等/请求冲突、损坏 JSON 解码拒绝与额外表拒绝；
     - `README.md`：说明 B07 五权威独立边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 B07 剩余 6 项旧候选至 `migrated_r36_core`（`selected_r36_module = capability_governance_r36`；总计更新为 `56 core / 33 partial / 12 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `capability_governance_r36` 为第 25 个 `r36_canonical` 包（总计 34 目录 / `25 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B07 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `25`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `25`。
- **Non-goals**：不合并五个 B07 权威为单一 SQLite 文件或单一聚合 writer；不修改 `provider_r36`、`dispatch_r36`、`artifact_eligibility_r36` 生产代码；不激活任何公开扩展 target；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`85845c79e994db711f690df0e532b60966175e3f`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT590_R36_C4_B07_CAPABILITY_OFFERING_SELECTION_SKILL_TRANSFORMATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/capability_governance_r36/README.md`
  - `spec/contract/source_inputs/capability_governance_r36/definitions.py`
  - `spec/contract/source_inputs/capability_governance_r36/governance_stores.py`
  - `spec/contract/source_inputs/capability_governance_r36/test_capability_governance.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`capability_governance_r36.test_capability_governance`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 6 个受影响套件（`capability_governance_r36.test_capability_governance`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件），均 **22/22 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮检出 `0 P1 / 2 P2 / 2 P3`（`SelectionStore.issue_selection` 存在确定性 winner 时禁止 `denied`/`unresolved`、统一激活窗与候选 `lineage`/`capability` 校验、`CapabilityOperationStore.record_completion` 消费受保护 `CapabilityDefinition` 并校验 `operation in capability.operations`、`capability.scope_ref == self._scope` 显式比对及补齐负向单测）；全部修复并补齐回归用例后，独立复审确认 **P1=0, P2=0, P3=0**。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包基线，待剩余 C4 缺口清零或阶段收口时统一刷新全量基线。
- **剩余风险**：
  - 全仓剩余 `pending_c4_r36_migration` 仅剩 **12 项**（B08 Module/Skill/Test 3 项、B20 后置规则 3 项、B14 Interpretation/Skill 安全 2 项、B17 Observability/Operability 2 项、B15 `resource_handoff_v1` 1 项、B16 `reliability_v1` 1 项）；
  - 8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
