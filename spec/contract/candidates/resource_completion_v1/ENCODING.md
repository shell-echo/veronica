# Finite encoding and owner transaction

Source is exactly CT127's source/config/bridge/inputs/history shape, preflighted
by the immutable shared helper. Complete CT126 history remains at most18;
original raw26/64KiB and native512KiB/48records/8MiB bounds remain. The original
BP04 namespace/plan/allocation/use prefix has4 entries, or5 with one revoke.
Any validated Context-observed revoke tail is included in that actual prefix.
The separately bounded successor tail has at most6 typed event/result entries:
one original revoke, one settlement, one cleanup, at most2 observations and one reconciliation. Each segment retains native canonical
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
tail events with the original3. Complete raw recovery replays every typed commit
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
The successor tail stays6 and original BP04 history5; all native/raw limits remain.

The response marks preparation_only and retained orphan, with dispatch_allowed,
physical_cleanup, physical_fenced, reuse_allowed and every generic grant false.
It cannot prove admission, possible dispatch, operation outcome or scope-wide
fencing. Source/currentness authentication is still a protected serial fixture
premise. Actual executor/result producer and their authentication, dispatch
recording, effect/fence ordering and durable replay must precede physical writes.
