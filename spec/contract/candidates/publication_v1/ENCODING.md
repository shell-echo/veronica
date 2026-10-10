# Finite publication encoding and trust boundary

## Inputs and reuse

JSON Schema 2020-12 and JCS reuse the admitted CT01/CT02 closure. CT07 record
primitives define `{kind,id,revision,digest}`; Digest covers kind/identity/revision
and full immutable payload. These local unissued namespaces are not public
extension identifiers. Exact payload bytes are lowercase hex of canonical JSON;
Digest and byte length are computed from actual bytes, including UTF-8 bytes.
Malformed/duplicate-key/noncanonical JSON is rejected. Unknown fields/operations
and noncanonical identity labels fail closed. Opaque owner state strings are not
identities and receive no normalization.

`Model(config, history=())` takes an immutable protected fixture configuration.
CT02 validates same-Principal scope, actor and lineage. Canonically sorted unique
streams declare synthetic domain owners; routes declare source, destination,
purpose, strict contiguous ordering and an optional exact external-idempotency
contract reference. This reference means the protected fixture asserts the
contract for this route and exact immutable entry/bytes; it is not discovered or
inferred from a transport success. Source and destination are distinct streams.
BP04/BP03 machinery cannot be configured as synthetic state owners.

The command issuer and observations are already authenticated *fixture premises*;
this oracle does not authenticate caller strings or transport acknowledgements.
Owner `value` is an opaque proposed authoritative successor, not a BP04-generated
domain transition. Real state-machine adapters and full actual CT15/CT22 current
consumption require later composition. Original feasibility calls are not rerun.

## Command and protected-cut rules

Envelope is `{request,database,payload_digest}`; `payload_digest` is JCS SHA-256
of the complete request. Request binds config Digest, scope, actor, issuer,
idempotency identity, time observation and exact operation fields. Config and
complete accepted command history are the only supported reconstruction input;
there is no mutable-state snapshot import. Before every public action, cached
replay and publication-knowledge read, the oracle reconstructs the bounded history
in a disposable model and compares every derived fact and index with exact typed
equality. Missing/damaged transaction members, changed attempts/receipts, stale or
forked heads, lost watermark/dedup/fencing knowledge, altered caches and numeric
type confusion stop consumption without repair. Legitimate later successors do
not invalidate a historical receipt. Reconstruction is an in-memory consistency
check, not a replacement for authenticated durable storage. Returned records/history
are detached.

Each fresh action requires protected current authorization (`authorized`), data
handling (`allowed`) and resource (`active`) projections. Guard identity is fixed
by config, acting stream and role. Full canonical payload, role/issuer, scope,
actor, exact request Digest, state and validity interval must match. Unique-current
pointers must select the highest successfully observed revision. Known newer rows
cannot be hidden by pointer rollback or omission. Resource generation cannot
regress, and a generation cannot change its FencingToken. The supplied complete,
fresh owner cut is a trust premise; rejected transactions publish no new high-water
knowledge. The projections do not prove real authorization or Lease authenticity.

No global clock order is inferred. Request time checks the applicable projection
interval and protected observation intervals only. Ordering comes from scoped
source sequence, exact state predecessor and consumer watermark, never timestamps.
Every request is cloned and staged, including dedup, identity bindings, current
heads, high-water knowledge, sequence and watermark. Any pre-commit rejection or
injected failure publishes none of it.

## Transactions and separate writers

| Operation | Sole fixture writer | Atomic model outputs |
|---|---|---|
| commit | configured source fact owner | own state revision/current head, one immutable Outbox, idempotency |
| publish | Publication Reliability | immutable attempt with exact entry, transport observation, generation/token |
| ack | Publication Reliability | independent immutable receipt with attempt, acknowledgement and result |
| receive | Inbox Reliability | immutable InboxProcessingAttempt and delivery evidence |
| consume | configured consumer fact owner | final receipt, own successor/head, source watermark, optional new Outbox, idempotency |

Every Outbox binds exact source fact, source transaction, scope/actor, source and
destination/consumer, purpose, idempotency, applicable authorization/handling refs,
canonical bytes/Digest/length, route ordering key and sequence. No mutable
published flag exists. An unattempted entry survives as committed intent.
Forwarding binds the consumer's own state and transaction, not the incoming source
fact. Source and consumer transactions are distinct local-owner boundaries.

Observation rows are protected exact record payloads. Transport, ack and delivery
bind entry/source/destination/purpose/Digest/length; ack also binds the attempt,
delivery the consumer, transport generation/token. Start/end are observations.
Publication receipt result is `succeeded`, `failed` or `unknown`. Missing receipt or
response loss remains unknown. A later exact protected acknowledgement may resolve
unknown knowledge for that same attempt. Any other unacknowledged attempt, or
conflicting known outcomes within/across attempts, keeps entry knowledge unknown.
None of these facts changes the source state or grants delivery/semantic success.
A second possibly dispatched publication requires the configured exact-entry
external idempotency contract; proven `not_dispatched` may retry. An unsafe route
has no reconciliation shortcut in this slice.

Inbox attempts neither claim finality nor advance watermarks. A consumer may only
apply the next contiguous sequence for its exact route/source lineage. Gaps and
stale/conflicting inputs are rejected; independent routes have independent
watermarks even when they share a consumer. Domain state CAS still serializes that
consumer's proposals. One source message identity cannot change its Digest.

Exact command replay returns a detached historical result. After a committed
consume, a new delivery/attempt may resolve the same final receipt only for the
same semantic proposal (expected predecessor, value, optional forward). Different
proposals conflict; history resolution performs no new semantic write and does
not revive authorization. `historical=true` identifies this distinct-message-
request resolution. All results carry false grants regardless of success.

`apply(...,fail_at='before_commit')` raises SimulatedCrash with committed=false
and retains no staged writes. `after_commit` raises with committed=true after
publishing the full transaction; replay finds the receipt/result. These hooks
simulate logical windows only, not process crash, filesystem fsync or database
recovery. Restart rebuilds from complete verified command history.

## Limits and remaining work

At most eight streams/routes, 48 guard records/cut, 24 current pointers,
512 model facts, 64 accepted commands, 512 KiB/envelope and 8 MiB/history.
Individual primitive inputs retain admitted size/depth checks. Payloads are at
most 4096 bytes and owner state strings at most 1024 characters. Consumer forwards
at most one Outbox. Limits reject without a partial transaction.

Actual owner adapters, current-cut authentication, authorization/handling/Lease
issuance, observation verification, persistent storage, concurrency, real transport,
reconciliation and accounting application are not implemented. Full Contract,
Application and higher maturity claims remain unavailable.
