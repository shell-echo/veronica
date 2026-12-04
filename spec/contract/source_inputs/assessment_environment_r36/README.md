# r36 restricted-test environment comparison

This finite fixture compares one restricted test execution with an independently
selected BP02 admission, BP05 EnvironmentRevision and BP03 authorization
observation. The execution, admission, package, profile, fixture, purpose and
scope must bind to the same exact EnvironmentRevision. The environment revision
includes its immutable identity, revision and Digest, so a replacement version
cannot pass through a host or display label.

The comparison checks selected and observed records separately, current windows,
admission status, environment currentness, authorization and each observation's
authority and subject. It returns an unresolved fixture result and never grants
a test, a business operation or a Gate.

Fixture time values are nonnegative integers below 2**63.

Actual admission issuance, EnvironmentRevision authentication/current reads,
execution isolation, BP03 authorization, qualification, deployment, and formal
Gate results require their own evidence.

From spec/contract/source_inputs, run `python3 -B -m unittest assessment_environment_r36.test_restricted_test`.

[CT500](../../../../plans/CT500_R36_RESTRICTED_TEST_ENVIRONMENT.md)
