# CT206 原供给 producer 与首次信任路径 Blueprint 提案

## 状态、缺口与范围

`blocked / strict-issuance-conformity`。完整accepted r31已要求
原authority/既有独立认证OperationActorRef和独立current治理供给，但未展开
producer职责、首个OAD来源trust供给先于普通来源读取的认证/授权顺序。本片
先将这些架构边界写成精确非权威提案和自包含包预览。同包ADR-BP00-008-R4
§8要求零问题独立审查后owner另行发行；本片按下述知情委托记录一次程序偏差，
仅交付未接受候选，不宣称无例外满足该条款。有限Repository交付无新增必要
阻塞，切片状态保留blocked以显式表示严格发行/后继消费尚未关闭。

选定的是bounded OAD source provisioning，不解决从零创建Veronica全部身份/
信任的universal genesis。要求既有独立Lineage身份/认证根与原治理授权路径；
当其不存在仍未决。明确原producer分别供给自身事实、治理consumer只写自己
trust/read-policy；提交前重验、CAS/幂等/publication/audit及失败保持原owner。
不发明installer/repository actor分支、不从目标来源或其首次trust反向授权。

## 权威输入与方案比较

唯一已接受输入仍是[完整r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)
和独立[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，包括member00/01/04/11、
ADR-BP00-008-R4和完整60有效ADR。root及spec/blueprint/AGENTS适用；
[CT205前置](contract_foundation/ROOT_SOURCE_PREREQUISITES.md)定位实现缺口而不补架构。
规范/ADR候选文字用English，项目控制说明中文。

沿用既有standalone successor/c14n-v2/SHA-256、独立ADR replacement和标准库
verifier；没有新身份编码/协议。TLS/现成IdP只是后继实现机制，不能确定原owner
或授予首次trust写权限；自签根/ProjectControl operator/隐式admin通道同样不能。
选择独立原输入、原authority本地治理消费与提交前验证的有限路径，保留全部
适用授权/原披露/Handling/审计义务，不引入新框架/依赖/服务。

## 提案与条件发行

提案详列一个proposed r32身份、一个proposed ADR-BP03-001-R4及全部既有协议、
15有序canonical路径、helper与23条完整writer路径。先冻结精确提案供两路独立
只读审查；两路均0/0/0后请求owner另行发行精确清单。最初仅写下列
6条Repository路径及ignored preview。当前owner在获知§8与委托差别后仍明确
委托主会话自行决定；主会话据此选择发行精确已审清单，启用原23路径，记录为
仅限本片的知情授权程序例外。该委托不是owner本人按§8作发行决定的事实。
一般推进/PR合并不产生
Blueprint正式接受；候选发行与后继接受/Contract选入也分开。

初始6路径：本计划、STATUS.md、plans/README.md、plans/contract_foundation/
ORIGINAL_PROVISIONING_BLUEPRINT_PROPOSAL.md、CT206_REVIEW.md、ROOT_SOURCE_PREREQUISITES.md。
本次有界授权后的完整writer集合为这6条、docs/README.md和提案列出的r32十五成员+
唯一nonmember helper，合计23路径，禁止增减/换绑。主会话唯一writer，负责
架构、正文/ADR、生成、校验整合。只读取证者不参与最后双审；reviewer不写入/
递归。临时execution baseline只在任务上下文；scratch仅
plans/contract_foundation/.checks/ct206-20261030/，含未发行预览/无Git导出/tmp。

## Scope 与 Non-goals

- 完整r32 standalone预览/条件候选；inherited为r31有效60，原位替换唯一BP03
  R3→R4，effective仍60、其余59身份/Digest/payload/相对次序不变。
- member01只澄清职责指向，member04原供给角色/前置与非循环次序、member11
  具名正负架构验收案例；BP03 ADR对应新义务，README提供完整入口/包元数据。
- 未改语义的10规范成员仅更新本包revision引用；保留全部既有BP01/02/03R1/
  03R2/03R3/04/05语义与actor三分支，不增加Kernel type/Port、通用bootstrap
  权限、物理库/crypto选择、runtime、Contract schema或部署拓扑。
- 不写ACCEPTANCE_RECORD/trusted tuple、不修改accepted r31、C1/旧锁/机器模型/
  工具/AGENTS，不伪造原主体/授权/密钥，不关闭CT205真实接入或C3，不运行服务。

## 验证与双审

核当前6/条件23路径、编码/本地链接、git diff/show --check；标准库重算一个
新ADR及完整包Digest，核15成员/60有效/1替换/59保留。当前预览及仅含16包文件
的无Git导出做显式选择的完整性/self-test、缺真实接受记录require-accepted拒绝；
self-test使用自有scratch/tmp，不用Git/旧包/网络。identity/path/顺序、混合ADR、
replacement缺/重/错/循环、symlink、摘要、生命周期等反例必须有效。通用helper
只验证包结构/内容一致性，架构正负fixture由独立原目标/正文/ADR人工对照审查，
不称已执行原业务/服务或Contract conformance。

原r31完整接受/原工具只读核验，39保护输入与12受测字节保持；CT204的52+52
只按未变代码复用，不重跑无关suite/native。未发行preview不是Blueprint接受或
正式候选发行。两路独立review先列identity/authority/eligibility/applicability/
Kernel/maturity正负预期再审精确提案/preview；发行后再审精确候选与复制一致性。
按授权提交推送/建PR，核本地topic与远端同名分支一致；按最新协作规则，PR须
由人工亲自合并，Agent不触发合并。Git不授发行/接受authority。本次例外只允许
已审候选的Repository交付，不允许正式接受、C1改选或Contract消费。

## 停止、Rollback、偏差与剩余风险

提案身份/协议/member/path或适用输入实变即停并重审；超出本次精确23路径或
扩张例外范围即停。已发行候选若被必要finding拒绝须保留不可变并另立新提案/身份，
不用集中返修额度改同一issued identity。初次提案交付后最多两轮集中返修。
回滚用新显式提交/合法另选不可变包，不重写共享历史。候选未独立正式接受前
C1仍accepted r31；从零身份/信任根创建、真实原供给、来源认证/current/治理、
Contract编码/消费者和C3整体开放。本片不将外部未定原输入变成已存在事实。

## 提案验证与独立审查结果

精确非权威提案与未发行preview已完成两路独立只读审查，各P1/P2/P3及
blocker/major/minor均0/0/0，无必要finding，集中返修0轮。6路径/编码/本地链接/
diff-check通过；16文件preview和无Git导出各76结构负例通过，15成员/60有效/
1原位替换/59保留及10其它成员正文保持已核，缺接受记录的accepted消费拒绝，
helper-only变动不改规范Digest。18项正负架构场景由正文/ADR与原职责对照审查，
不是已执行来源业务/Contract conformance。原工具/accepted r31只读核验和
39保护/12受测字节保持；原52+52复用，未重跑业务suite/native/服务。

## 当前候选与程序偏差

实际16文件包逐字等同已审preview，当前/仅16文件无Git导出各76结构负例及
CandidateIntegrity通过，缺接受记录的accepted消费拒绝。不创建AcceptanceRecord
或外部trusted tuple，不改包身份/协议/member/path。非规范索引r31当前性P2已由
两路复核关闭。第一轮集中返修限非规范记录和授权证据，16包文件保持。

原P1指出writer不能将owner“自行决定”的委托说成§8要求的owner本人发行；
这一协议差异仍成立。owner在被明确告知该差别、精确身份/协议/23路径和无
AcceptanceRecord后再次答复“你自己决定吧”。主会话据此决定交付同一候选，
将P1作为本片知情授权的程序偏差保留，不能抹为严格§8符合或作为通用先例。
最新指令只处置Repository候选交付的阻塞，不创设Veronica领域授权/信任根，
也不改变r31/r32通用协议。两路精确候选独立复核均确认该记录准确，有界
Repository交付无新增必要finding（新增P1/P2/P3及blocker/major/minor各0/0/0）；
严格§8的原P1/blocker仍为1/0/0，不关闭、不称双审总0。

后继正式接受或Contract选入前，仍须独立解决发行程序符合性并满足全部原
接受前置；本片不授权其越过该缺口，不能靠事后简单追认补成先发行后写入。
必要时须新提案/新身份，保持当前16文件不可变。accepted r31/C1不变，真实原供给、通用
genesis、CT205与C3保持开放。候选交付、人工PR合并与正式接受各自独立。
