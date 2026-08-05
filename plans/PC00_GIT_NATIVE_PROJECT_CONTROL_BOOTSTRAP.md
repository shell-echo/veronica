# PC00 Git-native Repository ProjectControl 启动解锁

## 目标

在首个 Git Commit 尚不存在时，以仓库所有者的明确授权执行一次性 pre-R0 治理修复，解除 Repository ProjectControl 对不存在的外部 Authority、Ledger 和递归审计链的依赖，使后继 Blueprint 切片能够通过 Git-native 生命周期被派发和消费。

## Pre-R0 例外

本计划是首个 BootstrapRevision 形成前唯一允许执行的治理切片。它只用于建立可执行的 Repository ProjectControl trust root，不是常规任务状态、Veronica 平台事实或成熟度声明，也不能被后继任务复用为绕过 ReadinessRevision、DispatchRevision、DeliveryRevision 或 AcceptanceRevision 的依据。

仓库所有者已明确授权直接在 `main` 修改并创建必要的本地提交；未授权 push、PR、部署、生产写入或外部发布。

## Scope

- 将 Repository ProjectControl 的 Authority、Git 锚点、验证证据和独立审查职责分离。
- 以现有 BootstrapRevision、ReadinessRevision、DispatchRevision、DeliveryRevision 和 AcceptanceRevision 形成有终点的 Git-native 生命周期。
- 删除首次启动和后继切片对外部 ProjectControl Authority、外部 Ledger、递归 post-commit audit 与独立 consumption decision 的强制依赖。
- 将未来独立 ProjectControl 系统改为只有真实需求和独立 ADR 才可采用的可选能力。
- 增加一个确定性的本地机械验证入口，同时供未来可选 CI 调用。
- 同步修正全部受影响的根治理文档、术语、路线图、状态、计划索引和 BP00-BP05 计划。

## Non-goals

- 不修改 README 项目定位或 REFERENCES 参考项目。
- 不收缩 Kernel 范围，不修改 Interaction、Cancellation、Payload 删除、Evaluation 或 AgentRun 语义。
- 不创建 Blueprint、Contract、Application 或 Module 实现。
- 不建立 CI、外部 Ledger、外部 Authority 或独立 ProjectControl 产品。
- 不形成 Blueprint、Contract、Kernel Freeze 或生产成熟度声明。

## 权威输入

- 仓库：`/Users/echo/Projects/shell-echo/veronica`。
- 分支：`main`，当前尚无 Commit。
- 仓库所有者授权：当前 Codex 任务中对直接修改 `main` 和创建必要本地提交的明确授权。
- 已有 Bootstrap 内容：当前暂存的根文档与 BP00-BP05 计划；`README.md` 和 `REFERENCES.md` 在本切片中只读。
- 讨论结论：Authority、Git anchor、validator evidence、independent review evidence 四者不得互换。

## 阶段与成熟度

本切片只建立 Repository ProjectControl 的可执行治理基线。首个提交形成 BootstrapRevision；独立只读审查通过后，后继提交形成 ReadinessRevision 并使 BP00 具备派发资格。两者都不是 Veronica 平台 GateResult 或 BlueprintRevision。

## 所有权边界

允许修改：

- `AGENTS.md`
- `TERMINOLOGY.md`
- `ROADMAP.md`
- `STATUS.md`
- `plans/README.md`
- `plans/PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
- `scripts/validate-project-control.sh`

只读但纳入 BootstrapRevision：

- `README.md`
- `REFERENCES.md`

其他路径禁止修改。

## 验证

- `bash scripts/validate-project-control.sh staged`
- `git diff --cached --check`
- `git diff --cached --name-status`
- `git diff --cached` 人工范围与语义检查
- 首次提交后运行 `bash scripts/validate-project-control.sh revision HEAD`
- 对 BootstrapRevision 执行独立只读审查，检查范围、残留外部强依赖、递归终止、自引用、成熟度和 Non-goals。

## 证据

- staged 与 BootstrapRevision 的稳定排序 SHA-256 Manifest。
- 本地验证命令、退出码和输出摘要。
- BootstrapRevision Commit。
- 独立只读审查的主体 Commit、审查范围、结论和发现。
- ReadinessRevision 中记录的仓库所有者、授权范围、授权来源、时间、BootstrapRevision 和审查证据引用。

## 停止条件

- 发现无法归因的工作树或暂存区变更。
- 修改路径超出所有权边界，或 README/REFERENCES 内容发生变化。
- 仍有任何正常 Repository ProjectControl 阶段依赖尚不存在的外部 Authority、Ledger 或递归消费链。
- 验证脚本不能对 staged snapshot 和精确 Commit 重复产生一致 Manifest。
- ReadinessRevision 或 AcceptanceRevision 需要记录自身最终 Commit SHA 才能成立。
- 修改混入任一 Non-goal、平台成熟度提升或未经授权的外部操作。
- 独立只读审查存在未关闭的阻塞发现。

## Rollback

BootstrapRevision 形成前，停止并保留可审查的 staged/working diff，不覆盖用户已有 Bootstrap 内容。BootstrapRevision 形成后，任何反转都必须通过新的显式 Git Revision 完成，不重写或删除历史。若独立审查失败，不形成 ReadinessRevision；先修正发现并形成新的 Bootstrap 候选 Revision 后重新审查。

## 剩余风险

- Git-native 治理依赖仓库所有者授权和独立审查纪律，不等于外部合规认证。
- 本地验证脚本只证明机械规则，不能代替架构语义审查。
- Kernel、Interaction、并发和数据边界仍需在 Contract 前由后继 Blueprint 切片收敛。

## 完成记录

由形成 ReadinessRevision 的控制提交填写 BootstrapRevision、validator Digest、Manifest Digest、独立审查引用、仓库所有者授权记录和最终状态；本 BootstrapRevision 不记录自身 Commit SHA。
