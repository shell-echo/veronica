# CT281 Witness branch设计的原owner与观察绑定

## 状态、目标与适用输入

`accepted / witness-branch-design-binding`。从当前clean main锁定execution
baseline于会话；主会话唯一writer。目标是推进C3中原本仅靠opaque
expected/absence/observation Ref及synthetic design guard承载的关系，并给
C2当前逐义务处置，不再增加字面定位入口。输入仍是完整accepted r34
15成员/60 ADR及[C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，具体原义来自
member10 Authority / Coverage / Execution integrity、member01 Witness边界、
member09显式零target及ADR-BP05-001-R1；根AGENTS、STATUS、plans索引和
[C2/C3退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)适用。

## Scope与方案比较

复用CT46的Scenario/Applicability设计素材及CT01成熟JSON Schema/JCS/有界
解析、r34 commissioning runner的既有工具与完整accepted输入核验。
CT46旧r27候选和CT47/下游pin保持不变；直接重标会假称全量迁移。
不引新包或自写JSON/密码机制。选`source_inputs/witness_branch_design/`
有限组件：一个branch的planned Scenario identity、fixture/Contract/Blueprint/
obligation精确输入；每项expected outcome与自身authoritative observation、
每项禁止effect与自身absence observation的原owner/boundary/subject关系；
两组owner可以不同，缺absence映射保显式gap；独立完整期望内容比对。
既有定义Ref与planned subject身份分开，不要求未来execution/source fact已存在。
这是可组合的未发行设计片段，不是新的永久scenario/type/owner枚举。

## Non-goals与所有权

不发行/接受r35，不改r34/C1、32CSV、旧候选/locks/AGENTS；不发完整Scenario、
Applicability、execution/verdict/Evidence/Gate，不运行受测系统或外部SDK。
不从reported owner/header或内容相同推信任/current/授权；实际读取/披露、
域predicate codec、22字段全包/15覆盖闭包、execution/cleanup及C2/C3整体仍待。

白名单：STATUS.md、plans/README.md、本计划；contract_foundation下
WITNESS_BRANCH_BINDING.md、CT281_REVIEW.md、C2_C3_COMPLETION_PATH.md、
SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
witness_branch_design/下README.md、run.py、branch.py、branch.schema.json、
source_binding.json、tests/test_branch.py。无其它writer；reviewer只读取证。
私有验证/审查/发布收据仅.checks/ct281-20261107/，持续恢复仍使用原唯一checkpoint。

## 验证、审查与完成标准

从原规则独立设计正常/negative/fault、错owner/边界/subject、非权威代替、
未来结果预存、缺absence、重复/悬空ID、同identity异Digest、精确输入漂移、
期望不随actual自选、重放不刷新current等用例。核严格JSON/canonical往返、
必须字段/边界/资源、闭合schema无外部解析；仅使用已admitted本地工具。
当前及精确依赖无Git导出跑本片定向测试；旧有效证据按未影响范围复用。
若原工具目录因额外未登记文件不通过，原目录只读保留；仅从既有锁定
制品核定的必要原文件复制任务私有精确工具视图，再经原完整准入验证。
不下载/升级/修改原环境或放宽检查，未通过前不执行候选依赖。
核路径/链接/UTF8LF、diff/show --check；两名未参与设计/实现者审精确candidate，
必要finding关闭；提交发布、处理PR，实际远端与本地对齐另核。

## 停止、Rollback与剩余风险

源/输入漂移、并发越界、需要新Blueprint writer/current/key、用设计字段替
实际证据、与原domain语义冲突、必要审查未闭即停受影响部分。实质范围或
验证变化先更新计划。Rollback用新显式提交/索引切片，不重写共享历史。
全域C2/C3和r35选择仍开放；原独立信任、隔离、kernel反证及安装执行关闭
保持。部署服务未实现不单独阻规范定义；缺规范关系不能只写“归App”。

## 实际结果与偏差

当前及31文件最小无Git导出各20项合成设计关系测试通过，完整r34/60 ADR/
独立接受预期与八包/工具准入前后检查通过。首个工具预检在执行测试前因
额外字节码失败；过滤复制又发现三份原distribution字节码漂移，依赖均未执行。
原目录保留，任务私有runtime从既有同摘要archive重建，site必要文件逐项
核原wheel/RECORD后复制，原完整准入通过，不下载/升级/放宽检查。
这不是修复原工具环境；两次失败如实保留，不计为通过。无scope变更，
验证恢复补充已在执行前写入。首路审查发现allowed_unresolved同ID异内容
未被整行去重阻止，已按ID唯一修正，补同ID异value/definition拒绝及不同ID
合法alternatives；修正后两入口20项通过，原19项证据不覆盖新差异。
修正后精确实质双审各0/0/0，原P2已关闭；14白名单路径/15新或改链接/
UTF8LF/diff/show核通过。六页登记增量与实际发布/远端同步另核，不据本页
预称远端已完成。仅接受局部设计关系表达及准确未闭边界，C2/C3原退出条件保持。
