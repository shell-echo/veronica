# CT17 verification and independent review

Current state: implementation and current/no-Git validation complete. Independent
candidate review and acceptance remain open.

The finite F03.4 oracle composes actual CT15/CT16 checks with Credential revisions,
protected refs, current grant decisions and immutable material-use chains. Issuance
and consumption guards stay separate. No real material, resolver, dispatch,
authority authentication or platform maturity is demonstrated.

Current and no-Git CT17 testing each passed 59 tests and 20 scenarios. CT15 passed 61 tests/14
scenarios and CT16 passed 53 tests/10 scenarios, including their new default-denial
regressions. Existing CT15 unresolved-reason semantics are preserved. Source/tool
checks passed through the isolated launchers. The test agent ran the current full
suite/scenarios; the main agent reviewed its final test bytes/assertions, reran
current scenarios and ran the full no-Git suite/scenarios on byte-identical source.
The no-Git export uses the same checked admitted tool root without copying an
environment. Actual paths, UTF-8/LF, source/schema/code pins, links, syntax and Git
checks passed. Blueprint, tools and CT14 remain unchanged. Owned scratch is removed.

The main agent reviewed the delegated assertions and required a concentrated
correction: dimension tests now use current self-consistent refs and assert the
boundary error, rather than failing early on a stale ref; malformed-schema tests
start with valid envelopes; nested consumption reaches the owned-use proof guard;
post-release publication failure preserves all three journals and pending capacity.
No core implementation defect was found by this test pass. Full positive paths
cover required Approval and Credential-only operations, including policy-only
Credential requirements. Recovery, revocation and unknown-convergence limits stay
distinct from actual secret-store behavior.

Main owns implementation and integration. A test-only implementation agent owns
the Credential test file and fixture scenario index while assigned. Security and
semantic reviewers do not write implementation/test files and receive the exact
candidate only after all writers stop. Role configuration remains gpt-6-sol/xhigh;
actual runtime model metadata is unexposed, as previously disclosed.

Evidence is limited to synthetic protected inputs and serial transitions. Full
Credential custody, authentication, distributed transactions, reliable physical
release and cleanup require later independent qualification. No push is authorized.
