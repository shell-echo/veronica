# CT47 finite encoding boundary

## Authority and input closure

The single logical writer is BP05 Witness Execution. It owns only this bounded
execution journal and conditional result. Existing source owners retain fact and
policy authority. Config binds actor, principal scope and actual CT02 lineage,
policy, clock/epoch, and exact Blueprint/ADR/unissued CT47 content tuple. Pinned CT46
validates its own exact inputs. The exact normative catalog projection is checked
against accepted member bytes, not supplied by a caller.

A proof contains a CT46 applicability config, complete append-only history and last
`consume` receipt. Replay checks the real nested Scenario consumption, all fifteen
mandatory obligations, exact subject/scenario/environment, zero extension rows and
same clock observation. Only a current, authorized plan publication adopts the initial
upstream owner, history and verified bindings. A denied first publication remains in
the audit journal without reserving that owner or its source identities. After adoption,
proofs cannot change owner/context, rewind or fork known history; replay-verified facts
advance the source high water even when another predicate denies the current action.
Raw rejected request references cannot reserve unknown source identities.

## Protected premises

Command-bound, sole-owner, monotonic protected source records use roles:

| Role | Premise owned outside this journal |
|---|---|
| authorization | Current independent BP03 operation authorization for the exact actor, purpose, frozen plan and requested action. |
| admission | Current admitted BP02 MinimumTestAdmissionDecision for the exact implementation source/build/configuration, scenario/fixture, test-only purpose and environment. No unresolved prior effects; never business admission. |
| limits | Enforceable exact resource/isolation, data, Credential/network/file/process limits from the selected scenario, admitted subject and execution policy. |
| current | Current exact environment, implementation inputs, scenario and source cut; no incompatible drift. |
| evidence | Authentic, complete, unambiguous source-owner observations, authorized interfaces and the current run's required replacement-case observations; no recording or telemetry promoted to authoritative state. |
| independence | Actual work and state/lifetime ownership by both real thin implementations, materially different engines and independent failure behavior, unchanged normalized consumer/Contract, required common conditions. Different names/source Digests alone do not satisfy this role. |
| cleanup | Current actual cleanup/reconciliation at the admitted owner boundary: prior runs before start, the current run at finish, and all runs at evaluation/consumption; no unresolved effects. |

These are explicitly synthetic protected premises of the finite model, not signatures
or implementations of those authorities. Missing/expired/stale predicates are unknown.
A positive report cannot create these predicates. F10's full Evidence Trust and typed
environment composition are outside CT47. Future real adapters must supply exact
source decision closures rather than copying fixture booleans or role names.

Each protected row binds the canonical config/request (including proof cut), prior
role head, source identity/revision, outcome and bounded clock validity. A repeated
source revision cannot change its command or outcome. All actions require their
own new command-bound predicates; start cannot consume admission as authorization.
Publication requires authorization/current/limits. Start additionally requires admission
and prior cleanup, without predicting execution evidence or pair independence. Finish
requires authorization/admission/limits/current/evidence/cleanup; it does not require the
other implementation to have run. Evaluation and consumption require all seven roles.

## Frozen plans and implementation counting

One immutable plan is published per journal with exact CT46 scenario/mapping,
subject/environment/fixture, CT47 Contract, normalized consumer, evaluator/order/
fault schedule, two descriptors and full implementation-major repetition schedule.
Descriptors bind source, build/dependencies, authoritative state engine, state model,
transport/lifetime, adapter mapping, actual-work and independent-failure evidence.
Reference/probe/mock/replay/wrapper roles do not count. The same authoritative engine
identity never counts twice, even at different revisions. Shared ordinary dependencies
are allowed. Different engines still need the protected substantive independence proof.
Conditional counting also requires all scheduled executions and any retries to have
immutable reports, conclusive complete evidence and verified complete cleanup. Missing
runs, unresolved reports or pending retries yield independence unresolved and count zero.
A conclusive failed run can demonstrate actual work and contribute to the pair proof,
but its failure remains in the aggregate; it never becomes Witness success.

This profile chooses one common exact environment for both implementations; member11
allows distinct admitted environments only with explicit common-condition comparison,
which is not encoded here. Nonempty target sets require a successor accepted input and
separate Profile-specific composition; the current accepted declaration is explicitly zero.

The measurement profile, integer thresholds, uncertainty bound and all scenario seeds,
repetitions, ordering and fault schedule are immutable before any start. Deterministic
and nondeterministic policy are explicit; integer fixed-point values avoid floating
ambiguity. The profile reference owns their units/scale and evaluator interpretation;
CT47 does not invent quality metrics or perform F09.3 product Evaluation.

## Start, report and result

`publish` freezes the plan only under current CT46 and required positive predicates.
`start` reserves the next exact planned execution under independent current admission,
authorization, limits, current inputs and prior cleanup. It launches no work. A later start is blocked
until every earlier start has a completed report and verified complete cleanup.
A retry has a distinct identity plus exact previous execution and reason, retains the
same scheduled implementation/seed, and cannot replace the original planned result.

`finish` appends one immutable report for an existing start. It binds the whole exact
plan/scenario/subject/implementation/environment/fixture/evaluator/seed/fault tuple.
Each reported branch binds its owning obligation, exact observation interfaces/source
kinds and protected observed facts. Missing branches or observations yield unresolved.
A negative/fault case requires the expected outcome or an allowed unresolved outcome
and observed absence of unauthorized effect. Wrong outcomes or effects fail. Invalid,
ambiguous or no longer current evidence cannot pass. All six replacement cases retain
the current run's observations and individual verdicts; completed cross-implementation
comparison belongs to the aggregate independence premise. A finish remains recordable
after authorization/admission/currentness is lost, with an unresolved result; it cannot
authorize further work. Cleanup incomplete/unknown prevents passing and further starts.

`evaluate` preserves every planned and retry verdict, complete report closure and
nondeterministic distributions with every seed/value/uncertainty. Any unresolved member
makes the result unresolved; otherwise any failure makes it failed. Deterministic
repetitions cannot conflict in authoritative outcomes for the same implementation and
branch. The integer measurement policy applies to every sample; no average, percentile,
majority or favorable later retry masks a failed sample/branch. This deliberately bounded
all-sample profile does not claim to implement arbitrary statistical policy.

`consume` recomputes current applicability and protected premises, as well as the complete
current result. If it differs from the referenced evaluated result, consumption remains
unresolved until a new evaluation is recorded. Historical results/reports remain intact.
No result grants installation, activation, business use, formal admission, Witness success,
Kernel portability, protocol support, Gate, freeze, deployment or production readiness.

## Atomicity and limits

Serial staged copies model atomic command/decision/publication-intent append. Exact
idempotent replay returns the original receipt; changed payload, stale expected head,
clock rollback, unknown writer, reference rebind and state tampering reject atomically.
Before-commit and lost-response hooks exercise recovery; they do not prove a database,
real process crash, physical publication or distributed concurrent safety.

Bounds: 96 commands, 1024 records, 16 MiB per proof envelope, 128 MiB journal, CT46's own
16-frame history and 64 KiB canonical JSON frame limits. Upstream nested frames are
validated separately. A too-large finite input rejects rather than truncates. Public
views are detached. Strict schemas reject extra fields, implicit identities, non-NFC
identifiers, float values and malformed Digest/revision encodings. No network retrieval
or framework-private object can extend the schema.

Up to four exact upstream proof byte sequences may reuse an actual successful CT46
replay. The cache stores immutable serialized observations, not a currentness verdict;
fixed upstream pins, receiver context, history prefix and clock/current predicates are
checked on every use. Changed proof bytes cannot hit an old entry. CT47's complete
owned journal still replays for integrity. This optimization does not cache permission.
The fixed CT46 schema validator is constructed once per isolated process and reused;
its schema files are still pinned on every consumption. An unresolved current premise
always sets `result_current` false, even when two unresolved result bodies coincide.
