# PC05 文档权威与 Blueprint 语言治理

## 状态

`accepted`。writer threadId=`019fd622-c4e4-73f1-992f-a3848d90930a`、hostId=`local`。启动基线为 `main@88fe9b16ace8154242228fa0fd7332202453a0e5`；计划提交 `7ae0744ba199ff411b651c55107a948b7658d78b` 与原治理和路径迁移候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 已形成。reviewer threadId=`019fd640-9dba-78e0-a09b-ead75d1796ea`、hostId=`local` 对原候选的独立只读审查结论为 blocker=`0`、major=`1`、minor=`0`，该候选未被 closeout；随后形成 replan Commit `c6c1f0b5b1987ec070a583f5f2a16290b82d0e81` 和修正候选 `355df87dfceee08b7b8e79f753a21ba0d92b6cdb`。同一 reviewer 对 Parent 精确为 replan Commit 的修正候选完成重新独立只读审查，结论 blocker=`0`、major=`0`、minor=`0`，原 BP04 旧路径 major 已关闭且无新 finding。PC05 closeout Commit `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 的 Parent 精确为修正候选，提交路径精确为本计划、`plans/README.md`、`STATUS.md`，冻结验证全部通过。该 closeout 现在作为 BP00 readiness source；PC01-PC05=`accepted`，BP00=`ready`，BP01-BP05=`planned`，Blueprint 尚未开始。

本切片因用户主动扩大文档信息架构与 Blueprint/ADR 语言权威输入，将 BP00 从 `ready` 调整为 `planned`，原因记录为 **readiness withdrawn for replanning**，不是阻塞 finding。PC04 closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 保留为历史 readiness source；当前 readiness source 已更新为实际 PC05 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed`。BP00 已在独立 readiness Commit 中恢复为 `ready`，但该 readiness Commit 不预写自身 SHA、不充当或提前锁定 execution baseline；Blueprint 仍未开始，只有用户另行明确派发后才允许 `ready -> in_progress`。

本切片只属于 Repository ProjectControl 文档信息架构与 Blueprint/ADR 语言权威治理，不形成 Blueprint Candidate、BlueprintRevision、ADR Decision Revision、Contract、GateResult、EvidenceBundle、EvidenceManifest 或任何平台成熟度结论。

## 目标

- 将长期项目术语、路线图和参考目录迁移到 `docs/`，以简洁索引明确各文档职责与权威等级。
- 保持根 `AGENTS.md`、`README.md`、`STATUS.md` 以及顶层生命周期资产的位置与职责清晰；目录位置本身不决定权威性。
- 在 BP00 开始前固定语言治理输入：BlueprintRevision 的规范成员文本和 ADR Decision Revision 的规范文本使用英文，同时保留 BP00 对精确成员集合、ADR 成员关系及两类独立 identity/Digest 的决定责任。
- 明确翻译与本地化延期到未来独立计划，不把翻译资产或治理纳入本切片或 BP00 acceptance。

## Scope

- 创建并索引 PC05，记录授权、精确基线、阶段、白名单、验证、停止条件、Rollback、偏差与剩余风险。
- 第一阶段仅在本计划、`plans/README.md`、`STATUS.md` 中记录 PC05=`in_progress`、BP00=`planned`、readiness withdrawn for replanning、历史 readiness source 与 BP00 暂停派发。
- 第二阶段新增 `docs/README.md`，只提供文档导航、职责和权威边界。
- 将 `TERMINOLOGY.md`、`ROADMAP.md`、`REFERENCES.md` 分别移动为 `docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`docs/REFERENCES.md`；除移动所必需的相对链接修正外，原语言和实质语义保持不变。若发现必须进行内容性修改，立即停止并报告范围变化。
- 更新当前有效的必读顺序、文档职责、导航链接、BP00 权威输入/所有权/验证/停止条件和 `plans/README.md` 当前规则，使用新路径。
- 明确根 `AGENTS.md` 是仓库协作规则，根 `README.md` 是长期项目介绍与总体边界，根 `STATUS.md` 是当前已证明状态；`docs/README.md` 是文档索引与权威等级说明，`docs/TERMINOLOGY.md` 是项目级规范命名与最低语义边界，`docs/ROADMAP.md` 是阶段顺序与阶段边界，`docs/REFERENCES.md` 是非权威参考。目录位置不决定权威性。
- 明确 `plans/`、`blueprint/`、`contract/`、`application/`、`modules/` 继续作为顶层生命周期资产，不移入 `docs/`。
- 规定 BlueprintRevision 的规范成员文本与 ADR Decision Revision 的规范文本使用英文。六个 Blueprint 交付路径白名单保持不变；交付白名单不等于 BlueprintRevision 成员集合。BP00 仍必须决定精确成员集合、ADR 是否属于 BlueprintRevision，以及 BlueprintRevision 与 ADR Decision Revision 各自独立的 identity 和 canonical Digest。
- 将翻译与本地化明确延期到未来独立计划；本切片不创建或治理任何翻译资产，翻译也不属于 BP00 交付或 acceptance 条件。
- 保留 PC01-PC04 已接受计划中的旧路径作为历史事实，不做全局词法替换；只修正当前有效规则与导航。
- 处理独立审查发现的唯一 major finding：`plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 是当前 `planned` 计划，其验证段仍引用已迁移且不存在的根 `TERMINOLOGY.md`。本次只允许将该一处当前有效引用改为 `docs/TERMINOLOGY.md`，不改变 BP04 的其他文字、语义、状态或交付边界。

## Non-goals

- 不创建或修改 `blueprint/`、`contract/`、`application/`、`modules/`、`deploy/` 或 `operations/`。
- 不恢复或创建 `scripts/validate-project-control.sh`，不建立仓库专用 validator、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。
- 不修改 BP01、BP02、BP03、BP05、PC01-PC04 或其他历史计划，不重写其中记录的旧路径历史。除将 BP04 当前验证段唯一一处根 `TERMINOLOGY.md` 引用改为 `docs/TERMINOLOGY.md` 外，不修改 BP04 其他内容。
- 不开始 BP00 Blueprint 交付，不创建 BlueprintRevision 或 ADR Decision Revision，不选择其精确成员集合、canonical 序列化、Digest 算法或 identity。
- 不把 Blueprint 交付白名单解释为 BlueprintRevision 成员集合，也不预判 ADR 是否属于该成员集合。
- 不翻译现有文档；不创建 `README.zh-CN.md`、任何 `*.zh-CN.md`、翻译目录、翻译状态、翻译 Digest 或翻译工具。
- 不借路径迁移改写项目语义、架构事实、Contract 语义、Gate 顺序或成熟度声明。
- 不执行 push、PR、部署、生产写入或外部发布。

## 权威输入与基线 Commit

- 仓库：`/Users/echo/Projects/shell-echo/veronica`；分支必须保持 `main`。
- PC05 启动与 execution baseline：`88fe9b16ace8154242228fa0fd7332202453a0e5`。该值只用于本 Repository ProjectControl 切片的完整范围验证，不是 BP00 execution baseline。
- PC04 closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 保留为 BP00 的历史 readiness source；本切片不改写历史 readiness 判断。
- 启动时必读输入为根 `AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md`、`plans/README.md`、BP00、PC02、PC03、PC04；这些旧路径是本切片启动快照和迁移来源的历史记录。启动时均已按顺序完整读取，仓库内只有根 `AGENTS.md`。候选形成后的当前路径以 `docs/README.md` 导航为准。
- 仓库所有者已授权本切片白名单内的修改和必要本地提交；未授权 push、PR、部署、生产写入或外部发布。

## 阶段

1. **启动审计**：只读核验 branch、精确 HEAD、working/staged/untracked、remote/upstream、现有计划状态、禁止目录、旧 validator、Git lock、其他可见写者和适用规则；任一漂移立即停止。
2. **计划与状态提交**：只创建本计划并更新 `plans/README.md`、`STATUS.md`。PC05=`in_progress`；BP00=`planned`，记录 readiness withdrawn for replanning、历史 readiness source、execution baseline 未锁定与 BP00 正文待第二阶段同步。提交 Parent 必须精确为启动基线，路径必须精确等于本阶段三路径白名单。
3. **治理与路径迁移候选**：只有第二阶段提交冻结验证通过后，才允许执行文档移动、创建 `docs/README.md`，更新根治理/导航、BP00 和 PC05 记录。PC05 保持 `in_progress`，BP00 保持 `planned`，Blueprint 未开始。
4. **候选冻结与停止**：形成 Parent 精确为计划提交的本地候选交付 Commit；对冻结 Commit 从头重跑全部验证。随后停止，不自行将 PC05 标为 `accepted`，不恢复 BP00=`ready`，不做 closeout，等待未参与修改者对精确候选 Commit 进行独立只读审查。
5. **独立审查 finding 与 replan**：reviewer threadId=`019fd640-9dba-78e0-a09b-ead75d1796ea`、hostId=`local` 对精确候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 审查得到 blocker=`0`、major=`1`、minor=`0`。major finding 是当前 `planned` 的 BP04 在第 52 行仍引用已不存在的根 `TERMINOLOGY.md`，而当时 PC05 禁止修改 BP01-BP05。该 finding 不是通过证据，候选不得 closeout；停止原因是完成修复需要实质扩展白名单。恢复条件是先形成 Parent 精确为该候选、路径精确为本计划/索引/状态三文件的 replan Commit，并完成冻结验证，确认无漂移、单一 writer 与更新后的最小边界继续成立。
6. **审查修正候选**：replan Commit 冻结验证通过后，才恢复单一 writer 修改；只修正 BP04 的一处当前有效路径，并在本计划中记录新候选验证。修正候选 Parent 必须精确为 replan Commit。形成修正候选后再次停止；PC05 保持 `in_progress`、BP00 保持 `planned`，等待未参与修改者重新独立只读审查，不 closeout。
7. **PC05 closeout**：只有 reviewer 对精确修正候选给出 blocker=`0`、major=`0`、minor=`0` 且无未关闭 finding 后，才允许在本计划、`plans/README.md`、`STATUS.md` 中记录交付、验证、审查、偏差、Rollback 与剩余风险，并将 PC05 从 `in_progress` 调整为 `accepted`。BP00 在该提交中保持 `planned`，不得预写 closeout Commit 自身 SHA、readiness source 或 execution baseline；closeout 冻结复验全部通过后，才允许形成独立 BP00 readiness Commit。
8. **BP00 readiness**：读取冻结 closeout 的真实完整 SHA 后，只有全部冻结验证通过，才允许形成 Parent 精确为该 closeout、路径精确为 BP00、本计划、`plans/README.md`、`STATUS.md` 的独立 readiness Commit。该提交把 closeout 记录为当前 readiness source 并将 BP00 从 `planned` 调整为 `ready`；不得记录 readiness Commit 自身 SHA 或把任一 readiness source 提前锁定为 execution baseline，也不得开始 Blueprint。

## 所有权边界

第一阶段计划提交白名单精确为：

- `plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`
- `plans/README.md`
- `STATUS.md`

第二阶段总白名单精确为：

- `AGENTS.md`
- `README.md`
- `STATUS.md`
- `plans/README.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`（仅独立审查 finding 指出的根 `TERMINOLOGY.md` -> `docs/TERMINOLOGY.md` 一处路径修正）
- `plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`
- `TERMINOLOGY.md` -> `docs/TERMINOLOGY.md`
- `ROADMAP.md` -> `docs/ROADMAP.md`
- `REFERENCES.md` -> `docs/REFERENCES.md`
- `docs/README.md`

除上述路径外全部只读；同一所有权边界不允许第二个写任务。六个 Blueprint 交付路径白名单保持为 `blueprint/AGENTS.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/00_ARCHITECTURE_BASELINE.md`、`blueprint/docs/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`blueprint/docs/DECISIONS.md`，本切片不创建或修改它们。

独立审查后的 replan Commit 白名单精确为 `plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`、`plans/README.md`、`STATUS.md`。其后的修正候选 Commit 只允许修改 `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 与本计划；`plans/README.md`、`STATUS.md` 仅在确有必要记录候选状态时允许修改。BP04 的提交内 diff 必须只包含上述一处路径替换。

PC05 closeout Commit 白名单精确为 `plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`、`plans/README.md`、`STATUS.md`。BP00 readiness Commit 白名单精确为 `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`、本计划、`plans/README.md`、`STATUS.md`；两者不得合并或预写尚未形成的 Commit。

## 验证

- 对第一阶段计划提交和第二阶段候选提交分别验证精确 Parent、提交路径与阶段白名单；运行 `git diff --check`、`git diff --cached --check`、适用的基线/Parent diff check 和 `git show --check`，记录每个退出码。
- 对独立审查后的 replan Commit 验证 Parent 精确为 `b3e45ebf4f532b057288279964fa2a73a9d28e03`，提交路径精确为本计划、`plans/README.md`、`STATUS.md`；对修正候选验证 Parent 精确为 replan Commit，且 BP04 的提交内 diff 只有一处 `TERMINOLOGY.md` -> `docs/TERMINOLOGY.md` 路径替换。两个新增提交分别运行 `git diff --check`、`git diff --cached --check`、`git show --check` 并记录退出码。
- 使用 `PC05_BASE_REV=88fe9b16ace8154242228fa0fd7332202453a0e5` 执行 `plans/README.md` 的统一范围验证；汇总基线到 `HEAD`、working、staged、untracked 的完整路径并集，结果必须全部位于第二阶段总白名单。
- 每次提交前后确认 branch=`main`、预期 HEAD/Parent、working/staged/untracked、remote/upstream、Git lock 和其他可见写者；候选冻结后工作树必须全空。
- 通过基线 Git blob 与移动后文件 blob/hash 或逐字比较，证明 `TERMINOLOGY.md`、`ROADMAP.md`、`REFERENCES.md` 的原内容与新路径内容一致。若存在必须修复的相对链接，先停止并记录发现，不把内容性修改计为移动一致。
- 检查全部 tracked Markdown 与本轮新增 Markdown 的相对链接；URL、页内锚点和代码示例不作为本地路径。
- 逐项检查当前有效文档的必读顺序、职责、导航、BP00 输入/所有权/验证/停止条件和计划索引使用新路径；将 accepted 历史计划中的旧路径命中分类为历史记录，不要求词法清零。
- 检查当前 `planned` 的 BP01-BP05 不再引用已迁移的根 `TERMINOLOGY.md`、`ROADMAP.md` 或 `REFERENCES.md`；accepted 历史计划和 PC05 启动/迁移历史中的旧路径可以保留，但必须分类且不得冒充当前有效导航。
- 检查 `AGENTS.md` 明确根文档、`docs/README.md` 与三个 `docs/` 文档的职责和权威边界，并声明目录位置不决定权威性；检查 `plans/`、`blueprint/`、`contract/`、`application/`、`modules/` 仍为顶层生命周期资产。
- 检查 `docs/README.md` 只提供简洁导航、职责与权威边界，不反向定义 Blueprint/Contract，也不宣称 BlueprintRevision 已形成。
- 检查 BP00 明确 BlueprintRevision 规范成员文本和 ADR Decision Revision 规范文本使用英文；交付白名单不等于成员集合；精确成员集合、ADR 成员关系及两类独立 identity/canonical Digest 仍由 BP00 决定。
- 检查 BP00 的六个 Blueprint 交付路径相对基线逐字保持不变。
- 检查仓库不存在 `README.zh-CN.md`、任何 `*.zh-CN.md`、翻译目录、翻译状态、翻译 Digest 或翻译工具；延期记录不成为 BP00 交付或 acceptance 条件。
- 检查 PC01-PC04=`accepted`、PC05=`in_progress`、BP00=`planned`、BP01-BP05=`planned`，Blueprint 未开始；检查历史 readiness source 保留、BP00 execution baseline 未锁定且禁止派发。
- 检查 `blueprint/`、`contract/`、`application/`、`modules/`、`deploy/`、`operations/` 和 `scripts/validate-project-control.sh` 不存在，且所有禁止/只读路径相对基线无变化。
- 人工逐行审查精确 diff，确认没有项目语义改写、历史计划重写、权威反转、翻译产物、成熟度提升或外部操作。任何文档在验证后发生实质修改，必须重跑受影响的完整验证；失败尝试不得计为通过证据。

## 停止条件

- branch、HEAD、Parent、working/staged/untracked、remote/upstream、Git lock、其他写者或计划状态与本计划阶段预期不一致。
- 第一阶段提交路径不是精确三路径，或第二阶段候选 Parent 不精确指向计划提交。
- 需要再次扩展任一阶段白名单、修改 BP01/BP02/BP03/BP05、PC01-PC04 或其他历史计划、修改 BP04 指定路径以外的内容、创建禁止目录或恢复旧 validator 才能完成任务。
- 独立审查后的 replan Commit Parent/路径不精确，冻结前发生漂移，或在 replan Commit 冻结验证通过前开始修正 BP04。
- 修正候选需要修改 BP01、BP02、BP03、BP05、PC01-PC04 或其他历史计划，BP04 除唯一旧路径替换外出现任何 diff，或当前 `planned` 的 BP01-BP05 仍存在已迁移根路径的当前有效引用。
- 三份移动文档无法保持原语言和实质语义，发现必须进行内容性修改，或相对链接修正会改变文档语义。
- 无法把当前有效规则的新路径与 accepted 历史计划的旧路径事实可靠区分。
- 语言规则必须把交付白名单提升为 BlueprintRevision 成员集合、预判 ADR 成员关系，或让两类架构 identity/Digest 互相替代才能成立。
- 必须创建翻译、本地化治理或翻译工具，或把翻译纳入 BP00 交付/acceptance 才能完成本切片。
- 任一范围、空白、链接、状态、blob/content 一致性、职责/权威映射、语言规则、禁区、只读边界或冻结检查失败。
- 候选形成后有人要求在未完成独立只读审查前将 PC05 标为 `accepted`、恢复 BP00=`ready` 或形成 closeout。

命中任一条件时停止继续写入，保留可审查 diff，记录原因、恢复条件和未证明风险；失败结果不算通过证据。

## 计划提交与候选前验证记录

- 第一阶段计划提交为 `7ae0744ba199ff411b651c55107a948b7658d78b`，Parent 精确为启动基线 `88fe9b16ace8154242228fa0fd7332202453a0e5`，提交路径精确为 `STATUS.md`、`plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`、`plans/README.md`。
- 修正偏差后，第一阶段最终 staged 检查确认 branch/HEAD、精确三路径、working/untracked 为空、无 remote/upstream、禁区与旧 validator 缺席，`git diff --check`、`git diff --cached --check`、计划字段、状态/source 断言均 exit `0`；Markdown 检查覆盖 19 个文件和 15 个本地链接，exit `0`。
- 计划提交冻结检查确认 Parent 与三路径精确，`git show --check` exit `0`，working/staged/untracked 为空；冻结 Markdown 检查仍覆盖 19 个文件和 15 个本地链接，exit `0`。该提交只形成 Repository ProjectControl 计划与状态，不修改 BP00 正文或形成平台成熟度。
- 第二阶段第一次完整 working 候选检查确认 `HEAD` 精确为计划提交，启动基线到 HEAD、working、staged、untracked 的 no-renames 路径并集精确为总白名单 13 条；基线/HEAD/working/cached 的全部 `git diff --check` 变体均 exit `0`，无 remote/upstream 或 Git lock。
- 三份移动内容与启动基线 Git blob 完全相同：`docs/TERMINOLOGY.md`=`24016e9f8a1b11c7585be37b9ad86d88acff49e4`、`docs/ROADMAP.md`=`3d57d34df44c7b7568e4c0afb60852b273a8e8e9`、`docs/REFERENCES.md`=`12f24fb23c70d4565acddc9de44335899968b047`；三份正文没有本地 Markdown 相对链接，因此未发生内容修正。
- 候选 Markdown 检查覆盖全部 tracked 与本轮新增的 20 个文件、23 个本地链接，exit `0`。当前有效的根治理、导航、计划索引和 BP00 均使用新路径；PC05 中旧路径只记录启动快照与迁移来源，PC00-PC04 accepted 计划中的旧路径保持历史事实且相对基线无变更。BP01-BP05 也相对基线无变更。
- `AGENTS.md` 必读顺序、职责与顶层生命周期资产检查，`docs/README.md` 权威映射检查，BP00 路径/语言/成员集合/六路径白名单检查，计划索引状态与语言检查，以及禁区/翻译产物检查均 exit `0`。状态为 PC01-PC04=`accepted`、PC05=`in_progress`、BP00-BP05=`planned`；Blueprint 未开始。
- 修正暂存偏差后的完整 staged 检查从 index 确认 working/untracked 为空，候选与累计 no-renames 路径均为 13 条；20 个 staged Markdown、23 个本地链接有效，三组移动均为 `R100` 且 index blob 与启动基线相同。README 仅三个相对链接目标变化，BP00 六路径白名单逐字不变；全部 diff check、权威/语言/状态、禁区和翻译产物检查均 exit `0`。
- 本段写入后必须对最终 working 与 staged 快照从头重跑上述完整检查；候选 Commit 形成后还必须对冻结 Commit 重跑。候选不能记录自身 hash，精确 Commit、Parent、路径与冻结结果由任务报告提供。
- 独立审查确认原候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 的 Parent 为 `7ae0744ba199ff411b651c55107a948b7658d78b`，结论 blocker=`0`、major=`1`、minor=`0`；BP04:52 当前有效旧路径是唯一 major finding，原候选和 finding 均未被计为通过证据。
- replan Commit `c6c1f0b5b1987ec070a583f5f2a16290b82d0e81` 的 Parent 精确为 `b3e45ebf4f532b057288279964fa2a73a9d28e03`，提交路径精确为 `STATUS.md`、本计划、`plans/README.md`。`git show --check`、Parent/启动基线 `git diff --check`、working/cached diff check、20 个 Markdown/23 个相对链接、累计 no-renames 13 路径、冻结空工作树、remote/upstream/lock/禁止目录与旧 validator 检查均 exit `0`；当时 current planned 旧根路径分类精确为待修复的 BP04:52 一处。
- 本修正候选将 BP04:52 的根 `TERMINOLOGY.md` 精确改为 `docs/TERMINOLOGY.md`，不改 BP04 其他内容；同时只在本计划、`plans/README.md`、`STATUS.md` 记录 replan 与候选状态。候选不能记录自身 hash；精确候选 Commit、Parent、路径和冻结结果由任务报告提供，并等待未参与修改者重新独立只读审查。
- 修正候选最终 working 检查确认 HEAD 精确为 replan Commit，四个 working 路径精确符合修正阶段白名单，staged/untracked 为空；启动基线到 HEAD、working、staged、untracked 的累计 no-renames 并集精确为扩展后 14 路径。基线/working/cached diff check、三个 `R100` 与原 blob 一致性、20 个 Markdown/23 个相对链接、BP04 单行路径替换、current planned/current effective 旧根路径清零、accepted 历史 67 处与 PC05 迁移历史 21 处分类、六个 Blueprint 交付路径、语言/成员集合、翻译禁区、状态/成熟度、remote/upstream/lock/禁止目录与旧 validator 检查均 exit `0`。
- 修正候选 `355df87dfceee08b7b8e79f753a21ba0d92b6cdb` 的 Parent 精确为 replan Commit，提交路径精确为 `STATUS.md`、`plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`、本计划、`plans/README.md`。候选冻结 Git 范围复验与 `git show --check` 均 exit `0`；三组移动仍为 `R100` 且 blob 分别保持 `24016e9f8a1b11c7585be37b9ad86d88acff49e4`、`3d57d34df44c7b7568e4c0afb60852b273a8e8e9`、`12f24fb23c70d4565acddc9de44335899968b047`。
- closeout 前从精确候选重跑内容冻结检查：20 个 Markdown/23 个本地链接有效，current planned/current effective 旧根路径为 0，启动基线到候选累计 no-renames 白名单为 14 路径，六个 Blueprint 交付路径未变，语言/成员集合、翻译禁区、状态/成熟度和禁止路径检查均 exit `0`。reviewer 对该精确候选及 Parent 的重新独立只读审查结论为 blocker=`0`、major=`0`、minor=`0`，原 major 已关闭且无新 finding；该审查只作为 PC05 closeout 输入。
- PC05 closeout 暂存快照确认 Parent 将精确指向修正候选，暂存路径精确为本计划、`plans/README.md`、`STATUS.md`，working/untracked 为空且无 remote/upstream 或 Git lock；Parent/working/cached diff check、累计 14 路径、三组 `R100`/blob、20 个 Markdown/23 个本地链接、current planned/current effective 旧根路径清零、六路径/语言/翻译/状态/成熟度/禁止路径检查均 exit `0`。本记录写入后对最终暂存快照从头重跑；closeout Commit 不记录自身 SHA，冻结 Commit 的真实 SHA、Parent、路径和结果由任务报告提供。
- closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 的 Parent 精确为修正候选，提交路径精确为三文件白名单；`git show --check`、Parent/启动基线/working/cached diff check、累计 14 路径、三组 `R100`/blob、20 个 Markdown/23 个本地链接、旧根路径、六路径/语言/翻译/状态/成熟度/禁止路径与干净现场冻结检查均 exit `0`。
- BP00 readiness 暂存快照确认 Parent 将精确指向 PC05 closeout，暂存路径精确为 BP00、本计划、`plans/README.md`、`STATUS.md`，working/untracked 为空且无 remote/upstream 或 Git lock；Parent/working/cached diff check、累计 14 路径、三组 `R100`/blob、20 个 Markdown/23 个本地链接、current planned/current effective 旧根路径清零、六路径/语言/翻译/状态/成熟度/禁止路径检查均 exit `0`。状态为 PC01-PC05=`accepted`、BP00=`ready`、BP01-BP05=`planned`，当前 readiness source 精确为 PC05 closeout且 execution baseline 未锁定。本记录写入后对最终暂存快照从头重跑；readiness Commit 不记录自身 SHA，冻结 Commit 的真实 SHA、Parent、路径和结果由任务报告提供。

## Rollback

- 第一阶段提交前只撤销本任务在精确三路径中的未提交修改，并保留任何无法归因的变化。
- 计划提交或候选交付形成后，回滚必须使用新的显式本地 Commit，不得重写历史。
- 若候选已进入独立审查或被后继计划引用，必须先索引并授权独立回滚/修订切片；不得删除验证失败、审查 finding 或历史 readiness 记录。
- 本切片不含运行时、数据、部署、生产或外部发布回滚。

## 偏差

- 启动审计阶段无 Scope、Non-goals、基线、状态、路径或外部操作偏差。
- 第一阶段首次 staged 检查中，`git diff --cached --check` 因本文件 EOF 多一个空行 exit `2`；该结果不计为通过证据。移除多余空行并重新暂存后，从头重跑第一阶段检查。
- 第一阶段首次状态断言在循环中把 Markdown 反引号置于 shell 双引号，导致 shell 尝试执行 `BP01` 与 `planned` 并 exit `1`；仓库文件未因此改变，该结果不计为通过证据。后继改用无命令替换风险的 Ruby 固定字符串断言，并从头重跑。
- 第一阶段 `git commit` 提示 committer identity 由主机配置自动推导为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend，提交 Parent、路径和验证结果不受影响。
- 第二阶段初次引用分类扫描使用当前 `rg` 默认引擎不支持的 lookbehind，命令 exit `2`；没有修改文件，也不计为通过证据。后继改用不含 lookbehind 的普通表达式对全部 Markdown 完整重跑，结合当前有效路径检查和历史计划相对基线检查完成分类，均 exit `0`。
- 第二阶段首次显式暂存命令把三个已由 `git mv` 暂存删除、且工作树中不再存在的根路径同时列为 `git add -A` pathspec，Git 以“不匹配任何文件” exit `128`。检查确认该命令没有部分暂存副作用，三组 rename 仍为 `R100`；该结果不计为通过证据。后继只暂存仍存在的修改/新增路径，再对完整 staged no-renames 路径集合从头验证。
- 本次 replan 启动审计首次将 Git 状态读取与锁扫描并行执行，锁扫描短暂观察到读取命令刷新 index 时的 `.git/index.lock`；该并发测量不能证明无锁，也不能归因于外部写者，不计为通过证据。全部 Git 命令结束后改为顺序重跑两次锁、工作树和进程检查，均确认无锁、无可见 Git 写进程且工作树为空，才继续 replan。
- replan `git commit` 再次提示 committer identity 由主机配置自动推导为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史，提交 Parent、路径和冻结验证不受影响。
- 修正候选首次 current-effective 根路径分类检查把 `docs/README.md` 中合法的同目录相对链接 `(TERMINOLOGY.md)`、`(ROADMAP.md)`、`(REFERENCES.md)` 误判为根路径，命令 exit `1`；文件未改变，该失败不计为通过证据。检查器改为从每个 Markdown 所在目录解析 link target 后从头重跑，合法链接解析到 `docs/`，current planned/current effective 失效根路径均为 0，exit `0`。
- 修正候选最终 working 基础检查首次使用 `set -e` 后直接执行预期失败的 upstream 查询，shell 在返回预期 exit `128` 时提前退出，未到达后继的退出码断言；仓库文件未改变，该结果不计为通过证据。后继改用 `if` 分支显式接收“无 upstream”的 exit `128`，并从头重跑完整 working 检查。
- 本次 closeout 内容冻结检查第一次在工具编排层使用包含 Ruby 反引号的 JavaScript 模板，编排脚本在任何 shell 命令执行前报 `SyntaxError`；仓库未改变，该结果不计为验证证据。后继改用不含冲突字符的检查器，从四组检查第一项起完整重跑并全部 exit `0`。
- closeout `git commit` 再次提示 committer identity 由主机配置自动推导为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史，提交 Parent、路径和冻结验证不受影响。

## 剩余风险

- 路径与语言治理只建立 BP00 的新输入，不形成实际 BlueprintRevision、ADR Decision Revision、canonical 算法或架构结论。
- 三份被移动文档仍保留其既有候选内容；路径迁移不关闭 `docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md` 的 Blueprint/Contract 权威边界审计责任。
- BlueprintRevision 的精确成员集合、ADR 是否属于成员集合、两类 identity/canonical Digest 和自引用规避仍必须由 BP00 交付并经独立架构审查。
- 翻译与本地化尚无计划、资产、状态或验证；未来需要时必须建立独立切片，不能从本次延期推导任何可用性或一致性结论。
- 本地提交保存在无 remote/upstream 的 checkout 中，未获得远端持久性；未授权也不会执行 push 或外部发布。
- 原候选 `b3e45ebf4f532b057288279964fa2a73a9d28e03` 保留 major=`1` 的历史审查结论；修正候选已通过重新独立只读审查并关闭该具体 finding，但这只支持 PC05 Repository ProjectControl closeout。BP00 当前 `ready` 只表示计划输入、范围和验证可派发；execution baseline 继续未锁定，Blueprint 也尚未开始，必须由用户另行明确派发。
