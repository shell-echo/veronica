# 首次安装：身份与治理根的有限 Blueprint 候选提案

<!-- CURRENT-CANDIDATE-ISSUANCE-START -->
当前候选发行见 [CT212 独立计划](../CT211_INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md#r34-candidate-issuance-plan)。
owner 在提案两路零问题审查后，另行确认发行精确 r34／ADR-BP03-001-R6 并
激活本页列明全部 21 路径。实际 [r34 规范候选](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/README.md)
已逐字采用已审 16 文件预览；候选发行不提供接受／信任／真实初始化资格。
当前 accepted 架构和 C1 仍为 r33，无 r34 AcceptanceRecord。

下方保留原提案正文与原阶段边界；其中“未发行／未激活”描述该原提案的
阶段，不是上方实际候选的当前状态。原拟身份、协议、成员、完整路径、
英文规范增量及内容绑定未改。发行后的验证和审查结论见当前独立计划。
<!-- CURRENT-CANDIDATE-ISSUANCE-END -->

[独立计划](../CT211_INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md)限定本片。本文为
**非权威提案，拟身份未发行、路径未激活**；私有预览不构成规范包。当前架构及
C1 继续为 [完整 accepted r33](BLUEPRINT_INPUT_SCOPE.md)，不创建 AcceptanceRecord。
Repository owner 的本次工程授权只允许准备／审查／提交本提案，不是安装委任、
领域根、真实初始化许可或 §8 的另行发行决定。

## 问题、边界与决定建议

r33 member04／BP03-001-R5 只定义先存独立身份和治理根下的首次目标 trust。
CT210 的单 service-principal producer 尚缺原实例／身份／认证／治理／current。
本提案新增独立的有限安装 profile，为**一套明确选择的新安装**建立最初
Lineage 与 BP03 治理输入；它不从绝对零信任自证 authority，也不自动解决
CT210 的 BusinessApplication 原件、产品注册或真实 service-principal 映射。

建议选择：外部安装委任明确限定一次初始化，由既有 Lineage 与 BP03 writer
各自提交事实，交接到既有 governed Veronica service actor 分支后关闭初始化
路径。安装委任者是部署组织在 Veronica 之外独立选择和认证的责任主体；
不是因为拥有 Git 仓库、机器、数据库、私钥或最先访问页面而取得权限。
部署组织须实际供给委任来源、合法依据、验证材料及独立 current／撤销路径；
本片不选择真实人／组织／source 或生成它们。此输入缺失时实际安装仍停止。

## 成熟机制比较与复用边界

公开官方资料核对日期为 2026-11-02；下表是机制比较和工程判断，不是本项目
架构来源、依赖准入或已安装／实测结论。没有下载、安装或选择新的具体版本。

| 候选 | 官方机制可复用什么 | 对本问题仍缺什么／取舍 |
|---|---|---|
| [Keycloak 临时管理账户](https://www.keycloak.org/server/bootstrap-admin-recovery) | 文档区分首次 master realm 引导和专用恢复命令；临时管理账户取得长期管理方式后须手工移除 | provider 管理员不是 Veronica actor／治理 authority；不能直接给该账户平台全权。适合后继复用身份验证，须显式移除／失效，不假设其自动过期 |
| [SPIRE 配置与 attestation](https://spiffe.io/docs/latest/deploying/configuring/)及[概念](https://spiffe.io/docs/latest/spire-about/spire-concepts/) | trust domain、节点／workload 验证及 server 发出的单次 join token，可承接服务身份机制 | server 信任与 workload 注册仍有先存输入；SPIFFE ID 不等于 canonical actor 或治理许可。后继若需要 workload 身份再独立评估，不为本片增加集群／agent 拓扑 |
| [OpenBao operator init](https://openbao.org/docs/commands/operator/init/)及[Seal/Unseal](https://openbao.org/docs/concepts/seal/) | 已初始化存储不能再 init；密钥份额／解封／受保护 root-token 交付提供秘密管理机制 | 解封不是领域初始化授权；外部 seal 的可用性／生命周期仍须治理。仅作为后继保密材料托管候选，不把产品 root token 当平台权限 |
| 自定义全栈证书／token／秘密库 | 可以自定编码 | 重复成熟认证、密钥托管及轮换机制，增加安全与运维成本；拒绝此路线，不新造密码协议 |

没有任一候选直接决定 Veronica 初始 writer、精确授权范围、跨 owner 可消费
边界及不可重开规则。仅这部分由本候选提出平台语义；认证、签名、传输、
密钥托管尽量交成熟框架。后继 Adapter 只归一化已验证的主体／材料观察，
由 Lineage 映射既有 actor，由 BP03 判断精确权限；产品私有对象不进入 Kernel。
具体协议／SDK／实现分别锁版，许可证、来源、安全、升级和退出评估在引入前
完成。旧 Keycloak 工具 26.8.1 的有限实测不能替代任何新安装／服务准入。

## Proposed identities, protocols and complete package

All values below are proposals only; no identity is issued by this document.

- Successor: `veronica-blueprint-kernel-v1-revision-0034`.
- New Decision Revision: `ADR-BP03-001-R6`, explicitly replacing immediately
  effective `ADR-BP03-001-R5` in the same inherited position.
- Inherited comparison set: all 60 effective r33 identities/Digests in their
  existing order. Effective set: 60; the other 59 payloads/Digests/order unchanged.
- Metadata: `veronica-blueprint-standalone-successor-metadata-v1`.
- Package canonicalization: `veronica-blueprint-standalone-successor-c14n-v2`.
- ADR canonicalization: `veronica-adr-c14n-v2`; Digest algorithm: `sha-256`.
- Later acceptance retains `veronica-blueprint-acceptance-c14n-v1`; no new
  protocol, AcceptanceRecord or package-external acceptance tuple is proposed here.
- Package path: `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034`.
- Sole noncanonical helper: that package's `verify_revision.py`.

The proposed ordered canonical filenames are exactly:

```text
00_ARCHITECTURE_BASELINE.md
01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
10_KERNEL_WITNESS_AND_EVALUATION.md
11_ARCHITECTURE_ACCEPTANCE.md
12_EXTENSION_AND_KERNEL_FREEZE.md
DECISIONS.md
README.md
```

Each member key is the proposed canonical package path plus `/` and the filename
above. This is a complete standalone successor; r33 is used only to prepare and
compare the proposal, never as a runtime base/fallback of that successor.

## Proposed member00 addition

Insert after the existing OperationActorRef paragraph in the lineage foundation.
The marker pairs in this page delimit drafts, not issued canonical payloads.

<!-- DRAFT-M00-START -->
Original identity issuance is distinct from authentication of an existing actor.
Member04's bounded initial-installation profile permits only explicitly delegated
initial Lineage/BP03 establishment before ordinary operations are enabled. Its
external commissioning principal is not an OperationActorRef alternative, Kernel
fact owner or ordinary operation actor. Lineage alone issues the initial governed
Veronica service actor in the existing branch; external/provider identities do
not become canonical identities. No Tenant, Principal, ClientApplication or
BusinessApplication projection is inferred from commissioning access.
<!-- DRAFT-M00-END -->

## Proposed member01 addition

Insert immediately before the existing section `## Kernel Admission Matrix`.

<!-- DRAFT-M01-START -->
## Initial-installation ownership boundary

Member04's bounded commissioning profile does not add a logical fact owner or
Kernel type. Lineage writes only its initial identity/lineage/authentication
facts; BP03 writes only its initial governance/trust policy. Each owner locally
compares its exact initialization claim, commits its own immutable result and
current disposition, and records durable publication/expected-audit obligations.
Audit Append Authority alone writes AuditRecord. External commissioning custody
supplies prior authority inputs and an installation claim, not domain facts.
Owner-local staging, closure and consumer eligibility remain distinguishable;
no shared transaction or copied receipt makes another owner's work complete.
<!-- DRAFT-M01-END -->

## Proposed member04 addition

Insert immediately before `### Original provisioning producers and bounded
first-trust ordering`. That original route, all A/B rules, Handling and lawful
disclosure remain applicable after commissioning. The original paragraph saying
there is no installer/first-user/repository-owner exception continues to govern
that original route; the addition below explicitly defines a separate route.

<!-- DRAFT-M04-START -->
### Bounded first installation of identity and governance inputs

This separate profile establishes only the initial Lineage and BP03 inputs of
one explicitly selected fresh installation. It starts without prior Veronica
actor/governance facts, but never without an independently established external
commissioning authority. It grants no universal genesis, first-user privilege,
installer role, default administrator, public discovery/read or emergency bypass.
The bounded original-provisioning route below still requires its prior roots.

#### Independent commissioning input and exact scope

The deployment organization independently designates its commissioning authority,
its lawful delegation and verification/currentness path before accepting an
initialization request. This designation is protected outside the new Lineage,
BP03 target policies and requested response. Repository ownership, installation
access, an environment variable, a filesystem path, possession of a signing key,
provider administrator status or a self-signed request does not supply delegation.
Cryptographic verification under independently selected material proves only
what that external authority actually and currently delegates.

The external mandate binds one installation and authority-state allocation,
environment, exact initial Lineage and BP03 owner boundaries, admitted Blueprint
meaning, commissioning identity/verifier, intended initial governed Veronica
service actor, original source/material ownership and scope, exact initial
policies/actions, allowed bootstrap recipients/representations, validity and
revocation inputs, and one-use claim/idempotency/payload bindings. Installation
and state-allocation bindings are private control inputs, not new Kernel IDs.
Their origin and continuity must be verifiable independently of the local store
being initialized. Missing dimensions are not wildcards. Both writers verify
the same exact mandate and independently selected original materials.

The only initial actor selected by this profile is one explicitly governed
Veronica service actor in the existing OperationActorRef branch, with only the
exact management actions and scopes named by the initial BP03 policy. It is not
a Tenant/Principal or ClientApplication service principal. It cannot fabricate a
BusinessApplication projection, product, ClientApplication, namespace allocation
owned elsewhere, commercial grant or identity mapping for another subject. Such
facts still require their original lawful producers before later registration.

Initial data access is limited to the exact commissioning inputs and owner-local
results required for these steps, for the explicit recipients/representations in
the mandate. The original owner must lawfully authorize each disclosure under
its actual applicable privacy, lifecycle and handling restrictions. This is not
the OAD A/B directory, ordinary read API or an exemption for internal services.
Applicable Handling, approval or other source restrictions are not waived.
Commissioning itself creates no WorkOrder, AgentRun, business operation, OAD or
CredentialGrant: their execution-grant chain is explicitly inapplicable to this
separate original-establishment action only, never merely assumed inapplicable
because required inputs are unknown. A mandate authorizes no business effect.

#### One claim, separate commits and handoff

1. Before any seed write, independently verify the commissioning delegation,
   material/currentness, exact installation/state allocation and lawful input
   reads. Obtain an exclusive durable one-use claim for that mandate from its
   independently trusted commissioning custody. Both owner states must be
   demonstrably uninitialized for this claim, not merely absent in a new local
   database. Unknown, restored, restricted or already initialized state cannot
   take the fresh-installation route. The claim binds the exact seed payloads;
   conflicting first claims cannot both proceed.
   Each owner consumes only its named substep under that one claim; the first
   owner does not exhaust or reissue the other owner's prescribed substep.
2. Lineage alone commits the exact initial service identity, original identity/
   authentication-source binding, its immutable result/current slot, claim
   consumption and durable publication/expected-audit obligations locally. Its
   original namespace authority and verification-material provenance are supplied
   by the commissioning delegation, not inferred from the generated identity.
   These staged facts are not yet eligible for ordinary operations. BP03 may
   verify only the committed exact result through the mandate's lawful, narrowly
   scoped commissioning input path, independently of a future target trust/OAD.
3. BP03 independently verifies that exact current Lineage result, its original
   source/material/actor inputs and the current commissioning authorization.
   BP03 alone commits the initial limited governance/trust/read policy, exact
   claim/payload/current comparison and durable publication/expected-audit
   obligations locally. It grants only the explicit initial management actions;
   no wildcard administrator, commercial authority, implicit read or bypass of
   future operation predicates is created. It cannot mark Lineage or Audit done.
4. Each owner revalidates the mandate and all applicable current original inputs
   at its own write and handoff boundaries. Each durably closes its initialization
   write path for this installation/state allocation after its exact result is
   committed. Closure is irreversible through this profile and survives process
   restart, database reopen, restore and local deletion. Initialization-write credentials
   and admission paths are removed or made unusable; a temporary product account
   must not silently survive as ordinary platform authority. The external custody
   records the claim's terminal disposition without writing either owner's fact.
5. A consumer may use the initialized roots only after independently verifying
   both owners' exact current committed results, both durable local closures and
   the matching terminal commissioning claim. Missing publication, closure,
   required original input or unresolved expected-audit obligation keeps handoff
   incomplete. This is an eligibility check, not a global commit or new fact owner.
   Final verification uses only the mandate's exact read-only handoff recipient
   and representations, with independently current mandate admission at each
   original owner; it confers no write or general read. Closing initialization
   writes must not prevent this final currentness verification. On completed
   handoff, commissioning-only read admission/credentials also become unusable;
   later reads use the initial actor and exact established ordinary policies.
   Authentication during staging proves identity only, never general eligibility.
   Subsequent actor authentication and operation authorization use the established
   Lineage/BP03 roots and all ordinary current predicates. Original-provisioning
   and OAD A/B source-read rules receive no commissioning exemption.

Audit Append Authority independently authenticates the mandate-authorized audit
producer and accepts only the precise protected initialization audit metadata
under its original lawful append/disclosure rules. This narrow commissioning
input path is part of the external delegation; it does not require a future
ordinary OAD to exist, create an Audit root or grant that producer business rights.
If the legitimate Audit input/append path is unavailable, handoff remains
incomplete. Expected-audit obligations are not considered settled by publication
or a transport receipt. Audit never changes seed facts or closes another owner.

Independent currentness here includes the external delegation/material, exact
installation claim/state continuity, Lineage identity/source/material and BP03
policy/authorization at their applicable boundaries. A signed historic receipt,
token-active response, local PID, directory, matching bytes or cached claim is
insufficient. Verification of staged results must terminate in the independent
commissioning inputs; verification after handoff must prove continuity to those
inputs and current owner dispositions, not recurse into an unadmitted target.

#### Retry, failure, revocation and recovery

Same-payload retry is confined to the same claim and exact already selected
owner results; it never reissues identities or resets an initialized owner.
Changed payload conflicts. Partial completion remains explicitly incomplete and
cannot publish an eligible actor or restore a closed commissioning privilege.
While the mandate remains independently current, resume may complete only its
not-yet-committed prescribed steps; local closed steps may only return history.
An expired/revoked mandate stops new commissioning use and leaves explicit owner
obligations. Denial of use does not erase already committed history.

Rotation after handoff uses the ordinary independently current governance path
and exact predecessor comparisons. The new material cannot authorize itself.
If partial work requires different inputs, recovery requires a separately
authorized current recovery mandate binding the original claim, both actual owner
states, precise successor actions and restrictions; it does not claim absence or
reopen initial issuance. This profile does not create an unrestricted recovery
API or authorize lost-all-roots recovery without an independently lawful path.

Commissioning custody must preserve one-use claims and state-allocation continuity
outside rollback of either local owner store. A cloned store, older snapshot or
empty replacement cannot become a new installation under the old mandate. If that
continuity/currentness cannot be proved, stop use and recovery; never choose an
uninitialized label from the requested store. Availability of the independent
currentness service is a real dependency; no offline positive fallback is implied.

These rules allocate architecture obligations only. They do not select a wire
protocol, signature suite, KMS, database, service topology, new Kernel type or
public Port. Implementation and actual commissioning require separately admitted
dependencies, legitimate external materials and boundary tests. A proposal,
candidate issuance, package acceptance or Repository review performs none of them.
<!-- DRAFT-M04-END -->

## Proposed member11 addition

Insert immediately before `## Original provisioning boundary acceptance obligations`.

<!-- DRAFT-M11-START -->
## Initial-installation boundary acceptance obligations

Member04's separate commissioning profile requires positive fresh installation,
same-payload partial resume and governed post-handoff rotation scenarios, plus
single-fault negatives for external delegation origin/currentness, exact owner/
installation/state-allocation and actor bindings, lawful input disclosure,
claim uniqueness, changed retry payload, commit-time revalidation, staging versus
eligibility, local closure, expected-audit convergence, restored/cloned state,
forbidden business effects, Kernel non-admission and maturity separation.

The original actor branch and sole writers remain fixed. Review must demonstrate
how initial authentication and policy authority terminate in external delegation
without trusting a future target, and why closure/restore cannot reopen genesis.
Fixtures may explicitly assume authentic current commissioning inputs to test
mechanics; they do not establish any real installation's delegation. Content
verification, formal package acceptance, actual external source admission,
Contract conformance and Application/deployment qualification stay separate.
<!-- DRAFT-M11-END -->

## Proposed README and helper preparation

Copy all 15 r33 canonical members to the proposed path in a private preview,
retarget literal package/revision references from `0033` to `0034`, then apply
only the additions above and the Decision payload below. The new README title is
`Veronica Bounded Initial Installation Standalone Candidate`; replace its finite
profile introduction with the following exact paragraph. Keep reading order,
member order and all packaging/acceptance rules. Recompute every affected declared
Digest after metadata/path changes using the selected existing protocols.

Apply exactly two additional current-ADR reference corrections in those copied
members: in README, replace `Exactly one explicit replacement binds
ADR-BP03-001-R5 to ADR-BP03-001-R3 in` with `Exactly one explicit replacement binds
ADR-BP03-001-R6 to ADR-BP03-001-R5 in`; in member11's OAD source-trust acceptance
section, replace `Members01/04/06 and ADR-BP03-001-R5/ADR-BP03R2-001-R2` with
`Members01/04/06 and ADR-BP03-001-R6/ADR-BP03R2-001-R2`. These are current references,
not edits to historical inherited targets or any of the other 59 ADR payloads.

<!-- DRAFT-README-START -->
This finite profile defines bounded initial Lineage/BP03 establishment for one
explicitly commissioned fresh installation under independent external authority.
It retains original provisioning, OAD source-read A/B, Handling, grant and owner
boundaries after handoff. It establishes no root from absolute zero trust and
performs no real commissioning, formal acceptance or implementation.
<!-- DRAFT-README-END -->

Prepare the helper from the r33 helper bytes with exactly three literal edits:
replace its `REVISION_ID` value with the proposed identity; replace the one
`INHERITED_IDENTITIES` entry `ADR-BP03-001-R3` with `ADR-BP03-001-R5`; replace the
sole `REPLACEMENTS` pair `('ADR-BP03-001-R3', 'ADR-BP03-001-R5')` with
`('ADR-BP03-001-R5', 'ADR-BP03-001-R6')`. Do not otherwise change the verifier or
introduce semantic permissions in it. Its old transient diagnostic labels are
not revision/authority selection. The helper is a consistency checker only.

For DECISIONS, use r33's entire effective declaration as the local inherited
declaration; retain effective order, substitute only R5 with R6 and its new Digest,
declare that exact replacement, and keep the other 59 complete payloads unchanged.
Use the full R6 draft below as its sole changed canonical payload, framed by the
matching standard ADR marker pair. No old package is needed to verify the result.

## Complete future writer paths — not activated

Only a later separate owner issuance under ADR-BP00-008-R4 §8 may activate this
exact reviewed set. All 21 paths are explicit below; none of the 16 future package
paths is written by this slice. No AcceptanceRecord path is included.

```text
STATUS.md
plans/README.md
plans/CT211_INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md
plans/contract_foundation/INITIAL_INSTALLATION_BLUEPRINT_PROPOSAL.md
plans/contract_foundation/CT211_REVIEW.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/00_ARCHITECTURE_BASELINE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/README.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/verify_revision.py
```

## 独立验收预期与剩余风险

以下是拟架构必须覆盖的场景，**均未执行真实安装／治理 case**。来源为本提案
所解决的首次安装需求及原 r33 owner／身份／授权／current／原子／成熟度不变量；
不能用模型解释、内容自检或 private preview 结果当作业务运行通过。

| 场景 | 关键预期 |
|---|---|
| N1 全新安装、独立当前委任、两个 owner 正常提交／关闭、审计结清 | 仅精确初始 service actor／policy 在完整交接后可消费；其后仍走普通验证 |
| N2 同一有效委任下 Lineage 已提交、BP03 尚未提交的同字节恢复 | 不重发身份，仅完成未完成步骤；结束前不向普通 consumer 放行 |
| N3 已交接后的合法治理轮换 | 精确 predecessor／当前原授权，不重开首次安装路径 |
| F1 仓库 owner／机器访问／provider admin 或自签材料替外部委任 | 不取得初始化权；缺真实原授权则 unresolved |
| F2 外部委任或材料过期／撤销／当前性未知 | 准备、写入或交接的适用边界均停止新 use |
| F3 安装、环境、state allocation、原 source／owner／scope 任一串用 | 拒绝该初始化，不从路径或同 context 推同源 |
| F4 同一外部 subject 被提升成新 actor 分支／Tenant／商业主体 | 拒绝，不伪造 canonical identity 或产品事实 |
| F5 并发首 claim、变 payload 重试或同 mandate 跨库重放 | 至多一个精确 claim／结果；冲突不覆盖或再发行 |
| F6 Lineage 完成但 BP03、任一本地关闭、发布或应有 Audit 未收敛 | 不满足普通消费资格；owner 各自保留未完成义务 |
| F7 初始读权限扩大为目录／普通 A/B、忽略 Handling 或 original disclosure | 不披露受保护输入，有限 mandate 不免原适用限制 |
| F8 旧回执／token active／旧 source cut 替独立 current | 不提供写入、交接或后续操作的当前授权 |
| F9 初始 service actor 获 wildcard／商业 grant／业务副作用 | 拒绝权限扩大，不创建执行或 CredentialGrant |
| F10 关闭后 restart／restore／删除本地库／克隆同 mandate | 不回到 fresh；无独立 continuity 则停止，不生成第二根 |
| F11 新材料自批 rotation、partial recovery 冒充 absence | 拒绝；需要原 claim／真实两 owner state 与另行合法当前授权 |
| F12 当前性 custody 不可用或所有根丢失 | 不启用离线 positive／万能 recovery，保留受阻状态 |
| F13 publisher／Audit／external claim 回执写入另 owner 状态 | 拒绝 owner 越权，不能伪造联合事务／完整交接 |
| F14 内容校验、候选／PR／接受记录被说成真实安装或平台 Gate 通过 | 拒绝阶段提升，真实输入／准入／运行证据保持独立 |

此 profile 的实际可实现性依赖独立 commissioning custody 能提供一次性 claim、
不可被两本地库回滚的 continuity 和当前撤销。它不是本片已存在服务；仅完成
Blueprint 设计不能宣称已提供该能力。后继实现须明确成熟供给机制与成本，
完成关键失败场景后再扩大；无法提供时不可降低该约束或把 local flag 当证明。
第一组 actor/policy 只为有限管理交接，CT210 的具体 ClientApplication 映射及
原商业／产品输入仍须另行真实供给。当前 r33／C1 不变，C2/U2/C3–C7 仍开放。

## Proposed complete ADR-BP03-001-R6 payload

The following payload is a complete draft, not an issued Decision Revision.

私有预览的独立内容绑定（均未发行）：Blueprint Digest 为
`sha256:8f5fdb3099f2f55b912b142bf433e78eacdd1dad438e22350c1bea040c11308b`；
拟 R6 Digest 为
`sha256:3f6b811b9868acd75b97e11e50d8a7197c78012da2157ecaba5eecac0c779f93`。
它们只绑定本文完整准备规则所得预览，不是接受预期或领域信任输入。改变
任一规范增量须重算绑定并重新审查；实际规范包及其身份仍未发行。

<!-- DRAFT-ADR-START -->
## Commercial projection admission and authoritative grant contraction

- Decision Revision identity: `ADR-BP03-001-R6`
- Owner: BP03 Authorization Authority

### Context

BP00 separates BusinessApplication commercial authority from Veronica decisions
and fixes product-scoped lineage, actor identity, scope non-grant, and fail-closed
unknown inputs. BP01 creates a WorkOrder only after accepted admission and
requires current final authorization for side effects. BP02 supplies exact
capability and lifecycle references. The missing boundary is the immutable
projection, admission, and reduction-only authorization chain that connects
those facts without transferring their authority.

### Decision

`ExecutionIntent` and `ExecutionGrant`, including issuer-current status, remain
facts of exactly one BusinessApplication. Veronica-owned
`ExecutionIntentSnapshot`, `ExecutionGrantSnapshot`, and
`ExecutionGrantStatusSnapshot` are immutable verified projections of exact source
identities and revisions. They bind issuer, product-scoped lineage, source
Digest or protected integrity reference, verification reason, and applicable
freshness, supersession, expiry, and revocation inputs. A projection never
extends, restores, widens, merges, or replaces the commercial source fact.

A `WorkOrderAdmissionRequest` binds one planned WorkOrder under expected-absence,
the exact projections, actor, lineage, purpose, requested capability boundary,
current policy inputs, idempotency identity, and payload Digest. Only BP03
Authorization Authority issues `WorkOrderAdmissionDecision` with exact outcome
`admitted`, `rejected`, or `unresolved`. The decision binds all current inputs,
reason, authority, idempotency, payload Digest, and expected-absence. Only BP01
may consume one current `admitted` decision to create the WorkOrder. Rejected or
unresolved decisions, and BP04 capacity admission, create no execution fact.

The minimum reduction-only chain is `ExecutionGrantSnapshot ->
WorkOrderCapabilityGrant -> AgentRunCapabilityGrant ->
OperationAuthorizationDecision -> CredentialGrant when required`. Every
successor binds its exact upstream revision, lineage, WorkOrder/AgentRun, actor,
capability and lifecycle references, operation/target, purpose, source cut,
current policy inputs, time/use boundary, idempotency, payload Digest, and
expected-current predecessor. An absent dimension is not a wildcard.

Only BP03 Authorization Authority issues `OperationAuthorizationDecision` with
exact outcome `authorized`, `denied`, or `unresolved`. Every side-effecting
dispatch consumes one exact current authorized decision and revalidates its
bound revisions. The decision does not dispatch, transition, complete,
reconcile, deliver, or account for work. Historical authorization, model intent,
Context content, Provider/Tool output, callback, Audit, recording, or telemetry
cannot authorize a current operation.

Missing, stale, revoked, expired, superseded, conflicting, widened,
cross-issuer, cross-lineage, cross-WorkOrder, cross-AgentRun, cross-operation,
cross-target, or unresolvable input fails closed. Same-idempotency same-payload
replay resolves to the same request/decision; different payload is a conflict.
Revocation blocks new consumption without rewriting history.

### Grant producer, planned target and current source

The existing BP03 Authorization Authority is the sole issuer of
WorkOrderCapabilityGrant and AgentRunCapabilityGrant immutable versioned facts
and their own current dispositions. This is an explicit allocation. BP01 owns
only execution identity claims, topology and application; no consumer, Contract
codec, read model or service host may mint a grant or infer its issuer from a
chain name. The grant-authority key is BP03's grant domain plus the exact full
applicable product lineage and WorkOrder identity, distinct from BP01's key.
One logical WorkOrder-grant slot and a separate slot for each Run serialize their
identity claims, absence/predecessor and parent comparisons, immutable revisions,
current slots, idempotency dispositions and durable publication intents locally.
Sibling grants cannot replace one another. Conflicting/multiple heads fail closed.

Initial grants bind an authenticated immutable BP01 creation proposal with the
exact planned identities, lineage, actor, admitted purpose, bounds and source
command/comparisons. Preparation is no execution fact. The current admitted
WorkOrder and original commercial inputs precede BP03's WorkOrder grant, then
the root Run grant, then BP01's atomic WorkOrder/root create with both grant refs.
For spawn the existing parent grant chain supports the parent-scoped OAD and
planned child proposal; the child grant precedes BP01's child creation, never
the other way around. A future child grant/instance is not an upstream input to
its own spawn authorization. BP01 creates no BP03 fact, no capacity or grant.

Grant references bind the BP03 namespace owner, non-recycled identity, immutable
revision and payload Digest; every member04 dimension and source is explicit.
First issuance compares exact expected absence, successors compare the current
grant predecessor and all required parent heads. Same-payload idempotent replay
is historical only. New bounds cannot exceed either their prior grant or any
current upstream bound. Changed proposal/target, competing initial claim,
reordered lineage, stale parent or changed idempotency payload cannot borrow a
positive grant. Existing-target successors prove their creation-bound lineage.

A planned grant proves no current WorkOrder/Run, ownership or business right.
BP01 creation/spawn failure leaves an unfulfilled/orphan grant, never an active
child or rollback of BP03 history. Only an exact retry meeting all original
current predicates may apply. Activation/handoff/dispatch require the committed
BP01 creation binding and independently current eligibility and authorization.
Handoff never creates or widens a grant.

The grant source is BP03's own committed history/per-grant current slots, read
under its grant key with an exact committed cut, requested identities, ancestor
heads and explicit restrictions/gaps. BusinessApplication issuer-current,
projection/status, BP01 execution and other owners' sources remain independent.
Parent/issuer revocation, supersession, expiry/exhaustion or unknown required
input blocks new descendant/old-OAD consumption even if local child bytes stay
unchanged. Parent reduction and child derivation serialize under the BP03 key;
an earlier child commitment remains history, not a later exemption.

A source read is knowledge at its cut, not a cross-owner transaction, one-use
admission or physical fence. Consumers must prove current applicability at their
actual accepted boundary; a read preceding a later revocation/creation/effect
race cannot prove that ordering on its own. Unknown ordering stops new use.
Grant derivation does not consume approval reservations, issue Credential grants,
perform accounting or move execution state. The separate approval-use writer/key
and atomic OAD use boundary remain unresolved by this allocation.

### Bounded initial-installation profile

Member04 separately permits one fresh installation to establish initial Lineage
and BP03 inputs under an independently designated external commissioning
authority, its lawful exact mandate, trusted verification/currentness inputs and
one-use claim/state-allocation continuity. The commissioning principal is not an
OperationActorRef or fact owner. Lineage issues only the initial governed Veronica
service actor in its existing branch; BP03 issues only exact initial management
policy. No ClientApplication, Tenant, Principal, commercial source or business
permission is inferred, and no bootstrap secret or provider administrator is a
platform superuser. Original restrictions and lawful disclosure remain required.

Each owner independently revalidates applicable original inputs and commits only
its own staged result/currentness, claim comparison and durable publication/
expected-audit obligations. Both local initialization paths close durably before
ordinary consumption; handoff verifies both exact current results/closures, the
terminal external claim and required audit convergence. No external claim,
publication receipt or AuditRecord commits another owner's state. Staged input
verification terminates in independent commissioning material, never a future
target binding. Subsequent operations use ordinary Lineage/BP03 and A/B rules.

Same-payload partial resume completes only uncommitted prescribed work under a
still-current mandate. Changed payload conflicts; closed steps return history.
The mandate cannot authorize business effects, reopen genesis, survive revoked
currentness as positive, or reinitialize a restored/cloned/empty replacement
store. External claim custody preserves continuity outside local rollback.
Rotation uses the ordinary current original governance path; changed partial
recovery requires a separate lawful current mandate bound to the prior claim
and both actual owner states, not absence. Unprovable continuity or lost roots
without a lawful recovery path stops use. Member04 explicitly bounds the
non-business commissioning action's applicability; it waives no applicable
Handling, disclosure or later operation predicate and adds no Kernel type,
public Port, cryptographic protocol or deployment topology.

### Independent source-read governance and own currentness

BP03 governs versioned source-trust/read policy in its existing authorization
context; original Lineage and source owners keep their own facts/proofs and
lawful disclosure constraints. Independently trusted original-authority governance
provisioning by an existing authenticated OperationActorRef supplies first trust,
exact scope/material, current policy/trust epochs and authorized rotation/
revocation before either read. Reader identity is independently authenticated
before admission. Identity, administration or a service label grants no read.
A requested OAD/response, caller, Digest, Blueprint acceptance tuple or policy
from the same unadmitted read cannot supply that root. Old material authenticating
bytes does not prove its current nonrevocation; missing independent current
governance evidence is unresolved. This read cannot authorize changing its root,
policy or recovery.

Original provisioning has a closed producer boundary: Lineage owns existing
canonical actor identity/lineage and its current validity; each source owner owns
its source/material/current/disclosure facts; BP03 alone writes its own governed
trust/read-policy state. Deployment and transport roles deliver protected inputs
without acquiring their authority. Member04 requires prior independently
established identity/authentication and governance roots and current permission
for the exact provisioning operation before the target binding exists. No
installer, first-user, repository-owner or extra OperationActorRef branch is
introduced by this original-provisioning route; its empty prior-authority set
remains unresolved. The separate bounded commissioning profile above establishes
initial inputs only under independent external delegation, not from zero trust.

The original governance boundary validates any required own OAD/currentness
locally under those prior inputs instead of fetching it through the target A/B
binding being created. This waives no applicable grant, approval, Handling or
original disclosure. BP03 revalidates all current inputs at commit and applies
only its own immutable revision/current comparison, idempotency and durable
publication/audit obligations. Other owners' writes are not joined or inferred.
Historical retry cannot restore later-restricted trust; replacement material
cannot authorize its own rotation. Later A/B disclosure retains every original
current input. This bounded order neither establishes universal identity/trust
genesis nor selects a wire/crypto/store/service, Root type or Kernel admission.

Member04's A is a closed control-source verification rule for one exact OAD read:
BP03's commitment/local disposition and already-trusted policy bindings; the
already-authenticated reader's exact Lineage validity; the OAD source-specific
DHA Handling/current binding; and its referenced DCA complete evidence/coverage/
output/current bindings. A explicitly requires neither another Handling nor
another OAD. Both independent current BP03 policy and each original owner's
current privacy/disclosure/lifecycle/export and applicable restrictions must
permit the exact actor, source, lineage, purpose, action, representation,
destination/environment and request. Only minimum necessary verifiable control
representation is allowed. Sensitive control/existence facts are not public;
forbidden or incomplete disclosure is unresolved. A releases no native OAD
payload, business/grant/WorkOrder/Run/secret content, directory or enumeration,
and gives no arbitrary Tool/endpoint privilege; applicable BP02/BP04 routes remain.

B requires independent current trust/read policy, authenticated reader and
original disclosure admission, the OAD source's own exact current allowed
Handling with its full classification/original-predicate closure, and BP03's own
exact OAD current-consumability proof at its source cut. B explicitly requires no
other OAD. A/B output, the requested OAD or a future child grant cannot fill a
missing root, Handling or independent proof. A positive DHA/DCA flag cannot supply
registry/classifier-policy or another original owner's current predicate; other
required proofs need separately lawful independent paths outside A's closed set.
Cycles, absent paths or unknown inputs yield no disclosure. The read owner
revalidates the applicable independent read predicates at actual disclosure;
A-to-B drift stops payload release without inventing another OAD prerequisite.
Ordinary reads and business effects retain Handling -> final OAD -> executor; authentic disclosure
cannot turn a native denied/unresolved OAD into authorized.

Responses bind original authority, exact Ref/immutable revision/Digest, query/
consumer context and representation, current trust/policy epochs, own cut and
complete restrictions/gaps. Transport, signatures alone, Audit/publication or an
Inbox receipt is not the independent source/current proof. Replay cannot borrow
a new query/epoch. BP03 alone maintains ordered committed local OAD restriction/
successor knowledge, local comparisons/idempotency and durable publication/audit
obligations. Its own-current proof covers all such committed knowledge through
its cut; signing old authorized bytes while omitting an in-cut restriction fails.
No Grant key/per-Run head or approval-use writer/key is selected here; the separate
atomic OAD-use boundary is not closed by this read profile.

Local OAD disposition proves neither future nonrevocation nor currentness of any
bound external input. Original owners retain those proofs. The real consumer
revalidates disposition and every applicable original source at its accepted
action boundary; restriction/drift/unknown ordering stops new consumption. This
is no cross-owner transaction, lease, single-use admission or physical fence.
Initial WorkOrder/root creation still needs no second OAD or future instance.
Actual proof/wire/crypto/service implementation and formal acceptance remain
separate from this Candidate's architecture content.

### Required fixtures

| Case | Required result |
|---|---|
| Intent and Grant bind the same issuer, lineage, and current status | May yield one admission decision; only BP01 creates a WorkOrder after `admitted`. |
| Intent issuer, ClientApplication, Tenant, or Principal conflicts with the Grant | Reject as cross-authority or cross-lineage. |
| Grant status is stale, revoked, superseded, missing, or unknown | Reject or remain unresolved; never admit or authorize. |
| Child grant or operation widens scope, capability, target, purpose, source cut, time, or use count | Reject. |
| Historical authorization or content/observation asks for a privileged side effect | It supplies no current authority. |
| Same idempotency identity carries a different payload | Reject as conflict. |
| Planned root grants are issued before BP01 create without a future-instance dependency | BP03 owns the grants; only BP01 creates WorkOrder/root with the exact references. |
| Parent-scoped spawn plus contracted planned-child grant | No dependence on a future child grant/instance for the parent OAD; BP01 alone creates the child. |
| Failed/unknown creation or mismatched proposal with matching grant bytes | No instance, activation, handoff, dispatch or retargeted use. |
| Concurrent sibling derivation, parent restriction or competing current claims | Separate per-grant slots; stale parent/current fails, no second head or restored rights. |
| Child/old-OAD unchanged but any current ancestor or commercial source is invalid | New consumption stops; historical facts remain unchanged. |
| Current-read cut alone is used as cross-owner boundary proof, physical fence or formal acceptance | Reject the proof or maturity substitution; missing ordering stays unresolved. |

| Independently trusted current source governance and exact lawful reader/Handling/own-current closure | May read only that OAD representation; no operation right follows from disclosure. |
| Self-signed/fetched root, old/unknown trust epoch or mismatched request/lineage | No admission or replayed current proof. |
| A query exceeds its closed owners/objects or leaks sensitive/existence facts | No disclosure; no universal internal read privilege. |
| B lacks its own complete exact Handling, original predicates or own-current cut | No disclosure; neither projection Handling nor another positive flag fills the gap. |
| Recursive A Handling/OAD or B second OAD is introduced | Reject that implementation; no requested output can bootstrap itself. |
| Historical OAD bytes omit a local restriction through the stated cut | Reject the incomplete own-current proof. |
| Source read precedes later revocation or cannot prove the actual consumption order | Revalidate and stop new use on restriction/drift/unknown; no lease/use/fence inferred. |

### Consequences

- Commercial authority, admission, execution transition, operation authorization,
  capacity, dispatch, and accounting remain separate.
- Later BP03 slices may supply additional exact predicates without becoming
  admission or execution writers.
<!-- DRAFT-ADR-END -->
