# TF00 F5 route disposition and F6 next-unit selection

- 状态：`accepted`
- 阶段：`f5-completed-reviewed-unknown-f6-selected`
- 日期：2026-09-18
- 当前状态：
  `CurrentF5RouteDispositionAndF6Selection={f5-route-disposition-and-f6-selection, accepted, f5-completed-reviewed-unknown-f6-selected, four-path-ProjectControl}; token=f5-route-disposition-and-f6-selection-accepted-v1`
- 当前明细：
  `RouteInput=f5-sandbox-technical-correction-r6-result-reviewed-unknown-v1-plus-f5-r6-container-reconciliation-correction-accepted-v1; InitialCandidateReviewState=failed; InitialCandidateReviewCounts=0/1/0; InitialCandidateManifestSHA256=sha256:15150c6f418fc6f2353188121035b87230c8047e45d0b07d8f80b3147e42b35e; InitialFinding=tf00-in-progress-versus-blocked-state-conflict; CorrectedCandidateReviewState=passed; CorrectedCandidateReviewCounts=0/0/0; CorrectedCandidateManifestSHA256=sha256:1c93ab45fc052bdb3aa5e27a2b3d0748bcbdffd0d30ddbc67b12d56ab7d2381a; T6Disposition=unknown-reviewed-unchanged; F5TerminalState=completed-reviewed-unknown; TF00CurrentState=blocked; T6RetryAuthorization=not-granted; NewT6RouteAuthorization=not-granted; NextUnitSelection=F6-T7-selected-readiness-not-dispatched; F6DispatchAuthorization=not-granted; F6TechnicalWriteAuthorization=not-granted; CloseoutProjectControlAuthorization=F6-readiness-plan-only; RuntimeAuthorization=not-granted; NetworkAuthorization=not-granted; InstallAuthorization=not-granted; InventoryQualificationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; ValidationState=passed; ValidationSummary=four-current-readers-plus-r6-eight-plus-reconciliation-plus-diff-cache-scratch; RemainingMacroStepsAfterThis=3; NoAutomaticSeparateCorrection=true`

## Scope

本切片只对已经完成并经独立审查的 F5/T6 结果作终态路线处置，并选择下一个仍有独立信息价值的 TF00 单元。
它不创建、修改或执行任何技术候选，不读取外部来源，不调用 Docker，不形成新的 observation/result，也不修改既有
immutable F5 baseline、technical 或 runtime 文件。

若本切片通过独立 exact review：

1. F5/T6 以 `completed-reviewed-unknown` 终止；T6 的唯一 current `HypothesisDisposition` 继续为 `unknown`。
2. reconciliation 只证明 exact task containers 当前不存在；它不补回 r6 缺失观测，不把 T6 提升为 `pass`。
3. r6 invocation 已消费且 `NoRetry=true`；没有新 accepted upstream、候选输入和独立索引 successor 时，不建立另一条 T6 路线。
4. TF00 current progression/acceptance 为 `blocked`；不受该 blocker 影响的 ProjectControl closeout 可以继续。BP05、inventory/qualification 与更高成熟度工作均不授权。
5. 下一个独立单元选择 F6/T7 vendor-neutral observability feasibility。该选择只允许后继建立并审查 F6 readiness/dispatch
   计划，不授权 F6 文件写入、dependency acquisition、runtime、network、collector/backend 启动或任何外部副作用。

## 适用权威输入与已核实事实

- accepted Blueprint r24 的 T6 要求 Lease、fencing、scope、destroy、reconnect 与 crash recovery；cleanup 不可证明是 veto。
- TF00 主计划规定：任一 T 项 `unknown` 时 TF00 保持 blocked 且 BP05 不得开始；实验结果只能淘汰候选，不能形成技术选型或成熟度结论。
- r6 exact runtime result 已通过独立 `0/0/0` review：T6=`unknown`、Docker candidate=`unknown`、reference=`pass`，result SHA-256=
  `831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b`，review manifest SHA-256=
  `536cf091b1f9917ab2c0cf4d293dbe02a8237587ed0e6b78ffe2d8cd2b8b4ebd`。
- r6 reconciliation correction 已接受：三个 exact task container 均已证明 absent，`DeletionCount=0`；该事实只闭合残留资源风险。
- 当前 T1/T4=`pass`；T2/T3 未形成 disposition；T5 的 current route result 是 `bounded-universe-inconclusive`，并非 T5
  `HypothesisDisposition`；T6=`unknown`；T7 尚未开始。F7 report 仍要求 T1-T7 各有且仅有一个 current disposition。

## 路线判断

重新运行 T6 不会修复已经审查成立的缺失观测，且违反已冻结的 one-shot/NoRetry 边界。自动创建新 T6 candidate 也缺少新的
accepted upstream 或新的候选资格输入，只会重复已有路线。因此 F5 应按真实结果终止，而不是继续累加 correction。

F6/T7 与 F3、F4、F5 的候选结果相互独立，并且最终 F7 report 仍需要 T7 的唯一 disposition。即使 T6 已使 TF00 不能
`accepted`，完成 T7 仍能封闭 r24 要求的可行性边界，并避免把“TF00 无法通过”误写成“T7 无需评估”。因此选择 F6 是当前
唯一有新增决策信息且不消费 F3/F4/F5 失败路径的后继动作。

本切片完成后的三个固定宏观步骤为：

1. F6/T7 readiness、受限实验与 disposition closeout；其内部计划、候选、执行和结果审查属于一个宏观阶段。
2. 对仍缺失的 T2/T3 与 T5 做 terminal-disposition audit；只能消费届时有效的 immutable 结果，不能把未运行或路线受阻伪装为
   `pass`。若需要新实验，必须另行索引且不改变三个宏观阶段的计数。
3. F7 self-contained report、exact independent review 与 TF00 closeout；由于 T6=`unknown`，预期 TF00 终态为 `blocked`，BP05
   仍不得开始，除非未来 accepted upstream 发生实质变化并触发新的 TF00 identity。

## Non-goals 与授权边界

- 不重跑、修补或重新归约 F5/T6；不调用 Docker，不处理 image/container/volume/network。
- 不直接形成 T2/T3/T5/T7 disposition，不生成 F7 report，不改 Blueprint/Contract/Application/Module/Gate/Evidence。
- 不授权 F6 technical writer、runtime、network、安装、凭据、外部服务、付费操作、commit、push、PR、部署或发布。
- 不把 cleanup absence、reference pass 或 route selection 提升为 T6 pass、TF00 acceptance、technology selection 或 maturity。

ProjectControl writer 仅可修改本计划、`plans/README.md`、`STATUS.md` 与
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`。execution baseline 为 detached HEAD
`7098a3ce14478f21868ca61da6a27aab78a12cee`；既有用户修改和其他未跟踪资产保持不变。

## 初次独立审查与同切片修正

初次 exact candidate review=`0 blocker / 1 major / 0 minor`，candidate manifest SHA-256=
`15150c6f418fc6f2353188121035b87230c8047e45d0b07d8f80b3147e42b35e`。唯一 finding 是同一候选同时把 TF00 写为
`in_progress`并引用 T6=`unknown` 必须使 progression=`blocked` 的规则。初次 candidate 被拒绝；其四文件 SHA 与 finding 已在当前明细中保留。

owner 对本路线判断的既有授权继续覆盖同一 scope 内的状态纠正；本修正不新增独立 correction 计划，也不增加宏观步骤。corrected
candidate 统一发布 `TF00CurrentState=blocked`，并明确只有不受该 blocker 影响的 ProjectControl closeout 可继续；F6 仍只处于待审
next-unit selection，不获得 dispatch、technical write、runtime 或 network 授权。

## 验证、审查与停止条件

候选验证要求：四处 current tuple/detail 唯一一致；r6 technical six、两个 runtime 文件和 reconciliation current detail 保持不变；
实际新增/修改路径限于上述四个 ProjectControl 文件；`git diff --check` 通过；无新增 Python cache 或 task scratch。

一名未参与 F5 修改的 reviewer 对 exact 四文件 candidate 做独立可靠性/边界审查。只在 review=`0/0/0` 时把本切片置为
`accepted`、F5 置为 `completed-reviewed-unknown` 并发布 F6 selection。任何 finding 都使本切片 `blocked`，candidate 保留可审查，
F5/T6 的既有 reviewed `unknown` 不变；不得自动新增 correction 或启动 F6。

输入、scope、NoRetry、T6 disposition、reconciliation result 或 F6 独立性发生漂移时立即停止。ProjectControl 记录错误只通过新的
显式变更修正，不改写 runtime result 或共享历史。无 Commit 授权。
## Corrected review 与终态

corrected v2 exact candidate independent review=`0 blocker / 0 major / 0 minor`；526-byte compact manifest SHA-256=
`1c93ab45fc052bdb3aa5e27a2b3d0748bcbdffd0d30ddbc67b12d56ab7d2381a`。审查确认全局 TF00 current state 唯一为
`blocked`，route slice 的 `in_progress` 只表示待审候选；T6、reconciliation、NoRetry、T1-T7 当前状态和三个剩余宏观阶段准确，
且没有授权 F6 执行、BP05、inventory/qualification 或新 T6 route。

机械终态发布后，本切片为 `accepted`，F5=`completed-reviewed-unknown`，F6/T7=`selected-readiness-not-dispatched`。四处
current tuple/detail一致，r6 technical six与两个runtime files、reconciliation计划均未漂移；`git diff --check`、cache/scratch
检查通过。TF00 继续为 `blocked`，无 Commit 授权。
