# CT31 finite accounting application encoding

## Upstream owner and bootstrap

`Model(config, history=())` selects exactly one family: usage, adjustment, budget
or settlement. Config has exactly family, source_history, authorization_history,
usage_history, adjustment_history, budget_history and owner_history. Every history
is an ordered JSON list, capped at 64 events; total bootstrap bytes at 32 MiB.
Unused histories must be empty. Usage/Budget use only source, authorization and
own history. Adjustment additionally uses usage; Settlement also uses adjustment
and budget. All histories are replayed through their actual byte-pinned models.
The selected owner's own history excludes BP04 application commands, so CT31
cannot retrospectively claim atomic publication of a pre-existing application.
Upstream cuts may contain their own already-applied Entries.

Owner histories retain their original primitive, segmented database, schema,
size and depth restrictions. CT31 uses the admitted JCS encoder with unchanged
exact primitive rules to hash the full composite JSON bytes, rather than hashing
only nested request Digests. Composite bounds are depth 32, 262144 nodes, container
width 4096 and 32 MiB; strings retain the original 64 KiB bound. Config Digest and
request Digest bind complete bytes, including protected databases and sequence.

## Command and transaction

`command(idempotency, owner_envelope)` returns the strict envelope with those two
fields and payload_digest = SHA-256(JCS([config_digest, idempotency, owner_envelope])).
Outer identity is a normalized ASCII label. Only issuer BP04 and
begin-application, report-application or reconcile-application reach owner.apply.
The exact original envelope goes to its owner; no amount, unit, scope, source,
causal relation, expected head/watermark or semantic meaning is recomputed here.
All owner currentness and authorization checks still run.

`apply` stages a deep copy. The real owner application first writes its own
Entry/successor, claim, watermark, immutable application and publication intent.
An applied result then adds one accounting-application-entry, accounting-outbox
and accounting-publication-claim in the same staged transaction. Common records
bind the exact owner decision/application/attempt/Entry-or-successor/claim/watermark
and original publication intent. The original owner claim is the accounting
idempotency claim; the outer claim deduplicates its publication. Outbox carries
canonical payload bytes by JSON value, Digest and byte length. It has no transport
attempt or receipt and grants no dispatch, handling or physical delivery.

Exactly one publication exists per config and exact applied decision. Another
begin on the applied owner decision returns its historical application and the
same common record/Outbox, although the owner may append its usual command event
and intent. Identical outer requests return their stored receipt. Changed full
bytes under the same identity fail closed. Invalid owner operations have no writes.

## Lost response and recovery

Fault hooks `before_commit` and `after_commit` raise SimulatedCrash with committed
false/true. Before commit nothing changes; after commit the entire transaction
exists but caller knowledge stays unknown. Journal execution events preserve
envelope plus received/lost response disposition; these are finite harness
observations, not a production crash log. Exact replay of a lost command does not
apply again or silently claim success.

`knowledge(idempotency)` reports caller knowledge. `reconcile(idempotency)` accepts
no caller-supplied success/decision/ledger proposal. It only reads an already
applied owner successor and outer transaction, bound to the original decision
and attempt, then appends an immutable accounting-reconciliation. Missing applied
successor keeps unknown and writes nothing. A lost pending/unknown attempt can
be recovered after that same attempt has an authoritative applied successor.
Different attempts cannot be substituted. Repeated recovery is idempotent.

This outer knowledge recovery is distinct from forwarding the existing owner
reconcile-application command. The latter may apply its exact authorized A-path
under the owner's existing protected-input checks; only the resulting authoritative
successor permits outer recovery. A reconciliation tool's bare success never
becomes a ledger writer. Negative semantic decisions still have no A-path.

## Restoration, integrity and limits

Only config plus the complete bounded CT31 journal restores a model. Journal has
at most 64 events and 32 MiB; duplicate commands or unproved recoveries are rejected.
Every public apply, knowledge and reconcile reconstructs that journal and compares
all facts/indexes/cached receipts and nested owner state with type-strict equality.
Every container, object and scalar retains an explicit type tag; an ordinary tuple
cannot impersonate a set or an owner object, and bool cannot impersonate int.
Corruption and partial loss reject without automatic repair or winner selection.
Historical valid applications need not equal a later current watermark. Raw
history/snapshot/resolve are inspection helpers, not whole-model integrity proofs.

Current complete protected input cuts and owner observations remain trust premises.
There is no live authentication, storage engine, real crash/concurrency test,
automatic accounting-view advancement, synthetic CT30 owner-state mapping or
public compatibility promise. BP03R1 semantic transitions and Settlement
advance-accounting remain separate owners and later composition work. The finite
model cannot establish durable exactly-once delivery or a platform Gate.
