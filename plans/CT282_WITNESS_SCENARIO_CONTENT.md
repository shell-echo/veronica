# CT282 r34 Kernel Scenario整体内容与branch闭包

## 状态、目标与权威输入

`accepted / witness-scenario-content`。从clean main锁定execution baseline于
会话，主会话唯一writer；两名未参与设计/实现者独立复核精确candidate。
按根AGENTS/STATUS/plans索引/[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[原C2/C3退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)。
具体原义为member10 Authority/Coverage/Execution integrity、member01 Witness
高层输入与phase、member09显式零target、ADR-BP05-001-R1。复用
[CT281](CT281_WITNESS_BRANCH_DESIGN_BINDING.md)有效编码/拒绝证据，不重做旧定位。

## Scope、候选比较与Non-goals

补整体Scenario typed内容、精确branch成员闭包与逐覆盖行观察关系。CT46的
设计字段/15覆盖/设计执行分离可复用，但r27锁与opaque guard不能重标为r34
native source。选在既有source_inputs/witness_branch_design扩充；复用CT01
严格JSON/JCS/Schema、CT281单帧关系、r34既有准入，不引新包或自写通用机制。
逐帧沿用64KiB限制，manifest精确列branch身份/Digest，caller显式提供全部
独立帧；总帧数/字节有界。整体先核typed root/成员与同Scenario/fixture/
Contract/Blueprint绑定，再派生候选Scenario Ref；无任意dict hash或缺成员fallback。
首次正常样例发现逐行完整关系重复嵌入root超过64KiB，整次测试不计通过。
保持原限制，将十五行关系也置于独立typed帧，由root逐行精确绑定key/
definition/Digest；caller同时显式给全branch与全row帧。组合统一核最多64
branch+15row及2MiB总输入，不删除字段或放宽解析限制，验证相应增加row
缺/额外/换序/摘要/跨row错绑。此调整先记计划，再改wire/API及用例。
根内容保完整60 ADR与所有设计字段组；每覆盖行明确自己的branch/expected/
allowed-unresolved/effect及observation选择，跨帧核Ref/Definition重绑定；共享
branch不能自动继承另一行证明。十五行只作当前有限Kernel profile，不成永久枚举。

不改Blueprint/C1/32CSV、旧CT46/47或下游pins，不发行/接受r35；不发真实
Scenario/Applicability/execution/verdict/Evidence/Gate，不执行受测系统/外部SDK/VM。
planned身份、设计要求与未来actual source/输出分开；不预存未来成功/cleanup。
内容闭包不证明domain predicate、完整真实效果集合、可信source/current或C2/C3
整体退出。未知authority/current/key不由下游补writer/CAS；不得只写归App删规范。

## 所有权与14路径白名单

STATUS.md、plans/README.md、本计划；contract_foundation下
WITNESS_SCENARIO_CONTENT.md、CT282_REVIEW.md、C2_C3_COMPLETION_PATH.md、
SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；既有witness_branch_design下README.md、
run.py、source_binding.json，及新增scenario.py、scenario.schema.json、
tests/test_scenario.py。CT281 branch.py/schema与20项测试字节不变。
私有证据限.checks/ct282-20261107/，持续恢复只用原唯一checkpoint；reviewer只读。

## 验证、审查与完成标准

先从原源独立选正常/边界/拒绝：完整/缺额外重复/换序/错Digest成员、
跨Scenario/Contract/fixture、跨帧同identity异内容、逐行缺expected/effect/
unresolved/observation、共享branch错借边界、null gap传播、十五行缺项/
空target豁免、三信息层/两产品lineage/四scope、future execution预存、setup
环与sampling/validity、精确独立期望/重放不刷新权限。核canonical往返/类型/资源。
只跑新增Scenario suite及必要组合，未变20项证据复用；当前及精确依赖无Git
验证，复用CT281私有精确工具视图并做原完整前后准入，不修原漂移环境。
核14路径/实际路径/链接/UTF8LF/diff/show --check；精确实质双审关闭必要finding。
提交发布/PR处理后实际核本地与远端一致；Git/Repository review不代领域权威。

## 停止、Rollback、偏差与风险

baseline/输入漂移、并发越界、需新owner/key却要正向发行、设计与执行混同、
用声明闭包冒充全部语义或真实source/coverage、finding未闭即停受影响部分。
Scope/验证实变先更新计划；回滚用新显式提交/索引切片，不改共享历史。
r35未答、完整C2/C3目标及原五false/kernel/供给/信任/隔离/执行停止点保持。
当前及34文件最小无Git导出各21项新增Scenario测试通过（4.508s/4.498s），
正常样例含31branch/15row帧；完整r34/60 ADR/包外接受预期与既有八包/工具
前后准入通过。CT281三实质文件字节不变，复用原20项而不重跑。
首次root超限整次失败；拆帧后一次负例仍误测只检查root的encode而非完整
row闭包，已改测试到真实whole Ref API，旧失败不计通过。两路首审各0/1/0
发现同一null absence effect subject未核根声明；现observation/outcome/
alternative/effect主体均须在根声明，新增未声明主体拒绝、显式声明后仍保
gap的测试。修正后21项覆盖新增差异，两路精确实质复核各0/0/0，原P2关闭。
14白名单路径/16新改链接/UTF8LF/diff/show通过；六页登记增量及实际发布/
远端同步另核，不据本页预称远端已完成。Scope不变，拆帧/API调整如上。
