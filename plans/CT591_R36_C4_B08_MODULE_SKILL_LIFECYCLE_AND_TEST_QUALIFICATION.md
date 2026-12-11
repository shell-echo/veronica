# CT591 C4 B08 Module/Skill 生命周期与受限测试准入资格存储（`module_lifecycle_r36`）

`accepted`（阶段 C/D / B08 补齐）。承接 [CT590 B07 `capability_governance_r36`](CT590_R36_C4_B07_CAPABILITY_OFFERING_SELECTION_SKILL_TRANSFORMATION.md)，依据 accepted r36 `member03`/`member09`（`BP02`/`BP02R3`：Restricted test admission, qualification and formal governance）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B08`），新建第 26 个 `r36_canonical` 包 `spec/contract/source_inputs/module_lifecycle_r36/`，按原 owner 分离建立三个独立 SQLite 权威存储，一次性迁移 B08 剩余全部 3 项旧候选（`module_lifecycle_v1`、`skill_lifecycle_v1`、`test_qualification_v1`，将全仓 `pending_c4_r36_migration` 从 12 降至 9，B08 零 `pending`）。

## 范围与权威

依据 accepted r36 `member03`/`member09` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B08`：`BP02 Module Lifecycle Authority`、`BP02 Skill Lifecycle Authority`、`BP02 Test Admission Authority` 分别独立写各自生命周期与受限测试准入决定；零公开 target 基线下没有 positive per-Profile 资格对象；正式激活仅在 Kernel freeze 后由独立 `Formal Module Admission Authority` 决定，本包绝不提前授予正式激活）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/module_lifecycle_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `lifecycle_stores.py`：三个严格独立的本地 SQLite 权威存储（各自独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `ModuleLifecycleStore`（`BP02 Module Lifecycle Authority`，迁移 `module_lifecycle_v1`）：`registered → restricted_test ↔ suspended → retired` 状态机，单调推进 revision，禁止提前进入 `formal_active`，`retired` 终态不可逆；
       2. `SkillLifecycleStore`（`BP02 Skill Lifecycle Authority`，迁移 `skill_lifecycle_v1`）：消费受保护 `SkillDefinition`（B07）与受保护 `ModuleLifecycleState`（强制模块处于 `restricted_test` 且未 `suspended`/`retired` 时才允许 Skill 进入 `active`），管理 `registered → active → deprecated → retired`；
       3. `TestAdmissionQualificationStore`（`BP02 Test Admission Authority`，迁移 `test_qualification_v1`）：消费受保护 `ModuleLifecycleState` 与独立 Witness/Evidence 引用，签发 `MinimumTestAdmissionDecision`（`admitted` / `denied` / `unresolved`），强制校验有效窗、支持撤销、零公开扩展目标（`public_extension_target_qualified=False`、`formal_admission_granted=False`）；
     - 全部收据与 outbox publication 固化不可变负向标志：`formal_admission_granted=False`、`public_extension_target_qualified=False`、`kernel_frozen=False`、`production_ready=False`、`billing_settled=False`；
     - `test_module_lifecycle.py`：覆盖三权威独立端到端协作（`ModuleLifecycle → TestAdmissionQualification → SkillLifecycle`）、状态机非法跃迁与 `retired` 不可逆、非活跃模块阻断 Skill 激活与测试准入、过期/撤销阻断、内存篡改自包含摘要拦截、跨 lineage 隔离、幂等/请求冲突、损坏 JSON 解码与额外表拒绝；
     - `README.md`：说明 B08 三权威独立边界、零公开目标基线与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `module_lifecycle_v1`、`skill_lifecycle_v1`、`test_qualification_v1` 至 `migrated_r36_core`（`selected_r36_module = module_lifecycle_r36`；总计更新为 `59 core / 33 partial / 9 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `module_lifecycle_r36` 为第 26 个 `r36_canonical` 包（总计 35 目录 / `26 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B08 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `26`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `26`。
- **Non-goals**：不合并三个 B08 权威为单一 SQLite 文件或单一聚合 writer；不实现 post-freeze 正式激活（`formal_admission_granted=False`）；不产生任何公开扩展 Profile 资格对象；不修改 `provider_r36`/`contract_subject_r36`/`capability_governance_r36` 生产代码；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`dfc92bf5be4cf502b21fdb7c7c5ddaa4c8afc281`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT591_R36_C4_B08_MODULE_SKILL_LIFECYCLE_AND_TEST_QUALIFICATION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/module_lifecycle_r36/README.md`
  - `spec/contract/source_inputs/module_lifecycle_r36/lifecycle_stores.py`
  - `spec/contract/source_inputs/module_lifecycle_r36/test_module_lifecycle.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`module_lifecycle_r36.test_module_lifecycle`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 6 个受影响套件（`module_lifecycle_r36.test_module_lifecycle`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件），均 **21/21 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮直接通过：**P1=0, P2=0**（2 项非阻塞 P3 建议已记录：单测可补充 `testadm` 过期/非 `admitted` 读取及 `skilllc` 非 `restricted_test` 阻断断言；`TransitionSkillLifecycleCommand` 可增加 `module_ref.revision` 单调性纵深防御）。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包基线，待剩余 C4 缺口清零时统一刷新全量基线。
- **剩余风险**：
  - 全仓剩余 `pending_c4_r36_migration` 已压减至个位数 **9 项**（B14 安全 2 项、B15 交接 1 项、B16 可靠性 1 项、B17 运维 2 项、B20 后置规则 3 项）；
  - 8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
