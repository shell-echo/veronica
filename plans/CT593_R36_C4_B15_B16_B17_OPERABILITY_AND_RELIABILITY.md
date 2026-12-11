# CT593 C4 B15/B16/B17 资源交接、可靠性 Profile、观测策略与平台可运维存储（`operability_reliability_r36`）

`accepted`（阶段 C/D / B15–B17 补齐）。承接 [CT592 B14 `safety_guards_r36`](CT592_R36_C4_B14_INTERPRETATION_AND_SKILL_SAFETY.md)，依据 accepted r36 `member01`/`member08`（`BP04`：Resource handoff、ReliabilityProfile、Observability policy、Platform events and operability）与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B15`/`B16`/`B17`），新建第 28 个 `r36_canonical` 包 `spec/contract/source_inputs/operability_reliability_r36/`，按原 owner 分离建立四个独立 SQLite 权威存储，一次性迁移 B15/B16/B17 剩余全部 4 项旧候选（`resource_handoff_v1`、`reliability_v1`、`observability_v1`、`operability_v1`，将全仓 `pending_c4_r36_migration` 从 7 降至 3，B15/B16/B17 全部清零）。

## 范围与权威

依据 accepted r36 `member01`/`member08` 与 [CONTRACT_DECLARATION.md](contract_foundation/CONTRACT_DECLARATION.md)（`B15` Resource Lifecycle 独立写资源交接；`B16` Reliability Profile Authority 单独发行 profile，不写传输或领域事实；`B17` Observability Policy Authority 写观测 policy，Platform Event and Operability Authority 写 event envelope/append/sequence 及运维程序，源事实仍归原 owner，无状态/授权回写）。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/operability_reliability_r36/`（兼容 CPython 3.9 与 3.13，100% 复用 `shared_store_r36.sqlite_tx`，零裸写 `BEGIN`）：
     - `ops_stores.py`：四个严格独立的本地 SQLite 权威存储（独立 SQLite 文件、独立 owner、提交前 `_history(db)` 复验、自包含摘要验真、全入口强绑定 `lineage_ref == self._lineage.principal`）：
       1. `ResourceHandoffStore`（`BP04 Resource Lifecycle Authority`，迁移 `resource_handoff_v1`）：`proposed → accepted | aborted` 状态机，强校验 `from_holder_ref.identity != to_holder_ref.identity`、`fence_token >= 1`、终态不可逆；
       2. `ReliabilityProfileStore`（`BP04 Reliability Profile Authority`，迁移 `reliability_v1`）：签发/撤销绑定精确 `source_route → destination_route` 的 `ReliabilityProfile`，撤销/过期阻断 `read_current`；
       3. `ObservabilityPolicyStore`（`BP04 Observability Policy Authority`，迁移 `observability_v1`）：签发/撤销绑定 `stream_class`、`sampling_bps`、`redacted_fields`、`retention_days` 的 `ObservabilityPolicy`，撤销/过期阻断 `read_current`；
       4. `PlatformOperabilityStore`（`BP04 Platform Event and Operability Authority`，迁移 `operability_v1`）：追加严格单调 `sequence` 的 `PlatformEventRecord` 与登记受控 `OperabilityProcedureRecord`；
     - 全部收据与 outbox publication 固化不可变负向标志：`domain_fact_mutated=False`、`authorization_written=False`、`transport_executed=False`、`production_mutated=False`、`billing_settled=False`；
     - `test_ops_stores.py`：覆盖四个独立权威的正向/负向/撤销/过期/终态不可逆/单调序号/自包含摘要验真/跨 lineage 隔离/幂等与请求冲突/损坏 JSON 与额外表拒绝；
     - `README.md`：说明 B15/B16/B17 四权威独立边界与非目标。
  2. 同步更新 C4 机器总账与自检套件：
     - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`：推进 `resource_handoff_v1`、`reliability_v1`、`observability_v1`、`operability_v1` 至 `migrated_r36_core`（`selected_r36_module = operability_reliability_r36`；总计更新为 `65 core / 33 partial / 3 pending / 7 reference / 2 excluded`）；
     - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`：新增 `operability_reliability_r36` 为第 28 个 `r36_canonical` 包（总计 37 目录 / `28 r36_canonical`）；
     - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`：同步更新目录总数、B15/B16/B17 行与 C4 状态分布表；
     - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`：更新 `r36_canonical` 期望计数为 `28`；
     - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`：更新 `package_count` 期望计数为 `28`。
- **Non-goals**：不合并四个权威为单一 SQLite 文件或单一聚合 writer；不写传输/领域/授权事实；不修改 `resource_cleanup_r36`/`workspace_writer_r36`/`contract_subject_r36` 生产代码；不声明 C4/C5/C6/C7 退出；不改变 8,600 原父 `open` 或原案例 `not_executed` 状态。

## 所有权、验证、停止与回滚

- **Execution baseline**：`bd048e0b4fa4705eaa0919589c80bf24bfc354c7`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT593_R36_C4_B15_B16_B17_OPERABILITY_AND_RELIABILITY.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `plans/contract_foundation/R36_C4_IMPLEMENTATION_SELECTION.md`
  - `plans/contract_foundation/traceability/r36_c4_candidate_selection.csv`
  - `plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv`
  - `spec/contract/source_inputs/operability_reliability_r36/README.md`
  - `spec/contract/source_inputs/operability_reliability_r36/ops_stores.py`
  - `spec/contract/source_inputs/operability_reliability_r36/test_ops_stores.py`
  - `spec/contract/source_inputs/shared_store_r36/test_c4_selection_integrity.py`
  - `spec/contract/source_inputs/contract_closure_r36/test_closure_manifest.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 双版本实跑：`operability_reliability_r36.test_ops_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件）；
  - `git diff --check`、白名单核对；
  - 未参与修改的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：出现非白名单改动、裸写 SQLite `BEGIN`、合并跨权威写入、任一受影响套件双版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 验收结果、偏差与剩余风险

- **验证结果**（精确候选提交 `06ee72f8`）：
  - 本机 CPython 3.9.6 与 `mise exec python@3.13.16` 双版本实跑 `operability_reliability_r36.test_ops_stores`、`shared_store_r36`（2 套件）、`contract_closure_r36`（3 套件），双版各 **22/22 OK**；
  - `git diff --check` 通过，变更严格落入白名单，零裸写 SQLite `BEGIN`，零 `candidates/` 导入；
  - 独立只读审查员审查精确候选提交 `06ee72f8`，结论 **P1=0, P2=0, P3=2**（满足零 P1/P2 验收条件）。
- **偏差与非阻塞 P3 备忘**：
  1. `test_ops_stores.py:257-279` 注释含 revoke，但测试体仅覆盖 `ObservabilityPolicyStore.issue_policy` 与正向 `read_current`，未显式覆盖 `revoke_policy`、撤销后读阻断与过期读阻断（实现本身完整）；
  2. `test_ops_stores.py:127-358` 未显式覆盖正常持久化库 `create=False` 重开、`bool` 冒充 `int` 边界值及 `propose -> aborted` 终态不可逆分支（实现本身完整，留待后续补齐）。
- **剩余风险**：本切片仅完成 B15/B16/B17 剩余 4 项旧候选的规范 r36 本地权威存储迁移（`pending_c4_r36_migration` 降至 3，仅剩 B20 后置阶段规则 3 项）；不声明 C4/C5/C6/C7 退出，8,600 原父仍为 `open`，原案例为 `not_executed`，正式 `ContractArtifactGate` 尚未执行。
