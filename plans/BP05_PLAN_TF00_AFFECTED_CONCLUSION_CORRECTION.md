# BP05 plan TF00 affected-conclusion correction

## Status

`accepted / reviewed-route-closed`。本切片由仓库所有者授权，独立于已关闭的
[BP05 affected-conclusion assessment](BP05_AFFECTED_CONCLUSION_SUCCESSOR_ASSESSMENT.md)。
这是一个受限的 ProjectControl 计划修正，不是 BP05 Blueprint candidate 或 TF00 后继执行。

## Goal

把 [BP05 当前计划](BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md) 中“任一 TF00
`fail/unknown` 阻止全部 BP05 开始”的过宽表述，改为 accepted r24
`ADR-BP00-005-R2` 的受影响结论规则。保留五项 `unknown` 的阻塞，准确指出可以另行规划的
结论无关工作，以及 BP05 canonical writer、最终接受和 CT00 的当前边界。

## Scope

1. 更新 BP05 计划的当前状态、适用 TF00 输入和过时的 F3B2-F7 进度描述。
2. 在 BP05 计划中列出 T1-T7 的当前 disposition、受影响结论和分开的语义 owner；
   T3 分开 BP01 client、BP03R1 late usage、BP04 delivery/reconnect，T6 分开 BP01
   Workspace、BP03 Credential/isolation、BP04 Resource Lifecycle Authority。
3. 把可规划范围限于以后另行索引和授权的 ProjectControl 准备工作：分层 Witness
   结构、TF00 consumption matrix 的阻塞单元、runtime composition classification。
4. 同步 BP05 计划的验证、停止条件和剩余风险；T5 Kernel portability 与 exact-target
   Extension 双层影响和空目标集合下的 T7 义务继续有效。
5. 在 `plans/README.md` 和 `STATUS.md` 索引本切片并同步 BP05 当前状态。

## Non-goals

- 不创建或修改 Blueprint、Contract、Application、Module、TF00 报告或技术资产。
- 不授权 BP05 canonical writer、CT00、Kernel freeze、任何 Gate/Evidence 或成熟度。
- 不执行、重试或修复 TF00 候选；不联网、安装、读取凭据或启动 runtime。
- 不选择数据库、workflow engine、Provider、Sandbox、观测后端或其他技术。
- 不把 TF00 `pass` 当作架构权威，不把 `unknown` 改成 `pass`、`fail` 或
  `not_applicable`。

## Applicable authority and inputs

- 根 `AGENTS.md`、`STATUS.md`、`plans/README.md` 和本切片计划。
- accepted r24 `veronica-blueprint-kernel-v1-revision-0024`，Blueprint Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`；
  authority=`veronica-repository-owner`，AcceptanceRecord=
  `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`，record Digest=
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`。
  特别消费 `ADR-BP00-005-R2` 与 BP01-BP04 的精确 owner 边界。
- 已审查的 TF00 v2 package：`feasibility/tf00/REPORT.md` Digest=
  `sha256:75e704d14f8cb1f7520e385aec5d843051fd7a34c09e9d53331a2d9f3e6530a4`，
  `REPORT_INPUTS.json` Digest=
  `sha256:b78537b79c9fcf3af3948a28ff8da31c11b394aed19393cabd9a946661ab22f6`，
  `TF00_RESULT.json` Digest=
  `sha256:d11e6fa7304cf4a55dba29e22f9bdf79911cb74ff6e359e5a9a22c738655c6f7`。
  结果为 T1/T4=`pass`、T2/T3/T5/T6/T7=`unknown`、`blocked-terminal`、
  `bp05_authorized=false`。
- 已接受的 [affected-conclusion assessment](BP05_AFFECTED_CONCLUSION_SUCCESSOR_ASSESSMENT.md)
  仅为本次 ProjectControl 范围和审查输入；它不替代 r24 架构权威。
- BP05 当前计划仅是被修正的 planned asset，不自行提供新的架构事实。

## Ownership boundary

唯一可写路径为：

1. `plans/BP05_PLAN_TF00_AFFECTED_CONCLUSION_CORRECTION.md`
2. `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
3. `plans/README.md`
4. `STATUS.md`

其余路径只读。当前 execution baseline 在执行任务上下文临时锁定，不写入长期项目文档。

## Bounded completion

本切片只有 **1 个宏观步骤**：形成四路径 correction candidate、验证并接受独立 exact-Commit
审查，然后机械同步终态并关闭。允许一次不扩展范围的同阶段修正；如仍有 blocker/major，记录
finding 并关闭为 `blocked`。审查和修正不自动增加宏观步骤或授权后继。

该步骤已完成；当前剩余 **0 个宏观步骤**。

## Validation and review

- 以完整 trusted tuple 运行 r24 accepted-consumption verifier。
- 运行 TF00 portable report verifier 和 23 项 report tests；确认恰好七项、`2 pass / 5 unknown / 0 fail`、
  `blocked-terminal` 与 `bp05_authorized=false`。
- 对照 accepted r24 和已审查映射，逐项检查 BP05 计划中 T1-T7 的 disposition、owner 和
  affected conclusion，特别核查 T3/T6、T5/T7 与 positive-only recovery。
- 检查四路径 allowlist、Markdown 本地链接、UTF-8/LF/final LF、无尾随空格与
  `git diff --check`。
- 未参与写入者对精确 candidate Commit 做独立审查。任何 blocker/major 在允许的一次同范围修正后
  仍未关闭即不得接受。
- 确认 r24、TF00、Blueprint、Contract、Application、Module 和外部状态未改变。

独立 exact-Commit review=`0 blocker / 0 major / 0 minor`。r24 accepted-consumption、
TF00 portable verifier、23 项 report tests、四路径链接/格式和 `git diff --check` 均通过；
无需同阶段修正。此审查只是 Repository ProjectControl 验证，不提升 BP05、TF00 或平台成熟度。

## Stop conditions

- accepted r24 trusted tuple 或 TF00 v2 输入漂移、无效或不再 current。
- 把 `unknown` 用作正向支持、把 T1/T4 `pass` 提升为架构权威，或遗漏一个 T ID。
- 合并 T3/T6 的事实 writer 与消费/可靠性 writer，或因空 target set 删除 T5 Kernel
  portability/T7 obligation。
- 允许当前计划修正直接派发 BP05 canonical writer、关闭未知结论、接受 BP05 或规划 CT00。
- 需要修改四路径外文件、引入技术选型或执行外部操作才能完成。
- 必要独立审查仍有 blocker/major。

命中时保留可审查 diff，记录精确恢复条件；不自动派发新路线。

## Rollback

提交前只撤销本切片四路径差异。已提交或被后继消费后，使用新的显式修订切片，
不重写共享历史或修改 accepted r24/TF00 输入。

## Deviation

旧 BP05 计划把任一 TF00 `fail/unknown` 视为全局开工禁令，与 accepted
`ADR-BP00-005-R2` 的受影响结论规则不一致。本修正只收窄 ProjectControl 准备工作的
停止范围，保留所有未闭合的 Witness/freeze 结论；它不把 BP05 提升为可接受状态。

## Remaining risk

- T2、T3、T5、T6、T7 的技术可行性仍未知，所影响的 Witness/freeze 结论不能关闭。
- 如果 accepted applicability mapping 缺失或冲突，具体单元继续 fail closed，可能要求精确上游
  Blueprint/ADR owner 修订。
- Runtime composition classification 可能暴露新的 BP00-BP04 authority gap。
- 即使此计划修正通过，BP05 canonical writer 仍需单独索引、验证和授权；BP05 最终接受与 CT00
  仍取决于受影响结论的闭合。

## Next action

本切片无后续步骤。下一项如继续架构工作，应另行索引受限的 BP05 ProjectControl readiness，
只处理结论无关的 Witness 结构、blocked consumption matrix 与 runtime composition classification；
五项受影响结论和 canonical writer 仍未获准。
