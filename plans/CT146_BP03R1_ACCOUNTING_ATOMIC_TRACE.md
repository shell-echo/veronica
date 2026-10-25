# CT146 BP03R1 技术用量／Budget 与结算原子追溯

## 状态、范围与授权

`in_progress / bp03r1-decomposition`。所有者授权继续下一有限切片、独立双审、提交并
推送。主会话在可见任务上下文锁定未漂移当前HEAD为execution baseline，不将提交链
写入tracked内容。起始tracked/index干净，仅旧checks未跟踪且全部保留。主会话负责
原源核实、关键分解、整合与验收，独占writer；两名未参与写入reviewer独立审精确
candidate。沿用已接受同preset型号元数据不可见边界；agents.enabled=true，
features.multi_agent未显式关闭，不改配置、不递归委派。

本片完整BP03R1 181源单位＝member05的88＋三项ADR的93（33/29/31）。此前BP00／
BP01／BP02／BP03基础分别接受；本片后R2 148、R3 243及BP04/BP05 582共973单位
仍pending。源单位／追溯行／case数不是功能率、唯一义务数或上线完成率。C2/U2开放，
已有Memory六项、Provider三项上游阻塞，approval-use一项归属未决的四阻塞行及四项
BP03基础C3来源待核保持，不由R1补写原owner或推进依赖未恢复的positive实现。

## Scope、适用权威输入与设计

按根AGENTS→STATUS→plans索引／本计划→C1的CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE及CONTRACT_CLOSEOUT／ATOMIC_TRACE读取。
唯一架构输入是完整accepted r29十五规范成员／六十有效ADR；精确Digest及独立包外
信任见BLUEPRINT_INPUT_SCOPE。分解member05与同包ADR-BP03R1-001/002/003-R1；
同包member00/01、02、03/04、08及BP04相关ADR只作相应交界核实，不用旧包/Git补源，
也不以C1路由选择或旧候选反向定义架构。

1. 三个R1 logical authority与BP04 Accounting Application Executor分别映射；商业
   原件、操作投影、原始source、认可／调整决定、Entry及watermark保持独立。原始
   issuer/collector与平台source登记分开，缺失不推零、存在不自动认可。
2. shared identity按载体逐字段记录发行绑定；planned/request参数不要求未来决定、
   Entry或watermark预存。字段适用性、producer/source证明与当前消费分别列缺口，
   未明issuer不靠命名补齐；确需新架构含义才返Blueprint。规范维度／单位／归一化
   规则版本、precision/rounding/source-preservation分开，不靠显示label判断相等。
3. 原始recognition、correction、reversal及late-original按各自前驱／absence和current
   条件分解；same-key replay、changed payload、竞争head／重复original、跨边界、
   cycle/forward-reference/over-reversal各有独立拒绝与unknown oracle。
4. BP03R1只发行各自语义决定；BP04按原accepted决定在一次A-path事务创建精确
   Entry/后继、幂等claim与current watermark；同包member08另要求immutable application
   entry及适用source-derived durable intent共同提交，保留整体失败无写入不变量。
   BudgetAuthorization仅允许后续reservation决定，不直接写Entry；按每type正向outcome
   和授权输出解释适用A-path，不能把所有决定硬要求字面allowed。B publication、
   C attempt/receipt/reconciliation不混同语义成功；unknown只收敛
   同一决定，不替换语义、不猜零或重建可用头。外部真实effect不假称同库原子。
5. Budget policy/account、授权、reserve/consume/release决定和Entries、调整、capacity
   与独立operation/Credential授权分别治理。发行字段与现场current/CAS分开，最后
   金额／reservation head竞争至多一胜；release需精确current release决定和规范
   证明／适用对账，dispatch成功不推消费金额，timeout/unknown不返还或double-spend。
6. SettlementScope、closure request/decision、reopen、finalization及no-usage分开。
   每个pending/unknown/possibly-dispatched、缺source、未应用决定、冲突、开放Budget
   reservation或reconciliation gap逐项阻假关闭／假零；等待超时不能抹未知。迟到无
   既有Entry走适用reopen后original，有既有Entry走相应调整；保留旧closure/final fact。
7. BusinessApplication证据Adapter逐引用／cut／lineage等保留，商业裁决不能写回平台
   Entry/watermark；current read/handling与语义发行不同，不选择价格/币种/账单产品。
8. 新增bp03r1两表；更新全2,813 backlog及29面R1独立反查列，保留先前四分区列。
   通用字段只关联B11，BP04应用专条关联B12；actual dispatch/evidence/case按具体
   consumer路由，不默认扇出全部A/B面，不给A01 create追加Budget或OpAuth前置。
   同义才合source；采用关系不整章扇出。case是待执行设计要求，不是fixture通过。

沿用标准CSV、纯文本与已admitted Python结构核验。现有CSV足以逐源／字段／consumer
定位，外部需求管理服务或新增ledger框架不能解决当前权威/原文判断；不引依赖、
不自造ProjectControl Gate/Evidence schema。机器编码与技术选型归后继索引切片。

## Non-goals

不改Blueprint、Contract候选源码／Application／tools／锁／AGENTS或C1三声明，不发行
ContractRevision/Manifest/API，不执行组件Conformance/Gate、真实账本/商业/生产写入，
不选数据库／计费／货币／Provider SDK／遥测后端，不构造历史私有格式兼容分支。
不覆盖R2/R3/BP04/BP05的完整分解，不用字段/Boolean/自seal修补原owner，也不自动
把“可靠应用不能保持原决定则返Blueprint”的条件义务当作已证明所有应用都不可能。

## 所有权与十路径白名单

唯一writer主会话：STATUS.md、plans/README.md、本计划，及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT146_REVIEW.md，
traceability/source_backlog.csv、surface_review.csv、bp03r1_sources.csv、
bp03r1_obligations.csv（四CSV在plans/contract_foundation/下）。其他tracked不写。
C1三声明及BP00/BP01/BP02/BP03基础八表字节保持。STATUS从CT139起历史tail与baseline
逐字保持，所有更新仅当前已定位段落，不全局替换数字／Digest／身份。

source十列、obligation十六列含binding_role；新增bp03r1_obligation_ids及
bp03r1_source_units反查，既有四分区列保持。标准UTF-8/LF、多值`|`，ID仅Repository
定位，不定义平台identity或闭合Schema。临时检查／生成／审查／传输证据只置
plans/contract_foundation/.checks/ct146-20261025/，不清理旧材料。reviewer只读，
不联网／运行组件／递归委派；其原源意见不充当Blueprint授权。

## 验证与接受

主会话亲核原始目标、全部原文与组合、绑定角色／当前边界、consumer和case断言。
核十路径、真实路径/symlink/UTF-8/LF/链接、15成员/60ADR、2,813源span完整无重叠、
181单位逐项处置、source↔row↔29面双向图、973 pending、C1/八表与历史状态保持及
git diff/show --check。结构检查不替代语义；逐章节/三ADR人工复核并独立双审精确
candidate。当前及17文件独立无Git核精确r29接受消费，核admitted工具metadata。
仅文档/CSV变化，不跑约53分钟旧组件套件；case/性能/Conformance/Gate均未执行。
必要finding闭合后状态收口保持受审CSV，再审最终精确提交，授权非强推送本片提交，
核HEAD/tracking/FETCH_HEAD/实际远端及ahead/behind，清点命令、关闭自有SSH。

## 停止条件、Rollback、偏差及剩余风险

baseline/源漂移、越界/共享写入、无源扩义、wrong writer/consumer、不可拆的权威
缺口、未来输出预存、current静态化、unknown当N/A/成功、必要review未闭合时停止
受影响部分。范围/输入/验证实质变化先修计划。Rollback用新显式提交或独立索引
切片，不重写共享历史。上游语义不足保留义务并明确返原Blueprint owner，不用C3
起名、部署拓扑或数据库便利性补权威；仅缺编码／合法source proof先列C3待核。

只读取证确认三项精确producer/source仍需核：BudgetPolicyRevision、BudgetAccountRef、
SettlementScopeRevision。原源明确字段及决定consumer，未逐事实指定发行/current writer；
先交C3证明现有合法来源，需新增归属则返BP03R1，不凭ADR owner/B11标签补writer。
shared identity对request绑定decision identity/outcome的全称与request先提出cut的阶段
存在适用性风险；保留原字段义务及单独C3因果/载体矩阵待核，不要求未来决定预存，
也不自行删required字段。无法据完整原源闭合时返BP03R1。此时尚未证明新架构不可能，
不自动扩大为所有R1操作的Blueprint blocker。偏差目前无；新实质问题及时记录。C2/U2、R2/R3/BP04/BP05、
C3编码/source proof、C4迁移、C5发行、C6完整Conformance、C7合法Gate及Application
均未通过。本片仅接受自身源分解和缺项分派，不提升成熟度，不按行数估功能完成率。

当前草案181源单位（129 mapped／51 metadata／1 context）、579追溯行及28未执行case
要求。主会话十路径/源span/双向图/973 pending、C1八表与STATUS历史tail保持检查均
通过；当前和17文件无Git精确r29消费各退出0，admitted runtime/八包metadata及路径
检查退出0。首轮精确candidate独立双审各0/1/0未接受；集中修正版待复审，case/组件/Conformance/
Gate/性能未执行。

首轮同一P2仅涉及PolicyRevision/AccountRef current watermark：已改为原source在实际
消费时读取的input_guard，旧immutable引用/发行快照不证明当下current。三项来源待核
保持，不合并Policy/Account/ledger head或选新writer；两行修正、三份关联CSV字节保持，
579行/28case/973 pending不变。新增动态current回归，修正版精确独立双审待完成。

第二轮集中修正统一expected-current/全部type重消费Policy的越界与说明字面加号。
两条current规则按每type实际原引用与治理target适用，Policy当前适用性不一律CAS；
合法reservation的Transition不因未要求的新Policy水位比较被拒，required未知仍停。
新增单项正向/负面控制与Markdown标题结构检查；输入、Scope、source/row/case计数
和三关联CSV保持。第二轮修正版独立精确双审待完成，旧未接受结果不记通过。
