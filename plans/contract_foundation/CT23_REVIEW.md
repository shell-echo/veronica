# CT23 review and validation

`in_progress / independent-candidate-review`.
Scope: [CT23 plan](../CT23_CONSENT_AND_PRIVACY.md). Execution and candidate commits
remain transient task context, not content authority.

Unchanged CT22 regression passed 32 tests. CT23 current and no-Git each passed
26 tests and 17 mapped scenarios on the same frozen source. The test writer ran
current validation; main ran the detached export against the real admitted tool
root. All 261 source/export files matched before/after; the owned export is removed
and all test processes exited. Main checked the twelve allowed paths, syntax/JSON,
document links and git diff --check. Independent security/reliability and semantic
reviews are pending.

Main self-check bound privacy action to the finite technical read/write profile,
kept original-source idempotency and retirement/identity knowledge across omission,
and prevented fresh outer consumption from reusing nested historical receipts.
Competing original-source identities keep a slot unresolved even after omission.
Tests exercise complete old-cut restoration after withdrawal, same-Tenant implicit
access rejection, explicit cross-Principal privacy, real CT22/CT15 consumption,
and late outer publication failure after nested handling or consumption.
These are implementation checks, not independent review conclusions.
