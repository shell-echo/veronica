# BP03R2 Data、Conversation、Memory 与 deletion governance

## 状态

`accepted`。BP03R1/r19 已转为 immutable historical accepted predecessor。首次 exact readiness candidate 的 independent security/privacy
review=`0 blocker / 3 major / 0 minor`：r20 issuance inputs 不完整、handling/final authorization 存在循环
歧义、consent/policy-basis authority 未闭合。其 distinct successor review=`0 blocker / 1 major / 1 minor`：
handling 仍可消费裸 classification label，停止条件遗漏两个 authority/仍写九路径。下一 distinct successor
review=`0 blocker / 2 major / 0 minor`：classification evidence sequence 的 unique/canonical/mismatch
fail-closed 不完整，export 仍可包装裸 classifications。最终 distinct successor corrected self-check 已通过，
exact independent review=`0 blocker / 0 major / 0 minor`，readiness input、ownership 与 validation 已完整。
repository owner 曾授权把已物化的 exact r20 九成员加唯一 noncanonical helper 作为 B1 Candidate 冻结审查，
并授权本次三路径 ProjectControl reconciliation、必要本地 commit 与未参与修改者 exact B1 review。r20
Candidate integrity 与 no-Git adversarial self-test 已通过，但 exact B1 review=`0 blocker / 2 major / 0 minor`：
helper 可被 ADR 关键词内部 Unicode format characters 绕过，且 privacy/lifecycle/export 下游事实缺少完整具名
identity 与 closed outcome contract。r20 保持 immutable unaccepted、没有 AcceptanceRecord/trusted tuple，
不得进入 D0 或原位修复。distinct r21 ProjectControl correction 已通过最终 `0/0/0`；exact r21 十路径
writer 已完成。首次 B1 review=`0 blocker / 1 major / 0 minor`，唯一 Major 是 helper 只对 ADR payload
执行 governance shadow，README 与普通 canonical member 仍可隐藏 lifecycle field；successor helper 已把
同一 fail-closed 检查覆盖全部 canonical members，并补齐重算 Digest 的 adversarial fixtures。最终 exact
B1 review=`0 blocker / 0 major / 0 minor`。repository owner 随后授权并已完成 r21 D0-D4 lifecycle、必要本地 commits、
D1 package-external trusted tuple、D2 唯一 revision-scoped AcceptanceRecord、D0/D3 未参与修改者 exact
`0/0/0` reviews 与 D4 closeout。首次 D0 review=`0 blocker / 1 major / 0 minor`：envelope 未唯一冻结 D1
tuple fields、D2 record contract、D3 strict-consumption matrix 与 D4 三路径状态转换；successor D0
review=`0/0/0`。D1 trusted tuple、D2 sole noncanonical AcceptanceRecord、D3 exact `0/0/0` review 与 filesystem-only
strict accepted-consumption 均已闭合。D4 现已完成，r21 是 current selected accepted Blueprint input。

## 目标

在不反向定义 BP01 execution/context 或 BP02 content lifecycle 的前提下，为 authoritative state、Audit、
RuntimeRecording、Workspace、Conversation/History、Memory、Artifact、Object、Cache、index、queue、backup、
derived projection 与 telemetry 建立 vendor-neutral data governance boundary：区分 classification、handling、
privacy access、consent/policy basis、retention/hold/deletion、redaction 与 export/no-export 的 semantic decision，
并把可靠物理执行和恢复后收敛留给 BP04。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 Blueprint 子目录 `AGENTS.md`。
- 当前唯一 selected accepted Blueprint input 是
  `veronica-blueprint-kernel-v1-revision-0021`，Blueprint Digest 为
  `sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `bb15f661-2f85-4368-a63f-e914d9b32215`，record Digest
  是 `sha256:31697641d2f203a46b52a7b552f6be92d15020e452f92c094d6e2574be51873f`。任何 dispatch 前必须重新
  通过 filesystem-only strict accepted-consumption；r19 是 r21 的 historical execution input，r16、r18、r20
  或其他历史 package 都不是 r21 input。
- r19-local BP00/BP01 语义固定 information-layer separation、唯一 writer、product-scoped lineage、
  Conversation/Memory execution/source-cut、Workspace fork/merge 与 derived-content provenance；BP03R2 只能
  提供 directed data/privacy predicates，不能成为 Execution、Context、Workspace 或 final operation
  authorization writer。
- r19-local BP02 语义固定 Artifact/ArtifactRevision、eligibility、TransformationOperation 与
  SkillPackageRevision content lineage；BP03R2 不创建、合并、完成或交付这些事实，只提供 current data
  handling/retention/export predicates。
- r19-local BP03/BP03R1 语义固定 operation authorization、Credential 与 TechnicalUsage/Budget/settlement；
  BP03R2 不能从 data visibility、consent、retention 或 export decision 推导这些事实，也不能让它们绕过
  data policy。
- [BP03R3 计划](BP03R3_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md)与
  [BP04 计划](BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)仅作为 downstream consumers。前者拥有
  content threat/Skill safety/ArtifactScanDecision，后者拥有 storage topology、可靠执行、retry、restore、
  reconciliation 与 operability；两者都不是 BP03R2 authority input。

## Readiness reconciliation

| Requirement | r19-local accepted foundation and exact gap | Unique semantic writer | Directed consumers | Proposed disposition |
|---|---|---|---|---|
| DC1 classification | r19 分离 authoritative/audit/recording/telemetry，要求 unknown fail closed，但未定义 governed-open class identity、classification subject/evidence 或 current decision | BP03R2 Data Classification Authority | BP03R2 Handling/Privacy/Lifecycle/Export；BP03R3 content safety | r20 `ADR-BP03R2-001-R1` |
| DH1 purpose/action-specific handling | r19 要求 data predicate fail closed，但未定义 handling identity、exact representation、predicate ordering 或它与 final authorization 的无环 directed chain | BP03R2 Data Handling Authority | BP03 final Authorization Authority；BP01/BP02/BP04 enforcement | r20 `ADR-BP03R2-001-R1` |
| PB1 consent source 与 verified projection | r19 分离 BusinessApplication original facts 与 Veronica verified projection，但未定义 consent subject/purpose/scope、current status、supersession/withdrawal 或 conflict | BusinessApplication 写 original consent source；BP03R2 Consent Projection Authority 只写 verified snapshot | BP03R2 Privacy Access Authority | r20 `ADR-BP03R2-002-R1` |
| PP1 privacy policy 与 basis decision | r19 未定义 privacy policy revision、basis identity/outcome 或非 consent basis 的 exact authority binding | BP03R2 Privacy Access Authority | Conversation/Memory privacy predicates | r20 `ADR-BP03R2-002-R1` |
| CV1 Conversation privacy access 与 share/revoke | r19 区分 creator/owner/participant/visibility 和 read/append/branch/share/revoke，且 same-Tenant 不自动授权，但缺少 current privacy-policy predicate、share scope、revocation successor 与 race rule | BP03R2 Privacy Access Authority | BP03R2 Data Handling Authority | r20 `ADR-BP03R2-002-R1` |
| MM1 Memory basis、retrieval 与 cross-session reuse | r19 固定 Memory fact authority/scope/provenance/source-cut interface，尚缺 accepted policy basis、consent status、store/retrieve/merge/export decision、cross-scope isolation 与 withdrawal behavior | BP03R2 Privacy Access Authority | BP03R2 Data Handling Authority | r20 `ADR-BP03R2-002-R1` |
| RD1 retention、hold 与 deletion | r19 要求 authoritative decision/tombstone、retained causal integrity 和 projection invalidation，但未固定 policy/cut、request/decision/execution/completion 分离、copy coverage、partial/unknown、backup restore re-deletion 或 cryptographic-erasure boundary | BP03R2 Data Lifecycle Authority | BP03R2 Data Handling Authority；BP01/BP02/BP04 enforcement only after final authorization；Audit | r20 `ADR-BP03R2-003-R1` |
| EX1 redaction 与 export/no-export | r19 只固定 telemetry 非权威、secret exclusion 和 BusinessApplication directed evidence，尚缺 source/destination/purpose binding、field/representation coverage、redaction validity、no-export precedence 与 exporter fail-closed rule | BP03R2 Export Governance Authority | BP03R2 Data Handling Authority；BP02/BP04 enforcement only after final authorization；BusinessApplication evidence Adapter | r20 `ADR-BP03R2-004-R1` |

六个 Veronica logical authorities（Data Classification、Data Handling、Consent Projection、Privacy Access、
Data Lifecycle、Export Governance）可以由一个实现组件承载，但 identity、idempotency namespace、
policy/current watermark、decision reason 和 transaction boundary 必须可区分。BusinessApplication 继续是
original consent source writer，Veronica 只验证 projection 和发行自己的 decisions。`DataClassRef` 是
governed-open identity；unknown class、
classifier drift 或 unmapped combination 必须 `unresolved`/deny。`full`、`redacted`、`digest-only`、
`metadata-only`、`forbidden` 混合了输出形态和 authorization disposition，不作为一个永久封闭 classification
枚举。未来 Contract 可以编码某一 accepted revision 的 closed decision outcomes，但不能把未知扩展当作允许。

## Exact r20 proposal

- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0020`。
- Selected existing metadata protocol：`veronica-blueprint-standalone-successor-metadata-v1`；不提出新 protocol。
- Selected existing canonicalization protocol：`veronica-blueprint-standalone-successor-c14n-v2`；
  `digest_algorithm=sha-256`，`physical_representation=standalone_snapshot`。
- Canonical package path：
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020`。
- Noncanonical helper path：
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/verify_revision.py`。该 helper 只编码并
  执行 selected accepted protocol，不能选择 identity/protocol/member/path/lifecycle authority，不进入
  canonical member set、Blueprint Digest 或 acceptance authority。
- r19 提供已接受的 standalone successor protocol 与完整
  architecture meaning，但不是 r20 的 base、dependency、canonical source、Digest/record/tuple/verifier input。
- Proposed Decision Revisions：
  - `ADR-BP03R2-001-R1`：governed-open data class identity、classification evidence、purpose/action-specific
    handling predicate 与 final authorization 的无环 directed chain。
  - `ADR-BP03R2-002-R1`：consent source/projection、privacy policy/basis decision、Conversation privacy
    access/share/revoke 与 Memory retrieval/cross-session isolation。
  - `ADR-BP03R2-003-R1`：retention/hold/deletion decision chain、copy coverage、partial/unknown 与 restore
    re-deletion。
  - `ADR-BP03R2-004-R1`：redaction/projection plan、export eligibility、destination/purpose binding 与
    no-export fail-closed。
- Proposed canonical member order 恰为：
  1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/00_ARCHITECTURE_BASELINE.md`
  2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
  3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
  4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
  5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
  6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
  7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
  8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/DECISIONS.md`
  9. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/README.md`

上述九个 canonical paths 加上 exact noncanonical helper path 构成完整十路径 B1 writer set；没有 glob、
placeholder 或额外 path。`00`-`05` 只允许 r20 package self-identity 与 `00` 的 nine-member self-description
更新；其他 meaning 必须与 r19 对应 member 一致。`06` 只承载
DC1/DH1/PB1/PP1/CV1/MM1/RD1/EX1；`DECISIONS.md` locally 保留 r19 二十九项 effective
ADR payload，依次追加四项 BP03R2 ADR，replacement set 为空；`README.md` 只声明 r20-local metadata、
九成员和三十三项 effective ADR。`verify_revision.py` 是唯一 B1 noncanonical helper；B1 不创建
AcceptanceRecord、tracked fixture/tuple、第二个 helper 或第十个 canonical member。

## Exact semantic acceptance boundary

`ADR-BP03R2-001-R1` 必须固定：

- Data Classification Authority 只发行 immutable `DataClassificationDecision`。该 decision 绑定 exact
  logical data/content identity 或 immutable source cut、lineage、owner、provenance、representation、current
  classifier policy/revision 与 class-registry revision、完整 canonical evidence issuer/authority/identity/
  revision/Digest sequence（每项同时绑定 subject/source/representation）、声明的 coverage dimensions、exact
  canonical `DataClassRef` output sequence、reason、idempotency、payload Digest 与 expected-current predecessor，
  首次 issuance 则绑定 expected-absence；outcome 恰为 `classified` 或 `unresolved`。Bound classifier
  policy/revision 必须声明 evidence 与 output 的 deterministic total-order rule；absence/unknown order rule
  fail closed。Evidence sequence 按 exact authority/identity 唯一，output sequence 按 exact `DataClassRef`
  唯一；duplicate authority/identity、tuple 或 ref、noncanonical reorder、issuer/subject/source/representation/
  identity/revision/Digest mismatch 在 decision issuance 和每次 consumption 都 fail closed。
- `classified` output sequence 必须 nonempty，`unresolved` output sequence 必须 empty。只有 evidence/coverage
  完整、所有 output ref 在 bound registry 中 known/applicable 且 decision current 的 `classified` 可被消费；
  missing、stale、partial、conflicting、unknown 或 `unresolved` 不提供 allowed classification input。相同
  bytes/Digest、storage key、Provider/self-reported label 或 location 不合并 scope、visibility、retention 或
  classification。
- Data Handling Authority 另行发行 `DataHandlingDecision`，后者绑定 exact actor、action、purpose、source、
  destination/environment、覆盖每个 bound source/representation 的完整 canonical exact current
  `DataClassificationDecision` identity/revision sequence 及其 bound canonical `DataClassRef` outputs、current
  privacy/lifecycle/export predicates、适用且已接受的 content-safety predicate、requested representation、
  policy、idempotency 与 expected-current；outcome 恰为 allowed/denied/unresolved，只有 exact allowed
  representation 可被消费。该 sequence 按 source/representation 与 decision identity/revision 唯一并遵守
  bound policy total order；duplicate、reordered、missing coverage、decision/output mismatch、裸/cached/
  self-reported/inferred class label 或非 current decision 在 issuance 与 consumption 都 fail closed。
- 每个 classification-dependent privacy/lifecycle/export predicate 必须绑定覆盖其每个 source/representation 的
  同一完整 canonical exact current `DataClassificationDecision` identity/revision sequence 与 outputs；handling
  只消费 sequence/output 完全匹配的 current predicates。任一 predicate 使用不同 revision/order/output、遗漏
  coverage 或只带 class label 时，predicate 与 handling 都 unresolved/deny。
- Directed order 恰为 classification/privacy/lifecycle/export 与适用 content-safety predicates
  -> DataHandlingDecision -> BP03 final `OperationAuthorizationDecision` -> BP01/BP02/BP04 executor。handling
  不消费、发行或替代 final authorization；BP03 authorization 只能消费并收缩 exact current handling predicate。
  Privacy/lifecycle/export predicate 不直接消费 final authorization；Executor 在 action boundary 同时重验
  handling 与 final authorization，任一漂移都 fail closed。
- Unknown/missing/stale/conflicting/partial classifier coverage、purpose drift、scope/lineage mismatch 或
  same-idempotency different-payload fail closed。Classification、visibility、consent、authorization、
  retention、content safety 和 export eligibility 任一通过都不暗示其他项通过。

`ADR-BP03R2-002-R1` 必须固定：

- BusinessApplication 是 original `ConsentSourceRevision`/status successor 的 writer；source 必须绑定 exact
  issuer、subject、ClientApplication/Tenant/Principal lineage、purpose/action、data scope、status、validity、
  supersession/withdrawal predecessor、idempotency 与 payload Digest。相同外部 user label、UI action、clock、
  Audit 或 telemetry 不发行 consent source fact。
- BP03R2 Consent Projection Authority 只发行 immutable `ConsentStatusSnapshot`，绑定 exact source identity/
  revision/Digest、verified issuer、subject/purpose/scope、status、freshness、supersession/withdrawal watermark、
  verification result 与 expected-current。Missing/stale/conflicting/cross-lineage source、两个 current
  successors 或 unverifiable issuer 产生 unresolved projection，不能用 last-write-wins 或缓存恢复 consent。
- BP03R2 Privacy Access Authority 是 Veronica `PrivacyPolicyRevision`、`PrivacyBasisDecision` 和
  Conversation/Memory privacy predicates 的唯一 writer；三类事实保持不同 identity、successor chain 与
  transaction boundary，不能互相发行或替代。Immutable policy revision 绑定 exact Veronica issuer、accepted
  governing profile identity/Digest、ClientApplication/Tenant scope、适用 subject/data classes、purpose/action、
  basis mapping、validity、supersession predecessor、payload Digest、idempotency 与 expected-current。Missing、
  stale、两个 current successors、issuer/profile/scope conflict 或 unknown mapping fail closed。
- Basis decision 绑定 exact basis identity/kind、subject、purpose/action、scope、current policy revision、适用
  source projection、validity、reason、idempotency 与 expected-current，outcome 恰为
  applicable/denied/unresolved。Consent basis 只能消费 current exact ConsentStatusSnapshot；非 consent basis
  必须由 accepted profile 明确 source authority 与 projection，unknown issuer/kind/mapping fail closed。
- BP01 保持 Conversation/Memory execution、source-cut 与 state writer；BP03 Authorization Authority 保持 final
  operation authorization。BP03R2 只发行 current privacy access/use predicate，不因同 Tenant、参与者标签、
  历史 Context copy 或 storage visibility 推导访问权。
- Conversation read/append/branch/share/revoke 与 Memory store/retrieve/merge/cross-session reuse/export 分别绑定
  exact actor、owner/subject、ClientApplication/Tenant/Principal lineage、scope、purpose、source cut、current
  PrivacyPolicyRevision、PrivacyBasisDecision、consent projection when applicable，以及使用 classification 时
  覆盖每个 source/representation 的同一完整 canonical exact current `DataClassificationDecision`
  identity/revision sequence 与 outputs、idempotency 与 expected-current。Raw consent/status 或 class label
  不能直接进入 access/use decision。v1 proposal 对
  cross-ClientApplication/
  cross-Tenant share fail closed；同 Tenant 跨 Principal 也必须有显式 current decision。
- Consent 是可适用 policy input，不是所有处理的唯一依据，也不自动授权 operation。withdrawal/revocation 只
  收缩 future consumption，并触发 retention/deletion evaluation；它不静默改写 historical source cuts、
  已发生的审计事实或其他明确 policy basis。
- Share/revoke、retrieval/withdrawal 与 source-cut creation 的 race 使用 expected-current 决定唯一 successor；
  stale consumer、derived copy、cache、index 或 Context material 不能恢复 revoked visibility。

`ADR-BP03R2-003-R1` 必须固定：

- `RetentionPolicyRevision`、hold/preserve decision、deletion request、semantic deletion decision、BP04 physical
  execution observation 与 deletion completion decision 是不同事实。请求、policy expiry、tombstone、对象
  不可见、单点删除或 key-destroy observation 都不单独证明 complete。
- Decision 绑定 exact subject/data lineage、policy and hold inputs、scope/source cut、copy/projection coverage、
  使用 classification 时覆盖每个 source/representation 的同一完整 canonical exact current
  `DataClassificationDecision` identity/revision sequence 与 outputs、reason、authority、idempotency、
  expected-current 与允许保留的最小因果字段。Authoritative payload、Audit、Recording、Artifact bytes、
  cache/index/queue、backup 与 derived copy 各自按适用 policy 处理，不能用删除一层代表删除全部层。
- 不预设 identity、Decision、Revision 或 Digest 一律永久保留。保留只限维持剩余 authoritative history、
  防止 resurrection 与证明 disposition 所必需且被 exact policy 允许的最小字段；可能泄露或可关联的 Digest、
  metadata、key material 与 payload 同样需要 classification 和 retention decision。
- BP04 证明 exact coverage 后，Data Lifecycle Authority 才可决定 completion。Partial、unknown、unreachable
  store、ambiguous key scope、shared-key crypto erasure、backup 尚可恢复或 restore watermark 未收敛时保持
  unresolved；未来恢复必须在数据重新可见/可消费前重放 current tombstone/deletion disposition。
- 删除不能破坏未删除 fact 的 referential/causal integrity；允许的 tombstone、erased-field marker 或受保护
  proof ref 不得恢复 payload、扩大可见性或成为新的业务/安全 authority。

`ADR-BP03R2-004-R1` 必须固定：

- Projection/redaction plan、BP02 transformation completion、export eligibility decision、BP04 delivery
  attempt/receipt 和 external consumption 是不同事实。物质内容变换继续由 BP02 semantic transformation
  authority 完成；BP03R2 不成为第二 transformation writer。
- Export eligibility 绑定 exact source cut、destination/recipient、purpose、fields/representation、覆盖每个
  source/representation 的完整 canonical exact current `DataClassificationDecision` identity/revision sequence
  及其 bound outputs、current privacy/retention/content predicates、validated output when transformed、policy
  revision、expiry、idempotency 与 expected-current。该 sequence 必须与 downstream DataHandlingDecision 的
  sequence/output 完全匹配；裸/cached/self-reported/inferred class label、duplicate/reordered/mismatched decision
  或遗漏 coverage fail closed。Exporter、telemetry backend、Gateway、Adapter 或 Provider 只执行经
  DataHandlingDecision 与 final OperationAuthorizationDecision 进一步收缩的 exact allowed decision；export
  eligibility 不消费、发行或替代 final authorization。
- Explicit current no-export/denied 优先；missing/stale/unknown mapping、partial redaction、secret/sensitive field
  leakage、destination drift、backend schema expansion、retry under a new payload 或 policy revocation fail closed。
  Sampling、aggregation、hashing、encryption、pseudonymization 或 metadata-only 不能自动证明匿名、redacted 或
  exportable。

## Scope

- 定义 DC1/DH1/PB1/PP1/CV1/MM1/RD1/EX1 的唯一 semantic writers、identity/lineage、policy/current input、decision outcome、
  idempotency、expected-current、append-only successor、directed-consumer 与 fail-closed boundary。
- 固定 BP01 execution/source-cut、BP02 content/transformation、BP03 operation authorization、BP03R2 data/privacy
  predicate 与 BP04 physical execution/reconciliation 的单向关系，禁止 circular authority 或隐式 dual write。
- 覆盖 authoritative state、Audit、Recording、Artifact/Object、Workspace/Conversation/Memory、cache/index/queue、
  backup、derived projection 和 telemetry 的差异化 retention/deletion/export obligations。
- 本切片交付 distinct r21 standalone successor、unchanged `ADR-BP03R2-001-R1` 与三项 R2 ADR；未创建
  Contract、fixture、Gate、Evidence、Application 或实现。

## Non-goals

- 不定义 BP01 Conversation/Memory/Context/Workspace execution state，BP02 Artifact/Skill/transformation lifecycle，
  BP03 final operation authorization/Credential/accounting，BP03R3 threat predicates，或 BP04 storage/reliability。
- 不选择 database、object store、cache、search/vector engine、queue、backup、KMS、DLP、telemetry backend、
  policy engine、IAM framework、privacy product、SDK 或 deployment topology。
- 不在 Blueprint 中判断具体司法辖区、法定依据、保留期限或客户合规结论；未来 profile 必须由 accepted
  policy authority 明确，unknown mapping fail closed。
- 不承诺物理即时删除、不可逆 key destruction、匿名化、监管合规、security/privacy maturity、Contract
  conformance、production readiness 或任何更高层结论。

## 所有权边界

BP03R2 writer 已关闭。D4 writable paths 恰为：

- `plans/BP03R2_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
- `plans/README.md`
- `STATUS.md`

r20 B1 Candidate 的九个 canonical members 与唯一 helper 已冻结为 immutable unaccepted history。r21 的九个
canonical members、唯一 noncanonical `verify_revision.py` 与 AcceptanceRecord 也已冻结并恢复只读；没有 glob
或额外 path。r19/r20/r21 package bytes、BP03R1、BP03R3、BP04 计划及上述三路径以外的所有文件均受保护。
D4 closeout 后上述三路径也恢复只读；未来工作必须先独立索引并满足自己的 readiness。

## 验证与审查

- current r21 D4 closeout：`git diff --check`、exact three-path allowlist、本地 Markdown links、UTF-8/LF/final-LF、
  无新增依赖/外部副作用，以及所有 `spec/**` bytes 不变。
- 对 r21 complete external tuple 执行 filesystem-only strict accepted-consumption 与 no-Git adversarial
  self-test；错误 authority、record identity/Digest、Blueprint Digest、ADR binding 或 canonical bytes 必须
  fail closed。
- 核对 DC1/DH1/PB1/PP1/CV1/MM1/RD1/EX1 各有唯一 semantic writer，并确认
  classification/handling/final-authorization directed order、consent source/projection/policy/basis、visibility、
  request/decision/execution/completion、redaction/transformation/export 与 semantic/physical deletion 分离。
- adversarial obligations 覆盖 cross-ClientApplication/Tenant/Principal、same-Tenant implicit access、share/revoke
  race、source-cut drift、consent withdrawal、policy-basis conflict、retention/hold race、partial deletion、shared-key
  crypto erasure、backup restore、projection resurrection、secret/metadata leakage、no-export bypass、destination
  drift 和 unknown class/profile mapping。
- 对 r21 执行 strict accepted-consumption 与 no-Git adversarial self-test，确认九成员、三十三项 effective ADR、
  empty replacements、canonical bytes、唯一 AcceptanceRecord 与下列 Digests：
  `sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb`；
  `ADR-BP03R2-001-R1=sha256:8fa50b783298885ed306d138d5f26aaf47143fddb668e62e17bb50256c3c321a`；
  `ADR-BP03R2-002-R2=sha256:59152a04f86030962cb462f6e388e4c5de7aaf9ea4aa9746a9a835b6639575eb`；
  `ADR-BP03R2-003-R2=sha256:0f6e007c0b2591db2c8518452682f6fe17a329106c75e83b4461e1c63fac3b6b`；
  `ADR-BP03R2-004-R2=sha256:14e56790d9dc9849d8edccd41807f889622c43ff3e3f6041ef28d20efde776c1`。
- D0 successor 与 D3 exact candidates 的未参与修改者 security/privacy-oriented reviews 均为
  `0 blocker / 0 major / 0 minor`。D4 closeout 只记录已闭合 lifecycle，不是 privacy compliance、Contract Gate
  或 security maturity。

首次 candidate self-check 通过，但 independent review=`0 blocker / 3 major / 0 minor`：proposal 缺少
metadata/canonicalization/package/helper exact inputs，handling 与 final authorization 有循环歧义，consent/
policy basis 无完整发行 authority。该 candidate 保持 immutable Repository history 且不得 amend/rebind；
第二次 exact candidate self-check 已通过：exact three-path allowlist、`git diff --check`、十九个本地 links、
UTF-8/LF/final-LF、`spec/**` 零 diff、无 Git export 的 r19 Blueprint Digest/二十九项 ADR/AcceptanceRecord/
trusted tuple 与错误 authority、record identity/Digest、Blueprint Digest、ADR binding/canonical bytes
fail-closed 均闭合；但 independent review=`0 blocker / 1 major / 1 minor`：classification decision 未绑定完整
evidence/coverage/outcome/current contract，handling 仍可消费裸 classifications，且停止条件遗漏 Data Handling/
Consent Projection 并残留九路径表述。该 candidate 同样保持 immutable 且不得 amend/rebind。当前下一
successor correction self-check 已通过：既有路径/格式/link/encoding/`spec/**`/r19 no-Git strict consumption
checks 均复跑成功，classification evidence/coverage/outcome/current/initial-CAS、handling exact decision
reference consumption 与六 authority/十路径 semantic scan 也通过；但 independent review=`0 blocker /
2 major / 0 minor`：evidence sequence unique/canonical/mismatch fail-closed 不完整，export 仍绑定裸
classifications。该 candidate 同样保持 immutable 且不得 amend/rebind。当前再下一 successor correction 的
self-check 已通过：既有路径/格式/link/encoding/`spec/**`/r19 no-Git strict consumption checks 均复跑成功，
canonical unique evidence/output、duplicate/reordered/issuer-or-Digest mismatch issuance/consumption fail-closed，
以及 privacy/lifecycle/export/handling exact current decision-sequence matching semantic scan 也通过。该 exact
immutable successor candidate independent review=`0 blocker / 0 major / 0 minor`；三路径/parent、
`git show --check`、`spec/**` 零 diff、encoding/links、r19 no-Git strict accepted-consumption 与全部上述 semantic
boundaries 均由未参与修改者复核。BP03R2 因此转为 `ready`；该结果不是 Blueprint acceptance、Contract Gate、
privacy compliance、security maturity 或 r20 writer authorization。

`ready` ProjectControl sync 的提交者自检已通过：实际变更仍恰为三路径，`git diff --check`、十九个本地
links、UTF-8/LF/final-LF、`spec/**` 零 diff、r19 no-Git strict accepted-consumption 与错误 tuple/ADR/bytes
fail-closed 均复跑成功；三文件一致记录完整 review sequence、BP03R2=`ready`、r20 未发行/accepted 且无
Blueprint writer。该 sync 只记录已有 exact verdict 与 Repository state，不改变 reviewed r20 proposal。

随后 exact r20 B1 Candidate 已按 proposal 的完整十路径物化：九个 canonical members、三十三项有序
effective ADR、empty replacements 与唯一 noncanonical helper 均存在，Blueprint Digest 为
`sha256:49ea7bb0317982f5b4b93eb7fe65e93a81c45dc57626335dd9662509e241a29a`。helper 的 successive fail-closed
hardening 只修改 noncanonical verifier，不改变九个 canonical bytes 或 Blueprint Digest；当前 candidate
integrity、33 ADR bindings 与 transient no-Git adversarial self-test 均通过，且没有 AcceptanceRecord。该结果
只允许 exact B1 review，不是 accepted consumption 或 lifecycle authority。最终 exact review=`0 blocker /
2 major / 0 minor`：额外 no-Git fixture 证明 `Sta<U+200B>tus` 与 `Deci<U+200B>sion Revision identity`
在同步重算 ADR/Blueprint Digests 后可绕过 helper；canonical content 还未为 Conversation/Memory privacy、
retention/hold/deletion completion 与 export eligibility 固定完整具名 decision identity、closed outcome、唯一
positive outcome 和 current successor contract。r20 因此永久停止在 immutable unaccepted B1 Candidate。

## r20 B1 结果与 distinct r21 correction

- r20 只能包含九个 canonical members 与一个 exact noncanonical `verify_revision.py` helper；不得创建
  AcceptanceRecord、tracked fixture/tuple、第二 helper、symlink、nonregular member 或 package 外依赖；
  Blueprint/ADR Digests 必须按 selected accepted c14n-v2 从无 `.git` export 复算。
- helper 必须验证 exact selected root/revision/Digest、metadata/canonicalization、canonical package mapping、
  nine-member order、33 ADR bindings、empty replacements、canonical bytes 与 accepted-consumption tuple；它只能
  构造 transient fixtures，错误 protocol/path/tuple/bytes 必须非零 fail closed。
- `00`-`05` 除 r20-local identity/member-count normalization 外与 r19 对应 semantic bytes 一致；r19 二十九项
  effective ADR payload bytes/Digests 按本地声明保持一致，四项新 ADR 在其后有序追加且 replacement 为空。
- r20 现有 positive/negative fixtures 未覆盖治理关键词内部 Unicode format characters，且 canonical
  identity/outcome contract 不完整；上述义务在 r20 不再继续修复。

第一次 distinct r21 ProjectControl proposal review=`0 blocker / 2 major / 0 minor`：active Scope、Validation、
Rollback 与 Remaining risks 仍混用 r20 current wording；helper 的 blanket `Cf`/`Cc` rejection 和移除全部
non-ASCII shadow scan 又会擅自收紧 accepted UTF-8/c14n-v2/R4 grammar。该 exact proposal 保持 immutable
Repository history；当前 correction 统一 r21 current object，并把 helper 约束收缩为只检测隐藏治理字段。

Corrected distinct r21 proposal 保持 metadata/canonicalization protocol、九 canonical member order 与唯一 noncanonical
helper role 不变，只把 revision/package identity 改为 `veronica-blueprint-kernel-v1-revision-0021`。完整 writer
set 恰为该 package 下的 `00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、
`02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、
`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`、
`06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`、`DECISIONS.md`、`README.md` 九个 canonical paths，
以及唯一 noncanonical `verify_revision.py`；没有 glob 或其他 path。

- `00`-`05` 继续只做 r19 semantic bytes 的 r21 identity 与 nine-member self-description normalization；
  `ADR-BP03R2-001-R1` 继续使用已发行 identity 与 exact Digest
  `sha256:8fa50b783298885ed306d138d5f26aaf47143fddb668e62e17bb50256c3c321a`，其 canonical payload 必须在 r21
  locally 自包含且与该 identity/Digest 一致；r20 不是 r21 的 base、dependency、canonical source 或 verifier input。
- `ADR-BP03R2-002-R2` 必须分别固定 `ConversationPrivacyAccessDecision` 与 `MemoryPrivacyUseDecision`；outcome
  恰为 `allowed|denied|unresolved`，只有 current `allowed` 是正向 predicate，denied/unresolved 不授权，且
  identity、payload Digest、idempotency、expected-current/absence 与唯一 successor 规则完整。
- `ADR-BP03R2-003-R2` 必须分别固定 `DataRetentionDecision` outcome=
  `retention-required|retention-not-required|unresolved`、`DataHoldDecision` outcome=
  `held|released|unresolved`、`SemanticDeletionDecision` outcome=
  `deletion-authorized|deletion-denied|unresolved`、`DeletionCompletionDecision` outcome=
  `completed|incomplete|unresolved`。每项 identity、适用 policy/coverage、唯一正向消费语义、expected-current/
  absence 与 successor/currentness 必须明确；request、semantic authorization、physical observation 与 completion
  保持不同事实，`retention-not-required` 或 `released` 单独不授权删除，任一 unknown/partial 不得提升为
  release、deletion-authorized 或 completed。
- `ADR-BP03R2-004-R2` 必须固定 `ExportEligibilityDecision`，outcome 恰为
  `eligible|denied|unresolved`；只有 exact current `eligible` 可作为 handling 的收缩 predicate，denied/
  unresolved、destination/purpose/source-cut/classification/output drift 均不授权。
- r21 `DECISIONS.md` locally 保留 r19 二十九项 payload，追加 unchanged `ADR-BP03R2-001-R1` 与三项 R2；
  effective set 仍为三十三项且 replacement 为空，因为 r20/R1-002..004 从未 accepted。
- r21 helper 不得全局禁止 accepted protocol 允许的 Unicode、TAB 或其他 canonical payload bytes，也不得
  选择新 grammar。它必须按 physical LF line 仅为 lifecycle/identity governance-field detection 构造 shadow：
  从该行移除 Unicode general category `Cf` 与非 LF `Cc`，然后对 original line 和 shadow line 复跑同一 accepted
  exact lifecycle/foreign-identity field grammar；若 shadow 暴露 original 未连续表达的 forbidden field，则
  fail closed，其他非治理 payload 保持原字节语义。self-test 至少覆盖 `U+200B`、`U+FEFF`、`U+200C`、
  `U+200D`、`U+2060` 插入 `Status` 与 `Decision Revision identity` 关键词内部，篡改后即使同步重算 ADR 与
  Blueprint Digests 也必须非零，并包含非治理 Unicode/TAB payload 不因 helper 自选 grammar 被拒绝的 control。

该 r21 correction 的最终 exact ProjectControl review=`0/0/0`。repository owner 随后明确授权九 canonical
paths 加一个 helper 的 exact r21 writer、必要本地 candidate commits 与未参与修改者 B1 review。首次 B1
review=`0/1/0`；successor helper 闭合 README/普通成员 hidden governance field bypass 后，最终 exact B1
review=`0/0/0`。r21 Blueprint Digest 为
`sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb`，九个 canonical bytes 在 helper
successor 中保持不变。repository owner 随后进一步授权 r21 D0-D4 staged lifecycle。

## D0 acceptance envelope

- D0 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`；只记录 B1 review，并冻结下述 D1 tuple、
  D2 sole noncanonical record、D3 exact review/strict consumption 与 D4 closeout 顺序。
- D1 才能在可见任务上下文发行 package-external trusted tuple：revision=
  `veronica-blueprint-kernel-v1-revision-0021`、Blueprint Digest=
  `sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb`、authority=
  `veronica-repository-owner`，以及届时新生成的 record identity/Digest。D0 不预造后两项；D1 只发行完整
  tuple，不写 tracked 文件。
- D2 唯一 writable path 将是
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0021/ACCEPTANCE_RECORD`；record 必须保持
  noncanonical，声明 `decision=accepted`，并精确绑定 D1 tuple 的 authority、record identity/Digest、r21
  revision/Blueprint Digest 与 `DECISIONS.md` 的完整有序三十三项 effective ADR identity/Digest。D2 不得
  修改九个 canonical members、helper 或任何 ProjectControl 文件。
- D2 后必须由未参与修改者对 exact immutable commit 做 D3 `0/0/0`。D3 必须使用 D1 完整 tuple 对无 Git
  filesystem export 执行 r21 strict accepted-consumption，并证明错误 authority、record identity、record
  Digest、Blueprint Digest、ADR binding、record bytes 或 canonical bytes 全部 fail closed；r19/r20 bytes 与
  lifecycle state 也必须无漂移。D3 不修改任何文件。
- D4 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`。只有 D3 `0/0/0` 与上述严格消费全部通过后，
  D4 才能将 BP03R2 设为 `accepted`、r21 设为 current selected accepted input、r19 转为 immutable historical
  accepted predecessor；r20 继续 immutable unaccepted，BP03R3 继续 `planned` 且无 writer。D4 不启动
  Contract、Application、Gate/Evidence 或 maturity。

## Lifecycle result

- corrected D0 exact candidate independent review=`0/0/0`。D1 package-external trusted tuple 已发行：
  - revision=`veronica-blueprint-kernel-v1-revision-0021`
  - Blueprint Digest=`sha256:b92107877586eb761c5d932833b829ab43f13c83114c71529764fb3d6b965dbb`
  - authority=`veronica-repository-owner`
  - record identity=`bb15f661-2f85-4368-a63f-e914d9b32215`
  - record Digest=`sha256:31697641d2f203a46b52a7b552f6be92d15020e452f92c094d6e2574be51873f`
- D2 只新增唯一 revision-scoped noncanonical `ACCEPTANCE_RECORD`；九个 canonical members 与 helper 均与
  B1 bytes 一致。D3 exact D2 candidate independent review=`0/0/0`；current tree 与无 `.git` export 的 strict
  accepted-consumption 均通过，错误 authority、record identity/Digest、Blueprint Digest、ADR binding、record
  bytes 与 canonical bytes 全部 fail closed。
- D4 只更新本计划、`plans/README.md` 与 `STATUS.md`。BP03R2=`accepted`，r21 成为 current selected accepted
  input；r19 转为 immutable historical accepted predecessor，r20 继续 immutable unaccepted。BP03R3 继续
  `planned` 且无 writer。该 closeout 不启动 Contract、Application、Gate/Evidence 或 maturity。

## 停止条件

- r21 tuple 漂移、strict accepted-consumption 失败，r21 需要读取 r19/r16/r18/r20/history 才能自包含，或 historical
  identity 必须被 repair/rebind。
- Data Classification、Data Handling、Consent Projection、Privacy Access、Data Lifecycle 或 Export Governance
  出现双重 semantic writer；BP01、BP02、BP03R3、BP04、exporter/backend 或 storage observation 必须反向定义
  BP03R2 decision meaning。
- DataHandlingDecision 必须消费 final OperationAuthorizationDecision，BP03 authorization 必须在没有 current
  handling predicate 时发行 allowed，或 consent source/projection、privacy policy/basis 缺少唯一 writer/current
  successor/conflict rule。
- Privacy、lifecycle 或 export predicate 必须消费 final OperationAuthorizationDecision，或 BP03 final
  authorization 绕过 DataHandlingDecision 直接从某一上游 predicate 推导 allowed。
- 无法区分 classification 与 authorization、consent 与 policy basis、request 与 completion、semantic deletion
  与 physical execution、redaction 与 export eligibility，或 unknown/partial 必须被当作 allowed/complete。
- 必须永久保留全部 payload/Digest/metadata、删除全部 immutable causal facts、允许 derived projection 恢复
  revoked/deleted visibility，或不能防止 cross-lineage sharing/no-export bypass。
- 输入、Scope、Non-goals、r21 四 ADR proposal、九 canonical paths 加一个 noncanonical helper 的完整十路径 B1
  writer set、验证或 review 要求实质变化。
- 必须修改当前三路径以外的任何文件，创建 Contract/Gate/Evidence/Application/implementation，或产生未收敛
  外部副作用。

## Rollback

ProjectControl candidate 提交前只撤销当前三路径修改；提交后使用新显式 Commit。若未来 r21 已发行或被
下游消费，必须索引 distinct rollback/successor；r19、r20、r21 或任何 historical identity 均不得修改或 rebind。

## 偏差

- 历史计划把 r16 写作 BP01/BP02 lineage input；这与 current r19 standalone snapshot 的无 base/dependency
  约束冲突。readiness 改为只消费 r19-local 完整语义，r16/r18 仅保留历史事实。
- 原计划把 `full`、`redacted`、`digest-only`、`metadata-only`、`forbidden` 同时列为 classification 候选；
  readiness 将 governed-open classification identity 与 closed handling/export outcome 分离，避免未知扩展被
  permissive default 接受。
- 原计划预设 identity/Decision/Revision/Digest 都“必须保留”；readiness 改为 exact policy 允许的最小因果
  字段，因为 Digest 和 metadata 也可能敏感、可关联或支持字典推断。
- 原计划把 consent 写成 Memory 单一前提；readiness 将 consent 作为可能适用的 policy input，避免把撤回
  误解释为自动改写所有历史事实或覆盖其他明确 policy basis。
- 首次 exact review 的三个 Major 由 distinct successor correction 处理：锁定两项 existing protocol、
  package/helper 与完整十路径，拆开 classification/handling/final authorization directed chain，并明确
  BusinessApplication consent source、Consent Projection 与 Privacy Access policy/basis writer。
- 第二次 exact review 的一个 Major/一个 Minor 由当前 distinct successor correction 处理：固定完整
  `DataClassificationDecision` evidence/coverage/outcome/current contract，禁止 handling 消费裸 class label，并
  把停止条件统一为六 authority 与完整十路径 B1 writer set。
- 第三次 exact review 的两个 Major 由当前 distinct successor correction 处理：固定 evidence/output 与
  handling reference 的 canonical unique sequence 及 issuance/consumption mismatch fail-closed，并要求所有
  classification-dependent privacy/lifecycle/export predicates 与 handling 匹配同组 exact current decisions。

## 剩余风险

- 不同司法辖区、区域、客户与数据类别可能要求互不兼容的 profile；Blueprint 只固定 authority 和 fail-closed
  extension boundary，不能凭通用枚举声称合规。
- 完整 copy/projection inventory、共享密钥范围、不可达存储、备份保留和 restore watermark 的可证明性仍需
  Contract 编码与 BP04 reliability design；semantic decision 本身不证明物理删除。
- Redaction、hashing、pseudonymization 与 aggregation 可能仍可重识别或泄露 metadata；后继安全/隐私审查
  必须以 exact source、destination、purpose 和 attacker assumptions 判断，不能把技术名称当作安全结论。
- Conversation share/revoke 与 Memory retrieval 的并发窗口可能留下已授权但尚未消费的 source cut；r21
  必须明确 future-consumption revalidation，BP04 仍需负责可靠 invalidation 与 reconciliation。
