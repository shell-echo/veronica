# 单一 commissioning mandate 的输入、认证边界与有限内容实现

[CT216 独立计划](../CT216_COMMISSIONING_MANDATE_INPUT.md)限定本片。唯一上游是
[C1 的完整 accepted r34](BLUEPRINT_INPUT_SCOPE.md)及[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)，
15 成员／60 有效 ADR，不从 Git 或目录顺序挑选 authority。
[CT215 原文／逐叶追溯](R34_INITIAL_INSTALLATION_TRACE.md)只是导航，原文优先。

## 真实供给与当前可达范围

| 已核材料／入口 | 事实与实际边界 |
|---|---|
| r34 member04:190–208／原 IN34-O003–O050 | 外部合法 designation／delegation／material/current 和每维精确 binding 必须独立供给；r34 接受 tuple 只验证架构内容，不能供原委任 |
| [旧 mapping](../../spec/contract/source_inputs/service_account_mapping/README.md)／[CT210 核定](LINEAGE_PRODUCER_INPUT_READINESS.md) | 原 r31 测试构造的产品 service-principal mapping/current 不是本 profile 初始 service actor producer，也不认证外部 mandate |
| [OAD local](../../spec/contract/source_inputs/oad_local_disposition/README.md) | 只有 BP03 本地处置／current mechanics，无初始 policy writer、独立治理根或合法 commissioning read |
| [临时 provider 探针](../../tools/auth_probe/service_account_probe.py) | 已结束的合成 loopback credential/introspection 机制，不提供 deployment designation、Lineage 身份／namespace 或合法 current 撤销来源；本片不启动 provider |
| 当前候选／工具源文件盘点 | 未见上述原 mandate producer、独立认证/current 服务、custody 供给或实际初始化 writer caller；核查限仓库声明入口，不探测私人凭据／未知后台，不断言项目外不存在 |

因此可实现的是[未发行 typed 内容组件](../../spec/contract/source_inputs/commissioning_mandate/README.md)，
真实来源接入仍 `blocked / original-commissioning-inputs-missing`。本片不新建
外部 authority、主体／realm、密钥、namespace allocation、governance record 或
claim 服务。owner 的工程委托也不充当该外部合法 delegation。

## 原义务到有限内容绑定

以下字段是私有候选编码，不是 Blueprint 字段补充、Kernel 类型或最终公共
Contract。每个对象都完整闭合／无补值；每个 consumer 提供自己的完整预期。
所指原事实的真实性／当前性与合法获取仍各归原 owner，不能由同字节相等代证。

| 原输入／CT215 定位 | 内容载体／校验 consumer | 真实证明仍由谁供给 |
|---|---|---|
| designation／原 authority／认证路径，O003–O007 | issuer.authority/designation/principal/verifier；逐 writer 比完整预期 | 部署组织的独立 designation、外部原 delegation authority 及对应 verifier/material 原来源 |
| installation／state allocation，O008/O009 及 BP03 对应叶 | installation/state_allocation；不作新 Kernel ID | 原 commissioning authority／独立 custody 的原始分配与 continuity |
| environment／两 owner 边界，O010–O012 | environment／owners.lineage/bp03 各 role 与 boundary Ref | 原 mandate 及各原 owner 的精确边界供给 |
| admitted Blueprint meaning，O013 | blueprint 精确 r34 revision/Digest 与 launcher 固定五项接受输入 | 架构接受只供含义；外部委任自身的准许仍由其原 authority 证明 |
| commissioning identity/verifier，O014–O015 | issuer.principal/verifier 与明确 designation 原引用 | 原 issuer/verifier、合法材料交付及当前撤销来源 |
| 初始 governed Veronica service actor，O016 及 O051–O056 | initial_actor.kind/完整 identity／namespace_source/authentication_source | Lineage 原 writer 与 commissioning delegation；provider subject 不自动成为 canonical actor |
| original source ownership/scope，O017 | sources[].source.identity 的原 namespace owner 与 scope | 每个精确 source 原 owner；未知 namespace 不准入 |
| original material ownership/scope，O018 | sources[].material.identity 与 material_scope | 对应原 material authority，不把 source owner 泛化成所有 key/current owner |
| exact policy/actions，O019–O020 | initial_policy planned Ref／action-scope pairs | BP03 原 writer 及外部当前委任；字符串不证明 action 是合法管理操作 |
| recipients/representations，O021–O022／O057–O064 | disclosures 每个 source/recipient/representation/phase/action | 各原 disclosure owner；Handling/approval/privacy/lifecycle 等仍独立适用 |
| validity/revocation，O023–O024 | validity 的声明窗口／revocation_inputs 原 Ref | 原 authority 的独立 current／撤销及实际时间来源；caller 时间不能代证 |
| claim/idempotency/payload，O025–O027 | claim 的 custody/reference/idempotency/substeps；seed_payloads 与实际两份 seed bytes | 原 custody 的 durable exclusive one-use／state continuity，原 writer 的真实 payload/比较/原子准入 |
| 同一 mandate／缺维度非 wildcard，O008–O047／O049 | 每 writer 独立完整 expectation；compare_writers 要相同 canonical mandate | 实际可信预期供给与两 owner 当界原输入仍须另核，不能从被求内容自选 |

上表 O 后缀为原 Lineage 20 维起点；BP03 对应同义叶分别独立约束其边界，
不能只验证一方。原表／精确行段不改、不重标机器通过。mandate_identity 声明
四元 tuple 与 issuer 名称的一致性只检内部内容，不认证 namespace allocation。
initial_actor／planned policy 的实际 namespace 显式保留并与预期比，不用
Lineage/BP03 role label 自造 canonical namespace；原 registry/issuer 资格仍未证。

## 可执行边界与未证事项

Schema／JCS／既有有界 parser 处理内容，代码只新增该有限 profile 的原关系
和比较，不引入 Pydantic、JWT、签名／PKI、KMS、数据库或新外部 provider。
方案比较与原工具版本／准入复用见独立计划；技术资料不是 Veronica 权威。
Ref 原 namespace/identity/revision/Digest 的声明一致性不能取代原 source/cut。
source references 只作为数据，没有 locator 解引用或从服务名反选 authority。

固定未证项涵盖原 designation/delegation、source/verifier authenticity、独立
current/actual-boundary ordering、原 disclosure/applicability、claim/continuity、
seed semantics/owner admission。比较值明确不是授权 Decision 或可用 root；
即使 source/current 输入未知、调用方自供完全相同 expectation／历史签名／
active token 字样，也没有授权成功分支。额外成功 Boolean 不被 Schema 接受。

内容检查捕获完整 byte selection／每维／实际 seed／显式时间／双 writer
差异，不能认证 payload 内部身份/政策意义、真实来源、输入合法披露或原子
use。两 writer 只通过独立各自期待内容的比较，不共享 fact writer 或事务；
从未消费任何 named substep。后继须另核合法原认证/current/可达 producer，
再接每 owner 的实际 admission／commit／closure／handoff，不给本内容结果
附一个 reported trusted 旗标补权。C2/U2/C3–C7／Gate/Application 仍开放。
