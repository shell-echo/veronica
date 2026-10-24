# Finite encoding and owner transaction

Source is exactly CT127's source/config/bridge/inputs/history shape, preflighted
by the immutable shared helper. Complete CT126 history remains at most18;
original raw26/64KiB and native512KiB/48records/8MiB bounds remain. The original
BP04 namespace/plan/allocation/use prefix has4 entries, or5 with one revoke.
Any validated Context-observed revoke tail is included in that actual prefix.
The separately bounded successor tail has at most7 typed event/result entries:
one original revoke, one settlement, one cleanup, at most2 observations, one
reconciliation and one technical executor Binding. Each segment retains native canonical
bounds; no larger aggregate primitive limit is introduced.

Settlement fields are closed: operation/idempotency/attempt/completion/use/work/
command/expected_obligation/current_lifecycle/current_lease/current_binding/
generation/fencing_token/ownership/inbox_digest. The native envelope uses the
existing consume Schema with BP04 Resource issuer, original outstanding obligation
as expected, deterministic value, exact attempt/idempotency and no forward. It
checks Resource-route bytes, consumer, config/scope/actor and guards on a disposable
native reconstruction. It never calls generic consume or uses a synthetic head.

Complete BP03 payloads determine settlement/read authorization identities. Current
read binds the full event and actual current Resource state/use-obligation current.
Fresh settlement binds both references. Historical checks reject known reference
rebinding and require current read permission. Same identity requires exact full
event; another valid attempt may return the same fixed prior plan, with no write.

Use-obligation current is the inherited _use_obligation row. Its revision2 binds
previous1, exact completion/message/current Resource refs and transaction. Receipt,
watermark, publication intent, identity and tail enter the same staged commit.
Original admission1/obligation1 stay in original claims. The lifecycle/Lease/Binding
and orphan flag never change because of settlement. The original revoke reducer
may advance lifecycle/Lease before or after it, preserving completed use. Historical
responses never renew use, and all generic grants are false.

Only one Resource message/route/sequence1 is covered. There is no global watermark,
owner transfer or absence inference. Before-commit failure leaves all members
absent; after-commit response loss leaves all present. An unsent intent is not a
TransactionalOutboxEntry. Its atomic publication/dispatch/recovery and original
Context-to-Outbox atomicity remain separate open work.


## One unknown cleanup start

The actual inherited BP04 state is extended in place. No second Resource journal
or CT33 config-to-Workspace authority mapping is introduced. New cleanup requires
the original use current completed and a negative same-admission revoke successor.
The exact closed request fields are operation/idempotency/expected/lease/binding/
generation/fencing_token/allocation/use/use_obligation/command/ownership/resource/
holder/scope. `command` is the original full merge command Digest; the independent
cleanup request Digest binds all fields. BP03 authorization additionally binds the
full original holder bounds, source and current component inputs. Read permission
binds the complete event plus actual current resource, completed use and cleanup
identity knowledge. Both full payloads determine their record identities and share
the existing immutable reference-binding map.

The transaction advances lifecycle and Lease identities/revisions, generation and
token while preserving the original holder Binding. That Binding identifies the
old allocation holder; it does not grant use under the new negative Lease. The
cleanup attempt is immutable unknown/not-dispatched knowledge recorded before any
possible external call. Its new generation/token describes the negative successor,
not a physical fence acknowledgement. A pending reconciliation obligation and
not-sent publication intent commit with the attempt/current/idempotency/tail.
Original namespace, allocation/use claims, completed use, Context and Execution
facts remain intact. Orphan stays true; no physical absence or reuse follows.

The profile admits one cleanup start only. Exact full-event retries need fresh
read permission, return the committed attempt historically and append nothing.
Changed authorization/envelope or another identity cannot create a second attempt.
Native and settlement commands cannot claim the cleanup identity. Recovery
reconstructs raw source and all ordered typed event/result entries; changed
outcomes, duplicate commits and cleanup before settlement/revoke reject. Every
segment retains the existing canonical budget; the original BP04 history stays5.
Cleanup start alone does not dispatch or observe a physical effect. The section
below adds protected-input consumption and conservative owner reconciliation.
Physical producer authentication, succeeded reconciliation, orphan closure,
resource recovery/reactivation and scope reuse remain unsupported.


## Protected input observation consumption and conservative owner reconciliation

The Workspace-specific observation is not a relabeled CT33 observation. Its full
closed payload binds issuer, key, attempt, allocation, resource/scope/holder,
ownership, original cleanup command, attempt generation/token, source/policy
references, positive decimal source sequence, raw Digest and succeeded/failed/
unknown result. Identity derives from attempt/source/sequence; its immutable
revision1 and every reference Digest are verified. Distinct source revisions
remain distinct, and same-source/sequence bytes cannot rebind. A separate BP03
source assertion binds the exact row bytes, source/policy and full holder bounds,
authenticated/current/allowed and source/scope/handling/policy predicates. These
assertions and complete protected cuts are explicit serial premises, not proof
from issuer labels or hashes, real process authentication or a physical producer.

Observe/reconcile requests share exact current lifecycle/Lease/Binding, current
generation/token and the original immutable attempt. Observations additionally
carry the full row/source assertion. The command/read decisions reuse the existing
complete cleanup permission mechanism; read binds the observation cut and current
resolution as well as actual current resource/use. Evidence retains its original
attempt generation/token even after a later negative current advances; no physical
operation occurs when retaining this late evidence. Observation and unsent intent/
idempotency/tail commit atomically without changing lifecycle or completed use.

Reconciliation requires a nonempty complete ordered observation cut, current CAS
and independent authorization. It chooses unknown, or failed only for an all-failed
cut. Succeeded is retained as observation only, never issued as a result. The one
resolution commits with same-identity negative lifecycle/Lease revision/generation/
token successors, the existing _cleanup_obligation current advances to revision2 still awaiting reconciliation,
idempotency/tail and unsent intent. Orphan stays true and all grants stay false.
A later new observation makes the older resolution cut insufficient: effective
knowledge is unknown/cut_unreconciled, while historical lifecycle/decision
bytes stay intact. Only a later qualified profile can issue another resolution.

At most2 observations and1 reconciliation are admitted, giving6 separately bounded
tail events with the original3, plus the separately bounded Binding event below. Complete raw recovery replays every typed commit
and compares exact outcomes. Exact same-ID retries return historical knowledge under fresh read, without
another event. Cross-ID duplicate observations reject without claiming the rejected
ID; after a first distinct valid submission, that ID cannot bind another event. Changed
same-key event/source bytes and native/start/settlement identity collisions fail.
Every raw/native canonical budget and original BP04 history5 remain unchanged.
Physical dispatch/observation authentication, succeeded resolution, orphan closure,
scope reuse, fence acknowledgement, Outbox publication and full pause remain open.

cut_unreconciled means only that the current observation cut lacks an exact matching
resolution. A covered cut can still have unknown/failed outcome and an outstanding
cleanup obligation; this Boolean never indicates orphan settlement or reuse.


## Read-only exact cleanup dispatch basis

CT131 adds no successor event, identity claim or mutable slot. A fixed versioned
read query reuses the full cleanup read payload and record identity calculation.
The exact independent BP03 record must authorize that query against actual current
resource/use and observation/resolution cut; known reference rebinding rejects.
No caller-supplied command, resource key or endpoint is accepted by this reader.

The detached basis carries the original full cleanup event and start result,
namespace/Workspace/key, source/component inputs, actual current resource, admitted
use/completed use obligation and retained cleanup knowledge/current obligation.
Original command predecessor fence, issued attempt fence and newer current fence
remain distinct. The content Digest identifies this projection only; no resource
mapping, dispatch identity, permission, idempotency claim or physical provenance
is derived from it. Fresh authorization is required after knowledge/current changes.
This read adds no event; the current tail is8 including Binding/admission and original BP04
history remains5; all native/raw byte/depth limits remain.

The response marks preparation_only and retained orphan, with dispatch_allowed,
physical_cleanup, physical_fenced, reuse_allowed and every generic grant false.
It cannot prove admission, possible dispatch, operation outcome or scope-wide
fencing. Source/currentness authentication is still a protected serial fixture
premise. Actual executor/result producer and their authentication, dispatch
recording, effect/fence ordering and durable replay must precede physical writes.

## Cleanup executor Binding transaction and read

The component explicitly locks accepted r29 and additionally verifies the unchanged
r28/r27 upstream closure. Existing73 source pins are unchanged; the r29 verifier
pin is added. This is one updated unissued private profile, with no historical
input adapter or migration of upstream components.

Selection is closed to actor, protected endpoint, authentication/authority/policy
refs and a closed five-ref route. Every ref passes the existing native ref schema
and exact kind check; no null/inapplicable route branch exists. The proposal binds
the complete original cleanup command and attempt, stable key/Workspace, exact
allocation/holder/ownership/use provenance, bounded retirement action, owned
negative lifecycle/Lease/fence and observation/resolution/obligation cut. Its basis
Digest is derived from the existing dispatch basis; a hash supplies no authority.
Expected fixed-query read payloads bind the complete selection and current owner
cut. The proposal is not persisted and confers no grant.

The request has only operation/idempotency/proposal/identity_source/route_source;
operation is bind-workspace-cleanup-executor. The existing closed command/read
envelope binds the full request and exact component source/input Digest. Independent
protected identity and route assertion records bind the full proposal Digest, key,
source and component inputs, exact issuer, current/allowed and all role predicates.
They are fixture premises supplied independently, not facts produced by BP04 or
physical source authentication. Binding-creation authorization is purpose-bound;
it cannot stand in for final effect authorization.

One immutable workspace-cleanup-executor-binding identity binds the stable key and
original attempt. Its payload retains the complete proposal and all three exact
command/source authorization refs. A single staged BP04 commit adds this row's
claim/index, typed binding event/result, immutable reference bindings and not-sent
publication intent. Same-ID full-event Digest and fresh read permit historical
return; changed payload or another ID cannot reissue. Accepted Binding IDs cannot
be reused by native revoke, settlement, cleanup or knowledge operations; rejected
IDs are not reserved. Existing native records/current/claims and knowledge3 remain
unchanged; the new Binding claim has a distinct same-owner slot.

Read payloads include the committed Binding claim, so preissuance reads become
stale after commit. The getter checks current read and returns the immutable row;
owner_cut_matches compares the original proposal to today's owner-derived proposal.
It does not establish external route/policy currentness or physical authentication.
Reconciliation/late observations preserve historical Binding bytes and require fresh
reads; no permission, admission, dispatch, orphan completion or reuse follows.
The eight-entry complete raw tail replays every commit and exact outcome. The
original history5 and all primitive size/depth bounds remain intact. Durable
cross-process concurrency, actual final authorization production and physical enforcement
are outside this serial reference candidate. Separate modeled admission is below.

## Separate cleanup admission encoding

The admit-workspace-cleanup request is closed to operation, idempotency, binding,
proposal, effect_authorization, identity_source and route_source. Existing BP03
command/read envelopes still bind the complete event/current state. A new sealed
same-owner _cleanup_admission_final claim binds identity/full event Digest/index/ref;
all cleanup reads include it. Cross-operation guards check both Binding/admission
claims in addition to original native/settlement/cleanup/knowledge identities.

Expected final-stage protected assertions use ADMISSION_VERSION and three distinct
cleanup-admission-{effect,identity,route}-authorization kinds/identities. Each payload
binds exact version/purpose, issuer, issued Binding ref, full proposal Digest,
resource key, actual source and component inputs, current/allowed and all role
predicates. Exact typed payload equality rejects unresolved/denied or wrong-stage
inputs. These serialized premises require real independent current BP03/BP02 source
verification outside the fixture; no helper authenticates or issues them. The BP02
aggregate presupposes each respective owner's actual payload/authorization/current
head and cross-ref applicability, eligibility, scope/profile/configuration agreement.

A fresh admission requires the offered proposal equal the immutable Binding proposal
and today's owner-derived proposal. One staged commit writes the immutable
workspace-cleanup-execution-admission, unique attempt claim, reference bindings,
one typed admission event/result and unsent publication. The row retains full
proposal, Binding and all exact final/identity/route/command authorization refs.
The Binding and ordinary negative lifecycle/Lease/holder/use/orphan facts do not
change. Rejection/before-commit faults write nothing; after-commit response loss
retains everything. Same-ID full-event equality and a fresh read return historical
knowledge without fresh admission/dispatch. Different IDs or payloads reject even
if current inputs later change. The getter returns the immutable row with only an
owner-cut match indicator; neither that flag nor historical cleanup_admitted proves
current permission or physical execution. Dispatch, effect/fence/reuse and generic
work/use grants remain false. No source-output circular authorization is introduced.

The eight-entry ordered raw successor tail includes at most one admission and
replays it through the actual same-owner method after Binding, checking exact
outcomes. Native history5, two observations/one reconciliation and every raw/native
size/depth bound remain unchanged. No historical format compatibility is promised.
