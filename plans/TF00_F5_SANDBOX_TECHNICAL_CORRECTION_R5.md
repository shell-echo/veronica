# TF00 F5 sandbox technical correction r5

- 状态：`blocked`
- 阶段：`correction_candidate_review_failed_route_closed`
- 日期：2026-09-18
- 当前状态：
  `CurrentF5SandboxTechnicalCorrectionR5={f5-sandbox-technical-correction-r5, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r5-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-authorized-resolution-of-r4-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r4-rejected-preserved; DependencyDriftDisposition=apple-container-present-unqualified-locked-no-invocation; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=70-tests-plus-current-pure-runtime-projection-baseline-r24-r4-six-reap-ledger-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/1/0; CorrectionLocksSHA256=sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-70-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与固定路线

owner 在 r4 independent exact review=`0 blocker / 1 major / 0 minor`并关闭后，授权独立 r5 correction。本切片在新
namespace 一次性完成计划、六文件 r5 technical candidate、纯离线验证和一次 independent exact review。r4 六个
reviewed technical files保持字节不变。通过后只剩一次 bounded experiment与一次 exact result review/publication；
失败则本路线关闭、remaining=`0`，不自动创建 correction。

本步骤不调用 Docker、Apple container、BoxLite、sandbox/VM/daemon或network，不生成runtime outputs，不安装、下载、
提交或发布。离线tests只可创建synthetic task-owned temporary fixtures，并在测试结束前清理。

首次current verifier于2026-09-18发现原本冻结为absent的`/usr/local/bin/container`已是regular Apple-signed Mach-O，故旧
`apple-container-unavailable-local-v1`事实无效。依照输入漂移停止条件，technical写入先停止并在本计划内收窄修订：r5以
本地bytes、size与code-signing identity锁定`apple-container-present-unqualified-local-v1`，但不执行该CLI、不探测daemon、
不把“binary present”提升为可运行或合格结论；bounded experiment仍只允许Docker candidate执行，Apple Container继续输出
三项显式`unknown/candidate-unavailable`。这项事实修正不增加用户可见步骤，也不改变r5的process-topology修正目标。

## 输入与 Ownership

- execution baseline：detached HEAD `7098a3ce14478f21868ca61da6a27aab78a12cee`；实际修改开始前已核对三棵树与既有用户工作。
- accepted baseline：`f5-t6-baseline-v1`，locks=
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。
- rejected r4 predecessor：`f5-sandbox-technical-candidate-r4`，locks=
  `sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146`；其六文件exact hashes必须由r5 locks与verifier绑定。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。

ProjectControl writable paths恰为本计划、TF00主计划、`plans/README.md`、`STATUS.md`。technical writable paths恰为：

- `feasibility/tf00/f5_r5/README.md`
- `feasibility/tf00/f5_r5/LOCKS.json`
- `feasibility/tf00/f5_r5/reference_harness.py`
- `feasibility/tf00/f5_r5/run_f5.py`
- `feasibility/tf00/f5_r5/verify_candidate.py`
- `feasibility/tf00/f5_r5/tests/test_f5.py`

`feasibility/tf00/f5_r5/F5_OBSERVATION.json`与`F5_RESULT.json`必须保持不存在。其余路径只读。

## 闭合要求

1. **all-group reap gate**：每个独立`ProcessRunner` group的typed unreaped failure都必须先在所属层使用同一exact PID/group
   mode做bounded emergency reap。absence已证明时才可降为明确的process-outcome-unknown；emergency仍失败时必须保留typed
   identity并越过所有generic catch，不得开始同层resource cleanup。
2. **worker-to-supervisor identity transfer**：worker仍无法reap的exact identity必须通过scratch内atomic、closed-schema、
   run-id/technical-id bound record和专用exit code传给supervisor。record发布失败使用另一个专用exit code；supervisor遇到
   缺失、额外、格式错误或identity不一致时禁止container cleanup、scratch cleanup与runtime publication。合法record必须
   在outer worker group已absent后由supervisor再次reap；只有成功才可进入reconciliation。
3. **catch matrix closure**：`docker_run`的body与normal cleanup、`supervisor_cleanup`、bounded scratch cleanup及top-level
   supervisor分别区分typed unreaped、absence-proven outcome-unknown与普通异常。typed failure不得被转成type string后继续；
   container/scratch cleanup阶段若仍返回typed failure，即使最终second-chance reap成功也停止后续cleanup/publication，避免
   使用未知操作结果继续派生终态。

r5继承r4已闭合的zero-gap post-`Popen` ownership、outer worker gate、test scratch收敛、destroy-timeout真实observation、
65,536-byte执行时stream cap、完整publication、baseline/r24/predecessor binding、五项pre-CLI authority、fresh recovery、
container ownership、isolation与synthetic credential边界。除上述已记录的Apple Container本地存在性漂移外，不得改变
candidate matrix、dependency identity、reducer、license gate或一次性invocation边界。

## 验证、审查与终态

冻结前运行r5 tests、current/pure/runtime projection verifier、accepted baseline tests/verifier、r24 accepted-consumption、
r4 six preservation、runtime/cache absence、scratch residue scan与`git diff --check`。tests至少覆盖DockerCli、docker_run body/
cleanup、worker record success/failure、supervisor valid/invalid/missing record、container cleanup typed failure与scratch cleanup
typed failure的exact顺序及零副作用断言。所有Python使用锁定Xcode Python及`PYTHONDONTWRITEBYTECODE=1`；不得调用top-level
supervisor、worker、create/recover child或Docker。

冻结四current readers与六r5 files后，未参与修改者只读复算exact manifest并做一次final candidate review。发审前把
validation summary、r5 locks digest和完整机械pass/failure终态写入本节；failure counts严格采用reviewer的`B/M/m`。

前一冻结清单在发审后由writer自检发现最终cleanup的`ProcessOutcomeUnknown`仍可能落入generic catch并继续后继副作用；该清单在reviewer给出verdict前撤回，旧67-tests与locks digest均已失效。修正、重验并重新冻结后再在此写入机械终态。

重新冻结验证已通过：70项r5 tests、current/pure/runtime projection、22项accepted baseline tests/verifier、r24 AcceptedConsumption、r4 six exact preservation、process-reap/outcome-gate/ledger assertions、runtime/cache/scratch absence及tracked/untracked diff checks均成功；`CorrectionLocksSHA256=sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14`。

- pass：`CurrentF5SandboxTechnicalCorrectionR5={f5-sandbox-technical-correction-r5, accepted, correction-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r5-preexecution-accepted-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r4-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r4-rejected-preserved; DependencyDriftDisposition=apple-container-present-unqualified-locked-no-invocation; CorrectionCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=70-tests-plus-current-pure-runtime-projection-baseline-r24-r4-six-reap-ledger-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-70-tests; ReviewableDiffState=preserved; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`。
- failure：`CurrentF5SandboxTechnicalCorrectionR5={f5-sandbox-technical-correction-r5, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r5-review-failed-route-closed-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r4-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r4-rejected-preserved; DependencyDriftDisposition=apple-container-present-unqualified-locked-no-invocation; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=70-tests-plus-current-pure-runtime-projection-baseline-r24-r4-six-reap-ledger-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=B/M/m; CorrectionLocksSHA256=sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-70-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`，其中`B/M/m`采用reviewer返回的三个非负整数且至少一项非零；若审查后runtime/cache/scratch状态变化，终态采用实际值。

## Final exact review

独立review=`0 blocker / 1 major / 0 minor`。Major：worker record只携带数值PID、group mode及派生PGID；nested group若在record写入后自行退出且PID/PGID在supervisor消费前被复用，`emergency_reap`会向无关新进程组发送TERM/KILL，并可能把其消失误判为原identity的absence proof。run-id/technical-id与closed schema只验证record来源和格式，不能稳定绑定OS process instance。故r5 six保持rejected-preserved，不授权bounded invocation，本路线关闭且不自动创建后继correction。

70项r5 tests、r5 verifier、22项baseline tests/verifier、r24 AcceptedConsumption、r4 six、catch-matrix/outcome-gate、diff及residue检查均通过；审查时1007-byte frozen manifest保持`sha256:e5e89c7a3cb146d96cc4895ee79d34ccdde35a746d6ef549ca0222b7160c20b8`，runtime/cache/scratch均为空。

## 停止、Rollback 与剩余风险

输入/allowlist/identity drift、任一进程组absence无法证明、unreaped record无法精确消费、测试或审查发现residue、需要
Docker/network/install/daemon mutation、runtime output出现或任何验证失败时停止。失败保留r5 reviewable diff，不运行；
未提交rollback只删除本切片增量，不触碰r4或用户其他修改。无commit/push/PR/deploy授权。

r5即使通过也只证明可安全尝试一次本地合成实验；shared Docker daemon/VM、未证明ECI、旧Python、版本滞后、license
适用性、hostile workload与production隔离仍未解决。
