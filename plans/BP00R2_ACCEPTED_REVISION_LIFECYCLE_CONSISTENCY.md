# BP00R2 Accepted Revision Lifecycle Consistency

## 状态与阶段

`accepted`。P0 已建立 Repository ProjectControl 计划，B0 已完成 plan-only exact-path lock，并由未参与 writer 的独立只读审查达到 0 blocker / 0 major / 0 minor；该结论是 B1 的前置，不是 Blueprint acceptance、Gate/Evidence 或后继成熟度。B1 已在锁定边界内形成 `revision-0004` Candidate、`ADR-BP00-006-R2` 与非权威 verifier；C 的唯一 Major 已由三文件状态同步消除，并由未参与该同步的窄范围独立只读复审达到 0 blocker / 0 major / 0 minor。D1 owner-issued trusted tuple、D2 单路径 AcceptanceRecord、D3 对 immutable candidate 的独立 0 blocker / 0 major / 0 minor 审查和 D4 七路径 Repository closeout 均已完成。revision-0004 的 accepted Blueprint Digest 为 `sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b`，AcceptanceRecord/trusted record identity 为 `9c196bdc-b60a-4f29-8a6e-525b55c76348`，canonical record Digest 为 `sha256:6acf40218c7ff10ac06a2551306c4a8ad2e9f474d2c286afa17d83f66c23b4f7`。该 closeout 只记录已证明的 Repository lifecycle/navigation facts，不创建或修改 Blueprint Candidate、ADR、AcceptanceRecord、trusted tuple、Contract、Application、Module、TF00、Gate/Evidence 或实现，也不锁定任何后继 execution baseline。

BP00R1 的严格 accepted consumption 已证明 `veronica-blueprint-kernel-v1-revision-0003`、完整有效 ADR set、其 AcceptanceRecord 与 owner-issued package-external trusted tuple 相互匹配；这不允许忽略其 canonical README 中仍然存在的 Candidate-only、not accepted 和无 AcceptanceRecord 的当前陈述。该 README 是 revision-0003 的 canonical member，现有 AcceptanceRecord 位于同一 revision directory，二者对当前消费者给出相互冲突的生命周期解释。BP00 的既有 lifecycle-neutral canonical-content 规则也明确禁止以 canonical content 与 AcceptanceRecord 竞争 lifecycle authority。

因此，BP00R2 的目标不是改写、重绑、撤销或否定已 accepted 的 revision-0003，而是先定义一个后续 immutable Blueprint revision 如何以 lifecycle-neutral canonical content、独立 AcceptanceRecord 和新的 package-external trusted tuple 形成无歧义的可消费输入。BP01 保持 `blocked`；E、BP01 implementation 和所有下游切片均未开始。

## 问题与目标

1. 确认 exact current conflict：revision-0003 的 canonical README 现以现在时否认 acceptance/AcceptanceRecord，而其 exact locked AcceptanceRecord 与 strict verifier 已证明 accepted consumption。
2. 保留 revision-0003 的 canonical bytes、identity、Digest、ADR bindings、AcceptanceRecord 和 trusted tuple 不变；不得通过编辑既有 package、状态文档、Git metadata 或 Repository review 重新解释其内容。
3. 设计并验证一个新的 BP00-owned immutable revision 的 lifecycle-neutral package boundary。具体 revision identity、physical representation、canonical member list、ADR need、verifier strategy 和 acceptance flow 在后续精确路径锁定前均未决定。
4. 只有新的 exact revision 完成独立审查、owner-issued revision-scoped trusted tuple、AcceptanceRecord 和 closeout 后，E 才可重新验证 BP01 的适用上游输入。BP00R2 本身不使 BP01 `ready`。

## Scope

P0 初始 plan-only 阶段只允许修改以下三条 ProjectControl 路径：

- `STATUS.md`
- `plans/README.md`
- `plans/BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md`

BP00 plan writer 已完成 B0 exact-path lock，逐文件决定 future package/ADR/verifier/AcceptanceRecord 路径、canonical-member 与 non-member 角色、Digest 关系、reader precedence、验证和 rollback，并已通过独立只读审查。B1 已在其五路径边界内形成 Candidate；C 已完成。D4 closeout 的实际白名单为 `STATUS.md`、`plans/README.md`、本计划、`README.md`、`docs/README.md`、`docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md`，仅同步 D1/D2/D3、accepted revision-0004 及风险边界；不改变 B0 lock、B1 Candidate、AcceptanceRecord、canonical member 或任何下游 readiness。作为低风险、非架构 closeout 同步，只核对精确路径与文档一致性，不产生新的架构 authority。

## B0 Exact-Path Lock

未来 BP00R2 Candidate 的唯一 revision identity 为 `veronica-blueprint-kernel-v1-revision-0004`。它以 accepted `veronica-blueprint-kernel-v1-revision-0002` 及其 locked Digest 为唯一 verified base，采用 `base_plus_delta`。revision-0003 不得进入 revision-0004 resolution：不可作为 base、inherited/effective member source、effective ADR binding 或 r4 resolver/verifier input。它仍是只读 audit 与保护性独立验证输入；R2 ADR 的 payload 可仅以字面 `ADR-BP00-006-R1` 作为 non-binding historical supersession reference，除此之外 r3 的 bytes、identity、Digest、ADR payload、effective ADR binding、AcceptanceRecord binding 或 trusted tuple 均不得进入 r4 的 canonical member、effective ADR set、AcceptanceRecord 或 trusted tuple。

冲突不是 README 单点。revision-0003 的 `README.md` 对当前 package 作 Candidate-only/no-record/not-accepted 陈述并把当前解析/fixture表述绑定 Candidate；`00_ARCHITECTURE_BASELINE.md` 把其 effective content、representation、record 与 downstream stop 置于 Candidate/D phase；`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md` 把 Candidate acceptance state、review/closeout coordination 写入 canonical ownership text；`DECISIONS.md` 将 R1 的选择、fixtures 和 consequences 写成 Candidate/B1/D/BP01 当前阶段。revision-0004 不得机械复制其中任一 canonical text；B1 只能重述其稳定的 packaging/evolution semantics，并以 revision-0002 lifecycle-neutral canonical rules 区分 package content、AcceptanceRecord/trusted tuple protocol 与 Repository ProjectControl。

revision-0004 的 canonicalization 固定为 `veronica-blueprint-revision-c14n-v1`，其完整定义必须由 r4 自身 lifecycle-neutral 的 canonical README 承载，不能引用 revision-0003 的 bytes 或非 canonical verifier 作为定义来源。该 README 必须恰有一组 metadata markers，且 metadata keys 依序且各恰一次为：`metadata_version: veronica-blueprint-revision-metadata-v1`、`revision_id: veronica-blueprint-kernel-v1-revision-0004`、`canonicalization: veronica-blueprint-revision-c14n-v1`、`physical_representation: base_plus_delta`、`base_revision_id: veronica-blueprint-kernel-v1-revision-0002`、`base_blueprint_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`、`digest_algorithm: sha-256`、`declared_digest`、`inherited_members` 与 `delta_members`。`inherited_members` 的唯一有序四项为 `spec/blueprint/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/DECISIONS.md`、`spec/blueprint/README.md`；`delta_members` 的唯一有序四项为 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/00_ARCHITECTURE_BASELINE.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/DECISIONS.md`、`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/README.md`。

r4 README 必须把 `veronica-blueprint-revision-c14n-v1` 定义为：只按 exact selected r4 package path 选取 package，不存在 registry、index、`current`、`latest`、directory scan、fallback 或隐式 discovery；consumer 显式提供且先验证唯一 base，其 revision identity/Digest 必须精确匹配 metadata，缺失、附加、cycle 或未知 representation 均无效；effective member sequence 恰为前述四项 `base` source token 后接四项 `delta` source token，每个只从其指定 package 的完整 repository-relative path 读取，禁止静默替换、合并或跨 package 读取；八项均为无 BOM 的 UTF-8、LF 且恰一个末尾 LF，非法字节拒绝而不归一化；唯一 metadata markers 内唯一 `declared_digest:` 行以 `declared_digest: SELF_REFERENCE_EXCLUDED` 参与 canonical bytes，其余 member 均使用 exact validated bytes；Digest stream 依次为 canonicalization identifier、NUL、十进制有效成员数、NUL，然后为每项的 repository-relative path、NUL、source token、NUL、无前导零的十进制 canonical byte length、NUL 和 canonical bytes，使用 SHA-256 后以小写 `sha256:` 编码。只有上述八项是 canonical members；`ACCEPTANCE_RECORD`、verifier 与所有未声明文件均不是 canonical members。`DECISIONS.md` 以 `veronica-adr-c14n-v2` 声明 delta ADR，effective ADR set 恰为已验证 base 的五项后接 r4 delta ADR；重复、重排、遗漏、未声明 payload 或跨 package substitution 均无效。任何 metadata、member 路径、顺序、source token、canonicalization、self-reference 或 stream rule 偏离均停止。

revision-0004 的有效 ADR set 必须按顺序为 `ADR-BP00-001-R2` `sha256:90659a04bd4c088ad4ff0e3149f4c833d6aa63ddc3c271f09c10476aa17b9566`、`ADR-BP00-002-R2` `sha256:71176035d883da0e4e6f6dd80b4a8d39579bdf35ecf0123cd71c769fc90625d5`、`ADR-BP00-003-R2` `sha256:adc3174c9dd1afbf6e2bf1e7895e2ef7dd03a76d9dccacad26d872024a0f89d7`、`ADR-BP00-004-R2` `sha256:da36388b155cecc3101e64b9786860861614edd8e049dbe9bdf721baee5dfc8f`、`ADR-BP00-005-R2` `sha256:c90a32916e9c7c9f53c4518f27287efa6efb69099449ce55b9ac1860c3152b75`，然后仅为 `ADR-BP00-006-R2` 的 B1 声明 Digest。`ACCEPTANCE_RECORD` 永远不是 canonical member，且仅由 D2 在 B1 candidate 之后创建。

### B1 Candidate writer

只有 B0 获得未参与者的 0 blocker / 0 major / 0 minor 独立只读审查、owner 再次明确授权且路径未漂移后，唯一 BP00 writer 才可创建以下五条路径：

| 路径 | 角色与边界 |
|---|---|
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/README.md` | canonical delta member；声明 revision-0004、revision-0002 的 exact base binding、`base_plus_delta`、完整有效 member sequence 与 Digest。必须仅说明 lifecycle-neutral 的 AcceptanceRecord/trusted tuple 规则，不得以现在时声明 Candidate/accepted 状态、AcceptanceRecord 存在/缺失或 review/closeout。 |
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/00_ARCHITECTURE_BASELINE.md` | canonical delta member；以 lifecycle-neutral 文本重述 revision-0003 已接受的 stable packaging/evolution architecture，不新增 BP01-BP05、Contract、Application、Gate/Evidence 或成熟度语义。 |
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md` | canonical delta member；仅承载上述冲突修复所必需的 lifecycle-neutral ownership boundary，不能改变 accepted BP00 的 Kernel admission 或下游 owner。 |
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/DECISIONS.md` | canonical delta member；只声明 `ADR-BP00-006-R2`。该 ADR 必须以 lifecycle-neutral 内容修订并 supersede `ADR-BP00-006-R1` 的 packaging/evolution 决策；revision-0004 的完整有效 ADR set 仅为 base 的有序五项加 R2，不混入 R1。 |
| `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/verify_revision.py` | 非 canonical Repository verification helper；不产生 authority、Digest、acceptance 或成熟度。它只验证 revision-0002 + revision-0004 的八个 effective members、exact path/base/ADR boundaries、candidate absence/accepted record presence、base/new trust tuple，并 fail closed 拒绝 r3 base、额外路径、path escape、symlink/nonregular entry、record/tuple 混用、隐式发现、registry、`current` 和 `latest`。 |

禁止 B1 写入任何其他路径，包括 `spec/blueprint/**` 的 existing members、revision-0003、任何 registry/index、`current`、`latest`、AcceptanceRecord、ProjectControl、Contract、Application、Module、TF00、Gate/Evidence 或实现路径。

### D1-D4 acceptance boundary

- D1：owner 仅在仓库外为 revision-0004 发行新的 revision-scoped `trusted_authority_id`、`trusted_record_id` 与 `trusted_record_digest`；不写入仓库，且不得复用 revision-0003 的 record identity 或 Digest。
- D2：在 D1、B1/C、路径未漂移和 owner 再次明确授权均完整后，唯一 writer 只可创建 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/ACCEPTANCE_RECORD`。它是非 canonical acceptance artifact，独立绑定 revision-0004、其 Blueprint Digest、完整有序五项 base ADR 加 R2 与 D1 tuple；D2 不修改状态/导航文档。
- D3：未参与 D2 的 reviewer 只读审查 exact D2 candidate，必须达到 0 blocker / 0 major / 0 minor；不写 tracked 路径。
- D4：已在 D3 通过、owner 明确授权且路径未漂移后，由独立 Repository writer 仅修改 `STATUS.md`、`plans/README.md`、本计划、`README.md`、`docs/README.md`、`docs/ROADMAP.md` 与 `docs/TERMINOLOGY.md`。D4 只同步已证明的 tuple/record identity/Digest、D3、accepted revision-0004、closeout 与风险；未修改 revision-0004 的 record、canonical member、trust authority、E readiness 或 BP01。

任何 B1/D path、revision identity、base binding、ADR identity、canonical/noncanonical role、Digest relation 或 D4 路径需要变化时，立即停止并按本计划的 current three-path B0 boundary 重新审查；不得在 B1/D 中临时扩大范围。

## Non-goals

- 不修改、删除、重命名、移动、重新绑定或以新的 Digest 覆盖 `spec/blueprint/` 的 accepted BP00 package，或 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/` 的任何文件。
- 不把 current Status、计划、Git commit、Repository review、local verifier output 或 Digest match 当作 lifecycle authority，也不创建 mutable registry、`current` 或 `latest` 指针补充 package 含义。
- 不为 BP01 修改 Scope、Non-goals、领域语义、Fixture、Blueprint 路径或 execution baseline；不执行 E reconciliation，不将 BP01 改为 `ready`，不开始 Blueprint implementation。
- 不形成 Contract、Application、Module、TF00、Gate/Evidence、Kernel Freeze、Evaluation、Deployment Qualification、Production Readiness 或 Production Approval 结论。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划、[BP00R1 plan](BP00R1_BLUEPRINT_REVISION_PACKAGING_AND_EVOLUTION.md) 与 [Blueprint 子目录规则](../spec/blueprint/AGENTS.md)。
- accepted BP00 package 的 lifecycle-neutral canonical rules、AcceptanceRecord 和 package-external trusted tuple。
- accepted revision-0003 的 exact canonical package、六项 ADR bindings、revision-scoped AcceptanceRecord、trusted tuple 与 verifier；这些输入只读，且该 revision 的 canonical README/AcceptanceRecord conflict 是本切片问题来源，不是可在 BP00R2 计划阶段改写的 authority。
- [BP01 plan](BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md) 只读，作为被阻塞的下游边界；BP02-BP05 保持只读且 `planned`。

当前已验证的 revision-0003 binding 为 BlueprintRevision `veronica-blueprint-kernel-v1-revision-0003`、Blueprint Digest `sha256:53d29edab3fb02ea611abed285dba8165aa9a8902da66d115a0889beb8bf204d`、AcceptanceRecord `303bca76-7407-47a3-b193-4bf53024e3db`、authority `veronica-repository-owner`、record Digest `sha256:73f7a2982b5ec590cf659a92ed21e41f4aad750934726090f3ceb976edd002b8`，以及有序六项 ADR bindings。该本地验证只证明 package bytes、record 与 owner-issued tuple 的精确一致性；它不重新证明 tuple 最初的外部签发真实性。

## 所有权与阶段

- 当前 P0 plan-only writer 只拥有上述三条 ProjectControl 路径。当前 writer 不得参与未来 Blueprint Candidate 的独立审查。
- B0：当前 BP00 plan writer 仅修改过 `STATUS.md`、`plans/README.md` 与本计划，已锁定 revision-0004、revision-0002 base、B1/D1-D4 的精确路径与角色，并已由未参与 writer 的独立只读审查达到 0 blocker / 0 major / 0 minor。本次低风险状态同步不改变 B0 semantic lock，且不递归要求新的 B0 独立审查。
- B1：B0 已通过且 owner 已授权；唯一 BP00 writer 已在锁定五路径内形成新的 immutable revision Candidate。Candidate 不携带 AcceptanceRecord 或 trusted tuple；B1 写入完成不构成 acceptance。
- C：未参与 B1 的 reviewer 已独立审查 exact B1 candidate。其唯一 Major 由三文件状态同步消除，并由未参与该同步的窄范围独立只读复审达到 0 blocker / 0 major / 0 minor；C 已闭合。C closeout 只允许进入 D1 的 owner input preparation，不替代 D1-D4 的各自授权。
- D1-D4：owner 在仓库外单独发行的新 revision-scoped trusted tuple、单路径 AcceptanceRecord、独立 acceptance review 和七路径 closeout sync 均已完成并保持分离。新的 tuple、record 和 review 未复用 revision-0003 的 identity 或 Digest。
- 只有上述新 revision 的 closeout 完成后，E 才能被另行索引、授权和重新验证；当前 E 尚未授权，且 E 仍只可恢复 BP01 `ready`，真正 BP01 dispatch 需要又一次明确授权。

## 验证与证据

- P0：核对 branch、HEAD、working/staged/untracked、唯一 worktree、无 lock；核对精确三路径；运行 `git diff --check`、cached check、相关 Markdown link 检查；确认 `spec/blueprint/**`、BP01 和 BP02-BP05 未变。
- P0：对 accepted BP00 及 revision-0003 分别执行 strict accepted-consumption verification，确认二者各自的 accepted bindings 完整；记录 revision-0003 README 的 conflicting lifecycle text，而不将 verifier success 错称为该文本已经一致。
- B0：已核对精确三条路径、未写 `spec/blueprint/**`、未修改 BP01/BP02-BP05、revision-0003/0004 的 base/source 分离、B1/D1-D4 路径/角色/tuple boundary 与 D4 不循环边界；未参与 writer 的 reviewer 已对 exact B0 candidate 达到 0 blocker / 0 major / 0 minor。本次同步只复核精确三路径和文档一致性。
- B1-D：B1 Candidate 的验证范围要求在无 `.git` export 中确认 accepted revision-0002、revision-0003 仍独立可消费；revision-0004 只允许验证 revision-0002 + revision-0004 的八个 effective members，并必须有自己的 VCS-neutral identity、canonical Digest、base 的有序五项 ADR 加 R2、strict record validation 与 fail-closed negative cases。必须拒绝 revision-0003 作为 revision-0004 base、任何 R1/R2 ADR 混用、candidate 记录/tuple、重复/遗漏/额外路径、path escape、symlink/nonregular entry、对 current/later registry 的依赖与生命周期字段在 canonical member 中出现。C 已闭合为 0 blocker / 0 major / 0 minor；D1/D2/D3 已分别完成，D4 仅同步已证明的 Repository facts，未将 Git、review 或本地 verifier 提升为 lifecycle authority、Gate/Evidence 或成熟度。
- E 前置：未来 E 必须验证新的 exact accepted revision 的 explicit package selection、base/lineage resolution、complete ordered ADR bindings、AcceptanceRecord、trusted tuple、BP01 Scope/owner/validation/stop conditions 与无漂移工作树。P0/B0/B1/C/D 不替代 E。

## 停止条件

- 任一方案要求修改或重新绑定 accepted BP00 或 revision-0003 的 canonical bytes、ADR、AcceptanceRecord、identity、Digest 或 trusted tuple。
- revision-0004 以 revision-0003 为 base、继承其 canonical member/ADR，或以 revision-0003 的 Candidate-only text/record 声明作为内容输入；任何 R1/R2 混用、重复、漏项或重排也必须停止。
- future revision 不能以新的 immutable VCS-neutral identity 表达 lifecycle-neutral canonical content，或必须依赖 Git、Repository status、mutable navigation/registry、review 或 digest match 来确定 acceptance。
- future package 的 canonical member 仍声明 Candidate/accepted status、AcceptanceRecord presence/absence，或与独立 AcceptanceRecord/trusted tuple 形成 competing lifecycle authority。
- B0 未完成独立审查、路径/输入漂移、第二 writer、额外 worktree、Git lock、未知工作区变更、未关闭 blocker/major、tuple 缺失或验证失败。
- 任何阶段试图开始 E、BP01 implementation、BP01 execution baseline、Contract/Application/Module/TF00/Gate/Evidence 或后继成熟度。

## Rollback

P0 提交前可撤销精确三路径修改。提交后使用新的显式 Commit；不得 amend、重写历史或回滚/删除已 accepted revision。若后续 Candidate 已被下游消费，必须新建并索引修订或 rollback slice。

## 偏差与剩余风险

- BP00R1 的 D2/D3/D4 按其当时精确边界完成，D3 审查的是 record-only candidate；该范围不需要也不能把 D2 后出现的 canonical lifecycle text conflict 当作 candidate path finding。该新问题不重写 D3 结论，但阻止 E 消费当前 package。
- 新 revision 会增加 package resolution、base availability、cache、export、rollback、review 和 acceptance 成本。不能因该成本绕过 immutable revision、独立 AcceptanceRecord 或 package-external trusted tuple。
- B0 已完成独立 0/0/0 审查；B1 已形成 Candidate，C 的唯一 Major 已消除并完成 0/0/0 closeout；D1-D4 已按各自边界完成。E 和 BP01 仍需要各自新的明确授权。
