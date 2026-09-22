# TF00 F5 sandbox technical correction r3

- 状态：`blocked`
- 阶段：`correction_candidate_review_failed_route_closed`
- 日期：2026-09-17
- 当前状态：
  `CurrentF5SandboxTechnicalCorrectionR3={f5-sandbox-technical-correction-r3, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r3-review-failed-route-closed-v1`
- 当前明细：
  `CorrectionInput=owner-authorized-resolution-of-r2-1-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r2-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=49-tests-plus-current-pure-runtime-projection-baseline-r24-r2-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=0/2/0; CorrectionLocksSHA256=sha256:9de44ee4818967d1cf697e1c95f40975b46946104f351b0628cfc620c23f7230; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-49-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与固定路线

owner 在 r2 independent exact review=`1 blocker / 1 major / 0 minor`并关闭后，授权独立 r3 correction。本切片在新
namespace 一次性完成计划、六文件 r3 technical candidate、纯离线验证和一次 independent exact review。r2 六个
reviewed technical files保持字节不变。通过后只剩一次 bounded experiment与一次 exact result review/publication；
失败则本路线关闭、remaining=`0`，不自动创建 correction。

本步骤不调用 Docker、Apple container、BoxLite、sandbox/VM/daemon或network，不生成runtime outputs，不安装、下载、
提交或发布。离线 tests 只可创建 synthetic task-owned temporary fixtures，且每个 test 必须以自身 `finally`/cleanup
无条件删除；冻结与审查前后均须独立扫描 exact test prefixes 并证明为空。

## 输入与 Ownership

- execution baseline：detached HEAD `7098a3ce14478f21868ca61da6a27aab78a12cee`；实际修改开始前已核对三棵树与既有用户工作。
- accepted baseline：`f5-t6-baseline-v1`，locks=
  `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。
- rejected r2 predecessor：`f5-sandbox-technical-candidate-r2`，locks=
  `sha256:e35b01723bd277b15b340af7cb6ad985fd422a45e23ef4e422d54e0ed6a84762`；其六文件 exact hashes 必须由 r3 locks 与
  verifier绑定。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。

ProjectControl writable paths恰为本计划、TF00主计划、`plans/README.md`、`STATUS.md`。technical writable paths恰为：

- `feasibility/tf00/f5_r3/README.md`
- `feasibility/tf00/f5_r3/LOCKS.json`
- `feasibility/tf00/f5_r3/reference_harness.py`
- `feasibility/tf00/f5_r3/run_f5.py`
- `feasibility/tf00/f5_r3/verify_candidate.py`
- `feasibility/tf00/f5_r3/tests/test_f5.py`

`feasibility/tf00/f5_r3/F5_OBSERVATION.json`与`F5_RESULT.json`必须保持不存在。其余路径只读。

## 两项闭合要求

1. **process ownership/reap**：`ProcessRunner` 从 `Popen` 成功返回开始拥有 exact process/process-group。setup、
   `selector.register/select`、`os.read`、pipe close、poll/wait及结果构造任一异常，都必须在原异常离开 `run()` 前按同一
   hard deadline完成 TERM、KILL、reap；若无法证明 reap，只能抛出显式 cleanup failure。所有可能产生nested process的
   supervisor/worker child使用独立process group，使 cleanup不会杀死caller且不会遗留descendant。正常返回也不得遗留
   task process-group成员。supervisor只有在worker已由runner证明reap后才可开始container/scratch reconciliation。
2. **test scratch收敛**：所有创建 temporary directory 的 tests 使用 unique random run-id与`addCleanup`/`finally`，即使
   assertion、subprocess或mock失败也删除。测试必须覆盖 cleanup-child success/failure、selector register/select、
   `os.read`异常后的exact PID/process-group回收，以及 suite前后残留扫描。测试失败本身不得留下 task prefix residue。

r3 继承 r2 已闭合的 destroy-timeout真实observation、65,536-byte执行时stream cap、完整publication、baseline/r24/
predecessor binding、五项pre-CLI authority、fresh recovery、container ownership、isolation与synthetic credential边界；
不得借 correction 改变candidate matrix、dependency identity、reducer、license gate或一次性 invocation边界。

## 验证、审查与终态

冻结前运行 r3 tests、current/pure/runtime projection verifier、accepted baseline tests/verifier、r24 accepted-consumption、
r2 six preservation、runtime/cache absence、suite前后scratch residue scan与`git diff --check`。所有Python使用锁定Xcode
Python及`PYTHONDONTWRITEBYTECODE=1`；不得调用top-level supervisor、worker、create/recover child或Docker。

冻结四current readers与六r3 files后，未参与修改者只读复算exact manifest并做一次final candidate review。发审前把
validation summary与r3 locks digest写入以下规则；failure counts严格原样采用reviewer返回的`B/M/m`，至少一项非零：

- pass：`CurrentF5SandboxTechnicalCorrectionR3={f5-sandbox-technical-correction-r3, accepted, correction-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r3-preexecution-accepted-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r2-1-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r2-rejected-preserved; CorrectionCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=49-tests-plus-current-pure-runtime-projection-baseline-r24-r2-six-reap-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:9de44ee4818967d1cf697e1c95f40975b46946104f351b0628cfc620c23f7230; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-49-tests; ReviewableDiffState=preserved; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`。
- failure（本次已采用）：顶部current tuple使用预定义的blocked/route-closed终态；exact detail为`CorrectionInput=owner-authorized-resolution-of-r2-1-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r2-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=49-tests-plus-current-pure-runtime-projection-baseline-r24-r2-six-reap-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=B/M/m; CorrectionLocksSHA256=sha256:9de44ee4818967d1cf697e1c95f40975b46946104f351b0628cfc620c23f7230; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-49-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`，其中`B/M/m`原样采用reviewer返回的三个非负整数，且至少一项非零；若reviewer发现外部残留，则同步后必须用审查后实际状态替换`ExternalScratchState`，不得保留不实结论。

## Final exact review

independent review=`0 blocker / 2 major / 0 minor`，不通过。test scratch blocker 已闭合：审查前、49项tests后及审查结束时全局`veronica-tf00-f5-*`均为空；runtime/cache也为空。两项Major为：

1. `Popen`成功后至ownership-protected `try`开始前仍存在stream/buffer/setup异常窗口；受控fault证明异常离开`run()`时child仍可存活。
2. `terminate_and_reap()`显式报告无法证明reap后，supervisor仍无条件进入container/scratch reconciliation；受控cleanup-signal fault证明leader仍可存活并与reconciliation并发。

审查探针已立即杀死并回收其创建的进程。49项r3 tests、r3 verifier、22项baseline tests/verifier、r24 AcceptedConsumption、r2 six、current reader、diff均通过；审查结束时原1127-byte frozen manifest保持`sha256:59122e366c4c1a5b582470c9a4f271a1ce762303ff4028a027bd08a8e80babd2`。r3 six保持rejected-preserved，不授权bounded invocation，本路线关闭且不自动创建后继 correction。

## 停止、Rollback 与剩余风险

输入/allowlist/identity drift、process无法在hard deadline内reap、测试或审查发现任何residue、需要Docker/network/install/
daemon mutation、runtime output出现或任何验证失败时停止。失败保留r3 reviewable diff，不运行；未提交rollback只删除本
切片增量，不触碰r2或用户其他修改。无commit/push/PR/deploy授权。

r3即使通过也只证明可安全尝试一次本地合成实验；shared Docker daemon/VM、未证明ECI、旧Python、版本滞后、license
适用性、hostile workload与production隔离仍未解决。
