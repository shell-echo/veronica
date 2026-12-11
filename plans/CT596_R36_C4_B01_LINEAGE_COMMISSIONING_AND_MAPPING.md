# CT596 C4 B01 有限首次安装委任与 Owner-Local 服务账号映射升级（`lineage_commissioning_r36`）

`accepted`（阶段 C/D / B01 r34 升级收口）。承接 [CT595 全 29 包 C6/C7 基线刷新](CT595_R36_C6_C7_29_PACKAGE_BASELINE_REFRESH.md)，依据 accepted r36 `member00`/`member01`/`member04`/`member11`、`BP03-001-R6` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B01` 与「有限首次安装的 C1 映射」），新建第 30 个 `r36_canonical` 包 `spec/contract/source_inputs/lineage_commissioning_r36/`，将 `r34_unique_pending_r36_upgrade` 中属于 B01 的 2 个旧模块（`commissioning_mandate`、`service_account_mapping`）升级至规范 r36 独立存储边界，原旧目录保留只读并转为 `r34_superseded_reference`（全仓 `r34_unique_pending_r36_upgrade` 由 5 降至 3）。

## 范围与权威

依据 accepted r36 `B01` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)：
- 有限首次安装中，外部 commissioning authority 不是 `OperationActorRef`、Kernel 类型或事实 writer；`Lineage Authority` 与 `BP03 Authorization Authority` 各自消费同一独立 mandate/claim 的命名子步，各自独立持久化提交，不形成联合事务；`staged` 不得作普通消费；写入口关闭后进入 `closed_for_handoff`，终态交接 `handed_off` 后 commissioning-only 读凭据失效；
- Owner-local service-account mapping 仅记录已单独选定的既有三元组映射（`BusinessApplication` / `ClientApplication` / `ClientApplicationServicePrincipal`）及精确外部选择器（禁止通配符/`latest`/`current` 与 `Tenant`/`Principal` 越界），仅允许 `record` 与最多一次单调缩减 `restrict`（不可逆复活）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/lineage_commissioning_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`，零第三方依赖，零导入旧目录）：
     - `commissioning_stores.py`：三个严格独立的本地 SQLite 权威存储（各自独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `LineageCommissioningStore`（`B01 Lineage Authority`，取代 `commissioning_mandate` 的 Lineage 子步）：仅允许 `veronica_service_actor` 分支，强制 `staged → closed_for_handoff → handed_off` 或 `revoked` 单调转移，`staged` 禁止普通当前读，`handed_off` 后 commissioning 读凭据失效；
       2. `Bp03CommissioningSeedStore`（`BP03 Authorization Authority`，取代 `commissioning_mandate` 的 BP03 子步）：独立分库与独立事务，仅允许有限管理动作种子，禁止普通业务 OAD/CredentialGrant；
       3. `ServiceAccountMappingStore`（`B01 Lineage Authority`，独立 SQLite 文件，取代 `service_account_mapping`）：精确外部选择器（禁止 `*`/`latest`/`current`）、禁止 `Tenant`/`Principal` 冒充、`record → restrict` 单调缩减不可逆；
     - 全部收据与 outbox publication 固化不可变负向标志：`tenant_or_principal_created=False`、`business_oad_issued=False`、`credential_grant_issued=False`、`reader_authenticated=False`、`live_root_provisioned=False`；
     - `test_commissioning_stores.py`：覆盖三权威独立性、两 owner 独立子步消费同一 mandate/claim、`staged → closed_for_handoff → handed_off`、撤销阻断、mapping `record → restrict` 不可逆、重开（`create=False`）、损坏 JSON 与额外表拒绝、幂等与冲突、跨 lineage 隔离；
     - `README.md`：说明 B01 三独立存储边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `lineage_commissioning_r36`（第 30 个 `r36_canonical` 包），并将 `commissioning_mandate` 与 `service_account_mapping` 的 `tier` 更新为 `r34_superseded_reference`（总计 39 目录 / `30 r36_canonical` / `3 r34_unique_pending_r36_upgrade` / `5 r34_superseded_reference` / `1 r36_superseded_reference`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、分层表与 B01 行；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `30`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `30`。
- **Non-goals**：不删改旧 `commissioning_mandate/` 或 `service_account_mapping/` 目录；不合并 Lineage 与 BP03 为联合事务；不执行真实根供给、认证或部署；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`91ed5b7285cf25fea54b2998f48e919dede6fb1d`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT596_R36_C4_B01_LINEAGE_COMMISSIONING_AND_MAPPING.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/lineage_commissioning_r36/README.md`
  - `spec/contract/source_inputs/lineage_commissioning_r36/commissioning_stores.py`
  - `spec/contract/source_inputs/lineage_commissioning_r36/test_commissioning_stores.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`lineage_commissioning_r36.test_commissioning_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、导入旧 r34 目录、合并跨权威事务、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（精确候选提交 `6158c139`）：
  - 本机 CPython 3.9.6 与 `mise exec python@3.13.16` 双版本实跑 `lineage_commissioning_r36.test_commissioning_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件），双版各 **21/21 OK**；
  - `git diff --check` 通过，变更严格落入白名单，原 `commissioning_mandate/` 与 `service_account_mapping/` 目录未删改，零裸写 SQLite `BEGIN`，零 `candidates/` 或旧 r34 目录导入；
  - 独立只读审查员审查精确候选提交 `6158c139`，结论 **P1=0, P2=0, P3=2**（满足零 P1/P2 验收条件；其中 P3-1 `R36_C4_IMPLEMENTATION_SELECTION.md:16` 残留计数 `5` 已于验收提交中同步修正为 `3`）。
- **偏差与非阻塞 P3 备忘**：
  - P3-2：`test_commissioning_stores.py` 未显式断言二次 `restrict_mapping`、`recover()`、过期 fail-closed 与 `_exact_selector` 的非 NFC/`Cc`/超长边界（对应实现代码均已完整校验，留待后续补强）。
- **剩余风险**：全仓 `r34_unique_pending_r36_upgrade` 已由 5 降至 **3**（仅剩 B03/B13：`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`）；不声明 C4/C5/C6/C7 退出，8,600 原父仍为 `open`，原案例为 `not_executed`，正式 `ContractArtifactGate` 尚未执行，真实根供给与认证未执行。
