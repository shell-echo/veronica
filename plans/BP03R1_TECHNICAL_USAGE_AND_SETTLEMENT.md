# BP03R1 Technical usage、Budget 与 settlement boundary

## 状态

`accepted`。accepted r18 已替代历史 r17 placeholder；r19 八成员/三 ADR proposal 的首次 independent
readiness review 为 `0 blocker / 1 major / 0 minor`，late-original 修正后的 exact candidate 已达到
`0/0/0`。repository owner 随后授权 exact r19 eight-path writer、必要本地 candidate commits 与未参与
修改者 B1 review。r19 B1、corrected readiness、D0 与 D3 exact candidates 均通过 required review；D1
trusted tuple、D2 sole noncanonical AcceptanceRecord、strict accepted-consumption 与 D4 closeout 已闭合。
r19 是 current selected accepted input；BP03R2 writer 与后继 maturity 均未授权。

## 目标

建立 vendor-neutral Accounting Authority boundary：区分技术操作、来源 observation、权威 TechnicalUsage、
Budget authorization/ledger、adjustment，以及 settlement scope 的 closure/reopen/finalization/no-usage。
BP03R1 只决定语义、事实所有权和 fail-closed 并发边界；BP04 只消费 accepted decisions，负责可靠落账、
dispatch/late-observation reconciliation 与 capacity，不得反向定义 accounting meaning。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 Blueprint 子目录 `AGENTS.md`。
- 本切片 readiness、proposal 与 B1 dispatch 当时锁定的 execution input 是
  `veronica-blueprint-kernel-v1-revision-0018`，Blueprint Digest 为
  `sha256:b22a48c87e059fb806c810b6e8321c4a765d5b7a8853824cd4cd684c203e13e2`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `21acf6fe-1be4-4617-8143-225f46858436`，record Digest
  是 `sha256:fe3937731323105bed417738fc9c446df2ed49f9ddfcd96ae6f26cedb319653f`。writer dispatch 前必须重新
  且已在 writer dispatch 前通过 filesystem-only strict accepted-consumption。D4 后 current selected accepted
  input 已切换为下述 Lifecycle result 的 r19 tuple；r18 仅保留为 historical execution input。r16/r17 或
  其他历史 package 都不是 r19 input。
- r18 BP00/BP01 固定 business/platform authority separation、Accounting Authority seam、技术用量不可
  伪造为零、authoritative/audit/recording/telemetry separation，以及执行只消费 same-lineage current
  Accounting Authority reference。
- r18 BP03 固定 business entitlement、WorkOrder admission、operation authorization、Approval 与 Credential；
  BP03R1 不得把 Budget 或 TechnicalUsage 反向变成 commercial grant、operation authorization 或 Credential。
- [BP04 计划](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)只作为 downstream reliability consumer：
  它消费 BP03R1 accepted decisions并负责 entry/watermark application、事务、重试、late observation 与
  reconciliation；它不是 BP03R1 authority input，也不得重开 adjustment 或 settlement semantics。

## Readiness reconciliation

| Requirement | Accepted foundation and exact gap | Unique semantic writer | Directed consumers | Proposed disposition |
|---|---|---|---|---|
| U1 technical operation 与 usage recognition | r18 分离 execution、observation、telemetry 与 Accounting Authority，但未固定 source identity、dimension/unit、recognition decision、original usage 或 duplicate/conflict 语义 | BP03R1 Usage Accounting Authority | BP01 execution reference；BP04 entry application；BP05 evaluation | r19 `ADR-BP03R1-001-R1` |
| U2 usage correction/reversal | r18 要求 append-only correction/reversal 和 acyclic causality，但未定义 same-scope/unit、over-reversal、expected-current 与 adjustment decision | BP03R1 Usage Accounting Authority | BP04 reliable A-path；settlement closure | r19 `ADR-BP03R1-001-R1` |
| B1 Budget authorization 与 ledger adjustment | r18 区分 Budget、capacity、commercial grant 和 operation authorization，但缺少 exact account/scope、reserve/consume/release、double-spend、adjustment decision 与 current watermark | BP03R1 Budget Accounting Authority | BP01 dispatch predicate；BP04 ledger executor/capacity consumer | r19 `ADR-BP03R1-002-R1` |
| S1 settlement scope closure/reopen/finalization | r18 要求 late observation、possibly-dispatched 与 false-zero fail closed，但缺少 closure cut、waiting window、reopen、finalization 和 no-usage decision | BP03R1 Settlement Accounting Authority | BusinessApplication evidence adapter；BP04 reconciliation；BP05 evaluation | r19 `ADR-BP03R1-003-R1` |

三个逻辑 authority 可以由一个实现组件承载，但事实、decision identity、idempotency namespace、current
watermark 和 transaction reason 必须可区分。TechnicalUsage 与 Budget entries 不能互相替代；platform
settlement evidence 也不能成为 BusinessApplication 的价格、订单、账单、付款或商业结算 authority。

## Exact r19 proposal

- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0019`。
- Physical representation：`standalone_snapshot`；消费 r18 已接受的 c14n-v2 successor protocol，但 r18
  不是 base、dependency、canonical source、Digest/record/tuple/verifier input。
- Proposed Decision Revisions：
  - `ADR-BP03R1-001-R1`：technical operation、usage recognition、correction/reversal 与 source conflict。
  - `ADR-BP03R1-002-R1`：Budget authorization、reservation/consume/release 与 adjustment boundary。
  - `ADR-BP03R1-003-R1`：settlement scope closure、late usage、reopen、finalization 与 no-usage boundary。
- Proposed canonical member order 与未来 B1 allowlist 恰为：
  1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/00_ARCHITECTURE_BASELINE.md`
  2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
  3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
  4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
  5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
  6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
  7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/DECISIONS.md`
  8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/README.md`

`00`-`04` 只允许 r19 package self-identity 和 `00` 的 eight-member self-description 更新；其余 meaning
必须与 r18 对应 member 一致。`05` 只承载 U1/U2/B1/S1；`DECISIONS.md` locally 保留 r18 二十六项
effective ADR payload，依次追加三项 BP03R1 ADR，replacement set 为空；`README.md` 只声明 r19-local
metadata、八成员和二十九项 effective ADR。B1 不创建 AcceptanceRecord、tracked verifier、fixture、tuple
或第九个 canonical member。

## Exact semantic acceptance boundary

`ADR-BP03R1-001-R1` 必须固定：

- `PlatformTechnicalOperation`、`TechnicalUsageSourceObservation`、`TechnicalUsageRecognitionDecision`、
  `TechnicalUsageAdjustmentDecision`、`TechnicalUsageEntry` 与 current application watermark 是不同事实。
  Provider callback、invoice、telemetry、RuntimeRecording、Audit 或模型 token report 只能作为受保护来源，
  不能直接写 authoritative usage。
- recognition/adjustment decision 绑定 exact operation/source、BusinessApplication lineage、WorkOrder/AgentRun、
  Capability/Provider/Binding、dimension、unit、quantity、time/source cut、reason、idempotency、authorization、
  expected-current/absence 和 causal predecessor。allowed/denied/unresolved 必须分离；denied/unresolved 不授权 Entry。
- original、correction 与 reversal 使用 strict backward acyclic linkage；cross-scope/dimension/unit、cycle、
  over-reversal、same idempotency/different payload、duplicate/conflicting observation、missing source 或 unknown
  operation commitment fail closed。模型 token 只是可选 dimension，不能成为 TechnicalUsage 数据模型。

`ADR-BP03R1-002-R1` 必须固定：

- Commercial entitlement/balance、Budget policy/account、Budget authorization、Budget ledger、capacity reservation
  与 operation authorization 是不同 authority facts。任何一项通过都不暗示另一项通过。
- `BudgetAuthorizationDecision` 和 `BudgetLedgerAdjustmentDecision` 绑定 exact lineage、account/policy revision、
  actor、WorkOrder/AgentRun、operation、scope、dimension/unit、limit/amount、validity、idempotency、current
  authorization 与 expected-current。Budget grant/reservation/consume/release successor 只能收缩，不能双花。
- 最后额度并发、stale/revoked policy、unknown dispatch/commitment、release/consume conflict、over-release、
  cross-account/scope/unit adjustment 和 conflicting idempotency fail closed。BP04 capacity admission不能创建、
  扩大、恢复或修正 Budget；BP04 只能可靠应用 accepted Budget decision。

`ADR-BP03R1-003-R1` 必须固定：

- `SettlementScopeRevision`、closure request/cut、`SettlementClosureDecision`、`SettlementReopenDecision`、
  `UsageFinalizationDecision` 与 `NoUsageAttestationDecision` 是不同 immutable facts；platform settlement
  evidence 不决定商业价格、账单、付款或退款。
- closure/finalization 绑定 exact scope、usage/budget watermarks、operation/dispatch closure cut、waiting window、
  late-observation policy、reason、idempotency 和 expected-current。pending/unknown/possibly-dispatched、缺失
  source、unapplied accepted decision 或 reconciliation gap 必须阻止 finalization 和 no-usage。
- late usage 不得修改已发行 Entry 或伪装成准时 observation；必须显式保持 unresolved，或由 current policy
  产生 reopen decision 后，按 causal history 追加 applicable original、correction 或 reversal，再形成新
  closure/finalization successor。此前从未形成 TechnicalUsageEntry 的合法 late observation 必须走
  late-original recognition/Entry 路径，不能伪造不存在的 predecessor 或错误归类为 adjustment。Audit、
  telemetry 或人工覆盖不能把 unknown 变成 zero。

## Scope

- 定义上述 usage、Budget 与 settlement facts 的唯一 semantic writer、identity、lineage、scope、dimension/
  unit、causality、idempotency、expected-current、decision outcome、append-only successor 和 fail-closed 规则。
- 固定 BP03R1 decision 与 BP04 application 的 A/B/C 边界：BP03R1 决定 meaning；BP04 原子写入 accepted
  decision 对应 Entry、idempotency claim 与 current watermark，并负责 retry/reconciliation。BP04 的失败、
  timeout 或 unknown 不能重开 semantic decision或制造 zero usage。
- 保持 commercial settlement、platform technical accounting、Budget 与 capacity 四域分离；只输出明确的
  directed references/evidence，不把任何实现私有账单、Provider usage schema 或 telemetry identity公开为平台事实。

## Non-goals

- 不定义 BP03 authorization/Credential、BP03R2 data、BP03R3 content security 或 BP04 storage/reliability/capacity。
- 不选择 billing framework、数据库、ledger、currency package、telemetry backend、Provider SDK 或 pricing engine。
- 不定义货币换算、税务、发票、支付、退款、商业定价或 BusinessApplication settlement policy。
- 不创建 Contract、Application、Module、TF00、Gate/Evidence、production accounting 或任何 maturity 结论。

## 所有权边界

当前 readiness ProjectControl writable paths 恰为：

- `plans/BP03R1_TECHNICAL_USAGE_AND_SETTLEMENT.md`
- `plans/README.md`
- `STATUS.md`

BP03R1 writer 已关闭。D4 只曾允许本计划、`plans/README.md` 与 `STATUS.md`；closeout 后全部恢复只读。
r18/r19 canonical members 与 AcceptanceRecord、r17、BP03/BP03R2/BP03R3、BP04 计划及其他 `spec/**` 均受保护。
BP03R2 保持 `planned` 且无 writer；其 tracked plan 中 r16 references 是 D4 allowlist 外 historical placeholder，
必须在独立 readiness 中协调到 accepted r19 后才能请求 writer。

## 验证与审查

- `git diff --check`、exact three-path allowlist、本地 Markdown links、UTF-8/LF/final-LF 与 no-Git 自包含。
- 对本切片 execution input r18 complete external tuple 执行 strict accepted-consumption 和 no-Git adversarial self-test；确认 r18/r17
  tree 与 acceptance bindings零漂移。
- 核对 U1/U2/B1/S1 各有唯一 semantic writer，Decision/Entry/watermark、Business/platform settlement、
  Budget/capacity、source/observation/telemetry 分离且无 circular authority。
- adversarial obligations 覆盖 duplicate/conflicting source、same idempotency/different payload、cross-lineage/
  scope/dimension/unit、cycle、over-reversal、last-budget race、release/consume conflict、unknown dispatch、late
  usage、late-original without predecessor、reopen/finalization race、false no-usage，以及 BP04 application/
  reconciliation failure。
- exact ProjectControl candidate 需要未参与修改者 accounting/reliability-oriented `0 blocker / 0 major /
  0 minor` review；该结果不是 Blueprint acceptance、Contract Gate、financial correctness 或 production maturity。

Readiness review result：第一次 exact candidate=`0/1/0`，唯一 Major 是 reopen 路径遗漏无既有 Entry 的
late-original；corrected exact candidate=`0/0/0`。该结果只证明 ProjectControl 可派发输入完整，不是 r19
content review、Blueprint acceptance 或 writer authorization。

## B1 worktree result

- r19 八个 canonical members 已严格落在 proposal allowlist；无 AcceptanceRecord、tracked verifier、fixture、
  tuple、symlink、nonregular member 或第九个 package file。
- Blueprint Digest=`sha256:4a87645f0bfbd7e8d8890ef7d7cfd275f9be54873bce29c8c0d23a0d1c17edc0`。
- 新 ADR Digests：
  - `ADR-BP03R1-001-R1=sha256:3496f7c4cfd3046b33788a8caf11d805df3225f30e600059a51535dc2e5910a8`
  - `ADR-BP03R1-002-R1=sha256:ca2e59445fab9cf01528adeb207966893a3d75a9d79752c27c29e30e2fb83683`
  - `ADR-BP03R1-003-R1=sha256:4340fce3b1d8e6379fd2c11e64d2911dbed9cf19da5b426825751784c76b6f89`
- transient verifier 已验证八成员、二十九项 ordered ADR bindings、empty replacements、candidate integrity
  与 no-Git adversarial fixtures。r19 `00`-`04` 在 package identity 与 `00` member-count normalization 后与
  r18 对应 members一致，二十六项 inherited ADR payload bytes/Digests保持不变。
- 提交者第二遍语义审查补齐具名 `BudgetTransitionDecision`、finalization/no-usage denied/unresolved outcomes，
  并确认 late-original、unknown Budget、false-zero、BP04 application-only 与 commercial separation 均 fail closed。

B1 exact candidate independent review=`0 blocker / 0 major / 0 minor`；八路径、Digest、29 ADR bindings、
r18 immutability、no-record、accounting/reliability/security boundaries 与 no-Git self-contained 均闭合。该
review 只允许进入 D0，不是 owner acceptance、trusted tuple、Contract Gate、financial correctness 或 maturity。

## D0 acceptance envelope

- D0 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`；只记录 B1 review，并冻结 D1 tuple、
  D2 sole noncanonical record、D3 exact review/strict consumption 与 D4 closeout 顺序。
- D1 才能发行 package-external tuple：revision=`veronica-blueprint-kernel-v1-revision-0019`、Blueprint
  Digest=`sha256:4a87645f0bfbd7e8d8890ef7d7cfd275f9be54873bce29c8c0d23a0d1c17edc0`、authority=
  `veronica-repository-owner`，以及届时生成的 record identity/Digest。D0 不预造后两项。
- D2 唯一 writable path 将是
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0019/ACCEPTANCE_RECORD`；record 必须绑定
  exact revision/Digest、完整有序二十九项 ADR 和 D1 tuple，并保持 noncanonical。
- D2 后必须由未参与修改者对 exact immutable commit 做 D3 `0/0/0`、filesystem-only strict
  accepted-consumption 与错误 tuple/record/ADR/canonical-byte fail-closed；D4 后才可把 r19 设为 current
  accepted、r18 降为 historical accepted、关闭 BP03R1。BP03R2 仍保持 `planned` 且无 writer。

## Lifecycle result

- D0 exact candidate independent review=`0/0/0`；D1 package-external trusted tuple 已发行：
  - revision=`veronica-blueprint-kernel-v1-revision-0019`
  - Blueprint Digest=`sha256:4a87645f0bfbd7e8d8890ef7d7cfd275f9be54873bce29c8c0d23a0d1c17edc0`
  - authority=`veronica-repository-owner`
  - record identity=`b53bd028-debc-4049-8fb6-5aed5b88c46d`
  - record Digest=`sha256:bdeed5afd972e7b3f6fff7d27bf460254d13f8e0d3740a3064b7733c68de8ebb`
- D2 只新增唯一 revision-scoped noncanonical `ACCEPTANCE_RECORD`；八个 canonical members 与 B1 bytes
  保持一致。D3 exact D2 candidate independent review=`0/0/0`；filesystem-only strict accepted-consumption
  与错误 authority、record identity/Digest、Blueprint Digest、ADR binding、record/canonical bytes 均 fail closed。
- D4 只更新本计划、`plans/README.md` 与 `STATUS.md`。r19 成为 current selected accepted input；r18 转为
  immutable historical accepted。该 closeout 不启动 BP03R2 writer、Contract、Application、Gate/Evidence、
  financial correctness 或任何 maturity。

## 停止条件

- 执行期间 r18 accepted tuple 漂移、strict accepted-consumption 失败，或 r19 需要依赖 r16/r17/history
  才能自包含；closeout 后 r19 current tuple 漂移则停止任何 downstream readiness。
- TechnicalUsage、Budget、settlement closure 或 adjustment 出现双重 semantic writer；BP04 必须重开 decision
  meaning、Provider/telemetry 必须成为 authority，或 commercial settlement 必须由 Veronica 决定。
- 无法区分 Decision 与 applied Entry/watermark，无法防 cycle/over-reversal/double-spend/false zero，或
  pending/unknown/possibly-dispatched 必须被当作 settled/finalized。
- 输入、Scope、Non-goals、三 ADR proposal、八路径 allowlist、验证或 review 要求实质变化。
- 必须修改 r18/historical package、BP03R2/BP03R3/BP04，或创建 Contract/Gate/Evidence/implementation。

## Rollback

ProjectControl candidate 提交前只撤销当前三路径修改；提交后使用新显式 Commit。若未来 r19 已发行或被
下游消费，必须索引 distinct rollback/successor，不修改或 rebind r18、r19 或任何 historical identity。

## 偏差

- 历史计划等待 BP03/r17；r17 因 review finding 保持 immutable unaccepted，BP03 最终以 accepted r18 闭合。
  本 readiness 将 authority input 协调到 r18，不把 r17 或 Git history变成 r19 input。
- 原计划把 usage、Budget 与 settlement 合并为一个未分层 Accounting Authority；readiness 保留单切片，
  但用三项 ADR 和可区分 logical authority/transaction reason 防止 observation、ledger 与 closure 互相覆盖。
- 第一次 readiness review 发现 reopen 后只列 correction/reversal 会遗漏此前没有 Entry 的 late-original；
  corrected proposal 按 causal history 允许 applicable original/correction/reversal，并禁止伪造 predecessor。

## 剩余风险

- 不同 Provider 的 late usage、计量精度和单位映射可能永久 unresolved；后继 Contract 只能编码 accepted
  normalization/fail-closed 规则，不能以“尽力而为”伪造权威 usage。
- Budget reservation 与 operation dispatch 的跨事务窗口需要 BP04 可靠性设计；BP04 只能收敛 accepted
  semantic decision，不能恢复额度、推断消费或覆盖 unknown。
- 商业系统可能要求 currency/tax/invoice 语义；这些属于 BusinessApplication 或未来独立切片，不能扩大
  BP03R1 platform technical accounting authority。
