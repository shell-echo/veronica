# CT07 independent review record

## Subject and boundary

The unissued Context/Workspace/recovery/observation candidate, its plan and current
entrypoints. Exact candidate commits are supplied in reviewer task context only.
The reviewers did not participate in writing. No platform Gate or authority claim
follows from repository review.

## Initial review and corrections

Security: **0 blocker / 2 major / 0 minor**. Semantics:
**0 blocker / 1 major / 0 minor**. Three distinct findings:

- SEC-R1-M1: a late supplied historical Workspace identity was absent from the
  model's retained history and could be reused by fork. Check incoming plus retained
  identities, and retain predicate-valid observations across later omissions.
  Invalid oracle applications persist no new claim. Direct and delayed-reuse tests
  cover both boundaries.
- SEC-R1-M2: fixed owner predicate closure omitted BP03 export. Add explicit export
  before handling/final authorization; direct tests cover missing, refusal, unknown,
  wrong owner and incomplete source closure across all operation kinds.
- SEM-R1-M1: read/fork/merge shared a schema with ignored or non-total merge outcome
  fields. Split the three closed request branches; only merge accepts merge policy
  and outcomes. Read/fork reject those fields. Fork's local success is `forked`.
  Exercise every formerly accepted outcome on each branch and all merge outcomes.

Both initial reviewers independently passed 12 scenarios and 67 tests plus the
41-test CT06 regression. Those results did not close the three defects.
Corrections are implemented; current/no-Git checks pass 12 scenarios and 72 tests.
Both exports contain only r27 architecture; owned scratch is removed. Exact independent
rereviews are pending. No acceptance is claimed while they are pending.

## Remaining risk

Fixture owner/currentness assertions do not establish authentic live decisions,
crash durability or cross-domain conformance. See the plan and candidate encoding
for unimplemented owning-domain and composition boundaries.
