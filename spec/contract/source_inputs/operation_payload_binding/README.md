# 原操作payload与OAD/consumer声明绑定候选

本组件按完整accepted r34 member04:104–140、R6:1394–1414及
[CT293计划](../../../../plans/CT293_OPERATION_PAYLOAD_BINDING.md)定义一个有限C3内容
关系。它不发行OAD、认证源、读取protected数据或执行operation；是unissued
Contract内容候选，不是平台Gate/正式Contract或完整C2/C3通过。

## 四个独立bytes输入与固定映射

`binding.bind(payload_raw, decision_raw, consumer_raw, selection_raw=...)`逐帧只收
bytes，每帧最多65536、四帧总最多262144。所有帧strictJSON/JCS，非法UTF8、
重复key、非canonicalbytes/非NFC、缺/额外字段和资源越界拒绝，不normalize。

| 输入 | 完整内容 |
|---|---|
| OriginalProjectionReadOperationPayload | encoding固定`veronica-original-projection-read-payload-jcs-v1`；operation=`read`、exacttarget、purpose、representation=`native_projection_jcs`、destination、environment。target只versionedExecutionGrantSnapshot/ExecutionGrantStatusSnapshot Ref，六业务字段全部必需。 |
| native OAD | 复用完整ProjectionReadAuthorizationContent编码：原BP03issuer、versionedidentity、完整request、三outcome/reason；Ref散列整份canonicaldecisionbytes，不散列request子集。 |
| ConsumerRequest | 固定encoding、独立完整payload、authorization_context及selectedOADRef。12context字段为lineage/actor/workorder/agent_run/grants/handling/operation_boundary/source_cut/sources/bounds/idempotency_identity/expected_current_predecessor。 |
| Selection | 固定encoding、独立完整expected_payload、expected_request及expected_oad。它来自调用方独立选择，不能由收到的OAD反填。 |

六业务字段和十二context字段分别逐一映射native request；另以原payload
完整canonicalbytes重算SHA256进入payload_digest，不hashinspectionquery、decision
或若干局部字段。原payload不含OADRef/selfDigest，policy/Grantancestor/predecessor
变化不自动改变业务payloadDigest。本有限readpayload无requestedbounds字段；
native governing TimeWindow/UseLimit在独立context，不视作用户requestedbounds。

原bytes、Selection.expected_payload与实际consumer.payload必须完全同内容；
完整OADRef与独立expected_oad、consumer.oad必须同值。然后比较由原bytes和
actualconsumercontext映射的request、native完整request与独立expected_request。
任一knownconflict拒绝，不因另一gap跳过。Gap/unknowncut在原帧保留，既不从
partner补齐也不产生current事实；同identity/revision不同Ref的跨framefork拒绝。

## 结果及调用者责任

结果ContentBinding只含payloadDigest、完整decisionDigest、nativeoutcome、
declared_gaps和固定remaining_proofs。`content_matches`只表示上述声明内容关系
无gap；knownconflict抛Rejection。它不是可执行条件，未提供permission/current/
eligible/admitted/consume接口或权威缓存。三种nativeoutcome均可核内容；解析
denied/unresolved不改变业务结果，也不把合法A/B读取要求成businessauthorized。

每次结果始终保留：profile适用性/真实身份存在、独立选择provenance、actor及
原源认证、policy/Handling/Grant/OADcurrent、approval/Credential及其它predicate
要求、actualboundary排序/atomicuse、真实读取准入/effect未证。不能用caller
not_required/布尔值或Ref名字自行决定不适用；本片不建立合法无approval分支，
不消费ApprovalUseReservation或修补未选writer/key。

该typedprofile只普通projectionread和既有WO/Run的声明形状，actor只复用当前
codec的tenant_principal分支，非全部r34actor支持。明显create/spawn/其它phase
结构不属于schema；形似未来实例的Ref不能凭shape证明已创建。App须提供真实
原请求bytes、独立选择、实际consumer请求及各原source/当前性/适用性证明。
sourcecut不是跨owner事务/lease/oneuse/fence；replay不刷新任何权利或信任。

## 完整Handling声明连接

`bind_with_handling(payload_raw, decision_raw, consumer_raw, selection_raw=...,
handling_raw=..., handling_selection_raw=...)`保原四方内容关系，并接收完整
ProjectionHandlingContent及新的HandlingSelection。六帧各最多65536、总最多
393216；原四输入`bind`行为/结果仍独立保持。HandlingSelection固定encoding
`veronica-projection-handling-operation-selection-jcs-v1`，只含expected_handling
whole Ref和完整expected_request，不接受伪造的旧read_query_digest/role外壳。

DHDRef来自其完整canonicalbytes，必须等独立expected_handling，并与OADrequest、
consumercontext和Selection已知HandlingRef相同。完整DHDrequest与完整独立期望
比较；scope.actor取consumercontext，action取原payload.operation，其余purpose/
representation/destination/environment取原payload。target须精确被coverage覆盖。
允许完整双coverage服务单target，不能裁掉第二项或重排DCD/output序列；同exact
DCD的冲突outputs、跨六输入同版本Ref冲突均拒绝。任一policy/predicategap不
遮已知冲突，不由body反填OAD或Selection的gap。DHD自己的policy/idempotency/
predecessor不强等OAD字段，两者各原owner内容保持。

新结果HandlingContentBinding另含handlingDigest和handling_outcome。known
authorizedOAD与其exact denied/unresolvedDHD的组合矛盾被拒绝；两者分别仍可
parse，不修改nativeverdict。OAD denied/unresolved与任一DHDoutcome可作内容
对应，不获得positiveeligibility。全部结果保原七类未证项，另保完整classification
evidence/order/predicateproof和DHD内容合法取得未证。

完整DHD候选声明不等完整DCD/原predicate证明：classifications仅DCDRef+outputs，
没有完整DCDnativebody/evidence/provenance/registry/classifierpolicy/currentproof；
codec只保/比较所给顺序，不证明其governingpolicy或完整性。predicate是
applicability/ruleRef/sourceRefs，inapplicable不证明accepted豁免。不得据
content_matches读取或执行。这里是ordinaryprojectionHandling，不是OAD自身
读取的Handling，不使用A/B例外或新增第二OAD。

## 成熟codec与独立当前输入

run.py/source_binding.json固定当前r34工具链、此schema及16个既有codec依赖
文件的精确SHA256。依赖只复用严格parser/JCS/Schema、Ref、TimeWindow/UseLimit
和完整nativeOAD字段/关系检查；Adapter只做此处映射及四方比较。旧r30loader
的accepted_inputs/main不调用、旧Blueprint包不读取；只选择当前r34独立接受
输入。旧codec的实现版本不成为当前架构authority，也不重标其旧测试结果。

launcher沿用已准入Python/完整toolmanifest和当前r34accepted的前后检查，再
运行本片合成内容suite。默认tools目录若漂移即拒绝；必须显式选择仍准入的
精确工具视图。不安装、联网或获取SDK/VM/真实source，无protectedread/effect。
此前旧OAD/Grant/Environment/LocalStore suite证据按原scope复用，不在本片重跑。
