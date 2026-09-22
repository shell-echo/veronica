# TF00 F7 report and closeout

## 状态与授权

`accepted`

`CurrentTF00F7ReportCloseout={tf00-f7-report-closeout, accepted, report-reviewed-tf00-blocked-closeout, four-path-ProjectControl-plus-five-report}; token=tf00-f7-report-closeout-reviewed-v1`

`CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=0/0/0; FinalPlanReviewManifestSHA256=sha256:500ed64fbe6d6bf4ae1689c8a789404b656e5af1188f929236902bbc5e5d90a8; FinalPlanReviewFindings=none; FinalPlanReviewMinorFindings=none; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=sha256:1eccedf935be7062ac5d44fec12fe7238786a1437ecdf7c9018a8f59a316d1ae; ReportSHA256=sha256:4ae5b5b67da7624a2f178df7476ab691e224168ba8983833f0173cc90c24e428; ReportInputsSHA256=sha256:47f4b43ad8807241df4b677855d9869b80330767cb9af94d03ae6283f28d2209; TF00ResultSHA256=sha256:440c4bf39a76cdb93d88c26de45d15d1c9ee595d7fde835c288245a2048389b9; VerifierSHA256=sha256:d02406a8a8da073d5b80a75c645a1e51f03dc2f158c532c838c2c01970238c5a; ReportTestsSHA256=sha256:f9e90290fc1d5afd8d7339e82a5f1ad1f1e9c2e978b5e112f7421123f333222c; ReportCandidateState=accepted; InitialReportReviewState=passed; InitialReportReviewCounts=0/0/0; InitialReportReviewManifestSHA256=sha256:1eccedf935be7062ac5d44fec12fe7238786a1437ecdf7c9018a8f59a316d1ae; InitialReportReviewFindings=none; InitialReportReviewMinorFindings=none; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=passed; TF00CloseoutState=blocked-reviewed-closeout; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=none-TF00-closeout-complete; RemainingProjectMacroSteps=0; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`

owner 已授权冻结路线的最后一个宏观阶段。本计划先接受独立 exact plan review，再以一次静态 report candidate 写入、一次独立 exact report review和一次机械 closeout publication完成 F7；内部 finding 修正属于本宏观阶段，不增加用户可见步骤。

## Authority boundary and applicable inputs

- execution baseline HEAD=`7098a3ce14478f21868ca61da6a27aab78a12cee`；detached HEAD 与现有 working tree 保持不变。
- 根 `AGENTS.md` 定义 Repository ProjectControl、single-writer、独立审查、验证和外部操作边界。
- current selected accepted Blueprint 是 `veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest=`sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`，AcceptanceRecord identity=`acc91327-c65a-45dd-a99b-c8e9f7ce74d0`、Digest=`sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
- accepted r24 canonical member `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 的 T1-T7 表是原始 hypothesis、required observation 与 veto condition 的唯一 Blueprint 输入；完整 r24 canonical package、package verifier和 AcceptanceRecord共同证明其 integrity与accepted binding。
- F1 的 exact family matrix、pass/fail reducer、`RunOutcome`/`CandidateDisposition`/`HypothesisDisposition` 层级和 T1-T7 全部适用性保持不变。
- F2 current result：T1/T4 各有 passing PostgreSQL 18.6 candidate，reference candidates 保留为 `excluded`，两个 T-level disposition 均为 `pass`。
- [T2/T3/T5 terminal audit](TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md) 已通过 corrected independent `0/0/0` review：三项 disposition 都是 `unknown`，相应 candidate disposition 未形成。
- F5 current result与route closeout：T6=`unknown` 已通过独立 exact result review；后继 exact-container reconciliation 证明三个 task container 均 absent，未删除容器，不改变 T6。
- F6 current closeout：T7 artifact admission 在执行 candidate 前因官方 stable `v0.161.0` 没有唯一匹配的 Darwin arm64 native asset而形成 controlled pre-execution `unknown`；terminal evidence review=`0/0/0`，candidate disposition 未形成。

F7 只汇总和验证这些当前事实。报告不是 Blueprint、Contract、GateSubject、EvidenceBundle、技术选型、兼容承诺、Application 输入或生产成熟度证明。

## Scope

F7 必须形成并审查以下五个自包含输出：

1. `feasibility/tf00/REPORT.md`：人可读报告；
2. `feasibility/tf00/REPORT_INPUTS.json`：所有被消费输入的 path、byte count 与 SHA-256 锁；
3. `feasibility/tf00/TF00_RESULT.json`：T1-T7 唯一 current disposition、candidate/run 摘要和 TF00 reducer；
4. `feasibility/tf00/verify_report.py`：纯标准库、filesystem-only verifier；
5. `feasibility/tf00/tests/test_report.py`：无 Git export、输入漂移、缺失/篡改、重复/额外 hypothesis、错误 candidate/result 和 report/result binding 的对抗验证。

报告必须自包含说明 bound r24 input、候选版本/Digest、环境、seed/fault schedule、预期与实际观测、candidate/run 状态、偏差、cleanup、风险、复现命令与最终 reducer。详细 immutable observations 保留在被锁定输入中，报告不得复制或改写其原始记录。

## Exact terminal model

最终 `TF00_RESULT.json` 恰有七个按 T1..T7 排序的 hypothesis：

| T | disposition | run/candidate basis |
|---|---|---|
| T1 | `pass` | PostgreSQL 三次 pass；reference 三次 fail并归约为 excluded |
| T2 | `unknown` | service/workflow/T2 未运行；candidate disposition not formed |
| T3 | `unknown` | service/workflow/T3 未运行；candidate disposition not formed |
| T4 | `pass` | PostgreSQL 三次 pass；reference 三次 fail并归约为 excluded |
| T5 | `unknown` | 两个 provider 只有 pair definition；无 runs/candidate disposition |
| T6 | `unknown` | F5 r6 candidate summary和12个run IDs保留；mature pass rule未满足 |
| T7 | `unknown` | pre-admission controlled outcome；candidate execution count=0，candidate disposition not formed |

汇总必须是 `pass=2, unknown=5, fail=0`。F1 technical reducer只产生七项 `HypothesisDisposition`；本 F7 Repository ProjectControl closeout消费该向量，因为五项仍为 `unknown`而把 TF00 保持为 `blocked`并保持 BP05未授权。没有 T=`fail`，因此本 closeout 不路由 Blueprint revision。

T1/T4 与 T6 的 candidate summaries 必须逐字从各自 machine result读取；T2/T3/T5/T7 必须明确使用 `candidate_disposition_state=not-formed`，不得伪造空 candidate 为 `unknown` candidate。每项 hypothesis 恰出现一次，禁止 `not_applicable`、多数票或聚合分数。

## Frozen report-input allowlist

`REPORT_INPUTS.json` 只锁以下现有输入；A2 writer必须从实际 bytes计算 size/SHA，不得手填：

- r24完整 portable accepted package：`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/` 下 `00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`、`03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`、`05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`、`06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`、`07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`、`08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`、`DECISIONS.md`、`README.md`、`verify_revision.py` 与 `ACCEPTANCE_RECORD`；
- F1：`feasibility/tf00/README.md`、`CANDIDATES.md`、`runner.py`；
- F2：`f2/LOCKS.md`、`f2/F2_RESULT.json`、`f2/POSTGRES_OBSERVATION.json`、`f2/REFERENCE_OBSERVATION.json`；
- F3：`f3/artifacts.lock.json`、`f3b1_successor_r4/RUNTIME_OBSERVATION.json`；
- F4/T2-T5 closeout：`plans/TF00_F4_CONTROLLER_STATIC_INVENTORY_ASSESSMENT.md`、`plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md`；
- F5：`f5_r6/LOCKS.json`、`f5_r6/F5_OBSERVATION.json`、`f5_r6/F5_RESULT.json`、`plans/TF00_F5_R6_CONTAINER_RECONCILIATION_CORRECTION.md`、`plans/TF00_F5_ROUTE_DISPOSITION_AND_F6_SELECTION.md`；
- F6：`f6_t7_admission_v1/ATTEMPT_STARTED.json`、`EVIDENCE_MANIFEST.json`、`OFFICIAL_EVIDENCE.bundle`、`PREEXECUTION_OUTCOME.json`、`REQUEST_POLICY.json`、`plans/TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md`。

这 35 个 input path 是 exact set，必须按 repository-relative path字典序唯一出现。不得把 `STATUS.md`、`plans/README.md`、主 TF00 计划、本 F7 计划、Git metadata、临时 review manifest或外部网页作为 report authority input。这样 closeout publication 不会造成 report input self-reference。

## Workflow, ownership and exact publication state machine

The canonical detail serializer uses exactly this field order for every reachable state; it joins
`key=value` pairs with ASCII `; ` and adds no field:

`DetailFieldOrder=CloseoutInput,TargetDispositionVector,TargetTF00State,InitialPlanReviewState,InitialPlanReviewCounts,InitialPlanReviewManifestSHA256,InitialPlanReviewFindings,InitialPlanReviewMinorFindings,CorrectedPlanReviewState,CorrectedPlanReviewCounts,CorrectedPlanReviewManifestSHA256,CorrectedPlanReviewFindings,CorrectedPlanReviewMinorFindings,FinalPlanReviewState,FinalPlanReviewCounts,FinalPlanReviewManifestSHA256,FinalPlanReviewFindings,FinalPlanReviewMinorFindings,PlanState,ReportWriteAuthorization,A2ValidationState,A2ValidationReason,ReportCandidateManifestSHA256,ReportSHA256,ReportInputsSHA256,TF00ResultSHA256,VerifierSHA256,ReportTestsSHA256,ReportCandidateState,InitialReportReviewState,InitialReportReviewCounts,InitialReportReviewManifestSHA256,InitialReportReviewFindings,InitialReportReviewMinorFindings,ReportCorrectionAuthorization,CorrectedReportReviewState,CorrectedReportReviewCounts,CorrectedReportReviewManifestSHA256,CorrectedReportReviewFindings,CorrectedReportReviewMinorFindings,ReportReviewState,TF00CloseoutState,RuntimeAuthorization,NetworkAuthorization,InstallAuthorization,BP05Authorization,CommitAuthorization,NextAction,RemainingProjectMacroSteps,NoAutomaticStepExpansion,NoAutomaticCorrection`

Angle-bracket values below are the only replaceable values. Counts come from the named exact review;
SHA-256 values come from locally computed bytes; `*_OR_NONE` becomes literal `none` when empty. An
in-progress A3 candidate uses literal `external-review-subject` in its two candidate-manifest fields so
the external exact-byte manifest can hash all four readers without self-reference; the reviewed state
replaces both with that manifest's computed `sha256:` value. Every review must return, in addition to
prose, one unique canonical id for each finding. A finding id matches
`[a-z0-9][a-z0-9-]*`; publishers sort ids lexicographically and join them with `+`, or use `none` for an
empty class. Counts match `[0-9]+/[0-9]+/[0-9]+`; digests match `sha256:[0-9a-f]{64}`, except the two
explicit in-progress candidate-manifest sentinels above. No serialized value may contain whitespace, control characters, backticks, `;` or `=`. Fixed template literals and
computed artifact values must satisfy the same restriction. A review without valid unique ids is an
invalid review and cannot authorize publication. No publisher may reorder, omit, add, interpret or
normalize a field.

`A2ValidationReason` is `none` on success. On failure it is the nonempty subset of the following frozen
codes, retained in this exact order and joined with `+`: `input-set`, `input-path-safety`,
`input-integrity`, `r24-verification`, `result-schema`, `source-binding`, `report-binding`, `compile`,
`tests`, `no-git-export`, `diff-check`, `protected-path-drift`, `prohibited-side-effect`. Each A2 check
has exactly the corresponding code; the writer records every failed check, so there is no first-error
or prose-selection decision.

### A1 final plan review

The current primary task is the only ProjectControl writer for the four readers. Three prior exact
reviews were `2/1/0`, `1/0/0` and `1/1/0`; the third was rejected because value grammar and the single
correction authorization were ambiguous. The owner's standing instruction to finish this last macro
step authorizes this third correction, which receives one final independent review. Minor findings do
not block; their reviewer-supplied canonical ids are serialized by the grammar above. The only
terminal mappings are:

`A1PassTuple={tf00-f7-report-closeout, accepted, plan-reviewed-report-write-authorized, four-path-ProjectControl}; A1PassToken=tf00-f7-report-closeout-plan-accepted-v1`

`A1PassDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=owner-granted-active; A2ValidationState=not-started; A2ValidationReason=none; ReportCandidateManifestSHA256=none; ReportSHA256=none; ReportInputsSHA256=none; TF00ResultSHA256=none; VerifierSHA256=none; ReportTestsSHA256=none; ReportCandidateState=not-created; InitialReportReviewState=not-started; InitialReportReviewCounts=none; InitialReportReviewManifestSHA256=none; InitialReportReviewFindings=none; InitialReportReviewMinorFindings=none; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=not-started; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=generate-report-candidate; RemainingProjectMacroSteps=1-including-this-closeout; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


`A1FailTuple={tf00-f7-report-closeout, blocked, final-plan-review-failed, four-path-ProjectControl}; A1FailToken=tf00-f7-report-closeout-final-plan-review-failed-v1`

`A1FailDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=failed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=blocked; ReportWriteAuthorization=not-granted; A2ValidationState=not-started; A2ValidationReason=none; ReportCandidateManifestSHA256=none; ReportSHA256=none; ReportInputsSHA256=none; TF00ResultSHA256=none; VerifierSHA256=none; ReportTestsSHA256=none; ReportCandidateState=not-created; InitialReportReviewState=not-started; InitialReportReviewCounts=none; InitialReportReviewManifestSHA256=none; InitialReportReviewFindings=none; InitialReportReviewMinorFindings=none; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=not-started; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=owner-decision-required; RemainingProjectMacroSteps=1-blocked; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


A1 pass directly consumes the owner authorization for A2. A1 fail grants no further automatic plan
correction and creates no report output.

### A2 report candidate

The same primary task is the only writer for the five report outputs. It must: verify r24 and its
AcceptanceRecord without Git; generate the 35-input manifest from actual bytes; generate the result;
generate the report; write verifier/tests; run compile, tests, verifier and no-Git export. It does not
read credential values, run candidates, access network or modify existing evidence.

A2 validation failure has exactly this terminal mapping:

`A2FailTuple={tf00-f7-report-closeout, blocked, report-candidate-validation-failed, four-path-ProjectControl-plus-five-report}; A2FailToken=tf00-f7-report-closeout-a2-validation-failed-v1`

`A2FailDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=failed; A2ValidationReason=<A2_FAILURE_CODES>; ReportCandidateManifestSHA256=none; ReportSHA256=none; ReportInputsSHA256=none; TF00ResultSHA256=none; VerifierSHA256=none; ReportTestsSHA256=none; ReportCandidateState=validation-failed-preserved; InitialReportReviewState=not-started; InitialReportReviewCounts=none; InitialReportReviewManifestSHA256=none; InitialReportReviewFindings=none; InitialReportReviewMinorFindings=none; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=not-started; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=owner-decision-required; RemainingProjectMacroSteps=1-blocked; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


A2 validation success has exactly this review-subject mapping:

`A3CandidateTuple={tf00-f7-report-closeout, in_progress, report-candidate-awaiting-independent-review, four-path-ProjectControl-plus-five-report}; A3CandidateToken=tf00-f7-report-closeout-report-candidate-v1`

`A3CandidateDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=external-review-subject; ReportSHA256=<REPORT_SHA256>; ReportInputsSHA256=<REPORT_INPUTS_SHA256>; TF00ResultSHA256=<TF00_RESULT_SHA256>; VerifierSHA256=<VERIFIER_SHA256>; ReportTestsSHA256=<REPORT_TESTS_SHA256>; ReportCandidateState=validated-awaiting-independent-review; InitialReportReviewState=awaiting-independent-review; InitialReportReviewCounts=not-available; InitialReportReviewManifestSHA256=external-review-subject; InitialReportReviewFindings=not-available; InitialReportReviewMinorFindings=not-available; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=awaiting-independent-review; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=complete-initial-report-review; RemainingProjectMacroSteps=1-including-this-closeout; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


### A3 independent report review and closeout

An independent reviewer recomputes input hashes, r24 acceptance, T1-T7 reduction, source/result/report
bindings, negative tests, no-Git export and prohibited side effects. The reviewer returns prose plus a
unique canonical id for each finding under the grammar above. Minor findings do not block. Direct pass
uses:

`A3DirectPassTuple={tf00-f7-report-closeout, accepted, report-reviewed-tf00-blocked-closeout, four-path-ProjectControl-plus-five-report}; A3DirectPassToken=tf00-f7-report-closeout-reviewed-v1`

`A3DirectPassDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; ReportSHA256=<REPORT_SHA256>; ReportInputsSHA256=<REPORT_INPUTS_SHA256>; TF00ResultSHA256=<TF00_RESULT_SHA256>; VerifierSHA256=<VERIFIER_SHA256>; ReportTestsSHA256=<REPORT_TESTS_SHA256>; ReportCandidateState=accepted; InitialReportReviewState=passed; InitialReportReviewCounts=<INITIAL_REPORT_REVIEW_COUNTS>; InitialReportReviewManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; InitialReportReviewFindings=<INITIAL_REPORT_REVIEW_FINDINGS_OR_NONE>; InitialReportReviewMinorFindings=<INITIAL_REPORT_REVIEW_MINORS_OR_NONE>; ReportCorrectionAuthorization=not-granted; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=passed; TF00CloseoutState=blocked-reviewed-closeout; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=none-TF00-closeout-complete; RemainingProjectMacroSteps=0; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


Initial blocker/major uses:

`A3InitialFailTuple={tf00-f7-report-closeout, in_progress, report-review-failed-correction-authorized, four-path-ProjectControl-plus-five-report}; A3InitialFailToken=tf00-f7-report-closeout-report-review-failed-v1`

`A3InitialFailDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; ReportSHA256=<REPORT_SHA256>; ReportInputsSHA256=<REPORT_INPUTS_SHA256>; TF00ResultSHA256=<TF00_RESULT_SHA256>; VerifierSHA256=<VERIFIER_SHA256>; ReportTestsSHA256=<REPORT_TESTS_SHA256>; ReportCandidateState=rejected-preserved; InitialReportReviewState=failed; InitialReportReviewCounts=<INITIAL_REPORT_REVIEW_COUNTS>; InitialReportReviewManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; InitialReportReviewFindings=<INITIAL_REPORT_REVIEW_FINDINGS>; InitialReportReviewMinorFindings=<INITIAL_REPORT_REVIEW_MINORS_OR_NONE>; ReportCorrectionAuthorization=granted-once; CorrectedReportReviewState=not-started; CorrectedReportReviewCounts=none; CorrectedReportReviewManifestSHA256=none; CorrectedReportReviewFindings=none; CorrectedReportReviewMinorFindings=none; ReportReviewState=failed-correction-authorized; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=write-single-report-correction; RemainingProjectMacroSteps=1-including-this-closeout; NoAutomaticStepExpansion=true; NoAutomaticCorrection=false`


The one allowed correction then uses:

`A3CorrectionTuple={tf00-f7-report-closeout, in_progress, report-correction-candidate-awaiting-independent-review, four-path-ProjectControl-plus-five-report}; A3CorrectionToken=tf00-f7-report-closeout-report-correction-candidate-v1`

`A3CorrectionDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=external-review-subject; ReportSHA256=<CORRECTED_REPORT_SHA256>; ReportInputsSHA256=<CORRECTED_REPORT_INPUTS_SHA256>; TF00ResultSHA256=<CORRECTED_TF00_RESULT_SHA256>; VerifierSHA256=<CORRECTED_VERIFIER_SHA256>; ReportTestsSHA256=<CORRECTED_REPORT_TESTS_SHA256>; ReportCandidateState=corrected-validated-awaiting-independent-review; InitialReportReviewState=failed; InitialReportReviewCounts=<INITIAL_REPORT_REVIEW_COUNTS>; InitialReportReviewManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; InitialReportReviewFindings=<INITIAL_REPORT_REVIEW_FINDINGS>; InitialReportReviewMinorFindings=<INITIAL_REPORT_REVIEW_MINORS_OR_NONE>; ReportCorrectionAuthorization=consumed; CorrectedReportReviewState=awaiting-independent-review; CorrectedReportReviewCounts=not-available; CorrectedReportReviewManifestSHA256=external-review-subject; CorrectedReportReviewFindings=not-available; CorrectedReportReviewMinorFindings=not-available; ReportReviewState=awaiting-corrected-independent-review; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=complete-corrected-report-review; RemainingProjectMacroSteps=1-including-this-closeout; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


Corrected pass uses:

`A3CorrectedPassTuple={tf00-f7-report-closeout, accepted, report-reviewed-tf00-blocked-closeout, four-path-ProjectControl-plus-five-report}; A3CorrectedPassToken=tf00-f7-report-closeout-reviewed-v1`

`A3CorrectedPassDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=<CORRECTED_REPORT_CANDIDATE_MANIFEST_SHA256>; ReportSHA256=<CORRECTED_REPORT_SHA256>; ReportInputsSHA256=<CORRECTED_REPORT_INPUTS_SHA256>; TF00ResultSHA256=<CORRECTED_TF00_RESULT_SHA256>; VerifierSHA256=<CORRECTED_VERIFIER_SHA256>; ReportTestsSHA256=<CORRECTED_REPORT_TESTS_SHA256>; ReportCandidateState=accepted; InitialReportReviewState=failed; InitialReportReviewCounts=<INITIAL_REPORT_REVIEW_COUNTS>; InitialReportReviewManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; InitialReportReviewFindings=<INITIAL_REPORT_REVIEW_FINDINGS>; InitialReportReviewMinorFindings=<INITIAL_REPORT_REVIEW_MINORS_OR_NONE>; ReportCorrectionAuthorization=consumed; CorrectedReportReviewState=passed; CorrectedReportReviewCounts=<CORRECTED_REPORT_REVIEW_COUNTS>; CorrectedReportReviewManifestSHA256=<CORRECTED_REPORT_CANDIDATE_MANIFEST_SHA256>; CorrectedReportReviewFindings=<CORRECTED_REPORT_REVIEW_FINDINGS_OR_NONE>; CorrectedReportReviewMinorFindings=<CORRECTED_REPORT_REVIEW_MINORS_OR_NONE>; ReportReviewState=passed; TF00CloseoutState=blocked-reviewed-closeout; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=none-TF00-closeout-complete; RemainingProjectMacroSteps=0; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


Corrected blocker/major uses:

`A3CorrectedFailTuple={tf00-f7-report-closeout, blocked, report-correction-review-failed, four-path-ProjectControl-plus-five-report}; A3CorrectedFailToken=tf00-f7-report-closeout-report-correction-review-failed-v1`

`A3CorrectedFailDetail=CloseoutInput=t1-t4-pass-plus-t2-t3-t5-t6-t7-reviewed-unknown; TargetDispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown; TargetTF00State=blocked; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/1/0; InitialPlanReviewManifestSHA256=sha256:70240dc6e10fc324e23c62abec33e425276aefe20b0090431ae10c8ed8dcdfbf; InitialPlanReviewFindings=publication-state-map-plus-blueprint-authority-input-plus-negative-test-closure; InitialPlanReviewMinorFindings=none; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/0/0; CorrectedPlanReviewManifestSHA256=sha256:4c84e4938d8a7a018c974174a077262137df6f037520a57fd138728d352183d6; CorrectedPlanReviewFindings=incomplete-publication-state-map; CorrectedPlanReviewMinorFindings=none; FinalPlanReviewState=passed; FinalPlanReviewCounts=<FINAL_PLAN_REVIEW_COUNTS>; FinalPlanReviewManifestSHA256=<FINAL_PLAN_REVIEW_MANIFEST_SHA256>; FinalPlanReviewFindings=<FINAL_PLAN_REVIEW_FINDINGS_OR_NONE>; FinalPlanReviewMinorFindings=<FINAL_PLAN_REVIEW_MINORS_OR_NONE>; PlanState=accepted; ReportWriteAuthorization=consumed; A2ValidationState=passed; A2ValidationReason=none; ReportCandidateManifestSHA256=<CORRECTED_REPORT_CANDIDATE_MANIFEST_SHA256>; ReportSHA256=<CORRECTED_REPORT_SHA256>; ReportInputsSHA256=<CORRECTED_REPORT_INPUTS_SHA256>; TF00ResultSHA256=<CORRECTED_TF00_RESULT_SHA256>; VerifierSHA256=<CORRECTED_VERIFIER_SHA256>; ReportTestsSHA256=<CORRECTED_REPORT_TESTS_SHA256>; ReportCandidateState=corrected-rejected-preserved; InitialReportReviewState=failed; InitialReportReviewCounts=<INITIAL_REPORT_REVIEW_COUNTS>; InitialReportReviewManifestSHA256=<A2_REPORT_CANDIDATE_MANIFEST_SHA256>; InitialReportReviewFindings=<INITIAL_REPORT_REVIEW_FINDINGS>; InitialReportReviewMinorFindings=<INITIAL_REPORT_REVIEW_MINORS_OR_NONE>; ReportCorrectionAuthorization=consumed; CorrectedReportReviewState=failed; CorrectedReportReviewCounts=<CORRECTED_REPORT_REVIEW_COUNTS>; CorrectedReportReviewManifestSHA256=<CORRECTED_REPORT_CANDIDATE_MANIFEST_SHA256>; CorrectedReportReviewFindings=<CORRECTED_REPORT_REVIEW_FINDINGS>; CorrectedReportReviewMinorFindings=<CORRECTED_REPORT_REVIEW_MINORS_OR_NONE>; ReportReviewState=failed-terminal; TF00CloseoutState=not-published; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; NextAction=owner-decision-required; RemainingProjectMacroSteps=1-blocked; NoAutomaticStepExpansion=true; NoAutomaticCorrection=true`


Any semantic input, disposition, allowlist or reducer change is outside these mechanical mappings and
requires a new exact candidate review. Corrected A3 failure allows no automatic correction. The
`external-review-subject` amendment only removes an impossible SHA self-reference; it changes no input,
disposition, reducer, output allowlist or authorization, and the independent A3 reviewer reviews this
plan amendment together with the exact nine-path report candidate.

## Verification

A2/A3 至少验证：

1. 35个allowlist path是 exact set、字典序唯一、repository内 regular non-symlink file，实际 bytes/SHA与manifest一致，无重复、遗漏、额外输入或 path traversal；r24 portable verifier证明完整package digest与AcceptanceRecord；
2. `TF00_RESULT.json` canonical JSON、exact schema/keys、T1-T7顺序和唯一性、candidate/run summaries、2/5/0计数与 reducer正确；
3. F2 machine result、F5 result、F6 preexecution outcome与 reviewed ProjectControl closeout没有被报告改写；
4. `REPORT.md` 包含 input manifest/result digest、r24 identity、环境、版本、seed/fault schedule、实际观测、cleanup、偏差、风险和复现命令；
5. verifier不读取Git、不访问网络、不运行candidate；无 Git临时export可单独通过；
6. tests覆盖缺失/额外/重复 allowlist path、duplicate-key JSON、symlink/path traversal、输入篡改/错误digest、重复/额外/缺少T项、错误disposition/candidate、错误summary、`TF00_RESULT.json`与`REPORT_INPUTS.json` digest换配，以及report/result脱钩；
7. `git diff --check`、Python compile、F1/F2/F5/F6相关现有verifier或安全只读验证按适用范围通过；
8. `spec/blueprint/`、`spec/contract/`、`modules/`没有本步骤diff；无新 `__pycache__`、scratch、listener、process、container、VM或secret。

## Stop conditions

输入 hash/bytes漂移、任一 disposition与 current reviewed事实冲突、source machine result无法解析、报告依赖 Git history、无 Git export失败、review有未关闭 blocker/major、意外 candidate/network/runtime side effect或四 reader不同步时立即停止并保留可审查diff。不得通过删减 unknown、重跑实验、降低规则或改写历史证据完成 closeout。

## Rollback

未提交时仅撤销本计划的四路径 ProjectControl增量和五个 F7 output。若未来在 owner 明确授权下提交后需回滚，使用新的显式 Commit；不得重写共享历史或删除既有实验/终态证据。

## Deviations and residual risks

- report closeout不会消除 T2/T3/T5/T6/T7 的证据缺口；它只把缺口准确冻结为 current `unknown`。
- F2/F5/F6 原始结果使用不同阶段本地 schema；F7 verifier只归一化报告索引，不把它们反向定义为 Contract。
- 旧 rejected plans/candidates保留为历史，但不进入 report authority allowlist；current report只消费本计划列出的终态证据。

## Next action and fixed count

A1 通过后直接执行 A2/A3；本宏观阶段完成时：`NextAction=none-TF00-closeout-complete; RemainingProjectMacroSteps=0; NoAutomaticStepExpansion=true`。
