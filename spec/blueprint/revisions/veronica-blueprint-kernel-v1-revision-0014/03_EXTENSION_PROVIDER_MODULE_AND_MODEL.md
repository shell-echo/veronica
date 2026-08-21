# BP02 Extension Capability Identity and Classification

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0014`. It refines only BP02 Capability
Port/Profile identity, compatible evolution, and capability classification's
non-grant boundary. It makes no lifecycle, acceptance, Contract, Application,
Gate, Evidence, implementation, or maturity claim.

It does not define Provider, Module, Skill, Model, Tool, Artifact, external
service, scope, visibility, cache, activation, resolution, dispatch, routing,
completion, mapping, qualification, restricted-test admission, or
PublicExtensionPort semantics. Those concerns remain separately selected BP02
work and cannot be inferred from the identity or classification defined here.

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

## Ownership and deferred surface

BP02 owns the identity, compatible-evolution, and classification meanings in
this document. BP01 owns execution state and final operation-authority
consumption. BP03 owns security, data, isolation, and authorization predicates.
BP04 owns delivery and operational convergence. BP05 owns Witness, freeze, and
evaluation.

This document does not introduce `ProviderBindingProfilePairSet`,
`ConformanceProfile`, Provider/Module/Skill identities, a namespace registry,
a ProfileSet serialization algorithm, Provider binding, cross-scope reuse, or
any executable-bearing content. A later slice must select and govern each such
concern independently.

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
