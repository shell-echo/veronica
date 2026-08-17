# BP00R3 Recursive Blueprint Revision Resolution

## 状态与阶段

`in_progress`。P0 ProjectControl plan-only 的 original independent review 为 0 blocker / 2 major / 0 minor，finding correction 的独立 review 已达到 0 blocker / 0 major / 0 minor，P0 review gate 已满足。当前只形成 B0 plan-only authorization-envelope candidate：它为后续 B0 architecture-decision preparation 固定范围与停止边界，等待独立只读复审；不构成 B0 dispatch、B1 授权、Blueprint Candidate、BlueprintRevision identity、ADR identity、canonicalization issuance、verifier、AcceptanceRecord 或 trusted tuple。BP01 因此保持 `blocked`，BP02-BP05 保持 `planned`。

## 问题与目标

accepted `veronica-blueprint-kernel-v1-revision-0004` 固定并验证了 `veronica-blueprint-kernel-v1-revision-0002` + r4 的 `base_plus_delta` resolution。它没有定义 future successor 以 accepted `base_plus_delta` revision 作为 direct verified base 时，如何无 Git、无 discovery 地递归解析 dependency closure、完整有序 effective member set、完整有序 effective ADR set、Digest inputs 与 export portability。

本切片的目标是定义该缺口所需的 BP00 authority；不是预先创建 BP01 或任何其他下游 architecture content。

## Scope

- P0 仅修改 `STATUS.md`、`plans/README.md`、`plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md` 和本计划，记录 authority gap、BP01 stop condition、恢复前提和后续 B0 决策面。
- BP00R3 后续 B0 必须锁定 exact successor BlueprintRevision identity、bootstrap direct base identity/Digest、metadata schema/version、canonicalization/resolution protocol identity、package directory、canonical-member set、verifier path、BP00 ADR identity，以及每个 canonical/noncanonical role。
- B0 必须定义 recursive dependency-closure inputs、cycle detection、duplicate/conflicting identity handling、complete inherited-member rule、inherited ADR set 与 replacement 后 effective ADR set 的区别、VCS-neutral export/portability rule、AcceptanceRecord/package-external trusted-tuple interaction、explicit selection/rollback 和正负 fixtures。
- B0 必须锁定 successor delta ADR 对 inherited ADR 的 explicit supersession/replacement representation、合法 replacement target、superseded ADR 的 effective-set 移除规则、replacement 的唯一 deterministic ordering、unaffected inherited ADR order preservation 和 replacement chain semantics（例如 R1 -> R2 -> R3）。replacement 不得由 ADR 名称、numeric revision suffix、directory order、Git ancestry、`latest`/`current` 或 implicit family inference 推导；P0 不选择 representation、schema 或 ordering algorithm。
- B0 的 AcceptanceRecord 与 downstream authoritative input 必须绑定 replacement 后完整有序 effective ADR set，不得继续绑定被 supersede 的 historical ADR。B0 之后的 Candidate 必须由未参与 writer 的 reviewer 审查 exact candidate；任何 D1-D4 acceptance/closeout 或 BP01 reconciliation 均需后续独立授权。

## B0 plan-only authorization envelope

### 当前 envelope candidate

- 当前 candidate 只允许修改 `STATUS.md`、`plans/README.md` 与本计划。除这三条 ProjectControl 路径外，任何 tracked 或 untracked 路径变化都是停止条件。
- 该 candidate 不派发 B0 architecture-decision preparation；它只锁定该未来阶段的职责、输入、验证、停止条件与 B1 前置。它不得创建或修改 `spec/blueprint/**`、revision package、ADR、canonicalization protocol、verifier、fixture、AcceptanceRecord、trusted tuple、BP01 canonical content 或 BP02-BP05。
- Git Commit、HEAD、parent 与 ancestry 只可用于 transient Repository provenance、candidate freeze、review-target selection 与 history/rollback；它们不得成为 ProjectControl、Blueprint、canonical identity、Digest input、lifecycle authority 或 architecture applicability input，也不得写入长期 tracked 文档。
- candidate 必须冻结为新的 immutable Repository candidate，并由未参与当前 writer 的 reviewer 只读审查该 exact candidate。review target 不能是 mutable worktree、一般 B0 state 或任意后继状态；verdict 非 0 blocker / 0 major / 0 minor 时 fail closed。即使达到 0/0/0，也只满足 envelope review gate，不派发 B0 architecture-decision preparation 或 B1。

### 后续 B0 architecture-decision preparation

- 只有 envelope review gate 达到 0/0/0 且仓库所有者再次明确授权后，才可开始 B0 architecture-decision preparation。其唯一允许写入的路径仍严格为 `STATUS.md`、`plans/README.md` 与本计划；B0 不得创建 canonical Blueprint bytes。
- B0 必须在这三条 ProjectControl 路径中锁定后续 B1 的唯一、有限、逐路径 writable path set。该 set 必须只列出未来新 revision-scoped package 中的精确路径及每条 canonical/noncanonical role；不得使用 glob、directory-wide authority、registry/index、`current`、`latest`、目录扫描或 implicit discovery，不得包含 accepted revision-0002/revision-0003/revision-0004 的任何路径。B1 writer 无权新增、删除、替换或自行解释该 set。
- B0 必须锁定：successor BlueprintRevision candidate identity 的发行规则与候选边界；bootstrap-safe verified base；recursive successor-resolution protocol/canonicalization version；future package canonical layout；recursive dependency closure；effective canonical-member resolution；inherited ADR set 与 effective ADR set；canonical Digest computation；AcceptanceRecord 与 package-external trusted tuple interaction；explicit revision selection；VCS-neutral portability/export；verifier boundary；positive/negative fixture boundary；以及 rollback semantics。
- 对 ADR replacement，B0 必须锁定 explicit representation、target legality、superseded removal、唯一 deterministic effective ordering、unaffected inherited order preservation、replacement chains、duplicate/conflicting replacement rejection、replacement-cycle rejection 与 fail-closed semantics。replacement 不得由 ADR family/name、`R1`/`R2`/`R3` suffix、`latest`/`current`、directory order、Git ancestry 或任何隐式 family inference 推导。AcceptanceRecord 与 downstream authoritative input 只能绑定 replacement 后最终完整有序 effective ADR set。
- `veronica-blueprint-kernel-v1-revision-0005`、`ADR-BP00-006-R3` 与 `veronica-blueprint-revision-c14n-v2` 在 B0 前仅可作为 non-authoritative proposal/example identity；B0 可以定义发行规则与候选边界，但不得把这些示例或任何替代 identity 自行提升为 issued/accepted artifact。

### B0 candidate review 与 B1 前置

- B0 architecture-decision preparation 完成后，必须先冻结新的 immutable B0 candidate。未参与 B0 writer 的 independent reviewer 只能审查该 exact candidate，且必须达到 0 blocker / 0 major / 0 minor；不得以 current worktree、一般 B0 state 或别的 successor state 代替 review target。
- 只有 B0 candidate review 达到 0/0/0 后，仓库所有者才可另行明确授权 B1。该 B1 authorization 必须引用 B0 已锁定的 exact writable path set；B0 envelope、B0 review、Repository commit、Digest match 或状态文档都不自动授权 B1。

## ADR replacement fixture boundary

- B0 positive fixture 必须证明：base effective set 中一个 ADR 被 explicit successor Decision Revision replacement 后，final effective set 唯一、有序，旧 ADR 不再是 binding。
- B0 negative fixtures 必须 fail closed：missing replacement target、duplicate replacement、one target 的 multiple/conflicting replacements、replacement cycle、old 与 replacement simultaneously effective、inherited ADR omission、unaffected inherited ADR reorder、implicit substitution/family inference、mixed obsolete/current Decision Revisions，以及 superseded ADR 出现在 AcceptanceRecord binding。

## Non-goals

- 不创建 `revision-0005` 或任何 BlueprintRevision，亦不 issue identity、ADR-BP00-006-R3、canonicalization identity、AcceptanceRecord 或 trusted tuple。
- 不修改 `spec/blueprint/**`、accepted revision-0002/revision-0003/revision-0004、任何 verifier、Contract、Application、Module、TF00、Gate/Evidence 或 implementation。
- 不预先修复 BP01 canonical writer paths，不恢复 BP01 `ready`/`in_progress`，不重新建立 execution baseline，不启动 BP02-BP05。
- 不把 Git、directory scan、registry、`current`、`latest`、Repository status、review 或 Digest match 作为 selection、resolution、acceptance 或 lifecycle authority。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、[BP01 plan](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) 和 [Blueprint 子目录规则](../spec/blueprint/AGENTS.md)。
- accepted revision-0002：`veronica-blueprint-kernel-v1-revision-0002`，Digest `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`。
- accepted revision-0004：`veronica-blueprint-kernel-v1-revision-0004`，Digest `sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b`，其 lifecycle-neutral README 与 `ADR-BP00-006-R2`。
- revision-0003 是 immutable historical revision，不是 BP00R3 bootstrap/direct base、dependency-closure member source、effective ADR input、AcceptanceRecord input 或 trusted-tuple input。

## Bootstrap与版本约束

- 当前不得将 revision-0004 作为 BP00R3 Candidate 的 direct base；base-plus-delta revision 能否作为 successor base 正是本 slice 要定义的 authority gap。
- BP00R3 Candidate 应评估 accepted revision-0002 作为 bootstrap-safe verified base，并通过新的 BP00-owned Decision Revision 完整承载 r4 已稳定的 lifecycle-neutral packaging semantics 与 generic recursive successor-resolution semantics；是否采用及其 exact binding 必须在 B0 锁定。
- 不得扩展 `veronica-blueprint-revision-c14n-v1` 的现有含义。若 recursive resolution 改变 verified-base、effective-member resolution 或 Digest inputs，Candidate 必须使用新的 versioned protocol/canonicalization identity；`veronica-blueprint-revision-c14n-v2` 只是 P0 候选方向，不是 issuance 或已锁定 schema。

## 所有权与阶段边界

- P0 的唯一 writer boundary 是本计划的四条 ProjectControl 路径。当前 writer 不参与未来 BP00R3 Candidate 的独立 review。
- BP00R3 拥有 revision packaging、identity/Digest resolution 和 acceptance protocol boundary；BP01 不得自行解释或扩展这些语义。
- BP01 的旧 root-path writer allowlist 与 accepted packaging 不兼容，保持为 Major。恢复顺序严格为：BP00R3 accepted -> BP01 reconciliation candidate -> 未参与 reconciliation writer 对该次产生并冻结的 exact reconciliation candidate 进行 independent read-only readiness review -> 0 blocker / 0 major / 0 minor -> owner-authorized ProjectControl blocked -> ready -> separate owner dispatch -> ready -> in_progress -> writer-time clean/no-lock/no-drift baseline -> BP01 canonical writer。review 的唯一对象是该次 reconciliation 的 exact candidate；不得用一般 reconciliation state、current mutable worktree 或其他 successor state 替代，具体 immutable review target identity 只在执行时任务上下文和 Repository review provenance 中提供。reconciliation 不恢复 `ready`、不得自审；历史 E1/E2 review 不替代该 post-BP00R3 review，review verdict 不执行状态转换，blocked -> ready 不构成 dispatch，旧 baseline 不得恢复。只有上述链闭合后，独立 BP01 reconciliation 才能锁定新的 revision-scoped exact writer boundary。
- accepted revisions、BP02-BP05、README/docs、Contract、Application、Module 和所有 implementation 路径均只读。

## 验证与证据

- P0 核验 branch/HEAD、working/staged/untracked、单一 worktree、无 Git lock、精确四路径边界、`git diff --check`、cached check、Markdown relative links 与 accepted r4 strict consumption；确认 `spec/blueprint/**`、BP02-BP05 和其他保护面未变。
- B0 必须从无 `.git` export 重现 bootstrap package、r4 fixed resolution 与 proposed recursive closure，证明 identity/Digest/member/ADR order 均只来自显式 inputs。
- B0 fixtures 至少覆盖 missing/extra base、cycle、duplicate/conflicting revision identity、Digest mismatch、unknown protocol/representation、member或ADR遗漏/重复/重排/substitution、explicit ADR replacement 的 positive path 与 missing target/duplicate or conflicting replacement/replacement cycle/old-and-replacement simultaneous effect/unrelated inherited reorder/implicit substitution/mixed obsolete-current binding 的 negative paths、path escape、symlink/nonregular entry、registry/current/latest/directory-scan/Git selection、partial export、wrong AcceptanceRecord/trusted tuple 与 explicit rollback selection。

## 停止条件

- 必须把 revision-0004 直接作为 Candidate base、扩展 c14n-v1、引用 revision-0003、修改 accepted package，或在未锁定 authority 时假定 recursive closure。
- resolution、Digest、effective members、effective ADRs、AcceptanceRecord/trusted tuple 或 export rule 需要从 Git、mutable discovery、Repository status、review 或隐式 fallback 推断。
- 输入/Scope/ownership/validation 漂移、第二 writer、额外 worktree、Git lock、未关闭审查 finding 或 BP01/BP02-BP05 需要被提前启动。

## Rollback

提交前可撤销 P0 的精确四路径修改。提交后使用新的显式 Commit；不得 amend、重写历史、删除或回写 accepted revisions。若后续 Candidate 已被消费，使用独立索引的修订或 rollback slice。

## 偏差与剩余风险

- r4 的 `base_plus_delta` 决定只覆盖 r2+r4 fixed resolution；它提示 future inheritance 有额外 metadata/export obligations，但不定义 recursive successor protocol。P0 不将该提示误读为现成授权。
- BP01 E1/E2、dispatch 和 baseline 建立仍是历史 ProjectControl facts；新 blocker 只撤销其继续 writer 的权限，不撤销已完成的 readiness/review history，且不存在 canonical rollback。
- Recursive closure 会增加 availability、cache、export、verification、rollback、acceptance 与 reviewer complexity。必须由 BP00 canonical authority 和 fail-closed fixtures 闭合，不能由 BP01 implementation convenience 决定。
