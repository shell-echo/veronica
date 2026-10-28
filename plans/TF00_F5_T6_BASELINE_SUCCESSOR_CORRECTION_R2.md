# TF00 F5 T6 baseline successor correction R2

- 状态：`blocked`
- 阶段：`plan_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-r2-plan-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=0/1/0; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineArtifactState=absent; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=ProjectControl-only; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`
- 独立P0 plan review=`0 blocker / 1 major / 0 minor`；route已关闭，P1/P2未开始。
- failed [R1 correction](TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION.md) 保持 immutable rejected history；本计划
  是 owner 显式授权的 distinct successor，不原位修正 R1。

## P0 review result

唯一Major：五项negative fixture的CLI invocation counters只声明为`int`，未限定非负；`-1 == -1`可伪造
no-CLI pass。R1的external scratch、失败diff保留、五negative覆盖与counts sentinel均已闭合，其他P0/P1/P2
状态与T6 reducer未发现finding。reviewer未执行或import原F1、未调用sandbox candidate、未访问网络；四文件
无drift，r24 verifier与`git diff --check`通过。

## 目标与四项闭合

本切片只建立后继 F5 可消费的 T6-only baseline。它不创建或运行 sandbox technical candidate。

1. **无外部 scratch**：删除 R1 的 temporary no-Git export。新 verifier 提供同一 pure
   `verify_projection(mapping[str, bytes])` 入口，tests 在内存 mapping 上证明不依赖 Git；不创建需要清理的
   repository 外路径。`ExternalScratchState` 在本切片所有状态固定为 `not-created`。
2. **保留失败证据**：P1 写入开始后，任何 materialization、path、text、secret、binding、test、current verifier、
   in-memory projection、r24 或 diff failure 均保留当时所有创建/异常路径，不删除、不覆盖、不跟随 symlink，
   并发布 rejected-preserved 终态。
3. **五项 pre-CLI 拒绝证明**：`stale-token-after-renew` 以及四个 reconnect negatives 均强制
   `adapter_rejected=true` 且 `cli_invocations_before == cli_invocations_after`；否则 run validation error。
4. **counts totality**：review counts 类型精确为 sentinel `pending` 或 `<B>/<M>/<m>`；B/M/m均为十进制非负整数。
   `0/0/0` 只用于通过，至少一项非零只用于失败。

## 适用输入与静态 predecessor binding

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md)、failed
  [F5 readiness](TF00_F5_SANDBOX_LIFECYCLE_READINESS.md)、failed
  [baseline successor](TF00_F5_T6_BASELINE_SUCCESSOR.md) 与 failed
  [R1 correction](TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION.md)。
- accepted BP04 r24 tuple：revision=`veronica-blueprint-kernel-v1-revision-0024`；Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`；record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- immutable F1 exact SHA-256：`README.md=09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303`；
  `CANDIDATES.md=fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4`；
  `environment_probe.py=cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca`；
  `runner.py=94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323`；
  `verify_baseline.py=bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4`；
  `tests/test_baseline.py=7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6`。

新 verifier 只以 file/stat/read/hash 检查上述六个 predecessor；不 import、compile、exec 或 subprocess 原F1。
它还从 `runner.py` bytes 检查 T1-T5/T7 exact family/pass-rule literals仍存在，从而证明未受本T6 successor影响；
不重新探测或声明F1 host observation。

## Scope、ownership 与 execution boundary

P0 writable paths 恰为：

- `plans/TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION_R2.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

P0 exact `0/0/0` 后才授权创建以下恰六个 P1 paths：

- `feasibility/tf00/f5_baseline_r3/README.md`
- `feasibility/tf00/f5_baseline_r3/CANDIDATES.md`
- `feasibility/tf00/f5_baseline_r3/LOCKS.json`
- `feasibility/tf00/f5_baseline_r3/t6_reducer.py`
- `feasibility/tf00/f5_baseline_r3/verify_t6_baseline.py`
- `feasibility/tf00/f5_baseline_r3/tests/test_t6_reducer.py`

不修改原F1六文件或任何旧计划/technical candidate。不得创建 `feasibility/tf00/f5/**` 或外部scratch，不得
调用/探测 Docker、Apple container、BoxLite、sandbox、container、VM、daemon，不访问网络，不安装/下载/更新，
不读取credential、不提权、不修改宿主配置。允许执行的只有新六文件 standard-library tests/verifier、accepted
r24 verifier、Git status/diff/check与Python `hashlib` file hashing；明确禁止原F1 verifier/tests/environment probe。

## T6 baseline r3

exact families=`apple-container|boxlite|docker-desktop|t6-reference-harness`；前三者为mature slots，pass mode=`any`；
reference为mandatory comparison，必须pass但不能单独使T6 pass。后继dispatch冻结每个family的exact non-empty
candidate IDs；实际candidate集合必须与其相等。unavailable candidate仍生成indexes `0,1,2`的unknown records，
不得隐藏。

exact fixtures：`expected-absent-race`、`stale-token-after-renew`、`wall-clock-jump-observation-only`、
`renew-expire-cas`、`controller-crash-authorized-reconnect`、`unauthorized-reconnect`、
`wrong-subject-reconnect`、`wrong-scope-reconnect`、`stale-token-reconnect`、`destroy-timeout-unknown`、
`filesystem-scope`、`network-scope`、`credential-scope`、`destroy-cleanup-proof`。

每个run恰有全部14项FixtureRecord。每项包含fixture ID、`pass|fail|unknown`、failure code或null、observation
Digest，以及 `adapter_rejected`、`cli_invocations_before`、`cli_invocations_after` 三个 nullable typed fields。
五项negative pre-CLI fixtures=`stale-token-after-renew|unauthorized-reconnect|wrong-subject-reconnect|wrong-scope-reconnect|stale-token-reconnect`：
candidate available时三字段必须为`bool,int,int`；fixture pass要求`adapter_rejected=true`且before==after；fixture
fail要求`adapter_rejected=false`、after>before并使用对应exact veto code；fixture unknown保留观察到的bool/counters但
不能支持run pass/fail。candidate unavailable时必须为`null,0,0`且fixture outcome=`unknown`、failure code=
`candidate-unavailable`。其他fixtures三字段必须均为null，防止伪造无关no-CLI证明。

RunRecord另含hypothesis/family/candidate/run identity、index、candidate_available、cleanup=`succeeded|failed|unknown`
及run observation Digest。available run只有全部fixtures pass且cleanup succeeded才pass；三项r24 exact veto
`stale-token-operates|cleanup-not-proven|reconnect-authorization-bypass`之一被完整观测时可fail；其他为unknown。
unavailable run固定unknown/candidate-unavailable。`destroy-timeout-unknown` pass表示已观测timeout后result仍unknown且
resource未被当作absent；run最终pass仍要求后续cleanup succeeded。

CandidateRecord恰有indexes 0/1/2、unique run IDs与同一identity；三run全pass=>pass，三run全fail且同一veto=>
excluded，其他=>unknown。T6 exact candidate matrix冻结且四families全出现；任一mature candidate pass且reference
candidate pass=>T6 pass；全部frozen candidates excluded并共享同一veto、reference重现该veto且independent
architecture confirmation=>T6 fail；其他=>unknown。missing/extra/duplicate或unfrozen matrix直接validation error，
不产生disposition。

## 完整 phase machine

以下 `<counts>` 只能替换为合法非零counts；`<failure-code>` 与 `<artifact-state>` 只能取对应列出的enum值。
四current readers每次必须发布同一完整tuple/detail，各current位置恰一次。

### P0 plan review

Pass tuple/detail：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, in_progress, baseline_materialization_authorized, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-r2-baseline-materialization-authorized-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineArtifactState=absent; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=granted-six-exact-paths; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=ProjectControl-only; RouteDisposition=open-baseline-materialization; RemainingUserVisibleSteps=4; NoAutomaticCorrection=true`

Failure tuple/detail：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-r2-plan-review-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=<counts>; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineArtifactState=absent; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=ProjectControl-only; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

### P1 materialization and validation

所有P1 failure共用下列完整状态；不删除任何P1 path。`<failure-code>`精确为
`materialization-io-failed|unexpected-path|static-f1-binding-failed|r24-verification-failed|text-or-secret-check-failed|unit-test-failed|current-verifier-failed|in-memory-projection-failed|diff-check-failed`。
`<artifact-state>`精确为`partial-preserved|exact-six-preserved|unexpected-path-preserved`。failure publisher机械替换
两个enum placeholder：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, blocked, baseline_validation_failed_route_closed, four-path-ProjectControl-plus-preserved-baseline}; token=f5-t6-baseline-successor-correction-r2-baseline-validation-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=rejected-preserved; BaselineValidationState=failed; BaselineValidationFailureCode=<failure-code>; BaselineArtifactState=<artifact-state>; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

validation全通过后发布review-pending：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, in_progress, baseline_candidate_review_pending, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-r2-baseline-candidate-review-pending-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=frozen; BaselineValidationState=passed; BaselineArtifactState=exact-six-frozen; BaselineCandidateReviewState=pending; BaselineCandidateReviewCounts=pending; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=open-baseline-candidate-review; RemainingUserVisibleSteps=4; NoAutomaticCorrection=true`

### P2 baseline candidate review

Pass终态：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, accepted, t6-baseline-r3-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-r2-accepted-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=accepted; BaselineValidationState=passed; BaselineArtifactState=exact-six-frozen; BaselineCandidateReviewState=passed; BaselineCandidateReviewCounts=0/0/0; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=f5-t6-baseline-r3; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=accepted-baseline-only; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`

Failure终态：

`CurrentF5T6BaselineSuccessorCorrectionR2={f5-t6-baseline-successor-correction-r2, blocked, baseline_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-r2-baseline-candidate-review-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-r1-findings; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=rejected-preserved; BaselineValidationState=passed; BaselineArtifactState=exact-six-frozen; BaselineCandidateReviewState=failed; BaselineCandidateReviewCounts=<counts>; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; ExternalScratchState=not-created; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Six-file validation contract

- `LOCKS.json` strict/exact-key、duplicate-key rejected；绑定plan identity、r24 tuple、F1 hashes、T6 constants与
  exact six-file relative inventory，不含自身Digest。
- `t6_reducer.py` self-contained、pure standard library、no I/O/subprocess/environment；实现strict typed records、
  exact matrix validation、两层reducer与canonical summary。
- tests至少覆盖：three-run exactness；missing/extra/duplicate family/candidate/run/fixture；wrong scalar/bool；available/
  unavailable negative fixture fields；五项no-CLI invariants；cleanup unknown；reference-only；mature+reference pass；
  single exclusion；all candidates same veto+confirmation；mixed veto；unfrozen matrix；canonical ordering。
- `verify_t6_baseline.py`只用stat/read/hash/json/importlib加载新reducer；拒绝symlink/non-regular、missing/extra、
  UTF-8/LF、secret-like、LOCKS/F1/r24/constants drift。`verify_projection`只消费caller提供的exact byte mapping，
  执行同一content/LOCKS/constants checks，不访问filesystem/Git/environment；tests对positive及missing/extra/tampered
  projection调用该入口。这是本切片的no-Git proof，不创建temp export。
- 运行新tests、current verifier、in-memory projection tests、accepted r24 verifier、`git diff --check`、current-reader
  exact state检查和Python hashlib manifest。`PYTHONDONTWRITEBYTECODE=1`；不得运行F1 verifier/tests。
- independent reviewer审查exact四reader+六baseline SHA mapping；只允许read/hash/tests/verifiers，不运行sandbox。

## 停止、Rollback、偏差与剩余风险

输入/HEAD/allowlist漂移、任一validation/review failure、需要扩大路径或执行边界、current publication不一致即按
完整状态停止。P0不通过不创建baseline；P1/P2不通过保留reviewable diff。不得自动修正、重试或追加successor。

未提交ProjectControl回滚只限本计划四路径；P1开始后失败候选不得删除。未来owner明确授权提交前不commit；
不push/PR/deploy/publish。static F1 binding不重新证明旧host observation。baseline accepted只证明reducer/fixture
输入可派发，不证明sandbox、license、安全、供应链、可用性或T6 disposition。通过后仍固定三步：technical
candidate+pre-execution review、唯一bounded experiment、exact result review/publication。
