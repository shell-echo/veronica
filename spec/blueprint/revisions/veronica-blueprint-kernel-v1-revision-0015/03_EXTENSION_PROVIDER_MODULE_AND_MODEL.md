# BP02 Capability Identity Scope Checkpoints and Provider Binding

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0015`. It refines BP02 Capability
Port/Profile identity, compatible evolution, classification's non-grant
boundary, scope binding, lifecycle checkpoints, and the minimum normalized
Provider definition/external-service/binding reference boundary. It makes no
acceptance, Contract, Application, Gate, Evidence, implementation, or maturity
claim.

It does not define Provider implementation instances, leases, Module, Skill,
Model, Tool, Artifact, cache, complete offering/routing/fallback, operation
completion, interoperability mapping, installation, activation,
restricted-test admission, qualification, formal Module governance, or
PublicExtensionPort semantics. Those concerns remain separately selected work
and cannot be inferred from the boundaries defined here.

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

## Ownership and deferred surface

BP02 owns the Capability identity, compatible-evolution, classification, scope
binding, checkpoint, and normalized Provider reference/lifecycle meanings in
this document. BP01 owns execution state and final operation-authority
consumption. BP03 owns security, data, Credential, isolation, and authorization
predicates. BP04 owns attempt, lease, migration, delivery, reconciliation, and
operational convergence. BP05 owns Witness, freeze, and evaluation.

This document does not introduce `ProviderBindingProfilePairSet`,
`ConformanceProfile`, ProviderInstance, Module/Skill identities, a namespace
registry, a ProfileSet serialization algorithm, cross-scope reuse, complete
offering selection/routing, Provider activation, or any executable-bearing
content. A later slice must select and govern each such concern independently.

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
