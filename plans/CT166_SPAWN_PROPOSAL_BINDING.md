# CT166 planned child 的 spawn 提案来源绑定

## 状态、输入和所有权

`in_progress / spawn-proposal-binding`。所有者在前片交付及spawn/parent current/授权
来源建议后授权继续有限实现、验证、独立双审、提交推送和实际远端核对。已核根
AGENTS/STATUS/索引/前片剩余，branch/HEAD/working/staged/untracked，execution baseline
仅锁于临时任务上下文。主会话唯一writer，既有implementation代理只读核规范，
既有两名未参与写入的reviewer审精确candidate，不再委派。角色/配置和实际活动
已核，沿用已确认同preset观测边界；不改模型/权限/AGENTS，保留原checks，只写restored。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR及独立接受五元组。直接依据member00身份/lineage、member01 owner、
member02:415–457、member04:179–244/256–284和完整ADR-BP03-001-R2。旧代码只作可达
依赖定位，不能反定义r30；Blueprint/C1/r29 Environment及原工具锁保持。

## 缺口与有限Scope

现有assess只支持initial WO/root提案，child直接spawn-proposal-binding-unproven。
完整已声明Grant前缀/Ref已绑定，但没有planned child提案或独立expected-current
parent/OAD来源预期。实际可达是本地B03 encode/decode/assess/tests，没有BP01 spawn
事务或Application consumer。选择一条first planned child的静态来源绑定profile：

- 扩展同一ExecutionCreationProposal为initial/spawn两mode，共用header/actor/命令/
  bounds/cut helper；统一未发行encoding，不保旧initial标签兼容分支。spawn显式
  已有WO/root/direct parent、完整已声明ancestor Grant Bindings、计划child及其
  purpose/operation/seven bounds/expected_absence，expected_parent_current Ref或Gap。
  parent预期Ref是BP01 AgentRun版本比较输入，不是实际current读结果或存在性证明。
- 新独立SpawnProposalBasis绑定完整GrantReadQuery Digest、expected-parent Ref和
  expected-spawn OAD Ref或Gap；从调用方给出，不从提案或body生成。OAD只在该
  basis及Grant authorization来源里，提案不收OAD/Credential Ref，避免OAD若绑定
  提案反造成Digest环。本有限profile不为其他合法原来源协议制定全局禁止。
- spawn提案允许已声明既有祖先exact GrantRefs；禁任何非祖先GrantRef、self版本、
  planned child执行Ref、child复用既有target。root/parent必须与链首/链尾一致；
  expected-parent Ref必须确属该parent/BP01并有revision。cut是全部直接声明Ref
  的精确有序并集，标签不认证或选verifier；不把既有WO/root当future child泛禁。
- 在原负面/unknown/缺内容/独立value前置之后，assess实际绑定该child提案及独立
  basis。读请求Digest、body proposal Ref、WO/root/parent/child、完整声明ancestor
  Ref、actor/lineage、source command与各child边界必须精确匹配。仍只支持exact-bounds
  profile，不把相等当上游收缩证明。parent Ref在basis/提案之间直接比一致，已知
  parent/OAD还须分别在该child Grant声明的lineage_inputs/authorization_inputs中。
  这些来源slot的具体成员要求是本profile的声明绑定，不代表新域事实或真实闭包。
- 已知错请求/错Ref/错链/错来源/错目标不由另一Gap遮蔽；缺basis/bytes/选中来源或
  Gap仍unresolved，缺项不从另一carrier填值。parent/OAD内容、真实parent-scoped
  OAD及actual current/authorized均未读取验证，所有匹配仍固定unverified/unresolved
  与原七项proof，无authorized/usable或新current flag。initial三共同Ref守卫保留，
  不要求历史ancestor Grant与child共享同一proposal/命令/admission。

## Non-goals、方案与边界

不生产/读取可信BP01 state或BP03 OAD service，不签发Grant/OAD、不做身份claim、
spawn CAS、parent successor/child committed binding、ownership/capacity/effect、Approval-use。
不实现successor/existing creation lineage、全维收缩、实时time/use或跨owner排序；
旧Environment不迁移，原178/320场景不新跑，C2/U2/C3整体与C4–C7/Application未关闭。
未来child Grant/执行revision不是parent OAD上游。OAD的实际parent scope和当前合法
消费需原owner native内容及current协议，metadata/expected Ref不替代它们。

比较新建spawn引擎/parser或IAM/工作流库与原B03扩展：admitted jsonschema/JCS/严格
JSON/Ref及源cut工具足以做closed shape和精确相等，共用提案helper并用owned组合
Schema分模式，不重复parser/runner或引入依赖/SDK/服务。候选库不能决定原owner或
填补真实current/授权缺口；本片仅领域联核局部代码，原工具版本与供应链锁不变。

## 白名单、验证和交付

十三白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT166_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、grant_proposal.py、protocol.schema.json、
tests/test_grant_values.py、tests/test_grant_proposal.py、新tests/test_spawn_proposal.py。
七实质由主会话唯一写入，接受后冻结，只六状态收口；run/binding/fixtures/原read/
content/launcher tests、grant_content/values及92原输入保持。scratch仅本片checks，不提交。

当前及35文件无Git/无旧包/Environment导出实际执行受影响组合；完整r30/admitted工具
前后核。保留原149方法，标签/缺spawn输入的理由变化明确更新；新增closed模式隔离/
Ref逐字段、parent/root/child/深链、ancestor遗漏/额外/顺序、expected-parent/BP01归属/
版本、独立basis query/OAD、源slot成员、source-cut/Gap、future/self/非祖先循环、
已知冲突与Gap各组合/缺bytes、负面前置和全match仍未决。覆盖initial三共同Ref
守卫及不要求祖先与child同提案；scope/version/原命令与derivation Digest不混。
路径/链接/UTF-8/LF/无symlink、Git diff/show --check、原输入字节另核。旧31接受反例
仅按未变17包复用；不把未执行的旧套件/真实创建场景算通过，不为状态文字重跑
未变代码。独立权威/架构与语义/实现/测试双审精确candidate，finding清零后冻结七
实质，只六状态收口及最终精确复核，再非force推当前origin分支；核四ref相等/
0/0、tracked/index干净，结束全部自有命令/SSH并保留用户checks。

## 停止、Rollback、偏差与剩余

Scope/输入漂移、新权威无依据、循环future依赖、把metadata/静态匹配提升真实current/
授权/创建或全维收缩、工具漂移/必要finding未闭即停受影响后继，先更新计划。
初次交付后最多两轮集中返修，未闭保现场等待所有者，不重置额度。Rollback用新
显式提交/独立片，不改共享历史。当前无偏差，最终验证/审查与剩余补录为当前结论。
后继再核parent BP01 native current读取或原parent-scoped OAD内容/当前读取及真正
committed creation绑定，按实际可达范围选单片；本页不依赖Git保留唯一当前含义。

## 首版候选验证

当前与新35文件无Git/无旧包/Environment副本各185/185通过，原149方法保留、新36
方法；统一encoding标签和child缺basis的理由明确更新，没有旧标签兼容分支。
完整r30/admitted工具前后核验、92原输入/23CSV/C1/旧Env/runner及原read/content测试、
content/value helper保持；十三路径/链接/UTF-8/LF/无symlink/Git检查通过，原31包
接受反例仅按未变17包复用，旧178/320不新跑。主会话补测child/deep三/四body及
各一proposal/basis的once-only真实调用，initial仍未决，已知parent/OAD来源错绑
先于缺proposal拒绝，全部自有命令结束。七实质/35受测快照保持，随后只状态MD
变化，复用未变测试证据；精确双审待执行，本片尚未接受。无范围/权威偏差。

## 集中修正一：先检查各自已提供的来源

首轮权威接受，但语义审查发现系统性P2：缺basis直接早返，遮蔽已提供提案与child
Grant的已知命令、expected-parent/来源成员、proposal Ref、purpose等矛盾。主会话用
准入Python只读复现四种，双方命令已结束，首版整体未接受，185不能充最终证据。

在原十三路径/七实质范围修正验证顺序：独立basis和提案哪个已给出，就先核它与
已绑定Grant的可独立校验字段；两者均给出才核跨carrier expected-parent相等，最后
才报告缺哪份输入。未知basis不是原source读取授权，不阻止对用户已提供canonical
提案的静态校验；原拒读/noncurrent/unknown/content/value前置不变。给了畸形wire仍
拒绝；全缺或合法已给数据但另一份缺失仍未决，不造basis/来源或权限。补缺basis
多字段反例及有/无输入控制、两个parent版本均声明时仍不隐选winner。重验当前与
新无Git再送精确修正版双审，输入/Scope/原owner与未证边界不变。

集中修正一结果：各自已给出的basis/提案先核与Grant的已知条件，两者均在才核
expected-parent相等，最后报告缺输入；未默认生成任何预期。新三方法及原两组
target/边界参数扩展覆盖有/无basis，畸形已给wire拒绝、合法单份输入不补另一份，
parent两版本都已声明也不隐选current。当前及新35文件无Git各188/188通过，完整
r30/工具前后核、92保留输入和十三路径检查通过。主会话补四类反例有/无basis共
八组均拒、正面once-only及缺失控制仍未决，全部自有命令结束。七实质/35受测快照
保持，之后只状态MD变化；修正版精确双审待执行，首版185不是最终接受证据。
