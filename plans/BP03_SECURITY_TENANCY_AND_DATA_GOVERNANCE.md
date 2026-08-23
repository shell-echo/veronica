# BP03 Authorization、control 与 Credential boundary

## 状态

`accepted`。readiness candidate 已通过 independent `0/0/0`，owner 已授权必要的本地 candidate
commits 与未参与修改者审查。r17 B1 exact Candidate 的 independent review 为 `0 blocker / 1 major /
0 minor`：其 standalone self-description 错写六成员。r17 已恢复 issued bytes，保持 immutable unaccepted
history；原位修复尝试因 identity rebind 获 `1 blocker / 0 major / 0 minor`，未进入 lifecycle。distinct
r18 successor proposal、B1、D0 与 D3 exact candidates 均已通过 independent `0/0/0`；D1 trusted tuple、
D2 sole noncanonical AcceptanceRecord、strict accepted-consumption 与 D4 closeout 已闭合。r18 是 current
selected accepted input；r16 是 immutable historical accepted predecessor，r17 是 immutable unaccepted history。

## 目标

只建立 BP03 后继安全/数据工作共同依赖的 authorization foundation：BusinessApplication-issued intent/grant
与 Veronica admission 的单向边界、product-scoped lineage、current non-expanding authorization chain、
Approval/control 并发语义，以及 Credential identity/ref/grant contraction。用量、数据治理和内容安全分别
交给 BP03R1-R3，不在本切片内混写。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 Blueprint 子目录 `AGENTS.md`。
- 本切片 readiness、proposal 与 B1 dispatch 当时锁定的 execution input 是
  `veronica-blueprint-kernel-v1-revision-0016`，Blueprint Digest 为
  `sha256:cdae7863f2040eba3edda49c68706a492d5781a88c57a3a9ade3d0a4db36774d`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `cd47f393-4452-4cf5-9fe5-d139db41ec06`，record Digest
  是 `sha256:a18fa5015befce6cd0b47487b270c7457abf2d5bc2bfab12a8330284c2d6dd53`。该 complete external tuple
  且已在 writer dispatch 前通过 no-Git strict accepted-consumption。D4 后 current selected accepted input
  已切换为本计划 Lifecycle result 记录的 r18 tuple；r16 仅保留为 historical execution input。
- r16 的 BP00 product-scoped `BusinessApplication -> ClientApplication -> Tenant -> Principal` lineage、
  `CapabilityScopeRef`、`OperationActorRef`、business/platform authority separation 与 fail-closed invariants。
- r16 的 BP01 WorkOrder/AgentRun transition、Spawn/Handoff/control、Context/Conversation/Memory source-cut
  和 operation-time final authorization consumption boundary。
- r16 的 BP02 Capability scope/checkpoint、Provider binding、Artifact/transformation/Skill content exact
  reference seams；BP03 只能提供 directed predicates，不能反向改写其 lifecycle。
- [BP04 计划](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)只作为 downstream consumer requirement：
  它拥有 reliability、capacity、attempt/reconciliation 和 operability，不是 BP03 authority input。

## Readiness reconciliation

### Source/owner/consumer matrix

| Requirement | Accepted foundation and exact gap | Unique writer | Directed consumers | Disposition |
|---|---|---|---|---|
| A1 intent/grant projection 与 WorkOrder admission | BP00 固定 business/platform authority 和 immutable snapshot 候选，BP01 规定 accepted admission 才能创建 WorkOrder；缺少 issuer、freshness、revocation、expected-current 与 admission decision chain | BP03 Authorization Authority | BP01 execution；BP03R1-R3 | r18 `ADR-BP03-001-R1` |
| A2 product lineage、actor/scope 与 operation authorization contraction | BP00 固定 lineage、scope/actor non-grant，BP01/BP02 要求 current final authorization；缺少 exact authorization subject、decision、revision 和 contraction chain | BP03 Authorization Authority | BP01 side-effect dispatch；BP02 lifecycle decisions；BP04 dispatch | r18 `ADR-BP03-001-R1` |
| A3 Approval 与 reduction-only control | BP01 固定 control command、Grant contraction、A/B/C 与 CAS；缺少 finite-use ApprovalGrant、reservation/consume/release、system safety intervention owner | BP03 Approval/Control Authority | BP01 control/execution；BP04 reconciliation | r18 `ADR-BP03-002-R1` |
| A4 Credential identity/ref/grant | BP00 分离 identity/scope/authorization，BP02 提供 Provider/Binding refs；缺少 secret material、Credential revision、protected ref、short-lived grant 与 revocation boundary | BP03 Credential Authority | BP01 operation；BP02/BP04 Provider path；BP03R3 Skill safety | r18 `ADR-BP03-003-R1` |
| A5 Technical usage、Budget ledger 与 settlement | BP00/BP01 只固定 Accounting Authority seam 与 unresolved usage fail-closed；BP04 需要消费 TechnicalUsageAdjustmentDecision 与 BudgetLedgerAdjustmentDecision，但不能定义其语义 | BP03R1 Accounting Authority | BP04 ledger persistence/reliability；BP05 evaluation | split to BP03R1 |
| A6 data/Conversation/Memory/deletion/export | BP01 固定 source-cut/Conversation/Memory execution semantics，BP00 固定 information-layer separation | BP03R2 Data Governance Authority | BP01/BP03R3/BP04 telemetry | split to BP03R2 |
| A7 untrusted content/multimedia/Skill/Artifact scan | BP01 固定 precedence/provenance，BP02 固定 content/classification/scan directed seams | BP03R3 Content Security Authority | BP01/BP02/BP04 | split to BP03R3 |

这些事实链共享 lineage、immutable decision、expected-current、idempotency 和 unknown fail-closed，但拥有
不同 authority、transaction reason、fixtures 和 downstream consumer。它们必须顺序形成独立 standalone
successors：BP03 -> BP03R1 -> BP03R2 -> BP03R3。任何后继不得成为前序决策的隐式 writer。

### Failed r17 issuance and exact r18 successor proposal

- r17 已以 Blueprint Digest
  `sha256:a5a79d9d91c1477fa1f2243e4d8f96f29c4175135d3e71870449720f36c928a5` 发行 B1 Candidate，因
  `00_ARCHITECTURE_BASELINE.md` 的六/七成员自描述冲突未通过 review。它保持 immutable、unaccepted，
  不得 repair、rebind、accept 或作为 r18 input。
- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0018`。
- Physical representation：`standalone_snapshot`；消费 r16 已接受的 standalone successor metadata 与
  c14n-v2 协议，不修改或重新发行协议。
- Proposed Decision Revisions：
  - `ADR-BP03-001-R1`：intent/grant projection、admission 与 operation authorization contraction。
  - `ADR-BP03-002-R1`：finite-use approval、control 与 reduction-only intervention boundary。
  - `ADR-BP03-003-R1`：Credential revision、protected ref 与 short-lived grant boundary。
- r18 必须 self-contained；r16/r17 都不是 base、dependency、canonical source、Digest/record/tuple/verifier
  input。保留语义由 r18-local bytes 完整表达。
- 冻结的 canonical member order 与当前 B1 writer allowlist 恰为：
  1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/00_ARCHITECTURE_BASELINE.md`
  2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
  3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
  4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
  5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
  6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/DECISIONS.md`
  7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/README.md`

`00`-`03` 只允许必要的 r18 package self-identity 更新，以及 `00` 对七成员 package 的正确自描述；其余
architecture meaning 必须与 r16 对应 member 一致。`04` 只承载 A1-A4；`DECISIONS.md` locally 保留 r16
二十三项 effective ADR payload 并依次追加 001-003，replacement set 为空；`README.md` 只声明 r18-local
metadata、七成员与二十六项 effective ADR。
B1 不创建 AcceptanceRecord、tracked verifier、fixture、tuple 或第八个 canonical member。

### Exact semantic acceptance boundary

`ADR-BP03-001-R1` 必须固定：

- BusinessApplication 仍是 original `ExecutionIntent`、`ExecutionGrant` 及其 issuer-current status 的唯一
  authority；Veronica-owned snapshots 只验证并投影 exact issuer fact/revision/freshness，不得延长、恢复、
  扩大或替代 business authority。issuer missing/mismatch、stale/revoked/unknown status 或 cross-lineage
  projection fail closed。
- `WorkOrderAdmissionDecision` 与 `OperationAuthorizationDecision` 是不同 BP03-owned immutable decisions。
  admission outcome 至少区分 admitted/rejected/unresolved；operation outcome 至少区分 authorized/denied/
  unresolved，并绑定 exact actor、lineage、WorkOrder/AgentRun、operation/target、Capability refs、source cut、
  current upstream revisions、reason、idempotency 与 expected-current/absence。denied/unresolved 不创建执行事实。
- `WorkOrderCapabilityGrant -> AgentRunCapabilityGrant -> OperationAuthorizationDecision` 每步只能收缩；
  historical authorization、model intent、Context content、Provider observation、Audit 或 telemetry 不能授权
  当前 side effect。每次 side-effect dispatch 必须消费 current exact authorized decision。

`ADR-BP03-002-R1` 必须固定：

- Approval request、decision、grant、use reservation、consume/release successor 和 WorkOrder control command
  是不同事实。finite-use grant 的 remaining eligibility 由 immutable grant/use chain 与 expected-current
  决定，不依赖 mutable `used_count`、Audit 修正或入口过滤。
- 同 idempotency/same payload 重试解析为同一结果；different payload、最后一次额度并发、stale/revoked/
  expired grant、unknown operation commitment 与 release/consume 冲突 fail closed。r18 决定 semantic
  success producer 和 consume boundary；BP04 只拥有跨事务可靠投递、重试与 reconciliation。
- `SystemSafetyInterventionDecision` 只能减少、暂停、隔离或撤销当前边界；它不能创建 Approval、扩大 scope/
  Capability/Credential、改变 business grant，或以“安全”为由取得 BP01 execution authority。

`ADR-BP03-003-R1` 必须固定：

- Secret material、Credential identity、immutable `CredentialRevision`、protected `CredentialRef`/`SecretRef`
  与 short-lived `CredentialGrant` 分离；Ref、存在性、历史成功或 Provider binding observation 都不授予使用权。
- CredentialGrant 绑定 exact actor、lineage、WorkOrder/AgentRun、operation、Capability/Provider/Binding、purpose、
  resource/action scope、CredentialRevision、validity/use limit、current authorization 和 revocation watermark；
  每个维度只能从上游收缩。missing/stale/revoked/conflicting/cross-lineage input fail closed。
- 长期 Secret 明文不得进入模型、Module、Skill、Sandbox 持久状态、日志、telemetry、Audit payload 或公开
  Contract surface；Adapter/Gateway 只可在已授权的最小执行边界内解析受保护 Ref，且不因此成为 authority。

### Lifecycle freeze

- readiness ProjectControl exact candidate 已提交并通过未参与修改者 `0/0/0` review；该 review 没有
  转移 writer authority。repository owner 随后激活的 r17 B1 writer 已因 nonzero review 关闭；r17 不再有 writer。
- r18 B1 必须等待下述 dispatch gate。激活后仍需提交者 adversarial review、candidate-integrity/no-Git self-test 与 exact Commit independent
  `0/0/0`。随后 D0-D4、package-external tuple 和唯一 revision-scoped noncanonical AcceptanceRecord
  分阶段执行；任何非零 finding 或漂移均 fail closed。

### Historical r17 B1 result

- r17 七个 canonical members 已严格落在 B1 allowlist；没有 AcceptanceRecord、tracked verifier、fixture、
  tuple、symlink、nonregular member 或第八个 package file。
- Blueprint Digest 已闭合为
  `sha256:a5a79d9d91c1477fa1f2243e4d8f96f29c4175135d3e71870449720f36c928a5`。
- 新 ADR Digests：
  - `ADR-BP03-001-R1=sha256:7a087554d9295efed87e0d87f867d83527993cae249757047bc243a97909d559`
  - `ADR-BP03-002-R1=sha256:d6dd2740adf7ef8b86a8a38abe76a8e9f63d5da6768c52af38fbff6e1772a2eb`
  - `ADR-BP03-003-R1=sha256:df7c74e70acf3a442c338d6bd683e22ddca8207acb822939a3f48fccd8fca675`
- transient verifier 已从 r17-local bytes 验证七成员、二十六项 ordered ADR bindings、empty replacement
  set、Candidate integrity 与 no-Git adversarial fixtures；不声称 acceptance。
- r17 `00`-`03` 除 package self-identity 外与 r16 对应 member 一致；二十三项 inherited ADR payload
  bytes/Digests 保持不变。提交者第二遍语义审查进一步固定：Approval 在成功签发 authorized operation
  decision 时原子消费，后续 dispatch failure/unknown 不恢复；CredentialGrantDecision 与 Grant 分离，
  finite Credential use 采用 immutable reservation/successor，unknown material release fail closed。该内容
  仅证明 r17 semantic payload；r17 的 package self-description finding 仍使其不可接受。

### r18 dispatch gate

- 先提交本 ProjectControl successor proposal，并由未参与修改者确认 r17 immutability、r18 distinct identity、
  七路径 allowlist、语义等价边界和无 lifecycle 越权达到 `0/0/0`。
- review 通过后，owner 既有“自主完成当前模块、必要本地 candidate commits 与独立审查”授权激活 exact r18
  七路径单 writer；任何 proposal 漂移重新停止。B1 仍不得创建 tuple、AcceptanceRecord 或启动 BP03R1。

执行结果：ProjectControl exact candidate independent review=`0/0/0`；r18 writer 已按上述条件激活。
r18 七成员 worktree content 已形成，Blueprint Digest 为
`sha256:b22a48c87e059fb806c810b6e8321c4a765d5b7a8853824cd4cd684c203e13e2`；三项新 ADR Digest 与 r17
semantic payload 相同。candidate integrity、no-Git adversarial self-test、七文件/regular-file/no-record、
r17 tree immutability 与提交者语义复审均通过；该结果尚不是 immutable B1 Candidate 或 acceptance。

B1 exact candidate independent review=`0 blocker / 0 major / 0 minor`；七路径、Digest、ADR bindings、
r17 immutability、no-record、security/owner boundaries 与 no-Git self-contained 验证均闭合。该 review
只允许进入 D0，不是 owner acceptance、trusted tuple、AcceptanceRecord、Contract Gate 或 security maturity。

### D0 acceptance envelope

- D0 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`；只记录 B1 review、冻结 D1 tuple fields、
  D2 sole noncanonical record path、D3 review 与 D4 closeout 顺序。
- D1 才能在可见任务上下文发行 package-external tuple：revision=`veronica-blueprint-kernel-v1-revision-0018`、
  Blueprint Digest=`sha256:b22a48c87e059fb806c810b6e8321c4a765d5b7a8853824cd4cd684c203e13e2`、
  authority=`veronica-repository-owner`，以及届时新生成的 record identity/Digest。D0 不预造后两项。
- D2 唯一 writable path 将是
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0018/ACCEPTANCE_RECORD`；record 必须绑定
  exact revision/Digest、完整有序二十六项 ADR 与 D1 tuple，且保持 noncanonical。
- D2 后必须由未参与修改者对 exact immutable commit 做 D3 `0/0/0` 和 strict accepted-consumption；之后
  D4 才能更新三份 ProjectControl，将 r18 选为 current accepted、r16 降为 historical accepted 并关闭 BP03。

### Lifecycle result

- D0 corrected exact candidate independent review=`0/0/0`；随后 D1 package-external trusted tuple 已发行：
  - revision=`veronica-blueprint-kernel-v1-revision-0018`
  - Blueprint Digest=`sha256:b22a48c87e059fb806c810b6e8321c4a765d5b7a8853824cd4cd684c203e13e2`
  - authority=`veronica-repository-owner`
  - record identity=`21acf6fe-1be4-4617-8143-225f46858436`
  - record Digest=`sha256:fe3937731323105bed417738fc9c446df2ed49f9ddfcd96ae6f26cedb319653f`
- D2 只新增唯一 revision-scoped noncanonical `ACCEPTANCE_RECORD`；canonical bytes 与 B1 保持一致。D3 对
  exact D2 candidate 的 independent review=`0/0/0`；filesystem-only strict accepted-consumption 与错误
  authority、record identity/Digest、ADR binding、record bytes、canonical bytes 的 fail-closed fixtures 均通过。
- D4 只更新本计划、`plans/README.md` 与 `STATUS.md`。r18 成为 current selected accepted Blueprint input；
  r16 转为 immutable historical accepted，r17 保持 immutable unaccepted。该 closeout 不启动 BP03R1 writer、
  Contract、Application、Module、Gate/Evidence 或 security maturity。

## Scope

- 定义 `ExecutionIntentSnapshot`、`ExecutionGrantSnapshot`、current grant-status input、
  `WorkOrderAdmissionRequest/Decision` 与 operation authorization decision/revision 的唯一 writer、issuer
  binding、lineage、freshness、revocation、idempotency、expected-current 和 non-expansion。
- 固定 `WorkOrderCapabilityGrant -> AgentRunCapabilityGrant -> OperationAuthorizationDecision ->
  CredentialGrant` 只收缩链；scope、Capability、target、purpose、时间/次数和 source cut 不得扩大。
- 区分 WorkOrder control、Approval request/decision/grant/reservation/consume/release 与
  reduction-only `SystemSafetyInterventionDecision`；finite-use approval 覆盖最后一次额度并发、unknown、
  failure release、revocation/expiry 和 reconciliation，不以 mutable `used_count` 或 AuditRecord 修正。
- 分离 Secret material、Credential identity、immutable CredentialRevision、protected Credential/Secret Ref
  与 short-lived CredentialGrant；finite use 通过 immutable reservation/successor 治理，unknown material
  release fail closed；长期明文不进入模型、Module、Sandbox、日志或成为 Blueprint 事实。

## Non-goals

- 不定义 TechnicalUsage、Budget ledger/adjustment、settlement、closure/reopen/finalization；由 BP03R1 独立治理。
- 不定义数据分类、Conversation/Memory sharing、retention/deletion、telemetry projection；由 BP03R2 治理。
- 不定义 prompt injection、多媒体/opaque content、Skill safety、ArtifactScanDecision 或 transformation
  safety predicates；由 BP03R3 治理。
- 不定义 BP01 execution/context、BP02 lifecycle、BP04 reliability/capacity，不创建 Contract、Application、
  Module、TF00、Gate/Evidence 或实现，不选择 IAM、Policy Engine、KMS 或 Secret Store。

## 所有权边界

readiness 阶段的 ProjectControl writable paths 恰为：

- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP03R1_TECHNICAL_USAGE_AND_SETTLEMENT.md`
- `plans/BP03R2_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
- `plans/BP03R3_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/README.md`
- `STATUS.md`

该 ProjectControl candidate 已冻结并通过 independent `0/0/0`。repository owner 授权后的 pre-B1
writer-state 同步只允许本计划、`plans/README.md` 与 `STATUS.md`；同步提交后它们恢复只读。

BP03 writer 已关闭。D4 只曾允许本计划、`plans/README.md` 与 `STATUS.md`；closeout 后全部恢复只读。
r16/r18 canonical members 与 AcceptanceRecord、r17 package、BP02R2 plan、BP03R1-R3、BP04 与所有历史
package均受保护。BP03R1 仍为 `planned` 且无 writer；新的修改必须先完成其独立 readiness 与授权。
BP03R1 tracked plan 中“等待 r17”的文字是本 D4 allowlist 外的 historical placeholder，不是 current input
声明或 dispatch authorization；BP03R1 readiness 必须先将其完整协调到 accepted r18，再决定是否进入 `ready`。

## 验证与审查

- `git diff --check`、exact changed-path allowlist、本地 Markdown links 与移除 `.git` 后的自包含可读性。
- 对本切片 execution input r16 complete external tuple 执行 strict accepted-consumption 和 no-Git adversarial self-test。
- 核对四切片不存在重复 writer、反向 authority、circular grant 或 BP04 reliability 泄漏；每个 successor
  都有独立 Scope、Non-goals、验证、停止条件、Rollback 与剩余风险。
- r18 正负义务覆盖 cross-BusinessApplication/ClientApplication/Tenant/Principal、issuer mismatch、scope
  widening、stale/revoked grant、last-use approval race、idempotency payload conflict、unknown/release、
  service-principal impersonation、Credential scope/purpose/version drift 和 secret leakage。
- ProjectControl exact candidate 需要未参与修改者的 security-oriented `0 blocker / 0 major / 0 minor`
  review；该结果不是 Blueprint acceptance、Gate/Evidence 或 security maturity。

## 停止条件

- 执行期间 r16 accepted tuple 漂移或 strict accepted-consumption 失败；closeout 后 r18 current tuple 漂移则停止任何 downstream readiness。
- 任一事实链需要修改 BP00 lineage、BP01 execution/context、BP02 lifecycle 或预造 BP04 reliability 才成立。
- BusinessApplication commercial grant、Veronica admission、operation authorization、Approval、Credential 或
  Audit/telemetry 之间出现双重 authority，或 observation 能直接授予权限。
- finite-use Approval 无法防双花、denied/unknown 需要覆盖计数、CredentialGrant 不能保持短时/收缩，或
  长期 Secret 必须暴露给模型/Module/Sandbox。
- 必须修改 r16/r17/r18 或其他 historical package、引入实现选型、创建 Contract/Gate/Evidence 或越出当前 allowlist。

## Rollback

ProjectControl candidate 提交前只撤销当前三条 ProjectControl path 内修改。提交后使用新的显式 Commit；
若 r18 被发行或拆分已被后继消费，先索引独立 rollback/successor，不修改 r16、r17、AcceptanceRecord
或其他历史 package。

## 偏差

- 原 BP03 计划把授权、结算、数据治理和内容安全合并为一个 writer；readiness reconciliation 将其拆成
  四个顺序 successor，以保持单一事实 owner、独立审查与可回滚性。该拆分是 Repository ProjectControl，
  不发行 Blueprint/ADR identity 或 acceptance。
- BP04 只作为 consumer plan 读取；其 Accounting/telemetry/reconciliation 需求不能反向定义 BP03 facts。
- r17 B1 review 暴露七成员 package 的自描述冲突；原位修复违反 issued identity immutability，已恢复原始
  r17 bytes。处理方式改为 distinct r18 successor，不重写 Git history，也不把 failed review 升格为 acceptance。

## 剩余风险

- Authorization、Approval 与 Credential 虽共享 current contraction chain，exact proposal review 仍可能
  证明其中一项需继续拆分；若发生，先更新计划，不扩大 writer。
- finite-use Approval reservation 与 authorized OperationAuthorizationDecision 的原子消费仍需未来 Contract
  精确编码；若无法保持一个 BP03 authority transaction，必须停止并创建新 Blueprint successor，不能把
  semantic producer 委托给 BP04 reconciliation。
- external Provider 可能无法实现细粒度 CredentialGrant；后继只能通过受治理 Adapter/Gateway 收缩或拒绝
  接入，不能放宽 lineage、purpose、expiry 或 secret boundary。
