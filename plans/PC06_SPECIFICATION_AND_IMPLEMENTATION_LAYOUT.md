# PC06 Specification 与实现布局治理

## 状态

`accepted`。writer threadId=`019fd6ab-7264-70c2-888a-142dd57f6a2c`、hostId=`local`。启动与 execution baseline 为 `main@12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`；该值只用于 PC06 Repository ProjectControl 完整范围验证，不是 BP00 execution baseline。第一阶段计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3` 的 Parent 精确为 baseline，候选 Commit `1c1cd343980fdb9c95885ca31db33feb31cb7780` 的 Parent 精确为计划 Commit，closeout Commit `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 的 Parent 精确为候选。reviewer threadId=`019fd6c0-1d2d-7c70-8843-99d2508bea0c`、hostId=`local` 对精确候选完成独立只读审查，结论 blocker=`0`、major=`0`、minor=`0`。

本切片因仓库所有者批准新的 Specification 与实现布局输入，曾将 BP00 从 `ready` 退回 `planned`，原因记录为 **readiness withdrawn for replanning**，不是阻塞 finding。PC06 closeout `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 现作为新的 BP00 readiness source；PC05 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 及此前 source 只保留为历史。BP00 当前为 `ready`，但 execution baseline 未锁定，必须等待未来另行明确派发；Blueprint 尚未开始。

本切片只治理 Repository ProjectControl 中的未来路径与职责，不形成 Blueprint Candidate、BlueprintRevision、ContractRevision、ApplicationDependencyLock、GateResult、EvidenceBundle、EvidenceManifest、Module 资格或任何平台成熟度。

## 目标

- 保持顶层 `plans/` 和项目说明 `docs/` 的现有职责。
- 将未来 canonical Blueprint 根路径统一为 `spec/blueprint/`，将未来机器 Contract 根路径统一为 `spec/contract/`。
- 取消顶层 `application/` 作为 Application 实现固定物理目录的规则，同时保持 Application 为独立成熟度阶段、GateSubject 和实现交付概念。
- 将仓库根定义为未来实现 workspace；语言原生源码目录只由后继 AP00 在锁定架构、契约、Gate 与技术栈输入后决定，ApplicationDependencyLock 不决定物理目录。
- 保持 `modules/` 为后续独立构建、治理和准入资产，并保持 Blueprint -> Contract -> Application 权威顺序及全部独立成熟度 Gate 不变。

## Scope

- 创建并索引 PC06，记录授权、精确基线、writer、两阶段白名单、验证、停止条件、Rollback、偏差和剩余风险。
- 第一阶段只在本计划、`plans/README.md` 和 `STATUS.md` 中记录 PC06=`in_progress`、BP00=`planned` 与 readiness withdrawn for replanning；保留 PC05 closeout 和历史 readiness source，不形成或预写 BP00 execution baseline。
- 第二阶段更新当前有效的仓库治理、文档导航、路线图路径职责、计划索引、BP00 精确 Blueprint 交付白名单、BP01-BP05 活跃消费路径和后继拓扑，使下列布局语义一致：
  - `plans/` 保持顶层唯一可派发实施切片计划索引与执行记录；
  - 项目级说明保持在 `docs/`；
  - 未来 Blueprint 资产位于 `spec/blueprint/`；
  - 未来机器 Contract 资产位于 `spec/contract/`；
  - 仓库根是未来 Application 实现 workspace，不规定固定 `application/` 目录；
  - `modules/` 保持顶层后续 Module 生命周期资产。
- 将未来 BP00 Blueprint 交付文件扁平化为 `spec/blueprint/AGENTS.md`、`spec/blueprint/README.md`、`spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`。`spec/blueprint/README.md` 是唯一阅读入口与索引，不再保留职责重复的 `START_HERE.md`。
- 将 BP01-BP05 的后继 Blueprint 交付文件同步扁平化到 `spec/blueprint/`，并继续由共享 `README.md` 和 `DECISIONS.md` 承担导航与决策记录职责。
- 明确上述 Repository 路径白名单不等于 BlueprintRevision 成员集合；精确成员关系、ADR 是否属于成员集合、identity 与 canonical Digest 规则仍由 BP00 决定。
- 明确 `spec/contract/` 只是未来 Contract 物理根路径，目录存在性或位置不形成 Contract authority、ContractRevision 或 ContractArtifactGate 结果。
- 明确后继 AL00 只形成并验证 ApplicationDependencyLock；AP00 才能在精确 accepted BlueprintRevision、ContractRevision、passed ContractArtifactGate、passed ApplicationDependencyLockGate、锁定 ApplicationDependencyLock 和已批准技术栈输入下决定 Go、Python、Rust、TypeScript 或其他技术栈，以及 `cmd/`、`internal/`、`src/`、`packages/`、`crates/` 等语言原生源码目录、进程边界与实现拓扑。
- 保留 PC00-PC05 中旧路径、旧 readiness source 和当时判断作为不可改写的历史事实；只更新当前规则、当前导航和仍为 `planned` 的活跃计划。

## Non-goals

- 不创建 `spec/`、`spec/blueprint/`、`spec/contract/`、任何语言原生源码目录、`modules/`、`deploy/`、`operations/` 或翻译资产。
- 不开始 BP00，不创建或修改任何 Blueprint、Contract、Application 实现或 Module 资产。
- 不形成 BlueprintRevision、ADR Decision Revision、ContractRevision、ApplicationDependencyLock 或任何 Veronica Gate/Evidence/Decision/成熟度结论。
- 不预判 Go、Python、Rust、TypeScript 或其他技术栈，不预判 `cmd/`、`internal/`、`src/`、`packages/`、`crates/`、进程数量、部署结构或运行拓扑。
- 不让 ApplicationDependencyLock 决定 Application 实现的物理目录，不取消、合并、降低或提前通过 ApplicationDependencyLockGate、ApplicationBaselineGate 或其他任何成熟度 Gate。
- 不修改根 `README.md`、`docs/TERMINOLOGY.md`、`docs/REFERENCES.md`、PC00-PC05 或其他历史计划；不借路径治理改写领域事实、状态机、Gate 顺序或成熟度标准。
- 不恢复或创建仓库专用 validator、全量内容 Manifest、ProjectControl Gate/Evidence Schema 或多段控制 Revision。
- 不执行 push、PR、部署、生产写入、外部发布或 Git 配置修改。

## 权威输入与基线 Commit

- 仓库：`/Users/echo/Projects/shell-echo/veronica`；分支必须保持 `main`。
- PC06 启动与 execution baseline：`12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`。第一阶段计划 Commit 的 Parent 必须精确为该 Commit；该值不是 BP00 execution baseline。
- PC05 closeout `c502aa4ac15440272fe7ea06ca1c41ba4af728ed` 与更早 source 只作为历史 readiness source 保留；本切片撤回当前 readiness，不改写这些历史 Commit 或旧判断。
- 第一阶段计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3` 只形成 PC06 计划/状态和 BP00 readiness 撤回记录；不形成 BP00 execution baseline 或任何平台权威。
- 启动时已按根规则完整读取根 `AGENTS.md`、`README.md`、`docs/README.md`、`docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`STATUS.md`、`docs/REFERENCES.md`、`plans/README.md`、BP00、PC05 和当前 BP01-BP05；仓库内只有根 `AGENTS.md`。
- 启动只读核验确认 branch=`main`、HEAD 精确为 baseline、working/staged/untracked 全空、无 remote/upstream、无 Git lock、无可见 Git writer，PC01-PC05=`accepted`、BP00=`ready`、BP01-BP05=`planned`，`spec/`、`blueprint/`、`contract/`、`application/`、`modules/`、`deploy/` 和 `operations/` 均不存在，Blueprint/Contract/Application/Module 均未开始。
- 仓库所有者已授权本切片白名单内必要修改与两次本地提交；未授权 push、PR、部署、生产写入、外部发布或 Git 配置修改。

## 阶段

1. **启动审计**：完成必读、引用和基线审计；任一 branch、HEAD、工作树、锁、writer、计划状态、目录或权限漂移立即停止。
2. **计划与状态提交**：只创建本计划并更新 `plans/README.md`、`STATUS.md`。PC06=`in_progress`，BP00=`planned`，原因是 readiness withdrawn for replanning。提交 Parent 必须精确为启动 baseline，路径必须精确等于第一阶段三路径。
3. **计划冻结**：验证计划 Commit 的精确 Parent、路径、内容、Markdown 链接、状态和干净现场。只有冻结验证全部通过，才允许修改第二阶段文件。
4. **治理候选**：在第二阶段精确白名单内统一 Specification、Application workspace 与 Module 路径职责，更新 BP00-BP05 活跃计划和后继拓扑。PC06 保持 `in_progress`，BP00 保持 `planned`；不创建任何未来目录或资产。
5. **候选冻结与停止**：形成 Parent 精确为计划 Commit 的本地候选交付 Commit，重跑全部验证后冻结并停止；等待未参与修改者对精确候选进行独立只读审查。
6. **独立审查与 closeout**：reviewer 对精确候选完成 blocker=`0`、major=`0`、minor=`0` 的独立只读审查后，仓库所有者授权 writer 在三路径白名单内形成独立 closeout 提交，将 PC06 改为 `accepted`，BP00 保持 `planned`。closeout 提交不得自引用自身 SHA。
7. **BP00 readiness**：只有真实 closeout SHA 已形成并冻结后，才在独立最小白名单内将其记录为新的 BP00 readiness source，并将 BP00 严格从 `planned` 调整为 `ready`。该 readiness 提交不得自引用自身或充当 BP00 execution baseline；Blueprint 仍不开始。

## 所有权边界

第一阶段计划提交白名单精确为：

- `plans/PC06_SPECIFICATION_AND_IMPLEMENTATION_LAYOUT.md`
- `plans/README.md`
- `STATUS.md`

第二阶段候选提交白名单精确为：

- `AGENTS.md`
- `docs/README.md`
- `docs/ROADMAP.md`
- `plans/README.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
- `plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
- `plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md`
- `plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md`
- `plans/PC06_SPECIFICATION_AND_IMPLEMENTATION_LAYOUT.md`

第二阶段不修改 `STATUS.md`；其 PC06/BP00 状态由第一阶段冻结记录持续成立。根 `README.md`、`docs/TERMINOLOGY.md`、`docs/REFERENCES.md`、PC00-PC05 及其他路径全程只读。同一所有权边界不得存在第二个 writer。

独立审查后的 closeout 提交白名单精确为：

- `plans/PC06_SPECIFICATION_AND_IMPLEMENTATION_LAYOUT.md`
- `plans/README.md`
- `STATUS.md`

后继 BP00 readiness 提交白名单最多为：

- `plans/PC06_SPECIFICATION_AND_IMPLEMENTATION_LAYOUT.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/README.md`
- `STATUS.md`

两项提交均不得扩展白名单；BP00 readiness 可按实际最小集合缩小路径。

## 验证

- 第一阶段验证计划 Commit Parent 精确为 `12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`，提交路径精确为三路径白名单；第二阶段候选 Parent 精确为计划 Commit，提交路径精确为第二阶段白名单中的实际最小集合。
- 分别运行 `git diff --check`、`git diff --cached --check`、适用 Parent/baseline `git diff --check` 和 `git show --check`，记录退出码；候选形成后必须从冻结 Commit 重跑。
- 以 `PC06_BASE_REV=12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f` 执行 `plans/README.md` 的统一范围验证，汇总 baseline 到 HEAD、working、staged、untracked 的 no-renames 路径并集，并与两阶段总白名单比较。
- 每次提交前后顺序确认 branch、HEAD/Parent、working/staged/untracked、remote/upstream、Git lock 与可见 Git writer；提交后现场必须全空。
- 检查全部 tracked Markdown 和本轮新增 Markdown 的相对链接；URL、页内锚点和代码示例不作为本地路径。
- 逐行审查当前有效规则、导航、路径职责、BP00 白名单、BP01-BP05 活跃引用和后继拓扑，确认 `spec/blueprint/`、`spec/contract/`、repository-root Application workspace 与顶层 `modules/` 语义一致；不得用关键词清零替代语义审查。
- 检查未来 Blueprint 文件扁平化，`spec/blueprint/README.md` 是唯一入口，不再引用 `START_HERE.md`；同时检查路径白名单仍明确不等于 BlueprintRevision 成员集合，精确成员与 Digest 规则仍由 BP00 决定。
- 检查 `spec/contract/` 只被描述为未来机器 Contract 根路径，不被当作 Contract authority、ContractRevision、GateResult 或 Evidence；检查 ApplicationDependencyLock 不决定物理目录，AP00 不预选语言、语言原生目录、进程数或部署结构。
- 检查 Blueprint -> Contract -> ContractArtifactGate -> ApplicationDependencyLockGate -> Application -> ApplicationBaselineGate 及全部后续独立成熟度 Gate 顺序未删除、合并、降低或提升；Repository 验证不被转换为 Veronica Gate/Evidence。
- 检查 `spec/`、`blueprint/`、`contract/`、`application/`、`modules/`、`deploy/`、`operations/`、语言原生源码目录和翻译资产保持不存在，`scripts/validate-project-control.sh` 仍不存在。
- 检查 PC00-PC05 相对 baseline 无变化，PC01-PC05=`accepted`、PC06=`in_progress`、BP00-BP05=`planned`；PC05 closeout 与旧 readiness source 历史保留，BP00 execution baseline 未锁定，Blueprint/Contract/Application/Module 均未开始，成熟度未提升。
- 人工逐行审查精确 Parent diff 与 baseline 累计 diff，确认无历史事实重写、领域语义改写、未授权目录创建、外部操作或 Git 配置修改。任何文件在验证后发生实质变化，必须从头重跑受影响检查；失败尝试不得计为通过证据。

## 停止条件

- branch、HEAD/Parent、working/staged/untracked、remote/upstream、Git lock、可见 writer 或计划状态与当前阶段预期不一致。
- 第一阶段提交 Parent 或三路径不精确，计划字段缺失，或计划 Commit 未冻结就开始第二阶段。
- 第二阶段必须扩展白名单、修改 `STATUS.md`、根 `README.md`、`docs/TERMINOLOGY.md`、`docs/REFERENCES.md`、PC00-PC05、其他历史计划或创建任一未来目录/资产才能完成。
- 当前规则、导航、BP00-BP05 活跃计划或后继拓扑无法在不改变领域语义、权威顺序、成熟度 Gate 或历史事实的前提下统一。
- 必须保留 `START_HERE.md` 与 `spec/blueprint/README.md` 两个重复入口，路径白名单必须成为 BlueprintRevision 成员集合，或必须在 BP00 前预判成员/Digest 规则才能继续。
- 必须让 `spec/contract/` 目录位置形成 Contract authority/GateResult，或让 ApplicationDependencyLock 决定物理目录才能成立。
- 必须预选技术栈、语言原生源码目录、进程数、部署结构或运行拓扑才能完成本切片。
- 任一 Parent、路径、范围、diff、链接、状态、禁止目录、历史只读、权威/职责、成熟度或冻结检查失败。
- 候选形成后有人要求在独立只读审查前 closeout、将 PC06 标为 `accepted` 或恢复 BP00=`ready`。

命中任一条件时停止继续写入，保留可审查 diff，记录原因、恢复条件和未证明风险；失败结果不算通过证据。

## 计划提交与候选前验证记录

- 第一阶段计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3` 的 Parent 精确为 baseline `12c10d7ee08f1bf869ce2bfd52a8a45c7af8a06f`，提交路径精确为 `STATUS.md`、本计划、`plans/README.md`。`git show --check`、baseline diff check、Markdown 相对链接、状态、禁止目录和干净现场冻结检查均 exit `0`；冻结时共检查 21 个 Markdown、24 个本地链接，无 remote/upstream、无 Git lock 或可见 Git writer。
- 第二阶段候选前 working 检查确认 HEAD 精确为计划 Commit，working 路径精确为第二阶段 11 路径白名单，staged/untracked 为空；baseline 到 HEAD、working、staged、untracked 的 no-renames 路径并集精确为两阶段总白名单 12 路径。计划 Parent/baseline/working/cached 的适用 diff check 均 exit `0`。
- 候选前 Markdown 检查覆盖全部 21 个 Markdown 与 24 个本地链接，exit `0`。当前有效规则、导航、路线图、BP00 白名单、BP01-BP05 活跃交付引用和后继拓扑均使用 `spec/blueprint/`、`spec/contract/`、repository-root Application workspace 与顶层 `modules/` 语义；六个 Blueprint 计划均只保留 `README.md` 入口，未把路径白名单提升为 BlueprintRevision 成员集合。
- 布局语义与状态断言、PC00-PC05 相对 baseline 只读检查、根 `AGENTS.md` 唯一性、禁止目录/语言原生源码目录/翻译资产/旧 validator 缺席检查均 exit `0`。PC01-PC05=`accepted`、PC06=`in_progress`、BP00-BP05=`planned`；PC05 closeout 与旧 readiness source 历史保留，BP00 execution baseline 未锁定，Blueprint/Contract/Application/Module 均未开始。
- 人工逐行审查确认第二阶段只调整当前路径与职责、BP00 readiness/交付白名单、BP01-BP05 活跃交付引用和 AL00/AP00 物理目录责任；Blueprint -> Contract -> Application 权威顺序、全部独立成熟度 Gate、领域事实、状态机和 PC00-PC05 历史未改变。候选 Commit 不能记录自身 hash；精确 Commit、Parent、路径和冻结结果由任务报告提供，并等待未参与修改者独立只读审查。
- 本段写入后必须对最终 working 与 staged 快照从头重跑上述完整检查；候选 Commit 形成后还必须从冻结 Commit 重跑。任何失败结果不得计为通过证据。

## 独立审查与 closeout 记录

- 精确候选为 `1c1cd343980fdb9c95885ca31db33feb31cb7780`，Parent 为计划 Commit `3859c1fa63f91d5d15326b1d11d86f02a789e3f3`，提交路径精确为第二阶段 11 路径；baseline 到候选的累计范围精确为两阶段 12 路径。
- reviewer threadId=`019fd6c0-1d2d-7c70-8843-99d2508bea0c`、hostId=`local` 对精确候选完成全程只读审查，结论 blocker=`0`、major=`0`、minor=`0`。审查确认 Parent、候选路径、累计范围、21 个 tracked Markdown/24 个本地链接、PC00-PC05 blob、`spec/blueprint/` 与 `spec/contract/` 职责、`START_HERE.md` 去除、AL00/AP00 权责、完整成熟度链、禁止路径和最终干净现场全部通过；该审查只作为 closeout 输入，不形成 Veronica Gate/Evidence 或成熟度。
- closeout 前 writer 从精确候选重新核验 branch、HEAD、working/staged/untracked、remote/upstream、Git lock、worktree、可见 writer、根 `AGENTS.md` 唯一性、候选 Parent/路径、baseline 累计路径、全部适用 diff/show check、21 个 tracked Markdown/24 个本地链接、PC00-PC05 只读、禁止路径、状态和未开始成熟度，结果均符合预期。
- closeout 提交只修改本计划、`plans/README.md` 与 `STATUS.md`，将 PC06 从 `in_progress` 调整为 `accepted`，BP00 保持 `planned`；为避免 Commit 自引用，本提交不预写 closeout SHA，真实值只允许在提交形成后由后继 readiness 记录引用。
- 独立审查与 closeout 未发现 Scope、Non-goals、路径、权威顺序、成熟度或外部操作偏差。剩余风险继续以本计划“剩余风险”为准；review 0/0/0 和 Repository closeout 不证明 Blueprint、Contract、Application、Module 或任一 Gate 成熟度。

## Closeout 冻结与 BP00 readiness 记录

- closeout Commit `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 的 Parent 精确为候选 `1c1cd343980fdb9c95885ca31db33feb31cb7780`，提交路径精确为 `STATUS.md`、本计划与 `plans/README.md`。`git diff --check HEAD^ HEAD`、`git show --check`、21 个 tracked Markdown/24 个本地链接、PC00-PC05 只读、状态矩阵、禁止路径、成熟度和 working/staged/untracked 全空检查均通过。
- closeout `git commit` 再次提示 committer identity 由主机配置自动推导为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史，Parent、路径和冻结验证不受影响。
- 本后继 readiness 记录只将真实 closeout `6e0eb8f4cf39e68e9984bfc52eb1418e4ace24e3` 设为 BP00 readiness source，并将 BP00 从 `planned` 调整为 `ready`。PC06 保持 `accepted`，BP01-BP05 保持 `planned`；PC05 closeout 与更早 source 保留为历史但不再是当前 source。
- BP00 execution baseline 仍未锁定，必须等待仓库所有者未来另行明确派发，并在 `ready -> in_progress` 时按当时未漂移 HEAD 锁定。PC06 baseline、计划、候选、closeout 和本 readiness Commit 都不能充当该 execution baseline；本 readiness Commit 不自引用自身 SHA。

## Rollback

- 第一阶段提交前只撤销本任务在精确三路径中的未提交修改，并保留任何无法归因的变化。
- 计划 Commit 或候选交付形成后，回滚必须使用新的显式本地 Commit，不得重写历史。
- closeout 或后继 readiness 提交形成后，任何回滚都必须使用新的显式本地 Commit；若已被 BP00 readiness 或后继任务消费，必须先索引并授权独立回滚/修订切片。
- 候选进入独立审查或被后继计划引用后，必须先索引并授权独立回滚/修订切片；不得删除验证失败、审查 finding、旧 readiness 或历史路径记录。
- 本切片不含运行时、数据、部署、生产或外部发布回滚。

## 偏差

- 启动审计、必读、引用审计和第一阶段计划编写前无 Scope、Non-goals、基线、状态、路径、writer 或外部操作偏差。
- 第一阶段 `git commit` 提示 committer identity 由主机配置自动推导为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史，计划 Commit Parent、路径和冻结验证不受影响。
- 候选独立审查和获授权的严格两提交收口均发生在计划预设的候选冻结之后；未扩大候选交付范围，未修改 PC00-PC05 历史事实，未产生外部操作偏差。

## 剩余风险

- 本切片只定义未来物理布局约束，不创建 Blueprint、Contract 或实现资产；路径一致不证明任何架构或平台成熟度。
- BP00 仍须形成精确 BlueprintRevision 成员集合、ADR 成员关系、identity、canonical Digest、自引用规避与可重复验证；扁平交付白名单不能替代这些决定。
- AP00 仍须在精确上游架构、契约、Gate、ApplicationDependencyLock 和技术栈输入下决定语言原生目录、进程与实现拓扑；仓库根 workspace 不能被解释为已经开始 Application。
- `modules/` 的后续物理结构、构建工具和准入资产仍未决定；保持顶层路径不形成 Module 资格。
- 本地提交位于无 remote/upstream 的 checkout，未获得远端持久性；未授权也不会执行 push 或外部发布。
