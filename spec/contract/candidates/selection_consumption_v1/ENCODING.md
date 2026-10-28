# CT65 finite selection, Context and dispatch encoding

## Typed inputs and non-circular correspondence

`Model(selection,offerings,providers,source,operation,payload,history=())` owns one
actual CT42 Selection, one actual Offering journal, exactly two actual CT40 Provider
journals and two distinct fixed CT32 target journals. Selection initial history
contains policy only; no initial dispatch or preselected receipt bypasses the
guarded entry. The profile covers one authenticated Principal, immutable full
Context source cut, semantic provider-operation and canonical dict payload.

Protected source is exactly database/cut/precedence/entries/capacity_unit. Only
source/cut/precedence records are admitted. Current full source/cut closure,
complete Principal lineage of every source/cut record (including derivation parents),
model-consume precedence and full-retention partition
are checked. No omissions, automatic pruning or implicit source transformations
are admitted. Independently supplied measured/allocated bounds must hold; required
capacity equals their allocation sum. Measurement correctness/quality/authenticity
remain BP01 premises. An opaque capacity-unit ref maps to a domain-separated unit
string without inferring physical units or tokens.

The domain-separated `context-source-cut` commits full pre-selection source,
semantic operation and payload Digest. It includes no future selection/Context.
CT42 requires that exact source cut, operation, payload, capacity and model role.
Its context guard states structural feasibility and input correspondence; it does
not assert target-specific Context consumption. Independent authorization,
constraints, lifecycle and other native CT42 guards remain unchanged inputs.

After a real current selected decision, the projection preserves the entire
ModelOffering, configuration and requirement association. It maps model-offering
and provider-binding to distinct CT07 offering/binding encodings. Provider-operation
and provider-configuration separately map to CT32 capability-invocation/configuration.
Original references are retained rather than relabeled; output representation,
usage dimensions, exact Port/Profile, role and configuration remain in the association
even though CT07 target uses a smaller native shape. Both dispatch slots use the
same canonical semantic payload, not target-specific physical serialization.

Native CT42/CT40 input-authority aliases deliberately have different Digests at
the same kind/id/revision. They are local candidate encodings, retained unchanged
and checked by their respective native authority validators. Only this alias kind
is excluded from the composite cross-candidate rebinding ledger. All actual fact
references remain bound. No shared authority registry or trust is inferred.

## Current choice and BP01 application

Every fresh CT42 selection entry supplies the exact current Offering journal and
latest actual Provider consumption proofs. Derived context/reconciliation guard
refs bind the full source and all native dispatch journals. The qualification
captures current source, Offering/Provider journal cuts, both dispatch heads and
time. Native selection retains its policy, complete candidate universe,
measurements, ordering and independent owner predicates. No-match/unresolved does
not revive an earlier selected decision, even though native last_selected preserves
its historic causal predecessor.

`prepare_context(now)` requires current selected policy/Offering/Provider and all
matching cuts, unexpired selection guards/measurements and safe prior effects.
It constructs a new native CT07 target/Context at a stable identity with increasing
revision, exact selected input representation/model maximum, full original source
and exact capacity unit. Older generated rows remain historical, with only the
new pair current. There is no CT07 native commit API; the wrapper owns BP01 application.

The context event supplies outer idempotency/expected/now/envelope/qualification.
It must contain the exact prepared database/request and unique current predicates
with exact owner/request/dependencies/upstream closure. Only target-selection is
recomputed from the real selected decision. Native capacity-measurement, quality,
non-expansion, handling, authorization and other predicates remain independent
protected inputs. Actual CT07 validation precedes BP01 application/current-head
and untransported publication-intent commit in one detached stage. A selection
commit survives later Context refusal. Valid observed negative/conflicting Context
predicates disqualify that selection's Context; omission or stale permit cannot
revive it. A separately issued new selection requires fresh predicates.
Exact source/target and independent predicate-chain verification reserves the
proposal's immutable version, including negative/conflicting proposals. It does
not advance the applied Context head or publish. A later separately selected
target can therefore use a fresh version without rebinding the refused proposal.

## Complete dispatch knowledge and guarded attempt

The effect boundary is computed from both actual CT32 target journals, including
every attempt/observation and current aggregate. No attempts or all current
not_dispatched/failed outcomes can support known-not-dispatched; an exact current
governed reconciliation in the latter set supports reconciled-no-effect. Unknown,
dispatched/possibly-dispatched, conflicting, expired proof or same-target retry
never proves cross-target absence. A late observation is admitted even when new
use is denied; it changes the native head and invalidates the old selection cut.
Native CT42 pending-effect discipline is retained, including its requirement for
governed reconciliation after a possibly-dispatched observation.

`dispatch_cut(slot,now)` requires a fresh current choice and that selection's
successfully applied Context. The derived CT32 eligibility guard commits this
condition; all native independent authorization/safety/handling and Lease/fencing
guards are required separately. Final authorization retains applicable
grant/policy/credential/accounting duties. Native CT32 applies the actual attempt
metadata with its own current head, exact operation/Provider/configuration,
Port/Profile, actor/scope, semantic payload Digest/length and Lease. A valid observed
independent begin denial remains adverse knowledge for that target in this fixed
profile. Observe/reconcile never need a fresh use cut and grant no attempt.
The managed eligibility projection retains its own validated issued reference
head even when native BP04 refuses. A later proof advances that projection's
revision instead of reusing the immutable reference from B; independent issuers
advance their own proof revisions separately. Historical B replay advances neither
head nor attempt. This observation does not commit BP04 guards or restore permission.

Any dispatch journal change needs a fresh explicit CT42 selection and fresh Context
before another begin, even on the same target. Retain all old targets across later
selection/no-match/unresolved results. A safe retry or external idempotency on one
target is not a cross-target no-effect proof; no external-idempotency contract is
introduced by this profile. Reconciliation is owner-issued, never synthesized from
transport success or absence of response.

## Journal, replay and atomicity

Closed events are selection/envelope, offering/envelope, provider/slot/envelope,
source/database, context/idempotency/expected/now/envelope/qualification and
dispatch/slot/envelope/cut. Native segments retain their original bounds. Composite
limits add 24 new events/4 MiB. Source observations must retain every previous
record; any source/current change permanently invalidates this fixed-source profile.
Native source-owner commits remain independent of downstream refusal.

Complete event replay reconstructs actual typed owners and all wrapper state;
owned state with a missing/corrupt journal or head rejects. Initial Selection
history cannot inject a prior selected receipt and target dispatch owners start
only through the guarded entry. A separately supplied self-consistent old snapshot
does not prove external currentness: fresh complete serial-owner journals remain
an authenticated-source premise, not a durable anti-rollback service.
Context application has
one BP01 namespace; dispatch has one operation-scoped idempotency namespace shared
across both target slots. Exact same-payload historical A/B returns only saved
refs/disposition with fixture-applied flags false before fresh proof/currentness
checks; changed payload conflicts. It cannot publish/consume/create an attempt.
The binding ledger admits verified facts, not arbitrary refused claims. A
Context B binds its references only after exact correspondence and full predicate
closure verification. A dispatch B binds only its fully verified guard rows;
substituted managed eligibility binds nothing new. Request/cut/evidence from an
unqualified refusal remain in the command journal and cannot poison a later
legitimate Context or late observation. Already bound immutable facts are always
checked before new use, including on refused commands.
Context A and qualified B bind only their exact canonical non-predicate rows,
request and verified proof refs. Extra unrelated predicate records/current refs
remain supplied claims, never authoritative fact bindings. Genuine current
same-request conflicts still disqualify the selection, with the negative fact
retained independently of unreferenced claim identities.

Each fresh event stages a detached state and compares the outer current view across
application. A race discards the stage while retaining independently committed
source changes. Before-commit faults commit nothing; after-commit response loss
replays the same successor. `fixture_context_applied`/`fixture_attempt_applied`
describe metadata only; real-world non-grant flags stay false. No transport is run.

## Limits

Exclusive trusted code/serial ownership, complete authenticated protected sources,
independent BP01 measurement/quality and BP03/BP04 current guard issuers remain
premises. No real Provider operation/model call, physical Context serialization,
cross-process durability/global fencing, arbitrary offering universe, changed-source
requalification, formal public admission, complete Contract or Application is proven.
