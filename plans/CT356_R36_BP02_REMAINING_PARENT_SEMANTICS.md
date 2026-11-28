# CT356 r36 BP02 remaining parent semantics

`accepted`（C2 处置；C3 全 open）。目标是按 accepted r36 当前规范补齐 BP02 原 996 父中尚未有
r36 逐父处置的 948 父。范围覆盖 member03、member09、7 个 BP02 ADR 和 4 个 BP02R3 ADR。
CT314 的 Provider 48 父属于本片输入背景，不能替代其余父项。全部 948 行保持 C3 open 与
case not executed。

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
21 列，guard 8 行、14 列，inventory 13 行、9 列。所有 CSV 为 UTF-8/LF，source current_text
与 r36 文件实际区间逐行一致，948 父与 work 一对一，94 个精确 source architecture case 对应
95 个 source-unit 引用，130 个 case requirement 均保持 open/not_executed。217 个 DECISIONS
source 行全部按 canonical block 写入 \`current_adr_id\`（11 个有效 ADR；R2 块 23/13 行），旧 R1
identity 只保留在 legacy \`adr_id\`。phase 现为 identity 216、artifact 218、module 150、
offering 73、test 111、common 22、public-target-baseline 19、cross-owner-boundary 9、
architecture-cases 130。独立审查与复核完成：P1/P2 关闭，P3 记录为不阻断；CT356 的 C2 处置
accepted，C3 全 open。

## Acceptance

- 首轮 `6755ab4b` 语义 P1/P2/P3=1/5/7；第二轮 `4fd4629f` 语义 2/5/6；第三轮 `31c90d2b`
  语义 0/5/8、结构 P1=1/P2=3（均文档/记录层）。
- 修复后 `4449b272` 语义复核 P1/P2=0/0；结构复核 P1=0，剩余文档列名/phase 段/guard 裁决
  已在本 commit 关闭。
- 本 commit 接受 C2 处置：948 行 owner/phase/guard/source/work 一致，8 guard 三组闭包一致；
  C3 全 open，C3 residual 见下节。未提升为 C2/C3 完成、真实 source/current、读取、事务、
fencing、runtime/Gate 或生产成熟度。

## Independent review and rework

### 首轮审查（immutable \`6755ab4b\`）

语义 P1/P2/P3=1/5/7，结构首轮 0/1/4、第二轮 0/0/4。已重做：
- P1-1（首轮）：33 个 Provider reference/binding 父（O-02-0182..0212、O-02-0797/0798）改为
  Provider Lifecycle Authority / module，并挂 G-module-provider-lifecycle（126→159 父）。
- P2-1..P2-4（首轮）：19 个 zero-target 父归 Capability Governance / identity；2 个 interop
  父归 Interoperability Mapping / module；O-02-0933..0936 统一 identity；22 个 common-rule
  父单列 common-governed-decision；5 个 deferred 父归 identity。
- P2-5/P3-1 等：replay、MD-U0610、current_adr_id、文档 P3 关闭。

### 第二轮复核（immutable \`4fd4629f\`）

语义 P1/P2/P3=2/5/6，结构 0/1/4。已修：
- **P1-2（closed）**：12 个原 BP01/BP03/BP04/BP05 父保留非 BP02 current_owner
  （O-02-0002..0005、O-02-0241/0242、O-02-0273、O-02-0282..0284、O-02-0954、O-02-0977）。
- 结构 P2-1：变更范围说明改为“88 行 owner/phase/rule + 33 行 G-module 挂载 + 12 行跨域 owner”。
- 结构 P3-1..P3-4：43/10 IDs、O-02-0413、5-unit 例外、replay/phase_error 模板说明。

### 第三轮修正（closed）

- **P1-1（closed）**：r36 新增 Provider allocation source 已由 CT314 的
  r36_provider_sources.csv 登记（F-owner/AF-owner 等 61 unit）；P1–P7 required cases 已由
  CT314 的 PV-W104..PV-W110 登记。CT356 的 33 Provider 父引用这些 unit 作为 owner 依据；
  CT314 的 48 父子覆盖仍不覆盖 33 父，130 只是原父 case 集。
- **P2-1（closed）**：R3-004 9 行（O-02-0924..0932）改挂
  G-identity-scope-checkpoint|G-module-provider-lifecycle，owner 改为 Capability Governance
  and Interoperability Mapping authorities；36 required case 按 4 个 ADR owner 组分派。
- **P2-2（closed）**：94 精确 case 的 owner 改为原 authority_owner（BP02 Capability
  Governance/Artifact/Transformation/Skill/architecture）；36 required case 用 ADR owner 组；
  不再使用 TF00/App owner。

### 第四轮修正（closed）

- **P2-3（closed）**：19 个 zero-target 父（O-02-0745..0758、O-02-0969..0973）单列
  \`public-target-baseline\` phase，并挂新的 \`G-public-target-baseline\`（19 父/19 work/3 source）；
  identity 不再是 zero-target 的桶。
- **P2-5（closed）**：8 个跨域 boundary/deferred 父（O-02-0411/0412、O-02-0413、
  O-02-0740..0744）单列 \`cross-owner-boundary\` phase，明确 BP01/03/04/05 与 Kernel admission
  保持独立，不被 BP02 identity 桶吸收。

### 第五轮修正（closed）

- **P2-① cross-owner owner/guard（closed）**：9 父（0411/0412/0413/0740..0744/0212）owner 改为
  BP02 architecture authority，并挂新 G-cross-owner-boundary（9 父/9 work/8 source）；0744
  移出 G-identity。
- **P2-② Provider guard（closed）**：9 个 separation 行（0182..0190）挂 G-identity、23 个
  binding-use 行（0191..0211、0797/0798）挂 G-module（O-02-0208 同时挂两者，9/23 非互斥）；
  O-02-0212 归 cross-owner；G-identity 的 source_refs/applicability 已扩写（G-module 原文已
  覆盖 Provider binding，未改）；文档不再写 33 全挂 G-module。
- **P2-③ R3-004（closed）**：9 行改挂 G-public-target-baseline|G-module-provider-lifecycle；
  G-public 由 19 扩到 28 父。
- **P2-④ C2（closed）**：\`current_predicate\`/\`current_applicability\` 改名 \`legacy_predicate\`/
  \`legacy_applicability\`，不再以 current 命名断言 currency；逐父场景重推导归 C3。
- **P2-⑤ 计数（closed）**：390/395 → 217/395 有父、222/395 有 obligation_ids、5 例外；
  guard 6→8；33→32 Provider（0212 归 cross-owner）。

### C3 residual（不阻断本 C2 切片）

- work 的 replay/phase_error 是统一生命周期模板；stale/conflict/cross-lineage/wrong-Digest/
  wrong-current-head 未逐父/逐 ADR 重推导，保持 C3 open。
- 26 个占位 owner（22 common + 4 alternatives）/部分 guard 关键词驱动；94 精确 case 的 work.normal 是通用句、
  required result 在 requirement；5 个 CT314-only unit 行级仍 mapped（remaining 已注明）；
  source.obligation_ids 仍含 CT314 48 父的 59 对；无 guard 行按索引原则保留。

当前 phase：identity 216、artifact 218、module 150、offering 73、test 111、common 22、
public-target 19、cross-owner 9、architecture-cases 130；guard 8 行。CT356 的 C2 处置待
最终复核；C3 全 open。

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
governance 父归 identity；另 33 行新增 G-module 挂载、12 个原 BP01/03/04/05 父保留非 BP02
owner；未改 id/16 列/source/work 链接/其他 guard；
(3) 同一 candidate 为同步 21 表计数改动了白名单外的 CT355 计划与 R36_BP04_DISPOSITION.md，
仅措辞/盘点数，已纳入本计划偏差记录；
(4) 结构复审后把 184 个 DECISIONS source 行的 current_adr_id 按 canonical block 补全，
并把 948 行 replay 的 “ordinary read lawful” 改为 “independently governed and unproven”；
(5) 第二轮独立复核发现 P1-1（r36 新增 Provider source/case 未登记）与 P2-1..P2-5 仍未闭；
CT356 保持 in_progress，不产出 accepted 状态或新的全域 C2/C3 声明。后继切片需先新增
r36 source unit 与 P1–P7 case，再重排 36 required case、zero-target/common-rule/跨域
boundary 与逐父场景字段。
原子穷尽、跨域传递闭包、全部 C3 规范边、真实 source/current/read、物理事务、runtime/Gate
与 C4–C7 仍待，不能以 948 行或文档验证宣称全域完成。
