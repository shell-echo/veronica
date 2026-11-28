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
source 行全部按 canonical block 写入 `current_adr_id`（11 个有效 ADR；R2 块 23/13 行），旧 R1
identity 只保留在 legacy `adr_id`。phase 现为 identity 245、artifact 220、module 140、
offering 74、test 139、architecture-cases 130。独立审查已完成；结构项除已修项外通过，语义
项仍有 P1/P2 未闭，CT356 不能标记 accepted。

## Independent review findings (open)

独立语义/结构审查读取 immutable candidate `6755ab4b`。语义 reviewer 原始计数 P1/P2/P3=1/5/7，
未闭为 1/4/6；结构 reviewer 首轮 0/1/4（其 P2-1 与 4 个 P3 已在 `d3e56c58` 复核关闭），
第二轮 0/0/4 文档 P3（已在本次修正）。以下未闭项按语义 reviewer 原始编号列出：

- **P1-1 Provider reference/binding owner/phase**：33 父（O-02-0182..O-02-0212、
  O-02-0797/O-02-0798）的 current_owner/phase 为 Capability Governance / identity，与 accepted
  r36 明确 “Provider Lifecycle Authority is the sole Veronica writer of ProviderDefinitionRef /
  ExternalProviderServiceRef / ProviderBindingRef”（member03:189-195、DECISIONS:1220-1226）
  冲突；CT314 同族父的 current_owner 是 Provider Lifecycle Authority。
- **P2-1 zero-target/interop 归属**：O-02-0745..O-02-0758、O-02-0969..O-02-0973 归 test owner，
  与 member09:329-330 的 Capability Governance 选择冲突；O-02-0974/O-02-0975 的
  Interoperability Mapping 归属仍归 test。
- **P2-2 R3 alternatives/interop**：O-02-0933..O-02-0936 四条相同 alternatives predicate 分属
  module/offering/test；R3-004 的 28 行修正不彻底。
- **P2-3 common governed-decision**：O-02-0414..O-02-0434、O-02-0976 被收窄为 module owner，
  与跨 owner common rule 及 G-artifact/G-offering guard 证据冲突。
- **P2-4 deferred concerns**：O-02-0740..O-02-0744 归 test，缺少该 phase 依据。
- **P3-2（原始）**：193/395 source unit 的 direct_work_ids 与 context_work_ids 有交集
  （960 对，CT314 为 0），与 “direct/context 分开” 的表述不一致，放大了 context 边。
- **P3-3（原始）**：130 个 case requirement 实为两种模型（94 非平台 case owner/
  G-architecture-case；36 original_type_scoped_requirement/域 guard），计数相同但不能合并语义
  （已在 R36_BP02_DISPOSITION.md 说明）。
- **P3-4（原始）**：243/948 work 行无任何 guard，且同一来源序列内不一致（O-02-0208 有 guard、
  O-02-0204..0207/0209..0211 无）；guard 反向集合通过不等于 phase 边界有 guard 证据。
- **P3-5（原始）**：22 个 qualification 父的 current_applicability 仍含 “当前r29显式zero
  target”，与 current_revision=0036 并列时需说明它是原值逐字保留，不是 r36 重推导。
- **P3-6（原始）**：O-02-0411/O-02-0412 的 artifact phase 与 “ownership/deferred surface”
  来源段缺少直接依据。
- **P3-7（原始）**：phase 归属理由需随 P1/P2 的新 owner/phase 边界重写；当前页只保留
  “部分修正” 说明。

已关闭：语义 P2-5（replay “ordinary read lawful” 越界，948 行改为 “independently governed and
unproven”）、语义 P3-1（MD-U0610 清单）；结构 P2-1（current_adr_id 217/217）；结构首轮
P3-1..P3-4（MD-U0610、4→36、handoff 过期、definition_gap）与第二轮 P3-1..P3-4（链接、
handoff 状态、current_adr_id 说明、计数对账）。上述 P1/P2 需要重新推导
owner/phase 边界（可能新增 Provider reference/binding 与 common-rule phase），属于本片停止
条件；CT356 保持 in_progress，不提交 accepted 状态。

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
（282/258/204/66/138）且漏 architecture-cases 行，已按 CSV 实测改为 245/220/140/74/139/130；
(2) 同一 candidate 将 BP02R3-002/003/004 的 28 个 ADR decision 行归入
module/provider/skill-lifecycle，与来源 ADR 主题及原 authority_owner 冲突，已按 ADR 主题改为
offering 8 行、test 20 行，不动 id/source/work/guard；其中 R3-004 的 zero-target 5 行与
interop 2 行仍被独立审查列为 P2，未视为已闭合；
(3) 同一 candidate 为同步 21 表计数改动了白名单外的 CT355 计划与 R36_BP04_DISPOSITION.md，
仅措辞/盘点数，已纳入本计划偏差记录；
(4) 结构复审后把 184 个 DECISIONS source 行的 current_adr_id 按 canonical block 补全，
并把 948 行 replay 的 “ordinary read lawful” 改为 “independently governed and unproven”；
(5) 本片在语义 P1/P2 未闭时停止于 in_progress，不产出 accepted 状态或新的全域 C2/C3 声明。
原子穷尽、跨域传递闭包、全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate
与 C4–C7 仍待，不能以 948 行或文档验证宣称全域完成。
