# BP02R1 Capability scope 与 Provider binding 边界

## 状态

`accepted`。P0 requirement-to-owner audit 与两切片拆分已获 repository owner 接受；BP02R1 只拥有
M1-M3 Capability scope/checkpoint 与必要 Provider/Binding reference boundary，BP02R2 独立拥有
M5-M7 Artifact、transformation 与 Skill content boundary。B0 exact proposal、revision/ADR identities、
canonical member/writer allowlist、validation、reviewer boundary 与 D0-D4 lifecycle 已冻结并完成
ProjectControl self-review；repository owner 已授权在该精确边界内自主推进 writer、本地必要 commits
与未参与修改者独立审查。B1 六成员内容、Digest、transient candidate-integrity/self-test 与提交者第二遍
语义审查已完成，exact candidate 已冻结；第一次 independent review 的唯一 Major 是 ProjectControl
阶段措辞冲突，canonical content 无 finding；修正后的第二轮 independent review 已达到
`0 blocker / 0 major / 0 minor`。D0 review、D1 package-external trusted tuple、D2 AcceptanceRecord、
D3 exact-candidate `0/0/0` review 与 D4 closeout 已闭合；r15 是 current selected accepted input。
BP02R2 进入独立 readiness reconciliation，BP03 保持 `planned`。

## 目标

只闭合 BP03 前置的 Capability Port/Profile 与 `CapabilityScopeRef` 关联、
Discoverability/Resolvability/Dispatchability 非授权 checkpoint，以及 Credential/隔离/数据谓词需要的
最小 Provider definition、ExternalProviderService 与 Binding reference/lifecycle consumer boundary。
本切片不拥有 Artifact、transformation、Skill content、完整 routing、activation、qualification、BP03、
BP04、Contract、Application、Module、TF00、Gate/Evidence 或实现。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- 当前 selected accepted Blueprint input 是 standalone
  `veronica-blueprint-kernel-v1-revision-0015`，其 Blueprint Digest、revision-scoped
  AcceptanceRecord 与 package-external trusted tuple 只按 r15 accepted package 和当前状态记录消费。
- r14 现在是 immutable historical accepted snapshot，不是 r15 的 base、dependency、canonical source、
  Digest/record/trusted tuple/verifier input。
- r14 只接受 Capability Port/Profile identity、compatible evolution 与 classification/non-grant
  boundary；它明确不定义 Provider、Module、Skill、Model、Tool、Artifact、scope、visibility、cache、
  activation、resolution、dispatch、completion、mapping、qualification 或 restricted-test admission。
- [BP03 计划](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) 仅作为 downstream read-only
  consumer requirement：它声明消费 BP02 capability lifecycle、Artifact 核心状态、transformation
  operation/lifecycle/completion、declarative-only/executable-bearing Skill 内容分类，以及
  Promotion/Delivery Eligibility 对 `ArtifactScanDecision` 的单向消费边界。BP03 计划不是 BP02
  architecture authority，不能用其示例字段直接生成 Blueprint 事实。
- r12、r11、r7、revision-0004 与更早 accepted revisions 只保留 immutable historical accepted
  history；r5、r6、r8、r9、r10 与 r13 只保留 immutable unaccepted history。任何历史 package、
  Git、mutable root package、`latest` 或 `current` 都不得成为新 successor 的隐式输入或 trust authority。

## Requirement-to-owner matrix

### Accepted source legend

本矩阵只引用 r14 standalone package 内的 accepted local members；它不读取历史 package 或 Git：

- **U0**：[Architecture baseline](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/00_ARCHITECTURE_BASELINE.md)
  已规定 one-fact/one-writer、identity/scope/eligibility/authorization/applicability 分离，保留
  `CapabilityScopeRef` foundation，并把精确 Capability、Provider、Artifact 与 Skill lifecycle
  分派给 BP02。
- **U1**：[Stable Kernel and fact ownership](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
  已规定 CapabilityInvocation/Attempt、Artifact identity/content 与 delivery-eligibility boundary、
  Artifact Authority，以及 Discoverability/Resolvability/Dispatchability 的 Platform Governance
  admission；精确模型仍由 BP02/BP03/BP04 分别细化。
- **U2**：[Agent execution and context](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)
  已规定 operation-time authorization revalidation、BP01 可产生 Artifact source/promotion request、
  BP02 拥有 Artifact/operation completion，且 BP04 独立拥有 transport delivery/reconciliation。
- **U3**：[Capability identity and classification](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)
  已规定 exact `CapabilityPortProfileRef` identity、compatible evolution 与 classification non-grant，
  并明确 Provider、Artifact、scope、activation、resolution、dispatch、completion、qualification、
  restricted-test admission 与 executable-bearing content 均 deferred。
- **D3**：[BP03 consumer plan](BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) 只提供 downstream
  requirement，不提供 BP02 architecture authority。

### Matrix result

P0 split 已映射为 BP02R1=M1-M3 与 BP02R2=M5-M7。该映射只形成 Repository slice ownership；
它不是 Blueprint identity、Decision Revision、accepted input 或 writer authorization。

| ID | BP03 requirement | Accepted source and exact remaining gap | Unique owner | Timing | P0 disposition | Minimum positive/negative acceptance and stop boundary |
|---|---|---|---|---|---|---|
| M1 | Capability scope binding | U0 已保留 `CapabilityScopeRef`，U3 又明确 classification 与 scope 正交；缺少的是 exact Port/Profile、scope lineage 与 lifecycle checkpoint 的受治理关联，而不是新建第二套 scope identity | BP02 细化 Capability Governance；BP03 只拥有安全/authorization predicates | BP03 前必需 | **retain U0 + refine in S-A** | Positive：exact same-lineage Port/Profile 与 scope reference 可被谓词消费但不授予资格；Negative：missing/stale/cross-lineage、classification 或 visibility 推导 scope 必须拒绝。若需改写 U0 scope meaning，停止并返回 BP00 owner |
| M2 | Discoverability/Resolvability/Dispatchability 与 capability lifecycle | U1 已将三 checkpoint 纳入 Platform Governance 并要求 BP02 提供 Profile-specific matrix；U3 只提供 identity/classification 且明确未定义三个 checkpoint | BP02 Capability Governance Authority；最终 operation authorization 继续由 BP01/BP03 accepted boundary 消费 | BP03 前必需最小非授权骨架；实际安全谓词由 BP03 后续提供 | **new S-A** | Positive：每个 checkpoint 使用 exact current inputs 且互不推导；Negative：存在、安装、分类、历史成功或缓存观察不得直接产生下游 checkpoint。若必须先定义 BP03 policy 才能表达 owner/input slot，仅冻结有向消费接口，不伪造 policy outcome |
| M3 | Provider definition、ExternalProviderService 与 Binding reference | U0 把 generic Provider 降为 prose，并要求未来 exact definition/binding/instance/external-service ref；U1 只保留 external-service projection governance；U3 明确 Provider/Binding deferred | BP02 owns normalized Provider/Binding identity and lifecycle；BP03 owns Credential、trust、isolation 与 data predicates；BP04 owns lease/migration reliability | BP03 前需要 identity/reference、current/revoked binding 与 predicate consumption boundary；正式 activation 不需要 | **new S-A** | Positive：exact Veronica-owned reference 可绑定一个 current lifecycle input与 BP03 predicate；Negative：Provider 私有 ID、SDK object、Endpoint、Credential 存在或旧成功不能成为平台 identity/eligibility。若需定义 Credential 内容或 lease/migration 收敛，分别停止并交 BP03/BP04 |
| M4 | Offering、Model/Tool selection、fallback 与 routing | U2 只确认 BP02 是 selection/fallback result owner；U3 未定义 offering/routing。D3 只需对 Provider/Tool/Model input/output 施加安全和数据谓词，不需要先固定完整路由状态机 | BP02 | 完整语义不阻塞 BP03；S-A 只允许保留 M3 所需稳定 reference seam | **defer full routing** | Positive：BP03 可对 exact opaque governed target/reference 施加谓词；Negative：不得从模型名、Endpoint、媒体类型或 Provider observation 推导 offering compatibility/selection。若 BP03 确实需要完整 routing 才能定义谓词，停止并另行索引，不扩张 S-A |
| M5 | Artifact identity、content lineage、核心状态与 Promotion/Delivery Eligibility | U0/U1 已固定 content identity 与 delivery eligibility 分离及 Artifact Authority；U2 允许 BP01 产生 source/request，但未定义 exact BP02 lifecycle；U3 明确 Artifact deferred | BP02 Artifact Authority；BP03 only supplies `ArtifactScanDecision`/data predicates；BP04 owns physical delivery reliability | BP03 前必需 exact subject/ref、状态 owner 与 predicate input seam | **new S-B** | Positive：staged bytes/Digest、source lineage、eligibility decision 与 delivery observation 分离；Negative：object existence、scan pass、request、callback 或 policy observation不能直接完成 promotion/delivery。若 BP03 必须创建 BP02 state 或 BP02 必须决定 scan policy，停止 |
| M6 | Transformation operation/lifecycle/completion | U2 区分 selection/projection/transformation并要求 side effect 重验授权，也把 capability completion 分派给 BP02；U3 未定义 transformation/completion；D3 明确只提供 authorization/data-safety/trust predicates | BP02 owns semantic operation/lifecycle/completion；BP03 owns predicate；BP04 owns attempt/delivery/reconciliation | BP03 前必需 operation subject、input/output lineage、predicate seam 与 completion owner | **new S-B** | Positive：exact source/target references、authorized predicate inputs 与 BP02 completion decision 可区分；Negative：parser/decoder/model/Provider output、partial result、timeout 或安全观察不能自行创建/重排/完成 operation。若必须定义 retry/unknown transport convergence，停止并交 BP04 |
| M7 | declarative-only / executable-bearing Skill content classification | U0 已把 Skill content lifecycle 分派 BP02、executable-content security predicates 分派 BP03；U3 明确 Skill identity/lifecycle/executable-bearing content 未定义；D3 必须按该分类建立安全 Fixture | BP02 owns content identity/classification；BP03 owns executable-content trust/isolation/data/credential predicates | BP03 前必需最小内容分类与 unknown fail-closed；安装/执行资格不需要 | **new S-B** | Positive：exact immutable content revision 有显式分类且可被 BP03 谓词引用；Negative：名称、扩展名、manifest 声明、Importer Module 或历史执行不能证明 declarative-only，unknown/conflict/masquerade fail closed。若分类同时授予 install/execute，停止 |
| M8 | minimum-test admission、installation、activation、qualification、formal Module governance | U3 明确 classification 不授予这些结果，并把 minimum-test admission 留给 distinct future decision；D3 负责其安全前置谓词 | BP02 owns later lifecycle/qualification meaning and consumes accepted BP03 predicates；BP05 只拥有 Witness/freeze；Contract 只编码届时 accepted meaning | **BP03 后**；不能作为 BP03 前置形成循环 | **defer** | Positive：未来决定显式消费 exact BP03 predicate；Negative：`experimental`、`target_public_candidate`、安全扫描或组件测试均不授予执行/正式资格。若 S-A/S-B 需要预判 BP03 predicate outcome，停止 |
| M9 | callback/poll/reconciliation、delivery ordering、resource convergence、Provider migration | U2 已明确归 BP04；D3 不拥有这些可靠性语义 | BP04 | BP04 阶段 | **exclude** | 任何将 timeout、receipt、callback、poll 或 delivery observation 写成 BP02 semantic completion/eligibility authority 的提案都停止；S-B 只定义 semantic owner/input seam |
| M10 | identifier encoding、Schema、CAS representation、Fixture/Manifest/Conformance 和 implementation | U0-U3 只给出 Blueprint meaning/obligations，均未授权机器编码或实现 | future Contract/Application | Blueprint 全部接受后 | **defer** | 若 S-A/S-B 必须选择数据库、工作流、SDK、wire format、Schema 或实现才能成立，停止；Blueprint 只规定 framework-neutral meaning 与验收义务 |

### Accepted split decision

P0 拒绝将 M1-M7 合并为一个 Blueprint successor，原因不是它们属于不同 BP owner，而是其事实链、
失败模型、consumer 与独立审查重点不同：

1. **BP02R1：Capability scope/checkpoint 与必要 Provider/Binding reference boundary**，只覆盖 M1-M3，
   并为 M4 保留 opaque governed reference seam；不形成 routing、activation、qualification 或 BP04 lease。
2. **BP02R2：Artifact、transformation 与 Skill content boundary**，只覆盖 M5-M7；它可以消费 BP02R1 已接受的
   exact Capability/Provider references，但不形成 minimum-test admission、formal Module governance 或
   BP04 delivery reliability。

BP02R1 应先于 BP02R2：Artifact/transformation operation 可能需要绑定 exact Capability/Provider
references，反向顺序会迫使 BP02R2 临时发明这些 identity seam。两个 slices 已独立索引，并必须分别
reviewed and accepted as standalone successors；BP02R1 acceptance 不启动 BP02R2，二者也都不启动 BP03。

M4 与 M8-M10 保持 deferred/excluded，M5-M7 只属于 BP02R2；不得为“完成 BP02R1”而回填。
Repository owner 对拆分的接受不签发任何 Blueprint identity、candidate、acceptance 或 writer authority。

## B0 exact successor proposal

### Proposed identities and representation

- Proposed BlueprintRevision：`veronica-blueprint-kernel-v1-revision-0015`。
- Physical representation：`standalone_snapshot`，继续使用已经 accepted 的
  `veronica-blueprint-standalone-successor-metadata-v1` 与
  `veronica-blueprint-standalone-successor-c14n-v2`，不修改或重新发行该协议。
- Proposed Decision Revisions：
  - `ADR-BP02-003-R1`：Capability scope binding and non-grant lifecycle checkpoints；只拥有 M1-M2。
  - `ADR-BP02-004-R1`：Provider definition external service and binding reference boundary；只拥有 M3。
- r15 是完整 standalone successor；r14 不是 base、dependency、canonical source、Digest/record/trusted
  tuple/verifier input。保留的 r14 architecture/ADR semantics 必须在 r15-local members 中自包含表达；
  historical package 只能用于 writer 前人工对账，不能进入 candidate validation。

### Exact canonical member and writer allowlist

B1 只允许创建下列六个 r15-local canonical members；顺序也是 proposed canonical member order：

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/DECISIONS.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/README.md`

B1 不创建 verifier、fixture、AcceptanceRecord、trusted tuple 或任何其他 canonical/noncanonical path。
`STATUS.md`、`plans/README.md`、本计划和 BP02R2 只在 B1 前后记录 ProjectControl state，不进入 r15
canonical bytes、identity、acceptance 或 trust。

### Exact semantic acceptance boundary

`ADR-BP02-003-R1` 与 r15 member 必须共同固定：

- `CapabilityScopeRef` 继续只表达 ownership/visibility/activation target lineage，不授予 eligibility、
  authorization 或 checkpoint outcome；本 revision 不改写 BP00 meaning。
- 一个 governed Port/Profile surface 只通过 exact `CapabilityPortProfileRef` 与一个 exact scope reference
  建立显式 binding；missing、stale、cross-lineage、conflicting、wildcard、Provider-derived 或
  classification-derived binding fail closed。
- Discoverability、Resolvability、Dispatchability 是三个有向、相互不可推导的 checkpoint result；每个
  result 绑定 exact Port/Profile、scope、applicable current input revisions、decision identity、reason 与
  expected-current/absence boundary。classification、presence、visibility、installation、历史成功、缓存
  或前一 checkpoint 不自动产生后一 checkpoint。
- checkpoint 只形成 BP02 lifecycle/governance result，不替代 BP01/BP03 final operation authorization、
  Credential、budget/capacity、BP04 dispatch attempt 或任何 qualification/maturity。
- BP03 predicates 只作为以后 accepted exact input slot；r15 不发行安全 policy outcome，不用 unknown
  predicate 推导 allow，且不因 predicate 尚未定义而伪造 current eligibility。

`ADR-BP02-004-R1` 与 r15 member 必须共同固定：

- 分离 Veronica-owned ProviderDefinition、ExternalProviderServiceRef 与 ProviderBindingRef；一个 definition
  不是 external service，一个 binding 不是 Provider 私有 instance/session/endpoint/credential identity。
- Binding 关联 exact Provider definition、external service、Capability Port/Profile、scope 与 immutable
  configuration revision references；current/revoked lifecycle observation 必须由 BP02-owned decision/ref
  表达，不能从进程存在、SDK object、Endpoint、Credential、缓存、调用成功或 Provider callback 推导。
- BP03 独立拥有 Credential、trust、isolation、data 与 authorization predicates；BP04 独立拥有 lease、
  heartbeat、migration、attempt/reconciliation 和 operational convergence。r15 只冻结有向 consumer seam。
- r15 不定义完整 offering、Model/Tool selection/routing/fallback、installation/activation、minimum-test
  admission、qualification、formal Module governance 或 PublicExtensionPort status。
- Framework/Provider private identifiers 只能是 protected observations；unknown/stale/revoked/conflicting
  binding、cross-scope/cross-lineage substitution 与 private-ID-as-platform-ID 全部 fail closed。

### Exact effective ADR sequence

r15 `DECISIONS.md` 必须 locally carry r14 的完整十八项 effective ADR payloads，顺序保持：
`ADR-BP00-001-R2` 至 `ADR-BP00-007-R2`、`ADR-BP00-008-R4`、`ADR-BP01-001-R1` 至
`ADR-BP01-008-R1`、`ADR-BP02-001-R1`、`ADR-BP02-002-R1`，随后只追加
`ADR-BP02-003-R1`、`ADR-BP02-004-R1`。replacement declaration 为空。所有 payload 从 r15-local
bytes 解析；不得读取 r14。复用的 Decision Revision payload 必须保持其 canonical payload bytes 不变；
r15 package-level self-description 不能改写 payload 内的历史陈述。

### Validation closure

- `git diff --check`、exact changed paths、local Markdown links、UTF-8/LF/final-LF、无 symlink/nonregular
  canonical member、无 staged/unrelated drift。
- transient standalone validator 只消费 explicit
  `(revision_id=...0015, expected_blueprint_digest, export_root)` 和 r15-local bytes；拒绝 Git、history、
  discovery、base、independent package locator、mutable pointer、foreign identity field、unknown metadata、
  extra/missing/reordered member/ADR、path escape、symlink 与 Digest mismatch。
- positive fixtures 覆盖 exact Port/Profile+scope binding、三个 checkpoint 独立决定、exact
  ProviderDefinition/ExternalProviderServiceRef/ProviderBindingRef 关联与 private observation isolation。
- negative fixtures覆盖 missing/stale/cross-lineage/wildcard/inferred scope、checkpoint implication、
  classification/presence/install/history/cache non-grant、Provider private ID/Endpoint/SDK/Credential inference、
  revoked/conflicting binding、BP03/BP04 owner capture、routing/activation/qualification scope creep。
- export copy 在完全不含 `.git`、r14 package、sibling discovery 或 Repository state 的环境中重算相同
  Blueprint/ADR Digests；candidate content integrity 不声称 acceptance。

### Review and D lifecycle

- B1 writer 完成六个 paths 后先执行提交者 adversarial self-review；任何 finding 先回到 plan/candidate
  修正，不能冻结带已知 finding 的 candidate。
- 独立 reviewer 必须审查 exact immutable candidate Commit，覆盖 authority、identity、standalone
  self-containment、Digest/ADR order、scope/non-grant、BP03/BP04 boundary 与 negative fixtures，并给出
  `blocker/major/minor` verdict。任何非零 finding 均 fail closed。
- D0 只在 B1 exact candidate independent review=`0/0/0` 后规划 acceptance envelope；D0 不创建 tuple、
  record 或 acceptance。
- D1 由 repository owner 对 exact revision/Digest/ordered ADR set 发行 package-external trusted tuple。
- D2 创建一个且仅一个 r15 revision-scoped noncanonical `ACCEPTANCE_RECORD`，并用完整 external tuple
  执行 strict accepted-consumption；record 不进入 Blueprint Digest。
- D3 对 exact immutable D2 candidate Commit 做独立 `0/0/0` review；D4 只在 D1-D3 全闭合后同步
  selected input、BP02R1 accepted 与 BP02R2 readiness dependency，不修改 canonical member/record/tuple。

### B0 ProjectControl review result

本次只读自检确认 proposal 与 M1-M3、Non-goals、owner boundary、r14 standalone protocol 和 BP02R2
依赖顺序一致，未发现 blocker/major/minor。根据根规则，低风险 ProjectControl proposal 记录提交者
self-review；该结果不替代 B1/D3 对 exact candidate Commit 的未参与者独立审查。repository owner 已在
当前任务上下文明确授权继续 B1、本地必要 ProjectControl/r15 candidate commits 与未参与修改者
独立审查；仍未授权 push 或外部发布。

## B1 candidate result and freeze

- 六个 r15 canonical members 已严格落在 B1 allowlist；没有 `ACCEPTANCE_RECORD`、tracked verifier、
  fixture、symlink、nonregular member 或第七个 package file。
- Proposed Blueprint Digest 已闭合为
  `sha256:d6eae2c21f1e666292bafb44741182affec123eba5224404558205551c24a38f`。
- `ADR-BP02-003-R1` Digest 为
  `sha256:b1d34334d151bb802bd9cc77ca46a1de8027a340823efd46926ffd8eb1b4cb0d`；
  `ADR-BP02-004-R1` Digest 为
  `sha256:6bf9c348dbc9f0d2b71e677487dd46f5e789aacda73aeff25e4fba8533815f72`。
- transient validator 已验证 exact selected tuple、二十项 local effective ADR bindings 与 candidate
  integrity，并通过 no-Git adversarial self-test；结果只声明 Candidate integrity，不声明 acceptance。
- retained U0/U1/U2 members 除 r15 local self-identity 外与 r14 对应内容一致；十八项 inherited ADR
  payload Digest 全部保持不变。local links、UTF-8/LF/final-LF、trailing whitespace、changed paths 与
  `git diff --check` 已验证。
- 提交者第二遍语义审查覆盖 non-grant、scope/checkpoint separation、Provider private identity
  isolation、BP03/BP04 owner boundary、revocation/drift、unknown fail-closed 和 deferred scope，未发现
  已知 blocker/major/minor。该自检不替代未参与者审查。

repository owner 已明确授权本地 ProjectControl/candidate commits 与未参与修改者独立审查。先分别
冻结 ProjectControl 与 r15 B1 candidate；r15 exact candidate 已冻结。第一次 independent review 对
canonical content 未发现 finding，但因本计划仍保留 P0 阶段的旧 authority/allowlist 措辞给出
`0 blocker / 1 major / 0 minor`。当前只修正 ProjectControl 阶段一致性并重新审查原 exact candidate；
reviewer 必须给出 `0 blocker / 0 major / 0 minor` 后才能进入 D0。任何 finding 都继续 fail closed；在
`0/0/0` 前不得启动 D0、D1、AcceptanceRecord、BP02R2 或 BP03。

## D0 acceptance envelope

r15 exact B1 candidate 已通过第二轮 independent `0 blocker / 0 major / 0 minor` review。其六个
canonical members、Blueprint Digest
`sha256:d6eae2c21f1e666292bafb44741182affec123eba5224404558205551c24a38f`、二十项 ordered effective
ADR bindings 与 empty replacement set 已冻结；该结论仍只证明 Candidate integrity，不发行 acceptance。
D0 冻结时 r14 仍是 current selected accepted input，r15 仍是 unaccepted Candidate；该历史阶段状态已由
下述 D1-D4 closeout 推进，不能解释为当前选择。

D0 的 exact writable paths 只有本计划、`plans/README.md` 与 `STATUS.md`。D0 不修改任何 r15 canonical
byte，不创建 `ACCEPTANCE_RECORD`，不发行 trusted tuple/record identity/Digest，也不启动 BP02R2、BP03、
Contract、Application、Module、Gate/Evidence 或实现。D0 candidate 必须通过未参与修改者对 exact Commit
的 `0/0/0` review 后，repository owner 才能进入下列分离 lifecycle：

- **D1**：由 `veronica-repository-owner` 在 package 外发行 complete trusted tuple，绑定 exact r15
  revision、Blueprint Digest、二十项 ordered ADR set、一个新 AcceptanceRecord identity 与 expected
  record Digest；D1 不写 Repository path。
- **D2**：只创建一个 revision-scoped noncanonical
  `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0015/ACCEPTANCE_RECORD`，并以 D1 tuple 做
  strict accepted-consumption；六个 canonical members 保持 byte-identical。
- **D3**：未参与 D2 writer 的 reviewer 对 exact immutable D2 Commit 做独立 `0/0/0` review，至少覆盖
  one-path change、record canonical Digest、complete tuple、二十项 ordered ADR binding、no-Git strict
  accepted-consumption 与 canonical bytes unchanged。
- **D4**：只在 D1-D3 全闭合后同步本计划、`plans/README.md`、`STATUS.md` 的 current selected accepted
  input、BP02R1=`accepted` 与 BP02R2 readiness dependency；不修改 canonical members、record 或 tuple。

任何 D0 finding、tuple/identity/Digest 漂移、额外 record/path、canonical byte drift 或 strict
accepted-consumption 失败都 fail closed；不得把 review、Git 或 ProjectControl 当作 acceptance authority。

## D1-D4 closeout

D0 exact ProjectControl candidate 的 independent review 为 `0/0/0`。repository owner 随后发行的有效
package-external trusted tuple 是：authority `veronica-repository-owner`、record identity
`66be9f84-a29c-4b45-b9b1-63a27321b5e7`、record Digest
`sha256:8e784a4fc6f183cba28992cbc162ba90e383fc26dc8d6b67d4845005f634669e`。一次未提交的外部预构造因
ADR Digest 抄写错误被 strict validation 拒绝，其 identity/Digest 已废弃且未进入 Repository 或 trust input。

D2 只新增唯一 r15 revision-scoped noncanonical `ACCEPTANCE_RECORD`；strict accepted-consumption 与 no-Git
self-test 均通过，六个 canonical members 和 Blueprint Digest 未改变。D3 对 exact immutable D2 candidate
的 independent verdict 为 `0 blocker / 0 major / 0 minor`。D4 只同步当前 lifecycle/navigation facts：
r15 成为 selected accepted input，r14 保持 immutable historical accepted snapshot，BP02R1=`accepted`，
BP02R2 只进入 readiness reconciliation，BP03 继续 `planned`。这些 Repository 记录和 review 不替代
AcceptanceRecord/package-external tuple，也不形成 Contract、Application、Gate/Evidence 或成熟度结论。

## Scope

### P0：Repository readiness reconciliation

- 已完成 M1-M10 exact requirement-to-owner matrix，区分 BP03 前置、BP03 后置、BP04-owned 与
  Contract/Application-owned concerns。
- 已证明 U0/U1/U2 提供 foundation/owner boundary 但没有提供 M2、M3、M5-M7 所需 BP02 exact
  semantics；这些缺口不能由 BP03 policy、Contract 或 Application 合法补足。
- 已比较单一 successor 与拆分方案；owner 已接受 BP02R1 后接 BP02R2 的 ProjectControl ownership
  mapping。该接受不能作为 dispatch、writer 或 architecture input。
- 在进入 `ready` 前冻结一个且仅一个 successor proposal，列出精确 proposed revision identity、
  canonical member paths、Decision Revision identities、writer allowlist、validation、independent
  reviewer boundary、D0-D4 lifecycle 和 package-external trusted tuple issuance owner。

### BP02R1 后继 Blueprint candidate 的最小语义目标

- 为 BP03 的安全、Credential、隔离和数据谓词提供精确、不可漂移的 Capability 与必要
  Provider/Binding consumer references，同时保持 operation authorization 由其既有 owner 决定。
- 为 exact Port/Profile 与 `CapabilityScopeRef` 关联、三 checkpoint 及 Provider/Binding reference 建立
  有向、非授权 consumer boundary；classification、scope、presence 或历史观察均不得互相推导。
- 对 revoke、stale reference、unknown/missing identity、冲突 owner、缓存观察和历史成功全部保持
  fail closed；任何分类、扫描、策略或 observation 都不能单独扩大 Grant 或形成运行资格。
- 保持 public/framework-facing 语义为 Veronica-owned normalized boundary；不把框架、Provider、SDK、
  存储或工作流引擎私有对象变成 Blueprint 事实或公共兼容承诺。

## Non-goals

- 不在 P0 创建或修改 `spec/blueprint/**`、AcceptanceRecord、trusted tuple、verifier、fixture、
  Contract、Application 或 `modules/`。
- 不一次性完成所有 BP02 deferred concerns；不定义完整 Provider/Module/Skill 安装、启用、发现、
  解析、派发、资格、正式 Module governance、marketplace 或 PublicExtensionPort 激活。
- 不定义 BP02R2 独立拥有的 Artifact、transformation 或 Skill content identity/classification/lifecycle。
- 不选择模型路由、Provider、数据库、Workflow Engine、Object Storage、Sandbox、Policy Engine、
  telemetry backend 或任何 package/SDK 版本。
- 不形成 BP03 安全、Credential、数据分类、retention、deletion、usage settlement 或 authorization
  决定；本切片只提供这些谓词合法消费的 BP02-owned upstream boundary。
- 不形成 BP04 的可靠 delivery、callback/poll/reconciliation、capacity、resource convergence 或
  observability 语义，不执行 future TF00。
- 不创建 Contract Schema、状态机编码、Fixture/Manifest/ConformanceSuite，不声称 Application、
  Gate/Evidence、Kernel Freeze、Evaluation、部署或生产成熟度。

## 阶段与所有权边界

### P0 与 B1 白名单

- `plans/BP02R1_CAPABILITY_SCOPE_AND_PROVIDER_BINDING_BOUNDARY.md`
- `plans/BP02R2_ARTIFACT_TRANSFORMATION_AND_SKILL_CONTENT_BOUNDARY.md`
- `plans/README.md`
- `STATUS.md`

上述四个路径是 P0 ProjectControl 白名单。B0 已在本计划冻结 r15 identity 与六成员 B1 writer
allowlist，repository owner 随后明确授权该 allowlist 内写入及本地 candidate commit；六个 canonical
members 现已冻结为 exact B1 candidate。除 P0 四路径、已冻结的 B1 六路径及后续 D lifecycle 明确
允许的 revision-scoped `ACCEPTANCE_RECORD` 外，其他路径全部只读；任何扩大范围的写入均命中停止条件。

BP02R1 是 M1-M3 的唯一 writer boundary；BP02R2 是 M5-M7 的独立 writer boundary。BP03 仍独立拥有
安全、数据、Credential、隔离和 authorization predicates；BP04 仍独立拥有可靠交付、恢复与运维
收敛；BP05 仍独立拥有 Witness、freeze input 与 later Evaluation。

## 验证与审查

### P0 必须验证

- `git diff --check`。
- changed paths 精确等于当前 P0 白名单，且没有 staged、untracked 或其他 writer 漂移。
- 本计划包含 Scope、Non-goals、适用输入、状态/阶段、所有权、验证、停止条件、Rollback、偏差和
  剩余风险；`plans/README.md` 与 `STATUS.md` 对 BP02R1/BP03 状态和依赖一致。
- 所有本地 Markdown 链接可解析；计划在移除 `.git` 后仍自包含当前含义、缺口、依赖和下一步。
- 对 r14 deferred list 与 BP03 consumption statements 逐项人工核对，不能把 BP03 示例提升为 BP02
  架构事实，不能把 r14 `accepted` 误写成完整 BP02 Scope 已接受。

### 进入 `ready` 前额外验证

- requirement-to-owner matrix 对每项给出 accepted source、唯一 owner、必要性、defer/split/retain
  结论、正负验收和 stop condition，并共同受本计划 Rollback 约束；未知或冲突项不得默认纳入。
- exact successor proposal、canonical member set、Decision Revision set、writer/reviewer allowlist、
  transient standalone validation boundary、D0-D4 lifecycle 与 trusted tuple issuance owner 全部冻结。
- 由未参与 P0 修改者独立审查 exact immutable ProjectControl candidate；任何 blocker/major/minor
  finding 均 fail closed，不得转为 `ready`。

这些检查只形成 Repository readiness 证据，不是 Blueprint acceptance、Contract validation、
GateResult、EvidenceBundle 或成熟度结论。

## 停止条件

- r14 accepted identity/Digest/record/trusted tuple 漂移，或不能从 package-external input 自包含验证。
- BP03 所需语义已由 accepted upstream 明确定义却被重复创建，或必须由 BP03、Contract、Application
  反向决定 BP02 authority 才能继续。
- BP02R1 无法在 M1-M3 内保持单一 coherent ownership boundary，或必须混入 BP02R2、BP03 security、
  BP04 reliability、BP05 Witness、技术选型、Contract 或实现才能成立；此时先更新计划索引。
- Artifact、transformation、Skill、Capability、Provider/Binding 或 completion 出现双重 owner，或
  classification/scan/policy/observation 可以直接授予执行、发布、交付、业务或生产资格。
- 必须修改 r14、r13 或任何 historical accepted/unaccepted package，重绑已发行 identity，读取 Git/history
  作为 canonical input，或创建 mutable `latest`/`current` authority。
- exact Scope、Non-goals、input、allowlist、validation、reviewer boundary 或 D lifecycle 发生漂移仍需要
  Blueprint writer；BP02R1 立即退出 `ready` 并记录 `planned`/`blocked` 恢复条件，BP03 不得转为 `ready`。
- 发现输入、权限、路径或 owner 漂移；保留可审查 diff，先更新计划并重新验证。

## Rollback

提交前只撤销本切片 P0 白名单内的修改。提交后使用新的显式 Commit；若后继已消费，先索引独立
回滚或 successor slice，不重写共享历史，不修改 r14 或任何历史 Candidate/AcceptanceRecord。

## 偏差

- r14 的 partial acceptance 是已声明边界，不是待原地修复的缺陷。
- BP03 计划早于本次 readiness reconciliation，当前仅以 `BP02=accepted` 表达依赖，但其 Scope 实际
  消费 r14 未提供的 lifecycle、Artifact、transformation 与 Skill 分类语义。本计划显式记录该依赖
  缺口；本 Unit 保持 BP03 计划文件只读，其原有状态行不能单独解释为 readiness。在 BP02R1、BP02R2
  全部 accepted 且 BP03 完成独立 readiness reconciliation 前，BP03 继续 `planned`。
- r15 successor identity、B1 candidate、D1 tuple、D2 record、D3 review 与 D4 closeout 已闭合；其 acceptance
  authority 只来自 revision-scoped AcceptanceRecord 与 package-external trusted tuple，不来自计划或 Git。

## 剩余风险

- BP03 的完整 requirement-to-owner audit 可能发现更多 BP02 scope/visibility 或 Provider credential
  binding 前置输入；M1-M10 之外的新 requirement 必须先更新 matrix，不得隐式扩张 BP02R1/BP02R2。
- 两个串行 successors 的每个 standalone acceptance lifecycle 都有 package、审查和 trusted
  tuple 成本，但合并会扩大双重 owner、循环依赖和跨域 finding 的风险。
- BP04 对 delivery/completion、resource convergence 与 Provider migration 的后继消费可能暴露新的
  ownership 冲突；BP02R1 不得提前替 BP04 决定可靠性语义。
- Blueprint 一致仍不证明 Contract 可执行；后继 Contract 可能暴露 identity encoding、状态机、
  CAS、fixture 或 conformance 表达缺口，并要求回到精确 owner 创建新的 Blueprint Revision。
