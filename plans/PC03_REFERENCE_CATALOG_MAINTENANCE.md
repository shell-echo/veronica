# PC03 维护参考项目目录

## 目标与阶段

在 Veronica 的非权威、只读设计参考目录中补充 OpenCode，并同步 `README.md` 的参考摘要，避免目录与摘要漂移。

- 阶段：Repository ProjectControl 低风险文档维护。
- 状态：`accepted`。
- 本切片不是 Blueprint Candidate、Contract、Application 或任何 Veronica 平台 Gate/Evidence，也不开始 Blueprint。

## 授权与权威输入

- 仓库：`/Users/echo/Projects/shell-echo/veronica`，分支 `main`。
- 基线 Git Commit：`ee4a5dd9cfbb0b12d7ee683774e9c40b0341e535`。
- delivery Git Commit：`84e6f98e7a5e1abcd9b59390c4959970274ef78f`，Parent 为精确基线 Commit，交付路径为 `README.md`、`REFERENCES.md`、`plans/PC03_REFERENCE_CATALOG_MAINTENANCE.md`、`plans/README.md`。
- 启动状态：working、staged、untracked 均为空；仓库无 remote，`main` 无 upstream。
- 仓库所有者已明确授权白名单内的文档修改、delivery 本地 Commit 与本次 closeout 本地 Commit；未授权 push、PR、部署、生产写入或外部发布。
- 仓库权威输入：根 `AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md` 与 `plans/README.md`。
- closeout 输入：总控已对精确 delivery Git Commit 完成普通独立审查，结论为通过且未关闭 finding：blocker=`0`、major=`0`、minor=`0`。该结论只属于 Repository ProjectControl，不是 Veronica 平台审查、GateResult 或 Evidence。
- 外部只读事实输入：截至 2026-08-06，`https://github.com/sst/opencode` 重定向到现行官方仓库 `https://github.com/anomalyco/opencode`；GitHub 仓库元数据声明 MIT License、默认分支 `dev`；上游 README 与文档列明 Build/Plan 权限模式、Subagent、终端和桌面客户端，以及多模型与多 Provider 支持。这些输入不是 Veronica 权威事实。

## Scope

- 先在 `plans/README.md` 索引 PC03，并创建本计划。
- 在 `REFERENCES.md` 的“Agent 与产品参考”中新增 OpenCode，使用精确 URL `https://github.com/anomalyco/opencode`，简洁记录已由上游材料核实的参考方向。
- 在 `README.md` 的“Agent 与产品”参考列表同步加入 OpenCode。
- 保持 OpenManus 既有条目和描述不变；OpenCode 与 OpenManus 由 `README.md` 和 `REFERENCES.md` 已覆盖全部参考项目的全局非权威、非依赖、非源码复用、非兼容与非成熟度边界约束，不新增针对两个项目的专用重复声明。
- 将 `REFERENCES.md` 的“最后核对”日期更新为 `2026-08-06`。
- 记录实际验证、自检结论、偏差、Rollback 和剩余风险。

## Non-goals

- 不重复添加 OpenManus，不重写其描述，不做无关重排或润色。
- 不修改 `STATUS.md`、`AGENTS.md`、`TERMINOLOGY.md`、`ROADMAP.md` 或 BP00-BP05。
- 不创建或修改 `blueprint/`、`contract/`、`application/`、`modules/`。
- 不恢复或创建 `scripts/validate-project-control.sh`，不建立仓库专用 Gate、Evidence 或校验框架。
- 不形成 OpenCode 或 OpenManus 的依赖选择、源码复用、部署、适配、兼容或成熟度结论。
- 不修改 BP00 的 `ready` 状态，不开始 Blueprint。

## 所有权边界

允许修改的精确路径白名单：

- `plans/README.md`
- `plans/PC03_REFERENCE_CATALOG_MAINTENANCE.md`
- `REFERENCES.md`
- `README.md`

其他路径全部只读；同一所有权边界内不并行派发其他写任务。

## 实施阶段

1. 只读核验基线、工作树、remote/upstream、现有引用、禁止目录和外部事实输入。
2. 在 `plans/README.md` 索引 PC03，并创建本计划。
3. 更新 `REFERENCES.md`，再同步 `README.md` 摘要。
4. 执行标准 Git 检查、路径白名单、引用计数、禁止目录/脚本、计划字段和精确 diff 自检。
5. 获得仓库所有者明确授权后创建 delivery Git Commit，同时保持 PC03 为 `in_progress`，避免在 delivery 中预写未知 Commit。
6. 由总控对精确 delivery Git Commit 完成普通独立审查；审查通过且未关闭 finding 为零后，在本计划和索引记录 delivery、验证、审查、偏差、Rollback 与剩余风险，并将 PC03 标记为 `accepted`。
7. 获得仓库所有者明确授权后创建单独的本地 closeout Commit；不预写或声称 closeout Commit 自身 hash，不执行 push 或外部发布。

## 验证

- `git diff --check`
- `git diff --cached --check`
- 验证基线 Commit 存在且是 `HEAD` 祖先。
- 汇总基线到当前 HEAD、working、staged 和 untracked 的精确路径并集，结果必须只包含四个白名单路径。
- 使用 `rg` 核对 OpenCode 精确 URL 在 `README.md`、`REFERENCES.md` 各出现一次，OpenManus 精确 URL 在两文件中仍各出现一次。
- 核对 `README.md` 和 `REFERENCES.md` 的既有全局参考边界保持不变并覆盖 OpenCode 与 OpenManus，且不存在针对两个项目的专用重复声明。
- 核对 `blueprint/`、`contract/`、`application/`、`modules/` 仍不存在，`scripts/validate-project-control.sh` 仍不存在。
- 核对本计划包含 Scope、Non-goals、权威输入/基线 Git Commit、阶段、所有权白名单、验证、停止条件、Rollback、偏差和剩余风险。
- 人工自检基线到 working tree 的精确 diff，确认无 OpenManus 描述重写、无无关重排、无成熟度提升。
- closeout 前验证 delivery Commit 的 Parent、四路径、普通独立审查结论和干净工作树；从 delivery HEAD 到 closeout working/staged/untracked 的路径并集必须只包含 `plans/PC03_REFERENCE_CATALOG_MAINTENANCE.md` 与 `plans/README.md`。
- closeout 提交后验证其 Parent 精确为 delivery Git Commit、只包含上述两个计划路径，working、staged、untracked 均为空。

## 停止条件

- branch 必须始终保持 `main`；delivery 前 HEAD 必须精确等于基线 Git Commit，closeout 前 HEAD 必须精确等于 delivery Git Commit。任何阶段出现非预期 HEAD 或历史漂移、无法归因的 working/staged/untracked 变更，或出现 remote/upstream 时立即停止。
- 实际写入路径超出白名单，或同一所有权边界出现另一写任务。
- OpenCode 官方仓库、许可证、默认分支或参考能力无法由上游材料核实。
- Scope、Non-goals、验证口径或输入发生实质变化。
- 修改需要触及 Blueprint、Contract、Application、Module、BP00 状态或任何平台 Gate/Evidence。

命中任一条件时停止继续写入，保留可审查 diff，并记录原因、恢复条件和未证明风险。

## Rollback

- delivery Git Commit 已形成不可变本地历史；若需撤销 delivery 或本 closeout 记录，必须使用新的显式 Commit，保留其他用户变更且不得重写历史。
- 本切片只维护参考目录，无运行时、数据、部署或生产回滚动作。

## 验证与完成记录

- 启动核验：`git branch --show-current` 返回 `main`；`git rev-parse HEAD` 返回 `ee4a5dd9cfbb0b12d7ee683774e9c40b0341e535`；初始 `git status --short --branch` 仅返回 `## main`；`git remote -v` 无输出；`git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}'` 以预期的 exit `128` 报告无 upstream。仓库内只有根 `AGENTS.md`，无需读取更深层规则。
- 外部事实核验：`curl -sSIL https://github.com/sst/opencode` exit `0`，返回 `301` 且 `location: https://github.com/anomalyco/opencode`；GitHub Repository API exit `0`，返回 `full_name=anomalyco/opencode`、`license.spdx_id=MIT`、`default_branch=dev`；上游 `README.md`、`agents.mdx`、`models.mdx` 与 `providers.mdx` 只读检查 exit `0`，支持本计划记录的 Build/Plan、Subagent、终端/桌面与多模型/多 Provider 参考方向。未执行外部写入。
- 实际变更路径：基线到当前 HEAD、working、staged 和 untracked 的路径并集为 `README.md`、`REFERENCES.md`、`plans/PC03_REFERENCE_CATALOG_MAINTENANCE.md`、`plans/README.md`，恰好等于白名单；`git diff --cached --name-only` 无输出。
- 标准验证：`git rev-parse --verify "$SLICE_BASE_REV^{commit}"` 返回精确基线，`git merge-base --is-ancestor "$SLICE_BASE_REV" HEAD`、`git diff --check "$SLICE_BASE_REV" HEAD`、`git diff --check` 和 `git diff --cached --check` 均 exit `0`。
- 语义验证：`rg` 确认精确 OpenCode URL 在 `README.md`、`REFERENCES.md` 各一次，精确 OpenManus URL 也在两文件各一次；`blueprint/`、`contract/`、`application/`、`modules/` 与 `scripts/validate-project-control.sh` 均不存在；计划要求的 11 个章节标题全部存在。
- 总控独立审查：普通 Repository ProjectControl 文档审查曾发现 1 项 minor，即首轮在 `README.md` 和 `REFERENCES.md` 新增了针对 OpenCode 与 OpenManus 的专用边界句，与既有全局边界重复并扩大 diff；两处专用句已删除，计划改为明确消费既有全局边界。该审查不是 Veronica 平台审查、GateResult 或 Evidence。
- 提交者自检：逐行检查 tracked diff 与完整新计划；OpenManus 表格行相对基线逐字不变，既有全局参考边界保持不变且覆盖新增项目，无专用重复声明、无无关重排、BP00 状态变化、Blueprint 启动、平台 Gate/Evidence 或成熟度提升。当前未关闭 finding：blocker=`0`、major=`0`、minor=`0`。
- delivery：本地 Git Commit `84e6f98e7a5e1abcd9b59390c4959970274ef78f`，Parent=`ee4a5dd9cfbb0b12d7ee683774e9c40b0341e535`，精确包含四个白名单路径；`git diff --check` 对 Parent..delivery exit `0`，提交后 working、staged、untracked 均为空，仓库无 remote/upstream，未 push。
- delivery 独立验收：总控对精确 delivery Git Commit 核验 Parent、四路径、URL 唯一性、OpenManus 基线行、禁止目录/validator 和提交后 Git 状态，结论通过，未关闭 finding 为 blocker=`0`、major=`0`、minor=`0`。这是普通 Repository ProjectControl 审查，不是平台 Gate/Evidence。
- closeout 启动与 working diff 核验：分支为 `main`，HEAD 精确为 delivery Git Commit，启动时 working、staged、untracked 均为空且无 remote/upstream；修改后从 delivery HEAD 到 working/staged/untracked 的路径并集仅为 `plans/PC03_REFERENCE_CATALOG_MAINTENANCE.md` 与 `plans/README.md`，`git diff --check` 和空暂存区的 `git diff --cached --check` 均 exit `0`。
- closeout 后总控核验：总控对精确 closeout Git Commit `029a5b10c5c2a48117a7821b2bf86430672aad9a` 发现 1 项 minor，即原停止条件未区分 baseline、delivery 与 closeout 的阶段性 HEAD 要求；本次后续维护已改为阶段化规则，当前未关闭 finding 为 blocker=`0`、major=`0`、minor=`0`。该核验与修正只属于 Repository ProjectControl，不是 Veronica 平台 GateResult 或 Evidence。
- 偏差：首轮实现曾新增两处不必要的专用重复声明，已按总控 minor finding 收敛；未改变 Scope 的目标、白名单或成熟度边界。
- 当前交付形态：delivery Git Commit 已形成并完成普通独立验收；本次 closeout 仅记录该已知结果并关闭 PC03，不声称自身 Commit hash。PC03=`accepted` 只关闭低风险 Repository ProjectControl 参考目录维护；BP00 仍为 `ready`，Blueprint 未开始，不产生任何 Veronica Gate/Evidence 或成熟度提升。未执行 push、PR、部署、生产写入或外部发布。

## 剩余风险

- 上游仓库的功能、默认分支、许可证和产品形态会继续演进，本目录只反映 `2026-08-06` 的只读核对结果，后续采用前仍需重新核实并完成依赖准入。
- 简短参考方向不能证明架构适配性、实现质量、安全性或 Veronica 的任何成熟度。
- delivery 与 closeout Git 历史仅保存在无 remote 的本地 checkout，尚未 push 或外部发布；PC03 `accepted` 不能据此推导远端持久性、外部可用性或任何更高成熟度。
