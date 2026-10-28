# CT37 encoding and trust boundary

## Authority and reuse

The exact accepted r27 package supplies semantics; `catalog.json` is a byte-checked
projection of member08/ADR-BP04-008-R1 and the supporting owner boundaries. CT18 and
its inherited canonical/lineage primitives are pinned by bytes. JSON Schema uses
local references only, rejects unknown properties and observes the inherited
primitive JSON resource bounds. No dependency, SDK or protocol version is added.

One configured Principal scope is validated by the actual CT02 lineage Snapshot.
Up to four stream identities name their sole producers. Sixteen ordered correlation
contexts bind exact WorkOrder, AgentRun, subject, boundary and stream. Supported
boundaries include execution, model/non-model invocation, transformation,
Sandbox/resource, wait/resume, callback/poll and Artifact delivery. Context refs,
subject ownership and their execution mappings are protected finite inputs, not
claims that CT37 has evaluated every actual owner lifecycle.

Parent/links resolve to earlier declared contexts in the same WorkOrder. This is a
bounded DAG declaration order, not an observation arrival or global clock order.
An observation may refer to a declared parent whose telemetry was sampled out or
never arrived. External backend trace/span/log/metric values live only in the
optional protected `external` array, not in any canonical identity/current slot.
Prompt, token, model, role or offering attributes are optional and have no intrinsic
authority. Non-model observations need none of them.

## Policy and protected export inputs

`set_policy` writes one `observability-policy` successor with expected-current CAS,
immutable identity/revision/Digest, scope, profile and source predecessor. Policy
binds propagation, deterministic sampling percentage, permitted attribute names,
export on/off, queue capacity, local retention/timeout ticks and latency categories.
The named issuer represents an authenticated protected command premise; this oracle
does not authenticate a caller merely because it supplies an issuer string.

`govern` consumes exactly five ordered roles: redaction, retention, export, handling,
authorization. Their issuers remain respectively Export Governance, Data Lifecycle,
Export Governance, Data Handling and BP03 Authorization. These records are narrow
protected **consumption assertions**, not replacements for the full upstream
decisions. In particular retention `allowed` means the exact current lifecycle
constraints permit this telemetry copy/export; it is not a new DataRetentionDecision
outcome and cannot authorize deletion. `complete` redaction attests the validated
already-transformed projection; CT37 does not perform a BP02 transformation.

Each role binds the same complete target tuple: configuration, immutable telemetry
item, scope, current observation policy, source cut, entire projection Digest,
destination, recipient, purpose, representation, backend schema, exact output
attribute names and ordered current classification references. The Digest includes
all correlation, external IDs, usage and latency metadata, which are not presumed
safe merely because they are metadata. The source must provide complete genuine
current classification/output mappings and all applicable privacy/content/retention
predicates; arbitrary omissions or a dishonest assertion cannot be detected here.
Actual CT22-CT25/full BP03 consumption remains separate integration work.

Stable role identity is derived from config/item/role. First assertion requires
revision 1 and absence; every successor requires the exact predecessor and next
revision. Same-revision rebinding, duplicate/multiply-current roles, rollback and
cross-route/scope/output/policy mismatch reject. Every role has an explicit validity
interval in the one configured export clock/epoch. Previously observed classification
revisions cannot regress; observing a newer classification also invalidates queued
predicates for other items that still reference the older revision. `denied`, `unresolved`, any
`no_export`, missing or expired inputs give no positive predicate. Eligibility,
handling and final authorization remain distinct checks; one cannot stand in for
another. Guard updates commit independently, including negative updates.

## Observation and export boundaries

`observe` accepts only an already-redacted, exact-Digest projection. It validates
producer/stream/context, causality under the current propagation policy, source cut,
permitted exact fields and all current role refs before any queue insertion.
Explicit no-export therefore creates no queued item. This is not arbitrary-content
DLP: a correctly named field containing undisclosed secrets violates the protected
input premise. No hashing, sampling or metadata label is treated as proof of safety.

Stream sequence is local and monotonic. Immutable items deduplicate; changed bytes
conflict. Sampling uses an immutable item hash bucket and current percentage;
queue saturation uses bounded drop-new behavior. Neither sampling nor a missing
observation alters the declared correlation graph or a domain source. Policy
succession invalidates all queued items; any new role revision invalidates its
affected item. Re-observing an existing item returns the original historical fact
and never automatically resurrects a dropped, exported or expired item.

`export_item` checks exact current policy/roles and queued issuance cut again.
It consumes one eligible queue item and records a simulated accepted, unavailable,
timeout or backpressure attempt. Elapsed time at/above the profile timeout becomes
timeout even when the supplied backend observation says accepted. No networking,
wire-byte release, retry worker or physical delivery claim exists. A backend response
cannot override no-export, change payload, expand schema, or write domain state.
An exact historical command replay returns only the previous record references and
false grant flags; it never reenqueues, performs an attempt or releases payload.

`advance` consumes a monotonic protected export-clock tick. Every fresh command
evaluates logical queue retention and role expiry at its supplied tick; clock/epoch
are fixed by configuration. This model does not consult wall time or discover an
unreported clock advance. Latency endpoints separately name clock and epoch:
durations exist only for matching domains with nondecreasing ticks. Queue,
admission, dispatch, Provider, wait, resume, delivery and reconciliation stay
separate; incomparable intervals retain `duration=null`, never a fabricated global
duration or authority ordering.

## Actual Technical Usage projection

`usage_projection(owner, refs, context)` reconstructs the pinned CT18 model from
its complete source/auth/usage histories and compares typed private state as well
as public facts. Only its exact issued `usage-entry` refs can be read. Base digest,
Principal scope, operation, WorkOrder and AgentRun must match the configured
correlation context. `observe_usage` compares the entire projected list before
calling the telemetry reducer, leaving the real owner unchanged on every path.

Each projection preserves Entry, technical-operation, operation, dimension, unit,
quantity and source cut. Several dimension/unit entries remain distinct; no
arithmetic, normalization, aggregate total or current CT19 head is inferred.
These are explicitly historical original Entries. Pending/unknown application has
no Entry to project. `reported_usage` is a separate optional diagnostic list;
disagreement is recorded but cannot correct the Entry or issue accounting, budget,
no-usage, closure or settlement facts. Loss, sampling, delay and duplication cannot
change these owners. Raw `apply` is only the protected fixture-input boundary;
claims of actual CT18 source membership require the directed adapter.

## Atomicity, recovery and limits

At most 64 accepted commands, 32 immutable observations, 512 records, sixteen
contexts and eight queued items are admitted, under inherited JSON scalar/structure
bounds. Five-role envelopes and all schemas are closed. Every public model read or
write verifies typed state against full history reconstruction; detached copies
prevent mutation through results. CAS, complete-envelope idempotency, records,
policy/guard knowledge, queue and history commit together. Pre-commit fault commits
nothing; post-commit response loss replays without repeating an attempt.

Export eligibility is not the same as history retention. The in-memory fixture
journal retains admitted redacted inputs, including sampled/dropped observations.
Logical queue expiry never claims deletion of that journal or of physical copies.
Use of the journal itself presupposes applicable data-policy permission. A real
deployment needs governed retention for every payload, Digest and metadata copy.
There is no durable store, concurrent execution, clock synchronization, upstream
authentication or full export gateway here. Rejected attempts do not durably record
new authority/clock knowledge; sources must preserve complete current cuts across
failures. All grant flags stay false, including on positive fixture predicates.
