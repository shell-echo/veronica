# BP02 Extension、Provider、Module 与 Model

## 状态

`in_progress`，但仅限 owner-authorized r14 D0 acceptance-envelope ProjectControl candidate
preparation。BP01/r12 已被接受；r13 B1 Candidate 仍是 immutable、unaccepted historical Candidate，
其独立只读 review 为 `0 blocker / 1 major / 0 minor`。r14 B1 Candidate 已冻结，并已由未参与 writer 的
reviewer 对 exact immutable candidate 完成 `0 blocker / 0 major / 0 minor` independent read-only review。
r14 仍是 immutable、unaccepted Candidate；当前只允许修改本计划、`plans/README.md` 与 `STATUS.md` 来形成
D0 acceptance envelope。不得创建或修改任何 Blueprint canonical bytes，不得启动 D1、Contract、Application、
Module implementation、TF00、Gate/Evidence 或 BP03-BP05。

## 目标

定义可安装、可替换、可撤销的能力与扩展模型，分离受限测试、兼容资格和正式运行治理，并为 Artifact、Model、Tool、Skill 与 Sandbox 建立明确的受治理边界；policy-governed dynamic model/provider routing 是长期平台目标，但不是当前已接受架构或具体路由实现。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md) 与本计划。
- 唯一 selected accepted Blueprint input 是 standalone
  `veronica-blueprint-kernel-v1-revision-0012`，Blueprint Digest 为
  `sha256:19696c1c2d914c88e59623abd67e92fd4715398713700fac22f112820c9396dc`。其 acceptance
  authority 是 `veronica-repository-owner`；AcceptanceRecord/trusted record identity 是
  `57cd9658-889f-4aba-a906-d36fdbd83a12`，trusted/canonical record Digest 是
  `sha256:91db258fd01d76f345412e75926f5eb20261f2bfe5691c4734d603eb91703879`。
- r12 的 complete ordered effective ADR identity sequence 是 `ADR-BP00-001-R2` 至
  `ADR-BP00-007-R2`，随后 `ADR-BP00-008-R4`，再随后 `ADR-BP01-001-R1` 至
  `ADR-BP01-008-R1`。每项 payload/Digest、record binding 和 external trusted tuple 只从
  selected r12 package、revision-scoped AcceptanceRecord 与 package-external tuple 验证，
  不在本计划复制或重定义。
- r12 是 complete standalone snapshot，没有 base、dependency、inherited member、inherited ADR、
  historical package、Git、discovery 或 mutable-current input。r11、r7、revision-0004 与更早
  accepted revisions 都是 immutable historical accepted revisions；r5、r6、r8、r9 与 r10 都是
  immutable unaccepted Candidates。它们均不得成为 BP02 effective/base/canonical/Digest/record/
  trusted-tuple/verifier input。
- BP01 的 accepted execution/authorization/side-effect reconciliation semantics 只作为 BP02
  必须消费的 upstream boundary；BP03 只拥有安全、数据与隔离谓词；BP04 只拥有派发、迁移和资源
  收敛可靠性语义；BP05 只拥有 Witness、freeze input 和 later evaluation。BP02 不复制或反向定义
  任一切片的状态机。

这些内容只记录 BP02 当前适用的已验证输入，不让本计划、Repository review、Git provenance 或
transient verifier 成为 Blueprint、acceptance、trust 或 lifecycle authority。

## r13 historical Candidate、r14 B1 Candidate 与 D0 boundary

当前 D0 的唯一 writable ProjectControl paths 是：

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`

`spec/blueprint/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`、`spec/blueprint/README.md` 与
`spec/blueprint/DECISIONS.md` 是旧 root-package writer allowlist，不能用于当前或未来 BP02
writer。直接写入它们会修改 immutable accepted package，故必须 fail closed。所有
`spec/blueprint/**`、BP01 plan、BP03-BP05 plans、Contract、Application、Module implementation、
verifier、fixture、AcceptanceRecord 和 trusted tuple 在本阶段均只读。

本阶段的 B0 proposal 选择一个且仅一个 initial slice：**Capability Port/Profile identity、compatible
evolution 与 classification/non-grant boundary**。它选择的理由是该 slice 只定义 BP02 的 stable
identity/compatibility vocabulary 与 fail-closed classification boundary；它不需要提前定义 Provider
runtime、security predicate、reliability convergence 或 qualification outcome，也不把任何状态转换、
installation、activation、resolution 或 dispatch 当作 classification 的结果。

该 initial slice 的 non-authoritative proposals 是：

| Proposal | Purpose | Authority boundary |
|---|---|---|
| `veronica-blueprint-kernel-v1-revision-0013` | immutable historical Candidate for this initial slice | unaccepted; review blocked by a canonical self-identity Major; not current, writable, eligible for D1, or an r14 input |
| `veronica-blueprint-kernel-v1-revision-0014` | immutable Candidate for the same initial slice | frozen self-contained standalone package; neither a base/delta repair of r13 or r12 nor an accepted/current selected input |
| `ADR-BP02-001-R1` | Capability Port/Profile identity and compatible evolution | r14 Candidate retains this exact local payload, identity and Digest unchanged; it may not define Provider runtime behavior or security predicates |
| `ADR-BP02-002-R1` | Capability classification and classification's non-grant boundary | r14 Candidate retains this exact local payload, identity and Digest unchanged; classification cannot grant installation, activation, resolution, dispatch, qualification, or maturity |
| `veronica-blueprint-standalone-successor-metadata-v1` and `veronica-blueprint-standalone-successor-c14n-v2` | already accepted generic standalone protocol selected for the proposal | selection is not a protocol reissuance or modification |

`ADR-BP02-001-R1` and `ADR-BP02-002-R1` have separate change reasons: the former binds identity and
compatibility evolution; the latter binds classification and the authority non-grant rule. Their retained r14
payloads must be byte-for-byte identical to the same R1 payloads materialized in the r13 Candidate; r13 is
only a read-only historical comparison for that unchanged-reuse claim. This is local Decision Revision reuse,
not r13 package reuse, base selection, identity reissue, or authority transfer. A substantive payload change
requires a distinct proposed Decision Revision identity. No proposal may infer an ADR identity or replacement
from an ADR family, title, suffix, directory order, Git, `latest`, or `current`.

The following complete BP02 concerns are explicitly deferred from this initial slice: scope/visibility/
cache matrices and cross-scope reuse; `ExternalProviderServiceRef`; Module, Provider and Skill lifecycle,
activation and executable-bearing content; Model/Tool routing and fallback; Artifact lifecycle/delivery;
Gateway/completion/mapping; qualification, restricted test admission and PublicExtensionPort targets; and
F3-F10. Deferred concerns do not enter the proposed canonical member content, effective ADR set, B1 path
set, compatibility claim, qualification claim, acceptance input or implementation authorization.

The frozen r14 B1 Candidate uses the accepted standalone protocol and exactly this canonical-member sequence:

1. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/00_ARCHITECTURE_BASELINE.md`
2. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`
3. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`
4. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
5. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/DECISIONS.md`
6. `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/README.md`

Retained architecture semantics are r14-local canonical content. Every r14 member's
package-level self-description must bind itself to the selected r14 standalone package:
`00_ARCHITECTURE_BASELINE.md`,
`01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`, `02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md`, and
`03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md` must each identify themselves as r14 normative members;
`00_ARCHITECTURE_BASELINE.md` must describe the six-member r14 snapshot; and `README.md` must declare r14,
its r14 canonical package path, exactly these six member keys, and its own r14 Digest. No r12 canonical member
with a package self-identity may be copied byte-for-byte. Any retained r12 reference must be purely historical
description and cannot select a base, dependency, source, Digest, record, trusted tuple or verifier input.
r14 has no base, dependency, inherited member, historical package or Git input, and r13 is never a repair
source or implicit selected package.

`DECISIONS.md` must locally carry the complete ordered r12 effective ADR payloads -- `ADR-BP00-001-R2` through
`ADR-BP00-007-R2`, `ADR-BP00-008-R4`, then `ADR-BP01-001-R1` through `ADR-BP01-008-R1` -- in that order,
followed only by the two exact retained BP02 R1 payloads. The inherited/effective declarations must be complete,
the replacement declaration must be empty. The eventual r14 canonical verifier resolves every payload, Digest,
member and ordering rule from r14-local bytes only; it must not look up r12 or r13. A writer or reviewer may use
r13 only as a read-only historical comparison to prove unchanged BP02 R1 reuse. These local payloads do not make
r12 or r13 a base, dependency, runtime input, historical lookup, Digest input or verifier input for r14. A
retained ADR payload retains its own immutable Decision Revision identity and historical facts; the r14
package-level `DECISIONS.md` self-description must not rewrite those payloads. In particular, the historical r7
member-count statement inside retained `ADR-BP00-007-R2` is not an r14 member declaration and must not be changed
to repair r14.

The verifier boundary remains external and transient, not a Repository helper path or B1 writable file. A
validator must consume only an explicit selected tuple `(revision_id, expected_blueprint_digest,
export_root)` and, for accepted consumption, the complete package-external trusted tuple; it must reject
Git, discovery, independent package locators, base/history lookup and lifecycle inference. B0 and B1 do
not create a verifier, fixture, script or other noncanonical Repository artifact.

B0 froze as an exact immutable ProjectControl candidate and received independent read-only review. That
historical B0 review did not issue r13 or authorize B1 after the r13 B1 finding. The r14 correction/replan
candidate also froze and passed a new independent read-only `0 blocker / 0 major / 0 minor` review. A separate
owner authorization then activated the six paths above for B1 only; B1 has now frozen the r14 Candidate and its
own exact-candidate independent review also reached `0/0/0`. Neither review creates acceptance or trust
authority. No r14 identity or protocol is issued or reissued by D0, and D0 creates no canonical content.

## r13 finding, r14 correction, and B1 review

The r13 B1 Candidate remains an immutable, unaccepted historical Candidate. Its independent review found
one Major: the r13 standalone README selects revision-0013 while the first three retained normative members
still declare revision-0012 as their own snapshot identity. This is a canonical content contradiction, not
an acceptance or lifecycle result. The Candidate must not be amended, rebound, accepted, or repaired in
place.

The correction/replan envelope was ProjectControl-only and was limited to this plan, `plans/README.md`, and
`STATUS.md`. It recorded the finding, blocked B1 state, recovery condition, and the successor boundary. It did
not issue a new BlueprintRevision or ADR identity, modify `spec/blueprint/**`, create a verifier or fixture, or
create an AcceptanceRecord or trusted tuple.

Before the r14 B1 writer, the r14 proposal stated its one exact proposed identity and the six exact r14
canonical paths above. It explicitly distinguished reusable architecture/ADR semantics from a selected
package's self-identity: r14-local members declare r14, while retained BP02 R1 Decision Revision payloads remain
the exact same local payloads. It froze as a new immutable ProjectControl candidate and received an independent
read-only review of that exact candidate with `0 blocker / 0 major / 0 minor`; the owner then separately
authorized the r14 B1 writer. The historical r13 B0 and B1 reviews did not transfer to the r14 proposal or
candidate. The completed r14 B1 review is only the D0 precondition, not a substitute for D0 review, D1, D2,
D3, D4, acceptance, or current selection.

## r14 Candidate 与 D0 acceptance envelope

`veronica-blueprint-kernel-v1-revision-0014` 的六个 canonical members 已在其 revision-scoped
standalone package 内冻结为 Blueprint Candidate；其 independent B1 review 为 `0 blocker / 0 major /
0 minor`。r14 的 declared Blueprint Digest 是
`sha256:c67e6134d35d63295b6c94de2346339d8d0ae23be6c9d4fa610ee409e41a8ff5`。该事实不发行
acceptance、trusted tuple 或 AcceptanceRecord。r14 在 D4 前继续是 unaccepted Candidate，r12 继续是
current selected accepted Blueprint input。BP02 当前为 `in_progress`，且仅表示 owner-authorized D0
Repository ProjectControl acceptance-envelope preparation；不表示任何 canonical writer、Contract、
Application、Module、TF00、Gate/Evidence、BP03-BP05 或 implementation 已开始。

D0 的 exact writable path set 仅为：

1. `STATUS.md`
2. `plans/README.md`
3. `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`

D0 不得修改任何 `spec/blueprint/**` byte、创建 AcceptanceRecord、发行 trusted tuple/record identity/
Digest、改写 r13 Candidate、把 r14 标为 accepted，或授权 D1-D4。D0 必须冻结为新的 immutable
Repository candidate；未参与 D0 writer 的 independent reviewer 只能审该 exact candidate。只有 verdict
`0 blocker / 0 major / 0 minor` 才可进入单独 owner authorization 的 D1；非零 verdict fail closed。

### D1-D4 分离 lifecycle

- **D1**：仅在 D0 exact-candidate review `0/0/0` 后，由 `veronica-repository-owner` 在 Repository
  外为 r14 发行 complete package-external trusted tuple：acceptance authority identity、AcceptanceRecord
  identity 与 expected canonical record Digest。该 tuple 是为 exact r14 Candidate 的后续 record binding
  所选 trusted input；它不复制或替代 r14 local `DECISIONS.md` 的 final complete ordered 18-entry
  effective ADR identity/Digest set。D1 不写入、stage 或 commit Repository path；D1 tuple 不能由 Digest、
  Git、review、ProjectControl 或 record path 推导。
- **D2**：只有 D1 complete tuple、环境/路径无 drift 和另一份明确 owner authorization 后，唯一 writer
  仅创建 `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0014/ACCEPTANCE_RECORD`。它是
  noncanonical record，必须 bind exact r14 identity/Digest、complete ordered 18-entry ADR binding 与 D1
  tuple。D2 不改变 r14 six canonical members、状态/导航文档或 trusted authority。
- **D3**：未参与 D2 的 reviewer 对 exact frozen D2 candidate 独立只读审查。最少覆盖 one-path boundary、
  record canonical Digest、r14 strict accepted-consumption against D1、no-Git CandidateIntegrity、ordered
  18 ADR binding 与 canonical members unchanged。只有 `0/0/0` 可进入 D4；D3 verdict 不承担 lifecycle
  authority，也不执行 D4。
- **D4**：只有 D3 `0/0/0`、环境/路径无 drift 与新的 owner authorization 后才可执行。其 exact writable
  path set 必须恰为：

  1. `STATUS.md`
  2. `plans/README.md`
  3. `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`
  4. `README.md`
  5. `docs/README.md`
  6. `docs/ROADMAP.md`
  7. `docs/TERMINOLOGY.md`

  D4 只同步已证明的 lifecycle/navigation facts：r14 becomes selected accepted input，BP02=`accepted`，
  r12 remains immutable historical accepted snapshot but is not r14 input，r13 remains immutable unaccepted
  historical Candidate，BP03-BP05 remain planned。D4 不复制完整 18 ADR Digest set，不修改 canonical
  members/record/tuple/verifier，且不把 Git、review、ProjectControl 或 verifier output 提升为 authority。

## Scope

本节是 BP02 的完整 ProjectControl problem space，不是单一 future successor 的自动 member
declaration。B0 已选择上文所列 Capability identity/classification slice；其余 concern 已明确
deferred，保持未决定，不获得 canonical、compatibility、qualification、acceptance 或 implementation
authority。

### Capability identity、演进与分类

- 定义 CapabilityPortId/Revision/ProfileRef、ProfileSet、ProviderBindingProfilePairSet、ConformanceProfile 和 Provider/Module/Skill 绑定身份。五个既有 family 只是 Kernel v1 initial reserved candidates，不是永久封闭全集；PortRevision 不内嵌 Profile，Profile 反向绑定精确 Revision，ProfileRef 是唯一复合身份。
- 明确 content modality 与 Capability/Operation 相互分离。Capability family、Port/Profile 与 operation 分类必须依据 operation、completion、error、side-effect、authority 和 compatibility semantics，不得由 Media Type/modality、输入输出 representation 或 Provider marketing label 推导；同一 modality 可以对应不同 Capability/Operation，同一 Capability 也可以在 accepted Profile 下处理多种 modality。
- 形成 Capability Family Evolution Matrix，互斥区分：既有能力的新 Provider；新协议/同平台语义的 Interop Mapping；same PortId 的兼容 Revision/Profile 演进；new PortId 的全新语义与 ADR；Internal/Experimental -> public candidate -> qualification -> freeze。该矩阵不是新 Contract 类型。
- 新能力必须显式分类为 internal、experimental、remove、defer 或 target public candidate，并记录理由、消费者、风险和复审触发。未知/未分类 identity 对普通 ClientApplication/Tenant/Principal 不可 discovery、resolution 或 dispatch；治理诊断如需存在，必须 purpose-bound、字段最小化、授权且可审计。
- Experimental classification 本身不可执行，不授予 test/formal admission、安装、激活、解析、业务或生产资格；只有另行通过适用 minimum test admission 后，精确对象才可在列明约束内运行受限测试。

### Scope、visibility、cache 与 eligibility

- 形成 `platform`、`client_application`、`tenant`、`principal` 四级 Capability Ownership / Visibility / Activation Matrix，覆盖 Package content、ProviderDefinition、Installation、Enablement、ProviderConfiguration、ProviderBinding、Activation、Credential、Discovery、Offering、Cache、ExecutionCapabilitySet、Event/Audit/Usage。物理字节、逻辑 identity、visibility、installation/activation 和 authorization 分别决定。
- exposure、configuration、binding、activation、discovery 与 execution result 按有效 CapabilityScopeRef 隔离；ProviderDefinition owner/visibility 不从消费者 scope 推导。ProviderConfigurationRevision 与 ProviderBindingRevision 绑定目标 scope，所有转换保持同谱系且只可收缩。
- Tenant-shared/Principal-private MCP 与 Skill 四种组合分别定义 identity、visibility、安装、激活、cache、offering、invocation、event、usage 和 audit。相同 content Digest 只允许策略授权的物理去重，不合并逻辑 identity、visibility、Installation、Activation 或 authorization。
- 为 ExternalProviderServiceRef 形成 ADR：service/account/region/Endpoint identity equivalence、敏感/opaque 字段、枚举/解析/metadata 权限、Digest 去重和跨 scope 复用。same/different Endpoint 或消费者 scope 不推导 same/different Ref；公共目录/私有连接拆分不得由计划预造。
- Cache 只锁定语义等价与失效不变量，不锁死物理 key。scope lineage、Binding/Configuration/Profile/Offering、policy/credential version 漂移必须避免旧缓存；Secret/API key/Token 不进入 cache key、Event、Audit 或 Telemetry，稳定 Credential Ref 不能单独证明 rotate/revoke 失效。
- 形成 Discoverability / Resolvability / Dispatchability Matrix。三者不可替代、不是线性生命周期；无 UI 路径仍运行等价 scope/policy 检查。Dispatch 重新验证最终授权、Credential 版本、Budget/Capacity、Lease/Fencing、撤销、幂等与副作用安全；Lease/Budget 是调用时前置，不是 Capability 状态。适用谓词只消费 accepted Blueprint/Contract 的封闭定义。

### Lifecycle、授权与解析

- 区分 Module package/lifecycle/test admission、installation、enablement、Provider configuration/binding/activation/instance/lease/resource，以及 Skill import/package admission/lifecycle/installation/activation。Revision 内容不可变；注册、准入、安装、升级、回滚、撤销、退役和排空均由独立 Request/Decision 链表达。
- 对 Skill 内容形成 declarative-only 与 executable-bearing 分类及不可伪装规则。任何 script、code、binary、command、installer 或 resource-triggered executable behavior 都必须进入 executable-bearing 路径，不得凭 `Skill` 名称、包格式或声明式外壳绕过 Module/code trust、minimum test admission、Sandbox/Isolation、Credential、network/file/process、cleanup 与 revocation。BP02 拥有内容/生命周期分类，单向向 BP03 提供分类结果并消费其安全谓词。
- `registered` 只证明内容进入治理，不授予 admission、安装、启用、configuration active、activation、resolution 或运行资格。SkillImport succeeded 才原子产生唯一 SkillPackageRevision，但 ImportResult 本身不授予后继资格。
- 成功生命周期变化消费 BP01 的 A compare-and-write 规则；denied 不写状态，B compare-only 和 C audit sequence 只消费 BP01 accepted ADR，并由 BP02 生命周期 Fixture 验证。所有 Request/Decision 沿用 actor、payload Digest、target、幂等身份和针对该 Request 的最终 OperationAuthorizationDecision。
- Provider 首次 active 使用 expected-absent 并锁定 Binding/Profile、Configuration active、Enablement、适用 authority、scope、用途与授权；并发只能形成一个当前 active。ProviderResolution 只消费唯一最新、仍有效 active 决定，不能隐式激活、修复或提权。
- 配置 supersede/revoke/retire 立即阻止新 resolution 与 Lease renew，并驱动既有资源排空。Business 用户自带 MCP 只复用已准入 MCPClientAdapter，不得借配置入口上传未准入代码。

### Port、Provider、Model、Tool 与 Artifact

- 为每个 Port family 定义操作、错误/结果、版本、副作用、取消、Backpressure、PlatformEvent 与对账边界；ProviderDefinition、Binding、ConformanceProfile/Gate 必须闭合到同一 CapabilityPortProfileRef。Provider 私有 RuntimeSession、File ID、Cursor、CheckpointHandle、VM/Container ID 只通过受治理信封进入平台引用。
- 为每项 Capability operation 决定 completion semantics，比较 unary、stream、callback、poll 与 reconciliation 等候选；覆盖 progress、partial、final、callback authentication/correlation、重复或迟到 callback、cancel 后结果、ProviderBinding revoke 后结果，以及 callback 在 local pending 持久化前到达的竞态。BP02 拥有 operation completion、partial/final capability semantics，以及 transformation operation/lifecycle；BP01 只决定 immutable output 是否可进入 Context，BP03 只提供 authorization/data-safety 谓词，BP04 只负责可靠交付与收敛。不得把候选传输模式机械提升为五类新生命周期对象；只有独立 authority、consumer、状态或兼容承诺成立时才增加规范概念。
- Provider Mapping 必须显式记录 source/target representation、content semantics/modality、operation/Profile、允许性、语义兼容、顺序、缺失项、lossiness 与 transformation lineage。不得静默进行 reorder、drop、downgrade 或 lossy conversion；只有 accepted policy/authorization 明确允许、兼容影响可判定且 lineage 保留时，才可形成受治理 transformation operation。
- 定义 CapabilityInvocationGateway 与具名生命周期/控制命令的路由矩阵，绑定最终授权、ProviderResolution、Policy、Budget、Capacity reservation、PlatformEvent、RuntimeRecording 和副作用规则。CapabilityInvocationGateway、NetworkEgressGateway 与 ArtifactDeliveryGateway 都是 logical policy/enforcement boundary，不预设中心化服务；允许评估 central、distributed、sidecar、local proxy 或 library 等实现形态，但任何形态都不能绕过统一 Contract、authorization 与 evidence boundary。EvidenceBundle/Manifest 由适用 Gate 事后聚合，不是运行前置。
- 定义中性 Artifact、候选 ArtifactRevision、PromotionRequest、ArtifactDeliveryEligibilityDecision/Contract 的核心状态机；后继决定覆盖 eligible/denied/quarantined/withdrawn/expired/deleted，每次交付重验唯一最新状态。BP03 的 ArtifactScanDecision 只作为安全前置。定义 ArtifactStorePort、ArtifactDeliveryGateway、NetworkEgressGateway 的 KernelInternalPort 边界。
- 定义 ExternalProviderServiceRef、ModelOfferingSnapshot、ModelRoleBindingSetRevision、Model selection、StepModelSelectionDecision、ToolOfferingSnapshot、多模态能力消费和安全 fallback。模型/Provider 选择不得硬编码单一模型或厂商；routing 只消费 accepted upstream 定义的 effective scope、eligibility、authorization 和 policy 输入，并纳入适用的 Principal-scoped constraints，不预造固定 policy inheritance、合并或优先级算法。选择输入至少覆盖 required capability/profile、输入 content semantics/modality constraints、期望输出 semantics/modality requirements、representation compatibility、data policy、cost、latency、capacity/availability 与适用 ClientApplication/Tenant/Principal policy；不得用单一 `modality` 同时代表输入与输出要求。每次选择绑定不可变 routing source cut，并为所有可漂移输入定义 freshness/失效检查，不预造最终 Schema。Offering、Resolution、CapabilityInvocation 必须指向同一 Binding/Profile/External service 来源；Tool Snapshot 固定模型可见 Schema 和副作用分类以防 TOCTOU。
- quality claim 只是可选 routing 输入；使用时必须绑定 provenance、version、scope 与 freshness。Provider self-claim 不能单独证明 quality qualification 或满足 target Profile，Operator policy 可以合法表达显式偏好，但不得伪装为测量所得的质量事实。
- 通过 ADR 与正负 Fixture 决定 initial selection、pre-dispatch reselection、post-dispatch fallback 的精确边界，比较同一 AgentStep 内有序 selection attempt、后继 AgentStep 和 logical retry boundary 等候选；这些只是待决方案，不预造新类型，也不提前固定哪一种成为规范路径。
- 每次选择或重选都保留不可变历史及选择理由。`confirmed_dispatched`、`possibly_dispatched`、`pending` 或 `unknown` 不得通过盲目切换模型/Provider 重发；`not_dispatched` 或已证明无副作用的失败也只能按 accepted policy 形成新的不可变选择证据，不能改写或隐藏原选择、Attempt、Disposition 或 Outcome。
- 定义 TrustProfile/IsolationProfile，使 Module/Provider/Sandbox 和 executable-bearing Skill 不能绕过 NetworkEgressGateway、Policy、Budget、Credential、InvocationGateway、Artifact delivery、PlatformEvent 或 RuntimeRecording。

### Extension qualification 与测试边界

- 通过 ADR 决定首个 Kernel 的 target PublicExtensionPort Profile 集合、消费者、稳定性必要性、差异证据、成本和排除理由。被 accepted Blueprint 分类为 target PublicExtensionPort Profile 的成员，按该分类的定义必须使 replacement/qualification 成为 mandatory applicable obligation，并要求 DeterministicReferenceImplementation 与两个实现/状态模型独立的 IndependentRealThinImplementation；该硬资格不得被 Profile-specific applicability 标记为 `not_applicable`。非目标明确为内部、实验、移除或延后，defer 不产生兼容资格、公共承诺或成熟度。
- modality-neutral capability support 只证明架构不把内容限定为文本；video、image、audio 等具体 Profile 只有经本计划 ADR 明确成为 target 才进入 Kernel v1 target 集合，否则保持非目标并且不产生 Witness、兼容或成熟度义务。Future capability neutrality is an architectural property; concrete future capabilities are not automatically Kernel v1 obligations.
- BP00 Kernel Admission 四类是能力责任/删减归属；KernelInternal/Experimental/PublicCandidate/Qualified/Public 是 Port/Profile 兼容分类。两组维度不可互推；Extension qualification 只产生 Freeze 可消费资格，PublicExtensionPort 只由正式冻结激活。
- 分离 Extension compatibility qualification、minimum test execution admission、formal Module operational governance 的目标、输入、流量、有效期、撤销与证据。最小测试不必先完成无关的完整 formal 生命周期，但必须锁定来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络/文件/进程、资源、测试流量、销毁清理和证据追溯；输入漂移重新准入，测试结果不可扩大为业务/生产资格。

## 必备 Fixture

| ID | 最小证明 |
|---|---|
| F1 classification | new PortId/initial Revision/Profile 在明确 classification 与适用 admission 前业务面全拒绝；Experimental 未 admission 不可执行，admitted 后仅限列明测试 |
| F2 identity | namespace collision、保留前缀、canonicalization、未知 identity、stale revision 全部 fail closed，不退化为 string + arbitrary payload |
| F3 scope | 相同 content/service/Digest/Endpoint 的四级 scope 组合不发生 escalation，物理去重不扩大逻辑身份或授权 |
| F4 privacy | Tenant-shared MCP、Principal-private MCP、Tenant-shared Skill、Principal-private Skill 在 discovery/cache/offering/invocation/event/usage/audit 全覆盖且不泄漏 |
| F5 drift | resolution 后、dispatch 前 policy/credential/binding/module/skill/config/profile/source 漂移会拒绝或按 accepted 规则重解析 |
| F6 side effect | 撤销未来资格不删除 BP01 的 possibly_dispatched/pending/unknown 对账责任 |
| F7 test safety | Experimental/受限测试不能绕过来源、供应链、隔离、Credential、网络/文件/进程、资源、清理、撤销和证据，也不能承载业务/生产流量 |
| F8 skill execution | executable-bearing 内容无法伪装为 declarative-only；script/code/binary/command/installer/resource 行为在准入、隔离、Credential、网络/文件/进程、清理与撤销上全部 fail closed |
| F9 completion | unary/stream/callback/poll/reconciliation 的选定语义覆盖 callback 鉴权/关联、重复/迟到、cancel/revoke 后结果及 pending 持久化前到达，并由唯一结果/对账链收敛 |
| F10 gateway topology | central/distributed/sidecar/local proxy/library 候选实现均满足同一 Contract、authorization、policy enforcement 与 evidence boundary，不因部署形态获得绕过路径 |

## Non-goals

- 不选择或实现 Agent 框架、模型厂商、MCP Client、Skill Importer、Sandbox 后端、Marketplace、商业计费或管理 UI。
- 不锁定具体模型/Provider、路由算法、router 微服务或部署拓扑，不预判 selection/reselection/fallback 的最终事务边界，也不把 video/image/audio 等具体模态 Profile 自动列为 Kernel target。
- 不以 Media Type/modality 或 Provider marketing label 分类 Capability/Operation，不预造 routing source-cut/freshness 的最终 Schema、固定 policy inheritance 算法或统一质量评分，也不把 Operator 偏好或 Provider self-claim 提升为 measured quality qualification。
- 不创建 Contract、Application、Module 实现，不形成 ModuleTestAdmissionDecision、ModuleAdmissionDecision、Extension Freeze 或生产准入结果。
- 不把五个 family 永久封闭、不默认 Experimental、不预造 Registry/unclassified/eligibility 状态机、不锁定 cache key 或 ExternalProviderServiceRef 答案。
- 不把 unary/stream/callback/poll/reconciliation 机械建模为五类生命周期对象，不预设 Gateway 为中心化服务，也不因 Skill 命名预判内容可信或不可执行。
- 不重复定义 BP01 的执行/对账、BP03 的安全/数据谓词或 BP04 的迁移/资源可靠性生命周期。

## 所有权边界

- 当前 D0 acceptance-envelope 的状态与记录：本计划、`plans/README.md`、`STATUS.md`。
- D0 不拥有 Blueprint writer boundary，也不重新打开已经完成的 r14 B1 boundary。旧 root-package paths
  继续失效；r14 revision-scoped canonical members、external transient verifier boundary 和 B1 exact writable
  path set 是已经冻结的 Candidate facts，不因 D0 变成可写。不存在 Repository helper path 或 D0/B1 可写的
  noncanonical file；D2 的唯一 record path 必须等待 D1 tuple 与独立 owner authorization。
- 其他路径只读；不创建 `START_HERE.md`。

## 验证与证据

当前 D0 candidate 验证：r14 explicit selected binding 的 no-Git CandidateIntegrity、declared Blueprint
Digest recomputation、exactly six canonical members、r14-local complete ordered 18-entry effective ADR
identity/Digest sequence、empty replacement declaration 与 AcceptanceRecord absence；r12 explicit selected
binding 的 no-Git strict accepted-consumption regression（可使用外部 transient validator，但它不进入
Repository 或 authority）；r13 historical-Candidate protection；r14 self-identity/retained-semantics boundary；
selected/deferred scope、two-ADR decomposition、D1-D4 separation、BP01-BP05 ownership、Scope/Non-goals/
validation/stop-condition/Rollback/risk consistency、exact three-path change set、`git diff --check`、frozen
candidate `git show --check`、Markdown relative links 和所有 protected paths 未改变。D0 不得声称 r14
strict accepted-consumption 已通过：该验证只有 D1 tuple 与 D2 record 同时存在后才适用。D0 也不声称
initial slice 的 canonical delivery、BP02 completion 或任何 BP02 Fixture。

未来 BP02 architecture delivery 必须由新的独立切片满足。r14 B1 Candidate 只 materialized 已选中、
已映射 ADR、并具有相应验证边界的 initial slice，且不以 partial delivery 宣称完整 BP02 Scope 已被交付。
F1-F2 是该 current initial slice 的 validation surface；F3-F10 继续属于 deferred slice 的后续义务：

- 当前 initial B1 只验证 Capability Family Evolution、Port/Profile identity、classification/non-grant
  boundary 及 F1-F2 的正负结果；它不得要求或暗含 Ownership/Visibility/Activation、Eligibility、
  `ExternalProviderServiceRef`、Cache、lifecycle/authorization、Artifact 或 qualification/test/formal
  governance 的矩阵或 ADR。
- 后续 deferred BP02 slice 在被单独选择、授权与交付时，才必须覆盖其适用的
  Ownership/Visibility/Activation、Eligibility、`ExternalProviderServiceRef`、Cache、lifecycle/
  authorization、Artifact、qualification/test/formal governance 矩阵与 ADR。F3-F10 及四种 MCP/Skill
  组合的七条数据/执行路径与 declarative-only/executable-bearing 差异也只能作为相应 deferred
  slice 的 validation surface，不得倒灌为当前 initial B1 的义务。
- 首次 activation、各生命周期、Request/Decision、resolution-to-dispatch drift、撤销传播、动态 Tool TOCTOU、Model fallback 和 Artifact delivery 具有 expected-absent/current、A/B/C、幂等和失效 Fixture。
- Model routing ADR/Fixture 覆盖 accepted effective scope、eligibility、authorization、required capability/profile、输入 content semantics/modality constraints、期望输出 semantics/modality requirements、representation compatibility、data policy、cost、latency、capacity/availability、适用 ClientApplication/Tenant/Principal policy、不可变 source cut 与 freshness，比较同 AgentStep 有序 selection attempt、后继 AgentStep 与 logical retry boundary；正负路径至少覆盖 text-to-video、image-to-image、audio-to-text 等输入输出非对称能力，证明所有重选保留历史，失效或不兼容输入 fail closed，且 confirmed_dispatched/possibly_dispatched/pending/unknown 不会盲目换模型或 Provider 重发。使用 quality claim 的路径验证 provenance/version/scope/freshness、自报不能单独资格化，以及 Operator preference 仍被标记为 policy。
- Capability completion matrix 记录每项 operation 的 progress/partial/final 和选定模式、callback/poll/reconciliation 竞态、取消/撤销后处理及是否复用既有 primitive；Provider Mapping Fixture 证明 reorder/drop/downgrade/lossy conversion 不可静默发生，并验证允许性、语义兼容与 lineage；Gateway deployment matrix 证明各候选形态不改变统一 Contract/authorization/evidence boundary。
- target PublicExtensionPort Profile 逐项记录 mandatory replacement/qualification、双真实实现独立性、替换差异、受限测试安全闭包和成本；非目标记录删除/降级/延后理由。
- 记录 accepted 累计 BlueprintRevision、适用 ADR identities/Digests、验证结果、偏差、风险和独立架构审查；不宣称 MCP/Skill/Provider conformance 已通过。

## 停止条件

- 上游未 accepted、绑定漂移或后继必须修改 BP00/BP01 权威才能成立。
- D0 需要写入旧 root-package path、`spec/blueprint/**`、BP01/BP03-BP05 plan、Contract、Application、
  Module implementation、verifier、fixture、AcceptanceRecord 或 trusted tuple，或 r14 no-Git
  CandidateIntegrity/Digest/complete ordered 18-entry ADR binding、r12 strict accepted-consumption regression
  无法独立确认。
- r14 B1 Candidate 或其 independent `0/0/0` review 不再能与 exact immutable object 对应，D0 未冻结并
  通过独立 `0/0/0` review，或 D1-D4 的 authority/path boundary 不能保持分离，则不得进入 D1、D2、D3、D4
  或任何 canonical writer。
- capability evolution/classification、scope/visibility/authorization、ExternalProviderServiceRef、cache 或三 eligibility checkpoint 无法互斥闭合、未知输入不能 fail closed，或需默认 Experimental/跨 scope 复用。
- lifecycle/activation/resolution 能绕过最终授权、expected state、唯一 active 或 accepted admission；denied 必须写状态；撤销后仍可解析/续租/执行。
- target PublicExtensionPort Profile 集合无法证明稳定性收益、mandatory replacement/qualification 与双独立实现且又不能删除/降级；受限测试必须绕过安全闭包或 formal governance 与 qualification 无法分离。
- Provider 私有对象必须成为平台事实；Tool/Model/Artifact/Gateway identity 或副作用链无法防止漂移和重复派发。
- 模型/Provider 必须被硬编码才能选择，选择输入缺少任一适用 effective scope、eligibility、authorization、capability/profile、输入 content semantics/modality constraints、期望输出 semantics/modality requirements、representation compatibility、data/cost/latency/capacity/policy/Principal constraint，单一 `modality` 被用于混淆输入与输出要求，source cut/freshness 无法闭合，quality self-claim 被当作独立资格证据，Operator preference 被伪装为 measured quality，selection/reselection/fallback 无法形成唯一边界和不可变历史，或未收敛派发只能靠盲目换模型/Provider 重发。
- executable-bearing Skill 必须绕过 Module/code trust、minimum test admission、隔离、Credential、网络/文件/进程、清理或撤销才能运行；BP02/BP03 内容分类与安全谓词出现双重 owner。
- completion semantics 无法唯一表达 progress/partial/final 或处理 callback 鉴权/关联、重复/迟到、cancel/revoke 后结果或 pending 前到达，Provider Mapping 必须静默 reorder/drop/downgrade/lossy conversion 或无法保留允许性、语义兼容与 lineage，或 Gateway 实现形态可绕过统一 Contract/authorization/evidence boundary。
- 当前 initial slice 的 F1/F2 缺失、未覆盖相应正负结果，或后续 deferred slice 在被单独选择后
  缺少其适用的 F3-F10/四种 MCP/Skill 组合验证，或 Artifact 核心状态必须由 BP01/BP03 重复拥有。
- 必须创建 Contract/Application/Module 实现或超出所有权边界才能交付。

## Rollback

提交前可撤销本切片修改。提交后使用新的显式 Commit；若已被后继消费，先索引独立回滚/修订切片，不删除失败证据或重写历史。

## 剩余风险

- 模型版本可能只有可漂移别名；真实双实现依赖凭据、配额、环境和长期兼容成本。
- 供应链、配置、隔离差异可能迫使候选保持 KernelInternal 或 Experimental。
- Capability evolution、service equivalence、cache invalidation 与治理诊断需消费 BP03/BP04 输入，不能用 `not_applicable` 掩盖未决责任。
- executable-bearing Skill 的静态分类可能无法发现动态下载、资源触发或安装时行为；需由 BP03 trust/isolation 与受限执行证据补足，否则保持不可执行。
- callback/poll/reconciliation 与不同 Gateway 部署形态可能增加持久化窗口、运维复杂度和延迟；复用 primitive 不能掩盖 authority 或兼容差异。
- scope 隔离与物理去重存在存储、命中率、隐私和诊断权衡；Digest/URL 工程便利不构成 identity 或 authorization 证据。
- 模型能力声明、成本/时延观测与 Provider capacity/availability 可能漂移或不可比较；动态选择的可预测性、回退时延和跨厂商差异仍待 ADR、Fixture 与真实实现证据决定。
- Principal-scoped constraints 与多层 Operator policy 的有效合并语义尚未由 accepted Blueprint 决定；quality claim 即使具有 provenance 也可能因样本、范围或时间漂移而不可比较。
- 当前 BP02 Scope 横跨多个独立 authority 与 compatibility surface；r14 仅交付明确的 initial slice，
  其余 concern 仍需后续单独选择、授权与 revision。D0 不得把候选的接受生命周期误述为完整 BP02 Scope
  已交付，或以 acceptance 流程消除该聚合风险。
