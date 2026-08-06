# PC05 文档权威与 Blueprint 语言治理

## 状态

`in_progress`。writer threadId=`019fd622-c4e4-73f1-992f-a3848d90930a`、hostId=`local`。启动基线为 `main@88fe9b16ace8154242228fa0fd7332202453a0e5`；启动时 working、staged、untracked 均为空，无 remote/upstream、Git lock 或其他可见写者。PC01-PC04=`accepted`，BP01-BP05=`planned`，Blueprint 尚未开始。

本切片因用户主动扩大文档信息架构与 Blueprint/ADR 语言权威输入，将 BP00 从 `ready` 调整为 `planned`，原因记录为 **readiness withdrawn for replanning**，不是阻塞 finding。PC04 closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 继续作为历史 readiness source；它不被改写，也不成为 execution baseline。BP00 execution baseline 仍未锁定。本计划第二阶段同步 BP00 正文完成前，BP00 禁止派发。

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

## Non-goals

- 不创建或修改 `blueprint/`、`contract/`、`application/`、`modules/`、`deploy/` 或 `operations/`。
- 不恢复或创建 `scripts/validate-project-control.sh`，不建立仓库专用 validator、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。
- 不修改 BP01-BP05、PC01-PC04 或其他历史计划，不重写其中记录的旧路径历史。
- 不开始 BP00 Blueprint 交付，不创建 BlueprintRevision 或 ADR Decision Revision，不选择其精确成员集合、canonical 序列化、Digest 算法或 identity。
- 不把 Blueprint 交付白名单解释为 BlueprintRevision 成员集合，也不预判 ADR 是否属于该成员集合。
- 不翻译现有文档；不创建 `README.zh-CN.md`、任何 `*.zh-CN.md`、翻译目录、翻译状态、翻译 Digest 或翻译工具。
- 不借路径迁移改写项目语义、架构事实、Contract 语义、Gate 顺序或成熟度声明。
- 不执行 push、PR、部署、生产写入或外部发布。

## 权威输入与基线 Commit

- 仓库：`/Users/echo/Projects/shell-echo/veronica`；分支必须保持 `main`。
- PC05 启动与 execution baseline：`88fe9b16ace8154242228fa0fd7332202453a0e5`。该值只用于本 Repository ProjectControl 切片的完整范围验证，不是 BP00 execution baseline。
- PC04 closeout `284632ead1e841e4b10cbc19e244a902d15a14b4` 保留为 BP00 的历史 readiness source；本切片不改写历史 readiness 判断。
- 必读输入为根 `AGENTS.md`、`README.md`、`TERMINOLOGY.md`、`ROADMAP.md`、`STATUS.md`、`REFERENCES.md`、`plans/README.md`、BP00、PC02、PC03、PC04；启动时均已按顺序完整读取。仓库内只有根 `AGENTS.md`。
- 仓库所有者已授权本切片白名单内的修改和必要本地提交；未授权 push、PR、部署、生产写入或外部发布。

## 阶段

1. **启动审计**：只读核验 branch、精确 HEAD、working/staged/untracked、remote/upstream、现有计划状态、禁止目录、旧 validator、Git lock、其他可见写者和适用规则；任一漂移立即停止。
2. **计划与状态提交**：只创建本计划并更新 `plans/README.md`、`STATUS.md`。PC05=`in_progress`；BP00=`planned`，记录 readiness withdrawn for replanning、历史 readiness source、execution baseline 未锁定与 BP00 正文待第二阶段同步。提交 Parent 必须精确为启动基线，路径必须精确等于本阶段三路径白名单。
3. **治理与路径迁移候选**：只有第二阶段提交冻结验证通过后，才允许执行文档移动、创建 `docs/README.md`，更新根治理/导航、BP00 和 PC05 记录。PC05 保持 `in_progress`，BP00 保持 `planned`，Blueprint 未开始。
4. **候选冻结与停止**：形成 Parent 精确为计划提交的本地候选交付 Commit；对冻结 Commit 从头重跑全部验证。随后停止，不自行将 PC05 标为 `accepted`，不恢复 BP00=`ready`，不做 closeout，等待未参与修改者对精确候选 Commit 进行独立只读审查。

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
- `plans/PC05_DOCUMENTATION_AUTHORITY_AND_BLUEPRINT_LANGUAGE.md`
- `TERMINOLOGY.md` -> `docs/TERMINOLOGY.md`
- `ROADMAP.md` -> `docs/ROADMAP.md`
- `REFERENCES.md` -> `docs/REFERENCES.md`
- `docs/README.md`

除上述路径外全部只读；同一所有权边界不允许第二个写任务。六个 Blueprint 交付路径白名单保持为 `blueprint/AGENTS.md`、`blueprint/START_HERE.md`、`blueprint/docs/README.md`、`blueprint/docs/00_ARCHITECTURE_BASELINE.md`、`blueprint/docs/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`blueprint/docs/DECISIONS.md`，本切片不创建或修改它们。

## 验证

- 对第一阶段计划提交和第二阶段候选提交分别验证精确 Parent、提交路径与阶段白名单；运行 `git diff --check`、`git diff --cached --check`、适用的基线/Parent diff check 和 `git show --check`，记录每个退出码。
- 使用 `PC05_BASE_REV=88fe9b16ace8154242228fa0fd7332202453a0e5` 执行 `plans/README.md` 的统一范围验证；汇总基线到 `HEAD`、working、staged、untracked 的完整路径并集，结果必须全部位于第二阶段总白名单。
- 每次提交前后确认 branch=`main`、预期 HEAD/Parent、working/staged/untracked、remote/upstream、Git lock 和其他可见写者；候选冻结后工作树必须全空。
- 通过基线 Git blob 与移动后文件 blob/hash 或逐字比较，证明 `TERMINOLOGY.md`、`ROADMAP.md`、`REFERENCES.md` 的原内容与新路径内容一致。若存在必须修复的相对链接，先停止并记录发现，不把内容性修改计为移动一致。
- 检查全部 tracked Markdown 与本轮新增 Markdown 的相对链接；URL、页内锚点和代码示例不作为本地路径。
- 逐项检查当前有效文档的必读顺序、职责、导航、BP00 输入/所有权/验证/停止条件和计划索引使用新路径；将 accepted 历史计划中的旧路径命中分类为历史记录，不要求词法清零。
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
- 需要扩展任一阶段白名单、修改 BP01-BP05/PC01-PC04/其他历史计划、创建禁止目录或恢复旧 validator 才能完成任务。
- 三份移动文档无法保持原语言和实质语义，发现必须进行内容性修改，或相对链接修正会改变文档语义。
- 无法把当前有效规则的新路径与 accepted 历史计划的旧路径事实可靠区分。
- 语言规则必须把交付白名单提升为 BlueprintRevision 成员集合、预判 ADR 成员关系，或让两类架构 identity/Digest 互相替代才能成立。
- 必须创建翻译、本地化治理或翻译工具，或把翻译纳入 BP00 交付/acceptance 才能完成本切片。
- 任一范围、空白、链接、状态、blob/content 一致性、职责/权威映射、语言规则、禁区、只读边界或冻结检查失败。
- 候选形成后有人要求在未完成独立只读审查前将 PC05 标为 `accepted`、恢复 BP00=`ready` 或形成 closeout。

命中任一条件时停止继续写入，保留可审查 diff，记录原因、恢复条件和未证明风险；失败结果不算通过证据。

## Rollback

- 第一阶段提交前只撤销本任务在精确三路径中的未提交修改，并保留任何无法归因的变化。
- 计划提交或候选交付形成后，回滚必须使用新的显式本地 Commit，不得重写历史。
- 若候选已进入独立审查或被后继计划引用，必须先索引并授权独立回滚/修订切片；不得删除验证失败、审查 finding 或历史 readiness 记录。
- 本切片不含运行时、数据、部署、生产或外部发布回滚。

## 偏差

- 启动审计阶段无 Scope、Non-goals、基线、状态、路径或外部操作偏差。
- 第一阶段首次 staged 检查中，`git diff --cached --check` 因本文件 EOF 多一个空行 exit `2`；该结果不计为通过证据。移除多余空行并重新暂存后，从头重跑第一阶段检查。
- 第一阶段首次状态断言在循环中把 Markdown 反引号置于 shell 双引号，导致 shell 尝试执行 `BP01` 与 `planned` 并 exit `1`；仓库文件未因此改变，该结果不计为通过证据。后继改用无命令替换风险的 Ruby 固定字符串断言，并从头重跑。

## 剩余风险

- 路径与语言治理只建立 BP00 的新输入，不形成实际 BlueprintRevision、ADR Decision Revision、canonical 算法或架构结论。
- 三份被移动文档仍保留其既有候选内容；路径迁移不关闭 `docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md` 的 Blueprint/Contract 权威边界审计责任。
- BlueprintRevision 的精确成员集合、ADR 是否属于成员集合、两类 identity/canonical Digest 和自引用规避仍必须由 BP00 交付并经独立架构审查。
- 翻译与本地化尚无计划、资产、状态或验证；未来需要时必须建立独立切片，不能从本次延期推导任何可用性或一致性结论。
- 本地提交保存在无 remote/upstream 的 checkout 中，未获得远端持久性；未授权也不会执行 push 或外部发布。
