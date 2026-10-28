# CT169 parent-scoped spawn OAD 独立来源读取候选

## 状态、输入与所有权

`accepted / parent-spawn-authorization-read-baseline`。所有者授权核缺口/范围、独立计划、
实现、验证、独立双审、提交推送及实际远端一致性。根AGENTS/STATUS/索引/前片已读；
branch/HEAD/三棵树已核，execution baseline仅临时锁于任务上下文。主会话唯一writer，
既有implementation代理只读取证，原两名未参与修改者审精确candidate，不再委派。
配置/角色和实际活动已核，沿用已确认的同preset观测限制，不改模型/权限/AGENTS。
只写restored仓库，保留原checks；提交与推送均在本片明确授权内。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR及独立接受五元组；直接依据member00身份/lineage、member01
Operation Authorization原owner、member02:427–434/450–457、member04:104–137/216–223/
249–284及完整ADR-BP03-001-R2。旧r29 Environment/OAD schema与r27执行模型只定位
现有代码，不能定义本片r30语义。Blueprint/C1/旧机器锁和admitted工具保持。

## 剩余缺口、可达范围与有限Scope

当前assess只持有独立basis的expected OAD Ref与child Grant authorization source成员，
没有独立OAD原owner读取/current知识。BP01 parent内容候选已经可达；真实BP03服务、
可信OAD原生内容/认证/当前输入与spawn事务不可达。r30要求OAD原生内容保完整来源/
actor/操作/边界等，但不为它规定类似Grant的per-slot head、事务key或后继winner。
本片选择先闭合独立来源读取候选，不借报告伪装完整原生OAD：

- SpawnAuthorizationReadQuery/Candidate为closed/canonical读取载体，原BP03精确
  OperationAuthorizationDecision版本Ref、同lineage tenant-principal actor/受保护read
  context、已有WO/root/parent和独立parent版本、现有parent Grant链、planned child
  identity与已给原proposal内完整child target字节的Digest、原proposal Ref、GrantQuery/basis字节
  Digest逐项绑定。child是计划身份，不是future child Fact/Grant的upstream Ref。
- cut使用独立encoding、BP03 owner、exact requested Ref、完整读取scope Digest与
  opaque token；不造OAD serialization key/current slot/head，不借BP03 Grant/BP01
  cut代替它。currentness只表示该精确OAD的reported applicability，不携immutable outcome，三
  outcome留给后继原生内容。read拒绝/未知不得给cut；known currentness需readable cut。
  未知/不可用/损坏/冲突不选winner或暗造新版本，outcome/head/key等额外字段拒绝。
- 哪个query/response已给就先核与已知Grant/proposal/basis的scope、Ref、完整context/
  Digest及各source slot；两份均给时再核整scope和query Digest。缺另一carrier或
  proposal/basis/parent内容不盖已知矛盾，不合成独立请求/预期。复用已解析proposal/
  basis，无authority/current缓存，每份新carrier只解析一次。新scope的已解析parent Ref只
  传入原BP01 reader/native作已给版本交叉比较，不补缺输入；因此即使basis/proposal
  或lineage slot未知，已给BP01 query/read/native与OAD scope的known错绑仍须拒绝。
- 保原Grant source/content/value前置。新增scope校验先于parent读取结果返回，故
  parent缺失/负面/未知也不能遮蔽已给OAD载体错绑；原parent阻断先后保持。完整
  query/response、proposal/basis及独立known parent/OAD选择下，reported read-denied、
  noncurrent可阻本地候选；其余缺失/未知/gap保持未决。原parent
  内容或读取缺失继续报告原缺失，不从OAD报告补成BP01事实。
- parent候选已全匹配时，缺OAD query/read分别明确未决；全部OAD报告匹配也仍是
  unverified/unresolved，明确缺完整原生OAD/来源认证/current真实性和实际消费顺序，
  无authenticated/authorized/usable结果。原parent仍未证明真实current/阶段资格。

此profile是已提供child Grant候选的读取后检查。GrantQuery/basis scope只绑定本次
检查，绝不进入原生OAD上游或反填BP03发行前置；原parent-scoped OAD不要求未来
child Grant/执行revision，不要求future SpawnDecision，不形成payload Digest环。

## Non-goals、方案与边界

不实现完整OAD native payload、签发/producer/认证/current服务或存储；读取报告
不携OAD outcome，报告hash不当OAD Fact Digest，不新增从报告造Ref的helper。完整
商业/Grant/actor/Port/Profile/lifecycle/policy/time/use/前驱与源cut内容、实际required/
传递闭包、合法source读取/Handling、真实current/applicability、Approval-use/Credential
和跨owner排序另片。parent/WO/祖先当前执行资格、child absence、authorized SpawnDecision
和实际spawn CAS仍未证；initial/successor/existing不扩展。原Environment保r29，
C2/U2/C3整体及C4–C7/Application不提升。

已比较新增授权服务/额外框架与复用admitted工具：已锁jsonschema/RFC8785、严格
JSON与现有Ref/Context/Grant链/成员helper足以有限wire/声明绑定，不能替代BP03
权威。只加局部read helper，不重复parser/runner、不引package/SDK/共享设施或
历史兼容别名，也不把框架head/缓存时间变成平台current语义。

## 白名单、验证与交付

十四路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT169_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、protocol.schema.json、parent_read.py、parent_content.py、
tests/test_parent_content.py、新spawn_authorization_read.py、新tests/test_spawn_authorization_read.py。
八实质主会话独占，接受后冻结，只六状态收口。原BP01字段规则/helper及253方法
保留，只接已解析Ref交叉比较并更新全匹配parent后的下一缺失理由，不默认造
成功OAD读取。97原输入保持；原parent_read测试不改。

新测试只缓存两份不可信fixture seed、每次深拷贝，生产读取/response/current/authority
不缓存；不改原夹具或弱化断言。修复前完整当前/无Git各287已实测通过，仅作旧版本证据；本轮修正版按已核影响
范围重跑全部36个OAD方法及7个既有parent frontier/default-entry方法，在当前与新
41文件无Git/无旧包/Environment导出各43实测，并前后核完整accepted r30/admitted
工具。旧287中其余246方法按未变调用路径复用：Schema/97输入/原父字段规则与
无OAD载体分支不改，变更只在新OAD scope的target Digest比较/夹具与新反例；
不声称最终289方法全量重跑。新增closed/required/canonical/NFC/size、OAD type/owner/version、actor/
WO/root/parent/chain/child target Digest/context逐字段错绑、Ref/两上游Digest/源成员、
query/read部分缺失与proposal/basis/parent缺失组合、cut scope/requested/encoding错绑、
currentness与未给原生内容分离、报告负面与unknown/Gap优先及一次性解析。主会话核
原目标、全diff、关键链/断言并补独立probe。97输入、旧CSV/C1/原Env/历史STATUS、
路径/链接/UTF-8/LF/无symlink和git diff/show --check核验；原31接受反例仅未变17包
复用，旧178/320不新跑，不将组件结果变成Conformance/真实source或Gate证据。

在已完成定向调试/probe且代码冻结时，精确candidate双审可与余下组合验证并行，
不将pending计通过；最终接受/推送必须等待当前/无Git实测和必要审查均闭合。
精确candidate由独立权威/架构及语义/实现/测试双审；必要finding清零后冻结八实质，
只六状态收口并最终精确复核。非force推当前origin分支，核HEAD/跟踪/FETCH_HEAD/
实际remote一致及0/0、tracked/index净，结束全部自有命令/SSH，保留用户checks。

## 停止、Rollback、偏差与剩余

输入/Scope/owner无据漂移、从报告造原生Fact/权限或OAD head/key、known矛盾被缺项
遮蔽、未来child循环依赖、工具漂移或必要finding未闭即停受影响写入，先更新
计划再继续。初次交付后最多两轮集中返修；未闭保现场等待所有者，不换线程/
owner重置。Rollback用新显式提交或独立片，不改共享历史。实施前已将BP01 reader/native接收新scope已解析parent Ref的交叉比较纳入白名单，
用于关闭部分输入已知矛盾；无新领域语义/生产行为，其余范围不变。第一轮集中修复处理主会话发现并由独立语义审查确认的一项P2；先更新计划和
验证范围再改代码，详见下节。当前无未处理范围偏差。
真实OAD原生内容与来源认证/当前合法读取、parent资格及actual spawn仍为后继；
当前含义、输入、未证边界和计划不依赖Git或临时检查目录唯一保存。

## 第一轮集中修复边界

新反例表明：原比较对Grant body重构target求hash，会将proposal/body任一侧bound
为Gap造成的未知误判成错绑。已给proposal时只核其实际child target完整字节Digest，
逐维known字段/Gap继续由原proposal binding核；缺proposal不能从body猜完整proposal
字节，仅保其它known scope/Ref及两份carrier的Digest一致性。补双向bound Gap及
缺proposal的独立oracle，仍不补未知值或授予权限。原287结果仅对应未修版；最终
本轮43+43定向证据与未变246路径复用分开报告，不把超时/未执行/旧版本算新通过。

## 修正版验证与待审结果

修复前当前/无Git完整287各通过；新反例确认P2后完成一轮集中修复。本轮当前及
全新41文件无Git/无旧包/Environment导出各43定向实际通过（全部36 OAD方法+7既有
frontier/default-entry方法），原287中其余246方法按未变schema/输入/调用路径复用，
未将最终289方法声称为重新全量通过。97保留输入、完整r30/admitted工具前后、
路径/链接/编码/Git检查通过；原31接受反例仅未变17包复用，旧178/320不新跑。
主会话亲核全diff/实际链/断言，并补child/deep一次解析、三种部分上下文的BP01
cross-ref、负面/缺context及修复前后Gap独立probe。精确权威/架构及语义/实现/测试双审均接受，各P1/P2/P3=0/0/0，原P2关闭；
双方未参与修改、全程只读，自有命令结束。

## 接受与当前剩余

八实质/41受测现字节冻结，只六状态Markdown收口；文档变化补路径/编码/Git检查，
修正版43+43与未变246路径证据按范围复用。一次集中修复已收敛，无未关闭必要
finding；有限交付已提交，最终六状态精确双审与非force推送/四ref相等及0/0分别
核对，不在tracked页复制Git链或把临时选择器变成平台Gate/Contract输入。

后继优先核完整parent-scoped OAD原生内容与独立预期、原声明上游/真实source闭包；
再按原owner/操作边界证明认证与合法current读取/消费。当前报告不替代原生outcome、
current授权或实际spawn；parent/WO/全祖先执行资格、full source/policy/时间与use、
Approval-use/Credential和跨owner排序仍未证，原Env/r29与C2/U2/C3及更高成熟度保持。
当前含义/输入/状态/剩余计划不依赖Git或临时检查目录唯一保存。
