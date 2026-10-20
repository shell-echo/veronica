# CT93 finite review and verification

`accepted / history-cut-consumption-closed`. The
[independent plan](../CT93_HISTORY_CUT_ISSUANCE_AND_CONTEXT_SOURCE.md) records the
History issuer prerequisite, authority, scope, verification, risks and rollback.
Principal implemented/integrated the runtime and inspected actual assertions,
owner calls and raw results; a separate writer completed candidate tests.

## Actual scope and result

Original CT08 append issues message/turn/branch, while CT59/60 consume caller
History/Context; CT65 does not issue a parent Context/attempt assignment. Accepted
r27 gives BP01 Context Authority immutable source-cut ownership, with exact
encoding in Contract. The new explicit profile derives one complete History from
one actual append on a protected empty branch, atomically commits issuance/current
and an untransported/non-durable intent, and selects actual CT59 current read plus
CT60/CT26/27/07 consumption. Complete constructor inputs, the same original append
and ordered events reconstruct owners; all original native retained state except
schema machinery agrees at handoff. No caller model or selective snapshot is used.

The stable capacity positive commits issue, two native observations and current
consumption. Four fixed segments use29332/616260/347230/247168 bytes, totaling
1239990 below8MiB. Original per-document/component limits stay unchanged. Initial
capacity preflights were diagnostic failures (an overly strict seed-application
condition, then the source-drift guard during editing); they are retained and
are not successful final suite evidence. Stable positive and final suites qualify.

## Verification

| Tested scope | Passed | Test seconds | Wall seconds | Parent exit |
| --- | ---: | ---: | ---: | ---: |
| retained current full | 26 | 1476.429 | 1479.213 | 0 |
| retained no-Git full | 26 | 1396.459 | 1401.651 | 0 |
| final current changed method | 1 | 30.297 | 32.799 | 0 |
| final no-Git changed method | 1 | 30.470 | 32.878 | 0 |
| original CT60/CT08 smoke | 6 | 71.937 | 76.157 | 0 |

The complete current/no-Git26 passes precede the assertion-only test repair.
Final coverage is25 unchanged methods from each plus that one strengthened method
freshly passing in each location; this is not a final complete26 rerun. Runtime,
runner, pins, fixtures, dependencies, configuration and environment remain
unchanged; masking only the changed method leaves the complete test-module AST
identical. The first strengthened method also passed1 per location but lacked an
independent full-producer expectation; its logs remain intermediate evidence.
Final expectations now independently hash the entire raw producer with the pinned
JCS primitive, then verify proposal/issuance, causal append, record identities,
current slot and exact false publication flags. No assertion was weakened.

Actual native decision calls, seed/prepared/fake History, producer loss/order,
substituted History/branch/source revisions, scope/actor/purpose, unknown retention,
safety denial, expiry, selected CT08/07 refusals, stale observations, historical
retry, reconstruction, crash atomicity, alias isolation, own-state integrity and
bounded plain JSON have fresh CT93 coverage. All operation/execution/dispatch/
client-observation grants remain false. Original CT60/CT08 smoke3 each is a subset,
not full native regression. Prior accepted CT60 current/no-Git29 and native
regressions/revocation remain prior evidence only after135 family/transitive/tool-
lock files compare exactly. The1845 prior nonreport files also remain unchanged;
no original-scope result is promoted to a new wrapper or parent binding proof.

Both1858-file no-Git exports match their tested manifests;1852 nonreport files
remain unchanged across the one-method repair, with1853 final nonreport files
frozen for report-only closure. Nine direct pins, actual paths, Python AST/JSON,
local links, allowlist, accepted r27, admitted Darwin arm64 CPython3.13.16/tools
and Git whitespace checks pass. Every final parent/coordinator exits0; unique
selected identities, raw logs and tested bytes agree. All owned commands ended.

## Independent review and remaining limits

| Independent scope | P1 | P2 | P3 |
| --- | ---: | ---: | ---: |
| Security/reliability | 0 | 0 | 0 |
| Semantic/authority | 0 | 0 | 0 |

Two uninvolved reviewers inspected the same exact final source, critical native
calls and scoped reuse. Neither writes, executes tests/scripts or delegates;
their commands ended. The single transactional assertion P3 is fully closed;
Principal verified each final condition against successful logs and frozen bytes.
Only the five allowed reporting documents close afterward. Three phases complete,
zero remaining slice actions; this is finite Repository acceptance, not a Gate.

The seed, append predicates and caller Context/opaque attempt remain protected
premises. Serial in-memory provenance is not real source authentication, external
latestness, durable concurrency/publication, client disclosure or source-use
permission. Context/attempt issuance and parent Run assignment, CT92 Workspace
joint binding, wider source/message profiles and CT08/61 full Run observation
remain open. Original entries and CT56 assembly are unchanged; no full Contract,
Application, platform or production maturity is claimed.
