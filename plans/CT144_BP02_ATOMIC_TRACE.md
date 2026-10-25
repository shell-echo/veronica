# CT144 BP02 Capability／内容与生命周期原子追溯

## 状态、范围与授权

`accepted / bp02-atomic-baseline`。所有者授权继续有限切片、独立双审、提交并推送。
主会话锁定当前未漂移execution baseline于任务上下文，不写长期Git链。tracked/index
起始干净，旧checks保留。主会话直接负责源核实、边界判断、关键分解、整合及验收；
两名未参与写入reviewer先只读取证，后审精确candidate。角色配置保持agents.enabled=true、
features.multi_agent未显式关闭；实际型号元数据不可见限制沿用已接受的同preset边界。

C2现余1,769源审阅单位，其中BP02/BP03分区1,187。本片选完整BP02的395单位：
member03的117、member09的61、7项BP02 ADR的165、4项BP02R3 ADR的52。BP03含R1/R2/R3
的792及BP04/BP05的582仍pending，共1,374；不以这些单位或表行数计算功能／完成率。
BP00与BP01已接受基线和C1声明保持，不关闭C2／U2，不恢复清理细节模型追加。

## Scope 与适用权威输入

先读根AGENTS、STATUS、plans索引、本计划、C1的CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE以及CONTRACT_CLOSEOUT／ATOMIC_TRACE。
唯一架构输入为完整accepted r29十五规范成员／六十有效ADR；精确Digest及包外信任
见BLUEPRINT_INPUT_SCOPE。实际分解member03、member09与同包11项有效BP02/BP02R3 ADR。
交界仅按当前完整r29的member00/01、02、04–08、10–12核对，不增加旧包／Git依赖；
其原owner的详细分解仍留各自切片。已有BP00/BP01表可关联，不反向定义源意义。

1. 逐字段／独立条件／禁止分解Port/Profile identity、兼容演进、classification非授予、
   scope binding及三checkpoint；Provider定义／外部服务／binding分离。
2. 分解Artifact lineage／promotion／eligibility／delivery边界，Transformation独立
   semantic completion，Skill闭合内容／classification与BP03 safety不同意义。
3. 分解member09共同immutable/CAS/idempotency/intent规则及Module、Provider、Skill
   生命周期；逐Interoperability方向／role/revision、Offering、deterministic selection／
   fallback、Capability Operation语义完成，不能复制Transformation completion writer。
4. 分开restricted test／qualification／formal三个writer与outcome前置，保留完整
   unknown与conclusive negative区别、no bootstrap cycle、清理义务、正式链同admission
   身份；zero public-target只令成员矩阵为空，不豁免Kernel义务或BP05真实Gate前置。
5. 每项精确source／owner／consumer／适用性／缺口／正负unknown故障case意图及C3–C7
   后继；参考实现不是对应r29谓词已实现的证明。原句同义才联合source，禁止整段
   任意扇出；case逐叶或有完整逐成员oracle，不把未来输出或合法absence当预存fact。
6. 更新全部2,813源单位backlog及29声明面的BP02反查列，保留BP00/BP01两组关联。
   完成仅接受本片BP02的分解与缺项分派；BP03／BP04/BP05和C2整体保持开放。

本片沿用标准CSV／纯文本和隔离Python核验。外部需求管理服务或新框架不改善当前
逐源语义判断，无需引入依赖或自定义ProjectControl schema。表ID仅Repository导航。

## Non-goals

不改Blueprint／Contract候选源码／Application／tools／锁／AGENTS／C1三声明，
不补运行功能，不发行ContractRevision／Manifest／稳定API，不执行组件套件、平台
Conformance或Gate／真实测试准入，不选协议／Provider／model／stack，不创建public
Profile或把zero target推成无Kernel可移植性要求。未上线旧私有格式不做运行兼容分支。
不由C2命名补造缺失writer、union或平台事实；Memory六项既有上游阻塞保持。

## 唯一writer与路径白名单

主会话唯一writer：STATUS.md、plans/README.md、本计划，及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT144_REVIEW.md和
traceability/source_backlog.csv、surface_review.csv、bp02_sources.csv、bp02_obligations.csv
（后四项均在plans/contract_foundation/下）。共十路径，其余tracked不写。C1三声明与
BP00/BP01四表字节保持。source表沿用十列，obligation表沿用十六列含binding_role；
surface_review增加bp02_obligation_ids／bp02_source_units，原两组列保持。
CSV UTF-8/LF、多值`|`分隔。临时声明式生成／验证／传输日志仅置
plans/contract_foundation/.checks/ct144-20261025/，旧checks不清理。reviewer只读，无
网络／组件／子委派；不占用共享writer资源。

## 验证与接受

主会话亲自核对原源、全部diff、关键调用／消费边界与case断言。十路径真实路径／
symlink／UTF-8/LF／链接、源span完整无重叠、395单位各自具体处置、双向图、29面
反查、其余pending及C1／前两域表字节保持、git diff/show --check。结构计数不证明
语义，逐章节／ADR人工检查与两名独立精确candidate审查共同验收。校验当前r29及
独立17文件无Git导出按锁定包外信任消费，核admitted runtime/tools metadata。
仅文档／表，无组件行为变化，不重跑约53分钟组件套件；用例均未执行的设计要求。
必要finding闭合后只更新状态并保持已审CSV字节，再审最终精确提交。按授权非强
推送全部本片提交，核HEAD／tracking／FETCH_HEAD／真实远端与ahead/behind，清点
自有命令并关闭自有SSH传输，保留用户现场。

## 停止、Rollback、偏差与剩余风险

baseline／输入漂移、共享写入或越界、无源扩义、wrong writer／错误生命周期方向、
漏规范／原子case、source扇出无据、unknown当N/A或no-match、必要finding未关时停
受影响部分；范围／输入／验证变化先修计划。精确权威不足返原Blueprint owner，不
以boolean/fixture补。Rollback用新显式提交／索引切片，不重写共享历史。只读取证确认ProviderDefinitionRef／ExternalProviderServiceRef／初始ProviderBindingRef的具体
原事实发行writer未被现行源唯一选定。先停止这三项producer映射的正向写入／发行，
分别标blueprint_blocked返回BP02（外部服务投影含Lineage seam）；消费结构规则继续
分解，不推定member09 Provider Lifecycle Authority为这三事实issuer。范围／输入不变，
这是明确的权威缺口分派，不由C3起名补齐。395单位是本片完整BP02范围，原C2全域退出条件保持。
C2／U2、BP03和BP04/BP05、C3机器编码／C4迁移／C5闭包／C6完整Conformance／C7合法
实际Gate及Application仍开放；本片不能作为Contract发行或平台成熟度结论。

主会话十路径／CSV来源图、当前及17文件独立无Git精确r29、admitted tools metadata
检查均通过；无case/组件执行。修正后的精确candidate独立双审均接受，各P1/P2/P3=0/0/0；必要finding剩余0。

首轮独立双审发现原owner／consumer、动态current、适用性和复合case的偏差；已先核
原源、集中修正后再送精确复审，范围／上游输入不变。Artifact请求只在未知producer
欲声明权威原fact时阻该分支，不把普通envelope也要求为预存权威fact；不无条件新增
第四Blueprint阻塞。详细反证与处置见CT144_REVIEW，原C2退出条件保持。

复审发现upgrade切换约束仍需动态无双writer核验，已补独立动作guard；记录绑定不
替代实际proof。另主会话计数替换误及STATUS旧历史摘要，已逐字恢复原历史tail并
加入baseline字节保持验证；计数限定当前区段/token。此为必要纠错，未改变源输入、
白名单或本片范围，原未通过候选不作为通过证据。详见CT144_REVIEW。

主会话亲自核对原始目标、原文／owner／carrier／consumer／case断言、全部组合及原始
证据，只接受本片BP02分解。最终状态收口保持四CSV与既有C1/BP00/BP01字节，仅改
六份说明文档；再审最终精确提交后按授权非强推送全部本片提交并实核远端与0/0，
关闭自有传输、清点命令，保留旧checks。C2／U2与三producer上游阻塞继续开放。
