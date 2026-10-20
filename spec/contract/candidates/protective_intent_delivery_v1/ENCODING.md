# Internal publication knowledge encoding

`ct100.protective-intent-publication-knowledge.v1` wraps only native CT30 publish/
ack envelopes. The [plan](../../../../plans/CT100_PROTECTIVE_INTENT_PUBLICATION_KNOWLEDGE.md)
defines its finite scope, provenance and limits. This is a private candidate, not a
new public fact or compatibility promise.

Restoration accepts a complete CT99 bootstrap, own exact input lock and complete
new event journal. CT99 replays the thirteen primitive CT98 components, its config,
input lock and original commit journal. The new owner retains those sixteen raw
segments plus complete derived CT99 material, mapping, entire mutable native CT30
owner and own inputs/history/claims/byte count: twenty fixed segments. Full typed
seals preserve all caches, raw inputs and negative knowledge. Only immutable schema
mechanics are excluded. Complete replay is mandatory at initial construction and
restoration; no caller-supplied snapshot or mapping substitutes for raw sources.

The exact mapped Outbox is immutable. Publish attempts and receipts are separate
native facts issued by BP04-PublicationReliability; they do not alter source or
destination heads, original payload, source transaction, final receipt or watermark.
Native guard intent commits the whole command. Protected observations bind exact
entry/attempt, destination/purpose, payload digest/length, interval and, for an
attempt, publication Lease generation/token. Wrapper claims bind the entire event,
including its guard database; changed evidence on the same identity conflicts.

Knowledge delegates to CT30 over all attempts and receipts. Succeeded means only
the finite protected acknowledgement result. No attempt or lost/contradictory
evidence cannot supply a success grant. Exact retry returns historical metadata
and creates no new step; duplicate restore events reject. Prefix restoration may
legitimately lose later knowledge, but cannot manufacture it. Pre-commit failure
leaves no new protocol member; post-commit loss retains one native fact and claim.
The complete original Run provenance remains distinct from CT99's protocol source
fact and transaction. No original Run/Outbox atomicity is backfilled.
