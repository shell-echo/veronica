# CT12 finite encoding and composition

## Authority and limits

`catalog.json` contains byte-pinned r27 projections; the isolated launcher also
verifies the complete package against its exact accepted tuple. Member03
Transformation/F6 and ADR-BP02-006-R1 define meaning. BP03 retains safety, trust,
opaque pass-through, handling and authorization; BP04 retains attempts, normalized
outcomes, reconciliation and physical delivery; BP01 retains Context consumption.
Schema names, fixture outcomes and Repository acceptance issue none of these powers.

This adapter accepts only finite synthetic owner assertions. It proves exact
binding, integrity and transition obligations, not authentication, external
freshness, arbitrary transformation correctness or durable distributed concurrency.
Fresh input cuts are caller-supplied. Previously accepted external history/heads
cannot be omitted or rolled back; the model cannot discover unseen external
revocations. A read-only consumer does not persist new observations. A real owner
must supply authenticated, fresh observations at the action boundary.

## Inputs and exact composition

Each envelope contains a closed `request`, selected BP03 `proofs`, complete
`payload_digest`, `facts` records/current, replayable CT11 `artifacts` history,
CT11 `content` source database/typed CT02 lineage, and a CT10 `provider` binding-use
envelope. Unknown extra fields fail. The source of an assertion is explicit and
not inferred from the presence of a reference or a private SDK object.

CT11 events are replayed through its actual Model. CT12 reads its immutable
revisions and internal history bindings/current version map through this pinned
adapter; the CT11 model is reconstructed locally and never mutated by CT12.
Content bytes, raw SHA-256, length, representation, source lineage and producer
must satisfy CT11. A source is either an exact CT11 ArtifactRevision or an exact
CT11 source record whose immutable-content reference is already validated.
It is not an arbitrary URI or a Provider response. Source records must be current.
Historical immutable Artifact revisions remain usable only with current source
inputs and fresh current BP03 decisions; no delivery eligibility is inferred.

CT10's real `binding.use` validates exact Port/Profile, ProviderBinding, scope,
lifecycle and BP03 prerequisite assertions. CT12 requires the same surface and
binding as its intent, exact purpose and consumer scope, and maps the typed CT02
actor to `actor(kind, sha256(JCS(["ct12.actor", actor])), 1, sha256(JCS(actor)))`.
The mapped reference must be both CT10 actor and consumer. This mapping is fixture
identity binding, not actor authentication; the CT02 snapshot separately validates
the typed authenticated actor. Binding-use is not checkpoint dispatch or execution.

The BP03 chain is classification -> privacy -> lifecycle -> export -> content-safety
-> interpretation -> scan -> trust-boundary -> opaque-pass-through -> data-handling
-> authorization. Every assertion matches the complete action request Digest,
ordered exact upstream references and unique current issuer/role/request slot.
All selected outcomes must be permit, including for new negative semantic
decisions. A denied action makes no new decision and preserves history. These
markers are finite fixtures for independently owned decisions, not their full
future domain schemas. Result obligations and raw content are bound by the exact
input cut, not by a reusable safe Boolean.

`input_cut` uses a segmented commitment over artifact history, content, the complete
Provider envelope, and non-predicate BP04 records/current. A scalar is committed
as JCS `["scalar", value]`; an array as `["array", ordered child Digests]`; an
object as `["object", sorted [key, child Digest] pairs]`. Each node uses SHA-256.
Predicate records are excluded to avoid a request/proof cycle. The request plus
the ordered exact proof references form `payload_digest`; references commit the
predicate bodies. Binding maps reject same kind/id/revision with differing Digest
both within an envelope and across accepted history.

## Operation requests and immutable outputs

`revise` is a local oracle command, not an issued platform lifecycle state enum.
Logical identity is JCS-Digest of `["ct12.operation", scope, name]`. Initial
creation expects absence; successors require the exact current revision. Every
revision retains a separate immutable request fact, predecessor, exact intent,
source lineage, scope and purpose. The request binds actor, idempotency, proof
references and immutable current input cut. Explicit intent changes require a
new request and fresh inputs; source lineage cannot be silently substituted.
Selection, projection, invocation, attempt and physical delivery are not merged
into this identity.

Intent lists ordered sources and target obligations (name, expected prior
ArtifactRevision or absence, required flag, media), requested result semantics,
ordered omissions, lossless/lossy intent and explicit loss reason. Sources,
target names and omissions cannot duplicate. Omissions must be a source-order
subsequence; omission requires declared lossiness. A lossy intent requires a
reason. Existing targets must match exact scope/name/current Artifact version
when revising. At every decision and current consumption, all unproduced targets
(including optional targets) must still have their planned expected head or
absence. Produced targets must have the exact validated output head and planned
predecessor. A missing optional output does not waive target drift checks.
At least one required output is part of this finite profile.

`decide` binds an exact current operation revision and expected current completion
decision (or absence), reason, validated outputs, BP04 outcome, BP03 predicates
and current cut. Outputs are exact current CT11 Artifact revisions in target
order; their predecessor, name, scope, raw Digest/length, representation and
complete source lineage must match obligations. The source producer-operation
reference is the exact CT12 revision reference with kind `producer-operation`.
Ordered retained sources, explicit omissions and lossiness match the intent.
Semantic content quality is asserted by the synthetic BP02 writer; CT12 checks
the immutable obligations rather than running a real transformation.

Every retained output carries an explicit `partial` flag in the immutable CT12
completion mapping. Its classification and provenance cannot be rebound for the
same ArtifactRevision. A partial revision cannot later be relabelled final; a new
revision/target predecessor and newly validated ArtifactRevision are required.
This mapping preserves CT11 bytes and issues no eligibility. `completed` requires
all required targets and rejects any partial retained output. Other outcomes may
retain validated partial outputs but never advertise them as the final result.

## BP04 observations, current use and recovery

`transport` is a finite projection of a BP04-owned normalized outcome, not a
writer for BP04. It binds operation revision, exact attempt, Provider binding,
intent Digest, protected observations, source decision, disposition, normalized
outcome and predecessor. Canonical identity binds the operation revision. Complete
linear immutable history and unique last current head are required. One source
decision cannot be projected twice. Initial revision is 1; successors increment
without gaps. Conflicting heads, missing history and invalid combinations fail.

Possibly-dispatched requires unknown. Not-dispatched cannot succeed. Unknown or
possibly-dispatched permits only a new explicit BP02 `unresolved` decision.
`completed` additionally requires a current dispatched/succeeded outcome, but
that outcome alone never completes the operation. Failed/cancelled are separately
issued BP02 semantic decisions, not automatic mappings from transport. A new BP04
successor plus a fresh BP02 decision is required to leave an unresolved result.

`consume` checks the current operation and current completed decision, then
revalidates source/output/provider/transport and fresh BP03 action inputs. It
returns only fixture conformance and no grants. New revision, negative successor,
source drift or revocation blocks stale positive use without changing history.

Same-key/same-payload replay returns the detached historical receipt without
current use or head mutation; changed payload conflicts. Replay intentionally
does not reissue current authorization. Model recovery replays full accepted
events in order; duplicates/reordering fail. Rejection is atomic. Inputs, returned
facts, snapshots and history are detached. There is no network or persistent store.

## Resource and compatibility boundaries

The CT01 64 KiB primitive ceiling is unchanged. CT11/CT10 keep their own 512 KiB
envelope limits and lineage/schema rules. CT12 contains up to 32 CT11 events and
therefore has a separately documented 6 MiB scalar envelope cap, 120,000-node cap,
64-depth cap and 128-element container cap before domain work. Aggregate history
allows 16 accepted events and a conservative 16 MiB size charge. It does not
silently raise any upstream primitive limit. These are fixture resource limits,
not a general platform payload or retention policy.

Existing CT01-CT11, accepted Blueprint, dependency locks and admitted tool bytes
remain unchanged. F02.6 Skill and full owner composition require later slices.
