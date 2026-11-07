# 普通投影read原payload与OAD/consumer声明的内容关系

[CT294完整Handling声明连接](../CT294_HANDLING_OPERATION_BINDING.md)复用成熟DHDcodec，
在下方CT293四方关系上新增完整DHDbytes及独立HandlingSelection。wholeRef与
OAD/consumer/Selection已知HandlingRef相同，完整request与独立期望、actor/
action/目的/表示/destination/environment与原请求逐一比；target精确被完整
coverage覆盖，允许双coverage服务单target，不裁第二项/顺序。DHD自己的policy/
idempotency/predecessor与OAD独立，不用旧query外壳伪造输入。

新六帧接口每帧64KiB、总384KiB，原四方bind保持。复用_classification_bindings/
compare/_scope与全六输入source-version检查；known冲突加其它gap仍拒，gap
不互填。authorizedOAD绑定同exact denied/unresolvedDHD拒绝已知声明矛盾，不
改nativeoutcome；OAD denied/unresolved与任一DHDoutcome仅核内容，不成准入。
结果另含DHDnativeoutcome/Digest和两个未证项；当前及49文件noGit各49测试
（原24+新25）通过，[实质独立双审](CT294_REVIEW.md)各0/0/0，无必要finding；不预称远端同步。

边界始终是完整候选声明内容：DCD只有Ref+outputs，无完整DCD/evidence/
provenance/registry-classifierpolicy/currentproof；给定顺序非policy/order完整性
证明。predicates只applicability/ruleRef/sourceRefs，inapplicable不证明accepted
豁免。原七类未证项外，再保完整classification/evidence/order/原predicate及
Handling内容合法取得未证。ordinaryprojectionHandling不替读取OAD自身的
Handling，不借A/B或第二OAD。本片不关全域C2/C3/source/current/实际消费。

## 原四方内容关系

[CT293](../CT293_OPERATION_PAYLOAD_BINDING.md)推进[C1完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)
下[AT-W07/08/09/10/11](R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md)的一条C3内容边。
现有nativeOAD只声明原payloadDigest，后检query/decisionDigest都不是原操作bytes。
新[独立组件](../../spec/contract/source_inputs/operation_payload_binding/README.md)固定
原业务payload类型与上下文分界，复用成熟codec；组合验证及实质独立双审已完成。

原payload恰operation/target/purpose/representation/destination/environment与独立
encoding，六业务字段均typed/必需。actor/lineage/WO-Run/Grant/Handling/boundary/
sourcecut/sourceinputs/governingbounds/idempotency/predecessor为十二独立context
字段。不能把OADrequest去selfDigest就叫原payload，也不能把fixture任意dict
变成原producer契约；特别policy/ancestor/predecessor改变不自动改业务payload
Digest。该有限read没有requestedbounds，governingbounds不冒用户请求限额。

四个独立raw输入为原payload、完整nativeOAD、actualconsumer声明、独立完整
Selection。原bytes散列SHA256后与native payload_digest比；六字段/context逐
字段比完整native request/独立expectedrequest；Ref来自完整OADbytes，并比
独立expectedRef及consumerRef。共同改写payload/decision仍不能借独立旧选择
通过；同identity/revision跨framefork拒绝。Knownconflict不被其它gap遮盖，
gap/unknowncut不互填。资源为每帧64KiB、四帧256KiB，不放宽原codec。

只关闭声明内容对应关系，不表示真实原请求producer已认证、真实consumer已
执行或授权。native denied/unresolved也可解析/核内容，不改变nativeverdict。
所有结果始终保留profile适用性/真实身份存在、independentselectionprovenance、
原actor/source认证、原policy/Handling/Grant/OADcurrent、approval/Credential/
其它predicate、actualordering/atomicuse及真实读取/effect未证。没有not_required
输入豁免或permission/current/admitted/consume接口，不建立合法无approval分支。
明显create/spawn/别phase或相对独立选择错绑拒绝；Ref形状不能证明真已存在。

已有r30完整OAD内容/独立期望与r27CT15、r29Environment、r31LocalStore能力
保原scope/锁，不重复实现或重跑。新组件固定16个codec文件及当前r34独立
接受工具链；只用旧格式/关系codec，不调用旧accepted_inputs或读旧Blueprint
输入。Tools目录既有漂移不修，复用CT281/282已准入精确私有视图，按既有
launcher完整前后准入；原Schema/loader/pins/CSV/C1/Blueprint均不改。

首轮24项测试因正常fixture的Grantnamespaceowner及cutlocator类型不符而失败，
不作负例覆盖或通过证据；已修正fixture为原BP03namespace和Digestlocator，
未弱化原Schema。当前24项新增suite通过，两投影/三outcome、六payload字段、
十二context、共同重算仍违独立选择、三种错Digest、context后继不改原payload、
knownconflict加gap/unknowncut/fork、replay不刷新、canonical及资源均已核。
原失败/诊断保私有证据。48文件精确依赖/无旧Blueprint包/无Git导出另24项
通过，完整工具及r34accepted前后准入通过，六实现文件两处字节同；15路径/
15新增链接/编码/AST/Git通过。[实质独立双审](CT293_REVIEW.md)各0/0/0，无必要
finding；新增review链接后16条。最后登记另核增量，不预称远端或完整C2/C3/Gate。

本片没有SDK/VM、真实source/crypto验签/commissioning/保护数据披露或effect。
approvalusewriter/key、Memory/Providerowner与r35/r36待答、安装执行前置保持；
当前全域C2/C3和C4–C7继续按[既定退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)。
