# CT167 BP01 parent 原生当前读取候选

## 状态、输入与所有权

`accepted / bp01-parent-read-baseline`。所有者明确授权本片核缺口/可达范围、独立计划、
实现、验证、独立双审、提交推送及实际远端一致性。根AGENTS/STATUS/索引/前片剩余
已读，branch/HEAD/三棵树已核，execution baseline只临时锁于任务上下文。主会话
唯一writer；既有implementation代理只读核规范，既有两名未参与本片修改的reviewer
审精确candidate，不再委派。角色/配置与实际活动已核，沿用已确认同preset观测
边界，不改模型/权限/AGENTS；只写当前restored仓库，保留原checks。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR及独立接受五元组。直接依据member00身份/lineage、member01 BP01
execution/current owner、member02:299–318/340–352/415–457、member04:248–284和完整
ADR-BP03-001-R2。旧实现仅定位可达依赖；r27 execution_authority或旧r29 Environment
不可作为r30权威/当前实现证据。Blueprint/C1/旧机器锁和原工具保持。

## 缺口、可达范围和有限Scope

现有spawn只有独立expected-parent Ref及声明source成员，没有BP01原owner current
read-query/own-cut/head/phase接口。组件API/tests可达，可信source producer、完整
AgentRun原生内容、真实BP01读取服务和spawn事务不可达。本片选择该读取接口的
未认证知识候选并真正接assess，不声称完整native Fact或真实current已闭。该profile
处于已提供child Grant候选读取后的source复核，不是BP03派生发行前reader；后者
不得要求未来child Grant，本片的GrantQuery/basis Digest不反填该前置：

- ParentReadQuery和ParentReadCandidate独立编码，BP01逻辑execution.workorder key
  包含完整lineage/WO，精确root/parent/requested AgentRun版本Ref和protected read
  context。scope同时绑定完整GrantReadQuery、SpawnBasis和proposal字节Digest，
  不从回复生成查询或期望，不把BP03 own-cut借作BP01 current证明。
- BP01 own committed-cut候选另有encoding/authority/key/token；响应将requested与
  reported head分开，reported_current/noncurrent和unknown/unavailable/damaged/
  multiply_current不混。head必须同logical parent、原BP01 owner/version；同版本
  不同Digest、隐式winner、读权限未知/拒绝却给head/cut/phase等矛盾拒绝。报告phase
  只用BP01七phase词汇或显式null，附于已报告head，不能冒充immutable state内容。
- 查询/响应哪个已给就独立核它与已知Grant/query/proposal/basis的key/lineage/root/
  parent/Ref/context/Digest和声明source成员；两者均给时核完整scope与query Digest。
  缺另一carrier不盖已知错绑，不补未给数据。保原read/content/value负面前置；
  通过内部上下文复用已解析proposal/basis，避免再次解码。initial/unsupported阶段
  不消费该spawn专用读取，额外parent读取输入显式拒绝。
- 对完整绑定source query/response、已给proposal/basis和已知basis parent选择，
  reported denied/noncurrent/非running可阻断本地候选匹配；未知access/current/phase/
  gap保持未决。已知负面可先于其它未证义务，不能套用未绑定版本/上下文的负面。
  缺query/read或独立spawn上下文仍未决，所有匹配也固定unverified/unresolved并明确
  缺完整parent原内容/认证/current证明，无authenticated/authorized/usable结果。

read报告不是原生immutable AgentRun的内容验证：r30还要求owning WO、拓扑/lineage、
phase/outcome、expected predecessor/absence、causal decision/current refs、state及适用
ownership generation、active cuts、publication intent。报告payload hash不能当该Fact
Digest，不新增由报告生成AgentRunRef的helper。本片只校传输声明和实际组件调用。

## Non-goals、方案与边界

不生产BP01 state或假装有真实reader/存储，不签发执行Ref/Grant/OAD，不做source
认证、current真实性、全immutable内容、WO open/全祖先执行资格或spawn CAS。OAD
内容/parent scope/当前授权、合法Handling/原source读取、商业/lifecycle/policy/真实
required闭包、全维收缩/time-use与跨owner顺序仍未证。successor/existing creation
不扩展，旧Env保持r29，旧178/320不新跑，C2/U2/C3整体及C4–C7/Application不提升。

比较新建current服务/状态机或额外框架与原接口：admitted jsonschema/RFC8785/严格
JSON足够closed shape/canonical字节和声明绑定，现有Ref/Gap/Context/成员helper及
runner可复用；通用库不能代替原BP01 authority/current。仅新增局部读取校验，不
重复parser/runner或引package/SDK/设施，不自造跨owner事务/lease/fence。

## 白名单、验证和交付

十三白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT167_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、grant_proposal.py、protocol.schema.json、
tests/test_spawn_proposal.py、新parent_read.py、新tests/test_parent_read.py。七实质主会话
唯一writer，接受后冻结，只六状态收口。runner/binding/fixtures/原read/content/launcher/
value及initial-proposal测试、content/value helper和94原输入保持。scratch仅本片checks。

当前和37文件无Git/无旧包/Environment导出实际执行受影响组合，完整r30/admitted
工具前后核。原188方法保留，缺parent读取的理由显式更新，不默认造成功读取；
新增closed shape/canonical/NFC/size、scope逐字段/actor/key/跨WO/parent/version、两
carrier缺失与三份上游部分提供、source slot membership/cut错绑/head冲突/状态知识
组合/phase语义、已知负面与unknown优先级、缺原内容仍未决、不接受BP03切代BP01
及once-only解析。原Source/模式/无环/Gap反例不弱化，94保护输入/23CSV/C1/旧Env
及历史状态块、路径/链接/UTF-8/LF/无symlink、Git diff/show --check另核。原31接受
反例仅按未变17包复用，不把元数据或组件测试抬Conformance/真实source/生产。

精确candidate由独立权威/架构及语义/实现/测试双审，必要finding清零后冻结七实质，
只六状态收口并最终精确复核，再非force推当前origin分支，核HEAD/跟踪/FETCH_HEAD/
实际remote一致和0/0、tracked/index净，结束全部自有命令/SSH，保留用户checks。

## 停止、Rollback、偏差与剩余

Owner/Scope/输入无据漂移、以报告代完整内容/current/权限、known矛盾被缺项遮蔽、
未来child循环依赖、工具漂移或必要finding未闭即停受影响后继，先更新计划再做。
初次交付后最多两轮集中返修，未闭保现场等待所有者，不换线程/owner清零。
Rollback用新显式提交或独立片，不改共享历史。无范围/权威偏差，实质结果见下节。
后继核完整BP01 parent原生内容及原owner合法当前读取，或原parent-scoped OAD内容/
current读取，按真实可达范围再选单片；本片当前含义与输入不依赖Git唯一保存。

## 验证、审查与交付

当前组合223/223通过，原188方法保留、新35方法；此后只component README和状态MD
变化，code/schema/fixtures/输入/工具逐字保持，当前证据按未变范围复用。新37文件
无Git/无旧包/Environment副本实际223/223通过；94保留输入/23CSV/C1/旧Env/runner/
value与initial-proposal测试、content/value helper保持，完整r30/admitted工具前后
核、十三路径/链接/UTF-8/LF/无symlink/Git检查通过。原31接受反例仅未变17包复用，
旧178/320不新跑，不把报告或组件测试升级真实source/Conformance证据。

精确权威/架构及语义/实现/测试独立双审均接受，P1/P2/P3各0/0/0，双方未参与
写入，全程只读、自有命令结束。主会话核原目标、全部改动、实际链与断言，并
补child/deep组合probe：三/四body和各一proposal/basis/parent query/read解析一次，
负面只在完整scope/独立parent时作用，已给scope矛盾不被其它缺输入遮蔽。全部
自有命令结束，无集中返修或实质偏差。本有限交付已提交，七实质/37受测现字节
冻结；只六状态Markdown收口，文档变化补文档/Git检查并复用未变223证据。最终
精确状态双审、非force推送/实际四ref相等与0/0分别核对，不在本页复制Git提交链。

## 当前剩余

本片是读取接口的未认证知识候选，未验证完整AgentRun native payload/Digest内容，
包括generation/前驱/因果decision/active cuts/发布等字段；未认证reader/namespace、
证明actual current或合法source read/Handling。parent running报告不证明WO open、
全祖先当前资格、OAD parent scope/当前授权、child absence、spawn CAS或跨owner
排序；successor/existing creation lineage仍未决。旧Env/r29与C2/U2/C3整体/C4–C7/
Application不提升。后继优先核完整parent BP01内容与原owner合法当前读取，或
parent-scoped OAD内容/current source，按真实可达范围另选有限片；本页当前含义、
输入与剩余不依赖Git或临时检查目录唯一保存。
