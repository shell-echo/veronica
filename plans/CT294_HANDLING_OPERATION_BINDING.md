# CT294 完整Handling声明与原操作/OAD/consumer连接

## 状态、目标与权威

`accepted / handling-operation-binding`。Root唯一writer，从clean main临时锁定
execution baseline于会话。[CT293](CT293_OPERATION_PAYLOAD_BINDING.md)已有原payload六
业务字段/十二授权context/完整nativeOAD/独立Selection/consumer声明内容关系；
本片把其中Handling Ref连接到完整DHD声明bytes及独立完整期望。

唯一设计输入仍[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，
member06:69–103的DHA、exactcontext/coverage/classification-predicate/Handling→OAD→
executor方向，member04:104–110/127–129的exact绑定与actualconsumer。完整
[C2/C3退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)不变。
已核旧projection_handling.py只复用native check/compare/_scope/
_classification_bindings/declared-source，不重查旧模型或跑旧suite。

## Scope、方案与Non-goals

扩充operation_payload_binding而保原四输入bind行为。新增bind_with_handling收
原四raw及handling_raw、handling_selection_raw，共六帧。完整DHD沿用
ProjectionHandlingContent；新HandlingSelection只含独立exactexpected DHDRef和
完整expected ProjectionHandlingRequest，不用缺真实query的旧Expectation外壳，
不伪造Grantquery/reportedread/parentspawn载体或read_query_digest。

比较重写DHDcodec、套旧reportedreadworkflow、新建薄内容连接，选第三项；
复用CT01 strictJSON/JCS/Schema、已有完整DHDRef/原DHA版本/请求关系。16旧codec
依赖及其pins不改，只更新自身schema/pin。每帧仍64KiB，六帧总384KiB，无新
package/服务/协议发现/PKI/通用issuer/current/key。没有实际source取得或执行。

必须DHDwholeRef=独立expectedRef，并与OADrequest.handling、consumercontext.handling
及Selection已知HandlingRef逐一匹配；gap不能由完整body反填。完整DHDrequest
与完整独立期望比较，联合六输入exact-version/declaredsource冲突检查。
DHD.actor取actualconsumercontext.actor；action取payload.operation，purpose/
representation/destination/environment取原payload。payload.target须在完整coverage
精确覆盖，允许一个DHD完整覆盖两个投影服务一个目标；不裁另一coverage或
强制单项，原顺序/全部classification-output由独立期望固定。DHDpolicy/
idempotency/predecessor与OAD不同是合法的原owner分工，不互相强等或倒灌。

全部knownconflict即使另一policy/predicategap也拒；gap/unknown原current保持。
先复用原四方内容检查，再DHD内容/期望/范围检查只是验证流程，不反向以
finalOAD发行或评价Handling/原predicate。完整nativebody皆可单独parse；组合
中若OAD声明authorized却绑定denied/unresolved DHD，拒绝已知的声明语义矛盾，
不修改任一nativeverdict。OAD denied/unresolved可与任一DHDoutcome作内容核对，
从不形成positiveeligibility/permission/consume。保原结果语义并给新结果DHD
nativeoutcome/Digest/declaredgaps及额外未证项，不授真实准入或可读。

边界：旧DHD为完整候选声明，coverage.classifications仅DCDRef+outputs，无
完整DCDbody/evidence/provenance/registry-classifierpolicy/currentproof；给定顺序
不证明governingpolicy或完整列表，predicate只有applicability/ruleRef/sourceRefs，
不是原predicatenative内容或accepted豁免证明。inapplicable声明不关这些未证项。
因此只闭DHD声明与原操作/OAD/consumer的内容边，不闭完整classification/
predicateclosure、Handling合法/current、source认证、实际消费或全域C2/C3。

目标仍两商业投影普通read，不是读取OAD自身的Handling；不借exactOAD A/B
豁免普通链、不加第二OAD。适用性/真实身份存在、独立选择provenance、源认证/
current、approval-Credential/其它predicate、actualordering/atomicuse/effect始终未证。
不补U2/r35/r36owner决定，不改Blueprint/C1/旧32CSV/旧schema-loader-code-pins/
tools，不发Gate/Evidence或平台成熟度；无SDK/VM/crypto验签/commissioning/
protectedread或effect，安装执行继续关闭。

## 所有权与15白名单

STATUS.md、plans/README.md、本计划；contract_foundation下OPERATION_PAYLOAD_BINDING.md、
CT294_REVIEW.md、ATOMIC_TRACE.md、C2_C3_COMPLETION_PATH.md、SOURCE_INPUTS.md、
CONTRACT_CLOSEOUT.md；operation_payload_binding下README.md、binding.py、
protocol.schema.json、run.py、source_binding.json及新增tests/test_handling.py。
原tests/test_binding.py字节保持；私有证据限.checks/ct294-20261107，唯一恢复
checkpoint沿用。Root写，诊断不担终审；A/B未参与作者只读精确candidate双审，
沿用已核default/gpt-6-astra/high请求及独立运行元数据不可见，不写/联网/refs/
运行作者代码测试依赖/副作用/子代理。本会话明确恢复直接合并PR授权仍适用。

## 验证、停止与Rollback

已完成本组件当前及49文件noGit导出各49测试（原24+新Handling25）；完整工具
manifest及r34accepted输入前后检查通过。noGit只含精确运行依赖与当前r34，
无旧Blueprint包；未运行旧codec/Environmentsuite或任何领域source/effect。
15路径、10新增本地链接、UTF8/LF/AST与Git检查通过；7组件文件在当前/导出
字节一致，原24测试文件及16旧codec pins不改。实质独立双审各0/0/0，无必要
finding。仅有限C3声明内容边交付，不预称全域完成或远端已同步。

新正常：两投影、完整双coverage服务一个目标、各合法nativeoutcome组合，
DHD独立policy/idempotency/predecessor与OAD不同；拒绝wrongbody/Ref/owner/version/
fork、六scope维漂移、coverage缺target/换版本Digest/裁第二项、DCD重排/缺失/
同exactDCD不同outputs、knownconflict加其它gap、authorizedOAD+nonallowedDHD。
核gap不互填、历史/unknowncurrent/inapplicable不变准入，projectionHandling不
替OAD自身Handling；canonical/资源/closed selection及原四方关系仍成立。

共享validation/schema改变影响原bind，故当前/noGit精确49文件导出各跑本组件
原24项及新增Handling测试；旧capabilityGrant/Environment等suite不重跑。
复用CT281精确admittedtools，完整工具及r34accepted前后准入；来源/当前性
未知不import。实际15路径/新增链接/UTF8LF/AST/diff-show、双审必要finding闭
后提交发布/PR处理，核本地与实际远端。自有无用途可再生产物按清单清理，
保必要验证/失败/review/对齐证据、admittedtools/r35r36预览和原大制品。

Scope/input漂移、错owner/方向、借OAD自证predicate/Handling、只ref摘要拼接、
gap自补/豁免、丢coverage或授权矛盾不处理、源漂移/白名单冲突/必要finding
未闭即停受影响部分先更新计划。Rollback新显式提交不重写共享历史；完整
目标及原独立信任/OS/kernel/安装执行停止点不缩。
