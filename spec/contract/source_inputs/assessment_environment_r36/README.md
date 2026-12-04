# r36 restricted-test environment comparison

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

The comparison checks selected and observed records separately, current windows,
admission status, environment currentness, authorization and each observation's
authority and subject. It returns an unresolved fixture result and never grants
a test, a business operation or a Gate.

Fixture time values are nonnegative integers below 2**63.

Admission issuance and its source checks, full EnvironmentRevision declarations,
source authentication and lawful current reads, execution isolation, actual BP03
authorization, qualification, deployment, and formal Gate results require their
own evidence.

From spec/contract/source_inputs, run `python3 -B -m unittest assessment_environment_r36.test_restricted_test`.

[CT500](../../../../plans/CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md) ·
[CT501](../../../../plans/CT501_R36_RESTRICTED_TEST_ENVIRONMENT_SOURCE.md)
