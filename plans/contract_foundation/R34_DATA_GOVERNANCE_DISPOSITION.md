# BP03R2 原680父的当前r34语义、来源与缺项

[CT297](../CT297_R34_DATA_GOVERNANCE_DISPOSITION.md)按[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
处理原 O-03R2-0001..0680 全680父，覆盖分类/Handling、Consent/Privacy、Lifecycle、
Export及其原owner/失败/阶段边界。它是当前C2有限处置，不是R2当前唯一义务总数、
真实source/consumer实现、完整C2/C3/C4或平台Gate通过。原148来源/680行保持原r29锚点。

## 三表、原字段与双向关系

| 当前资产 | 范围与精确含义 |
|---|---|
| [逐父处置](traceability/r34_data_governance_disposition.csv) | 680父保原ID、source units、owner、consumer、binding role、surface及原适用性，给当前predicate/phase/解释/工作/上下文/已有机器子覆盖。legacy_record_ref指向未改原表中的完整16列，含原三case列、notes/followup/旧实现状态；不靠Git恢复任何当前含义。 |
| [必要工作与scoped引用](traceability/r34_data_governance_work.csv) | 50项新R2工作、18项既有OA上下文，共68条。696 direct父→新work、383 context父→scoped OA关系分别反查；scoped条有external_work_ref和真实R2 applicability，不复制整OR31/原work已通过。 |
| [当前来源](traceability/r34_data_governance_sources.csv) | 原148来源逐项保原单位/kind/处置/原parent并定位当前源；142 literal、3 identity更新、member06 ordinary qualifier改写、ADR ordinary qualifier改写、ordinary fixture改写各1。另3组已有r31/r34 bounded段/fixture上下文，共151导航条，不是151新规范atom或来源认证。 |

阅读时按legacy_obligation_id与[原obligations](traceability/bp03r2_obligations.csv)联接；
原case_positive/case_negative/case_unknown_failure与原source/notes必须一起读取。
原[148来源](traceability/bp03r2_sources.csv)与当前source表由legacy_source_unit相连。
新work的direct_parent_ids与当前父current_work_ids完全互逆；scoped context_parent_ids
与context_work_refs互逆，source↔work的direct/context同样分别保留。空metadata/control
字段有原结构理由，不作runtime N/A或免除义务。

MD-U0896旧无qualified的finalauth缺Handling用例在当前明确为ordinary并保A/B有限规则，
不能literal平移。当前原父0639只按普通操作实例化；已有A-control无需新DHD/OAD、B自身
Handling无需第二OAD分别保原规则。源匹配首次断言在写表前停止后显式记此差异，没有
异常fallback或把旧case重标为已执行。原37条source-case需求与scoped四条bounded fixture
均未执行；scoped四条已在OR31/CT290原十条R2 fixture范围，不将两组相加为全域唯一case数。

## 原owner、来源缺项与首发阶段

| 原父 | 当前核定与后继边界 |
|---|---|
| 0035–0038 | accepted class registry、classifier policy、handling policy、RetentionPolicyRevision的producer/current key仍未据原源唯一定位。各原decision owner不自动成为policy/registry writer；先补可验证payload、原issuer/reader/current与适用关系，需新增归属/key才返Blueprint。 |
| 0238；0216 | accepted governing/non-consent profile须有精确identity/Digest/接受与source authority/projection。未知不能由BA任意profile或自seal补足。PrivacyPolicyRevision的Privacy Access issuer已明，不误列为未知producer。 |
| 0526及0516–0531 | BP04证明exact copy/projection coverage、Lifecycle发completed职责已明，首先是C3来源/载荷/覆盖验证协议缺项；服务未部署不等缺Blueprint，Boolean/ack/单store成功也不是proof。只有需新增writer/事实含义才返BP04/R2。 |
| 0124；0678–0680 | DHD、ConsentStatusSnapshot、PrivacyPolicyRevision、PrivacyBasisDecision仅明expected-current predecessor，未明firstabsence。完整已发内容/合法后继可继续；不能移植DCD首次、造genesis predecessor或要求未来本次输出预存。 |
| 0492及0397/0426/0455/0484 | 四Lifecycle type自身firstabsence已明；未闭的是各stage policy/hold/classification/coverage输入矩阵。自身absence不免外部required source；若具体首发Hold输入无法据源表示，仅停该分支，非全部Lifecycle缺genesis。 |

DCD、Conversation/Memory privacy、Export自身firstabsence也已明，不能被四项未明模式
拖成整域genesis阻塞。所有current、幂等、payload、负面与失败原子规则仍须独立证明；
仅有前驱字段/代码解析不证明current/CAS。Contract不能把缺规范写成“归App”消失：
先定义完整payload/binding/可信issuer-reader/current/negative-failure-replay/phase/consumer，
App才实现producer、受保护read、验证、持久化、隔离和实际物理作用。

## 分类、ordinary与bounded读取、原predicate

原DCA绑定数据侧subject/source或cut/product-Tenant lineage/owner/provenance/repr及policy/
registry/evidence/coverage/outputs；evidence每项原issuer/authority/identity/rev/Digest/subject/
source/repr均需真实绑定，authority+logicalidentity唯一不等authority真值。classified非空、
unresolved空；合法unresolved可形成负面结果，坏证据/错cardinality不能借unresolved接纳。
policy给totalorder与完整性，不是数组自洽/给定顺序就证明了真实order/current。

classification-dependent Privacy/Lifecycle/Export原owner先独立绑定同完整current DCD
identity/revision/order/outputs及每source/repr coverage；未来DHD/OAD不是其发行前置。
DHA后比较，不能改写已有immutable上游outcome；consumer-side snapshot非原fact必加的新
wire字段。通过一predicate不代另一predicate或read/effect许可。

ordinary按predicates→Handling→BP03 OAD→executor收缩。A只验该exactOAD已存在的DHA/
DCA控制，保DCA完整evidence/coverage/output/current、独立policy与原owner合法最小披露；
无新DHD/OAD。B需OAD自身Handling/完整classification-originalpredicate与owncut，非普通
projection Handling，且无另一OAD。其它Privacy/Lifecycle/Export/registry/policy源不进A
闭集合，须独立合法路径；indirect cycle/unknown仍unresolved。A/B实际披露、A→B漂移与
ordinary动作各重验，readcut不成lease/oneuse/fence或别owner current proof。

18条scoped OA行按这些真实交集复用。OA-G14/15精确已有DHA/DCA，OA-G16/17限定A披露/
闭集合，OA-G19/20保其它源独立，OA-G21/22保B自身完整closure，不能用OA-G12的BP03
control名字概括DCA/DHA或将OR31全379父铺成R2全覆盖。OA-G18只实际transport条件分支，
不加给本地内容验证；Provider/安装/OS前置不因此挂全域。

## Consent、Privacy、Lifecycle、Export与实际consumer

L自身current竞态、剩余完整性和实际恢复分别分派：0533→W47，本type/规范target/key
真实竞争后继至多一胜、拒stale且不造跨type/globalhead；case0651同步引用。0528–0531→W36
保删除后的剩余引用/因果完整与exactpolicy最小history，marker/proof不恢复payload、扩可见
或生新权威；它们不以发生restore为前提。W38仅0527/0650/0677实际restore，BP04只串自己
restore/watermark，visible/consume前重放current L disposition，L不写BP04事实。

BA独占ConsentSource/status successor；P只发Snapshot并核verifiedcut/source/current，
V分别发PrivacyPolicy/Basis/Conversation/Memory privacy。consent/non-consent按原accepted
profile与source分支，Consent非通用权限。sameTenant/participant/Context/storage不授访问。
Conversation/Memory专条scope规则不能当商业projection跨Principal通用许可；数据owner、
reader、source writer也不因同名字/Digest合并。

withdrawal/retrieval按BA/P/V/BP01各原fact/key与有效cut/实际动作治理，历史事实可共存，
不造globalCAS或“只能一域提交”。Memory U2只条件挂实际消费未决BP01六事实/cut的分支，
不移Privacy writer、不要求未来Memory/Privacy本次输出先存在、不阻所有R2。

四Lifecycle outcome集及每type positive-consumption精确：released/retention-not-required
不独立授权删除，completed须BP04 exactcoverage和current deletion-authorized之后。每层
payload/Audit/Recording/Artifact/cache/index/queue/backup/projection独立覆盖；unknown/
partial/unreachable/sharedkey/backup/restorewatermark各阻完成。minimumcausalhistory受
exactpolicy，不假定identity/Decision/Revision/Digest永久；敏感metadata/proof也受自身规则。
BP04 restore可见/消费前重放current L disposition，L不写restore事实或用marker复活payload。

E plan、BP02 transformation completion、Eligibility、BP04 delivery、外部消费分phase；plan
不预存futureoutput，Eligibility只在该type实际required时用已验证转化结果。actualexport按
exactcurrenteligible/DHD/OAD进一步收缩并核每guard，currentno-export优先；dest/purpose/
schema/payload-changing retry不得沿旧许可。hash/aggregate/encrypt/metadata-only不自证匿名
或可导出，不能因实现便利增第二transformation或finalauth writer。

## 已有机器子覆盖与未关闭范围

[CT293–296](SOURCE_CONTENT_BINDING.md)已证明两商业投影ordinaryread的原payload/context/
OAD/consumer、完整DHD v2、DCD/evidence/output声明与完整nativeprojection/数据lineage
内容边、独立完整选择和known冲突拒绝。只有对应字段/Ref/序列/coverage/声明映射子边
可记已有覆盖，不是整父runtime实现；dataowner/subject、真实evidence/registry-policy/
原predicate/current/适用性/实际消费仍未证。旧CT22–26保原r27 fixture机制，不改名为r34。

696/383边或680/50/151数量都不证明当前全域穷尽、C3关闭、领域case通过或Gate/Evidence。
原两表/其余30表/机器/Blueprint/C1未改，r35/r36仍无owner回复；本片全部C3 open、case
not_executed。静态数据/文档核查通过，修正独立双审各0/0/0、原P2关闭；不跑未改矩阵、SDK/VM或物理动作；
独立信任/OS/kernel与安装执行停止点保持。[完整退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)不缩。
