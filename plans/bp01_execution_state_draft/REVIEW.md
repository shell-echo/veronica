# BP01 execution-state completion review

## State

The reviewed r27 has now been issued and accepted following the owner's exact
confirmation of its identities, paths, record and external trust tuple. Final
proposal security/authority and semantic rereviews each report **0/0/0**; all three
initial Major findings are closed. The actual package and record are byte-identical
to the reviewed proposal; current/no-Git accepted consumption passes. Both independent
exact-commit materialization and current-selection reviews report **0/0/0**; delivery
is closed.

## Finding addressed by this proposal

F01 cannot encode a transition matrix from r26 because none is specified. Member 01
assigns that detail to BP01; member 02 and eight BP01 ADRs stop at boundary rules;
member 11 prohibits Contract from filling the gap. The initial architecture-complete
claim is corrected. BP00's broad Admission matrix wording is also aligned with
member 04's explicit BP03-decision/BP01-creation ownership.

## Initial review findings

- BP01-R1-M1: universal current final authorization makes admission-only creation
  require an undefined second decision and can block pure terminal convergence after
  revocation. Specify per-row authorization; retain current handling/effect checks.
- BP01-R1-M2: resume wording conflates BP04 Lease/Fencing inputs with BP01 execution
  ownership. The BP01 transaction must assign its fresh ownership generation.
- BP01-R1-M3: Handoff wait could be satisfied by progress before the child releases
  responsibility. Bind the exact direct child, transferred responsibility and closed
  terminal/result cut; continuation consumes it once under current comparisons.

Corrections explicitly separate row-specific authority, legal evidence consumption
and new effects; assign ownership to BP01 with BP04 Lease/Fencing inputs; and bind
Handoff to the child terminal/result cut, retaining waiting through checkpoint
recovery. Current/no-Git validation has been repeated on the corrected full preview.
Both exact independent rereviews verified these corrections and returned 0/0/0.
Their verdicts do not themselves issue or accept the proposal.

## Proposed resolution

WorkOrder has three phases; AgentRun has seven. Explicit matrices define creation,
progress, wait, direct-child Handoff, suspension/recovery, cancellation and terminal
convergence. Absorbing closed state is separate from unknown predicate knowledge.
Root/child/WorkOrder transactions, one-checkpoint continuation, A/B/C, idempotency,
terminal precedence and late observations preserve authority boundaries.

The complete standalone preview retains all 54 prior ADR payloads and adds two.
All source Context/Workspace and BP02-BP05 meanings remain unchanged except the
explicit Admission/Execution interface clarification. No new runtime, dependencies,
framework selection, Contract implementation or platform maturity is delivered.

## Validation

Accepted r26 verification and current/no-Git proposal candidate self-tests pass.
All 54 inherited ADR payloads remain byte-identical; all 56 effective declarations
and 15 canonical members bind. Proposed-record consistency passes without placing
a record in the preview or selecting r27. Exact 23 paths, local links, UTF-8/LF,
Python syntax and git diff --check pass. Protected inputs/tools/CT01-CT05 are
unchanged and owned scratch is empty. CASES.md supplies 21 positive transition
traces and 28 adversarial/race review cases; these are not executed runtime fixtures.

## Deviation and remaining risk

F01 coding stopped at its upstream gap. This is an architecture proposal rather
than another incomplete state-machine encoding. Logical serialization can be a
throughput constraint; unresolved external effects can keep execution nonclosed.
Actual currentness, races, atomicity and cleanup need later Contract/Application
proof. Owner issuance/acceptance is complete; CT01-CT05 input reconciliation remains.

## Materialized delivery verification

All 17 actual package/helper/record files equal the reviewed preview and proposed
record bytes. Current and no-Git strict accepted-consumption pass with the exact
owner-confirmed tuple. Older packages, previews, CT01-CT05 and tools are unchanged.

Both delivery reviewers independently verified byte equality, all inherited payloads,
current/no-Git exact accepted consumption, current selection, scope, links and Git
checks. Final counts are 0 blocker / 0 major / 0 minor each, with no open finding.
