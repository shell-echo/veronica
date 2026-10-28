# CT22 finite encoding and trust boundary

Closed JSON Schema 2020-12 definitions, NFC case-sensitive text, bounded canonical
JSON and SHA-256 references reuse the admitted CT01/CT02/CT15/CT18 machinery.
Nested authorization requests/databases are checked by the actual CT15 schema and
owner, never an open object escape hatch. No remote schema retrieval is allowed.
The catalog contains byte-pinned excerpts of accepted r27, not new authority.

One principal profile uses actual CT02 product/Tenant lineage and authenticated
actor projection from the CT15 bootstrap. Bootstrap allows grants/revocations only;
final authorizations must be issued after owned handling. Logical data identity
retains scope, owner actor and representation across immutable revisions. Source
cut, content Digest and provenance remain exact per revision. Digest equality
never collapses identities. One handling context covers a complete nonempty set of
logical sources from one cut and one requested representation; transformations and
mixed-representation requests require later profiles.

DataClassRef is the tuple `["data.class", namespace_owner, local_identity]`.
The identity space is governed open: a current accepted registry lists owners,
entries/applicable representations and permanent retired identities. It is not a
fixed class enum and is separate from representation/disposition labels. Registry
revision is an exact reference independent of the unversioned class tuple.

Classifier policy pins registry/classifier revisions, expected evidence issuer and
authority, complete exact evidence refs, coverage dimensions and explicitly mapped
output combinations. The selected `jcs-v1` order compares canonical JSON bytes,
without silently sorting caller sequences. Evidence refs, coverage, class outputs,
policy sets and handling classification entries must be unique and ordered.
Evidence additionally must be unique by authority and logical evidence identity;
two revisions cannot manufacture two independent observations. Every item binds
subject, source, representation, provenance, classifier and registry. Its record
reference supplies immutable identity/revision/Digest. Only complete evidence and
known applicable mapped outputs can yield `classified`.

Malformed, reordered, mismatched or stale classification input rejects atomically
and preserves the head. Explicit domain unknowns (missing records, inactive policy,
unaccepted registry, incomplete/conflicting evidence, unmapped/unknown classes or
incomplete coverage) may create an `unresolved` successor with empty outputs.
Classified outputs are nonempty. Both issuance and consumption recompute the
same predicates. A classified result by itself grants no access.

Handling context binds exact actor, action, purpose, source cut, destination,
environment, target, payload Digest and representation. It enumerates complete
source coverage. Handling entries contain exact owned current classification refs
and their exact output lists, in `jcs-v1` total order. All four protected predicate
roles (privacy, lifecycle, export, safety, in that fixed role order) are required
by this finite profile and bind the same context and complete classification
sequence. Unknown/missing/drift yields unresolved; explicit policy/predicate denial
yields denied. Only allowed may be consumed. These protected predicates do not
implement later F05 owner decision lifecycles.

An authorize request carries a real CT15 request and exact current handling/context.
The adapter first revalidates handling, then CT15 independently authorizes or
restricts the operation. An immutable adapter fact binds the resulting CT15 decision,
its handling predicate and owned handling/context. A repeated CT15 idempotency key
cannot rebind that fact to a new handling decision. Consumption must present the
same binding, current allowed handling and current authorized CT15 decision;
all data/registry/policy/evidence/predicate/context/grant inputs are checked again.
Standalone CT15 outside this adapter does not establish F05.1 provenance.

Classification and handling use distinct issuer/idempotency spaces and CAS heads.
Source logical identity, reference bytes, semantic-slot uniqueness and observed
revision high-water survive successful requests and detached replay. Unknown
successors block older positives. Exact historical request replay returns its
original historical result, not a fresh action grant; malformed supplied bytes
are checked before cache lookup. New consumption always uses a fresh idempotency
identity and revalidates current inputs.

Own and nested current databases are limited to 64 own rows/512 KiB envelopes;
common primitives/emitted rows retain their admitted bounds. Journals are at most
64 events/8 MiB. Actual owner state, adapter binding, decision, event, publication
intent, idempotency and learned knowledge are staged and published atomically in
memory. Exceptions publish none of them. This is a serial fixture model, not a
production storage or cross-context transaction implementation.
