# BP03 Core原528父的当前r34处置与剩余规范

[CT300](../CT300_R34_AUTHORIZATION_CORE_DISPOSITION.md)依据[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
处理O-03C-0001..0528。当前交付是有限C2语义分派，不是当前全域原子总数、C3实现或Gate。
完整退出仍以[收口条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)为准。

## 三表和当前来源

| 资产 | 范围与读取方法 |
|---|---|
| [逐父](traceability/r34_authorization_core_disposition.csv) | 528父保原ID、sourceunits、owner/consumer、role、surface、适用性和比较入口；逐行给当前predicate/authority解释、实际phase、work、source、旧机制子覆盖及剩余。legacy_record_ref联接原完整16列，含三case/notes/followup及旧状态。 |
| [工作](traceability/r34_authorization_core_work.csv) | 38新Core＋29 scoped GR/AT/OA＝67工作；615 direct、104 context父-work关系各自双向，source-work同样分开；scoped行逐字保原owner、duty、phase、五预期和来源，仅Core适用子关系新增。 |
| [来源](traceability/r34_authorization_core_sources.csv) | 220原单位按kind/reason/disposition与原父保留：194literal、1member04 revision identity、25当前R6重新支持；另5Grant规范补充及2OA读取上下文，共227导航单位。95父有Grant规范补充。不是227新atom或来源认证。 |

以legacy_obligation_id联接[原528行](traceability/bp03_core_obligations.csv)，以legacy_source_unit
联接[原220源](traceability/bp03_core_sources.csv)，无需Git恢复当前含义或原完整16列。
direct_current_source_ids仍精确来自原sourceunits；additional_current_source_ids单列当前
Grant补充并由source.additional_parent_ids反查，OAD读取只context。metadata/context空父
保原理由，不判runtime N-A。每work五预期承接本父本type/phase，均not_executed、C3 open。

原ADR-BP03-001-R1的25单位不作legacy-leaf transfer：当前有效的是R6。11metadata支持
当前身份/结构，1context支持原边界，7规范片段与6原fixture由R6对应位置支持。部分原文
相同也不推出完整旧叶等价；6case premise/oracle保原，新R6 Grant/read cases未混入旧54。
member04新增供给/安装/读取段不按相邻位置扇给全部528父。

## 已明Grant owner、首发和创建阶段

0394/0395当前predicate显式关闭旧“issuer/key未分配”疑问：既有BP03 Authorization
Authority唯一发行两Grant及owncurrent，grantdomain＋完整适用productlineage＋WOkey下
各WO/Run独立slot。真实producer、合法原源读取、认证current及actualconsumer仍未证。
0117改按carrier区分：Grant首发核exactidentity/slot expectedabsence，后继核自身前驱与
requiredparentheads；不造首发前驱，不把Grantkey/absence移给OAD、Credential或usechain。

[GR工作](R34_GRANT_DISPOSITION.md)直接复用已有规范：planned admission/proposal→
WOGrant→rootGrant→BP01create，以及parent-scopedspawn→plannedchildGrant→BP01spawn。
futurechildGrant不授权自身spawn，admission评价不需未来WO/root/Grant；实际create分支
才消费对应完整输入。generic failure父只条件引用实际Grant owncurrent，未附首发全部
规则。source225只该原Grant依赖，不令每次OAD请求重新供给或安装。

## OAD评价、完整发行、消费与读取

[AT工作](R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md)保唯一OADissuer、三值及
actor/operation-target/Digest/完整原inputs维度和幂等。评价不新造fact；0481–0502是完整
OAD的22字段，不是22fact或六次独立commit；输出由合法发行产生，不预存本次futureOAD。
actual ordinary effect必须消费exactcurrentauthorized并重验全部适用原输入；authorized
不等已dispatch/执行成功，也不成为原外domain writer。

[OA工作](R34_OAD_DISPOSITION.md)只本条实际selected exactnativeOAD读取/owncurrent
接口条件复用；不是完整OAD发行输入或全部Core mandatoryfetch。合法披露native denied/
unresolved不要求目标先authorized，也不授业务effect权。A只已有control、B自身完整
Handling且无第二OAD；response-owncut不认证外owner current、lease、oneuse或physical
fence。不得以未来读取响应自授权本次发行或以owncut补缺usekey。

## Approval、Credential和cleanup的不同停止点

ApprovalDecision/Grant、reservation及use successor、ControlCommand、SafetyIntervention
分别保原writer和stage。仅finiteapproval-required authorized OAD成功提交才原子消耗恰一
currentreservation并发immutableconsumed successor。0249–0252/0513的logical writer/key
仍未选，直接AT-W12保U2；Grantkey、同host、owncut及staged模型均不修补。reservation
发行/current/successor的精确producer/key也不由Control Authority标签推定。
denied/unresolved不consume；只有已证明无authorizedcommit才可显式released。提交后
dispatch失败、timeout/cancel/unknown/possiblydispatch/reconcile不返还。Credential检查
的是已consumed Approval，不再available或二次consume。多phase父0404保资格/use/control/
BP04可靠传播各自工作，不将概要缩成单stage或叠成同次全部前置。

CredentialGrantDecision writer已明，0396 Revision producer与0522 useproducer/source/key
分别open。reservation发行、实际release前current核验、真实authorizedmaterialrelease
触发消耗、历史重放及BP04收敛各stage分派。OAD、requiredApproval、Revision与protectedRef
各自current、revocation/validity、CPPR及Provider/service/Binding仅各真正required分支核；
provider-free分支不被旧固定tuple无据禁止。实际release与本地usefact的协议必须补，
不能因同模型存储假定外部effect原子。

只有proved-before-release failure才允许一个显式released successor；unknown维持
unavailable，不再次resolve。BP04证明历史确曾release时，即使后来撤销/过期仍登记原次
consumed，不重新释放材料、恢复权限或把历史当新effect。not-released收敛仍需显式release。
明文禁止路径与最小已授权ephemeral resolver保原，不选择KMS/SDK、不实际取得secret。

cleanup的真实actor/lineage/target/purpose及原凭据、Handling、安全、BP02 route分别核。
BP03先独立授权proposed Binding，BP04发行technicalBinding，BP03再授权exactissuedBinding
上的effect；早先creationpermission不代最终effect，不预存futureBinding或循环自发事实。
late结果的collection/read/Handling仍需独立当前合法权，effect过期不抹历史或开放读取。
service名称、旧holder、reduction、negativeLease、readbasis不补cleanupauthority，BP03不
写BP04执行或物理fence。

## 真实旧机制与后继工作

CT15实际有CT14商业投影/ancestor、本地current、evaluate/发行-后继-幂等与消费重验；
其r27 Grant要求已存在execution，与r34 planned-beforecreate不兼容，useavailability不是
真实reservation/current producer。CT16实际有request/decision/Grant、reserve-release、
真实CT15调用及staged串行共同提交回滚；control_consumable只查payload/sequence/权限，
未执行BP01。CT17固定组合CT16→15、检查已consumedApproval，并以protected resolver结果
模拟consumed/failed/unknown及精确BP04收敛；无secret/真实resolver或外部release原子证明。
这些是acceptedr27 unissuedpartialprofile机制，不升完整r34 source/current/usekey。
CT293–296仅两个商业projection ordinaryread内容边，不是完整Core issuer/current闭包。

Contract后继须补完整规范payload、真实issuer/reader/current证明、失败重放、阶段与
consumer；App实现实际源、持久事务/对账及effect。缺规范不能甩给App，未部署也不自动
返Blueprint；确需新归属或含义才由原owner决定。Memory6/Provider3/approval-use仅实际
相关依赖条件保持U2，不能把整个Core挂全域阻塞。

当前54原case未执行、所有C3 open；原32表、GR/OA/AT/前片和机器未改。C1仍r34，r35/r36
待真实owner回复，独立供给信任、OS/kernel、安装执行与完整C2/C3退出保持。

定向静态检查已通过：原字段与当前源/phase/owner、scoped五预期、两类正反、CSV往返及
12路径/24新增链接/UTF8LF/diff；未运行领域case或旧suite。首审A0/B1，0354原P2已修正，
修正精确candidate独立双路各P1/P2/P3＝0/0/0。accepted仅有限C2，状态见
[CT300审查](CT300_REVIEW.md)。
