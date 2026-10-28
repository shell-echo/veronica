# CT58 finite obligation and consumer trace

All architecture references select
[accepted r27](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/README.md).
The complete package remains authoritative. Source projections, protected inputs
and actual finite consumer execution are different evidence categories.

| Obligation / original owner | Actual finite definition / consumer | Verification |
|---|---|---|
| member02 operation-class table; ADR-BP01-009-R1: continuation requires current exact authorization | `Model._consume` → actual CT16 `consume` → CT15 current decision/evaluate/chain → CT06 `Machine.apply` | All six continuation operations, waiting/resume, exact request target/payload/actor and negative authority cases |
| member04 authorization lineage; ADR-BP03-001-R1: immutable targets, current ancestors, no expansion | `Authorization._projection/topology`; unchanged CT15 `operation_inputs/chain/contracts` | Exact history/current source and phase, changed topology, stale/revoked/expired policy or grant |
| member02 control; member04 control command: authority, sequence, target revision, idempotency | CT16 `check-control` plus `Model._consume` resource/request and decimal-sequence mapping; actual CT06 control application | Pause/cancel/new cancellation through drain, wrong authority/sequence/target, rejected BP01 application |
| member04 intervention; ADR-BP03-002-R1: actual reduction scope, no ordinary authorization | Actual CT16 `check-intervention`, closed action-to-transition and grant-target mapping | Pause/revoke positives; denied/unresolved/current-rule drift and unrelated target/action negatives |
| member04 Approval use producer is authorization, not execution success | Separate `authority` authorize event and unchanged CT16 consumed-use chain | Required Approval positive; BP01 denial leaves use consumed, no release or control-sequence advance |
| member02 pure convergence/protective exception; lawful evidence still required | No invented BP03 decision; unchanged CT06 required roles and reducer | await/confirm-suspend/drain/termination/convergence/close, missing handling and unknown terminal evidence |
| member02 A/B/C and member08 immutable/current discipline | Staged Model, original CT06 reducer/publication, persistent adverse observations, historical replay and separate audit | Replay/conflict, source omission after adverse evidence, CAS/phase/publication failure and recovery |
| member11 finite encoding and one-way authority | Exact pinned reuse, derived closed schema, non-grant result flags and isolated run.py | Original regressions, current/no-Git equality, no dependency or Blueprint changes |

The core scenario assertions are in [test_consumption.py](tests/test_consumption.py).
Adversarial owner-consumption assertions are in [test_adversarial.py](tests/test_adversarial.py).
`test_stable_grant_anchor_consumes_actual_new_projection` exercises a new BP01
transition between grant issuance and current consumption; initial phase fixtures
alone are not that evidence. `test_expected_current_failure_does_not_claim_control_sequence`
separately reaches BP01 rejection after BP03 consumption. Original CT06 regression
supplies terminal-evidence/publication/conflict coverage; it does not independently
prove the new BP03 join.
The remaining explicit protected boundaries include initial committed BP01 history,
source provenance and authentication, planned child-grant/contraction facts, current
handling/safety/data/accounting/capability and BP04 ownership/fencing/reconciliation.
The tests do not establish all-domain conformance or the real effects of these owners.
