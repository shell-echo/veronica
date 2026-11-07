# OAD来源读取379叶的当前r34语义与缺项

本片按[独立计划](../CT290_R34_OAD_DISPOSITION.md)处理OR31-O001..379。权威是
[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)；原r31只作原分解比较。当前三表
定向验证及实质独立双审已完成，不预称实现、真实来源或远端同步。

## 精确范围和三表

| 当前资产 | 内容及不能替代的结果 |
|---|---|
| [逐叶处置](traceability/r34_oad_disposition.csv) | 379父保原predicate、fact/sourceowner、enforcer/phase/role/consumer/surface/适用性/failure/cases/followup，补当前解释、27父的additionalroute源、具体工作与未证机械边界。 |
| [工作缺项](traceability/r34_oad_gaps.csv) | 53新工作+53 scoped PR/GR/WC共106子项，585direct/151context分别反查；每项正常/单fault/unknown/replay/phase预期及原case/source上下文可恢复。 |
| [当前来源](traceability/r34_oad_sources.csv) | 162原导航单位逐kind/旧处置及r34位置/关系，157literal/3identity/1authrow/1textchange；metadata不造runtimefact，dependency_open接口仍原scope。 |

[CT183原三表](OAD_SOURCE_READ_TRACE.md)162源/379叶/431未来要求保持，含379逐叶
singlefault、48原fixture（member11十九/BP03十九/BP03R2十）及4正常/时态分支。
48是交叉原要求数量，不是48全局独立义务或执行结果；全部仍not_executed。
位置复用member01/04/06 reanchor与[CT280](R34_TRACE_RECONCILIATION.md)，并在
本片逐父判断当前语义/phase/依赖，位置和同文不替完整传递含义。

direct是本父具体字段/阶段的工作，scoped引用只其中真实交集；context保存其它
阶段/供给背景/条件分支，不删除到期要求，也不将整个子项所有未来事实前置。
新C3全open，原WC三组上游未决按条件保持；完整C2/C3/U2/C4–C7依
[固定退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)继续，379或其它有限
模块计数都不是当前全域原子总数。

## 当前来源变化和新增route关系

| 原source | 当前核定及有限影响 |
|---|---|
| OR31-S002 | member01:26授权表行改写；只原O295–310 own-disposition接口及22case链接，不把整行新增trust/policy/provisioning职责扇成此16叶新直接义务或全行已覆盖。 |
| OR31-S053 | member11原342–346→378–382，R3引用R6；O365–368与六case须落实originalowner/current scope/independent lawfulpath，不能只换ADR字符串。 |
| S075/S077/S125 | R6 start/identity/end的metadata变化，不证明原R3整块逐叶语义等价。 |
| OR31-S026 | member04原324–335→559–570在r31→r34仍literal；O356已有限定。不能因Grant的r30比较S038有变化，再把此r31接口标同样r34新增。 |

当前[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
329–412与R6:1522–1532限定originalprovisioning先有独立actor/authentication/
governance roots，缺根使该route unresolved；179–327的独立commissioning可无
先存Veronica actor/policy，但须独立外部委任、claim/continuity、双方各localcommit/
current/actualhandoff。不是零trust自举、自动fallback或每次OAD读前重做安装。

原OR31没有为R6:1522–1532单设source行，因此在实际相关O026–041及O043–053
共27父列additionalcurrent源和PR-G01/14/34条件context，不扇wholeR6给每叶。
既有OperationActorRef按具体原branch/authority独立认证及治理授权；不把A/B
reader的Lineage规则全称套provisioner。A/B仅消费合法ordinary当前actor/policy，
externalcommissioner/planned/staged/closure/final-read不冒actualhandoff或ordinary资格。
完整[CT215](R34_INITIAL_INSTALLATION_TRACE.md)及[CT288](R34_PROVISIONING_DISPOSITION.md)
保持原scope，少数关联不免其它初始化条件。

## 当前原子工作与阶段

| 工作项 | 具体责任与验证前置 |
|---|---|
| OA-G01–04 | 原BP03/Lineage/DCA/DHA/Consent/Privacy/Lifecycle/Export/domain各writer独立；每type有自己的identity/idempotency/watermark/reason/successor/事务。BP01 Memory概括不补六细writer，BP04执行不变semanticwriter。 |
| OA-G05–08 | 原供给actor/authority/scope/material/policyrevision-epoch/current与管理许可，独立先存根；requestedOAD/response/label/Digest/C1tuple不自举，旧key/clock/re-sign不恢复current。reader身份与readpermission分开。 |
| OA-G09–11 | BP03policy和原source披露各自核九维exactreader/lineage/oneRef/action/purpose/representation/destination/environment/request；缺维度非wildcard，未准入的existence/classification/subject/purpose/policyfacts也不泄露。 |
| OA-G12–17 | A只有BP03 exactcommit/localdisposition/已trustedpolicy、既有readerLineage、已有DHA Handlingbinding/current、其exactDCA完整evidence/coverage/outputs/current。最小完整合法控制表示，无新DHD/OAD，不public/declassify/裁requiredfield/opaqueaggregate。没有nativeOAD/商业/Grant/WO/Run/secret/目录/effect权限。 |
| OA-G18–20 | 实际transport仍原BP02/BP04资格；privacy/lifecycle/export/content/registry/classifierpolicy等原proof分别合法取得/当前，不能扩大A闭集合或由DHA/DCA代证，direct/indirect依赖未准入本read仍unresolved。 |
| OA-G21–22 | B独立currenttrust/readpolicy、reader/disclosure、本OAD自身exactcurrentallowedHandling/完整classification和原predicateclosure、exactowncut全部成立才释native表示；不借projectionHandling或两个自洽input，B无第二OAD。 |
| OA-G23–30 | DCD每native字段、evidence每item原issuer/authority/identity/revision/Digest/subject/source/representation、policytotalorder/唯一、coverage/outputs/registry及classified非空-unresolved空。DCDfirstabsence单独，仅真实firstissue；ClassRef是governed-open identity，不是输出处置或barelabel。 |
| OA-G31–36 | DHD各actor/action/purpose/source/destination/environment/representation/policy/idempotency/predecessor及原predicate；每source/表示完整currentDCDid/revision/output序列，同序同覆盖。DCA/DHA与每原predicate分别，unknownapplicability不N-A；DCDfirst规则不直接推DHDfirst。 |
| OA-G37–41 | source响应exactauthority/Ref-revision-Digest/query/consumercontext/表示/trust-policyepochs/owncut/restrictions/gaps，独立origin/integrity/currenttrust验证。BP03ownOAD完整orderedrestriction/successor历史、compare/idempotency/publication/audit；不选Grantkey/head或关闭approvaluse/atomicuse，losslessproof另具体定义。 |
| OA-G42–45 | cut后负面、每外sourcecurrent、actualA、actualB与A→Bdrift、ordinaryeffect分别重验；A不新增DHD/OAD，B不新增另一OAD且自身Handling不可少。readcut非跨owner事务/lease/oneuse/fence，序位不可证不新用。 |
| OA-G46–51 | 普通predicate→Handling→finalOAD→executor，不逆向自证；任一positive不代其它predicate或完整覆盖。B合法读native denied/unresolved不变authorized，初始create/spawn无futureinstance/第二createOAD；架构/fixture/review不认证source或发Gate。 |
| OA-G52 | 原369–379十一retainedGrant接口按CT289对应GR子关系/phase保留，非全268或全R6已覆；Grantkey不移植OAD，ordinaryconsumer需其真实当前链。 |
| OA-G53 | registry/classifierpolicy/handlingpolicy原payload/producer/验证/current/合法获取及order/applicability具体C3核；不能从DCA/DHA名字或旧protectedrecord/Ref指定原issuer，需新含义才返Blueprint。 |

源数据每父还保原field/phase/required_when，表中组合组不将本type所有字段或
未来结果机械变每父前置。特别O177–191/193–207的A-control-proof只验证已有
DCD，不执行OA-G24 firstissue；DCD expectedabsence不为DHD发明首次mode。
Handlingissuer/consumer与A既有control分别，未来finalOAD不预存于自己的DHD。

原classification-dependent privacy/lifecycle/export predicate要证明同完整current
DCDid/revision、原policyorder、outputs和每source/表示coverage。consumer-side
snapshot只是候选选择，不自动变原predicate必须新增的wire字段；原payload与
可验证关系仍需C3具体核。未知actualrequired集合不能补空集或用两个joint输入冒全。

## A、B、普通操作及当前性

A无需另Handling/OAD来自显式独立currentpolicy和每原owner合法披露约束，不是
readonly标签的通用权限。A仍只四owner闭对象，不能把registry/classifier-policy/
privacy/lifecycle/export/content等其它proof塞入以消依赖；这些需要独立合法路径。
控制存在性也可能敏感，requiredbinding不能合法完整释放就unresolved，不能删
failurereason或用opaque/currentflag来伪造positive。

B需OAD自身Handling，和读取那个OAD所授权的商业projection所需Handling不同。
完整B前置合法时可披露native denied/unresolved，其operation仍原结果；OADsource
restriction/currentconsumability与nativeverdict分别，不互相提升。A到B之间trust/
policy/reader/Handling/localdisposition漂移，B释放前按各原边界重验，不依缓存旧A。

owncut须覆盖cut内全部committedorderedrestriction/successor，签旧authorizedbytes
省一个incutrestriction即不完整；它不证cut后无撤销或任何BAissuer/Grant/BP01/
BP02/Handling/policy/time/use当前，也不选atomicusewriter。ordinaryconsumer在实际
acceptedboundary逐适用源重验，unknownordering停新use；不要求纯A/B都有future
execution。O354–356的initialcreate无第二createOAD/futureinstance不等免普通source
read权限，parent-scopedspawn OAD也不以futurechildGrant/execution作上游。

## PR、GR、U2的条件复用

[PR-G](R34_PROVISIONING_DISPOSITION.md)原work/owner/五case/source保原字节，只复用
本父notes的actor/source/current/provision字段子关系。实际A/B消费已合法当前
trust/readpolicy，不每次重写供给；PR-G20在own-disposition仅对照背景，不能把
targettrust本地transaction当OADownhistory。PR-G12/13/23–26分别只相应A/B到期
准入/披露/控制/Handling/nativeverdict，宽摘要不代OA-G23–40的native细字段与cut。

[GR-G](R34_GRANT_DISPOSITION.md)仅十一retained接口对应原商业投影/admission/
reduction/OAD/currentreplay/Grantkey/创建链/Ref-successor/orphan/源current/排序。
每接口若涉及多个phase须在该实际phase消费，不能将GR整项所有条件前置到A/B。
合法successor沿creation-boundRef延续而非currentRef永等initial，Grantcut不代OAD。

WC-G41仅O022所选Memoryfact保六writer，WC-G42仅实际Provider链/原BP02current
所需三事实，WC-G43仅实际需approval-use的operation保writer/key和authorizedOAD
共提交未决。O308/309/379的owncut定义不先消费未来use，也不关闭它们；不能由
同BP03、Grantkey或PRlocaltransaction补齐。r35/r36未答，不自签选择。

## 实际已有能力与未证前置

[CT22 data_handling](../../spec/contract/candidates/data_handling_v1/validate_data_handling.py)
真实serial内存模型核DCDsubject/sourcecut/表示/原policy-registry/evidence/coverage/
outputs，DCD/DHD有immutable successor/expectedcurrent与消费时重算，实际调CT15
authorization并有adapter幂等绑定/事件/publication/history。它锁r27/R1，输入真实/
完整/current是protected前提；JCS排序、单cut/表示、固定四predicate只是有限旧profile，
不能直接当当前通用policyorder、原source认证、全coverage或A/Bendpoint。

[privacy](../../spec/contract/candidates/privacy_v1/validate_privacy.py)、
[lifecycle](../../spec/contract/candidates/lifecycle_v1/validate_lifecycle.py)、
[export](../../spec/contract/candidates/export_v1/validate_export.py)、
[safety](../../spec/contract/candidates/content_safety_v1/validate_content_safety.py)
有真实CT22/CT15链调用，仍旧r27有限路径、原source/current/policy/物理观察等
protected。privacy同Principal正向不自动覆盖跨Principal；失败消费不提交新source
knowledge，后续完整monotoniccut仍原owner供给，不能称durablefreshness或真实删/导出。

[r29 Environment](../../spec/contract/source_inputs/assessment_environment/contract.py)的
HandlingBasis/request/ref与消费校验保policy给序列、DCD引用/声明/currentreport/
cut及原predicate owner/ref/consumer-snapshot，拒duplicate/冲突/缺coverage。全reported
match仍unresolved，不发行DCD/DHD或fetch，不选择registry/classifierpolicyissuer/key；
只既有DHDpredecessorRef/gap，不据DCDfirstabsence定义DHD首发。

[r30 projectionHandling](../../spec/contract/source_inputs/capability_grant/projection_handling.py)
metadata/bind/joint比native内容、独立expectation及两projection共享DCD输出一致；
[spawnconsumer](../../spec/contract/source_inputs/capability_grant/spawn_authorization_content.py)
实际走readguard→Handlingbind→finalreadOADknowledge/content→projectioncontent。
其对象只商业/issuerstatusprojection，非那个finalreadOAD自己的Handling；scope/
policyorder/完整源/current/applicability仍未证，two-sourcejoint不证明任意batch全closure。

[OAD LocalStore](../../spec/contract/source_inputs/oad_local_disposition/local.py)确有真实
SQLite本地journal/currentcut/幂等/unsentintent/pendingaudit，但register引用另行发行
OAD，不发行trust/readpolicy或nativeOAD；fulljournal可能泄密，不直接当合法minimalA。
它、Grantreader以及初装CT216–218已有局部机制保持原scope，不能组合成真实原
producer→合法取得→认证/current→实际披露/operation已贯通。Gateartifact HMAC
不认证这些业务源；服务未部署不一概Blueprint缺口，C3原native/role/source/proof
缺项仍具体分派，确需新authority/含义才返Blueprint。

## 验证与剩余

379完整父/原字段与case、162原source位置关系、27父additionalroute、48原fixture
完整oracle与4分支、原复用work/owner/五case/source、双向/phase组合/CSV往返/
12路径/34新增链接/UTF8LF/Git检查通过。[独立审查](CT290_REVIEW.md)两路实质各
0/0/0，无必要finding；新增review链接后35条。原32表/CT288/289/215/机器不变，不重跑
旧suite、不执行431领域要求或实际source/crypto/SDK/VM/DCD/DHD/OAD/披露/初始化。
本片不关闭全R6/全数据治理/全域C2/C3，C1r34/待决Blueprint与独立供给/信任/OS/
kernel/安装执行停止点保持。
