# CT23 review and validation

`accepted / consent-privacy-slice-closed`. Final independent security/reliability
and semantic reviews each conclude **0 blocker / 0 major / 0 minor**. The initial
Minor is closed; this scoped slice has zero remaining items and no open findings.
Scope: [CT23 plan](../CT23_CONSENT_AND_PRIVACY.md). Execution and candidate commits
remain transient task context, not content authority.

Unchanged CT22 regression passed 32 tests. CT23 current and no-Git each passed
27 tests and 18 mapped scenarios on the same repaired frozen source. The test writer
ran current validation; main ran the detached export against the real admitted tool
root. All 261 source/export files matched before/after; the owned export is removed
and all test processes exited. Main checked allowed paths, syntax/JSON, document
links and git diff --check.

The initial semantic Minor concerned negative access outcomes claiming exact-current
inputs while skipping basis resolution. The repair verifies current policy, basis
and complete classification before explicit negative outcomes. Missing or stale
bindings yield unresolved with their actual failure reason. A regression covers
missing basis, mismatched classification and a valid explicit denial. Affected
current/no-Git validation and the byte audit were repeated after the repair.

A controlled boundary probe confirmed that a withdrawal seen only in a failed
consumer attempt is not committed as source knowledge; later replay of the complete
old protected database can reproduce the earlier fixture predicate. Both reviewers
independently classified this as the finite complete/current-input trust boundary,
not permission for a consumer failure path to write source-owner state. The plan,
encoding, README and STATUS explicitly limit anti-rollback to successfully
incorporated observations. Authentic complete current cuts across failed requests
and durable owner integration remain required outside this finite oracle.

Main self-check bound privacy actions to the finite technical read/write profile,
kept original-source idempotency and committed retirement/identity knowledge across
omission, and prevented fresh outer consumption from reusing nested historical
receipts. Tests exercise old-cut restoration after committed withdrawal, same-Tenant
implicit access rejection, explicit cross-Principal privacy, actual CT22/CT15
consumption and late outer publication failure after nested handling or consumption.
These are implementation checks, not independent review conclusions.

Both final reviewers inspected the same exact repaired committed candidate after
all writers stopped and confirmed clean working, staged and untracked state.
Security/reliability independently passed 18 fixtures; semantic independently passed
27 tests. Each confirmed the Minor closed and concluded 0/0/0; all reviewer processes
exited without file writes. No-Git validation, CT22 regression and the 261-file byte
audit remain main/test-writer evidence, not additional independent reviewer runs.

Final acceptance changes only four ProjectControl documents; reviewed source,
fixtures, Blueprint and tool bytes are unchanged. This is still an unissued partial
Contract candidate, not complete Contract, Application or production protection.
The next independently planned slice is F05.3 Retention, hold and deletion under
accepted r27 member06 and ADR-BP03R2-003-R2.
