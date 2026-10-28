# CT17 verification and independent review

Current state: accepted; implementation, current/no-Git validation and independent
review are complete. This slice has zero remaining items and no open findings.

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

Main owns implementation and integration. A test-only implementation agent owned
the Credential test file and fixture scenario index and stopped writing before
candidate review. Two independent reviewers inspected the same exact committed
candidate without writing files. Security/reliability and semantic reviews each
concluded **0 blocker / 0 major / 0 minor**. Each independently ran all 20 scenarios
and Git diff checks; neither claimed to have repeated the full suite or no-Git
validation. Both confirmed unchanged candidate/clean worktree and no remaining
test processes. Role configuration remains gpt-6-sol/xhigh;
actual runtime model metadata is unexposed, as previously disclosed.

Review specifically distinguished the synchronous synthetic `resolve(released)`
event from an asynchronous physical result. Current authorization must still hold
at the synthetic release point, so revocation/expiry rejects new release. BP04
reconciliation can record historical consumption for an existing unknown attempt
without granting another release. An initial concern about late physical reports
was withdrawn after checking the explicit finite-profile boundary; no code change
was required. Real asynchronous release and delayed observations remain unproven.

Evidence is limited to synthetic protected inputs and serial transitions. Full
Credential custody, authentication, distributed transactions, reliable physical
release and cleanup require later independent qualification. No push is authorized.
