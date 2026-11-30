# r36 Provider 原事实与两配置角色的当前处置

[计划](../CT314_R36_PROVIDER_DISPOSITION.md)限定有限C2规范处置。
唯一架构输入为[完整accepted r36 C1](BLUEPRINT_INPUT_SCOPE.md)及其
[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。member03/BP02-004-R2明确
既有Provider Lifecycle Authority唯一写Veronica normalized definition、external
service projection、immutable binding；member09/BP02R3-001-R2明确两种配置
role及无环顺序。外部issuer、Lineage、BP03、BP04与Audit各保原owner。

## 范围与证据读取

[逐父表](traceability/r36_provider_disposition.csv)按旧bp02_obligations的
M03-U0035/MD-U0610/M09-U0012/U0013/U0014反边求并：O-02-0174..0181、
0497..0533、0759..0761，共48父。原16列逐值保留，其旧blocked/definition_gap
及原预期只说明原输入；当前追加列给出r36 owner/角色与工作关系。三原fact
writer已由r36明确，不再派发相同架构决定；不据此把旧状态改为pass。
48不是全Provider、BP02或传递父项，不免除其它原父和完整C2/C3退出条件。

[工作表](traceability/r36_provider_work.csv)分110个工作组，
[来源表](traceability/r36_provider_sources.csv)保61处完整原文/当前位置；
direct/context分开反查。三个原fact分别分key、五原子成员、absence/successor/
重放冲突；新增角色/事务对旧消费字段只作context，不冒充其直接实现。
重复的P1–P7在member03、member09和两个ADR共四处出现，只是同一七要求，
不是28独立case。全部工作C3 open、case not_executed；工作组、边及来源
计数不是原子穷尽或Contract通过。标题/表头作导航，原文字证据不认证真实源。

## 原fact、原源与两角色

每个ProviderDefinitionRef、ExternalProviderServiceRef、ProviderBindingRef所指
Veronica事实都有自身allocation内non-recycled identity/key、exact lineage/
scope与immutable revision/Digest，无跨fact共head。初发比authoritative absence，
successor比自身exact current；identity/namespace claim、immutable revision、
own current slot、idempotency disposition、durable publication intent在该key
同事务。同request/payload回原结果，变payload/identity冲突/stale/widened或
cross-lineage冲突。持久原子性是要求，文档与旧serial模型不证明已实现。
发行不是current binding use/revocation决定，更不是activation/Credential/
Lease/dispatch/admission/qualification许可。

外部issuer保原service facts/current；Veronica只拥有projection及verification/
disposition knowledge。完整投影绑定独立issuer、source identity/revision、
content或protected integrity、governing lineage、verification与适用current
inputs。required authenticity/mapping/disclosure/revocation/current未知，不能
得到positive projection或usable binding；matching name/Digest不是认证。
需要的canonical actor/identity/mapping由Lineage独立建立，projection引用，
不能代写Lineage，也不能使Lineage代写Provider。BP03 trust/read/Credential/
data/isolation/auth与BP04 physical/dispatch输入仍独立；缺根不默认N/A。

binding仅在exact definition、external projection、profiles、scope、definition-
bound basis均可取得且current适用后发行，不依未来binding/activation/runtime。
保exact Ref含义及原scope；原binding的每个field仍有单独父工作，私有对象
不能替代原Ref，较窄scope也不凭空授权。

ProviderConfigurationRevision每个non-recycled identity固定一种role，自有
current slot，遵common governed-decision rule；改role须新identity。

- definition-bound basis命名exact definition、external projection、profiles、
  scope及解释binding所需的immutable非secret/protected refs；无binding/
  activation/instance依赖。它是inert解释材料，不收active runtime配置决定，
  不单独支持activation；binding发行前核其current和适用BP02 disposition。
- binding-bound runtime配置引用已发行binding、其definition和exact basis，
  profiles、protected endpoint/transport/Credential refs及purpose、non-secret
  settings、scope、Digest；解释/scope与binding/basis一致。只有此role可收
  既有active/inactive/denied/unresolved配置决定，保原installation或独立external
  integration与BP03前置，配置不嵌secret。

顺序为definition与projection → inert basis → binding → runtime配置 → 适用
配置/activation决定。任何future-ref循环、原位改role或private对象代Ref均拒。
superseded/withdrawn/mismatch/unknown required basis/binding/source/current阻
新下游；变解释需new exact basis/binding/runtime refs及适用新decisions，换
pointer或cache成功不保资格。保历史与BP04在途对账，不将旧结果恢复为许可。

原配置四outcome与activation五outcome分开；activation保configuration/binding/
instance/resource、scope/purpose/admission、BP03及BP04 capacity/Lease/fence和
expected-current。只有current activation、Dispatchability和final auth共同
满足才work，heartbeat不reactivate。drain禁新work并核全inflight；revocation
即禁新use，stop/destruction未知不等proven cleanup。binding/config/scope/
admitted purpose变化需new activation，minimum-test与formal决定不能互移。

## CT442 BP00 原子追溯

[member01 第 31 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L31)
分配三种原事实、各自的原子提交及下游顺序。来源表的 `S-fact` 是 110 个工作的
context 边。以下 39 行关联 39 个既有工作，直接来源列与工作表一致。源 ID 可在
[来源表](traceability/r36_provider_sources.csv)中反查
[member03](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md#L187)、
[member09](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md#L123)
和[两项有效 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md)
的逐行原文。原父、工作和 P1–P7 仍按各表保持 `open` / `not_executed`。

### 原事实发行与独立提交

本段三种事实的发行、选择、提交、恢复和意图持有均归 BP02 Provider Lifecycle
Authority。发行、历史恢复与生命周期消费各自按表中的适用阶段判断。

| 工作 | 直接来源 | 适用条件及单故障 | 强制 C3 待验证关系 |
|---|---|---|---|
| PV-W046 | F-owner / AF-owner / F-commit / AF-commit | 仅既有 owner 发行 normalized definition；非 owner 发行拒绝 | issuer 与 allocation、原 key 和提交结果绑定 |
| PV-W047 | F-owner / AF-owner / F-commit / AF-commit | 仅既有 owner 发行 Veronica external-service projection；冒领源 issuer 权力拒绝 | issuer、已验证源输入与投影发行结果绑定 |
| PV-W048 | F-owner / AF-owner / F-commit / AF-commit | exact 前置满足后仅既有 owner 发行 immutable binding；consumer 自发拒绝 | issuer、五组 exact 前置与提交结果绑定 |
| PV-W049 | F-owner / AF-owner | definition 选择自身 non-recycled identity/key、exact lineage/scope 和 immutable revision/Digest；复用 identity 或跨事实共 head 冲突 | 已有类型及 key 比较，仍缺登记连续性与独立 head |
| PV-W050 | F-commit / AF-commit | definition 首次提交缺 identity/namespace claim 则整体失败 | own key 内 claim 与其余四成员同提交 |
| PV-W051 | F-commit / AF-commit | definition 提交缺 immutable revision 则整体失败 | revision 与其余四成员同提交 |
| PV-W052 | F-commit / AF-commit | definition 提交缺 own current slot 则整体失败 | own current 与其余四成员同提交 |
| PV-W053 | F-commit / AF-commit | definition 提交缺 idempotency disposition 则整体失败 | request/payload 与结果同提交 |
| PV-W054 | F-commit / AF-commit | definition 提交缺 durable publication intent 则整体失败 | 义务同提交及按原结果恢复 |
| PV-W055 | F-commit / AF-commit / C-common | 初发比较 own key 的 authoritative absence；successor 比 own exact current；重放按下文 | absence、CAS、冲突、结果未知及重放 |
| PV-W056 | F-owner / AF-owner | projection 选择自身 non-recycled identity/key、exact lineage/scope 和 immutable revision/Digest；以同名替换 identity 或跨事实共 head 冲突 | 已有类型及 key 比较，仍缺登记连续性与独立 head |
| PV-W057 | F-commit / AF-commit | projection 首次提交缺 identity/namespace claim 则整体失败 | own key 内 claim 与其余四成员同提交 |
| PV-W058 | F-commit / AF-commit | projection 提交缺 immutable revision 则整体失败 | revision 与其余四成员同提交 |
| PV-W059 | F-commit / AF-commit | projection 提交缺 own current slot 则整体失败 | own current 与其余四成员同提交 |
| PV-W060 | F-commit / AF-commit | projection 提交缺 idempotency disposition 则整体失败 | request/payload 与结果同提交 |
| PV-W061 | F-commit / AF-commit | projection 提交缺 durable publication intent 则整体失败 | 义务同提交及按原结果恢复 |
| PV-W062 | F-commit / AF-commit / C-common | 初发比较 own key 的 authoritative absence；successor 比 own exact current；重放按下文 | absence、CAS、冲突、结果未知及重放 |
| PV-W063 | F-owner / AF-owner | binding 选择自身 non-recycled identity/key、exact lineage/scope 和 immutable revision/Digest；私有 ID 替代或跨事实共 head 冲突 | 已有类型及 key 比较，仍缺登记连续性与独立 head |
| PV-W064 | F-commit / AF-commit | binding 首次提交缺 identity/namespace claim 则整体失败 | own key 内 claim 与其余四成员同提交 |
| PV-W065 | F-commit / AF-commit | binding 提交缺 immutable revision 则整体失败 | revision 与其余四成员同提交 |
| PV-W066 | F-commit / AF-commit | binding 提交缺 own current slot 则整体失败 | own current 与其余四成员同提交 |
| PV-W067 | F-commit / AF-commit | binding 提交缺 idempotency disposition 则整体失败 | request/payload 与结果同提交 |
| PV-W068 | F-commit / AF-commit | binding 提交缺 durable publication intent 则整体失败 | 义务同提交及按原结果恢复 |
| PV-W069 | F-commit / AF-commit / C-common | 初发比较 own key 的 authoritative absence；successor 比 own exact current；重放按下文 | absence、CAS、冲突、结果未知及重放 |
| PV-W070 | F-commit / AF-commit | 发事实与 exact immutable 输入上的 binding use/revocation 决定分开；从发行推 activation、Credential、Lease、dispatch、admission 或 qualification 均拒绝 | 发行结果与各独立消费决定的机器隔离 |

各事实在自身 key 下对同 request、同 payload 返回原结果，保留原发布义务。各自
隔离验证 payload 改变、identity 冲突、predecessor 过期、scope 扩大及 lineage
冲突。任一提交成员失败时原状态完整保留。提交结果未知时查权威历史，absence 或
current 无法确定即阻新写。恢复历史不刷新 current 或消费许可。提交边界不包含外部
issuer、Lineage、BP03 或 BP04 的写入。

### 独立原源、binding 前置与配置顺序

| 工作 | 直接来源 | 适用条件及单故障 | 强制 C3 待验证关系 |
|---|---|---|---|
| PV-W071 | F-source / AF-source | 投影绑定独立 original issuer；错 issuer 阻正向投影 | 原 issuer 保原 service facts/current，投影只拥有 verification/disposition 知识；补独立认证 |
| PV-W072 | F-source / AF-source | 投影绑定 exact source identity/revision；替换任一值阻正向投影 | 将可信源选择与不可变投影绑定 |
| PV-W073 | F-source / AF-source | 投影绑定源内容或 protected integrity；匹配名称或自报 Digest 无法推进候选 observation | 可信完整性到原源内容的验证 |
| PV-W074 | F-source / AF-source | 投影绑定 governing lineage；错 lineage 关闭正向路径 | 可信 lineage 及 mapping 与源对应 |
| PV-W075 | F-source / AF-source | 投影绑定 source verification；未知真实性或披露阻正向投影及新 usable binding | 可信 source verification 与合法披露 |
| PV-W076 | F-source / AF-source | 投影绑定适用 currentness 输入；撤销状态或 currentness 未知则阻新正向结果 | 独立原 source head、撤销与投影复验 |
| PV-W077 | F-independent / AF-independent | source seam 要求时先由 Lineage Authority 独立建立 canonical actor/identity/mapping；缺所需 mapping 阻正向结果 | exact Lineage facts 的可信读取和引用，外部标识与 Adapter 对象保留为受保护观察 |
| PV-W078 | F-independent / AF-independent | 实际适用关口仍由 BP03 提供 source trust/read、Credential、data、isolation、authorization，BP04 提供 physical/dispatch；缺根或缺输入保持未决 | 按关口逐项验证独立引入的前置及 owner |
| PV-W079 | F-order / AF-order | binding 发行前 exact definition 可取得且当前适用；错 Ref 阻发行 | 原 definition 的合法读取、exact 选择及当前适用 |
| PV-W080 | F-order / AF-order | binding 发行前 exact external-service projection 可取得且当前适用；过期投影阻发行 | 原投影的合法读取、exact 选择及当前适用 |
| PV-W081 | F-order / AF-order | binding 发行前所需 exact profiles 可取得且当前适用；缺一个所需 profile 阻发行 | 完整 profiles 与发行输入的精确绑定 |
| PV-W082 | F-order / AF-order | binding 发行前 exact scope 可取得且当前适用；scope 漂移阻发行 | scope 精确覆盖与当前适用 |
| PV-W083 | F-order / AF-order | binding 发行前 exact definition-bound basis revisions 可取得且当前适用；未知 basis head 或 BP02 disposition 阻发行 | basis 原内容、精确引用及适用 current 的独立验证 |
| PV-W101 | C-order / AC-order | definition 与 projection → inert basis → binding → binding-bound runtime → 适用配置/activation 决定；任一 future-ref 环阻新下游 | exact refs、固定 role 及前置状态的实际顺序验证 |

PV-W079–083 的各个前置均单独检查未来 binding、activation 或后继 runtime 配置
依赖。原 source 的真实性、mapping、披露、撤销及 currentness 中任一所需输入未知，
候选观察保持 unresolved。历史投影或 binding 的恢复保留原 refs、顺序和结果。
basis、binding、source 或 current predicate 过期、撤回、不匹配或未知时停止新下游
使用。解释变化需要新的 exact basis/binding/runtime refs 和适用决定，同时保留
历史与 BP04 对账。

### 当前实现与可派发缺口

[Provider 有限内容关系](../../spec/contract/source_inputs/provider_r36/provider.py)
比较同一组完整 canonical expected/actual 值及 typed fact key。组件已编码三种
fact kind 的区分与局部 immutable 内容约束。现有
[source/current checkpoint](../../spec/contract/source_inputs/provider_r36/README.md#sourcecurrent-composition)
先核合成源输入及顺序、lineage 和 exact refs，再比较 binding、configuration、
scope、lineage、purpose 及当前观察。结果保持 unresolved 及无权限。

可独立派发的 Provider C3 缺口是原事实发行的机器关系。应按 own key 验证 absence、
successor CAS、五成员原子性、冲突及未知结果恢复，并保留可信 source/Lineage、
合法读取、实际发布及物理事务的独立验收。配置与 activation 按 member09 的
适用前置继续核定。此追溯范围限于 BP00 Provider 分配及其直接落点。

[CT444](../CT444_R36_PROVIDER_DEFINITION_ISSUANCE.md)（有限 C3）
在单个独立选定 definition key 的本地 SQLite 事务验证 PV-W046、PV-W049–055、
PV-W070 的有限关系。覆盖五个提交成员、same-key exact predecessor、
same-request 历史恢复及 pending intent。真实发行权威、合法读取、物理持久性、
projection 与 binding 交付以及 Outbox 投递仍待验证。

[CT445](../CT445_R36_PROVIDER_PROJECTION_SOURCE_BINDING.md)（有限 C3）
覆盖 PV-W047、PV-W056、PV-W071–078 的局部输入关系。必须使候选投影、source
observation 与原 trust/read 观察绑定到同一份原源、完整 lineage 及读取边界，输
出保留 unresolved。真实 Lineage mapping、原 owner 认证和合法读取、投影发行事务
及后续 binding 仍待验证。

[CT446](../CT446_R36_PROVIDER_SOURCE_OBSERVED_DISCLOSURE.md)（有限 C3）
接续 PV-W075、PV-W076、PV-W078。共用原源验证严格核实际披露标志，阻断
source/current 及其后继组合的错误复验。鉴权、真实 current 和合法披露证据仍由原 owner 提供。

[CT466](../CT466_R36_PROVIDER_PROJECTION_ISSUANCE.md)（accepted，有限 C3）接续
PV-W047、PV-W056–062 和 PV-W070–078。把精确源和 disclosure 观察的
checkpoint Digest 连到单投影 key 的五成员提交，验证自身后继和原回执恢复。
真实原源证明、合法读取、实际发布和 binding 发行仍有后继验收。

[CT468](../CT468_R36_PROVIDER_BINDING_PREREQUISITES.md)（accepted，有限 C3）关联
PV-W048、PV-W079–083、PV-W101。五组引用保持独立，inert basis 的内容绑定定义、
投影、Profiles 和 scope。每个观察在精确引用、cut 及 lineage/scope 中比较。
后续接发行事务、可信原源和适用读取。

[CT469](../CT469_R36_PROVIDER_BINDING_ISSUANCE.md)（accepted，有限 C3）关联 PV-W048、
PV-W063–070 与 PV-W079–083。把五组前置的独立选定与观察绑定单 Binding key
事务，核精确前驱、不可变引用、原待发布义务及历史恢复。原来源、合法读、
物理提交、实际发布和独立使用决定仍待验收。

[CT470](../CT470_R36_PROVIDER_BINDING_LOCAL_CURRENT.md)（accepted，有限 C3）关联
PV-W063、PV-W066、PV-W069–070。从单 Binding key 的完整本地日志比较独立选定的
当前事件及不可变事实。原来源、合法读与独立使用决定分别验收。

[CT471](../CT471_R36_PROVIDER_BINDING_USE_CHECK.md)（accepted，有限 C3）关联
PV-W063、PV-W069、PV-W070、PV-W076、PV-W078–083。对照显式 BP02 决定、精确
Binding 和两侧选定的决定观察。使用分支重核五组所需前置，撤销阻止新用。

[CT472](../CT472_R36_PROVIDER_PROJECTION_LOCAL_CURRENT.md)（accepted，有限 C3）关联
PV-W056、PV-W059、PV-W071–078、PV-W080。对照独立本地 head、原发行摘要和
本次读观察，要求原源修订、内容完整性及 scope/lineage 保持关联。

[CT473](../CT473_R36_PROVIDER_BINDING_PROJECTION_USE.md)（accepted，有限 C3）关联
PV-W070、PV-W071–078、PV-W080。将本地原源读检查点接到正向决定采用的投影前置，
核 exact ref、scope 和 lineage。撤销分支独立阻断。

## CT474 Binding 使用或撤销决定的原子追溯

精确来源取 member01、member03、member09 及两项有效 ADR。来源 ID 与工作 ID 保留
[来源表](traceability/r36_provider_sources.csv) 和[工作表](traceability/r36_provider_work.csv)
原关系。本表的“关联工作”定位现有义务和适用上下文。`C-common` 的直接工作是
PV-W055、PV-W062、PV-W069。该条款明定适用于 member09 下列治理决定，
`AC-adopt` 明列 Provider 配置和激活。普通 Binding 决定引用这些规则之前须核定
具体适用依据。`F-use` 和 `AF-retained` 提供直接原文依据，其在原表既有的 context
分类照录。[切片计划](../CT474_R36_PROVIDER_BINDING_DECISION_TRACE.md)

member01 第 30 行直接将 Provider binding/configuration 生命周期投影交给 BP02
选定的 Lifecycle Authority，提交一个生命周期决定，在适用状态转换时包含其
唯一状态 revision 和当前 slot，并提交待发布义务。第 31 行另定三个原事实各自的
key 与事务成员。[member01 第 30 行](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L30)

| 原子要求 | 来源与精确区间 | 关联工作 | 适用阶段与反例 |
|---|---|---|---|
| 只有显式 BP02 生命周期决定表达当前 Binding 使用或撤销 | member01 第 30 行、`F-use` 171–178、`AF-retained` 1193–1199、`F-commit` 202–204、`AF-commit` 1233–1235 | PV-W003、PV-W070 | BP02 产生决定，消费方读取与本次精确 Binding 相符的结果。发行、成功重放或本地 head 单独存在均不足。 |
| 不可变 subject 保留原 revision、内容与完整语义 | `F-refs` 157–163、`F-use` 171–173、`C-common` 15–18 | PV-W003–008、PV-W063、PV-W070 | 在请求与读取决定时分别核 Binding、definition、投影、profiles、scope 和不可变配置引用。改一项引用、偷换 Digest 或缺 Scope 均阻新用。 |
| 私有观察不能产生、刷新、恢复或扩张当前决定 | `F-use` 173–178、`AF-retained` 1195–1199、1213–1215 | PV-W003、PV-W070、PV-W107、PV-W109 | 消费时，进程、配置存在、可达性、Credential、模型、Endpoint、缓存、旧成功、回调或自报均不能替代原判断。 |
| 适用的每个当前输入独立核定 | `F-use` 171–181、`F-source` 206–213、`F-independent` 215–221、`C-order` 126–129 | PV-W070–083、PV-W102、PV-W109 | 决定和实际动作分别核所需来源、撤回与作用范围。外部 issuer 保原服务事实及当前处置，BP02 保投影及验证知识。真实性、映射、披露、撤回或当前性未知均阻新用，各独立权威保持自己的职责。 |
| member09 治理请求绑定 actor、精确 subject、scope/lineage 和 purpose | `C-common` 15–21、`F-use` 171–178 | PV-W003、PV-W007、PV-W069、PV-W070 | 在共用规则适用的请求中核必需维度。禁止把缺席维度当通配或复用其它作用域、lineage 或目的。普通 Binding 决定的生产者请求输入仍须核定。 |
| member09 治理请求绑定 operation、载荷 Digest、幂等身份、适用 policy 和当前输入修订 | `C-common` 17–21、`F-use` 171–173 | PV-W069、PV-W070、PV-W078 | 在共用规则覆盖的创建/后继中核精确请求。普通 Binding 决定明定核适用当前输入，其生产请求标识和 policy 选择须另核权威依据。 |
| member09 治理记录有不可变身份、修订及 Digest，并按创建或后继比较原状态 | `C-common` 15–21、`AC-adopt` 3480、`F-commit` 197–204 | PV-W063、PV-W066、PV-W069、PV-W070 | 对共用规则覆盖的记录，创建比较权威缺席，后继比较自身精确前驱。普通 Binding 决定的现行状态提交见 member01 第 30 行，其精确比较规则须另核。Binding 原事实水位只证明自身状态。 |
| 生命周期事务提交决定、适用时的唯一状态 revision 与当前 slot、待发布义务 | member01 第 30 行、`C-common` 23–25、`AC-adopt` 3480、`F-commit` 202–204 | PV-W067–070 | 生命周期 owner 的提交按 member01 第 30 行校验，独立于第 31 行原事实事务。member09 所列治理决定另核授权后继及幂等 claim。普通 Binding 决定的幂等成员适用性须另核。 |
| member09 治理决定同键同载荷重放保原结果，竞争与不一致失败 | `C-common` 26–31、`AF-retained` 1197–1199 | PV-W069、PV-W070、PV-W109 | 共用规则覆盖的决定不因重放刷新许可，过期前驱、改内容、Digest/lineage 错配或竞争不产生第二个正向 head。普通 Binding 消费须保历史，其重放请求编码及比较关系须另核。 |
| member09 治理决定的 denied/unresolved 记录保留，适用后继另验 | `C-common` 28–31、`C-order` 126–129 | PV-W070、PV-W102、PV-W109 | 在共用规则覆盖的决定中区分负向/未决记录及成功状态转换。普通 Binding 对未知或撤回输入阻新用，决定 outcome 的具体枚举须另核。 |
| 撤销阻新用，保留历史、用量和物理不确定性 | `AF-retained` 1193–1199、`C-common` 30–31、`C-drain` 92–97 | PV-W041、PV-W070、PV-W109–110 | 消费已撤销输入时立即阻新用。撤销不撤掉在途事实，不证明无资源。BP04 独立对账，恢复原回执不恢复授权。 |
| 跨 owner 消费沿发布、应用与对账处理 | member01 第 93、99–105、111–116 行、`C-common` 23–26、`F-use` 180–185、`C-order` 129–131 | PV-W070、PV-W078、PV-W103、PV-W110 | 各 owner 保自己的结果和应用观察。分别保留提交、待发布、消费确认所需的知识。仅见待发布义务或某一方已应用时，另一方当前性仍须验证。 |
| 活跃配置、激活、Dispatchability 和最终授权保独立关口 | `C-decisions` 80–90、`C-order` 123–131、`AF-commit` 1233–1235 | PV-W023–027、PV-W028–040、PV-W070、PV-W100、PV-W103、PV-W110 | 只在各自实际消费点应用。激活单独核适用 admission、BP03、capacity 与 Lease/fencing，实际工作须联合当前激活、Dispatchability 及最终授权。 |
| 审计按适用受治理动作处理 | `S-audit` 35、`F-use` 180–185 | PV-W070、PV-W078 | 适用审计时区分同上下文原子写入和跨上下文 expected-audit 义务。Audit Append Authority 不能代 BP02 变更决定。 |

CT471–CT473 只覆盖合成决定、有限投影内容和本地读取比较。后继 C3 应首先确定
适用 BP02 决定生产者的原请求、决定当前载体、历史载体及消费点。当前内容没有
锁定 Binding 使用或撤销决定的请求及 outcome 枚举、治理事务的附加成员、具体
编码、日志键或跨 owner 当前证据链。先实现有直接依据且不依赖上述待定事项的
原决定关系，确认共同治理规则适用范围后再编码扩展字段和行为。原工作、父义务
及案例为 `open` / `not_executed`。

[CT475](../CT475_R36_PROVIDER_BINDING_DECISION_STORE.md)（accepted，有限 C3）关联
PV-W063、PV-W069–070、PV-W078、PV-W109–110。单个有限决定日志核适用决定、唯一
状态 revision/current slot 和待发布义务同提交。当前切点与历史回执分别读取。

[CT476](../CT476_R36_PROVIDER_BINDING_DECISION_CONSUMER.md)（in_progress，有限 C3）关联
PV-W063、PV-W069–070、PV-W075–076、PV-W078、PV-W109–110。从原本地决定日志
读取当前正文和比较切点，接 Binding 与所需投影。三个日志各读自己的快照。

## 已有子覆盖和具体 C3 后继

[CT10](../../spec/contract/candidates/provider_v1/ENCODING.md)只证r27 normalized
native refs、合成BP02 lifecycle/current消费和CT09身份子边；它不发行真实原
fact、source trust或configuration/activation。其protected fixture owner不是
真实issuer认证，matching Digest/current pointer不等外源current。
[CT40](../../spec/contract/candidates/provider_lifecycle_v1/ENCODING.md)确有r27
有限合成配置内容、独立配置/activation checkpoints和unknown拒绝，但其旧
“earlier opaque configuration inputs”不是r36两role的完整typed producer。
未证明真实bridge认证/完整性、durable identity/事务或物理cleanup。旧机制
保原有限范围，不重跑未变suite，不因r36 owner已明升格旧pass。

后继C3须明确：三个原fact完整typed内容/canonical integrity、独立选择及
exact refs/lineage/scope连接；原外部issuer/identity/content、独立Lineage/
verification/current/合法披露与BP03/BP04输入的认证及排序关系；各fact key下
authoritative absence/CAS、全部原子成员、幂等payload/未知提交恢复和发布关系；
两role不可变身份、逐字段schema、basis无future依赖、runtime与basis/binding
的全内容/Ref/scope一致性；适用BP02 disposition和installation/integration/
BP03不同phase、current/drift/new-use/在途恢复与新activation关系；四处P1–P7
独立fixtures及拒绝/unknown/replay/竞争断言。不能用reported Boolean、自报
Digest、未部署或现有旧组件代缺规范，不能擅选registry/SDK/wire或信任根。
真实producer/持久实现与实际执行、适用Gate是后继独立验收。

## 全域后继及停止边界

Memory强制C3仍open；继续OAD/use共同key和Scenario exact-selection的原父/
新增规范迁移，再核Memory/OAD传递影响，独立更新CT309原r34计划后恢复
其297父，保其它808原BP01父。当前48父/新增Provider规范不证明完整传递闭包。
完整C2/C3仍in_progress；独立信任、真实source/current/合法读、持久事务、
OS/kernel/资源硬界与运行/Gate前置未闭，安装执行关闭。
