# Capability Lifecycle, Selection and Qualification

## Scope and authority

BP02 owns the semantics in this member. It completes the deliberately deferred
boundaries of member 03 without changing its identity, classification, scope,
checkpoint, Artifact or transformation rules. The term authority identifies one
logical writer, not a service or database. Every new concept remains Platform
Governance; none is promoted to Kernel Core. BP01 owns execution and Context,
BP03 owns security/data/Credential/accounting predicates, and BP04 owns physical
resource lifecycle, Lease/fencing, dispatch, delivery and reconciliation.

## Common governed-decision rule

Each definition, policy, package, configuration, selection and decision below has
an authority-issued immutable identity/revision and content Digest. Contract
encodes the canonical bytes, not new meaning. Each request binds its actor,
exact subject and scope/lineage, purpose, operation, payload Digest, idempotency
identity, applicable policy and current-input revisions, plus expected absence
for creation or the exact current predecessor for a successor. An absent scope
dimension is never a wildcard. Each owner serializes one current head per key.

The owner atomically commits its decision, any authorized local successor,
idempotency claim and durable publication intent. Cross-owner consumption uses
BP04 publication/application and reconciliation, never a hidden cross-context
transaction. Same key/payload replay returns the same outcome; changed payload,
stale comparison, mismatched Digest/lineage or competing current successors are
rejected without a new positive head. Denied/unresolved decisions are immutable
observations of that decision, not successful lifecycle transitions. Current
positive inputs are revalidated at each action boundary. Revocation prevents
new use; it does not falsify prior actions, erase usage or prove resource absence.

## Module content and installation

Module Lifecycle Authority owns `ModuleDefinitionRevision`, immutable
`ModulePackageRevision`, `ModuleInstallationDecision` and `ModuleEnableDecision`.
A definition states its consumers, exact supplied CapabilityPortProfileRefs,
required host/Contract interfaces, dependency ranges expressed as explicit
supported revision sets or an accepted compatibility relation, scope boundary,
upgrade/migration/exit policy and security classification. A package binds its
exact definition, content Digest, dependency closure, source/license/integrity
and supply-chain review references. Package presence is an observation only.
Verification against an exact trusted content Digest checks integrity, not issuer
authenticity. A signature or attestation supports bounded authenticity only after
verification under current BP03-owned signer, provenance and trust predicates;
self-asserted or historically trusted signatures do not supply those predicates.
None of presence, integrity or authenticity is admission, installation, execution
or compatibility.

`ModuleInstallationDecision` is `installed`, `denied` or `unresolved` for one
exact package, environment, purpose and scope. `installed` requires the current
purpose-specific admission described below and a BP04-proven installation
outcome. Unknown side effects remain unresolved and block identity/path reuse.
Installation can stage inert files; it cannot authorize module code execution.
An installer executor acts only on its exact authorized intent and cannot issue
the lifecycle decision. `ModuleEnableDecision` is `enabled`, `disabled`, `denied`
or `unresolved`; enabling requires the current installed decision, applicable
admission and isolation/data/security predicates. Enabling supplies a lifecycle
predicate only, not Provider activation or final operation authorization.

Uninstall, disable, upgrade and rollback are new governed requests/decisions,
never pointer replacement. Disable narrows new use before drain; BP04 reports
resource cleanup. Uninstall completion requires exact cleanup and retained-data
policy disposition; unreachable resources remain unresolved. Upgrade binds old
and new package/Contract/configuration revisions, migration and compatibility
inputs, no-dual-writer cutover and an explicit rollback target. Rollback cannot
restore revoked trust, credentials, grants, data visibility or stale fencing.

## Provider configuration and activation

Provider Lifecycle Authority owns `ProviderConfigurationRevision`,
`ProviderConfigurationDecision`, `ProviderActivationDecision` and normalized
`ProviderInstanceRef`. Existing ProviderDefinitionRef, ExternalProviderServiceRef
and ProviderBindingRef retain member 03 meanings. Each configuration revision
uses one of the two disjoint roles below and binds the exact definition and
role-specific binding/basis inputs, supported profiles, protected endpoint and
transport references, non-secret settings, protected CredentialRefs and their
purpose, scope and content Digest. It never embeds secret material.

Configuration decision outcomes are `active`, `inactive`, `denied`, `unresolved`.
An active configuration needs a current enabled installation when package-based,
or the separately admitted external-service integration boundary when service-
based, and current BP03 inputs. Configuration validation alone is not activation.
Activation outcomes are `active`, `draining`, `inactive`, `denied`, `unresolved`.
An active decision binds configuration, binding, instance and resource identities,
exact scope/purpose, admission identity, current BP03 predicates, BP04 capacity
and Lease/fencing decisions and an expected-current comparison. BP04 alone owns
the resource allocation/Lease facts; BP02 owns semantic capability-use eligibility.
Only the conjunction of current activation, Dispatchability and final operation
authorization permits work. Process reachability and heartbeat cannot reactivate.

An active instance is one governed use boundary, not a framework object or an
external account. Drain forbids new work and accounts for all in-flight effects;
revocation blocks new use immediately while BP04 reconciles pending effects.
Unknown stop/destruction never becomes inactive-with-proven-cleanup. Binding,
configuration, scope or admitted purpose changes require a new activation, and
current decisions cannot move between minimum-test and formal authority.

### Acyclic Provider configuration roles

Provider Lifecycle Authority issues ProviderConfigurationRevision in two disjoint
governed roles. The role is fixed for one non-recycled configuration identity;
changing role requires a distinct identity. Each identity has its own current
slot and uses the common governed-decision rule.

A definition-bound binding basis names one exact Provider definition, external
service projection, supported profiles, scope and immutable non-secret or
protected configuration references needed to interpret a future binding. It
contains no ProviderBindingRef, activation or Provider-instance dependency. It
is inert interpretation material and cannot receive an active runtime
ProviderConfigurationDecision or support activation by itself. Its current head
and applicable BP02 disposition must be established before issuing a binding.

A binding-bound runtime configuration names one already issued exact binding,
its definition and the binding's exact basis revisions, supported profiles,
protected endpoint/transport and Credential references, purpose, non-secret
settings, scope and content Digest. Its scope and interpretation must agree with
that binding and basis. Only this role may receive the existing active/inactive/
denied/unresolved ProviderConfigurationDecision, under all existing installation
or external-integration and BP03 requirements. Configuration active is still
not Provider activation, Dispatchability, final authorization or physical use.

The creation order is definition and external-service projection, inert basis,
binding, runtime configuration, then applicable configuration/activation decisions.
No reference may close a cycle through a future binding/configuration/activation.
Superseded, withdrawn, mismatched or unknown required basis, binding, source or
current predicates blocks new downstream use. Changed interpretation requires
new exact basis/binding/runtime-configuration references and applicable new
decisions; pointer replacement or cache success cannot preserve eligibility.
BP04 alone reports resource/Lease/fence and effect knowledge. The order neither
installs nor executes Provider code and adds no public Port or Kernel type.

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

## Skill lifecycle and interoperability

Skill Lifecycle Authority owns `SkillInstallationDecision` and
`SkillActivationDecision` over exact member-03 SkillPackageRevision/content
Digests. Installation binds importer provenance, scope, permitted representation,
immutable output closure and current BP03 handling/safety predicates; outcomes
are `installed`, `denied`, `unresolved`. Activation is `active`, `inactive`,
`denied`, `unresolved`, requires the current installation and exact scope,
purpose, source cut, safe interpretation mode and authorization chain. Active
content alone cannot authorize a tool, expand Context trust, execute code or
register a capability. Skill data is not the importer Module. Executable-bearing
content additionally requires its admitted Module/provider execution boundary.

Share, revoke, update, uninstall and re-import bind current predecessor and new
exact content; no copy restores revoked access. Tenant-shared and Principal-
private MCP/Skill cases use the same exact scope and BP03 current-access rules;
being in one Tenant is not access. These cases define governance obligations,
not MCP/Agent Skills wire compatibility or mandatory pre-freeze protocol support.

Interoperability Mapping Authority under BP02 owns any
`InteroperabilityMappingRevision`: it binds exact protocol specification revision,
SDK revision, implementation revision, Client/Server/Adapter/Importer/Renderer
or scoped-gateway role, input/output Port/Profile references, representation,
loss/order/completion and error mapping. Each direction is separate. An unknown
mapping fails closed; the name MCP, a shared SDK, payload shape or successful
call cannot establish it. No concrete protocol role or mapping is selected here.

## Offerings and deterministic selection

Offering Authority owns `CapabilityOfferingRevision` for one exact binding,
Port/Profile, configuration and scope. For model use, `ModelOfferingRevision`
also binds Provider-neutral supported input/output representations, required
model-role compatibility, context capacity constraints, completion semantics,
usage dimensions, and protected model-revision observation. Tool offerings bind
operation semantics and side-effect/reconciliation capabilities separately.
Neither offering is execution authorization or a fixed universal modality/model.

Selection Authority owns `CapabilitySelectionPolicyRevision` and
`CapabilitySelectionDecision` (`selected`, `no-match`, `unresolved`). The policy
binds deterministic candidate eligibility filters, ordered preference/tie-break
rules, cost/latency constraints as inputs, and explicit fallback conditions.
A selected decision binds the exact immutable eligible-candidate sequence,
requirement/Profile/scope/representation/source-cut inputs, policy and current
lifecycle revisions, selected offering/binding, reason and comparison head.
Known complete input with no eligible candidate is no-match; missing/stale or
conflicting input is unresolved. No backend chooses undeclared candidates.

Reselection/fallback is a new decision with exact predecessor and reason. Before
known-not-dispatched work it still requires new current authorization and BP01
Context re-evaluation for changed model/representation/capacity. Possibly-
dispatched work must reconcile under BP04 before another side-effecting target
can be used. A model name/endpoint swap cannot preserve an incompatible decision
or silently change semantic operation identity. BP01 constructs Context;
selection cannot authorize truncation, discard source provenance or own usage.

## Generic capability semantic completion

Capability Operation Authority under BP02 owns `CapabilityOperationRevision`
and `CapabilityCompletionDecision`. The operation binds exact Port/Profile,
requested semantic action, immutable input/source cuts, expected outputs or
explicit no-output requirement, completion/loss/order obligations, and BP01
invocation plus BP03 authorization and accounting references. It is not an
InvocationAttempt, Provider callback, transformation operation or AgentRun.

Completion outcomes are `completed`, `failed`, `cancelled`, `unresolved`.
`completed` requires exact requested semantics and all required validated output
revisions (including independent Artifact eligibility where required), current
scope/predicate inputs and no unresolved relevant side effect. `failed` requires
conclusive failure; `cancelled` requires an authorized cancellation plus known
convergence of required effects; lack of a callback or a timeout is unresolved.
Partial content is retained as partial and cannot satisfy a missing output.
Same-operation completion consumes one expected-current predecessor. Conflicting
final observations remain unresolved rather than choosing the latest arrival.

Member-03 transformation lifecycle remains its own semantic authority; this
common capability boundary references that exact decision when transformation
is the requested operation, never creates a competing completion writer.
BP04 owns dispatch knowledge and transport receipts, BP01 owns execution terminal
state, and BP03R1 owns usage/settlement closure. Any of those can remain unresolved
independently. Transport success, final bytes, low cost or telemetry never implies
semantic completion, successful execution or zero usage.

## Restricted test admission, qualification and formal governance

Test Admission Authority under BP02 issues `MinimumTestAdmissionDecision` with
`admitted`, `denied`, `unresolved`. It binds an exact package or external-service
integration, Provider/configuration/binding, Port/Profile, subject source/Digest,
license/supply-chain/security reviews, isolation/credential/data/network/file/
process/resource limits, exact synthetic test purpose/fixture/environment,
expiry, cleanup and reconciliation owner. Its sole purpose is restricted tests
needed to obtain compatibility/replacement evidence. It does not depend on
formal Module admission or a frozen public port; this breaks the bootstrap cycle.
It cannot authorize ordinary ClientApplication/Tenant/Principal business traffic.
No test execution precedes its current positive decision and independent BP03
operation authorization. Unknown cleanup blocks reuse and further testing.

`admitted` requires the exact closed subject/source/configuration set, complete
current positive license, supply-chain and BP03 security/data/isolation/Credential
predicates for the bounded purpose, enforceable declared limits, a current exact
test environment, an authorized cleanup/reconciliation owner, and no unresolved
prior effects or conflicting admission head. This is permission to attempt only
that restricted test, not a positive outcome of the test. Missing, unverifiable,
stale, conflicting or incomplete required inputs, unknown applicability or cleanup
produce `unresolved`; with all required inputs conclusively resolved, any failed
predicate, prohibited purpose or unsupported limit produces `denied`. Only when
all required predicates are positive and current can the result be `admitted`.

Compatibility Qualification Authority issues `ExtensionPortQualificationDecision`
(`qualified`, `rejected`, `unresolved`) for exact Port/Profile/Contract semantics,
implementation source/configuration and environment scope, applicable BP05
Witness results and valid evidence. `qualified` creates a
`QualifiedExtensionPortCandidate`, not an active PublicExtensionPort. BP05
ExtensionFreezeGate consumes those candidates and KernelFreezeDecision alone
activates the exact frozen public set. One implementation's admission or a
passing framework call cannot qualify a profile. Test purpose remains test only.

`qualified` requires the exact accepted target/Profile/Contract and total applicable
obligation map, the required independent real implementation pair under current
restricted-test admission, every applicable conformance and replacement Witness
obligation passed, complete authentic/current/subject-matched evidence, and known
successful required cleanup with no unresolved relevant effect. Evidence integrity
alone cannot turn a failed execution into qualification. Missing, stale, conflicting,
unverifiable or incomplete required inputs or any unresolved obligation produce
`unresolved`; when the full required input set is conclusive, a failed obligation
or proven identity/independence/scope violation produces `rejected`. Qualification
cannot be positive while a required result is failed or unresolved. With the explicit
empty target baseline below there is no target for a positive per-Profile decision.

After Kernel freeze, Formal Module Admission Authority issues
`FormalModuleAdmissionDecision` (`admitted`, `denied`, `unresolved`) binding
Module package/content, exact frozen Kernel/Contract/public profile inputs,
compatibility/security/supply-chain evidence, support/upgrade/exit policy,
environment and scope. `admitted` additionally requires a current positive exact
KernelFreezeDecision, every named public Profile activated by that decision,
complete positive compatibility/security/supply-chain predicates and a current
passed `ModuleAdmissionGate` for the same exact ModulePackageRevision and frozen
Kernel/Contract/Profile/environment scope, with all required evidence authentic,
valid and complete and no unresolved effect or conflicting current head. BP05
owns that Gate definition/result; until its accepted semantics and applicable
Contract are available, this admission cannot become positive. Missing, stale,
conflicting, unverifiable or incomplete required inputs or an unresolved required
result produce `unresolved`; if all required inputs are conclusive, a negative
predicate or failed Gate produces `denied`. A Gate pass is eligibility only, not
this authority's admission decision. Its installation, enabling, configuration-active
and Provider activation decisions all bind that same formal admission identity.
A `FormalProviderActivationSetRevision` is the explicit complete set of these
exact activation chains for one deployment scope; its owner is Formal Module
Admission Authority and each member's lifecycle decision still has its own owner.
The set is current only when every member and dependency input is current. It
neither reissues member decisions nor combines a test admission with a formal one.
Production readiness consumes the set; production authorization is separate.

## Disposition of previously deferred BP02 concerns

Member 09 completes Module definition/package identity and lifecycle, normalized
Provider instance/configuration/activation, Skill installation/activation,
capability/model offerings, deterministic selection/fallback, generic capability
completion, interoperability mapping and test/qualification/formal admission.
`ProviderInstanceRef` denotes the exact authority-issued semantic use boundary
bound by its activation; it never identifies a process, account or physical Lease.
Model and Tool are offering/operation roles over exact Port/Profile semantics,
not universal standalone domain entities or a fixed modality enumeration.
Concrete model/tool/protocol targets remain unselected, as explicitly stated below.

Lease/fencing/resource facts remain BP04-owned. BP03 retains executable-content
safety and provenance/trust predicates. BP05 must supply PublicExtensionPort
activation through its separate freeze semantics; member 09 supplies eligibility
only. None of these owner boundaries is silently filled by a BP02 lifecycle flag.
Caches are implementation-private derived copies subject to existing Context,
Artifact and BP03 retention/access rules; they create no canonical cache authority
or compatibility promise. A cache requiring new authoritative state is outside
this disposition and returns to the owning Blueprint slice.

No `ProviderBindingProfilePairSet` or `ConformanceProfile` platform entity is
introduced: member-03 exact binding/Profile references and explicit finite closure
are sufficient for this scope. Namespace validity/issuance remains governed by
member 03, while registry storage and lookup are implementation-private; a
registry cannot invent an identifier or class. ProfileSet serialization is future
Contract encoding of the existing exact finite-set meaning. Cross-scope reuse
remains prohibited except through the explicit existing BP03 grant/share rules;
copying a package or configuration grants no new scope.

## Explicit initial public-target baseline

Capability Governance Authority under BP02 selects an explicit initial
Kernel-v1 public-extension target set of **zero members** for this revision.
This is a deliberate architecture-first boundary: no exact Port/Profile has an
accepted business consumer, supported compatibility window and independent
real-implementation qualification scope in the selected upstream content.
The decision does not infer emptiness from a missing file or failed experiment.
No Port/Profile identity is registered or classified by this selection, and no
internal/experimental declaration becomes a target. Kernel v1 has no public
extension compatibility promise until a subsequent BP02-owned revision selects
exact target members and their complete applicable obligations.

An empty set means only that the Extension replacement/qualification member
matrix has zero rows. Kernel/Core, multi-agent, recovery, isolation/security,
usage and vendor-neutral observability obligations remain mandatory. Internal
capability test fixtures still obey identity, classification, scope, admission,
checkpoint and authorization rules. Selecting a new target later requires a new
BP02 decision/revision, its own Profile-specific applicability and BP05 Witness,
qualification and freeze evaluation. No wildcard or implicit target is allowed.

## Required architecture consistency cases

| Case | Required result |
|---|---|
| Valid immutable package is staged with current restricted-test admission | Only its exact test installation is eligible; no business/formal use. |
| Test admission tries to require already-qualified formal activation | Reject the circular dependency; qualification runs use restricted test authority. |
| Correct current package/configuration/binding/Lease chain and operation authorization | Permit only the exact bounded action, not another scope or purpose. |
| Same idempotency key with changed package/configuration/subject | Reject and preserve the current head. |
| Active Skill is offered as tool authorization | Reject; content and final operation authority remain separate. |
| Fallback occurs after possible external dispatch without reconciliation | Block second effect; selection cannot erase uncertainty. |
| Final transport receipt with incomplete required Artifact/output | No completed semantic decision. |
| Model offering changes Context capacity or representation | Require new selection and BP01 Context re-evaluation; no implicit truncation. |
| Principal-private asset is requested as Tenant-shared | Reject widening even with valid installation and equal bytes. |
| Test-installed/configured Provider is inserted in a formal activation set | Reject mixed authority, even if source and binary are identical. |
| No public targets are selected explicitly | Zero extension-member rows only; all Kernel obligations remain. |
| Empty/unknown target mapping or unknown protocol role is self-asserted | Reject; it is not the explicit accepted empty-set decision. |
| Disable/uninstall reports timeout or uncertain cleanup | Preserve unresolved effects and prevent reuse; no fabricated absence. |
| A new target is added only in Contract or by a Provider | Reject; return to the BP02 architecture owner. |
| Package exists or carries an unverified signature | Presence alone is an observation; no issuer authenticity or admission. |
| Admission binds a failed but authentic review | Denied when all inputs are conclusive; never admitted. |
| Qualification binds authentic evidence of a failed required Witness | Rejected when the complete inputs are conclusive; never qualified. |
| Any required admission/qualification input is missing, stale, conflicting or unresolved | Unresolved; no positive decision. |
| Formal admission has positive package reviews but no exact current passed ModuleAdmissionGate | Unresolved; no formal admission or activation chain. |
