# BP00R2 Accepted Revision Lifecycle Consistency

## 状态与阶段

`planned`。本切片当前只建立 Repository ProjectControl 计划，不创建或修改 Blueprint Candidate、ADR、AcceptanceRecord、trusted tuple、Contract、Application、Module、TF00、Gate/Evidence 或实现。实际 `ready -> in_progress` 不在本次范围内，也不锁定 execution baseline。

BP00R1 的严格 accepted consumption 已证明 `veronica-blueprint-kernel-v1-revision-0003`、完整有效 ADR set、其 AcceptanceRecord 与 owner-issued package-external trusted tuple 相互匹配；这不允许忽略其 canonical README 中仍然存在的 Candidate-only、not accepted 和无 AcceptanceRecord 的当前陈述。该 README 是 revision-0003 的 canonical member，现有 AcceptanceRecord 位于同一 revision directory，二者对当前消费者给出相互冲突的生命周期解释。BP00 的既有 lifecycle-neutral canonical-content 规则也明确禁止以 canonical content 与 AcceptanceRecord 竞争 lifecycle authority。

因此，BP00R2 的目标不是改写、重绑、撤销或否定已 accepted 的 revision-0003，而是先定义一个后续 immutable Blueprint revision 如何以 lifecycle-neutral canonical content、独立 AcceptanceRecord 和新的 package-external trusted tuple 形成无歧义的可消费输入。BP01 保持 `blocked`；E、BP01 implementation 和所有下游切片均未开始。

## 问题与目标

1. 确认 exact current conflict：revision-0003 的 canonical README 现以现在时否认 acceptance/AcceptanceRecord，而其 exact locked AcceptanceRecord 与 strict verifier 已证明 accepted consumption。
2. 保留 revision-0003 的 canonical bytes、identity、Digest、ADR bindings、AcceptanceRecord 和 trusted tuple 不变；不得通过编辑既有 package、状态文档、Git metadata 或 Repository review 重新解释其内容。
3. 设计并验证一个新的 BP00-owned immutable revision 的 lifecycle-neutral package boundary。具体 revision identity、physical representation、canonical member list、ADR need、verifier strategy 和 acceptance flow 在后续精确路径锁定前均未决定。
4. 只有新的 exact revision 完成独立审查、owner-issued revision-scoped trusted tuple、AcceptanceRecord 和 closeout 后，E 才可重新验证 BP01 的适用上游输入。BP00R2 本身不使 BP01 `ready`。

## Scope

本次计划创建只允许修改以下三条 ProjectControl 路径：

- `STATUS.md`
- `plans/README.md`
- `plans/BP00R2_ACCEPTED_REVISION_LIFECYCLE_CONSISTENCY.md`

后续阶段必须先由单独授权的 BP00 plan writer 完成 B0 exact-path lock，逐文件决定未来 package/ADR/verifier/AcceptanceRecord 路径、是否需要新的 ADR、canonical-member 与 non-member 角色、Digest 关系、reader precedence、验证和 rollback。B0 未完成并经独立只读审查前，任何 `spec/blueprint/**` 路径都不可写。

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
- B0：后续单独授权的 BP00 plan writer 只可修改 `STATUS.md`、`plans/README.md` 与本计划；它必须锁定 future revision identity、所有 B1/D 可写路径、authority/non-authority、canonical membership、Digest/AcceptanceRecord relationship、验证与停止条件。B0 需要未参与者独立只读审查达到 0 blocker / 0 major / 0 minor。
- B1：只有 B0 已通过、owner 再次授权且路径未漂移时，唯一 BP00 writer 才可形成新的 immutable revision Candidate。Candidate 不得携带 AcceptanceRecord 或 trusted tuple。
- C：未参与 B1 的 reviewer 独立审查 exact B1 candidate。任何 blocker 或 major 必须关闭后才可进入 acceptance preparation。
- D1-D4：owner 在仓库外单独发行新 revision-scoped trusted tuple；单路径 AcceptanceRecord candidate、独立 acceptance review 和低风险 closeout sync 必须保持分离。新的 tuple、record 和 review 不可复用 revision-0003 的 identity 或 Digest。
- 只有上述新 revision 的 closeout 完成后，E 才能被另行索引、授权和重新验证；E 仍只可恢复 BP01 `ready`，真正 BP01 dispatch 需要又一次明确授权。

## 验证与证据

- P0：核对 branch、HEAD、working/staged/untracked、唯一 worktree、无 lock；核对精确三路径；运行 `git diff --check`、cached check、相关 Markdown link 检查；确认 `spec/blueprint/**`、BP01 和 BP02-BP05 未变。
- P0：对 accepted BP00 及 revision-0003 分别执行 strict accepted-consumption verification，确认二者各自的 accepted bindings 完整；记录 revision-0003 README 的 conflicting lifecycle text，而不将 verifier success 错称为该文本已经一致。
- B0-B1-D：未来必须在无 `.git` export 中验证既有 accepted packages 仍独立可消费；新 revision 必须有自己的 VCS-neutral identity、canonical Digest、full ordered ADR bindings、strict record validation 与 fail-closed negative cases。B0 需证明新 canonical members 不含 lifecycle status，AcceptanceRecord 不属于 canonical member，且没有可变 registry/index 承担 authority。
- E 前置：未来 E 必须验证新的 exact accepted revision 的 explicit package selection、base/lineage resolution、complete ordered ADR bindings、AcceptanceRecord、trusted tuple、BP01 Scope/owner/validation/stop conditions 与无漂移工作树。P0/B0/B1/C/D 不替代 E。

## 停止条件

- 任一方案要求修改或重新绑定 accepted BP00 或 revision-0003 的 canonical bytes、ADR、AcceptanceRecord、identity、Digest 或 trusted tuple。
- future revision 不能以新的 immutable VCS-neutral identity 表达 lifecycle-neutral canonical content，或必须依赖 Git、Repository status、mutable navigation/registry、review 或 digest match 来确定 acceptance。
- future package 的 canonical member 仍声明 Candidate/accepted status、AcceptanceRecord presence/absence，或与独立 AcceptanceRecord/trusted tuple 形成 competing lifecycle authority。
- B0 未完成独立审查、路径/输入漂移、第二 writer、额外 worktree、Git lock、未知工作区变更、未关闭 blocker/major、tuple 缺失或验证失败。
- 任何阶段试图开始 E、BP01 implementation、BP01 execution baseline、Contract/Application/Module/TF00/Gate/Evidence 或后继成熟度。

## Rollback

P0 提交前可撤销精确三路径修改。提交后使用新的显式 Commit；不得 amend、重写历史或回滚/删除已 accepted revision。若后续 Candidate 已被下游消费，必须新建并索引修订或 rollback slice。

## 偏差与剩余风险

- BP00R1 的 D2/D3/D4 按其当时精确边界完成，D3 审查的是 record-only candidate；该范围不需要也不能把 D2 后出现的 canonical lifecycle text conflict 当作 candidate path finding。该新问题不重写 D3 结论，但阻止 E 消费当前 package。
- 新 revision 会增加 package resolution、base availability、cache、export、rollback、review 和 acceptance 成本。不能因该成本绕过 immutable revision、独立 AcceptanceRecord 或 package-external trusted tuple。
- 当前唯一已授权工作是本计划创建。B0、B1、C、D1-D4、E 和 BP01 均需要各自新的明确授权。
