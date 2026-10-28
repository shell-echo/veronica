# CT48 finite Evaluation encoding

## Inputs and authority

This unissued candidate locks accepted r27 and ADR-BP05-004-R1. The byte-checked
catalog projects normative sections; it cannot create new authority. Admitted
JSON Schema/JCS, CT07 immutable record and CT02 actor/scope/lineage primitives are
reused. No upstream Witness or Reliability result becomes deployment evidence.

Config fixes the BP05 Evaluation owner identity, actor, principal scope and actual
lineage, policy, clock/epoch and exact candidate input tuple. Profile `inputs` binds
this finite candidate; `bindings.contract` is the exact *assessed* frozen Contract
reference, whose actual accepted content is a protected predecessor premise. These
are distinct identities and neither is promoted to an issued Contract by this model.

Every profile binds exact deployment, Kernel/freeze, Contract/Application,
deployment qualification, complete formal Module/Provider activation and environment;
scenario/workload, dataset/fixture, classification cut, handling/export inputs;
evaluator definition/identity, model/offering/provider binding, prompt/Skill/Context
policy; sampling/randomization/uncertainty/drift, latency/budget/cost/intervention,
cleanup, supported domain, ordering and protected output policy. Display names or
equal scores do not make different bindings interchangeable.

## Protected source projections

The command-bound guard roles are protected premises, not live authentication:

| Role | Exact premise and original owner |
|---|---|
| authorization | BP03 permission for this actor, purpose, operation, profile and representation. |
| applicability | Evaluation Authority's supported-domain/workload applicability and any prior-profile applicability assessment. |
| classification | BP03's complete current classification cut for every source and representation. |
| handling | BP03's exact allowed handling, including current privacy/lifecycle/content/export restrictions for input, internal reports and output projection. Metadata and aggregation do not bypass no-export. |
| current | Assessment Environment Authority and source-owner cuts are current; exact deployment/environment/activation/model/data/policy bindings have not drifted. |
| predecessors | Actual current frozen Kernel, applicable formal Module admission/activation and passed deployment qualification all match the profile. |
| evidence | Complete, authentic, applicable owner evidence for the exact run/metric/unit, including current recognized/applied accounting cuts and all corrections. |
| cleanup | BP04 verified prior cleanup before start, this execution at finish, all covered work at assessment/consumption. |

Publish requires the first six roles. Start adds only prior cleanup; it never needs
future measurement evidence. Finish/evaluate/consume require all eight. Guard
issuer, command Digest, predecessor, source identity/revision and clock validity
are checked independently. Missing/expired/stale inputs are unknown; source revisions
cannot equivocate. These checks do not implement F10 Evidence Trust or owner gateways.

## Frozen profile and execution

`publish` creates the first profile or its exact successor. A successor records an
explicit assessment of the previous profile/decision (`not-applicable` or `unresolved`)
and a reason, and clears the current decision. No prior satisfied decision is carried
over. At least one profile input other than execution identities must change; changing
only run IDs cannot discard failures. All previous facts remain immutable. Publication
is blocked while earlier work lacks a report or verified cleanup. Denied publication
does not reserve unissued profile or source references or execution identities.

This finite policy contains one required metric per accepted named component, in a
fixed order: task/model quality, Artifact semantic correctness, end-to-end/queue/
provider/wait/recovery/delivery latency, model/tool/platform technical cost, human
intervention, operational recovery. Fourteen metric rows are separate; no quality
score substitutes for another group or any Kernel/security/reliability proof.
Definitions, source authorities, units, minimum/maximum thresholds and uncertainty
bounds are frozen. Numbers are nonnegative bounded integers in source-defined fixed
point units. Every sample must meet its bound. Arbitrary statistical aggregation or
additional metric layouts require a separate encoding; this is not a universal policy.

One to eight repetitions bind an explicit ordered seed sequence and distinct
execution references. `start` records the next planned intent only; it runs no work.
New reason-linked retries retain the same scheduled seed and cannot replace prior
failed/unresolved runs. IDs are never reused across profiles. Every earlier start
must have verified complete cleanup before another start or profile publication.

`finish` appends one immutable report for an existing intent, binding the same profile,
deployment/environment/activation and all other assessed inputs and seed. Reports
can retain failure/unknown observations after permission/currentness loss, but cannot
authorize more work. Each metric sample binds its exact unit, source owner/kind,
source fact and measurement evidence, value, uncertainty and validity. Technical cost
requires a member05 accounting authority and accounting fact; telemetry, Provider
invoices and commercial billing cannot create recognized usage. Actual current Entry/
correction closure is still supplied by the evidence premise, not recomputed here.

Missing metrics, unknown values/uncertainty, invalid evidence or incomplete cleanup
yield unresolved; a known threshold/uncertainty or execution failure is not-satisfied.
Failed executions remain even if a later retry passes. Every planned run and started
retry contributes to assessment, so an unfinished retry cannot disappear. There is
no report correction/deletion or evidence-withdrawal API in this finite profile.

## Decision and consumption

`evaluate` emits an immutable conditional `EvaluationDecision` with every required
metric outcome, all run outcomes and exact profile/deployment/environment/activation.
Each present run/metric result binds the exact immutable report reference and Digest,
which in turn binds its complete measurement evidence; a missing report is explicit null.
Any unresolved required item makes the whole decision unresolved; otherwise any
not-satisfied item makes it not-satisfied. Satisfied requires all required items.
The report history retains the complete repeated-run values and uncertainties; the
decision projection carries only references and outcomes, not raw values or source
content. These internal views still require protected handling; they are not an
export interface or proof that metadata is anonymous or exportable.

`consume` accepts only purpose `ProductionReadinessGate` and the exact deployment and
current decision. It recomputes current predicates and all required results; changed
inputs, expiry, added work or a stale decision cannot reuse satisfaction. A fresh
evaluation is needed. KernelFreezeGate and ModuleAdmissionGate are invalid consumers.
No actual Gate is issued and no real production readiness is asserted. Every grant
and higher maturity flag stays false even under a conditional satisfied outcome.

## Atomicity, currentness and limits

Global expected-head CAS and staged copies make each fixture command atomic with its
decision and untransported publication intent. Same-payload idempotent replay returns
the original historical receipt, not fresh currentness. Different payload, wrong actor/
scope/owner, time rollback, reference rebind or state tampering rejects without changes.
Public views are detached. Before/after-commit hooks model lost responses, not real
process/database durability. Full owned history replays before public operations.

Strict local schemas reject extra fields, raw dataset/prompt/model payloads, implicit
identities, Unicode ambiguity, floats and malformed revisions/Digests. Bounded frames
use the pinned canonical JSON limit; journals allow 96 commands and 1024 records.
Schema retrieval is offline. Physical measurement, storage, export, cleanup and
current authenticated predecessor/source resolution remain later composition work.
