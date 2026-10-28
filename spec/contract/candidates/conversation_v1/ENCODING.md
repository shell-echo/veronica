# CT08 finite record and composition encoding

## Exact inputs and owner boundary

Only accepted r27 is architectural authority. The complete package and external
acceptance tuple are verified by the isolated launcher. The catalog preserves the
pinned CT07 source projection, including BP01 Conversation/Memory and BP03 privacy
boundaries. CT06/CT07 source and schemas are byte-pinned. Their native definitions
are reused unchanged; new records and closed requests belong only to this candidate.

Generic strict JSON, JCS, schema validation and tool isolation reuse admitted
CT01/CT02 tooling. Native record Digests include kind, identity, revision and payload;
exact references, not content Digests alone, identify records. Ordinary text remains
unchanged. Identity labels use the existing NFC/case/no-trim profile. Arrays preserve
order; integer counters are bounded decimal strings. Unknown fields, duplicate
identities, inconsistent nested references, unresolved native refs and cycles reject.
The runner never fetches a schema, package or object through a reference.

The input database and its current slots are synthetic fixture assertions. They do
not prove authentic issuance, current policy, revocation or world-wide absence.
Opaque BP03/BP04 owner references are resolved by finite owner predicates, not by
invented platform lifecycles. Local predicate outcomes permit/refuse/unknown are
fixture vocabulary, not replacements for BP03 allowed/denied/unresolved decisions.
Every predicate binds the complete request, deterministic transitive source closure,
and exact prior predicate sequence. Classification, privacy, lifecycle, export,
content-safety, interpretation and action-specific privacy precede handling and
final authorization. Non-expansion and source/identity cuts remain BP01 assertions.
Same-Tenant membership or a participant label grants nothing.

## Native records and actions

Conversation separates creator, owner, participants and governed visibility.
Messages bind author separately from operation actor, exact source content and
Conversation/branch/turn identities. An append atomically constructs immutable
messages, one turn and a branch successor. Turns retain previous-turn references.
A branch retains its exact parent history cut and its own appended turns. A history
cut is an ordered whole-turn prefix of one exact branch revision with the complete
flattened message sequence. A fork inherits that cut; it cannot overwrite its parent.
Reads bind current Conversation and branch heads plus the selected historical cut.
Share and revoke create only Conversation metadata successors, retaining creator and
owner. Cross-Client/Tenant sharing fails; same-Tenant access still needs exact privacy
and final authorization assertions. This profile does not define a conversation
creation/deletion lifecycle; initial governed records are synthetic seeds.

Memory binds a fact authority, owner, scope, source cut, role, provenance, origin
session and optional exact history. Store and merge create expected-absent/current
successors. Existing authority, ownership, scope, session, role and lineage cannot be
silently rewritten by store. Merge has at least two distinct parents of compatible
Tenant/owner/scope and retains their ordered source union. The same invariant is
checked for supplied native records during retrieval and projection, not only for
newly generated merge results. Optional history binds an explicit ordered
`history_entries` message-to-source mapping: every message appears exactly once in
history order, with its exact content reference. The source cut contains each
referenced source once in first-occurrence order. This deduplicates source storage
without deduplicating messages. A missing history requires empty entries; projection
uses those entries to preserve repeated content occurrences. It is not a general
Memory conflict policy.
Retrieve is same-session; cross-session use has a separate reuse action. Export is
separate. Destination scope and session are bound alongside source scope in current
privacy/handling/authorization predicates. An opaque scope label grants nothing.
BP03 independently owns consent, privacy, retention/deletion, export and audit.

Each request binds the complete supplied native identity cut, sorted by JCS bytes
of kind/id/revision tuples, under the BP01 identity-cut predicate. Expected absence
uses that verified cut and retained claims, including historical identities. Adding
a row after issuance invalidates the cut; changing the cut needs new predicates.
Only seed-native closure, verified request/proof closure and generated references
enter retained bindings. Unrelated source rows cannot poison future references.
Failed predicates persist nothing. A valid stale comparison returns conflict with
no successor; the verified identity observations remain retained. All successor
checks finish before state assignment. This proves finite model atomicity only.

Exact replay returns its old result without renewing permission. Changed payload
under an idempotency identity rejects. Detached snapshots and results cannot mutate
the model. `check_read` performs a fresh, non-mutating predicate/current-head check
and deliberately does not use historical replay results. It still preserves the
original idempotency-to-request-Digest binding; a fresh predicate identity cannot
make a changed request lawful under an already used identity.

## Conversation/Memory to CT07

`project_sources` is a structural export, with no access decision. Each message gets
its own derived source identity even when multiple messages reference identical
content. The source retains exact units, creator/owner/author, role, representation,
trust, provenance, immediate ancestor and complete retained coverage. Explicit
projection reason, uncertainty and depth remain attached. The provenance adapter
binds exact native history/Memory and message reference bytes in a distinct opaque
namespace. Original invocation/completeness, when applicable, remains on the exact
ancestor; the history/Memory wrapper cannot infer successful output. Memory wrappers
retain the native origin session. Source ordering is unchanged.

`check_source_composition` recomputes the exact projection, checks the CT07 context
cut/records, invokes the unchanged CT07 consume validator, and requires a fresh
native read/retrieve/reuse/export check against the supplied model. Historical
replays cannot restore revoked current metadata. Both owner boundaries remain
fixture assertions. Structural projection alone, or either validator alone, is not
a proof of the combined action. No durable transaction or reusable access token is
produced; every future consumption must revalidate current owner inputs.

## CT06 execution to CT07 recovery and observation

`replay` executes actual CT06 envelopes from an empty synthetic Machine. Failed
transitions emit no execution/checkpoint projection. Exactly one finite cut adapter
per execution source binds a CT08 source-bundle identity/revision/Digest; the bundle
contains Context/history/Workspace, effects, provider observation, optional plan/
step watermarks and explicit fencing-to-lease mappings. This is an internal encoding,
not a new issued fact family. Referenced sources and effects must resolve; source
Tenant lineage matches. No lease or effect reconciliation is inferred.

CT06 hashes its native payload; CT07 hashes identity plus payload. Their references
are never substituted directly. The adapter constructs separate CT07 projections,
retaining actual phase/outcome/ownership/fencing and predecessor, the exact WorkOrder
revision at publication and bound source payloads. CT06 compact checkpoint sources
must match their exact pre-suspension bundle. Full CT07 checkpoint projections retain
all bundle fields, pending effects and old ownership references. Exact mapping tables
are detached local results, not independently issued authority or lossless copies
of all CT06 private fields. Replay is limited to 256 envelopes; inputs outside this
finite profile require an explicit later encoding.

`check_composition` compares every consumed CT07 execution/checkpoint against those
recomputed records, rejects a claimed current head that is stale in the actual trace,
and then invokes CT07 recovery/reconnect validation. Fresh CT07 recovery predicates
still own current source eligibility, migration and privacy. Tests additionally
apply a real CT06 resume, verify fresh ownership/fencing, reject a second continuing
successor, and reject the earlier recovery check after current execution changes.
This checker does not execute that resume, send effects or prove a distributed
transaction between owners. Unknown effects remain pending; unknown migration
rejects. Event/snapshot/cursor data is checked against actual execution projections
and cannot write execution state.

## Remaining maturity

This closes the selected F01 native record and finite composition seam. Complete
F02-F11 owner schemas, authentic issuance/currentness, all cross-domain integration,
full Contract conformance/acceptance and Application remain separate work. There is
no storage service, dispatch, external write, transport reconciliation, concurrency
service, crash proof or public compatibility commitment here.
