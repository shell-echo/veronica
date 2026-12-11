# r36 ContractRevision content comparison

This finite C3 fixture compares one independently selected ContractRevision
with observed content. `accepted_blueprint` verifies the complete r36 package
and AcceptanceRecord against the existing outside selection. `compare` checks
the Contract branch, exact identity and versions, the ordered Blueprint and
ADR bindings, and each declared Schema, Fixture and Conformance member's
identity, length and SHA-256 Digest against supplied bytes.

The output is a comparison checkpoint for the fixture. Actual Contract member
discovery, filesystem isolation, final encoding, source authority, Conformance,
issuance and Gate evaluation require their own inputs and verification.

From `spec/contract/source_inputs` run the tests with default optimization.

```sh
python3 -B -m unittest contract_subject_r36.test_subject
```

[CT480](../../../../plans/CT480_R36_CONTRACT_SUBJECT_CONTENT.md)

## Internal member references

`compare_member_references` first runs the exact subject comparison. It then
reads references from the same selected bytes. The synthetic JSON profile uses
ASCII, sorted object keys, compact separators, and a 1024-byte per-record limit.
Each record includes its profile, role, and name. A fixture points to a schema.
A conformance declaration points to a fixture and the same schema used by that
fixture. Each target has an exact role, name, and digest. Every selected schema
and fixture is reachable from a conformance declaration within this profile.
The result is a fixture comparison checkpoint. Schema semantics, the actual
member resolver, complete Contract closure, and Conformance execution require
their own verification.

```sh
python3 -B -m unittest contract_subject_r36.test_subject contract_subject_r36.test_member_references
```

[CT481](../../../../plans/CT481_R36_CONTRACT_MEMBER_REFERENCES.md)

## Local fixture directory

`resolve_member_files` reads a selected absolute directory on POSIX with
descriptor-relative opens. The root contains exactly `schema`, `fixture`, and
`conformance`. Each role directory holds the selected `<name>.json` regular
files, each with one link and at most 1024 bytes. The resolver checks the
observed names and file metadata and passes the captured bytes to the same
internal reference comparison. The caller supplies the local fixture path and
the expected subject independently of the package. This check covers the
controlled fixture layout and detected file changes. Source authority and
a transactionally consistent filesystem snapshot require separate evidence.

```sh
python3 -B -m unittest contract_subject_r36.test_subject contract_subject_r36.test_member_references contract_subject_r36.test_file_resolution
```

[CT482](../../../../plans/CT482_R36_CONTRACT_FILE_RESOLUTION.md)

## ContractArtifactGate inputs

`compare_inputs` compares independently selected definition and applicability
records and their separate digests. The fixture includes the six required
semantic input areas, an empty predecessor list and the ContractRevision
branch. It verifies the accepted r36 Blueprint binding and the selected member
graph before using the exact definition, Contract checkpoint, rules and tick
named by the required applicability observation. These are fixture records.
Official encoding, authoritative issuance, exhaustive Conformance and Gate
execution require their own inputs and verification.

```sh
python3 -B -m unittest contract_subject_r36.test_gate_inputs
```

[CT493](../../../../plans/CT493_R36_CONTRACT_ARTIFACT_GATE_INPUTS.md)

## ContractArtifactGate fixture assessment

`assess` checks the selected gate inputs and binds the assessment identity to
the definition, subject, applicability, evaluator, fixture, policy and profile.
It checks that the evidence comes from the selected synthetic assessment and
uses the exact six obligation areas. Every item is separately verified and read
as canonical verdict bytes for its own predicate, evidence rule and producer.
The fixture distinguishes conclusive violations from incomplete proof and
preserves the individual reasons. The result covers this fixture only.

```sh
python3 -B -m unittest contract_subject_r36.test_artifact_assessment
```

[CT494](../../../../plans/CT494_R36_CONTRACT_ARTIFACT_ASSESSMENT.md)

## Artifact result candidate comparison

`compare_result` binds a selected synthetic result candidate to the same
definition, subject, applicability, authority observation, assessment, and
evidence. It verifies the candidate digest and validity window, reruns the
fixture assessment, and compares each verdict and reason. Its result applies
to the unissued fixture candidate.

```sh
python3 -B -m unittest contract_subject_r36.test_artifact_result
```

[CT495](../../../../plans/CT495_R36_ARTIFACT_RESULT_COMPARISON.md)

## Local result history

`ResultStore` binds one fixture database to an exact definition, subject and
designated issuer. The caller supplies an independently selected command and
its observation. `record` reruns CT495 for each new issue or replacement.
`revoke` checks the designated issuer's separately selected revocation
observation at the command tick and matches the exact current result and
checkpoint. It appends a revocation and preserves the prior result bytes.
An exact request replay returns its original historical receipt.

The journal uses a dedicated SQLite connection with explicit transactions.
Each append commits the event, count, and current pointer together. The local
history reserves its last event slot and sufficient event bytes for revocation.
`read_current` checks the chosen result and checkpoint against the active local
head and result validity window. `recover` reads a historical receipt by request
and checkpoint. Both are local fixture reads. Current issuer and evidence
verification for downstream consumption, actual authority and formal Gate
results require separate evidence.

```sh
python3 -B -m unittest contract_subject_r36.test_artifact_result_store
```

[CT496](../../../../plans/CT496_R36_ARTIFACT_RESULT_HISTORY.md)

## Dependency-lock predecessor comparison

`compare_current_predecessor` checks one selected fixture dependency lock,
its exact Contract reference, and a current result from the local journal.
The selected lock binding has a typed digest covering its revision, branch,
and Contract reference. The consumption observation must match both references.
It checks the retained assessment at its original evaluation tick and
revalidates evidence, access decisions, and the issuer observation at the
consumption tick. It reads the selected journal head again after verification
to detect observed replacement or revocation. The reads span separate local
stores. The comparison is limited to the ContractArtifactGate predecessor of
one fixture lock. Formal dependency lock and Gate validation remain separate.

```sh
python3 -B -m unittest contract_subject_r36.test_artifact_predecessor
```

[CT497](../../../../plans/CT497_R36_ARTIFACT_PREDECESSOR_USE.md)

## Gate definition catalog

`gate_definition.py` compares one selected definition against the 13 Gate types
in the accepted r36 catalog. It verifies the subject branch and predecessor
bindings, including all eight Kernel freeze inputs, conditional extension test
dependencies, and applicable formal Module admissions. It also checks the
selected obligation map and rule references. The explicit first-baseline
exclusion applies only to predecessor migration. The definition treats timeout
and unknown inputs as unresolved and binds the accepted Blueprint and verified
Contract fixture checkpoint.

The comparison checks definition inputs. Actual applicability, predecessor
subjects and results, live rule sources, and formal issuance each have separate
acceptance evidence. From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_definition`.
[CT511](../../../../plans/CT511_R36_GATE_DEFINITION_CATALOG.md)

## Gate policy selection before execution

`gate_policy.py` compares the version named in the selected Gate definition
with the independent policy authority's fixture threshold and repetition count.
It checks the same execution, subject and policy in the pre-execution selection
and the current observation. The selection must precede execution and remain
valid at its start. The original source signs both observations separately.
The definition-designated result authority verifies them using the existing
local Evidence Trust checks.

The comparison covers fixture policy bytes, observation timestamps, and proof
verification. Actual policy issuance, legal reads, execution, metrics, and Gate
determination have separate acceptance evidence. From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_policy`.
[CT512](../../../../plans/CT512_R36_GATE_POLICY_PREEXECUTION.md)

## Gate applicability and current rules

`gate_applicability.py` compares the selected BP05 applicability record for one
definition, subject, and purpose. Each subject branch pins its expected owner.
The four post-freeze Gates use fixture labels for the specific purposes defined
in r36. The comparison checks the exact rule revision against a separate
observation from the rule source. The designated result authority
verifies both fixture proofs and rechecks local trust before consuming a
`required` decision. A stale source, unresolved decision, or unproved Gate-level
exclusion stops consumption. All eight Kernel freeze predecessors still require
their Gate, including ExtensionFreezeGate for zero targets. The first-baseline
predicate for predecessor migration applies inside CompatibilityEvolutionGate.

Typed subject resolution, live sources, rule evaluation, and zero-target declaration contents
have separate acceptance evidence. From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_applicability`.
[CT513](../../../../plans/CT513_R36_GATE_APPLICABILITY.md)

## Gate result binding

`gate_result_binding.py` compares the immutable bindings of an unissued result
fixture. It uses the definition's result authority to reverify the applicability
decision and the current rule observation at result comparison. The policy
proofs cover their own execution, including the selected subject, purpose, and
scope shared with the applicability decision. The execution digest covers the
purpose field when present. The original policy fixture retains its encoding
when the purpose is absent. The comparator reads all four local trust positions
again before returning. Full result verdicts, evidence closure, actual issuance,
and cross-source currentness each require their own evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_result_binding`.
[CT514](../../../../plans/CT514_R36_GATE_RESULT_BINDING.md)

## Gate result predecessor and inline evidence

`gate_result_closure.py` compares one dependency-lock result fixture with its
selected result binding, the exact current ContractArtifactGate predecessor,
and its own inline manifest and bundle. The predecessor check reads the local
result store and reverifies the original assessment for the same lock, Contract,
reader, and lineage. The successor's inline evidence covers one member per
selected obligation and binds the exact execution, evaluator, and fixture.
The comparison reads the local predecessor and trust positions again before
returning. Other predecessor compositions, protected references, verdicts, and
formal issuance require separate evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_result_closure`.
[CT515](../../../../plans/CT515_R36_GATE_RESULT_CLOSURE.md)

## Gate result verdicts and validity

`gate_result_verdicts.py` extends the dependency-lock closure comparison with
an ordered fixture verdict for each selected obligation. Each authenticated
member encodes its obligation, predicate, evidence rule, producer, execution,
completion time, outcome, and reason. The result candidate must match those
exact bytes and the aggregate outcome. A conclusive violation takes precedence
over an explicitly unresolved obligation, while incomplete or invalid evidence
prevents candidate revalidation. The result window must be current and follow
the completion time. Actual predicate measurements, issued validity rules,
and formal result issuance have separate acceptance requirements.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_gate_result_verdicts`.
[CT516](../../../../plans/CT516_R36_GATE_RESULT_VERDICTS.md)

## Dependency-lock result history

`dependency_lock_result_store.py` reuses the local SQLite result history with
a separate fixture encoding for the full CT516 candidate. The journal binds
the exact definition, lock subject, and issuing authority. First issuance and
replacement revalidate all candidate proofs within the local write transaction.
The journal checks expected absence or current checkpoint, distinct result and
execution identity, exact command replay, and authorized fixture revocation.
The current read checks the local head and candidate validity. Historical
receipts remain recoverable. Actual downstream source revalidation and formal
issuance require further acceptance evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_dependency_lock_result_store`.
[CT517](../../../../plans/CT517_R36_DEPENDENCY_LOCK_RESULT_HISTORY.md)

## Dependency-lock predecessor consumption

`dependency_lock_predecessor.py` compares a selected baseline binding and its
exact current local dependency-lock result. The original verdict and source
references are checked at the issuance tick, with proofs and authorization
observations verified for the baseline result authority at consumption. Fresh
applicability and policy observations must agree with the original composition.
The result authority's signed use observation binds the baseline, lock, result,
checkpoint, consumer, and lineage. Both predecessor journals and the local
trust locations are reread after proof verification. Full baseline acceptance,
live source authority and cross-owner atomicity require separate evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_dependency_lock_predecessor`.
[CT518](../../../../plans/CT518_R36_DEPENDENCY_LOCK_RESULT_USE.md)

## Baseline predecessor composition

`baseline_predecessors.py` combines the CT518 dependency-lock consumption
with an independently selected direct ContractArtifactGate use. The direct
use has its own evidence-read purpose and issuer-proof observation, sealed
over the exact baseline, lock, Contract, result, reader, lineage and access
references. It must match the original Contract result bound to the lock.
Both local result streams and all proof trust positions are checked again
after the separate direct verification. Actual source authority, legal read,
cross-owner atomicity, component behavior and formal Gate evidence remain
separate acceptance requirements.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_baseline_predecessors`.
[CT519](../../../../plans/CT519_R36_BASELINE_PREDECESSORS.md)

## Baseline component assessment

`baseline_assessment.py` compares an independently selected typed baseline
with its immutable implementation, build, Contract, lock, operating profile,
and component references. Its bounded profile selects one predicate per
component for each of conformance, resource limits, error classification,
cleanup, and dependency consumption. Authenticated fixture measurements cover
the exact selected targets, and repeated build observations bind distinct
runs, the exact lock, consumed dependencies, and output. Each authenticated
member commits the selected predicate reference and a canonical Digest of
the full typed measurement supplied to comparison. Recomputing that Digest
keeps the combined maximum-size measurement within the member-byte limit. The candidate binds
both predecessor results and its own evidence closure, derives each verdict
from the measured values, and checks time and version identities. Limits of
this fixture are six components, 32 targets per non-build predicate, 64
dependencies per component, and 2–32 build repetitions. Actual component
measurements, lock closure sources, formal result issuance, and integration
require separate evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_baseline_assessment`.
[CT520](../../../../plans/CT520_R36_BASELINE_ASSESSMENT.md)

## Baseline result history and integration predecessor

`baseline_result_store.py` reuses the local result journal with a separate
baseline fixture format. The issuance observation uses a signed commitment
to the exact request, action, candidate, expected checkpoint and authorization.
The journal checks the selected issuer and candidate inputs inside the local
append transaction, preserves historical receipts and rejects conflicting
result versions. Its event size is bounded separately from the earlier
Contract and dependency-lock history formats.

`baseline_result_use.py` compares a typed selected integration revision and
its complete fixture component composition with the exact baseline. The
current integration reader revalidates the immutable baseline result at
its original issuance tick, separately checks fresh applicability, policy
and issuer observations, and revalidates the original measurement evidence
and both nested predecessors with current proof accesses. Local result and
trust positions are checked after verification. The other independent
integration predecessors and actual Witness and cross-owner composition
require further acceptance evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_baseline_result_store contract_subject_r36.test_baseline_result_use`.
[CT521](../../../../plans/CT521_R36_BASELINE_RESULT_USE.md)

## Integration predecessor and assessment composition

`integration_predecessors.py` independently compares the baseline, dependency
lock and Contract results. Each direct use binds the integration reference and
its separate proof purpose. The direct lock comparison reuses the original
lock assessment revalidation and checks its current policy and applicability.
The direct results must identify the same ancestors as the baseline result.
After verification the comparison rereads the local result heads and trust
positions and checks cross-composition reference versions.

`integration_assessment.py` compares a selected fixture candidate with 14
required Kernel coverage rows. For each row the profile selects three distinct
branches and verifies their separately authenticated source observations. The
cross-owner fixture covers the selected component links and independently
verifies each endpoint's observation of the same fact and source cut. The
candidate binds the three predecessor results, the evaluation and the evidence
closure and derives the verdicts from the observed measurements. Actual
Witness branches and executions, authoritative source observations, legal
reads, cross-owner atomicity, and formal Gate issuance require separate
acceptance evidence.

From `spec/contract/source_inputs`, run
`python3 -B -m unittest contract_subject_r36.test_integration_predecessors contract_subject_r36.test_integration_assessment`.
[CT522](../../../../plans/CT522_R36_INTEGRATION_ASSESSMENT.md)

## Kernel freeze predecessors

`compare_freeze_predecessors` checks a bounded Kernel projection with
an explicit zero-target declaration. It compares eight ordered result observations
and their separate observed heads from the definition-designated issuer. Earlier
results must cover the dependent execution and issuance window. The execution
digest binds the exact scope and the separately selected fixture environment
and dependency. Every evidence member matches those same inputs and its
verdict.
Projected obligations all require passing verdicts. The output is a comparison
checkpoint. Full subject resolution, live authority reads, actual Gate execution,
and the separate freeze decision and activation require their own verification.

```sh
python3 -B -m unittest contract_subject_r36.test_kernel_freeze_predecessors
```

[CT559](../../../../plans/CT559_R36_KERNEL_FREEZE_PREDECESSORS.md)

For a first Kernel baseline, `FirstBaseline` binds the selected compatibility
applicability rule in the immutable subject. The CompatibilityEvolutionGate
result binds the separately signed BP05 exclusion decision and the verdicts
for all remaining obligations. The observation covers only predecessor migration
from a decision made before execution. A separate signed observation verifies
currentness at the time of consumption and can be refreshed for the same decision.
Both records use the same fixture read context as the other predecessor evidence.
[CT560](../../../../plans/CT560_R36_FIRST_KERNEL_BASELINE.md)

`compare_freeze_decision_inputs` compares the independently selected decision
input with one Kernel, its ordered eight predecessor results, the
KernelFreezeGate result that consumed them, and the exact empty qualification.
All nine use a separate read purpose for the BP05 Kernel Freeze Authority.
The comparison returns a fixture checkpoint for the Gate inputs. Decision
authorization, issuance, durable publication, and activation have their own
acceptance requirements.
[CT561](../../../../plans/CT561_R36_KERNEL_FREEZE_DECISION_GATE_INPUTS.md)

`FreezeDecisionStore` uses a separate SQLite transaction for one selected
BP05 scope. The frozen decision includes the reason, actor, exact nine-result
binding, support window and expected predecessor. The same transaction stores
its current head and publication intent, including the exact empty activation
set. Historical recovery requires its own current proof. Actual publication,
revocation handling and downstream use require their own verification.
[CT562](../../../../plans/CT562_R36_KERNEL_FREEZE_DECISION_COMMIT.md)

`read_current` serializes its local check with revocation and revalidates the
exact selected decision, current policy and nine Gate results. `revoke` commits
its exact decision predecessor and local invalidation intent in one SQLite
transaction. The frozen receipt stays available through its independent
historical read. A later freeze after revocation needs the current revocation
reference and a new Kernel based on the prior decision's Kernel, while an
active freeze decision can still be directly succeeded with its exact current
reference and current authorization.
[CT563](../../../../plans/CT563_R36_KERNEL_FREEZE_REVOCATION.md) ·
[CT564](../../../../plans/CT564_R36_KERNEL_FREEZE_HISTORY_CONSISTENCY.md)

`kernel_freeze_publication.py` connects the committed BP05 outbox intent to an
independent BP04 `FreezePublicationStore` and an independent BP02
`FreezeActivationConsumerStore`. `FreezeDecisionStore.read_publication` serves
persisted freeze and revocation intents under protected proof without mutating
BP05 state. BP04 publishes with its own SQLite journal and keeps `bp02_applied`
false. BP02 consumes only from BP04 protected delivery reads, enforces empty
targets, exact expected head, idempotent replay, revocation invalidation, and
never creates operation authorization, Module admission, or production grants.

```sh
python3 -B -m unittest contract_subject_r36.test_kernel_freeze_publication
```

[CT569](../../../../plans/CT569_R36_KERNEL_FREEZE_PUBLICATION_AND_CONSUMPTION.md)
