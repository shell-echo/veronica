# BP03R3 Untrusted content、Skill 与 Artifact security predicates

## 状态

`accepted`。BP03R2/r21 已转为 immutable historical accepted predecessor；本计划、`plans/README.md` 与 `STATUS.md` 三条 ProjectControl paths 已完成
独立 readiness reconciliation。readiness 提出 distinct r22 standalone successor、
十个 canonical members、一个 noncanonical verifier 与四项新 ADR，但尚无 Blueprint writer、Candidate、
Digest、AcceptanceRecord、trusted tuple 或 acceptance。首次 exact readiness review=`0 blocker / 1 major /
0 minor`：四类 decision 尚缺统一的 initial expected-absence、exact predecessor CAS、unique-current 与全部
negative/stale/conflicting/multiply-current no-grant contract；successor correction 已补齐该 finding，exact
independent review=`0 blocker / 0 major / 0 minor`。exact r22 B1 Candidate 已按十一条路径物化；Candidate
integrity、no-Git self-test、继承载荷比较与独立 B1 review=`0 blocker / 0 major / 0 minor` 均通过。D0 review、
D1 package-external tuple、D2 sole revision-scoped AcceptanceRecord、D3 exact `0/0/0` review、
strict accepted-consumption 与 D4 closeout 均已闭合。r22 是 current selected accepted input。
repository owner 已授权自主安排本模块后继计划直至完成，并允许必要本地 ProjectControl/candidate commits
与未参与修改者对 exact candidate Commit 执行独立 `0/0/0` 审查；该授权不包含 push 或任何外部发布。

## 目标

在不取得 BP01 instruction precedence/Context authority、BP02 content/lifecycle/eligibility authority、BP03 final
operation authorization 或 BP04 execution reliability authority的前提下，为 indirect prompt injection、
confused-deputy、多媒体与 active content、opaque pass-through、跨 trust boundary interpretation/transformation、
executable-bearing Skill 和 Artifact scanning 建立四组可区分、具名、current、fail-closed 的 BP03-owned 安全
谓词，使每个消费者只能在 exact subject、action、purpose、representation、policy 与 decision revision 上缩小权限。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划与 Blueprint 子目录 `AGENTS.md`。
- 当前唯一 selected accepted Blueprint input 是
  `veronica-blueprint-kernel-v1-revision-0022`，Blueprint Digest 为
  `sha256:c39b130005333e6d4894a62d649556ddf92a279881843ba6d3dfcd1dc91d28b7`；acceptance authority 是
  `veronica-repository-owner`，record identity 是 `3887c575-bd27-4894-93eb-b828d42749d6`，record Digest
  是 `sha256:d3181769fdb802247f3490b1c3f4a5eadae1299b65fd421cb1c19d75dd2a0a18`。任何 dispatch 前必须重新
  通过 filesystem-only strict accepted-consumption；r21 是 r22 的 historical execution input，r16、r18、r19、
  r20 或其他历史 package 都不是 r22 input。
- r21-local BP01 语义固定 immutable authorized source cut、provenance、trust classification、instruction
  precedence、Context projection 与 final-authority revalidation。Prompt、History、Memory、retrieval、Tool/
  Provider/model output、Skill、Artifact 或 external content 进入 Context 不会取得 control authority；BP03R3
  只能提供 directed safety predicate，不能重排 instruction precedence 或发行 execution intent。
- r21-local BP02 语义固定 immutable `ArtifactRevision`、`TransformationOperation`、
  `SkillPackageRevision`、完整 closed content set、三态 executable-bearing classification 与 Artifact delivery
  eligibility。BP03R3 不创建/完成/提升这些事实；`ArtifactScanDecision` 与 Skill/content safety outcome 只作为
  BP02 后继决定的精确输入。
- r21-local BP03/BP03R2 语义固定 final `OperationAuthorizationDecision`、Credential non-expansion、
  `DataClassificationDecision`、privacy/lifecycle/export predicates 与 predicates -> `DataHandlingDecision` ->
  final authorization 的有向顺序。BP03R3 predicate 必须位于 handling 之前；扫描或解析动作自身另行消费
  current handling/final authorization，不能让 predicate 意义反向依赖它自己的 downstream decision。
- BP04 只负责 sandbox、attempt、timeout、resource enforcement、cleanup、delivery、retry、fencing 与
  reconciliation；observation、process exit、scanner success 或 cleanup receipt 都不能发行 BP03R3 semantic outcome。
- [Terminology](../docs/TERMINOLOGY.md)、[Roadmap](../docs/ROADMAP.md) 与
  [References](../docs/REFERENCES.md) 仅提供项目命名、阶段边界和候选研究入口，不构成 architecture authority。
  readiness 不选择 scanner、sandbox、parser、decoder、media framework、policy engine 或供应链产品；未来选型
  必须在锁定 accepted Blueprint/Contract 要求后比较成熟候选与自定义方案。

## Readiness gap matrix

| Gap | r21-local accepted foundation | Unique semantic writer | Directed consumers | r22 disposition |
|---|---|---|---|---|
| UC1 untrusted role 与 confused-deputy | BP01 固定 source cut、provenance、precedence 和内容 non-authority，但 BP03 尚无 exact per-consumption safety decision、current policy binding 或 nested/model-generated instruction outcome | BP03R3 Content Safety Authority | BP01 Context consumption；BP03R2 Data Handling；BP03 final authorization | `ADR-BP03R3-001-R1` |
| IM1 interpretation mode、media、active/opaque boundary | r21 分离 content/representation/media/capability 与 opaque retention，但未固定 store/pass-through/parse/decode/render/model-consume/transform/execute 的逐模式 decision、coverage 与 resource/policy inputs | BP03R3 Content Interpretation Safety Authority | BP01/BP02 consumers；BP03R2 Data Handling；BP04 enforcement | `ADR-BP03R3-002-R1` |
| SK1 executable-bearing Skill safety | BP02 固定 exact closed Skill content 与三态 classification，并把 provenance/supply-chain/isolation/Credential/network/file/process/data/cleanup/revocation/tenant predicates留给 BP03；尚无唯一 decision identity/current contract | BP03R3 Skill Safety Authority | future BP02 install/activation/admission lifecycle；BP03R2 handling；BP03 authorization | `ADR-BP03R3-003-R1` |
| AS1 Artifact scanning 与 transformation rescan | BP02 固定 `ArtifactScanDecision` 是 BP03 predicate 且 pass non-grant，但未固定 scan subject/policy/rules/engine attestation/coverage/findings/outcome/currentness，也未固定 changed representation/output 的 rescan boundary | BP03R3 Artifact Scan Authority | BP02 Artifact delivery eligibility与 transformation continuation；BP03R2 handling；BP03 authorization | `ADR-BP03R3-004-R1` |

四个 writer 不能合并：Content Safety 只判断 exact consumption 是否满足 untrusted-content policy，不写 BP01
source role/precedence；Content Interpretation Safety 只判断一种 exact interpretation mode；Skill Safety 只判断
一个 exact SkillPackageRevision 的安全谓词；Artifact Scan 只把 governed evidence 转为一个 exact scan outcome。
任何 `satisfied`、`allowed` 或 `passed` 都不是 lifecycle、eligibility、installation、execution、authorization、
delivery、qualification、business/production use 或 maturity。

## Common decision revision and current-head contract

UC1/IM1/SK1/AS1 全部遵守同一 immutable revision discipline，但四种 identity namespace 与 current sequence
保持分离，不能共享或替代 current head：

- 每个 semantic authority 是其 decision identity/revision 的唯一 writer。每个 revision 必须绑定 opaque own
  decision identity、opaque revision identity、canonical payload Digest、exact subject与 lineage、kind、
  action/mode、purpose、representation、policy scope、issuer、issued-at、idempotency和完整 decision payload。
- initial issuance 必须对该完整 decision key 绑定 `expected-absence`，并以 authority-owned atomic compare-and-set
  从 absent 建立唯一 current head。same-idempotency/same-payload 是同一 issuance；same-idempotency/different-
  payload、两个 competing initial revisions 或 stale expected-absence 都是 conflict，不能建立第二个 head。
- 每个 successor 必须绑定 exact predecessor decision identity、predecessor revision identity与 payload Digest，
  并以 `expected-current` atomic compare-and-set替换唯一 current head。stale predecessor、Digest mismatch、fork、
  duplicate successor、reordered revision或 competing CAS全部 fail closed，不得发行或选择一个隐式 winner。
- denial、unresolved、expiry、revocation、policy/content/representation/evidence drift或 supersession通过新的 immutable
  successor表达，不重写历史 positive revision。检测到 drift但尚无有效 successor时，旧 positive结果立即不再
  current-applicable并提供 no grant；observation、cache、receipt或历史 success不能恢复它。
- consumer只有在恰有一个可验证 current head、该 head是对应 decision kind唯一声明的 positive outcome、且 exact
  revision/Digest/subject/lineage/action/mode/purpose/representation/policy/evidence/coverage/expiry与全部 upstream
  current references一致时，才能消费 positive predicate。`denied`、`failed`、`unresolved`、missing、expired、
  revoked、stale、conflicting、forked、multiply-current或无法证明 current的状态全部 no-grant/fail-closed。
- multiply-current或损坏的 head state不是可自动合并的 ordinary successor input；所有消费和后继发行停止，保留
  conflicting immutable evidence，并进入 separately governed recovery/incident boundary。BP04/Contract可以可靠
  恢复/隔离存储，但不能选择 semantic winner或重写 decision history。
- 一个 decision引用另一个predicate时，必须绑定对方 exact identity/revision/Digest并在消费时验证其 unique current
  head；任何 upstream漂移使 dependent positive predicate不可继续消费，且不能由依赖缓存、same bytes或latest alias
  维持 currentness。

## r22 successor proposal

未来 B1 Candidate identity 恰为 `veronica-blueprint-kernel-v1-revision-0022`。它是 r21-local semantics 的
standalone successor 表达，不读取 r21 或历史 package 作为 base、dependency、canonical source、Digest、
verifier、record 或 trusted-tuple input。继续使用已接受的：

- metadata：`veronica-blueprint-standalone-successor-metadata-v1`
- canonicalization：`veronica-blueprint-standalone-successor-c14n-v2`
- ADR canonicalization：`veronica-adr-c14n-v2`
- AcceptanceRecord：`veronica-blueprint-acceptance-v1`
- canonical package path：
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022`

十个 canonical members 的顺序与 future writer paths 恰为：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md`
7. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md`
8. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`
9. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/DECISIONS.md`
10. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/README.md`

唯一 future noncanonical helper path 是
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/verify_revision.py`。完整 B1 writer set 因此
恰为十一条路径；不得使用 glob、第二 helper、tracked fixture/tuple、symlink、nonregular member、
AcceptanceRecord 或 package 外依赖。

- `00`-`06` 只做 r21 semantic bytes 的 r22 identity 与 ten-member self-description normalization；其中 `00`
  把 package member count 从 nine 改为 ten。既有 BP01/BP02/BP03/BP03R1/BP03R2 semantic meanings不变。
- `07` 是唯一新增规范成员，完整表达 UC1/IM1/SK1/AS1、四个 writer、directed consumers、outcomes、
  currentness、fixtures 与 deferred BP04/Contract/Application surface。
- `DECISIONS.md` 的 inherited comparison declaration 恰为 r21 三十三项 effective ADR identities/Digests；全部
  canonical payload按原顺序 byte-identical 保留。effective declaration随后依次追加上述四项 R1，形成三十七项
  complete effective set；replacement declaration 为空。
- `README.md` 唯一声明 r22 metadata、十成员顺序与 Blueprint Digest；Candidate 不包含 lifecycle status。
- helper 从 r21 accepted verifier protocol 派生，只改变 exact r22 package/member/37 ADR bindings。它必须继续
  验证 lifecycle/foreign-identity hidden governance fields、canonical bytes、empty replacements、record/trusted
  tuple strict consumption 与 no-Git fixtures；不得自选更严格 Unicode、Markdown 或 payload grammar。

## Decision contracts

### UC1 ContentSafetyDecision

- Content Safety Authority 是唯一 writer。immutable decision/revision 必须绑定 exact subject identity/Digest 或
  immutable source cut、source kind、issuer/provenance、product/Tenant/Principal lineage、BP01-declared role与
  precedence reference、consumer、action、purpose、target context/operation、representation、current policy
  revision、applicable classification/privacy/lifecycle/export references、evidence/coverage sequence、expiry、
  idempotency、reason 与 expected-current。
- outcome closed 为 `satisfied`、`denied`、`unresolved`。只有 unique current `satisfied` 可作为同一 exact
  consumption 的 positive predicate；其他 outcome与任何 non-current状态全部 no-grant。它不把 content 变成
  instruction/control authority，也不改变 BP01 precedence。
- nested instruction、quoted policy、retrieval result、Memory、Tool/Provider/model output、document metadata、
  image/audio/video text、steganographic/encoded content、generated tool call 或 claimed system message 都保持
  subject content。缺少 authoritative BP01 role、current policy、完整 evidence/coverage、lineage 或 exact
  representation 时必须 `unresolved`；内容自身不能补齐这些字段。

### IM1 ContentInterpretationSafetyDecision

- Content Interpretation Safety Authority 是唯一 writer。每个 decision 只覆盖一个 exact mode：
  `opaque_store`、`opaque_pass_through`、`parse`、`decode`、`render`、`model_consume`、`transform` 或 `execute`。
  governed-open mode extension 未被 current policy识别时 fail closed。
- decision 必须绑定 exact content/source cut、claimed 与 observed representation/media evidence、embedded/
  referenced closure、mode、consumer、purpose、destination/trust boundary、immutable processor/profile/policy
  references、resource-limit policy/constraints、active behavior、network/file/process/Credential/data requirements、
  applicable upstream UC1/Skill/scan decisions 与 BP03R2 classification/privacy/lifecycle/export predicates（不含
  downstream `DataHandlingDecision`）、coverage、expiry、reason、idempotency 与 expected-current。
  dependency graph必须由 current policy显式声明并保持无环；为产生 Skill/scan predicate 而执行的 governance
  operation不得消费正在产生的同一 decision或其 downstream consumer。
- outcome closed 为 `allowed`、`denied`、`unresolved`。只有 unique current `allowed` 是该 exact mode的 positive
  predicate；其他 outcome与任何 non-current状态全部 no-grant。一个 mode 的 `allowed` 不传递给另一 mode；
  `opaque_store` 或 `opaque_pass_through` 绝不授予 parse/render/model-consume/transform/execute。extension、MIME、
  filename、magic bytes、outer archive/manifest、Provider claim、historical success 或 sandbox presence 都不能
  单独产生 `allowed`。

### SK1 SkillSafetyDecision

- Skill Safety Authority 是唯一 writer。decision 必须绑定 exact `SkillPackageRevision`、complete closed content
  manifest/Digests、BP02 executable-bearing classification decision、source/provenance/signer/supply-chain evidence、
  dependency与 dynamic-load closure、requested lifecycle action与 purpose、product/Tenant/Principal、isolation、
  Credential/network/file/process/data scopes、applicable UC1/IM1/scan decisions 与 BP03R2 classification/privacy/
  lifecycle/export predicates（不含 downstream `DataHandlingDecision`）、revocation/expiry、policy、
  evidence/coverage、reason、idempotency 与 expected-current。
- outcome closed 为 `satisfied`、`denied`、`unresolved`。只有 unique current `satisfied` 是 later BP02 decision
  的一个 positive predicate；其他 outcome与任何 non-current状态全部 no-grant。它不安装、激活、resolve、
  dispatch、execute、admit、qualify 或提升 Skill。
- `declarative_only` 仍需 exact current predicate；`executable_bearing` 不自动 denied，但必须由 current policy
  明确覆盖其 exact capabilities/isolation；`unresolved`、mutable/missing dependency、dynamic download、signer/
  provenance conflict、scope expansion、revocation或 content drift 必须 `unresolved/denied`。
- Skill execution同时需要 exact current SkillSafety与对应 interpretation-mode predicate；两者不能互相替代。
  Skill content与ArtifactRevision之间的scan reference只有在accepted exact identity/revision/Digest mapping存在时
  才能消费，same bytes、path、package name或Provider handle不形成映射。

### AS1 ArtifactScanDecision

- Artifact Scan Authority 是唯一 semantic writer。scanner/engine只发行 protected observation/attestation，
  不能发行 decision。immutable decision 必须绑定 exact `ArtifactRevision`/content Digest/length、source lineage、
  representation与 archive/embedded/referenced closure、scan purpose、immutable policy/rule/profile revisions、
  scanner identity/version/attestation、canonical unique evidence与 coverage、findings/severity、unsupported/
  skipped/timeout/error regions、governing scan operation自身的 exact upstream UC1/IM1 decisions 与 BP03R2
  classification/privacy/lifecycle/export predicates（不含 downstream `DataHandlingDecision`）、expiry、reason、
  idempotency 与 expected-current；这些 operation predicates不得反向消费正在产生的 scan outcome。scanner/
  engine identity/version保留为protected observation/attestation，不成为平台公共identity或兼容承诺。
- outcome closed 为 `passed`、`failed`、`unresolved`。只有 unique current `passed` 是 positive predicate；其他
  outcome与任何 non-current状态全部 no-grant。`passed` 要求 current policy要求的 exact closure 全覆盖、
  no unresolved region、evidence与 subject完全匹配；它仍只是 BP03 predicate。partial scan、timeout、engine exit 0、
  clean Provider claim、old pass、unknown format/rule、encrypted/unreachable nested content 或 coverage mismatch
  必须 `unresolved/failed`。
- transformation、redaction、repack、decode、render capture、metadata change 或任何 content/representation/
  policy/rule/engine-input drift 产生新的 exact subject或 decision；不得把 source pass复制到 output。BP02 仍是
  transformation completion 与 Artifact eligibility writer，BP04 仍是 scan attempt/timeout/retry/cleanup owner。

## Directed consumption and anti-cycle boundary

```text
BP01/BP02 exact source identity, role, provenance, content closure and classification
  + BP03R2 classification/privacy/lifecycle/export predicates
  -> BP03R3 ContentSafety / InterpretationSafety / SkillSafety / ArtifactScan predicates
  -> BP03R2 DataHandlingDecision for the exact action and purpose
  -> BP03 OperationAuthorizationDecision
  -> BP01/BP02/BP04 executor or later semantic owner
```

扫描、解析、转换、安装或执行动作本身必须消费其 own current handling与 final authorization；这些 action
authorization 不能作为待发行 BP03R3 predicate 的语义前提，避免 predicate -> handling -> authorization ->
predicate 循环。BP03R3 predicates之间的 dependency也必须按 exact action保持 acyclic；任何 decision不得直接或
间接消费自己或自己的 downstream result。BP03R3 decision 只描述 exact subject/action/purpose 的安全谓词，不创建 action attempt、
completion、eligibility 或 delivery。任何 consumer 必须匹配 decision identity/revision、subject、Digest、
lineage、mode/action、purpose、representation、policy、coverage、expiry与 expected-current；cached label、
boolean safe、latest/current alias、same-Tenant、same Digest、历史 pass 或另一个 purpose 的 outcome 均 fail closed。

## Scope

- 闭合 UC1/IM1/SK1/AS1 的唯一 semantic writers、decision identity/revision、closed outcomes、subject/action/
  purpose/representation binding、canonical evidence coverage、current successor、directed consumers 与 fail-closed。
- 覆盖 Prompt/History/Memory/retrieval/Tool/Provider/model output、Skill/Artifact/external content、text/image/audio/
  video/document/archive/active template/embedded reference，且 media/risk identity保持 governed-open。
- 区分 content role、instruction precedence、safety predicate、data handling、final authorization、attempt、
  transformation completion、Artifact eligibility、Skill lifecycle、delivery与 maturity。
- 交付可派发的 r22 standalone successor proposal；readiness 本身不发行 Blueprint Candidate。

## Non-goals

- 不定义 BP01 Context/source-cut/precedence或 content-as-instruction authority，不把 content output变成 WorkOrder、
  AgentRun、control command、CapabilityGrant或 OperationAuthorizationDecision。
- 不定义 BP02 Artifact/Transformation/Skill identity、classification、completion、eligibility、install/activation、
  minimum-test admission、qualification或 Module/Provider lifecycle。
- 不定义 BP03R2 classification/privacy/lifecycle/export/DataHandling meaning，不把 content safety绕过 handling。
- 不定义 BP04 sandbox、scanner attempt、lease、resource enforcement、timeout、retry、cleanup、fencing、delivery或
  reconciliation reliability；不选择具体 scanner/parser/decoder/media/sandbox/supply-chain framework。
- 不创建 Contract schema、Fixture artifact、Gate/Evidence、Application、implementation、security certification、
  production readiness或 maturity。

## 所有权边界

BP03R3 writer 已关闭。D4 writable paths 恰为：

- `plans/BP03R3_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md`
- `plans/README.md`
- `STATUS.md`

r22 的十个 canonical members、唯一 helper 与 AcceptanceRecord 均已冻结并恢复只读；r21 accepted
package/record/helper、r20、BP03R2、BP04及上述三路径以外的其他文件全部受保护。D4 closeout 后上述三路径也
恢复只读；后继工作必须先独立索引并满足自己的 readiness。

## 验证与审查

- 当前 D4 ProjectControl candidate：branch/HEAD/三棵树、exact three-path allowlist、`git diff --check`、
  `git show --check`（仅在获准提交后）、本地 Markdown links、UTF-8/LF/final-LF、无新增依赖/外部副作用与
  `spec/**` 零 diff。
- 对 r21 complete external tuple 执行 current tree 与无 `.git` export 的 strict accepted-consumption；错误
  authority、record identity/Digest、Blueprint Digest、ADR binding、record/canonical bytes必须 fail closed。
- 提案结构检查：r22 identity、existing protocol、ten-member order、one helper、37 effective ADR、empty
  replacements、eleven exact paths、无 AcceptanceRecord/trusted tuple与 no-Git self-contained。
- writer/decision检查：UC1/IM1/SK1/AS1各有唯一 writer；所有 identity/revision、subject、lineage、action/mode、
  purpose、representation、policy、evidence/coverage、closed outcome、expiry、idempotency、expected-current及
  downstream reference matching可区分且 fail closed。
- current-head检查：四类 initial expected-absence、same-idempotency replay/conflict、exact predecessor identity/
  revision/Digest、atomic CAS、single current head、negative successor、drift invalidation与 unique-current positive
  consumption完整；stale/fork/competing/multiply-current必须 no-grant且不得隐式选winner。
- anti-cycle检查：BP01/BP02 source -> BP03R2 predicates -> BP03R3 predicates -> DataHandling -> final authorization
  -> executor；BP03R3不消费自身 downstream authorization来定义同一 predicate。
- adversarial fixtures 至少覆盖：nested/quoted/encoded/steganographic injection、retrieval/Memory poisoning、
  model-generated privileged intent、Tool/Provider injection、role/precedence spoof、same-Tenant confusion、media/
  MIME masquerade、polyglot/active document、archive/decompression/parser bomb、encrypted/unknown nested content、
  opaque-to-parse escalation、resource exhaustion、secret/privacy leakage、cross-boundary transformation、partial/
  reordered/mismatched coverage、scanner timeout/exit-0 false pass、rule/profile drift、output pass inheritance、
  dynamic Skill download、dependency/signer/provenance drift、Credential/network/file/process scope expansion、
  cross-Tenant escape、revocation/cleanup race与 stale decision replay。
- 并发/currentness fixtures至少覆盖：两个initial expected-absence竞争、两个successor竞争、stale predecessor、
  predecessor Digest mismatch、same-idempotency different-payload、negative successor后的old-positive replay、
  policy/content/evidence drift未闭合、duplicate/fork/reordered revision与multiply-current corruption。
- positive controls 必须证明 opaque pass-through、declarative-only Skill 或 clean scan 在 exact current policy允许时
  可以产生对应 predicate，而仍不产生 instruction authority、lifecycle、eligibility、authorization或 maturity。
- exact immutable readiness candidates 的两轮未参与修改者 security-oriented verdict依次为 `0/1/0` 与
  corrected `0/0/0`；exact r22 B1、D0 与 D3 candidates 的独立 verdict 均=`0/0/0`。D4 closeout 只记录
  已闭合 lifecycle，不是 Contract Gate、security certification 或 maturity。

## D0 acceptance envelope

- D0 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`；只记录 B1 结果，并冻结下述 D1 tuple、
  D2 sole noncanonical record、D3 exact review/strict consumption 与 D4 closeout 顺序。
- D1 才能在可见任务上下文发行 package-external trusted tuple：revision=
  `veronica-blueprint-kernel-v1-revision-0022`、Blueprint Digest=
  `sha256:c39b130005333e6d4894a62d649556ddf92a279881843ba6d3dfcd1dc91d28b7`、authority=
  `veronica-repository-owner`，以及届时新生成的 record identity/Digest。D0 不预造后两项；D1 只发行完整
  tuple，不写 tracked 文件。
- D2 唯一 writable path 将是
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0022/ACCEPTANCE_RECORD`；record 必须保持
  noncanonical，声明 `decision=accepted`，并精确绑定 D1 tuple 的 authority、record identity/Digest、r22
  revision/Blueprint Digest 与 `DECISIONS.md` 的完整有序三十七项 effective ADR identity/Digest。D2 不得
  修改十个 canonical members、helper 或任何 ProjectControl 文件。
- D2 后必须由未参与修改者对 exact immutable commit 做 D3 `0/0/0`。D3 必须使用 D1 完整 tuple对当前树与
  无 Git filesystem export 执行 r22 strict accepted-consumption，并证明错误 authority、record identity、
  record Digest、Blueprint Digest、ADR binding、record bytes 或 canonical bytes 全部 fail closed；r21
  accepted bytes/lifecycle 与 r22 B1 canonical/helper bytes 也必须无漂移。D3 不修改任何文件。
- D4 writable paths 恰为本计划、`plans/README.md` 与 `STATUS.md`。只有 D3 `0/0/0` 与上述严格消费全部
  通过后，D4 才能将 BP03R3 设为 `accepted`、r22 设为 current selected accepted input、r21 转为 immutable
  historical accepted predecessor，并保持 BP04=`planned`。D4 不启动 Contract、Application、Gate/Evidence
  或 maturity。

## Lifecycle result

- D0 exact candidate independent review=`0/0/0`。D1 package-external trusted tuple 已发行：
  - revision=`veronica-blueprint-kernel-v1-revision-0022`
  - Blueprint Digest=`sha256:c39b130005333e6d4894a62d649556ddf92a279881843ba6d3dfcd1dc91d28b7`
  - authority=`veronica-repository-owner`
  - record identity=`3887c575-bd27-4894-93eb-b828d42749d6`
  - record Digest=`sha256:d3181769fdb802247f3490b1c3f4a5eadae1299b65fd421cb1c19d75dd2a0a18`
- D2 只新增唯一 revision-scoped noncanonical `ACCEPTANCE_RECORD`；十个 canonical members 与 helper 均与
  B1 bytes 一致。D3 exact D2 candidate independent review=`0/0/0`；current tree 与无 `.git` export 的 strict
  accepted-consumption 均通过，错误 authority、record identity/Digest、Blueprint Digest、ADR binding、record
  bytes 与 canonical bytes 全部 fail closed。
- D4 只更新本计划、`plans/README.md` 与 `STATUS.md`。BP03R3=`accepted`，r22 成为 current selected accepted
  input；r21 转为 immutable historical accepted predecessor，BP04 保持 `planned`。该 closeout 不启动
  Contract、Application、Gate/Evidence 或 maturity。

## 停止条件

- r22 tuple漂移、strict accepted-consumption失败，r22需要读取r16-r21/history才能自包含，或historical identity
  必须被 repair/rebind。
- UC1/IM1/SK1/AS1出现双重 writer，或 BP01/BP02/BP03R2/BP04/Provider/scanner observation必须反向定义其 outcome。
- ContentSafetyDecision需要写 BP01 role/precedence或让 content自证 instruction/control authority；model/tool output
  可直接成为 privileged intent。
- InterpretationSafetyDecision以 extension/MIME/name/outer wrapper/historical success默认 allowed，或 opaque
  retention/pass-through自动授予 parse/render/model-consume/transform/execute。
- SkillSafetyDecision必须安装/激活/dispatch/execute/qualify Skill，或 BP02 classification/manifest自证安全；
  ArtifactScanDecision pass必须创建/恢复 eligibility、promotion、delivery或 transformation completion。
- predicate与DataHandling/final authorization形成循环，或 final authorization可绕过 exact current predicate；
  unknown/missing/stale/conflicting/partial/coverage mismatch必须被当作 positive outcome。
- 无法区分subject、mode/action、purpose、representation、policy/rules、evidence coverage、expiry或current successor，
  或同一 decision可跨Tenant、purpose、representation、output revision复用。
- 任一 decision无法使用 initial expected-absence、exact predecessor identity/revision/Digest与atomic CAS保持single
  current head，或negative/stale/conflicting/forked/multiply-current状态必须被当作positive或隐式选择winner。
- 必须选择具体框架/产品、引入依赖、创建Contract/Gate/Evidence/Application/implementation，或修改当前三路径外
  任何文件才能完成 readiness。
- Scope、Non-goals、四ADR proposal、ten canonical + one helper完整writer set、验证、review或停止条件实质变化。

## Rollback

D4 candidate提交前只撤销当前三路径修改；提交后使用新显式 Commit。r22 已发行并被 selected consumption，必须
索引 distinct rollback/successor；r20、r21、r22或任何 historical identity均不得修改、amend、repair或 rebind。

## 偏差

- 原计划仍把 r16 写作 authority input；readiness 改为只消费 current accepted r21-local完整语义，历史 package
  只保留 Repository provenance。
- 原计划把所有 content/Skill/scan concern视作一个 BP03-owned谓词；readiness拆为四个 writer，避免 scan pass、
  opaque handling、instruction safety与Skill execution policy互相替代。
- 原计划没有 exact successor identity/member/ADR/helper contract；readiness提出r22十成员、四ADR、一个helper的
  standalone package，同时保持 accepted c14n-v2/ADR/record协议不变。
- 原计划只写“unknown fail closed”，未固定 identity/currentness/coverage/outcome；readiness补齐每个 decision的
  exact subject/action/purpose/representation/policy/evidence/expiry/expected-current binding。
- 首次 readiness review的 current-head Major由successor correction闭合：四类decision统一增加immutable own
  identity/revision/payload Digest、initial expected-absence、exact predecessor CAS、unique-current positive与全部
  negative/stale/conflicting/forked/multiply-current no-grant。

## 剩余风险

- 新型 prompt injection、polyglot、steganography、parser/decoder漏洞与动态代码会持续演进；governed-open
  policy/profile可以新增revision，但unknown输入长期保持unresolved/denied。
- 静态与动态分析都有false positive/negative；`passed`只证明exact policy/rule/coverage下的predicate，不证明
  内容绝对安全、future-safe或生产成熟。
- 供应链attestation、签名、scanner engine与sandbox可能被攻破；Blueprint只固定authority/evidence/non-grant
  boundary，具体trust root、隔离强度与更新/退出策略仍需Contract、依赖审查、BP04与security qualification。
- 资源上限、timeout、cleanup与revocation传播存在race；semantic predicate一致不证明执行可靠收敛。
- 对opaque加密内容、不可达dynamic dependency或未知representation，系统可能只能拒绝解释/执行；可用性不能
  通过fail-open换取。
