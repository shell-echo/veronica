# Control-plane Reliability and Operability

## Scope and authority boundary

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0033`. It defines BP04 reliability and
operability semantics without selecting infrastructure, encoding a Contract,
executing a technology feasibility test, or claiming a Gate, Evidence, SLO, or
production maturity result.

BP04 owns failure knowledge, durable publication and incoming-application
protocols, application of already-authoritative accounting decisions, dispatch
convergence, resource fencing, Provider convergence facts, capacity admission,
event delivery semantics, observability policy, and ReliabilityProfile
evaluation. It does not reopen the semantic writers owned by BP00 through
BP03R3.

The following boundaries are invariant:

- the owner of an authoritative source fact atomically writes that fact's new
  revision/current slot and one immutable `TransactionalOutboxEntry`;
- Publication Reliability Authority writes only immutable publication attempts
  and receipts, while Inbox Reliability Authority writes only immutable
  `InboxProcessingAttempt` facts;
- the consuming fact owner atomically writes the final
  `IdempotentInboxReceipt`, its own authoritative successor and source
  watermark, and any new Outbox entry;
- Dispatch Reliability Authority alone writes dispatch disposition, normalized
  invocation/technical-operation outcome, and dispatch-scoped reconciliation;
- Provider Convergence Authority writes protected callback/poll observations,
  physical delivery facts, and Provider-migration decisions/results, never a
  dispatch outcome or BP02 semantic completion;
- observations, receipts, reconciliation records, workflow histories, object
  existence, cache entries, timers, and telemetry are not authority shortcuts.

No logical authority in this document is necessarily one process, service,
table, queue, workflow, or deployment. A future Application may split or
combine implementation roles only while these fact writers and atomic
boundaries remain distinguishable.

## Immutable append and versioned-current discipline

An append-only fact binds an immutable fact identity, canonical payload Digest,
source lineage, causal references, idempotency identity, writer authority, and
recorded time observation. Repeating the same idempotency identity with the same
payload resolves to the same fact. A different payload is a conflict and creates
no competing interpretation. Append-only facts are never updated into a more
favorable outcome.

A versioned decision or lifecycle fact binds its own identity, revision,
canonical payload Digest, exact subject and scope, policy/profile inputs,
idempotency identity, and current-slot identity. Initial issuance requires
expected absence and atomically establishes one head. Every successor binds the
exact predecessor identity, revision, and Digest and uses expected-current
compare-and-set. Missing, stale, forked, multiply-current, cross-lineage, or
Digest-mismatched input creates no winner and supplies no grant. Negative,
unknown, expired, revoked, failed, or superseded meaning is represented by an
immutable successor rather than in-place mutation.

An append-only observation can be protected evidence for a versioned decision,
but it cannot directly change current state. A current decision can cite
append-only attempts and observations, but it cannot rewrite them. Every
consumer validates the exact unique current positive decision and its referenced
inputs at the governed action boundary.

## Publication and incoming application

`TransactionalOutboxEntry` is immutable and contains the exact source fact
identity/revision/Digest, source transaction identity, destination/purpose,
canonical payload Digest and length, ordering key when required, idempotency
identity, and applicable authorization and data-handling references. It has no
mutable published flag. The entry and source successor commit together or
neither commits.

Publication attempts and receipts are separate immutable facts. An attempt
binds the exact Outbox entry, attempt identity, transport destination, protected
transport observation, applicable Lease generation and FencingToken, and
observed start/end. A receipt binds the exact entry and attempt, the protected
acknowledgement evidence, payload Digest, destination, and result. A response
loss leaves knowledge unknown; it never authorizes a different payload or a
blind replay of a non-idempotent side effect.

`InboxProcessingAttempt` is appended before or while trying to apply one exact
source message and binds message identity, payload Digest, source, destination,
consumer, attempt identity, and protected delivery evidence. It is not a final
claim. The consuming fact owner commits one final `IdempotentInboxReceipt`, its
authoritative successor/source watermark, and any new Outbox entry atomically.
A crash before the consumer commit may leave an attempt without a final receipt
or successor; later processing may retry. A crash or response loss after the
commit resolves through the final receipt and must not repeat the committed
semantic side effect. Same identity
with a different Digest is a conflict.

Ordering is scoped, never global. A source sequence or current watermark applies
only to its declared source lineage and stream. Gap, duplicate, stale, and
conflicting input is retained or rejected according to the stream policy and
cannot be silently skipped to create a favorable current fact.

## Accounting decision application

BP03R1 remains the sole semantic writer of accepted usage, budget, adjustment,
closure, and finalization decisions. Accounting Application Executor consumes
one exact current allowed decision and applies only its authorized A-path. It
atomically writes the authoritative ledger entry or watermark owned by the
accepted accounting boundary, an immutable application entry with decision and
payload binding, the idempotency claim, and any durable publication intent.

Repeated application of the same decision and payload resolves to the same
entry. A different payload, stale decision, wrong ledger/scope, missing
authorization, or competing application fails closed. A transport timeout or
process crash yields unknown application knowledge and enters reconciliation;
it does not recreate the semantic decision or infer that the ledger changed.
Only the authoritative accounting successor can close the unknown state.

## Dispatch knowledge and external side effects

Each dispatch attempt is one of `not_dispatched`, `possibly_dispatched`, or
`dispatched`. This disposition describes dispatch knowledge, not semantic
operation success. Dispatch Reliability Authority alone writes the immutable
`DispatchDisposition`, normalized `CapabilityInvocationOutcome` or
`PlatformTechnicalOperationOutcome`, and any dispatch-scoped
`ReconciliationRecord`.

Normalized outcome is exactly `succeeded`, `failed`, `cancelled`, or `unknown`.
`unknown` is not failure and never permits blind retry of a possibly executed
non-idempotent side effect. A retry requires either proof that the prior attempt
was not dispatched, an external idempotency contract bound to the same exact
operation and payload, or one explicit reconciliation successor establishing a
safe next action. Conflicting transport success/failure evidence remains
unknown until the sole writer issues a successor.

Provider callback and poll evidence follows one direction:

```text
protected Provider observation
  -> Dispatch Reliability outcome
  -> BP02 semantic completion owner
```

The BP02 completion owner consumes exactly one current normalized outcome and
retains operation-completion authority. Delivery facts do not write completion,
eligibility, or dispatch outcome. Migration facts enter BP01 recovery and do
not rewrite the original operation outcome.

Cancel request, cancel acknowledgement, Provider cancellation, user stop,
disconnect, and revocation are different facts. A late success after cancel or
revocation is preserved as evidence and converged under current authorization,
usage, data-handling, and completion policy; it never restores eligibility or
widens authority.

## Resource lifecycle, Lease, fencing, and time

Resource Lifecycle Authority issues versioned lifecycle decisions for Worker,
Runtime, Sandbox, Provider session, and governed external resource identities.
Planning uses expected absence. Every activation, renewal, drain, revoke,
release, cleanup, destroy, and recovery successor binds the exact current
revision, authorization, scope, Binding, generation, and FencingToken.

A Lease grants only the exact bounded use represented by its unique current
positive decision. It does not grant business authorization, Capability
eligibility, capacity, Credential scope, or completion. Every protected write or
external operation presents the current generation and FencingToken; stale
writers are rejected even if their local clock, cached Lease, or transport
session appears valid.

Wall-clock timestamps are auditable observations, not a global order. Local
monotonic elapsed time may drive a timer observation only within one process
epoch. Clock skew, uncertainty, forward/backward jumps, process suspension,
late Heartbeat, and simultaneous expiry/renew are explicit inputs to a
LifecycleDecision. A timeout or wall-clock comparison alone cannot renew,
expire, release, revoke, or clean a resource. The authoritative successor plus
generation/CAS/fencing decides eligibility.

Cleanup and destruction have explicit `succeeded`, `failed`, or `unknown`
results and never fabricate absence. An unknown result prevents identity or
scope reuse until reconciliation produces a unique successor. Protected
Provider or workflow observations may support that decision but do not become
the lifecycle writer.

## Workspace-scoped allocation and enforcement

For member 02's single-use Workspace merge, Resource Lifecycle Authority selects
one stable resource-use authority key for the protected Workspace scope. Its
namespace claim, mapping to that exact Context authority/Workspace/boundary and
current disposition are authoritative facts, not caller-chosen config hashes.
Different subject/payload, Run, holder, Provider configuration or attempt cannot
select a new key to bypass that scope's revoked current decision. A genuine new
resource mapping requires an explicit authorized successor under that same
scoped authority, with old obligations/fencing reconciled before reuse. Unknown
cleanup or effects cannot become expected absence. This does not forbid unrelated
bounded leases for other scopes; it forbids treating them as this scope's lease.

The pending assignment proposes bounds; BP04 alone validates the selected key's
exact current predecessor (or authoritative absence), authenticates the owning
sources, and issues the lifecycle decision, holder Binding, generation and token.
The bounded use references the pending assignment, entire merge intent and exact
scope/actor/purpose/lineage. BP04's positive decision is technical allocation,
not BP01 activation, work admission or BP03 authorization. An orphan allocation
retains its cleanup/reconciliation obligation even if Context activation fails.

BP04 owns the technical holder Binding issued with that allocation. It binds the
holder's governed identity to the pending assignment's exact Run ownership,
Resource and protected scope, under the required BP03 authentication/credential
policy and the authenticated BP01 ownership source. The pending assignment
nominates the holder; it cannot self-issue this Binding. Actual use verifies the
authenticated submitting identity against the issued Binding at the protected
endpoint. A Binding grants bounded submission attribution, not proof of which
physical process ran the AgentRun, and grants no logical Workspace writer role.

After BP01 execution admission, BP04's one-use admission linearizes against its
own current Lease and revoke/drain/renew decisions. A nonpositive or stale Lease
admits no new use. An already admitted operation remains in-flight knowledge;
a later revocation cannot rewrite its history as never admitted. These two local
serialization points establish an order in each authority, not a shared global
clock or a multi-owner atomic snapshot.

The protected mutation endpoint must enforce the selected resource key, exact
holder-to-Run-ownership binding, generation/token and a monotonic scoped fencing
watermark at the actual effect boundary. Installing a fence and admitting/applying
an operation at that boundary must be ordered so that a fence acknowledgement
proves no previously fenced use can subsequently mutate that scope. An operation
that committed first remains a committed fact; an operation ordered after the
effective fence rejects. A delayed packet, replay, resumed process or second
endpoint cannot bypass that order. An admission checked in a coordinator followed
by an unchecked write is insufficient. If multiple physical endpoints can mutate
the scope, the enforced authority must cover all of them; a partial endpoint
acknowledgement cannot prove a scope-wide fence.

A negative lifecycle decision prohibits new Lease-use admissions immediately at
its own authority. It is distinct from acknowledgement that the physical boundary
has installed the fence and that every earlier admitted use is completed,
rejected or explicitly unresolved. Missing acknowledgement or an ambiguous
in-flight effect remains unknown, not proof that an old holder is quiescent.
Reconciliation preserves late actual success and current restrictions without
issuing a second operation or reviving old eligibility. BP01 confirm-suspend
still needs its complete required sets and checkpoint predicates.

Future Contract must encode and verify the per-owner admissions, authoritative
source/currentness authentication, exact scoped fence installation/acknowledgement,
ordering against actual mutation and replay/crash convergence. It may choose
transport/storage algorithms, but cannot replace these semantics with TTL,
cached journal validation, globally synchronized time or an implicit cross-owner
transaction. Architecture/package verification alone proves none of this physical
enforcement. A missing producer or unproved ordering blocks this write profile.

## Scoped cleanup executor, admission and protected effect

This finite profile retires the exact allocation-scoped governed resource or its
bounded execution access after a negative cleanup lifecycle decision. It creates
no business work. It cannot merge, reset, delete or otherwise mutate authoritative
Workspace content/head, reassign its writer, remap the resource key or activate a
new Lease. Any operation requiring those facts needs the corresponding owner's
separate accepted protocol and is outside this profile.

Resource Lifecycle Authority remains the sole writer under the existing stable
Workspace resource-use key. It issues a distinct CleanupExecutorBinding for one
immutable cleanup attempt and complete command. This Binding references the
original allocation/holder/Run ownership as causal provenance, and separately binds
the authenticated cleanup actor, governed protected endpoint and complete covered
resource scope, exact negative current lifecycle/Lease generation/token, and
current BP03 binding-creation authorization, authentication and policy sources.
It identifies a bounded executor/endpoint association, not a logical Workspace
writer or proof of the physical process that ran the original AgentRun. The former
holder Binding remains unchanged and confers no cleanup execution authority.

The finite route uses an existing governed cleanup Capability Port/Profile and
exact current Provider Binding/configuration, applicability and eligibility issued
by their BP02 owners (members03/09). Those exact references and payload/authorization
bounds are mandatory in Binding proposal/issuance, final effect authorization,
admission and every Dispatch Reliability attempt/disposition/outcome. This is the
existing ADR-BP04-003 field boundary; no not-applicable or unregistered private
endpoint branch is created. A governed service may supply the protected endpoint,
but its registration/configuration alone grants no effect authority.

The dependency order is existing cleanup attempt/current -> current BP03 decision
authorizing the proposed executor/endpoint Binding -> BP04-issued Binding -> final
current BP03 authorization for the bound cleanup effect -> BP04 cleanup admission.
Binding issuance and admission issuance are separate local BP04 transactions;
each commits its own fact, claim/idempotency and publication. Final BP03 effect
authorization occurs between them. A Binding whose later admission is denied,
interrupted or made stale remains non-executable technical knowledge; it grants
no effect and does not discharge the original orphan obligation. Source, policy,
route or resource-current drift requires fresh lawful evaluation at the later
stage. Each owner authenticates its exact inputs. No authority is issued from
its own proposed output or a hidden transaction spanning these authorities.

After final authorization, BP04 alone serializes one CleanupExecutionAdmission
against the same key's exact current cleanup lifecycle/negative Lease and the
issued cleanup Binding. Its local transaction records the unique admission claim
for the original cleanup attempt, exact command/executor/endpoint/source bounds,
idempotency disposition and durable publication intent. A new request identity,
changed payload or alternate configuration cannot obtain another admission for
that attempt. A negative ordinary Lease still admits no ordinary work/use; this
separately authorized cleanup admission grants only the stated retirement action.
No positive Lease, BP01 work admission or old eligibility is created. Stale,
conflicting, revoked, unresolvable or mismatched current inputs block admission.

BP04 Dispatch Reliability owns one dispatch attempt and its disposition/outcome
knowledge for that exact admission/cleanup attempt. Before any possible call it
commits the unique attempt claim, full command and authorization/binding bounds,
at least possibly-dispatched/unknown knowledge and durable publication intent.
A pending intent, scheduler check or admission alone does not prove a call occurred.
The finite profile permits one dispatch attempt: exact replay returns historical
knowledge and never calls again; changing identity, actor, endpoint or payload
cannot bypass its claim. A crash after the claim but before a provable call remains
possibly dispatched until protected evidence establishes otherwise. Response loss,
timeout and absent logs do not prove non-dispatch. This profile defines no resend;
a different retry profile needs separately accepted semantics and current authority.

The actual effect boundary authenticates the submitting cleanup actor and endpoint
against the exact issued Binding and verifies admission identity, command, resource
key/scope, current BP03 authority and current lifecycle/Lease generation/token.
Checking only at a coordinator followed by an unchecked effect is insufficient.
The boundary orders acceptance of this one admission and the effect against its
monotonic scoped fencing watermark, preventing delayed/replayed operations from
bypassing a later fence. Durable acceptance without provable application remains
explicit in-flight knowledge. Previously committed effects remain facts. An endpoint
name or installed watermark is not evidence that all endpoints capable of the
protected effect are covered; missing or partial coverage blocks the affected
write profile and cannot prove former-holder quiescence.

Admission, Dispatch Reliability and endpoint acceptance are distinct local
serialization points. Their exact causal bindings and recoverable unique claims
must be verified; no globally atomic read or cross-owner exactly-once effect is
implied. Late observations identify the original attempt and command, original
accepted fence, bound executor/endpoint, protected producer identity and policy,
source sequence and raw payload Digest. Authentication/handling and current
collection authority are verified independently of bytes. Transport acknowledgement,
endpoint acceptance and physical cleanup outcome remain different facts. Dispatch
Reliability owns dispatch knowledge; Resource Lifecycle alone issues the cleanup
reconciliation successor. Actual late success is retained without re-admission or
restoring permission. Unknown/conflicting effects retain orphan and reuse blocks;
a success observation alone does not prove absence, scope safety or completed
cleanup obligations. Original Workspace/Run/holder facts are not rewritten.

Until accepted Contract and applicable enforcement verification establish these
producers, authentication/currentness, durable claims and effect/fence ordering,
this architecture supplies no executable dispatch permission. Reference-model
inputs and Repository review cannot serve as that physical proof.

## Provider convergence, delivery, and migration

Callback and poll observations bind the exact operation, attempt, Provider
binding/configuration revision, callback endpoint/poll cursor, authentication,
payload Digest, source sequence, protected Provider identity, and observed
time. Duplicate observations are idempotent; different payloads conflict.
Pending-before-registration, overlap, loss, reordering, late arrival, and
cancel/revoke races remain explicit.

Physical `DeliveryAttempt` and `DeliveryReceipt` facts bind the exact Artifact
revision/Digest, recipient and destination, delivery purpose, authorization and
DataHandlingDecision, range/chunk identity, total length, resume cursor,
Backpressure/capacity inputs, and applicable FencingToken. Progress, partial,
and final observations are distinct. A final receipt proves only governed
physical delivery for the bound bytes; it cannot create Artifact identity,
delivery eligibility, operation completion, or authorization.

Large-Artifact delivery uses immutable chunk/range identity and canonical
content closure. Resume validates the exact Artifact, destination, prior receipt
chain, and expected next range. Duplicate, missing, overlapping, conflicting,
or out-of-order ranges do not produce a final receipt. Disconnect, capacity
exhaustion, cancellation, and cleanup failure remain explicit, and cleanup
cannot erase prior delivery facts.

A `ProviderMigrationDecision` binds source and target Provider bindings,
operation/resource/Artifact scope, authorization, Lease generation,
FencingToken, source cut, and recovery input. Its result is `succeeded`,
`failed`, or `unknown`. Only an exact succeeded result can enter BP01 recovery;
failed or unknown results carry no implied recoverable state. Duplicate or
unknown migration is reconciled without operating under both old and new
FencingTokens.

## Capacity authority

Capacity Authority issues immutable admission decisions and versioned
reservation lifecycle decisions. A request binds the exact subject, Tenant and
product lineage, Capability/Profile/Binding, resource class, region/failure
domain, priority/fairness class, all bucket identities and policy revisions,
requested quantity/duration, authorization, budget non-substitution reference,
and idempotency identity.

Multi-bucket reservation is atomic: all exact buckets reserve once or none do.
`allowed`, `denied`, and `unresolved` are distinct; only one unique current
allowed reservation can attach to one exact execution/resource identity.
Attach, renew, release, expire, and revoke use expected-current CAS. Duplicate
attach or release resolves idempotently; different payloads conflict. Expiry is
a lifecycle successor, not a timer side effect. Terminal release cannot erase
measured use or substitute for accounting.

Capacity never grants authorization, Capability eligibility, a Lease,
FencingToken, Budget availability, Provider success, or completion. A
`ReconciliationRecord` may explain mismatch but cannot directly change a bucket
or reservation. Backpressure and shedding are policy decisions with bounded
scope, fairness, and no silent cross-Tenant borrowing.

## Platform events and operability

`PlatformEvent` is an immutable append-only projection of an already-owned
source fact. The source fact owner remains authoritative for payload meaning;
Platform Event and Operability Authority owns event envelope policy, append,
sequence/cursor rules, gap representation, replay eligibility, and operational
procedures. Event publication never creates or repairs source state.

Sequences are unique and monotonic only within a declared stream identity.
Consumers bind stream, source cut, cursor, payload Digest, retention policy, and
projection version. Gaps, duplicates, reordering, replay, compaction, and
retention loss are explicit. A cursor or replay result does not become current
domain state.

Backup, restore, upgrade, configuration rotation, secret rotation, schema/data
migration, drain, rollback, and single-region failure-domain recovery require
explicit preconditions, immutable operation identity, source/target revision,
authorization, checkpoints, fencing, result, and reconciliation. A successful
tool exit or infrastructure health check is an observation, not proof that every
authority has converged. Unknown or partial outcomes block affected reuse and
promotion.

## Observability policy and telemetry non-authority

Observability Policy Authority issues versioned policy/profile decisions for
correlation, propagation, sampling, redaction, export, retention, and latency
attribution. Every observation producer owns only its own observation stream.
Trace/span/log/metric backend objects and external IDs are never Veronica
identity, state watermarks, authorization inputs, or technical-usage authority.

Vendor-neutral context propagation covers WorkOrder and AgentRun execution,
model and non-model Capability invocation, transformation, Sandbox/resource
lifecycle, long wait/resume, callback/poll, and Artifact delivery where
applicable. Causality may use parent/link semantics, but a missing or sampled
observation cannot change authoritative execution. Correlation binds governed
Veronica identities and exact boundaries; model-specific prompt, token, role,
or offering fields are optional projections, never universal prerequisites.

BP03R2 redaction, retention, and `no-export` decisions are consumed before
export. Export queueing, Backpressure, timeout, and backend failure are isolated
from authoritative execution. Telemetry may project authoritative
`TechnicalUsageEntry` facts and multidimensional usage, but telemetry loss,
duplication, sampling, delay, or aggregation cannot create, correct, settle, or
replace Technical Usage. Latency attribution distinguishes queued, admitted,
dispatched, Provider, wait/resume, delivery, and reconciliation intervals and
does not infer a global clock order.

## ReliabilityProfile and technology hypotheses

A `ReliabilityProfile` is a versioned policy subject issued only by Reliability
Profile Authority. It binds profile identity/revision/Digest, exact applicable
Capability/Profile/Binding, execution and resource classes, region/failure
domain, workload and data constraints, failure model, measurement window,
availability definition, RTO/RPO, queue/recovery/cleanup limits, capacity and
operability obligations, required fixtures, exact architecture/Contract inputs,
and policy. Initial and successor issuance follows the common current-head
discipline.

Evaluation is `satisfied`, `not_satisfied`, or `unknown`; unknown supplies no
positive applicability. Targets are candidates until future Contract and Gate
owners define executable evidence. ReliabilityProfile excludes model/task
quality, Artifact scenario correctness, business cost, product evaluation,
deployment approval, and production readiness, which remain later concerns.

Future TF00 may test these vendor-neutral, non-authoritative hypotheses only:

| Hypothesis | Required observation | Veto condition |
|---|---|---|
| T1 transaction plus Outbox/Inbox | atomic source+Outbox, response loss, duplicate delivery, attempt-before-final receipt, crash windows | mutable Outbox truth, indeterminate convergence, or required duplicate side effect |
| T2 durable wait/timer/resume/cancel/crash/migration | exportable platform watermarks across wait, skew, pause, cancel, crash and version migration | private workflow history must become authority or timing bypasses lifecycle/fencing |
| T3 streaming lifecycle | disconnect, stop, cancel, late usage, partial/final delivery and resume converge | cancellation boundary or late usage ownership cannot be proven, or resume duplicates effect |
| T4 unknown side effect | possibly-dispatched evidence and one reconciliation successor | blind retry is required to claim convergence |
| T5 Provider replaceability | two materially different implementations satisfy one minimal normalized boundary | private objects leak into platform facts or replacement is merely an endpoint/model-name switch |
| T6 Sandbox lifecycle | Lease, fencing, filesystem/network/Credential scope, destroy, reconnect and crash recovery | stale token operates, cleanup cannot be proven, or reconnect bypasses authorization |
| T7 vendor-neutral observability | cross-boundary correlation, wait/resume/callback, sampling, redaction/no-export, export isolation and one-way usage projection | model-specific fields are mandatory, export bypasses policy, failure changes execution, or telemetry becomes usage authority |

Each experiment must declare a bounded environment, comparison method,
expected observations, failure/veto conditions, stopping rule, cleanup, and
retained non-authoritative report. It may eliminate a candidate but cannot
select infrastructure, create architecture meaning, declare formal async
support, satisfy a Gate, or establish maturity.

PostgreSQL, durable workflow engines, object storage, Redis-like caches,
OpenTelemetry/OTLP, tracing/LLM-observability backends, and custom designs remain
candidates. Adoption requires later exact version, license, source,
supply-chain, security, upgrade/coexistence, data-governance, exit, and rollback
review. Application dependency locks belong to a later Application slice.

## Failure and adversarial obligations

At minimum, future Contract fixtures must cover:

- Outbox response loss, same/different Digest duplicate,
  crash-before-consumer-commit, commit-before-crash/response-loss, Inbox attempt
  without final receipt, and atomic
  consumer successor plus new Outbox;
- invalid dispatch disposition/outcome combinations, unknown side effect,
  competing observations, process restart, callback before pending persistence,
  poll overlap/loss, cancel/revoke followed by late result, and exactly one
  reconciliation successor;
- Lease A/B/C contention, expected-absence/current conflicts, stale generation
  and FencingToken, skew, clock jumps, paused process, late Heartbeat, and
  simultaneous expiry/renew;
- multi-bucket over-admission, denied watermarks, duplicate attach/release,
  expire during use, fairness isolation, terminal cleanup, and a reconciliation
  record that cannot mutate capacity;
- delivery disconnect, duplicate/reordered/overlapping chunk, resume mismatch,
  Backpressure, capacity exhaustion, cancellation, final-receipt conflict, and
  cleanup failure without second completion or Artifact authority;
- migration source/target/Binding/scope/Lease/fencing mismatch, duplicate,
  failed/unknown result, crash during recovery, and refusal of dual-token use;
- stream gap/replay/cursor mismatch, backup/restore and upgrade partial outcome,
  config/secret rotation overlap, and unknown operation reconciliation;
- correlation across execution, model and non-model Capability, transformation,
  Sandbox/resource, wait/resume/callback, and delivery; sampling, redaction,
  `no-export`, backend outage, export Backpressure, and proof that telemetry
  cannot alter authoritative state, audit, recording, events, or usage.

Every positive fixture has a negative, stale, conflicting, cross-lineage,
wrong-Digest, wrong-current-head, and multiply-current counterpart where
applicable. Any case that requires a second writer, implicit transaction, global
clock order, private implementation history, or telemetry authority fails the
architecture boundary.
