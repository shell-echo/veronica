# TF00 F5 sandbox technical correction r4

- 状态：`blocked`
- 阶段：`correction_candidate_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5SandboxTechnicalCorrectionR4={f5-sandbox-technical-correction-r4, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r4-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-authorized-resolution-of-r3-0-blocker-2-major; PredecessorCandidate=f5-sandbox-technical-candidate-r3-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=54-tests-plus-current-pure-runtime-projection-baseline-r24-r3-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/1/0; CorrectionLocksSHA256=sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-54-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与固定路线

owner 在 r3 independent exact review=`0 blocker / 2 major / 0 minor`并关闭后，授权独立 r4 correction。本切片在新
namespace 一次性完成计划、六文件 r4 technical candidate、纯离线验证和一次 independent exact review。r3 六个
reviewed technical files保持字节不变。通过后只剩一次 bounded experiment与一次 exact result review/publication；
失败则本路线关闭、remaining=`0`，不自动创建 correction。

本步骤不调用 Docker、Apple container、BoxLite、sandbox/VM/daemon或network，不生成runtime outputs，不安装、下载、
提交或发布。离线 tests 只可创建 synthetic task-owned temporary fixtures，并在测试结束前清理。

## 输入与 Ownership

- execution baseline：detached HEAD `7098a3ce14478f21868ca61da6a27aab78a12cee`；实际修改开始前已核对三棵树与既有用户工作。
- accepted baseline：`f5-t6-baseline-v1`，locks=
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。
- rejected r3 predecessor：`f5-sandbox-technical-candidate-r3`，locks=
  `sha256:9de44ee4818967d1cf697e1c95f40975b46946104f351b0628cfc620c23f7230`；其六文件 exact hashes必须由r4 locks与verifier绑定。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。

ProjectControl writable paths恰为本计划、TF00主计划、`plans/README.md`、`STATUS.md`。technical writable paths恰为：

- `feasibility/tf00/f5_r4/README.md`
- `feasibility/tf00/f5_r4/LOCKS.json`
- `feasibility/tf00/f5_r4/reference_harness.py`
- `feasibility/tf00/f5_r4/run_f5.py`
- `feasibility/tf00/f5_r4/verify_candidate.py`
- `feasibility/tf00/f5_r4/tests/test_f5.py`

`feasibility/tf00/f5_r4/F5_OBSERVATION.json`与`F5_RESULT.json`必须保持不存在。其余路径只读。

## 两项闭合要求

1. **zero-gap ownership**：`Popen`成功返回后的下一项操作必须进入预先存在的ownership wrapper；读取pipe、建立stream/
   buffer、构造helper、register/select/read/poll/wait/close及结果构造都在该wrapper内。任一异常只有在TERM/KILL、leader
   reap与适用process-group absence均已证明后才能以原异常离开；否则只能返回携带exact PID/group identity的typed
   unreaped failure。至少用一个受控post-Popen stream/setup fault证明异常返回前PID已消失。
2. **reconciliation gate**：supervisor必须区分ordinary worker failure与typed unreaped failure。后者只能在独立cleanup
   reserve内对exact worker PID/group做emergency reap；证明group absent后才可进入container/scratch reconciliation。
   emergency reap仍失败时，必须禁止container cleanup、scratch cleanup和runtime publication并向caller显式失败。受控
   测试必须覆盖emergency reap成功后允许cleanup，以及失败时三类副作用调用均为零。

r4继承r3已闭合的test scratch收敛、destroy-timeout真实observation、65,536-byte执行时stream cap、完整publication、
baseline/r24/predecessor binding、五项pre-CLI authority、fresh recovery、container ownership、isolation与synthetic
credential边界；不得借correction改变candidate matrix、dependency identity、reducer、license gate或一次性invocation边界。

## 验证、审查与终态

冻结前运行r4 tests、current/pure/runtime projection verifier、accepted baseline tests/verifier、r24 accepted-consumption、
r3 six preservation、runtime/cache absence、scratch residue scan与`git diff --check`。所有Python使用锁定Xcode Python及
`PYTHONDONTWRITEBYTECODE=1`；不得调用top-level supervisor、worker、create/recover child或Docker。

冻结四current readers与六r4 files后，未参与修改者只读复算exact manifest并做一次final candidate review。发审前把
validation summary、r4 locks digest和以下完整机械终态写入本节；failure counts严格原样采用reviewer返回的`B/M/m`。


- pass：`CurrentF5SandboxTechnicalCorrectionR4={f5-sandbox-technical-correction-r4, accepted, correction-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r4-preexecution-accepted-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r3-0-blocker-2-major; PredecessorCandidate=f5-sandbox-technical-candidate-r3-rejected-preserved; CorrectionCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=54-tests-plus-current-pure-runtime-projection-baseline-r24-r3-six-reap-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-54-tests; ReviewableDiffState=preserved; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`。
- failure（本次已采用）：顶部current tuple使用预定义的blocked/route-closed终态；exact detail为`CorrectionInput=owner-authorized-resolution-of-r3-0-blocker-2-major; PredecessorCandidate=f5-sandbox-technical-candidate-r3-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=54-tests-plus-current-pure-runtime-projection-baseline-r24-r3-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=B/M/m; CorrectionLocksSHA256=sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-54-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`，其中`B/M/m`原样采用reviewer返回的三个非负整数且至少一项非零；若审查后runtime/cache/scratch实际状态变化，终态必须采用事实值。
## Final exact review

independent review=`0 blocker / 1 major / 0 minor`，不通过。r3的post-`Popen` gap与outer worker emergency gate均已闭合，但typed unreaped identity没有贯穿所有独立进程组：`docker_run`将其降格为type string后继续cleanup，`supervisor_cleanup`吞掉typed failure，scratch cleanup的typed failure也被泛化后继续runtime publication。outer worker gate无法恢复已经丢失的nested PID/group mode，因此nested process group可能在absence未证明时与cleanup/publication并发。

54项r4 tests、r4 verifier、22项baseline tests/verifier、r24 AcceptedConsumption、r3 six、current reader与diff均通过；审查结束时原1127-byte frozen manifest保持`sha256:6c96eee33bc35cab63b72f50ed0705bc8d14430ff563f6fe2bf3518f2b0606a8`，runtime/cache/scratch均为空。r4 six保持rejected-preserved，不授权bounded invocation，本路线关闭且不自动创建后继correction。

## 停止、Rollback 与剩余风险

输入/allowlist/identity drift、worker无法在cleanup reserve内reap、测试或审查发现residue、需要Docker/network/install/
daemon mutation、runtime output出现或任何验证失败时停止。失败保留r4 reviewable diff，不运行；未提交rollback只删除本
切片增量，不触碰r3或用户其他修改。无commit/push/PR/deploy授权。

r4即使通过也只证明可安全尝试一次本地合成实验；shared Docker daemon/VM、未证明ECI、旧Python、版本滞后、license
适用性、hostile workload与production隔离仍未解决。
