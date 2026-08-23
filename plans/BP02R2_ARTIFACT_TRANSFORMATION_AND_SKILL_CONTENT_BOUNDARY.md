# BP02R2 Artifact、transformation 与 Skill content 边界

## 状态

`planned`。本切片已独立索引，但必须等待 BP02R1 形成精确 accepted standalone successor input 后，
才能执行自己的 readiness reconciliation。当前没有 Blueprint proposal、revision identity、canonical
member allowlist、Decision Revision 集合、validation closure 或 writer authorization；不得并行写入
BP02R1 ownership boundary，也不得启动 BP03。

## 目标

只闭合 BP03 前置的 M5-M7：Artifact identity/content lineage、核心 lifecycle 与
Promotion/Delivery Eligibility owner；transformation operation/lifecycle/completion semantic boundary；
以及 declarative-only/executable-bearing Skill content identity/classification。BP03 只提供安全、数据、
Credential、隔离和 authorization predicates，BP04 只拥有可靠 delivery/reconciliation；本切片不得
反向定义两者。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与
  [BP02R1 计划](BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md)。
- 当前 selected accepted input 仍是 r14；未来只有 BP02R1 精确 accepted successor 的
  BlueprintRevision/Digest、ordered ADR identities/Digests、revision-scoped AcceptanceRecord 与
  package-external trusted tuple 全部自包含验证成功后，才可替换为本切片输入。
- r14 U0/U1/U2 已固定 Artifact Authority、content identity 与 delivery eligibility 分离、BP01 可产生
  Artifact source/promotion request、BP02 owns operation completion、BP04 owns delivery reliability；
  r14 U3 明确 Artifact、Skill、completion 与 executable-bearing content deferred。
- BP03 计划只作为 downstream read-only consumer requirement：它需要 `ArtifactScanDecision` 的单向
  consumption seam、transformation safety/authorization predicates 和 Skill executable-content predicates，
  不能生成 BP02 lifecycle 或 classification facts。
- BP02R1 只提供 exact Capability/scope/checkpoint 与必要 Provider/Binding reference boundary；不得由
  BP02R2 扩写、修复或重解释。历史 revisions、Git、mutable root、`latest`/`current` 均不是 input。

## Scope

### Artifact boundary

- 选择最小 Artifact/ArtifactRevision content identity、immutable source lineage 与 fact owner boundary，
  保持 staged bytes/object observation、content Digest、promotion request、eligibility decision、delivery
  observation 和 cleanup knowledge 可区分。
- 定义 BP02-owned core lifecycle 与 Promotion/Delivery Eligibility 对外部 predicate input 的单向消费
  seam；BP03 的 scan/data decision 不能直接创建、完成、发布或交付 Artifact。
- unknown/missing/stale/conflicting source、Digest、predicate、expected-current 或 lineage fail closed；
  object existence、filesystem arrival、Provider handle、callback 或 historical success 不形成 eligibility。

### Transformation boundary

- 选择 exact semantic operation subject、source/target content references、lineage、requested result 与
  completion owner，保持 selection、projection、transformation、transport attempt 和 physical delivery
  不可互相替代。
- BP03 authorization/data-safety/trust predicates 只作为 current exact inputs；parser、decoder、model、
  Tool、Provider output、partial result、timeout、receipt 或 safety observation 不自行创建、重排或完成
  operation。
- retry、unknown dispatch、callback/poll/reconciliation、ordering、resource convergence 与 migration
  全部保留给 BP04；本切片只定义 semantic owner 与有向 consumption seam。

### Skill content boundary

- 选择 immutable Skill content revision identity 与最小 declarative-only/executable-bearing classification；
  unknown、missing、conflicting、stale 或 masquerading content fail closed。
- 名称、扩展名、manifest self-claim、Importer Module、安装位置、Provider observation 或历史执行不能
  证明 declarative-only，也不能授予 install、activate、resolve、dispatch、business/production use。
- BP03 独立定义 executable-content trust、isolation、Credential、network/file/process、data、cleanup 与
  tenant-safety predicates；BP02R2 不预判其 outcome。

## Non-goals

- 不修改或重新拥有 BP02R1 Capability/Provider boundary，不定义完整 offering/model/tool routing。
- 不定义 BP03 policy、scan taxonomy、Credential、data classification、retention/deletion、usage 或
  authorization outcomes。
- 不定义 minimum-test admission、installation、activation、qualification、formal Module governance、
  marketplace 或 PublicExtensionPort activation；这些必须在 BP03 accepted predicates 后另行选择。
- 不定义 BP04 callback/poll/reconciliation、delivery reliability、capacity、migration、resource cleanup
  convergence 或 observability。
- 不创建 Contract Schema、CAS encoding、Fixture/Manifest/ConformanceSuite、Application、Module、TF00、
  Gate/Evidence 或实现，不选择数据库、Object Storage、Workflow Engine、SDK 或 wire format。

## 阶段与所有权边界

### 当前计划白名单

- `plans/BP02R2_ARTIFACT_TRANSFORMATION_AND_SKILL_CONTENT_BOUNDARY.md`
- `plans/BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md`
- `plans/README.md`
- `STATUS.md`

当前只允许 ProjectControl 对账；`spec/blueprint/**` 全部只读。BP02R2 只有在 BP02R1 accepted input
锁定、exact proposal/canonical members/ADR identities/writer allowlist/validation/reviewer/D0-D4 lifecycle
全部冻结并经 owner 授权后，才可进入 `ready` 或写入 Blueprint。

BP02R2 是 M5-M7 的唯一 writer boundary。BP02R1、BP03、BP04、BP05、Contract 与 Application 保持
各自独立 owner；任何跨边界含义变化先停止并回到对应 owner 新 revision。

## 验证与审查

- `git diff --check`、changed-path allowlist、本地 Markdown links、移除 `.git` 后的自包含可读性。
- 对 r14 U0-U3、BP02R1 exact accepted input 与 BP03 consumer plan 建立 source/owner/consumer matrix；
  证明没有重复 owner、反向 authority 或 circular predicate grant。
- Artifact 正负义务覆盖 object-exists-not-eligible、scan-not-promotion、stale source/Digest/predicate、
  cross-lineage、duplicate/conflicting request 和 delivery observation non-authority。
- Transformation 正负义务覆盖 partial/unknown/timeout/provider result non-completion、predicate drift、
  source/target lineage、operation/attempt/delivery separation 和 BP04 handoff。
- Skill 正负义务覆盖 masquerading executable content、unknown classification、Importer/manifest/name
  inference、classification non-grant 和 BP03 predicate seam。
- 进入 `ready` 前冻结 exact standalone successor proposal、Decision Revisions、canonical member set、
  transient validation、D0-D4 与 trusted tuple owner，并由未参与修改者审查 exact immutable candidate；
  任何 finding fail closed。

这些验证只形成 Repository/Blueprint candidate obligations，不是 Contract、Gate/Evidence 或成熟度。

## 停止条件

- BP02R1 未 accepted、input 漂移或无法自包含验证；BP02R2 不得开始 Blueprint writer。
- Artifact、transformation 或 Skill content 必须反向定义 Capability/Provider、BP03 predicates、BP04
  reliability、BP05 Witness、Contract 或实现才能成立。
- object/scan/policy/classification/Provider observation 可以直接授予 eligibility、completion、installation、
  activation、dispatch、business/production use 或 maturity。
- transformation semantic completion 与 transport attempt/reconciliation/delivery 无法分离，或 Artifact
  content identity 与 delivery status 无法分离。
- Skill declarative-only 无法对 masquerading/unknown/conflict fail closed，或必须执行不可信内容才能
  获得分类。
- 必须修改任何 historical accepted/unaccepted package、重绑 identity、读取 Git/history、引入 mutable
  pointer，或在 exact proposal/allowlist/validation/review 未冻结前写 Blueprint。

## Rollback

提交前只撤销当前 ProjectControl/未来 exact writer allowlist 内修改。提交后使用新的显式 Commit；若已
被下游消费，先索引独立 rollback/successor，不修改 BP02R1、r14 或任何历史 Candidate/AcceptanceRecord。

## 偏差

- 本计划由 BP02R1 P0 matrix 的 owner-accepted split 建立；split acceptance 不是 Blueprint acceptance。
- 当前不存在 BP02R1 accepted successor，因此 BP02R2 只能保持 `planned`，所有 Blueprint target identity
  与 fixture 名称都未发行。
- BP03 原计划仍只读；只有 BP02R1、BP02R2 全部 accepted 后才单独执行 readiness reconciliation。

## 剩余风险

- Artifact、transformation 与 Skill content 虽共享 content/lineage boundary，仍可能在 exact proposal
  review 中被证明过大；若需拆分，先更新索引，不能隐式增加 writer。
- ArtifactScanDecision 与 Promotion/Delivery Eligibility 的 directed dependency 可能暴露 Blueprint
  循环；只能冻结 BP02-owned input seam，不能预造 BP03 decision outcome。
- executable-bearing classification 的静态可判定性有限；unknown 必须 fail closed，可能使部分 Skill
  永久保持不可执行或要求后继受限分析流程。
- Blueprint 一致不证明 Contract 可执行；identity encoding、CAS、Schema、fixture 和 conformance 缺口
  仍可能要求精确 owner 的新 Blueprint revision。
