# TF00 F5 sandbox technical correction r6

- 状态：`accepted`
- 阶段：`bounded-experiment-result-reviewed-unknown`
- 日期：2026-09-18
- 当前状态：
  `CurrentF5SandboxTechnicalCorrectionR6={f5-sandbox-technical-correction-r6, accepted, bounded-experiment-result-reviewed-unknown, four-path-ProjectControl-plus-six-technical-plus-two-runtime}; token=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1`
- 当前明细：
  `CorrectionInput=owner-authorized-resolution-of-r5-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r5-rejected-preserved; CorrectionCandidateState=accepted-preexecution-input-consumed-once; OfflineValidationState=passed; ValidationSummary=75-tests-plus-current-pure-runtime-projection-baseline-r24-r5-six-passive-probe-reap-ledger-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de; LicenseEntitlementState=owner-confirmed-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=consumed; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; InvocationState=completed-result-reviewed-unknown; RuntimeRunId=234e09951fabea4263695cc2434ecbe3; RuntimeOutputState=observation-plus-result-present-reviewed-exact; RuntimeObservationSHA256=sha256:cc8a4ccb3c140cd9098ebb65f37cc965f263eb660590c8085c4355fae81f182b; RuntimeResultSHA256=sha256:831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b; RuntimeReduction=unknown; DockerCandidateDisposition=unknown; ReferenceDisposition=pass; WorkerReturnCode=1; SupervisorCleanupState=unknown; ContainerAbsenceState=unproven; ContainerReconciliationState=manual-action-required-not-authorized; ScratchCleanupState=succeeded; ExternalScratchState=absent-after-invocation; ResultReviewState=passed; ResultReviewCounts=0/0/0; ResultReviewManifestSHA256=sha256:536cf091b1f9917ab2c0cf4d293dbe02a8237587ed0e6b78ffe2d8cd2b8b4ebd; ReviewedResultState=accepted-as-exact-unknown; ResultPublicationState=ProjectControl-published-reviewed-unknown; TF00ProgressionState=blocked; InventoryQualificationAuthorization=not-granted; RetryAuthorization=not-granted; NoRetry=true; ReviewableDiffState=preserved; RouteDisposition=closed-reviewed-unknown-manual-reconciliation-required; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`

## Scope 与固定路线

owner 在r5 independent exact review=`0 blocker / 1 major / 0 minor`并关闭后，授权独立r6 correction。本切片在新
namespace一次性完成计划、六文件r6 technical candidate、纯离线验证和一次independent exact review。r5六个reviewed
technical files保持字节不变。通过后只剩一次bounded experiment与一次exact result review/publication；失败则本路线关闭、
remaining=`0`，不自动创建correction。

本步骤不调用Docker、Apple Container、BoxLite、sandbox/VM/daemon或network，不生成runtime outputs，不安装、下载、提交或
发布。离线tests只可创建synthetic task-owned temporary fixtures，并在测试结束前清理。

## 输入与 Ownership

- execution baseline：detached HEAD `7098a3ce14478f21868ca61da6a27aab78a12cee`；写入前已核对三棵树、r5 six与scratch absence。
- accepted baseline：`f5-t6-baseline-v1`，locks=`sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。
- rejected r5 predecessor：`f5-sandbox-technical-candidate-r5`，locks=
  `sha256:cee035d8042317091caedf35c8ec65af348b3fb84af2eaf77e154c9c8cf4fd14`；其六文件exact hashes必须由r6 locks与verifier绑定。
- accepted Blueprint revision=`veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0` / `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。

ProjectControl writable paths恰为本计划、TF00主计划、`plans/README.md`、`STATUS.md`。technical writable paths恰为：

- `feasibility/tf00/f5_r6/README.md`
- `feasibility/tf00/f5_r6/LOCKS.json`
- `feasibility/tf00/f5_r6/reference_harness.py`
- `feasibility/tf00/f5_r6/run_f5.py`
- `feasibility/tf00/f5_r6/verify_candidate.py`
- `feasibility/tf00/f5_r6/tests/test_f5.py`

`feasibility/tf00/f5_r6/F5_OBSERVATION.json`与`F5_RESULT.json`在pre-execution review期间必须保持不存在；owner确认license并授权唯一bounded invocation后，这两个路径是唯一runtime publication路径。其余路径只读。

## 闭合要求

1. **signal ownership boundary**：TERM/KILL只允许在创建目标`Popen`的本地、未持久化call stack内使用。r5 record中的
   PID/PGID不是稳定kernel handle；r6不得在worker退出后根据record向该数值identity发送TERM、KILL或其他非零signal，也不得调用
   reap helper。只允许signal 0存在性探测。
2. **passive cross-boundary absence gate**：worker仍以atomic closed-schema record与exit 76/77报告本地reap未证明；supervisor
   在outer worker group已证明absent后验证record，只能以`kill(pid|pgid, 0)`等无副作用存在性探测和monotonic bounded wait观察
   recorded identity absent。若数值被复用，present只能导致保守等待/失败；不得signal、不得把新对象消失解释为可操作授权。
   deadline前观察不到absent即在container cleanup、scratch cleanup与publication前fail closed。
3. **semantic demotion**：record只称为来源绑定的numeric absence key，不称为exact/stable OS process identity。消费函数不得
   返回`UnreapedProcessError`或任何可被generic emergency handler再次signal的对象；成功只证明该数值identity在观察点absent，
   失败只形成明确suppression error。
4. **inherited catch matrix**：r5已通过的`ProcessOutcomeUnknown`、DockerCli、docker_run body/cleanup、supervisor cleanup、scratch
   cleanup与publication停止条件保持不变。本地typed failure仍可由同一直接owner做bounded emergency reap；跨持久化边界除外。

r6继承r5的zero-gap post-`Popen` ownership、test scratch收敛、destroy-timeout observation、65,536-byte stream cap、完整
publication、baseline/r24/r5 predecessor binding、五项pre-CLI authority、fresh recovery、container ownership、isolation、
synthetic credential边界及Apple Container present-unqualified锁；不得改变candidate matrix、dependency identity、reducer、
license gate或一次性invocation边界。

## 验证、审查与终态

冻结前运行r6 tests、current/pure/runtime projection verifier、accepted baseline tests/verifier、r24 accepted-consumption、r5 six
preservation、runtime/cache absence、scratch residue scan与`git diff --check`。新增tests必须证明：record消费路径非零signal
count严格为零且probe恰使用signal 0；identity持续present会超时并在所有cleanup/publication前停止；identity转为absent才允许reconciliation；PID/PGID复用只能
形成保守present；invalid/missing/unexpected record与exit 77继续零副作用失败。所有Python使用锁定Xcode Python及
`PYTHONDONTWRITEBYTECODE=1`。

冻结四current readers与六r6 files后，未参与修改者只读复算exact manifest并做一次final candidate review。发审前把validation
summary、r6 locks digest和完整机械pass/failure终态写入本节；failure counts严格采用reviewer的`B/M/m`。

冻结验证已通过：75项r6 tests、current/pure/runtime projection、22项accepted baseline tests/verifier、r24 AcceptedConsumption、r5 six exact preservation、passive signal-0 probe/nonzero-signal prohibition、process-reap/outcome-gate/ledger assertions、runtime/cache/scratch absence及tracked/untracked diff checks均成功；`CorrectionLocksSHA256=sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de`。

- pass：`CurrentF5SandboxTechnicalCorrectionR6={f5-sandbox-technical-correction-r6, accepted, correction-preexecution-accepted, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r6-preexecution-accepted-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r5-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r5-rejected-preserved; CorrectionCandidateState=accepted-preexecution-only; OfflineValidationState=passed; ValidationSummary=75-tests-plus-current-pure-runtime-projection-baseline-r24-r5-six-passive-probe-reap-ledger-residue-diff; CandidateReviewState=passed; CandidateReviewCounts=0/0/0; CorrectionLocksSHA256=sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=granted-once-next-step; NetworkAuthorization=workload-network-none; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-75-tests; ReviewableDiffState=preserved; RouteDisposition=accepted-preexecution-only; RemainingUserVisibleSteps=2; NoAutomaticCorrection=true`。
- failure：`CurrentF5SandboxTechnicalCorrectionR6={f5-sandbox-technical-correction-r6, blocked, correction_candidate_review_failed_route_closed, four-path-ProjectControl-plus-six-technical}; token=f5-sandbox-technical-correction-r6-review-failed-route-closed-v1`；exact detail为`CorrectionInput=owner-authorized-resolution-of-r5-0-blocker-1-major; PredecessorCandidate=f5-sandbox-technical-candidate-r5-rejected-preserved; CorrectionCandidateState=rejected-preserved; OfflineValidationState=passed; ValidationSummary=75-tests-plus-current-pure-runtime-projection-baseline-r24-r5-six-passive-probe-reap-ledger-residue-diff; CandidateReviewState=failed; CandidateReviewCounts=B/M/m; CorrectionLocksSHA256=sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de; LicenseEntitlementState=owner-confirmation-required-before-create; CorrectionWriteAuthorization=consumed; BoundedInvocationAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CommitAuthorization=not-granted; RuntimeOutputState=absent; ExternalScratchState=absent-after-75-tests; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; RemainingUserVisibleSteps=0; NoAutomaticCorrection=true`，其中`B/M/m`采用reviewer返回的三个非负整数且至少一项非零；若审查后runtime/cache/scratch状态变化，终态采用实际值。

## Final exact review

独立review=`0 blocker / 0 major / 0 minor`，无finding。reviewer复核确认：跨持久化边界只接受`start_new_session=True` group并绑定`passive-signal-zero-only`；record读取返回不可直接signal的`RecordedAbsenceKey`；消费只执行signal 0 absence probe且位于所有container cleanup、scratch cleanup和publication之前；still-present或复用只会保守失败。r5继承边界无回归。

75项r6 tests、r6 verifier、22项baseline tests/verifier、r24 AcceptedConsumption、r5 six、diff及residue检查均通过；审查时1007-byte frozen manifest保持`sha256:d736e72326655e309accf5b8df3a80b9de841e86bdd3ccc85beba4a9940710b3`，runtime/cache/scratch均为空。r6 six现为accepted pre-execution candidate；只授权下一步一次bounded invocation，不授权自动执行、commit或外部发布。

## Bounded invocation result candidate

owner于2026-09-18明确确认当前Docker Desktop使用具有适用license entitlement，并授权进入下一步。唯一top-level
invocation在锁定HEAD `7098a3ce14478f21868ca61da6a27aab78a12cee`和r6 locks digest
`sha256:70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de`上完成；不得重跑。run id为
`234e09951fabea4263695cc2434ecbe3`。

运行器原子发布两个result candidates：

- `F5_OBSERVATION.json`：62,375 bytes，SHA-256=`sha256:cc8a4ccb3c140cd9098ebb65f37cc965f263eb660590c8085c4355fae81f182b`；
- `F5_RESULT.json`：1,580 bytes，SHA-256=`sha256:831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b`。

runtime-aware verifier、两份JSON语法检查和`git diff --check`均通过，r6 six hashes未变，Python cache与task-owned system-temp
scratch均无残留。result自身状态为`candidate-awaiting-independent-result-review`，reduction=`unknown`；reference candidate为
`pass`，Docker candidate三次run均为`unknown`。worker return code=`1`且没有provisional record；supervisor对三个exact names的
inspect均返回1，因此container cleanup只能记录`unknown`，不能据此声称container absence；独立scratch cleanup=`succeeded`且target absent。

当前只允许下一步对四个ProjectControl文件、六个冻结technical files和两个runtime candidates做一次independent exact result review。
在review前不得把result提升为current T6、不得进入inventory/qualification、不得重跑实验、修改runtime bytes、提交或外部发布。

## Independent exact result review and terminal publication

独立exact result review=`0 blocker / 0 major / 0 minor`，无artifact finding。reviewer复算确认12文件、1,220-byte
manifest未漂移，manifest SHA-256=
`sha256:536cf091b1f9917ab2c0cf4d293dbe02a8237587ed0e6b78ffe2d8cd2b8b4ebd`；runtime-aware verifier与
`git diff --check`通过，technical six保持冻结，Python cache与task scratch为空。

两个runtime files正式接受为exact reviewed result，但唯一有效结论是T6=`unknown`。worker return code=`1`且无provisional
evidence，故Docker三次run均保守归约为`incomplete-observation/unknown`；reference三次run虽为`pass`，accepted reducer不允许
reference-only pass提升T6。三个container inspect均返回1，不能证明absence，故`SupervisorCleanupState=unknown`与
`ContainerAbsenceState=unproven`保持有效。

容器absence未证明是结果中已诚实记录的阻断性残余状态，不是result artifact finding。当前不授权Docker reconciliation；若未来
单独授权，只能重新核对exact ID及unit/run/index/generation labels后处理以下exact names：

- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-0`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-1`
- `veronica-tf00-f5-234e09951fabea4263695cc2434ecbe3-2`

本次ProjectControl publication只接受这份exact `unknown`结果，不接受Docker candidate、T6或TF00，不授权inventory/qualification、
retry、automatic correction、commit或外部发布。当前路线关闭，`RemainingUserVisibleSteps=0`。

## 停止、Rollback 与剩余风险

输入/allowlist/identity drift、record消费产生signal、absence无法在deadline内证明、测试或审查发现residue、需要Docker/network/
install/daemon mutation、runtime output出现或任何验证失败时停止。失败保留r6 reviewable diff，不运行；未提交rollback只删除本
切片增量，不触碰r5或用户其他修改。无commit/push/PR/deploy授权。

r6即使通过也只证明可安全尝试一次本地合成实验；被动gate可能因PID/PGID复用产生保守false block，并可能留下无法安全远程
终止的orphan group，需要人工调查。shared Docker daemon/VM、未证明ECI、旧Python、版本滞后、license适用性、hostile workload
与production隔离仍未解决。
