# BP00R3 Recursive Blueprint Revision Resolution

## 状态与阶段

`in_progress`。P0 ProjectControl plan-only 的 original independent review 为 0 blocker / 2 major / 0 minor，finding correction 的独立 review 已达到 0 blocker / 0 major / 0 minor，P0 review gate 已满足；B0 plan-only authorization-envelope 的独立 review 也已达到 0 blocker / 0 major / 0 minor。原 B0 architecture-decision candidate 的 independent review 为 0 blocker / 3 major / 1 minor：metadata-v2 wire grammar、recursive member provenance/package-root mapping 与 out-of-base historical ADR target authority 未闭合，且有阶段语言残留。当前形成 finding-correction candidate，等待对该 exact final tree 的 finding-focused independent read-only rereview。它不构成 B1 授权、BlueprintRevision issuance、ADR issuance、canonicalization artifact、verifier、fixture、AcceptanceRecord 或 trusted tuple。BP01 因此保持 `blocked`，BP02-BP05 保持 `planned`。

## 问题与目标

accepted `veronica-blueprint-kernel-v1-revision-0004` 固定并验证了 `veronica-blueprint-kernel-v1-revision-0002` + r4 的 `base_plus_delta` resolution。它没有定义 future successor 以 accepted `base_plus_delta` revision 作为 direct verified base 时，如何无 Git、无 discovery 地递归解析 dependency closure、完整有序 effective member set、完整有序 effective ADR set、Digest inputs 与 export portability。

本切片的目标是定义该缺口所需的 BP00 authority；不是预先创建 BP01 或任何其他下游 architecture content。

## Scope

- 当前 B0 仅修改 `STATUS.md`、`plans/README.md` 与本计划，记录已锁定的 architecture decisions、BP01 stop condition、恢复前提和 future B1 边界；P0 的历史四路径 boundary 不再是当前 writer scope。
- B0 已锁定 exact successor BlueprintRevision identity、bootstrap direct base identity/Digest、metadata schema/version、canonicalization/resolution protocol identity、package directory、canonical-member set、verifier path、BP00 ADR identity，以及每个 canonical/noncanonical role。
- B0 已锁定 recursive dependency-closure inputs、cycle detection、duplicate/conflicting identity handling、complete inherited-member rule、inherited ADR set 与 replacement 后 effective ADR set 的区别、VCS-neutral export/portability rule、AcceptanceRecord/package-external trusted-tuple interaction、explicit selection/rollback 和 future B1 positive/negative fixture contract。
- B0 has locked successor delta ADR 对 inherited ADR 的 explicit supersession/replacement representation、合法 replacement target、superseded ADR 的 effective-set 移除规则、replacement 的唯一 deterministic ordering、unaffected inherited ADR order preservation 和 replacement chain semantics（例如 R1 -> R2 -> R3）。replacement 不得由 ADR 名称、numeric revision suffix、directory order、Git ancestry、`latest`/`current` 或 implicit family inference 推导。
- B0 已锁定 AcceptanceRecord 与 downstream authoritative input 必须绑定 replacement 后完整有序 effective ADR set，不得继续绑定被 supersede 的 historical ADR。B0 之后的 Candidate 必须由未参与 writer 的 reviewer 审查 exact candidate；任何 D1-D4 acceptance/closeout 或 BP01 reconciliation 均需后续独立授权。

## B0 architecture-decision candidate

### Candidate boundary and target identities

- B0 当前唯一 writer boundary 仍是 `STATUS.md`、`plans/README.md` 与本计划；B0 不创建或修改任何 `spec/blueprint/**`、revision package、ADR canonical bytes、canonicalization artifact、verifier、fixture、AcceptanceRecord、trusted tuple、BP01 canonical content 或 BP02-BP05 文件。
- Future B1 target identity 唯一锁定为 `veronica-blueprint-kernel-v1-revision-0005`。它是 B1 candidate/未来 authority-issued identity 的目标，不是本 B0 的 issuance；B1 Candidate、review、AcceptanceRecord、trusted tuple 与 accepted lifecycle 仍分别处理。
- Future B1 的唯一 delta ADR target identity 锁定为 `ADR-BP00-006-R3`，其职责是完整承载 r4 已稳定的 lifecycle-neutral packaging semantics 与本 B0 锁定的 recursive successor-resolution semantics。它不是本 B0 的 issued ADR。
- Future B1 的唯一 recursive protocol target identity 锁定为 `veronica-blueprint-revision-c14n-v2`。它不得扩展或改变既有 `veronica-blueprint-revision-c14n-v1`；B1 必须实现本节的全部 semantics 才能形成 Candidate。
- Git Commit、HEAD、parent 与 ancestry 只可用于 transient Repository provenance、candidate freeze、review-target selection 与 history/rollback；它们不得成为 ProjectControl、Blueprint、canonical identity、Digest input、lifecycle authority 或 architecture applicability input，也不得写入长期 tracked 文档。

### Bootstrap base and recursive resolution

- Future B1 Candidate 的 direct verified base 唯一锁定为 accepted `veronica-blueprint-kernel-v1-revision-0002`，Blueprint Digest 为 `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`。revision-0004 不能作为 BP00R3 Candidate 的 direct base；revision-0003 不进入 bootstrap base、dependency closure、effective member/ADR、AcceptanceRecord 或 trusted-tuple input。
- `base_plus_delta` 是 physical representation。每个 successor package 必须显式声明 `canonical_package_prefix`、`direct_base_revision_id`、`direct_base_blueprint_digest`、`dependency_closure`、`historical_authority_closure`、`inherited_members`、`delta_members`、`member_replacements`、`delta_adr_bindings`、`adr_replacements` 与 `declared_digest`。`dependency_closure` 是从最老 verified base 到 direct base 的唯一有序 `(revision_id, blueprint_digest)` 序列，不含 selected successor 本身；它与 historical-authority closure 严格分离，每个 closure package 由调用者显式提供，package path 只是 transport locator。
- Resolver 从 selected revision 的 exact metadata 读取 direct base，沿每个 verified base 的 direct-base declaration 递归向下，并要求实际 closure 与声明逐项一致。终止条件是唯一 accepted bootstrap base；重复 identity、同 identity 不同 Digest、不同 representation、missing/extra/partial base、cycle、unknown protocol 或 conflicting declaration 均 fail closed。
- 以后一个已通过 recursive `base_plus_delta` resolution 的 accepted revision 作为下一 successor direct base 时，下一 package 必须把该 revision 的 exact identity/Digest 作为 direct-base binding，并在 `dependency_closure` 中显式携带其完整已验证 ancestry；不得通过 Git、directory scan、registry、`current`、`latest`、sibling inference 或 fallback 选择。
- Explicit revision selection 是唯一选择机制；rollback 只能选择另一个已明确指定且独立验证的 revision，不能 auto-upgrade、auto-fallback、merge package 或移动 mutable pointer。

### Metadata v2 wire grammar, canonicalization and effective members

- Future B1 必须使用唯一的 raw-byte `veronica-blueprint-revision-metadata-v2` grammar，而不是 generic YAML parser。metadata 是 README 中唯一一对 ASCII LF marker `<!-- BLUEPRINT-METADATA-START -->`、`<!-- BLUEPRINT-METADATA-END -->` 之间、opening line exact 为 three-backtick-plus-`yaml` 且 closing line exact 为 three backticks 的唯一 fenced block；两个 marker、fence、每个 key 和每个 declared item occurrence 必须各位于唯一的 mandated position。metadata 与每个 canonical member 都是 UTF-8 without BOM、LF-only、exactly one trailing LF；marker/fence 外的 README bytes 继续按 canonical README self-reference rule 处理，但不得参与 metadata decoding。
- 顶层行必须零缩进、无前导/尾随空格、无 comment、无 quote/escape，且严格按以下顺序出现：`metadata_version`、`revision_id`、`canonical_package_prefix`、`canonicalization`、`physical_representation`、`direct_base_revision_id`、`direct_base_blueprint_digest`、`digest_algorithm`、`declared_digest`、`dependency_closure`、`historical_authority_closure`、`inherited_members`、`delta_members`、`member_replacements`、`delta_adr_bindings`、`adr_replacements`。未知、遗漏、重复、重排、空白变体、tab、CR、BOM、alias/anchor、flow collection、quoted scalar 或任何其他 YAML construct 一律 fail closed。
- 所有 scalar 都是未引号 ASCII token：revision/ADR/protocol/version identity 必须匹配 `[A-Za-z0-9][A-Za-z0-9._:-]{0,199}`；Digest 必须匹配 `sha256:` 加 64 个 lowercase hex；canonical path 必须是以 `/` 分隔的非空 ASCII components（`[A-Za-z0-9][A-Za-z0-9._-]*`），不得含 `.`, `..`, backslash、colon、absolute prefix 或重复 separator。`metadata_version`、`canonicalization`、`physical_representation`、`digest_algorithm` 分别精确为 `veronica-blueprint-revision-metadata-v2`、`veronica-blueprint-revision-c14n-v2`、`base_plus_delta`、`sha-256`；所有解析错误 fail closed，不做 normalization。
- 非空 collection 的 header 必须精确为 `field:`；每个 item 第一行恰为两个 spaces、`- ` 与其第一个 field，后续 field 恰为四个 spaces。空 collection 的唯一形式为 `field: []`，不得随后出现 item。每种 item 的 field 名和顺序唯一如下；任何缺项、额外项、重复 key/item、空 item、重排或不匹配标量均 fail closed：

```text
dependency_closure:
  - revision_id: <revision-id>
    blueprint_digest: <digest>

historical_authority_closure:
  - revision_id: <revision-id>
    blueprint_digest: <digest>
    adr_id: <adr-id>
    adr_digest: <digest>

inherited_members / delta_members:
  - canonical_path: <canonical-path>
    source_revision_id: <revision-id>

member_replacements:
  - target_path: <canonical-path>
    replacement_path: <canonical-path>

delta_adr_bindings:
  - adr_id: <adr-id>
    adr_digest: <digest>

adr_replacements (inherited target):
  - replacement_adr_id: <adr-id>
    target_kind: inherited
    target_adr_id: <adr-id>
    target_adr_digest: <digest>

adr_replacements (historical authority target):
  - replacement_adr_id: <adr-id>
    target_kind: historical_authority
    historical_revision_id: <revision-id>
    target_adr_id: <adr-id>
    target_adr_digest: <digest>
```

- For r5, item cardinalities are fixed: `dependency_closure` has exactly r2; `historical_authority_closure` has exactly r4/R2; `inherited_members` has the four r2 members in r2 effective order with source r2; `delta_members` has exactly the four r5 canonical paths in the locked B1 order with source r5; `member_replacements` is `[]`; `delta_adr_bindings` has exactly R3; `adr_replacements` has exactly the historical-authority R3 -> r4/R2 item. This fixes B1's r5 wire shape while the generic grammar remains available to a separately authorized future successor.
- `canonical_package_prefix` is a canonical path. Every v2 revision must declare exactly `spec/blueprint/revisions/<revision_id>`; for r5 this is exactly `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005`. The accepted r2 bootstrap package remains the sole v1 exception with fixed prefix `spec/blueprint`. Every delta member path must start with its current package prefix plus `/`; every inherited member path must start with the verified origin package's canonical prefix plus `/`.
- Direct package members、inherited members、delta members 与 final effective canonical-member set 必须分开验证。`inherited_members` 必须逐项等于 direct base 已解析 final effective sequence 的 `(canonical_path, source_revision_id)`；`delta_members` 的 source 必须精确等于 current revision。Member replacement 只能由显式 `(target_path, replacement_path)` 表示：target 必须是 inherited member，replacement 必须是 delta member；一对一、无重复、无冲突、无 cycle，replacement 占据 target 原位置，未受影响的 inherited order 保持不变。
- `source_revision_id` 是最终 effective bytes 的 origin revision，不是 immediate direct base。未被 replacement 的 inherited member 保持 base 已解析的 origin；new delta 和 replacement 后的 member 的 origin 是 current revision；后继继续继承时不改写 origin。因此 r2 -> r5 -> r6 中始终来自 r2 的 member 在 r6 仍绑定 r2。Future B1 的 effective order 唯一为 inherited base order，经 replacement 后保持位置，再追加未替换 delta members 的声明顺序；missing/duplicate/conflicting member、path omission/substitution/reorder、path escape、symlink、nonregular entry、partial export、filesystem enumeration 或 implicit merge 均 fail closed。

### ADR supersession and effective set

- Bootstrap effective ADR set 是 r2 的完整有序五项 `ADR-BP00-001-R2` 至 `ADR-BP00-005-R2`。r5 `DECISIONS.md` 的唯一 delta declaration/payload 是 `ADR-BP00-006-R3`；它的 declaration 必须使用唯一的 ASCII LF table/marker shape：`<!-- ADR-DECLARATIONS-START -->`、header `| Decision Revision identity | Canonicalization | Declared Digest |`、separator `|---|---|---|`、唯一 data row（literal pipe delimiters、single-space cell padding 与 inline-code delimiters 都固定；three cell contents 依次为 `<adr-id>`、`veronica-adr-c14n-v2`、`<digest>`）、end marker，以及唯一 `<!-- ADR-CANONICAL-START:<adr-id> -->` / `<!-- ADR-CANONICAL-END:<adr-id> -->` 包围的 strict UTF-8/LF payload。row identity/Digest 必须逐项等于 `delta_adr_bindings`；R2 不得作为 r5 delta ADR declaration 或 payload copy。
- r5 的 `historical_authority_closure` 唯一 item 是 r4 / `sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b` / `ADR-BP00-006-R2` / `sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae`。`adr_replacements` 唯一 historical-authority item 必须声明 `ADR-BP00-006-R3` replaces that exact r4/R2 identity/Digest. This closure proves only legal accepted historical target status; r4 is not r5's direct base, dependency ancestor, inherited member source, effective ADR input, successor AcceptanceRecord input, or successor trusted tuple input.
- Effective ADR resolution first verifies inherited set, final delta declarations, and every historical-authority closure. An inherited target must exist in the inherited effective set with the exact Digest. A historical target must exactly match a verified closure item; the verifier must independently verify r4 with its existing strict accepted-consumption protocol, its AcceptanceRecord, its package-external trusted tuple, and the final accepted r4 ADR binding before it is legal. A candidate's metadata, payload, or matching Digest alone never establishes historical acceptance.
- After target legality, the explicit replacement map removes superseded inherited identities; an inherited replacement occupies its target's position. A historical-authority target is never already effective, so its replacement remains a final delta item in declared delta order. Each replacement identity appears once and maps to one target; unaffected inherited order remains unchanged. For r5, final effective ADR set is uniquely r2 `ADR-BP00-001-R2` through `ADR-BP00-005-R2`, followed by `ADR-BP00-006-R3`; R1 and R2-006 are not final bindings.
- Missing target, malformed/missing historical authority, wrong historical revision/Blueprint/ADR identity or Digest, unaccepted historical revision, wrong record/tuple, target absent from the verified historical effective set, self-asserted target, duplicate/multiple/conflicting replacement, replacement cycle, old+replacement simultaneously effective, mixed obsolete/current set, implicit substitution/family inference, inherited omission, ADR reorder, historical authority reused as dependency inheritance/acceptance, or superseded ADR in AcceptanceRecord all fail closed. AcceptanceRecord and downstream authoritative input bind only the final complete ordered effective ADR set.

### Digest, acceptance and trust

- `veronica-blueprint-revision-c14n-v2` Digest stream is fixed byte-for-byte as: ASCII domain separator `veronica-blueprint-revision-c14n-v2`, one NUL, dependency-closure count, one NUL; then, for each declared dependency in metadata order, its `revision_id` bytes, one NUL, then `blueprint_digest` bytes, one NUL; historical-authority count, one NUL; then, for each historical-authority item in metadata order, its `revision_id`, `blueprint_digest`, `adr_id`, and `adr_digest` bytes, each followed by exactly one NUL; final effective-member count, one NUL; then, for each final member in order, its `canonical_path`, `source_revision_id`, canonical byte length, and canonical bytes, with exactly one NUL after each field except the member bytes; final effective-ADR count, one NUL; then, for each final ADR in order, its `adr_id` bytes, one NUL, then `adr_digest` bytes, one NUL. Integers are ASCII decimal without leading zeroes; output is SHA-256 lowercase hex prefixed `sha256:`.
- Every canonical member is strict UTF-8 without BOM, LF-only, exactly one trailing LF. Selected README 的唯一 `declared_digest:` value is replaced by `SELF_REFERENCE_EXCLUDED` only for its canonical representation; inherited README uses its own verified protocol representation. Self-reference, raw metadata grammar, canonical package prefix, origin provenance, dependency closure, historical content identity/Digests, member/ADR order and bytes are bound. Git, review verdict, ProjectControl state, AcceptanceRecord and trusted tuple are not Digest inputs.
- A B1 Candidate has no AcceptanceRecord. Later acceptance requires the exact revision/Digest, final effective ADR set, one revision-scoped AcceptanceRecord and package-external trusted tuple. Direct base and every dependency ancestor consumed as accepted input must be independently verified with explicit record/trust inputs; historical authority record/tuple verifies only historical target legality and is never inherited as successor acceptance. No prior record, tuple, Git or Repository state is inferred. Wrong/cross-revision record, tuple, Digest, missing/partial effective ADR binding, superseded binding or acceptance input fails closed.

### Portability, verifier and fixtures

- A v2 resolver receives one explicit selected package-map tuple `(revision_id, expected_blueprint_digest, supplied_package_root)` and one accepted dependency tuple per dependency item `(revision_id, expected_blueprint_digest, supplied_package_root, package_local_acceptance_record_path, trusted_authority_id, trusted_record_id, trusted_record_digest)`. `supplied_package_root` is an absolute lexical-normal-form filesystem path: no `.`/`..`, repeated separator, trailing separator, or symlink component; it must name a non-symlink directory transport locator, not an identity. `package_local_acceptance_record_path` is exactly `ACCEPTANCE_RECORD` and must name one non-symlink regular record directly beneath that root. Identity/Digest pairs and roots must each be unique within this dependency map. The map has no undeclared/missing/extra entries and its dependency entries exactly match metadata order. Two logical roles may physically reuse exported bytes only through separate explicit tuples; a root cannot map two incompatible identity/Digest pairs.
- Mapping from canonical path to filesystem object is unique: select the verified source revision's canonical package prefix; require the declared canonical member path to begin with that prefix plus `/`; strip that exact prefix and `/`; append the remaining package-local path to that revision's explicitly supplied root; then require exactly one regular, non-symlink object at that path. No path normalization, `.`/`..`, absolute path, backslash, separator rewrite, prefix escape, suffix match, revision-name guessing, Repository-layout guess, duplicate physical mapping, directory scan, sibling discovery, registry, `current`/`latest`, Git or fallback is permitted. Missing members and source/prefix/root identity mismatch fail closed. Undeclared extra transport files are nonmembers and ignored, never discovered or mapped.
- A portable selected export contains two explicitly labeled logical closures. The selected dependency package closure for r5 contains selected r5 plus its metadata `dependency_closure` item r2, and is used only for recursive inheritance. The historical-authority closure contains an r4 export sufficient for r4's existing accepted verifier, its r2 dependency input, r4 AcceptanceRecord and its package-external trusted tuple; it is used only to prove R2 historical target legality. For r5, the one explicit accepted r2 dependency tuple is also passed by name as r4 verifier's base trust input; this is an explicit dual role, not inheritance or discovery. Physical bytes may be shared, but metadata/package-map roles remain distinct. An incomplete/extra historical closure, missing/wrong r4 base trust input, implicit role inference, or historical package used for inheritance/successor acceptance fails closed.
- Future B1 verifier path is exactly `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/verify_revision.py`. It is noncanonical and non-authoritative. Its input boundary is exactly: one selected v2 package-map tuple; one ordered repeated accepted dependency tuple per metadata item; one ordered repeated historical-authority tuple `(revision_id, expected_blueprint_digest, supplied_export_root, exact_acceptance_record_path, trusted_authority_id, trusted_record_id, trusted_record_digest)` per metadata item; and optional selected-r5 AcceptanceRecord/trusted tuple only in accepted-consumption mode. Every `supplied_export_root` uses the same absolute lexical-normal-form, non-symlink transport-locator constraints as `supplied_package_root`; every `exact_acceptance_record_path` is a relative canonical path with no normalization or traversal and resolves to one non-symlink regular file under that root. A historical tuple's record path is relative to its supplied export root and, for r4, exactly `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/ACCEPTANCE_RECORD`; it must be accepted by r4's existing strict verifier. The v2 verifier verifies raw metadata grammar, each dependency strict accepted consumption, recursive closure, origin/member mapping, final ADRs, historical strict accepted legitimacy and selected acceptance bindings. It never selects revisions, discovers locations, issues trust, establishes acceptance, or defines lifecycle.
- Future B1 positive fixture contract must include bootstrap r2->r5 resolution, a future accepted recursive revision as next direct base while preserving origin provenance, no-`.git` deterministic export with relocated package roots, explicit r4/R2 historical authority and replacement with R2 removed from final bindings, unchanged member/ADR order, and explicit rollback. Future B1 negative fixture contract must reject malformed metadata grammar; missing/extra bases; cycles; duplicate/conflicting identities or Digests; wrong origin; bad prefix/root mapping; path escape; duplicate physical map; unknown protocol; missing/duplicate/reordered/substituted members or ADRs; missing/duplicate/conflicting/cyclic replacements; old+replacement effective; implicit family replacement; unrelated reorder; obsolete/current mixing; superseded AcceptanceRecord binding; every failed historical authority case; registry/current/latest/directory/Git selection; partial export; wrong record/tuple; cross-revision input; implicit fallback/auto-upgrade. B0 creates no fixture files.

### Exact future B1 writable path set

After a separate B0 candidate review reaches 0 blocker / 0 major / 0 minor and the owner separately authorizes B1, B1 may write exactly these five paths and no others:

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/00_ARCHITECTURE_BASELINE.md` — canonical delta member.
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md` — canonical delta member.
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/DECISIONS.md` — canonical delta member containing only the R3 successor Decision Revision; the R2 historical target is bound only by the separately verified historical-authority closure.
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/README.md` — canonical delta member carrying v2 metadata, closure, member and ADR declarations.
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/verify_revision.py` — noncanonical, non-authoritative verifier.

The B1 allowlist excludes every accepted r2/r3/r4 path, `ACCEPTANCE_RECORD`, ProjectControl documents, registries/indexes, fixtures outside the verifier's transient test inputs, and all Contract/Application/Module/implementation paths. ProjectControl synchronization and later D2 AcceptanceRecord creation are separate, separately authorized phases; B1 cannot add, remove, reorder or reinterpret this allowlist.

### B0 review and B1 gate

- B0 architecture-decision preparation must freeze as a new immutable candidate. An independent reviewer who did not participate in B0 writer work must review that exact candidate, not mutable worktree or general state, and must report 0 blocker / 0 major / 0 minor. Any nonzero verdict fail closes and blocks B1.
- This B0 candidate, its review, Repository commit, Digest match or ProjectControl state does not authorize B1. Only a later explicit owner authorization referencing the five-path allowlist may start B1.

## ADR replacement fixture boundary

- B0 has locked the future B1 positive fixture contract: an inherited ADR or independently verified historical accepted ADR is explicitly replaced by a successor Decision Revision; final effective set is unique and ordered, and the old ADR is not a binding.
- B0 has locked the future B1 negative fixture contract: missing replacement target; missing/wrong/unaccepted historical authority; duplicate replacement; one target's multiple/conflicting replacements; replacement cycle; old and replacement simultaneously effective; inherited ADR omission; unaffected inherited ADR reorder; implicit substitution/family inference; mixed obsolete/current Decision Revisions; and a superseded ADR in an AcceptanceRecord all fail closed.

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
- BP00R3 has selected accepted revision-0002 as the bootstrap-safe verified base. Future `ADR-BP00-006-R3` must fully carry r4's stable lifecycle-neutral packaging semantics together with generic recursive successor-resolution semantics; r2's exact binding is locked in this B0 plan.
- 不得扩展 `veronica-blueprint-revision-c14n-v1` 的现有含义。若 recursive resolution 改变 verified-base、effective-member resolution 或 Digest inputs，future B1 Candidate 必须使用新的 versioned protocol/canonicalization identity；`veronica-blueprint-revision-c14n-v2` 已在本 B0 作为 future B1 target identity 与 protocol semantics 锁定，但仍不是 issuance 或 canonical artifact。

## 所有权与阶段边界

- 当前 B0 的唯一 writer boundary 是 `STATUS.md`、`plans/README.md` 与本计划三条 ProjectControl 路径。B0 writer 不参与该 exact candidate 的独立 review；B0 不创建 fixture/verifier/canonical files，future B1 才能在另行授权后使用本计划锁定的五条逐路径 allowlist。
- BP00R3 拥有 revision packaging、identity/Digest resolution 和 acceptance protocol boundary；BP01 不得自行解释或扩展这些语义。
- BP01 的旧 root-path writer allowlist 与 accepted packaging 不兼容，保持为 Major。恢复顺序严格为：BP00R3 accepted -> BP01 reconciliation candidate -> 未参与 reconciliation writer 对该次产生并冻结的 exact reconciliation candidate 进行 independent read-only readiness review -> 0 blocker / 0 major / 0 minor -> owner-authorized ProjectControl blocked -> ready -> separate owner dispatch -> ready -> in_progress -> writer-time clean/no-lock/no-drift baseline -> BP01 canonical writer。review 的唯一对象是该次 reconciliation 的 exact candidate；不得用一般 reconciliation state、current mutable worktree 或其他 successor state 替代，具体 immutable review target identity 只在执行时任务上下文和 Repository review provenance 中提供。reconciliation 不恢复 `ready`、不得自审；历史 E1/E2 review 不替代该 post-BP00R3 review，review verdict 不执行状态转换，blocked -> ready 不构成 dispatch，旧 baseline 不得恢复。只有上述链闭合后，独立 BP01 reconciliation 才能锁定新的 revision-scoped exact writer boundary。
- accepted revisions、BP02-BP05、README/docs、Contract、Application、Module 和所有 implementation 路径均只读。

## 验证与证据

- B0 当前核验 branch/HEAD、working/staged/untracked、单一 worktree、无 Git lock、精确三路径 boundary、`git diff --check`、cached check、Markdown relative links 与 accepted r4 strict consumption；确认 `spec/blueprint/**`、accepted r2/r3/r4、BP01 canonical content、BP02-BP05 和其他保护面未变。任何 recursive proof 只能使用 Repository 外或 inline transient tooling，不留下 fixture/verifier/artifact。
- Future B1 must use no-`.git` export fixtures to reproduce bootstrap package, r4 historical strict accepted consumption, and recursive closure; identity/Digest/member/ADR order must come only from explicit inputs. This is a future B1 validation/fixture contract, not B0 file-creation authority.
- B0 has locked the future B1 fixture surface: missing/extra base; cycle; duplicate/conflicting revision identity; Digest mismatch; malformed metadata; unknown protocol/representation; member or ADR omission/duplication/reorder/substitution; origin/prefix/root mapping failure; explicit ADR replacement positive path; missing target; missing/wrong/unaccepted historical authority; duplicate/conflicting/cyclic replacement; old-and-replacement simultaneous effect; unrelated inherited reorder; implicit substitution; mixed obsolete/current binding; path escape; symlink/nonregular entry; registry/current/latest/directory-scan/Git selection; partial export; wrong AcceptanceRecord/trusted tuple; and explicit rollback selection.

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
