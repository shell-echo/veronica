# BP03R2 Data、Conversation、Memory 与 deletion governance

## 状态

`in_progress`。BP03R1/r19 已 accepted；当前只形成三路径 readiness reconciliation candidate。Readiness
self-check 已通过，但尚未形成 exact immutable candidate、完成未参与修改者 security/privacy
review，或获得 r20 Blueprint writer、本地 candidate commit/lifecycle 授权。BP03R2 不能在
review=`0 blocker / 0 major / 0 minor` 前转为 `ready`；即使转为 `ready`，r20 Blueprint writer 仍须
owner 另行分阶段 dispatch。

## 目标

在不反向定义 BP01 execution/context 或 BP02 content lifecycle 的前提下，为 authoritative state、Audit、
RuntimeRecording、Workspace、Conversation/History、Memory、Artifact、Object、Cache、index、queue、backup、
derived projection 与 telemetry 建立 vendor-neutral data governance boundary：区分 classification、handling、
privacy access、consent/policy basis、retention/hold/deletion、redaction 与 export/no-export 的 semantic decision，
并把可靠物理执行和恢复后收敛留给 BP04。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 Blueprint 子目录 `AGENTS.md`。
- 当前唯一 selected accepted Blueprint input 是
  `veronica-blueprint-kernel-v1-revision-0019`，Blueprint Digest 为
  `sha256:4a87645f0bfbd7e8d8890ef7d7cfd275f9be54873bce29c8c0d23a0d1c17edc0`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `b53bd028-debc-4049-8fb6-5aed5b88c46d`，record Digest
  是 `sha256:bdeed5afd972e7b3f6fff7d27bf460254d13f8e0d3740a3064b7733c68de8ebb`。任何 dispatch 前必须重新
  通过 filesystem-only strict accepted-consumption；r16、r18 或其他历史 package 都不是 r20 input。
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
| DC1 classification 与 handling | r19 分离 authoritative/audit/recording/telemetry，要求 unknown fail closed，但未定义 governed-open class identity、classification input、purpose/action-specific handling decision 或 exact representation binding | BP03R2 Data Classification Authority | BP01 Context/Workspace；BP02 transformation/Artifact；BP03 authorization；BP03R3 content safety；BP04 storage/export | r20 `ADR-BP03R2-001-R1` |
| CV1 Conversation privacy access 与 share/revoke | r19 区分 creator/owner/participant/visibility 和 read/append/branch/share/revoke，且 same-Tenant 不自动授权，但缺少 current privacy-policy predicate、share scope、revocation successor 与 race rule | BP03R2 Privacy Access Authority | BP03 final operation authorization；BP01 Conversation execution/source-cut | r20 `ADR-BP03R2-002-R1` |
| MM1 Memory basis、retrieval 与 cross-session reuse | r19 固定 Memory fact authority/scope/provenance/source-cut interface，尚缺 accepted policy basis、consent status、store/retrieve/merge/export decision、cross-scope isolation 与 withdrawal behavior | BP03R2 Privacy Access Authority | BP03 authorization；BP01 Context/Memory consumption | r20 `ADR-BP03R2-002-R1` |
| RD1 retention、hold 与 deletion | r19 要求 authoritative decision/tombstone、retained causal integrity 和 projection invalidation，但未固定 policy/cut、request/decision/execution/completion 分离、copy coverage、partial/unknown、backup restore re-deletion 或 cryptographic-erasure boundary | BP03R2 Data Lifecycle Authority | BP01/BP02 owning contexts；BP04 deletion executor/reconciler；Audit | r20 `ADR-BP03R2-003-R1` |
| EX1 redaction 与 export/no-export | r19 只固定 telemetry 非权威、secret exclusion 和 BusinessApplication directed evidence，尚缺 source/destination/purpose binding、field/representation coverage、redaction validity、no-export precedence 与 exporter fail-closed rule | BP03R2 Export Governance Authority | BP02 transformation when required；BP04 exporter/delivery；BusinessApplication evidence Adapter | r20 `ADR-BP03R2-004-R1` |

四个逻辑 authority 可以由一个实现组件承载，但 identity、idempotency namespace、policy/current watermark、
decision reason 和 transaction boundary 必须可区分。`DataClassRef` 是 governed-open identity；unknown class、
classifier drift 或 unmapped combination 必须 `unresolved`/deny。`full`、`redacted`、`digest-only`、
`metadata-only`、`forbidden` 混合了输出形态和 authorization disposition，不作为一个永久封闭 classification
枚举。未来 Contract 可以编码某一 accepted revision 的 closed decision outcomes，但不能把未知扩展当作允许。

## Exact r20 proposal

- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0020`。
- Physical representation：`standalone_snapshot`；r19 提供已接受的 standalone successor protocol 与完整
  architecture meaning，但不是 r20 的 base、dependency、canonical source、Digest/record/tuple/verifier input。
- Proposed Decision Revisions：
  - `ADR-BP03R2-001-R1`：governed-open data class identity、classification evidence 与 action/purpose-specific
    handling decision。
  - `ADR-BP03R2-002-R1`：Conversation privacy access/share/revoke 与 Memory policy-basis/consent/retrieval/
    cross-session isolation。
  - `ADR-BP03R2-003-R1`：retention/hold/deletion decision chain、copy coverage、partial/unknown 与 restore
    re-deletion。
  - `ADR-BP03R2-004-R1`：redaction/projection plan、export eligibility、destination/purpose binding 与
    no-export fail-closed。
- Proposed canonical member order 与未来 B1 allowlist 恰为：
  1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/00_ARCHITECTURE_BASELINE.md`
  2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
  3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
  4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
  5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
  6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
  7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
  8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/DECISIONS.md`
  9. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0020/README.md`

`00`-`05` 只允许 r20 package self-identity 与 `00` 的 nine-member self-description 更新；其他 meaning 必须与
r19 对应 member 一致。`06` 只承载 DC1/CV1/MM1/RD1/EX1；`DECISIONS.md` locally 保留 r19 二十九项 effective
ADR payload，依次追加四项 BP03R2 ADR，replacement set 为空；`README.md` 只声明 r20-local metadata、
九成员和三十三项 effective ADR。B1 不创建 AcceptanceRecord、tracked verifier、fixture、tuple 或第十个
canonical member。

## Exact semantic acceptance boundary

`ADR-BP03R2-001-R1` 必须固定：

- Classification subject 绑定 exact logical data/content identity 或 immutable source cut、lineage、owner、
  provenance、representation、policy/classifier revision 与 currentness。相同 bytes/Digest、storage key、
  Provider label 或 location 不合并 scope、visibility、retention 或 classification。
- `DataClassificationDecision` 与 `DataHandlingDecision` 是不同 immutable facts。handling 绑定 exact actor、
  action、purpose、source、destination/environment、classifications、policy、authorization input、requested
  representation、idempotency 与 expected-current；outcome 恰为 allowed/denied/unresolved，只有 exact
  allowed representation 可被消费。
- Unknown/missing/stale/conflicting/partial classifier coverage、purpose drift、scope/lineage mismatch 或
  same-idempotency different-payload fail closed。Classification、visibility、consent、authorization、
  retention、content safety 和 export eligibility 任一通过都不暗示其他项通过。

`ADR-BP03R2-002-R1` 必须固定：

- BP01 保持 Conversation/Memory execution、source-cut 与 state writer；BP03 Authorization Authority 保持 final
  operation authorization。BP03R2 只发行 current privacy access/use predicate，不因同 Tenant、参与者标签、
  历史 Context copy 或 storage visibility 推导访问权。
- Conversation read/append/branch/share/revoke 与 Memory store/retrieve/merge/cross-session reuse/export 分别绑定
  exact actor、owner/subject、ClientApplication/Tenant/Principal lineage、scope、purpose、source cut、policy basis、
  consent/status input、idempotency 与 expected-current。v1 proposal 对 cross-ClientApplication/cross-Tenant share
  fail closed；同 Tenant 跨 Principal 也必须有显式 current decision。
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
  reason、authority、idempotency、expected-current 与允许保留的最小因果字段。Authoritative payload、Audit、
  Recording、Artifact bytes、cache/index/queue、backup 与 derived copy 各自按适用 policy 处理，不能用删除
  一层代表删除全部层。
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
- Export eligibility 绑定 exact source cut、destination/recipient、purpose、fields/representation、classifications、
  current privacy/authorization/retention/content predicates、validated output when transformed、policy revision、
  expiry、idempotency 与 expected-current。Exporter、telemetry backend、Gateway、Adapter 或 Provider 只执行
  exact allowed decision。
- Explicit current no-export/denied 优先；missing/stale/unknown mapping、partial redaction、secret/sensitive field
  leakage、destination drift、backend schema expansion、retry under a new payload 或 policy revocation fail closed。
  Sampling、aggregation、hashing、encryption、pseudonymization 或 metadata-only 不能自动证明匿名、redacted 或
  exportable。

## Scope

- 定义 DC1/CV1/MM1/RD1/EX1 的唯一 semantic writers、identity/lineage、policy/current input、decision outcome、
  idempotency、expected-current、append-only successor、directed-consumer 与 fail-closed boundary。
- 固定 BP01 execution/source-cut、BP02 content/transformation、BP03 operation authorization、BP03R2 data/privacy
  predicate 与 BP04 physical execution/reconciliation 的单向关系，禁止 circular authority 或隐式 dual write。
- 覆盖 authoritative state、Audit、Recording、Artifact/Object、Workspace/Conversation/Memory、cache/index/queue、
  backup、derived projection 和 telemetry 的差异化 retention/deletion/export obligations。
- 只提出 r20 standalone successor 与四项 ADR；readiness 本身不创建 Blueprint、Contract、fixture、Gate、
  Evidence、Application 或实现。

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

当前 readiness ProjectControl writable paths 恰为：

- `plans/BP03R2_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
- `plans/README.md`
- `STATUS.md`

`spec/**`、r19 canonical members/AcceptanceRecord、BP03R1、BP03R3、BP04 计划和其他路径均受保护。当前没有
Blueprint writer。只有 exact readiness candidate 经未参与修改者达到 `0/0/0`、owner 另行授权且 input/path
未漂移后，未来 B1 writer 才可写入 Exact r20 proposal 列出的九个路径；B1、review、lifecycle 与 closeout
必须继续分阶段授权。

## 验证与审查

- readiness candidate：`git diff --check`、exact three-path allowlist、本地 Markdown links、UTF-8/LF/final-LF、
  无新增依赖/外部副作用，以及所有 `spec/**` bytes 不变。
- 对 r19 complete external tuple 执行 filesystem-only strict accepted-consumption 与 no-Git adversarial
  self-test；错误 authority、record identity/Digest、Blueprint Digest、ADR binding 或 canonical bytes 必须
  fail closed。
- 核对 DC1/CV1/MM1/RD1/EX1 各有唯一 semantic writer，并确认 classification/handling/visibility/authorization、
  request/decision/execution/completion、redaction/transformation/export 与 semantic/physical deletion 分离。
- adversarial obligations 覆盖 cross-ClientApplication/Tenant/Principal、same-Tenant implicit access、share/revoke
  race、source-cut drift、consent withdrawal、policy-basis conflict、retention/hold race、partial deletion、shared-key
  crypto erasure、backup restore、projection resurrection、secret/metadata leakage、no-export bypass、destination
  drift 和 unknown class/profile mapping。
- exact immutable ProjectControl candidate 需要未参与修改者 security/privacy-oriented `0 blocker / 0 major /
  0 minor` review；该结果只证明 dispatch input 是否完整，不是 Blueprint acceptance、privacy compliance、
  Contract Gate、security maturity 或 writer authorization。

Readiness self-check 已通过：实际变更恰为三路径，`spec/**` bytes 不变；`git diff --check`、本地 Markdown
links、UTF-8/LF/final-LF、r19 filesystem-only strict accepted-consumption 与 transient no-Git adversarial
self-test 均成功。DC1/CV1/MM1/RD1/EX1 writer/non-authority matrix 和负向 maturity boundary 已由提交者复核。
这些结果不是 independent review；在 candidate freeze、owner commit authorization 和 required review 闭合前
保持 `in_progress`。

## 未来 B1 验证义务

- r20 只能包含九个 canonical members，不得创建 AcceptanceRecord、tracked verifier/fixture/tuple、symlink、
  nonregular member 或 package 外依赖；Blueprint/ADR Digests 必须按 accepted c14n-v2 从无 `.git` export 复算。
- `00`-`05` 除 r20-local identity/member-count normalization 外与 r19 对应 semantic bytes 一致；r19 二十九项
  effective ADR payload bytes/Digests 按本地声明保持一致，四项新 ADR 在其后有序追加且 replacement 为空。
- positive/negative fixtures 必须覆盖本计划 verification matrix；B1 exact candidate 需再次由未参与修改者
  security/privacy review=`0/0/0`，随后才可能进入独立 D0-D4 lifecycle。

## 停止条件

- r19 tuple 漂移、strict accepted-consumption 失败，r20 需要读取 r16/r18/history 才能自包含，或 historical
  identity 必须被 repair/rebind。
- Data Classification、Privacy Access、Data Lifecycle 或 Export Governance 出现双重 semantic writer；BP01、
  BP02、BP03R3、BP04、exporter/backend 或 storage observation 必须反向定义 BP03R2 decision meaning。
- 无法区分 classification 与 authorization、consent 与 policy basis、request 与 completion、semantic deletion
  与 physical execution、redaction 与 export eligibility，或 unknown/partial 必须被当作 allowed/complete。
- 必须永久保留全部 payload/Digest/metadata、删除全部 immutable causal facts、允许 derived projection 恢复
  revoked/deleted visibility，或不能防止 cross-lineage sharing/no-export bypass。
- 输入、Scope、Non-goals、四 ADR proposal、九路径 allowlist、验证或 review 要求实质变化。
- 必须修改当前三路径以外的任何文件，创建 Contract/Gate/Evidence/Application/implementation，或产生未收敛
  外部副作用。

## Rollback

ProjectControl candidate 提交前只撤销当前三路径修改；提交后使用新显式 Commit。若未来 r20 已发行或被
下游消费，必须索引 distinct rollback/successor，不修改或 rebind r19、r20 或任何 historical identity。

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

## 剩余风险

- 不同司法辖区、区域、客户与数据类别可能要求互不兼容的 profile；Blueprint 只固定 authority 和 fail-closed
  extension boundary，不能凭通用枚举声称合规。
- 完整 copy/projection inventory、共享密钥范围、不可达存储、备份保留和 restore watermark 的可证明性仍需
  Contract 编码与 BP04 reliability design；semantic decision 本身不证明物理删除。
- Redaction、hashing、pseudonymization 与 aggregation 可能仍可重识别或泄露 metadata；后继安全/隐私审查
  必须以 exact source、destination、purpose 和 attacker assumptions 判断，不能把技术名称当作安全结论。
- Conversation share/revoke 与 Memory retrieval 的并发窗口可能留下已授权但尚未消费的 source cut；r20
  必须明确 future-consumption revalidation，BP04 仍需负责可靠 invalidation 与 reconciliation。
