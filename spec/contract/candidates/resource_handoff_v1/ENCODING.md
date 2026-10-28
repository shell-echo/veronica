# CT63 versioned CT33 single-owner handoff encoding

## Why a new profile

Original CT33 fixes Provider/configuration in one immutable use config. An original
renew can change holder but cannot bind a different Provider. Two models planning
one resource lose its unique head; distinct resources need a mapping absent from
CT34's fixed profile. This entry instead versions the producer's encoding within
accepted r27 member08 and ADR-BP04-004/005, retaining one current resource slot.
It does not redefine Blueprint or manufacture BP02 Binding/lifecycle facts.

`ResourceOwner(config,bootstrap,target)` imports at most eight actual CT33 commands,
ending in a real native positive source Lease. Original configuration, records,
Lease references, lifecycle head and prefix bytes are retained. Ownership transfers
into this sole-writer profile; callers cannot keep using the old entry point as a
second live writer. Source authenticity/completeness and serial ownership remain
protected premises, not a proven distributed registry.

## Request and fact encoding

The immutable origin/source config Digest remains the native authority/identity
anchor. The profile Digest commits that config, complete original prefix/source
proof and exact preexisting BP02 target Provider/configuration. Each new native
request adds closed `binding={profile,provider,configuration}`. All other request,
authorization and envelope fields keep original closed shapes. The schema adapter
removes only this declared field for original structural checking; the actual
CT33 command/payload digests and BP03 authorization consume the entire request,
including binding. Unknown fields, changed profile or unbound target are rejected.

A native `renew` or `recover` may switch once from the source to the configured
target. Other new commands bind the exact current pair; no reverse switch is supported.
An exact saved envelope reaches native idempotency first and may return its old
receipt after a switch, including imported-prefix retries. It adds no command or
fact, restores no old Binding and never qualifies a fresh Lease/read. A changed
envelope under the same key is rejected by native Digest/exact-envelope checking.
The actual CT33 transition engine checks predecessor/current head, authorization,
policy, state/effect knowledge, holder, generation/token and idempotency, then
creates the new sole lifecycle/Lease slot, publication, command and cached result.
The selected Binding is updated only in the detached native transaction. Every new
native binding payload contains the selected Provider/configuration and profile
binding cut; `config` is the immutable origin anchor in this versioned profile,
not an assertion that the current Provider is still the origin Provider.

Generation continues from the imported journal. Target does not call plan or
claim expected absence. Native Lease identity/revision and token remain governed
by that one resource owner. A target reference predicted by actual engine preview
is only a planning commitment; no consumer accepts it before the native Lease is
actually committed. All real grant flags remain false.

Original CT33 dispatch methods are disabled for the internal versioned engine;
they assume the old fixed Provider and must not be inherited as a bypass. Only
this profile's checked consumer entry points expose consumption. Old standalone
CT33 cannot restore this extended journal: explicit version selection is required.

## Native restoration and separate commits

Every public read/action verifies complete typed reconstruction of the native
prefix plus extended commands, selected Binding, facts, current pointers, effect
knowledge and response caches. Corruption rejects rather than repairs. The native
owner back-link is checked; outputs are detached. Native shape/mechanics are reused,
not treated as authority sources. The resource admits at most 16 new events/24 total
native commands; the composite at most 32 events and Provider at most 24 commands.
Native count/record/observation limits remain unchanged. Config/envelope and new
binding materials use the original 64 KiB canonical bounds.

`Model(resource,config,history)` owns one versioned Resource producer and one actual
CT34 migration consumer. Each event writes either resource or Provider, never both.
Before a new resource event switches Binding, the composite requires an already
committed actual CT34 migration attempt. Premature switching is rejected without
changing either owner; begin may then commit while the actual source is current.
Before-commit faults publish neither that owner's successor nor bookkeeping;
response loss after commit replays the same result while applicable consumer cuts
remain current. Resource receipts additionally permit exact historical replay as
described above; the composite Provider seam rechecks current Lease/handoff even
for old envelopes, and rejects retry under a changed or negative current cut.
A later Provider refusal/fault
cannot undo a previously committed Resource successor. These are serial in-memory
owner boundaries, not a real database or distributed atomicity claim.

## Actual Lease predicate and handoff

Config binds the real original source fence and planned target fence. Resource,
subject operation, actor/scope, Capability/Profile, purpose/payload Digest and
source/target Provider/configuration are checked exactly. The Lease guard is rebuilt
from actual current native proof/state and effect-clear predicate; real positive
use calls the actual CT33 check_use. Generation/token and guard bytes must match.
After revocation/cleanup or a changed fence, protected migration evidence can still
append with a negative current Lease predicate; new positive operations cannot.

Succeeded reconciliation requires an exact handoff derived from the unique current
positive target Lease, greater generation, different token and retired original
source proof. Native source/current Lease/lifecycle records, profile and relevant
effect observations are committed in handoff identity, with the actual CT34 config
and migration attempt. Its closed payload is exactly the original CT34 handoff
shape. Caller-supplied issuer labels or identical payload under a different identity
cannot replace the recomputed producer. Source retirement is logical rejection of
the stale fenced owner; it does not assert physical absence or successful cleanup.
Unknown/failed cleanup cannot authorize positive use; explicit native resolution
and a valid successor remain necessary.

Relevant cut follows lifecycle/Lease/effect knowledge. Full journals are always
checked, but time-only observations do not change the authoritative head/Lease or
dirty the physical effect cut. A later renewal, revocation or effect observation
invalidates old qualification. Standalone CT34 history proves no richer producer
source; guarded route/recovery recheck both owners and the exact current handoff.
Actual CT62/CT07 recovery is selected only through these fresh checked reads.
Independent CT34 handling/authorization/eligibility/capacity and CT07 predicates,
BP02 Binding/lifecycle and protected cleanup/Provider sources remain premises.

## Limits

One migration and one forward Provider switch. Fresh later Lease generations are
not automatically accepted under a stale planned CT34 target fence. Larger migration
cycles and other profiles require their own plan. This profile does not apply a
BP01 checkpoint claim or continuation, create Binding eligibility, infer resolved
side effects, authenticate real sources or issue any platform maturity.
