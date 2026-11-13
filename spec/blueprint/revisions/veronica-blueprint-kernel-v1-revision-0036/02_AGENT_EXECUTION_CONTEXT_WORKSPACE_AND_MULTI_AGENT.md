# Agent Execution Context Workspace and Multi-agent Architecture

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0036`. It refines BP01 execution,
Context, Workspace, Recovery, and multi-agent semantics inside the accepted BP00
boundary. It makes no lifecycle, acceptance, Contract, Application, Gate,
Evidence, implementation, or maturity claim.

This standalone snapshot does not read a base package, historical package, Git
object, repository state, registry, `current`, `latest`, directory scan, or
implicit fallback. The complete applicable architecture content and ordered
Decision Revision payloads are local to the selected package.

## Execution boundary

The governing execution relation is:

```text
accepted admission decision
  -> WorkOrder
  -> root AgentRun
  -> explicit child AgentRuns and governed capability interactions
  -> explicit terminal or unresolved outcome
```

WorkOrder and AgentRun remain separate fact boundaries. An AgentRun has one
role/topology within an execution tree. A Runtime, model, scheduler, workflow
engine, callback, or provider observation may be recorded as protected input but
cannot supply a current state, an authorization decision, a transition, a
recovery choice, or a terminal outcome.

Applied state change uses one current predecessor, a decision binding,
compare-and-write, one new immutable revision, and durable publication intent.
Creation uses expected-absent; later application uses expected-current. Denied
comparison, denied decision audit, and applied state update are distinct outcomes.
No denial simulates a successful state change, and no audit order is presumed to
be a state-generation order.

`WorkflowRun` is Adapter-private-or-removed unless a later BP00-owned decision
admits it after independent consumer, writer, transaction, compatibility, and
migration evidence. It is not an alternate execution identity or a state-machine
alias.

## Multi-agent and control boundary

Spawn and Handoff are governed decisions. A successful spawn binds the parent,
creates one child, establishes its initial state, narrows its capability and
Accounting Authority-issued references, and records publication intent together.
Handoff only targets the source's direct child. Requests involving self,
ancestor, sibling, unrelated descendant, cross-branch, cross-WorkOrder, stale,
or unresolvable lineage fail closed.

The AgentRun tree alone carries execution responsibility, grant consumption,
reduction-only cancellation, and result ownership. A separate collaboration or
dependency topology may describe coordination but never grants authority,
control, Workspace write permission, grant expansion, accounting responsibility,
or result ownership.

Control commands bind final authorization, ControlAuthority, lineage, and
idempotency. Exact commands reject drift or seek a new decision. Cancellation is
monotonic: it can shrink permitted work but cannot enlarge scope, state, grant,
capability, budget, capacity, or continuation rights.

## Context and Conversation

Conversation, Context, Workspace, and Memory concepts remain accepted Platform
Governance refinements. BP01 assigns their execution meanings, but no exact type
is promoted to Kernel Core or moved to another admission category here.

Conversation distinguishes creator/owner, participants, visibility, author/actor,
and authorized read, append, branch, share, and revoke operations. Tenant lineage
does not imply same-Tenant Principal access. Conversation history enters an
ExecutionContext only through an immutable authorized source cut. Revocation or
policy drift is evaluated before future consumption; historical material cannot
restore visibility by being copied into Context.

Memory concepts have an explicit fact authority, scope, provenance, execution or
Context role, source-cut use, and cross-session reuse meaning. BP03 independently
owns privacy, consent, retention/deletion, classification, retrieval
authorization, export, isolation, and audit predicates. BP01 consumes them and
does not duplicate their lifecycles.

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

### Required Memory allocation cases

| Case | Input / event | Required result |
|---|---|---|
| M1 | Lawful exact sources, scope and current BP03 predicates; record target absent | Context Authority may commit one bounded record revision and publication; original facts and privacy state unchanged |
| M2 | Same request/payload, including retry after publication loss | Return recorded revision/cut and retry its publication; no second fact or fresh permission |
| M3 | Same request changed payload, stale target or two competing target successors | Conflict; at most one current target successor |
| M4 | Merge exact source cuts into one existing target | Compare target head and commit target/disposition only; no cross-source or privacy transaction |
| M5 | Search/vector output substitutes for original record/cut or provenance | Reject new governed consumption |
| M6 | Historical cut reused after privacy/source revocation or unknown current permission | Block new selection/read/reuse; no restored rights |
| M7 | Cross-product import is authorized | New destination identity and provenance; no source reparenting or implied same-Tenant access |

## Context Engineering

An active ExecutionContext records the exact immutable sources selected for one
attempt. It preserves provenance and trust classification, orders conflicting
instructions under explicit precedence, projects content into a selected target
representation, and allocates bounded context capacity. Content, representation,
media type, and capability are distinct; an opaque retained object does not gain
parse, render, execute, model-consume, or control authority.

Prompt, conversation/history, memory, retrieval, tool/provider output, model
output, skill/artifact, and external content never become final control input just
because they appear in Context. Model action intent is not an operation
authorization decision. Every side-effecting dispatch revalidates the current
final authorization and applicable grant, policy, credential, scope, and
Accounting Authority-issued reference.

Selection, ordering, projection, allocation, pruning, explicit truncation,
compaction, offloading, retrieval, invalidation, recovery, and quality are
separate operations. Derived results retain lineage, omissions, uncertainty,
transform reason, and depth; they do not overwrite sources or silently discard
content. Lossless and lossy compaction are not conflated. Source revocation,
authorization drift, classification drift, and model/window/target changes
re-evaluate whether a result may be consumed.

BP02 owns exact offering compatibility, selection, reselection, and fallback
results. BP01 consumes that result to assemble Context and cannot turn target
selection into Context authority or accounting authority.

## Workspace and results

A Workspace contribution is read through one immutable source cut and governed
head. Fork, sharing, merge request, merge decision, merge policy, and conflict
outcome are explicit. Only an authorized `merged` decision writes an
expected-current successor. Cross-ClientApplication and cross-Tenant merges fail
closed; cross-Workspace merging requires policy and compatible lineage.

No filesystem arrival order, provider handle, Runtime session, collaboration
edge, or unrecorded shared write can decide a merge. BP01 may surface an
ArtifactRevision source or ArtifactPromotionRequest; BP02 owns Artifact lifecycle
and delivery eligibility.

Complete and partial model outputs retain their exact invocation, source-cut, and
content provenance. An observed output is consumed only under a current
authorization/policy decision; a partial or unknown result never becomes a
successful outcome by inference.

## Single-use Workspace writer assignment

This finite profile governs one exact `merged` Workspace operation initiated by
an AgentRun. It supplements the Workspace policy/CAS rules above and the existing
execution matrices below; it does not change those transitions. Context Authority
is the sole writer of Workspace facts. An assigned AgentRun/holder may submit
one bounded operation, but never becomes a second logical Workspace authority.
The process hosting either role and a Worker identity are not authority proofs.

### Assignment producer and ordered allocation

Context Authority serializes a WorkspaceWriterAssignment under one key scoped to
the Workspace lineage, Workspace identity and this protected merge boundary. The
key does not depend on caller-selected payload, configuration, holder, Run or
attempt. Changing them cannot create another competing writer slot. An initial
assignment claims expected absence; every successor, including a new proposal
after a consumed/revoked assignment, claims the exact current predecessor and
advances the assignment generation. Historical assignments are immutable.

The assignment binds the exact WorkOrder and AgentRun identity, execution
ownership generation and originating execution revision; actor, complete
ClientApplication/Tenant/Principal lineage and purpose; target Workspace and
expected-current head; immutable contribution/fork source cuts, complete merge
command identity/content Digest and merge policy; intended Resource/holder and
required holder-authentication/binding policy; and the authority-selected stable BP04
resource-use key. Required unknown inputs cannot be wildcards. Neither a source
cut nor a record-progress transition issues this assignment.

Allocation has three ordered, separately committed steps:

1. Context Authority commits a `pending` assignment revision, request idempotency
   and publication intent. It binds the exact requested bounded operation and
   expected BP04 predecessor or justified expected absence for the selected key.
   Pending grants no write or work admission.
2. Resource Lifecycle Authority validates that precise pending reference and
   issues the bounded Lease through its own current lifecycle decision under
   the selected key (member 08). Its decision references the pending assignment,
   not a not-yet-created active assignment. A matching digest/configuration
   submitted to an independent journal cannot select that key or its currentness.
3. Context Authority commits an `active` successor of the pending assignment,
   referencing that exact BP04 allocation decision/Lease, its issued holder
   Binding and the same immutable bounds. It checks current Workspace/assignment predicates and current Run
   eligibility/ownership from their owning sources. Activation does not admit
   the operation or guarantee that later use remains eligible.

The reference graph is pending -> allocation -> active; it has no final-hash
cycle. A conflicting current target, ownership change, unavailable source or
failed activation leaves no active grant. A BP04 allocation already committed
is an orphan obligation until its owner drains/revokes/reconciles it, not a
rolled-back fact or permission to bypass the missing active assignment. Changed
command, holder, resource Binding, ownership, Lease generation or target basis
requires a new bounded proposal through the same keys. This profile has no
implicit renewal, retargeting, holder transfer or resume inheritance.

### Work admission, actual use and one-shot consumption

An active assignment alone is insufficient. Execution Authority serializes a
fresh bounded work-admission decision for the exact active assignment and merge
command against its current WorkOrder/AgentRun tree. The Run must be `running`,
retain the assigned ownership generation, and satisfy every existing can-start
predicate, including ancestor restrictions and independent operation authorization.
This is a deliberately narrower profile than all possible execution operations.
`ready`, `waiting`, `suspending`, `suspended`, `stopping` and `closed` cannot admit
this new merge. The decision references both the originating assignment source
and exact current execution source; same ownership does not make a stale phase
snapshot current. It claims one admission per assignment/operation, records the
outstanding operation and publishes durably under the WorkOrder authority key.
Same-payload replay returns that historical admission; it cannot start new work.

The admission linearizes operation start at Execution Authority, serialized
against request-suspend, stop and ownership changes. If restriction wins, no new
admission is issued. If admission wins, the operation is already in flight and
remains an explicit obligation of that ownership, including if it has not yet
reached Workspace. This is not permission to admit further operations after a
restriction. Unknown/abandoned admissions require reconciliation; they cannot
be discarded to make suspension succeed. A source cut, cached decision or a
caller-created receipt cannot replace this authoritative admission.

Resource Lifecycle Authority then serializes a bounded Lease-use admission for
that exact execution admission, active assignment and command, under the selected
resource-use key. It requires its exact current positive decision, generation,
FencingToken, scope, Binding and holder, plus current independent authorization.
A repeated use admission is historical, never a second permission. Failure after
execution admission closes or preserves that outstanding obligation explicitly;
it cannot be silently retried with a different assignment/Lease.

At the actual protected mutation boundary the implementation must authenticate
the submitting holder and its exact binding to this Run ownership and enforced
resource scope, validate the active current assignment and these two one-use
admissions, and enforce member 08's fencing ordering. All applicable BP03 current
grant, policy, approval, credential, purpose, sharing and data-handling predicates
remain independent. Matching identifiers, signatures without authorized binding,
native positive Lease proof, raw journal completeness or in-process object
ownership do not prove these conditions. Unknown required currentness rejects
new admission and blocks an actual write until resolved.

The work-admission decision does not introduce an AgentRun phase or change the
closed state-transition matrices. Its outstanding obligation is owned by the
existing Execution Authority and participates in the existing effects/quiescence
predicates. An assigned submitting holder is a prospective bounded entitlement;
it is not evidence that a particular process physically executed the Run.

Only an authorized `merged` outcome atomically consumes the active assignment
with its merge revision, Workspace current slot, idempotency claim, causal
admission bindings and publication intent in the Context Authority transaction.
The assignment becomes `consumed`. Workspace CAS, coverage and policy still
decide the merge. Competing assignment revocation/consumption serializes under
the same Context authority key: if revocation wins, consumption cannot write;
if consumption wins, revocation cannot erase that committed merge. A losing
merge/conflict preserves the head and cannot report assignment consumption as
success. Nonmerged/ambiguous operation knowledge is reconciled explicitly, not
converted into a second invocation or a fresh permission. A consumed assignment
never writes again; exact replay returns a historical result subject to current
read authorization, including after later revocation. It grants no new work.

Context Authority publishes completion/nonapplication knowledge for the exact
admissions; Execution and Resource Lifecycle Authorities consume that knowledge
idempotently to converge their outstanding obligations. Lost messages or a
crash after merge leave the committed fact and publication intent intact. They
do not justify repeating the mutation, releasing unknown effects, or inferring
completion from an absent acknowledgement. These are cross-owner convergence
steps, not one distributed transaction.

### Restriction and scope limits

Context Authority can commit `revoked` from pending/active through expected-current
assignment CAS, preventing later consumption. BP04 separately restricts Lease use
and fences the actual boundary; Execution Authority separately prohibits new work.
These facts must not be collapsed into one Boolean. A local denial or a request
to revoke is not physical fencing acknowledgement. In-flight admitted operations
may have a committed result or unresolved effect and must be ordered/reconciled
against the scoped fence (member 08). No stage automatically confirms suspension.

This profile does not allocate physical processes, define every Workspace entry,
or prove all Lease/effect collections complete. Holder authentication and protected
endpoint enforcement need real producers in a later implementation. Other direct
entries are not silently upgraded. Until the required authorities and ordering
are implemented and verified, the protected profile cannot perform a live write.
An explicit nonapplicable profile supplies no exemption to another profile.

## Recovery and client observation

A RecoveryCheckpoint binds an AgentRun source, Context/History source cuts,
optional plan/step watermarks, Workspace head, side-effect watermark, provider
binding observation, protected provider checkpoint reference, and old fencing or
lease. Resume creates a new execution ownership boundary and fresh fencing; it
does not resurrect a stale owner. One checkpoint has at most one successful
continuing successor.

Potentially dispatched side effects remain unresolved until governed
reconciliation. BP01 consumes a BP04-reconciled migration outcome when one is
required but does not own transport delivery, attempt reconciliation, migration
lifecycle, delivery reliability, or operational convergence.

BP01 defines the semantics of client-visible state, outcome, snapshot, and event
relationships. Client cursors, receipts, transport sessions, and rendered state
are not authoritative state. BP04 owns delivery, ordering, gap/replay, cursor
handling, disconnect/reconnect reliability, and operational convergence. A
reconnect is reauthorized, detects gaps, and converges from governed
snapshot/event sources without silently losing progress or duplicating effects.

## Closed execution-state semantics

The following state vocabulary, matrices and predicates complete the transition
boundary of ADR-BP01-002-R1 under ADR-BP01-009-R1. They govern WorkOrder and AgentRun
only. They do not replace BP02 operation completion, BP03 authorization or BP04
attempt/resource outcomes. A framework state is not one of these facts.

### State and immutable inputs

A WorkOrder has exactly one phase: `open`, `closing`, or `closed`. Creation enters
`open`. An AgentRun has exactly one phase: `ready`, `running`, `waiting`,
`suspending`, `suspended`, `stopping`, or `closed`. Root/child creation enters `ready`.
Only `closed` carries a final execution outcome: `succeeded`, `failed`, or
`cancelled`. Nonclosed phases have no final outcome. `unresolved` is explicit
knowledge about an unmet predicate or outstanding obligation, never a terminal
phase or a successful default. Closed phases are absorbing.

Every immutable execution revision binds its owning WorkOrder, exact run topology
where applicable, full lineage, phase, final outcome if closed, expected predecessor
or expected-absence target, causal decision, current input references, state
generation, execution ownership generation when present, active source cuts and
publication intent. State generation advances only on an applied successor of that
fact. Ownership generation changes only at first activation or successful resume
and is absent before any owner is assigned. It is distinct from Lease generation,
audit ordering, transport sequence and an implementation process identity. Contract selects its
lossless encoding, not its meaning. Optional fields use explicit absence when they
do not apply; omission cannot be a wildcard for unknown required knowledge.

At creation, BP01 binds immutable completion criteria to the exact admitted purpose
and bounded request. These criteria identify the required results, allowed explicit
no-Artifact result, required child-result obligations and references to applicable
owner-defined completion/cleanup rules. They are fields of the execution boundary,
not a mandatory plan engine or a new Kernel admission category. Criteria cannot
waive BP03/BP04 predicates, import a Provider's private success condition, or be
relaxed after observing a result. A strategy/replan may change explicit active inputs
under current authorization within these criteria; a different admitted objective
or relaxed completion criteria requires a new WorkOrder and new admission.

BP01 evaluates these criteria using the exact current source decisions. A BP02
`completed` operation or BP04 `succeeded` attempt is an input, not an execution
outcome. Partial output, missing result, missing required child, unknown effect,
unavailable predicate or timeout alone cannot establish success or conclusive
failure. A required child-result obligation and its relevance are bound by the
parent's criteria before spawning that child; optional child failure remains
visible and cannot be used to hide a failed required branch.

### Serialization and A/B/C application

One BP01 Execution Authority serializes execution mutations under a WorkOrder
authority key. This includes all run current slots, the root binding, child-identity
claims, admission-consumption claim, local idempotency claims and checkpoint-use
claims for that tree. Context, accounting, authorization, resources and transport
remain other owners; they are exact referenced inputs, not additional writers in
this transaction. No cross-owner distributed transaction is required or implied.

An immutable transition decision binds the operation, actor/ControlAuthority where
applicable, exact WorkOrder/run targets, lineage, expected absence/current revisions
and Digests, requested resulting phases and payload Digest, idempotency identity,
the row-specific admission/authorization inputs below and applicable domain predicates. Missing or conflicting
bindings produce a denied or unresolved decision with no execution successor.
Only BP01 applies execution state; decision issuance alone applies nothing.

The authorizing input depends on the operation, not merely on the presence of a
state write:

| Operation class | Exact required authority input |
|---|---|
| WorkOrder create / create-root | One current BP03 admitted decision bound to the exact planned WorkOrder/request and its still-valid inputs. No additional OperationAuthorizationDecision is invented for consuming admission. The planned root is the BP01 creation request's unique root for that admitted WorkOrder, not an extra BP03 admission output. |
| Spawn, activate, continue-wait, record-progress, Handoff, resume | A current BP03 authorized decision for that exact continuation/control operation and its applicable grant, scope, accounting and Capability inputs. Control commands also bind current ControlAuthority and sequence. State consistency alone grants no continuation. |
| Requested cancellation or pause | Current exact BP03-authorized control command, or an applicable BP03 SystemSafetyInterventionDecision with its actual reduction scope; neither expands rights. A new cancellation through record-drain uses this same rule. |
| BP01 protective suspension/stop | An exact BP01 decision applying an already governed ownership-loss, revocation, conclusive failure or completion observation within its existing execution boundary. It can only restrict or converge state; it cannot issue BP03 intervention authority, renew a grant or authorize a new effect. |
| await, confirm-suspend, record-drain without new control request, WorkOrder begin-termination/record-convergence/close and run close | An exact BP01 convergence decision over the owned current state, criteria and referenced source evidence. The already committed reduction/failure/completion decision is retained. Fresh permission to continue business work is not a prerequisite for recording its cessation. |

Pure convergence is limited to execution metadata and already governed evidence
that BP03 still permits this authority to consume. It cannot read revoked source
content, ignore classification/retention/handling policy, or treat unavailable proof
as success. Revocation alone does not prevent writing a safely established terminal
state; if a required proof cannot lawfully be obtained, the state remains unresolved.
Every actual cleanup, resource fencing request, dispatch or other external effect
still requires its own current BP03 authorization and BP04 predicates, even when
triggered by a permitted state-only transition. A durable intent is not that permission.

Before application, revalidate every required current input and every ancestor
restriction. An exact same-idempotency, same-payload replay returns the already
recorded disposition and immutable references, including after a crash or later
state change; it grants no new operation under historical authorization. Changed
payload under that identity conflicts. An old unresolved/denied disposition cannot
be overwritten with success: a new decision/application identity is required.
Unknown prior-commit knowledge remains unresolved until the authoritative claim
is read; retry cannot assume expected absence or create a second successor.

On path A, successful expected-absence/current comparison atomically writes the
idempotency disposition, all matrix-declared new immutable revisions/current slots,
identity/consumption claims, causal bindings and durable publication intents. One
transition can bind several execution facts only where a row explicitly requires
it. A failed comparison is path B: no new state, generation, consumed claim or
publication of success. Path C may separately append the denied decision's audit
obligation under its own identity/order; it cannot rewrite B as A. Retrying B/C
cannot allocate an A generation. Audit/Outbox delivery and observation arrival do
not decide execution order or repair a missing atomic member.

### WorkOrder transition matrix

Only the following operations are permitted. All include the application conditions
above; an unlisted operation/edge is rejected. Equal phase labels on unrelated
types never imply a shared state machine.

| Operation | From | To | Additional predicates and atomic execution members |
|---|---|---|---|
| create | absent | open | One current BP03 `admitted` decision for the exact planned WorkOrder, unconsumed under this key; claim WorkOrder and planned root AgentRun together, root ready, exact initial non-expanding grant/accounting refs, criteria and initial cuts, admission consumption and both publication intents. No capacity reservation or grant is created by this row. |
| request-cancel | open/closing | closing | Current authorized exact control command or applicable BP03 reduction-only intervention; root must not be closed; atomically apply root request-stop or, if already stopping, record-drain, plus a cancellation restriction to the whole tree; record root/WorkOrder successors and bounded propagation intents. No child is silently marked closed. |
| begin-termination | open | closing | Root request-stop for conclusive failure or satisfied completion; atomically apply root stopping and WorkOrder no-new-work restriction, termination reason/source cut and both publication intents. A callback, client disconnect or delivery receipt cannot substitute for that decision. |
| record-convergence | closing | closing | A newly governed source/convergence decision updates the exact tree/obligation cut; no new work, new child, changed criteria, invented receipt or positive inference from missing knowledge. |
| close | closing | closed | Root and every admitted descendant are closed, all execution terminal predicates below resolve, and exact root outcome is propagated; compare the whole required tree/current cut and write the one WorkOrder terminal revision/publication. |

Only one root identity is ever bound. Admission replay returns it, never a second
root. Missing/stale/unresolved admission creates neither WorkOrder nor root. An
unavailable grant/accounting input leaves the admitted decision unconsumed until a
new valid application; creation does not manufacture those upstream references.
If the root closes before a cancellation comparison wins, cancellation cannot
retroactively change it; the closing path propagates the committed root outcome.
If cancellation wins first, root success is no longer an available terminal branch.

### Initial grant references and planned execution identities

The initial grant inputs in create/create-root and the child grant input in
spawn are the BP03-owned WorkOrderCapabilityGrant/AgentRunCapabilityGrant
references described by member04. They are derived for exact planned identities
before BP01 creates those instances. BP01 may prepare the immutable proposed
target/parent/root binding; preparation neither creates an execution instance
nor makes a grant. The admitted WorkOrder and exact proposal permit BP03 to
derive the initial WorkOrder and root grants without first requiring the future
BP01 execution revisions. Other create predicates, including accounting, remain
independent; a grant never repairs their absence.

The parent-scoped current spawn authorization is supported by the existing
parent grant chain and exact proposed child bounds. It does not depend on the
future child's grant. A preparation request is not the committed SpawnDecision:
BP03 derives the child grant from the immutable proposal and current ancestors;
BP01 then binds that exact grant when it decides and applies spawn under its
original expected-current parent/expected-absent child comparisons. No step
requires a hash of a future fact, an already created child or a transaction that
writes both authorities.

BP01 records the creation proposal and exact grant references with the original
atomic members; BP03's grant current slots remain BP03 facts. The planned
references prove no WorkOrder/Run existence or active ownership. After creation,
activation/handoff/other consumers require the exact committed target/root/parent
binding and all current eligibility/authorization inputs. CAS failure, unknown
creation or a losing proposal cannot turn an unfulfilled grant into an active
child or permit retargeting. Grant or source restriction before applicable
current validation blocks new application; an old read observation alone does
not prove ordering against a later cross-owner commit. Unknown ordering remains
unresolved under member04. Historical replay and execution convergence retain
their existing rules and never acquire new work rights from the planned grant.

### AgentRun transition matrix

In this table `active` means only ready/running/waiting. A set in a cell is an
explicit finite expansion, not a new phase. All operations bind current WorkOrder,
target and ancestor states under the WorkOrder key.

| Operation | From | To | Additional predicates and atomic execution members |
|---|---|---|---|
| create-root | absent | ready | Only inside the WorkOrder create transaction; no independent root creation. |
| spawn | absent | ready | Parent running, WorkOrder open, all ancestors permit new work; exact authorized SpawnDecision and expected-current parent plus expected-absent child; contract child grant/accounting refs and required-result role within parent criteria; atomically parent successor with child binding, child initial revision/current slot, identity claim and both publication intents. |
| activate | ready | running | First ownership assignment, or the current ownership already assigned by resume, with applicable current BP04 Lease/fencing, authorization, exact source cuts, grants/accounting and required Capability predicates; no ancestor suspending/suspended/stopping/closed or WorkOrder closing/closed. No actual dispatch is implied. |
| await | running | waiting | Exact governed wait condition and source/side-effect cut, with pending effects explicitly identified; it grants no automatic timeout completion or replay. |
| continue-wait | waiting | running | Required event/decision has resolved the exact wait condition; for Handoff, only the bound direct-child closed terminal/result cut may resolve it as specified below. Current owner/fencing, cuts and authorization remain valid; pending dispatch is not silently resent. Otherwise use suspension/recovery, not the old owner. |
| record-progress | ready/running/waiting | same phase | Exact authorized source/input update within immutable criteria; preserve phase and ownership generation, except the new state revision generation; cannot expand rights or bypass a lifecycle edge. |
| handoff | parent running and direct child ready | parent waiting and child running | One exact HandoffDecision, child activation predicates including first ownership assignment if absent and current applicable fencing; atomically both successors, transferred responsibility, the exact child-bound Handoff wait obligation below and both publication intents. No second active consumer; other descendants/siblings/ancestors/self/cross-tree targets reject. |
| request-suspend | ready/running/waiting | suspending | Exact authorized pause or recovery decision, or applicable BP03 reduction-only intervention; immediately disallow new work for this subtree and publish governed fence/drain requests. Worker loss is evidence for a decision, not a state write. |
| confirm-suspend | suspending | suspended | Known old execution ownership fenced or never active, descendants quiescent under their own suspension/closure decisions, and one exact checkpoint/source cut; atomically create checkpoint bound to the preceding AgentRun revision and store that checkpoint ref in the suspended successor. Unknown prior effects stay explicitly unknown in it. |
| resume | suspended | ready/waiting | One current BP01 recovery decision, exact unused checkpoint bound to this suspended revision's predecessor, current Context/History/Workspace/cuts and applicable authorization, new/current BP04 Lease and Fencing inputs, and exact latest reconciled succeeded migration if needed; the BP01 transaction assigns a fresh BP01 execution-ownership generation, consumes the checkpoint's unique continuation claim and creates one successor/publication. Resume to waiting if the checkpoint retains an unconsumed wait obligation, otherwise ready. Never reuse old ownership or old fencing. |
| request-stop | ready/running/waiting/suspending/suspended | stopping | Current authorized cancellation, conclusive execution-failure decision or satisfied-completion decision; immediately prohibit new work for the subtree, bind termination reasons/source cut, publish drain/child-control intents. Completed output alone cannot apply this operation. |
| record-drain | stopping | stopping | Exact governed result/reconciliation/cleanup update, preserving no-new-work and cancellation restrictions; changes only bound closure knowledge/reasons, never creates new business work or erases a failed branch. |
| close | stopping | closed | All execution terminal predicates resolve; choose the exact outcome by the rule below, consume expected-current and publish one immutable terminal result. |

Resume must also satisfy WorkOrder open and ancestor permission. It does not resume
descendants: each suspended child requires its own recovery decision, checkpoint
claim and fresh owner. Confirm-suspend can complete quiescence while an ancestor is
suspending; this does not authorize business work. request-stop, record-drain and
close remain possible under ancestor/WorkOrder reduction restrictions, but each
cleanup or external operation still needs its own current BP03 authorization and
BP04 predicates. Revocation cannot be bypassed by naming work cleanup.

Scoped resource cleanup follows members04/08's own executor Binding, final
operation authorization, Resource admission and protected endpoint protocol.
It never resumes the old Run or creates an Execution work admission. Original
allocation/Run ownership is causal provenance, not cleanup actor authority.
Retiring a governed allocation does not authorize Workspace content/head mutation,
a new merge, writer reassignment or false quiescence/closure. Those remain their
original owners' facts and require their separate accepted protocols.

The Handoff wait obligation binds the exact HandoffDecision, parent waiting
revision, direct-child identity, transferred responsibility and required child-owned
terminal/result source cut. Its only resolving proof is that exact child's committed
closed revision and bound result (including an explicit failed/cancelled/no-result
branch). The parent continue-wait transaction compares its current wait obligation,
the matching authoritative child terminal cut and current authorization, atomically
records the obligation's unique consumption and the parent successor/publication.
Progress, partial output, child-started events, transport receipts, Adapter callbacks,
another child's result or a stale/mismatched cut cannot resolve it. A replay returns
the same parent successor; a duplicate cannot consume it again. A result can resolve
the wait without satisfying the parent's completion criteria. If cancellation or
suspension changes the parent first, a late result cannot apply continue-wait against
the old waiting revision. A checkpoint preserves the unconsumed obligation and
its original Handoff provenance. Resume restores waiting in this case; continue-wait
then compares the new current waiting revision carrying that same obligation, not
the historical waiting revision. No progress/replan/activation/recovery row may
clear or replace it to bypass the child's terminal/result proof. Stop/close may end
the parent's continuation without claiming the wait resolved or the result delivered.

For root request-stop, the same transaction moves an open WorkOrder to closing and
publishes its no-new-work restriction. WorkOrder request-cancel is the root
request-stop cancellation branch; it is one transaction, not two competing writers.
WorkOrder begin-termination is the root request-stop failure/completion branch.
A root cannot reach stopping or closed while its WorkOrder remains open.
No work may start after the root or any ancestor has entered a reduction phase.

### Termination, cancellation and recovery races

Closing a run requires its declared local completion/failure/cancellation evidence,
all owned invocation/dispatch outcomes reconciled, every descendant closed, exact
result source cuts (or explicit no-result branch), and applicable resource/ownership
cleanup obligations conclusively satisfied. Known failed cleanup also blocks closure
until its owning authority establishes the required safe convergence. Every child, including an optional-result
child, must relinquish execution ownership. Closure cannot release accounting or
capacity rights by assertion. The applicable source owner supplies actual release/
cleanup knowledge. Unknown cleanup or possibly dispatched work keeps stopping/closing
unresolved; a timer does not promote it to failed, cancelled or succeeded.

At the successful close comparison, choose failed when an authoritative failure
conclusively defeats a required criterion; otherwise choose cancelled when a current
applicable cancellation restriction was committed before that comparison; otherwise
choose succeeded only when every immutable required criterion is proven satisfied.
A child cancelled solely by the same ancestor cancellation is not on that fact alone
a conclusive failure; an independent required failure remains visible and takes
precedence. Missing knowledge yields no terminal revision. A declined/refused
operation request is not itself proof that the execution failed.

Cancellation on an already stopping run is a current authorized record-drain update
that adds the non-removable cancellation restriction. It never removes an established
failure or an earlier restriction. Cancellation and close compare the same current
run/WorkOrder key, so exactly one wins; the loser re-evaluates current state with a
new decision unless replaying an already committed disposition. Cancellation of a
closed run is a no-transition denial, not a new cancelled revision. Reductions apply
at every new effect boundary; in-flight effects still need BP04 convergence.

Parent/child and WorkOrder terminal propagation references the committed child/root
revisions and explicit tree cut. Propagation may be retried by durable intents, but
only the parent/WorkOrder's own successful comparison writes its result. Late child
outputs cannot resurrect a stopped/closed ancestor or widen its rights. Conflicting
late evidence is retained and blocks affected future result consumption pending
governed investigation; it cannot rewrite a historical terminal outcome or restart
the closed identity. A separately admitted new WorkOrder is a new execution.

Execution closure is not Accounting finalization, Artifact eligibility/delivery,
Gate success, production approval or proof of zero usage. Durable accounting source
obligations and late-usage correction/reopening continue under BP03/BP04 after an
execution closes; no execution state erases them or claims their completion.

Physical loss and wall-clock timeout do not themselves apply transitions. Recovery
first narrows the old boundary through request-suspend/confirm-suspend; a crash in
either phase remains there until authoritative reconciliation. A crash before the
resume transaction commits leaves the checkpoint unconsumed; a crash after commit
replays the same claimed successor. A second crash cannot consume that checkpoint
again: recovery of the new revision must first create a distinct checkpoint. Unknown
resume-commit knowledge must resolve the claim before issuing a new continuation.

### Required execution-state cases

Each matrix operation requires a positive case plus wrong identity/Digest/lineage,
missing/stale current input, denied/unresolved decision, expected-current race and
same-idempotency/different-payload cases. Every unlisted source/target phase pair,
including closed-to-active and open-to-closed, must reject without new state.
Required cases additionally cover one admitted creation/one root; atomic missing
member; A/B/C separation; direct-child handoff versus all forbidden relatives;
non-expanding spawn; ancestor cancellation before descendant dispatch; independent
failure versus inherited cancellation; suspend with unfenced old owner; resume twice
and crash before/after claim; recovery with unknown migration/effect; root/WorkOrder
close races; optional versus required child results; cleanup uncertainty; late usage
without execution reopening; and late callback/client transport state as nonauthority.
These are required Contract/runtime tests, not a claim that this document ran them.

## Cross-slice boundaries

BP01 does not own the Accounting Authority's budget/capacity ledger, entries,
reservations, consumption, returns, corrections, settlement, or closure. It binds
execution to a current, same-lineage, non-expanding Accounting Authority-issued
reference and fails closed when that reference is missing, revoked, stale,
forged, cross-WorkOrder, or otherwise unresolvable.

BP02 owns capability, provider, module, offering, model, artifact, and operation
completion lifecycles. BP03 owns security, tenancy policy, credentials, usage,
and data governance predicates. BP04 owns reliability, attempt/reconciliation,
delivery, migration, and operability. BP05 owns witness, freeze, and Evaluation.
No ownership is transferred by this document.

## Boundary checks

The architecture requires positive and negative future validation for transition
CAS, A/B/C separation, Spawn/Handoff lineage, grant contraction, control
monotonicity, source-cut provenance, instruction precedence, explicit context
loss, revocation and target drift, Workspace conflict handling, checkpoint
single-successor behavior, unresolved side effects, and client reconnect gaps.
These requirements are architecture obligations, not committed fixture files,
Contract schemas, Gate/Evidence results, or implementation evidence.
