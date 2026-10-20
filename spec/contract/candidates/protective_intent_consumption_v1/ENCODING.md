# Internal Inbox consumption encoding

`ct101.protective-intent-inbox-consumption.v1` is a private adapter profile,
without a new public fact or compatibility promise. The [plan](../../../../plans/CT101_PROTECTIVE_INTENT_INBOX_CONSUMPTION.md)
defines its scope, authorities and limits.

Raw source is complete CT100 bootstrap: sixteen CT99 primitive components plus
CT100 input lock and full publication journal. Full source replay derives the
retained material/mapping and native owner; no snapshot or resolver result is an
input shortcut. Persist eighteen raw components, full CT99 material, mapping,
whole mutable CT30 state and own inputs/history/claims/final/byte count. Typed
seals retain all caches and negative knowledge; no native source object is kept
as a selective cache. Only immutable schema mechanics are excluded.

The consuming plan is expected=None, forward=None and JCS journal digest of the
profile, own inputs, complete material, mapping, entire native Outbox and eighteen
raw-component digests. The unchanged full material remains mandatory. Native
destination state value commits this plan; its cause is the original mapped
Outbox. Final receipt, successor and scoped watermark share one new consuming
transaction. Earlier Run provenance, CT99 protocol source transaction and this
consuming transaction remain distinct; original Run/Outbox atomicity is not repaired.

Events contain kind=incoming plus the original native envelope. Receive and
consume retain separate native writers, protected delivery and destination guards.
Wrapper identity binds issuer/idempotency; claims bind the entire event. Exact
event retry grants nothing. A new command or Inbox attempt for an already-final
entry must preserve the original semantic plan; native historical resolution
returns the original final without new history/claims, fresh permission or effect.
Changed expected/value/forward rejects. Such historical queries cannot be inserted
as fresh restoration events. Attempt-only recovery remains unconsumed; complete
raw reconstruction is mandatory before any final knowledge can be reported.
