# BP02R2 Artifact、transformation 与 Skill content 边界

## 状态

`accepted`。本切片已完成 input/source/owner/consumer 对账、r16 exact proposal、B1 六成员 Candidate、
candidate-integrity/no-Git self-test、提交者第二遍审查、D0 acceptance envelope、D1 package-external
trusted tuple、D2 revision-scoped AcceptanceRecord、D3 exact-candidate independent `0/0/0` review 与
D4 Repository closeout。r16 是当前 selected accepted Blueprint input；BP03 仍为 `planned`，必须独立完成
readiness reconciliation 后才可能获得 writer authorization。

## 目标

只闭合 BP03 前置的 M5-M7：Artifact identity/content lineage、核心 lifecycle 与
Promotion/Delivery Eligibility owner；transformation operation/lifecycle/completion semantic boundary；
以及 declarative-only/executable-bearing Skill content identity/classification。BP03 只提供安全、数据、
Credential、隔离和 authorization predicates，BP04 只拥有可靠 delivery/reconciliation；本切片不得
反向定义两者。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与
  [BP02R1 计划](BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md)。
- 当前 selected accepted input 是 `veronica-blueprint-kernel-v1-revision-0016`，Blueprint Digest 为
  `sha256:cdae7863f2040eba3edda49c68706a492d5781a88c57a3a9ade3d0a4db36774d`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `cd47f393-4452-4cf5-9fe5-d139db41ec06`，record Digest
  是 `sha256:a18fa5015befce6cd0b47487b270c7457abf2d5bc2bfab12a8330284c2d6dd53`。该 complete external tuple
  已通过 no-Git strict accepted-consumption；AcceptanceRecord 与 package-external tuple 是 lifecycle
  authority，Repository review 和本状态文字不是 acceptance authority。
- 本切片 proposal/readiness 阶段消费的唯一 current Blueprint input 是当时已接受的 r15；r15 U0/U1/U2
  已固定 Artifact Authority、content identity 与 delivery eligibility 分离、BP01 可产生
  Artifact source/promotion request、BP02 owns operation completion、BP04 owns delivery reliability；
  r15 U3 明确 Artifact、Skill、completion 与 executable-bearing content deferred，同时接受 exact
  Capability/Provider reference seam，供 transformation subject 引用但不由本切片重写。
- BP03 计划只作为 downstream read-only consumer requirement：它需要 `ArtifactScanDecision` 的单向
  consumption seam、transformation safety/authorization predicates 和 Skill executable-content predicates，
  不能生成 BP02 lifecycle 或 classification facts。
- BP02R1 只提供 exact Capability/scope/checkpoint 与必要 Provider/Binding reference boundary；不得由
  BP02R2 扩写、修复或重解释。r15 现为 immutable historical accepted predecessor，不是 r16 的 base、
  dependency、canonical source、Digest/record/trust input；Git、mutable root、`latest`/`current` 也不是 input。

## Readiness reconciliation

### Source/owner/consumer matrix

以下 matrix 记录 proposal/readiness 时消费的 r15-local accepted semantics；BP03 plan 只作为 downstream
consumer requirement，不是架构 authority。r16 acceptance 后该 matrix 继续解释来源与 ownership，不能把
r15 变成 r16 package input。

| Requirement | Accepted foundation and exact gap | Unique writer | Directed consumers | Readiness disposition |
|---|---|---|---|---|
| M5 Artifact identity、content lineage、core lifecycle、Promotion/Delivery Eligibility | U0/U1 已分离 content identity、staged object、eligibility 与 physical delivery；U2 允许 BP01 产生 source/request；缺少 exact immutable Artifact/Revision subject、lineage、BP02 lifecycle/eligibility decision 与 BP03 predicate slot | BP02 Artifact Authority | BP03 supplies scan/data predicates；BP04 consumes delivery eligibility for reliable delivery | retain foundation；由 `ADR-BP02-005-R1` 精确化 |
| M6 transformation operation/lifecycle/completion | U1/U2 已分离 CapabilityInvocation/Attempt、selection/projection/transformation 与 transport reliability；缺少 exact operation subject、source/target lineage、requested result、semantic completion decision | BP02 transformation semantic authority | BP03 supplies authorization/data-safety/trust predicates；BP04 owns attempt/reconciliation/delivery | retain separation；由 `ADR-BP02-006-R1` 精确化 |
| M7 Skill content identity 与 declarative-only/executable-bearing classification | U0 把 Skill content lifecycle 交 BP02、security predicates 交 BP03；U3 保持 Skill/executable content deferred；缺少 immutable content revision 与 fail-closed content classification | BP02 Skill content authority | BP03 consumes classification for trust/isolation/data/Credential predicates；later BP02 admission consumes accepted BP03 predicates | new minimal boundary；由 `ADR-BP02-007-R1` 精确化 |

三项可由一个 successor 承载，因为它们共享 immutable content identity/source lineage、predicate
directed-consumption、observation non-authority 与 unknown fail-closed invariants；但三个事实链拥有不同
decision identity、writer reason 和 fixtures，必须保留三个 ADR payload，任何一项不得从另一项推导。
若 review 证明需要修改 r15 Capability/Provider meaning、引入 BP03 policy outcome 或 BP04 convergence，
立即停止并拆分/回到对应 owner。

### Exact r16 proposal

- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0016`。
- Physical representation：`standalone_snapshot`；继续消费已接受的
  `veronica-blueprint-standalone-successor-metadata-v1` 与
  `veronica-blueprint-standalone-successor-c14n-v2`，不重新发行或修改协议。
- Proposed Decision Revisions：
  - `ADR-BP02-005-R1`：Artifact revision, lineage, lifecycle and eligibility boundary。
  - `ADR-BP02-006-R1`：Transformation operation, lifecycle and semantic completion boundary。
  - `ADR-BP02-007-R1`：Skill content revision and executable-bearing classification boundary。
- r16 是 self-contained standalone successor；r15 不是 base、dependency、canonical source、Digest/record/
  tuple/verifier input。保留语义必须由 r16-local bytes 完整表达。

proposal 时冻结的 canonical member order 与 B1 writer allowlist 恰为：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/DECISIONS.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0016/README.md`

`00`、`01`、`02` 只允许必要的 r16 package self-identity 更新；其 architecture meaning 必须与 r15
对应 member 保持一致。`03` 承载 M5-M7 normative boundary，`DECISIONS.md` locally 保留 r15 完整二十项
effective ADR payload 并依次追加 005、006、007，replacement set 为空；`README.md` 只声明 r16-local
metadata、六成员与二十三项 local effective ADR snapshot。B1 不创建 AcceptanceRecord、tracked verifier、
fixture、tuple 或第七个 canonical member。

### Exact semantic acceptance boundary

`ADR-BP02-005-R1` 必须固定：

- `Artifact` identity 与 immutable `ArtifactRevision` identity 分离 logical lineage 与 exact content revision；
  revision 绑定 content Digest、media/representation observation、source lineage 与 expected-current/
  expected-absence boundary，但不把 object path、Provider handle、URL 或 storage key 变成 identity。跨边界
  引用必须指向 exact identity/revision，不另造与其竞争的内容 identity。
- staged observation、`ArtifactPromotionRequest`、current eligibility decision 与 delivered observation 是
  不同事实；eligibility decision 至少显式区分 eligible 与 non-eligible，并绑定 reason、expected-current、
  exact current BP03 predicate references。scan pass 不自行 promotion，delivery observation 不反向形成
  eligibility，cleanup/deletion knowledge 不删除或改写历史 identity/decision。
- missing/stale/conflicting Digest、source、predicate、lineage、request 或 expected-current fail closed；
  duplicate idempotent request 与 different-payload conflict 必须可区分。

`ADR-BP02-006-R1` 必须固定：

- `TransformationOperation` identity 与 immutable operation revision 绑定 source Artifact/content revisions、
  planned target 或 existing target refs、requested result semantics、Capability/Provider refs 与 immutable current inputs；
  selection、projection、transformation、attempt、delivery 保持不同 identity/authority。
- semantic lifecycle 通过 immutable request/decision/revision chain 与 expected-current 推进；completion
  decision 至少区分 completed、not-completed 与 unresolved，且只由 BP02 authority 产生并显式消费 current
  BP03 authorization/data-safety/trust predicates。parser、decoder、model、Tool、Provider output、partial
  result、timeout、receipt 或 callback 都只是 observation，不能创建、重排、完成或撤销 operation。
- unknown dispatch、retry、attempt ordering、callback/poll/reconciliation、resource convergence 与 migration
  继续属于 BP04；本 revision 不把 transport unknown 推导为 semantic success/failure。

`ADR-BP02-007-R1` 必须固定：

- governed Skill content identity 与 immutable `SkillPackageRevision` 是 BP02-owned content boundary，不等于
  Skill installation、activation、Module、Importer、manifest、directory、package manager 或 runtime identity。
- content classification decision 最少区分 `declarative_only`、`executable_bearing` 与 unresolved；
  unknown、missing、conflicting 或 stale classification 一律按 unresolved fail closed；
  分类依据必须绑定 exact content bytes/Digest 与 provenance，不得由名称、扩展名、manifest self-claim、
  Importer、位置、Provider observation 或历史执行推导。
- classification 只向 BP03 trust/isolation/data/Credential/tenant predicates提供 exact input；它不授予
  install、activate、resolve、dispatch、execute、minimum-test admission、qualification、business/
  production use 或 maturity。masquerade、embedded/dynamic code 与无法静态证明的 content fail closed。

### Validation and lifecycle freeze

- transient verifier 只消费 explicit `(revision_id=...0016, expected_blueprint_digest, export_root)` 与
  r16-local bytes；拒绝 Git/history/base/discovery、foreign identity、extra/missing/reordered member/ADR、
  path escape、symlink、nonregular member 与 Digest mismatch。
- positive/negative fixtures覆盖 Artifact object-exists-not-eligible、scan-not-promotion、delivery
  non-authority、source/Digest/predicate drift；transformation partial/unknown/timeout/non-completion、lineage、
  attempt/delivery separation；Skill masquerade/unknown/conflict、classification non-grant 与 BP03 seam。
- ProjectControl proposal 必须先冻结为 exact Commit 并由未参与修改者 `0/0/0` review。随后仍需单独
  owner authorization 才能激活六路径 Blueprint writer；ProjectControl review 不转移 writer authority。
- B1 candidate 必须提交者 adversarial review + exact Commit independent `0/0/0`。D0 只准备 acceptance
  envelope；D1 由 repository owner 发行 package-external tuple；D2 只创建唯一 revision-scoped
  noncanonical `ACCEPTANCE_RECORD`；D3 审查 exact D2 Commit；D4 只同步 selected input、BP02R2 status 与
  BP03 readiness dependency。每阶段非零 finding 或 input/path/Digest 漂移均 fail closed。

### B1 worktree result

- r16 六个 canonical members 已严格落在 writer allowlist；没有 AcceptanceRecord、tracked verifier、
  fixture、tuple、symlink、nonregular member 或第七个 package file。
- Blueprint Digest 已闭合为
  `sha256:cdae7863f2040eba3edda49c68706a492d5781a88c57a3a9ade3d0a4db36774d`。
- 新 ADR Digests：
  - `ADR-BP02-005-R1=sha256:f3f86d2b9f2dd0ad0b30e4bd8a1b2e60fca1a188da81cd48b87ce3264c250efe`
  - `ADR-BP02-006-R1=sha256:18229329b4429b62e76b0a0367ef44355c5272feb95839f0ba1f61f1b6a168b4`
  - `ADR-BP02-007-R1=sha256:97965861233c6e57906eee27252867c4d58ef9156fd9f48a3e801fcfc041a840`
- transient verifier 已从 r16-local bytes 验证六成员、二十三项 ordered ADR bindings、empty replacement
  set、Candidate integrity 与 no-Git adversarial fixtures；不声称 acceptance。
- r16 `00`/`01`/`02` 除 package self-identity 外与 r15 对应 member 一致；二十项 inherited ADR payload
  bytes/Digests 保持不变。提交者第二遍语义审查覆盖 Artifact eligibility revocation、scan/delivery
  non-authority、transformation partial/unknown/unresolved、Skill masquerade/classification non-grant、
  BP03/BP04 owner boundary 与 extensibility，未发现已知 blocker/major/minor。

repository owner 已授权 exact r16 六路径 writer、本地必要 candidate commits 与 independent review。
r16 已冻结为 immutable Candidate，reviewer 对 exact candidate Commit 给出
`0 blocker / 0 major / 0 minor`；该结果只满足进入 D0 的前置，任何后续 finding 仍 fail closed。

### D0 acceptance envelope

在 D0 冻结时，r16 exact B1 candidate 已冻结并通过未参与 writer 的 independent
`0 blocker / 0 major / 0 minor` review。六个 canonical members、Blueprint Digest、二十三项 ordered
effective ADR bindings 与 empty replacement set 保持冻结；该 review 只证明 Candidate integrity，不发行
acceptance；当时 r15 仍是 current selected accepted input，r16 仍是 unaccepted Candidate。

D0 exact writable paths 只有本计划、`plans/README.md` 与 `STATUS.md`。D0 不修改任何 r16 canonical
byte，不创建 AcceptanceRecord，不发行 tuple/record identity/Digest，也不启动 BP03、Contract、Application、
Module、Gate/Evidence 或实现。D0 ProjectControl candidate 必须通过 exact Commit independent `0/0/0`
review；该审查已闭合，随后按本计划已冻结的 D1-D4 boundary继续。任何非零 finding、路径或 input 漂移
均 fail closed。

### D1-D4 closeout

- D0 ProjectControl exact candidate 已通过 independent `0 blocker / 0 major / 0 minor` review。
- D1 由 `veronica-repository-owner` 发行 r16 package-external trusted tuple：record identity
  `cd47f393-4452-4cf5-9fe5-d139db41ec06`，record Digest
  `sha256:a18fa5015befce6cd0b47487b270c7457abf2d5bc2bfab12a8330284c2d6dd53`。
- D2 只创建 revision-scoped noncanonical `ACCEPTANCE_RECORD`；strict accepted-consumption 与 no-Git
  self-test 均通过，六个 canonical member bytes、Blueprint Digest、ordered ADR bindings 与 empty
  replacement set 未改变。
- D3 对 exact immutable D2 candidate 的 independent verdict 为
  `0 blocker / 0 major / 0 minor`；审查同时独立核对 tuple/record Digest、唯一 record path、canonical
  bytes 不变与错误 tuple fail-closed。
- D4 只同步本计划、计划索引与项目状态：r16 成为 current selected accepted Blueprint input，r15 成为
  historical accepted predecessor，BP02R2 转为 `accepted`。BP03 保持 `planned` 且没有 writer；其上游
  accepted input 已具备，但必须单独完成 readiness reconciliation。Repository review 不替代
  AcceptanceRecord 或 package-external trusted tuple。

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

### 历史 readiness 与 B1 writer boundary

- `plans/BP02R2_ARTIFACT_TRANSFORMATION_AND_SKILL_CONTENT_BOUNDARY.md`
- `plans/README.md`
- `STATUS.md`

上述三个 paths 是本切片 readiness 与 D0/D4 ProjectControl 阶段曾使用的 writer boundary。readiness
candidate 通过 independent `0/0/0` review 后，repository owner 曾激活本计划列出的 exact r16 六路径
B1 writer；这些 allowlists 与 writer authorization 都已随 D4 closeout 终止，只作为历史执行边界记录。
当前不存在活动的 BP02R2 ProjectControl、Blueprint 或 AcceptanceRecord writer，历史授权也不创建任何
后继切片权限。

BP02R2 在执行期间是 M5-M7 的唯一 writer boundary；r16 现为 immutable accepted snapshot，不得 repair
in place。BP02R1、BP03、BP04、BP05、Contract 与 Application 保持各自独立 owner；任何未来 BP02R2
语义、package 或 lifecycle 修改必须先停止受影响的 downstream work，并由正确 owner 索引独立
successor/rollback 切片。

## 验证与审查

- `git diff --check`、changed-path allowlist、本地 Markdown links、移除 `.git` 后的自包含可读性。
- 对 r15 U0-U3、BP02R1 exact accepted input 与 BP03 consumer plan 建立 source/owner/consumer matrix；
  证明没有重复 owner、反向 authority 或 circular predicate grant。
- Artifact 正负义务覆盖 object-exists-not-eligible、scan-not-promotion、stale source/Digest/predicate、
  cross-lineage、duplicate/conflicting request 和 delivery observation non-authority。
- Transformation 正负义务覆盖 partial/unknown/timeout/provider result non-completion、predicate drift、
  source/target lineage、operation/attempt/delivery separation 和 BP04 handoff。
- Skill 正负义务覆盖 masquerading executable content、unknown classification、Importer/manifest/name
  inference、classification non-grant 和 BP03 predicate seam。
- 生命周期已按冻结的 exact standalone successor proposal、Decision Revisions、canonical member set、
  transient validation、D0-D4 与 trusted tuple owner 完成；未参与修改者已审查 exact immutable
  candidates。任何后续 finding 或输入漂移仍 fail closed。

这些验证只形成 Repository/Blueprint candidate obligations，不是 Contract、Gate/Evidence 或成熟度。

## 停止条件

- proposal/readiness 所消费的 BP02R1/r15 accepted input 漂移或无法自包含 strict validation；在该阶段
  BP02R2 不得开始 Blueprint writer。closeout 后若 r16 strict accepted-consumption 无法成立，则停止所有
  受影响的 downstream readiness/writer。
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

BP02R2 已 accepted 且没有活动 writer，不再适用提交前 worktree rollback。任何未来回退或修正必须先
索引独立 rollback/successor，并以新的显式 Commit 交付；不得修改 r16、BP02R1、r15 或任何历史
Candidate/AcceptanceRecord。若 r16 已被下游消费，先停止受影响的 downstream work 再执行新切片。

## 偏差

- 本计划由 BP02R1 P0 matrix 的 owner-accepted split 建立；split acceptance 不是 Blueprint acceptance。
- BP02R1/r15 accepted successor 曾作为 proposal/readiness 的唯一 current Blueprint input；r16 lifecycle
  已完成，acceptance authority 仅来自有效 AcceptanceRecord 与 package-external trusted tuple，而不是
  readiness、Git history、Repository review 或本计划状态。
- BP03 原计划仍只读；BP02R1、BP02R2 已全部 accepted，下一步是单独执行 BP03 readiness reconciliation，
  不是直接启动 BP03 writer。

## 剩余风险

- Artifact、transformation 与 Skill content 虽共享 content/lineage boundary，后续 Contract 编码或 BP03
  readiness 仍可能发现需由新 Blueprint successor 处理的边界缺口；不得 repair r16 in place 或隐式增加 writer。
- ArtifactScanDecision 与 Promotion/Delivery Eligibility 的 directed dependency 可能暴露 Blueprint
  循环；只能冻结 BP02-owned input seam，不能预造 BP03 decision outcome。
- executable-bearing classification 的静态可判定性有限；unknown 必须 fail closed，可能使部分 Skill
  永久保持不可执行或要求后继受限分析流程。
- Blueprint 一致不证明 Contract 可执行；identity encoding、CAS、Schema、fixture 和 conformance 缺口
  仍可能要求精确 owner 的新 Blueprint revision。
