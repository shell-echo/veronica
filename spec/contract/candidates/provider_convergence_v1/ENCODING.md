# CT34 finite Provider convergence encoding

## Authority and finite profile

Provider Convergence Authority writes its protected observations, delivery facts
and migration decisions. `Model(config,history=())` binds one exact existing CT32
operation/actor/scope/Provider/configuration, one ArtifactRevision and recipient/
destination/purpose, one delivery attempt, and one source-to-target migration.
The actual CT32 constructor checks the existing CT02 lineage and contraction.
Every emitted fact binds the entire immutable config Digest and applicable named
references. Byte equality never creates Artifact identity or merges scope.

Inputs from BP03, Artifact, Capacity, Resource Lifecycle and protected runtimes
are explicit authenticity, completeness and currentness premises. Issuer labels
are not signatures. Full owner composition, durable storage and global fencing
are not proven. Five command-bound guards are ordered handling, authorization,
eligibility, capacity, Lease; authorization must reference handling, never reverse
that direction. Guards cannot regress revisions or rebind exact reference bytes.
Lease generation cannot regress or change token at the same generation. Capacity
availability and backpressure remain independent predicates, not Budget.

Config/envelopes retain the primitive 64 KiB bound. Content is 1–4096 synthetic
bytes, with 1–8 immutable positive contiguous ranges; empty content is outside
this profile. Each range has its own identity, bounds and raw SHA-256 Digest.
The full content Digest/length and complete ordered range partition must match.
There are at most three registered dispatch attempts, sixteen observations per
channel family, forty-eight committed commands and 256 owned records.

## Transaction, replay and references

All refs use the pinned CT07 canonical record encoding and bind kind/id/revision/
Digest. Requests bind action, exact expected command head, idempotency and complete
action data. Guards bind the complete config and request. A mutation stages all
facts, indexes, current pointers, publication intent and cached response together.
Before-commit failure changes neither state nor history; after-commit response loss
retains the committed response. Exact live retries return historical references
with all grant flags false; changed payload under one idempotency identity fails.
Restoration requires one journal event per distinct command, rejecting duplicated
persisted retries. Every public action/read performs full typed reconstruction;
corruption fails rather than being repaired. A coherently replaced protected
journal is outside the source-integrity premise. No real durable transaction or
publication is performed.

## Protected Provider observations and CT32

Observations bind operation, attempt, Provider Binding/configuration, protected
Provider identity, callback endpoint or poll cursor, authentication reference,
source sequence, raw payload Digest, observed time and terminal signal. A callback
may precede registration; it remains pending and cannot be forwarded until its
exact attempt exists in the dispatch owner. Sequence gaps/reordering are explicit
observations, not fabricated missing outcomes. Wall time is never a global order.

The same complete protected payload is one observation, including a repeated
wrapper under a new identity. Distinct payloads remain immutable observations;
exact reference byte rebinding rejects. Different raw payloads or signals for one
attempt produce a conflict. Callback/poll overlap cannot silently select a winner.
For one channel/Provider identity/sequence, any distinct complete payload is a
source conflict, including changed time/authentication or reuse across attempts;
every affected attempt is blocked from projection. New wrappers of an identical
complete payload remain idempotent.
Cancel/revoke can make guards negative while protected late evidence is retained.

`register(consumer,envelope)` compares the exact real CT32 attempt record.
`dispatch_observation(consumer,ref)` reconstructs a narrow CT32 observation from
its complete CT34 source; `dispatch(consumer,envelope,ref)` compares it byte-for-
byte and calls actual CT32 apply. CT32 alone owns outcomes. A conflicting complete
source cut blocks this adapter: CT32's current reducer cannot represent every
same-signal payload conflict, so CT34 does not invent a false terminal signal.
The conflict and both sources remain available for Dispatch-owned convergence.
An earlier forwarded result is historical, not proof that a later CT34 cut is
conflict-free. CT32 history alone cannot prove complete CT34 provenance.

## Delivery and receipts

`start_delivery(artifact_owner,prerequisite,envelope)` binds the actual CT11
ArtifactRevision Digest/length, scope/actor, recipient, destination and purpose,
checks the exact current eligibility and fresh BP03 prerequisite chain using
CT11's unchanged consume API, then applies the BP04 command. The finite direct
apply API instead assumes complete current protected projections. A receipt is
never a replacement for Artifact eligibility or authorization.

Start requires positive guards and capacity for the first range. The immutable
attempt binds exact content/range plan, eligibility, current guard references
and fence. Protected delivery observations bind this attempt, the exact Artifact,
recipient/destination/purpose, total Digest/length, historical attempt fence,
source/sequence, range/content, prior receipt and resume cursor. Progress retains
evidence without advancing the receipt chain. Partial/final byte observations
can append a partial receipt only for the exact next range and predecessor; the
raw bytes and range Digest must match the fixed canonical content. Each partial
receipt records both the original attempt predicates and the current observation
boundary predicates, including negative predicates on late evidence; neither
set authorizes further use by being recorded.

Duplicate complete observations are idempotent. Duplicate-conflicting source
sequences, repeated ranges under different observations, overlap, missing-range
jumps, reordering, wrong cursor or conflicting bytes are retained but dirty the
closure, preventing final receipt. Wrong outer Artifact/destination/attempt/fence
bindings reject atomically. A final observation before the last range is retained
as conflicting evidence and does not advance the receipt chain. This finite profile
does not automatically repair a
dirty chain or allocate another attempt; explicit larger reconciliation profiles
remain future work. No false clean result is emitted.

A close command needs all ranges, the last bound final byte observation, exact
prior receipt/cursor, the current same fence and positive predicates, with no
pause, cancellation, cleanup failure or conflict. It appends one final receipt
bound to the entire chain. A final receipt is only historical governed physical
byte-delivery evidence. Every returned grant flag, including actual
`physical_delivery`, remains false because no real delivery occurs here.
Late conflicting observations preserve the final record but invalidate its
current closure predicate.

Disconnect or capacity exhaustion pauses continuation. Resume rechecks all
predicates, capacity for the next exact range, prior chain/cursor and same fence.
Backpressure and unknown/negative capacity block new continuation. Cancellation
or revocation is irreversible in this profile. Final bytes arriving afterwards
remain observations/partial receipts and cannot create a final receipt or revive
eligibility. Cleanup failure preserves all facts and blocks resume/close; a
protected cleanup success alone does not resume delivery or prove absence.
Each control observation binds `previous`, the exact accepted control head (null
only initially). This is a protected causal-currentness premise, not wall time.
Old control evidence under a fresh command or wrapper rejects atomically; an
exact original command retry is historical and cannot undo later control state.

## Migration, fencing and recovery-input boundary

Begin consumes the exact source fence and positive current predicates, then
records a migration attempt and unknown decision. Both finite source and target
route predicates are blocked while migration is unknown/failed. Observations
bind the exact attempt/config, source fence, target Provider and protected raw
result; source/target/scope/resource/Artifact/recovery-input mismatches cannot
be smuggled through a different config or reference Digest.

Reconciliation binds the exact command head and complete migration observation
cut. Succeeded/failed must be present in that cut; conflicting observations need
an explicit Provider Convergence decision, never automatic last-write-wins.
Success additionally consumes a protected Resource Lifecycle handoff: the exact
old source is retired, target Lease reference differs, generation is greater and
token differs, and the current guard presents that exact target fence. A stale
source token cannot produce a successful migration. CT34 does not issue Lease or
revoke a global token itself; the handoff is a protected upstream premise, not a
claimed CT33 composition.

Only a current success on the unchanged observation cut with current positive
guards allows the exact target route predicate. The source route stays blocked.
Before migration the source route likewise requires all five current positive
guards. Both routing and recovery predicates include absence of backpressure;
they do not reserve or allocate capacity. Delivery separately checks the byte
quantity needed for the next range.
A later effect observation invalidates that success until explicit reconciliation.
`recovery_input(decision)` requires the exact unique current successful decision
and returns all binding fields as a candidate; every BP01/recovery grant remains
false. Unknown/failed/stale decisions do not produce recoverable target state.

CT07 has distinct older `binding`/`lease`/`fencing` reference types, whereas this
profile uses current `provider-binding` and `resource-lease` plus token. There is
no invented mapping, direct CT07 injection or CT06 continuation. Full BP01 recovery
transaction composition requires its own accepted mapping and later slice.

## Continuation

No physical transport, external migration, authentication, global token registry,
real concurrency or durability is tested. F07.6 capacity reservation/fairness is
next under member08 and ADR-BP04-006-R1. Full Contract and Application remain open.
