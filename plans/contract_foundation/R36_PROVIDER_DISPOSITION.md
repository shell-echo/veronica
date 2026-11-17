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
