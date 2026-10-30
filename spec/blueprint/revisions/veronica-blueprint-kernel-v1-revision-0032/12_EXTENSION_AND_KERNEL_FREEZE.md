# Extension and Kernel Freeze

## Freeze eligibility is not activation

BP05 Kernel Freeze Authority owns `KernelFreezeDecision`. BP02 owns the exact
public-target declaration, compatibility qualification and each
QualifiedExtensionPortCandidate; ExtensionFreezeGate validates their required
coverage and does not activate a public port. KernelFreezeGate assesses the
complete Kernel subject and does not itself issue the freeze decision.

A KernelBaselineRevision is an immutable, lifecycle-neutral content subject. It
binds the complete accepted Blueprint/ADR and Application-facing Contract,
Application dependency lock, component baseline and integration, exact BP02
target declaration and candidate set, compatible support/upgrade/retirement
policy, all required Witness/applicability/profile revisions and supported
runtime/environment classes. It does not embed a future GateResult or freeze
decision in its own content Digest; this prevents a subject/evidence self-cycle.
Results and decisions bind that already-existing exact content from outside.

## Exact freeze-input matrix

All eight predecessor Gates are required. Their typed subjects resolve to the
exact corresponding references inside the same KernelBaselineRevision:

| Required predecessor | Required exact correspondence |
|---|---|
| ContractArtifactGate | The bound Application-facing Contract and accepted Blueprint/ADR closure. |
| ApplicationDependencyLockGate | The bound dependency lock, Contract, toolchain/platform and supply-chain scope. |
| ApplicationBaselineGate | The bound component baseline and that exact lock/Contract. |
| PlatformIntegrationGate | The bound integration revision and its exact component/configuration closure. |
| ExtensionFreezeGate | The bound BP02 target declaration and every exact qualified candidate/Profile; an explicit zero-member declaration still has a required verified result. |
| ReliabilityGate | The same KernelBaselineRevision and its ReliabilityProfile/workload/failure-domain obligations. |
| SecurityGate | The same KernelBaselineRevision and its exact security/data/authorization obligation scope. |
| CompatibilityEvolutionGate | The same KernelBaselineRevision, exact supported predecessor relation or explicit first-baseline rule, and support/migration/rollback policy. |

Each result must be current, passed and issued by its authorized result authority,
with a valid exact EvidenceManifest/Bundle and no unresolved required obligation.
A result for another Contract, platform, package/configuration, environment class,
Profile or baseline cannot be substituted. Expired, revoked, erased, inaccessible,
wrong-subject, contradictory or incomplete proof stops consumption. Missing
applicability is not an empty set. TF00 reports, Repository reviews, standalone
component tests, live dashboards and product scores are not these results.

## Freeze decision and public activation

KernelFreezeDecision binds exact KernelBaselineRevision, the complete eight-
result sequence in the table order, the passed KernelFreezeGate result, the exact
qualified target set, current policy/authority inputs, reason and decision actor,
idempotency identity, payload Digest, expected absence/current predecessor and
support/expiry conditions. Outcomes are `frozen`, `rejected`, `unresolved`.
Only a unique current frozen decision activates the exact public targets named
in its subject. It creates one immutable public activation binding per named
Port/Profile to that freeze decision; it cannot activate omitted candidates,
change their meaning or expand their compatibility window. For zero targets it
creates zero public bindings, while the whole Kernel freeze obligations remain.

The decision and its exact activation bindings commit together within Kernel
Freeze Authority with durable publication intent. BP02 consumers receive those
bindings through BP04 governed publication/application; they cannot infer them
from the candidate or the Gate result. A qualified candidate remains qualified
only until this separate positive decision. Duplicate same-payload application
cannot activate twice; a conflicting target set or stale expected head fails.
No operation authorization, Module admission or production grant is created.

Revocation or input invalidation stops new dependent admissions/activation/use
under their respective current-input rules and initiates authorized narrowing
and reconciliation for in-flight work. It does not erase the historical freeze,
automatically rewrite domain facts or pretend pending side effects vanished.
Re-freeze, upgrade and rollback are new exact baseline/decision chains. Reusing
old bytes never resurrects revoked trust, superseded authorization or fencing.
A new public target or breaking compatibility meaning returns to BP02 and the
Blueprint/Contract process; it cannot be installed as an extra frozen plugin.

## Compatibility and support commitments

Each frozen stable surface declares exact supported revisions/environments,
compatibility direction, migration requirements, deprecation window, error
behavior, support expiry, upgrade and rollback prerequisites. A changed Provider,
protocol role, dependency, model-specific requirement or representation cannot
silently widen that promise. Application-facing stable and public-extension
stable promises remain separate member-00 tiers; private persistence migration
and Adapter-private observations are not public surfaces.

An initial baseline declares no predecessor only under an explicit accepted
first-baseline rule. This removes absent-predecessor migration cases, never
negative evolution, integrity, isolation or replacement obligations. A later
baseline must identify its supported predecessor set and any break explicitly;
unknown compatibility blocks promotion. CompatibilityEvolutionGate cannot
invent a support promise merely because a happy-path test passed.

## Formal activation, deployment and production

After freeze, BP02 formal Module admission consumes applicable ModuleAdmissionGate
results and the exact frozen public surfaces. An internal/experimental surface
not activated by freeze gains no public compatibility or ordinary business right
through a Module package. No concrete post-freeze product Module is selected here.

Each formal installation, enabled state, active configuration and Provider
activation binds the same current FormalModuleAdmissionDecision. The complete
FormalProviderActivationSetRevision is bound by DeploymentRevision; omission of a
required activation or mixing test/formal authority is invalid. Dependencies
not supplied by Modules are covered by the exact Application/Kernel closure, not
hidden as ungoverned activations. Deployment qualification verifies only its
exact environment and workload/resource/failure-domain/operational boundary.

ProductionReadinessGate consumes passed DeploymentQualificationGate, the exact
post-freeze EvaluationGate/satisfied EvaluationDecision and all current formal
activation, reliability/security, operations and rollback inputs. An
EvaluationProfile binds the same deployment and activation set; passing a model
benchmark with another prompt/data set is not a readiness input. No readiness
result is a permission to send production traffic.

Production Approval Authority under BP05 issues immutable
`ProductionApprovalDecision` with `approved`, `denied`, `unresolved`, binding one
exact DeploymentRevision, current passed readiness result/evidence, formal
activation set, BusinessApplication/ClientApplication/Tenant purpose/scope,
validity/expiry, accountable authorized actor, policy, traffic/resource limits,
rollback/incident owner, idempotency and expected absence/current predecessor.
This authority owns platform production approval only; it cannot grant or widen
BusinessApplication commercial authority or replace BP03 final operation
permissions. Positive production use requires both the current exact approval
and all per-operation domain inputs. Expiry, revocation, drift or unknown
readiness blocks new production use and triggers authorized drain/reconciliation;
it never rewrites history or invents successful cleanup. Only the authority's
explicit current approved successor can authorize the bounded traffic scope.

## Required consistency cases

| Case | Required result |
|---|---|
| Exact eight passed current predecessors and KernelFreezeGate with valid evidence | Eligible for a separate freeze decision; still no automatic public activation. |
| Seven predecessors pass and one is unknown, expired or has a wrong subject | No frozen decision. |
| ExtensionFreezeGate passes but KernelFreezeDecision is absent | No active public port. |
| Explicit accepted target set is empty | Still require all eight predecessors and Kernel portability; activate zero public ports. |
| Unlisted target/qualified candidate appears in a freeze request | Reject inconsistent target closure. |
| Product Evaluation fails before a Kernel freeze | It is not a freeze predecessor and supplies no Kernel correctness conclusion. |
| Same exact Evaluation is required for the deployment's readiness after freeze | Require its current satisfied decision and evidence; failure blocks that readiness. |
| Test activation is reused under formal admission | Reject mixed authority even if implementation bytes match. |
| Deployment is ready but ProductionApprovalDecision is absent or expired | No production traffic permission. |
| Rollback points to an earlier revoked grant or public activation | New current authorization is required; historical success cannot restore it. |
| A Gate subject contains its own future result or decision Digest | Reject the circular subject binding. |
