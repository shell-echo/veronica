# CT579 C4 110 个旧候选与 27 个 `source_inputs/` 唯一现行实现选定与机器自检

`accepted`（阶段 C / C4 唯一现行实现选定与旧候选归并收口）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 C 与 [CT578 共享 SQLite 事务层](CT578_R36_C4_SHARED_SQLITE_TRANSACTION_LAYER.md)，依据 [CONTRACT_CLOSEOUT.md](contract_foundation/CONTRACT_CLOSEOUT.md) C4 退出条件与 [CANDIDATE_DISPOSITION.md](contract_foundation/CANDIDATE_DISPOSITION.md)，对 `spec/contract/candidates/` 下全部 110 个旧候选目录与 `spec/contract/source_inputs/` 下全部 27 个实现目录建立机器可核验的唯一现行实现选定总账、跨包依赖隔离校验与剩余 C4 缺口清单，为阶段 D（C5 内容闭包 → C6 同版本 Conformance → C7 正式 `ContractArtifactGate`）提供精确输入。

## 范围与权威

依据 accepted r36（15 成员 / 60 有效 ADR）、[CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A01–A08` / `B00–B20`）与 [CANDIDATE_DISPOSITION.md](contract_foundation/CANDIDATE_DISPOSITION.md)（110 项 `55/46/7/2` 处置）。

- **Scope**：
  1. 新建机器可读总账 `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：
     - 精确覆盖 `spec/contract/candidates/` 全部 110 个目录（无遗漏、无重复、无多余），与 `CANDIDATE_DISPOSITION.md` 在 `(candidate, disposition, target_bucket, legacy_input_code)` 四列严格一致（`选用改编 55 / 归并 46 / 验证参考 7 / 排除 2`）；
     - 为每项候选登记 `c4_status`（`migrated_r36_partial` / `migrated_r36_core` / `pending_c4_r36_migration` / `reference_only` / `excluded`）、唯一选定的现行 `source_inputs/` 模块（禁止将 `验证参考` 或 `排除` 映射为现行规范 producer，禁止别名重标旧通过）与剩余 C4 迁移说明。
  2. 新建机器可读清单 `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：
     - 精确覆盖 `spec/contract/source_inputs/` 全部 27 个目录，区分 `r36_canonical`（18 个 `*_r36` 目录）、`r36_superseded_reference`（1 个 `scenario_exact_selection`）、`r34_superseded_reference`（3 个 `assessment_environment`、`capability_grant`、`witness_branch_design`）与 `r34_unique_pending_r36_upgrade`（5 个 `commissioning_mandate`、`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`、`service_account_mapping`）；
     - 登记各自 `B00–B20` 路由桶、生产/测试 `.py` 文件数及跨包依赖边界。
  3. 新建 C4 唯一现行实现选定报告 `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：汇总 `B00–B20` 21 个路由桶的现行唯一实现覆盖度、依赖隔离结论与进入 C5 前的精确剩余 C4 缺口清单。
  4. 新建双版本 Python 机器自检套件 `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：
     - 双向核验 110 个候选目录与 `CANDIDATE_DISPOSITION.md` / `r36_c4_candidate_selection.csv` 完全一致；
     - 核验 27 个 `source_inputs/` 目录与 `r36_c4_source_inputs_inventory.csv` 完全一致；
     - AST 校验全部 `r36_canonical` 包零依赖任何旧版 `r34_*` / `r36_superseded_reference` 包，且全仓 `source_inputs/` 零导入 `spec/contract/candidates/`；
     - AST 持续复验全部 `r36_canonical` 包零 Python 3.10+ 不兼容语法；
     - 校验 `验证参考`（7）与 `排除`（2）均未绑定现行规范 producer。
- **Non-goals**：不删除 `spec/contract/candidates/` 下任何历史目录或锁文件（遵循 `CANDIDATE_DISPOSITION.md` 保留原文件原则）；不伪造尚未实现的 `B00–B20` 领域代码或声明 C4/C5 已退出；不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`0d943eda2e574ab5eeb2e8a19192cac6e4657449`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT579_R36_C4_CANDIDATE_CONSOLIDATION_AND_SELECTION.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/shared_store_r36/README.md`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑 `shared_store_r36.test_sqlite_tx` 与 `shared_store_r36.test_c4_selection_integrity`；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、110 候选或 27 目录计数漂移、任一 `r36_canonical` 包反向依赖旧目录或导入 `candidates/`、任一 Python 版本自检失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验证与审查结果

- **双版本 Python 机器自检**：`shared_store_r36.test_sqlite_tx` + `shared_store_r36.test_c4_selection_integrity` 在 CPython 3.9.6 与 3.13.16 下均 **8/8 OK**（覆盖 110/110 候选目录与 `CANDIDATE_DISPOSITION.md` 双向一致、27/27 `source_inputs/` 目录分层及跨包 AST 隔离、全路径 `candidates` 禁止导入、跨包相对导入禁止及 18 个 `r36_canonical` 包零 Python 3.10+ 语法不兼容）。
- **Git 与白名单检查**：`git diff --check` 退出码 0，全部变更严格落入 CT579 白名单。
- **独立只读审查**：未参与实现的独立审查者审查精确候选提交 `d9aacc12`，结论 **P1=0、P2=0、P3=2**；2 项 P3 建议（删除冗余空分支死代码、将 `candidates` 导入校验扩展至任意路径段并显式禁止 `level > 1` 跨包相对导入）已全部吸收并双版本复测通过。

## 偏差与剩余风险

- **无范围偏差**。
- **剩余 C4 缺口（精确量化）**：110 个旧候选中仍有 **45 项**处于 `pending_c4_r36_migration`（28 项 `migrated_r36_core`、28 项 `migrated_r36_partial`、7 项 `reference_only`、2 项 `excluded`），`source_inputs/` 下仍有 **5 个** `r34_unique_pending_r36_upgrade` 目录及 **6 个**尚未迁入 `shared_store_r36` 的旧 r36 SQLite 模块；需在 C5 正式闭包前按优先级逐批完成迁移或收口。
- **成熟度边界不变**：本切片属于 C4 选定与盘点收口，不声明 C4/C5 退出，不删除 `spec/contract/candidates/` 原目录，不改变 8,600 原父 `open`、原案例 `not_executed` 或正式 Gate 状态。
