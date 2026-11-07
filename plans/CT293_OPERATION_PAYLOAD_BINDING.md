# CT293 普通投影读取的原payload与OAD/consumer声明绑定

## 状态、目标与权威

`accepted / operation-payload-binding`（仅有限C3内容边）。Root唯一writer，从clean main临时锁定
execution baseline于会话。按[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
member04:104–115/119–140及R6:1394–1414，推进[AT-W07/08/09/10/11](contract_foundation/R34_AUTHORIZATION_TRANSACTION_DISPOSITION.md)
一条必要C3内容边：原操作完整typedpayload bytes、完整nativeOAD、独立选择与
实际consumer声明之间的精确关系。不缩[全域C2/C3退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)。

原r30OADcodec已有完整Ref/request/独立期望，README873–875明确payload_digest
只声明原operationDigest，不证明原bytes；不能拿inspectionquery或decisionhash
替代。CT15/r29Environment/r31LocalStore已有能力只按原锁/保护前提复用，
不重复编码原nativeOAD或重新调查/跑原suite。旧fixture里的任意dict不是原
操作生产契约，本片须固定明确typed原payload及映射，而非给它换名字。

## 具体内容、候选比较与Non-goals

选择一种原已声明普通projectionread内容profile，target只既有ExecutionGrant-
Snapshot或ExecutionGrantStatusSnapshot的exactRef，operation=read，表示固定
native_projection_jcs；只已有WO/Run typed身份分支，不增加create/spawn业务。
“既有”只是该profile设计边界，shape不证明真实已创建/已提交；仍需原source。

定义独立r34组件operation_payload_binding，复用CT01strictJSON/JCS/Schema、现有
完整Ref/TimeWindow/UseLimit及pinnedr30OADcodec的内容验证；不调用其旧accepted-
inputs或重标旧r30 lock。比较重新实现通用parser/复制OADschema/复用既有成熟
codec加薄映射，选第三项。新schema offline引用固定旧codec的fieldgrammar，
仅当前明确子profile的兼容关系在本片证明，不承诺全部r34字段/actorbranch。
不新package/网络/PKI/registry/通用issuer/current/key/firstabsence机制。

原payload与授权上下文分开：

| 内容 | 固定字段/来源 | 与OAD关系 |
|---|---|---|
| OriginalProjectionReadOperationPayload | 独立encoding及operation/target/purpose/representation/destination/environment，闭合typed原业务读取内容 | 六业务字段逐一进入native request；payload_digest只hash此完整canonicalbytes，包含encoding，不hash后来query/decision。 |
| AuthorizationContext | lineage/actor/workorder/agent_run/grants/handling/operation_boundary/source_cut/sources/bounds/idempotency_identity/expected_current_predecessor，独立提供 | 12字段逐一进入request；policy/ancestor/predecessor变化不自动改变原payloadDigest；source认证/current未证。 |
| ConsumerRequest | 独立完整payload、AuthorizationContext及selectedOADRef | 与原bytes、完整OAD和独立选择比较；不从收到OAD补调用方输入。 |
| Selection | 独立完整expectedpayload、完整expectedOADrequest、exactOADRef | 保完整三方选择；不得由OAD自身生成或从body反填gap。 |

有限原readpayload没有requestedbounds字段；native governing TimeWindow/UseLimit
在独立context，不默认等同用户requestedbounds。若未来需要其它payload语义
须另行明确，不能opaquebytes/任意dict hash或漏字段。OADRef只由验完完整
canonicalOAD bytes得出，与独立expectedRef及consumer所选Ref都匹配。

四输入均只caller显式给bytes，每帧64KiB/总256KiB；资源不足拒绝，不放宽原
parser或删维度。strictcanonical/重复key/非法UTF8/非NFC/不合法Ref、sameversion
fork拒绝；所有known冲突必须比较完，不因其它gap早返。gap/未知cut不由另一
帧填齐，结果只内容关系、nativeoutcome、declaredgaps和固定remainingproofs。
不输出permission/current/eligible/admitted/consume或执行入口。

authorized/denied/unresolved nativeOAD都可parse/核内容；contentmatch不授ordinary
effect或A/Bread。适用性、真实身份存在、independentselection provenance、原源
认证/current、approval/Credential及其它predicate、atomicuse/实际boundary仍未证。
不通过caller not_required或Ref类型自行裁定豁免；本片不建立任何“合法无approval
分支”。明显create/spawn结构/另phase不属于schema，形似未来WO/Run的Ref也不能
凭形状证明存在；相对于独立选择的未来/其它实例错绑必须拒绝。

不写Blueprint/C1/旧32CSV/CT292三表/旧r27-r31schema-loader-pins或工具。不发行
nativeOAD、不改业务verdict、不补U2/r35/r36决定，不发Gate/Evidence/成熟度。
没有SDK/VM/真实source读取/初始化/crypto验签/披露/effect；安装执行前置未闭
保持关闭。只运行本片内容组件合成测试，不把它当真实App端到端。

## 所有权与15白名单

STATUS.md、plans/README.md、本计划；contract_foundation下OPERATION_PAYLOAD_BINDING.md、
CT293_REVIEW.md、ATOMIC_TRACE.md、C2_C3_COMPLETION_PATH.md、SOURCE_INPUTS.md、
CONTRACT_CLOSEOUT.md；新spec/contract/source_inputs/operation_payload_binding下
README.md、run.py、binding.py、protocol.schema.json、source_binding.json及
tests/test_binding.py。私有证据限.checks/ct293-20261107；唯一恢复checkpoint沿用。
Root写，A/B未参与作者只读精确candidate双审；诊断不担终审，沿用已核显式
default/gpt-6-astra/high请求及独立运行元数据不可见边界，不写/联网/refs/运行
作者代码测试依赖/副作用/子代理。本会话已明确恢复直接合并PR授权。

## 验证、停止与Rollback

从原要求选择正常：两种投影、三outcome、完整四输入、context单独变更而
payloadDigest不变；拒绝逐业务字段及actor/lineage/target/operation/Grant/
Handling/sourcecut/time-use/idempotency/predecessor错绑，单改payload保旧Digest，
共同重算仍违独立选择，decision/query/局部摘要冒原Digest。正常不得由实现
生成期望。knownconflict加其它gap仍拒绝、knownmatchinggap保持未闭；no
authorityrefresh/replay、unsupportedphase、跨framefork、canonical/边界/资源。

复用CT281/282精确私有admitted工具视图及已有R34来源链；先核本次固定loader/
codecschema依赖闭包，工具来源/当前性未定不import。原完整toolmanifest及r34
accepted前后准入依既有launcher约定执行，不重跑无关suite。当前及只有精确
依赖的无Git导出跑本片suite，源码/Schema/输入受影响才重测。核15路径/链接/
UTF8LF/diff-show，必要finding闭后提交发布/PR处理及actual远端对齐。

把payload与授权context混一份、按caller声明豁免approval、gap自补、matching
变permission、漏原字段/wholebytes、来源漂移/越白名单/必要finding未闭即停
受影响部分，先更新计划。Rollback新显式提交，不改共享历史。正常结束后
清理本片无用途自有可再生export/writer/缓存，保验证审查/诊断/恢复、admitted
tools及原必要制品；安装执行、C2/C3全域与后继Gate边界保持。

## 当前结果

首轮24项suite因正常fixture的Grantnamespaceowner与cutlocator类型不符失败，
不计通过；改为原BP03namespace及Digestlocator，原Schema不变。当前24项及
48文件精确依赖/无旧Blueprint包/无Git导出24项均通过，完整toolmanifest和
r34accepted前后准入通过；六实现文件两处字节同。15路径/15新增链接/UTF8LF/
AST/diff通过，原代码/锁/Blueprint/C1/CSV不变。实质独立双审各0/0/0，无必要
finding；新增review链接后16条。最后登记另核精确增量及actual发布对齐，不能
以本内容关系提升实际source/current/准入或完整C2/C3。
