# CT165 初始 WorkOrder/root 提案内容绑定

## 状态、输入和所有权

`accepted / initial-creation-proposal-baseline`。所有者在前片交付及BP01 proposal/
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
Rollback用新显式提交/独立切片，不改共享历史。偏差及实质结果见下节。
后继先核spawn提案及parent current/授权来源，或原BP01 committed creation绑定的
真实输入和可达consumer，另建单片；本候选自包含，Git丢失不丢唯一当前含义。

## 验证、审查与交付

当前及新34文件无Git/无旧包/Environment副本各149/149通过，原111方法保留、新增38
方法。完整r30与admitted工具前后核、92保留输入/23CSV/C1/旧Environment/runner及
原read/content测试、content/value helper保持；十二路径/链接/UTF-8/LF/无symlink/
Git检查通过。原31接受反例只按未变17包复用，旧178/320不新跑，不相加改标。

偏差：初版遗漏proposal Gap下两Grant已知command/admission冲突，首次修正后又遗漏
缺bytes下已知proposal Ref冲突。两处都经独立审查发现、主会话只读复现并在两轮
集中修正中关闭；一度给首版接受的另一reviewer已确认反例并撤回，不能据单方
接受替代双审。当前统一比较proposal/command/admission三个共同非Gap exactRef，
在缺bytes/解析前先拒已知A≠B；真正缺失不补值，WO单体仍只核自身。原144/147是
相应未接受版本的验证，不作最终通过；149是最终实质组合完整新跑。新增反例和
相等/单/双Gap控制组保留，未弱化原Ref/target/bounds/负面前置断言，范围/输入不变。

第二轮精确权威/架构与语义/实现/测试双审均接受、P1/P2/P3各0/0/0；两者未参与
本片写入，全程只读、自有命令结束。主会话核原目标/全部改动/真实调用链与关键
断言，补测三角色有/无bytes六反例均在提案解析前拒，正面WO/root各自只decode
一/两body和一proposal且仍unresolved，全部自有命令结束。本有限交付已提交，六
实质/34受测文件逐字冻结；之后只有六状态Markdown收口，文档变化补文档/Git检查
并复用未变测试证据。最终精确状态双审与非force推送/实际四ref相等及0/0另行核对。

## 当前剩余

所证明仅初始候选字节/声明/相等绑定；真实BP01 proposal/reader/actor、身份claim/
absence、admission内容/当前admitted、原商业/policy/lifecycle及source认证、实际
required闭包、全维收缩、实时time/use、真正创建及跨owner ordering仍未证明。
WO查询不能证明root Grant，root查询也只是候选联核。spawn、planned successor和
existing-target committed creation binding显式未决，C2/U2/C3整体及C4–C7/Application
不关闭。后继先核spawn提案和parent current/授权来源或committed creation binding
的独立输入/可达consumer，再派单片；Git丢失不影响本页当前输入、含义和计划。
