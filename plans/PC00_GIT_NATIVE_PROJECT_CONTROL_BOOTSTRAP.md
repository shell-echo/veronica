# PC00 Git-native Repository ProjectControl 启动解锁

> 历史记录：本计划只描述截至 ReadinessRevision `35f243fab01fb25120e62d08102987ee16398290` 的 Bootstrap 过程。PC01 已移除其中的自定义校验器和多段控制 Revision 要求；下列历史命令不再是当前仓库入口。

## 目标

在首个 ReadinessRevision 尚不存在时，以仓库所有者的明确授权建立并修正 BootstrapRevision candidate，解除 Repository ProjectControl 对不存在的外部 Authority、Ledger 和递归审计链的依赖，使后继 Blueprint 切片能够通过 Git-native 生命周期被派发和消费。

## Bootstrap 例外

本计划是首个 ReadinessRevision 形成前唯一允许执行的治理切片。root commit 形成首个 BootstrapRevision candidate；独立审查阻塞时，本计划可执行受限 `bootstrap_correction`，绑定前一 candidate、全部阻塞发现和精确修正范围后形成新的 candidate。它只用于建立可执行的 Repository ProjectControl trust root，不是常规任务状态、Veronica 平台事实或成熟度声明，也不能被后继任务复用为绕过 ReadinessRevision、DispatchRevision、DeliveryRevision 或 AcceptanceRevision 的依据。更早 candidate 保留为不可消费历史；首个 ReadinessRevision 形成后，本例外永久终止。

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
- 分支：`main`。
- 仓库所有者授权：当前 Codex 任务中对直接修改 `main` 和创建必要本地提交的明确授权。
- 首个 BootstrapRevision candidate：`9aeafd9874c04b713125ad2a9edb8807a72b1923`；独立审查结论为 `blocked`，不得被 ReadinessRevision 消费。
- 已有 Bootstrap 内容：root commit 中的根文档与 BP00-BP05 计划；`README.md` 和 `REFERENCES.md` 在本切片中只读。
- Pre-PC00 只读基线证据：任务开始时 staged snapshot 中 `README.md` SHA-256=`1f9b38fb5f84a5e59436239a1e77cd5332d1bec7de17177c17267c641c9bf3b1`、Git blob=`aedf54a8765e1970a964b6bc661bb2ace2abd9a9`；`REFERENCES.md` SHA-256=`01fb330f0519eaf0dc7ef36c332100d10f98f0d9db146f1ff2e94a04251cbeab`、Git blob=`d415d54fe6f06e53caee95186dc6a518dfdb38b1`。两者与 root commit 完全一致；该证据来自 pre-R0 任务记录而非更早 Git Commit，此限制保留为剩余风险。
- 讨论结论：Authority、Git anchor、validator evidence、independent review evidence 四者不得互换。

## 阶段与成熟度

本切片只建立 Repository ProjectControl 的可执行治理基线。root commit 或受限 `bootstrap_correction` 形成 BootstrapRevision candidate；独立只读审查通过后，后继提交形成 ReadinessRevision 并使 BP00 具备派发资格。更早 candidate 不可消费；任一 candidate 与 ReadinessRevision 都不是 Veronica 平台 GateResult 或 BlueprintRevision。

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

`bootstrap_correction` 只能修改上述路径，必须在 Commit message 和本计划审查记录中绑定前一 candidate、阻塞发现与修正范围；不能改变 Scope 或 Non-goals。

只读但纳入 BootstrapRevision：

- `README.md`
- `REFERENCES.md`

其他路径禁止修改。

## 验证

- `bash scripts/validate-project-control.sh staged`
- `git diff --cached --check`
- `git diff --cached --name-status`
- `git diff --cached` 人工范围与语义检查
- candidate 提交后运行 `bash scripts/validate-project-control.sh revision HEAD`
- 对每个最新 BootstrapRevision candidate 执行独立只读审查，检查范围、残留外部强依赖、递归终止、自引用、成熟度和 Non-goals。

## 证据

- staged 与 BootstrapRevision 的稳定排序 SHA-256 Manifest。
- 本地验证命令、退出码和输出摘要。
- 全部 BootstrapRevision candidate Commit 及其可消费/不可消费结论。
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

首个 candidate 形成前，停止并保留可审查的 staged/working diff，不覆盖用户已有 Bootstrap 内容。candidate 形成后，任何反转都必须通过新的显式 Git Revision 完成，不重写或删除历史。若独立审查失败，不形成 ReadinessRevision；在 `bootstrap_correction` 白名单内绑定失败 candidate 与全部阻塞发现，形成新的 candidate 后重新审查。首个 ReadinessRevision 形成后，不得再使用本例外。

## 剩余风险

- Git-native 治理依赖仓库所有者授权和独立审查纪律，不等于外部合规认证。
- 本地验证脚本只证明机械规则，不能代替架构语义审查。
- Pre-PC00 README/REFERENCES 只读基线来自任务记录而非更早 Git Commit，只能由仓库所有者与独立审查共同接受，不能提升为外部审计证明。
- Kernel、Interaction、并发和数据边界仍需在 Contract 前由后继 Blueprint 切片收敛。

## 审查与更正记录

- `9aeafd9874c04b713125ad2a9edb8807a72b1923`：独立审查 `blocked`。PC00 阻塞发现包括状态事实失真、Dispatch 自引用、Readiness 恢复父链不可实现、缺少 bootstrap correction 路径、ProjectControl Gate 前缀冲突、Manifest 白名单未分域、只读基线证据不足和 readiness 必填记录不完整。
- `65f60f4df05c1567ac31f6b909afd3fd64e1d45c`（tree `b41d40f0ce29f63e91f319eee7139f6accbac2ec`）：2026-08-05T16:25:14+08:00 独立只读审查 `blocked`。旧 8 项 PC00 阻塞均已关闭；新增阻塞为 BP00 仍将 BootstrapRevision 限定为首个 Git Commit，以及停止条件未按阶段区分 candidate、ReadinessRevision 与 DispatchRevision。机械验证通过，validator SHA-256=`bd91a6e6bbccae613ed6b55f6812352ebdf51df4b978eb7e152c73ca15cbde82`，Manifest SHA-256=`e914f45f99d196bd05ea2bff852661d13f3af9334da298b1a4609761a8626c75`；该 candidate 不可消费。
- 上述审查同时发现 OperationActorRef、ControlAuthority、Credential/Secret Ref、KernelInternalPort、ProviderResolution 首次激活、ApprovalGrant 并发消费及 ROADMAP 权威边界等 Blueprint/Contract 问题；它们不属于 PC00 修改范围，但在进入 Contract 前必须由 BP00-BP02 收敛。

## 完成记录

- 所选 BootstrapRevision candidate：Commit `fd4cf121cd44b0a4ac0cfda7d2c05c90a2734666`，tree `b290fc6427fc9736f22b67dd1453d505efecc7a9`；更早 candidates 保持不可消费。
- ProjectControlValidationEvidence：`authority_domain=repository_project_control`；`bash scripts/validate-project-control.sh revision fd4cf121cd44b0a4ac0cfda7d2c05c90a2734666` 于 `2026-08-05T16:28:56+08:00` exit `0`；validator SHA-256=`bd91a6e6bbccae613ed6b55f6812352ebdf51df4b978eb7e152c73ca15cbde82`；稳定文件 Manifest SHA-256=`fac66e22bdda691300931d0ab9ba7fd752cf2af35938082f0e5dd89fad973497`；输出 SHA-256=`97aec83db0372bd073a6a08d61c5eda0e535ff5abbb0ac113e0b767117c36368`。
- ProjectControlIndependentReviewEvidence：独立只读 Codex 任务 `/root/governance_terms` 对所选 candidate 及同一 Manifest 完成 PC00-01 至 PC00-10、Revision 终止性、自引用、路径、authority domain、成熟度与 Evidence 复审；完成时间 `2026-08-05T16:31:13+08:00`；结论 `passed`，无 PC00 阻塞发现。延后的 Blueprint/Contract 问题仍未关闭。
- ProjectControlOwnerAuthorization：当前 Codex 任务中的仓库所有者授权直接在 `main` 创建必要本地提交，完成 PC00 并使 BP00 进入 `ready`；来源为用户消息“直接在main分支修改即可”、提交授权及本轮“可以”，授权日期 `2026-08-05`，记录时间 `2026-08-05T16:31:13+08:00`；不包含 push、PR、部署、生产写入或外部发布。
- 最终状态：本记录所在 Commit 自然锚定 ReadinessRevision，不记录自身 SHA；PC00 Bootstrap 例外终止，BP00=`ready`，DispatchRevision 尚未形成。该结果只提供仓库派发资格，不形成 BlueprintRevision、Contract GateResult、Kernel Freeze 或生产成熟度。
