# Kernel Witness and Evaluation

## Authority and scope

BP05 Witness Scenario Authority owns immutable `WitnessScenarioRevision` and
its required coverage design. It does not own the source facts it tests. This
member defines architecture obligations and later evidence consumption, not an
executable Contract suite or a successful run. Members 00-09 remain the sole
sources of their respective domain meanings. BP02 completion in member 09 is
a required local semantic input; an unaccepted proposal cannot supply that input.

A WitnessScenarioRevision binds exact Blueprint/ADR and Contract inputs, purpose,
subject class, immutable fixture/source revisions, deterministic setup and
ordering rules, required subject identities and lineage, applicable obligations,
authorized observation interfaces, positive/negative/fault branches, expected
outcomes, allowed unresolved outcomes, evaluator definition, resource/isolation
limits, cleanup/rollback requirements and stopping rules. Scenario identity,
fixture identity and execution identity are distinct. A scenario is not a new
control authority or an implementation process. Each execution has a distinct
identity and binds the exact selected scenario, subject, implementation,
environment and inputs; repetitions cannot share an execution identity.

### Exact immutable Scenario source and present-use boundaries

BP05 Witness Scenario Authority is the sole issuer of each immutable
WitnessScenarioRevision and its coverage design. Select a Scenario by its full
version identity and content Digest. There is no Scenario-owned mutable current,
replacement, revocation or availability-disposition fact in this profile. Two
exact revisions may remain independently usable at the same time. A greater
revision token, a newer file or publication, a family name, a mutable alias or
a later successful run does not supersede another exact revision. A consumer
must not invent a Scenario latest-head slot or borrow another type's current
store. This choice does not remove any original input's defined current rules.

One owning Scenario authority and exact logical Scenario identity form the
issuance authority key; the revision token and content Digest do not select a
different competing writer. Each full version identity has one permanent claim
to its original immutable content Digest. Registering a new version under that
key does not make it a replacement or invalidate another version. Registration
atomically commits the immutable Scenario fact, version-identity claim, request
idempotency disposition and durable publication obligations. Applicable audit
obligations retain member01's original Audit Append owner and local-versus-
expected-audit rule; the Scenario issuer never writes another owner's audit fact.
The idempotency namespace binds this authority key, issuance action and request
identity independently of the request payload. Exact retries recover only their
historical registration outcome; changed payload or a conflicting version claim
rejects. Recovery preserves all identity claims, request dispositions and pending
publication obligations. An empty store, a new process or a different content
Digest cannot establish a fresh authority or recycle a registered version.

The Scenario authority may constrain its own immutable design with an explicit
validity window. Where the selected Contract profile requires such a window,
its scope and governed time input are bound before execution. New semantic use
of that Scenario, including a new applicable assessment, execution, repetition
or downstream proof consumption relying on it, must satisfy that declared window
as well as every original input's current validity and all applicable policy
rules. Unknown time or a missing required validity input is unresolved; an
expired design cannot produce a new positive consumption. Required Kernel
obligations do not become not-applicable because a chosen design expired.
The Scenario authority cannot extend an issued window in place or override an
evaluator, policy, grant, Environment, data, resource or evidence owner's limits.

Publishing another revision does not restore any revoked permission or invalid
source. Issuer/namespace authenticity, lawful source acquisition and disclosure,
complete native content and required member closure, applicability and every
original current input remain separate verification obligations. Independently
selected trusted inputs and the approved verification mechanism must support
them; a Scenario header, returned response, content Digest, self-signature,
Blueprint AcceptanceRecord or repository review cannot establish that trust.
No Scenario-specific trust root, key method or source wire protocol is issued
by this decision. Contract must encode the applicable source and verification
relations before their use; actual protected services remain Application work.

Reading or processing Scenario bytes, references or source metadata is an
ordinary governed data operation. The exact actor/lineage, source/cut, action,
purpose, representation, destination and environment must satisfy the original
classification/privacy/lifecycle/export/content-safety predicates, the exact
current DataHandlingDecision and BP03 final OperationAuthorizationDecision,
plus the original owner's disclosure constraints. Revalidate at the actual
boundary. A reference or integrity metadata may itself be sensitive. These rules
create no service-actor privilege or public metadata exception. OAD source-read
A/B remains limited to its exact OAD/control objects; legally reading an OAD
does not disclose the Scenario it may authorize reading, and that OAD's own
Handling is not the Scenario's Handling. Missing, denied, conflicting, stale or
unverifiable required input stops the affected read or use. A cyclic unadmitted
source lookup cannot supply its own initial trust or permission.

A lawful historical read or comparison is distinct from new semantic use and
remains subject to its own current data, disclosure and authorization rules.
Past executions keep their exact Scenario/input/time identities and original
outcomes; expiry or later policy/input restriction does not rewrite history.
Existing operations, late observation, stopping, cleanup and recovery continue
to obey their original domain controls and bound Scenario stopping rules, with
no automatic cancellation, restoration or new permission from publication or
expiry alone. Historical bytes, a cached proof or a replayed receipt refresh
neither authority nor eligibility. In-flight work and future consumption must
not be conflated. No content read, registration or applicability result grants
MinimumTestAdmission, operation authorization, resource use, a Witness verdict,
Gate success, Kernel freeze, deployment or production approval.

### Required Scenario source/use allocation cases

| Case | Input / event | Required result |
|---|---|---|
| S1 | An authorized Scenario issuer registers one exact version and immutable complete content | One fact/claim/idempotency/publication outcome under its logical Scenario key; no current-head or execution grant. |
| S2 | Two distinct exact versions under one logical Scenario identity satisfy all independently bound use conditions | Both may remain usable; registering either does not make the other noncurrent. |
| S3 | A caller selects a larger revision token, newer path or family/latest alias instead of the expected exact Ref | Reject substitution; no lexical/numeric version order or implicit replacement. |
| S4 | The same full version identity is proposed with different content Digests | Reject the conflicting permanent version claim. |
| S5 | A caller adds the content Digest/revision to routing to bypass the logical Scenario issuance key | Reject the authority-key substitution; no second writer or recycled identity. |
| S6 | Exact registration retry or response loss; same idempotency with changed payload | Recover only the first historical outcome; changed payload rejects and neither case refreshes permission. |
| S7 | Restart, empty/new store or pending publication after a committed version claim | Preserve/recover original claims and obligations; no fresh authority, duplicate registration or erased history. |
| S8 | Exact original revision/content, lawful current read, valid declared window and complete current independent inputs | It may be selected for its bounded semantic use; no Witness/Gate or runtime permission follows. |
| S9 | The selected profile requires a design window and it has expired | Block new positive use; required Kernel obligations remain required rather than waived. |
| S10 | Required time/window/current input cannot be established | Unresolved; no inferred currentness from recency, cache or a clock claim. |
| S11 | Handling, final OAD, original source trust/disclosure or another required policy/input denies or becomes invalid | Stop affected disclosure/use independently despite matching Scenario bytes. |
| S12 | An expired or older exact revision is requested for historical comparison | Only its own lawful current historical-read conditions may allow that data operation; no new semantic use or restored permission. |
| S13 | A Scenario reference, metadata or service actor is offered as a public/internal-read exemption | Reject the exemption; exact ordinary handling/authorization and original disclosure remain required. |
| S14 | OAD A/B successfully returns the OAD authorizing a Scenario read | Only the bounded OAD representation was disclosed; Scenario read still needs its own complete ordinary chain. |
| S15 | A local typed Ref, header, self-signature, Blueprint acceptance tuple or repository review is offered as source authenticity/current permission | No authenticity or permission is established; require independent applicable verification inputs. |
| S16 | Expiry, revocation of another input or late observations occur during or after an execution | Preserve historical outcomes; apply original current domain/stopping/cleanup rules without automatic restore, cancellation or rewritten success. |
| S17 | A new Scenario revision or extended design window is offered to revive an independently revoked policy, grant or source | Reject restoration; the original owner/current constraints still decide. |
| S18 | Consumers claim a Scenario own-current/revocation fact is required or available under this profile | Do not invent one; if that control is actually required, stop and adopt a different accepted Blueprint decision. |
| S19 | Public target declaration is explicitly empty or a chosen Scenario is unavailable/expired | No extension target is fabricated and no Kernel/Witness obligation is waived. |
| S20 | Design registration/read is made to wait for the future execution/result/cleanup success it is meant to govern | Reject the phase cycle; planned identities/design expectations are not preexisting execution facts. |

## Obligation applicability and coverage

BP05 Witness Applicability Authority evaluates a total mapping from an exact
subject, scenario and accepted BP02 target declaration to an explicit sequence
of obligation identities and their owner references. The only classifications
are `required`, `not-applicable`, `unresolved`. Not-applicable requires a positive
accepted rule whose subject predicate is satisfied and a reason bound to that
rule; absence of mapping is unresolved. Required Kernel obligations are never
made not-applicable by an empty public target set or unavailable implementation.
Conflicting classifications, unknown subjects and stale upstream inputs stop the
covered result. Contract encodes these predicates and cannot invent or broaden
them. Applicability is neither runtime authorization nor a passing result.

The following named rows are coverage obligations, not a permanent scenario/type
enumeration. A scenario can cover several rows; each required row retains its
own observations and verdict. A single successful end-to-end demonstration does
not discharge other branches or prove admission of every concept it mentions.

| Coverage obligation | Authoritative source and unique owners | Required positive chain | Mandatory adversarial branches and result |
|---|---|---|---|
| Core admission and identity | 00/01 lineage, 02 Execution, 04 Authorization | Exact issuer intent/grant projection, current admitted decision, one planned WorkOrder and root AgentRun, bounded grant and invocation; normalized outcome and Artifact or explicit no-Artifact; current state distinct from audit/recording/telemetry | Cross-BusinessApplication/ClientApplication/Tenant/Principal substitution, forged service actor, duplicate/different payload, expected-absence race, private workflow ID as state; reject without a second WorkOrder or widened grant. |
| Capability governance and replacement | 03/09 Capability/Provider/Selection authorities, 04 predicates, 08 attempt owner | Exact classified Port/Profile and scope, directed discovery/resolution/dispatch checkpoints, current Provider chain, operation authorization, independent implementation exchange through one normalized consumer | Installation/visibility as authorization, stale binding/config, private object leakage, silent endpoint-only replacement, fallback after unknown dispatch, missing semantic completion; block rather than infer success. |
| Multi-agent | 02 Execution/Context, 04 grant/control, 05 budget | Governed Spawn, direct-child Handoff, contracted child authorization/accounting refs, child result propagation, bounded cancellation and Workspace contributions | Self/ancestor/sibling/cross-tree/cross-WorkOrder Handoff, collaboration edge as authority, widened child grant, duplicate spawn, cancelled parent resurrected by late output; reject or retain unresolved at exact owner. |
| Context and Workspace | 02 Context/Workspace, 03 Artifact, 06/07 data/content | Immutable source cuts, trust/provenance and instruction precedence, explicit context allocation/loss, authorized fork/merge and Artifact promotion request | Stale/revoked source, opaque private summary as authority, hidden lossy truncation, model-target drift, conflicting Workspace head, unsafe content made instructions; no unauthorized consumption or second writer. |
| Durable recovery | 02 checkpoint/Execution, 08 publication/Lease/migration/reconciliation | Atomic source+Outbox, duplicate-safe Inbox, wait/pause/cancel/crash, one checkpoint continuation under fresh fencing, exact succeeded migration where needed, eventual receipt or explicit unresolved state | Crash before/after commit and receipt, timer skew/jump/suspension, stale generation, renew/expire CAS race, possibly-dispatched blind retry, crash during reconciliation, second crash after resume; at most one authoritative successor/effect or unresolved. |
| Delivery and client state | 02 client-state owner, 03 Artifact eligibility, 08 delivery/event owner | Governed snapshot+event gap recovery; exact immutable chunks/ranges, authorization, destination and final receipt; partial versus semantic final outcome separate | Disconnect, reorder/duplicate/overlap/missing chunk, stale resume cursor, late cancel/output, backpressure, wrong Digest/recipient, receipt conflict and cleanup failure; no duplicate semantic completion or invented receipt. |
| Isolation and content security | 04 Authorization/Credential, 06 Data, 07 content, 02 Workspace, 08 Resource | Two distinct BusinessApplications with distinct ClientApplication/Tenant/Principal lineages; shared/private capability and content; current scoped Credential use; explicit isolation and cleanup | Cross-lineage reads/writes, last-use Credential race, revoked or rotated secret, nested prompt/tool/Skill injection, forbidden multimedia interpretation, stale scan, export/no-export bypass, destroy uncertainty; deny new effects and preserve unresolved cleanup. |
| Settlement and usage | 05 Accounting, 08 application/reconciliation | Exact semantic producer/source, recognition and applied Entry, reservation/correction/reversal/late-original, closure/reopen/finalization with current inputs; business evidence is one-way | Conflicting quantities, duplicate Entry, wrong dimension/unit, over-reversal, budget race, unapplied decision, late usage after closure, pending dispatch treated as zero, telemetry-created usage; block false closure and never rewrite original facts. |
| Data lifecycle | 06 data/privacy/retention/deletion, 07 content, 08 physical convergence | Complete classification sequences, purpose-specific handling, consent/share/revoke, copy coverage and exact deletion completion/restore tombstone | Duplicate/reordered classification evidence, same-Tenant implicit access, shared-key erasure, backup resurrecting content, incomplete redaction, missing copy, stale hold; deny/unresolved rather than fabricated deletion/anonymity. |
| Operability and observation | 08 Observability/Operability, 06 Export, 05 Accounting | Model and non-model invocation, transformation, Sandbox, wait/resume/callback and delivery correlations; sampling/no-export/redaction before export; backup/restore/rotation and one-way usage projection | Backend outage/backpressure, dropped/duplicated telemetry, mandatory model-only fields, policy drift, uncertain upgrade/restore or rotation, observation as current state; maintain source authority and fail the affected operability obligation if evidence is unavailable. |
| Exact public-target qualification | 03/09 BP02 exact target and obligations, BP05 Witness | For each selected exact target Profile, two independent real thin implementations, applicable conformance and unchanged-consumer replacement evidence | Reference/mock/replay counted as one of two real implementations, missing target mapping, importing another Profile's modality/security/usage obligations, target added downstream; reject qualification. |

Tenant-shared MCP, Principal-private MCP, Tenant-shared Skill and Principal-private
Skill are four required scope-governance cases. They can use admitted synthetic
normalized integrations when no exact wire-protocol target is selected. Such
cases do not prove MCP/Agent Skills protocol support. Real protocol compatibility
requires BP02's exact role/specification/SDK/implementation mapping and its own
applicable conformance. Cross-lineage denial and all Kernel obligations remain.

## Independence and replacement proof

A `DeterministicReferenceImplementation` is a reproducible semantic oracle; a
`StructuralIndependenceProbe` detects dependencies on framework-private objects.
Neither counts as an IndependentRealThinImplementation. A mock, prerecorded
replay, renamed wrapper, changed endpoint/model name or two adapters over one
stateful engine is not a second real implementation.

For Kernel portability, evidence must compare two materially different real
execution/provider implementations behind one fixed normalized consumer/Contract
boundary. Each must execute the required work and own its actual state/lifetime;
shared standard libraries or infrastructure do not disqualify independence by
themselves, but identical authoritative runtime/state engines do. Bind source,
build/dependency identity, state model, transport/lifetime model and adapter
mapping, and explain independent failure behavior. Replace the implementation
without changing the consumer or its accepted semantics. Positive parity,
duplicate/idempotency, cancellation, failure, partial/unknown and recovery cases
are required. A code diff or source-provenance assertion alone is insufficient.

For each nonempty exact public target, apply the same two-real-implementation
counting rule to that Profile's own semantics, plus its mandatory replacement
witness. Do not count generic Kernel providers as target implementations unless
they independently meet every applicable target obligation. The explicit empty
BP02 target declaration has zero extension rows only. T5's earlier synthetic
experiment supports feasibility; it is not future qualified Witness evidence.

## Execution and result integrity

Every required branch must have a bound execution record and an individual
`passed`, `failed` or `unresolved` verdict. Missing execution, ambiguous source,
invalid evidence, incomplete required cleanup, stale applicability or incompatible
inputs cannot become passed. No aggregate success percentage, test-count total,
majority vote or reference result overrides a failed/unresolved required branch.
An expected negative case passes only if the intended denial/unresolved outcome
and absence of unauthorized effect are both observed at the owning boundary.

Environment/implementation changes invalidate affected observations. Preserve
failed executions; an authorized new execution has a new identity and links its
reason without rewriting history. Evaluator ordering, repetitions, seeds and
fault schedules are fixed before execution. Deterministic cases must repeat
without conflicting authoritative outcomes; nondeterministic measurements record
seeds, repeated-run distribution and uncertainty under the frozen profile rather
than cherry-picking a best run. Concrete counts/thresholds are versioned policy
values selected before testing; Contract encodes and checks them.

Witness work obeys MinimumTestAdmissionDecision, current BP03 authorization and
exact resource/data boundaries. No Witness success grants installation, activation,
business use, formal Module admission, production traffic or Kernel freeze.

## Post-freeze scenario and product Evaluation

BP05 Evaluation Authority owns immutable `EvaluationProfile` and
`EvaluationDecision`. The sole required consumption point of scenario/product
EvaluationGate for a deployment is **ProductionReadinessGate**, after Kernel
freeze and applicable formal Module admission. Optional earlier research cannot
substitute for this exact bound evaluation and cannot block or satisfy Kernel
freeze. Module admission evaluates module compatibility/security; it does not
consume scenario quality as a substitute for those obligations.

An EvaluationProfile binds exact frozen Kernel/Contract/Application, scenario
and target workload, formal Module and Provider activation set, environment,
data/Fixture revisions and handling permissions, evaluator definitions and
identities, model/offering/binding revisions, prompt/Skill/Context policy inputs,
metrics/units, source authority, thresholds frozen before execution, sampling,
repeat count, randomization/seed policy, uncertainty/variance and drift policy,
latency decomposition, budget/cost dimensions, human-intervention definitions,
cleanup, validity window and declared supported applicability domain. Unknown
applicability or missing classifier/authorization inputs prevents execution.

The metric groups remain separate: task/model quality; Artifact semantic
correctness; end-to-end/queue/provider/wait/recovery/delivery latency; authoritative
model/tool/platform technical cost; human intervention; operational recovery.
Quality scores cannot replace Kernel, Contract, security, reliability or
compatibility proof; technical usage remains sourced from member 05, never from
telemetry estimates. Model nondeterminism does not permit dropping failed runs.

EvaluationDecision is `satisfied`, `not-satisfied`, `unresolved`, and binds all
required metric results and valid evidence. Satisfied requires every required
threshold and applicability condition; missing source/invalid evidence/unknown
measurement is unresolved. Negative results block only the evaluated deployment's
readiness and cannot rewrite Kernel freeze or broaden the supported domain.
Changed model, prompt, data, evaluator, activation set, environment or threshold
requires a new profile/execution and assessment of prior applicability. It never
silently reuses a prior satisfied decision.

## Required negative architecture cases

Reject an empty-target waiver of Kernel/T7; a profile's unrelated modality inherited
by another profile; unbound or cherry-picked run; a reference counted as real;
unchanged endpoint behind the same runtime counted as replacement; valid bytes
with wrong subject/authority; a passing score replacing SecurityGate; a quality
Evaluation required before Kernel freeze; a test authority admitted as formal;
or a no-export source copied into evaluation output. Successful negative denial
is itself subject to exact evidence/cleanup and never invents domain success.
