# CT209 r33 原供给与首次目标 trust 的有限原子追溯

## 状态与前置

`in_progress / r33-provisioning-atomic-trace`。owner授权核剩余缺口/实际可达范围、
独立计划、有限source→owner→predicate→consumer→case追溯、验证、独立双审和
提交推送，PR由人工合并。主会话已核当前分支/HEAD及三棵树，工作区干净；
execution baseline只临时锁在任务上下文，不作为领域输入。继续现有topic和PR。

## Scope、适用输入与选择

唯一架构输入是[C1明确选择的完整accepted r33](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：
同包15成员/60有效ADR及[预先固定的包外接受预期](contract_foundation/R33_BLUEPRINT_ACCEPTANCE.md)。
[C1差异页](contract_foundation/R33_INPUT_DELTA.md)仅作增量导航，不能替代原文。
核member01 Lineage/Operation Authorization/Audit边界、member04完整原供给节及F6、
member11原供给验收段、完整有效BP03-001-R5；直接支持的旧trust/适用性/A/B只作
条件接口。原r31/r30追溯用于明确旧未证依赖，不作为新包base或fallback。

建立独立三表和说明页。源表逐段/项/表行定位本包闭行段和ADR；原供给新增
义务分别拆独立字段、适用条件、actor/producer/current/原写入边界及单故障反证。
fact owner、原输入owner、enforcer、阶段与consumer分列；每个source/material
参数须绑定自己的精确原owner，不设聚合source authority。18个F6原场景完整保留
premise/oracle与原序位；新增逐叶正常/单故障及必要时态分支均为未来要求。
所有implementation_status保持not_proven_here，case保持not_executed。

有限范围包含四项先存输入、五步顺序、仅BP03本地提交、跨owner未闭义务、
重试/竞争/轮换/撤销、后来A/B消费接口、无genesis/新Kernel准入与阶段分离。
不重做全部A/B/Grant/Handling领域；须明确CT183旧窗口哪些原义务保持、哪些
原供给/actor/当前性消费须按r33重核，禁止只改旧CSV行号或宣称全域重基线。

方案复用已有CSV三表及标准库读取/摘要/差异检查；纯散文难双向反查，独立
数据库/新图协议/新运行服务会引入无关语义和维护成本，故不采用。不新增
package/crypto/PKI/store/provider或协议选型，不用外部参考项目形成权威。

## Non-goals 与实际边界

现有service-account MappingStorage/MappingStore只消费预选SQLite根和caller材料，
BP03 LocalStore只登记自身OAD处置，不发行trust/read policy或认证actor；Grant
reader仍消费reported资料并保七项UNPROVEN。机器仍各锁r29/r30/r31，本片不写
Blueprint/接受记录/C1四实质页、spec/contract或tools，不迁机器锁、不运行服务。
原身份/认证/治理根、source/material/current/合法原读取与完整A/B证明仍缺；
不创设根/actor/隐式N/A，不宣布C2/U2/C3–C7、Conformance/Gate/Application退出。

## 所有权与逐文件白名单

主会话唯一writer，负责核心分解、依赖和最终验收。两位未参与本片设计/实施者
独立先据原需求/完整accepted输入列正常/边界/失败预期，再只读审精确Commit；
沿用已确认角色配置及观测限制，不递归、不改模型/权限/AGENTS。四条实质
追溯资产双审通过后冻结；最终仅收尾其余状态/导航并再审最终组合。

只写以下13条tracked路径，scratch仅`plans/contract_foundation/.checks/ct209-20261102/`：

- `STATUS.md`
- `plans/README.md`
- `plans/CT209_R33_ORIGINAL_PROVISIONING_ATOMIC_TRACE.md`
- `plans/contract_foundation/CT209_REVIEW.md`
- `plans/contract_foundation/R33_ORIGINAL_PROVISIONING_TRACE.md`
- `plans/contract_foundation/traceability/r33_provisioning_sources.csv`
- `plans/contract_foundation/traceability/r33_provisioning_obligations.csv`
- `plans/contract_foundation/traceability/r33_provisioning_cases.csv`
- `plans/contract_foundation/ATOMIC_TRACE.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`
- `plans/contract_foundation/ROOT_SOURCE_PREREQUISITES.md`
- `plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md`

## 验证与验收

检查13路径、UTF-8/LF/无symlink、本地链接及git diff/show --check。逐项反查
source闭行段/原ADR、全部有限源单位的处置、source/leaf/case双向集合，手工核
每叶独立谓词/唯一writer/原输入owner/适用阶段/失败oracle。18个F6原行完整
premise/oracle和顺序对原文逐字核，member11八个覆盖面均有正常与单故障要求。
八类覆盖须在CSV本身关联各类别具名正常case与对应原谓词故障，不能由说明页
对照或“漏覆盖”元检查替代；原input owner逐谓词核，不能统一归prior-root来源。
用实际CSV内存变异检缺/重/悬空引用、漏原源/字段、错owner/阶段/递归或future
前置、错oracle/场景序、冒称实现/执行；这些只检追溯一致性，不执行领域case。

实际按独立C1五项预期运行当前r33与仅新包17文件/必要追溯内容的无Git/旧包
导出accepted消费，并在两树做同等内容/反例检查；导出不得依赖.git、旧包或
旧scratch。113保护输入、1,159 tracked Blueprint/Contract/tools、12受测文件、
旧26CSV及C1四实质字节保持。旧28+2、1+43及业务/native证据仅按未变范围
复用，本片不重跑无关suite、不声称新增领域执行/性能结果。

两路独立精确审查必要finding关闭，记录剩余风险并提交推送，核HEAD/upstream/
实际远端/PR head相同、0/0且clean，自有命令与Git传输关闭，PR人工亲自合并。

## 停止、Rollback、偏差与后继

上游accepted tuple/内容漂移、源范围或原owner不明、无法给独立业务oracle、
输入循环/缺合法路径被误判允许、错提升机器/成熟度、未关闭必要finding、
白名单/共享写入冲突即停止受影响写入；Scope/验证实变先改计划。首次交付后
最多两轮集中返修；超限保留可审查现场并等待决定，不换身份重置。Rollback
以新明确提交/独立索引切片处理，不重写共享历史或清理用户工作。

当前无新增偏差。后继据可定位leaf先核单个原producer的真实来源、已有身份/
治理授权、独立current及合法读取供给；前置可核才选有限C3载体/消费实现。
缺原输入仍blocked，零根genesis不在本profile内；旧r30/r31全域退出与U2仍开放。

## 当前验证

实质三表及说明页形成119源单位、190叶/接口、218未执行要求（190逐叶故障、
10具名正常、18原F6复合要求）。当前与独立仅新包/必要追溯内容的无Git/旧包
输入树均通过内容/双向引用及61个真实CSV内存变异拒绝；实际按C1五项独立
预期的r33 accepted消费各通过。原根缺失不作N/A、内容/own-cut/原source/
Lineage/Audit owner分离、commit时序和A/B无递归边界有定向拒绝覆盖。
这些只证追溯与输入一致性，不执行218领域要求。13路径/1,090本地链接/编码/
Git检查通过，113保护、1,159 tracked Blueprint/Contract/tools、12受测、旧26CSV
和C1四实质保持。独立双审待完成，实质候选尚未接受；原28+2/1+43及业务/
native仅按未变字节复用。

## 第一轮集中返修

首轮两路独立审查各2项P2：部分原输入owner误归身份/治理根，member11八类
验收leaf/source未在CSV连到说明页已列的具名正常及实际原谓词故障。进入一轮
集中修正：逐谓词核O054、原治理评价/own OAD、重试/当前槽及同类参数来源，
保Lineage、每个原source、BP03自身状态和原定义/验收责任分别；八类补三表
实际双向case链，元检查只作附加要求。增加原owner替换和类别缺/错连反例，
原治理评价的scope/applicability按Lineage、source object/representation、BP03
policy分别拆叶，避免同一谓词行隐藏跨owner证明；仍在已列原文范围内。
重新核当前及无Git组合，不动上游、旧表/C1或机器。原42结构检查通过不关闭
这两项语义finding；修后另交精确提交独立复审。

## 第二轮集中返修

第一轮复审一审0/0/0，另一审有1项P2：O188–O190复制了循环own-OAD场景，
O190还误连原source producer/input而漏BP03 producer/原操作授权。仅定向修
这三叶的精确source及对应原F6/双向case关系：object scope接跨scope场景，
representation接缺失/扩大场景，policy接BP03原producer/当前许可和缺许可场景。
增加保持三表图一致的错源反例，再核两树；原119/190/218及范围保持，四实质
复审前不冻结。原55检查不足以关闭本项，修后再审精确提交。
主会话另发现反例数量批量更新误触STATUS/计划索引中CT75/CT77旧测试数字，
本轮按起始内容恢复；增加七份既有导航移除CT209新增段后与execution baseline
逐字相同的检查，避免改标任何旧记录。此比对仅为临时Repository修改范围验证。
