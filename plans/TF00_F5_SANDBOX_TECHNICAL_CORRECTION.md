# TF00 F5 sandbox technical correction r2

- 状态：`blocked`
- 阶段：`correction_candidate_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5SandboxTechnicalCorrection={f5-sandbox-technical-correction-r2, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r2-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-authorized-resolution-of-1-blocker-3-major; PredecessorCandidate=f5-sandbox-technical-candidate-v1-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=44-tests-plus-current-pure-runtime-projection-baseline-r24-predecessor-six-diff; CandidateReviewState=failed; CandidateReviewCounts=1/1/0; CorrectionLocksSHA256=sha256:e35b01723bd277b15b340af7cb6ad985fd422a45e23ef4e422d54e0ed6a84762; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=three-test-residues-removed-after-failed-review; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与固定路线

本切片是 owner 在前序 exact review=`1 blocker / 3 major / 0 minor` 后授权的独立 correction。它在新 namespace
一次性完成计划、六文件 r2 technical candidate、纯离线验证和一次 independent exact review。前序
`feasibility/tf00/f5/**` 六个 reviewed files 保持字节不变且继续为 rejected history。

本步骤通过后只剩两步：一次 bounded experiment，以及一次 exact result review/publication。本步骤不运行 Docker、
Apple container、BoxLite、sandbox/VM/daemon，不创建 runtime outputs，不安装、下载或提交。离线 cleanup tests 只创建并
删除 task-named system-temp fixtures；冻结时 external scratch 必须为空。

## 输入与 Ownership

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、
  [TF00 主计划](TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md)、accepted
  [T6 baseline](TF00_F5_T6_BASELINE_DELIVERY.md)、rejected
  [technical predecessor](TF00_F5_SANDBOX_TECHNICAL_CANDIDATE.md)。
- accepted baseline trust anchor=
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`；前序 technical trust anchor=
  `sha256:5ea55529982a31a4c3a539ff72a8272434e77191af4b685ef2ce771413554727`。
- accepted r24 tuple与所有 dependency/candidate/source locks 继承前序精确值；r2 不改变 family matrix、candidate IDs、
  Docker/Alpine/Python identity、isolation flags、license confirmation boundary或 reducer。

ProjectControl writable paths 恰为本计划、TF00 主计划、`plans/README.md`、`STATUS.md`。technical writable paths恰为：

- `feasibility/tf00/f5_r2/README.md`
- `feasibility/tf00/f5_r2/LOCKS.json`
- `feasibility/tf00/f5_r2/reference_harness.py`
- `feasibility/tf00/f5_r2/run_f5.py`
- `feasibility/tf00/f5_r2/verify_candidate.py`
- `feasibility/tf00/f5_r2/tests/test_f5.py`

`feasibility/tf00/f5_r2/F5_OBSERVATION.json`、`F5_RESULT.json` 必须保持不存在。其余路径只读。

## 四项闭合要求

1. `destroy-timeout-unknown`：reference 必须通过显式 destroy state machine 建模 pending operation、monotonic deadline、
   timeout observation、cleanup=`unknown` 与 identity reuse blocked；mature Docker run 必须实际运行一个独立、无 Docker
   副作用的 bounded sleeping child，观察真实 subprocess timeout，再把该 observation 输入同一 model。不得把布尔
   常量直接写成 pass；真实 task container仍必须随后完成 succeeded cleanup。
2. emergency cleanup：outer supervisor 对 worker的正常返回、timeout、output overflow、pipe/reap error及任意 exception
   都进入同一个 finally cleanup path；120 秒 reserve 不可由 experiment消费。exact task-owned container reconciliation、
   bounded scratch-removal child、absence复核和最小 residue evidence共享该 cleanup deadline。不得有无 deadline 的
   `rmtree` 或异常直返。
3. stream hard cap：stdout/stderr 使用 selector/nonblocking增量读取；每流最多保存 65,536 bytes，读到第 65,537 byte
   即在当前 subprocess hard deadline内 TERM/KILL/reap。继续 drain/discard 只为避免 pipe deadlock，不再增长内存；
   `CommandResult` 与 ledger 显式记录 `output_exceeded`。离线测试必须覆盖持续噪声 child 与持 pipe descendant。
4. publication：本计划在发审前写死通过和失败的 exact tuple/token/detail/counts placement；任一 finding 机械关闭路线，
   保留 candidate、禁止 invocation，remaining=0。通过只授予下一步一次 invocation，remaining=2。

## 保留的安全与结果边界

r2 继续要求五个 negative fixtures 在 adapter pre-CLI 拒绝且 ledger before==after；create child `os._exit(73)` 后由
fresh recovery child验证 durable subject/scope/generation/token digest与 exact Docker ID/name/labels；三次 run、只读
rootfs、network none、cap drop、no-new-privileges、CPU/memory/PID/tmpfs、三项 task-owned mounts与 synthetic credential
digest-only evidence不变。foreign resource只要 ownership cross-match不完整就不得删除。

supervisor 必须先完成 container cleanup 与 bounded scratch cleanup 尝试，再构造 publication。若任一 cleanup
failed/unknown，result只能是 unknown并记录最小 residue ledger；raw observation必须由 verifier使用 accepted reducer
重放，result仍是`candidate-awaiting-independent-result-review`，不能自行成为 current T6。

## 验证、审查与终态

冻结前运行 r2 tests、current/pure/runtime projection verifier、accepted baseline verifier、r24 accepted-consumption、
predecessor-six hash preservation、runtime output/cache absence与 `git diff --check`。所有 Python 使用锁定 Xcode Python
及 `PYTHONDONTWRITEBYTECODE=1`，不得调用 top-level supervisor、worker、create/recover child 或 Docker；tests 只可在
自身 synthetic task-named temporary directory 上调用 bounded scratch-cleanup child。

冻结四 current readers + 六 r2 files 后，未参与修改者只读复算 exact manifest并审查四项 finding、继承边界和
license/security/supply-chain/upgrade/exit；只做一次 final candidate review，不从 finding 自动派生后继。

发审前锁定以下两条机械发布规则。pass rule 已是完整 exact 值；failure rule 的 `B/M/m` 不是自由占位符，严格表示本次
reviewer 返回的 blocker/major/minor 三个非负整数，且至少一个非零。publisher 只能原样代入这三个 review outputs：

- pass tuple/detail：`CurrentF5SandboxTechnicalCorrection={f5-sandbox-technical-correction-r2, accepted, correction-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r2-preexecution-accepted-v1`；
  `CorrectionInput=owner-authorized-resolution-of-1-blocker-3-major; PredecessorCandidate=f5-sandbox-technical-candidate-v1-rejected-preserved; CorrectionCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=44-tests-plus-current-pure-runtime-projection-baseline-r24-predecessor-six-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:e35b01723bd277b15b340af7cb6ad985fd422a45e23ef4e422d54e0ed6a84762; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-offline-tests; ReviewableDiffState=preserved; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`
- failure tuple/detail：`CurrentF5SandboxTechnicalCorrection={f5-sandbox-technical-correction-r2, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r2-review-failed-route-closed-v1`；
  `CorrectionInput=owner-authorized-resolution-of-1-blocker-3-major; PredecessorCandidate=f5-sandbox-technical-candidate-v1-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=44-tests-plus-current-pure-runtime-projection-baseline-r24-predecessor-six-diff; CandidateReviewState=failed; CandidateReviewCounts=1/1/0; CorrectionLocksSHA256=sha256:e35b01723bd277b15b340af7cb6ad985fd422a45e23ef4e422d54e0ed6a84762; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=official-read-only-sources-consumed; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=three-test-residues-removed-after-failed-review; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

本次 independent exact review=`1 blocker / 1 major / 0 minor`，已机械应用 failure rule。Blocker：冻结时仍存在三个
owner-owned exact-prefix test scratch directories，`absent-after-offline-tests` 声明不成立；review 后已按 exact run-id/name
清除并复核无同前缀残留。Major：`ProcessRunner` 在 selector/register/read/pipe 异常时只关闭 selector，未保证已经启动的
process 完成 TERM/KILL/reap；supervisor 随后可能与仍活动的 worker 并发 cleanup，使 absence proof 失效。六个 r2 technical
files 保持 review manifest 字节不变，禁止 invocation；本路线关闭且不自动创建 correction。

## 停止、Rollback 与剩余风险

输入/allowlist/identity drift、需要安装/升级/提权/daemon设置变化、真实credential、外部workload网络、license确认缺失、
deadline/cleanup或evidence不完整时停止。失败保留 r2 frozen diff，不运行；未提交 rollback只删除本切片增量，绝不
触碰前序 rejected candidate或用户其他修改。无 commit/push/PR/deploy 授权。

r2 未通过且不得运行。即使未来独立 successor 闭合上述 finding，shared Docker daemon/VM、未证明ECI、旧Python、版本
滞后、license适用性、hostile workload与production隔离仍需单独处理。
