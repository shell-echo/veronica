# r36 assessment environment comparisons

## Environment declaration

`declaration.py` compares an independently selected declaration with an
observed candidate. Its digest binds the revision identity, purpose, tenant,
principal, lineage, all nineteen claim groups and the declared source cuts.
The comparison derives the exact direct source set from claims and requires a
cut entry for each source. Known Contract, Application and Deployment source
references retain their original owners and version identities. Other
candidate sources preserve either their version or immutable append identity.
Missing required details remain explicit gaps. Each cut preserves its encoding
and reference independently so known evidence and gaps can coexist under one source.

The declaration comparison establishes shape, digest, and closure over the
sources cited in the declaration. Actual scope-specific applicability, required
and transitive sources, source authentication and currentness remain separate
requirements for each consumer.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_declaration`.
[CT503](../../../../plans/CT503_R36_ASSESSMENT_ENVIRONMENT_DECLARATION.md)

## Local environment lifecycle

`EnvironmentStore` uses a dedicated SQLite connection and an exact environment
identity, purpose, tenant, principal and lineage. Issue checks absence. Replace
and revoke check the exact predecessor reference, disposition and checkpoint.
A separately selected fixture authorization binds the actor, purpose and
command digest at the write tick. Each successful transaction stores the
immutable change, its current disposition and a pending publication record.
Retries with the same command payload recover their original history and its
original authorization reference. A read checks the exact local
current head and the declaration window. It requires separate evidence of
source freshness and lawful disclosure before runtime consumption.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_lifecycle`.
[CT505](../../../../plans/CT505_R36_ASSESSMENT_ENVIRONMENT_LIFECYCLE.md)

## Restricted-test comparison

The store-backed fixture entry points in `current_use.py` verify the selected
BP05 checkpoint with a read of the local environment store. The admission
observation digest binds its checkpoint, and the admission binds that observation.
Execution requires the same checkpoint and checks the recorded head issuance
time against the admission time in the same SQLite snapshot as the current
read. Substitution, expiration, revocation and read errors block the comparison.
The result describes the local snapshot and fixture inputs. Runtime disclosure
and effect commit require their own evidence.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_current_use`.
[CT506](../../../../plans/CT506_R36_RESTRICTED_TEST_ENVIRONMENT_CURRENT.md)

## Qualification environment comparison

`qualification.py` uses the two independently selected implementation runs
and the applicable fixture requirements for one Profile and Witness. Each
run uses the store-backed execution check with its own admission and
environment references under the fixture's `restricted-test` purpose.
The Witness observation binds that run, its own
checkpoint, and its selected coverage. The comparison checks the required
common declaration values and the list of differences between the two exact
declarations. It also checks the selected engine and state references and
reported case outcomes. The pair rejects conflicting observation and environment
revisions and conflicting current heads for one BP05 scope. The local snapshots
and observations cover a bounded fixture. Real independence, failure behavior and qualification require their
own evidence.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_qualification`.
[CT507](../../../../plans/CT507_R36_QUALIFICATION_ENVIRONMENT_PAIR.md)

## Deployment qualification and Evaluation

`deployment.py` compares a selected DeploymentRevision projection, qualification
result and its deployment evidence against one BP05 environment and the exact
formal activation set named in the declaration. Qualification can be checked
before any Evaluation records are available. The Evaluation comparison rechecks
its independently selected qualification and binds Profile, Subject and execution
to the same deployment, environment and activation set. The observation retains
the exact Profile, Subject and original execution reference. This fixture's Subject
names the single covered execution explicitly.

Both checks require their own selected observations over the declared direct
sources and verify the BP05 local checkpoint. Prior observations and a reused
observation identity cannot supply current inputs for another phase. A replaced
environment and restricted-test evidence block these deployment-specific checks.
The fixture covers record projections and local snapshots. Actual qualification,
formal activations, deployment, Evaluation and Gate issuance require their own evidence.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_deployment`.
[CT508](../../../../plans/CT508_R36_DEPLOYMENT_ENVIRONMENT_BINDING.md)

## Gate evidence purpose and environment

`gate_evidence_use.py` verifies inline evidence for the selected environment-bound
obligations of one DeploymentQualificationGate fixture. The definition identifies
each selected obligation, its required purpose, exact environment, evaluator and
fixture. The projection includes the required deployment capacity row and permits
deployment backup and restricted restoration test rows. Deployment evidence retains
the exact deployment and formal activation set. An explicit restricted-test obligation can use a distinct exact environment
with its own checkpoint. The independently selected original observation keeps its
producer, execution, source fact and purpose in its own committed bytes. One
execution revision retains one purpose and environment across its observations.

The comparison checks the selected manifest and bundle, verifies each artifact
under its fixture proof and designated reader, then checks the local heads and
the original observation ticks. Fixture verification, real source authority,
lawful reads and the actual Gate result have separate acceptance evidence.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_gate_evidence_use`.
[CT509](../../../../plans/CT509_R36_GATE_EVIDENCE_ENVIRONMENT_USE.md)

## Reassessment after an environment revision changes

`reassessment.py` rechecks the selected deployment qualification and Evaluation
inputs against the BP05 local head before comparing the readiness chain. The
chain binds the independent applicability decision for each Gate, the Evaluation
decision, and both Gate result projections to the exact deployment, environment,
formal activation set, and selected predecessor references. It verifies the
selected definitions and issuers, the fixture record validity windows, and the
order in which the results can consume those inputs.

The integration tests replace a test or deployment environment and verify the
affected existing consumers. Old retained records are historical, while newly
selected records for the new head can be revalidated. The unchanged scope still
supports its independently selected consumer. The code compares local snapshots
and owner projections. The original owners issue the actual decisions and results.

From spec/contract/source_inputs, run
`python3 -B -m unittest assessment_environment_r36.test_reassessment`.
[CT510](../../../../plans/CT510_R36_ENVIRONMENT_CHANGE_REASSESSMENT.md)

## Restricted-test fixture details

For a full declaration, the admission and execution entry points verify its
exact reference, purpose, tenant, principal, lineage, validity and Contract
package. Each phase independently matches all of the declaration's direct
sources and their exact cut sequences. Each source observation binds its own
owner, consumer, environment, phase, status and time window.
The admission digest binds the original BP05 observation and all selected
source observation references. Execution verifies that issuance history at its
original tick and consumes its separately selected current observations.
An observation identity and revision cannot name different payloads across phases.
The fixture validates observations over the declared sources. Authentication,
lawful reads, resolution of actual applicability, and runtime effects require
separate evidence.

The single-source fixture scope below remains available with its own declaration
encoding and observation types.

This finite fixture compares one restricted test execution with an independently
selected BP02 admission, BP05 EnvironmentRevision and BP03 authorization
observation. The execution, admission, package, profile, fixture, purpose and
scope must bind to the same exact EnvironmentRevision. The environment revision
includes its immutable identity, revision and Digest, so a replacement version
cannot pass through a host or display label.

The selected EnvironmentRevision binds a bounded declaration with one Contract
package and its original supporting cut. The execution comparison also requires
an independently selected source observation and a matching observation from the
fixture. The source observation's Digest binds its package, cut, environment,
execution and time window. A drifted cut, missing or revoked source, unknown status, or
historical observation leaves the comparison unresolved even when the
EnvironmentRevision and its Digest are unchanged.

The issuance comparison requires separately selected BP05 environment and
Contract source observations for the exact BP02 candidate. Each observation's
Digest binds its candidate, environment, status and time window. The package
source observation also binds the original cut. The admission's final Digest
commits to both exact observation references. Observations bind a candidate
subject Digest computed before the observation references are added.
Execution checks those historical
inputs at the candidate's issuance tick alongside its own current observations.
The two phases use independent inputs even when a fixture uses the same tick.

The comparison checks selected and observed records separately, current windows,
admission status, environment currentness, authorization and each observation's
authority and subject. It returns an unresolved fixture result and never grants
a test, a business operation or a Gate.

Fixture time values are nonnegative integers below 2**63.

Actual admission issuance and its other predicates, full EnvironmentRevision
declarations, source authentication and lawful current reads, execution
isolation, actual BP03 authorization, qualification, deployment, and formal
Gate results require their own evidence.

From spec/contract/source_inputs, run `python3 -B -m unittest assessment_environment_r36.test_restricted_test`.
For the full declaration in both phases, run
`python3 -B -m unittest assessment_environment_r36.test_declared_sources`.

[CT500](../../../../plans/CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md) ·
[CT501](../../../../plans/CT501_R36_RESTRICTED_TEST_ENVIRONMENT_SOURCE.md) ·
[CT502](../../../../plans/CT502_R36_RESTRICTED_TEST_ADMISSION_ENVIRONMENT.md) ·
[CT504](../../../../plans/CT504_R36_RESTRICTED_TEST_DECLARED_SOURCES.md)
