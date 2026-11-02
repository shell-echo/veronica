# CT215 r34 首次安装新增义务的有限原子追溯

## 状态、Scope 与权威输入

`accepted / r34-installation-atomic-subset`。主会话已核 branch／HEAD／暂存、
未暂存与未跟踪内容，干净起点的 execution baseline 只锁在执行上下文。owner
授权独立计划、source→owner→predicate→consumer→case 追溯、验证、独立双审、
提交推送、实际同步与 PR 处理。最终合并按现行人工规则，不沿用上次仅 #23 的临时例外。

唯一架构输入是 [C1 选中的完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及 [预先固定包外接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)。原文
重点为 member00 初始身份、member01 本地所有权、member04 完整首次安装节、
member11 安装验收及完整有效 ADR-BP03-001-R6。全包 15 成员／60 有效 ADR
保持选择；[C1 差异](contract_foundation/R34_INPUT_DELTA.md)仅作导航，不替原文。

新增独立三表与说明，分解外部委任原供给、精确各维度、原 actor 分支、合法
披露、claim、Lineage／BP03 各自本地提交、阶段／current、关闭／只读交接、
Audit、幂等／撤销／轮换／恢复／anti-rollback 及成熟度分离。明确原事实 owner、
每个原输入 owner、enforcer、phase、consumer、正常与逐叶单故障 oracle。
member11 三种具名正例及各验收类别须在 CSV 本身回链实际谓词与故障，不能
只连“少测试”元检查。完整 R6 的保留 Grant／原供给／A/B 作为具名开放依赖，
不冒称全部旧域原子分解或当前全域 C2 退出。

## Non-goals、实际可达范围与方案

原 29 CSV、C1 选择四实质页、Blueprint／接受记录、全部机器代码／锁保持。
不执行或伪造 commissioning／custody／源服务，不发行身份、政策或领域权。
现有 r31 mapping 只登记独立供给的产品 service-principal；r31 OAD 本地组件
只登记处置；r30 Grant 读取仍保原未证边界。它们不实现初始 governed Veronica
service actor、初始 policy 或独立 claim continuity；实际原输入／合法获取及
可消费实现仍缺。逐叶均 not_proven_here，case 均 not_executed；不宣称 C2/U2、
C3–C7、Gate、Application 或真实安装已完成。

复用已有 CSV 三表／竖线引用和标准库内容／引用／摘要检查。散文不能替代
双向逐叶反查；新增图服务／数据库／协议会引入无关成本，不采用。不选 wire、
crypto、KMS、provider、存储或新 Kernel／public Port，不引入依赖或兼容分支。
外部参考不能成为本片架构权威；既有合法输入／治理／A/B 义务仍约束实际消费。

## 所有权与白名单

主会话唯一 writer，负责核心分解、原文核对和整体验收。两位未参与本片设计
实施者先据原需求／原文列正常、边界、失败预期，再只读审精确 candidate
Commit；沿用已确认配置／观测限制，不递归、不改 AGENTS／模型／权限。
四实质（说明与三 CSV）必要 finding 关闭后保持字节，收尾七导航／记录页并
再审最终组合。仅写以下 11 路径；scratch 限 `.checks/ct215-20261102/`：

- `STATUS.md`
- `plans/README.md`
- `plans/CT215_R34_INITIAL_INSTALLATION_ATOMIC_TRACE.md`
- `plans/contract_foundation/CT215_REVIEW.md`
- `plans/contract_foundation/R34_INITIAL_INSTALLATION_TRACE.md`
- `plans/contract_foundation/traceability/r34_installation_sources.csv`
- `plans/contract_foundation/traceability/r34_installation_obligations.csv`
- `plans/contract_foundation/traceability/r34_installation_cases.csv`
- `plans/contract_foundation/ATOMIC_TRACE.md`
- `plans/contract_foundation/SOURCE_INPUTS.md`
- `plans/contract_foundation/CONTRACT_CLOSEOUT.md`

## 验证与验收

核 11 实际路径、UTF-8/LF／无软链／本地链接与 git diff/show --check；全部
其它 tracked 字节（含 29 CSV、C1 四实质、所有 Blueprint／Contract／tools）保持。
源闭行段／ADR identity 直接反查完整 r34；有限新增段落无遗漏处置，支持依赖
明确开放，source／leaf／case 关系双向无缺重悬空。手工逐叶检查唯一 owner、
适用阶段、原输入来源、独立 oracle 与原文，不把内容检查当领域语义证明。

当前树及仅 r34 的 17 文件包／必要追溯内容的独立无 Git／旧包导出，均运行
相同引用／原文／语义约束检查与真实 CSV 内存破坏反例，并按 C1 五项独立
选值实际执行 accepted 消费。反例覆盖缺／重源或边、错原源、错 owner／阶段、
缺绑定、跨 owner 提交、future target 循环、receipt 代 current、过早 eligible、
closure 封死 final-read、恢复重开、unknown 作 N/A、错 case oracle／状态。
正常安装／同 payload partial resume／普通轮换各有具名正常要求；所有单故障
实际原谓词可回查，不用验收元检查替代。其它原测试只按未变范围复用，不跑
无关 suite／native，不声称实际执行未来领域场景。

必要 finding 关闭，独立实质及最终双审完成后提交推送；核 HEAD／upstream／
实际远端／PR head 一致、0/0 clean，自有命令／传输结束。PR 创建或更新及
自动审查情况另核，不提前声明通过或合并。

## 停止、Rollback、偏差与剩余风险

accepted 内容／tuple 漂移、owner 或原 oracle 不明、范围扩大、虚构原材料／
合法权限、循环或未知被放行、机器锁／旧证据误提升、白名单冲突、必要审查
未闭即停受影响动作；先修计划才改变实质 Scope／输入／验证。首次交付后
最多两轮集中返修，不能换身份重置。Rollback 采用新的明确提交／已索引切片，
不改不可变包、不重写共享历史或清理用户工作。

当前无偏差；真实外部委任／custody／原材料与合法当前读取尚未供给，可达
实现须据本片具体叶另选。原 r33 供给、r31 OAD、r30 Grant 及 U2 旧缺口保留，
追溯数量不作唯一义务总数或完成率；后继先选单个可验证输入／owner 边界。

## 首审前验证范围

形成 88 源单位（24 直接追溯／44 开放依赖／20 metadata）、203 叶和 215 未来
要求（203 逐叶单故障／12 具名正常）。当前及仅新 17 文件包／必要追溯内容
的无 Git／旧包导出，各 72 个实际 CSV 内存破坏反例被拒绝，按 C1 解析五项
独立预期的实际 accepted 消费均通过。源窗口无遗漏处置、双向引用、两 writer
各 20 mandate 维度及重点 owner／phase／final-read／恢复守卫通过；仍须独立
对原文作语义验收，不能把这些检查当 215 个领域场景已执行。

11 实际路径、1,065 本地文件链接／编码／Git 检查通过，其它 2,504 tracked
文件（含原 29 CSV、C1 四实质与全部 Blueprint／Contract／tools）保持。
原 component／native／真实 commissioning 未运行。首次写 scratch 时磁盘短暂
不足，未成文件；随后空间恢复，无文件清理、无范围或原输入变化，不影响
当前证据。当前实质独立双审待完成，不预报 accepted 或推送／合并。

## 第一轮集中修正

首审权威路各 0/0/0，语义路 P1/P2/P3 及 blocker/major/minor 各 0/2/0：
缺实际 handoff（区别于 handoff_read）两 writer 原输入 current 叶，以及 BP03
自己的 immutable result 叶。原文 member04:256–257／289–295 与 member01:142–144
直接约束；final-read 后撤销仍需停止 handoff，current 槽不能替不可变结果。

保持旧 leaf identity，增加 11 条具体叶和其单故障，N03/N06 明确原正常边界；
claim 原披露许可与 custody 职责另作澄清。当前 88 源／214 叶／226 未来要求，
仍未证／未执行。新增三项保持图关系的回退检查，当前树 75 反例和实际 C1
消费通过；无 Git 导出及精确双审继续核验。Scope、原输入、11 白名单和原
2,504 保护文件保持，不扩大为真实安装或全域退出；集中返修一轮。

## 第二轮定向来源修正

权威复核确认原两项已关闭，另有 O071 将 custody allocation 与原 disclosure
owner 的合法 reads 合为一叶的 P2；notes 分责不能代原子谓词／oracle。第二轮
仅移除 O071 的跨 owner 合并，合法 reads 由已有 O057–O064／N01 直接承接，
补 claim 步骤原源边和实际 input／handoff reader consumer，不增新叶／owner。
88 源／214 叶／226 未来要求与原范围保持；当前 77 反例和实际 C1 消费通过，
无 Git 导出／精确双审继续核验。新增两项保图回退防止混回原来源／移除阶段
边，集中返修两轮；必要 finding 未闭即停受影响后继，不以旧零 finding 覆盖。

## 精确实质复审与当前交付

两轮修正后两位未参与设计／写入者的精确实质复核 P1/P2/P3 及
blocker/major/minor 均 0/0/0，三项必要 finding 已关闭，无未关闭偏差。四实质
保持已审字节，其它七页仅收尾当前状态／导航／验证记录，最终组合再只读
复核。当前和无 Git 新包输入树各77内容反例及实际 C1 消费通过，独立语义
审查者另执行77纯内存反例和两树接受消费，全部命令已结束。原2,504文件／
29 CSV／C1／Blueprint／机器保持；这些不执行226领域要求或真实初始化。

accepted 仅指有限 Repository 追溯交付。原 source/owner/predicate/consumer/case
可直接从完整 r34 与三表恢复，不依赖 Git/scratch；44保留依赖及全域C2/U2、
真实C3–C7／Application仍开放。后继先核单个原 commissioning 输入／claim
接口的真实供给和可验证边界，再选明确owner的有限实现。推送／实际远端／
PR和最终组合状态另核，人工合并，不借本片接受提升任何平台成熟度。
