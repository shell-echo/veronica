# TF00 T6 Apple Container U4 result correction

- 状态：`accepted`
- 阶段：`correction_result_reviewed_unknown`
- 日期：2026-09-20
- 当前状态：
  `CurrentTF00T6AppleContainerU4ResultCorrection={tf00-t6-apple-container-u4-result-correction, accepted, correction-result-reviewed-unknown, four-path-ProjectControl-plus-two-runtime}; token=tf00-t6-apple-container-u4-result-correction-reviewed-unknown-v1`
- 当前明细：
  `CorrectionInput=u4-result-review-failed-v1; PredecessorInvocation=d42d8f3ae87de6b92dd9786dbf5ba770; PredecessorObservationSHA256=sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908; PredecessorResultSHA256=sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9; PredecessorManifestSHA256=sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8; CorrectionScope=mutation.apple_cli_calls-only; OriginalInvocationRetry=false; OriginalRuntimeFilesImmutable=true; CorrectedCandidateState=accepted-reviewed-unknown; PlanReviewState=passed; PlanReviewCounts=0/0/0; CandidateWriteAuthorization=granted-two-exact-paths; CandidateValidationState=passed; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CandidateReviewManifestSHA256=external-review-subject; CorrectedObservationSHA256=sha256:699c15f236c9e941f75c0d21c5047fb9e150e5ed97ba15f7462a14f4dc691dfa; CorrectedResultSHA256=sha256:22bfdea3503bef5fef472458d9b16f42ade8359649c60877d59b440e0ba138d6; ReviewedResultState=accepted-as-exact-unknown; ResultPublicationState=ProjectControl-published-reviewed-unknown; T6Disposition=unknown; TF00State=blocked; BP05Readiness=blocked; NetworkAuthorization=not-granted; AppleRuntimeAuthorization=not-granted; KeychainAuthorization=not-granted; CommitAuthorization=not-granted; RouteDisposition=accepted-reviewed-unknown; RemainingUserVisibleSteps=0; NoAutomaticRetry=true; NoInPlaceCorrection=true`

## Authorization and predecessor

The repository owner explicitly authorized this distinct correction slice after the
U4 result review returned `0 blocker / 1 major / 0 minor`. The predecessor
invocation was already consumed and is immutable. This plan does not retry it,
re-run Apple Container, inspect launchd, access Keychain, call Docker or BoxLite,
use network, or modify the predecessor files in
`feasibility/tf00/f5_apple_r1/`.

The predecessor observation and result are accepted as read-only inputs:

- observation=`feasibility/tf00/f5_apple_r1/F5_APPLE_OBSERVATION.json`, SHA-256
  `sha256:c4c834ec1f2e2018177b71462624666cbbb1aeda2bcac19b374cc93099055908`
- result=`feasibility/tf00/f5_apple_r1/F5_APPLE_RESULT.json`, SHA-256
  `sha256:6b0b151a396ef9768668272ba3e3a9ac170b7ff01aa3e7901cff9762441737b9`
- candidate manifest=`/tmp/veronica-t6-apple-u4-result-candidate-v1.json`, SHA-256
  `sha256:9a4fa451164b9947842d675d6213a0155b6fcddf0330e3a02b891432dca94ee8`

## Scope

The correction has one semantic change: `mutation.apple_cli_calls` is changed
from `2` to `1`, because the retained evidence contains one Apple CLI
`system status` call and one separate launchd query. No other observation field
may change. The corrected result must update only its
`observation_sha256` binding and the resulting result-file digest.

After this plan receives an independent `0/0/0` review, the sole writer may
create exactly these two new candidate files:

- `feasibility/tf00/f5_apple_r1_c1/F5_APPLE_OBSERVATION.json`
- `feasibility/tf00/f5_apple_r1_c1/F5_APPLE_RESULT.json`

The writer must also create an external correction manifest that binds the
predecessor hashes, corrected hashes, exact byte-level diff, current reader
hashes, and the correction identity. The original two runtime files remain
unchanged and are never replaced, deleted, or adopted.

## Candidate materialization and result review (accepted)

The two corrected files were materialized under the authorized new namespace
and have not replaced the predecessor:

- observation=`feasibility/tf00/f5_apple_r1_c1/F5_APPLE_OBSERVATION.json`,
  SHA-256=`sha256:699c15f236c9e941f75c0d21c5047fb9e150e5ed97ba15f7462a14f4dc691dfa`
- result=`feasibility/tf00/f5_apple_r1_c1/F5_APPLE_RESULT.json`,
  SHA-256=`sha256:22bfdea3503bef5fef472458d9b16f42ade8359649c60877d59b440e0ba138d6`
- correction manifest=`/tmp/veronica-t6-apple-u4-result-correction-candidate-v1.json`,
  SHA-256=`sha256:f0a100e1a03c06226540678d282f14c650103892d33dca96d53d6797d18e68e0`

Offline validation passed: both JSON documents parse, both files retain their
predecessor byte lengths, the observation has exactly one changed leaf, the
result binds the corrected observation digest, and no runtime/external command
was used. Independent exact result review passed with `0 blocker / 0 major /
0 minor`; the corrected result is accepted as exact preexecution `unknown` and
published without changing T6=`unknown`, TF00=`blocked`, or BP05=`blocked`.

## Non-goals

- No Apple Container, launchd, Docker, BoxLite, network, Keychain, image, daemon,
  process, container, VM, or scratch operation.
- No retry, new invocation identity, new run, cleanup action, or change to the
  foreign-state observation.
- No change to candidate family, T6 reducer, baseline, U3 static files, Docker
  carry-forward evidence, reference row, Blueprint, Contract, Application,
  Module, Gate/Evidence, or BP05 readiness.
- No new schema field. The correction manifest carries predecessor/correction
  provenance outside the runtime schemas.

## Validation contract

The correction writer must prove, using standard-library JSON/hash tooling only:

1. Both predecessor JSON files parse with duplicate-key rejection and all
   predecessor hashes match the locked inputs.
2. The corrected observation differs from the predecessor at exactly one JSON
   leaf: `mutation.apple_cli_calls: 2 -> 1`.
3. The corrected result differs only in `observation_sha256` and any canonical
   bytes that necessarily change because of that digest; all outcome, invocation,
   mutation, cleanup, no-retry, foreign-state, and unknown fields remain equal.
4. The corrected result digest matches the correction manifest and the corrected
   result binds the corrected observation digest.
5. The two corrected files are regular UTF-8/LF files, contain no secrets,
   symlinks, cache files, scratch residue, or extra candidate paths.
6. `git diff --check`, exact path inventory, current-reader state, and the
   external correction manifest all pass without executing any candidate.

An independent reviewer must compare predecessor and corrected bytes, recompute
all hashes, confirm the one-leaf change and result binding, and verify that no
external command or retry was used. Only `0 blocker / 0 major / 0 minor` permits
the correction candidate to proceed to its result-review phase.

## State transitions and stop conditions

Plan review failure publishes `blocked / plan_review_failed_route_closed`; no
correction files may then be created. A correction validation failure publishes
`blocked / correction_validation_failed_route_closed` and preserves any
reviewable candidate bytes. A corrected-candidate review finding publishes
`blocked / candidate_review_failed_route_closed`; it never triggers an
automatic successor.

Any predecessor hash drift, byte change outside the declared leaf, result
binding mismatch, extra path, external side effect, retry, or review count
other than `0/0/0` stops this slice. The corrected candidate, even if accepted,
can only preserve the existing preexecution `unknown`; it cannot turn the
invocation into a runtime pass or authorize BP05.

## Closeout

The independent exact result review passed with `0 blocker / 0 major / 0
minor`. The correction is accepted as a mechanical preexecution result
correction only; the original invocation and predecessor runtime files remain
immutable, no retry occurred, and no Apple Container or other external command
was run. This slice has no remaining user-visible steps.
