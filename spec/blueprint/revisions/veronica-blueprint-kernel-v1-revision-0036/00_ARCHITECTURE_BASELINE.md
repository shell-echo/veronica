# Architecture Baseline

## Revision content and authority

This document is a normative member of `veronica-blueprint-kernel-v1-revision-0036`. It defines BP00 architecture boundaries without asserting lifecycle status. Accepted consumption requires a separate trusted AcceptanceRecord for the explicitly selected snapshot; the content alone is not a Contract, implementation design, Gate result, or maturity claim.

Veronica is a governed execution platform for reliable, long-running AI-agent work. Its stable responsibility is to preserve authority, identity, isolation, authorization, execution knowledge, and failure convergence across Business Applications and replaceable capability implementations. It is not a Business Application, agent framework, workflow engine, model SDK, sandbox implementation, or product UI.

The authority order is:

```text
accepted Blueprint meaning
  -> machine-executable Contract encoding
  -> locked Application implementation
```

No lower layer may invent an upstream fact or use implementation success to repair a missing decision.

## Standalone snapshot boundary

This revision is a complete standalone snapshot. Its fifteen declared canonical members and the complete ordered Decision Revision set are carried in this package and are verified directly from an explicitly selected package tuple. It has no base package, dependency closure, inherited member, inherited ADR, origin-provenance, or historical-authority input.

An earlier immutable revision can be selected separately under authorized policy, audit, or rollback procedures, but it does not contribute bytes, metadata, Digests, ADR declarations, records, trusted tuples, or verifier inputs to this snapshot. Git history, sibling packages, directory scans, `current`, `latest`, a registry, fallback, and automatic upgrade are not selectors.

Snapshot integrity, acceptance integrity, and package-external trust are separate. The canonical members identify and verify content; a future revision-scoped AcceptanceRecord binds one exact snapshot and its complete ordered ADR set; package-external trusted input identifies the authority, record identity, and expected record Digest. None is supplied by a path, commit, review, local validation, or ProjectControl state.

## Architectural invariants

1. Every authoritative fact has exactly one logical authority and one logical writer at a time.
2. An implementation role, process, framework object, database record, event, recording, or metric does not become a fact owner by producing or storing a copy.
3. Cross-context consistency is explicit. A boundary uses a local transaction plus durable publication, idempotent consumption, a governed saga or compensation, or reconciliation; it never relies on an unrecorded dual write.
4. Current authoritative state, audit, recording, and telemetry are distinct layers. None of the latter three can overwrite current state.
5. Authority, identity, scope, eligibility, authorization, and applicability are separate predicates. Passing one does not imply another.
6. Framework and Provider private identities may be retained as protected observations, but they cannot decide platform authorization, state, delivery, accounting, or maturity.
7. Unknown, missing, conflicting, stale, cross-lineage, or unresolvable control inputs fail closed.
8. A normative concept is not mechanically one type, table, API, schema, service, or process. Reuse is allowed only when authority, validation, compatibility, and migration boundaries remain distinguishable.
9. Runtime, sandbox, model, context representation, and transport choices remain replaceable. BP00 does not freeze text-only input, a model or context window, an opaque Runtime summary, a framework, a database, a vector store, a UI, or a Provider.

## System and authority boundary

| Boundary participant | Owns | Does not own |
|---|---|---|
| `BusinessApplication` | Business users, organizations, products, orders, payments, entitlements, commercial settlement, original `ExecutionIntent`, and original `ExecutionGrant` | Veronica admission, execution state, capability dispatch, platform audit, or technical usage facts |
| `Veronica` | Governed projections, lineage, admission decisions, platform execution and authorization facts, normalized capability interactions, platform artifacts, technical usage, and convergence knowledge | The originating commercial facts or Provider-private runtime truth |
| capability implementation | Its internal algorithms and private runtime state | Veronica authority, applicability, eligibility, authorization, canonical terminal state, or official delivery status |
| external service | Its service-local account, session, file, model, cursor, and result observations | Platform identity, lineage, current state, or compatibility promise |
| logical infrastructure | Durable storage, delivery, scheduling, and observability mechanisms assigned by Application design | Domain authority merely because it stores, transports, or displays a fact |

`ControlPlane`, `Worker`, `AgentRuntime`, `Sandbox`, Adapter, Gateway, and Provider implementation are roles. A future Application may split or combine them without changing the ownership above.

## Project concept audit

The audit outcome vocabulary is exact:

- **retain**: keep the named concept at project level with the boundary stated here;
- **merge**: preserve the meaning under the named canonical concept and stop using the source as an independent fact;
- **demote**: keep it only as a downstream candidate or private observation; it has no BP00 stable-fact commitment;
- **rename**: replace the source label with the listed canonical name;
- **remove**: prohibit the source as normative architecture vocabulary.

This table exhausts project-level vocabulary that BP00 must classify. A row that enumerates multiple names applies the same outcome to every enumerated name; downstream slices must audit their detailed fields and lifecycles separately.

| Candidate input | Outcome | Canonical disposition and reason |
|---|---|---|
| Business Application | rename | Use formal role `BusinessApplication`; natural-language use may retain spaces. It remains outside Veronica authority. |
| `BusinessApplication` | retain | External owner of business and commercial facts and issuer of intent/grant. |
| `ClientApplication` | retain | Product entry projection registered in Veronica; it is not the Business Application itself. |
| `ClientApplicationServicePrincipal` | retain | Auditable service actor bound to one ClientApplication; it receives no implicit Tenant authority. |
| `Tenant` | retain | Product-scoped Veronica isolation projection under one ClientApplication; ADR-BP00-001 fixes lineage. |
| `Principal` | retain | Auditable actor projection under one Tenant; it is not a business-user authority. |
| Platform as a fact owner | merge | Use `Veronica`. `Platform` is descriptive language, not a parallel authority. |
| `ControlPlane` | demote | Application role that executes authorized decisions; it is not a distinct fact owner. |
| generic Provider as a fact type | merge | Use the exact future Provider definition, binding, instance, or external-service reference. Generic Provider remains prose only. |
| `FactVersionRef` | retain | Neutral reference to an already existing immutable fact/version; exact target alternatives remain Contract-owned. |
| `PlannedTargetRef` | retain | Separate expected-absent target reference; it must never masquerade as an existing fact. |
| `ExecutionIntent` | retain | BusinessApplication-owned immutable source fact. |
| `ExecutionIntentSnapshot` | retain | Veronica-owned verified projection; it never changes issuer authority. |
| `ExecutionGrant` | retain | BusinessApplication-owned versioned commercial authorization. |
| `ExecutionGrantSnapshot` | retain | Veronica-owned admission-time projection; current validity remains a separate governed input. |
| `ExecutionGrantStatusSnapshot` | demote | BP01/BP03 must decide freshness, revocation, and operation-time use; BP00 only requires fail-closed current authorization. |
| `CapabilityScopeRef` | retain | Expresses ownership/visibility/activation target lineage only; it grants no eligibility or authorization. |
| `OperationActorRef` | retain | Expresses the authenticated acting subject only; it grants no operation authority. |
| `OperationTargetRef` | retain | Keeps existing and planned targets distinguishable without importing target schema. |
| generic `LifecycleTransitionRequest` | demote | A possible shared envelope for downstream Contract use; domain-specific requests take precedence and no lifecycle is fixed here. |
| `WorkOrder` | retain | Governed unit created only after accepted admission; ordinary instance identity is not an open namespace. |
| `WorkflowRun` | demote | BP01 may retain a durable orchestration projection if it has an independent consumer and writer. It is not pre-admitted to Kernel Core. |
| `AgentRun` | retain | Governed agent execution node; tree and state semantics belong to BP01. |
| Root Agent and Sub-agent fact types | merge | Use `AgentRun` with an explicit role/topology; do not create parallel root/sub-agent identities. |
| unqualified `Run` | remove | Ambiguous across WorkOrder, orchestration, agent execution, and invocation. |
| `AgentStep`, plan request/decision/revision/binding concepts | demote | BP01 owns optional planning and replanning. No plan object is mandatory for every runtime. |
| Conversation, branch, turn, message, and history concepts | demote | BP01 owns interaction semantics and authorization interfaces; BP03 owns privacy, sharing, retention, and deletion predicates. |
| Workspace, revision, fork, sharing, merge, and merge-decision concepts | demote | BP01 owns source-cut and concurrent-write semantics. BP00 requires only explicit lineage and writer boundaries. |
| Context source/revision, model invocation snapshot/attestation, compaction, pruning, offloading, and Memory concepts | demote | Context Engineering is BP01 primary responsibility with BP02-BP05 interfaces. Runtime-private opaque summaries cannot become authority. |
| `CapabilityInvocation` | retain | Logical governed capability operation independent of any transport attempt. |
| `InvocationAttempt` | retain | Immutable attempt under one invocation; it cannot change logical operation identity. |
| dispatch disposition, invocation outcome, reconciliation, checkpoint, and resume concepts | demote | BP01/BP04 own detailed state and failure matrices. BP00 requires ambiguous side effects to remain unresolved until governed convergence. |
| `PlatformEvent` | retain | Normalized append-only platform event derived from authoritative facts; it is not current state. |
| `AuditRecord` | retain | Append-only record of security or management action; it cannot substitute for the audited fact/decision. |
| `RuntimeRecording` | retain | Governed replay/debug recording layer; it is not state, audit, or telemetry. |
| Trace, metric, log, presence, cache, and wakeup data | rename | Treat collectively as `Telemetry` when discussing the layer. Individual technologies remain Application-private and non-authoritative. |
| policy, authorization, approval, control, and credential concepts | demote | BP01/BP03 own exact decisions and lifecycles. BP00 retains the rule that authorization is explicit, current, lineage-matched, and non-expanding. |
| budget, capacity, technical usage, settlement, and finalization concepts | demote | BP03/BP04 own fields, ledgers, concurrency, and closure. BP00 retains separate business versus technical authority and fail-closed unresolved usage. |
| `Artifact` and `ArtifactRevision` | demote | BP02 owns lifecycle and delivery eligibility; BP00 requires authoritative content identity to remain distinct from delivery status. |
| capability port/revision/profile and discoverability/resolution/dispatch concepts | demote | BP02 owns exact Port/Profile identities and lifecycle. BP00 retains identity-space, eligibility-separation, and applicability rules. |
| Module, package, Provider definition/configuration/binding/instance/lease, and Sandbox allocation concepts | demote | BP02/BP04 own detailed lifecycle and operability; implementation presence never grants eligibility. |
| Skill import/package/install/activation concepts | demote | BP02 owns content lifecycle; executable-content security predicates belong to BP03. A Skill is not its importer Module. |
| model offering/role/selection, tool offering, and multi-modal content concepts | demote | BP02 owns routing and representation compatibility. BP00 prohibits fixed models, fixed windows, and text-only assumptions. |
| gateway concepts for capability invocation, network egress, artifact storage, and delivery | demote | Candidate internal policy-enforcement roles for BP02/BP03; they are not automatically Contract surfaces or separate authorities. |
| Contract revision/manifest/trace/dependency and conformance concepts | demote | Future Contract may encode accepted Blueprint meaning only. Their presence in project prose creates no Contract authority. |
| Gate subject/definition/result, Evidence, and maturity concepts | demote | BP00 fixes VCS-neutral subject and authority boundaries only. Formal union, fields, gates, and evidence belong to accepted Blueprint plus Contract. |
| `KernelBaselineRevision`, qualification, and freeze concepts | demote | BP05 owns exact freeze inputs and decision. BP00 provides an admission matrix, not a freeze result. |
| `WitnessScenarioRevision` | retain | Stable scenario identity at a high-level architecture boundary; BP05 owns exact scenario and evidence. |
| deterministic reference, independence probe, and real thin implementation roles | demote | BP05 may use them as witness roles; they are not platform fact owners or maturity by themselves. |
| MCP and Agent Skills protocol roles | demote | BP02 may define exact protocol/SDK/role/mapping bindings after accepted inputs. No compatibility is promised here. |
| A2A, ACP, AG-UI, A2UI, Browser, Desktop, RAG, Workbench, Marketplace, and product evaluations | demote | Post-freeze or product/module candidates with their own owners; not Kernel v1 facts or BP00 obligations. |
| `RuntimeSession`, `WorkflowHistory`, `ProviderCheckpointHandle`, `ProviderCursor`, Provider file/message ID, VM/container/pod/thread ID | demote | Adapter-private observations. A protected reference may exist, but the private value cannot be platform authority. |
| unqualified `Branch`, `Checkpoint`, `History`, `Snapshot`, `Profile`, `Manifest`, `Evidence`, `Gateway`, `Admission`, `Activation`, or `Revision` | remove | Ambiguous labels are prohibited in normative text; a scoped name is required. |
| PostgreSQL, Temporal, Redis, a vector database, a framework, model, context-window size, and UI page as architecture facts | remove | They are future feasibility or implementation candidates, never BP00 architecture truth. |
| Provider self-declared applicability, implementation maturity, or official acceptance | remove | Applicability is authority-defined and maturity requires its exact authoritative process. |

## Identity spaces

An identity grants only identity. It does not grant scope, eligibility, authorization, applicability, compatibility, acceptance, or trust.

### Common canonical rules

Every cross-boundary identity space must define a semantic tuple consisting of `space`, `namespace_owner`, `local_identity`, and, when versioned, `revision`. The Contract encoding must be length-delimited and unambiguous. Canonical text components use UTF-8 NFC, are case-sensitive, receive no whitespace trimming or case folding, and must round-trip byte-for-byte. Display labels, URLs, database keys, Git identities, and Provider aliases are never canonical identity.

Unknown spaces, unknown namespace owners, duplicate canonical tuples, aliases without a governed migration decision, malformed encoding, non-canonical Unicode, or a version mismatch fail closed. A canonical identity is never recycled. Migration creates a new identity plus an explicit one-way mapping; it does not mutate the old identity.

| Identity space | Open or closed | Namespace owner | Version and conflict rule | Disposition |
|---|---|---|---|---|
| BlueprintRevision and ADR Decision Revision | closed | Veronica architecture authority | Authority-issued revision identity bound to a canonical Digest; reuse with different bytes is a conflict | Fixed by ADR-BP00-003 |
| normative type and discriminator space | closed | accepted Blueprint, then encoding Contract | New values require an authorized revision; unknown values fail closed | Stable cross-boundary space |
| ordinary internal instances such as WorkOrderId, AgentRunId, InvocationId | closed | sole writer for the owning logical context | Opaque, non-recycled, Contract-encoded; not independently registered | Explicit counterexample to over-formalization |
| `CapabilityScopeRef` and `OperationActorRef` alternatives | closed | accepted Blueprint | Unknown branch or invalid field matrix fails closed | Foundation only; exact Contract follows |
| capability/extension registration identity | governed open | Veronica namespace registry delegated by accepted Blueprint/Contract | Registrant owns only its allocated namespace; collision or unregistered namespace fails closed | BP02 defines exact spaces and lifecycle |
| external service, model, tool, or protocol identity | closed local projection | owning Veronica context | Raw external alias is evidence input, not a platform identity; equivalence requires a governed decision | BP02 defines resolution |
| Gate subject identity | closed discriminated union | owning subject authority plus accepted Gate contract | Identity and Digest must resolve self-contained; unknown subject kind fails closed | Fixed at the boundary by ADR-BP00-004 |

`WorkOrderId` is intentionally ordinary: it needs uniqueness, stable reference, non-reuse, and owning-context validation, but not a public namespace, third-party registration protocol, or independent compatibility promise.

## Lineage, scope, and actor foundation

ADR-BP00-001 selects product-scoped Tenant lineage:

```text
BusinessApplication
  -> ClientApplication
     -> Tenant
        -> Principal
```

A ClientApplication belongs to exactly one BusinessApplication projection. A Tenant belongs to exactly one ClientApplication. A Principal belongs to exactly one Tenant. The same external organization or person appearing in two product contexts has two Veronica projections; equality outside Veronica does not merge them.

The minimum `CapabilityScopeRef` alternatives are `platform`, `client_application`, `tenant`, and `principal`. Each alternative carries exactly the lineage required for its depth and omits deeper fields. A scope may be narrowed only within the same lineage. It never grants discovery, resolution, installation, activation, dispatch, data access, or operation authorization.

`OperationActorRef` identifies an authenticated tenant principal, ClientApplication service principal, or explicitly governed Veronica service actor. It cannot claim a broader or different lineage and does not grant permission. A service actor performing a reduction-only safety action still requires the future authority that owns that action.

Original identity issuance is distinct from authentication of an existing actor.
Member04's bounded initial-installation profile permits only explicitly delegated
initial Lineage/BP03 establishment before ordinary operations are enabled. Its
external commissioning principal is not an OperationActorRef alternative, Kernel
fact owner or ordinary operation actor. Lineage alone issues the initial governed
Veronica service actor in the existing branch; external/provider identities do
not become canonical identities. No Tenant, Principal, ClientApplication or
BusinessApplication projection is inferred from commissioning access.

Negative lineage fixtures:

| Input | Required result |
|---|---|
| Tenant from ClientApplication A with Principal from ClientApplication B | Reject as cross-lineage. |
| ClientApplication service principal plus an invented Tenant field | Reject; the actor cannot forge Tenant authority. |
| Principal-private asset requested at tenant or platform scope | Reject scope widening. |
| Same external user identifier in two Tenants | Resolve to two projections; never merge implicitly. |
| Valid actor and scope with no authorization decision | Reject the operation. |

## Eligibility and applicability

Discoverability, Resolvability, and Dispatchability are independent checkpoints, not a linear status field:

| Checkpoint | Question | Minimum authoritative inputs | Does not grant |
|---|---|---|---|
| Discoverability | May this subject observe that a capability candidate exists? | current lineage, visibility policy, classification, and consumer type | resolution, installation, activation, or invocation |
| Resolvability | May this exact request bind to one exact implementation/profile revision? | discoverable or directly addressed candidate, namespace resolution, lifecycle/admission inputs, scope, and compatibility | dispatch or operation authorization |
| Dispatchability | May this exact authorized operation be sent now? | resolved binding, current eligibility, operation authorization, budget/capacity, lease/fencing, and side-effect policy | success, retry safety, or maturity |

There is no UI-path exemption. A headless, internal, cached, or directly addressed operation must satisfy the same relevant checkpoints. An implementation may be discoverable but intentionally unresolvable, or resolvable but currently undispatchable.

Applicability answers whether an obligation applies to an exact subject/profile under an accepted rule. Only an accepted Blueprint and its machine Contract may own a closed applicability predicate. A Provider, Module, Application, Gate subject, or test runner cannot self-report `not_applicable`. Missing or unknown mapping, an unknown Profile, mismatched subject metadata, or conflicting rules fail closed.

Negative eligibility/applicability fixtures:

| Input | Required result |
|---|---|
| A visible capability with no current resolution authority | Not resolvable. |
| A resolved binding with expired authorization or stale lease | Not dispatchable. |
| A direct API call with no discoverability UI | Still evaluate resolution and dispatch checks; no exemption. |
| Provider says an accepted obligation is not applicable | Ignore the claim and evaluate the authority-owned predicate. |
| Applicable Profile mapping is missing or unknown | Block the affected decision; do not infer non-applicability. |

## Contract stability boundary

ADR-BP00-002 defines six Contract Stability Tiers: Application-facing Stable, Public Extension Stable, Internal Governed, Persistent Internal, Experimental, and Adapter-private. They are commitment categories, not maturity ranks. The same implementation primitive may support more than one surface only if each surface retains its own authority, validation, version, compatibility, and migration decision.

Kernel admission, Contract Stability Tier, Capability Port/Profile classification, and maturity are orthogonal. A Kernel Core fact may be internal; a post-freeze module may consume a stable public Application surface; a persistent schema may require migration without becoming public; an experimental surface does not become eligible merely by existing in code.

## Downstream ownership and explicit non-decisions

- BP01 owns execution state, Context Engineering selection/allocation/pruning/compaction/offloading/invalidation/quality, Conversation/Workspace semantics, Recovery, and multi-agent detail.
- BP02 owns capability, Port/Profile, Provider, Module, Skill, model routing, representation compatibility, Artifact lifecycle, and external service resolution.
- BP03 owns authorization policy detail, external Provider data-processing commitments, content-safety ownership, credentials, tenancy policy, usage, retention, deletion, and audit access.
- BP04 owns failure matrices, dispatch uncertainty, fencing, reconciliation, client observation/reconnect reliability, operability, and vendor-neutral observability feasibility.
- BP05 owns exact WitnessScenarioRevision, freeze input closure, portability evidence, and Evaluation applicability. A zero target PublicExtensionPort set cannot erase a retained Kernel portability obligation.

BP00 does not decide a framework, Runtime, Sandbox, workflow engine, database, vector store, transport, deployment topology, model, context window, UI, or external Provider. It also does not create Technology Feasibility work, Contract artifacts, Application code, Gate results, Evidence, or maturity.
