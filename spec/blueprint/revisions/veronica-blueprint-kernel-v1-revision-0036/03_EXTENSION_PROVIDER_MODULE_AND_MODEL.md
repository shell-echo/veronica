# BP02 Capability Provider Artifact Transformation and Skill Content

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0036`. It refines BP02 Capability
Port/Profile identity, compatible evolution, classification's non-grant
boundary, scope binding, lifecycle checkpoints, and the minimum normalized
Provider definition/external-service/binding reference boundary. It also defines
the minimum Artifact identity, lineage, lifecycle and delivery-eligibility
boundary; transformation operation and semantic-completion boundary; and Skill
content revision and executable-bearing classification boundary. It makes no
acceptance, Contract, Application, Gate, Evidence, implementation, or maturity
claim.

Member 09 separately completes BP02 Module identity/lifecycle, normalized Provider
instance/configuration/activation, Skill installation/activation, offering and
selection/fallback, generic capability completion, interoperability mapping and
test/qualification/formal admission. It also records the explicit disposition of
Model/Tool roles, private caches, namespace implementation and set serialization.
BP04 retains Lease/fencing/resource ownership; BP03 retains trust and executable-
content safety. PublicExtensionPort activation requires separate BP05 freeze
semantics, not a BP02 eligibility flag. None of these meanings may be inferred
from the limited identity/content boundaries in this member.

## Capability Port/Profile identity

A `CapabilityPortId` identifies one BP02-owned capability semantic family in a
governed namespace. A `CapabilityPortRevision` identifies one immutable exact
semantic revision within one `CapabilityPortId`. A `CapabilityProfile` binds
exactly one `CapabilityPortRevision`. A `CapabilityPortProfileRef` is the sole
compound identity for a Port/Profile surface.

A PortRevision does not embed a Profile, select a Profile, or silently replace
a Profile. A Profile does not float across PortRevisions. A `ProfileSet`, when
retained, is a finite explicit collection of exact `CapabilityPortProfileRef`
values; it has no wildcard, provider-derived, `latest`, `current`, or implicit
membership meaning. Canonical identifier representation and Contract encoding
remain future Contract work.

A Port/Profile identity is valid only when its namespace, reserved-prefix
status, canonical form, and every exact referenced identity are known and
unambiguous. A collision, reserved or malformed form, unknown or stale
revision, duplicate compound reference, or attempt to treat an arbitrary string
and payload as a Port/Profile identity fails closed.

Content modality, media type, input or output representation, Provider,
Module, Skill, Model, marketing label, physical implementation, or successful
execution does not create identity, select a Profile, or establish
compatibility. It also does not collapse a distinct Capability/Operation into a
shared identity.

## Compatible evolution

Compatibility is explicit and scoped to exact predecessor and successor
`CapabilityPortProfileRef` values. It is never inferred from a similar name,
same PortId, numeric revision, suffix, representation, modality, Provider,
ordering, historical observation, or implementation success. Previously
declared identities remain immutable.

The evolution boundary distinguishes all of the following without treating any
of them as a runtime action:

- an existing semantic surface offered through a separately governed Provider;
- an interoperability mapping, which requires a separately selected decision;
- compatible revision/Profile evolution under one exact PortId; and
- a distinct capability semantic, which requires a new PortId and an independent
  Decision Revision.

The initial reserved capability-family candidates are not a permanently closed
universe. This distinction does not register, bind, install, activate, resolve,
dispatch, qualify, or otherwise make a runtime object available.

## Classification non-grant boundary

Each newly introduced PortId and initial PortRevision/Profile has one explicit
classification: `internal`, `experimental`, `remove`, `defer`, or
`target_public_candidate`. Its declaration records the exact identity, reason,
intended consumers, known risk, and review trigger. Classification is governance
vocabulary and a fail-closed boundary, not a lifecycle transition or permission.

Missing, unknown, stale, ambiguous, conflicting, or unclassified identities fail
closed for ordinary ClientApplication, Tenant, and Principal business surfaces.
Classification is never defaulted to `experimental`, a public class, or a
compatibility result. Direct, cached, headless, or previously observed access
does not bypass this boundary.

No classification grants discoverability, eligibility, admission, installation,
activation, resolution, dispatch, operation authorization, business use,
production use, compatibility qualification, formal admission,
PublicExtensionPort status, freeze input, or maturity. In particular,
`experimental` is not executable merely because it is classified. A later,
separately authorized and applicable minimum-test-admission decision may permit
only its exact stated restricted test boundary; this document neither defines
nor substitutes for that decision. `target_public_candidate` is intent only,
not a public, qualified, stable, activated, or otherwise committed surface.

Classification remains orthogonal to `CapabilityScopeRef`, visibility policy,
Kernel admission, Contract Stability Tier, authorization, security and data
predicates, Provider lifecycle, and the Discoverability, Resolvability, and
Dispatchability checkpoints. Those authorities may consume an exact
classification where separately authorized, but they cannot infer a missing one.

## Capability scope binding

`CapabilityScopeRef` retains the BP00 meaning of ownership, visibility, and
activation-target lineage. It is not redefined here and grants no eligibility,
authorization, checkpoint result, installation, activation, dispatch, business
use, production use, or maturity.

One governed Capability surface associates an exact
`CapabilityPortProfileRef` with an exact `CapabilityScopeRef` only through an
explicit BP02-owned binding. The binding preserves both identities and their
current revisions; it does not embed, synthesize, broaden, or silently replace
either one. Missing, unknown, stale, cross-lineage, conflicting, wildcard,
Provider-derived, classification-derived, or visibility-derived bindings fail
closed. A parent or shared scope does not imply every descendant, Tenant, or
Principal binding, and a narrower scope cannot be widened by reuse or cache.

The binding makes the surface addressable to later governed decisions only. It
does not prove that the surface is discoverable, resolvable, dispatchable,
authorized, safe, qualified, active, or implemented.

## Lifecycle checkpoints

Discoverability, Resolvability, and Dispatchability are three directed,
non-equivalent BP02 governance checkpoints. Each successful or denied result
binds the exact Port/Profile reference, exact scope reference, applicable
current input revisions, decision identity, reason, and the expected-current or
expected-absence boundary used by its owner. Contract encoding remains future
work.

- Discoverability governs whether an exact surface may be presented to one
  exact consumer boundary. It does not prove a usable Provider binding.
- Resolvability governs whether the exact surface can resolve to separately
  governed candidate bindings under current inputs. It does not authorize an
  operation or create a dispatch attempt.
- Dispatchability governs whether a separately authorized operation may
  proceed to BP04-owned attempt handling under current exact inputs. It does not
  itself supply final operation authorization, a Credential, budget/capacity,
  transport success, completion, qualification, or maturity.

No checkpoint result is inferred from the prior checkpoint, classification,
visibility, installation, implementation presence, a Provider observation,
historical success, cache contents, direct/headless access, or a matching name.
Revocation or drift of an applicable input blocks new downstream use and
requires a new governed result; it does not rewrite historical decisions.

BP03-owned security, data, isolation, Credential, and authorization predicates
are future exact inputs to the applicable checkpoints and operation boundary.
This revision defines their directed consumption seam but neither creates nor
defaults their outcomes. An unknown, missing, stale, or conflicting predicate
fails closed rather than becoming an allow result.

## Provider definition external service and binding references

A `ProviderDefinitionRef` identifies one Veronica-governed normalized Provider
definition revision. An `ExternalProviderServiceRef` identifies one governed
projection of an external service boundary. A `ProviderBindingRef` identifies
one immutable binding revision that explicitly associates exactly one Provider
definition, one external-service reference, one or more exact
`CapabilityPortProfileRef` values, one exact `CapabilityScopeRef`, and immutable
configuration references required to interpret the binding.

These identities are distinct. A Provider definition is not an external
service, and a binding is not a Provider process, instance, SDK object, session,
Endpoint, Credential, deployment, or availability observation. Provider-private
identifiers may be retained only as protected observations behind the Adapter
boundary and cannot substitute for any Veronica-owned reference.

Current use or revocation of a binding is expressed only by an explicit
BP02-owned lifecycle decision referencing the immutable binding revision and
its applicable current inputs. Process existence, configuration-file presence,
network reachability, a Credential, a model name, an Endpoint, cache state,
successful prior invocation, callback, or Provider assertion cannot create,
renew, restore, or widen that result. Unknown, stale, revoked, conflicting,
cross-scope, cross-lineage, or privately substituted bindings fail closed for
new use.

BP03 independently owns Credential, trust, isolation, data, and authorization
predicates. BP04 independently owns Provider leases, heartbeat, migration,
dispatch attempts, reconciliation, and operational convergence. This document
defines only the normalized identity/lifecycle consumption seam and does not
select a Provider, SDK, protocol, routing algorithm, deployment, or
implementation.

### Provider original-fact allocation

Provider Lifecycle Authority is the sole Veronica writer of the normalized
definition revision identified by ProviderDefinitionRef, the governed external
service projection revision identified by ExternalProviderServiceRef, and the
immutable binding revision identified by ProviderBindingRef. Each has a distinct
non-recycled logical identity and key within that authority allocation, exact
lineage/scope and immutable revision/Digest. No shared head supersedes unrelated
definitions, projections or bindings.

Creation atomically commits the identity/namespace claim, immutable revision,
its own current slot, idempotency disposition and durable publication intent
under that fact key. A successor compares its own exact current predecessor;
same request/payload replay returns the recorded result, while changed payload,
conflicting identity, stale comparison or widened/cross-lineage input conflicts.
Current binding use or revocation remains a separate explicit lifecycle decision
over exact immutable inputs. Issuing any of these facts grants no activation,
Credential, Lease, dispatch, admission or qualification.

The external service's original issuer owns its original service facts and
current dispositions. Provider Lifecycle Authority owns only the Veronica
projection and its verification/disposition knowledge. A projection binds the
exact independent source issuer, source identity/revision and content/protected
integrity, governing lineage, source verification and applicable currentness
inputs. Unknown authenticity, mapping, disclosure, revocation or currentness
cannot support a positive service projection or new usable binding. A candidate
observation remains unresolved and is not promoted by a matching name or Digest.

Lineage Authority alone owns canonical actor/identity and mapping facts when
required by the source seam. The projection references those independently
established exact facts; it neither creates a Lineage identity nor turns Lineage
into the Provider-definition/projection writer. External identifiers and Adapter
objects stay protected observations. BP03 source trust/read, Credential, data,
isolation and authorization predicates and BP04 physical/dispatch facts remain
independent inputs. Missing roots or inputs never default to inapplicability.

A binding is issued only after its exact definition, external-service projection,
profiles, scope and definition-bound configuration basis revisions are available
and currently applicable. None of those prerequisites may depend on the future
binding, its activation or a later binding-bound configuration. The two
configuration roles in member09 preserve this ordering and every original Ref meaning.

### Required Provider allocation cases

| Case | Input / event | Required result |
|---|---|---|
| P1 | Exact definition and independently sourced external projection with required Lineage facts | Provider Lifecycle Authority may issue its own facts; source issuer and Lineage keep their facts |
| P2 | Provider claim/Digest/Adapter object supplies its own source trust/currentness | No positive projection or usable binding; unknown stays unresolved |
| P3 | Definition-bound basis, then exact binding, then runtime configuration | Acyclic creation; each Ref/scope/Digest preserved, no activation inferred |
| P4 | Basis references future binding/activation, role changes in place, or private object replaces Ref | Reject |
| P5 | Basis role receives active runtime configuration decision | Reject; inert basis grants no runtime eligibility |
| P6 | Required basis/source/binding becomes superseded, withdrawn, mismatched or unknown | Stop new downstream use and require exact new references/decisions; preserve history and BP04 reconciliation |
| P7 | Binding/configuration-active is treated as final authorization, Lease or formal admission | Reject; all independent checkpoints remain |

## Artifact identity lineage lifecycle and eligibility

An `Artifact` identifies one logical BP02-owned content lineage. An
`ArtifactRevision` identifies one immutable exact content revision within one
Artifact. The identities are distinct and non-recycled. An ArtifactRevision
binds its Artifact identity, exact content Digest, content length, declared and
observed representation or media observations when known, immutable source
lineage, producer operation or source reference, and creation decision. Exact
field encoding and representation vocabularies remain future Contract work.

An object path, storage key, URL, filesystem arrival, Provider file or message
handle, upload receipt, cache entry, content label, or matching Digest does not
create or merge an Artifact identity. Physical deduplication may reuse bytes
only when later policy permits; it does not merge logical lineage, scope,
visibility, eligibility, authorization, retention, deletion, or audit facts.
Unknown, missing, stale, conflicting, cross-lineage, or non-canonical identity,
Digest, source, or expected-current input fails closed.

Staging observation, `ArtifactPromotionRequest`,
`ArtifactDeliveryEligibilityDecision`, physical delivery observation, and
cleanup or deletion knowledge are separate facts. A promotion request binds
one exact source revision, requested target or expected-absent Artifact
lineage, actor, idempotency identity, payload Digest, purpose, and current
authorization and predicate references. Same-idempotency same-payload replay is
the same request; same-idempotency different-payload or competing lineage is a
conflict and cannot create a successor.

Only Artifact Authority issues an immutable delivery-eligibility decision. Its
outcome is `eligible` or `not_eligible` and binds the exact ArtifactRevision,
scope and lineage, decision reason, applicable current BP03 predicate decision
references, and expected-current or expected-absence boundary. Quarantine,
withdrawal, expiry, later security findings, retention expiry, deletion, or
source revocation require a new immutable `not_eligible` successor decision;
they never rewrite prior decisions or content identity. Missing, unknown,
stale, conflicting, revoked, or lineage-mismatched predicate input cannot
produce `eligible`.

An `ArtifactScanDecision` is a BP03-owned security and data predicate input. A
scan pass, safe-looking bytes, content existence, successful upload,
promotion request, Provider assertion, historical eligibility, or delivery
receipt cannot issue or restore eligibility. Every delivery decision consumes
the unique current eligible decision and applicable current authorization and
policy inputs; BP04 owns transport delivery, retry, receipt reconciliation,
ordering, and operational convergence. Delivery success or failure cannot
rewrite eligibility, and eligibility cannot prove physical delivery.

## Transformation operation lifecycle and semantic completion

A `TransformationOperation` identifies one logical BP02-owned semantic content
transformation. Each immutable operation revision binds the exact operation
identity, source ArtifactRevision or other accepted immutable content
references, planned or existing target references, requested result semantics,
ordering and omission constraints, declared lossless or lossy intent,
applicable exact Capability Port/Profile and Provider binding references, actor,
idempotency identity, and immutable current input revisions. Selection,
projection, transformation, capability invocation, invocation attempt, and
physical delivery remain separate identities and authorities.

Creation uses expected-absence; every lifecycle successor uses one
expected-current revision and an immutable request/decision/revision chain.
Same-idempotency same-payload replay cannot duplicate the operation;
same-idempotency different-payload, stale predecessor, source/target
cross-lineage substitution, silent reorder or omission, undeclared lossiness,
or conflicting current input fails closed. BP03-owned operation authorization,
data-safety, trust-boundary, opaque-pass-through, and content-handling decisions
are exact directed inputs. This document neither creates nor defaults them.

Only the BP02 transformation semantic authority issues a completion decision.
Its exact outcome is `completed`, `failed`, `cancelled`, or `unresolved`, and it
binds the operation revision, accepted source cut, validated output references
when any, applicable current predicate decisions, reason, and expected-current
boundary. `completed` requires every required output identity, Digest, lineage,
ordering, omission, and lossiness obligation to be validated. A partial output
may be retained as an explicitly partial immutable ArtifactRevision, but it is
not the requested final result and cannot imply completion or eligibility.

A parser, decoder, model, Tool, Provider response, stream close, partial result,
timeout, exception, process exit, callback, receipt, delivery observation,
telemetry signal, or historical success is only an observation. It cannot
create, reorder, complete, fail, cancel, or resolve the semantic operation.
Unknown or possibly dispatched transport state does not imply semantic success
or failure; it remains unresolved until the BP04-owned attempt,
callback/poll/reconciliation, ordering, migration, and convergence boundary
provides the exact accepted observation required by a new BP02 decision. A
binding or predicate revocation blocks new continuation and completion use
without rewriting historical results.

## Skill package content identity and classification

A governed Skill content identity owns a lineage of immutable
`SkillPackageRevision` values. Each revision binds the exact closed content
set, canonical content Digest or manifest-of-content Digests, byte lengths,
provenance and source lineage, and the classification decision input. It is not
a Skill installation, activation, Module, Importer, manifest self-claim,
directory, package-manager entry, Provider object, Runtime session, or
qualification identity. Physical byte reuse does not merge logical Skill
identity, scope, visibility, lifecycle, authorization, or classification.

The BP02 content-classification decision has exactly three outcomes:
`declarative_only`, `executable_bearing`, or `unresolved`. `declarative_only`
requires the classifier's governed input to cover the entire exact closed
content set and all referenced or embedded content needed to interpret it.
Script, code, binary, command, installer, macro, active template, resource-
triggered behavior, dynamic download or loading behavior, or any content whose
execution behavior cannot be excluded is `executable_bearing` or `unresolved`;
it cannot be declared safe by an outer declarative wrapper.

Unknown, missing, stale, conflicting, partial, non-closed, masquerading, or
unresolvable content or classification fails closed as `unresolved`. A name,
extension, MIME claim, manifest self-claim, Importer, package format, install
location, Provider observation, previous classification, or historical
execution cannot prove `declarative_only`. Reclassification after content or
classifier-input drift requires a new immutable SkillPackageRevision or
classification decision as applicable; history is not rewritten.

Classification supplies only an exact directed input to BP03-owned provenance,
supply-chain, trust, isolation, Credential, network, file, process, data,
cleanup, revocation, and tenant-safety predicates. It grants no installation,
activation, resolution, dispatch, parsing, rendering, execution, minimum-test
admission, qualification, business use, production use, public compatibility,
freeze input, or maturity. The separately governed BP02 admission and lifecycle decisions in member 09 must
consume exact accepted BP03 predicate outcomes; classification cannot replace them.

## Ownership and deferred surface

BP02 owns the Capability identity, compatible-evolution, classification, scope
binding, checkpoint, normalized Provider reference/lifecycle, Artifact
identity/lifecycle/eligibility, transformation semantic lifecycle/completion,
and Skill package content identity/classification meanings in this document.
BP01 owns execution state, Context consumption, and final operation-authority
consumption. BP03 owns security, data, scan, Credential, isolation,
authorization, content-handling, and trust predicates. BP04 owns attempt, lease,
migration, transport delivery, retry, ordering, reconciliation, and operational
convergence. BP05 owns Witness, freeze, and evaluation.

This member's limited identity/content semantics remain distinct from the completed
BP02 lifecycle/selection/admission semantics in member 09. Its disposition section
specifies what is complete, implementation-private, a Contract encoding choice,
explicitly unselected or reserved to another owner. It introduces no extra
ProviderBindingProfilePairSet/ConformanceProfile entity, registry authority,
implicit cross-scope reuse or BP02-owned executable-content safety outcome.
The empty public-target decision does not waive any required Kernel obligation;
future concrete targets require their own accepted BP02 revision.

## Required fixtures

### F1: classification non-grant

| Case | Required result |
|---|---|
| Exact new PortId and initial PortRevision/Profile have one explicit classification with its required governance fields | The classification is recorded as vocabulary only; it creates no discovery, admission, installation, activation, resolution, dispatch, qualification, or maturity result. |
| Unknown, absent, stale, ambiguous, conflicting, or unclassified identity | Reject for ordinary business use. |
| Classification is inferred from a PortId, name, Provider, modality, prior revision, or observation | Reject; no default class exists. |
| `experimental` identity without a distinct applicable future admission input | Reject execution and all business or production eligibility. |
| `target_public_candidate` treated as public, qualified, stable, or mature | Reject. |

### F2: identity

| Case | Required result |
|---|---|
| One canonical namespace-valid PortRevision/Profile pair is presented as one exact `CapabilityPortProfileRef` | Verify the exact identity without broadening compatibility, lifecycle, or authority. |
| Namespace collision, reserved prefix, malformed or noncanonical form, unknown identity, stale revision, or duplicate compound reference | Reject. |
| Port-only, Profile-only, `latest`, `current`, suffix/name, modality, Provider, or arbitrary string-plus-payload substitution | Reject identity or compatibility inference. |
| Explicit compatible predecessor and successor references | Keep both exact references distinct; use the stated relation only where it is explicitly declared. |

### F3: scope and checkpoint separation

| Case | Required result |
|---|---|
| Exact Port/Profile and exact same-lineage scope are explicitly bound | Preserve both identities and permit only later checkpoint evaluation; create no eligibility or authorization by binding alone. |
| Missing, stale, cross-lineage, wildcard, Provider-derived, classification-derived, or visibility-derived scope binding | Reject. |
| Discoverability succeeds with no distinct current Resolvability result | The surface may be presented only within the exact consumer boundary; it is not resolvable or dispatchable. |
| Resolvability succeeds with no final operation authorization or Dispatchability result | No dispatch attempt is created. |
| Dispatchability is inferred from installation, Provider reachability, classification, cache, or historical success | Reject. |
| Applicable BP03 predicate is missing, stale, unknown, or conflicting | Fail closed; do not default a checkpoint or operation boundary to allow. |

### F4: Provider reference separation

| Case | Required result |
|---|---|
| Exact definition, external-service, Port/Profile, scope, and immutable configuration references form one binding revision | Preserve every reference and evaluate lifecycle separately; create no activation, authorization, lease, dispatch, or qualification. |
| Provider SDK object, process, instance ID, session, Endpoint, Credential, model name, or private callback ID is used as a Veronica binding identity | Reject. |
| Binding is unknown, stale, revoked, conflicting, cross-scope, cross-lineage, or privately substituted | Reject new use without rewriting historical decisions. |
| Process/configuration presence, reachability, Credential existence, cache, or prior invocation is treated as current binding authority | Reject. |
| Lease, heartbeat, migration, callback, reconciliation, or operational convergence is requested from the BP02 binding lifecycle | Stop at the BP04 boundary; no BP04 result is created here. |

### F5: Artifact lineage and eligibility

| Case | Required result |
|---|---|
| Exact immutable content, Digest, source lineage and expected-absence target are promoted under current inputs | Create at most one ArtifactRevision and a separate eligibility decision; create no delivery observation. |
| Object, file, URL, Provider handle, upload receipt or matching Digest exists without an Artifact decision | No Artifact identity, promotion or eligibility is inferred. |
| Scan passes without a BP02 eligibility decision | The exact BP03 predicate may be consumed by a later decision; no promotion or delivery eligibility exists. |
| Source, Digest, predicate, scope, lineage or expected-current is missing, stale, conflicting or substituted | Reject or issue `not_eligible`; never default eligible. |
| Delivery succeeds after eligibility is withdrawn or expires | Preserve the historical delivery observation, block new delivery, and do not restore eligibility. |
| Same idempotency identity is retried with a different payload or target | Reject as conflict; do not create a second lineage or successor. |

### F6: Transformation semantic completion

| Case | Required result |
|---|---|
| Exact source cut, target, lossiness/ordering obligations and current predicates produce validated required outputs | Only BP02 may issue `completed`; output eligibility remains a separate Artifact decision. |
| Parser/model/Provider returns partial bytes, closes a stream, times out, or reports success | Record only the supported observation; do not infer semantic completion. |
| Attempt is possibly dispatched or callback/reconciliation remains unknown | Keep the operation unresolved and hand transport convergence to BP04. |
| Source/target lineage, predicate, binding, Digest, ordering or lossiness input drifts | Block new continuation/completion until a new governed decision; preserve history. |
| Same idempotency identity carries different source, target or requested semantics | Reject as conflict; never reorder or overwrite the operation. |
| Partial immutable output exists | Mark it explicitly partial; it is neither the requested final result nor delivery-eligible by implication. |

### F7: Skill content classification non-grant

| Case | Required result |
|---|---|
| Entire exact closed content set is proven non-executable under current classifier inputs | The decision may be `declarative_only`; it grants no installation, parsing, execution or admission. |
| Script, code, binary, command, installer, macro, active template, dynamic load or resource-triggered behavior is present | Classify `executable_bearing` or `unresolved`; never declarative-only. |
| Name, extension, MIME, manifest, Importer, package location or prior execution claims declarative-only | Reject the inference. |
| Referenced content is missing, mutable, stale, conflicting or outside the classified closure | Classify `unresolved` and fail closed. |
| BP03 predicate is absent or the content/classifier input drifts | No install, activation, resolution, dispatch, execution, business or production use. |
| Classification is used as minimum-test admission, qualification or maturity | Reject; those require separate accepted decisions. |
