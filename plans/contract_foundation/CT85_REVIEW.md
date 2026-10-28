# CT85 direct CT83 public response isolation verification/review

`accepted / ct83-response-isolation-closed`. The independent
[plan](../CT85_CT83_PUBLIC_RESPONSE_ISOLATION.md) was indexed before Contract writes.

## Impact and repair

The original real admitted-runtime direct-entry probe reproduced shared-response
aliasing: caller mutation of all20 historical-response grant flags changed the
module-level mapping, another instance's replay and a fresh denied response.
Retained owner state stayed unchanged; native missing authorization remained B with
no current successor or wait use. This establishes response integrity/isolation
impact, without demonstrating authorization bypass. Nested historical results and
fresh responses were already copied.

The strengthened existing detached-view method failed on that exact shared-grant
identity before repair (37.528 test seconds,40.767 wall). CT83 now copies the complete
escaping historical public response. The original impact probe passes after repair;
the strengthened method passed1/1 in67.251 test seconds (70.009 wall). These are
overlapping diagnostics, not additional final coverage. The regression mutates fresh
source/authority/continue and historical source/both authority owners/continue
responses and nested results, then checks shared flags, retained claims/state,
another instance, later denied responses and complete recovery. An exact pre-repair
runtime input commitment is rejected rather than silently relabelled.

The only tracked direct code consumer is CT84. It explicitly selects all six current
CT83 family files; four exact hashes change (runtime, tests and two docs). CT84 keeps
its outer response copy. CT83/CT84 launchers, all transitive native owners, response
shapes/values, source-current checks, authorization, sole execution writer, wait
claims, A/B paths, seals, histories, fault hooks and budgets remain unchanged.

## Final complete verification

| Context | Methods | Parent exit | Test seconds | Wall seconds | Maximum RSS bytes | Swaps |
|---|---:|---:|---:|---:|---:|---:|
| CT83 current | 30/30 | 0 | 529.337 | 542.740 | 428130304 | 0 |
| CT83 no-Git | 30/30 | 0 | 526.221 | 542.652 | 428310528 | 0 |
| CT84 current | 24/24 | 0 | 1167.061 | 1173.425 | 113639424 | 0 |
| CT84 no-Git | 24/24 | 0 | 1171.934 | 1176.603 | 113426432 | 0 |

All four are fresh complete executions on the final same source/test/pin bytes.
Every unique method identity matches its AST set (30 CT83,24 CT84), without skip,
duplicate, failure or error. All four parents and the owned detached scheduler
ended0; no validation process remains. A conversation interruption did not stop
the detached jobs or change their input. Measurements include resource waits and
are not performance benchmarks. Unchanged original CT82/58/06 suites are not rerun
or added to these combination counts.

All1794 source/export file hashes matched before and after execution. Actual export
inventory is exactly those files, without Git, symlinks, pycache or copied runtime;
it uses the same verified admitted Darwin arm64 tool root. Strict accepted r27,
upstream pins, real paths, syntax/local links/allowlist and Git whitespace checks
passed. After execution only the five reporting documents (STATUS, index, CT85 plan,
CT56 gap register and this report) change; the other1789 files retain tested bytes.
Later reporting text is not claimed as executed in that export.

## Review and remaining boundaries

Two uninvolved read-only reviewers assessed the same exact committed candidate:

| Independent review | P1 | P2 | P3 | Conclusion |
|---|---:|---:|---:|---|
| Security/reliability | 0 | 0 | 0 | Finite local acceptance |
| Semantics/authority | 0 | 0 | 0 | Finite local acceptance |

Both read all12 changes and all four complete raw logs/exits, independently matched
method identities with AST, checked6 direct/15 transitive pins, rehashed1794 exported
and1789 current non-report files, and matched12 committed blobs. Semantic review
also reconciled the accepted r27 tuple/record and CT58 strict parameters. Neither
reviewer wrote, reran tests or started background work; both completed with all
commands ended. No required finding remains open. Principal inspected the combined
implementation, native call/replay chain, strengthened assertions, raw evidence and
five-report acceptance delta; all tested non-report bytes stay unchanged. Finite
local acceptance, implementation and acceptance commits are complete. No remaining
slice action; no push.

The correction closes only the selected direct public response escape. It does not
audit every other native API or permit direct private-state/module mutation. Parent
criteria/close, WorkOrder propagation, new/no-result/partial/deeper-tree profiles,
ancestor cancellation/recovery races, real source/IAM authentication/latestness,
physical cleanup, durable cross-owner transactions, persistent disputes and full
Contract/Application/Gate or production maturity remain separate. All original
limits and complete proofs/history are retained; old input commitments require an
explicit selection rather than implicit migration.
