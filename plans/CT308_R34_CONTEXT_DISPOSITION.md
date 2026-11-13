# CT308 r34 Conversation 与 Context Engineering 当前处置

## Scope、状态及权威输入

`accepted / r34-context-disposition`。Root 唯一 writer，从实际 main 独立分支，
execution baseline 临时锁定于任务上下文。目标为 BP01 的两个正文章节及有效
ADR-BP01-004-R1/005-R1 关联的全部127原父：O-01-0086..0194、1020..1037。
不靠字节相同跳过当前含义/阶段/原owner/consumer核定。三组owner及Scenario
提案仍未被接受；本片不依赖未合并 CT301–307。

权威是[完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
member01的Context/Execution/外部owner矩阵、member02 Context and Conversation /
Context Engineering、两份有效ADR及原联合来源M02-U0118、MD-U1415/1434。
实际动作的BP03/数据/安全和BP02 target规则仅按真实适用分支消费，不能由
原fixture的一组保守角色变成全域固定前置。C1 A/B范围及
[完整退出](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)保持。

## 交付与方法比较

复用原bp01两CSV、CT270 member02定位与CT280 ADR定位及main已有C3组件。
比较覆盖原表、仅写章节摘要和独立逐父/工作/来源三表，选择第三路：保留
原16列/状态及source十列；追加当前predicate/owner/phase、direct/context
正反关系、可验证正常/单错/unknown/replay/phase预期、实际机器子覆盖和剩余。
使用标准CSV，不造新的ProjectControl协议、追溯框架或通用校验工具。

保127父的原source全部联合；35主source及3联合source分角色，联合source
的其它父仍在原BP01表，不因本片选择而免除。六Memory字段要求不能自定
Memory类型/原writer；已明Conversation/Context source-cut、真实BP03
privacy/lifecycle/安全消费与Context质量/变换分别分派。不把普通Context
read变成OAD A/B，也不以旧r27的current/predicate oracle或成功内容匹配
证明真实来源、当前性、指令权或实际dispatch权。

primary/joint仅表示来源选择范围，不自动成为逐父direct依据。首审发现原聚合
反边的32条新增current direct分类过宽，已按各predicate改为context；原字段及
全部原边不改。source表追加精确direct/context所选父，以区分同一work内不同
父对同源的两种角色；source-work两类可重叠，不代表同一父-source边双分类。

## 所有权与白名单

12 tracked路径：STATUS.md、plans/README.md、本计划；contract_foundation下
R34_CONTEXT_DISPOSITION.md、CT308_REVIEW.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；traceability下
r34_context_disposition.csv、r34_context_work.csv、r34_context_sources.csv。
私有可再生检查材料仅.checks/ct308-20261113/。其它路径只读。

## Non-goals、停止与剩余风险

不改原表/Blueprint/C1/机器/Schema/锁/AGENTS，不发行或接受r35/r36，不补
Memory原fact writer/key或Provider/approval-use/Scenario含义；其它978原BP01
父、Workspace/执行矩阵/Recovery及完整域/全域退出仍待。无新包、安装、
SDK/密码/VM/真实源/模型或领域case执行。实际服务未部署不自动归Blueprint
缺口，缺规范也不能单写App而移走。真实认证、source/current、OS/kernel/
资源、运行及平台Gate前置未闭时保持安装执行关闭。

发现当前源不支持原predicate、新writer/key/Scope或声明范围变化、输入漂移、
source无法定位、阶段自授权/未来输入循环或未闭必要finding时停止受影响
写入，先修计划并保留可审查diff。回滚用新显式提交，不重写共享历史。

## 验证、独立审查与发布

从原source反边独立算127集合，保原16列/38源十列、当前位置/内容与原理由；
逐父work及source-work direct/context双向核对；五类预期来自当前源，均
not_executed。核CSV列宽/唯一/UTF8LF/往返、链接、实际12路径及diff check。
旧工具/包/组件/测试无改动，复用有效证据，不重跑原suite或领域case。

冻结实体candidate，由两位未参与设计实现者只读独立双审：先从原需求与r34
推预期再审实现/断言/覆盖；显式default/gpt-6-astra/high、fork_turns=none，
不执行作者代码、不写文件、不联网、不创建子代理。关闭必要finding后登记
真实结果，按授权提交、推送、核实际远端、创建并附加PR；最终人工合并。
请求配置和不可见独立后端运行元数据分别说明。

## 当前结果与后继

127原父/38源/20工作已交付，保原字段/351边，按predicate分225 direct/126
context，127父-work及38 direct/21 context source-work反查完整。定向静态检查
通过；首审两路同一P2经32边重分类修正，精确修正candidate独立双审各0/0/0，
无剩余必要finding。登记仅同步结果，不再改实体三表，复用有效静态及审查证据。

原case与五类工作预期未执行、C3全部open；其它978原BP01父与全域退出仍待。
后继从实际main独立选择执行/多agent控制、Workspace assignment/use、Recovery
或状态矩阵剩余范围，不能把本分支或未合并切片当已接受上游。Memory原owner
决定、source/current/信任/运行/平台Gate及安装执行关闭保持；PR最终人工合并。
