# CT280 完整r34剩余来源与联合追溯核对

## Scope、输入、状态和所有权

accepted / r34-source-and-trace-reconciliation。从main临时锁execution
baseline于当前任务上下文；根唯一writer。上一片owner提案已发布，r35
发行/接受/C1决定问题尚未收到答复；本片只推进不依赖该决定的当前r34。
若接受输入实际改变，先停受影响范围、更新计划，禁止悄然重标。

输入为[完整C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立r34预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)、
[已核剩余范围](contract_foundation/C2_C3_COMPLETION_PATH.md)、
[原子追溯](contract_foundation/ATOMIC_TRACE.md)、[原退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)、
完整accepted r34及原r29比较文本、32原CSV、十份已审member00–09 JSON定位。
r30/r31/r33原member11/DECISIONS仅为各有限source片段的比较，不作新包base。
原数据与当前规范是预期来源，不由新实现自行定义语义。

交付固定范围只读联合入口、精简显式frame映射和当前解释。将剩余1720
旧来源分为BP05三成员188、README44、DECISIONS1488；58同文ADR按完整
frame定位，两被替换ADR的53原单位只保历史，不扇出绑到整个新payload。
README六改写、DEC声明值变化/新增与既有四增量分开处理。联合十份有效
定位核完整15成员当前非空文字覆盖，保literal/context/value-change区别。

核九域原2813 source/7549义务/13479正反边集合与直接改写影响，保原
implementation状态/作用域和未执行case；这组计数仍属r29，不是当前唯一
义务数。原32表、十个旧入口不修改、不重跑旧suite，不把文本覆盖升级为
当前语义穷尽。全部C3缺项、U2及owner待决定问题继续按原条件退出。

## 白名单和Non-goals

仅12 tracked路径：STATUS.md、plans/README.md、本计划，
plans/contract_foundation/{R34_TRACE_RECONCILIATION.md,
r34-remaining-source-frames.json,CT280_REVIEW.md,C2_C3_COMPLETION_PATH.md,
ATOMIC_TRACE.md,CONTRACT_CLOSEOUT.md}，以及
tools/source_trace_probe/{README.md,remaining_map.py,test_remaining_map.py}。
自有scratch限.checks/ct280-20261107/；唯一目标恢复入口仍
.checks/pr-stack-20261107/CHECKPOINT.md。

不改Blueprint/接受记录/包外预期、C1、32CSV、原十JSON/代码/测试、Contract
机器/Schema/loader/locks、guards或AGENTS。不选择新writer或发行/接受r35，
不定义新平台Gate/Evidence/schema，不引入package/SDK/网络/下载或候选运行。
CT267/kernel/独立供给信任/OS资源停点与六proof/五false保持。真实source/
current、领域case、安装执行、Conformance/Gate和App准入不由本片获得。

## 方法、验证与证据复用

复用member00已有stdlib纯函数、十份不变已审定位、32表和既有有限增量。
新入口使用固定输入pin/当前C1 tuple与显式frame数据，仅处理已知规范
marker/表行和行区间，不充当通用Markdown解析器或Blueprint接受verifier。
完整通用迁移框架或重新实现canonical验证无必要；纯偏移又无法区分
两替换、六README改写及声明区变化，因此采用受限文本/frame关联。

固定输入仅是本入口的Repository完整性限制，不是全仓manifest、issuer
认证或current证明。数据字段/有序集合/行界须严格；不得zip截尾、过滤
非对象或把bool当行号。source kind/disposition/reason/原链接从原表保留，
改写涉及的直接旧义务列明需语义重审，不反推其它行全域不受影响。
增量中dependency_open、not_proven_here和not_executed均保原scope。

需求驱动验证正常、缺重增乱序、前中尾非对象、行界/type、错frame/ADR/
revision、两替换虚造逐叶等价、声明值/新增吞并、README六改写误等价、
旧状态/反边/未执行case、pin漂移、六false/未知字段/重复键及往返。
运行新入口及相关定向测试；只导出其显式依赖的无Git最小副本，结果须
同当前入口。此导出不代完整Blueprint/全仓无Git或平台Conformance。
实际路径、UTF8/LF、新本地链接、diff/show检查；复用有效旧证据不重跑
旧矩阵/大制品摘要/密码/SDK/VM。范围相关完整验收在需求收敛后集中完成。

跨域来源/追溯工具由两位未参与设计/写入者从原规范推正常/边界/失败后
独立只读审精确candidate，按已确认显式配置；请求值不作后端元数据证明。
实质冻结后的状态/审查登记只复核增量，不以原审覆盖新实质差异。

## 停止、Rollback、偏差与剩余风险

输入/所有权漂移、无法唯一定位、超出显式差异、全域正反关系不明或需
补新架构含义时停受影响写入，先记真实未闭范围并更新计划。不得为使
输出全绿将未匹配单位丢弃、改旧CSV或将changed标literal/N/A。
Rollback用新显式提交，不改共享历史。命令/reviewer结束后清本片明确
无用途可再生物，保必要结果/诊断和旧大制品，不清用户/共享缓存。

本片有限交付不等C2/C3完成；全域当前原子语义、改写影响的传递依赖、
owner恢复及全部C3机器规范边仍按原退出条件闭合。偏差与实际结果据实
登记；待owner问题不重复提问、不因无答而执行依赖动作。

## 结果与审查

1720原单位全部有据处置：1667当前定位、53只保历史；58同文ADR/两替换、
六README改写、4声明值变化/3metadata新增及279 profile的268/9/2关系均
明确。与既有十map的192 profile合为原471记录，重叠不加总义务，当前
15成员非空文本全有定位。原九域2813/7549/13479正反边和原四状态保持；
309直接旧义务ID由原reverse独立测试得到，传递影响和当前语义未证。

17定向unittest方法通过（11.944秒）；实际当前CLI及61文件无Git最小
副本均exit0、输出相同。12路径/原19新链接、UTF8/LF/diff/show通过。
无heading在CSV空串/读取器None的表示差异已在交付前调试中正确处理，
不对规范正文归一化；真实context变化仅前三README单位，无Scope偏差。

实质独立双审各P1/P2/P3=0/0/0，无必要修正，见[审查](contract_foundation/CT280_REVIEW.md)。
新代码/数据/测试/解释与其它四导航保持已审字节，最终仅四登记页增量
精确复核；新增登记链接另核共20。旧suite/大制品hash/密码/SDK/VM/Gate
均未重跑或执行。命令/reviewer结束后清明确无用途的可再生最小导出，
保文件清单/结果/必要诊断及原材料，不清共享缓存。

accepted仅指有限source工具与联合关系交付，不是当前全域原子语义/
传递依赖、source/current、C2/C3或后继成熟度通过；当前唯一义务总数仍
unknown。r35 owner问题无答，C1仍r34；独立信任/安装执行前置关闭保持。
