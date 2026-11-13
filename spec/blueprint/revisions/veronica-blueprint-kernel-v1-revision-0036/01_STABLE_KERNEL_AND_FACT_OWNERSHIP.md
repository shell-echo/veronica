# Stable Kernel and Fact Ownership

## Snapshot packaging ownership

BP00 owns standalone Blueprint snapshot packaging: revision identity, canonical member set and order, canonicalization, Blueprint Digest, complete ordered Decision Revision declarations, selected-package resolution, AcceptanceRecord binding, package-external trusted tuple scope, explicit selection, portability, and rollback semantics. These are architecture facts, not Repository ProjectControl records.

`veronica-blueprint-kernel-v1-revision-0036` is selected and verified only as one standalone package. No prior revision package is its direct or transitive base, dependency, historical-authority input, canonical member source, ADR source, Digest input, verifier input, AcceptanceRecord input, or trusted-tuple input. Earlier revisions remain immutable historical packages; they are neither discovered nor loaded during verification.

Repository ProjectControl owns local writer scope, candidate freezing, review coordination, and closeout recording. Git may provide transient provenance for those activities, but it cannot identify a Blueprint revision, select a package, calculate canonical input, authorize acceptance, or supply trusted input. A verifier encodes deterministic consistency checking only; it does not own architecture authority, trust, lifecycle status, a registry, or mutable resolver state.

## Purpose

This document assigns BP00 logical authorities, writer boundaries, transaction membership, cross-boundary convergence, information layers, and Kernel admission. It defines architecture obligations, not services, database transactions, schemas, queues, or implementation topology.

`sole writer` below means one logical authority serializes competing changes for one authority key. A future Application may distribute or shard that authority, but two logical contexts may not both decide the same fact.

## Logical context and fact authority matrix

| Logical context | Authoritative facts or boundary outputs | Sole authoritative writer | Minimum atomic transaction members | Cross-boundary consistency and failure convergence |
|---|---|---|---|---|
| Business Authority, outside Veronica | original `ExecutionIntent`, original `ExecutionGrant`, commercial entitlement and settlement | the originating `BusinessApplication` | Determined by the Business Application; Veronica does not join this transaction | Signed/versioned source plus verified projection; unavailable or unverifiable current authority blocks the affected admission/operation |
| Lineage and Identity | `ClientApplication`, `ClientApplicationServicePrincipal`, `Tenant`, `Principal`, canonical local identity mappings | Lineage Authority | new projection or revision, uniqueness claim, lineage link, current slot if versioned, and durable publication intent | Local transaction plus Outbox/Inbox; conflicting identity or lineage never merges automatically and requires an explicit migration decision |
| Admission | verified intent/grant projections and immutable WorkOrder admission decision bound to its planned identity | BP03 Authorization Authority (admission role) | request idempotency claim, decision and durable publication intent; no WorkOrder or AgentRun state write | Same request resolves to one decision; BP01 alone atomically consumes a current admitted decision once for execution creation; ambiguous external validation is never guessed as accepted |
| Execution | WorkOrder and AgentRun topology, authoritative execution-state revisions/current slots, control outcomes and execution source cuts | BP01 Execution Authority | applied transition, declared immutable revisions/current slots, idempotency/causal bindings and durable publication intents; creation also atomically consumes admission and claims the WorkOrder plus root identities | One WorkOrder authority key serializes its execution tree; member 02 defines the exact matrices, atomic root/child boundaries and governed propagation; other owners remain referenced inputs |
| Context and Workspace | Conversation/Workspace projections, immutable source cuts, execution-context revisions, merge decisions and bounded WorkspaceWriterAssignment revisions | Context Authority selected by BP01 | source or assignment revision/current slot and durable publication intent; a single-use assigned merge atomically consumes its assignment with the merge/current slot, idempotency and publication | Member 02 defines pending/allocation/activation and one-use consumption; no shared unrecorded write, delegated fact writer or hidden cross-owner transaction |
| Memory records and source cuts | MemoryRecordRevision, immutable MemorySourceCut and own current/idempotency knowledge | Existing BP01 Context Authority | identity claim when new, exact immutable revision/cut, declared current slot when applicable, idempotency disposition and durable publication; a merge commits only its target record/disposition | Member02 fixes the two concepts, six dimensions and exact keys; original sources and BP03 predicates remain independent |
| Operation Authorization | policy evaluation, approval input, OAD, source-trust/read policy, own OAD currentness knowledge and approval-use state/reservations/successors | BP03 Authorization Authority in its Operation Authorization context | OAD/use changes serialize under the exact authority-allocation key with own idempotency/publication; an authorized finite-use OAD also atomically consumes the current reservation and commits its consumed successor and use-state/current slots plus expected-audit obligation; source-trust/read policy retains its existing governance boundary | Member04 fixes the common OAD/use key and complete local transaction; Approval/Control grant facts and all original-source inputs remain independently owned and current-validated |
| WorkOrder and AgentRun capability grants | immutable WorkOrderCapabilityGrant and AgentRunCapabilityGrant revisions, their per-grant current dispositions and derivation idempotency | BP03 Authorization Authority | under its grant-authority WorkOrder key: grant identity/absence or predecessor comparison, immutable revision, that grant's current slot, request disposition and durable publication intent | Planned-target grants precede BP01 creation but prove no execution instance; consumers verify the exact creation binding, current ancestor grants and independent original sources as member04 requires |
| Capability Governance | capability identity registration, scope/visibility policy, Discoverability and Resolvability decisions, applicability mapping | Capability Governance Authority | namespace claim or immutable decision plus referenced policy/identity versions and durable publication intent | BP02 defines exact caches and invalidation; stale cache cannot create eligibility, and unknown applicability blocks |
| Module and Provider Lifecycle | package/content registration, installation/activation eligibility, Provider binding/configuration lifecycle projections | Lifecycle Authority selected by BP02 | one lifecycle decision and its unique state revision/current slot when applied; durable publication intent | Governed saga for install/activate/drain; compensation never falsifies prior eligibility; unresolved resource side effects reconcile before reuse |
| Provider original references | normalized Provider definition, external-service projection and binding revisions | Existing BP02 Provider Lifecycle Authority | each fact's identity/namespace claim, own revision/current slot, idempotency and publication under its exact fact key | Members03/09 fix original source/Lineage separation and the acyclic basis/binding/runtime-configuration order; no activation or physical authority follows |
| Capability Dispatch | `CapabilityInvocation`, `InvocationAttempt`, dispatch knowledge, normalized outcome | Dispatch Authority | invocation identity/authorization binding; each attempt and its dispatch knowledge are immutable; result transition claims one next outcome | Unknown or possibly dispatched work is reconciled; a new attempt cannot erase possible side effects or silently switch Provider/model |
| Artifact | logical Artifact identity, immutable content revisions, delivery-eligibility decision | Artifact Authority selected by BP02 | content revision and content Digest; an applied eligibility change and current slot are separate atomic members | Byte storage may be external; upload/finalization uses staged reference plus reconciliation. A stored object is not deliverable without authority |
| Technical Usage and Budget | platform technical usage entries, adjustment decisions, budget/capacity ledger facts, closure/finalization decisions | Accounting Authority selected by BP03/BP04 | one immutable ledger entry or applied closure/current slot with causal source and idempotency claim | Late observations use append-only correction/reversal and reopening rules; unresolved dispatch prevents false zero-usage finalization |
| Audit | `AuditRecord` for governed security/management actions | Audit Append Authority | audited action/decision reference and AuditRecord commit together when within one context; otherwise a durable expected-audit obligation is recorded | Missing expected audit record is reconciled and alerts; audit never performs or reverses the domain change itself |
| Recording | `RuntimeRecording` and governed replay/debug segments | Recording Append Authority | immutable segment, source watermark, integrity Digest, and classification metadata | Gaps and duplicates are explicit; recording can be partial or unavailable without changing authoritative state |
| Telemetry | traces, metrics, logs, health, presence, cache, wakeup | no domain fact writer; each producer owns only its observation stream | no authoritative transaction membership | Best effort or buffered export; loss affects diagnosis/SLO evidence, never current state. Required operability evidence must reference immutable source facts or governed recordings |
| Revision and Gate Governance | Blueprint/ADR identities, future Contract/content revisions, VCS-neutral Gate subject resolution, Gate/Evidence outputs | the authority owning each revision or Gate definition; never Git | subject-owned canonical package and declared Digest; future Gate transaction rules are Contract-owned | Self-contained Digest resolution first; signatures/attestations, Gate execution, and repository provenance remain separate layers |
| Witness Scenario design | immutable WitnessScenarioRevision and coverage design | BP05 Witness Scenario Authority | under its exact logical Scenario authority key: immutable registration, permanent version-identity/content claim, issuance-idempotency disposition and durable publication/expected-audit obligations; no Scenario current-head slot | Independent exact selection; defined original input/current, design validity, lawful read, applicability and execution boundaries remain separate; another revision is not replacement or permission |

For the single-use Workspace merge profile, Execution Authority also owns the
bounded work-admission decision and outstanding-work obligation. Its decision,
idempotency claim and publication intent commit together under the same WorkOrder
authority key as suspension and ownership changes. It never writes a Workspace
assignment or a Lease. Resource Lifecycle Authority owns the stable resource-use
key, its current lifecycle/Lease and each bounded Lease-use admission; their
local decisions, current slots when changed, idempotency and publication commit
under that resource key. Members 02 and 08 define the ordered references and
failure obligations. An implementation service hosting both roles does not merge
their logical transactions.

For the finite scoped cleanup profile, BP03 alone owns current actor/source and
operation authorization decisions. Resource Lifecycle Authority alone issues the
cleanup executor Binding and unique cleanup admission under that same resource
key. Binding issuance and admission issuance are separate local transactions,
with the final BP03 effect authorization between them. Each transaction commits
its own fact, unique claim, idempotency disposition and publication intent.
Unconsumed Binding knowledge grants no effect; intervening current/authority drift
blocks the later step. Dispatch Reliability separately owns the unique dispatch
attempt and disposition/outcome knowledge committed before any possible effect.
The protected endpoint owns its acceptance/effect/fence ordering, not lifecycle
or authorization decisions. These are the existing logical authority roles, with
separate local serialization and exact causal references (members04/08). Detailed
cleanup Binding/admission remain Platform Governance with no automatic Kernel
admission, public Port or compatibility promise.

For the finite OAD source-read profile, BP03 governs source-trust/read policy and
its own committed OAD disposition; Lineage authenticates the existing reader and
each original owner authenticates its own facts and enforces disclosure. The
independent governance root and A/B read rules are fixed in members04/06. A shared
host cannot merge these authorities or let a positive Handling flag prove another
owner's input. These governance responsibilities create no new Kernel type,
public surface, business grant or source-service implementation.

### Writer exclusion rules

The grant-authority key is owned by BP03, even when it includes the same exact
WorkOrder identity as BP01's execution key. The keys are in distinct authority
domains. A WorkOrder grant and each individual Run grant have separate current
slots within the BP03 key; a single WorkOrder-wide head cannot supersede sibling
grants. BP01 alone claims the proposed execution identities and commits the
WorkOrder/root or child creation and its grant references. BP03 alone commits
grant facts. Neither transaction writes the other authority's facts, and a shared
process or storage engine does not join them. Member04 defines planned-target
ordering, source proof, races and orphan applicability. This allocation gives no
writer or atomic key to the separate approval-use chain.

- A BusinessApplication is the only writer of its original commercial facts. Veronica writes only verified projections and its own decisions.
- A Provider observation, framework callback, telemetry record, Runtime recording, or Audit record cannot write Execution, Artifact, Accounting, or Authorization state.
- A read model, index, cache, search corpus, or vector representation is rebuildable and has no current-state writer authority.
- A reconciliation process proposes or supports the owning context's next decision; it does not acquire the reconciled context's authority.
- A Gateway enforces a decision but does not become the decision owner.
- A local transaction may include facts from one authority context only. References to another context bind immutable versions or validated current watermarks; they do not create a hidden distributed transaction.

## Cross-context consistency patterns

| Boundary shape | Required pattern | Forbidden shortcut |
|---|---|---|
| authoritative state plus event publication | state revision/current slot and Outbox intent commit locally; publication attempts and receipts append later | write state, then best-effort publish with no durable intent |
| incoming command/event | idempotent Inbox claim plus local authoritative change; duplicates resolve to the same outcome | consumer retry that repeats a side effect |
| multi-context business process | governed saga with explicit steps, compensations, terminal/blocked state, and reconciliation owner | distributed dual write or undocumented rollback |
| external dispatch | immutable attempt plus dispatch disposition and normalized outcome; ambiguous results remain unresolved | treat timeout as not dispatched or retry under a new logical identity |
| external object/content write | stage bytes, verify Digest, then have Artifact Authority decide eligibility; orphan cleanup is separate | infer official Artifact delivery from object existence |
| cache/search/vector projection | rebuild from authoritative source cut and record watermark/Digest | accept projection output as a current fact or authorization input without source validation |
| revocation across contexts | owning authority records revocation; consumers fail closed on stale status and converge/drain through governed decisions | delete history or rely on eventual cache expiry to revoke authority |

## Failure convergence matrix

| Failure point | Durable knowledge required | Convergence owner | Required terminal behavior |
|---|---|---|---|
| failure before local authoritative commit | no success fact; idempotency claim may be absent or reserved | owning context | retry may create at most one committed result |
| commit succeeds before event publication | state revision and Outbox intent | publishing/reconciliation role under owning context | publish exactly the committed payload or expose a blocked delivery condition; never roll state back invisibly |
| event delivered but consumer acknowledgement lost | message identity, payload Digest, Inbox state | consuming context | duplicate delivery resolves to one applied outcome |
| external request may have crossed the boundary | attempt, payload Digest, fencing/lease input, `possibly_dispatched` knowledge | Dispatch Authority with BP04 reconciliation | do not redispatch an unsafe side effect until a governed observation converges it |
| Provider returns conflicting or late result | immutable observations and prior outcome watermark | Dispatch Authority | fail closed on conflict; append only an authorized next outcome |
| authorization or eligibility revoked during work | revocation fact and last accepted operation boundary | owning authorization/lifecycle context | block new operations and governed continuation; drain or cancel without rewriting historical success |
| worker/runtime dies after checkpoint or partial output | authoritative state/source cut, checkpoint reference, side-effect watermark | Execution Authority with BP01/BP04 recovery | resume only from validated, non-stale inputs; unknown effects remain unresolved |
| Artifact bytes exist but eligibility commit fails | staged object reference and Digest, no eligible decision | Artifact Authority | object remains non-deliverable and is retried or cleaned up |
| usage arrives after closure candidate | source observation, dispatch/outcome closure watermark | Accounting Authority | defer closure or explicitly reopen and append corrections; never preserve a false zero claim |
| audit/recording export unavailable | authoritative action remains committed plus expected audit/recording obligation | Audit or Recording Append Authority | reconcile the missing append; do not mutate the domain fact to fabricate completeness |
| telemetry exporter fails | optional buffer/watermark only | telemetry subsystem | degrade diagnosis/operability evidence; never alter platform state |

## Information layers

| Layer | Authority | Mutation model | Rebuildability | Retention and deletion boundary | Permitted consumption |
|---|---|---|---|---|---|
| Authoritative State | sole owning logical context | immutable facts/revisions plus governed current slots; changes require authorized decisions and CAS where concurrent | not assumed rebuildable from lower layers | retained according to BP03 policy; deletion requires an owning authoritative decision/tombstone and cannot erase required causal integrity silently | operation decisions, current-state queries, source cuts, and downstream immutable references |
| Audit | authority over the audit record, not over the audited state | append-only corrections or superseding records; never in-place rewriting of the audited event | may be derived in part, but required audit facts are not considered safely rebuildable unless Contract proves it | BP03 defines retention, access, redaction, and cryptographic deletion; any loss of required audit coverage is explicit | security investigation, accountability, compliance evidence input; never current-state override |
| Recording | authority over a governed replay/debug representation only | immutable segments and append-only indexes; gaps/redactions are explicit | may be regenerated only when all declared sources still exist and the same transform is available | content may expire or be redacted by policy while source identity/Digest and gap markers remain as required | replay, debugging, quality analysis, and later Evidence input; never authorization or terminal-state authority |
| Telemetry | non-authoritative observation | append, aggregate, sample, drop, or expire | expected to be reproducible only statistically, not exactly | bounded operational retention; secrets and sensitive content are excluded or transformed per BP03 | monitoring, alerting, SLO analysis, feasibility and operability evidence; never a state transition source without a governed observation-to-decision boundary |

Negative layer fixtures:

| Attempt | Required result |
|---|---|
| RuntimeRecording says `succeeded` while authoritative execution state is non-terminal | Current state remains unchanged; recording conflict is investigated. |
| Telemetry reports zero usage but dispatch remains possibly dispatched | Closure and no-usage finalization remain blocked. |
| AuditRecord contains an `after` image absent from the owning context | The image is not promoted to state; record is conflicting/invalid. |
| A search or vector projection contains a deleted or revoked item | Projection is invalidated/rebuilt; it cannot restore visibility or authority. |

## Initial-installation ownership boundary

Member04's bounded commissioning profile does not add a logical fact owner or
Kernel type. Lineage writes only its initial identity/lineage/authentication
facts; BP03 writes only its initial governance/trust policy. Each owner locally
compares its exact initialization claim, commits its own immutable result and
current disposition, and records durable publication/expected-audit obligations.
Audit Append Authority alone writes AuditRecord. External commissioning custody
supplies prior authority inputs and an installation claim, not domain facts.
Owner-local staging, closure and consumer eligibility remain distinguishable;
no shared transaction or copied receipt makes another owner's work complete.

## Kernel Admission Matrix

The four categories are mutually exclusive:

- **Kernel Core**: cross-scenario semantic identity or fact boundary required for every conforming Kernel v1 implementation.
- **Platform Governance**: governs, qualifies, explains, or observes Kernel Core without becoming a core execution fact or public extension promise.
- **Post-freeze**: intentionally outside Kernel v1 freeze and admitted only by a later accepted owner.
- **Adapter-private-or-removed**: implementation-private observation, ambiguous alias, or prohibited architecture assumption; it has no platform compatibility commitment.

The rows below are exhaustive over the BP00 project concept audit. Downstream slices may refine a row but cannot move it across categories without a new BP00-owned ADR Decision Revision.

| Audit set | Admission | Consumers | Authority responsibility | Inclusion rationale | Demotion/removal result and open evidence |
|---|---|---|---|---|---|
| ClientApplication, Tenant, Principal, lineage | Kernel Core | all scoped platform facts | Lineage Authority | isolation and ownership require one stable ancestry | exact schemas and migration fixtures remain BP03/Contract work |
| FactVersionRef, PlannedTargetRef, scope and actor foundations | Kernel Core | all cross-context decisions | owning fact authority plus accepted Contract encoding | prevents planned/existing, identity/scope/authority conflation | exact discriminated unions remain future Contract work |
| ExecutionIntent/Grant verified projections and WorkOrder admission boundary | Kernel Core | admission and execution | Admission Authority | every governed task needs an explicit accepted boundary | current-grant freshness and denial matrices remain BP01/BP03 |
| AgentRun identity/topology and authoritative execution-state boundary | Kernel Core | execution, recovery, audit, usage | Execution Authority | multi-agent execution needs platform-owned identity and terminal truth | WorkflowRun and detailed states require BP01 evidence |
| CapabilityInvocation and InvocationAttempt separation | Kernel Core | capability dispatch, usage, recovery | Dispatch Authority | logical operation and transport attempt must not collapse | exact attempt/outcome models remain BP02/BP04 |
| PlatformEvent normalized event boundary | Kernel Core | clients, projections, audit/evidence collectors | source fact owner publishes; event append authority records | replaceable implementations need stable event meaning | schema families and delivery semantics remain BP01/BP04 |
| Artifact identity/content versus delivery-eligibility boundary | Kernel Core | applications and modules | Artifact Authority | durable outputs must not gain delivery authority by storage | exact lifecycle remains BP02/BP03 |
| technical usage and unresolved-side-effect closure boundary | Kernel Core | business integration and operations | Accounting Authority | reliable commercial integration requires truthful technical facts | ledgers, capacity, correction and finalization detail remain BP03/BP04 |
| Operation authorization and reduction-only safety boundary | Kernel Core | every governed mutation/dispatch | Authorization Authority | identity, eligibility, and model intent are not permission | exact policy/approval/credential types remain BP01/BP03 |
| immutable source-cut and recovery obligation | Kernel Core | context, workspace, recovery | Context/Execution Authorities | reliable continuation requires auditable inputs and side-effect watermarks | no specific Context representation, checkpoint schema, or Runtime summary is admitted by BP00 |
| BusinessApplication, service principals, external-service projections | Platform Governance | lineage, admission, authorization | source authority or Lineage Authority | stable control boundary without importing external facts | external equivalence and data-processing commitments remain BP02/BP03 |
| Discoverability, Resolvability, Dispatchability and applicability rules | Platform Governance | capability lifecycle and dispatch | Capability Governance Authority | prevents presence, visibility, and eligibility from becoming permission | BP02 must supply Profile-specific matrices and fixtures |
| policy, approval, capability/module/provider/skill lifecycle candidates | Platform Governance | admission, authorization, dispatch | downstream owning authorities | governance is required but detailed candidates lack BP00 evidence for Kernel Core | BP02/BP03 must retain, merge, or remove exact types |
| optional AgentStep and plan request/decision/revision/binding candidates | Platform Governance | Execution Authority and declared-plan consumers | BP01 plan authority if retained | an explicitly declared plan needs governance without making a plan mandatory for every Runtime | BP01 must prove consumers, writer, source observations, CAS and invalidation; otherwise keep Runtime-private |
| WorkspaceWriterAssignment and bounded Workspace work/Lease-use admission details | Platform Governance | selected single-use Workspace merge boundary | Context, Execution and Resource Lifecycle Authorities, each for its own facts | prevents an arbitrary positive journal or Worker label from becoming writer allocation | members 02/08 define the finite profile; no automatic Kernel Core admission, public Port or generic writer platform |
| Conversation, Workspace, Context, and Memory exact candidate type sets | Platform Governance | execution input, collaboration, recovery, security and data governance | BP01 semantic owner with BP03 policy predicates | immutable source-cut and lineage obligations are Core, but BP00 has insufficient evidence to pre-admit every detailed type | BP01-BP03 must retain/merge/remove exact types and cannot make content provenance into control authority |
| model/tool offering, selection and multi-modal representation candidates | Platform Governance | capability resolution, execution snapshots and Provider adapters | BP02 | Provider-neutral identity and representation compatibility require governance without fixing model, window, modality or wire format | BP02 must define exact types and keep input/output direction separate from representation compatibility |
| AuditRecord | Platform Governance | security, operations, later Evidence collectors | Audit Append Authority | accountability without state override | retention/access/deletion remain BP03 |
| RuntimeRecording | Platform Governance | replay, debugging, later Witness/Evaluation | Recording Append Authority | normalized recording supports replaceability and diagnosis | exact payload and privacy remain BP01/BP03/BP04 |
| Telemetry and vendor-neutral observability obligation | Platform Governance | operations and BP04 feasibility | no domain authority; operability owner | operability must survive framework/runtime choice | BP04 owns measures and T7; TF00 may test feasibility only |
| Blueprint/ADR identity, Contract Stability Tiers, GateSubject boundary | Platform Governance | Contract, Application locks, Gate definitions | owning revision authorities | VCS-neutral self-contained consumption is foundational governance | signatures, final Gate union, and Contract encoding remain future decisions |
| WitnessScenarioRevision high-level boundary and portability obligation | Platform Governance | BP05 and later Contract/Gates | BP05 scenario authority under accepted Blueprint | a stable cross-layer witness input is needed without claiming a result | exact scenario/profile/evidence remains BP05; target-port emptiness gives no exemption |
| deterministic reference, structural-independence, real-thin and Witness implementation roles | Platform Governance | BP05 Witness design and later qualification | BP05 | implementation roles can expose architectural differences but are not platform fact owners or maturity | BP05 defines counting/independence evidence; Mock, Replay and prose cannot silently substitute |
| KernelBaseline/freeze, qualification, Gate/Evidence and maturity concepts | Platform Governance | BP05, Contract, authorized decision makers | future accepted Blueprint/Contract/Gate owners | required governance vocabulary but no current result | no BP00 Candidate or repository review counts as a Gate or maturity result |
| MCP and Agent Skills detailed roles | Post-freeze | scenario/module owners, except any minimal role later proven necessary | BP02/BP05 and Module owners | protocol support must be profile- and role-specific | BP00 creates no compatibility promise; minimal pre-freeze need must be justified later |
| A2A, ACP, AG-UI, A2UI | Post-freeze | later scenario modules | later Module Blueprint/Contract owners | not required to establish Kernel v1 authority | new public ports require a later Kernel revision |
| Browser, Desktop, RAG, Workbench, Marketplace, product UI | Post-freeze | product/module owners | later Module/Application owners | product functionality is not a stable Kernel fact | no UI or module is designed here |
| scenario/product Evaluation and production workload applicability | Post-freeze | BP05-selected later stage | Evaluation authority under accepted applicability | quality/cost/product outcomes do not prove Kernel semantics | BP05 must define exact owner and fail-closed mapping |
| Root Agent, Sub-agent, unqualified Run and other unqualified labels | Adapter-private-or-removed | none as independent facts | none | merged into AgentRun or prohibited due ambiguity | textual aliases cannot appear as Contract identities |
| ControlPlane/Worker/Gateway process topology | Adapter-private-or-removed | Application implementation | no independent domain authority | deployable roles can change without revising platform facts | later Application may document roles without granting authority |
| WorkflowRun unless BP01 proves independent authority/consumers | Adapter-private-or-removed | orchestration adapter initially | Adapter private by default | framework workflow identity is not inherently platform truth | BP01 may propose a new BP00 ADR if a stable platform fact is necessary |
| RuntimeSession, WorkflowHistory, ProviderCheckpointHandle/Cursor, Provider file/message ID, thread/pod/VM/container IDs | Adapter-private-or-removed | owning Adapter only | Provider/framework private | prevents private identities from entering authority or compatibility surfaces | protected observation envelopes may carry Digests, never control authority |
| specific framework, Runtime, Sandbox, database, vector store, model/window, Provider, transport, or UI assumption | Adapter-private-or-removed | feasibility/Application only | none at Blueprint level | BP00 must remain technology-neutral | future selection requires version, license, supply-chain, security, upgrade, and replacement review |
| opaque Runtime summary as current Context or state authority | Adapter-private-or-removed | Runtime only | none | unverifiable private compaction cannot govern cross-boundary behavior | BP01 may admit an auditable derived source with provenance and invalidation, not the opaque object |
| generic Platform/Provider fact aliases, ambiguous unqualified names, and self-declared applicability/maturity | Adapter-private-or-removed | none as normative facts | none | aliases and self-claims collapse authority or applicability boundaries | merge to exact canonical concepts or remove; never encode as Contract identity |

### Admission negative fixtures

| Fixture | Required result |
|---|---|
| A framework Workflow ID is supplied where a WorkOrder or AgentRun identity is required | Reject; no implicit identity mapping. |
| A Post-freeze protocol is implemented successfully before admission | It remains outside Kernel v1 and gains no compatibility or maturity. |
| A target PublicExtensionPort set is empty | Public-port replacement work may be inapplicable, but Kernel portability and structural-independence obligations remain. |
| A Kernel Core concept appears only in telemetry | The authoritative fact is missing; telemetry cannot satisfy it. |
| A candidate type is present in a database schema | Presence does not change its admission category or Stability Tier. |

## Kernel v1 WitnessScenarioRevision boundary

BP00 retains a high-level WitnessScenarioRevision identity because BP01-BP05 and future Contract slices need one stable scenario boundary. BP00 does not define its executable steps, implementation, dataset, environment, Gate, Evidence, or acceptance result.

BP05 selects Scenario source meaning in member10 and ADR-BP05-001-R2: exact
immutable design revisions have no Scenario-owned mutable current, replacement,
revocation or availability-disposition fact. The owning Scenario authority
serializes immutable registrations and preserves version claims/idempotency;
it does not acquire another source's facts or grant execution permission.
Governed current slots continue to apply to the original types that define them.
Scenario publication, a different version or a historical read cannot restore
revoked authority or bypass present-use and lawful-data conditions.

### Required high-level inputs

- exact accepted Blueprint and applicable ADR Decision Revision identities/Digests;
- an exact future Contract identity and applicable scenario/profile identity;
- product-scoped ClientApplication/Tenant/Principal lineage;
- a versioned intent and grant projection plus current authorization inputs;
- immutable execution input source cuts that may contain text, media, artifacts, workspace content, or other accepted representations;
- capability requirements and eligibility/applicability inputs without choosing a Provider, model, Runtime, Sandbox, or framework;
- budget/capacity and data/security constraints owned by later slices;
- fault and observation boundaries sufficient to exercise ambiguous dispatch and recovery.

### Required high-level outputs

- one deterministic admission outcome and, on acceptance, one governed WorkOrder identity;
- a governed root AgentRun and at least one child/cooperation boundary if the accepted scenario requires multi-agent behavior;
- authoritative transition and operation-authorization facts separated from runtime observations;
- at least one governed CapabilityInvocation with attempt/outcome knowledge;
- normalized progress/event output and an Artifact or explicit no-artifact outcome;
- governed Recording plus independent Telemetry observations;
- a terminal or explicitly unresolved execution result;
- technical usage closure/finalization or an explicit blocked/unresolved result, never invented zero usage;
- references suitable for later Gate Evidence aggregation without claiming that BP00 produced Evidence.

### Phase boundaries

| Phase | Boundary output | Owner of detail |
|---|---|---|
| source and admission | verified projections and deterministic admission result | BP01/BP03 |
| capability and execution binding | immutable capability/context/source-cut boundary | BP01/BP02/BP03 |
| governed execution | AgentRun topology, authorization, invocation and progress facts | BP01/BP02 |
| fault observation and recovery | explicit dispatch knowledge, checkpoint/source cut, reconciliation result | BP01/BP04 |
| result and delivery | terminal/unresolved state plus Artifact eligibility boundary | BP01/BP02/BP03 |
| accounting convergence | usage closure/finalization or explicit unresolved result | BP03/BP04 |
| Witness resolution and evidence aggregation | exact scenario resolution and later Gate inputs | BP05 and future Contract |

The scenario must not assume text-only input/output, a fixed model or window, a Provider-specific file/message identity, an opaque private Context summary, a particular Runtime/Sandbox/framework, or a product UI. Client observation, reconnect, external Provider data promises, content safety, and production workload applicability remain with their exact downstream owners.

## Technology Feasibility Track interface

ADR-BP00-005 fixes a single direction:

```text
accepted BP04 assumptions and candidate technology ADRs
  -> separately indexed future TF00 bounded feasibility report
  -> BP05 coverage and veto handling
```

BP04 alone defines each high-risk hypothesis, comparison basis, failure/veto condition, and candidate technology decision. Future TF00 may execute reversible, bounded work and report observations. It may demonstrate that a candidate is infeasible and therefore veto it. It cannot create Blueprint or Contract facts, select technology by implementation momentum, produce platform Gate/Evidence, become Application work, or assert maturity.

BP05 verifies that every applicable hypothesis has a current report and that a veto has been resolved by the exact upstream Blueprint/ADR owner. Missing, stale, inapplicable-by-self-report, or vetoed-but-unrevised input stops BP05 and CT00. BP00 does not create TF00, its files, code, dependencies, or report.
