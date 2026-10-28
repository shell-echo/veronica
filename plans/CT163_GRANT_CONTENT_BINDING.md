# CT163 Grant原生内容候选与读取绑定

## 状态、输入和所有权

`accepted / grant-content-binding-baseline`。所有者在CT162完成及完整Grant内容/来源/祖先
绑定建议后明确继续，授权有限实现、验证、独立双审、提交推送和实际远端一致性
核对。按根AGENTS、STATUS、plans索引及CT162后继读取，branch/HEAD/三棵树已核，
baseline临时锁于任务上下文。主会话唯一writer；既有implementation代理只读核原文
字段/阶段/owner，既有两名未参与本片写入的reviewer独立审精确candidate，不再委派，
沿用已确认同preset观测边界。全部写入当前restored仓库，不改权限/模型/AGENTS。

唯一架构输入是[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR及独立接受五元组。直接规范：member00 lineage/actor/Ref，member01
Grant owner/key，member04:104–117、154–284，完整ADR-BP03-001-R2和member11 Grant边界。
CT161追溯/CT162代码只用于定位和依赖范围，不反定义r30；旧r29接口不作新语义输入。

## 实际缺口、Scope与Non-goals

CT162只校已声明Ref/祖先，两边共同漏parent仍不能发现；任意payload Digest没有
native内容支持。选本有限片：完整不可变Grant字段的closed内容候选及其在既有B03
读取中的真正调用绑定。复用原目录/codec/runner，不新造服务或兼容wrapper。

- 内容候选自身无Digest/current/认证/许可字段；显式kind/原BP03 owner/version identity、
  Grant key、WO/Run target及WO/root/child关系，原序完整已声明ancestor Bindings。
  首发expected-absence与后继exact predecessor分开，后继保同logical identity/target。
- 原商业snapshot/独立status、actor、proposal/source command、Port/Profile/lifecycle/
  current policy/适用authorization、source cuts、purpose/operation、各维bounds、time/use、
  idempotency/payload Digest分别必填。未知required输入显式gap，不作空值/N-A/wildcard。
  原文未选具体上游type/issuer或constraint编码者只保明确未认证的source/value候选，
  不以Grant发行者接管原owner。有限actor仍为完整同lineage tenant-principal。
- 原bound/target/purpose/operation/time/use以原source引用和有界canonical JSON值候选
  lossless保留；只校声明完整性/内容字节，不自造跨域subset/时间/use算法或新fact。
  未选source encoding标签不是semantic verifier。首发不需要由自身Grant派生的OAD；
  applicable授权未知为gap，已有parent-scoped来源可保留，不以future child自授权。
- content_ref只计算这些canonical candidate字节的exact引用，不mint/seal或认证Grant。
  assess在独立Query/Read绑定及已报拒读/noncurrent/unknown先行后，要求每个所请求
  Grant/ancestor的内容字节；逐Digest/type/identity/key/target核对，再以子内容的完整
  ancestor序列及各祖先内容的prefix联核。少/多/重复/冲突/共同漏项或跨目标拒绝。
  来源cut集合覆盖全部已声明原来源，不能两边共同少掉已声明引用。

本片不是完整Grant语义或可信closure：unknown/gap、真实required来源/祖先、issuer/
reader/actor/商业current/BP01 proposal与创建、BP02/原policy、当前合法读取/Handling/
OAD、约束收缩、successor创建lineage证明和跨owner排序仍未证。所有完整匹配仍
unverified/unresolved；不执行Grant事务、身份claim、BP01创建/spawn/use或物理effects。
source read本身不要求future BP01实例/committed binding或第二create OAD。完整Grant
内容候选不证明已创建目标；后续业务消费的创建绑定/独立最终授权不可省略。

不改Blueprint/C1/CT161三表、旧Environment/110候选/工具锁/原r30 runner信任；不运行
原320 Grant场景或旧178。C2/U2/C3整体、Approval-use/Credential/Memory/Provider和
C4–C7/Application不因本片关闭。无真实reader、签名服务、网络fetch或生产操作。

## 方案、路径和验证

比较新建Grant codec/自行解析与扩展既有接口：已准入jsonschema/RFC8785/严格JSON/
有界解析满足shape与canonical字节需求，扩展现有capability_grant共用校验，不复制
parser、runner或另建资产族。仅原领域绑定用局部代码；IAM/数据库/工作流/crypto
服务不能决定原authority/收缩语义，本片不选择或新增依赖/SDK/设施。工具继续原锁，
完整r30/独立信任及admitted工具前后验证保持。

十三白名单：STATUS.md、plans/README.md、本计划、plans/contract_foundation/下
CT163_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、protocol.schema.json、tests/fixtures.py、
tests/test_grant_read.py、grant_content.py、tests/test_grant_content.py。七实质文件唯一
writer主会话，接受后仅六状态页收口；run.py/source_binding.json/test_launcher.py保持。
scratch仅checks/ct163-20261027/，87原输入/历史两块/独立信任按实际范围保留。

验证：精确路径/UTF-8/LF/无symlink/链接、Git diff/show --check、原输入字节；实际
runner在当前与独立无Git/无旧包/Environment副本执行受影响组合，完整r30和工具
前后核验。覆盖所有native字段/Gap/known-role、canonical/size、内容Ref逐维、父子
prefix/顺序/重复/额外/共同遗漏、source-cut已声明闭包、first/successor/self循环、
已报拒绝/unknown先于内容解析、无body不再给完整匹配、全match仍unresolved。非本
片命令/过程不混计，原31接受负例只按未变17包复用；不为状态文字重跑旧套件。

独立权威/架构和语义/实现/测试双审精确实质candidate，必要finding零后冻结七文件，
只六状态Markdown收口及最终精确复核，再非force推当前origin分支，核四ref相等/
ahead-behind0/0并结束自有命令/SSH，保留用户checks。未知当前来源不以fixture补权。

## 停止、Rollback与剩余

新字段/owner含义无r30依据、claimed闭包被抬真实closure、bytes/hash被抬认证/权限、
future执行循环、原输入/工具漂移或必要finding未闭即停受影响后继；实变先改计划。
初次交付后最多两轮集中返修，仍有必要finding保diff等待所有者，不绕过审查或缩验。
回滚用新显式提交/独立片，不改共享历史。初始无偏差，验证/接受后补当前结果。

下一片再核原bound/source角色/typed内容与独立期望及creation-lineage/current消费，
最终实际r30 consumer接入需完整上游。不能从本片候选表头、包校验或fixture推来源
真实性、Contract/Conformance/Gate或Application准入；真实issuer与物理操作继续独立。

## 首版实质候选验证记录

当前实际组合73/73与独立无Git/无旧包/Environment的30文件副本73/73通过；含受
影响原40与新增33，不称原40字节原封复用。原metadata正面匹配无body现在明确
missing-grant-content，未保旧无内容的完整匹配分支。完整r30/六十ADR和admitted工具
前后验证通过，87保留输入、原23CSV/C1/旧Environment/runner三文件与历史两块/
接受信任保持。原31接受负例仅按未变17包复用，未新跑旧178或CT161320场景。

当前73通过后仅状态Markdown变化，七实质文件及全部30运行/导出文件逐字核对，
未受影响证据有效；文档路径/链接/UTF-8/LF/无symlink/Git另核。全部自有命令结束，
十三白名单保持。该首版其后双审未通过，问题与修正见下节；计数/hash不替代审查。

## 集中修正一：已知未来实例与自身版本前置

首轮独立双审均0/1/0、未接受，双方只读命令和有界内存probe均结束。主会话及
reviewer复现：planned首发可在authorization/command/lineage/bound来源里放同目标
未来BP01 revision；首发bound还可引用同logical Grant另一future revision。匹配仍
未决，但已知循环应按原r30在本片结构拒绝。原73证据未覆盖这些反例，不能补称通过。

本轮在原十三路径/七文件内集中修正，遍历全部declared_sources：planned WO/root
禁同key的未创建WO/root，planned child禁自身child；planned successor同判，existing
successor的实际历史仍未证。child既有WO/parent/parent OAD不被泛禁。first没有任何
已存在self revision；successor的同logical Grant来源在本有限profile只支持显式
predecessor/creation的exact Ref，其余历史须更广证据，不按revision字符串排序或
声明为新域禁令。保留原source role限制，不让历史Grant冒policy/actor等来源。

补单故障及合法既有来源回归、原metadata/正文/字节绑定组合测试；必要时更新有限
profile说明，不改原上游authority/包/runner/旧Env。重新在当前及新无Git副本验证，
精确修正版独立双审后才接受/冻结。后继成熟度与实际权限结论继续保持未证。

集中修正一结果：所有planned direct source均按canonical target identity排future实例；
first排自身任意revision，successor同identity源仅支持explicit pred/creation exact Ref。
新增八组单故障/既有来源回归，当前81/81与新无Git30文件副本81/81通过，完整r30/
工具前后核、87保留输入/旧Env/runner/23CSV与历史/独立信任保持。原73与probe仅作
首版范围记录；修正版组合已实际新跑81，不把首版73相加成覆盖。修正版实质
接受结果见下节；未知实际history/current/原source/value语义与所有成熟度仍未证。

## 交付接受与当前剩余

修正版精确独立权威/架构及语义/实现/测试双审均0/0/0、接受，唯一同根P2已闭；
双方全程只读、自有命令结束。当前81/81及新无Git81/81对应七实质文件和30受测
输入逐字保持；87保留原件、十三白名单/链接/编码/历史与独立信任通过。本有限
候选交付已提交，七实质文件按受测快照冻结，只六状态Markdown收口；状态文字
变化仅补文档/Git检查，复用未变code/schema/fixture与原包证据，不重跑旧178或320。
最终精确状态双审和实际非force推送/四ref与0/0同步按计划分别核对。

偏差：首版循环源守卫不足，已一轮集中修正并加八方法覆盖，原断言未弱化；保原
上游/域含义，补有限同logical历史支持边界，不声称完整history可用。所选字段载体/
声明闭包已实现，实际required内容/来源/祖先、原source/value typed codec和角色认证、
原商业/actor/BP01创建/creation-lineage及BP02/policy、当前合法读取/Handling/OAD、
收缩/time/use与跨owner排序仍未证。C2/U2/C3整体与独立未决项、C4–C7/Application
不关闭。下一独立有限片先核source/value角色、typed内容和独立预期，再明确可信
creation/current与consumer接入；不能把本片exact bytes或fixture抬为真实Grant/许可。
