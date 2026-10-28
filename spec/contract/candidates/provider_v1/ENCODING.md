# CT10 finite Provider encoding

## Authority and scope

Accepted r27 is the sole architecture. The launcher verifies the complete package
and external acceptance tuple recorded in the plan. The catalog reproduces the
exact member03 Provider boundary and member09 common decision / Provider ownership
sections. It adds no lifecycle authority or public extension target.

CT09's exact code and schema are verified by content Digest and reused directly.
That implementation pins CT07, CT02 lineage/scope and CT01 strict parsing/JCS.
No SDK, registry, configuration manager, Provider service or dependency is installed.

This slice consumes Provider lifecycle facts through a finite BP02 owner assertion.
It does not implement F08 configuration or activation. A `lifecycle` record below
is a local fixture projection of an exact owner decision, not an authority-issued
ProviderActivationDecision. Its `permit`, `refuse`, `unknown` vocabulary tests the
consumption seam; it does not replace the architecture's configuration/activation
outcomes. Authentic issuer verification, real currentness, configuration payloads,
admission and resource facts remain their owners' later implementation work.

## Records and identity

All records use exact kind/id/revision/payload content Digests and typed references.
Each definition, external-service and binding native ID is the JCS string of
`[ct10.<kind>, [actor, owner-id], local-name]`. Its identity payload repeats the
fixed kind-specific namespace and exact owner reference. Labels retain canonical
NFC/case/whitespace; wildcard/latest/current selectors reject. Revisions are exact
bounded canonical counters; changing payload under the same kind/id/revision is a
rebind and rejects. A new exact revision is distinct and cannot silently update a
consumer's old reference. These identities are synthetic governed examples, not
actual registrations or claims that a self-declared owner is authenticated.

A definition retains its normalized content source and scope. An external-service
projection retains its separately governed integration reference and scope. Equal
integration refs, external accounts, names, endpoints or content cannot merge two
native identities. A binding retains exactly one exact definition, one exact
external service, one scope, a nonempty finite explicit array of Port/Profile
surfaces and the immutable configuration refs needed to interpret it.

Every supplied binding surface has its own exact current classification and
explicit scope binding. CT09 validates their native identity, namespace allocation,
classification uniqueness and scope/lineage. Surface entries are sorted by JCS
bytes and contain no duplicate compound; configurations are likewise an explicit,
nonempty, unique canonical sequence. This nested encoding creates no independent
ProviderBindingProfilePairSet platform entity. Definition and service scopes may
constrain the exact binding scope; contraction never supplies a missing surface
binding or an authorization grant.

Private observations can appear only as typed `protected-provider-observation`
references. No private object, Endpoint, Credential, session, model name, process,
instance, SDK handle, callback or configuration-file presence can replace a native
reference. Observation payloads, secrets and SDK objects are outside this schema.
Their protection/authenticity requires BP03; no observation values are returned.

## Lifecycle projection and current cuts

Each fixture lifecycle projection binds its BP02 owner, exact source decision,
immutable binding revision, scope, purpose, complete deterministic reference closure,
reason and prior projection. Its logical key is binding kind/id + scope kind/id +
purpose, without revision, disposition or source-decision identity. Supplied history
must form a complete linear chain from revision 1. A current pointer, when present,
must select its terminal version. Old bytes remain intact; pointer rollback, missing
predecessors, forks and same-version Digest disagreement reject. Across the complete
supplied history, each exact source decision may appear in only one projection
record. It cannot be reused for a new binding revision, scope, purpose, disposition
or projection successor; a new judgment requires a new exact owner decision.

A current positive projection is mandatory for new-use validation. The requested
binding, scope and purpose must match it exactly, and all native dependencies must
still be current and valid. Refuse/unknown or stale/missing inputs fail closed.
Configuration-source contents and their current validity are explicit BP02 fixture
predicates here; F08 will provide authentic configuration/activation decisions.
Presence, heartbeat, callback, prior success and cache observations do not restore a
positive input or prove cleanup. No projection is issued or advanced by this checker.

Every request binds the complete sorted current Provider-native cut (excluding
predicate records), the complete supplied lifecycle history and a Digest of the
entire finite CT09 database cut. The latter hashes bounded record/current/lineage
segments, without dropping unsigned rows. Provider current rows must belong to the
Provider database; CT09 currentness remains owned by its own checked database.
Predicates require exact owner/role, request Digest, deterministic transitive closure,
preceding predicates and current references. For each selected assertion, its
issuer/role/request-Digest key must identify exactly one current predicate in that
database. A duplicate or conflicting current assertion cannot be ignored by selecting
the permit. The same check runs on the nested CT09 consumption proof set before its
actual consumer is invoked. All required inputs must permit.
Unknown/refuse, missing/duplicate or stale proofs reject, even for direct/headless/
cached/internal requests. Predicate records are fixture assertions, not signatures.

The finite supplied view does not prove real-world completeness or freshness. This
consumer is stateless and does not authenticate observations or serialize lifecycle
writers. It cannot detect a wholly omitted external successor from an otherwise
self-consistent old view; current-owner proof acquisition is deliberately outside
this slice. Its linear-history checks reject contradictions within the supplied view.

## Actual checkpoint composition

`binding.inspect` validates reference structure and emits no use result.
`binding.use` additionally checks exact requested surface, binding scope, consumer
scope contraction, current positive lifecycle and separate BP03 security, trust,
Credential, isolation, data and authorization fixture predicates.

`checkpoint.consume` requires a real instance of the pinned CT09 Model and invokes
its actual `consume` method on the supplied exact request and proof references. It
accepts only resolution or dispatch checkpoints. The provider binding, selected
target, target classification/binding, scope, consumer, consumer scope, actor,
purpose and channel must agree with the outer request and binding. The resolution's
lifecycle reference must be the selected exact current projection; dispatch obtains
that reference from its separately validated current resolution. CT09 also rechecks
its own immutable history, live model head, fresh predicates and stage-specific
invariants. CT10 additionally checks applicable current predicate uniqueness in the
nested view; this is an adapter precondition, not a change to the pinned CT09 bytes.
Other future compositions must likewise establish unambiguous owner assertions.
A successful lifecycle check cannot manufacture a checkpoint; a positive checkpoint
cannot override a failed Provider check.

This operation only consumes a result. It does not apply/issue a checkpoint or mutate
the CT09 model. Inputs and outputs are detached. Each output retains false values for
operation authorization, activation creation, lease creation, dispatch creation,
resource cleanup proof and platform Gate. `binding_use_conformant` means only that
the supplied finite consumption conditions conformed; it is no runtime permission.

## Bounded validation and remaining work

Provider records are bounded at 64; CT09 records at its unchanged 128. Each record,
request, current cut, lineage snapshot and proof-reference segment retains the
admitted 64 KiB primitive budget, and their aggregate canonical segment bytes are
bounded at 512 KiB before domain validation. Both schemas are offline and closed;
unknown fields, remote references, reference cycles or conflicting bytes reject.
The checker adds no network/secret/installation or filesystem mutation path.

Remaining work includes F02 Artifact/Transformation/Skill, F08 Provider configuration/
activation, BP03/BP04 decisions, complete owner composition, Contract acceptance and
Application. This fixture result supplies none of those higher-level conclusions.
