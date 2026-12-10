# CT572 r36 F04 技术用量、冲正、Budget 与 Settlement 独立存储

`accepted`（有限 C3）。承接 [CT570 收口缺口总账](contract_foundation/R36_C2_C3_CLOSEOUT_GAP_LEDGER.md) 阶段 A 第二项空白（G3 账务侧，`member05` 在 `spec/contract/source_inputs/` 当前为 0 文件空白），在 `spec/contract/source_inputs/technical_accounting_r36/` 建立 BP03R1 三个独立逻辑权威（Usage、Budget、Settlement）与 BP04 可靠应用边界的本地 SQLite 存储，覆盖技术操作投影、来源观察登记、用量确认/更正/冲正/晚到原始项、Budget 授权/预留/消耗/释放/调整、Settlement 闭合/重开/终结/无用量证明及全部 15 项必测失败义务。

## 范围与权威

依据 accepted r36 `05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md` 第 1–324 行及 [r34 技术账务处置表](contract_foundation/traceability/r34_technical_accounting_disposition.csv)。

- **Scope**：
  1. 新建 `spec/contract/source_inputs/technical_accounting_r36/`（兼容 CPython 3.9 与 3.13）：
     - `common.py`：共享 `AccountingLineage`（`business_application`/`client_application`/`tenant`/`principal`）、显式版本化 `DimensionUnit`（拒绝仅凭展示标签等价）、受控 SQLite 事务（`PRAGMA read_uncommitted == (0,)`、`synchronous=FULL`、`BEGIN IMMEDIATE`、`journal_mode` 校验、容错 `ROLLBACK`、`sqlite_master` 表集合校验）与受保护 `VerificationFrame` 校验辅助。
     - `usage_store.py`：`UsageLedgerStore`（`BP03R1 Usage Accounting Authority` 独立 SQLite 存储与水位），覆盖：
       - `register_operation`（`PlatformTechnicalOperation`，不证明派发/用量/Budget/终态）；
       - `register_observation`（`TechnicalUsageSourceObservation`，冲突观察并存不覆盖、不自动确认用量）；
       - `apply_recognition`（`TechnicalUsageRecognitionDecision`：`allowed`/`denied`/`unresolved`，仅 `allowed` 生成 expected-absent 原始 `TechnicalUsageEntry` 与水位推进；支持重开后 `late_original` 且不伪造前驱）；
       - `apply_adjustment`（`TechnicalUsageAdjustmentDecision`：`correction`/`reversal`，严格后向无环前驱、同 lineage/scope/dimension/unit、禁止超额冲正、不可篡改历史）；
       - 受保护 `read_current` 与 `recover`。
     - `budget_settlement_store.py`：两个完全分离的独立 SQLite 存储（各自独立 fact identity、幂等命名空间与当前水位）：
       - `BudgetLedgerStore`（`BP03R1 Budget Accounting Authority`）：`record_authorization`（`authorized`/`denied`/`unresolved`，不扩大额度、不授权派发/容量/Credential/商业结算）、`apply_transition`（`reserve`/`consume`/`release`，expected-current CAS 防并发超额预留；未知派发或超时严格阻断 `release`；`denied`/`unresolved` 不推水位）、`apply_adjustment`（append-only 更正/冲正且不超额冲正）及受保护 `read_current`/`recover`；
       - `SettlementStore`（`BP03R1 Settlement Accounting Authority`）：`apply_closure`（在途/未知/缺失来源/未应用决定/冲突观察/未释放预留/对账缺口均阻断 `closed`，等待窗口到期不将未知转零）、`apply_reopen`（不可变后继，不抹除原闭合）、`apply_finalization`（独立于闭合）、`apply_no_usage_attestation`（独立于闭合与终结，仅基于已闭合切面策略证明，拒绝遥测缺失/Provider 零/空查询/超时/等待窗到期/Audit 文本/人工断言）及受保护 `read_current`/`recover`。
     - 所有回执与 outbox 显式保持 `commercial_fact_mutated=False`、`dispatch_authorized=False`、`capacity_modified=False`、`billing_invoiced=False`。
     - `test_technical_accounting.py` 与 `README.md`：覆盖 `05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md` 全部 15 项必测失败义务、三权威分离、并发预留竞争、幂等重放与冲突拒绝、SQLite 故障回滚、表集合篡改拒绝与冷重启受保护恢复。
- **Non-goals**：不定义商业价格/币种/税/发票/支付/退款/商业结算、不替代 BP04 容量管理或 BP03 操作授权、不替代 Artifact 资格消费（单列后继子片）或 F07 资源清理（CT573）、不改变原父 `open` 或原案例 `not_executed` 状态、不声明正式 Gate 或目标环境运行证据。

## 所有权、验证、停止与回滚

- **Execution baseline**：`6be912fd52b8d6d4409bff298595f9a8f6ccf7ef`（分支 `codex/ct330-r36-provider-content-corr2`）。
- **唯一 writer**：主会话。
- **白名单**：
  - `plans/CT572_R36_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
  - `STATUS.md`
  - `plans/README.md`
  - `plans/contract_foundation/C2_C3_COMPLETION_PATH.md`
  - `spec/contract/source_inputs/technical_accounting_r36/README.md`
  - `spec/contract/source_inputs/technical_accounting_r36/common.py`
  - `spec/contract/source_inputs/technical_accounting_r36/usage_store.py`
  - `spec/contract/source_inputs/technical_accounting_r36/budget_settlement_store.py`
  - `spec/contract/source_inputs/technical_accounting_r36/test_technical_accounting.py`
- **验证**：
  - 本机 CPython 3.9.6 与 3.13.16 默认断言模式实跑 `technical_accounting_r36.test_technical_accounting` 及共享底层 `evidence_trust_r36.test_authenticated_inline`。
  - `git diff --check`、白名单核对、新增相对链接检查。
  - 未参与实现的独立只读 reviewer 审查精确候选提交（P1/P2 必须为 0）。
- **停止条件**：权威输入漂移、修改越出白名单、任一 Python 版本回归失败或独立审查存在未关闭 P1/P2 时停止接受。
- **Rollback**：已提交更改使用新的显式回滚提交，不重写共享历史。

## 原义务映射

| 原父 | 规范节 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-03R1-0001–0013 | Revision content & commercial separation | boundary | partial | 技术账务回执与发布意图显式隔离商业事实，不创建/改写商业账务、价格、发票或支付。 |
| O-03R1-0014–0023 | Accounting authority map & co-deployment separation | authority map | partial | Usage/Budget/Settlement 三个逻辑权威使用各自独立的 SQLite 存储、fact identity、幂等空间与当前水位，BP04 仅负责原子应用。 |
| O-03R1-0024+ | Shared identity, Usage, Budget, Settlement & Failure obligations | local C3 fixture | partial | 覆盖操作投影、来源观察、确认/更正/冲正/晚到原始、Budget 预留/消耗/受控释放/调整与 Settlement 闭合/重开/终结/无用量证明及 15 项必测失败义务。 |

原父为 `open`，原案例为 `not_executed`。

## 验证与独立审查记录

- **双版 Python 实跑（2026-12-10）**：
  - CPython 3.9.6：`python3 -B -m unittest -v technical_accounting_r36.test_technical_accounting evidence_trust_r36.test_authenticated_inline` -> `14/14 OK`（5 组 CT572 测试 + 9 项共享内联证据回归）。
  - CPython 3.13.16：`mise exec python@3.13.16 -- python3 -B -m unittest -v technical_accounting_r36.test_technical_accounting evidence_trust_r36.test_authenticated_inline` -> `14/14 OK`。
- **Git 检查**：`git diff --check` 无空白/换行问题；全部修改严格落入白名单；新增相对链接已核验。
- **独立只读审查**：未参与实现的 `CT572 Independent Reviewer` 首轮发现 `P1=0, P2=2, P3=3`（`NoUsageAttestationDecision` 未校验 `closed_usage_watermark is None`、`TechnicalUsageSourceObservation` 遗漏 `DimensionUnit` 类型校验以及 3 项字段收紧与测试盲区）；逐项修复并补测后复审结果 `P1=0, P2=0, P3=0`，满足验收条件。

## 偏差与剩余风险

- **偏差**：无超出范围的偏差；在独立审查建议下进一步收紧了 `BudgetTransitionDecision` 互斥字段与 `Settlement` 水位 `owner_ref` 校验。
- **剩余风险**：
  1. 本切片仅覆盖 BP03R1 F04 技术用量/Budget/Settlement 本地 SQLite fixture，不含 Artifact 资格消费（单列后继子片）、F07 资源清理（CT573）或 BP03 两级 Grant 发行/收缩事务。
  2. 本地 SQLite 与 HMAC 合成证据不替代正式 ContractArtifactGate、目标环境认证/持久化证据或原父关闭；原父仍为 `open`，原案例仍为 `not_executed`。
