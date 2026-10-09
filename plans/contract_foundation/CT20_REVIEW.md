# CT20 review and validation

`in_progress / budget-candidate-review`. Current and no-Git each passed 32 tests
and 28 scenarios. The test writer ran current validation; the main agent ran the
no-Git export with the admitted external tool root. All 233 spec files and four
tracked tool inputs matched byte-for-byte before and after; no environment was
copied, and the owned export has been removed. Independent security/reliability
and semantic review conclusions are not yet formed.

Main self-check identified and repaired a release-proof gap before independent
review: decreasing an original reservation through correction/reversal restores
availability, so it must consume governed non-consumption proof just like release.
A generic adjustment assertion, dispatch or unknown evidence is insufficient.
Regression tests cover the rejected inputs and exact proof, replay and recovery.
The reused CT15 executable boundary passed 61 tests and 14 fixture scenarios.

The review scope is [the CT20 plan](../CT20_BUDGET_AUTHORIZATION_AND_LEDGER.md).
Exact execution/candidate commits are transient task context, not authority inputs.
Reviewers must be independent of implementation and inspect the same committed
candidate after all writers stop. Protected finite fixtures do not prove live
authentication, physical transactions, distributed concurrency or full Contract.
