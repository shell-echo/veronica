# CT357 BP00 remaining parent semantics

`in_progress`。目标：按 accepted r36 当前规范处置 BP00 原 1093 父中尚无显式当前行的 876 父
（1093 − 11 `r36_oad_use` − 206 `r34_package`）。范围覆盖 member00 345、member01 387 与
9 个 BP00 ADR 的 144 父。全部行保持 C3 open 与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_DISPOSITION.md,ATOMIC_TRACE.md,C2_C3_COMPLETION_PATH.md,
R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
traceability/{r36_bp00_sources.csv,r36_bp00_disposition.csv,r36_bp00_work.csv,
r36_bp00_guards.csv,r36_parent_disposition_inventory.csv}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 的 member00（00_ARCHITECTURE_BASELINE.md）、member01
（01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md）、README.md 与 9 个 BP00 ADR canonical block。
9 个 BP00 ADR canonical block 文本在 r29 与 r36 相同（行号 001–008 +7、009 +616）；
member00（209→218 行）、member01（231→275 行）、README（175→177 行）在 r36 有新增/改写，
不能按统一 offset 复制。输入身份来自 BLUEPRINT_INPUT_SCOPE.md / R36_BLUEPRINT_ACCEPTANCE.md。
bp00_sources/bp00_obligations 与 CT143 是原身份；r36_oad_use 与 r34_package 只解释已处置 217 父，
不改变其余 876 父的 authority。

## Required behavior and completion criteria

- 保留原 16 列及正常、失败、unknown、replay 预期；追加 current owner、phase、applicability、
  direct/context source、work、guard 与 C3 状态。
- source 逐 unit 重锚 r36：按唯一文本定位 594 个位移 unit 与 189 个同位 unit；
  13 个文本变化 unit 逐项裁决（revision-only、DECISIONS 声明、member01 表行、README profile
  替换）；DECISIONS BP00 ADR block 行号 001–008 +7、009 +616，不使用统一全文件 offset。
- 876 父按 section/authority 分 phase：boundary/invariants、concept audit、canonical rules/
  identity/lineage/scope/actor、eligibility/applicability、admission matrix、fact authority
  matrix、failure convergence、information layers/high-level IO/phase boundaries、package/ADR
  metadata、case requirements。每父一条 work。
- 仅在父项实际消费条件时建立 guard；40 个 case_requirement 保留原 case 语义，不提升为 C6、
  Gate 或 runtime authority。

## Phase design (dry-run)

876 父按 source section/authority 预映射为 12 个 phase，合计 876，无 other/unknown：

| phase | 父项数 | 来源 |
|---|---:|---|
| concept-audit | 227 | member00 Project concept audit |
| admission-matrix | 145 | member01 Kernel Admission Matrix / Admission negative fixtures |
| fact-authority-matrix | 128 | member01 Logical context and fact authority matrix |
| package-adr-metadata | 123 | DECISIONS BP00 ADR 元数据 |
| failure-convergence | 51 | member01 Failure convergence / Cross-context consistency |
| canonical-rules | 46 | member00 Common canonical rules |
| case-requirements | 40 | binding_role=case_requirement |
| kernel-boundaries | 34 | member00/01 high-level IO、phase/writer boundaries、Witness/TF interface |
| boundary-invariants | 28 | member00 boundary/invariants/revision/contract/snapshot/ownership |
| eligibility-applicability | 24 | member00 Eligibility and applicability |
| information-layers | 20 | member01 Information layers |
| identity-lineage | 10 | member00 Identity spaces / Lineage, scope, actor |

current_owner 取原 authority_owner（BP00 内容除 README profile 外与 r29 相同）；3 个
superseded README 父（MR-U0001/2/3 对应）进 superseded-unknown，不机械映射。guard 只在
父项实际消费条件时建立，首轮不按 phase 机械扇出。

## Non-goals and stop conditions

不改 Blueprint、原 bp00 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、provider/module issuer、物理端点、runtime/Gate 和全域 C2/C3 继续未闭。
无法精确定位、需要新 owner 或语义变化时保留 unknown 并停止受影响结论。

## Source delta findings

对 796 个原 BP00 source unit 在 r36 中逐 unit 查找并已建 [r36_bp00_sources.csv]：
- **783 个 literal_equal**：其中 189 个在同一起止行，594 个行号位移但文本逐字存在（按唯一文本/
  ADR block 定位；r36 DECISIONS 新增 60 项本地声明与 5 个 replacement，漂移非均匀）；
- **10 个 blueprint_revision_or_current_edit**：M00-U0003、M01-U0004（revision identity 串
  0029→0036）、M01-U0017（fact authority 表行新增 OAD/Provider 行）、MD-U0027/0033/0089/0095
  （DECISIONS 本地声明 58→60/replacement 语法）、MR-U0023（README metadata block）、
  MR-U0041（README local ADR declaration 58→60/replacement）；
- **3 个 superseded_or_removed**：MR-U0001/0002/0003（README 由 Scoped Cleanup Executor profile
  改为 Owner Allocation/Exact Scenario Source profile；原 cleanup 文本在 r36 不存在，按 unknown/
  superseded 处置，不机械复制）。

来源表已核：796 行、22 列、0 越界、309 个 ADR unit 全在 9 个 BP00 canonical block 内，
783/10/3 三类关系与 r36 字节一致。r36 新增内容（member00 initial-installation boundary、
member01 Memory/WorkOrder grants/Provider original references/Witness Scenario/initial-installation/
OAD 行）不在原 796 unit 中，属新 r36 原子，需后继切片登记，不能计入本片 876。

## Verification and acceptance

核 876 父集合恰等 1093 原父扣除 11 `r36_oad_use` 与 206 `r34_package`；原 16 列逐值保留；
796 source unit 的 current_text 与 r36 字节一致；9 个 BP00 ADR canonical 边界真实匹配；
source/work/parent/guard direct/context 双向集合一致；CSV UTF-8/LF/列宽/round-trip、路径、
`git diff --check` 与无 Git 自包含读取。两位未参与写入者审查精确 candidate，先从原规范推
场景，再核 owner/phase/适用性、反例和 C3 开放边界。

当前候选已生成：disposition 876 行×27 列、work 876 行×21 列、source 796 行×22 列、guard
4 行×14 列。phase 12 类合计 876；40 个 case_requirement；876 行全 `c3_status=open`、
`case_status=not_executed`；876 = 1093 − 11 − 206、原 16 列、source↔work↔parent↔guard 双向、
CSV UTF-8/LF/列宽/round-trip 均通过。独立审查尚未完成，CT357 仍不能 accepted。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。不引入依赖、服务或外部
副作用。原子穷尽、跨域传递闭包、全部 C3 规范边、真实 source/current/read、物理事务、
runtime/Gate 与 C4–C7 仍待，不能以 876 行或文档验证宣称全域完成。
