# r34 首次安装的有限原子追溯

[独立计划](../CT215_R34_INITIAL_INSTALLATION_ATOMIC_TRACE.md)限定本片。架构输入为
[C1 的完整 accepted r34](BLUEPRINT_INPUT_SCOPE.md)及[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，
15 canonical members／60 有效 ADR 同包解析。[差异分组](R34_INPUT_DELTA.md)只作
导航；不加载 Git、旧包或旧 scratch 补规范。本页／三表是 Repository 追溯，
不定义类型、wire、Key 公式、Gate、事实 owner 或外部 commissioning 权限。

## 三表、有限范围与处置

| 表 | 当前范围 |
|---|---|
| [sources](traceability/r34_installation_sources.csv) | 88 个原源审阅单位：24 直接追溯、44 保留开放依赖、20 结构 metadata |
| [obligations](traceability/r34_installation_obligations.csv) | 214 条叶／接口要求，分列原事实 owner、原输入 owner、enforcer、phase、consumer、独立 predicate 和失败 oracle；全为 not_proven_here |
| [cases](traceability/r34_installation_cases.csv) | 226 条未来要求：214 个逐叶 single-fault 与 12 个具名正常边界；全为 not_executed |

IN34 编号、subject、phase、binding_role、CSV 列与竖线多引用沿用本地审计方式，
不是新 Contract 字段或闭枚举。source 单位是段落／行段／表行／结构导航；
case 或 leaf 计数不是全域唯一义务总数、完成率或执行结果。完整原文优先。

| 同包原源 | 精确窗口与本片边界 |
|---|---|
| [member00](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/00_ARCHITECTURE_BASELINE.md#lineage-scope-and-actor-foundation) | 160–167 初始发行／既有 actor 分支；158 原身份非授权接口保开放依赖 |
| [member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#initial-installation-ownership-boundary) | 138–148 本地 writer、staging／closure／eligibility；22/26/33 原 Lineage／BP03／Audit writer 表行保接口 |
| [member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#bounded-first-installation-of-identity-and-governance-inputs) | 179–327 完整首次安装节；独立来源、精确维度、五步、Audit/current、恢复与成熟度全部有处置 |
| [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/11_ARCHITECTURE_ACCEPTANCE.md#initial-installation-boundary-acceptance-obligations) | 244–260 三种具名正例与实际逐叶单故障、原分支／非循环／closure、fixture 和阶段区分 |
| [完整 BP03-001-R6](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md#commercial-projection-admission-and-authoritative-grant-contraction) | 1358–1624 完整 canonical 块逐段处置；1475–1505 安装 profile 直接衔接新增叶，其余 Grant／原供给／A/B／旧 fixture 保 dependency_open，不声称全部重基线 |

dependency_open 表示仍约束实际 consumer、但本片没有全域逐叶退出；不是无关、
N/A 或已实现。原 r33／r31／r30 的表保持原锚点，当前 r34 全域 C2/U2 仍开放。

## owner 与适用阶段

fact_owner 表示原事实或规范边界的责任方；original_source_owner 表示本叶消费
的原输入来源；enforcer 在自身边界检查而不取得原事实 writer。实际 consumer
是既有角色而非新聚合 owner。外部 authority、deployment designation、custody、
material verifier 和每个 source/disclosure owner 各守自己的原材料，不成为
Kernel 对象。参数化 source owner 必须按精确对象／scope／representation 解析；
无法确定合法唯一来源时停止，不用一个“bootstrap authority”覆盖所有事实。

O071 只核 custody 的 installation/allocation claim/currentness。seed 前合法读取
由 O057–O064 的各原 source/disclosure owner 独立准许，其原源同时直接关联
member04 claim 步骤；consumer 明列 Lineage／BP03 input 读取方和 mandate 指定
final-read recipient，不让 custody 的 allocation 原输入代授任何披露许可。

mandate 本身由外部原 authority 委任；其绑定指向的 claim／材料／源对象事实
仍由各自原 owner 提供。两 writer 独立核同一精确 mandate 的每个维度，缺项
非 wildcard。原 source、material、Lineage、BP03 policy/current 与 audit 是不同
原输入，不能借同字节、签名、token-active 或项目身份代替各自证明。

Lineage／BP03 各自只提交本地结果、current、命名子步和耐久 publication／
expected-audit 义务。外部 claim 不代领域提交，Audit 不代 seed／closure，
publication receipt 不结 audit。before_seed、各自 prepare/write、owner_closure、
handoff_read、handoff 与 ordinary actual_consumption 分开；未来 target policy/OAD
不能成为自身初始输入。初始化写关闭不撤销仍受精确当前 mandate 准许的窄
final-read；真正交接后 commissioning-only read 失效，普通操作恢复全部原规则。

两 writer 在实际 handoff 各自再核外部 delegation、原 verification material、
claim/state continuity、Lineage identity/source/material 与 BP03 policy/authorization
的 applicable current。final-read 之后发生撤销，即使两结果／closure／terminal
claim 字节未变，也停止本次 handoff；早先 read 或关闭检查不能替这十条叶。
BP03 同样本地提交自己的 immutable result，current 槽匹配不允许改写已提交
结果；这一约束与 Lineage 对称，分别有正常与单故障要求。

两 owner 的实际状态／closed-history／rotation predecessor／recovery state 分列，
不只核 Lineage 一方。外部 custody 在两库 rollback 之外维护 claim/allocation
continuity；restore／clone／empty replacement 不获得 fresh-install 标签或离线
positive。变更 partial inputs 另需合法当前 recovery mandate，不能借旧成功开根。

## 正常要求、单故障与原验收反查

每叶 C 编号与 O 后缀一一对应，single_fault 只破坏该叶，expected_oracle 直接
依据所列原文；其它输入仅作未来 fixture 显式合法假设，不形成真实委任供给。
N 编号共享正常上下文，不把每叶相同前提重复复制成新执行证据。正常场景是
分阶段机械要求；未来执行仍须按各叶 phase 展开适用的边界和状态分支。

| 原验收面／流程 | 具名正常 case | 关联叶与实际单故障 |
|---|---|---|
| 正常 fresh installation | N01→N02→N03→N04→N05→N06；N10 独立 audit | profile/origin/mandate/claim、各本地提交／current／closure／handoff；每叶 C 独立反证，不合成全局事务 |
| same-payload partial resume | N07 | retry 的 same claim／payload、未提交子步、closed 仅历史及 mandate current；changed payload 冲突 |
| governed post-handoff rotation | N08 | recovery 的 ordinary governance、两 owner 各自 predecessor、新材料不自授权 |
| external delegation origin/currentness | N01、N02/N03、N05 | origin 及 current 各独立原 source/phase C；不是签名／token／本地路径 |
| exact owner/installation/allocation/actor | N01/N11 | 两 writer 每维 mandate C、两 owner uninitialized 与 actor C |
| lawful input disclosure | N01/N05/N11 | disclosure 精确对象／recipient／representation／原 privacy/lifecycle/Handling/approval C |
| claim uniqueness | N01/N02/N03 | claim exclusive/durable/one-use／payload／命名子步 C；合法第二步不被首步耗尽 |
| commit-time/handoff revalidation | N02/N03/N04/N06 | current 按各 owner 写入、关闭与实际交接独立重验每个 applicable 原输入的 C；final-read 后撤销单列 |
| staging versus eligibility | N02/N03/N06/N07 | Lineage staged／partial 不 ordinary eligible；handoff 每个缺项各自 C |
| local closure/final-read | N04/N05/N06 | 两 owner 各自 durable closure、凭据不可用、窄合法 final-read 可达／交接后只读权失效 C |
| expected-audit convergence | N10/N06 | audit 原认证／精确 metadata／合法 append／不可用／receipt 不结算各 C |
| restored/cloned state | N01/N09 | continuity 各 clone/snapshot/empty replacement／unknown C，closure 不可重开 |
| forbidden business effects | N11 | disclosure 的 execution-chain 明确不适用范围、禁止 OAD/WO/Run/CredentialGrant／business effect C |
| Kernel non-admission/maturity | N12 | maturity 的类型／writer／依赖／真实输入／fixture／Gate 分离各 C |

以上 N／C／O／source 在 CSV 中双向相连；member11 验收 source 直接关联这些
实际谓词和具名正常／故障，不只连“少测试”的元检查。未知或原合法路径缺失
不统一改写为业务 deny，也不判 N/A；新 seed/use 停止、handoff incomplete、
changed payload conflict、closed 只历史、不可证明 continuity 停 use/recovery
分别保持原 oracle。拒绝错误循环实现同时保留原合法窄路径的可达要求。

## 实际入口、保留依赖与后继

| 已核入口／既有追溯 | 实际边界与下一步 |
|---|---|
| [r31 mapping 组件](../../spec/contract/source_inputs/service_account_mapping/README.md)／[CT210 输入核定](LINEAGE_PRODUCER_INPUT_READINESS.md) | 只登记另行供给的 ClientApplicationServicePrincipal mapping/current；不能发行本 profile 的 governed Veronica service actor 或认证原根。原产品映射缺口保持，不用初始化 actor 顶替 |
| [r31 OAD local 组件](../../spec/contract/source_inputs/oad_local_disposition/README.md) | 只写自己的处置日志／局部 current，未发行初始 trust/read policy、没有合法 commissioning 读取或外部 current 服务 |
| [r30 Grant reader](../../spec/contract/source_inputs/capability_grant/README.md) | 旧输入／reported／独立来源未证边界保持；初始化动作明确不适用 execution Grant 链不豁免后继普通 Grant/Handling/OAD |
| [r33 原供给追溯](R33_ORIGINAL_PROVISIONING_TRACE.md) | 原 prior-root route 与后继 A/B 仍约束消费；本片新增的是独立外部委任下有限 initial establishment，不把旧 190 叶或 218 要求升为 r34 通过 |

当前未见这些入口具备原 commissioning producer、独立真实 mandate/material、
合法认证/disclosure、claim custody/current-continuity 供给或消费者链路；核查
限仓库已声明入口，不断言项目外不存在。未启动 provider 或探测未知后台。
此有限追溯可完成，真实初始化不可由合成 fixture、accepted tuple 或本表补权。

后继优先核单个独立 commissioning 输入／claim 接口的可信原供给和可验证边界，
再选明确 owner 的 C3 载体与 consumer；无真实材料时可验证机械约束，必须
明示假设及 blocked 输入，不称来源认证或实际安装已完成。旧 29 CSV／C1 四实质／
机器／Blueprint 均保持；新三表单列 r34，C2/U2/C3–C7 和 Application 不退出。
