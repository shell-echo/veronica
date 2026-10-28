# CT180 OAD 来源读取 Blueprint 候选

## 状态、发行与范围

`accepted / oad-source-blueprint-candidate-baseline`。所有者已在精确提案零问题双审后，
另行确认发行 `veronica-blueprint-kernel-v1-revision-0031`、`ADR-BP03-001-R3`、
`ADR-BP03R2-001-R2`，并激活[已审提案](contract_foundation/OAD_SOURCE_BLUEPRINT_PROPOSAL.md)
列明的完整24条候选writer路径。此前提案保持发行前原字节；本计划记录当前发行
与候选状态，不把发行解释为正式接受、实际信任根或读权限。

写入前已核当前main、HEAD、三棵树及现存状态/计划，execution baseline临时锁在
任务上下文；独立工作分支从该未漂移基线建立。唯一规范writer是主会话，负责设计、
规范/ADR、摘要和整合。implementation_agent只负责唯一nonmember helper及其自有
scratch；不写规范、状态或他人文件，不再委派。两个未参与设计/修改的独立审查者
最后审精确candidate，不以角色名代替实际调用。agents已启用，无显式multi_agent
关闭；沿用已确认的gpt-6-sol/xhigh角色配置及运行型号metadata不可见限制，不改配置。

## 适用输入与所有权

唯一已接受架构输入是[C1完整r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)的十五
成员/六十有效ADR及独立接受五元组；完整核member00/01/04/06/11、BP00-008-R4、
BP03-001-R2与BP03R2-001-R1。CT179提案限定本片身份/路径及有限语义，
[缺口审计](contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md)只定位问题，不补架构权威。

精确writer集合是提案的十五有序canonical members及唯一helper，全部位于
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/`；另八路径仅为
STATUS.md、plans/README.md、本计划、plans/contract_foundation/CT180_REVIEW.md、
plans/contract_foundation/SOURCE_INPUTS.md、plans/contract_foundation/CONTRACT_CLOSEOUT.md、
plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md、docs/README.md。恰好24路径，
不增减/改绑身份、协议、成员、顺序或路径。临时证据仅在被忽略的
`plans/contract_foundation/.checks/ct180-20261028/`；规范/状态/工具各唯一writer。

## 有限实现与方案比较

准备一个完整standalone候选：inherited采用r30当前有效60项，两次显式原位替换，
effective仍60项，其余58项身份/Digest/payload/相对顺序保持。member01明确原owner
与BP03 source-trust/read-policy责任；member04/member06及两个ADR明定独立治理
信任起点、已认证reader、封闭控制来源profile A、OAD自身完整Handling及原谓词
闭包的受控profile B，分别显式终止Handling/OAD递归。自身来源cut/本地限制当前性
与外部输入、真实动作边界重验分开；初始WO/root不增加第二OAD。member11列具名
正负架构要求，不把文字矩阵称作已执行服务测试。

沿用已接受standalone/c14n-v2、sha-256与标准库校验机制；相比新框架或自定义wire，
现有机制足以表达完整成员、ADR与显式替换，无新依赖/协议或兼容别名。递归另一
OAD、普遍内部读取豁免、静态签字节或复制Grant head/key均不能满足已审权限/当前性
边界，因此采用提案的原owner独立治理窄路径。实际密码/传输/存储选型留后继层。

Non-goals：不创建ACCEPTANCE_RECORD、外部trusted tuple、实际密钥/服务、Contract
编码或运行时，不修改旧包、C1/CSV、Environment机器模型、工具/锁或AGENTS；不关闭
C2/U2/C3、其它原source/父资格/spawn、审批use/物理fence、Application或更高成熟度。

## 验证和审查

至少核24路径、链接/锚点、UTF8/LF、diff/show --check；重算两个新ADR与整个包Digest，
验证15成员/60有效/两replacement/58未变及旧r30/107保护输入不变。当前和仅含新包
的无Git导出均验证CandidateIntegrity/self-test；缺接受记录的require-accepted必须
失败，helper改变不得改变规范Digest。wrong identity/protocol/path/order、缺/重复/
冲突/循环replacement、旧新混合、symlink/非regular/越界、坏Digest、自述lifecycle
和身份替换等反例按适用grammar拒绝。文件系统/包检查不是来源认证或领域conformance。

主会话亲核原始目标、全部规范/ADR及断言和实际结果。原56机器文件和377+377/246
证据按未变范围复用，不重跑623业务全量；独立验证新包与旧r30接受输入、工具状态。
两个未参与修改者审精确candidate的权威/协议与语义/安全，均要求P1/P2/P3和
blocker/major/minor为0/0/0。通过后冻结十六包文件及文档索引，只七状态页收口并
精确复核；提交推送后核本地与实际远端一致和干净状态，不强推或自动提升阶段。
按所有者当前直接处理必要合并的授权，审查通过后可由PR保留历史集成main；须绑定
精确head、核适用检查及merge树不变，再同步main并清理已合并分支。Git集成不作
Blueprint正式接受，不绕过保护/审查或自动审批，不改变上述24路径和冻结内容。

## 停止、Rollback、偏差和剩余风险

身份/协议/member/path不符、输入或Scope实变先停，不自补已发行选择。已发行候选
若被必要审查拒绝，原候选保持不可变，另提独立proposal/review/owner发行，不能用
一般集中返修额度修补同一issued identity。先完成主会话实现/验证/自检再冻结送审；
普通调试不隐藏失败。bootstrap间接自引用、扩权、owner替代、Handling闭包缺项、
cut冒充effect/一次性/物理fence，或必要审查/验证未闭都停止受影响交付。

Rollback使用新显式提交或重新选择另一合法不可变包，不重写共享历史。候选包未被
独立正式接受前，C1仍完整accepted r30、真实OAD来源读取仍blocked；后继先完成
正式接受和独立输入选择，再界定Contract/真实服务实现，不以候选检查替上层证明。

## 本次验证与自检结果

当前与仅含新包16文件的无Git导出各CandidateIntegrity/self-test通过，各89个
负例断言（41个不同描述，重复描述覆盖多个变体）；两条replacement各自缺失/
重复/错目标/错摘要/旧新混合与成对顺序/冲突/循环均被拒绝。给完整临时外部元组
而缺实际接受记录时两处均拒绝；synthetic接受roundtrip只发生在transient自检目录。
当前及独立r30导出的实际接受前后、admitted工具前后均通过，60/60/2与其余58
身份/Digest/payload/顺序保持。107保护输入、56机器文件和已审提案不变；原377+377/
246复用，未跑623全量或真实服务。包外记录脚本修正重复描述标签/跨module对象
比较假设，未改helper或削弱负例；相关失败日志保留。主会话已亲核全部实质变更，
十七实质已冻结并完成独立双审；必要finding按issued Candidate拒绝规则处理。

## 交付结论与后继

两名未参与设计/写入的独立reviewer审精确candidate，权威/包装和语义/安全均
P1/P2/P3=0/0/0、blocker/major/minor=0/0/0，无必要finding，未触发同身份返修。
主会话复核十七实质保持原字节，仅七状态页记录最终结论；最终状态精确复核和
Git交付分别执行。当前accepted是Repository候选交付，不是Blueprint接受记录或
真实服务证明。后继先核r31正式接受条件并建独立有限计划，再处理独立C1选择/
Contract编码和来源服务；当前C1仍完整accepted r30，C2/U2/C3及Application开放。
