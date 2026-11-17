# CT316 r36 Scenario 精确来源与消费处置

## 状态、Scope与权威输入

`accepted / r36-scenario-disposition`，只交付有限C2。主会话唯一writer，
从已合并main独立建立分支；execution baseline临时锁于任务上下文。
不依赖未合并Provider/OAD切片；完整C2/C3目标保持。

依据[完整accepted r36 C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)、
[增量E28–E36](contract_foundation/R36_INPUT_DELTA.md)、同包member01/10及
有效BP05-001-R2，按实际引用保留member04/06/11/12及其它原owner规则。

精确范围：[CT284](CT284_WITNESS_DESIGN_DISPOSITION.md)全部53原父，
加[CT285](CT285_WITNESS_COVERAGE_DISPOSITION.md)中引用WD-G28的全部父：
direct O-05-0847、context O-05-0249，共55父。保bp05原16列逐值、原处置和
五类预期；迁39个WD工作及这两个父直接引用的WC-G20/26/41/42/43的实际
子scope。保CT285完整74工作清单及其余270父的未迁/传递责任，不称325父
或全部860/完整Witness闭包已迁完。

新增工作覆盖唯一issuer、exact selection、logical Scenario key、永久claim、
完整注册事务/幂等/recovery、条件window/time、新use与历史读、独立信任、
ordinary bytes/refs/metadata读取、A/B非豁免、原current/在途/phase及S1–S20。
两个规范出现为同20要求，均未执行。原WD-G28架构待答已由r36解决，具体
验证关系仍须C3；Memory/Provider/approval-use只按本片所选条件子scope迁，
不借owner已明关闭真实source/current/事务与整个相关域。

## 方案、Non-goals与所有权

比较直接复用CT46 head/revoke、只改WD-G28状态、独立当前处置。前两路
分别违背exact不可变含义或漏掉实际父/读权/phase/完整事务；选独立处置，
复用CT281/282真实内容子覆盖及原表预期。标准CSV/文本工具足够，不新增
框架、依赖、密码协议或服务，不让Repository决定领域事实。

不改Blueprint/接受记录/C1实质、原32CSV、CT284/285旧处置、机器/Schema/
Fixture/锁/AGENTS；不实现protected services、真实持久事务或运行SDK/VM。
全部C3 open、原case及S1–S20 not_executed；真实来源/current/合法读、独立
信任、OS/kernel/资源及运行/Gate前置未闭时，安装执行关闭。

主会话仅写13 tracked路径：STATUS.md、plans/README.md、本计划；
contract_foundation下R36_SCENARIO_DISPOSITION.md、CT316_REVIEW.md、
ATOMIC_TRACE.md、SOURCE_INPUTS.md、C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；
traceability下r36_scenario_disposition.csv、r36_scenario_work.csv、
r36_scenario_sources.csv、r36_scenario_coverage_inventory.csv。
私有证据在.checks/ct316-20261117/，不写其它共享资产。

## 验证、双审与停止条件

从原文推正常/边界/拒绝/unknown/replay/phase，再核55父原值及精确选择集、
39WD/5WC原工作与五预期、74清单及270父保留，所有direct/context父/工作/
精确引文反边；全部新增规范行、两处同一S1–S20、完整事务及其与Audit原owner
边界、条件window和ordinary读取、原type current与非循环阶段。核CSV往返/
唯一/UTF8LF/regular、白名单/实际路径/新增本地链接、git diff --check。
少量文档损坏拒绝只证明文档检查，不冒领域行为测试。未变旧suite不重跑。

两位未参与设计实现者对精确candidate独立语义/边界双审，先由原文推出
场景再审实现；显式default/gpt-6-astra/high/fork_turns=none，只读、不写/
联网/改refs/执行作者代码/测试/再委派。请求型号不证明独立后端元数据。
范围/输入实变先更新计划；漏父/源/规范、无据writer或phase、旧unknown冒
成功、finding未闭/并发writer即停受影响写入，保可审diff。

## 发布、Rollback与剩余

验证和必要审查闭合后提交、推送、创建PR，核本地/实际远端一致；按最新
工作约定由人工亲自最终合并，不启用自动合并。Rollback用新显式提交，
不改共享历史。只清归属明确、无近期用途的可再生临时产物，保必要证据。
当前无偏差。强制C3须实际编码验证关系，不能持续仅分派工作；CT285其余
270父传递重核、其它迁移、CT309更新输入/297父及全域退出仍待。

## 定向验证结果

55父原16列/原处置、44原工作/五预期、77工作/104逐字来源、74清单/22所选
子scope及其余270父、双向关系、两处同一S1–S20、全部新增规范行、key/幂等/
完整注册成员通过。6项文档损坏均拒绝，13路径/14本地链接目标、CSV往返/
UTF8LF/regular/Git检查通过；只文档检查，未执行领域case或旧suite。精确修正candidate独立双审各0/0/0，原P2已闭。

首审发现20项S工作声明807条context父边，但父表缺对应S反向引用；原检查器
对此类work跳过统一反查，先前“全部正反通过”的结论范围不足。现父表补齐
全部807条显式case反边，检查器统一严格核对并新增单条S06反边缺失拒绝。
修正后受影响的双向/case组合与完整定向文档检查通过，精确修正candidate两路复核均P1/P2/P3及blocker/major/minor=0/0/0，原P2已闭，无新增finding。

最终登记只同步已完成定向验证/独立双审及accepted有限C2；四张实质表保持。
C3全open、case未执行、270父及全部真实前置和人工合并边界保持。
