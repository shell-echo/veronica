# CT356 r36 BP02 remaining parent semantics

`in_progress`。目标是按 accepted r36 当前规范补齐 BP02 原 996 父中尚未有 r36 逐父处置的 948 父。
范围覆盖 member03、member09、7 个 BP02 ADR 和 4 个 BP02R3 ADR。CT314 的 Provider 48 父属于
本片输入背景，不能替代其余父项。全部 948 行保持 C3 open 与 case not executed。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_DISPOSITION.md,ATOMIC_TRACE.md,C2_C3_COMPLETION_PATH.md,
R36_C2_PARENT_DISPOSITION_INVENTORY.md}、
traceability/{r36_bp02_sources.csv,r36_bp02_disposition.csv,r36_bp02_work.csv,
r36_bp02_guards.csv,r36_parent_disposition_inventory.csv}、
`plans/CT356_DEEPSEEK_HANDOFF_PROMPT.md`。
仅同步 21 表计数时另触碰 plans/CT355_R36_BP04_CURRENT_DISPOSITION.md 与
plans/contract_foundation/R36_BP04_DISPOSITION.md；两者接受范围本身不改，已在偏差记录。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

完整 accepted r36 与独立接受预期来自 BLUEPRINT_INPUT_SCOPE.md / R36_BLUEPRINT_ACCEPTANCE.md。
当前 source 读取 member03、member09 和 DECISIONS 的 BP02-001..007-R1、BP02-004-R2、
BP02R3-001..004-R1 canonical blocks。bp02_sources.csv、bp02_obligations.csv 和 CT314
只解释原身份与已处置 Provider 子集，不改变当前领域 authority。

## Required behavior and completion criteria

- 保留原16列及所有正常、失败、unknown、replay、phase 预期，追加 current owner、phase、
  applicability、direct/context source、work、guard 和 C3 状态。
- 逐源按当前 r36 实际成员行和每个 ADR canonical START/END 边界定位。member03 的新增
  Provider 区间与 member09 的新增配置/生命周期区间单列，不能用统一 offset 或旧 r34 行号。
- 948 父各有一条当前 work，保留 identity/content/scope/checkpoint、Module/Skill/Offering/
  Selection/Completion/Admission、zero target、required architecture case 的 owner 和 phase。
- 仅在父项实际消费 Provider/OAD/Memory/Scenario/Execution 条件时建立 context。CT314 的 48
  Provider 父只登记其直接范围，不把 synthetic 子覆盖扩展到其余 BP02 父。
- 94 个精确 `source architecture case requirement` 父项对应 95 个 source-unit 引用，其中
  O-02-0807 有 member03 与 ADR 两个来源。另有 36 个 required architecture case 父项
  （4 组 BP02R3 ADR 各 9 类），均保留 `case_requirement` 状态，不能提升为 C6、Gate 或
  runtime authority；两者合计 130 个 case requirement。

## Non-goals and stop conditions

不改 Blueprint、原 bp02 CSV、Contract 源码、部署或真实运行。真实 source/current、合法读取、
持久事务、Provider/Module/Skill issuer、物理端点、runtime/Gate 和全域 C2/C3 继续未闭。
无法精确定位、需要新 owner 或语义变化时保留 unknown 并停止受影响结论。不得用 CT314、旧 r34
定位、zero target 或相同文字推导当前闭合。

## Verification and acceptance

核 948 父集合恰等原父扣除 CT314 48 父，原16列逐值保留，source/current 区间与 r36 字节一致，
11 个有效 ADR canonical 边界真实匹配，source/work/parent/guard direct/context 双向集合一致。
核 CSV UTF-8/LF/列宽/往返、路径、`git diff --check` 和无 Git 自包含读取。两位未参与写入者审查
精确 candidate，先从原规范推场景，再核 owner/phase/适用性、反例和 CT314 子覆盖边界。

当前候选验证已完成结构检查。source 表 395 行、22 列，disposition 948 行、28 列，work 948 行、
21 列，guard 6 行、14 列，inventory 13 行、9 列。所有 CSV 为 UTF-8/LF，source current_text
与 r36 文件实际区间逐行一致，948 父与 work 一对一，94 个精确 source architecture case 对应
95 个 source-unit 引用，130 个 case requirement 均保持 open/not_executed。217 个 DECISIONS
source 行全部按 canonical block 写入 \`current_adr_id\`（11 个有效 ADR；R2 块 23/13 行），旧 R1
identity 只保留在 legacy \`adr_id\`。phase 现为 identity 243、artifact 218、module 151、
offering 73、test 111、common-governed-decision 22、architecture-cases 130。独立审查的
P1/P2 已按 r36 重做，待独立复核后 accepted。

## Independent review and rework

首轮独立审查读取 immutable \`6755ab4b\`：语义 P1/P2/P3=1/5/7，结构首轮 0/1/4、第二轮 0/0/4。
已按 accepted r36 重做并关闭：

- **P1-1（closed）**：33 个 Provider reference/binding 父（O-02-0182..O-02-0212、
  O-02-0797/O-02-0798）改为 Provider Lifecycle Authority / module phase，并挂
  G-module-provider-lifecycle；G-module 由 126 父扩到 159 父/159 work/30 source。
- **P2-1（closed）**：19 个 zero-target 父（O-02-0745..0758、O-02-0969..0973）改为
  Capability Governance Authority / identity；O-02-0974/O-02-0975 改为 Interoperability
  Mapping Authority / module。
- **P2-2（closed）**：O-02-0933..0936 四条 alternatives 统一归 identity/scope/classification。
- **P2-3（closed）**：O-02-0414..0434、O-02-0976 共 22 个 common-rule 父单列
  common-governed-decision，owner 为 exact BP02 owner / no aggregate writer。
- **P2-4（closed）**：O-02-0740..0744 共 5 个 deferred-concern 父归 identity。
- **P3-6（原）（closed）**：O-02-0411/O-02-0412 归 identity。
- **P3-7（原）（closed）**：phase 理由与本页已按新边界重写。
- 早前已关闭：P2-5 replay 越界、P3-1 MD-U0610、结构 P2-1 current_adr_id、结构文档 P3。

重做仅改 88 行的 current owner/phase/rule（disp 与 work 同步）与 G-module 的三组列表；
未改 id、16 列、source/work 链接、其他 guard。仍记录为 residual（不阻断本片）：
- direct/context 在 193 unit 有 960 对交集；\`context_work_ids\` 是 guard 闭包超集，包含 direct
  work，不是互斥关系（已在 R36_BP02_DISPOSITION.md 说明）。
- guard 是实际消费条件索引，不保证每个 phase 父项挂 guard；未挂 guard 不等于无约束。
- 22 个 qualification 父的 \`current_applicability\` 是原 16 列逐字副本（含 r29 限定），
  不是 r36 重推导。

新 phase 计数：identity 243、artifact 218、module 151、offering 73、test 111、
common-governed-decision 22、architecture-cases 130。CT356 待独立复核本轮 candidate 后
才能 accepted。

## Handoff for the next agent

接续时先读本计划、[STATUS.md](../STATUS.md)、[R36_BP02_DISPOSITION.md](contract_foundation/R36_BP02_DISPOSITION.md)、
当前四张 `r36_bp02_*.csv` 和 [CT314 Provider 处置](CT314_R36_PROVIDER_DISPOSITION.md)。
先锁定当前 HEAD 和工作树，再从 accepted r36 原规范推导 identity/scope、Artifact/Skill、
Module/Provider lifecycle、Offering/Selection/Completion、Test/Qualification/Formal Admission、
zero-target、replay/unknown/conflict 场景。复核 `current_adr_id`、source↔work↔parent↔guard
双向集合，确认 CT314 的 48 父没有扇出到其余 948 父。独立 reviewer 只读 immutable candidate，
返回 P1/P2/P3 和精确 finding。所有 finding 关闭后才把本片状态改为 accepted，提交并推送。

## Rollback, deviations and residual risk

失败保留可审查 diff，已提交修改用新显式 Commit 回滚，不改共享历史。不引入依赖、服务或外部副作用。
已记录偏差：(1) candidate 20e9c176 的 R36_BP02_DISPOSITION.md phase 表计数为旧分类
（282/258/204/66/138）且漏 architecture-cases 行，已按 CSV 实测重算；
(2) 首轮 28 行 R3 phase 修正被语义审查指出不彻底，已由本轮 88 行重做取代：33 个 Provider
reference/binding 父归 Provider Lifecycle / module、19 个 zero-target 父归 Capability
Governance / identity、2 个 interop 父归 Interoperability Mapping / module、22 个 common-rule
父单列 common-governed-decision、4 个 alternatives/5 个 deferred/2 个 ownership/1 个 platform
governance 父归 identity；仅改 owner/phase/rule 与 G-module 三组列表，不动 id/16 列/source/work
链接/其他 guard；
(3) 同一 candidate 为同步 21 表计数改动了白名单外的 CT355 计划与 R36_BP04_DISPOSITION.md，
仅措辞/盘点数，已纳入本计划偏差记录；
(4) 结构复审后把 184 个 DECISIONS source 行的 current_adr_id 按 canonical block 补全，
并把 948 行 replay 的 “ordinary read lawful” 改为 “independently governed and unproven”；
(5) 本轮重做后 CT356 仍保持 in_progress，待独立复核新 candidate 后才 accepted；在此之前
不产出 accepted 状态或新的全域 C2/C3 声明。
原子穷尽、跨域传递闭包、全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate
与 C4–C7 仍待，不能以 948 行或文档验证宣称全域完成。
