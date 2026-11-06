# Memory/Provider/approval-use的具体Blueprint提案

## 提案阶段与待决定内容

本页是[CT279](../CT279_OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)的非权威设计提案，
不是accepted Blueprint。当前含义仍为[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)；
[三组当前缺口](C2_C3_COMPLETION_PATH.md)与旧13行的阻塞不因本页而解除。
后继只有经owner另行决定，才能发行精确r35候选、独立接受并显式改选C1。

建议一次核定三项相互配合的分配：

1. Memory保留record revision和immutable source cut，唯一writer为现有
   Context Authority，逐概念明确六维和key；BP03 privacy仍独立。
2. Provider三原fact及两种互斥配置角色由现有Provider Lifecycle Authority
   写入。先有definition-bound binding basis，再有binding及binding-bound
   configuration，原source/Lineage、BP03和BP04不被吞并。
3. approval-use链归现有BP03 Authorization Authority的Operation Authorization
   logical context，与OAD采用同一精确authority-allocation key；每grant/
   reservation/OAD仍有独立current slot，以一次本地提交消费use并发行OAD。

这些是新增的明确架构选择，不把“原规范本来就这样”作为依据。C1的A01–A08/
B00–B20、actor分支、Kernel分类、零public target与所有更高Gate条件保持。
三项均在已有Platform Governance责任内；不选服务/DB/SDK、公共Port或技术栈。

## 方案比较与取舍

| 问题 | 复用现有authority并精确分配（建议） | 新authority或跨owner方案 | 维持缺口 |
|---|---|---|---|
| Memory | Context Authority管理保留记录、来源与cut，privacy仍为外部输入；复用已有revision/CAS/Outbox | 新Memory Authority会新增与Context的受控输入、current和迁移边界，未见本需求必须新增的独立事实职责 | 只能保六维要求，不能实现正面writer |
| Provider | 三原fact由Provider Lifecycle Authority管理，外部issuer与Lineage只供各自原事实；配置角色分离解除环 | 单独Reference Authority增加初发/生命周期交接；让Lineage或Adapter兼写会混身份/投影/私有对象 | 结构可编码，原producer仍未闭 |
| approval-use | OAD/use链共享一个逻辑序列化key，跨grant幂等和最后use竞争均在同一上下文裁决 | 独立Use Authority加OAD跨owner原子消费不满足现有同事务要求；同context多key需另定跨key原子协议与分区责任 | 不能用Dispatch或计数器代替成功授权事务 |

共同key按一个不可回收的BP03 operation-authorization authority allocation
划分。它有意提供较粗的逻辑序列化边界，代价是未来App必须证明此边界的
吞吐/耐久实现适用；本提案没有性能证明或服务拓扑。后继若需分区，须新
accepted决定保持grant容量、请求幂等、co-commit和迁移连续性，不能在App
私自按grant/WorkOrder拆key。这一代价优于在当前未实现阶段发明多key协议。

通用immutable revision、expected-current/absence、幂等、durable publication
和失败收敛复用r34已有机制；本提案只补领域分配及配置前置顺序。

## English normative drafts

以下草稿是未来完整包的明确新增内容；块外说明不进入canonical payload。
机器字段/codec、真实source service、物理事务和具体验证实现仍由后继
Contract/App在这些规则内完成。相同块在指定member和ADR中使用，不另造含义。

### Memory fact allocation

<!-- R35-DRAFT:memory -->
```text
### Memory fact allocation

The retained governed Memory concepts are Memory record revisions and immutable
Memory source cuts. The existing BP01 Context Authority is their sole writer.
It does not become the writer of the original facts represented in a record or
of any BP03 privacy, consent, classification, handling, retention, deletion,
retrieval-authorization, export or isolation predicate.

| Concept | Fact authority | Scope | Provenance | Execution/Context role | Source-cut use | Cross-session reuse |
|---|---|---|---|---|---|---|
| MemoryRecordRevision | BP01 Context Authority | One non-recycled Memory identity with exact governing lineage, subjects and declared purpose/bounds; no implicit Tenant or cross-product scope | Exact immutable original-source refs/cuts and protected integrity bindings, transformation/merge reason, omissions and uncertainty | Retained governed material, never an instruction, control decision or assertion that an external fact is true/current | Read through an exact authorized immutable cut; a record revision does not assert every source is the latest head | The same historical revision may be selected only after the new consumer proves all applicable current BP03 and original-source predicates |
| MemorySourceCut | BP01 Context Authority | One exact cut identity, selecting explicitly ordered record revisions and their source/provenance within its declared lawful scope | Complete exact selected refs and integrity bindings, selection/representation and any loss/omission; no live pointer or inferred source | Immutable input selection for a bound attempt, Context or lawful reuse request; not execution state or authorization | Consumers bind this exact cut and representation, not a rebuilt index or an unqualified Memory label | Reuse preserves the cut and original lineage; it never carries old read/handling permission into a new session |

A Memory record key is the exact Context Authority allocation and non-recycled
Memory identity. Creation compares authoritative absence; a successor compares
the exact current record revision. Creation fixes its governing lineage and
maximum subject/purpose/scope bounds; successors and merges cannot widen them.
A separately authorized import or broader destination requires a new identity
with exact original provenance, not in-place reparenting. The transaction commits the identity claim
when new, immutable revision, its current slot, request idempotency disposition
and durable publication intent. A merge commits a new target record revision and
its immutable merge disposition under that target key; it references source
cuts and does not overwrite another source or a BP03 fact. Same request/payload
replay returns the recorded result; changed payload or a stale target conflicts.

A cut has its own exact allocation/cut-identity key. Its initial claim, immutable
manifest, idempotency disposition and publication intent commit together. It is
not a mutable current-head alias. Unknown required source identity, integrity,
provenance, scope or lawful-consumption knowledge cannot produce a usable cut.
A current record slot selects a revision; neither that slot nor a historical cut
proves current permission or an external source's current authority.

Store, retrieve, summarize, merge and reuse operate on these retained concepts;
they do not create a second Memory fact writer. Search/vector/cache structures
remain rebuildable private projections with exact source watermarks, not Memory
fact authorities. Other framework-specific Memory names supply no new governed
fact kind or lifecycle. Adding a distinct governed Memory concept requires an
explicit Blueprint decision with all six dimensions, rather than an Adapter
alias. No concept is promoted to Kernel Core by this allocation.

Lineage is immutable across record successors. Cross-product import, when
independently authorized, creates a new destination-owned identity with original
provenance; it never reparents the source. Every new read, selection, merge,
representation or cross-session consumption revalidates applicable current
original-source and BP03 predicates at that boundary. Revoked, deleted, expired,
unavailable or unknown required input blocks that new use; copying or restoring
historical material cannot restore rights. Creating a cut does not authorize
dispatch, grant use, data release or a physical side effect.
```

### Provider original facts and source seam

<!-- R35-DRAFT:provider -->
```text
### Provider original-fact allocation

Provider Lifecycle Authority is the sole Veronica writer of the normalized
definition revision identified by ProviderDefinitionRef, the governed external
service projection revision identified by ExternalProviderServiceRef, and the
immutable binding revision identified by ProviderBindingRef. Each has a distinct
non-recycled logical identity and key within that authority allocation, exact
lineage/scope and immutable revision/Digest. No shared head supersedes unrelated
definitions, projections or bindings.

Creation atomically commits the identity/namespace claim, immutable revision,
its own current slot, idempotency disposition and durable publication intent
under that fact key. A successor compares its own exact current predecessor;
same request/payload replay returns the recorded result, while changed payload,
conflicting identity, stale comparison or widened/cross-lineage input conflicts.
Current binding use or revocation remains a separate explicit lifecycle decision
over exact immutable inputs. Issuing any of these facts grants no activation,
Credential, Lease, dispatch, admission or qualification.

The external service's original issuer owns its original service facts and
current dispositions. Provider Lifecycle Authority owns only the Veronica
projection and its verification/disposition knowledge. A projection binds the
exact independent source issuer, source identity/revision and content/protected
integrity, governing lineage, source verification and applicable currentness
inputs. Unknown authenticity, mapping, disclosure, revocation or currentness
cannot support a positive service projection or new usable binding. A candidate
observation remains unresolved and is not promoted by a matching name or Digest.

Lineage Authority alone owns canonical actor/identity and mapping facts when
required by the source seam. The projection references those independently
established exact facts; it neither creates a Lineage identity nor turns Lineage
into the Provider-definition/projection writer. External identifiers and Adapter
objects stay protected observations. BP03 source trust/read, Credential, data,
isolation and authorization predicates and BP04 physical/dispatch facts remain
independent inputs. Missing roots or inputs never default to inapplicability.

A binding is issued only after its exact definition, external-service projection,
profiles, scope and definition-bound configuration basis revisions are available
and currently applicable. None of those prerequisites may depend on the future
binding, its activation or a later binding-bound configuration. The two
configuration roles in member09 preserve this ordering and every original Ref meaning.
```

### Provider configuration roles

<!-- R35-DRAFT:configuration -->
```text
### Acyclic Provider configuration roles

Provider Lifecycle Authority issues ProviderConfigurationRevision in two disjoint
governed roles. The role is fixed for one non-recycled configuration identity;
changing role requires a distinct identity. Each identity has its own current
slot and uses the common governed-decision rule.

A definition-bound binding basis names one exact Provider definition, external
service projection, supported profiles, scope and immutable non-secret or
protected configuration references needed to interpret a future binding. It
contains no ProviderBindingRef, activation or Provider-instance dependency. It
is inert interpretation material and cannot receive an active runtime
ProviderConfigurationDecision or support activation by itself. Its current head
and applicable BP02 disposition must be established before issuing a binding.

A binding-bound runtime configuration names one already issued exact binding,
its definition and the binding's exact basis revisions, supported profiles,
protected endpoint/transport and Credential references, purpose, non-secret
settings, scope and content Digest. Its scope and interpretation must agree with
that binding and basis. Only this role may receive the existing active/inactive/
denied/unresolved ProviderConfigurationDecision, under all existing installation
or external-integration and BP03 requirements. Configuration active is still
not Provider activation, Dispatchability, final authorization or physical use.

The creation order is definition and external-service projection, inert basis,
binding, runtime configuration, then applicable configuration/activation decisions.
No reference may close a cycle through a future binding/configuration/activation.
Superseded, withdrawn, mismatched or unknown required basis, binding, source or
current predicates blocks new downstream use. Changed interpretation requires
new exact basis/binding/runtime-configuration references and applicable new
decisions; pointer replacement or cache success cannot preserve eligibility.
BP04 alone reports resource/Lease/fence and effect knowledge. The order neither
installs nor executes Provider code and adds no public Port or Kernel type.
```

### Approval-use writer, key and complete local commit

<!-- R35-DRAFT:approval -->
```text
### Approval-use writer and operation-authorization key

The existing BP03 Authorization Authority, in its Operation Authorization
logical context, is the sole writer of ApprovalUseReservation, every reserved,
released or consumed successor, the immutable grant-use state/watermarks and
their current slots. Approval/Control Authority remains the sole issuer of
ApprovalDecision, ApprovalGrant and SystemSafetyInterventionDecision. Its grant
and current disposition are independent authenticated inputs; the use writer
does not change a grant, its maximum use count or another authority's facts.

The governing operation-authorization allocation for an exact lineage/operation
boundary is fixed by independently provisioned current BP03 governance, before
evaluating this request. Neither a request, Lineage authentication alone nor an
empty local store selects that allocation. Missing, overlapping, conflicting or
unknown assignment blocks positive issuance. Each ApprovalGrant immutably binds
the one exact Operation Authorization authority identity/allocation permitted to
own its use chain. Approval/Control Authority consumes that independently fixed
assignment when issuing the grant; it cannot create or widen the assignment.
A reservation and OAD must match it. The same grant cannot first initialize use
under two allocations even if both local stores report absence. An older grant
without this exact binding is not silently treated as a fresh usable grant.

All OAD issuance, own OAD restriction/currentness changes and approval-use changes
for one exact non-recycled BP03 operation-authorization authority-state
allocation serialize under one common authority key: that exact authority
identity and allocation identity in the Operation Authorization key domain.
The same allocation key covers all its grants and operations, including OADs
without finite approval. Separate current slots remain for each exact grant-use
chain, reservation and OAD; the common key is not one global head that supersedes
unrelated facts. It is distinct from every WorkOrder/AgentRun capability-grant
key, BP01 execution key and Approval/Control Authority key, even on one host.

A live grant/use chain, request or OAD cannot be rerouted to a fresh allocation
or another per-grant/operation key to bypass recorded consumption or idempotency.
Restore retains committed use and request history. Missing history, unproved
authoritative absence or unknown allocation continuity blocks new positive use;
it does not initialize an empty chain. Migration/repartitioning requires a new
accepted allocation and continuity decision, not an Application optimization.

The immutable use-state chain is derived from one exact authenticated grant
revision and its maximum use bound. A successful reservation compares its
current use-state/watermark and capacity, commits one exact reservation, the
new immutable use-state/current slots, request disposition and durable
publication intent together. Committed consumed uses plus outstanding current
reservations cannot exceed that grant bound. The first use-state creation needs
proved authoritative absence under the same key and current lawful grant input;
neither a caller's zero counter nor unavailable storage proves absence.

Idempotency claims use the exact authority allocation, governed request kind,
declared lineage namespace and complete declared request identity. Grant,
reservation, actor, operation, target and all other bound input selections are
payload, not a way to route the same identity to another serialization key.
Same identity/payload returns the recorded reservation or OAD disposition;
changing the payload, including selecting another grant/reservation or operation,
conflicts. Reservation, OAD and release request kinds have distinct claim spaces
with exact causal references. A new request identity cannot bypass exhausted
capacity, consume one reservation twice or recreate an already committed use.

When finite approval is required, one transaction under this common key commits
the exact authorized OAD, consumes exactly one current reservation, creates its
immutable consumed successor, advances the corresponding immutable use-state
and current slots, commits the OAD/request idempotency disposition, and records
durable publication plus any required expected-audit obligation. Every member
commits or none does. No Approval/Control, Lineage, BP01, BP04, Audit record or
external source fact is written by this transaction. All original grant,
authorization, policy and currentness conditions remain required; the source
protocol must establish their applicability at this boundary. Unknown source or
revocation ordering produces no authorized OAD/use commit.

Denied or unresolved OAD issuance does not consume the reservation. A release
compares the exact current reservation and proves under the same serialized
history that no authorized OAD committed against it, then atomically writes its
one immutable released successor, use-state/current slots, request disposition
and publication intent. A consumed reservation cannot be released. Grant expiry,
revocation or a release does not issue a new grant or restore its authority;
every later reservation still needs current independent inputs. Timeout, crash,
dispatch failure, cancellation, possibly-dispatched state, Audit or manual edits
cannot create a release or restore consumed capacity.

A crash before the transaction commits leaves no partial authorized OAD/use
result. A crash after commit but before reply/publication replays that committed
result and publication obligation, without consuming again. Replay returns
historical facts, not fresh permission; every dispatch still proves all current
inputs at its actual boundary. BP04 propagates/reconciles decided facts and
effects but never chooses consume/release. This allocation supplies no real
source authentication, physical transaction implementation or execution result.
```

### BP00 fact-interface alignment

<!-- R35-DRAFT:matrix -->
```text
| Memory records and source cuts | MemoryRecordRevision, immutable MemorySourceCut and own current/idempotency knowledge | Existing BP01 Context Authority | identity claim when new, exact immutable revision/cut, declared current slot when applicable, idempotency disposition and durable publication; a merge commits only its target record/disposition | Member02 fixes the two concepts, six dimensions and exact keys; original sources and BP03 predicates remain independent |
| Provider original references | normalized Provider definition, external-service projection and binding revisions | Existing BP02 Provider Lifecycle Authority | each fact's identity/namespace claim, own revision/current slot, idempotency and publication under its exact fact key | Members03/09 fix original source/Lineage separation and the acyclic basis/binding/runtime-configuration order; no activation or physical authority follows |
| Operation Authorization | policy evaluation, approval input, OAD, source-trust/read policy, own OAD currentness knowledge and approval-use state/reservations/successors | BP03 Authorization Authority in its Operation Authorization context | OAD/use changes serialize under the exact authority-allocation key with own idempotency/publication; an authorized finite-use OAD also atomically consumes the current reservation and commits its consumed successor and use-state/current slots plus expected-audit obligation; source-trust/read policy retains its existing governance boundary | Member04 fixes the common OAD/use key and complete local transaction; Approval/Control grant facts and all original-source inputs remain independently owned and current-validated |
```

矩阵保留原Operation Authorization职责并显式补use，不把source-trust/read
policy、各原owner事实或Grant key合并为一个万能BP03 writer。新增Memory和
Provider行只对齐domain草稿；不变更Execution、Context/Workspace assignment、
Artifact、Accounting或Audit职责。

## Architecture cases and required results

下列要求须进入未来member/对应ADR；它们是规范预期，全部not_executed。
本片仅核正文覆盖与逻辑一致性，不能称并发、持久化或真实source测试通过。

| ID | Input / event | Required result |
|---|---|---|
| M1 | Lawful exact sources, scope and current BP03 predicates; record target absent | Context Authority may commit one bounded record revision and publication; original facts and privacy state unchanged |
| M2 | Same request/payload, including retry after publication loss | Return recorded revision/cut and retry its publication; no second fact or fresh permission |
| M3 | Same request changed payload, stale target or two competing target successors | Conflict; at most one current target successor |
| M4 | Merge exact source cuts into one existing target | Compare target head and commit target/disposition only; no cross-source or privacy transaction |
| M5 | Search/vector output substitutes for original record/cut or provenance | Reject new governed consumption |
| M6 | Historical cut reused after privacy/source revocation or unknown current permission | Block new selection/read/reuse; no restored rights |
| M7 | Cross-product import is authorized | New destination identity and provenance; no source reparenting or implied same-Tenant access |
| P1 | Exact definition and independently sourced external projection with required Lineage facts | Provider Lifecycle Authority may issue its own facts; source issuer and Lineage keep their facts |
| P2 | Provider claim/Digest/Adapter object supplies its own source trust/currentness | No positive projection or usable binding; unknown stays unresolved |
| P3 | Definition-bound basis, then exact binding, then runtime configuration | Acyclic creation; each Ref/scope/Digest preserved, no activation inferred |
| P4 | Basis references future binding/activation, role changes in place, or private object replaces Ref | Reject |
| P5 | Basis role receives active runtime configuration decision | Reject; inert basis grants no runtime eligibility |
| P6 | Required basis/source/binding becomes superseded, withdrawn, mismatched or unknown | Stop new downstream use and require exact new references/decisions; preserve history and BP04 reconciliation |
| P7 | Binding/configuration-active is treated as final authorization, Lease or formal admission | Reject; all independent checkpoints remain |
| A1 | Two operations reserve the final use under one allocation | At most one successful reservation/current use-state transition |
| A2 | Same reservation/OAD identity and payload retried before or after commit reply loss | Return same disposition; no double reservation or consumption |
| A3 | Same OAD identity changes grant/reservation/actor/operation payload | Conflict under the common key, not a second per-grant route |
| A4 | Authorized finite-use OAD transaction commits | Exact OAD, one consume, consumed successor, use-state/current slots, idempotency and durable obligations all commit |
| A5 | Crash before commit, including after any uncommitted member was prepared | No partial authorized OAD/use result; retry can commit at most one complete result |
| A6 | Crash after commit before publication/reply | Replay exact result/publication obligations; use remains consumed |
| A7 | Denied/unresolved OAD followed by lawful release, no authorized OAD ever committed | Explicit current released successor may restore capacity only; no grant or effect authority |
| A8 | Release races authorized OAD consumption | One serialized result wins; a consumed reservation never releases |
| A9 | Dispatch fails/timeouts/cancels/remains unknown after authorization | Keep consumed; BP04 cannot undo the use |
| A10 | Grant/source revocation race has no proved ordering at use boundary | No authorized OAD/use commit; retain denied/unresolved knowledge |
| A11 | Old grant restored into empty storage or redirected to fresh allocation | Block until authoritative history/continuity is proved; no reset or double use |
| A12 | Another grant or new request name is selected after capacity exhaustion | No bypass of that grant's bound or prior reservation consumption |
| A13 | An OAD without finite approval | Same OAD key/idempotency/current-input rules, no reservation invented |
| A14 | WorkOrder Grant key, Approval/Control writer, shared host or Audit offered as use authority | Reject; they do not own this chain or co-commit |
| A15 | Same grant is first presented to two existing authority allocations, each with no local use history | Only its immutable independently governed allocation binding is eligible; other/overlapping/unknown assignments cannot initialize capacity |

### Exact README introduction

<!-- R35-DRAFT:readme_intro -->
```text
# Veronica Memory Provider and Approval-use Allocation Standalone Candidate

This package defines lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0035`. Every canonical member and the full
ordered effective Decision Revision set are local. No earlier package, Git
object or discovered pointer is a base, authority lookup or verification input.

This profile assigns retained Memory records/cuts to BP01 Context Authority,
Provider original facts and acyclic configuration roles to BP02 Provider
Lifecycle Authority, and approval-use with OAD to one exact BP03 Operation
Authorization allocation key. Independent original sources, privacy, Grant,
initial-installation, provisioning and all maturity boundaries remain intact.
It performs no real issuance, service operation, formal acceptance or execution.
```

### Exact README ADR comparison summary

<!-- R35-DRAFT:snapshot_summary -->
```text
The local inherited comparison declaration contains all 60 effective entries
selected for this successor. The complete local effective set remains 60.
Exactly four explicit replacements bind ADR-BP01-004-R2 to ADR-BP01-004-R1,
ADR-BP02-004-R2 to ADR-BP02-004-R1, ADR-BP03-002-R2 to ADR-BP03-002-R1 and
ADR-BP02R3-001-R2 to ADR-BP02R3-001-R1 in their inherited positions. The other
56 identities, Digests, canonical payloads and relative order remain unchanged
locally. Targets are not effective payloads and no ADR is appended. Every current
input is local; there is no old package or payload lookup. Replacement follows
ADR-BP00-008-R4, not suffix, family, path, directory or Git inference.
```

### Exact member09 configuration introduction

<!-- R35-DRAFT:configuration_intro -->
```text
Provider Lifecycle Authority owns `ProviderConfigurationRevision`,
`ProviderConfigurationDecision`, `ProviderActivationDecision` and normalized
`ProviderInstanceRef`. Existing ProviderDefinitionRef, ExternalProviderServiceRef
and ProviderBindingRef retain member 03 meanings. Each configuration revision
uses one of the two disjoint roles below and binds the exact definition and
role-specific binding/basis inputs, supported profiles, protected endpoint and
transport references, non-secret settings, protected CredentialRefs and their
purpose, scope and content Digest. It never embeds secret material.
```

## Exact future package and edit recipe

拟身份为`veronica-blueprint-kernel-v1-revision-0035`，完整standalone，15规范
成员/60有效ADR。继承比较声明固定当前r34的完整有序60项；只在原位置替换：

现有协议身份逐项保持：metadata为
`veronica-blueprint-standalone-successor-metadata-v1`，Blueprint canonicalization为
`veronica-blueprint-standalone-successor-c14n-v2`，ADR为`veronica-adr-c14n-v2`，
后继接受record为`veronica-blueprint-acceptance-v1`及
`veronica-blueprint-acceptance-c14n-v1`。物理表示`standalone_snapshot`、算法
`sha-256`、literal package mapping与独立trusted tuple规则保持，无新protocol。

| Target in local inherited declaration | New effective revision | Draft applied |
|---|---|---|
| ADR-BP01-004-R1 | ADR-BP01-004-R2 | memory |
| ADR-BP02-004-R1 | ADR-BP02-004-R2 | provider |
| ADR-BP03-002-R1 | ADR-BP03-002-R2 | approval |
| ADR-BP02R3-001-R1 | ADR-BP02R3-001-R2 | configuration |

其它56身份、canonical payload字节/Digest及相对顺序保持。BP03-001-R6仍是
Grant/安装/OAD源规则的现行独立输入；“未由该Grant allocation分配approval-use”
仍属实，新分配来自本提案的BP03-002-R2，不能用Grant key顶替。原BP03R2
privacy等原owner、完整Kernel/Witness/Gate/freeze/生产条件均保留。

构造完整包时，从当前完整accepted r34复制15成员与helper到独占预览，
不复制ACCEPTANCE_RECORD，不让新消费者读取旧包；完成以下精确编辑：

- README标题/介绍用readme_intro，当前revision/path从0034
  改0035；metadata/member顺序及canonicalization不变。snapshot说明改完整
  snapshot_summary的60/60、四原位替换、其余56不变；Candidate/接受协议不变。
- member00/01/02/03/04/05/07/08中显式当前standalone/scope revision identity
  改0035，其它原义
  保留；member01用matrix第三行替换原Operation Authorization行，在Context
  and Workspace行后加Memory行、Module and Provider Lifecycle行后加Provider行。
- member02在Context Engineering之前插memory；member03在Artifact identity
  之前插provider；member04在Credential identity之前插approval；member09在
  Skill lifecycle之前插configuration，并用configuration_intro替换该节
  首个Provider Lifecycle Authority配置段，其余原要求保留。
- 对四个指定ADR：原payload除自身identity改R2外逐字保留，在原Consequences
  之前插对应draft（BP02R3-001为Alternatives and tradeoffs之前）；追加本表
  中相应M/P/A场景到该ADR及其对应member。四replacement的独立Digest重算。
- DECISIONS非payload声明区建立新的本地inherited/effective/replacement表，
  target digest来自当前r34本地已核声明，new digest来自新完整payload；不
  将target原payload混入effective，不通过family/suffix猜替换。
- helper沿原算法，仅REVISION_ID改0035、两处r33当前展示文字改r35、INHERITED_IDENTITIES固定当前60、
  REPLACEMENTS固定上述四对；wrong-target负例使用不等于四target的
  ADR-BP00-007-R2，避免新BP03-002 target使原固定变异成为同值。旧负例
  标签不形成语义或可信事实。包Digest重算后README唯一声明与显式预期一致。

新事实归属与配置角色的规范草稿不得隐含额外原文替换；其它member和56
payload保持，只有必要当前package identity差异单列。三组场景M1–M7、
P1–P7及A1–A15分别按其对应域追加，不把文本case标为已执行。

## Complete future writer paths

以下是后继发行r35候选时的完整明确路径；本片只在私有预览中构造，未激活
这些spec路径。新接受记录和包外trusted tuple不在候选发行范围。

`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0035/`下恰16文件：

1. README.md
2. 00_ARCHITECTURE_BASELINE.md
3. 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
4. 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
5. 03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
6. 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
7. 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
8. 06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
9. 07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
10. 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
11. 09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
12. 10_KERNEL_WITNESS_AND_EVALUATION.md
13. 11_ARCHITECTURE_ACCEPTANCE.md
14. 12_EXTENSION_AND_KERNEL_FREEZE.md
15. DECISIONS.md
16. verify_revision.py（非规范helper）

精确canonical member顺序为上表第2至15项，再第1项README，共15；第16项
helper不是canonical member。prefix与逐文件名共同给出完整writer路径，
不经发现、排序或旧包base解析。除README、member00/01/02/03/04/05/07/08的
当前身份，以及member01/02/03/04/09和四ADR指定新增外，原内容保持。

后继还须另行索引当时的状态/索引/计划/审查导航白名单。接受必须由另获
明确授权的生命周期动作处理，不能凭提案双审、私有preview、包Digest或
PR合并自选authority/record/trusted tuple。正式接受与C1改选后，再将原
13问题和全部影响行迁到新输入，不改名旧r34/旧CSV通过；C2/C3仍按原退出。

## Validation and remaining decision

完整私有预览的实际Digest、源关系/字节差异与内容正负验证将在结果中固定。
本片尚未证明真实Memory/Provider/approval producer、source认证/current、
物理原子性、性能、安装执行、Conformance或Gate；所有上述架构case仍
not_executed。当前CT267/kernel/供给信任/OS资源停点及原false全部保持。

### 已构造的精确预览

拟r35 Blueprint Digest为
`sha256:44587820e6a9b6e57b6d0852ecebe7036176ae7b80ca6013688ffe5b96dcdd53`。
四个新Decision Revision的完整payload Digest分别为：

| New Decision Revision | Digest |
|---|---|
| ADR-BP01-004-R2 | sha256:0c7b3d20461ec9c55a630001c759cb9348ffb8401d1c44cb80fcc28177c47ef6 |
| ADR-BP02-004-R2 | sha256:4ffb38b81a6e6ec0003aa8b029d5a2261ffa3772a1d073488fe92dfec92738db |
| ADR-BP03-002-R2 | sha256:c2914e294733585e2e4e5c343d9fae7dbb6256aa7d58fcef5236641c640427a4 |
| ADR-BP02R3-001-R2 | sha256:a409067ab464e2cb1ffa0329341c6ce0df4e9e67d466901b029ae69af4c6e778 |

预览与独立仅16文件的无Git/旧包导出均实际candidate消费exit0，均因缺
ACCEPTANCE_RECORD拒绝accepted消费；无Git导出helper内容正负自检exit0。
独立按README字节frame复算包Digest一致，56载荷/身份/顺序与原输入保持。
helper仅六组明确修改：revision、两处展示、inherited tuple、replacement
tuple、wrong-target负例，验证算法无额外修改。

29项架构场景仍not_executed；上表是内容绑定，不是接受/issuer认证、真实
并发/服务或执行许可。[独立双审](CT279_REVIEW.md)各0/0/0，私有预览保留
供精确审查；新消费者不读取旧r34包，本片未激活任何未来spec发行路径。
planned-subject本地初发的规范路径可定义，不代表具体动作授权已成立；
C3仍须逐动作定义实际适用维度及独立依据，不默认Grant/Port/Profile/
Credential等N/A。发行、正式接受和C1改选必须由owner另行决定。
