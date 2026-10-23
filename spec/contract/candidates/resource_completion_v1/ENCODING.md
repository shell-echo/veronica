# Finite encoding and owner transaction

Source is exactly CT127's source/config/bridge/inputs/history shape, preflighted
by the immutable shared helper. Complete CT126 history remains at most18;
original raw26/64KiB and native512KiB/48records/8MiB bounds remain. The original
BP04 namespace/plan/allocation/use prefix has4 entries, or5 with one revoke.
Any validated Context-observed revoke tail is included in that actual prefix.
The separately bounded successor tail has at most2 typed event/result entries:
one original revoke and one settlement. Each segment retains native canonical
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
