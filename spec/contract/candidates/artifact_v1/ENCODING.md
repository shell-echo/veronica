# CT11 finite Artifact encoding

## Authority and exact inputs

Accepted r27 member03 Artifact/F5 and ADR-BP02-005-R1 define this slice. The catalog
contains exact source projections, including BP03 safety/data/authorization and
BP04 physical delivery boundaries. The isolated launcher verifies the complete
accepted package with the external trust tuple in the plan. Earlier candidates
remain unchanged. CT01 supplies strict bounded JSON/JCS; exact CT02 helpers validate
product lineage, scope and synthetic authenticated actors; CT07 supplies detached
record/ref primitives. None of these fixture assertions authenticates a live owner.

## Sources, identity and representation

Closed JSON records carry kind/id/revision/payload Digests. A reference Digest is
SHA-256 of JCS `{kind,id,revision,payload}` and differs from the content Digest,
which is SHA-256 of the raw bytes decoded from canonical lowercase content_hex.
The latter is bounded synthetic fixture content, never an acquisition URL or path.
Length is the exact number of bytes, including zero. Boolean/numeric coercion,
non-NFC identities, duplicate keys, unknown properties and imprecise numbers reject.
Case and whitespace are preserved; they are not trimmed or folded into identity.

A source record binds exact immutable-content and producer-operation references,
explicit nonempty unique ordered source-lineage references, CT02 scope and nullable
declared/observed media observations. Null means unknown; no media vocabulary or
trust is inferred. Complete supplied source chains start at revision 1, bind exact
predecessors and cannot change scope. Current pointers, if supplied, select the
terminal version. A missing or stale source cannot support a positive operation.
One immutable-content reference cannot denote contradictory content or metadata.

The logical Artifact ID is JCS `["ct11.artifact", scope, target-name]`. Artifact
identity is immutable, non-recycled in the model and independent of content Digest.
An ArtifactRevision ID is JCS `["ct11.artifact-revision", artifact-id, number]`;
its record revision is always 1. The number advances only against an exact current
predecessor. Each revision binds its Artifact, content Digest/length, representation
observations, source, immutable lineage, producer, creation decision and predecessor.
Equal bytes may belong to two independent Artifacts and never merge their scope or
eligibility. Paths, storage keys, Provider handles, scans and receipts are not
accepted alternatives to these identities.

## Promotion and independent eligibility

`promote` binds source, target, scope, actor, purpose, idempotency identity,
expected-absent or exact current ArtifactRevision and the complete finite source
input cut. Predicate assertions bind this exact intent. The envelope's payload
Digest then covers the intent and complete ordered predicate references, including
authorization; replacing those references is a different request. This two-stage
encoding avoids a decision-reference/Digest cycle. The input
cut binds all supplied non-predicate records/current pointers and the lineage
snapshot. Initial promotion creates exactly one Artifact, a separate promotion
decision and one immutable content revision. A later promotion creates a creation
decision and one successor version. Promotion does not create eligibility.

The model has one writer. Competing absent/current requests reject without changes.
An idempotency key is scoped to this model's journal and shared across its mutation
operations. The same payload returns the detached historical result without any
state changes; a different payload or target rejects. Replaying an old positive
receipt does not move a current head or authorize fresh consumption.

`eligibility` separately binds the exact revision, scope/lineage, reason, current
BP03 assertion references and expected absent/current eligibility predecessor.
Only this BP02 fixture writer constructs eligible/not_eligible decision records.
The decision identity belongs to the exact content revision and its version counter
advances linearly; a new content version needs its own decision. Quarantine,
withdrawal, expiry, later findings, retention expiry, deletion and source revocation
are represented by new not_eligible decisions. Historic content and decisions stay
intact. A negative decision may consume refused/unknown safety/data assertions and
a no-longer-current source, but still needs complete, current, exact assertions and
a positive authorization assertion for that negative decision operation.

## BP03 and BP04 consumption seams

The fixed fixture predicate chain is classification/privacy/lifecycle/export,
content-safety/interpretation/scan, data-handling, then authorization. Every typed
BP03 assertion binds the entire exact request Digest and the preceding assertion
references; all records/current pointers are checked. Exactly one current assertion
may exist for each issuer/role/request combination. Selected permit cannot hide a
conflicting current refusal. Positive operations require every assertion to permit.
These permit/refuse/unknown assertions are finite adapter inputs; they do not define
or implement actual BP03 decision vocabularies, policy, trust, scans or signatures.
The source/input cut and action-specific request make assertions nontransferable
across transformations, revisions, scope, purpose, actor, recipient or destination.

`delivery.check` consumes the actual model's unique current eligible decision for
the exact ArtifactRevision plus a current source and fresh BP03 assertion chain.
It binds the recipient and destination as typed references. A successful check
returns only finite prerequisite conformance. It emits no DeliveryAttempt, receipt,
authorization, cleanup proof or platform Gate. BP04 transport, ordering, chunks,
retry, receipt reconciliation and convergence remain separate. Existing physical
observations are outside this model and cannot change its eligibility heads.

## History, atomicity and limits

Public inputs/results/snapshots are detached. All validation and output construction
precede state writes, so a rejection leaves state/history unchanged. Every observed
exact reference keeps its Digest binding across successful mutations. Source heads
cannot move backward within the observed model, and CT02 lineage bindings persist.
Newer external facts absent from every supplied view cannot be discovered locally.

`Model(history)` reconstructs state by revalidating and replaying the complete bounded
synthetic event journal in order. It rejects repeated events, broken expected heads,
source rebinds and invalid proofs. It does not deserialize caller-chosen output heads.
This proves deterministic finite replay, not durable storage, CAS, crash safety,
authenticated currentness or completeness of a real authority's journal.

Each record/request/current/lineage segment keeps the admitted 64 KiB primitive
budget. An envelope has at most 128 records and 512 KiB aggregate canonical segments;
fixture source bytes have a separate 8 KiB bound. A model has at most 32 mutation
events and 4 MiB aggregate history. These are local validation resource limits,
not platform Artifact size or retention rules. Schema resolution is offline/closed.
No content is rendered, parsed as executable input, downloaded or written to storage.
