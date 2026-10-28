# Accepted r26 authority and Contract obligation inventory

## Selection and use

This is a CT00 planning inventory, not a ContractManifest or a platform result.
The only semantic input is [accepted r26][package], Blueprint Digest
`sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2`.
Acceptance uses authority `veronica-repository-owner`, record identity
`a8edc184-1235-4ca3-b0c8-d7db8e53f2ad`, record Digest
`sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3`.
[CT00](../CT00_CONTRACT_FOUNDATION.md) owns this inventory. No old package, proposal,
Git object, feasibility experiment or external standard supplies domain semantics.

Coverage below binds all 15 canonical members and all 54 effective ADR payloads.
A group includes **every paragraph, table row, required fixture and consequence**
in its listed source sections/ADR, including exclusions; it is not limited to the
examples summarized here. The source-section and ADR indexes at the end close that
set explicitly. Schema authors must trace each emitted field, branch, predicate
and fixture back to one of these exact sources. Conversely, every source obligation
must have a machine check, a required runtime observation, or a reasoned non-machine
disposition. A heading count alone does not prove that implementation coverage.

## Common requirements for every group

| Dimension | Required treatment |
|---|---|
| Identity and revision | Use the owning space/namespace and exact immutable identity, revision where applicable, and typed content Digest. FactVersionRef refers to existing content; PlannedTargetRef asserts expected absence. Neither grants an operation. Never infer identity from equal bytes, paths, Git, timestamps or Provider aliases. |
| One owner | The tables name semantic writers. A validator, runner, gateway, database, adapter, observation collector or reconciliation worker does not become another writer. Source-specific refinements in members 02-12 govern the broad member-01 responsibility map. |
| Current state | Where the source declares a current head, initial issuance uses expected absence; successors bind predecessor identity/revision/Digest and expected-current CAS. Same idempotency/payload repeats the same outcome; changed payload, multiple heads or a stale predecessor fails closed. An immutable observation is not automatically a current decision. |
| Scope and consumption | Bind the exact actor, subject, lineage, purpose, operation, payload, policies, dependencies and validity that the source requires. Missing dimensions are not wildcards. Current positive inputs are checked at the action boundary; a historical positive is insufficient. |
| Atomicity | One semantic owner commits its authorized local successor, idempotency/current claim and durable publication intent. Cross-owner inputs are exact references plus BP04 publication/application or reconciliation, not a hidden distributed transaction. Source-specific finite-use consumption points remain distinct. |
| Outcomes | Preserve each owner's exact vocabulary and precedence between conclusive denial/failure and unresolved proof. No global success Boolean, catch-all lifecycle enum, timeout-as-failure or unknown-as-zero. A rejected request cannot create a positive successor. |
| Invalidation | Input, content, policy, lineage, purpose, representation, environment, trust or current-head drift invalidates the affected future consumption. Revocation narrows new use, preserves historical facts and requires governed convergence of pending effects. |
| Testing | Translate all source cases. Every positive has wrong identity/Digest/branch, cross-lineage, missing, stale, conflicting, duplicate/different-payload and wrong/multiple-current counterparts where meaningful. Negative tests must observe both the intended rejection and absence of unauthorized effects. |
| Validation limits | Structural checks establish shape; pure semantic checks compare explicit immutable inputs; currentness/trust/atomicity/physical cleanup require their source authorities and runtime observations. Static snapshots can test decision logic but cannot prove live authority. |

## Surface tiers and admission

The six tiers are exactly `application_facing_stable`, `public_extension_stable`,
`internal_governed`, `persistent_internal`, `experimental`, `adapter_private`
([ADR-BP00-002-R2][decisions]). They are independent of Kernel admission, capability
classification and maturity. The numbered groups below are **semantic obligation
groups, not already-promoted Contract surfaces**.

For each emitted surface the later Contract trace must declare its exact consumer,
one tier, version and compatibility/migration rule. The first identity/reference
candidate has only other Contract validators as consumers and proposes
`internal_governed`; it makes no Application API or third-party promise. Shared
primitives do not give their different consuming surfaces the same tier. Durable
storage mappings, when chosen, need a separately identified `persistent_internal`
surface and migration policy. No detailed surface is silently assigned a public
tier by this inventory. Public extension targets are explicitly empty. Member 01's
KernelAdmissionMatrix remains authoritative: later governance details do not become
Kernel Core because they get a schema. Post-freeze and private dispositions below
are deliberate exclusions from the first implementation, not waived obligations.

## F00 — Architecture, identity and authority foundations

Sources: [00][m00], [01][m01], [README][package], BP00 ADRs.

| Group | Owner and proposed machine boundary | Bindings, convergence and obligations |
|---|---|---|
| F00.1 Lineage, identity, scope and actor | Lineage Authority; each fact's own namespace writer. Canonical identity, FactVersionRef, PlannedTargetRef, CapabilityScopeRef and OperationActorRef encodings. | BusinessApplication → ClientApplication → Tenant → Principal; no merging external identities. UTF-8 NFC, case-sensitive, no trimming/folding, unambiguous length-delimited tuples. Unknown owner/space and recycled/colliding identity fail. Scope branches platform/client_application/tenant/principal have only their required depth; actor branches distinguish tenant principal, ClientApplication service principal and governed Veronica service actor. Identity/scope never grants authority. |
| F00.2 Surface and admission boundaries | BP00 architecture authority; Contract declares each encoded surface's consumer/tier without promoting it. | Preserve all concept-audit retain/merge/demote/rename/remove dispositions, KernelAdmissionMatrix categories and six tier rules. Optional plans and detailed Context types are not automatically Core. Private WorkflowRun, RuntimeSession, histories, handles, cursors and generic aliases cannot become facts. |
| F00.3 Revision/package integrity and acceptance | Blueprint/ADR issuing authority; later Contract revision authority owns its own content. Existing Blueprint resolver remains unchanged. | Explicit r26 selection, exact local member/order/ADR closure, byte framing and self-reference exclusion; strict path/layout and no-Git resolution. Content integrity, AcceptanceRecord integrity and externally selected trust tuple are separate. Never re-encode r26 with the new Contract codec. Issued identity is not rebound; rollback selects another explicitly authorized immutable input. |
| F00.4 One-way composition and observation | Each member-01 fact owner; Audit Append and Recording Append authorities separately. | One writer/local transaction, governed cross-context convergence, exact source cuts, expected audit obligations, recording gaps and retention. Current state, AuditRecord, RuntimeRecording, PlatformEvent and Telemetry stay distinct. Gateway enforcement/read models/caches/TF00 reports have no semantic write authority. |
| F00.5 Applicability and portability | Accepted owner-defined applicability; BP02 capability governance, BP05 Witness/Gate owners. | Discovery/resolution/dispatch are independent checkpoints. Missing rules/profiles mean blocked/unresolved, never provider-declared not-applicable. Preserve high-level Witness inputs/outputs and Kernel independence despite empty extension targets. TF00 is non-authoritative and is not repeated here. |

## F01 — Execution, Context and Workspace

Source: [02][m02], all eight BP01 ADRs; cross-owner predicates remain in F03/F04/F05/F06/F07.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F01.1 WorkOrder and AgentRun | BP01 Execution Authority; admission decision remains BP03. | BP01 consumes exact admitted decision once, claims planned WorkOrder/root AgentRun, applies only the source transition matrix under expected absence/current. Refused transition has no success state. WorkflowRun is an optional private orchestration projection; framework success never writes platform terminal truth. |
| F01.2 Multi-agent and control | Execution Authority for topology/control application; BP03 owns authorization/control predicates. | Spawn one direct child with contracted grant/accounting lineage and publication; Handoff only to direct child. Reject self/ancestor/sibling/cross-tree/cross-WorkOrder, duplicate changed spawn and collaboration-edge authority. Cancellation is bounded and monotonic; late child output cannot resurrect a parent. Optional AgentStep/plan use retains explicit request/decision/source/current inputs and is not mandatory. |
| F01.3 Conversation, Context and engineering | BP01 Context Authority, with BP03R2 privacy/Memory access. | Immutable branch/turn/message/source cuts; source provenance and declared role/instruction precedence survive assembly, retrieval, compaction, pruning/offload. Exact representation/model capacity, coverage, loss and invalidation are explicit. No opaque summary authority, silent truncation or model-target drift. Policy decisions cannot be inferred from same-Tenant content. |
| F01.4 Workspace and result contribution | BP01 Context/Workspace owner; BP02 owns Artifact identity/eligibility. | Explicit forks, immutable contribution/source cut, authorization and expected-current merge/conflict decision. A committed merge creates one successor. File existence/child output is not Artifact promotion or permission to overwrite another lineage. |
| F01.5 Recovery and client observation | Execution/Context own checkpoint and client semantic state; BP04 owns delivery/fencing knowledge. | One continuation from exact checkpoint/current source cuts with fresh generation/fencing and current predicates. Unknown effects remain unresolved; migration requires exact succeeded result. Snapshot/event cuts, reauthorization, gaps/reconnect/replay cannot create state. Reject second continuation, stale cursor/cut or implementation history replacing state. |

## F02 — Capability identity, content and semantic operations

Source: [03][m03], BP02 ADRs 001-007. Additional lifecycle is F08.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F02.1 Port/Profile identity and evolution | Capability Governance Authority. | Exact PortId/PortRevision, Profile identity bound to one PortRevision, CapabilityPortProfileRef, governed namespace and explicit compatible relation. Consumer direction/representation/loss/order/completion distinctions cannot be inferred from a common SDK. Unknown Profile or incompatible revision fails. |
| F02.2 Classification, scope and checkpoints | Capability Governance Authority; final authorization remains BP03, physical dispatch BP04. | Preserve classification `internal`, `experimental`, `remove`, `defer`, `target_public_candidate` as nongrant. Exact Scope/Profile/consumer/policy at independent Discoverability, Resolvability, Dispatchability checks; no UI/cache/direct-address exemption, scope widening or implementation-selected applicability. |
| F02.3 Provider references | BP02 definition/binding owners. | ProviderDefinitionRef, ExternalProviderServiceRef and ProviderBindingRef bind exact definition/service/Profile/scope/configuration; external alias/equal endpoint is not identity. Config/activation belongs F08, resource/Lease F07. |
| F02.4 Artifact | Artifact Authority; BP03 safety/handling and BP04 delivery are separate. | Logical identity, immutable revision, exact content Digest/length/source/creation and lineage. Promotion request, eligibility (`eligible`, `not_eligible`) and physical receipt are separate. Stored/final bytes, equal Digest or transport success cannot create eligibility; source drift and transformed output require fresh exact decisions. |
| F02.5 Transformation | Transformation semantic owner under BP02. | Exact input/output/source cuts, representation, loss/order/required-output closure, authorization and normalized BP04 outcome. `completed`, `failed`, `cancelled`, `unresolved` remain distinct. Missing output/unknown side effect/timeout cannot complete; redaction is not itself export authorization. |
| F02.6 Skill content | Skill content authority under BP02; safety F06 and lifecycle F08. | Closed immutable package/entry/dependency/content closure. Classification `declarative_only`, `executable_bearing`, `unresolved` is not installation, execution or trust. Unknown/dynamic/conflicting content is unresolved; executable-bearing is not blanket forbidden or implicitly allowed. |

## F03 — Admission, authorization and Credential

Source: [04][m04], BP03 ADRs 001-003.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F03.1 Business projection and admission | BusinessApplication owns original intent/grant; BP03 Authorization Authority owns the verified projection/admission boundary and alone issues WorkOrderAdmissionDecision. | Exact issuer/source revisions/Digests/lineage and current issuer status; recent timestamp is not current authority. `admitted`, `rejected`, `unresolved`; BP01 separately consumes the admitted decision. Reject revoked issuer, changed payload, double admission and cross-product projection substitution. |
| F03.2 Grant contraction and operation authorization | BP03 Authorization Authority. | ExecutionGrantSnapshot → WorkOrder grant → AgentRun grant → OperationAuthorizationDecision → Credential use, all non-expanding and exact to operation/payload/scope/purpose. `authorized`, `denied`, `unresolved`; currentness at consumption, no consent/eligibility/budget/safety predicate replacing final permission. |
| F03.3 Approval and reduction-only control | BP03 approval/control owners; BP01 applies exact execution control. | Approval `granted`, `denied`, `unresolved`; finite-use approval consumed when the authorized operation decision commits, not at dispatch. Release only if no authorized decision committed. Last-use races, response loss and failed later dispatch never replenish it. Safety intervention only narrows and needs its own authority. |
| F03.4 Credential | Credential Authority and governed material-release executor with distinct roles. | Credential identity/revision, protected reference, current grant, permitted material scope/TTL/release/rotation/revocation. CredentialGrantDecision `granted`, `denied`, `unresolved`; only `granted` creates CredentialGrant. Finite-use is consumed on authorized material release, not reference issuance. Unknown release blocks re-release until convergence. No secret bytes in Contract fixture, Context, telemetry or logs; stale secret, last-use races and cross-purpose use fail. |

## F04 — Technical usage, Budget and Settlement

Source: [05][m05], BP03R1 ADRs 001-003. F07 applies decisions but never redecides them.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F04.1 Usage recognition/application | BP03R1 Usage Accounting Authority owns the accounting projection, source observation registration and recognition; BP01 retains the original execution operation and other source facts retain their own writers. | Exact PlatformTechnicalOperation/TechnicalUsageSourceObservation source, dimensions, quantity/unit, scope, recognition decision and applied Entry. Recognition/adjustment `allowed`, `denied`, `unresolved`. Observation and decision are not already applied usage. Repeated same decision applies once; changed quantity/source/Digest is conflict. |
| F04.2 Correction, reversal and late originals | Usage Accounting Authority. | Immutable backward acyclic same-scope/dimension/unit linkage; no over-reversal or rewriting original. Late source with no original requires reopen plus late-original path, not fabricated adjustment. Unknown/unapplied effect blocks closure; telemetry cannot fill missing usage. |
| F04.3 Budget | Budget Accounting Authority, not Capacity Authority. | Exact authorization `authorized`, `denied`, `unresolved`; reserve/consume/release transitions `allowed`, `denied`, `unresolved`; ledger/current/idempotency, contracted child scope and explicit accounting units. Race/duplicate/unknown dispatch cannot create free budget or implicit release. Separate BudgetLedgerAdjustmentDecision (`allowed`, `denied`, `unresolved`) binds the exact account, target Entry/current head, same lineage/scope/dimension/unit and governed source; only allowed authorizes append-only correction/reversal, never history rewrite, cross-account/unit adjustment, over-release or over-reversal. |
| F04.4 Settlement | Settlement Accounting Authority; BusinessApplication alone owns commercial settlement. | Scope/input/source closure, NoUsageAttestationDecision (`attested`, `denied`, `unresolved`), closure (`closed`, `denied`, `unresolved`), reopen (`opened`, `denied`, `unresolved`), finalization (`finalized`, `denied`, `unresolved`). Pending/unapplied/unknown/late observations prevent false zero or finalization. Exact technical evidence goes one-way to business; no currency/invoice authority imported. |

## F05 — Data, privacy, retention and export

Source: [06][m06], BP03R2 ADRs 001-004.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F05.1 Classification and handling | Data Classification and Data Handling authorities as named in member 06. | DataClassRef uses governed-open registry. Classification `classified` requires nonempty known refs; `unresolved` has no class refs. Canonical ordered unique complete classification evidence; Handling `allowed`, `denied`, `unresolved` binds same complete sequence as privacy/lifecycle/export. Missing/reordered/duplicate evidence is not silently normalized. |
| F05.2 Consent and privacy | BusinessApplication owns ConsentSourceRevision; Consent Projection Authority owns ConsentStatusSnapshot; Privacy Access Authority owns privacy policy/basis and purpose-specific Conversation/Memory decisions. | Basis `applicable`, `denied`, `unresolved`; action decisions `allowed`, `denied`, `unresolved`. Current source/policy, exact source cuts, visibility/share/revoke/purpose/representation. Same-Tenant or historical consent never implies access; cross-product/Principal and revoked-source reuse fail. |
| F05.3 Retention, hold and deletion | Data Lifecycle Authority; physical executors only report observations. | Retention `retention-required`, `retention-not-required`, `unresolved`; hold `held`, `released`, `unresolved`; semantic deletion `deletion-authorized`, `deletion-denied`, `unresolved`; completion `completed`, `incomplete`, `unresolved`. Complete copy/storage/derived/backup closure, explicit hold conflict and restoration tombstones. Shared-key erasure or inaccessible copy does not prove deletion. Minimum causal proof retained only under current policy; hashes may be sensitive. |
| F05.4 Redaction and export | Export Governance Authority; BP02 owns transformation/output and BP04 delivery. | Export `eligible`, `denied`, `unresolved`, bound to exact purpose/recipient/output/handling. Redaction/output existence is not export; `no-export`, incomplete projection and stale source block. Evidence/telemetry export obey these same predicates. |

## F06 — Untrusted content and interpretation safety

Source: [07][m07], BP03R3 ADRs 001-004.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F06.1 Content safety | Content Safety Authority. | `satisfied`, `denied`, `unresolved`; exact source/role/precedence/coverage/policy. Nested, quoted, encoded, retrieved or model-generated instructions stay content under BP01's declared role. Safety cannot rewrite instruction precedence or create intent. |
| F06.2 Interpretation | Interpretation Safety Authority. | `allowed`, `denied`, `unresolved` for one exact mode/representation/subject/resource closure. The eight named modes are a governed-open vocabulary, not a forever closed enum. Opaque store/pass-through grants no parse/decode/render/model_consume/transform/execute. Unknown/nested/encrypted/polyglot/active media and resource bombs require complete exact coverage. |
| F06.3 Skill safety | Skill Safety Authority. | `satisfied`, `denied`, `unresolved` over content classification, source/signer/dependencies/capabilities/isolation/current policy. Declarative still needs safety; executable-bearing needs exact coverage. Mutable dependency, signer conflict, dynamic download, revocation and scope drift block. No lifecycle or instruction authority is created. |
| F06.4 Artifact scan and directed chain | Artifact Scan Authority; other safety owners remain separate. | `passed`, `failed`, `unresolved` binds ArtifactRevision/Digest/rules/evidence/complete nested coverage. Exit zero/timeout/partial scan cannot pass. Output transformation requires new decision. Current-head/CAS/idempotency are exact; negative successor defeats old-positive replay. BP01/BP02 sources and BP03R2 predicates → safety predicates → DataHandling → final OperationAuthorizationDecision → executor. Exclude downstream facts from upstream decision inputs to prevent cycles. |

## F07 — Reliability, resources and operability

Source: [08][m08], BP04 ADRs 001-009.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F07.1 Publication and Inbox | Source/consumer fact owners commit state and Outbox/final Inbox respectively; Publication Reliability Authority and Inbox Reliability Authority own attempts/receipts only as specified. | Immutable source+Outbox local commit; publication attempt/receipt distinct. InboxProcessingAttempt may precede failed application; final IdempotentInboxReceipt+successor+watermark+new Outbox commit together at consumer. Crash/response-loss/duplicate-different-Digest/order-gap cases must not repeat semantic effect. No mutable published flag or global ordering. |
| F07.2 Accounting application | Accounting Application Executor under exact BP03R1 semantic decision. | One authorized A-path ledger entry/watermark plus immutable application/idempotency/publication closure. Unknown application knowledge enters reconciliation; executor cannot recreate recognition or infer ledger change from a timeout. |
| F07.3 Dispatch | Dispatch Reliability Authority. | Disposition `not_dispatched`, `possibly_dispatched`, `dispatched`; normalized outcome `succeeded`, `failed`, `cancelled`, `unknown`. Retry only proven-not-dispatched, same-operation external idempotency, or explicit safe reconciliation successor. Late cancel/revoke result and conflicting observations retain uncertainty. Provider observation → normalized outcome → BP02 completion, never inverse. |
| F07.4 Resources, Lease and time | Resource Lifecycle Authority. | Worker/Runtime/Sandbox/Provider session/resource lifecycle, generation/FencingToken at every protected write. Activation/renew/drain/revoke/release/cleanup/destroy/recovery bind current authorized source. Cleanup `succeeded`, `failed`, `unknown`; unknown blocks identity/scope reuse. Clock/skew/jump/suspend/heartbeat/timer are observations, not lifecycle writers. A/B/C contention and expire/renew CAS must reject stale actors. |
| F07.5 Provider, delivery and migration | Provider Convergence Authority. | Protected callback/poll binding, sequence, attempt and overlap/loss/late evidence. Delivery exact Artifact/recipient/purpose/length/chunk/range/receipt chain/handling/auth/fencing; missing/overlap/reorder cannot finalize. Migration exact source/target/cut/Lease/fence, result `succeeded`, `failed`, `unknown`; only exact success enters recovery. No delivery/completion second writer or dual-token migration. |
| F07.6 Capacity | Capacity Authority. | Atomic all-bucket reservation `allowed`, `denied`, `unresolved`; exact subject/Profile/Binding/lineage/class/failure-domain/priority/policy/quantity/duration. Attach/renew/release/expire/revoke use current CAS; duplicate idempotency, fairness/isolation and no silent borrowing. Capacity is not Budget, permission or Lease; reconciliation record cannot mutate a bucket. |
| F07.7 Events and operations | Platform Event and Operability Authority; source facts retain their writers. | Append envelope/stream-local sequence/cursor/gap/replay/retention; no event creates source state. Backup/restore/upgrade/config or secret rotation/migration/drain/rollback/failure recovery require exact revisions, owner, checkpoints, fencing and convergence; partial/unknown blocks reuse, tool exit is observation only. |
| F07.8 Observability | Observability Policy Authority; each producer owns only its stream. | Governed correlation/sampling/redaction/export/retention/latency across model and non-model work, wait/resume/callback/transformation/resources/delivery. Model-only fields optional, export failure isolated, `no-export` enforced before queueing/export. TechnicalUsage projection is one-way; telemetry cannot become audit, recording, state or accounting. |
| F07.9 ReliabilityProfile | Reliability Profile Authority. | Exact profile/revision/workload/environment/failure model/window/availability/RTO/RPO/recovery/cleanup/measurement/policy/architecture/Contract binding; `satisfied`, `not_satisfied`, `unknown`. No model-quality or production grant. T1-T7 table is feasibility-only disposition; reports do not implement these future conformance obligations. |

## F08 — Lifecycle, selection and qualification

Source: [09][m09], BP02R3 ADRs 001-004. All concepts remain Platform Governance.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F08.1 Module | Module Lifecycle Authority. | Definition/package/dependency/source/license/trust/integrity closure distinct from presence/admission. Installation `installed`, `denied`, `unresolved`; enable `enabled`, `disabled`, `denied`, `unresolved`. Inert staging is not execution. Uninstall/disable/upgrade/rollback new requests and exact old/new/config/compatibility/no-dual-writer/cleanup disposition; never restore revoked trust or fencing. |
| F08.2 Provider | Provider Lifecycle Authority. | Configuration `active`, `inactive`, `denied`, `unresolved`; activation `active`, `draining`, `inactive`, `denied`, `unresolved`. Exact definition/binding/instance/profiles/scope/configuration/admission/BP03 and BP04 capacity/Lease inputs. Instance is a semantic use boundary, not process/account. Unknown stop is not proven cleanup; heartbeat cannot activate; no mixed test/formal chain. |
| F08.3 Skill and protocol mapping | Skill Lifecycle Authority; Interoperability Mapping Authority for directional maps. | Installation `installed`, `denied`, `unresolved`; activation `active`, `inactive`, `denied`, `unresolved`; exact importer/content/scope/safety/source cuts and dependency/execution boundary. Skill differs from importer Module. Each protocol direction binds specification, SDK, implementation, role, Port/Profile, representation/loss/order/completion/error. No MCP/Agent Skills compatibility selected. |
| F08.4 Offering and selection | Offering Authority, Selection Authority. | Immutable Capability/Model offerings and policy with exact ordered eligible candidate sequence, deterministic preference/tie-break/fallback. `selected`, `no-match`, `unresolved`; missing input differs from conclusively empty selection. Reselection requires new authorization and BP01 Context evaluation; possible prior dispatch must reconcile before second effect. |
| F08.5 Capability semantic completion | Capability Operation Authority. | Exact operation, input cuts, expected outputs or explicit no-output, loss/order/completion, invocation/auth/accounting references; `completed`, `failed`, `cancelled`, `unresolved`. Required output and relevant effects must converge. Transformation completion is referenced, not reissued; BP01 terminal, BP04 outcome and accounting closure remain independent. |
| F08.6 Restricted tests and qualification | Test Admission Authority; Compatibility Qualification Authority. | Test admission `admitted`, `denied`, `unresolved` only exact bounded synthetic purpose with source/license/security/isolation/limits/environment/expiry/cleanup; no formal-admission bootstrap cycle. Qualification `qualified`, `rejected`, `unresolved` requires all applicable obligations, two independent real implementations, valid current evidence and known cleanup. A failed authentic report never becomes positive qualification. |
| F08.7 Formal admission and target set | Formal Module Admission Authority; Capability Governance Authority owns targets. | Formal `admitted`, `denied`, `unresolved` needs exact frozen inputs/public targets and current passed ModuleAdmissionGate; full activation chain shares formal admission identity. Complete FormalProviderActivationSetRevision keeps each member's owner. Explicit target set zero creates no public promise, registration or per-Profile positive qualification. Cache/registry storage/private DI stay private; no invented ProviderBindingProfilePairSet or ConformanceProfile entity. |

## F09 — Witness and Evaluation

Source: [10][m10], BP05 ADRs 001/004.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F09.1 Scenario and applicability | Witness Scenario Authority; Witness Applicability Authority. | Immutable WitnessScenarioRevision exact inputs/fixture/source/setup/order/limits/observation/evaluator/cleanup/stops. Scenario, fixture and distinct execution identities separate. Total obligation mapping `required`, `not-applicable`, `unresolved`; exclusion requires positive accepted rule. All eleven source coverage rows and four shared/private MCP/Skill scope cases are mandatory as specified, without claiming wire support. |
| F09.2 Independence and execution | BP05 Witness result owner; source observation writers stay distinct. | Two materially different real implementations with actual state/lifetime behind unchanged consumer; oracle/probe/mock/replay/wrapper/endpoint change is not a second implementation. Per-branch `passed`, `failed`, `unresolved`, exact execution/evidence/cleanup, predetermined seeds/counts/thresholds, preserved failures. Kernel pair remains required for zero extension targets. Required runtime proof cannot be discharged by this inventory. |
| F09.3 Evaluation | Evaluation Authority. | Post-freeze EvaluationProfile/Decision exact deployment/environment/formal activation/data/evaluator/model/prompt/Skill/Context/metrics/units/thresholds/sampling/seeds/uncertainty/handling/cleanup/validity. `satisfied`, `not-satisfied`, `unresolved`; every required metric passes, no dropping failures. Metric groups remain separate. Sole required consumption is ProductionReadinessGate, not Kernel freeze or Module admission. Changed inputs require new assessment. |

## F10 — Typed Gate subjects, environment and evidence

Source: [11][m11], BP05 ADR002 and BP00 ADR004.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F10.1 Typed subject content | Each branch's named content authority; Gate Definition Authority owns union. | Exactly nine branches listed below; branch-specific resolver/bytes/closure first, then applicability. Wrong/extra branch fields, Git subjects, symlink/layout tricks, missing members and arbitrary-dictionary Digest fallback reject. Subject cannot contain its own future result/decision. |
| F10.2 Environment | Assessment Environment Authority describes assessment conditions; original config/resource/policy facts keep source owners. | EnvironmentRevision exact identity/revision/Digest/purpose/scope/platform/toolchain/build/deps/components/config/activation/isolation/network/file/data/limits/topology/failure-domain/clock/owner/validity/source cuts. Expected-absence/current disposition, currentness and source drift checks. Admission/execution same environment; each independent implementation binds its own comparable one. Deployment/Evaluation exact match; historical test evidence cannot be relabeled. |
| F10.3 Gate definition, applicability and result | Gate Definition Authority; Gate Applicability Authority; each definition-designated Result Authority. | Definition exact semantic/profile/predecessor/evaluator/evidence/validity/result-authority; applicability `required`, `not-applicable`, `unresolved`; result `passed`, `failed`, `unresolved`. Complete per-obligation/current typed predecessor proof, no majority waiver. Re-evaluation new result identity and current disposition; repository review is never GateResult. |
| F10.4 Evidence and trust | Evidence Trust Authority; collectors only own collection observations. | Ordered complete unique EvidenceManifest/Bundle, exact execution/subject/obligation/producer/source/fixture/environment/dependency/handling/retention/validity/gaps. Integrity, issuer authenticity, current trust, completeness, applicability and validity separate. Trust policy names permitted verification methods under BP03; hashes/self-signatures cannot supply trust. Deleted/inaccessible required proof blocks future consumption; no-export/redaction cannot conceal failure. |

GateSubject branches: `ContractRevision`, `ApplicationDependencyLockRevision`,
`ApplicationBaselineRevision`, `PlatformIntegrationRevision`,
`ExtensionQualificationSubjectRevision`, `KernelBaselineRevision`,
`ModulePackageRevision`, `DeploymentRevision`, `EvaluationSubjectRevision`.
EnvironmentRevision is an input, not a tenth branch. Their complete field bindings
remain the source table in member 11; none is an arbitrary extensible dictionary.

| Gate (closed catalog) | Subject | Required dependency/disposition |
|---|---|---|
| ContractArtifactGate | ContractRevision | Accepted Blueprint/ADR, total semantic trace, encoding/conformance/compatibility. CT00/CT01 checks are not its result. |
| ApplicationDependencyLockGate | ApplicationDependencyLockRevision | Exact passed ContractArtifactGate and complete supply-chain/toolchain lock. |
| ApplicationBaselineGate | ApplicationBaselineRevision | Exact passed lock and Contract; component conformance. |
| PlatformIntegrationGate | PlatformIntegrationRevision | Exact passed baseline/lock/Contract and all required Kernel integration Witness. |
| ExtensionFreezeGate | ExtensionQualificationSubjectRevision | Exact target declaration, qualifications/test pair/Witness; baseline/integration where depended upon. Zero targets still require verified passed result. |
| ReliabilityGate | KernelBaselineRevision | Passed integration, exact ReliabilityProfile and recovery/operability/cleanup proof. |
| SecurityGate | KernelBaselineRevision | Passed integration, exact security/data/auth policies and Witness. |
| CompatibilityEvolutionGate | KernelBaselineRevision | Passed integration and exact supported predecessor/support/migration/rollback relation. First-baseline exclusion removes only predecessor migration branches. |
| KernelFreezeGate | KernelBaselineRevision | All preceding eight exact current passed results with subject composition/evidence closure. Eligibility only. |
| ModuleAdmissionGate | ModulePackageRevision | Frozen Kernel/Contract, exact compatibility/security/supply-chain/upgrade scope and admitted tests. Eligibility only. |
| DeploymentQualificationGate | DeploymentRevision | Frozen Kernel, applicable ModuleAdmissionGate/formal activation set and exact operational environment. |
| EvaluationGate | EvaluationSubjectRevision | Passed deployment qualification, exact post-freeze profile/activation and all required metrics. |
| ProductionReadinessGate | DeploymentRevision | Passed deployment qualification, passed EvaluationGate/satisfied EvaluationDecision, current formal activation/security/reliability/operations/rollback. No production grant. |

## F11 — Freeze and production decisions

Source: [12][m12], BP05 ADRs 003/004.

| Group | Sole owner / surface | Required semantics and cases |
|---|---|---|
| F11.1 Kernel subject and freeze | Kernel baseline content owner; Kernel Freeze Authority owns decision/activation. | Exact accepted Blueprint/Contract/lock/baseline/integration/targets/candidates/support/profiles/environment classes; lifecycle-neutral content excludes future decision/result. All eight predecessors above match their corresponding subject references, in source table order, plus KernelFreezeGate. `frozen`, `rejected`, `unresolved`; separate decision atomically emits exactly named public activation bindings and publication. Empty set emits zero bindings, never skips Kernel obligations. |
| F11.2 Compatibility and invalidation | Named Contract/Kernel/Profile owners under source policies. | Exact support windows, errors, migration/coexistence/deprecation/retirement/rollback; new target or breaking meaning returns to BP02 and Blueprint. Drift/revocation stops new dependent use, keeps history and reconciles in-flight effects. Older bytes do not restore revoked trust/fencing. |
| F11.3 Deployment and production | Deployment configuration authority; Production Approval Authority. | Formal activation chain/complete set and exact environment/workload/owner/rollback closure. ProductionApprovalDecision `approved`, `denied`, `unresolved` binds current readiness/evidence, scope/purpose/traffic/resource/validity/actor/incident owner/current predecessor. Readiness does not grant traffic; approval still cannot replace business commercial authority or per-operation BP03 permission. |

## Deliberate non-machine and deferred dispositions

- F00's existing Blueprint packaging/acceptance remains consumed through its own
  exact verifier. Contract cannot retrofit its new JSON/CBOR formats onto it.
- Framework/database/runtime/container/DI/event-bus/private IDs, optional private
  orchestration, cache storage, registry storage and concrete models are Application
  choices, not missing Contract facts. Only authorized protected observations cross.
- Concrete interoperability roles/targets, post-freeze product Modules, Browser,
  Desktop, RAG, Workbench, Marketplace, A2A/ACP/AG-UI surfaces are unselected;
  no schema fabricated for them. A2UI is likewise a deferred product/protocol candidate.
- Numerical policy thresholds, finite explicit support sets and concrete test counts
  are future versioned authority inputs fixed before tests, not values CT00 guesses.
- Cryptographic verification mechanisms must be approved for exact artifact classes
  before any Gate execution. A field named signature is not that implementation.
- Remaining domain implementation groups above are deferred from CT01 only. They are
  not removed from ContractArtifactGate's complete conformance/trace obligation.

## Source-section closure

Each entry below is exact to this accepted package. Section inclusion covers nested
sections and tables; nested headings are also listed to expose accidental omission.
README and all BP00 packaging ADRs map to F00.3. DECISIONS' declaration/marker grammar
maps to F00.3; its complete payloads map through the following ADR index.

| Canonical member / section | Obligation group |
|---|---|
| [00_ARCHITECTURE_BASELINE.md][m00] — Revision content and authority | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Standalone snapshot boundary | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Architectural invariants | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — System and authority boundary | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Project concept audit | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Identity spaces | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Common canonical rules | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Lineage, scope, and actor foundation | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Eligibility and applicability | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Contract stability boundary | F00 |
| [00_ARCHITECTURE_BASELINE.md][m00] — Downstream ownership and explicit non-decisions | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Snapshot packaging ownership | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Purpose | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Logical context and fact authority matrix | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Writer exclusion rules | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Cross-context consistency patterns | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Failure convergence matrix | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Information layers | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Kernel Admission Matrix | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Admission negative fixtures | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Kernel v1 WitnessScenarioRevision boundary | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Required high-level inputs | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Required high-level outputs | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Phase boundaries | F00 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md][m01] — Technology Feasibility Track interface | F00 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Scope and authority | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Execution boundary | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Multi-agent and control boundary | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Context and Conversation | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Context Engineering | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Workspace and results | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Recovery and client observation | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Cross-slice boundaries | F01 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md][m02] — Boundary checks | F01 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Scope and authority | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Capability Port/Profile identity | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Compatible evolution | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Classification non-grant boundary | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Capability scope binding | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Lifecycle checkpoints | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Provider definition external service and binding references | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Artifact identity lineage lifecycle and eligibility | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Transformation operation lifecycle and semantic completion | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Skill package content identity and classification | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Ownership and deferred surface | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — Required fixtures | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F1: classification non-grant | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F2: identity | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F3: scope and checkpoint separation | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F4: Provider reference separation | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F5: Artifact lineage and eligibility | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F6: Transformation semantic completion | F02 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md][m03] — F7: Skill content classification non-grant | F02 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Scope and authority | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Commercial source facts and verified projections | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — WorkOrder admission | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Authorization lineage and contraction | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Approval and control boundary | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Credential identity reference and grant | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Ownership and deferred surface | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — Required fixtures | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — F1: issuer projection and admission | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — F2: authorization contraction | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — F3: finite-use approval and control | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — F4: Credential separation | F03 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md][m04] — F5: cross-slice non-authority | F03 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Revision content and authority | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Accounting authority map | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Shared identity and lineage | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Platform technical operation and source observation | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Usage recognition and Entry application | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Usage correction and reversal | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Budget authority and separation | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Settlement scope, closure, and finalization | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — BusinessApplication evidence boundary | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — BP04 directed application and reconciliation boundary | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Required failure obligations | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Deferred concerns and non-goals | F04 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md][m05] — Acceptance obligations | F04 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Authority allocation | F05 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Classification and handling | F05 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Consent, privacy, Conversation, and Memory | F05 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Retention, hold, and deletion | F05 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Redaction and export | F05 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md][m06] — Boundary and fixtures | F05 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Scope and authority | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Common decision revision and current-head discipline | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Content safety and confused-deputy boundary | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Interpretation modes, multimedia, and opaque handling | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Skill safety predicate | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Artifact scan predicate | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Directed consumption and operation authorization | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Ownership and deferred surface | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — Required fixtures | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F1: nested and model-generated instruction non-authority | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F2: opaque and interpretation-mode separation | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F3: multimedia and parser boundary | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F4: Skill classification and safety non-grant | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F5: scan evidence and eligibility separation | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F6: output rescan and drift | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F7: current-head concurrency and corruption | F06 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md][m07] — F8: directed authorization and cross-lineage isolation | F06 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Scope and authority boundary | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Immutable append and versioned-current discipline | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Publication and incoming application | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Accounting decision application | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Dispatch knowledge and external side effects | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Resource lifecycle, Lease, fencing, and time | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Provider convergence, delivery, and migration | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Capacity authority | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Platform events and operability | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Observability policy and telemetry non-authority | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — ReliabilityProfile and technology hypotheses | F07 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md][m08] — Failure and adversarial obligations | F07 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Scope and authority | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Common governed-decision rule | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Module content and installation | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Provider configuration and activation | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Skill lifecycle and interoperability | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Offerings and deterministic selection | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Generic capability semantic completion | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Restricted test admission, qualification and formal governance | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Disposition of previously deferred BP02 concerns | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Explicit initial public-target baseline | F08 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md][m09] — Required architecture consistency cases | F08 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Authority and scope | F09 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Obligation applicability and coverage | F09 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Independence and replacement proof | F09 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Execution and result integrity | F09 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Post-freeze scenario and product Evaluation | F09 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md][m10] — Required negative architecture cases | F09 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Blueprint acceptance versus platform maturity | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Closed Gate subject branches | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Assessment environment ownership and exact matching | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Gate definitions, applicability and results | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Evidence integrity, authenticity and current use | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Closed Gate catalog and directed dependencies | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Runtime composition and architecture-completeness disposition | F10 |
| [11_ARCHITECTURE_ACCEPTANCE.md][m11] — Required adversarial cases | F10 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Freeze eligibility is not activation | F11 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Exact freeze-input matrix | F11 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Freeze decision and public activation | F11 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Compatibility and support commitments | F11 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Formal activation, deployment and production | F11 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md][m12] — Required consistency cases | F11 |
| [README.md][package] — Reading order | F00 |
| [README.md][package] — Snapshot metadata | F00 |
| [README.md][package] — Explicit selection and portable resolution | F00 |
| [README.md][package] — Metadata and canonical Digest | F00 |
| [README.md][package] — Local effective ADR snapshot | F00 |
| [README.md][package] — Candidate and acceptance boundary | F00 |

## Effective ADR closure

The following identities refer to the complete local canonical payloads in
[DECISIONS][decisions], in effective declaration order. No ADR is resolved by family
or by reading a historical revision. The grouped mappings include each ADR's
context, decision, consequences, alternatives and required cases.

| Exact effective Decision Revision | Obligation groups |
|---|---|
| `ADR-BP00-001-R2` | F00.1 |
| `ADR-BP00-002-R2` | F00.2 |
| `ADR-BP00-003-R2` | F00.3 |
| `ADR-BP00-004-R2` | F10.1 / F00.3 |
| `ADR-BP00-005-R2` | F00.5 |
| `ADR-BP00-006-R2` | F00.3 |
| `ADR-BP00-007-R2` | F00.3 |
| `ADR-BP00-008-R4` | F00.3 |
| `ADR-BP01-001-R1` | F01.1 |
| `ADR-BP01-002-R1` | F01.1 |
| `ADR-BP01-003-R1` | F01.2 |
| `ADR-BP01-004-R1` | F01.3 |
| `ADR-BP01-005-R1` | F01.3 |
| `ADR-BP01-006-R1` | F01.4 |
| `ADR-BP01-007-R1` | F01.5 |
| `ADR-BP01-008-R1` | F01.5 |
| `ADR-BP02-001-R1` | F02.1 |
| `ADR-BP02-002-R1` | F02.2 |
| `ADR-BP02-003-R1` | F02.2 |
| `ADR-BP02-004-R1` | F02.3 |
| `ADR-BP02-005-R1` | F02.4 |
| `ADR-BP02-006-R1` | F02.5 |
| `ADR-BP02-007-R1` | F02.6 |
| `ADR-BP03-001-R1` | F03.1 / F03.2 |
| `ADR-BP03-002-R1` | F03.3 |
| `ADR-BP03-003-R1` | F03.4 |
| `ADR-BP03R1-001-R1` | F04.1 / F04.2 |
| `ADR-BP03R1-002-R1` | F04.3 |
| `ADR-BP03R1-003-R1` | F04.4 |
| `ADR-BP03R2-001-R1` | F05.1 |
| `ADR-BP03R2-002-R2` | F05.2 |
| `ADR-BP03R2-003-R2` | F05.3 |
| `ADR-BP03R2-004-R2` | F05.4 |
| `ADR-BP03R3-001-R1` | F06.1 |
| `ADR-BP03R3-002-R1` | F06.2 |
| `ADR-BP03R3-003-R1` | F06.3 |
| `ADR-BP03R3-004-R1` | F06.4 |
| `ADR-BP04-001-R1` | F07.1 |
| `ADR-BP04-002-R1` | F07.2 |
| `ADR-BP04-003-R1` | F07.3 |
| `ADR-BP04-004-R1` | F07.4 |
| `ADR-BP04-005-R1` | F07.5 |
| `ADR-BP04-006-R1` | F07.6 |
| `ADR-BP04-007-R1` | F07.7 |
| `ADR-BP04-008-R1` | F07.8 |
| `ADR-BP04-009-R1` | F07.9 |
| `ADR-BP02R3-001-R1` | F08.1 / F08.2 / F08.3 |
| `ADR-BP02R3-002-R1` | F08.4 / F08.5 |
| `ADR-BP02R3-003-R1` | F08.6 / F08.7 |
| `ADR-BP02R3-004-R1` | F08.7 |
| `ADR-BP05-001-R1` | F09.1 / F09.2 |
| `ADR-BP05-002-R1` | F10 |
| `ADR-BP05-003-R1` | F11.1 / F11.2 |
| `ADR-BP05-004-R1` | F09.3 / F11.3 |

## Implementation coverage status

The source closure has 15 canonical members, 151 member/subsection entries outside
DECISIONS, and 54 effective ADR payloads. These are traceability counts, not numbers
of passed tests. No group is machine-implemented by CT00. CT01 covers only the
identity/reference encoding subset of F00.1 and its integrity/non-authority edges;
all other groups remain required later work, with exact sources above. The
[delivery plan](CONTRACT_DELIVERY.md) records this limitation and dispatch order.

[m00]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/00_ARCHITECTURE_BASELINE.md
[m01]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
[m02]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
[m03]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
[m04]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
[m05]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
[m06]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
[m07]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
[m08]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
[m09]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
[m10]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/10_KERNEL_WITNESS_AND_EVALUATION.md
[m11]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/11_ARCHITECTURE_ACCEPTANCE.md
[m12]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/12_EXTENSION_AND_KERNEL_FREEZE.md
[package]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md
[decisions]: ../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/DECISIONS.md
