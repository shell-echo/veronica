# BP00R1 Blueprint Revision Packaging and Evolution

## 状态与阶段

`accepted`。本切片是 BP00-owned 的 Repository ProjectControl 修订计划。A1-A6 与 B0 均已完成；B0 强制 plan-only 精确路径锁定已经未参与写入者独立只读审查，结论为 0 blocker / 0 major / 0 minor。B1 按锁定边界形成了 `veronica-blueprint-kernel-v1-revision-0003` Candidate、`ADR-BP00-006-R1` 与非权威 verifier，未修改 accepted BP00 package；C 已完成。D0R1 将原先合并的 D 路径拆为 D1 的仓库外 trusted tuple、D2 的单路径 AcceptanceRecord candidate、D3 的独立复审和 D4 的七路径低风险 closeout 同步；四阶段现已完成。owner 发行的 revision-scoped tuple、D2 record 与 D3 的 0 blocker / 0 major / 0 minor 结论已闭合 `revision-0003` 的 accepted consumption，D4 完成 Repository closeout。BP00 与 BP00R1 均为 `accepted`，BP01 继续为 `blocked`，BP02-BP05 继续为 `planned`。Contract、Application、Module、TF00、Gate/Evidence 与后继成熟度均未开始。

本计划不锁定 BP01 execution baseline，不开始 BP01，也不把本计划的状态、提交或审查提升为 Blueprint acceptance、Gate/Evidence 或任何成熟度结论。

## Baseline（仅任务上下文）

本次 writer 在写入前核验了冻结的 branch、HEAD、三棵树、唯一 worktree 和无锁条件；execution baseline 只保留在可见任务上下文，不写入本计划、`STATUS.md` 或其他 tracked 内容，也不作为 Blueprint identity、Digest、authority 或语义输入。未来 B、D、E 各阶段必须按当时未漂移的上下文重新锁定自己的 baseline。

## 问题陈述

accepted BP00 当前是一个自包含的 immutable package，使用固定 canonical member set、BlueprintRevision identity/Digest、五个 ADR Decision Revision identity/Digest、唯一 `spec/blueprint/ACCEPTANCE_RECORD` 和 package-external trusted tuple。后继 BP01-BP05 需要形成具有累计有效语义的 Blueprint revisions。B1 已针对 accepted package 与后继 revision 如何同时保留、消费者如何显式选择并解析指定 revision、AcceptanceRecord 的 revision scope 和唯一性，以及新 revision 如何避免携带旧 acceptance 冒充自身已接受形成 `base_plus_delta` 规则；C 的唯一 Repository ProjectControl Major 已关闭，D0R1 拆分的 D1-D4 现已完成。该规则以新的 owner-issued trusted tuple、revision-scoped AcceptanceRecord 和 D3 独立复审成为精确 `revision-0003` 的 accepted Blueprint authority，仍不解除 E 的独立 reconciliation 前置。

在 B1 形成 Candidate 前，这些边界未定义；直接覆盖 `spec/blueprint/README.md` 或 `DECISIONS.md` 会改变已接受 revision 的 canonical bytes 并使现有 AcceptanceRecord mismatch，删除或替换旧 package 又会使无 `.git` 的 tracked export 失去已接受 BP00 的独立可验证性。B1 Candidate 保留了旧 package bytes 并提出显式 base+delta 解析；C 与 D1-D4 已完成后，精确 `revision-0003` 已解除该 packaging/evolution correctness/authority blocker，但不主动扩大 BP01 Scope，E 仍须独立完成 reconciliation。

## 目标

由 BP00 后继修订形成一套可审计、VCS-neutral、可移植且 fail-closed 的 Blueprint revision packaging/evolution 规则，使多个 revision/package 能共存，同时保留旧 accepted bytes 和 trusted tuple 的独立消费能力。B1、C 与 D1-D4 已完成，`revision-0003` 现可作为 future BP01-BP05 形成累计有效语义 revisions 的 accepted 输入；BP01 仍须先完成另行授权的 E reconciliation。Repository ProjectControl、Git history 或可变导航字段始终不得成为架构 authority。

### 语义与物理 packaging 定义

- `cumulative semantic revision` / `effective resolved semantics`：后继 revision 对消费者呈现完整的累计有效语义；这是语义结果，不预设成员在物理上如何打包。
- `cumulative self-contained physical package`：单个 package 含该 revision 的完整成员；这是一个待评估的物理表示，不等于累计有效语义本身。
- `base+delta physical representation` / `declared chain`：完整有效语义由精确声明的 base+delta package 集合解析；这是另一个待评估的物理表示，不要求每个单独 delta package 自包含。
- `portable independently verifiable revision set`：不依赖 Git 或在线 registry，包含解析与验证所需的完整声明 package/chain 集合；无论最终选择哪种物理表示，精确 accepted revision 的完整解析输入集合都必须可移植、VCS-neutral、fail-closed 且可独立验证。

B1 Candidate 已在比较 cumulative self-contained physical package 与 base+delta physical representation 后，通过 `ADR-BP00-006-R1` 为本 revision 选择 `base_plus_delta`，并记录 consumer、authority、portability、rollback、复杂度和成本证据。该选择已随 D1-D4 闭合成为精确 `revision-0003` 的 accepted 架构输入；它不使 E/BP01 自动 ready，也不形成后继成熟度。

## Scope

B1 形成的 BP00-owned BlueprintRevision/ADR Candidate 必须至少决定并以证据覆盖以下问题：

1. immutable accepted package 与后继 Candidate、后继 accepted revision 如何同时保留；每个 package 的成员边界、生命周期和读取入口如何隔离。
2. revision package discovery 与 entry resolution；解析不得依赖 Git commit、branch、tag、repository path、worktree、remote 或 object database。
3. 比较但不预设 cumulative self-contained physical package 与 base+delta physical representation/declared chain；若选择前者，说明内容复制、简化消费和独立导出成本；若选择后者，说明链完整性、解析/可用性、断链、缓存、回滚和供应成本。无论选择哪种，精确 accepted revision 的 portable independently verifiable revision set 必须完整、可移植、VCS-neutral、fail-closed 且可独立验证；不得要求每个单独 delta package 自包含。
4. canonical member paths、package identity/Digest、ADR identity/Digest、AcceptanceRecord 路径，以及每类 identity/record 的唯一性作用域；目录位置不得隐含 authority。
5. Candidate 没有 AcceptanceRecord 的表示与验证；accepted package 恰有一个匹配的 immutable AcceptanceRecord 的表示与验证；禁止 `candidate` 或模糊状态作为 acceptance 替代。
6. trusted tuple 如何按 revision scope 解析：authority identity、record identity、expected record Digest 必须绑定精确 BlueprintRevision/Digest 和完整 ADR 集合，不能跨 revision 复用。
7. `current`/`latest` 是否只能作为非权威导航或经明确定义的授权指针；禁止 mutable `latest` 冒充 revision identity、Digest 或 acceptance。
8. supersession、lineage、rollback、consumer precedence 和 conflicting/multiple package resolution；旧 accepted revision 的回滚和并存消费不得依赖 Git 恢复。
9. 现有 accepted BP00 bytes、identity/Digests、AcceptanceRecord 和 trusted tuple 在修订期间、无 `.git` export 中仍可独立验证。
10. 新 Candidate 不得携带旧 AcceptanceRecord、旧 record identity 或旧 trusted tuple 冒充自身 acceptance；复制旧 bytes 必须保持其原 revision scope，不能改变绑定。
11. future BP01/BP02-BP05 如何以新规则形成具有累计有效语义的 revisions、声明 inherited members/ADR、产生新 identity/Digest，并在各自 acceptance 前保持 Candidate-only。
12. verifier 对多 revision/package 的隔离：只解析显式选择的 package，拒绝跨 package member/ADR/AcceptanceRecord 混用；正负测试必须覆盖 malformed、duplicate、conflicting、ambiguous、missing、stale、wrong-scope 和 broken-chain package，并 fail closed。

### 路径策略（分阶段、有限精确白名单）

- A1 原 plan/status 阶段的唯一可写路径固定为 `STATUS.md`、`plans/README.md` 和本计划文件；该三路径限制不代表后续 A4/A5 的路径。
- B0 是强制的 plan-only exact-path lock：只允许修改本计划、`plans/README.md` 和 `STATUS.md`，禁止任何 `spec/blueprint/**` 写入。B0 必须逐文件锁定 B1 与 D 的路径、角色、权威性、canonical-member 归属和 Digest 关系；不得使用 `spec/blueprint/**`、`<revision-id>/**` 或“必要文件”等开放式白名单。B0 完成后必须经未参与修改者独立只读审查，未通过则停止 B1。
- B0 锁定的下一 revision 目录为 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/`。B1 仅可创建以下四个 Candidate canonical member：`README.md`、`00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`DECISIONS.md`；其中 `README.md` 声明该 revision 的精确成员、canonicalization、identity/Digest 及 cumulative 或 base+delta 表示，其他三个文件承载对应 canonical bytes。B1 只能使用该精确 revision identity；需要其他 identity 或路径时必须停止并重新修订本计划。
- B0 同时锁定 B1 的唯一 repository verifier 为 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/verify_revision.py`。它不是 canonical member、不是 authority、不得参与 Blueprint Digest，只能生成可复核的验证结果；不得修改旧 accepted package 的 `spec/blueprint/verify_revision.py`。
- B0 不授权任何 registry/index 文件。消费者必须显式选择 revision package；需要 registry 时必须另行索引计划并锁定精确路径、authority 和 Digest 关系，不能在 B1 中临时创建。
- B0 锁定 D2 的唯一 AcceptanceRecord 路径为 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/ACCEPTANCE_RECORD`。它属于该 revision 的 acceptance artifact，不是 Candidate canonical member；D2 必须使用独立 `veronica-blueprint-acceptance-c14n-v1` canonicalization/Digest，并绑定新 revision、完整 ADR 集合和外部 trusted tuple。
- D0 是 plan-only exact-path replan，只修改本计划、`plans/README.md` 与 `STATUS.md`；它不创建 AcceptanceRecord、不发行 trusted tuple、不改变 Candidate/Blueprint acceptance，也不开始 E 或 BP01。D0 原先将 AcceptanceRecord candidate、独立复审和七份状态同步合并在同一 D candidate，导致复审结果既是 closeout 事实又无法由被审 candidate 如实记录。D0R1 只修改同一三份 ProjectControl 文档，替代该 D 执行边界；它不创建 AcceptanceRecord、不发行 trusted tuple、不改变任何 Candidate/Blueprint lifecycle，也不开始 E 或 BP01。
- D1 是仓库外的 owner trusted-tuple 发行前置，不创建、修改或提交仓库路径。owner 必须为精确 `revision-0003`、其 Blueprint Digest 和完整 ADR 集合发行新的 `trusted_authority_id`、`trusted_record_id` 与 `trusted_record_digest`；本地 writer 不得自行计算后将任何值提升为外部 trust。
- D2 只有在 D1 输入与再次独立授权均完整后由唯一 D writer 形成精确 candidate Commit，且只允许创建 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/ACCEPTANCE_RECORD`。该 record 是唯一 acceptance artifact，必须绑定新 revision、完整 ADR 集合、独立 record identity/Digest 与 D1 tuple，并以该 tuple 验证 accepted consumption。D2 不修改任何状态或导航文档，不宣告 D complete、BP00R1 closeout、E readiness 或 BP01 ready。
- D3 是未参与 D2 写入者对精确 D2 candidate Commit 的独立窄范围只读复审，不修改 tracked 路径。D3 必须达到 0 blocker / 0 major / 0 minor，才是 D4 的输入；C 的既有审查不替代 D3。
- D4 只有在 D3 通过、再次独立授权且路径未漂移后由唯一 Repository 文档 writer 形成新的 closeout sync Commit，且只允许修改 `STATUS.md`、`plans/README.md`、本计划、`README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。它只同步 D1 tuple identity/Digest、D2 AcceptanceRecord identity/Digest、D3 已通过的审查结论、BP00R1 closeout 与未关闭风险；不得修改 AcceptanceRecord、canonical member、trust authority、架构语义、E readiness 或后继成熟度。D4 是低风险、非架构的已证明事实同步，按根规则完成 exact-path 与文档自检；任何额外的只读一致性扫描只作诊断，不能成为要求再次写入 D4 文档的递归前置。
- B1 只可写上述四个精确 Candidate member 与 verifier；不得覆盖、删除、重命名、移动或重绑定旧 accepted BP00 canonical members、旧 `spec/blueprint/ACCEPTANCE_RECORD` 或旧 trusted tuple。若安全路径或文件角色无法在 B0 后保持精确固定，停止并维持 BP01 `blocked`。
- C-E 阶段按各自计划白名单工作；任何需要变更 accepted package bytes 的方案都必须停止，重新索引 BP00-owned revision slice，并重新处理 acceptance tuple，不能在本计划内绕过。

### A 阶段审查修复路径锁定

- A1 plan-only amendment 的唯一写入路径为 `STATUS.md`、`plans/README.md` 和本计划文件。
- A2 navigation correction candidate 的唯一写入路径锁定为 `README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。四份文档只同步当前状态摘要，不成为架构 authority，也不引入具体 package 方案；它们的输入是本计划和 `STATUS.md` 的已证明状态，所有权属于 Repository 文档导航 writer。
- A2 验证必须核对四条精确路径、全仓状态语义和本地 Markdown 相对链接；不得以通配符扩大范围。发现导航与 `STATUS.md` 或本计划冲突、导航反向定义 Blueprint、或出现任何额外路径时立即停止。
- A3 由未参与 A1/A2 写入的独立 reviewer 只读复审 A1/A2 candidate；A3 当时结论为 `REWORK`（1 blocker / 1 major / 1 minor），其 finding 已由后续 A6 独立复审确认关闭，B 仍须遵守 A6 后的 plan-only 路径锁定前置。
- A4 plan-only amendment 的唯一写入路径为 `STATUS.md`、`plans/README.md` 和本计划文件。
- A5 BP01 current-status correction candidate 的唯一写入路径为 `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md`。该计划正文是当前计划状态同步输入，但属于非架构、非 Blueprint authority；A5 writer 只可更新当前状态/派发边界及相关偏差/剩余风险文字，不得修改其 Scope、Non-goals、accepted tuple 表、架构验收/Fixtures、未来 Blueprint 白名单或任何领域语义。
- A6 已由未参与 A4/A5 写入的独立 reviewer 只读复审 A4/A5 candidate，结论为 0 blocker / 0 major / 0 minor；仍保持 BP01 `blocked`，并确认 accepted BP00 package/tuple、Blueprint authority 和 BP02-BP05 未变。A6 通过只解除 A3 findings 的审查阻塞，不替代 B0 的 plan-only 路径锁定、B1 Candidate 写入授权或后续 closeout。

## Non-goals

- A 阶段与 B0 plan-only 路径锁定阶段当时不实施 canonical Blueprint 修复、不创建后继 Candidate package、不写入任何 `spec/blueprint/**`、不开始 BP01、不锁定 BP01 execution baseline。按本计划，B1 当时只有在 B0 独立审查通过及新的明确写入授权后方可执行；现场后来仅按本计划精确白名单形成了 revision-scoped Candidate，但本计划不据此断言该授权前置已满足。D2 只有在 D1 owner tuple、再次明确授权和路径未漂移后才可创建该 revision 的 AcceptanceRecord。
- 永久保护既有 accepted BP00 package：不得覆盖、删除、重命名、移动或重绑定 `spec/blueprint/README.md`、`00_ARCHITECTURE_BASELINE.md`、`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`DECISIONS.md`、旧 `spec/blueprint/ACCEPTANCE_RECORD`、旧 verifier 或旧 trusted tuple。B1 允许创建的新 Candidate member、非权威 verifier 与 D2 的新 revision-scoped AcceptanceRecord 不改变旧 bytes 或旧绑定。
- B1 不创建 AcceptanceRecord；仅 D2 可创建绑定新 revision 的 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/ACCEPTANCE_RECORD` 作为 acceptance artifact，且仅 D4 可按其七条精确文档路径同步 closeout 当前状态；不得复制旧 record 冒充新 acceptance。
- 不定义 BP01-BP05 的领域语义、Contract schema、Gate/Evidence、Application、Module、TF00、签名/Attestation 方案或生产成熟度。
- 不把 Git Commit、Repository status、review、Digest 一致性或本计划状态当作 Blueprint identity、acceptance authority、GateResult、EvidenceBundle 或成熟度。
- 不预先强制 cumulative 或 base+delta 的最终物理方案；该选择必须由未来 BP00-owned ADR 根据 consumer、authority、portability、rollback 和 complexity evidence 决定。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 [Blueprint 子目录规则](../spec/blueprint/AGENTS.md)。
- accepted BP00 canonical package：[Blueprint 入口](../spec/blueprint/README.md)、[架构基线](../spec/blueprint/00_ARCHITECTURE_BASELINE.md)、[稳定 Kernel 与事实所有权](../spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)、[ADR Decision Revisions](../spec/blueprint/DECISIONS.md)、[AcceptanceRecord](../spec/blueprint/ACCEPTANCE_RECORD) 与其只读 verifier。
- 当前冻结的 accepted semantic tuple：BlueprintRevision `veronica-blueprint-kernel-v1-revision-0002`，canonical Digest `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`；AcceptanceRecord `f3af9c5f-598e-48bd-ae90-1958d144db06`，authority `veronica-repository-owner`，record Digest `sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d`；五个 ADR bindings 以 package bytes 和 trusted tuple 为准。
- BP01 计划正文只读，作为被阻塞的下游消费边界；BP02-BP05 计划与其状态保持 `planned`，不作为本次架构 authority。
- A2 的非架构权威导航同步输入锁定为 `README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md` 四条精确路径；它们只消费 `STATUS.md` 与本计划已证明的当前状态摘要，不反向定义 Blueprint。

## 所有权与唯一 writer

- 本切片 owner/writer：BP00 architecture authority 的 Repository 计划 writer；同一时间只允许一个 writer 修改本计划、`STATUS.md` 和 `plans/README.md`。
- 未来 Blueprint Candidate B 由另行授权的 BP00 writer 执行；C 的独立 reviewer 不得参与 B 写入；owner acceptance/closeout 与 B writer 分离。
- D1 只由 owner 在仓库外发行 tuple；D2 AcceptanceRecord writer、D3 reviewer 与 D4 Repository 文档 writer 的职责分离，D3 不参与 D2 写入，D4 不修改 D2 artifact。
- BP01 owner 在 E 阶段只负责 blocked-to-ready reconciliation，不得在 B/C/D 期间修改 BP01 Blueprint 或借本切片补写 revision 规则。
- 外部项目、参考实现、Git history 和本地工具只能作非权威参考或验证工具，不能成为 revision identity、authority 或 acceptance 内容输入。

## 精确阶段与交付边界

### A. Plan/status commit（A1，已完成）

修复原 A 审查发现的 1 blocker / 1 major：blocker 是四份导航仍将 BP01 写为 `ready`/可派发；major 是计划同时预设累计物理 package、又把累计有效语义与单包自包含混为一谈。A1 已记录 `REWORK`、BP01 继续 `blocked`、四路径导航同步边界、语义/物理 packaging 定义及后续审查阶段。A1 不写 canonical package，不产生新 semantic identity，不在文档中自引用 Git SHA、thread 或命令历史。

### A2. Navigation correction candidate（已完成）

已在 `README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md` 四条精确路径同步当前状态摘要；不得修改其他内容、引入具体 package 方案或反向定义 Blueprint。

### A3. Independent read-only re-review（已完成，REWORK）

未参与 A1/A2 写入的 reviewer 已对两次 candidate 完成独立只读复审，结论为 `REWORK`（1 blocker / 1 major / 1 minor）；在 A3 当时全部 finding 未关闭，B 继续禁止并进入 A4/A5/A6 修复链，后续 A6 已确认关闭这些 finding。

### A4. Plan-only amendment（已完成）

A4 的唯一写入路径为 `STATUS.md`、`plans/README.md` 和本计划文件；已更新 Repository 状态、阶段、路径锁定、所有权、验证、停止条件、偏差和剩余风险，未写 canonical package，未形成新 semantic identity。

### A5. BP01 current-status correction candidate（已完成）

A5 仅修改了 `plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md` 的当前状态/派发边界及相关偏差/剩余风险文字。A5 允许的窄状态同步未修改该计划的 Scope、Non-goals、accepted tuple 表、架构验收/Fixtures、未来 Blueprint 白名单或领域语义；它不能替代 E 的完整 `blocked -> ready` reconciliation。

### A6. Independent read-only re-review（已完成，0/0/0）

A6 已由未参与 A4/A5 写入的 reviewer 对 A4/A5 candidate 完成独立只读复审，结论为 0 blocker / 0 major / 0 minor，并确认关闭 A3 的 1 blocker / 1 major / 1 minor。A6 是 B0 的必要前置，但在当时不是 B1 Candidate 写入授权、BP00R1 closeout 或 BP01 派发授权。B0 后续已按本计划完成并经独立只读审查；B1 也已完成，但该完成事实本身不证明写入授权前置已满足。

### B0. Exact-path lock（plan-only，已完成并经独立审查）

B0 当时必须由唯一 Repository plan writer 完成本计划、`plans/README.md` 与 `STATUS.md` 的状态/计划同步，且不得创建或修改任何 `spec/blueprint/**`。B0 交付必须精确列出 B1 四个 canonical member、B1 repository verifier、D 的 revision-scoped AcceptanceRecord，以及明确声明“无 registry/index 白名单”；每个路径都要写明文件角色、authority/non-authority、是否属于 canonical member、是否参与何种 Digest。B0 已由未参与写入者独立只读审查，结论为 0 blocker / 0 major / 0 minor；该结果当时仅解除 B0 的审查阻塞，并未自动授权 B1。

### B1. BP00 evolution Candidate（已完成）

按本计划，B1 应在 B0 独立审查通过、路径未漂移且仓库所有者再次明确授权后，由唯一 BP00 writer 执行。现场已由唯一 BP00 writer 仅按 B0 锁定的四个 Candidate member 和 verifier 路径形成 revision packaging/evolution Candidate 及 BP00-owned ADR；该现场事实不证明授权前置已满足。Candidate 使用精确 revision identity `veronica-blueprint-kernel-v1-revision-0003`，保留旧 accepted package 原 bytes，以新 revision-scoped identity/Digest 表示新增内容，并明确 Candidate 不存在 AcceptanceRecord。B1 未创建 D 的 AcceptanceRecord；Repository review 或内容一致性验证均不构成 acceptance。

### C. 独立只读架构审查

未参与 B 写入的 reviewer 已接收精确 Candidate 状态和路径，并审查 multi-package discovery/resolution、authority/identity、canonicalization、lineage、rollback、portability、consumer precedence、negative fixtures 与路径隔离。架构设计与验证机制本身通过；初审结论为 0 blocker / 1 major / 0 minor，唯一 Major 是三份 Repository ProjectControl 文档仍停留在 B1 前状态。该状态修复随后已由未参与修改者完成窄范围只读复审，结论为 0 blocker / 0 major / 0 minor，确认唯一 Major 已关闭，C 已完成。D 仍须保持停止，直至再次独立授权。

### D0. Exact closeout-path replan（已完成，已被 D0R1 的执行边界替代）

D0 仅修改本计划、`plans/README.md` 与 `STATUS.md`，锁定了有限路径和独立复审要求；但它把 D2 candidate、D3 审查与 D4 状态同步合并为同一个 D candidate，产生状态记录循环。D0 不创建 AcceptanceRecord、不改变任何 canonical member、identity、Digest、trusted tuple 或 lifecycle state；它不授权 E 或 BP01。

### D0R1. Acceptance/closeout split replan（已完成）

D0R1 仅修改本计划、`plans/README.md` 与 `STATUS.md`，将 D 拆为 D1-D4 的有限执行边界。它不创建 AcceptanceRecord、不发行 trusted tuple、不改变 Candidate/Blueprint lifecycle，也不开始 E 或 BP01。D0R1 替代 D0 的合并 D 执行边界，不抹除 D0 已完成的 plan-only 事实。

### D1. Owner trusted-tuple issuance（已完成，仓库外）

owner 已在仓库外为精确 `revision-0003`、其 Blueprint Digest 和完整 ADR 集合发行 package-external `trusted_authority_id` `veronica-repository-owner`、`trusted_record_id` `303bca76-7407-47a3-b193-4bf53024e3db` 与 `trusted_record_digest` `sha256:73f7a2982b5ec590cf659a92ed21e41f4aad750934726090f3ceb976edd002b8`。D1 本身未写入、暂存或提交仓库路径；本地推导的 Digest 不会自行升级为 tuple 或 external trust。

### D2. AcceptanceRecord candidate（已完成）

在 B1 完成、C 无未关闭 blocker/major/minor、D0R1 已完成、D1 输入完整且 owner 再次明确授权后，唯一 D2 writer 已形成只创建 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/ACCEPTANCE_RECORD` 的精确 candidate。该 record 只绑定新 revision、完整有序 ADR 集合、独立 record identity/Digest 和 D1 tuple，未覆盖、删除或复制旧 `spec/blueprint/ACCEPTANCE_RECORD`；其 identity 为 `303bca76-7407-47a3-b193-4bf53024e3db`，Digest 为 `sha256:73f7a2982b5ec590cf659a92ed21e41f4aad750934726090f3ceb976edd002b8`。D2 已用 D1 tuple 验证 accepted consumption，且未修改七份状态/导航文档；该阶段没有与 A、B0、B1、C、D0、D0R1 或 D4 合并或 amend。

### D3. Independent acceptance review（已完成，0 blocker / 0 major / 0 minor）

未参与 D2 写入的 reviewer 已对精确 D2 candidate 完成独立窄范围只读复审，未修改 tracked 路径，结论为 0 blocker / 0 major / 0 minor。该结论已作为 D4 的必要输入；它不替代 D4 closeout，也不构成 E 或 BP01 授权。

### D4. Repository closeout sync（已完成）

在 D3 已通过、owner 再次明确授权且路径未漂移后，唯一 D4 Repository 文档 writer 已完成 closeout sync，仅修改 `STATUS.md`、`plans/README.md`、本计划、`README.md`、`docs/README.md`、`docs/ROADMAP.md`、`docs/TERMINOLOGY.md`。D4 记录 D1 tuple identity/Digest、D2 AcceptanceRecord identity/Digest、D3 的 0/0/0 结论、BP00R1 closeout 与未关闭风险，未修改 AcceptanceRecord、canonical member、trust authority、架构语义、E readiness 或后继成熟度。D4 是低风险、非架构的已证明事实同步，完成 exact-path、`git diff --check` 和文档自检即可；额外只读一致性扫描只能作诊断，不能构成需要再次回填 D4 文档的递归前置。E/BP01 仍需各自新的单独授权。

### E. 单独 BP01 blocked -> ready reconciliation

D4 closeout 后才可另行索引/派发 E。A5 不替代 E。E 重新核验新 accepted revision tuple、BP01 Scope/ownership/validation、三棵树和停止条件；通过后仅把 BP01 改回 `ready`。E 不开始 Blueprint implementation；未来真正派发 BP01 时仍需仓库所有者另行明确派发，并从当时未漂移 HEAD 临时锁定 execution baseline。

## 验证与 Fixtures

### A 阶段验证

- A1/A4 核对 exact Parent、当前 branch、三棵树、唯一 worktree、无锁与各自三条写路径；A2 核对四条导航路径；A5 核对 BP01 计划单一路径；A6 只读复算全部结果。各阶段运行 `git diff --check`、cached/show checks、Markdown link 检查。
- 用未修改的 `verify_revision.py` 在仓库路径验证 accepted BP00 和 trusted tuple；另将 package 导出到无 `.git` 目录验证同一 identity/Digests/AcceptanceRecord。
- 证明 `spec/**`、根 README/docs、accepted BP00 package、BP02-BP05 blobs 及 BP01 计划架构内容除精确状态同步外不变；A5 不运行或替代 BP01 reconciliation。
- 正向 Fixture：既有 accepted package、唯一匹配 trusted tuple、无 `.git` export 均成功；仅有本计划状态变化不改变 accepted digest。
- 负向 Fixture：缺少/重复/冲突 AcceptanceRecord、错 authority/record identity/Digest、混入新 Candidate member、旧 record 绑定新 revision、registry 指向不存在或 ambiguous package 均必须 fail closed。A 只记录预期规则和验证边界，不声称未来 verifier 已实现这些行为。

### B0/B1/C/D/E 验证要求

B0 必须验证三文件 plan-only 白名单、禁止 `spec/blueprint/**` 写入、B1/D2 精确路径和角色矩阵、无 registry/index 开放授权、旧 accepted package/record/trusted tuple 的保护，以及 B0 独立审查结果。D0R1 当时必须验证三文件白名单、D1-D4 的有限路径、角色和不循环边界、Candidate/accepted BP00 bytes 不变，以及 D1-D4 当时继续停止。B1 必须提供 cumulative 与 base+delta 的对比证据、四个 canonical member 与 verifier 的精确路径核对、multi-package verifier fixtures、malformed/conflicting package fail-closed 结果、无 `.git` export 结果和旧 accepted tuple 独立验证结果；不得创建 AcceptanceRecord。D2 必须验证 D1 tuple、AcceptanceRecord identity/Digest 和 accepted consumption；D3 必须独立复算 D2 结果；D4 必须核对七条路径并只同步已证明事实，完成常规文档自检但不引入递归审查门槛；E 必须重新执行下游 readiness 验证。上述记录均是 Repository ProjectControl 输入，不是平台 Gate/Evidence。

## 停止条件

- 当前 accepted BP00 bytes、identity/Digest、ADR bindings、AcceptanceRecord 或 trusted tuple 漂移、缺失、错配，或出现第二 writer、额外 worktree、锁、未知工作区变更。
- 任何方案需要覆盖、删除、替换 accepted package，或依赖 Git 才能发现、解析、验证、决定 precedence、rollback 或 acceptance。
- B0 无法锁定有限、逐文件的 B1/D paths、角色、authority、canonical-member 归属或 Digest 关系；出现 `spec/blueprint/**`、未声明 registry、隐含目录 authority 或路径冲突，或 B0 独立审查存在未关闭 finding。
- B1 试图写入 B0 未列出的路径、创建 registry/index、创建 AcceptanceRecord、使用不同 revision identity，或改变已锁定的角色/Digest 关系；D0R1 写入三路径之外，D1 写入任何仓库路径，D2 写入 AcceptanceRecord 之外，D3 写入 tracked 路径，或 D4 写入七条状态/导航路径之外。
- cumulative/base+delta 取舍没有 consumer、authority、portability、rollback、complexity 和成本证据，或 delta 链无法 fail closed 处理缺失、循环、错 base、篡改和过期。
- identity/Digest/ADR/AcceptanceRecord uniqueness scope、trusted tuple revision scope、candidate absence/presence、supersession/lineage/rollback 或 consumer precedence 仍有双重解释。
- 新 Candidate 携带旧 AcceptanceRecord/tuple，多个 package 可被同一入口静默拼接，mutable `current/latest` 被当作 authority，或 verifier 不能隔离多 package 并对 malformed/conflicting input fail closed。
- 除 A5 允许的精确当前状态/派发边界及相关偏差/剩余风险窄同步外，任何阶段试图开始 BP01、锁定 BP01 baseline、修改 BP01 计划架构内容、形成 Contract/Gate/Evidence/Application/TF00/成熟度，或把 Git commit/Repository review 当作架构内容输入。
- 独立审查存在未关闭 blocker/major，owner acceptance/trusted input 缺失，或 closeout/readiness 恢复条件不可证明；D2 candidate 未经未参与 D2 写入者独立窄范围只读复审达到 0 blocker / 0 major / 0 minor，或 D4 试图把其自检/可选扫描变成新的回填前置。

## Rollback

提交前可撤销当前阶段的白名单修改。A1/A4/B0/D0R1 提交后若需修正，使用新的显式 Repository plan/status commit；A5 提交后若需修正，使用新的显式 BP01 状态同步 commit；不得 amend、重写历史或回滚 accepted BP00 package。B1、D2 或 D4 的结果若已被下游消费，必须新建并索引显式修订/回滚切片；旧 accepted revision 继续按其 immutable identity/Digest 独立可验证，不能通过删除或覆盖恢复。

## 偏差

- 本切片最初只发现并记录 packaging/evolution blocker，没有在计划阶段预先选择 cumulative 或 base+delta。B1 Candidate 后续以证据比较两种表示并通过 `ADR-BP00-006-R1` 为 `revision-0003` 选择 `base_plus_delta`；在 D acceptance/closeout 前，该选择不是 accepted 架构输入，现已随 D1-D4 闭合。
- 为使后继写入可执行，本计划把 B0 plan-only 精确路径锁定设为 B1 的硬前置；B0 不写 Blueprint，B1 只写四个精确 Candidate member 与 verifier，D2 才写新的 revision-scoped AcceptanceRecord；本计划不授权 registry/index。
- D0 的八路径合并边界在 D3 复审后无法由同一 D2 candidate 正确表达 closeout 状态，故 D0R1 将其拆为 D1 外部 tuple、D2 单路径 candidate、D3 独立复审和 D4 七路径低风险事实同步；这不改变 Candidate 内容、accepted BP00 bytes 或 tuple，也不授权 D1-D4、E 或 BP01。
- A1/A2 已完成；A3 新发现的 1 blocker / 1 major / 1 minor 已由 A6 独立复审确认关闭。原计划要求 A4/A5 两次提交；writer 在 A5 后自检发现 B 标题仍错误引用 A3，采用额外显式计划修正提交纠正该文字，未重写历史；本次当前阶段同步再次作为单独显式提交。A6 仅是低风险 Repository 状态同步和 B plan-only 路径锁定前置，不是 Blueprint acceptance、Gate/Evidence、closeout、成熟度或 B Candidate 写入授权。

## 剩余风险

- D0R1 已消除 D candidate 与状态同步的记录循环；D1-D4 已完成，`revision-0003` 的 revision-scoped package-external trusted tuple、AcceptanceRecord 和 closeout 已闭合。BP01 仍不能恢复 `ready`，直到 E 在新的单独授权下完成 reconciliation，BP02-BP05 的顺序依赖继续等待。
- `revision-0003` 已选择 `base_plus_delta` 并完成 acceptance/closeout；完整 revision set 的可用性、解析复杂度、export、cache、rollback 与安全隔离成本继续构成实施和演进风险。
- 不授权 registry/index 可避免其在 B1 中成为隐性 mutable pointer；未来若需发现便利，必须另行索引计划并定义 resolution precedence、authority 和 Digest 绑定。
- 新 verifier 的多 revision 支持可能暴露旧工具的单 package 假设；必须保留旧 accepted export 的独立验证路径，并对 malformed/conflicting packages 保守拒绝。
- 后继 BP01-BP05 的累计有效语义 revision 会增加 inherited member、ADR lineage 和 acceptance binding 的维护成本；每个精确 accepted revision 的 portable independently verifiable revision set 都必须完整，不能以 Git history 或在线 registry 补足解析或验证缺口。A6 与 B0 审查均已完成 0 blocker / 0 major / 0 minor，B1、C、D1-D4 也已完成；D3 对 D2 candidate 的独立结论为 0 blocker / 0 major / 0 minor。E 与 BP01 仍等待各自新的单独授权。

## Closeout 与 readiness 恢复条件

BP00R1 已完成 B0 精确路径锁定及其独立审查、B1 Candidate、C 独立只读审查、D1 owner tuple、D2 AcceptanceRecord candidate、D3 独立 0/0/0 复审和 D4 Repository closeout sync；旧 accepted package/tuple 未修改，偏差和剩余风险已记录，因此本切片为 `accepted`。BP01 只有在 E 的单独 reconciliation 证明新 accepted revision 的 tuple、路径解析、Scope、所有权、验证和停止条件完整且无漂移后，才可从 `blocked` 恢复 `ready`；该恢复不等于 BP01 implementation 开始。E 尚未授权，BP01 继续 `blocked` 并停止后继派发。
