# Scenario source/current语义的独立提案

## 当前事实与提案边界

当前权威仍是[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)，C2/C3仍in_progress。
[CT283](../CT283_SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)只准备可审查选择：
不是新Blueprint发行/接受、C1改选、source认证或运行许可。

完整当前源核定：[member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md)
第5–21行明确Scenario immutable owner/设计/执行边界，第25–34及90–109行保
upstream/current/applicability/有效证据与运行前置，却没有定义Scenario自己的
current/replacement/revocation事实。member01第124行与BP05-001-R1要求适用
current边界，不分配通用latest head。反例是member11第134–160行明确只给
Environment的owner/current/absence/predecessor；不能移植。

member04第144–177、414–500与member06第69–144的分界也明确：普通Scenario
读取遵守原predicate→Handling→BP03 OAD及现场重验，OAD A/B只处理exact OAD。
EvidenceTrustPolicy的exact Gate artifact class不自动覆盖任意Scenario源。
[CT282内容/phase文字](WITNESS_SCENARIO_CONTENT.md)只是待实现边界，不能倒置
为Blueprint已经定义的Scenario mutable current。服务未部署与具体密码/
传输机制尚未准入仍是独立实现/供应/运行问题，不一概当作Blueprint缺口。

## 三路比较与建议

| 路线 | 可以提供 | 额外含义与代价 | 本提案选择 |
|---|---|---|---|
| exact immutable selection | 多个精确Scenario可并存；验证其原发行/内容与当前原输入/设计限制/合法读取，不发自己的current head | Scenario作者没有独立撤销已发行revision的mutable控制；紧急限制须通过各现有原owner的合法治理，不能假装新version撤销旧版 | 推荐；最贴近当前设计owner边界，但须owner明确选择，当前r34不据此自动补定 |
| 每revision独立可消费性fact | 作者可单独withdraw某exact revision而不替换其它revision | 须新事实、范围/key、状态/首发/恢复/撤销、原子成员、source cut及与consumer竞态/在途规则；不能只加reported_current或复用OAD SQLite | 未选；若必须拥有这项作者控制能力，应改选此路并另作完整决定 |
| family/global latest head | 单一默认选择、replacement current slot | 会排斥可并行合法设计；还须定义版本序/兼容/迁移/CAS与消费语义，不能从revision字符串或目录推导 | 不选；不满足精确输入与无隐式替换边界 |

建议的有限新决定：**Scenario是原owner发行的exact immutable设计事实，没有
自身的mutable current/replacement/revocation/disposition。** 仍有不可变发行的
唯一性/幂等/发布约束；全部原owner当前authority、合法读、适用性、时限和
实际test/operation/resource/data前置逐项成立。不同输入不会被合成“永远current”。
如果业务要求作者直接撤销单个Scenario，本建议明确不满足该额外能力，必须
另选第二路；不能接受本方案后偷偷补一条mutable状态链。

## 英文规范草稿：BP05来源与新use

以下是建议写入member10与ADR-BP05-001-R2的同一完整段，尚未成为权威。
新增的是精确含义选择，不新增Kernel type、public Port、actor或source服务。

<!-- R36-DRAFT:scenario_source -->
```text
### Exact immutable Scenario source and present-use boundaries

BP05 Witness Scenario Authority is the sole issuer of each immutable
WitnessScenarioRevision and its coverage design. Select a Scenario by its full
version identity and content Digest. There is no Scenario-owned mutable current,
replacement, revocation or availability-disposition fact in this profile. Two
exact revisions may remain independently usable at the same time. A greater
revision token, a newer file or publication, a family name, a mutable alias or
a later successful run does not supersede another exact revision. A consumer
must not invent a Scenario latest-head slot or borrow another type's current
store. This choice does not remove any original input's defined current rules.

One owning Scenario authority and exact logical Scenario identity form the
issuance authority key; the revision token and content Digest do not select a
different competing writer. Each full version identity has one permanent claim
to its original immutable content Digest. Registering a new version under that
key does not make it a replacement or invalidate another version. Registration
atomically commits the immutable Scenario fact, version-identity claim, request
idempotency disposition and durable publication obligations. Applicable audit
obligations retain member01's original Audit Append owner and local-versus-
expected-audit rule; the Scenario issuer never writes another owner's audit fact.
The idempotency namespace binds this authority key, issuance action and request
identity independently of the request payload. Exact retries recover only their
historical registration outcome; changed payload or a conflicting version claim
rejects. Recovery preserves all identity claims, request dispositions and pending
publication obligations. An empty store, a new process or a different content
Digest cannot establish a fresh authority or recycle a registered version.

The Scenario authority may constrain its own immutable design with an explicit
validity window. Where the selected Contract profile requires such a window,
its scope and governed time input are bound before execution. New semantic use
of that Scenario, including a new applicable assessment, execution, repetition
or downstream proof consumption relying on it, must satisfy that declared window
as well as every original input's current validity and all applicable policy
rules. Unknown time or a missing required validity input is unresolved; an
expired design cannot produce a new positive consumption. Required Kernel
obligations do not become not-applicable because a chosen design expired.
The Scenario authority cannot extend an issued window in place or override an
evaluator, policy, grant, Environment, data, resource or evidence owner's limits.

Publishing another revision does not restore any revoked permission or invalid
source. Issuer/namespace authenticity, lawful source acquisition and disclosure,
complete native content and required member closure, applicability and every
original current input remain separate verification obligations. Independently
selected trusted inputs and the approved verification mechanism must support
them; a Scenario header, returned response, content Digest, self-signature,
Blueprint AcceptanceRecord or repository review cannot establish that trust.
No Scenario-specific trust root, key method or source wire protocol is issued
by this decision. Contract must encode the applicable source and verification
relations before their use; actual protected services remain Application work.

Reading or processing Scenario bytes, references or source metadata is an
ordinary governed data operation. The exact actor/lineage, source/cut, action,
purpose, representation, destination and environment must satisfy the original
classification/privacy/lifecycle/export/content-safety predicates, the exact
current DataHandlingDecision and BP03 final OperationAuthorizationDecision,
plus the original owner's disclosure constraints. Revalidate at the actual
boundary. A reference or integrity metadata may itself be sensitive. These rules
create no service-actor privilege or public metadata exception. OAD source-read
A/B remains limited to its exact OAD/control objects; legally reading an OAD
does not disclose the Scenario it may authorize reading, and that OAD's own
Handling is not the Scenario's Handling. Missing, denied, conflicting, stale or
unverifiable required input stops the affected read or use. A cyclic unadmitted
source lookup cannot supply its own initial trust or permission.

A lawful historical read or comparison is distinct from new semantic use and
remains subject to its own current data, disclosure and authorization rules.
Past executions keep their exact Scenario/input/time identities and original
outcomes; expiry or later policy/input restriction does not rewrite history.
Existing operations, late observation, stopping, cleanup and recovery continue
to obey their original domain controls and bound Scenario stopping rules, with
no automatic cancellation, restoration or new permission from publication or
expiry alone. Historical bytes, a cached proof or a replayed receipt refresh
neither authority nor eligibility. In-flight work and future consumption must
not be conflated. No content read, registration or applicability result grants
MinimumTestAdmission, operation authorization, resource use, a Witness verdict,
Gate success, Kernel freeze, deployment or production approval.
```

### BP00事实接口对齐草稿

<!-- R36-DRAFT:scenario_matrix -->
```text
| Witness Scenario design | immutable WitnessScenarioRevision and coverage design | BP05 Witness Scenario Authority | under its exact logical Scenario authority key: immutable registration, permanent version-identity/content claim, issuance-idempotency disposition and durable publication/expected-audit obligations; no Scenario current-head slot | Independent exact selection; defined original input/current, design validity, lawful read, applicability and execution boundaries remain separate; another revision is not replacement or permission |
```

<!-- R36-DRAFT:scenario_interface -->
```text
BP05 selects Scenario source meaning in member10 and ADR-BP05-001-R2: exact
immutable design revisions have no Scenario-owned mutable current, replacement,
revocation or availability-disposition fact. The owning Scenario authority
serializes immutable registrations and preserves version claims/idempotency;
it does not acquire another source's facts or grant execution permission.
Governed current slots continue to apply to the original types that define them.
Scenario publication, a different version or a historical read cannot restore
revoked authority or bypass present-use and lawful-data conditions.
```

## 必要架构场景

下列S1–S20与复用CT279的M1–M7/P1–P7/A1–A15均是未来规范要求，合计49项
**not_executed**。内容/打包验证不能记为这些领域行为已经执行。

| Case | Input / event | Required result |
|---|---|---|
| S1 | An authorized Scenario issuer registers one exact version and immutable complete content | One fact/claim/idempotency/publication outcome under its logical Scenario key; no current-head or execution grant. |
| S2 | Two distinct exact versions under one logical Scenario identity satisfy all independently bound use conditions | Both may remain usable; registering either does not make the other noncurrent. |
| S3 | A caller selects a larger revision token, newer path or family/latest alias instead of the expected exact Ref | Reject substitution; no lexical/numeric version order or implicit replacement. |
| S4 | The same full version identity is proposed with different content Digests | Reject the conflicting permanent version claim. |
| S5 | A caller adds the content Digest/revision to routing to bypass the logical Scenario issuance key | Reject the authority-key substitution; no second writer or recycled identity. |
| S6 | Exact registration retry or response loss; same idempotency with changed payload | Recover only the first historical outcome; changed payload rejects and neither case refreshes permission. |
| S7 | Restart, empty/new store or pending publication after a committed version claim | Preserve/recover original claims and obligations; no fresh authority, duplicate registration or erased history. |
| S8 | Exact original revision/content, lawful current read, valid declared window and complete current independent inputs | It may be selected for its bounded semantic use; no Witness/Gate or runtime permission follows. |
| S9 | The selected profile requires a design window and it has expired | Block new positive use; required Kernel obligations remain required rather than waived. |
| S10 | Required time/window/current input cannot be established | Unresolved; no inferred currentness from recency, cache or a clock claim. |
| S11 | Handling, final OAD, original source trust/disclosure or another required policy/input denies or becomes invalid | Stop affected disclosure/use independently despite matching Scenario bytes. |
| S12 | An expired or older exact revision is requested for historical comparison | Only its own lawful current historical-read conditions may allow that data operation; no new semantic use or restored permission. |
| S13 | A Scenario reference, metadata or service actor is offered as a public/internal-read exemption | Reject the exemption; exact ordinary handling/authorization and original disclosure remain required. |
| S14 | OAD A/B successfully returns the OAD authorizing a Scenario read | Only the bounded OAD representation was disclosed; Scenario read still needs its own complete ordinary chain. |
| S15 | A local typed Ref, header, self-signature, Blueprint acceptance tuple or repository review is offered as source authenticity/current permission | No authenticity or permission is established; require independent applicable verification inputs. |
| S16 | Expiry, revocation of another input or late observations occur during or after an execution | Preserve historical outcomes; apply original current domain/stopping/cleanup rules without automatic restore, cancellation or rewritten success. |
| S17 | A new Scenario revision or extended design window is offered to revive an independently revoked policy, grant or source | Reject restoration; the original owner/current constraints still decide. |
| S18 | Consumers claim a Scenario own-current/revocation fact is required or available under this profile | Do not invent one; if that control is actually required, stop and adopt a different accepted Blueprint decision. |
| S19 | Public target declaration is explicitly empty or a chosen Scenario is unavailable/expired | No extension target is fabricated and no Kernel/Witness obligation is waived. |
| S20 | Design registration/read is made to wait for the future execution/result/cleanup success it is meant to govern | Reject the phase cycle; planned identities/design expectations are not preexisting execution facts. |

## 整合r36与原r35问题的关系

原CT279提案及精确r35预览不改。新建议准备另一个**未发行**
`veronica-blueprint-kernel-v1-revision-0036`完整预览，从当前r34直接构造：

| Local r34 target | New effective revision | Draft source |
|---|---|---|
| ADR-BP01-004-R1 | ADR-BP01-004-R2 | CT279 memory，逐字复用已审载荷 |
| ADR-BP02-004-R1 | ADR-BP02-004-R2 | CT279 provider，逐字复用已审载荷 |
| ADR-BP03-002-R1 | ADR-BP03-002-R2 | CT279 approval，逐字复用已审载荷 |
| ADR-BP02R3-001-R1 | ADR-BP02R3-001-R2 | CT279 configuration，逐字复用已审载荷 |
| ADR-BP05-001-R1 | ADR-BP05-001-R2 | 本页scenario_source与S1–S20 |

继承比较声明固定当前r34有效60项；effective仍60、原位五替换，55个原
identity/payload/Digest/相对顺序不变，CT279四新payload与原私有r35逐字同。
新r36不读取r35为authority/base，也不要求先发行r35。旧r35授权若以后获答
只覆盖它的精确包，不自动涵盖本片新Scenario选择；采纳整合r36须新的明确
owner决定。当前C1仍r34，不能以提案合并或私有preview替正式接受。

### README精确新介绍与snapshot说明

<!-- R36-DRAFT:readme_intro -->
```text
# Veronica Owner Allocation and Exact Scenario Source Standalone Candidate

This package defines lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0036`. Every canonical member and the full
ordered effective Decision Revision set are local. No earlier package, Git
object or discovered pointer is a base, authority lookup or verification input.

This profile assigns retained Memory records/cuts to BP01 Context Authority,
Provider original facts and acyclic configuration roles to BP02 Provider
Lifecycle Authority, and approval-use with OAD to one exact BP03 Operation
Authorization allocation key. It also selects exact immutable Scenario source
meaning without a Scenario-owned current/replacement/revocation fact. Original
source trust, lawful reads, current input validity, test/operation/resource/data
boundaries and all maturity conditions remain independent. It performs no real
issuance, service operation, formal acceptance or execution.
```

<!-- R36-DRAFT:snapshot_summary -->
```text
The local inherited comparison declaration contains all 60 effective entries
selected for this successor. The complete local effective set remains 60.
Exactly five explicit replacements bind ADR-BP01-004-R2 to ADR-BP01-004-R1,
ADR-BP02-004-R2 to ADR-BP02-004-R1, ADR-BP03-002-R2 to ADR-BP03-002-R1,
ADR-BP02R3-001-R2 to ADR-BP02R3-001-R1 and ADR-BP05-001-R2 to ADR-BP05-001-R1
in their inherited positions. The other 55 identities, Digests, canonical payloads
and relative order remain unchanged locally. Targets are not effective payloads
and no ADR is appended. Every current input is local; there is no old package or
payload lookup. Replacement follows ADR-BP00-008-R4, not suffix, family, path,
directory or Git inference.
```

## 精确构造与未来writer路径

沿用metadata `veronica-blueprint-standalone-successor-metadata-v1`、Blueprint
`veronica-blueprint-standalone-successor-c14n-v2`、ADR `veronica-adr-c14n-v2`、
接受`veronica-blueprint-acceptance-v1`/`veronica-blueprint-acceptance-c14n-v1`，
`standalone_snapshot`/`sha-256`及literal package resolution/trusted tuple规则不变。

构造recipe以CT279精确recipe为素材，但所有源是本地完整r34与tracked
draft，不把未接受r35当架构输入：

1. 复制r34十五规范成员/helper到独占r36预览，不复制接受记录；当前身份
   在README与member00/01/02/03/04/05/07/08由0034改0036。canonical成员顺序
   和metadata协议保持。README介绍/snapshot说明用本页R36对应draft。
2. 应用CT279 matrix/memory/provider/approval/configuration/configuration_intro及
   其29场景，保持其四个R2完整payload与已审r35相同。原r34其余内容保持。
3. member01在Revision and Gate Governance矩阵行后加scenario_matrix；在
   Witness高层Required high-level inputs标题前加scenario_interface。
4. member10在Obligation applicability and coverage标题前插scenario_source与
   S1–S20。BP05-001原payload只将自身identity改R2，在Alternatives and tradeoffs
   前插相同draft与S1–S20；原payload其余内容保留，适用current-head规则不
   产生Scenario自身head，按新增明确边界解释原输入类型。
5. DECISIONS仅重建本地inherited/effective/replacements声明与五R2完整payload；
   原55payload逐字保留，继承target摘要来自r34本地已核声明。重算五replacement
   及包Digest，README唯一声明与独立预期一致，不留target effective载荷。
6. helper保持原算法，仅REVISION_ID改0036、两处r33展示改r36、INHERITED_IDENTITIES
   固定完整r34的60、REPLACEMENTS固定五对；wrong-target负例仍用非target的
   BP00-007-R2，避免原固定BP03-002-R1变为同值。旧命令/temp标签无权威含义。

未来唯一目录为`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/`。
以下完整16文件仅为后继可能writer白名单，本片**不写该发行目录**：

| Order / role | Filename under the exact directory |
|---|---|
| 00 canonical | 00_ARCHITECTURE_BASELINE.md |
| 01 canonical | 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md |
| 02 canonical | 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md |
| 03 canonical | 03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md |
| 04 canonical | 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md |
| 05 canonical | 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md |
| 06 canonical | 06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md |
| 07 canonical | 07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md |
| 08 canonical | 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md |
| 09 canonical | 09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md |
| 10 canonical | 10_KERNEL_WITNESS_AND_EVALUATION.md |
| 11 canonical | 11_ARCHITECTURE_ACCEPTANCE.md |
| 12 canonical | 12_EXTENSION_AND_KERNEL_FREEZE.md |
| 13 canonical | DECISIONS.md |
| 14 canonical | README.md |
| nonmember helper | verify_revision.py |

## 验证与剩余决定

两个独立16文件私有导出均无Git/旧包/AcceptanceRecord，candidate内容验证
通过，accepted缺记录均拒绝，独立导出helper正负自检通过。独立包framing
复算与声明一致：

- revision：`veronica-blueprint-kernel-v1-revision-0036`。
- Blueprint Digest：`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`。
- 15 canonical members、60 effective ADR、五replacement及55原样载荷；
  四个CT279 R2 payload逐字等于原已审r35私有稿，BP05草稿与20场景按recipe一致。
- 新`ADR-BP05-001-R2` Digest：`sha256:b2e2375cc21ff2d0b0bcdf035e58b5ae62571635db440f7568b5c0eeb0a630a1`。
- 五replacement均独立ADR framing复算一致；14个非DEC成员按精确recipe核对，
  helper仅六参数/展示/负例组变化，算法逐字保持。未重跑CT281/282未变行为。

49架构场景均未执行。Repository提案接受不替owner选择、发行、正式接受或C1改选。规范内容/源原issuer认证、适用native proof/
合法获取/current验证机制仍须C3逐接口完成，不能只写归App，不能把架构
缺口修复当所有来源/运行前置已经通过。原r35问题仍在，本片不伪造回复。

[独立实质双审](CT283_REVIEW.md)各P1/P2/P3=0/0/0、无必要finding；
仅本提案和静态包装关系通过，owner决定与正式生命周期仍保持上述边界。
