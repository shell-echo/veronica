# CT588 C4 B00 规范身份、Lineage、表面声明、适用性与跨边界组合原语（`foundation_r36`）

`accepted`（阶段 C/D / B00 补齐）。承接 [CT587 B13 `data_handling_r36`](CT587_R36_C4_B13_DATA_HANDLING_PRIVACY_LIFECYCLE_EXPORT.md)，依据 accepted r36 `member00`/`member01`（`ADR-BP00-002-R2`）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`A01–A08` / `B00`），新建第 23 个 `r36_canonical` 包 `spec/contract/source_inputs/foundation_r36/`，以严格零事实 writer 的共享不可变 codec/validator 形式一次性迁移 B00 全部 5 项旧候选（`identity_v1`、`lineage_v1`、`surface_v1`、`applicability_v1`、`composition_v1`，将全仓 `pending_c4_r36_migration` 从 30 降至 25）。

## 范围与权威

依据 accepted r36 `member00`/`member01` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B00`：各事实 owner 保留其身份与引用解析权，共享 codec 无事实 writer，复用 codec/validator 不转移事实权；`application_facing_stable` 仅限精确登记 `ClientApplication` 绑定 `A01–A08`，禁止通配符 Client；`public_extension_stable` 精确零成员；`experimental` 零发行；`adapter_private` 不升级为权威事实；稳定表面弃用窗口 ≥ 90 自然日且须全部已登记消费者迁移完成）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/foundation_r36/`（兼容 CPython 3.9 与 3.13，100% 只读无事实 writer、零 SQLite 写入、零三方依赖）：
     - `primitives.py`：
       - **Identity（`identity_v1`）**：`IdentityScope`、`validate_typed_ref`（拒绝空值、通配符 `*`/`?`、非法 digest 或 `bool`/`int` 混淆）、`seal_foundation_record`；
       - **Lineage（`lineage_v1`）**：`CanonicalLineage`、`ClientConsumerBinding`、`verify_consumer_binding`、`verify_lineage_isolation`（强验证两个独立 Client/Tenant/Principal 隔离边界）；
       - **Surface（`surface_v1`）**：`SurfaceDeclaration`、`validate_surface_declaration`（强制 `public_extension_stable` 零目标、`experimental` 零发行、`adapter_private` 不可发行、`application_facing_stable` 必须绑定 `A01–A08` 与 ≥ 90 日弃用窗口 + 全消费者迁移规则）；
       - **Applicability（`applicability_v1`）**：`ApplicabilityEnvelope`、`evaluate_applicability`（三值 `applicable` / `not_applicable` / `unresolved`，窗口与绑定/表面一致性强校验）；
       - **Composition（`composition_v1`）**：`ComposedBoundaryPacket`、`compose_boundary_packet`、`verify_boundary_packet`（显式跨 owner 边界映射、`source_owner != target_owner`、禁止 `adapter_private` 伪装权威事实、全字段自包含摘要校验与不可变负向标志）；
     - `test_foundation_primitives.py`：覆盖 5 大原语的正向/负向/边界/通配符拒绝/跨 lineage 隔离/零公开扩展目标/90 日弃用窗口/篡改摘要/`bool`/`int` 混淆与跨组件边界映射组合测试；
     - `README.md`：记录 B00 共享 codec 无事实 writer 边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `identity_v1`、`lineage_v1`、`surface_v1`、`applicability_v1`、`composition_v1` 为 `migrated_r36_core`（`selected_r36_module = foundation_r36`；总计更新为 `43 core / 33 partial / 25 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `foundation_r36` 为第 23 个 `r36_canonical` 包（总计 32 目录 / `23 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B00 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `23`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `23`。
- **Non-goals**：不在 B00 建立任何事实 writer 或 SQLite 表；不修改已验收的其它 `*_r36` 生产模块；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`8682ef34583348098ab39d39707228572a0cf9af`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT588_R36_C4_B00_FOUNDATION_PRIMITIVES_AND_SURFACES.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/foundation_r36/README.md`
  - `spec/contract/source_inputs/foundation_r36/primitives.py`
  - `spec/contract/source_inputs/foundation_r36/test_foundation_primitives.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`foundation_r36.test_foundation_primitives`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、新增事实 writer、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 偏差与剩余风险

- **验证结果**：
  - 双版本 Python（Apple Xcode CPython 3.9.6 与 `mise` CPython 3.13.16，`-B`）实跑 6 个受影响套件（`foundation_r36.test_foundation_primitives`、`shared_store_r36` 2 套件、`contract_closure_r36` 3 套件），均 **25/25 OK**；
  - `git diff --check` 0 告警，全部改动严格落入白名单；
  - 独立只读审查首轮检出 `0 P1 / 4 P2 / 2 P3`（非稳定表面禁止抢注 `A01–A08` 与 `evaluate_applicability` 拒绝非稳定表面、`verify_lineage_isolation` 按 `.identity` 比较防 revision 绕过、`validate_typed_ref` 与 `proof_refs` 拒绝通配符与 `adapter_private`、`public_extension_stable` 补齐严格 `int`/`bool` 校验、`expected_target_owner` 严格 `str` 与 `_owner_label <= 128`）；全部修复并补齐回归用例后，独立复审确认 **P1=0, P2=0, P3=0**。
- **偏差**：无范围偏差；`R36_C6_C7_PREFLIGHT_BASELINE.md` 仍保留 CT585 全 20 包基线，待后续集中刷新全 23+ 包基线。
- **剩余风险**：
  - 全仓剩余 `pending_c4_r36_migration` 为 25 项（集中在 B05 Context 7 项、B07 Capability/Skill 6 项、B08 Module/Skill 3 项、B20 后置规则 3 项、B14 安全 2 项、B17 运维 2 项、B15 交接 1 项、B16 可靠性 1 项）；
  - 8,600 原父仍为 `open`，原案例仍为 `not_executed`，正式 C7 `ContractArtifactGate` 尚未执行。
