# CT46 review and verification

Status: accepted; F09.1 scenario/applicability slice closed, no remaining slice items.
Authority and scope are in the [implementation plan](../CT46_WITNESS_SCENARIO_AND_APPLICABILITY.md).
Local implementation and closeout commits are complete; no push or external action.

## Delivered boundary

Separate immutable Scenario and Applicability journals, actual CT02 lineage,
15 retained obligation/owner entries, explicit zero-target child matrix, closed
rule evaluation and fresh Scenario replay/consumption. All outcomes are finite
design observations. No Witness execution, passing result, protocol support,
Kernel portability, Gate, full Contract or Application claim is made.

## Final combined verification

- Admitted Darwin arm64 toolchain; manual Python launched with -I -S -B.
- Current tree: 32 tests and 32 fixture cases passed.
- Identical-byte no-Git export: 32 tests and 32 fixture cases passed.
- All 441 exported files matched source and export before/after validation; no Git
  database or virtual environment was copied. The original admitted tool root was used.
- Unchanged CT02: 33 tests passed. Unchanged CT07: 78 tests passed.
- Exact 12-file whitelist, nonsymlink paths, JSON/AST, local links and git diff --check passed.
- Temporary task assets were removed. All implementation, validation and review commands ended.

Fixtures run the same assertions as the test suite; their counts are not additional
independent implementations, successful Witness executions or Gate evidence.
Documentation closeout does not alter the tested runtime/schema/catalog/fixture bytes.

## Independent reviews and corrections

Final semantic review: 0 Blocker / 0 Major / 0 Minor.
Final security/reliability review: 0 Blocker / 0 Major / 0 Minor.
Both reviewers were independent of implementation and reviewed the exact combined
candidate. Their targeted probes and the final regression assertions confirmed
closure of one shared Major: rejected requests previously reserved unpublished
Scenario references or advanced source/subject/environment currentness.

The corrected model retains immutable rejection history without treating raw
requests as source facts. Verified currentness updates are atomic and conditional
on the full protected context. A corrected request may publish the still-unissued
Scenario revision; published facts remain immutable. Cross-owner replay imports
verified bindings only. Tests cover both denied/missing-input Scenario recovery
and denied subject/environment recovery under a fresh receipt.

Self-checks also closed trailing-newline Digest/Revision encodings and prevented
unknown rule revisions from advancing accepted rule currentness. These checks do
not weaken input immutability, source-owner identity or existing negative assertions.

## Residual boundaries and next work

Protected source truth/currentness, design adequacy, authorization, observation
permission and complete external cuts remain premises. History replay cannot prove
live currentness. Opaque branch/evaluator references do not prove execution or
semantic adequacy. F09.2 owns real execution, independent implementations and per-
branch verdict/evidence integrity; F10 owns full typed subject/environment/Gate
composition. No authority deviation, feasibility rerun or dependency/tool change.
The next separately planned slice is F09.2 Independence and execution. Full Contract
and Application remain unfinished.
