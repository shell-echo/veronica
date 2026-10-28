# CT32 finite dispatch encoding

## Inputs, ownership and limits

`Model(config, history=())` locks one operation and one exact payload for the
whole journal. Capability and platform technical families remain distinct; the
Capability family additionally admits an exact Transformation revision for the
real CT12 consumer adapter. Immutable references use CT07 kind/id/revision/Digest
records and admitted canonical JSON. IDs are case-sensitive NFC with no alias
resolution. Payload Digest and byte length refer to admitted canonical JSON bytes,
not Provider wire bytes. CT02 checks an exact Tenant-or-Principal scope and one
authenticated tenant Principal contracting within it. This includes CT12's
existing tenant-scoped Transformation without changing its operation identity.
Capability port/profile, Provider Binding/configuration, purpose, authorization,
safety, handling, eligibility and Lease remain separate references/predicates.

The config and each command are bounded by the admitted 64 KiB primitive limit.
One model admits 32 journal entries, four attempts, eight distinct observations
and 256 owned records. Each external guard cut has exactly the five declared
roles in declaration order. This is a finite validation profile, not a complete
unbounded Provider implementation. All manual Python launches require -I -S -B.
The launcher checks exact dependencies and accepted Blueprint bytes, with no Git
or network input. Catalog excerpts are derived views of the pinned package.

## Protected input premise

Guards and transport/Provider/control/delivery observations are protected owner
projections. Their issuer labels are checked but are not authentication. The host
must supply authentic, complete, current cuts; this candidate does not discover
new revocations, remote observations or omitted state. It does not claim CT09
checkpoint execution or full BP03 owner composition. An external idempotency
contract is likewise a protected Provider guarantee, bound to the exact operation,
payload Digest, Binding/configuration, stable key and validity interval. It is
not inferred from HTTP success, a caller-selected key or a delivery receipt.

Each guard binds the complete config Digest (including scope/actor and all fixed
references), exact command Digest and validity interval. Role/issuer, current
revision, canonical record Digest and Lease generation/token are checked. A
revision cannot be rebound, observed current revisions/time cannot regress and
a Lease generation cannot reuse a different fencing token. New generation does
not rewrite an old attempt's Lease. Missing/expired/stale/negative guards block
new attempts; knowledge ingestion may retain late evidence under negative guards.
Fresh positive inputs never arrive automatically from observations.

## Commands and immutable facts

Envelope: `request`, ordered `guards`, and Digest over config/request/guards.
Request: operation, idempotency, logical observation time `now`, expected current
outcome, attempt or null, and evidence record or null. The command Digest used by
guards excludes guards, preventing a cycle. No wall time supplies an outcome.

- `begin`: creates one immutable attempt with all fixed inputs, current predicate
  references and Lease. The initial disposition is conservatively
  `possibly_dispatched`, outcome `unknown`; recording an attempt is not a send.
- `observe`: retains protected evidence for a registered exact attempt and its
  original Lease. Transport may prove no-send, acceptance or response loss;
  Provider Convergence may report success/failure/cancellation. Control cancel
  request/ack, user stop, disconnect, revocation and delivery-final are retained
  independently and do not imply a terminal Provider result. Provider-private
  vocabulary mapping and pre-registration ingestion belong to later work.
- `reconcile`: consumes a protected governed resolution basis bound to the exact
  current unknown head, latest attempt and complete ordered observation cut,
  policy, reason, outcome/disposition and safe next action. This is a protected
  governance input of the same Dispatch Reliability Authority, not another
  semantic writer. It appends one BP04
  reconciliation successor and normalized outcome. It never writes BP02 facts.
  The resolution source is an explicit authoritative trust input, not an
  automatic inference from any observation or a caller's desired result.

The normalized `bp04-outcome` includes a family discriminator, all attempts,
per-attempt disposition references, full observation cut, previous outcome,
current predicates and optional reconciliation. Per-attempt dispositions retain
raw transport knowledge; an explicit reconciliation may resolve operation-wide
knowledge beyond those observations. Each reconciliation references the prior
head and its evidence, so those different levels remain inspectable.

Contradictory no-send/sent or Provider terminal observations stay unknown; no
last-write-wins rule applies. An accepted send plus response loss remains
`dispatched/unknown`. No-send proof yields `not_dispatched/failed`; response loss
alone never does. Distinct source kind/identity/sequence cannot be rebound.
Duplicate protected evidence does not create another normalized outcome.

Across attempts, no-send attempts can be excluded from side-effect aggregation;
any unresolved potentially dispatched attempt keeps the operation unknown.
Conflicting terminal results also keep it unknown. A governed resolution may
close that exact cut; any new evidence forces a fresh calculation and can reopen
unknown. Evidence is never deleted, including late results and usage implications.
CT32 does not recognize, quantify or finalize usage.

## Retry, currentness and recovery

A new attempt requires fresh positive guards and either no previous dispatch,
a currently valid external idempotency guarantee for the fixed operation/payload,
or an explicit current reconciliation successor permitting retry. A known success
cannot be retried. When configured, the external contract must cover every
attempt, including the first; a later guarantee cannot retroactively protect an
earlier send outside its validity interval. A reconciliation retry permission is consumed by advancing
current outcome; a stale predecessor cannot reuse it. Provider/configuration or
logical operation switching requires another separately governed operation and
cannot erase this model's unknown effects.

Commands stage facts, heads, evidence indexes, guard high-watermarks, idempotency
results and journal together. Pre-commit fault changes nothing; post-commit
response loss preserves the committed state. There is no physical send in either
fault hook. Exact command retries return historical references with all grant
flags false; they do not validate new consumption or promote currentness.
Changed bytes under the same command identity fail. Restart replays the complete
bounded journal; every public state read/action checks typed reconstruction of
facts, caches and indexes first. Corruption is rejected, not repaired. A coherent
replacement of the protected entire input journal is outside this trust model.

## Directed CT12 composition

`transport()` exports the complete ordered observation-bearing outcome history
as CT12 transport rows, with original `bp04-outcome` and protected-observation
references. Empty initial attempts have no fabricated external evidence and
cannot be exported until an observation exists. Transport revisions are their
own contiguous projection history; source outcomes retain their original exact
revisions. `verify_transport(envelope)` requires byte-equivalent ordered rows,
current pointer and operation, including the genuine owning source decision.

Use `transformation(actual_ct12_model, envelope)` for directed consumption. It
verifies the protected BP04 source and fixed intent, scope, actor, purpose,
Capability surface and selected Provider configuration, then calls the unchanged
BP02 `decide` or `consume` API. The models have distinct transactions and writers.
Known negative CT32 guards block the directed adapter. CT12 independently checks
current BP03/Provider inputs, exact required Artifact outputs and its own current
revision/completion. Unknown cannot become completed; success alone is
insufficient. A changed BP04 head invalidates an older completion's transport.
The adapter does not promise generic BP02 completion, dispatch or a real grant.

## Remaining boundaries

No durable database, concurrency/process crash proof, Provider transport or raw
callback authentication, production clock/lifecycle owner, external-idempotency
negotiation, automatic cancellation, usage settlement, physical delivery,
Application implementation or platform Gate is supplied. F07.4 resource lifecycle
and later Provider convergence/other composition remain separately planned work.
