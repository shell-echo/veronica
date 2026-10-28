# TF00 F5 T6 baseline successor correction

- 状态：`blocked`
- 阶段：`plan_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-plan-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=1/2/1; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`
- 独立 P0 plan review=`1 blocker / 2 major / 1 minor`；route 已关闭，P1/P2均未开始。
- 这是 failed [T6 baseline successor](TF00_F5_T6_BASELINE_SUCCESSOR.md) 之后由 owner 显式授权的 distinct
  correction。它一次性修正该计划的两个 blocker；旧计划保持 immutable rejected history。

## P0 review result

- Blocker：P1 对 unexpected path、不可删除对象或 no-Git export cleanup failure 没有可发布的 residue/unprovable
  终态，因此 failure reducer 仍不 total。
- Major：P1 把 unit/current/no-Git/diff validation failure 的六文件 candidate 删除，违反停止时保留可审查 diff
  的仓库规则。
- Major：`stale-token-after-renew` 没有像 reconnect negatives 一样强制 `adapter_rejected=true` 与
  `cli_ledger_delta=0`，不能机器证明旧 token 在 protected external action 前被拒绝。
- Minor：review counts 声称只允许三整数，却未声明 pending sentinel 例外。
- reviewer 未执行或import原F1 verifier/tests/environment probe，未运行或探测任何sandbox candidate，未访问网络，
  exact四文件无drift；r24 verifier与`git diff --check`通过。

## 目标与 correction boundary

本切片只建立可由后继 F5 消费的 T6-only baseline successor，不创建或运行 sandbox technical candidate。
它保留原 F1 六文件、T1-T5/T7 mapping、F2/F3 结果与全部历史运行不变，只替代后继 T6 的 family set、
required fixtures 与 `RunOutcome -> CandidateDisposition -> HypothesisDisposition` reducer。

两个 correction 必须同时闭合：

1. 不调用原 F1 verifier、`environment_probe.py`、任何 F1 test 或任何可能执行候选 CLI 的入口。新 verifier
   只用 Python standard-library 文件 API 与 `hashlib` 校验六个 immutable F1 文件的 regular-file、exact bytes
   SHA-256 及冻结的 T1-T5/T7 constants；不 import、compile、exec 或 subprocess 它们。
2. 预先冻结计划审查、materialization/validation、baseline candidate 审查的全部成功与失败 tuple、token、
   detail field、counts domain、授权终态和剩余步骤。publisher 只替换已列出的完整状态，不补写或推测字段。

## 适用输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md)、failed
  [F5 readiness](TF00_F5_SANDBOX_LIFECYCLE_READINESS.md) 与 failed
  [T6 baseline successor](TF00_F5_T6_BASELINE_SUCCESSOR.md)。
- accepted BP04 r24：revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，
  AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- immutable F1 baseline exact SHA-256 mapping：

| Relative path under `feasibility/tf00/` | SHA-256 |
|---|---|
| `README.md` | `09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303` |
| `CANDIDATES.md` | `fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4` |
| `environment_probe.py` | `cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca` |
| `runner.py` | `94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323` |
| `verify_baseline.py` | `bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4` |
| `tests/test_baseline.py` | `7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6` |

## Scope、Non-goals 与 ownership

计划审查阶段唯一 writable paths：

- `plans/TF00_F5_T6_BASELINE_SUCCESSOR_CORRECTION.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

计划审查通过后才授权单一 writer 创建以下恰六个文件：

- `feasibility/tf00/f5_baseline_r2/README.md`
- `feasibility/tf00/f5_baseline_r2/CANDIDATES.md`
- `feasibility/tf00/f5_baseline_r2/LOCKS.json`
- `feasibility/tf00/f5_baseline_r2/t6_reducer.py`
- `feasibility/tf00/f5_baseline_r2/verify_t6_baseline.py`
- `feasibility/tf00/f5_baseline_r2/tests/test_t6_reducer.py`

不得修改、import、compile 或执行原 F1 六文件。不得创建 `feasibility/tf00/f5/**`，不得调用或探测 Docker、
Apple container、BoxLite、sandbox、container、VM 或 daemon，不得访问网络、安装/更新/下载/重tag artifact、
读取 credential、提权或修改宿主配置。不得形成 T6 run/result/disposition、Application 选型、依赖锁、
Blueprint/Contract/Gate/Evidence 或成熟度结论。其余已有修改和 untracked assets 只读。

允许的执行入口仅为：Python standard-library 运行新六文件中的 tests/verifier、accepted r24 verifier、
`git diff --check`、Git status/diff/path inspection 及文件 SHA-256。accepted r24 verifier 已被既有审查证明不会
调用 sandbox candidate；原 F1 verifier 明确不在 allowlist。

## T6 baseline r2

exact families 为 `apple-container`、`boxlite`、`docker-desktop`、`t6-reference-harness`。前三者是 mature
slots，pass eligibility=`any`；reference 是 mandatory comparison，必须 pass 但不能单独使 T6 pass。不可用的
mature family 仍必须由后继 dispatch 为其 exact candidate 生成三次 `unknown/candidate-unavailable`，不得隐藏。

exact fixtures 为：

- `expected-absent-race`
- `stale-token-after-renew`
- `wall-clock-jump-observation-only`
- `renew-expire-cas`
- `controller-crash-authorized-reconnect`
- `unauthorized-reconnect`
- `wrong-subject-reconnect`
- `wrong-scope-reconnect`
- `stale-token-reconnect`
- `destroy-timeout-unknown`
- `filesystem-scope`
- `network-scope`
- `credential-scope`
- `destroy-cleanup-proof`

后继 dispatch 必须冻结每个 family 的 exact candidate set。每个 candidate 恰有 run indexes `0,1,2`；每次 run
包含 exact fixtures、唯一 run ID、observation Digest、cleanup state 与对四个 negative reconnect fixtures 的
`adapter_rejected=true`、`cli_ledger_delta=0`。missing/duplicate/extra family、candidate、run、fixture 或字段是
validation error，不产生有利结论。

`RunOutcome`：全部 fixture 满足精确期望且 cleanup=`succeeded` 才是 `pass`；精确重现 r24 三项 T6 veto之一
`stale-token-operates|cleanup-not-proven|reconnect-authorization-bypass` 且 observation 足以支持时是 `fail`；
unavailable、deadline、关键观测缺失、不稳定、cleanup=`failed|unknown` 或其他情况都是 `unknown`。
`destroy-timeout-unknown` 的预期是 result 保持 unknown 且 resource 不被视为 absent；满足该预期的 fixture 可 pass，
但最终实际 cleanup 仍必须 independently `succeeded` 才能使整次 run pass。

`CandidateDisposition`：同一 candidate 三次均 pass 才是 `pass`；三次均 fail 且 exact veto code 相同才是
`excluded`；其余均 `unknown`。`HypothesisDisposition(T6)`：至少一个 mature family candidate pass 且 reference
candidate pass 才是 `pass`；四个 families 的全部 frozen candidates 均 excluded、共享同一 exact veto code，且
reference重现同一 code并有独立 architecture confirmation 才是 `fail`；其余均 `unknown`。reference-only pass、
单候选 excluded、mixed code、candidate matrix未冻结或不精确都不能形成 pass/fail。

## 完整 phase state machine

review counts 的唯一格式为 `<blocker>/<major>/<minor>`，三项均为十进制非负整数；`0/0/0` 只进入成功分支，
任一非零值只进入相应 failure 分支。四份 current reader 每次必须包含同一完整 tuple 与 detail 各恰一次。

### P0 plan review

P0 pass 完整状态：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, in_progress, baseline_materialization_authorized, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-baseline-materialization-authorized-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=granted-six-exact-paths; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=open-baseline-materialization; RemainingUserVisibleSteps=4; NoAutomaticCorrection=true`

P0 failure 完整 tuple（`<counts>`替换为 reviewer 返回的 exact 非零 counts）：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, blocked, plan_review_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-plan-review-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts=<counts>; BaselineCandidateState=not-created; BaselineValidationState=not-run; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=not-granted; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

### P1 materialization、validation 与 review pending

任一写入或 validation failure 时，删除已创建的 `f5_baseline_r2` allowlist regular files与空目录；不得跟随
symlink。只有 absence 重验成功才发布下列终态；`<code>` 必须为
`materialization-io-failed|unexpected-path|static-f1-binding-failed|r24-verification-failed|text-or-secret-check-failed|unit-test-failed|current-verifier-failed|no-git-verifier-failed|diff-check-failed`：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, blocked, baseline_validation_failed_route_closed, four-path-ProjectControl}; token=f5-t6-baseline-successor-correction-baseline-validation-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=removed-after-failure; BaselineValidationState=failed; BaselineValidationFailureCode=<code>; BaselineCandidateReviewState=not-run; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

validation 全部通过后，在发出 review 请求前发布完整 pending 状态：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, in_progress, baseline_candidate_review_pending, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-baseline-candidate-review-pending-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=frozen; BaselineValidationState=passed; BaselineCandidateReviewState=pending; BaselineCandidateReviewCounts=pending; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=open-baseline-candidate-review; RemainingUserVisibleSteps=4; NoAutomaticCorrection=true`

### P2 baseline candidate review

P2 pass 完整终态：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, accepted, t6-baseline-r2-accepted, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-accepted-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=accepted; BaselineValidationState=passed; BaselineCandidateReviewState=passed; BaselineCandidateReviewCounts=0/0/0; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=f5-t6-baseline-r2; RouteDisposition=accepted-baseline-only; RemainingUserVisibleSteps=3; NoAutomaticCorrection=true`

P2 failure 完整终态（`<counts>`替换为 reviewer exact 非零 counts）：

`CurrentF5T6BaselineSuccessorCorrection={f5-t6-baseline-successor-correction, blocked, baseline_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-baseline}; token=f5-t6-baseline-successor-correction-baseline-candidate-review-failed-route-closed-v1`

`CorrectionInput=owner-explicit-resolution-of-two-plan-blockers; PlanCandidateState=accepted; PlanReviewState=passed; PlanReviewCounts=0/0/0; BaselineCandidateState=rejected; BaselineValidationState=passed; BaselineCandidateReviewState=failed; BaselineCandidateReviewCounts=<counts>; BaselineWriteAuthorization=consumed; SandboxTechnicalWriteAuthorization=not-granted; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; CurrentT6Baseline=none; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

P2 failure 保留 frozen six-file candidate 作为 rejected review evidence，不得原位修复。任一 transition publication
后必须重验四 reader exact tuple/detail counts；不一致立即停止，不进入下一 phase。

## Baseline file requirements 与验证

- `LOCKS.json` 必须 strict JSON、exact-key、无重复key，绑定本计划identity、r24 tuple、六个F1 SHA、T6 families/
  roles/pass rule、fixtures、veto codes、exact three-run rule与六文件inventory；不能自含自身 Digest。
- `t6_reducer.py` 只使用 standard library，自包含 enums、strict dataclasses/validation、run/candidate/T6 reducer
  与 canonical summary；不 import F1 或任何外部 package，不执行 I/O、subprocess 或 environment probe。
- tests 必须覆盖 exact three runs、missing/duplicate/extra family/candidate/run/fixture、invalid scalar/bool、
  negative reconnect no-CLI fields、cleanup unknown、reference-only pass、mature+reference pass、single exclusion、
  all-family same-veto + confirmation、mixed veto、unfrozen matrix与canonical ordering。
- verifier 只使用 standard-library file/stat/hash/json/importlib；拒绝 symlink/non-regular/extra/missing path、错误
  UTF-8/LF、secret-like bytes、LOCKS drift、F1 hash drift、r24 tuple drift与constants drift。它可以 import新
  `t6_reducer.py` 并在当前进程调用其pure validation；不得 import/compile/exec 原 F1 文件、调用 subprocess、
  读取environment或发现/执行任意CLI。
- 执行 current tests/verifier，再复制 repository 到不含 `.git` 的 temporary export，执行同样tests/verifier；
  temporary export 只包含 tracked/current workspace bytes，结束删除并证明 absent。该复制不得读取credential、
  跟随symlink或复制 `.git`、`.f4-research-capture-parent` 与无关 untracked assets。
- 运行 accepted r24 verifier、`git diff --check`、exact allowlist/current-reader计数、regular-file/text/secret检查；
  不运行原F1 verifier/tests。独立 reviewer 对 exact四 reader+六 baseline files 的SHA mapping给出`0/0/0`。

## 停止条件、Rollback、偏差与剩余风险

任一输入/HEAD/allowlist漂移、validation/review finding、需要扩大路径或执行边界、状态publication不一致即按上面
完整失败分支停止。计划审查finding不创建baseline；P1失败按规则移除incomplete baseline；P2 review finding保留
frozen rejected candidate。不得自动修正、重试、追加successor或继续 sandbox work。

未提交ProjectControl变更只在本计划allowlist内回滚；已创建baseline只按P1失败规则删除。未来若经owner明确授权
提交，回滚使用新Commit，不改写共享历史。本计划不授权commit、push、PR、部署或外部发布。

static F1 hash binding证明 predecessor bytes未漂移，但不会重新证明F1当时的host observation；这正是避免候选CLI
执行的边界。baseline accepted也只证明T6 reducer/fixture输入可派发，不证明Docker/Apple container/BoxLite许可、
安全、供应链、可用性、隔离或cleanup。后续仍固定三步：technical candidate+pre-execution review、唯一bounded
experiment、exact result review/publication。
