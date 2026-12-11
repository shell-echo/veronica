# CT597 C4 B03/B13 OAD 本地处置与操作 Payload/Handling/DCD 绑定升级（`oad_handling_binding_r36`）

`accepted`（阶段 C/D / 清零全仓旧 r34 待升级里程碑）。承接 [CT596 B01 `lineage_commissioning_r36`](CT596_R36_C4_B01_LINEAGE_COMMISSIONING_AND_MAPPING.md)，依据 accepted r36 `member01`/`member04`/`member06`、`BP03-001-R3`/`BP03-001-R6`/`BP03R2-001-R2` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B03` 与 `B13`），新建第 31 个 `r36_canonical` 包 `spec/contract/source_inputs/oad_handling_binding_r36/`，将全仓最后 3 个 `r34_unique_pending_r36_upgrade` 目录（`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`）升级至规范 r36 实现，原旧目录保留只读并转为 `r34_superseded_reference`，实现全仓 **`r34_unique_pending_r36_upgrade` 归零（3 → 0）**。

## 范围与权威

依据 accepted r36 `B03`/`B13` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)：
- BP03 独占 OAD 已提交身份与本地 restriction/successor 知识；本地处置存储不发行 OAD、不认证调用方、不授权业务操作；限制知识绝不被重试或后继抹除；
- 操作 payload、native OAD、Data Handling Decision（DHD）与 Data Classification Decision（DCD）的内容绑定为纯零 writer 关系校验，严格保留 B03 OAD、B13 Handling、B13 Classification 各自原 owner 边界；拒绝 `authorized` OAD 与 `denied`/`unresolved` DHD 的矛盾，拒绝同 `(owner, identity)` 多 revision 证据伪造独立性，拒绝跨帧同 `(owner, identity, revision)` 摘要分叉。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/oad_handling_binding_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`，零第三方依赖，零导入旧目录）：
     - `oad_disposition_store.py`：`OadLocalDispositionStore`（`BP03 Authorization Authority` 独立 SQLite 存储，取代 `oad_local_disposition`）：支持 `register`、`restrict`、`supersede`，提交前 `_history(db)` 全量回放复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`、防自继/成环/竞争双后继/限制洗白，固化 5 项负向标志；
     - `content_binding.py`：零 writer 内容绑定与校验器（取代 `operation_payload_binding` 与 `projection_classification_binding`）：提供 `bind_operation_payload` 与 `bind_operation_with_handling_and_classification`，固化 `permission_granted=False`、`currentness_proved=False`、`source_authenticated=False`、`reservation_consumed=False`；
     - `test_oad_handling_binding.py`：覆盖 OAD 本地处置（`register → restrict` 不可逆、`register → supersede` 不可逆、防竞争后继/成环/限制后继洗白、重开 `create=False`、损坏 JSON 与额外表、跨 lineage、幂等/冲突、过期 fail-closed）与操作 payload/OAD/DHD/DCD 全链路正向/负向绑定（含 `authorized` OAD 与 `denied`/`unresolved` DHD 矛盾拒绝、证据同 identity 重复拒绝、unresolved DCD 非空 outputs 拒绝、跨帧 digest 分叉拒绝）；
     - `README.md`：说明 B03/B13 严格分离边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `oad_handling_binding_r36`（第 31 个 `r36_canonical` 包），并将 `oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding` 转为 `r34_superseded_reference`（总计 40 目录 / `31 r36_canonical` / `0 r34_unique_pending_r36_upgrade` / `8 r34_superseded_reference` / `1 r36_superseded_reference`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、分层表与 B03/B13 行；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `31`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `31`。
- **Non-goals**：不删改旧 `oad_local_disposition/`、`operation_payload_binding/`、`projection_classification_binding/` 目录；不合并 B03 与 B13 为单一 writer；不发行 OAD/DHD/DCD 或消费 `ApprovalUseReservation`；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`872f746550b066101a16a9ffe30b4378a8352cdb`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT597_R36_C4_B03_B13_OAD_HANDLING_BINDING.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/oad_handling_binding_r36/README.md`
  - `spec/contract/source_inputs/oad_handling_binding_r36/oad_disposition_store.py`
  - `spec/contract/source_inputs/oad_handling_binding_r36/content_binding.py`
  - `spec/contract/source_inputs/oad_handling_binding_r36/test_oad_handling_binding.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`oad_handling_binding_r36.test_oad_handling_binding`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、导入旧 r34 目录、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（最终候选提交 `0ac0efbb`，承接初审提交 `ac23761b`）：
  - 本机 CPython 3.9.6 与 `mise exec python@3.13.16` 双版本实跑 `oad_handling_binding_r36.test_oad_handling_binding`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件），双版各 **21/21 OK**；
  - `git diff --check` 通过，全部 10 个变更文件严格落入白名单，原 3 个旧 r34 目录未删改，零裸写 SQLite `BEGIN`，零 `candidates/` 或旧 r34 目录导入；
  - 独立只读审查员初审 `ac23761b` 发现 `0 P1 / 2 P2 / 3 P3`（allowed DHD 绑 unresolved DCD、`coverage_refs`/`classification_refs` 唯一性与 `dcd.source_ref` 覆盖、`payload_digest` 71 字符 hex、`supersede` 已注册后继精确 ref/窗口校验与负向回归补强），全部于 `0ac0efbb` 修复并经独立终审确认 **`P1=0, P2=0, P3=0`**。
- **偏差与剩余风险**：无偏差。至此全仓达成双清零（110 项旧候选 `pending_c4_r36_migration = 0`，40 个 `source_inputs/` 目录 `r34_unique_pending_r36_upgrade = 0`，共 31 个 `r36_canonical` 包）；本切片不声明 C4/C5/C6/C7 退出，8,600 原父仍为 `open`，原案例为 `not_executed`，正式 `ContractArtifactGate` 尚未执行，2 个宿主第三方依赖阻断与 49 项 r36 新增架构要求仍待后继收口。
