# PC11 Repository ProjectControl 上下文精简迁移

## 状态

`in_progress`。仓库所有者已授权本次一次性治理迁移和必要的本地提交。BP00-BP05 在迁移候选完成独立审查前均保持 `planned`；Blueprint、Contract、Application 与 Module 均未开始。

## Scope

- 先以独立计划提交索引本计划，并在 `STATUS.md`、`plans/README.md` 撤回 BP00 readiness；原因是 governance migration under review，不是 blocked finding。
- 对计划提交之 Parent 中的 PC00-PC10 做逐项语义审计，区分当前有效义务、仍待 BP00-BP05 关闭的问题，以及可由 Git 重建的纯仓库历史。
- 将仍有唯一有效语义的治理或架构验收义务最小迁移到当前职责文档，不新增架构结论、Contract 语义或成熟度声明。
- 精简根 `AGENTS.md`、`STATUS.md`、`plans/README.md` 与 BP00-BP05，移除长期文档中的 Git 历史复制和默认历史重放要求。
- 对 BP00-BP05 逐节语义审查：删除重复 ProjectControl 流水、重复成熟度免责声明、由其他 BP 唯一拥有的重复验收文字，以及已由根规则或计划索引统一规定的通用流程；保留各 BP 独有且足以独立派发验收的 Scope、Non-goals、责任边界、Fixture/证据、停止条件和未关闭风险。
- 检查 BP00-BP05 的责任是否互斥、依赖是否清楚；真正冲突或唯一语义迁移需求只进入覆盖矩阵，不擅自形成新的架构决定。
- 候选删除 PC00-PC10 与本临时计划；历史仅由 Git 保存，不创建 archive 或 HISTORY 文件。
- 形成语义覆盖矩阵和上下文缩减证据，并以独立候选提交交给未参与修改者只读审查。

## Non-goals

- 不启动或修改 Blueprint 内容，不启动 BP00，不创建 `spec/`、`contract/`、`application/`、`modules/`、源码、脚本或翻译资产。
- 不定义或修改平台 Gate、Evidence、Decision、Profile、生命周期、资格或生产语义，不提升任何成熟度。
- 不重写 `README.md` 或 `docs/` 架构内容；只有发现 PC 历史造成的唯一当前义务或无关历史残留时，才允许最小同步适用指导文档。
- 不创建长期 PC11、历史摘要、归档或新的仓库专用校验器。
- 不 push、不创建 PR、不部署、不执行生产写入或外部发布，不修改 Git 配置，不 amend、rebase、reset 或重写历史。

## 权威输入与执行基线

- 仓库所有者对本次一次性迁移、两个本地提交、独立审查前停止以及外部操作禁令的明确授权。
- 根 `AGENTS.md` 的仓库协作规则，以及当前 `STATUS.md`、`plans/README.md`、PC00-PC10、BP00-BP05 和相关项目指导文档。
- Blueprint -> Contract -> Application 权威顺序与各层成熟度边界保持不变；Repository review 只构成仓库候选 closeout 输入。
- execution baseline 以“首次索引本计划的计划 Commit 之 Parent”表达，并由 Git 拓扑在执行与审查时临时解析；不把解析值写入 tracked 文档。

## 阶段

1. `plan`：只新增本计划并同步 `STATUS.md`、`plans/README.md`；形成独立计划提交后冻结三路径。
2. `audit`：对 execution baseline 中 PC00-PC10 的每项语义建立覆盖/待决/丢弃分类，不按关键词判定。
3. `migration`：在白名单内完成最小迁移、精简和删除，保持 BP00-BP05=`planned`。
4. `candidate`：完成 staged 与冻结提交验证，形成候选提交后停止，等待未参与修改者对精确候选独立只读审查。

本计划不包含 closeout 或 readiness 恢复阶段；候选不得提前恢复 BP00 `ready`。

## 所有权边界

### 计划阶段写路径

- `STATUS.md`
- `plans/README.md`
- `plans/PC11_PROJECTCONTROL_CONTEXT_SIMPLIFICATION.md`

### 候选累计写路径

- `AGENTS.md`
- `STATUS.md`
- `plans/README.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
- `plans/PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md` 至 `plans/PC10_GIT_INDEPENDENT_BLUEPRINT_VERIFICATION.md` 的删除
- 本计划的删除
- 仅在语义审计证明必要时，对现有 `README.md` 或 `docs/*.md` 作最小同步

根 `AGENTS.md` 是本阶段唯一允许存在的 `AGENTS.md`。同一所有权边界只允许本任务一个 writer；总控任务与未来 reviewer 保持只读。

## 语义覆盖要求

覆盖矩阵逐项记录来源 PC、语义类别、当前责任路径、处置及依据：

- 已进入当前治理或架构验收要求的义务，必须指向承载完整语义的当前路径；仅出现同名术语不算覆盖。
- 尚未关闭的问题，必须保留在 BP00-BP05 的 Scope、验证、证据、停止条件或剩余风险中，并给出唯一主要责任。
- Git SHA、Parent/candidate/closeout/readiness、任务身份、命令流水、失败重跑、历史状态和重复成熟度免责声明等纯历史，明确以“Git 可重建且不承担当前职责”为丢弃理由。
- BP 间重复内容必须区分全局通用流程、其他 BP 的唯一责任和真正共享接口；前两类分别由根规则/索引或唯一责任 BP 承载，共享接口只保留本 BP 所需的输入输出边界，不复制另一 BP 的完整验收。
- 如有效语义仅存在于待删 PC 文件，必须先最小迁移到正确职责文档；不得借迁移替未来 Blueprint 或 Contract 作决定。

## 验证

- 启动及每次提交前确认当前 branch/HEAD、working/staged/untracked、单一 worktree、无 remote/upstream、无 Git lock 与第二 writer；出现不明漂移即停止。
- 验证计划提交的 Parent/path、候选提交的 Parent/path，以及 execution baseline 至候选的累计路径均符合阶段白名单。
- 对 working、cached、各阶段 Parent diff、execution baseline 累计 diff 执行 `git diff --check`，对两个提交执行 `git show --check`。
- 检查全部 tracked Markdown 的 40 位小写十六进制串命中为零，历史任务身份字段命中为零；任何例外必须具有与 ProjectControl 历史无关的独立语义说明。
- 解析全部 tracked Markdown 相对链接，确认删除 PC 文件后无悬空引用。
- 确认 `STATUS.md`、计划索引和 BP00-BP05 均为 `planned`，且 Blueprint、Contract、Application、Module 明确未开始。
- 人工复核语义覆盖矩阵，确认当前义务有责任路径、纯历史有丢弃理由，且结论不是关键词命中推导。
- 确认根 `AGENTS.md` 唯一，禁止目录、源码、脚本和翻译资产未因本任务创建。
- 记录迁移前后 tracked 文件数量、Markdown 文件数量、目标文件字节数和 40 位 SHA 命中数量，证明上下文实际减少。
- 分别记录 BP00-BP05 优化前后的字节数、行数和删除内容类别，证明减少的是不必要上下文而不是只删除 Hash。
- 确认 Repository review 未被表述为 Blueprint/Contract Gate、Evidence 或成熟度。
- 候选提交后确认 working/staged/untracked 全空，并再次核验无 remote/upstream、单一 worktree、无 lock/第二 writer。

## 停止条件

- branch、HEAD、三棵树、worktree、remote/upstream、Git lock 或 writer 现场出现无法解释的漂移。
- 计划提交 Parent/path、候选 Parent/path或累计路径超出白名单。
- 发现无法为当前有效义务指定现行责任路径，或必须新增架构结论、Contract 语义、平台 Gate/Evidence 才能删除 PC 文件。
- 发现 BP00-BP05 状态不一致、Blueprint/Contract/Application/Module 已被启动，或本迁移被用来提升成熟度。
- 需要创建禁止目录、源码、脚本、翻译、archive/HISTORY，或需要修改 Git 配置、重写历史、执行外部操作。
- 候选验证失败且无法在既定 Scope 内修复，或独立审查出现未关闭 finding。

## Rollback

计划提交形成前可撤销未提交修改。计划提交或候选提交形成后，只能使用新的显式提交回滚，不重写历史；若候选已被下游消费，先索引独立回滚计划。删除的 PC 文件仍可从 Git 历史恢复，但不得为方便回滚在当前工作树创建副本或归档。

## 偏差

- 当前无 Scope、Non-goals、输入、所有权或验证偏差。

## 剩余风险

- 语义迁移只能保存和重新分配既有责任，不能证明任何 Blueprint 架构结论正确或 Contract 可执行。
- 删除长期 PC 文档后，历史调查需按需查询 Git；这是本迁移有意接受的成本，不应重新转化为默认启动成本。
- BP00-BP05 的未关闭架构问题仍需各责任切片处理；本候选及后续 Repository review 均不关闭这些问题。
- 候选必须等待未参与修改者对精确提交独立只读审查；在审查与后续显式 closeout 前，本迁移不 `accepted`，BP00 不恢复 `ready`。
