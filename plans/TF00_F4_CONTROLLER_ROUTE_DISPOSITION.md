# TF00 F4 controller route disposition

## 状态与决策

`blocked`

`CurrentF4ControllerRouteDisposition={f4-controller-route-disposition, blocked, plan_review_failed, four-path-static-ProjectControl}; token=f4-controller-route-disposition-plan-review-failed-v1`

`RouteInput=retire-custom-standard-workflow; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=0/5/0,slot2=1/3/0}; PlanReviewEffectiveCounts=1/4/0; ControllerInventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-successor; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticSuccessor=true`

本计划是`TF00-F4-STANDARD-WORKFLOW-RESEARCH`在`blocked-no-r3r5`后的独立ProjectControl切片。它接受的唯一路线决策是：
停止自制shell/Perl standard-workflow，只评估当前环境或仓库已存的成熟controller/supervisor能力。它不是R3R5，
不继承SetupIntent、H04、preflight attempt或source授权。

## 适用输入

- 根`AGENTS.md`的Repository ProjectControl、成熟机制优先、变更、review与外部操作规则。
- [F4 standard-workflow Provider research](TF00_F4_STANDARD_WORKFLOW_RESEARCH.md)，当前完整文件SHA-256=
  `sha256:9b3979e99622a80c44ea10be98f5889f43b16d5c690d3d5998e3ce40b40932d3`。只消费其当前状态、R3R4双审finding、
  quarantined residue和`blocked-no-r3r5`停止条件；不消费rejected candidate为可执行输入。
- [F4 source-research execution prerequisite delivery](TF00_F4_SOURCE_RESEARCH_EXECUTION_PREREQUISITE_DELIVERY.md)，SHA-256=
  `sha256:0e729f0876a226b0a4e681d92cea1c43890885f4e44705c1496eb0c676aaab92`；只消费其已交付boundary，不继承历史授权。
- source execution identity保持`f4-provider-maturity-materiality-source-execution-v1`；本计划不重置reservation、attempt或证据计数。

任一精确输入漂移都在受影响的后继步骤写入前停止。该路线不把现有工具的知名度、一次成功调用或文档声称当作能力证明。

## Scope

本切片只完成一个问题：是否存在一个已有、可识别版本与来源、不需要当前切片自制process supervisor的
controller，能在future F4 source research之前闭合有界启动、终止、输出与清理证据。

候选inventory必须同时覆盖并区分：

1. 当前Codex/task command surface已提供的process-control与result semantics。
2. 当前host已安装runtime/standard-library的成熟child-process API。
3. 当前仓库已accepted且适用的runner/controller asset。
4. R3R4 custom shell/Perl方向，只作已拒绝对照项，不可重新进入候选。

对每个候选必须得到一个required-only capability row：
`candidate_id,origin,version_or_revision,availability_evidence,license_or_platform_basis,launch_ownership,deadline_scope,
terminal_state_domain,stdout_semantics,stderr_semantics,byte_cap_enforcement,cleanup_semantics,raw_receipt_semantics,
environment_binding,upgrade_exit_boundary,decision,reasons`。

候选只有同时满足下列要求才能为`qualified`：

- 启动前就建立可归属的child/process-group ownership，launch失败不会产生无主进程。
- 唯一absolute deadline覆盖launch、stream read、wait、termination与cleanup，后继路径不得重开计时窗口。
- terminal state至少区分`exited,signaled,launch-failed,deadline-expired,no-terminal-proof`，不用伪造exit code表示缺失终态。
- stdout/stderr分离且作为raw bytes处理；完整、截断、缺失与tool-display clipping可明确区分。
- byte cap在无界内存增长之前执行，并定义cap后继续drain、终止或完成的唯一行为。
- deadline或异常后能产生可复核的cleanup/absence result；无法证明无orphan时必须是否定或unknown。
- argv、environment、working directory、tool identity和完整stream receipt可在不依赖临场推测的情况下绑定。
- 来源、版本、license/platform basis、升级和退出边界可记录；私有对象不会变成Veronica平台事实。

## Non-goals

- 不启动或试运行任何被评估controller及其child/target process；不运行H04、preflight、source、network、browser/CUA、
  package manager或环境安装。标准的只读文件/状态核对命令只能用于Repository ProjectControl验证。
- 不编写controller、wrapper、launcher、schema implementation、test、Blueprint、Contract、Application或Module。
- 不清理、删除、覆盖或读取quarantined `.f4-research-capture-parent` leaf内容；只允许核对既存identity记录。
- 不将controller适合性提升为Provider maturity、source result、T5 disposition、TF00 acceptance或BP05 input。
- 不授权stage、Commit、push、PR、部署或外部发布。

## 固定阶段与步骤上限

`D0` route-decision plan candidate：写入本计划、当前读者与原计划handoff；不执行inventory。

`D1` exact-plan independent review：两名fresh reviewer审查同一候选，两份均为`0 blocker / 0 major / 0 minor`才能进入D2。

`D2` bounded read-only inventory and assessment candidate：只读核对上述三类已存候选，生成完整capability rows、候选比较、
偏差和唯一terminal decision candidate。不允许用动态child-process probe补证。

`D3` assessment independent review and closeout：两名fresh reviewer审查同一D2 candidate。两份均`0/0/0`后只允许发布下列一个
terminal decision；本计划随后停止，不自动实施controller或创建修正successor。

D0完成后只剩D1、D2、D3三步。任一步失败即终止，步骤数不再增长。

## Terminal decision

D2只能生成下列一个决定：

- `existing-controller-qualified`：恰有一个已有候选满足全部要求，其identity、能力证据、未闭合风险和Adapter边界已完整记录。
- `controller-route-inconclusive`：没有候选得到足够完整、当前且可复核的证据；不把未知当作否定或肯定。
- `controller-route-infeasible`：所有已存候选都有已证明的硬缺口，且custom方向已由R3终止。

`existing-controller-qualified`只允许owner后续考虑一个新的实施切片；不在本计划内授权实施。其他两个决定都使F4继续blocked。

## 所有权边界

D0 writer白名单为：

- `plans/TF00_F4_CONTROLLER_ROUTE_DISPOSITION.md`
- `plans/TF00_F4_STANDARD_WORKFLOW_RESEARCH.md`
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`
- `plans/README.md`
- `STATUS.md`

D1与D3 reviewer只读。D2唯一writer只能append本计划内的inventory/assessment section；如需更改Scope、候选类、capability row、
terminal decision集合或Non-goals，立即停止，不在D2临场改计划。现有无关working-tree内容不属于本计划所有权。

## 验证与review

D0自检至少包含：

- `git diff --check`、HEAD与三棵树核对，以及实际变更路径白名单。
- 原计划current SHA、`blocked-no-r3r5`、R3R4 `0/2/1`与quarantine/absent状态核对。
- Scope、Non-goals、17字段capability row、8类qualification requirement、三个terminal decision与D0-D3唯一性。
- 五个current reader的ID、状态、停止条件和“无source/execution/Commit授权”一致。

D1与D3必须使用精确候选snapshot并分类blocker/major/minor。任一份非0/0/0都使当前候选immutable rejected并终止本计划；
不允许原位修正或自动派生successor。

## 停止条件

出现任一情况即停止：输入漂移；D1/D3任一finding；候选来源或版本不可证明；需要安装package或查询network；
需要启动被评估controller或target child process才能补齐核心能力证据；需要读取source或quarantined leaf；需要自制controller；
结论不能归约为唯一terminal decision；
或无法证明本计划未引入外部副作用。停止后保留可审查diff并记录恢复条件，不扩展步骤。

## Rollback、偏差与剩余风险

本步只有ProjectControl文档变更，未被下游消费前可回退该diff；已提交或被消费后只允许通过新的显式切片回退，不重写共享历史。
当前偏差是F4 source research仍无qualified controller；旧residue仍在但被quarantine；F3B2另行blocked；TF00与BP05不会因本计划提升状态。
即使未来得到`existing-controller-qualified`，仍需要独立实施计划、安全/供应链核对、一次性执行授权和执行后review。

## D1 independent plan review results

两名fresh reviewer只读审查同一五文件候选。snapshot revision=
`f4-controller-route-disposition-d0-five-file-candidate-v1`，canonical JSON及末尾LF的SHA-256=
`sha256:770875ff39b878ac4fd11ae3d7df479de27bf97da05af38d5e0e3c6085c78299`。两份审查均复算五文件bytes/SHA、
两个锁定输入与candidate snapshot，确认无drift且`git diff --check`通过。

原始结果分别为`0 blocker / 5 major / 0 minor`与`1 blocker / 3 major / 0 minor`；有效去重为
`1 blocker / 4 major / 0 minor`。D1要求两份址0/0/0，因此plan candidate immutable rejected，不进入D2。

- blocker：计划没有可执行的review/closeout publication writer。D1与D3 reviewer只读，D2 writer又只能在本计划内追加
  inventory/assessment；D1后的review状态、D3后的terminal publication及五reader同步没有owner、阶段或白名单。
  按D0-D3定义无法形成自包含closeout。
- major 1：候选集没有闭包。四类未覆盖host已安装的standalone controller、supervisor、OS service、utility或SDK，
  runtime/stdlib类也没有冻结具体runtime、搜索根、枚举和排除规则。D2无法证明盘点有界或支持“所有已存候选”结论。
- major 2：17字段row没有为各capability evidence冻结`supports/contradicts/unknown`域、candidate decision枚举与reducer，
  也无法无歧义表达argv、cwd、environment与tool identity的独立绑定。因此qualified、证据不足和已证硬缺口无法可复核地区分。
- major 3：terminal decision不穷尽。`existing-controller-qualified`只处理恰有一个qualified candidate，没有定义两个或更多
  候选同时qualified时的选择规则或multi-qualified decision。
- major 4：`controller-route-inconclusive`与停止条件冲突。来源/版本不可证明或需要动态probe才能补齐核心证据
  本应为证据不足情形，但停止条件要求立即停止，使预定的inconclusive terminal decision无法发布。

两份审查共同确认候选未重新引入R3R5或custom controller，五reader状态一致，旧residue identity未变，
attempt-2 parent仍absent；未修改文件或运行controller、target process、preflight、source、network、browser/CUA或cleanup。
适用输入中的`sha256:9b3979...32d3`是D0 dispatch时受审候选锁；本review result同步后，旧计划current reader的完整文件
SHA-256=`sha256:fc481a1c5ec7f2043f69cec04296aa2957bda43caa2e2f9c1b0d3590c004de28`。该post-review reader变化不回溯改受审snapshot，
也不能被D2消费，因为D1已失败。
按`NoAutomaticSuccessor=true`与D1停止条件，本路线终止为`blocked-no-automatic-successor`，不原位修正、不进入D2且不自动新增步骤。

## Explicit owner-authorized correction handoff

owner在D1失败终止后明确要求解决finding。该授权不恢复本candidate，也不是自动successor；它只允许独立索引
[F4 controller route disposition correction](TF00_F4_CONTROLLER_ROUTE_DISPOSITION_CORRECTION.md)，以闭合candidate universe、typed evidence/reducer、
multi-qualified terminal、inconclusive/stop与publication writer边界。

`CurrentF4ControllerRouteDispositionCorrection={f4-controller-route-disposition-correction, blocked, plan_review_failed, five-path-static-ProjectControl}; token=f4-controller-route-disposition-correction-plan-review-failed-v1`

`CorrectionInput=owner-explicit-resolution; PlanCandidateState=rejected; PlanReviewState=failed; PlanReviewCounts={slot1=1/4/1,slot2=1/3/2}; PlanReviewEffectiveCounts=2/6/2; InventoryState=not-started; AssessmentState=not-started; TerminalDecision=not-issued; RouteTerminalState=blocked-no-automatic-correction; SourceReadAuthorization=not-granted; ExecutionAuthorization=not-granted; NoAutomaticCorrection=true`

该handoff不授权inventory、controller/target process、preflight、source、network、cleanup、technical writer或Commit。本已拒绝计划不再接收内容修正。
