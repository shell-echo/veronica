# CT179 OAD 来源读取 Blueprint 发行前提案

## 状态与授权边界

`accepted / oad-source-preissuance-proposal-reviewed`。所有者同意继续 CT178 的独立 Blueprint
候选后继，并沿用验证、独立双审、提交推送及实际远端核验授权。现完整 accepted
r30 的 [ADR-BP00-008-R4 第8条](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/DECISIONS.md#adr-bp00-008-generic-standalone-successor-snapshot-protocol)
要求先冻结精确身份/协议/成员/写入路径的非权威提案，零 blocker/major/minor 审查
后由 repository owner **另行发行**，再激活已审路径。本片只完成这一发行前提案；
不代替所有者发行身份或提前写入新包。提案审查 accepted 不等于身份已发行，仍待
所有者对已审具体结果发行；正式 Blueprint 接受和 C1 重选也另属后继步骤。

已核 restored branch/HEAD、三棵树、STATUS/索引及 CT178，execution baseline 临时
锁于任务上下文；原 checks 保留。主会话唯一 writer，设计挑战代理只读，两个未
参与设计/修改的 reviewer 独立只读审查、不再委派。agents=true，无显式 multi_agent
关闭，implementation_agent gpt-6-sol/xhigh preset 与已确认真实型号 metadata 不可见
限制沿用，未见不符，不修改模型/权限/AGENTS，不涉及 PR/合并。

## 输入、范围与所有权

唯一架构输入是 [C1 完整 accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员/六十有效 ADR/独立接受五元组，直接核 member00 身份、member01 owner、
member04/06、member11验收、完整 BP00-008-R4、BP03-001-R2 与 BP03R2-001-R1。
[CT178 缺口说明](contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md)只定位恢复问题；旧代码/
包示例不成为新权威。所有现有包、Contract、C1/CSV、工具与锁保持不变。

交付[精确发行提案](contract_foundation/OAD_SOURCE_BLUEPRINT_PROPOSAL.md)：一个拟议
successor 身份、两个拟议替换 ADR 身份、全部既有协议选择、十五有序成员、一个
nonmember helper、完整后继24路径；并给能实际写成候选的有限语义、反例和不变量。
提案中的标识全部是 proposed，不是 issued。当前八路径均为 ProjectControl Markdown：
STATUS.md、plans/README.md、本计划；plans/contract_foundation/ 下 CT179_REVIEW.md、
OAD_SOURCE_BLUEPRINT_PROPOSAL.md、OAD_SOURCE_AUTHORITY_GAPS.md、SOURCE_INPUTS.md、
CONTRACT_CLOSEOUT.md。一份实质提案、七份状态/计划页，主会话唯一 writer。

## 有限设计与方案比较

拟由既有 BP03 责任治理独立版本化来源信任绑定和受限 source-read policy，身份
仍由原 Lineage authority 认证，其他 source 仍各归原 owner。两层路径显式处理：
原 owner 的独立治理输入 → 受限控制事实验证 → OAD 自己的 Handling 及完整原来源
闭包 → 受控 OAD bytes → 普通操作的 Handling/最终 OAD/执行。不得通过改名称把
bootstrap 的环移到读取 policy、root、身份或 Handling 上。具体允许/拒绝、隐私/
披露约束、版本/撤销/重放/当前性/ordering 和闭合失败边界均在提案中明确。

比较递归要求另一 OAD、普通读取无限豁免、只签静态字节、复制 Grant head/key、
以及原 owner 独立治理的两层窄路径，选择后者作为待审方案。其余各有依赖循环、
扩权、真实性/当前性混淆或越界问题。IAM、签名库、数据库可实施已定机制，不能
选择这些业务/authority 边界；既有 standalone/c14n-v2/标准库 verifier 可复用，无需
新框架、服务、runtime dependency、协议 grammar 或公共兼容层。密码/传输/存储
具体选型和供应链准入留后继 Contract/Application；没有为未发行候选造兼容别名。

Non-goals：不制作 r31 包、ACCEPTANCE_RECORD、trusted tuple、实际根密钥、源码/
服务、Contract 编码、GateResult、新 Kernel 类型或公共 surface；不迁移 C1/旧机器
输入，不关闭 C2/U2/C3、原商业/Grant/父资格/spawn、审批 use/物理 fence 或真实服务。

## 验证与交付

主会话亲核八路径、原始规范、提案与依赖图，按协议逐项核 exact identity/protocol/
ordered member/完整24 writer路径，规范待修改范围与两个 replacement 对齐；不把
自然语言场景矩阵当已执行服务。路径/链接含锚点/UTF8/LF/无symlink、diff/show --check；
完整 accepted r30 及 admitted工具前后、56既有受测文件/107保护输入不变。当前/新
无Git导出都可读取相同提案并验证既有 r30；确认拟议目录/规范路径未被激活、不
存在新接受记录/信任绑定，不从 Git 提供当前唯一含义。重算现有包验证其未变；
尚无 successor 包可重算或运行 candidate integrity，明确记录未执行。

先前377+377/246组件证据按未改机器字节/环境复用，不重跑623；CT178五probe及原
31接受反例也只复用未变输入，不宣称本片新跑服务/领域 conformance。两名独立
审查者审精确提案 candidate，要求 blocker/major/minor 与 P1/P2/P3 均零。通过后
冻结实质提案，只七状态收口提交并精确复核；非force推当前origin分支并核四ref
实等、ahead/behind 0/0、tracked/index净，原checks保留，自有命令/SSH结束。

## 停止、Rollback、偏差与风险

当前发行门槛是 BP00-008-R4 明文要求，review/提交推送不会使 proposed 变 issued。
必要finding、identity/protocol/member/path有误时保留失败提案，重新提案/审查；
发行后 writer 不能自修身份、协议、成员或路径，rejected issued Candidate 不可改写。
输入/Scope/验证实变先停并改计划；发现 bootstrap 间接自引用、超窄范围数据披露、
source owner替代/完整Handling闭包缺失或 cut伪作未来effect证明时停受影响写入。
本未发行提案默认最多两轮集中返修；必要修改必须作为新的精确 proposal candidate
重审，不以换线程/owner清零。Rollback用新显式提交/独立切片，不改共享历史。

范围在写入前确定为发行前提案；实际候选包创建尚未开始，真实读取仍blocked。
所有者发行已审身份/路径后，才按提案建立后继独立候选计划；候选验证/双审、
正式接受及独立 C1/Contract 实施顺序保持。当前意义/输入/状态/风险/后继自包含，
精确Git只作执行期provenance，不回填长期文档。

## 本次已验证状态

八路径/链接锚点/UTF8/LF/diff检查通过。当前与全新无Git导出各一份精确proposal
正例、12项临时文本变异反例通过，完整accepted r30与admitted工具前后均通过；
56受测文件/107保护输入SHA保持，旧STATUS尾部未变。原377+377定向及246方法
证据复用，不宣称新跑623全量。文本反例只核发行提案身份/协议/成员/路径及未发行
声明，不是后继包integrity、来源认证或服务场景测试。新包/后继计划未创建，
身份未发行；精确提案双审已完成，结果见下，最终七状态精确复核另行执行。

## 集中返修一：受控读取的完整前置

初次权威审查各级零问题；语义审查P1/P2/P3与blocker/major/minor均0/0/1，
指出“policy与Handling足够”会让后继writer漏BP03本地current处置及完整原谓词。
已移除该充分性表述，在同段联合列出独立trust/policy/reader/原owner披露准入、
exact Handling与完整分类/原谓词闭包、OAD自身current处置；缺项不披露。
未变任何拟议身份/协议/成员/路径，未发行或创建新包；失败的未发行提案保留，
新精确proposal重新验证和双审，不修补已发行Candidate。累计集中返修一轮。

返修后当前/无Git提案正例及各12文本反例重新通过；八路径/链接/编码与56/107输入
保持检查通过。仅语义措辞改变，r30和工具前后验证证据继续有效，未重跑组件全量。

## 交付结论与后继

返修新精确proposal已获未参与设计/写入的两名reviewer独立只读复审，各P1/P2/P3
与blocker/major/minor均0/0/0，原P3已闭，累计集中返修一轮。冻结一份实质提案，
本次仅七状态页收口；提案交付accepted，owner身份发行仍pending。没有激活
任何后继路径，没有新包、正式接受或C1/Contract/runtime信任变动。最终七状态
精确复核、非force推送和实际远端核对分别执行；原checks保留。

恢复条件：owner对已审r31、ADR-BP03-001-R3、ADR-BP03R2-001-R2和本文链接提案
的exact24路径另行发行。之后先索引CT180候选计划再写包；发行不是正式接受。
未达发行条件前真实读取仍blocked，不追加reported层或代造权威，C2/U2/C3保持。
