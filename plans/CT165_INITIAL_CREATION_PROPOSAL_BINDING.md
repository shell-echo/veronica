# CT165 初始 WorkOrder/root 提案内容绑定

## 状态、输入和所有权

`in_progress / initial-creation-proposal-binding`。所有者在前片交付及BP01 proposal/
creation原生来源绑定建议后授权继续有限实现、验证、独立双审、提交推送和实际
远端一致性核对。已读根AGENTS/STATUS/计划索引及前片剩余，branch/HEAD/三棵树
已核，execution baseline临时锁于任务上下文，不进入长期内容。主会话唯一writer；
既有implementation代理只读核原文，既有两名未参与修改的reviewer审精确candidate，
不再委派。配置/角色和实际活动已核，沿用已确认同preset观测边界，不改模型权限。
只写当前restored仓库，保留原checks。该记录不授予任何平台事实写入权限。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR和独立接受五元组。直接依据member00 Ref/lineage、member01 owner、
member02:415–446、member04:179–244及完整ADR-BP03-001-R2。现有候选仅定位实际调用
和有限依赖，不反定义r30；旧Environment的r29输入、C1和Blueprint包均不迁移。

## 缺口、Scope和Non-goals

当前Grant有sources.proposal Ref/Gap，仍不能核其原生内容中的计划身份、purpose/
bounds/source command/absence，也不能发现WO和root分别借用另一提案。现有独立
B03入口只有本地codec/tests，无真实BP01创建或Application caller。选择初始WO/root
这一条有限前置，避免将spawn、后继和真正creation transaction一起实现。

- 新closed ExecutionCreationProposal内容候选：BP01逻辑owner/immutable request身份
  与版本、固定workorder_root模式、完整lineage/tenant-principal actor、唯一计划WO
  和root。两个target各有purpose/operation_boundary、七维source-linked bounds和
  明确expected_absence。共同source command、BP03 admission Ref或明确Gap，全部
  已声明source-cut集合完整。Request命名/版本是未发行候选表示，不是新增执行Fact
  或已登记namespace。proposal_ref只算canonical候选字节引用，不认证/claim/发行。
- 原jsonschema/JCS/有界parser、SourceRef/Gap/ContentBounds/cut闭包规则复用。提案
  不含待发行GrantRefs、已创建WO/root revision或committed binding，避免Digest环。
  全declared来源排本提案self logical identity及匹配planned WO/root的执行revision；
  不能依赖任意Grant revision作为该初始提案上游。未知间接来源/actor认证仍未证。
- 在assess原拒读/noncurrent/unknown/restriction/gap、完整内容及独立time/use预期
  之后，真实调用初始提案绑定。仅请求first planned WO或root适用；root同时核已供
  WO Grant和root Grant，二者必须指同一exact提案、计划WO/root/lineage/actor及各自
  target声明。只支持Grant与对应proposal bounds/purpose/operation完全相等的profile；
  更窄派生不冒充相等，也不定义通用收缩。源command/admission必须精确相同且已知，
  选中Gap未决；每个已声明来源cut仍只是候选。无需第二create OAD或future BP01实例。
- 缺提案字节/来源或必需Gap仍unresolved，错Ref/内容/owner/target/命令/边界拒绝；
  child/spawn、planned successor、existing-target creation lineage显式unresolved另片，
  不把unsupported当合法通过。匹配仍固定unverified/unresolved和原七项proof。
  不把BP03 derivation idempotency/payload Digest误当BP01命令或proposal自身Digest。

不证明真实BP01 proposal/reader/actor、admission内容/current、身份allocation/absence，
不执行创建事务/Grant发行/CAS/Outbox或物理effects。不实现spawn、successor历史链、
committed creation binding、真实source-cut认证/跨owner ordering、全维收缩或实时time/
use消费。未选维度/商业/lifecycle/policy等仍未证；旧Environment/320场景不执行。
C2/U2/C3整体及C4–C7/Application不因本片关闭，无网络fetch/新服务或新权威。

## 方案、白名单和验证

比较新建parser/工作流或数据库库与扩展原B03：现有admitted jsonschema/RFC8785/
严格JSON和Ref/闭包工具足够表示与字节绑定，原owner及请求目标联核需局部代码，
通用库不能认证原BP01来源。无新package/SDK/设施/工具锁，不加兼容wrapper或重复
parser/runner。支持exact-bounds是有限编码profile，不反向限制r30的更窄合法派生。

十二白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT165_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、protocol.schema.json、tests/test_grant_values.py、
新grant_proposal.py、新tests/test_grant_proposal.py。六实质文件主会话唯一writer，
接受后冻结，只六状态Markdown收口。runner/binding/原read/content/launcher测试和
fixtures、grant_content/values保持；92保留输入逐字核对。scratch仅本片checks，不提交。

当前和34文件无Git/无旧包/Environment导出实际跑受影响组合，完整r30与admitted工具
前后核。保留原111测试，因新增来源义务而变化的理由显式更新；新增提案闭形/
canonical/NFC/size、owner/kind/request身份、WO/root/lineage/actor/purpose/bounds、
source command/admission逐字段、cut集合遗漏/额外/重复、self/future/Grant循环、
两Grant同源联核、每种Gap/缺失、unsupported阶段、负面前置不解析及完全匹配仍
未决；不以自己生成预期替代独立Query的exact GrantRef。验证不同target独立bounds，
无需future实例/第二OAD，Grant derivation payload/idempotency与提案字段不混同。
路径/链接/UTF-8/LF/无symlink、Git diff/show --check、原输入字节另核。原31接受负例
仅按未变17包复用，旧178/320不新跑不混计。新组合测试完成后状态Markdown变化只
补受影响文档检查，不因收口重跑未变代码或原套件。

精确candidate经权威/架构与语义/实现/测试独立双审，必要finding清零后冻结六文件，
只六状态收口及最终精确双审。再非force推当前origin分支，实际核HEAD/跟踪/
FETCH_HEAD/remote一致和ahead-behind0/0，结束自有命令与SSH，不触碰无关进程。

## 停止、Rollback、偏差和剩余

无r30依据的身份/owner或语义、future依赖/Digest环、把提案当committed创建/认证/
许可/全维收缩、输入/范围漂移或必要finding未闭即停受影响后继，先改计划再实施。
初次交付后最多两轮集中返修，未闭保现场等待所有者，不以测试通过替代审查。
Rollback用新显式提交/独立切片，不改共享历史。当前无偏差，验证审查后补结果。
后继先核spawn提案及parent current/授权来源，或原BP01 committed creation绑定的
真实输入和可达consumer，另建单片；本候选自包含，Git丢失不丢唯一当前含义。

## 首版候选验证

当前及独立34文件无Git/无旧包/Environment副本各144/144通过，含原111与新增33方法，
原先完整值匹配的理由已改为缺提案或明确unsupported阶段，其他不变量断言保留。
首轮一处新反例夹具预处理在断言外提前触发既有拒绝，改为直接断言原生encode拒绝
并完整重跑。主会话还补排已知商业投影/admission事实冒充source command的反例，
重新跑当前与无Git最终组合；均属首次实质交付前正常调试，无集中返修或范围偏差。

完整r30与admitted工具前后核验、92保留输入/23CSV/C1/旧Environment/runner及原read/
content测试、content/value helper保持；十二路径/链接/UTF-8/LF/无symlink/Git检查
通过。原31接受反例仅按未变17包复用，旧178/320不新跑。六实质/34受测输入快照
已留，随后只有状态Markdown变化，原测试仍有效；精确实质双审待执行，尚未接受。

## 集中修正一：共同来源冲突不能被提案Gap遮蔽

首轮权威审查发现一项必要P2；另一独立审查在复核反例后撤回首版接受并确认问题，
两者只读命令已结束。主会话在精确首版只读复现：root两份Grant的source_command
或admission各有不同已知Ref，而proposal同字段为Gap时，只返回required-input-gap，
漏掉共同来源的已知冲突。首版144测试没有覆盖该三方反例，不可据之称本片接受。

在原十二路径/六实质及初始profile内集中修正：两Grant选定后，先对共同command/
admission的非Gap Ref直接比精确相等，再比较提案；缺提案或提案Gap不能盖已知
A≠B。WO单体仍只核自身，一边/两边缺失不猜引用，proposal未知且两Grant已知相同
仍unresolved；unsupported阶段不扩展。补对应单故障和控制组，当前及新无Git副本
重验后再送精确修正版独立双审。输入、Scope和原owner/未证边界不变，未新增依赖。

集中修正一结果：共同非Gap command/admission先直接精确比较，proposal Gap或缺失
均不能盖两Grant已知冲突；原Gap不补值。新增三方法含两角色反例/缺提案反例和
相等/一方/双方缺失控制组。修正版当前及新34文件无Git副本各147/147通过，完整
r30/工具前后核、92原输入/历史/原接口保持；十二路径和Git检查通过。主会话补测
WO/root正面各自只decode一/两份内容和一份提案，仍unresolved；两冲突都在提案解析
前拒绝。全部自有命令结束，精确修正版双审待执行，本片尚未接受。

## 集中修正二：全部共同引用先于缺提案检查

修正一权威复审接受，但语义复审发现同根残留P2，主会话只读复现；两审及probe
命令已结束。若WO/root的已知proposal Ref不同，缺原文bytes仍返回missing，未拒
同提案要求的直接矛盾。原147尚不覆盖该分支，修正一整体未接受，不用单方接受
替代双审。第二轮在原十二路径内，把proposal/command/admission三个共同来源统一
纳入缺字节/解析前的非Gap exact比较，不仅补某一个样例分支。扩展缺提案反例与
每Ref维度、相等/一方/双方Gap控制；后续对提案Ref和全部内容的原校验不弱化。
真正缺失输入仍未决，不从另一Grant或提案补填。重验当前/新无Git及精确双审后
才可接受，输入/Scope/成熟度边界不变。本轮是第二轮集中返修，不重置额度。

第二轮结果：proposal/command/admission三共同非Gap Ref在缺字节/解析之前统一核
一致。新增两方法覆盖proposal Ref逐字段冲突及相等/单/双Gap，原缺提案反例扩展
三角色；修正版当前及新34文件无Git副本各149/149通过。完整r30/工具前后核、92
保留输入/历史及十二路径检查通过；主会话另probe三角色有/无bytes共六反例均在
提案解析前拒绝，WO/root正面仍各自只decode一/两body+一proposal且unresolved。
自有命令结束，六实质/34受测文件快照保持，随后只状态文档变化。第二轮精确
修正版双审待执行；首版144与修一147不是最终接受证据，本片尚未接受。
