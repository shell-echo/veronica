# CT284 r34 Witness设计、Applicability与phase的当前语义处置

## 状态、目标与适用权威输入

`accepted / r34-witness-design-disposition`（仅有限C2语义处置）。当前main无漂移基线临时锁于
会话，Root唯一writer；完整C2/C3目标及原退出条件保持。本片完成C2的
当前语义迁移和缺口分派，具体C3实现由明确子项后继完成。

输入为根AGENTS、STATUS及索引、[当前C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[固定退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)、
原[bp05义务/来源](contract_foundation/traceability/bp05_obligations.csv)、
[CT280定位](contract_foundation/R34_TRACE_RECONCILIATION.md)及其固定frames。
原r34 member10/01/11/12、BP05-001-R1及被实际读取子项消费的member04/06
为规范依据。CT279/283仅待决提案，不能补权；旧CT46/47仅改编素材。

## Scope、比较和Non-goals

固定选择O-05-0001至0046、0854至0860共53个旧入口，保留原860行/r29
及原32表。新独立两表逐行记录当前r34来源、实际owner/生成消费phase、
前置与输出区分、已有覆盖及具体缺项；缺项有反向父行、明确分类和正常/
单项错误/unknown/重放/phase预期。新增子项数由实际分解产生，不当全域
atom总数、测试或平台Gate。七条phase按各type分别分派，不能一条状态
掩盖Scenario/Profile/Definition/Result/Baseline/freeze/Evaluation/Approval。

比较直接重用CT46 assess、再做新匹配wrapper及当前语义处置：旧r27模型
含未被当前源授权的Scenario revoke/head，表格owner摘要也不等原子owner；
新wrapper不解决native predicate/total mapping，故本片先做可验收的C2
迁移。复用CT281/282确有的字段/关系及有效20/21测试，不改标旧pass。

不改Blueprint/C1或接受r35/r36，不写任何Contract机器/Schema/locks/guards、
旧32CSV、外部依赖或AGENTS；不运行真实producer、SDK/VM、密码学、Witness/
Conformance/Gate，不产生安装执行准入。没有新政策引擎/通用协议/类型。

## 所有权与十一条白名单

Root只写STATUS.md、plans/README.md、本计划；contract_foundation下
WITNESS_DESIGN_DISPOSITION.md、CT284_REVIEW.md、ATOMIC_TRACE.md、
C2_C3_COMPLETION_PATH.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；
traceability/r34_witness_design_disposition.csv及r34_witness_design_gaps.csv。
私有检查位于.checks/ct284-20261107，恢复沿用唯一checkpoint。reviewer
只读Git对象/文件，不写/联网/refs/执行作者代码或测试/依赖，不创建子代理。

## 验证、停止与Rollback

核53父行恰为固定选择集、旧原文不改；当前22来源定位复用有效frames，
人工核当前规范含义，不凭字节相同自动迁移。每一父行有实际处置/缺项，
每个子项有反查原行/原文及完整场景预期，不能用Ref/coverage key/owner
名字充足代native语义或可信源。仅0854的Scenario自身含义精确保留
Blueprint待决；其它未实现/源角色待核不一概升级架构缺口。

检查CSV往返、唯一性/非空/双向关系、实际路径/新链接/UTF8LF、十一白名单、
diff/show；本片不改行为，不新建测试框架或重跑旧suite。精确candidate
独立双审，关闭必要finding后提交发布与PR处理、核本地与实际远端一致。

输入/范围漂移、出现遗漏且需扩源、当前语义不明却被写成完成、owner或
类型含义缺口被下游填补、必要finding未闭即停受影响工作，先更新计划。
回滚用新显式提交不重写共享历史。完整C2/C3、C4–C7及真实信任/OS/运行
仍按原退出条件，不由本片处置完成推高。安装与执行保持关闭。

## 实际结果

53父行/39缺项已形成，22旧来源按独立当前位置核对；全部父/子双向、
CSV往返、五类预期及open/not_executed状态、十一白名单/41新增本地链接/
UTF8LF/diff检查通过，实质独立双审各0/0/0、无必要finding；登记新增
review链接共42条，规范表未改。代码/旧32表不变，不重跑旧测试；
最后登记增量/发布与实际对齐后继核，不预称远端完成。完整C2/C3和
C1/待决Blueprint/安装执行边界保持。
