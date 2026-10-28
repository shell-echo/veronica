# CT178 最终 read OAD 来源权威缺口与恢复条件

## 状态与有限交付

`accepted / oad-source-authority-gap-assessment-baseline`。本片交付 Repository 权威缺口审计、
真实可达范围和可交给上游的恢复要求；**真实认证/合法当前读取实现 blocked**。
主会话核实后选定本有限范围，不把缺失架构含义补进 Contract，也不继续增加 reported
包装层。审计 accepted 只表示审计交付已提交并通过必要验证/双审，不表示阻塞已解除。

所有者授权计划、实现、验证、独立双审、提交推送与实际远端核验；其中实际实现
只在已有权威内推进。已核 restored branch/HEAD、三棵树、STATUS/索引，execution
baseline 临时锁于任务上下文。原 checks 保留。主会话唯一 writer，独立取证及两名
未参与修改者只读、不再委派。agents=true，未见显式 multi_agent 关闭；沿用
implementation_agent gpt-6-sol/xhigh preset 及已确认真实型号 metadata 不可见限制，
未见配置不符，不改模型/权限/AGENTS，不涉及 PR 或合并。

## 权威输入与核对依据

唯一架构输入是 [C1 完整 accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员、六十有效 ADR 与包外独立接受五元组。直接核完整 member04，member00
身份/actor、member01 authority matrix、member06 Handling，以及完整 ADR-BP03-001-R2
和 ADR-BP03R2-001-R1。[CT177](CT177_PROJECTION_AUTHORIZATION_READ.md)与当前代码只提供
实现/证据入口，不形成新增领域权威。Blueprint 的包接受信任不能充作 BP03 来源认证。
旧 Env/r29、外部项目或新服务产品不作补充架构来源。

## 缺口、Scope 与所有权

审计结果及完整恢复要求见[当前缺口说明](contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md)。
本片只写七份 ProjectControl Markdown，落实以下内容：

1. 分开既定 BP03 OAD owner/current-input 重验义务、待决读者准入/信任起点/自身当前
   适用性/ordering，以及后继 Contract/Application 可以选择的 codec/密码库/传输细节。
2. 明确投影 Handling 不自动授权读取 OAD，自身 OAD/未来 child Grant/服务角色/Digest/
   issuer 字符串及 Blueprint AcceptanceRecord 均不能补读权限或真实来源认证。
3. 记录直接可达的双 role 离线链、相关 parent-spawn/实际操作消费者，以及初始
   WorkOrder/root 不需要第二 OAD 的排除边界；其它原有资格仍未证明。
4. 向 BP03 架构责任路由具体决策要求，BP03R2 负责 Handling 适用性，Lineage 原
   authority 保身份，BP01/BP02/BP04 保原消费/执行责任；不新建事实 owner 或 Kernel 类型。
5. 给下一独立 Blueprint 候选切片的输入、必须解决的问题与验收反例要求；候选、
   正式接受、C1 重选/差异分解、Contract 编码和真实实现分阶段，均不得从本审计推定。

白名单：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/{CT178_REVIEW,OAD_SOURCE_AUTHORITY_GAPS,SOURCE_INPUTS,CONTRACT_CLOSEOUT}.md。
缺口说明一份实质文档，六份状态/计划页；主会话唯一 writer。所有 Blueprint 包、C1
信任输入、Contract 源码/schema/fixture/tests、锁和工具保持。既有107保护输入及56
受测文件逐字节保持；不新选 Blueprint、不制作接受记录、不发行实际服务或权限。

## Non-goals 与方案比较

不在本片决定新身份空间、OAD key/head/slot、bootstrap 例外、准入结果类型、密码
算法或 IAM/网络/存储服务。r30 没有专用 head 不等于必须新增 head；是否需要独立
处置/如何表示由上游明确，不能机械复制 Grant 模型。具体 codec/密码库/传输属于
适用语义确定后的 Contract/Application 选型，不把这些技术细节本身误判为需新架构。

现有 reported 模型足以揭示离线一致性边界；新增 carrier/自报 trusted flag 不提供
缺失原 authority。成熟 IAM、签名库或数据库可实现已决定的机制，不能决定合法
读者/谁可设置信任根/何时当前或终止递归。自建认证实现同样没有该授权依据。因此
选缺口审计与上游交接，不引入依赖、服务、兼容别名或冗余实现。未上线的编码后继
可在独立授权范围内直接调整，不要求维护未发行候选的历史兼容。

## 验证与验收

主会话亲核原文、全部七路径、真实调用链及已有断言，独立取证不替代主会话判断。
验证路径白名单、Markdown 链接、UTF8/LF/无 symlink、git diff/show --check，保护
107输入/56受测文件、完整 r30/独立信任元组/admitted 工具前后不变。当前与新无Git
导出各做五个最小可达性 probe：完整正面报告、自洽本地重制 OAD、拒绝、noncurrent、
unknown；核输出始终 unverified、七 proof 未消失且负面/未知守本地解析边界。
这些 probe 不是认证、真实服务或动作端到端。无Git副本含当前文档及其本地引用，
不以 Git history 提供唯一含义；架构消费仍显式锁完整 r30，不借历史包作输入。

所有机器/fixture/schema/工具均未改，复用 CT177 当前/无Git各377定向通过及246未变
方法既有证据，不把本片五 probe 说成377或623全量新跑；原31接受反例也只复用未变
包，旧178及CT161的320要求未新跑。本说明列出的未来验收反例均为待执行要求。

精确审计候选由未参与修改的权威/架构及语义/影响审查者独立双审；必要 finding
清后冻结缺口说明，只六状态收口提交并精确复核。授权非force推当前origin分支，
四ref实等/ahead-behind 0/0、tracked/index净，原checks保留，自有命令/SSH结束。

## 停止、Rollback、偏差和剩余风险

当前上游权威缺口已经触发受影响正面实现的停止条件；不是等待超时或实现难度。
若要写 Blueprint/Contract 或改变上述Scope，先另建/更新独立计划，不用本说明
补权威。必要review未闭、源/工具漂移、把review/发布/本地签名/reported cut当合法
read或当前性、要求自授权/未来child输入时停止受影响写入。首交审后最多两轮集中
返修，不换线程/owner清零。Rollback用新显式提交或独立切片，不改共享历史。

本片范围调整已在实现前明确为审计/恢复要求；真实读服务实现未完成，不能把审计
完成当作原功能完成。C2/U2/C3、父资格/spawn及Application准入继续开放。后继首先
是独立 Blueprint 候选决策工作，不是另一层报告或直接选服务。当前含义/输入/状态/
风险/后继自包含，Git 和临时 checks 只供执行中 provenance/验证。

## 已执行验证与审查范围

主会话亲核七路径、完整适用原文、真实调用链/断言和四项恢复要求。当前与新无Git
导出各5个离线可达probe通过：全reported正面和本地自洽重制均仍unverified/unresolved，
拒绝/noncurrent只阻本地候选，unknown保持未决，均保七proof；不是真实服务/认证。
56受测文件及107保护输入与此前状态一致，完整r30/admitted工具前后验证；本次复用
CT177 current/noGit各377定向通过及246未变方法证据，未新跑377/623全量。原31接受
反例仅复用未改包，旧178/CT161的320要求未新跑。未来8项真实认证/服务验收要求
未执行，不能把它们与本次probe相加。七路径/链接含锚点/UTF8/LF/无symlink/diff
检查通过；新无Git导出包含当前文档及本地引用，当前含义不依赖history。只冻结
缺口说明一份实质文档；未参与修改的权威/架构和语义/影响两名审查者对精确审计
候选独立接受，P1/P2/P3各0/0/0，无必要finding，无集中返修。一实质冻结，只六
状态收口；最终状态精确复核和授权Git交付分别核对。审计交付accepted不等于真实
认证/合法当前读取实现完成：该实现仍blocked，下一项先独立Blueprint候选。
