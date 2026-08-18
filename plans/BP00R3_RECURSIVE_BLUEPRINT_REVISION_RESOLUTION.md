# BP00R3 Recursive Blueprint Revision Resolution

## 状态与阶段

`in_progress`。P0 ProjectControl plan-only 的 original independent review 为 0 blocker / 2 major / 0 minor，finding correction 的独立 review 已达到 0 blocker / 0 major / 0 minor，P0 review gate 已满足；B0 plan-only authorization-envelope 的独立 review 也已达到 0 blocker / 0 major / 0 minor。当前已形成 B0 architecture-decision preparation candidate，等待对该 exact candidate 的独立只读复审。它不构成 B1 授权、BlueprintRevision issuance、ADR issuance、canonicalization artifact、verifier、fixture、AcceptanceRecord 或 trusted tuple。BP01 因此保持 `blocked`，BP02-BP05 保持 `planned`。

## 问题与目标

accepted `veronica-blueprint-kernel-v1-revision-0004` 固定并验证了 `veronica-blueprint-kernel-v1-revision-0002` + r4 的 `base_plus_delta` resolution。它没有定义 future successor 以 accepted `base_plus_delta` revision 作为 direct verified base 时，如何无 Git、无 discovery 地递归解析 dependency closure、完整有序 effective member set、完整有序 effective ADR set、Digest inputs 与 export portability。

本切片的目标是定义该缺口所需的 BP00 authority；不是预先创建 BP01 或任何其他下游 architecture content。

## Scope

- 当前 B0 仅修改 `STATUS.md`、`plans/README.md` 与本计划，记录已锁定的 architecture decisions、BP01 stop condition、恢复前提和 future B1 边界；P0 的历史四路径 boundary 不再是当前 writer scope。
- BP00R3 后续 B0 必须锁定 exact successor BlueprintRevision identity、bootstrap direct base identity/Digest、metadata schema/version、canonicalization/resolution protocol identity、package directory、canonical-member set、verifier path、BP00 ADR identity，以及每个 canonical/noncanonical role。
- B0 必须定义 recursive dependency-closure inputs、cycle detection、duplicate/conflicting identity handling、complete inherited-member rule、inherited ADR set 与 replacement 后 effective ADR set 的区别、VCS-neutral export/portability rule、AcceptanceRecord/package-external trusted-tuple interaction、explicit selection/rollback 和正负 fixtures。
- B0 必须锁定 successor delta ADR 对 inherited ADR 的 explicit supersession/replacement representation、合法 replacement target、superseded ADR 的 effective-set 移除规则、replacement 的唯一 deterministic ordering、unaffected inherited ADR order preservation 和 replacement chain semantics（例如 R1 -> R2 -> R3）。replacement 不得由 ADR 名称、numeric revision suffix、directory order、Git ancestry、`latest`/`current` 或 implicit family inference 推导；P0 不选择 representation、schema 或 ordering algorithm。
- B0 的 AcceptanceRecord 与 downstream authoritative input 必须绑定 replacement 后完整有序 effective ADR set，不得继续绑定被 supersede 的 historical ADR。B0 之后的 Candidate 必须由未参与 writer 的 reviewer 审查 exact candidate；任何 D1-D4 acceptance/closeout 或 BP01 reconciliation 均需后续独立授权。

## B0 architecture-decision candidate

### Candidate boundary and target identities

- B0 当前唯一 writer boundary 仍是 `STATUS.md`、`plans/README.md` 与本计划；B0 不创建或修改任何 `spec/blueprint/**`、revision package、ADR canonical bytes、canonicalization artifact、verifier、fixture、AcceptanceRecord、trusted tuple、BP01 canonical content 或 BP02-BP05 文件。
- Future B1 target identity 唯一锁定为 `veronica-blueprint-kernel-v1-revision-0005`。它是 B1 candidate/未来 authority-issued identity 的目标，不是本 B0 的 issuance；B1 Candidate、review、AcceptanceRecord、trusted tuple 与 accepted lifecycle 仍分别处理。
- Future B1 的唯一 delta ADR target identity 锁定为 `ADR-BP00-006-R3`，其职责是完整承载 r4 已稳定的 lifecycle-neutral packaging semantics 与本 B0 锁定的 recursive successor-resolution semantics。它不是本 B0 的 issued ADR。
- Future B1 的唯一 recursive protocol target identity 锁定为 `veronica-blueprint-revision-c14n-v2`。它不得扩展或改变既有 `veronica-blueprint-revision-c14n-v1`；B1 必须实现本节的全部 semantics 才能形成 Candidate。
- Git Commit、HEAD、parent 与 ancestry 只可用于 transient Repository provenance、candidate freeze、review-target selection 与 history/rollback；它们不得成为 ProjectControl、Blueprint、canonical identity、Digest input、lifecycle authority 或 architecture applicability input，也不得写入长期 tracked 文档。

### Bootstrap base and recursive resolution

- Future B1 Candidate 的 direct verified base 唯一锁定为 accepted `veronica-blueprint-kernel-v1-revision-0002`，Blueprint Digest 为 `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`。revision-0004 不能作为 BP00R3 Candidate 的 direct base；revision-0003 不进入 bootstrap base、dependency closure、effective member/ADR、AcceptanceRecord 或 trusted-tuple input。
- `base_plus_delta` 是 physical representation。每个 successor package 必须显式声明 `direct_base_revision_id`、`direct_base_blueprint_digest`、`dependency_closure`、`inherited_members`、`delta_members`、`member_replacements`、`delta_adr_bindings`、`adr_replacements` 与 `declared_digest`。`dependency_closure` 是从最老 verified base 到 direct base 的唯一有序 `(revision_id, blueprint_digest)` 序列，不含 selected successor 本身；每个 closure package 由调用者显式提供，package path 只是 transport locator。
- Resolver 从 selected revision 的 exact metadata 读取 direct base，沿每个 verified base 的 direct-base declaration 递归向下，并要求实际 closure 与声明逐项一致。终止条件是唯一 accepted bootstrap base；重复 identity、同 identity 不同 Digest、不同 representation、missing/extra/partial base、cycle、unknown protocol 或 conflicting declaration 均 fail closed。
- 以后一个已通过 recursive `base_plus_delta` resolution 的 accepted revision 作为下一 successor direct base 时，下一 package 必须把该 revision 的 exact identity/Digest 作为 direct-base binding，并在 `dependency_closure` 中显式携带其完整已验证 ancestry；不得通过 Git、directory scan、registry、`current`、`latest`、sibling inference 或 fallback 选择。
- Explicit revision selection 是唯一选择机制；rollback 只能选择另一个已明确指定且独立验证的 revision，不能 auto-upgrade、auto-fallback、merge package 或移动 mutable pointer。

### Metadata, canonicalization and effective members

- B1 必须使用 metadata schema `veronica-blueprint-revision-metadata-v2`。字段顺序固定为：`metadata_version`、`revision_id`、`canonicalization`、`physical_representation`、`direct_base_revision_id`、`direct_base_blueprint_digest`、`digest_algorithm`、`declared_digest`、`dependency_closure`、`inherited_members`、`delta_members`、`member_replacements`、`delta_adr_bindings`、`adr_replacements`；unknown/missing/duplicate/reordered fields fail closed。
- Direct package members、inherited members、delta members 与 final effective canonical-member set 必须分开验证。`inherited_members` 必须逐项等于 direct base 的 final effective sequence；`delta_members` 必须是显式有序的新路径；没有 `member_replacements` 时 final sequence 为 inherited sequence 后接 delta sequence。
- Member replacement 只能由显式 `(target_path, replacement_path)` 表示：target 必须是 inherited member，replacement 必须是 delta member；一对一、无重复、无冲突、无 cycle，replacement 占据 target 原位置，未受影响的 inherited order 保持不变。missing target、duplicate/conflicting replacement、path omission/substitution/reorder、path escape、symlink、nonregular entry 或 partial export fail closed。
- Future B1 的 effective member order 唯一锁定为 inherited base effective order，经显式 member replacement 后保持位置，再追加未替换 delta members 的声明顺序；不得用 filesystem enumeration 或 implicit merge。

### ADR supersession and effective set

- Bootstrap effective ADR set 是 r2 的完整有序五项 `ADR-BP00-001-R2` 至 `ADR-BP00-005-R2`。B1 `DECISIONS.md` 的 delta declarations 必须同时携带现有 `ADR-BP00-006-R2` 的 exact binding（Digest `sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae`）和 future `ADR-BP00-006-R3` binding，并显式声明 `ADR-BP00-006-R3 replaces ADR-BP00-006-R2`；这承载 r4 稳定 semantics，但不继承 r4 package。
- Effective ADR resolution 先验证 inherited set 与 delta declarations，再按 explicit replacement map 移除 superseded identities。Replacement target 必须在 inherited effective set 或同一 delta 的合法 historical declaration 中精确存在且 Digest 匹配；replacement identity 只能出现一次。替换项占据 target 的确定位置；无 target 的新 ADR 追加到 delta declaration 的位置；unaffected inherited ADR order 不变。
- Missing target、duplicate replacement、multiple/conflicting replacements、replacement cycle、old+replacement simultaneously effective、mixed obsolete/current set、implicit substitution/family inference、inherited omission、ADR reorder 或 superseded ADR 出现在 AcceptanceRecord 均 fail closed。R1 不得进入任何 effective set；final effective ADR set 唯一为 `ADR-BP00-001-R2` 至 `ADR-BP00-005-R2`，随后 `ADR-BP00-006-R3`。
- AcceptanceRecord 与 downstream authoritative input 只能绑定该 replacement 后 final complete ordered effective ADR set；historical `ADR-BP00-006-R2` 只作为 explicit replacement target，不是最终 binding。

### Digest, acceptance and trust

- `veronica-blueprint-revision-c14n-v2` 的 Digest stream 固定为：ASCII domain separator `veronica-blueprint-revision-c14n-v2`、NUL、closure count、NUL；每个 closure binding 依次写入 revision identity、NUL、Blueprint Digest、NUL；随后写入 final effective-member count、每个 member 的 declared repository-relative path、NUL、source revision identity、NUL、canonical byte length、NUL、canonical bytes；最后写入 final effective ADR count，以及每个 ADR identity、NUL、ADR Digest、NUL。所有整数使用无前导零的十进制 ASCII；整体 SHA-256 lowercase hex，前缀 `sha256:`。
- Every canonical member is strict UTF-8 without BOM, LF-only, exactly one trailing LF. Selected README 的唯一 `declared_digest:` value is replaced by `SELF_REFERENCE_EXCLUDED` only for its canonical representation; inherited README uses its own verified protocol representation. Self-reference, member count, path/source binding, recursive closure, ADR order and bytes are all bound; Git, review verdict, ProjectControl state, AcceptanceRecord and trusted tuple are not Digest inputs.
- A B1 Candidate has no AcceptanceRecord. Later acceptance requires the exact revision/Digest, final effective ADR set, one revision-scoped AcceptanceRecord and package-external trusted tuple. Direct base and every ancestor consumed as accepted input must be independently verified with explicit record/trust inputs; no prior record, tuple, Git or Repository state is inherited implicitly. Wrong/cross-revision record, tuple, Digest, missing/partial effective ADR binding, superseded binding or acceptance input fails closed.

### Portability, verifier and fixtures

- A portable selected export must contain the selected package, every explicit `dependency_closure` package, and the exact accepted records/trusted inputs required by the selected verification mode; no `.git`, network, registry or discovery service is required. Closure completeness is proven by matching the metadata sequence to the explicitly supplied package map. Package paths may relocate and are transport locators only; extra supplied closure packages or missing declared packages fail closed, while unrelated files outside the selected package set are nonmembers.
- Future B1 verifier path is exactly `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/verify_revision.py`. It is noncanonical and non-authoritative. Its explicit inputs must identify selected revision, each closure package identity-to-path mapping, base acceptance/trust inputs, and optional selected AcceptanceRecord/trusted tuple; it verifies recursive closure, canonical members, final ADRs and acceptance bindings, reports integrity/accepted-consumption results, and never selects revisions, issues trust, establishes acceptance, or defines lifecycle.
- Future B1 fixture contract must include positive bootstrap r2->r5 resolution, a future accepted recursive revision as the next direct base, no-`.git` deterministic export, explicit ADR replacement with old ADR removed, unchanged member/ADR order, and explicit rollback. Negative fixtures must reject missing/extra bases, cycles, duplicate/conflicting identities or Digests, unknown protocol, missing/duplicate/reordered/substituted members or ADRs, missing/duplicate/conflicting/cyclic replacements, old+replacement effective, implicit family replacement, unrelated reorder, obsolete/current mixing, superseded AcceptanceRecord binding, path escape, symlink/nonregular entries, registry/current/latest/directory/Git selection, partial export, wrong record/tuple, cross-revision input and implicit fallback/auto-upgrade. B0 creates no fixture files.

### Exact future B1 writable path set

After a separate B0 candidate review reaches 0 blocker / 0 major / 0 minor and the owner separately authorizes B1, B1 may write exactly these five paths and no others:

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/00_ARCHITECTURE_BASELINE.md` — canonical delta member.
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md` — canonical delta member.
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/DECISIONS.md` — canonical delta member containing the explicit R2 historical binding and R3 successor Decision Revision.
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/README.md` — canonical delta member carrying v2 metadata, closure, member and ADR declarations.
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/verify_revision.py` — noncanonical, non-authoritative verifier.

The B1 allowlist excludes every accepted r2/r3/r4 path, `ACCEPTANCE_RECORD`, ProjectControl documents, registries/indexes, fixtures outside the verifier's transient test inputs, and all Contract/Application/Module/implementation paths. ProjectControl synchronization and later D2 AcceptanceRecord creation are separate, separately authorized phases; B1 cannot add, remove, reorder or reinterpret this allowlist.

### B0 review and B1 gate

- B0 architecture-decision preparation must freeze as a new immutable candidate. An independent reviewer who did not participate in B0 writer work must review that exact candidate, not mutable worktree or general state, and must report 0 blocker / 0 major / 0 minor. Any nonzero verdict fail closes and blocks B1.
- This B0 candidate, its review, Repository commit, Digest match or ProjectControl state does not authorize B1. Only a later explicit owner authorization referencing the five-path allowlist may start B1.

## ADR replacement fixture boundary

- B0 positive fixture 必须证明：base effective set 中一个 ADR 被 explicit successor Decision Revision replacement 后，final effective set 唯一、有序，旧 ADR 不再是 binding。
- B0 negative fixtures 必须 fail closed：missing replacement target、duplicate replacement、one target 的 multiple/conflicting replacements、replacement cycle、old 与 replacement simultaneously effective、inherited ADR omission、unaffected inherited ADR reorder、implicit substitution/family inference、mixed obsolete/current Decision Revisions，以及 superseded ADR 出现在 AcceptanceRecord binding。

## Non-goals

- 不创建 `revision-0005` 或任何 BlueprintRevision canonical bytes；`veronica-blueprint-kernel-v1-revision-0005`、`ADR-BP00-006-R3` 与 `veronica-blueprint-revision-c14n-v2` 只是本 B0 锁定的 future B1 target identities，不是 issuance。B0 不 issue identity、ADR、canonicalization artifact、AcceptanceRecord 或 trusted tuple。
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
- 不得扩展 `veronica-blueprint-revision-c14n-v1` 的现有含义。若 recursive resolution 改变 verified-base、effective-member resolution 或 Digest inputs，future B1 Candidate 必须使用新的 versioned protocol/canonicalization identity；`veronica-blueprint-revision-c14n-v2` 已在本 B0 作为 future B1 target identity 与 protocol semantics 锁定，但仍不是 issuance 或 canonical artifact。

## 所有权与阶段边界

- 当前 B0 的唯一 writer boundary 是 `STATUS.md`、`plans/README.md` 与本计划三条 ProjectControl 路径。B0 writer 不参与该 exact candidate 的独立 review；B0 不创建 fixture/verifier/canonical files，future B1 才能在另行授权后使用本计划锁定的五条逐路径 allowlist。
- BP00R3 拥有 revision packaging、identity/Digest resolution 和 acceptance protocol boundary；BP01 不得自行解释或扩展这些语义。
- BP01 的旧 root-path writer allowlist 与 accepted packaging 不兼容，保持为 Major。恢复顺序严格为：BP00R3 accepted -> BP01 reconciliation candidate -> 未参与 reconciliation writer 对该次产生并冻结的 exact reconciliation candidate 进行 independent read-only readiness review -> 0 blocker / 0 major / 0 minor -> owner-authorized ProjectControl blocked -> ready -> separate owner dispatch -> ready -> in_progress -> writer-time clean/no-lock/no-drift baseline -> BP01 canonical writer。review 的唯一对象是该次 reconciliation 的 exact candidate；不得用一般 reconciliation state、current mutable worktree 或其他 successor state 替代，具体 immutable review target identity 只在执行时任务上下文和 Repository review provenance 中提供。reconciliation 不恢复 `ready`、不得自审；历史 E1/E2 review 不替代该 post-BP00R3 review，review verdict 不执行状态转换，blocked -> ready 不构成 dispatch，旧 baseline 不得恢复。只有上述链闭合后，独立 BP01 reconciliation 才能锁定新的 revision-scoped exact writer boundary。
- accepted revisions、BP02-BP05、README/docs、Contract、Application、Module 和所有 implementation 路径均只读。

## 验证与证据

- B0 当前核验 branch/HEAD、working/staged/untracked、单一 worktree、无 Git lock、精确三路径 boundary、`git diff --check`、cached check、Markdown relative links 与 accepted r4 strict consumption；确认 `spec/blueprint/**`、accepted r2/r3/r4、BP01 canonical content、BP02-BP05 和其他保护面未变。任何 recursive proof 只能使用 Repository 外或 inline transient tooling，不留下 fixture/verifier/artifact。
- Future B1 必须从无 `.git` export 重现 bootstrap package、r4 fixed resolution 与 recursive closure，证明 identity/Digest/member/ADR order 均只来自显式 inputs；该要求属于 future B1 validation/fixture contract，不是本 B0 的文件创建权限。
- B0 fixtures 至少覆盖 missing/extra base、cycle、duplicate/conflicting revision identity、Digest mismatch、unknown protocol/representation、member或ADR遗漏/重复/重排/substitution、explicit ADR replacement 的 positive path 与 missing target/duplicate or conflicting replacement/replacement cycle/old-and-replacement simultaneous effect/unrelated inherited reorder/implicit substitution/mixed obsolete-current binding 的 negative paths、path escape、symlink/nonregular entry、registry/current/latest/directory-scan/Git selection、partial export、wrong AcceptanceRecord/trusted tuple 与 explicit rollback selection。

## 停止条件

- 必须把 revision-0004 直接作为 Candidate base、扩展 c14n-v1、引用 revision-0003、修改 accepted package，或在未锁定 authority 时假定 recursive closure。
- resolution、Digest、effective members、effective ADRs、AcceptanceRecord/trusted tuple 或 export rule 需要从 Git、mutable discovery、Repository status、review 或隐式 fallback 推断。
- 输入/Scope/ownership/validation 漂移、第二 writer、额外 worktree、Git lock、未关闭审查 finding 或 BP01/BP02-BP05 需要被提前启动。

## Rollback

提交前可撤销当前 B0 的精确三路径 ProjectControl 修改。提交后使用新的显式 Commit；不得 amend、重写历史、删除或回写 accepted revisions。若后续 Candidate 已被消费，使用独立索引的修订或 rollback slice；future B1 candidate 的 abandonment/correction 也只能通过新的显式修订处理。

## 偏差与剩余风险

- r4 的 `base_plus_delta` 决定只覆盖 r2+r4 fixed resolution；它提示 future inheritance 有额外 metadata/export obligations，但不定义 recursive successor protocol。P0 不将该提示误读为现成授权。
- BP01 E1/E2、dispatch 和 baseline 建立仍是历史 ProjectControl facts；新 blocker 只撤销其继续 writer 的权限，不撤销已完成的 readiness/review history，且不存在 canonical rollback。
- Recursive closure 会增加 availability、cache、export、verification、rollback、acceptance 与 reviewer complexity。必须由 BP00 canonical authority 和 fail-closed fixtures 闭合，不能由 BP01 implementation convenience 决定。
