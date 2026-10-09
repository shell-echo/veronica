# CT22 review and validation

`in_progress / candidate-review`. Scope: [CT22 plan](../CT22_DATA_CLASSIFICATION_AND_HANDLING.md).
Execution/candidate commits remain transient task context, never authority inputs.

Unchanged CT15 regression: 61 tests passed. CT22 current and no-Git each passed
32 tests and 20 fixture scenarios on the same frozen source. The test writer ran
current validation; main ran the detached export against the real admitted tool
root. All 253 source/export files matched before/after; the owned export is removed
and all test processes exited. Main checked source paths, syntax/JSON, links and
git diff --check. Independent security/reliability and semantic reviews remain pending.

Main self-check aligned malformed classification evidence with the ADR requirement
to reject while preserving the current head; explicit domain unknowns alone create
an empty unresolved successor. The adapter also rejects rebinding an idempotently
replayed CT15 decision to different handling. These are pre-review implementation
checks, not independent review conclusions.
