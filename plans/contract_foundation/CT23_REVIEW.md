# CT23 review and validation

`in_progress / independent-candidate-review`.
Scope: [CT23 plan](../CT23_CONSENT_AND_PRIVACY.md). Execution and candidate commits
remain transient task context, not content authority.

Unchanged CT22 regression passed 32 tests. CT23 current and no-Git each passed
27 tests and 18 mapped scenarios on the same repaired frozen source. The test writer ran
current validation; main ran the detached export against the real admitted tool
root. All 261 source/export files matched before/after; the owned export is removed
and all test processes exited. Main checked the twelve allowed paths, syntax/JSON,
document links and git diff --check. Independent security/reliability and semantic
reviews inspected the same committed candidate after all writers stopped.
Security/reliability found 0/0/0 and independently passed 17 fixtures. Semantic
independently passed 26 tests and 17 fixtures and identified one Minor: a negative
access outcome could claim exact-current inputs while skipping basis resolution.
No positive access bypass was identified. The repair checks current policy, basis
and classification before explicit negative outcomes and adds the targeted negative
access regression. Current/no-Git validation and the 261-file byte audit were repeated
on this repair; independent reviews of the repaired committed candidate remain.

A controlled boundary probe confirmed that a withdrawal seen only in a failed
consumer attempt is not committed as source knowledge; later replay of the complete
old protected database can reproduce the earlier fixture predicate. Both reviewers
independently classified this as the finite complete/current-input trust boundary,
not permission for a consumer failure path to write source-owner state. The plan,
encoding, README and STATUS now explicitly limit anti-rollback to successfully
incorporated observations. Authentic complete current cuts across failed requests
and durable owner integration remain required outside this finite oracle.

Main self-check bound privacy action to the finite technical read/write profile,
kept original-source idempotency and retirement/identity knowledge across omission,
and prevented fresh outer consumption from reusing nested historical receipts.
Competing original-source identities keep a slot unresolved even after omission.
Tests exercise complete old-cut restoration after withdrawal, same-Tenant implicit
access rejection, explicit cross-Principal privacy, real CT22/CT15 consumption,
and late outer publication failure after nested handling or consumption.
These are implementation checks, not independent review conclusions.
