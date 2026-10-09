# CT20 review and validation

`accepted / budget-authorization-ledger-slice-closed`. Final current/no-Git each
passed **36 tests / 32 scenarios**; CT15 regression passed **61 tests / 14 scenarios**.
Security/reliability and semantic independent re-reviews each concluded
**0 blocker / 0 major / 0 minor** and closed the initial consumption-boundary Major.
This slice has zero remaining items and no open findings.

Initial current and no-Git each passed 32 tests
and 28 scenarios. The test writer ran current validation; the main agent ran the
no-Git export with the admitted external tool root. All 233 spec files and four
tracked tool inputs matched byte-for-byte before and after; no environment was
copied, and the owned export has been removed. Independent security/reliability
and semantic initial reviews each concluded 0 blocker / 1 major / 0 minor.
Both independently reproduced the new-attempt consumption gap: after issuance of
an allowed decision, policy revocation still permitted first begin or a retry
after proven not-applied to create and apply an Entry. Semantic review additionally
reproduced unknown proof at first begin. Both ran 28 fixtures; semantic review also
ran 32 tests. All reviewer processes exited and writers remained stopped.
The repair checks every new attempt's original deadline, current protected inputs,
actual CT15 authorization and unchanged frozen effects. Failure records unresolved
consumer knowledge without a new attempt, application or semantic decision, retaining
the hold and old application. Pending/unknown converges the same started attempt.
Corrected current/no-Git each passed 36 tests and 32 scenarios. New assertions cover
first/retry revocation, proof/rule drift, deadline and upstream authorization, no new
effect, historical unresolved replay, detached high water and already-started
convergence. All 237 source/export files matched before/after; scratch was removed.
Security/reliability independently ran 32 fixtures on the corrected candidate.
Semantic independently ran 32 fixtures and 36 tests. Both confirmed that new-attempt
validation consumes frozen meaning without BP04 issuing a replacement semantic
decision; existing pending/unknown still converges exactly. Both confirmed the
exact candidate and clean working/staged/untracked state, and all review processes
exited. No-Git and CT15 evidence is from the main/test-writer validation, not an
independent reviewer rerun. The Major is closed and this finite slice is accepted.

Main self-check identified and repaired a release-proof gap before independent
review: decreasing an original reservation through correction/reversal restores
availability, so it must consume governed non-consumption proof just like release.
A generic adjustment assertion, dispatch or unknown evidence is insufficient.
Regression tests cover the rejected inputs and exact proof, replay and recovery.
The reused CT15 executable boundary passed 61 tests and 14 fixture scenarios.

The review scope is [the CT20 plan](../CT20_BUDGET_AUTHORIZATION_AND_LEDGER.md).
Exact execution/candidate commits are transient task context, not authority inputs.
Reviewers were independent of implementation and inspected the same committed
candidate after all writers stopped. Protected finite fixtures do not prove live
authentication, physical transactions, distributed concurrency or full Contract.
