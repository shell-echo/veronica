# CT61 bounded owner composition

## Inputs and type separation

`Model(execution, database, config, history=())` accepts closed CT58 bootstrap
arguments, an immutable CT08 source-bundle database and an exact CT30 configuration.
CT58 replays the protected prior CT06 journal and original CT14/BP03 inputs.
The prior journal has not retroactively consumed this new publication adapter.
Only configured existing WorkOrder/AgentRun slots may acquire new successors.
Actual CT58 current authorization/control precedes every new native transition;
its pure-convergence exceptions retain their original meaning.

CT30 has two owner streams, `execution` and `projection`, and one independent
route per existing native slot. `owner-state` CAS belongs to this protocol encoding;
it does not alias a native WorkOrder/AgentRun ref, generation or current slot.
The finite wrapper preserves both encodings in one detached local transaction.
An applied transition with several native successors requires precisely that
many source commands in successor order. Any missing, extra, substituted or
failed member aborts the entire new source transaction, including staged BP03 use.

`preview` runs actual CT58 on a detached model and returns full native/projection
materializations. This is construction assistance, never a permit. CT08's original
`replay` recomputes every projection from actual successfully applied CT06 envelopes
and exact source bundles; its full execution state must equal the real CT58 machine.

## Exact bounded payloads

CT30 retains its 4,096-byte payload limit. A full activation materialization can
exceed that limit, so `publication_content` encodes the exact native and projection
refs, each complete canonical-row Digest/byte length, and native source transaction.
The canonical materialization itself remains in actual owner/projection journals;
`value` commits its complete bytes. Source commits recompute all of those bytes
and fields from real owners, never from a caller's proposed string.
These messages carry commitments, not the full domain rows. Consumers resolve
and revalidate the complete separately retained rows. No field or extra successor
is dropped to fit the message. Missing body, wrong canonical Digest/length/ref,
wrong transaction or unsupported profile fails closed.

Each source command binds the exact route, expected protocol head, owner, time,
native operation idempotency and successor. CT30 then validates configuration,
canonical payload, request Digest and its own current protected guards. Source
fact/Outbox, delivery attempt and final receipt use distinct immutable namespaces.

## Closed events and current consumption

- `authority`: one upstream-only CT58 authority issuance or denied audit event.
  CT58 transition events cannot enter through this path.
- `transition`: actual CT58 transition plus the complete ordered CT30 source
  command list. CT30 commit cannot enter through the generic publication path.
- `publication`: a native CT30 publish, acknowledgement, receive or consume
  envelope for a known exact entry. A consumer's value is derived from the complete
  native/projection binding and next governed client event; forwarding is excluded.

All native admission limits remain. The outer journal is bounded to 64 events /
16 MiB, each segmented event to 4 MiB and source lists to eight commands. Exact
event identity binds a tagged commitment to every field, type and list position,
including native guard databases. Same identity with changed payload conflicts.

Fresh incoming consumption calls actual CT30 and atomically records its final
receipt, protocol successor, scoped watermark and corresponding CT07 client event.
Earlier publication attempts/receipts are evidence only; successful transport does
not create a client event or rewrite native execution. Independent routes have
independent contiguous sequence/watermark policies. Exact retries and a new
delivery of an already consumed plan return historical metadata with false fresh
application flags, leaving projection and journal unchanged. Altered plans conflict.

## Governed reconnect

The protected initial snapshot binds the actual prior execution projection.
Subsequent client events carry actual CT08-projected sources and exact previous
event/route sequence. `view` supplies the complete governed snapshot/event source
database, and `bind_reconnect` binds the native `projection` and
`stream-reconciliation` predicates to current native source plus actual CT30
receipt/watermark/cut. Binding preserves other native predicate outcomes and links;
it does not produce permissions. Conflicting current assertions reject.
The cut also binds the exact native WorkOrder reference used by the Run projection.
Protected prior-baseline dependencies remain explicit; newly published dependencies
need their own actual final receipt and scoped watermark before a current read.

`reconnect` is read-only. It checks complete current delivery for the chosen native
slot and its causal WorkOrder dependency, the exact request and source bytes/current
refs, predicate binding, actual CT07 reconnect and the latest native source mapping.
All native predicates, including authorization, are checked before any gap response.
Pending publication yields
explicit unresolved gap with no current sources. Cursor mismatch may converge
through the complete governed chain; omitted/substituted progress cannot be skipped.
Every fresh read requires the remaining original current predicates again.

## Integrity, recovery and remaining premises

Before public writes and reads, the wrapper reconstructs actual owners and all
protocol/projection maps from complete protected bootstrap plus outer history.
An exactly unchanged typed logical state and bootstrap may reuse verification.
A fully validated staged owner step from that verified state records the next exact
detached state copy at commit. Restoration and any divergence require full history
reconstruction; the verification cache is excluded from domain state, not exposed
by the public API and cannot supply a grant.
Typed equality covers receipts, Outboxes, current slots, revision/identity knowledge,
replay outcomes, source maps, client events and history charges. Corrupt/missing
atomic members reject without repair. A state-only snapshot is not a restore input.
All returned data and history are detached; no caller-owned model/checker is accepted.

The logical before/after-commit fault hooks model rollback or lost response on a
serial detached model. Source and consumer commits remain different owner boundaries.
They do not prove filesystem/database durability, real concurrency or authentication.
CT30 complete fresh authorization/handling/Lease projections and transport evidence
remain protected inputs; rejected guard transactions do not retain adverse knowledge,
so their real providers must never resupply a stale cut as current. CT07 privacy,
handling, lifecycle, authorization and other predicates remain protected, separately
required premises. Source-bundle completeness and authenticity remain protected.
New slots, wider profiles, other owner joins, full Contract and Application stay open.
