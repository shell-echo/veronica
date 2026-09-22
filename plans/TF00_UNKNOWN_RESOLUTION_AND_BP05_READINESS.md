# TF00 unknown resolution and BP05 readiness

## 状态与授权

`accepted`

`CurrentTF00UnknownResolutionBP05Readiness={tf00-unknown-resolution-bp05-readiness, accepted, five-unknown-resolution-route-reviewed, four-path-ProjectControl}; token=tf00-unknown-resolution-bp05-readiness-reviewed-v1`

`Input=f7-reviewed-tf00-blocked-closeout-v1; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; AssessmentScope=T2-T3-T5-T6-T7-only; T2Route=distinct-temporal-successor-required; T3Route=combined-with-T2-distinct-temporal-successor-required; T5Route=mature-versus-custom-dual-provider-comparison-required; T6Route=current-f5-baseline-candidate-comparison-required; T7Route=official-container-or-source-artifact-successor-comparison-required; BlueprintRevisionDecision=not-required-on-current-evidence; BP05Readiness=blocked; ExecutionOrder=T6-then-T2-T3-then-T7-then-T5; Stage2Authorization=not-granted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; InitialReviewState=failed; InitialReviewCounts=1/1/0; InitialReviewManifestSHA256=sha256:22692676e434f2979a76064aad78461b9a410f6d78bbf60161b8640370156687; InitialReviewFindings=t6-current-baseline-supersession-ignored-plus-t5-custom-route-preselected-before-comparison; CorrectedReviewState=passed; CorrectedReviewCounts=0/0/0; CorrectedReviewManifestSHA256=sha256:cb1bc4283c7b1014273b1c2e1c82940ec9bfa5ac696afb8d8450cd5df4bd5fb5; CorrectedReviewFindings=none; CorrectionBudget=consumed; NextAction=owner-authorization-required-for-stage2-U1-T6-current-baseline-candidate-decision; RemainingProjectMacroStages=2; NoAutomaticStepExpansion=true`

owner 已授权开始新路线的第一个宏观阶段。本切片只消费已收口的 TF00 报告和现有 accepted authority，形成一次性的 unknown 处置与 BP05 启动资格评估。它不恢复旧 retry、不运行 candidate、不修改 Blueprint，也不启动 BP05。

## Execution baseline and applicable authority

- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`，detached HEAD；现有 working/staged/untracked 内容全部保留。
- 根 `AGENTS.md` 定义 Repository ProjectControl、authority 顺序、candidate comparison、依赖审查和外部操作边界。
- current selected accepted Blueprint 是 `veronica-blueprint-kernel-v1-revision-0024`；canonical T1-T7 hypothesis table 位于 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`。
- F1 `feasibility/tf00/{README.md,CANDIDATES.md,runner.py}` 继续定义 T2、T3、T5 与 T7 的 candidate families 和 exact reducer；F1 是 feasibility baseline，不是 Blueprint authority。
- accepted `f5-t6-baseline-v1` 是 T6 current baseline，只对 T6 supersede F1 candidate-family/pass-rule 输入；其 exact family 为 `apple-container`、`boxlite`、`docker-desktop`、`t6-reference-harness`，pass rule 为至少一个 mature candidate 与 reference candidate 都 pass，`LOCKS.json`=`sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`。
- accepted F7 closeout inputs：`feasibility/tf00/REPORT.md`=`sha256:4ae5b5b67da7624a2f178df7476ab691e224168ba8983833f0173cc90c24e428`、`REPORT_INPUTS.json`=`sha256:47f4b43ad8807241df4b677855d9869b80330767cb9af94d03ae6283f28d2209`、`TF00_RESULT.json`=`sha256:440c4bf39a76cdb93d88c26de45d15d1c9ee595d7fde835c288245a2048389b9`、portable verifier=`sha256:d02406a8a8da073d5b80a75c645a1e51f03dc2f158c532c838c2c01970238c5a`；A3 exact review=`0/0/0`。
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md` 明确：任一适用 T 项 `unknown`、缺失或输入漂移未闭合时，BP05 不得开始且没有 writer。

外部参考、版本号和当前可下载性会漂移；本阶段不把旧候选版本当作新执行事实，也不访问网络。Stage 2 在任何具体选型或执行前必须重新比较成熟候选与自定义方案，并分别锁定版本、许可证、来源、安全、供应链、升级/退出与适配边界。

## Scope

1. 对 T2、T3、T5、T6、T7 分别区分已证明事实、处置结论和仍待验证假设。
2. 判断当前证据是否已经要求 BP04 successor，或仍可由新的 TF00 technical successor 合法关闭。
3. 冻结 Stage 2 的四个 work packet、顺序、共同准入条件和停止条件；work packet 是一个用户可见宏观阶段内的内部执行单元，不增加宏观阶段计数。
4. 冻结 Stage 3 的唯一入口：Stage 2 形成五项非 `unknown` current disposition，或 accepted upstream successor 合法改变适用边界；否则只允许发布 blocked closeout。
5. 接受前由未参与 writer 的 reviewer 对四路径 exact candidate 做独立审查。blocker/major 可在当前 owner 授权下修正一次且不增加宏观阶段；第二次仍失败则本阶段 `blocked`。

## Non-goals

- 不修改 r24、其他 Blueprint、Contract、Application、`modules/`、Gate/Evidence 或 BP05 plan semantic。
- 不执行 Temporal、provider、container、sandbox、collector、reference harness 或任何旧 runner；不创建 observation、RunOutcome 或 CandidateDisposition。
- 不联网、下载、安装、升级全局软件、读取 credential、创建 listener/container/VM/process group 或使用旧 one-shot/no-retry 授权。
- 不把 `unknown` 改写为 `fail`、`pass` 或 `not_applicable`，不因报告已 accepted 而授予 BP05 writer。
- 不自动选择技术；Stage 2 的每个 work packet仍须独立比较成熟候选与自定义方案，并在写入/运行前索引精确计划。

## Fact and inference separation

### Proven facts

- T2/T3 没有 run record或 formed candidate disposition；既有 Temporal/F3 路线已经终止且没有 active accepted launcher/source/harness 或 retry authorization。
- T5 两个 family 仍只是 pair definition；没有 provider candidate、run 或 candidate disposition。
- T6 current candidate summaries存在，但 accepted `f5-t6-baseline-v1` 的 mature-plus-reference pass rule未满足；旧 r6 invocation已消费且禁止 retry。后继 cleanup reconciliation只证明三个 exact task container absent，没有改变 T6。
- T7 在 candidate execution前因官方 stable `v0.161.0` 没有唯一匹配 Darwin arm64 native asset而终止；candidate disposition未形成，旧 attempt禁止 retry。
- 以上五项都为 `unknown`，所以 BP05 仍 blocked。

### Assessment conclusions

- 当前没有任一 T 项形成 accepted veto/fail；因此**当前证据不足以要求 BP04 revision**。仅凭未运行、artifact形态不匹配或候选资格未闭合，不能推断架构语义错误。
- 旧路线的 retry 禁止只约束旧冻结输入和旧 attempt。只有出现新的候选输入、artifact形态、版本/来源锁、执行边界和独立计划时，才能建立 distinct technical successor；不得换名字重放旧 attempt。
- 若 Stage 2 证明所有符合 accepted BP04 语义的成熟候选都触发同一 veto，或只有提升私有对象为平台事实才能通过，则必须停止 TF00 technical work并路由到拥有该事实的 BP04 distinct successor。

## Resolution matrix

| Item | Current gap | Route classification | Required new input | Upstream revision trigger |
|---|---|---|---|---|
| T2 | Temporal mature candidate未 admitted；wait/timer/resume/cancel/crash/migration没有runs | `distinct-technical-successor` | 重新比较当前成熟 durable-workflow candidates与custom reference；若沿用 Temporal family，锁定新的 server/artifact/persistence/version组合和完整fixture | 所有合格候选都要求私有 WorkflowHistory 成为平台 authority，或 timing 绕过 lifecycle/fencing |
| T3 | shared F3 route在streaming run前终止 | `combined-with-T2-distinct-successor` | 与 T2 共享同一 admitted runtime，但使用独立 T3 fixture、run IDs和reducer输入 | cancellation/late usage ownership无法证明，或resume必然重复effect |
| T5 | HTTP/SSE与subprocess/stdio只有pair definition | `mature-versus-custom-dual-provider-comparison` | 先比较成熟 HTTP/SSE 与 subprocess/stdio 实现及 repository custom 方案；只有记录成熟方案在功能、authority、安全、兼容、运维或升级/退出要求上的明确缺口后，才可选择两个生命周期/transport实质不同的 custom candidates 与最小归一化 harness | 只有泄漏provider私有对象或只切endpoint/model-name才能满足边界 |
| T6 | accepted F5 baseline中的Apple/BoxLite mature slots未通过；Docker/reference不能单独产生pass | `current-f5-baseline-candidate-comparison` | 以 `f5-t6-baseline-v1` 的四个 exact families和mature-plus-reference reducer为当前输入，比较其当前可用实现、版本和本地能力；若要改变family或reducer，先建立独立且经审查的F5 T6 baseline successor，再形成全新one-shot technical plan | stale token可操作、cleanup不可证明、reconnect绕过授权，或合格实现必须改变accepted Lease/fencing/scope语义 |
| T7 | native Darwin arm64 artifact缺失，candidate未执行 | `artifact-form-successor-comparison` | 比较官方collector container、官方source build与其他官方可验证artifact形态；reference sink仍只证明failure isolation | open-standard collector必须引入model-specific authority、绕过export policy、改变execution或成为usage authority |

## Stage 2 program and order

Stage 2 是一个宏观执行阶段，内部顺序固定为：

1. **U1 / T6 current-baseline candidate decision**：先以 `f5-t6-baseline-v1` 的 Apple container、BoxLite、Docker Desktop 与 reference harness family进行 current candidate/version/capability 比较，处理最可能触发上游修订、全局安装或宿主运行时成本的风险。输出只能是可派发的新 T6 technical successor输入、经审查的 F5 T6 baseline successor，或 `upstream-revision-required`。
2. **U2 / T2+T3 combined durable-runtime route**：共享一次 candidate/version/artifact qualification；T2与T3仍保留独立 fixtures、runs和dispositions。旧 F3 launcher链不再扩展。
3. **U3 / T7 artifact-form successor**：优先比较官方container与source build，禁止再次请求不存在的同一native asset。
4. **U4 / T5 provider comparison and pair decision**：先比较成熟 HTTP/SSE、subprocess/stdio 实现与 repository custom 方案；仅在成熟方案的明确缺口已记录后才可选择 custom。最终 pair 必须具有不同 transport/lifecycle，不能用同一实现的配置变体冒充 replaceability。

选择该顺序是风险优先而非完成数优先：T6与T2/T3可能暴露 upstream architecture gap；先完成低成本T5虽然能减少一个 `unknown`，但不能降低BP05关键路径的不确定性。

Stage 2 共同准入条件：

- 每个 packet 写入前在 `plans/README.md` 索引精确 slice，并冻结新输入、candidate family/reducer影响、版本/Digest、license/source/security/supply-chain、资源/网络/credential/cleanup预算和一次性授权。
- 每个 packet绑定其当前适用 baseline：T2/T3/T5/T7 使用 F1；T6 使用 accepted `f5-t6-baseline-v1`。选择适用 baseline之外的候选时，T2/T3/T5/T7 先建立并审查 F1 candidate-family/reducer successor，T6 先建立并审查 F5 T6 baseline successor；不得让实验结果反向修改 reducer。
- 一个 packet失败或形成`fail`时立即评估精确 BP04 owner；其他 packet是否继续只由其独立信息价值决定，不自动推导为无需评估。
- Stage 2 完成不自动授权 Stage 3；必须有完整的五项 current disposition或 accepted upstream successor输入。

## Fixed macro-stage model

| Macro stage | Deliverable | Completion condition |
|---|---|---|
| 1（本阶段） | unknown resolution/BP05 readiness assessment | 四路径同步、独立 review无 blocker/major、路线和停止条件冻结 |
| 2 | four-packet resolution program | 五项 unknown均形成合法新 disposition，或精确路由到 accepted BP04 successor；所有执行和review闭合 |
| 3 | TF00 re-closeout and BP05 eligibility | 重建自包含 report/result；独立review后明确 `BP05-authorized` 或 `blocked-terminal` |

内部 plan review、finding correction、candidate review和work-packet边界不增加这三个用户可见宏观阶段。输入/目标发生实质变化时可以停止，但不得用增加宏观阶段计数掩盖失败。

## Ownership and publication

- primary task是四路径 ProjectControl唯一writer：`STATUS.md`、`plans/README.md`、`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`与本计划。
- 独立 reviewer只读核对 exact manifest、F7 digests、T1-T7 current状态、BP05 stop condition、五项route分类、候选比较义务、三阶段计数和副作用边界。
- review pass后四路径机械发布 `accepted`，`RemainingProjectMacroStages=2`，下一步为 Stage 2 U1/T6 current-baseline candidate decision。
- review blocker/major时允许一次同宏观阶段 correction；若 correction review仍有 blocker/major，则发布`blocked`且不启动Stage 2。

## Validation

1. 四个 current reader包含同一 tuple/detail且各恰好一次；新计划在两个索引中恰有一行。
2. F7五个output实际hash与本计划锁一致，`verify_report.py`和19项测试仍通过。
3. resolution matrix恰有T2/T3/T5/T6/T7，保留原disposition且没有伪造candidate/run。
4. BP05 `unknown` stop condition、T2/T3/T5/T7 的 F1 family/pass rules、T6 的 accepted F5 baseline family/pass rule、旧 no-retry边界和 upstream revision trigger没有被弱化。
5. `git diff --check`通过；`spec/blueprint/`、`spec/contract/`、`modules/`与五个F7 output无本阶段diff。
6. 无网络、安装、candidate/runtime、listener、container、VM、scratch、credential、Commit或BP05 writer副作用。

## Stop conditions

F7 output hash漂移、发现未纳入的合法run/candidate disposition、BP05 stop condition与本计划冲突、route必须修改accepted Blueprint语义、四reader不同步、review仍有blocker/major或发生未授权副作用时立即停止。不得通过重开旧retry、降低reducer、把unknown改为not_applicable或直接启动BP05来绕过。

## Rollback

未提交时只回退本计划的四路径ProjectControl增量；不触碰F7 output和已有实验/历史资产。未来如在owner明确授权下提交后需回滚，使用新的显式Commit，不重写共享历史。

## Deviations and remaining risks

- F1与accepted F5 baseline中的候选版本文字是历史研究事实，不能作为Stage 2 current-version锁；重新研究会产生网络、供应链与时间成本。
- U1可能需要全局安装/升级或受限容器runtime；U2需要durable server、worker与多故障fixture；U3可能需要container或source build；这些都尚未授权。
- U2/T3与T2共享runtime不代表共享disposition；U4任何成熟或custom provider的通过也只证明最小normalized boundary，不构成产品provider选型。
- 三阶段计数是ProjectControl宏观进度，不保证Stage 2必然得到pass；若技术结果触发veto，Stage 2应停止并返回上游，而不是扩展微步骤。

## Next action

本阶段已通过独立exact correction review并接受。下一步需要owner授权Stage 2的U1/T6 current-baseline candidate decision；剩余2个宏观阶段。

## Stage 2 U2 terminal route-disposition candidate

Owner 已委托项目级最终判断；独立索引为 [Stage 2 U2 T2/T3 route disposition](TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md)。该候选只判断是否停止 Stage 2 的后续投入，不改变任何 T-level disposition。

`CurrentTF00Stage2U2T2T3RouteDisposition={tf00-stage2-u2-t2-t3-route-disposition, accepted, stage2-terminal-blocked-stage3-closeout-selected, this-plan-plus-four-readers}; token=tf00-stage2-u2-t2-t3-route-disposition-reviewed-terminal-blocked-v1`

`Input=tf00-unknown-resolution-bp05-readiness-reviewed-v1-plus-tf00-t6-apple-container-u4-result-correction-reviewed-unknown-v1-plus-tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1; OwnerDecisionAuthorization=consumed-by-delegation; Decision=terminate-stage2-and-route-to-blocked-closeout; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; Stage2PacketState=U1-T6-terminal-reviewed-unknown,U2-T2-T3-terminal-route-retired,U3-T7-not-dispatched,U4-T5-not-dispatched; U2RouteDisposition=retired-no-successor; U3ExecutionDecision=not-dispatched-no-BP05-eligibility-effect; U4ExecutionDecision=not-dispatched-no-BP05-eligibility-effect; Stage2State=terminal-blocked-reviewed; Stage3State=selected-not-started; BP05Readiness=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=0/0/2; InitialPlanReviewSubjectSHA256=sha256:c7fa6290bb853a3cb3c1acb404a026fff057afb4787f8ccede70dd8be4752449; InitialPlanReviewFindings=tracked-exact-head-plus-minor-only-correction-review-terminal-gap; PlanCorrectionState=completed; CorrectionBudget=consumed; CorrectedPlanReviewState=passed; CorrectedPlanReviewCounts=0/0/0; CorrectedPlanReviewSubjectSHA256=sha256:25e215b7613335cb673d88d4057446db740486e909555ecb947cf6eb66e7bec9; DecisionState=accepted; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP04Authorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=stage3-tf00-recloseout-and-bp05-eligibility-plan; RemainingProjectMacroStages=1; NoAutomaticSuccessor=true; NoAutomaticStepExpansion=true`

处置已通过 corrected exact review=`0/0/0`：T6 与 T2/T3 的 reviewed `unknown` 已足以阻断 BP05，U3/T7 与 U4/T5 不能改变这些 disposition，因此当前不派发。Stage 2 已终止为 blocked，剩余 1 个宏观阶段；不授权任何技术或外部操作。
