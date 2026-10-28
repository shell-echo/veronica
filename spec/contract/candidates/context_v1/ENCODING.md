# CT07 detached payload and observation encoding

## Input and reference boundary

The launcher validates the complete accepted r27 package with the external tuple
recorded in the plan. Native fixture record kinds are source, cut, precedence,
target, context, workspace, execution, effects, checkpoint, migration, event,
snapshot and predicate. These labels identify candidate projections, not issued
platform types. In particular the execution projection is not a CT06 revision;
its lawful correspondence is an explicit BP01 oracle input pending full composition.

A record Digest is SHA-256 over JCS of the closed object containing kind, id,
revision and payload. A typed reference carries kind/id/revision/Digest. Resolution
requires exact existing bytes of the expected kind. Supplied current heads are
unique by kind/id. Same identity/revision cannot bind two Digests, including nested
or externally asserted references; Workspace applications preserve that binding
across requests. Initial retained reference bindings come only from the supplied
Workspace history closure. Each later application compares/persists only references
in the owner-bound request dependency closure, verified proof references and locally
generated successor. Unrelated database rows receive structural/internal-consistency
checks but cannot poison retained reference bindings or their later comparisons.
Historical immutable content is not required to be the latest
revision; its future consumption needs new current predicates for the exact cut.

Strict JSON, offline closed JSON Schema, exact 71-character Digest tokens and
canonical digit-only decimal counters are reused. Fixture counters are limited to
20 digits. Arrays are semantic sequences. Identity labels follow the existing
NFC/case/no-trim profile; ordinary content text is preserved without normalization.
Resource bounds reject explicitly, never truncate. No resolver uses network, Git,
`latest`, a filesystem content path or an untrusted schema URL.

## External owner oracle

The supplied database is a finite fixture assertion, not a trusted issuer. Source
metadata, execution projections, BP02 target results, BP04 migration/event records
and current slots must be authenticated by their real owners in a future system.
The checker cannot do that. Externally referenced actor, policy, lease/fence,
representation and other owner facts remain exact opaque references whose lawful
resolution/currentness is asserted by the relevant predicate; it is not implemented
by guessing a payload or loading a path.

Required predicate roles have fixed owners. Each binds the entire request Digest,
the Digest of its deterministic complete reference closure and the exact preceding
predicate references. Closure traverses JCS member order, retains array order,
deduplicates exact references on first encounter and rejects cycles. Native records
resolve recursively; opaque owner references terminate traversal. Thus a derived
copy cannot omit its ancestor from privacy/classification/lifecycle/handling
revalidation, and mode, actor, purpose, target, lineage or source drift requires
new exact predicates. Current permit, refusal and unknown are local oracle outcomes,
not alternative domain decision vocabularies. Missing, duplicate, stale, wrong-owner
or incomplete predicates reject. The conservative base sequence explicitly includes BP03 export before handling.
Handling follows source/security/owner predicates;
final authorization follows handling and binds its exact reference. No decision
can list itself as a request dependency.

The roles are deliberately conservative fixture checks over the complete action
cut, not mandatory new platform authorities or a universal dependency graph. BP03
privacy/consent/lifecycle/export/classification/content-safety schemas and their
actual policy-specific acyclic dependencies remain their own Contract scope.
Quality, trust/visibility contraction, capacity measurement, migration applicability
and source-role authenticity are owner assertions. Text length, a MIME label,
self-described trust or a successful tokenizer/Provider never supplies them.

## Context and sources

Sources distinguish creator, owner, author, lineage, provenance, origin, session,
invocation/completeness, representation, media, role and trust. Memory reuse binds
its source session. Model/Tool/Provider output binds an invocation and explicit
complete/partial/unknown observation; none implies semantic completion.

Derived sources retain exact parent records, per-parent retained/omitted unit
partitions, operation kinds, explicit loss mode, reason, uncertainty and depth.
Partitions are unique, complete and source-order-preserving. Lossless forbids
omissions. Recursive ancestry, one greater depth and the selected policy limit are
checked. Derived roles may not rise above any parent's declared precedence.
Fidelity, constraint retention, uncertainty adequacy, task suitability and trust
contraction require the exact quality/non-expansion oracle. They cannot be proven
from a coverage list; a false assertion by the fixture author is outside the model.
This profile permits ordered selection and compaction; arbitrary reorder/projection
policies need their own later encoding, not silent reinterpretation of these arrays.

Context entries equal the explicit selected cut in order. Each entry partitions
its source units into selected/omitted sets. Role order uses the supplied current
precedence record, without a hard-coded global priority vocabulary. Selected
representations match the current BP02 target exactly, and modes must be known by
the current policy. Each exact owner-measured amount fits its allocation; summed
allocations fit the target's capacity in the same unit. Over-limit or failed quality
rejects; a lawful degradation or changed target requires new records and predicates.
Opaque retention never implies a different mode or any control/dispatch permission.

## Workspace model

Initial governed heads are explicit synthetic fixture inputs. The model records
only detached Workspace revisions/current heads and its local replay/reference
claims; it is not a durable store or complete source database. Later requests must
supply all exact referenced source/decision records. Reads authorize the exact head.
Forks bind an immutable source cut, expected absence, sharing and non-expansion.
Each request explicitly binds `identity_cut`, the complete sequence of supplied
Workspace record references sorted by JCS bytes of their kind/id/revision tuples.
The BP01 workspace-identities fixture predicate attests that exact identity/absence
cut; all owner predicates bind its recursive closure and the entire request. A
record appended after those assertions does not match the cut and rejects. Adding
it to the request requires new exact predicates. Database inclusion alone creates
no authority or persistent identity claim. Expected absence checks this verified
cut plus retained observations, not only current heads. Predicate-valid applications
retain these bound identity observations even when a later request omits history;
invalid oracle applications persist no new observations. This finite oracle asserts
completeness/absence; enumeration alone cannot prove real-world nonexistence. Reads, forks and merges
have separate closed request branches. Only merge has outcome/policy fields; those
fields on read/fork reject structurally. Fork success is locally `forked`, not a
merge disposition. This does not introduce a platform outcome vocabulary.
Merge requests bind actor, purpose, source contribution, target head/lineage, explicit
policy/outcome and result cut. Cross-client or cross-Tenant merging rejects; same
Tenant across Principals still requires the exact sharing and authorization oracle.

This finite merge profile retains target sources in order and appends previously
absent contribution sources. It is not a general text merge policy. Only `merged`
with a successful expected-current comparison constructs one successor, causal BP01
predicate and publication identity. Conflict, denial and unresolved preserve the
head; a stale comparison records conflict. Exact replay returns its old result,
including after head movement, and never renews permission; changed payload under
that identity rejects. Source, outcome, policy and expected head are in that payload.
All checks precede the in-memory assignment. This is not a crash/CAS proof.
No file arrival, Runtime handle or collaboration edge resolves a conflict, and no
Workspace output becomes an eligible Artifact.

## Recovery and observation

A checkpoint closes over exact suspending execution/lineage, Context and History,
optional plan and step watermarks, Workspace head, side-effect watermark, applicable
Provider binding/protected observation and old Lease/Fencing. Optional absence is
explicit null. The suspended projection must retain that exact checkpoint and
predecessor. Recovery binds current lawful Context/History/Workspace, a greater
ownership generation, fresh lease/fence identity-revisions and exact applicable
provider. Migration, when required, is the unique current BP04 reconciled succeeded
record with exact source/target/checkpoint/cut/new fencing bindings. Failed/unknown
or stale migration rejects. The required BP01 recovery oracle binds applicability;
it cannot be inferred from Provider equality alone.

Pending effects remain explicit in the returned observation. This checker consumes
no checkpoint claim, creates no continuing execution and permits no resend/zero-use/
terminal inference. CT06 owns the separate continuation lifecycle; composing these
payload checks with that transaction is remaining work.

Reconnect is freshly authorized. Snapshots bind lineage, stream, projection,
retention, source execution cut and exact sequence/last-event anchor. Events bind
that same stream/projection/retention and an exact execution source. Execution phase
and outcome must agree; events cannot synthesize them. Each contiguous event is
linked to its predecessor and replaces only the previously observed source revision
of its own identity. Exact event duplicates are harmless. Skipped/reordered events
or source-chain gaps return an explicit gap with the known prefix; they never skip
an unknown transition. An outdated cursor reports a gap and converges from the
supplied governed snapshot. A cursor is not checked as a domain-state authority.
BP04's stream-reconciliation oracle, not this arithmetic, attests actual ordering,
retention/gap coverage and reconnect reliability. Returned observations and receipts
have no execution writer, cancellation, completion or side-effect authority.
