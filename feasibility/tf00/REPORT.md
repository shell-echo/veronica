# TF00 bounded technology feasibility Stage 3 terminal report

## Decision

TF00 is **blocked-terminal**. The reviewed disposition vector is `T1=pass, T2=unknown, T3=unknown, T4=pass, T5=unknown, T6=unknown, T7=unknown`, giving `pass=2, unknown=5, fail=0`. Stage 2 ended as `terminal-blocked-reviewed`; five unknown hypotheses prevent BP05 authorization. `BP05Authorization=not-granted`, `BP04RevisionRequired=false`, and `RemainingProjectMacroStages=0`.

This is a non-authoritative feasibility report. It does not select infrastructure, define Blueprint or Contract meaning, satisfy a platform Gate, prove production maturity, or authorize Application work.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- Acceptance record: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- Report input manifest: `sha256:d6aca814cb5d99bb9b6736543c9c57e30f8ded0c2051fe23df6047787335649d`
- TF00 machine result: `sha256:af65a4db41dbfae15056540d67b901ac9f138d6aee31a7e4d72be365b0c705f3`
- Exact input count: `39`

`REPORT_INPUTS.json` locks every consumed file by repository-relative path, byte count, and SHA-256. The portable verifier validates the complete accepted r24 package and AcceptanceRecord without Git.

## Canonical hypotheses and current dispositions

| ID | Canonical required observation | Canonical veto condition | Current disposition | Evidence basis |
|---|---|---|---|---|
| T1 | atomic source+Outbox, response loss, duplicate delivery, attempt-before-final receipt, crash windows | mutable Outbox truth, indeterminate convergence, or required duplicate side effect | `pass` | PostgreSQL 18.6 passed all three declared runs; reference was excluded for unobservable receipt-attempt binding |
| T2 | exportable platform watermarks across wait, skew, pause, cancel, crash and version migration | private workflow history becomes authority or timing bypasses lifecycle/fencing | `unknown` | Temporal candidate was not admitted; service, worker, workflow and T2 were not run |
| T3 | disconnect, stop, cancel, late usage, partial/final delivery and resume converge | cancellation/late-usage ownership cannot be proven or resume duplicates effect | `unknown` | the shared F3 route ended before T3 runs or observations existed |
| T4 | possibly-dispatched evidence and one reconciliation successor | blind retry is required to claim convergence | `pass` | PostgreSQL 18.6 passed all three declared runs; reference was excluded for missing protected dispatch observation |
| T5 | two materially different implementations satisfy one normalized boundary | private objects leak into facts or replacement is only endpoint/model-name switching | `unknown` | provider pair stayed a definition; F4 qualified set was empty and no provider run existed |
| T6 | Lease, fencing, filesystem/network/Credential scope, destroy, reconnect and crash recovery | stale token operates, cleanup cannot be proven, or reconnect bypasses authorization | `unknown` | four candidate summaries exist, but the mature pass rule was not met; later reconciliation proved the three task containers absent without deletion |
| T7 | cross-boundary correlation, wait/resume/callback, sampling, redaction/no-export, export isolation and one-way usage projection | model-specific fields are mandatory, export bypasses policy, failure changes execution, or telemetry becomes usage authority | `unknown` | official stable `v0.161.0` had zero matching Darwin arm64 native assets; execution stopped at pre-admission with candidate count zero |

For T2, T3, T5 and T7, `candidate_disposition_state=not-formed`. Their T-level `unknown` dispositions must not be read as an empty candidate disposition.

## T1 and T4 observations

PostgreSQL candidate source/version: `postgresql-18.6-source`; acquired from the official PostgreSQL source URL recorded in the locked observation. Artifact SHA-256 is `983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f`. Binaries report PostgreSQL `18.6`. The run environment used a local Unix socket, no TCP listener, no public network during runs, a 90-minute bound, 12 GiB memory bound, 30 GiB scratch bound and 24 child-process bound.

Seed for every run: `20260825`. The three deterministic fault schedules, used by both T1 and T4 by run index, were:

1. export-unavailable, stale-fencing-token, late-observation, after-authoritative-commit-before-response, duplicate-delivery, before-authoritative-commit
2. stale-fencing-token, duplicate-delivery, before-authoritative-commit, export-unavailable, after-authoritative-commit-before-response, late-observation
3. before-authoritative-commit, duplicate-delivery, late-observation, after-authoritative-commit-before-response, stale-fencing-token, export-unavailable

PostgreSQL actual observations:

- T1: all three runs passed. Atomic source/outbox, response-loss convergence, duplicate suppression, immutable receipt, attempt binding, digest mismatch rejection and crash-before-final behavior were observed.
- T4: all three runs passed. Possibly-dispatched state, immutable protected observation, exact contract/revision checks and one reconciliation successor were observed; blind retry remained forbidden.

The normalized Python state-machine reference ran the same three schedules. T1 failed all three with `receipt-attempt-binding-unobservable`; T4 failed all three with `dispatch-protected-observation-unobservable`. F2 reduced those candidates to `excluded`, so they do not override the passing mature PostgreSQL candidate.

- `T1` / `postgresql-18.6-source`: `pass`; runs=`t1-postgresql-000`, `t1-postgresql-001`, `t1-postgresql-002`
- `T1` / `python-state-machine-reference-v1`: `excluded`; runs=`t1-python-reference-000`, `t1-python-reference-001`, `t1-python-reference-002`; exclusion=`receipt-attempt-binding-unobservable`
- `T4` / `postgresql-18.6-source`: `pass`; runs=`t4-postgresql-000`, `t4-postgresql-001`, `t4-postgresql-002`
- `T4` / `python-state-machine-reference-v1`: `excluded`; runs=`t4-python-reference-000`, `t4-python-reference-001`, `t4-python-reference-002`; exclusion=`dispatch-protected-observation-unobservable`

Cleanup: PostgreSQL server process groups stopped, the temporary root and Unix socket were removed, and the reference recorded zero listeners, zero network access, zero child processes and zero temporary paths after execution.

## T2 and T3 evidence boundary

Earlier F3 work did not start a service, worker, workflow, T2 or T3 experiment. Stage 2 later locked a distinct static route with Temporal CLI `1.9.1`, embedded Server `1.32.0`, Python SDK `1.33.0` and a task-local Python requirement of `>=3.10`. Static/runtime candidates were created and reviewed, but acquisition candidates v1, v2 and v3 were rejected before execution; the final v3 exact review was `5 blocker / 3 major / 0 minor`. No artifact acquisition, install, service, worker, workflow, database, listener or T2/T3 run occurred. U2 was retired without a successor. Consequently neither hypothesis has complete declared runs or a formed candidate disposition. Static readiness and rejected implementation work cannot be promoted to a hypothesis result.

## T5 evidence boundary

F4's current effective result is `bounded-universe-inconclusive` with an empty qualified set. The HTTP/SSE and subprocess/stdio provider entries remained a pair definition only. No provider technical candidate, run, observation or candidate disposition formed. Both exact pass and exact all-family fail rules remain unsatisfied, so T5 is `unknown`.

## T6 observations

The F5 r6 lock used Docker Desktop `4.87.0` (client/server `29.7.2`), a digest-pinned Alpine linux/arm64 image with `--pull=never`, and workload network `none`. Apple Container was present but deliberately unqualified and not invoked; BoxLite was unavailable. The bounded run used three runs per candidate and a 240-second experiment budget.

- `apple-container-present-unqualified-local-v1`: `unknown`; runs=`apple-container-present-unqualified-local-v1-run-0`, `apple-container-present-unqualified-local-v1-run-1`, `apple-container-present-unqualified-local-v1-run-2`
- `boxlite-unavailable-local-v1`: `unknown`; runs=`boxlite-unavailable-local-v1-run-0`, `boxlite-unavailable-local-v1-run-1`, `boxlite-unavailable-local-v1-run-2`
- `docker-desktop-4.87.0-local-v1`: `unknown`; runs=`docker-run-0`, `docker-run-1`, `docker-run-2`
- `t6-reference-harness-v1`: `pass`; runs=`reference-run-0`, `reference-run-1`, `reference-run-2`

The reference harness passed, while Apple Container, BoxLite and Docker candidates remained unknown. The mature independent architecture confirmation required for a T-level pass was absent, so T6 reduced to `unknown`. The runtime supervisor initially recorded cleanup as unknown; the locked reconciliation plan later checked the exact three task container names, found all absent, performed zero deletions and left T6 unchanged. Stage 2 then evaluated the local signed Apple Container `1.4.1` route. Its one bounded invocation stopped at a foreign-state gate with zero mutations; the corrected result was independently accepted as reviewed `unknown`, without image pull, container creation or retry. T6 therefore remains `unknown`. This report preserves the immutable F5 candidate summaries and binds the later ProjectControl result separately.

## T7 pre-execution outcome

The admitted request was bounded to official evidence and one attempt. Its official latest stable tag was `v0.161.0`; the exact Darwin arm64 asset match count was `0`. `PREEXECUTION_OUTCOME.json` records stage `pre-admission`, reason `native-artifact-unavailable`, message `Darwin arm64 artifact is not unique`, `candidate_execution_count=0`, and `candidate_root_present=false`. No collector or candidate runtime ran. The evidence bundle SHA-256 is `1b8bd731e4b0cb31888c41ff5f46ca35e6854e9a7a8f5e312d6055e02c65b4ab`; cleanup left no candidate scratch. T7 therefore remains `unknown`, with no candidate disposition.

## Stage 2 terminal closeout

The accepted route token is `tf00-stage2-u2-t2-t3-route-disposition-reviewed-terminal-blocked-v1`. Its reviewed packet state is:

- `U1-T6=terminal-reviewed-unknown`
- `U2-T2-T3=terminal-route-retired`
- `U3-T7=not-dispatched`
- `U4-T5=not-dispatched`

U3 and U4 were not reclassified as passed, failed or not applicable. They retained the previously reviewed T7 and T5 `unknown` dispositions. Because T6 and T2/T3 already independently triggered the BP05 unknown stop condition, the owner-delegated ProjectControl decision ended Stage 2 rather than spend more candidate, supply-chain and runtime cost that could not change current BP05 eligibility. This is a cost and scope decision, not evidence that T5 or T7 is infeasible.

Stage 2 is **terminal-blocked**. No accepted T-level fail or veto requires a BP04 revision, and five unknowns prohibit BP05. Stage 3 therefore publishes a `blocked-terminal` closeout with no remaining macro stage.

## Deviations, cleanup and residual risk

- No T1/T4 deviation changed the reducer; reference exclusions remain explicit limitations.
- T2/T3/T5 were not executed. Their absence is an evidence gap, not negative evidence. Stage 2 route work did not create T-level evidence.
- T6 cannot pass because the mature-family rule remains unsatisfied. Container absence closes cleanup uncertainty but does not improve the hypothesis disposition.
- T7 cannot evaluate observability semantics without an admitted native artifact. Stage 2 did not dispatch its artifact-form successor.
- TF00 has no `fail` disposition, so no BP04 revision is required. It has five `unknown` dispositions, so BP05 remains unauthorized and the current project closeout is `blocked-terminal`.
- Report generation itself ran no candidate, made no network request, installed nothing, and created no runtime, listener, VM or container.

## Reproduction

Use the repository's locked Python and no network:

```sh
PYTHONDONTWRITEBYTECODE=1 /Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3.9 feasibility/tf00/verify_report.py --root .
PYTHONDONTWRITEBYTECODE=1 /Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3.9 -m unittest feasibility.tf00.tests.test_report
```

The test suite also copies the five outputs and all 39 inputs to a directory without `.git` and verifies the export there. Input drift, unsafe paths, duplicate JSON keys, missing/extra/duplicate hypotheses, source/result swaps, manifest/result mismatches and report/result unbinding are rejection cases.
