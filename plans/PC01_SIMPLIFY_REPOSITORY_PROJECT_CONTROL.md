# PC01 简化 Repository ProjectControl

## 目标

删除 Veronica 仓库自定义的 `validate-project-control.sh`，将 Repository ProjectControl 的机械检查收敛为标准 Git 检查、与切片相关的验证命令和按风险执行的只读审查，降低项目早期的治理成本。

## 授权与输入

- 仓库：`/Users/echo/Projects/shell-echo/veronica`，分支 `main`。
- 起点 ReadinessRevision：`35f243fab01fb25120e62d08102987ee16398290`。
- 仓库所有者已在当前 Codex 任务中明确同意移除仓库专用校验脚本并同步简化 ProjectControl 文档。
- PC00 与既有 ReadinessRevision 中记录的 validator/Manifest 只描述对应历史 Commit，不因本切片而失效，也不约束本切片完成后的前向流程。

## Scope

- 删除 `scripts/validate-project-control.sh`。
- 从当前治理规则、术语、计划索引和 BP00-BP05 中删除对自定义校验器、校验器 Digest 和稳定文件 Manifest 的强制依赖。
- 将 `ROADMAP.md` 中 Blueprint 退出条件和后继仓库切片派发条件改为当前 Repository ProjectControl 规则。
- 保留计划先行、精确范围、标准验证、必要审查、停止条件、Rollback、剩余风险和 Git Commit 锚定。
- 将 PC00 标记为历史 Bootstrap 记录，避免其历史命令被解释为当前入口。
- 在本切片完成后重新记录 BP00 的当前就绪依据；不复用已经失效的旧 ReadinessRevision。

## Non-goals

- 不修改 README、REFERENCES 或 Veronica 的产品定位。
- 不修改 Blueprint、Contract、Application、`modules/` 或任何运行时代码。
- 不弱化 Blueprint -> Contract -> Application 的权威顺序和成熟度边界。
- 不建立 CI、pre-commit hook 或新的自定义校验框架。
- 不重写、删除或追溯否定既有 Git 历史。

## 所有权边界

允许修改：

- `AGENTS.md`
- `ROADMAP.md`
- `TERMINOLOGY.md`
- `STATUS.md`
- `plans/README.md`
- `plans/PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md`
- `plans/PC01_SIMPLIFY_REPOSITORY_PROJECT_CONTROL.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
- `scripts/validate-project-control.sh`（删除）

其他路径只读。

## 实施顺序

1. 先提交本计划、索引以及 BP00 Readiness 失效记录，使交付前提可审查。
2. 在后继提交中完成 Scope 内治理简化并删除脚本。
3. 运行标准验证，检查实际路径、文档链接、残留强制引用和历史证据边界。
4. 在本计划中记录结果、偏差、剩余风险和 BP00 的新就绪依据后提交。

本切片是仓库所有者授权的前向治理变更，不是 Veronica 平台 Gate、BlueprintRevision 或产品成熟度声明。

## 验证

- `git diff --check <计划提交> HEAD` 以及 `git diff --check`
- `git status --short --branch`
- `git diff --name-status <计划提交> HEAD`，结果必须完全落入所有权边界
- 检查 Markdown 本地链接存在
- 检查当前规则不再要求 `scripts/validate-project-control.sh`、校验器 Digest 或稳定文件 Manifest
- 检查 `README.md`、`REFERENCES.md`、Blueprint、Contract、Application 和 `modules/` 无变更
- 人工审查历史证据仍明确限定于历史 Commit，且没有成熟度提升

## 停止条件

- 出现无法归因的工作树或暂存区变更。
- 实际路径超出所有权边界。
- 删除脚本后仍有当前流程依赖它才能派发或验收。
- 修改触及任一 Non-goal，或把标准 Git 检查夸大为架构、契约、可靠性或生产证据。

## Rollback

交付提交前可撤销未提交修改。形成提交后如需恢复脚本或旧规则，必须使用新的显式 Git Commit，不改写历史；恢复前应证明自定义脚本确有独立消费者、CI 或审计价值。

## 剩余风险

- 不再生成仓库全量内容 Manifest，机械可重复性低于 PC00 阶段。
- 标准检查仍不能判断架构语义，复杂或高风险切片仍需要独立审查和领域测试。
- 如果未来出现多团队并行、外部审计或发布合规需求，可能需要引入 CI 中的通用检查，但不应默认恢复当前自定义脚本。

## 完成记录

- 基线 Commit：`50d4c27a35cd5ecb575e19da23fdd9d45a5eac2a`。
- 第一版交付候选：Commit `6f692d6f12a310c46baf96796efb28f769ebed02`，Tree `c095ebbf3eadfe74f8da7832072cce1561d8e782`。
- 第一版实际范围：`AGENTS.md`、`TERMINOLOGY.md`、`STATUS.md`、`plans/README.md`、PC00、PC01、BP00-BP05，以及删除 `scripts/validate-project-control.sh`，共 13 个路径，全部位于当时的所有权边界。
- 第一版标准验证：`git diff --check`、基线到交付候选的路径核对、Markdown 本地链接检查、当前规则残留引用检查、Non-goals 只读路径检查均于 `2026-08-05T17:16:40+08:00` exit `0`。
- 独立审查：对精确 Commit `6f692d6f12a310c46baf96796efb28f769ebed02` 的结论为 `blocked`。P1 是 `ROADMAP.md` 仍将已退役的 ProjectControl Gate/Evidence、AcceptanceRevision 和 DeliveryRevision 作为当前 Blueprint 退出及后继派发条件；P2 是 `AGENTS.md` 的“自定义提交脚本”不能准确指代被删除的仓库专用校验脚本。
- 偏差：第一版计划把 `ROADMAP.md` 列为 Non-goal，但独立审查证明该文件包含与本切片目标直接冲突的当前规则；因此停止复用旧验证结果，并通过独立计划更正提交扩大 Scope 和所有权边界。
- 计划更正：Commit `d353ae123cb695ca5df910685582ee5a73726aa4` 将 `ROADMAP.md` 纳入 Scope 和所有权边界，并记录第一版审查结论；恢复条件已经满足。
- 最终交付：Commit `13a3a173a8f7a56a12fe5c58d40fa0cee27e2963`，Tree `67e59c2e6e91b98586dd313e9218d2881aba3a34`，Parent `d353ae123cb695ca5df910685582ee5a73726aa4`。
- 最终实际范围：相对基线共 14 个路径，即 `AGENTS.md`、`ROADMAP.md`、`STATUS.md`、`TERMINOLOGY.md`、`plans/README.md`、PC00、PC01、BP00-BP05，以及删除 `scripts/validate-project-control.sh`；全部位于更正后的所有权边界。
- 最终标准验证：基线祖先、`git diff --check`、完整 14 路径、Non-goals、脚本删除、当前规则残留引用、Markdown 本地链接、工作树、暂存区和未跟踪文件检查于 `2026-08-05T17:32:43+08:00` 全部 exit `0`。
- 最终独立审查：对精确 Commit `13a3a173a8f7a56a12fe5c58d40fa0cee27e2963` 的结论为 `accepted`，无 P0、P1 或 P2 finding；审查确认 `ROADMAP.md` 只替换 Repository ProjectControl 语义，Veronica 平台 Contract Gate/Evidence 和成熟度链未修改。
- 当前状态：`accepted`。PC01 已关闭；BP00 保持 `planned`，直到后继独立 readiness 提交以本关闭记录所在 Commit 作为新基线。
- 剩余风险：删除全量内容 Manifest 后不再机械证明整个仓库快照；未来只有出现明确的 CI、外部审计或发布合规需求时才评估通用自动化检查。
