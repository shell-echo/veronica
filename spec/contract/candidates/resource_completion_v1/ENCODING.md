# Finite encoding and owner transaction

Source is exactly CT127's source/config/bridge/inputs/history shape, preflighted
by the immutable shared helper. Complete CT126 history remains at most18;
original raw26/64KiB and native512KiB/48records/8MiB bounds remain. The original
BP04 namespace/plan/allocation/use prefix has4 entries, or5 with one revoke.
Any validated Context-observed revoke tail is included in that actual prefix.
The separately bounded successor tail has at most3 typed event/result entries:
one original revoke, one settlement and one cleanup. Each segment retains native canonical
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
No external dispatch, effect observation, succeeded/failed result, reconciliation,
orphan closure, recovery or scope reuse is implemented. Such a successor must
first establish the exact protected physical observations and fencing boundary.
