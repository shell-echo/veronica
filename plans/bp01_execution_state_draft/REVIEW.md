# BP01 execution-state completion review

## State

Unissued r27 proposal; independent exact-candidate review pending. No actual r27
canonical directory, AcceptanceRecord or package-external selection is written.
The owner has authorized preparation and local commits, not self-issued trust.

## Finding addressed by this proposal

F01 cannot encode a transition matrix from r26 because none is specified. Member 01
assigns that detail to BP01; member 02 and eight BP01 ADRs stop at boundary rules;
member 11 prohibits Contract from filling the gap. The initial architecture-complete
claim is corrected. BP00's broad Admission matrix wording is also aligned with
member 04's explicit BP03-decision/BP01-creation ownership.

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
unchanged and owned scratch is empty. CASES.md supplies 18 positive transition
traces and 22 adversarial/race review cases; these are not executed runtime fixtures.

## Deviation and remaining risk

F01 coding stopped at its upstream gap. This is an architecture proposal rather
than another incomplete state-machine encoding. Logical serialization can be a
throughput constraint; unresolved external effects can keep execution nonclosed.
Actual currentness, races, atomicity and cleanup need later Contract/Application
proof. Owner issuance/acceptance and CT01-CT05 input reconciliation remain required.
