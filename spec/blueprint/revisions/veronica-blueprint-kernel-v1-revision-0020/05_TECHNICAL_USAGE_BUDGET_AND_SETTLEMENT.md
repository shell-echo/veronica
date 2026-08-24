# Technical Usage, Budget, and Settlement Boundary

## Revision content and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0020`. It defines the BP03R1 technical
accounting boundary without asserting lifecycle status. It does not define a
Contract schema, storage engine, billing product, commercial price, invoice,
payment, tax rule, Gate result, or production maturity.

BusinessApplication commercial facts and Veronica platform technical accounting
are separate authorities. A commercial entitlement, balance, order, price,
invoice, payment, refund, or settlement decision cannot create or alter a
Veronica TechnicalUsage or Budget fact. A Veronica usage, Budget, closure, or
finalization fact cannot create or alter a BusinessApplication commercial fact.

## Accounting authority map

| Fact family | Unique semantic authority | Directed consumers | Non-authorities |
|---|---|---|---|
| technical-operation accounting projection and source observation registration | BP03R1 Usage Accounting Authority | usage recognition; BP04 reconciliation | BP01 execution authority, Provider invoice, callback, telemetry, RuntimeRecording, Audit |
| usage recognition and adjustment decisions | BP03R1 Usage Accounting Authority | BP04 Entry and watermark application; settlement closure | BP04 retry worker, Provider, telemetry, BusinessApplication billing |
| Budget authorization and adjustment decisions | BP03R1 Budget Accounting Authority | BP01 dispatch predicate; BP04 ledger application and capacity consumer | commercial entitlement, capacity reservation, operation authorization |
| settlement closure, reopen, finalization, and no-usage decisions | BP03R1 Settlement Accounting Authority | BusinessApplication evidence Adapter; BP04 reconciliation; BP05 evaluation | invoice, payment, telemetry, Audit, wall-clock expiry |
| reliable Entry and current-watermark application | BP04 Accounting Application Executor | authoritative ledgers and reconciliation | BP03R1 semantic decision producer; Provider; telemetry |

The three BP03R1 logical authorities may share one implementation component, but
their fact identities, idempotency namespaces, current watermarks, transaction
reasons, and authorization checks remain distinguishable. Deployment topology
never merges authority.

## Shared identity and lineage

Every BP03R1 request, decision, Entry authorization, and settlement fact binds:

- exact BusinessApplication, ClientApplication, Tenant, and Principal or service
  Principal lineage;
- exact WorkOrder, AgentRun, operation, and applicable parent or source cut;
- exact Capability Port/Profile and, when applicable, Provider, external-service,
  and Binding references;
- exact scope, dimension, unit, quantity or amount representation, policy or
  source revision, authorization inputs, reason, idempotency identity, payload
  Digest, and expected-current or expected-absence condition;
- an immutable decision identity, outcome, creation authority, and causal
  predecessor set.

Missing, unknown, stale, conflicting, cross-lineage, cross-scope, widened, or
unresolvable input fails closed. Equal labels, values, Provider identifiers,
invoice lines, or telemetry attributes never merge platform identities.

Dimensions and units are explicit, versioned semantic identities. Unit equality
is not inferred from a display label. Conversion, aggregation, or comparison
requires a current accepted normalization rule that preserves source values,
rounding semantics, precision, and lineage. If no such rule exists, the affected
decision is `unresolved`; a model-token dimension is one optional dimension and
does not define the TechnicalUsage model.

## Platform technical operation and source observation

`PlatformTechnicalOperation` is the immutable BP03R1 accounting projection of
one exact authorized technical operation. BP01 remains authority for execution
identity and state. The projection binds the operation authorization,
actor, lineage, WorkOrder/AgentRun, Capability and applicable Binding, purpose,
attempt or dispatch reference, start or source cut, and an expected-current
Accounting Authority reference. It is not proof that dispatch occurred,
succeeded, incurred usage, consumed Budget, or reached a terminal state.

`TechnicalUsageSourceObservation` is immutable protected evidence about one
operation. It binds a non-recycled source identity, source class, issuer or
collector identity, source revision, observation cut, received cut, raw protected
reference or Digest, dimension/unit candidates, quantity candidate, provenance,
and duplicate/conflict keys. The raw payload may remain behind a protected
reference. Source registration does not recognize usage.

Provider callbacks, Provider invoices, SDK counters, model token reports,
runtime measurements, telemetry, RuntimeRecording, Audit, and operator reports
are observations only. Their absence does not prove zero; their presence does
not create authoritative usage. Conflicting sources remain distinct and require
an explicit decision rather than last-write-wins selection.

## Usage recognition and Entry application

Only BP03R1 Usage Accounting Authority issues a
`TechnicalUsageRecognitionDecision`. Its exact outcome is `allowed`, `denied`,
or `unresolved`. An `allowed` decision authorizes one original
`TechnicalUsageEntry`; `denied` and `unresolved` authorize no Entry and advance
no authoritative usage watermark.

The decision binds the exact PlatformTechnicalOperation, source observation set,
lineage, scope, dimension, unit, recognized quantity, occurrence and source cut,
normalization rule revision when used, operation-commitment knowledge,
authorization, reason, idempotency identity, payload Digest, and expected
absence of the original Entry. A same-idempotency same-payload replay resolves
to the same decision. The same idempotency identity with a different payload,
or a second incompatible original for the same semantic occurrence, fails
closed.

BP04 is the Accounting Application Executor for an accepted `allowed` decision.
It atomically persists the exact immutable TechnicalUsageEntry, the idempotency
claim, and the applicable current application watermark, or persists none of
them. A retry resolves to the same Entry. Timeout, crash, partial visibility, or
unknown application state enters BP04 reconciliation and cannot cause BP03R1 to
issue a replacement semantic decision, infer zero, or authorize a duplicate
Entry.

An Entry contains the exact decision reference and Digest, operation/source
references, lineage, scope, dimension/unit, signed quantity representation,
occurrence/source cut, Entry kind, causal predecessor when required, and
application identity. Storage position, database sequence, Provider line item,
telemetry timestamp, or wall-clock arrival order is not semantic currentness.

## Usage correction and reversal

Only BP03R1 Usage Accounting Authority issues a
`TechnicalUsageAdjustmentDecision`. Its outcome is `allowed`, `denied`, or
`unresolved`; only `allowed` authorizes one correction or reversal Entry.

An adjustment binds the exact target Entry and current causal head, original
source or governed correction source, same lineage/scope/dimension/unit,
adjustment kind, signed delta or reversal quantity, reason, authorization,
idempotency identity, payload Digest, and expected-current predecessor. It never
edits or deletes an earlier Entry.

Original, correction, and reversal Entries form strict backward acyclic links.
Every correction or reversal has one existing legal predecessor in the same
ledger lineage. A reversal cannot exceed the currently unreversed applicable
quantity. Cross-scope, cross-dimension, cross-unit, cross-lineage, cycle,
forward-reference, missing predecessor, over-reversal, conflicting concurrent
head, and same-idempotency different-payload requests fail closed.

An observation that arrives late but has no earlier recognized Entry is not an
adjustment. After an authorized reopen, it follows the original recognition
path and may create one late-original Entry. It must not invent a predecessor or
be mislabeled as correction. If an earlier Entry exists, the applicable
correction or reversal path is used instead. Arrival time alone does not select
the Entry kind.

## Budget authority and separation

Commercial entitlement or balance, `BudgetPolicyRevision`, `BudgetAccountRef`,
`BudgetAuthorizationDecision`, `BudgetTransitionDecision`, Budget ledger Entries, BP04 capacity policy and
reservation, and BP03 operation authorization are distinct facts and
authorities. Passing any one predicate does not pass another.

A Budget policy and account bind a non-recycled identity, product lineage,
governed scope, supported dimensions/units, limit semantics, validity,
supersession and revocation relation, and current watermark. A Budget reference
grants no funds and a displayed balance is not an authorization.

Only BP03R1 Budget Accounting Authority issues a
`BudgetAuthorizationDecision` with outcome `authorized`, `denied`, or
`unresolved`. An authorized decision binds exact actor, lineage,
WorkOrder/AgentRun/operation, Budget account and policy revision, scope,
dimension/unit, maximum amount, validity or governed deadline, current BP03
operation authorization, reason, idempotency identity, payload Digest, and
expected-current Budget head. It authorizes only its exact non-expanding Budget
reservation decision; it does not authorize dispatch, capacity, Credential,
commercial settlement, or execution success.

Only BP03R1 Budget Accounting Authority issues a `BudgetTransitionDecision`
with exact transition kind `reserve`, `consume`, or `release` and outcome
`allowed`, `denied`, or `unresolved`. It binds the exact authorization decision
or current reservation, amount, scope, dimension/unit, operation, proof or
source cut, reason, idempotency, payload Digest, and expected-current
predecessor. Only `allowed` authorizes the corresponding immutable successor
Entry. BP04 applies the Entry, idempotency claim, and current Budget watermark
atomically or not at all. At most one competitor can consume or release the
final current reservation head.

Successful dispatch does not by itself prove a Budget consumption amount, and
timeout or unknown dispatch does not permit release. A release requires one
explicit current release-kind BudgetTransitionDecision based on proof that the
governed consumption cannot occur, or an accepted reconciliation result under a
future BP04 boundary.
Unknown remains unavailable; retries cannot restore, widen, or double-spend it.

Only BP03R1 Budget Accounting Authority issues a
`BudgetLedgerAdjustmentDecision`. It binds exact account, target Entry and
current head, same lineage/scope/dimension/unit, adjustment kind and amount,
source, reason, authorization, idempotency, payload Digest, and expected-current.
Only `allowed` authorizes an append-only correction or reversal Entry. It cannot
rewrite history, cross an account or unit, over-release, over-reverse, create a
commercial balance, or derive authority from BP04 capacity.

## Settlement scope, closure, and finalization

`SettlementScopeRevision` identifies one platform technical-accounting closure
scope. It binds exact product lineage, governed WorkOrder/AgentRun/operation
closure, included usage and Budget dimensions, source classes, applicable
waiting and late-observation policy revisions, and supersession relation. It is
not a BusinessApplication invoice or payment scope.

`SettlementClosureRequest` proposes an exact closure cut. Only BP03R1 Settlement
Accounting Authority issues a `SettlementClosureDecision` with outcome
`closed`, `denied`, or `unresolved`. A closed decision binds exact scope revision,
operation and dispatch closure cut, usage and Budget application watermarks,
source and reconciliation watermarks, waiting-window evaluation, outstanding
unknown set, reason, idempotency, payload Digest, and expected-current closure
head.

Pending, unknown, or possibly-dispatched operations; missing required sources;
unapplied accepted recognition or adjustment decisions; unresolved application
state; duplicate or conflicting observations; open Budget reservations; or a
reconciliation gap prevents closure. A clock or waiting-window expiry cannot
convert any of them into zero or closed.

Only BP03R1 Settlement Accounting Authority issues a
`SettlementReopenDecision`. It binds the exact closed predecessor, new late or
corrected evidence, current policy applicability, reason, idempotency, payload
Digest, and expected-current. Reopen is an immutable successor and never erases
the prior closure. Only an `opened` outcome permits new applicable original,
correction, reversal, Budget, and subsequent closure successors; `denied` or
`unresolved` changes no ledger or closure watermark.

`UsageFinalizationDecision` is separate from closure and has exact outcome
`finalized`, `denied`, or `unresolved`. Only outcome `finalized`
under the exact current closed successor, fully applied usage/Budget watermarks,
closed source and dispatch cuts, and no reconciliation gap creates a finalization
fact. A later observation cannot mutate it; policy must explicitly deny,
preserve unresolved, or authorize a reopen successor where compatible.

`NoUsageAttestationDecision` is also separate and has exact outcome `attested`,
`denied`, or `unresolved`. Outcome `attested` requires an
exact scope whose required operations and sources are closed, no usage decision
or Entry is pending or unapplied, no dispatch is possibly committed, no Budget
consumption remains unresolved, and the current closed cut proves absence under
the accepted policy. Missing telemetry, a Provider zero, an empty query result,
timeout, waiting-window expiry, Audit text, or operator assertion never proves
no usage.

## BusinessApplication evidence boundary

Veronica may expose project-owned references to finalized technical usage,
Budget, closure, reopen, or no-usage decisions through a governed Adapter. The
Adapter preserves exact revision, lineage, scope, dimension/unit, source cut,
decision, Entry and watermark references, and unresolved status. It does not
translate them into price, currency, tax, invoice, payment, refund, entitlement,
or commercial settlement facts without a separately governed
BusinessApplication decision.

A BusinessApplication may reject or defer its own settlement using this evidence,
but it cannot write back a Veronica Entry or watermark. Equal external invoice
values or Provider usage do not override the platform accounting chain.

## BP04 directed application and reconciliation boundary

BP03R1 owns semantic decisions; BP04 owns reliable application. For every
accepted BP03R1 decision, BP04 must define a single A-path transaction that
atomically creates the exact authorized Entry or successor, binds the
idempotency claim, and advances the applicable current watermark. B-path durable
intent and C-path attempt/receipt/reconciliation facts remain distinct from the
semantic decision and Entry.

BP04 may classify an application as applied, not applied, or unresolved using
accepted reliability rules. It may retry or converge the same decision. It may
not change quantity, amount, unit, scope, Entry kind, causal predecessor,
closure outcome, or no-usage meaning; issue a replacement adjustment; restore a
Budget head; or infer zero from absence. If reliable application cannot preserve
the accepted decision exactly, the affected operation, closure, or finalization
remains blocked and a new Blueprint successor is required.

Capacity remains BP04-owned and separate. Capacity admission, reservation,
release, fairness, backpressure, or degradation cannot create or alter Budget,
usage, operation authorization, commercial entitlement, or settlement. A Budget
denial does not become a capacity denial fact, and a capacity release does not
release Budget.

## Required failure obligations

| Case | Required result |
|---|---|
| Same source and payload are observed twice | Resolve to the same recognition result and at most one Entry. |
| Same idempotency identity carries a different payload | Reject and preserve the current head. |
| Provider and runtime report conflicting quantities | Preserve both observations; recognition remains explicit and may be unresolved. |
| Source scope, dimension, unit, lineage, or operation differs | Reject cross-boundary recognition or adjustment. |
| Correction references no predecessor or creates a cycle | Reject; never invent or reorder lineage. |
| Reversal exceeds the unreversed quantity | Reject and preserve prior Entries. |
| Valid late observation has no earlier Entry | Require reopen when applicable, then use late-original recognition without a fabricated predecessor. |
| Two Budget reservations race for the final amount | At most one expected-current successor is authorized and applied. |
| Dispatch commitment or Budget consumption is unknown | Keep the reservation unavailable; do not release or infer consumption. |
| BP04 capacity is available but Budget is denied | Dispatchability remains denied; capacity grants no Budget. |
| Waiting window expires with a possibly-dispatched operation | Keep closure and no-usage unresolved. |
| Accepted usage decision is not known applied | Block closure/finalization until BP04 reconciliation converges. |
| Late usage arrives after closure | Preserve the closure; require an explicit reopen decision before a new applicable Entry. |
| Telemetry or Provider reports zero | Observation only; it cannot attest no usage. |
| BusinessApplication supplies an invoice correction | Treat it as external evidence; it cannot rewrite platform Entries. |

## Deferred concerns and non-goals

BP03R2 owns data classification, Conversation/Memory governance, retention,
deletion, export, and telemetry data-policy constraints. BP03R3 owns untrusted
content, Skill safety, multimedia, and Artifact security predicates. BP04 owns
storage topology, transactions, outbox/inbox, retry, reconciliation, capacity,
operability, and observability reliability. BP05 owns Witness and evaluation
applicability.

This revision does not choose a billing framework, database, ledger technology,
currency library, telemetry backend, Provider SDK, pricing engine, or commercial
system. It does not define currency conversion, tax, invoice, payment, refund,
pricing, accounting compliance, financial correctness, Contract conformance,
deployment qualification, or production readiness.

## Acceptance obligations

A later acceptance decision for this exact revision must fail closed unless all
of the following are true:

1. Technical operation, source observation, recognition/adjustment decision,
   Entry, and application watermark identities remain distinct.
2. Original, correction, reversal, and late-original paths preserve strict
   causal lineage without cycles, over-reversal, or fabricated predecessors.
3. Budget remains separate from commercial entitlement, capacity, operation
   authorization, and Credential, with no double-spend or permissive unknown
   release path.
4. Closure, reopen, finalization, and no-usage are distinct immutable decisions;
   pending, unknown, possibly-dispatched, or unapplied work blocks false zero.
5. BP04 can reliably apply accepted decisions without becoming their semantic
   writer or changing quantity, unit, scope, Entry kind, predecessor, or outcome.
6. BusinessApplication evidence consumption remains directed and cannot write
   back platform accounting facts.
7. Provider, telemetry, RuntimeRecording, Audit, operator, clock, and empty-query
   observations remain non-authoritative.
8. No Contract, implementation, technology selection, financial-correctness,
   Gate, Evidence, or maturity claim is inferred from this Blueprint Candidate.
