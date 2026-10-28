# CT50 finite environment encoding and owner model

## Authority and limits

Accepted r27 member11 and ADR-BP05-002-R1 assign the declarative environment and its
current/replacement/revocation disposition to BP05 Assessment Environment Authority.
BP00's VCS-neutral identity rule remains applicable. Original configuration,
activation, policy, resource and observation facts retain their existing owners.
The catalog is an exact byte-checked projection, not a new authority. Member09 and
member10 provide the restricted-test, comparison and Evaluation binding boundaries.

This is a finite conditional Contract oracle. Source cuts, BP03 authorization and
external consumer projections are protected supplied premises; this code cannot
prove their authentic issuance or connection to real services. It performs no Gate,
qualification, environment provisioning, activation, resource allocation, credential
release or actual execution. All `NO_GRANTS` flags remain false.

## Immutable content

An environment contains exactly encoding, kind, identity and content. Encoding is
`veronica-ct50-environment-jcs-v1`; kind is `EnvironmentRevision`. Identity is the
fixed environment authority, an issued ID and positive decimal revision. The
reference is kind `environment-revision`, owner/id/revision and SHA-256 of the
complete admitted JCS document. Environment is not a GateSubject branch. Unknown
kind, wrong owner, extra fields, non-NFC or implicit identity, floats, coercions,
framework objects and raw credential fields reject. The admitted CT01 strict JSON/JCS
and CT02 lineage schemas are reused through pinned code; serialization is not redefined.

Content binds purpose, supported usage (`restricted-test` or `deployment`), actual
CT02 scope, validity and all 23 named fact slots: lineage, Contract, dependency lock,
baseline, integration, platform, toolchain, build, dependencies, components,
configuration, activation, isolation, network, file, data, resource limits/classes,
topology, failure domains, clock/observation interfaces and operational owner.
A known slot binds nonempty ordered unique typed original-owner references and
supporting observation references. Each exact reference includes owner, identity,
revision and Digest; two current versions of the same logical source cannot coexist.
Original limits/topology/policy meanings remain in their source-owned facts, with
content and projection correspondence explicitly assumed by the protected source cut.
The environment never invents or repairs their values.

Unknown/unavailable slots carry explicit gap reasons. Only configuration and
activation support explicit not-applicable with a current source-owned absence-rule
reference. That rule's applicability is a protected premise, never inferred from
missing data. A gap-bearing description may be published but cannot yield a current
usable inspection. No absent slot defaults to zero, a host label or an inherited value.

The finite encoding supports at most 128 distinct environment source slots and
128 additional consumer inputs; the complete current cut is capped at 256 rows.
Individual collections, 48-event histories and admitted 65,536-unit JSON/depth/byte
limits additionally bound processing. These operational limits can reject larger
inputs and are not universal environment or deployment topology rules.

## Lifecycle, sources and publication

One `Model` represents one explicitly scoped environment owner identity, purpose
and CT02 actor/principal scope, with a pinned local Contract-input digest. This finite
model admits the Principal scope; it does not declare other CT02 scopes invalid in
future environment encodings. Configured lineage
is checked by the reused CT02 Snapshot. `create` binds expected absence; `replace`
binds the exact current disposition and next environment revision; `revoke` binds
the exact current environment and disposition. Actor, purpose, scope, logical time,
idempotency key and complete source-cut Digest are inside the request. BP03's
protected authorization binds that exact command, owner, decision identity and
validity. A denied/unknown authorization cannot change the environment head.
Revocation does not require the revoked environment's original sources to remain
usable; it still needs exact current targeting and authorization.

Source cuts bind the exact immutable environment and the complete declared source
closure, including consumer inputs on inspection. Every row binds original issuer,
required reference, current reference or explicit absence, disposition and monotonic
observation serial. Missing/unknown rows have no asserted current reference. Contradictory
same-serial dispositions, same-version Digest rebinding, unknown issuers, duplicate,
extra or missing rows reject. Known revoked or changed sources invalidate consumption;
missing, unknown, expired or older cuts are unresolved. Freshness requires the cut's
observed instant to equal the command instant. Only timely non-stale conclusive rows
can advance a known current source reference; fresh negative rows may record their
negative serial but cannot manufacture a current head. Denied publications roll back
all proposed source bindings/high water while retaining the independent authorization
audit. Unaccepted environment candidates do not reserve identities or Digests.

A successful lifecycle action atomically stages immutable content, one disposition
head and an untransported publication intent with the request Digest. Same-envelope
idempotent replay returns the original result, even after later state changes;
changed payload reuse rejects. Before-commit faults leave no effects; after-commit
response loss replays exactly once. Revision bytes and earlier decisions are never
rewritten. State and detached read views are checked against bounded history replay.
This is serial simulation, not a database, durable outbox or concurrency proof.

`inspect` rechecks the current environment, source closure and validity and emits
an owned assessment reference. Consumers require the latest exact assessment,
unchanged head and the same logical observation instant; a prior valid receipt is
not reusable at a later execution time. Logical ticks are trusted fixture inputs,
not a real clock service or a claim of synchronized physical clocks. A source update
not delivered to this finite model remains outside its knowledge; real adapters
must resolve current authenticated owners at the actual point of use.

## Exact consumer joins

Seven closed environment-only projections represent protected original-owner inputs:
restricted admission/execution, Profile/Witness comparison requirements and result,
deployment qualification, EvaluationProfile and evaluation execution. Each projection
has its named issuer, immutable identity/revision and typed payload Digest. They are
not complete upstream records and cannot replace CT44/CT47/CT48 or future Gate proofs.
Their references and every source dependency must be included in the fresh inspection
cut; their self-computed hash alone does not authenticate them.

Restricted admission and execution match implementation, environment, purpose and
scope; execution names that exact admitted projection. The environment's usage must
be restricted-test. A positive match reports binding consistency only, never permission
to run. Qualification comparison validates both individual admission/execution pairs,
each exact environment and every difference between the two content documents.
The supplied Profile/Witness requirement projection supplies the complete required
condition list; no missing comparison is repaired. Each condition binds both exact
fact-slot Digests, and independence and failure coverage stay explicit. An unknown
condition leaves comparison unresolved; a conclusive incompatibility blocks a comparable
result. This does not prove two real implementations or issue qualification.

Deployment/Evaluation inputs use pinned CT49 branch-specific Schema and canonical
subject Digest checks. They must reference one exact deployment, environment and
formal activation projection, the same EvaluationProfile and an execution in the
subject's declared coverage. The environment's activation-set reference must match
and its usage must be deployment. Restricted-test evidence is rejected as deployment
proof. This checks the environment-related projection of those typed subjects, not
the full filesystem/dependency resolution or Gate/evidence closure already separated
in CT49 and later F10.3/F10.4. Original owner source cuts must support the corresponding
content relationships; an intact or synthetically current reference cannot prove that
premise in production.

Any environment revision/source disposition change requires new inspections and
re-evaluation of affected admissions/applicability/results/readiness. Display names,
matching hosts or claimed equivalence never preserve them. Full Contract composition,
real source authentication, F10.3 Gates, F10.4 evidence/trust and Application remain
subsequent work.
