# r31 → r33 的 C1 义务差异与未证边界

[CT208计划](../CT208_R33_CONTRACT_INPUT_SELECTION.md)限定本次核定。
本页是C1设计选择/后继分派，不是新Contract、来源证明、平台Gate或已执行领域case。
新输入是完整accepted r33的15成员/60有效ADR；r32/R4未接受，不充当base或中间
权威。r31仅供旧选择比较，后继验证只需新包17文件及独立包外预期，无Git/旧包依赖。

## 两个显式输入与完整范围

旧C1完整r31：Blueprint Digest
`sha256:3c61ad561a2ab32b1d4b186ef309da560bab8ce9889c5a8997cc11442331ca72`，
authority=`veronica-repository-owner`，record id=`d4e1bf95-ae1b-4df1-93f9-bdb94129f291`，
record Digest=`sha256:35fa796a343660c034f75dd14636e9686391ce9cc1f8b4cb22402c2300904319`。
旧规范/接受不变，旧C1义务差异的内容比较见[R31差异](R31_INPUT_DELTA.md)，不是新包fallback。

新C1五项精确选择由[完整源表](BLUEPRINT_INPUT_SCOPE.md)列全，直接等于
[r33预先固定接受预期](R33_BLUEPRINT_ACCEPTANCE.md)。新record绑定完整有序60项
有效ADR，不从新记录自选authority/id/摘要，路径或Digest本身不供信任。
当前选择是设计输入，未改变任何机器锁/CSV或来源服务。

## 全15成员与独立ADR差异

只消除旧/新revision引用作内容对比，不消除领域文字或任意ADR identity。

| 成员 | 完整比较和义务处理 |
|---|---|
| [00_ARCHITECTURE_BASELINE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/00_ARCHITECTURE_BASELINE.md) | 仅revision引用更新，原义务保持 |
| [01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) | 原Operation Authorization收敛指向增加independent original provisioning；writer和本地原子边界保持 |
| [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md) | 仅revision引用更新，原义务保持 |
| [03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md) | 仅revision引用更新，原义务保持 |
| [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md) | 新增原producer职责、先存四前置与五步次序、F6十八场景；完整旧A/B/Grant/Handling/披露要求保持 |
| [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md) | 仅revision引用更新，原义务保持 |
| [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md) | 字节相同，原义务保持 |
| [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md) | 仅revision引用更新，原义务保持 |
| [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md) | 仅revision引用更新，原义务保持 |
| [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md) | 字节相同，原义务保持 |
| [10_KERNEL_WITNESS_AND_EVALUATION.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/10_KERNEL_WITNESS_AND_EVALUATION.md) | 字节相同，原义务保持 |
| [11_ARCHITECTURE_ACCEPTANCE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/11_ARCHITECTURE_ACCEPTANCE.md) | 新增原供给边界验收要求；现行profile的R3引用改为本包有效R5，旧Grant/OAD要求保持 |
| [12_EXTENSION_AND_KERNEL_FREEZE.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/12_EXTENSION_AND_KERNEL_FREEZE.md) | 字节相同，原义务保持 |
| [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/DECISIONS.md) | 完整60有效；唯一R3→R5原位替换，59身份/Digest/payload/顺序不变；inherited仅本地比较 |
| [README.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/README.md) | 精确r33身份/包路径/Digest、15有序成员及独立接受边界；无新领域义务 |

BP03-001-R5明确替换r31当前有效R3；两份完整payload除新identity及原供给段落外
保持旧授权/Grant/source-read/own-cut及全部fixture。R3只作本地inherited/target，
R4不进入有效集；BP03R2-001-R2未替换，不能声称两项新替换。其它59份ADR
identity/Digest/payload/相对次序逐字保持。member11现行profile指向R5是当前引用
校正，不把旧R3/R4变成新包有效内容。

helper仅适配本包明确身份/一处替换的结构验证；非规范接受记录和包外预期仅
建立架构接受，不增加领域权利、真实root、source认证或运行实现。新原供给
18场景、原19个OAD来源场景与12个Grant case存在覆盖交叉，不能相加为唯一
义务总数；C2须逐叶处理完整原文，全部真实服务case仍未在本片执行。

## 全部语义增量的责任路由

E标签是本页工作分组，非正式类型/消息字段或唯一义务计数；每一原事实仍有
自身writer，consumer/enforcer仅引用并验证，不能按B行造聚合authority。

| 分组与原源 | 原owner、consumer与未证义务 |
|---|---|
| E01 member01 Operation Authorization矩阵行 | B03/BP03现有责任增加原供给收敛指向，只写自身不可变决定/current及publication/audit；不改Lineage/原source/target事实。 |
| E02 member04 producer表 | B01/Lineage提供既有canonical身份/parent/namespace/mapping/current；每个原source owner提供自己的source/material归属、current/撤销/披露；BP03治理自己的trust/read policy；部署/transport只交付和保护存储私有配置，不授领域权。 |
| E03 member04四项先存输入 | BP03供给consumer在目标binding之外独立认证既有OperationActorRef及精确lineage，核原当前provisioning授权、原source/material/current/披露和精确proposal/幂等/absence或current predecessor；缺维度不作wildcard。 |
| E04 member04 prior-root边界 | 原身份/认证及治理根的原authority保留原发行/准入责任；本profile不创造它们，不递归目标OAD/binding/同未准入请求取回的policy，不提供first-user/installer/repository-owner/service-account特例。缺根保持unresolved，原始根供给尚未实现。 |
| E05 member04次序1–2及完整R5新增段落 | 仅准备proposal不授trust/read权；BP03在先存根/原治理路径下认证原producer及actor，核精确范围/适用性/原披露。若需要own OAD，验证本地原已提交决定/current，不先通过待建目标A/B binding回取；不自动发OAD、不免适用grant/approval/Handling/披露，未知不作排除。 |
| E06 member04次序3 | 提交前重新核actor资格、source/material有效性、authorization/policy revision及全部原current；准备时快照/签名不足。相应原owner独立提供，BP03在自身边界消费。 |
| E07 member04次序4 | 仅BP03本地事务提交自己的不可变trust/read policy、absence/predecessor CAS、幂等/current及耐久publication/audit；不合并Lineage/source事务。跨owner部分工作/未知结果/未发送意图仍为各owner义务，复制字节不闭合。 |
| E08 member04次序5 | 后继普通A/B读取仍在实际披露重验独立当前trust/policy、已认证reader、原owner披露、Handling及内容/own-cut条件；publication/Inbox回执/历史成功不证明当前trust或读取许可。 |
| E09 member04重试/竞争/轮换/撤销段 | 相同payload幂等只回历史结果，变payload冲突；同authority key竞争absence至多一current。轮换/恢复由独立当前原治理授权，替代根不自证；后来限制/撤销阻断新消费，历史重放不恢复authority。 |
| E10 member04末段及F6 | 不选proof编码/签名/PKI/store/拓扑/Port，不准新Kernel类型或actor分支；source/material/服务准入、Blueprint接受、Contract/Application资格分别验收。 |
| E11 member11 Original provisioning boundary acceptance obligations | 后继C2/C3/C6对actor identity、producer authority、operation eligibility、exact applicability、current ordering、sole-writer、Kernel non-admission和成熟度各列正常及single-fault反例。Fixture可假设明示先存根，但假设不是真实根证明。 |
| E12 member11现行R5引用及完整R5旧段落 | 修正当前profile规范依据到本地有效R5；完整旧A/B、两Grant、Handling/原谓词、own-current、披露/动作重验及各自fixture保留，不能只实现新18行。原19来源case/12 Grant case与所有适用mandatories仍未执行真实服务验证。 |

## 十八个原供给场景的consumer分派

逐行消费member04 [F6](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0033/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#f6-original-provisioning-and-first-target-trust)
原表；以下工作序号不是Contract case ID或封闭判别集合。Required boundary result
按原表全文保留，表中列原场景以便反查。全部状态not_executed，不因文档选择/
accepted消费或本表分派成为通过证据。

| 工作序号 | 原场景 | 待落实owner/consumer | 状态 |
|---|---|---|---|
| P01 | Existing canonical service-principal actor and independent current identity/governance roots; exact authorized first proposal and lawful source inputs; absence comparison succeeds | BP03供给consumer及后继各A/B原owner | not_executed |
| P02 | Exact successor proposal authorized through independently current prior governance, with matching predecessor | BP03轮换consumer及原当前治理authority | not_executed |
| P03 | Only a provider credential, certificate subject or service label supplies the actor | B01认证与BP03供给consumer | not_executed |
| P04 | Same external selector but another ClientApplication, parent or source-owner scope | B01/原source owner与BP03消费者 | not_executed |
| P05 | Actor authenticates but lacks current provisioning permission | BP03原治理consumer | not_executed |
| P06 | Provisioning must first read its OAD through the target binding it is creating | BP03原治理/local OAD核验 | not_executed |
| P07 | No independently established prior Lineage/authentication or governance root exists | 原Lineage/认证/治理authority与BP03 consumer | not_executed |
| P08 | Repository ownership, a self-signed root, PID, local path or Blueprint acceptance is offered as provisioning authorization | B01/BP03拒绝项目权限代领域许可 | not_executed |
| P09 | Governance inputs are valid but original source/material currentness is missing or self-reported | 原source/material owner与BP03 verifier | not_executed |
| P10 | BP03 changes a Lineage mapping or another owner's fact while installing trust | BP03本地事务与Lineage/原source分别writer | not_executed |
| P11 | Purpose, representation, destination, environment, request or original disclosure is missing/widened | 原披露owner与BP03/A/B consumer | not_executed |
| P12 | Same idempotency identity carries a different provisioning payload | BP03本地幂等consumer | not_executed |
| P13 | Two first proposals compete for the same authority key under expected absence | BP03 authority key下current/absence consumer | not_executed |
| P14 | Actor, source, material or policy is revoked/changed after preparation and before commit | 各原current owner及BP03提交边界 | not_executed |
| P15 | An exact old provisioning retry follows a later restriction or revocation | BP03原current及重试consumer | not_executed |
| P16 | Provisioning committed earlier but an A/B disclosure prerequisite is now invalid | 后继A/B披露consumer与各原owner | not_executed |
| P17 | A certificate, storage root or provisioning request claims a new Kernel type/actor branch | 既有actor/Kernel准入边界的原owner | not_executed |
| P18 | Candidate Digest validation or Repository/PR review is offered as acceptance, real source authentication or C3 completion | C1–C7/Application验收责任方 | not_executed |

## 旧来源、实际可达范围与后继

- 原26份CSV仍是r29二十表、r30 Grant三表、r31 OAD三表；原source锚点及CT183
  162单位/379叶/431未来要求保留，不能一键改为r33或按统一offset迁移。原r30
  全域未决差异、r31全域退出/U2继续适用，R31差异里的未完成义务不能丢掉。
- 59份ADR载荷不变仅支持有明确source/owner/predicate/consumer的定向内容复用；
  消费新原供给/current前置的依赖须重核，不能把旧通过统称r33通过。
- Environment的r29、Grant来源模型的r30、BP03本地OAD/单映射来源的r31及其它
  原loader/pins保持。现有mapping分配、BP03日志、loopback service-account机制和
  reported/caller bytes读取链不提供真实原Lineage/根/治理/独立current/合法跨界披露。
  C1选择不把UNPROVEN/unverified/unresolved改为允许；本片不加stub、wrapper或新密钥。
- 新输入选择/完整包接受验证只证设计选择一致性，不执行18场景、真实来源或
  Contract Conformance/Gate。外部框架能力不产生Veronica领域authority或成熟度。

下一有限切片先建立新原供给/首次目标trust的原子source→owner→predicate→
consumer→case追溯，并明确与CT183既有r31窗口和旧Grant接口的未变/受影响依赖。
原始身份/根/当前授权输入可核后，再选单producer的有限证明载体/真实接入；
从零根genesis仍不在本profile内，缺原输入保持blocked。C4/C5/C6/C7及Application
各自等待完整适用输入和验收，不由本片选择推导通过。
