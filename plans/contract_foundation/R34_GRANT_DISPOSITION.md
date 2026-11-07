# 两级Grant268叶的当前r34语义与缺项

本片按[独立计划](../CT289_R34_GRANT_DISPOSITION.md)处置G30-O001..268，唯一
权威是[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)。原r30只作有限分解
比较，当前表定向验证及实质独立双审已完成，不预称实现或远端同步。

## 精确范围与三表

| 当前资产 | 范围与边界 |
|---|---|
| [逐叶处置](traceability/r34_grant_disposition.csv) | 268父项保原predicate、fact/sourceowner、enforcer/phase/role/consumer/surfaces/required_when/failure/cases/followup；补当前解释、变化分类、真实条件关系与已有机械。 |
| [工作缺项](traceability/r34_grant_gaps.csv) | 38新工作+16 scoped PR-G引用共54子项，336 direct/102 context分别反查；正常/单fault/unknown/replay/phase及原case上下文保留。 |
| [当前来源](traceability/r34_grant_sources.csv) | 102原source导航逐kind/旧处置及当前闭行段/关系；metadata不造runtimefact，位置/同文不证当前全域或source认证。 |

[CT161原102源/268叶/320要求](GRANT_DELTA_TRACE.md)三表不改；320仍未执行。
两组十二原验收/fixture各当前source行与原premise/result保持范围，不把它们
或320计数当运行结果。当前字面位置复用member01/02/04 reanchor与
[CT280](R34_TRACE_RECONCILIATION.md)，不是重复做来源定位。

direct是本父具体语义/阶段需分派的工作，条件direct只选中该支时到期；context
保输入供给/后继或未选分支，不能删除实际到期前置，也不把整个子项所有阶段
都预存给每个字段。所有C3缺项open/五类要求未执行，完整C2/C3、U2/C4–C7
仍依[固定退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)。旧BP05的860、
原供给190或本模块268都不是当前全域唯一原子总数。

## 当前读取限定的实际影响

G30-S038 old member04:191–200对应current559–570：原O113–124中O124直接
承接“派生角色不授read权”；O113–123分别保proposal字段、认证/非实例及
独立derivationpolicy原谓词，不将十二叶全部标同一改写。O203/266–268的
actualprotectedread/authority-reader认证/typedcut/currentproof同样落实当前读
权限依赖。原C002/C004/C153–164的十四链接保原宽场景，非十四同样改变或执行。

另一当前文本变化是G30-S005 member01:26的Operation Authorization表行：
原source只关联O099及C148–150，当前OADissuer仍显式BP03；表行扩充的versioned
trust/readpolicy、ownorderedrestriction/successor/current、localcompare/idempotency/
publication/audit与独立原source读取不能由这个Grant接口宣称全覆盖。
这些按CT288具体供给关系及后继完整OAD模块原scope处置，不把新行所有含义
机械前置给O099，也不从Grantissuer分配反推另一type/key。故102源关系应为
97literal、3identity、1authorization-row与1read-qualifier，初始漏计已修正。

[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
559–570、618–624及644–654要求按读取对象、表示、阶段选真实合法路径：

- 普通Grant/source/projection读取保各原predicate、Handling、final read OAD及
  独立原owner披露/current。该read OAD不等同待生Grant自授权或BP01 create不应
  增加的“第二create OAD”；合法既有路径不可建立就unresolved，不发明内部豁免。
- 只有实际读取那个精确OAD，才用其A/B。A的四owner封闭control不另需Handling/
  OAD，B需本OAD自身完整Handling/classification/predicates/owncut与独立trust/read
  policy/reader/disclosure，但无第二OAD。projection Handling不替OAD Handling，
  任意actor/proposal/Grant/商业payload不能借A。A到B漂移停止payload，合法读不
  将native denied/unresolved变authorized。
- 原producer本地发行/比较不机械变成新的remotequery。before-create原输入读
  不能要求future BP01 binding/execution或依本次futureGrant的OAD；spawn用现有
  parent链与parent-scoped许可，postcreate才读已有creationbinding/currenteligibility。

GR-G19直接定义Grant query/authority-reader验证、Grant专属ownkey/Ref及完整
ancestor/restriction/gap typedcut/currentproof、boundaryordering。PR-G一般关系不
覆盖这些编码。124/203/266的A/B引用是条件direct，仅合法路径实际选中exactOAD
时按A或B到期部分；不强做新的fetch或令A阶段预做B。267/268纯形状定义先保
A/B context，actualconsumer选中读取后仍要完整原前置，不由编码成功取得许可。

## 原owner、phase与缺项分派

| 新工作 | 当前具体关系 |
|---|---|
| GR-G01–02 | BP03只发行两Grant/current，BP01execution、Lineageidentity、BusinessApplication商业原facts各自。immutableprojection精确issuer/lineage/sourceRef/reason/status等，freshprojection不替原issuercurrent。 |
| GR-G03/38 | 新selfRef在提交产出，已有upstream/selfpredecessorRef逐kind/owner/nonrecycledid/revision/Digest核；不把future self当输入，不用latest/storagekey代Ref。 |
| GR-G04–08 | Grantdomain/full-lineage/WOkey与BP01executionkey独立；identity+slot首发absence，后继self/parents比较，immutable/current/idempotency/intent本地共commit。兄弟各slot、冲突/损坏不隐选winner。 |
| GR-G09–11 | 每native字段、WO/parent/完整ancestor链及capability/Port/Profile/target/purpose/operation/sourcecut/time/use逐维收缩；successor兼顾selfprior及currentupstream，不把缺维度当wildcard。 |
| GR-G12–16 | plannedadmission及currentadmitted、原OAD exact/current/authorized/boundrevision、减权链和失败边界分角色。OAD不dispatch/complete/account，撤销阻新用不抹历史effect。 |
| GR-G17–20 | authenticatedimmutableBP01proposal只请求，派生用独立commercialauthority/currentpolicy，读取另合法；WOGrant→rootGrant→BP01create无futureinstance/第二createOAD，actual读权不免。 |
| GR-G21 | BP01create重核absence/currentadmitted且unused/两currentGrant/accounting等；WO/rootclaim、open/ready、refs/proposal/criteria/sourcecuts、一次admissionconsume及publication原子提交，BP03/容量不入该事务。 |
| GR-G22–24 | parent-scopedOAD与plannedchildproposal先于childGrant，BP01 actualspawn另核parentrunning/WOopen/祖先/currentparent/childabsence/Grant/SpawnDecision/accounting/requiredresultrole；parent-child绑定等原子输出，不共BP03事务。 |
| GR-G25–30 | existingexecution与absentchild分支；plannedGrant只creation输入，不实例/activation/dispatch/handoff/ownership/capacity/effect。postcreate需exact创建链/当前原predicate；合法successor延续creationboundRef而非永等initialRef。orphan/unknown保历史，exact合法retry，无retarget/auto-rollback；handoff不mintGrant。 |
| GR-G31–35 | Grant own完整cut/current、外商业/Lineage/BP01/BP02/source独立proof、parentrestriction-childderive同key顺序；相同child/旧OAD不免ancestor/source失效。sourcecut非跨owner同时current、lease/oneuse/fence，actualboundary排序未知不新use。 |
| GR-G36–37 | approval-use原writer/key/OAD原子耗用仍U2，不由Grantkey或同BP03host选定；Credential/资源/账务/数据/执行各原前置。原具名positive与singlefault未来要求不由表图/fixture或Repository审查代执行。 |

sourcecut只该原type的内容/知识，不把Grantkey/head复制到OAD、Mapping或初装
claim。真实source、原值语义、所需完整闭包、当前认证/合法读取及消费顺序尚
未由这些表证明。源服务未部署不一概是Blueprint缺口；缺nativepayload/原角色/
failure-replay/current/consumer关系先按具体C3核，确需新含义才返Blueprint。

## 与PR-G及初装的精确关系

[CT288](R34_PROVISIONING_DISPOSITION.md)原work/owner/五类预期/source字节不变，
本表另记scope：PR-G02只原actor/Lineage/current，03–05只各source/material归属/
独立验证及current，06–07/09只原合法披露/不转owner/transport不认证。它们的
provisioning前置、targetbinding或全部事务不整体搬入Grant。PR-G12/13/23–26
仅actual exactOAD分支，并且只各自A/B到期关系，不要求每Grant字段走全A/B。

PR-G01/14保原trust建立的context，Grant只消费合法当前结果，不每次重做供给。
PR-G34只实际source来自commissioning时核合法handoff后的ordinarycurrent，不把
未来安装施加给所有Grant，也不自动fallback。PR-G17 provisioning own-OAD局部
验证不是Grant read通用免许可路径，因此没有将它当本模块direct读入口。
完整[CT215](R34_INITIAL_INSTALLATION_TRACE.md)214叶/226要求仍原scope，引用不免
原mandate/claim/continuity/双方commit/actualhandoff，其plannedseed不是已提交actor。

## 每个actualconsumer的路由

父表完整保原surfaces/required_when/consumer，尤其共享postcreate组的B09/B10
不能只在O221汇总：O012、018–019、046–077、079–081、100–112、124、168–180、
203–208、211–230、237、242–248、256–268各按实际operation/Grantprofile反查。
A04的B07/B08/B09、A05的B10/B07以及原数据/资源/账务/观察等依赖保持条件性。
O259–265的Lineage/execution/Handling/content/capability/resource/accounting分别归
各原owner；独立Gate/admission/管理操作不因surface标签都强制execution前置。

## 已有机械与验证边界

[r30 Grant reader](../../spec/contract/source_inputs/capability_grant/grant_read.py)已有
typed query/Ref/content/key/完整声明ancestor与独立value/proposal/parent预期比对，
reported adverse阻断，unknown/gap未决，全match仍authentication-currentness-
unproven，不fetchsource。CT165–167 initial/spawn/parent候选能拒已知内容矛盾，
不能证明实际原BP01认证/已创建/完整当前祖先/原值收缩或供源。旧r30编码和
候选不能直接重标完整r34实现；C4/C5仍需当前唯一实现及成员闭包。

[Mapping](../../spec/contract/source_inputs/service_account_mapping/local.py)/
[OAD LocalStore](../../spec/contract/source_inputs/oad_local_disposition/local.py)真实SQLite
ownerlocalcommit/currentcut、幂等/unsentintent/pendingaudit可复用相应机械素材，
不变成Grantwriter、独立商业/Lineagecurrent、trust/readpolicy发行或合法A/B。
CT216–218已有初装planned内容/双独立期望，实际claim/seedwriter/current/handoff未证，
不遗漏也不升级为真实来源。Gateartifact HMAC不认证这些业务source。

表图/原字段及case/条件路由、102当前位置关系/两组十二原fixture行、PR原work/
owner/五case/source、phase组合/CSV往返/12路径/26新增链接/UTF8LF/Git检查通过。
[独立审查](CT289_REVIEW.md)两路实质各0/0/0，无必要finding；新增review链接后27条。
原32表/CT288/CT215及机器不变，不重跑旧suite或320
领域要求，不执行source/crypto/SDK/VM/供给/Grant/Gate。完整OAD379叶与R6保留
依赖不被本模块关闭；r35/r36未答、C1r34及独立供给/信任/OS/kernel与安装执行
停止点保持。
