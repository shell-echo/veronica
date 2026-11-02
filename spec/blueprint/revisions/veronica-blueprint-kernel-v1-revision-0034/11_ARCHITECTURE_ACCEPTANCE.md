# Architecture Acceptance and Gate Evidence Boundaries

## Blueprint acceptance versus platform maturity

Repository architecture review establishes whether the proposed complete Blueprint
has a unique owner for each required meaning and enough semantics for Contract
encoding. It is not a platform Gate. Blueprint content acceptance still requires
its exact immutable AcceptanceRecord and independently supplied package-external
trusted tuple under member 00 and ADR-BP00-008-R4. A plan, digest, commit, passing
verifier or this document never issues that acceptance or trust.

BP05 cannot repair BP00-BP04 meanings. An uncovered upstream required predicate,
contradictory current head, implicit second writer or missing target applicability
returns to its owning revision slice before affected BP05 acceptance. Contract
may choose canonical encoding, schema layout, data types and transport framing;
it may not decide missing authority, grants, side-effect retry, state transition,
applicability, terminal meaning or maturity order. Application topology remains
private and cannot promote framework identities.

## Workspace writer allocation acceptance obligations

Members 02 and 08, ADR-BP01-010-R1 and ADR-BP04-010-R1 define a finite single-use
merge profile. These architecture cases are normative expected meanings for
later Contract fixtures and present semantic review; this table is not an
executable conformance result. Each owning producer, authenticated reference,
local transaction, missing-currentness behavior and physical enforcement order
must be traceable before a downstream implementation can claim the profile.

| Case | Required meaning |
|---|---|
| Pending -> exact BP04 allocation -> active; current running Run admits work, BP04 admits current use, all independent guards pass, no fence or CAS winner intervenes | One governed merge may consume the assignment once; each other owner converges its obligation through publication. |
| Pending allocation succeeds, activation conflicts/crashes | No write grant; preserve the orphan Lease obligation and reconcile under BP04, without undoing its fact. |
| Caller changes config/payload/holder to present another positive journal after scoped revocation | Reject as this scope's current Lease; only the authoritative resource-use key selects its lifecycle. |
| Arbitrary Worker label, object identity or opaque Runtime attempt matches a Lease holder | No authenticated Run-ownership/endpoint binding; no actual protected write. |
| Same Run identity with different ownership, foreign lineage/purpose, changed contribution/head/command or stale assignment predecessor | Reject; no implicit rebind, wildcard or new expected-absence slot. |
| Correct assignment/Lease but current authorization, sharing, credential, coverage or merge policy denies | Reject independently; technical allocation grants no business or merge permission. |
| Run is waiting/suspending/suspended/closed, ancestor blocks work or WorkOrder cannot start | Execution Authority issues no new admission for this profile, even if a cached running cut and positive Lease exist. |
| request-suspend races fresh work admission | Same Execution authority key selects the order; restriction-first rejects, admission-first records an outstanding in-flight obligation. |
| Lease revoke races Lease-use admission | Same Resource authority key selects the order; revoke-first rejects new use, admission-first remains explicit in-flight knowledge. |
| Assignment revocation races actual merge consumption | Context authority serializes both: revoke-first preserves head; merge-first remains committed and cannot be erased. |
| Fence installation races an admitted write or delayed packet | Exact mutation-boundary order decides committed-before-fence versus rejected-after-fence; missing/partial acknowledgement cannot prove fencing. |
| Coordinator checked positive Lease but physical boundary cannot prove fencing/current assignment enforcement | Block the protected write; no check-then-write assumption or synthetic fencing success. |
| Merge commits, response/publication delivery is lost, retry arrives | Preserve applied merge and publication intent; exact replay returns historical knowledge, not another write or renewed eligibility. |
| Admitted operation disappears or cleanup/effect observation is ambiguous | Preserve unknown outstanding obligation; do not infer absence, reuse, retry permission or completed suspension. |
| Active assignment, matching native Lease cut or one scoped fence is supplied as full-tree old_owner_fenced/checkpoint | Reject the completeness claim; no full set or suspension completion is implied. |
| Another Workspace operation/profile, direct entry or non-AgentRun writer is selected | This finite profile supplies no grant or automatic coverage; its separate accepted semantics and enforcement remain required. |
| Detailed assignment/admission exists in a schema or successfully runs once | It remains Platform Governance; no automatic Kernel Core, public Port or stability promotion. |
| Candidate passes integrity/self-tests/repository dual review | No Blueprint acceptance, domain Contract conformance, real fencing, Gate, Application or production maturity follows. |

## Scoped cleanup executor acceptance obligations

The scoped cleanup profile is Platform Governance. Its actor, technical Binding,
resource admission, dispatch attempt, endpoint acceptance and observations are
separate authoritative facts/outputs under members04/08. No helper, schema,
reference-model run or CandidateIntegrity result implements or admits this profile.
A later Contract and enforcement assessment must establish all of the following:

- Current lawful BP03 authority for the actual cleanup actor/action and all source,
  Credential, lineage, handling and endpoint inputs; no implicit cleanup exception
  to revocation or invented service-authority root.
- The acyclic binding-creation authorization -> issued technical Binding -> final
  operation authorization -> Resource admission chain under the original stable
  key, with separately committed Binding and admission steps, current BP02 cleanup
  Port/Profile and Provider/configuration bounds, one uniquely consumed admission
  and preserved negative work eligibility.
- One Dispatch Reliability attempt committed before any possible call, exact local
  claims/publication and historical replay without a new call; crash/response loss
  stays unknown rather than creating an unrecorded retry.
- Authenticated endpoint acceptance and actual effect/fence ordering covering every
  relevant endpoint; missing physical source or partial acknowledgement blocks the
  affected write profile, regardless of journal or package integrity.
- Lawful late observation convergence with distinct dispatch/lifecycle owners,
  original attempt fence retained, no rewritten Workspace/Run facts, and no false
  orphan closure, absence, reuse, full pause or Kernel/maturity promotion.

These prose architecture cases are semantic review obligations, not an executable
Contract ConformanceSuite or physical enforcement evidence:

| Case | Required architectural result |
|---|---|
| Exact current binding proposal, lawful actor/lineage and independent BP03 authorization | BP04 may issue the scoped technical Binding; no effect is admitted yet. |
| Issued Binding, final exact BP03 authorization, required current BP02 route and current cleanup lifecycle/negative Lease | BP04 may admit the one bounded retirement action; ordinary work remains prohibited. |
| Service principal or old holder label supplied without current authority | Reject or remain unresolved; identity is not cleanup permission. |
| Required business/operation grant is revoked and no lawful current chain permits cleanup | Block cleanup; no administrative grant is inferred. |
| Actor, Tenant/Principal, endpoint or scope differs from the issued Binding | Reject before the effect. |
| Binding-creation decision is offered as final effect authorization | Reject the missing independent operation decision. |
| Capability/Profile or Provider Binding/configuration is missing, stale, mismatched or labeled inapplicable | Block this finite cleanup dispatch profile; no private direct endpoint exception. |
| Alternate config/hash/key is used for the same Workspace scope | Reject authority substitution; retain the original key/current. |
| Cleanup would change Workspace content/head or allocate a writer | Outside this finite profile; require the owner-specific accepted protocol. |
| Competing identities request admission or dispatch for the same cleanup attempt | At most one local claim in each owning authority; no second effect on replay. |
| Resource current or applicable policy changes before admission/effect acceptance | Stale inputs reject; no cached permission bypass. |
| A later scoped fence is ordered before the cleanup effect | Reject the stale operation; preserve any earlier committed effects. |
| One endpoint acknowledges while another capable endpoint remains unaccounted | No scope-wide fence or old-holder quiescence proof; block the write profile. |
| Failure occurs before dispatch attempt commit | No effect may have been called by that attempt. |
| Crash occurs after attempt commit and before conclusive call knowledge | Retain possible dispatch/unknown and forbid automatic resend. |
| Response is lost and a new request or process replays the attempt | Return historical knowledge; no second call under this profile. |
| Protected late success arrives after current restrictions changed | Retain under lawful collection authority; restore no eligibility or admission. |
| Transport acknowledgement or success observation arrives | It cannot alone establish cleanup completion, absence or orphan closure/reuse. |
| Package verification, candidate review or one simulated run passes | No Blueprint acceptance, Kernel admission, physical proof or higher maturity follows. |

## Closed Gate subject branches

Gate Definition Authority under BP05 owns the following closed semantic subject
union. Each branch has an immutable subject identity/revision, branch-specific
canonical content Digest and integrity resolution defined by the corresponding
accepted Contract, and exact references below. Git is optional provenance only;
a repository artifact, directory, branch, Commit or mutable tag is never a subject
alternative or Digest. A reference resolver must first discriminate the branch,
then verify its own typed canonical bytes, then applicability; it cannot hash an
arbitrary dictionary with a fallback algorithm or borrow another branch's Digest.

| Subject branch | Subject content owner and required bindings |
|---|---|
| `ContractRevision` | Contract revision authority; exact accepted Blueprint/ADR set, canonical schema/fixture/conformance member closure, compatibility and encoding versions. |
| `ApplicationDependencyLockRevision` | Application dependency-lock authority; exact Contract, target toolchain/platform, complete source/package/image/dependency versions/Digests, license/security/integrity, upgrade and exit decisions. |
| `ApplicationBaselineRevision` | Application baseline authority; immutable implementation/build output, exact Contract and dependency lock, component closure and supported operating profile inputs. |
| `PlatformIntegrationRevision` | Application integration authority; exact baseline, component composition/interfaces, configuration revisions and governed state/migration compatibility inputs. |
| `ExtensionQualificationSubjectRevision` | BP02 qualification authority; exact target declaration and Port/Profile/Contract, complete implementation pair, test-admission/environment and Witness applicability. An explicit empty target declaration is a verified zero-member collection, not missing identity. |
| `KernelBaselineRevision` | BP05 Kernel baseline authority; exact Blueprint, Application-facing Contract, dependency lock, baseline/integration, target declaration, qualified candidates, support/upgrade policy and all required profile bindings. |
| `ModulePackageRevision` | BP02 Module authority; exact package/definition/dependency closure, frozen Kernel/Contract/public Profile targets, support policy and test/formal scope as applicable. |
| `DeploymentRevision` | Deployment configuration authority; frozen Kernel/Application, environment identity/revision/Digest, complete formal activation set, workload/scope, configuration, resource/failure-domain and rollback/operational ownership inputs. |
| `EvaluationSubjectRevision` | BP05 Evaluation authority; exact deployment, frozen EvaluationProfile, immutable dataset/Fixture/evaluator/model/prompt inputs and execution coverage. |

An EnvironmentRevision is a typed bound input to deployment/tests, not an escape
hatch for an arbitrary GateSubject. Its authority and matching rules are below.
Every branch rejects wrong-branch fields,
unknown kind, missing/extra alternate identity, stale/mismatched references,
symlink/layout tricks in the selected content resolver and incomplete canonical
closure. A successor to this closed union requires a new accepted Blueprint and
Contract revision; subject self-description cannot extend it.

## Assessment environment ownership and exact matching

BP05 Assessment Environment Authority owns immutable `EnvironmentRevision` and
its current/replacement/revocation disposition for one explicitly scoped assessment
environment. This is a declarative description of the conditions assessed by a
Gate, not ownership of physical resources, allocation, configuration activation,
Tenant policy or a deployment. Their source facts remain with their respective existing authorities: Contract
revision, Application dependency-lock/baseline/integration, Deployment configuration,
and the applicable BP02 lifecycle, BP03 policy and BP04 resource/observation owners.

A revision binds its authority-issued identity and content Digest, purpose and
scope/lineage, exact platform/toolchain/build/dependency and component identities,
configuration/activation references where applicable, isolation/network/file/data
policy references, resource limits/classes, topology and failure-domain description,
clock/observation interfaces, accountable operational owner, validity and exact
source fact/observation cuts supporting these claims. Unknown or unavailable
required environment facts are explicit gaps, never defaults. Contract encodes
this closed content and distinguishes protected references from secret material;
no raw credential or framework-private object is an environment identity.

Creation binds expected absence; replacement/revocation binds the exact current
predecessor, authorized actor/purpose, idempotency and payload Digest. The owner
atomically commits one current disposition/head and durable publication intent;
same-payload replay is idempotent, competing or changed-payload successors fail.
Revision bytes never mutate. Drift or revoked/missing source authority invalidates
affected future consumption even if the declared environment Digest still matches.
Unknown currentness is unresolved and cannot be supplied by a host label or a
historical manifest. This authority reports assessment applicability only and
cannot activate configuration, grant resources or repair source facts.

Restricted test admission and its execution bind the same exact EnvironmentRevision
and revalidate currentness at execution. Each implementation in qualification binds
its own exact admitted test environment; the two environments need not be identical,
but every observation retains its own binding. Qualification must evaluate the
accepted Profile/Witness-required common conditions and independence/failure
coverage, with all differences explicitly represented. A missing comparison or
an incompatible required condition is not interchangeable evidence.

DeploymentRevision binds one exact environment, and its qualification result binds
that same revision. EvaluationProfile, EvaluationSubject and evaluation execution
must bind that exact deployment environment and formal activation set. Test evidence
cannot be relabeled as deployment evidence: a Gate definition may consume a test
observation only for its explicitly defined test obligation and exact environment
binding, while deployment-specific obligations require the actual deployment's
own evidence. An environment change requires a new revision and re-evaluation of
affected admissions, applicability, results and readiness; a display-name match or
claimed equivalent host never silently preserves them.

## Gate definitions, applicability and results

BP05 Gate Definition Authority issues immutable `GateDefinitionRevision` for each
Gate in the closed catalog below. It binds one permitted subject branch, exact
Blueprint/Contract semantic revisions, required predecessor bindings, applicable
obligation map, evaluator/fixture definitions, policy/profile revisions, evidence
requirements, validity and revocation rules, timeout/unknown behavior and the
exact result-issuing authority. Concrete policy values are authority-issued
versioned inputs; a runner cannot select or weaken them after seeing results. A
Gate definition instantiates this catalog and accepted obligation predicates; it
cannot add a Gate/subject branch, drop a required predecessor, reinterpret a
domain fact or change mandatory applicability without a new Blueprint/Contract.

Gate Applicability Authority under BP05 issues the deterministic result
`required`, `not-applicable`, or `unresolved` for one exact Gate definition/subject
and current rules. Only an accepted rule's positive exclusion predicate supports
not-applicable. No unknown field or empty query is an exclusion. All eight Kernel
freeze predecessor Gates below are required, even when an extension set is empty;
ExtensionFreezeGate then verifies the exact accepted empty declaration and emits
an ordinary required-Gate result for zero target members. Kernel obligations do
not disappear. Other catalog Gates apply to their explicitly named post-freeze
subject/purpose; a mismatched branch is invalid, not an exemption.

Each definition-designated Gate Result Authority owns an immutable `GateResult`
with `passed`, `failed`, or `unresolved`. It binds exact definition, subject,
applicability decision, policy/current-input revisions, evaluation execution
identity, required predecessor results, complete EvidenceManifest/Bundle,
per-obligation verdicts, reason and validity boundary. It uses expected absence
for first issuance and expected-current for replacement/revocation under one
owner and idempotency key. Conflicting same-key payloads never produce two heads.

Passed requires every required obligation and typed predecessor result to pass
with valid evidence for the same bound subject composition. Missing/failed/
unresolved evidence is never majority-voted away. Failed is a conclusive violation;
unresolved is missing/invalid/ambiguous proof. Re-evaluation creates a new result
identity; revocation/drift invalidates future consumption without rewriting prior
facts. Result issuance and downstream decisions revalidate current authority,
validity and composition; possession of historical passed bytes grants nothing.

## WorkOrder and Run grant boundary acceptance obligations

The grant-authority profile in members01/02/04 requires named positive and
single-fault negative cases in addition to the general identity, authority,
eligibility, applicability and maturity checks:

| Case | Required boundary result |
|---|---|
| Exact admitted planned WorkOrder/root, current commercial inputs and contracted grants; BP01 comparisons succeed | BP03 first issues the two immutable grants; only BP01 atomically creates WorkOrder/root and binds their references. No grant fact is written by BP01. |
| Issuance waits for a BP01 instance that create itself requires those grants to precede | Reject the circular protocol; planned identity preparation is not a current execution fact. |
| Parent-scoped spawn authorization, current parent chain and exact planned direct child | BP03 derives the child grant before BP01 applies spawn; the parent OAD never consumes the future child grant. |
| Planned/unknown/failed creation but matching grant bytes/current slot | No activation, handoff, dispatch or inferred instance; orphan applicability remains with original grant/execution owners. |
| Same WorkOrder with two sibling Run grants | Independent per-Run slots; one sibling cannot supersede, impersonate or consume the other's grant. |
| Foreign issuer/namespace, lineage/root/parent/proposal mismatch, widened scope/purpose/Port/time/use or reused identity | No positive derivation or consumption; a source label or exact Digest cannot repair the mismatch. |
| Same idempotency and payload; competing absence/current, changed payload, fork or multiple heads | Exact historical replay only; competing/ambiguous current cannot create another head or permission. |
| Parent restriction wins before child derivation; or child commits before later restriction | The former derivation fails; the latter history remains but future consumption revalidates all current ancestors and source authority. |
| Child/old OAD bytes unchanged but commercial issuer revoked, parent superseded, expiry/exhaustion or required proof unknown | No new positive use; local child currentness cannot restore external or ancestor authority. |
| Grant read precedes a cross-owner creation/effect race without a proof of boundary ordering | Remain unresolved; no hidden global snapshot, distributed transaction or physical fence claim. |
| Grant derivation is presented as approval use, Credential issuance, accounting, execution creation or Kernel/Gate success | Reject the authority/maturity substitution; each original owner and its independent proof remain required. |
| Candidate integrity, repository review or a matching grant/header is treated as accepted Blueprint/Contract or real permission | Reject the lifecycle/assurance promotion; formal acceptance and actual source verification stay separate. |

These are architecture acceptance requirements. Listing them, validating this
package or verifying canonical Digests does not execute the scenarios, issue a
grant, close a Contract proof gap or produce a GateResult.

## Initial-installation boundary acceptance obligations

Member04's separate commissioning profile requires positive fresh installation,
same-payload partial resume and governed post-handoff rotation scenarios, plus
single-fault negatives for external delegation origin/currentness, exact owner/
installation/state-allocation and actor bindings, lawful input disclosure,
claim uniqueness, changed retry payload, commit-time revalidation, staging versus
eligibility, local closure, expected-audit convergence, restored/cloned state,
forbidden business effects, Kernel non-admission and maturity separation.

The original actor branch and sole writers remain fixed. Review must demonstrate
how initial authentication and policy authority terminate in external delegation
without trusting a future target, and why closure/restore cannot reopen genesis.
Fixtures may explicitly assume authentic current commissioning inputs to test
mechanics; they do not establish any real installation's delegation. Content
verification, formal package acceptance, actual external source admission,
Contract conformance and Application/deployment qualification stay separate.

## Original provisioning boundary acceptance obligations

Member04's original-provisioning scenarios require named positive and
single-fault negative coverage for actor identity, producer authority, operation
eligibility, exact applicability, current-input ordering, single-writer commit,
Kernel non-admission and maturity separation. An absent prior root is unresolved,
not not-applicable. Review must distinguish an independently established prior
authorization path from a recursive target-source lookup, and retain every
applicable grant, approval, Handling and original disclosure prerequisite.

A valid fixture may assume explicitly supplied prior roots to examine this
bounded route; that assumption is not evidence that any real installation has
those roots. Content/Digest tests do not execute provisioning, authenticate a
source or issue a GateResult. Candidate issuance, formal acceptance, Contract
encoding, real input/service admission and Application qualification remain
separate. No generic genesis privilege or new actor/Kernel type is admitted by
these requirements.

## Evidence integrity, authenticity and current use

An `EvidenceManifest` is the immutable ordered complete closure for one result:
each item binds exact evidence identity/revision/Digest, producer authority and
execution, subject and obligation, source fact/decision/source-cut references,
collection/evaluator/fixture definition, environment and dependency identity,
classification/export/retention decisions, validity and explicit gaps. Ordering
and uniqueness rules are fixed by the exact Contract; a duplicate, wrong-order,
missing item or changed payload cannot be silently normalized into a pass.
`EvidenceBundle` carries those exact artifacts or resolvable immutable protected
references; every required referenced object must resolve and verify for the
consumer under current BP03 handling/export rules. Digest equality does not
merge subjects, lineage, producer authority or scope.

A collector writes only its collection observation, never the source fact or
result. Source facts remain with members 01-09 owners; audit/recording/telemetry
are labeled separately and cannot replace missing authoritative transitions.
Cryptographic integrity, producer authenticity, subject binding, current trust,
applicability, completeness and validity are separate checks. BP05 Evidence Trust Authority
issues EvidenceTrustPolicyRevision for the exact Gate artifact class, binding
authenticated issuer identities, permitted key/attestation methods, validity,
revocation and protected verification references under current BP03 policy. It
uses the same single-head/idempotency/current-input rules as Gate decisions,
and cannot issue domain operation authority. That policy fixes issuer/key/
attestation verification for the exact artifact class;
missing/unverifiable issuer, unknown policy, key revocation or context mismatch
is unresolved. A self-declared signature or a hash cannot supply authenticity.
Contract encodes the approved verification mechanism before any Gate runs.

Retention/deletion and no-export remain BP03R2-owned. Evidence is not permanently
retained by fiat: deletion may preserve only an authorized minimal proof and may
make a prior result unusable for future consumption. Redacted content is valid
only if the exact evidence rule permits that projection and all required proof
is still verifiable. A proof reference, metadata or Digest can itself be sensitive.
An inaccessible artifact or erased required proof cannot be accepted by assuming
it once existed. Failed/unknown executions and prohibited side effects remain
visible as disposition records to the extent current policy permits.

## Closed Gate catalog and directed dependencies

A predecessor requirement always means its current passed result and valid exact
evidence, not its name, a test log, Repository review or prior version's result.
Inputs refer to the same subject composition; a Gate with a narrower typed subject
must match the corresponding exact reference inside its consuming subject.

| Gate | Subject branch | Required semantic input and outcome scope |
|---|---|---|
| ContractArtifactGate | ContractRevision | Accepted complete Blueprint/ADR; exhaustive owner traceability, machine encoding, positive/negative conformance and compatibility of declared Contract surfaces. No Application readiness. |
| ApplicationDependencyLockGate | ApplicationDependencyLockRevision | Passed ContractArtifactGate and exact source/license/supply-chain/security/upgrade closure. No component behavior claim. |
| ApplicationBaselineGate | ApplicationBaselineRevision | Exact passed dependency lock and Contract; component conformance, resource/error/cleanup boundaries and reproducible dependency consumption. No integration claim. |
| PlatformIntegrationGate | PlatformIntegrationRevision | Passed baseline/lock/Contract; every required Kernel integration Witness and cross-owner composition. No public activation. |
| ExtensionFreezeGate | ExtensionQualificationSubjectRevision | Exact BP02 target declaration; admitted independent implementation pairs, qualified candidate decisions and target Witness for every nonempty member; passed baseline/integration where the test depends on them. Empty declaration still requires valid zero-member coverage and cannot waive Kernel tests. |
| ReliabilityGate | KernelBaselineRevision | Passed integration, bound ReliabilityProfile and all required recovery/operability Witness, repeated-failure coverage and current resource cleanup. No model-quality claim. |
| SecurityGate | KernelBaselineRevision | Passed integration, current security/data/authorization policies and all required cross-lineage/content/Credential Witness. No production approval. |
| CompatibilityEvolutionGate | KernelBaselineRevision | Exact supported predecessor/successor Contract/Kernel/Profile relation, migration/rollback/support policy and required compatibility Witness against passed integration. For a first baseline, explicit no-predecessor applicability removes only predecessor-migration branches, not identity/encoding/negative-evolution tests. |
| KernelFreezeGate | KernelBaselineRevision | All eight exact predecessors above, complete target/support/upgrade closure and current evidence. Supplies freeze eligibility only; KernelFreezeAuthority owns the separate decision. |
| ModuleAdmissionGate | ModulePackageRevision | Frozen Kernel/Contract, exact target compatibility, source/license/security/isolation/upgrade closure and admitted test evidence. Supplies formal-admission eligibility, not activation. |
| DeploymentQualificationGate | DeploymentRevision | Frozen Kernel, passed applicable ModuleAdmissionGate results and formal activation set; exact environment/operational owner, capacity/failure-domain/backup/rollback qualification under current profiles. No traffic permission. |
| EvaluationGate | EvaluationSubjectRevision | Passed deployment qualification, current formal activation set and exact post-freeze EvaluationProfile; all required quality/correctness/latency/cost/intervention/operability metrics. Consumed only for production readiness in this architecture. |
| ProductionReadinessGate | DeploymentRevision | Passed deployment qualification and exact satisfied EvaluationDecision/passed EvaluationGate; current formal activation set, reliability/security scope, operations responsibility, evidence validity and rollback/recovery readiness. No production authorization. |

This catalog is closed. A new Gate type or changed dependency meaning needs a
Blueprint/Contract revision, not a plugin or ad hoc repository script. Formal
Module admission decisions consume ModuleAdmissionGate, while minimum test
admission precedes qualification and does not require that Gate or Kernel freeze.
There is no cycle through formal admission for qualification-time test execution.

## Runtime composition and architecture-completeness disposition

DI/service registration, dependency activation machinery, event bus, listener,
configuration parser/merger, workflow/session/sandbox runtime objects and cache
implementations are Application-private. Their authoritative inputs remain exact
BP02 lifecycle/configuration/selection, BP03 predicates and BP04 durable
publication/Lease/resource decisions. A private config object is not an active
configuration decision; a callback/listener is not an Inbox receipt or writer.

Contract/Application may split or combine processes only if each semantic owner,
unique head, scope, idempotency, transaction/publication boundary and invalidation
rule remains distinguishable. A runtime object requiring new authority returns
to its Blueprint owner. No named dependency-injection framework, event bus,
container engine, model SDK or database is selected or required by this design.

Architecture review must check every retained Kernel/Platform Governance concept
against its inherited admission category and owner; no deletion quota or implicit
promotion is allowed. Members 02-09 resolve their own detailed semantics while
member 01 remains the Kernel admission source. Post-freeze product/protocol
candidates are not freeze requirements. Concrete profile values, Contract byte
encoding, executable fixtures and implementations are later deliveries; missing
architectural meaning is not deferred to them.

A clean review can recommend acceptance of one exact complete Blueprint. Only
its separately authorized immutable acceptance/trust actions make it consumable.
That accepted architecture permits planning CT00. It does not prove any Gate in
this catalog, Kernel freeze, public extension activation, deployment readiness
or production approval.

## OAD source trust and lawful-read acceptance obligations

Members01/04/06 and ADR-BP03-001-R6/ADR-BP03R2-001-R2 define a finite governance
profile. The following are architecture requirements for semantic review and
later Contract fixtures; they are not executed source-service tests or Evidence.
Each independent input must be traceable to its original owner, current scope
and lawful path before a real consumer may rely on it.

| Case | Required architectural result |
|---|---|
| Independently provisioned current trust/policy, authenticated exact reader, original disclosure admission, complete OAD-specific Handling/predicates and exact own-current proof | B may disclose that representation only; the described operation still requires its native outcome/current inputs at its own boundary. |
| Native denied/unresolved OAD is lawfully disclosed and authenticated | No conversion to authorized, business right or effect permission. |
| Trust/read policy, reader validity, Handling or local disposition changes after A and before B disclosure | Revalidate at actual disclosure and stop payload release on restriction/drift/unknown; no cached proof bypass. |
| Caller/service/admin label, requested OAD/response, Digest or Blueprint acceptance tuple supplies the trust root | No admission; trust and read eligibility cannot self-bootstrap. |
| Policy fetched through the same unadmitted A/B request is used as that request's first permission | Reject the direct or indirect cycle. |
| Old root verifies historical bytes but current trust/policy epoch, rotation or revocation is unknown | Unresolved; cache, a clock or new self-signed root restores nothing. |
| Reader, lineage, target, purpose, representation, destination/environment, query or consumer request changes | Reject the mismatch/replay; no wildcard or cross-scope reuse. |
| A is used for another owner/object, enumeration, arbitrary directory/secret/business/grant content or native OAD payload | No such disclosure or privilege; the closed control set is not an ordinary read channel. |
| A/B transport needs a governed capability/endpoint but its BP02/BP04 predicates fail | Block the route; metadata eligibility is no Tool/file/network/process permission. |
| Control metadata is sensitive, existence disclosure is unauthorized or minimum lawful representation omits a required binding | No leakage or incomplete positive proof; remain unresolved. |
| A requires another Handling/OAD for its own verification, or B requires another OAD for itself | Reject that recursive implementation of this finite profile; independent provisioning is its root. |
| Projection Handling is offered as the read OAD source's Handling | Reject the source/representation substitution. |
| DCD evidence/coverage/order/outputs, registry/classifier policy or a privacy/lifecycle/export/content-safety predicate is missing/stale/mismatched | No allowed Handling or B disclosure; every original predicate remains independent. |
| DHA/DCA self-reports current and is offered as another owner's current proof | Reject; full original-source closure is not a single positive flag. |
| OAD bytes are authentic but current local disposition omits an in-cut restriction/successor | Reject the incomplete cut; historical authorization cannot hide restriction knowledge. |
| Local OAD disposition is usable but an applicable issuer/grant/execution/lifecycle/Handling/time/use source is invalid or unknown | No actual operation consumption; local disposition cannot prove another owner. |
| Revocation follows a source read, or read/effect ordering cannot be proved | Revalidate at the actual boundary and stop new consumption on restriction/drift/unknown; no lease, one-use or physical fence follows. |
| Initial WorkOrder/root creation is made to require a second OAD or future grant/instance | Reject the added cycle; existing creation ordering remains. |
| Package/helper/repository review succeeds | No actual trust provisioning, read permission, authenticated service, conformance, Blueprint acceptance, Gate or Application maturity follows. |

## Required adversarial cases

Reject unknown/cross-branch subject kinds, Git-only subject identity, arbitrary
Digest fallback, current-head conflicts, missing result authority, rehashed
forged evidence, mismatched predecessor composition, expired/revoked trust,
wrong environment issuer, stale/revoked/unknown-current environment, mismatched
test execution/admission or deployment/evaluation environment, relabeled test
evidence offered as deployment proof, missing required branch, empty-target Kernel
waiver, implementation-selected
not-applicable, redaction hiding a required failure, deleted proof still treated
as current, stale formal activation and a new Gate defined only by Contract.
An exact intact, authenticated, current complete chain may pass its one bounded
Gate; it does not pass another Gate or perform a lifecycle/approval decision.
