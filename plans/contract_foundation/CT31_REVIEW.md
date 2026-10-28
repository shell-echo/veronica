# CT31 review and validation

`accepted / accounting-application-slice-closed`. All phases are complete; zero
slice items remain. This is a finite unissued F07.2 candidate, not complete
Contract, Application, platform Gate or production durability.

## Independent review and correction

Initial security/reliability and semantic reviews each reported the same
0 Blocker / 1 Major / 0 Minor. Whole-state normalization represented an internal
set as a tuple that an ordinary tuple could impersonate. A real CT18 owner slot
was corrupted this way and public knowledge still returned pending. The original
candidate's four validation runs were stopped and all launchers exited; partial
results are not acceptance evidence.

One concentrated correction preserves explicit type tags for every dict, list,
tuple, set, object and scalar. Regressions corrupt an actual nested owner set and
verify apply, knowledge and reconcile all reject without mutation. Additional
cases cover list/tuple, owner object/tuple and Boolean/integer confusion. Seven
targeted tests passed before the final combined run.

Both final independent reviews of the same exact corrected candidate report
**0 Blocker / 0 Major / 0 Minor**. The Major is closed; no open finding or material
scope/authority deviation remains. Reviewers did not implement this slice and
reported all their commands ended. Main inspected the owner calls, full patch and
assertions, implemented/integrated the correction and ran final combined validation.
A closeout-only Minor about the STATUS overview/risk summary lagging behind CT31
was also corrected; no runtime bytes or validation inputs changed.

## Actual validation

| Check | Result |
|---|---|
| Current source | 33 tests passed; 33 scenarios passed |
| No-Git source export | 33 tests passed; 33 scenarios passed |
| Unchanged CT18 regression | 73 tests passed |
| Unchanged CT19 regression | 31 tests passed |
| Unchanged CT20 regression | 36 tests passed |
| Unchanged CT21 regression | 35 tests passed |
| Accepted r27, pinned owners/bootstrap and admitted tools | Passed |
| Source/export comparison | 325 tracked runtime files matched before and after |
| Paths, JSON/AST, local links, whitelist and git diff --check | Passed |
| Related commands and owned temporary exports | All commands ended; exports/logs removed |

The 26-test implementation preflight is superseded by the corrected final evidence.
No tool environment was copied. Both source forms used the original verified local
environment; fixture grant flags remained false. Runtime bytes stayed unchanged
during final tests and reviews; closeout changes only four current-state/plan/review
documents.

## Scope and limits

CT31 calls actual CT18–CT21 owner application paths as the sole ledger writers.
Real Entry/successor, claim and watermark commit atomically with the common immutable
application entry and canonical Outbox in one staged reference transaction. Exact
replays preserve one application publication. Response loss remains unknown until
the matching decision and attempt have an authoritative applied successor.

Outer reconcile only reads that existing successor. The separate, already-accepted
owner reconcile-application command may apply the A-path under its original checks;
a bare reconciliation-tool success cannot create ledger state. Semantic decisions,
source-cut completeness and protected observations remain distinct trust premises.

One fixed owner cut is composed per instance; four accounting journals do not
automatically merge or advance Settlement views. No real durable store, transport,
authentication, concurrent deployment, complete Contract or Application was tested.
Raw history/snapshot/resolve are inspection helpers, not complete consistency proofs.
No Blueprint/tool/dependency changes, installation, feasibility rerun, external
publication or push occurred.

Next requires an independently indexed F07.3 dispatch knowledge/external-effects
plan, locking accepted r27 member08 and ADR-BP04-003-R1. Preserve dispatch
disposition, unknown and retry constraints, protected Provider observations and
the independent BP02 semantic completion owner.
