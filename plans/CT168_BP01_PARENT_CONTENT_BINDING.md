# CT168 BP01 parent 原生内容候选与精确引用绑定

## 状态、输入与所有权

`accepted / bp01-parent-content-binding-baseline`。所有者授权核范围、独立计划、实现、验证、
独立双审、提交推送及实际远端一致性。根AGENTS、当前STATUS/索引与前片计划已读；
branch/HEAD/三棵树已核，execution baseline临时锁于任务上下文，不写入长期内容。
主会话唯一writer；既有implementation代理仅只读取证，两名未参与修改者独立审
精确candidate，不再委派。沿用已确认的同preset观测限制，不改模型/权限/AGENTS。
只写restored仓库，保留用户原checks。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR与独立接受五元组。直接依据member00身份/完整lineage、member01
BP01 execution/current owner、member02:28–50/299–338/340–352/415–478、member04原
owner读取及完整ADR-BP03-001-R2。旧r27 execution_authority和旧r29 Environment只作
可达性定位，不能定义r30语义；Blueprint、C1、旧机器锁、工具与原输入保持。

## 缺口、实际可达范围与Scope

当前本地assess已检查child Grant/proposal/basis和独立BP01 parent读取候选，尚无
parent原生payload。reported head/phase只是知识报告，其payload hash不能当AgentRun
Fact Digest。组件API/tests可达，真实BP01存储/签发/认证/current服务和spawn事务
不可达。本片只闭合原生内容候选字节和已给独立Ref/声明之间的有限一致性：

- 新ParentRunContent closed/canonical候选保原BP01 AgentRun版本身份、execution key
  的完整lineage/WO、root/direct-parent/有序祖先及已声明children、phase/closed outcome、
  expected absence或同logical前驱、因果decision、current input refs、独立state及适用
  ownership generation、active source cuts、immutable criteria与publication intent。
  criteria/publication保source-linked canonical opaque值或显式Gap，不编造实际规则/
  路由/义务结算。缺必需知识显式Gap；null只表示确定不适用，不表示未知。
- 只选有限结构不变量：七phase、closed outcome的相容性；初始ready/无owner，非负安全整数
  generation、running/waiting须已分配owner；前驱同logical不同revision，不从revision
  字符串推代次或历史。真实相邻代次、合法transition/owner变化、criteria不可放宽及
  全部阶段义务仍须实际前驱/来源，候选匹配不证明这些业务结论。
- 复用原严格JSON/RFC8785/Schema/SourceRef/Gap/ValueCandidate及已声明source成员
  helper。active source cuts独立声明为有序唯一集合或显式Gap；不要求历史/因果/criteria
  Ref另有active cut，也不要求active来源在其它字段重复。全refs（含cuts）统一核
  同版本冲突与owner/type/version约束，禁止
  own未来版本与已计划child循环来源。只核声明闭包，不把cuts补成required来源。
- assess增加显式parent_content bytes；其Digest来自原生内容，不来自报告，也不
  从内容反填独立expected Ref。每个已给query/read/proposal/basis/child lineage slot
  的已知选择分别核对，缺另一个carrier不盖已知矛盾。核完整key/root/parent、parent
  祖先prefix、未出生child不在既有拓扑及requested/head的精确版本与phase一致性。
  非current head可指别版本，其phase不套到requested内容；同版本Digest冲突拒绝。
- 保原source-read/content/value负面前置；已给parent内容在parent缺失/负面/未知
  结果前先核其known绑定；不要求native内容才能保留完整绑定的旧负面阻断。缺内容
  保未决，不自动合成。非spawn/unsupported阶段额外输入拒绝。复用已解析上下文，
  每份内容解析一次。全部匹配仍固定unverified/unresolved，无认证/可用/授权标志。

该profile仍是已提供child Grant读取后的复核，不是BP03派生发行前的reader；不能
把此处GrantQuery/basis或未来child原生内容要求反填发行前置。

## Non-goals、方案与边界

不实现BP01 writer/current服务/持久化、签发Fact或Grant/OAD、真实source认证、合法
读取/handling、WO open/全祖先当前资格、child absence/CAS或实际spawn。没有前驱
原内容不声称状态/owner历史合法；opaque criteria/发布不声称阶段证明完整。OAD的
原内容/parent scope/current、商业/lifecycle/policy/完整required闭包、跨owner顺序及
全维收缩/time-use仍开放。initial/successor/existing模式不扩展；原Env保r29，C2/U2/
C3整体与C4–C7/Application不提升。

比较新建状态服务、额外序列化框架与当前admitted机制：已锁jsonschema/RFC8785和
严格JSON足够本片shape/canonical/hash/声明绑定；通用框架不能替代原BP01 authority。
只加局部native helper，不复制parser/runner，不引包/SDK/共享设施，不加历史兼容别名。

## 白名单、验证与交付

十三路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT168_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、parent_read.py、protocol.schema.json、
tests/test_parent_read.py、新parent_content.py、新tests/test_parent_content.py。七实质
主会话独占，接受后冻结，只六状态收口；96保留输入包括原proposal/spawn测试保持。

当前组合与独立无Git/无旧包/Environment导出实际测试；沿用runner前后核完整r30/
admitted工具。保原223方法，缺native理由更新不补默认成功；新增逐字段/closed/
canonical/NFC/size、phase/outcome/generation、root/deep拓扑、前驱/来源/cut闭包、
精确Digest与跨WO/lineage/版本、三上游与query/read部分缺失、phase与head版本、
future child/self循环、negative/unknown优先级及once-only解析反例。主会话亲核原
目标、diff/关键链/断言与probe。96原输入/历史STATUS/旧CSV/C1/原Env、路径/链接/
UTF-8/LF/无symlink及git diff/show --check核验。原31接受反例仅未变17包复用，旧
178/320不新跑，不把组件测试提升Conformance/真实source或Gate证据。

精确candidate独立权威/架构及语义/实现/测试双审，必要finding清零后冻结七实质，
只六状态收口并最终精确复核；非force推当前origin分支，核HEAD/跟踪/FETCH_HEAD/
实际remote相等及0/0、tracked/index净，结束自有命令/SSH，保留用户checks。

## 停止、Rollback、偏差与剩余

输入/Scope/owner无据漂移、报告替代内容/权威/current、known矛盾被缺项遮蔽、
未来child/自引用循环、工具漂移或必要finding未闭即停受影响写入，先更新计划。
初次交付后最多两轮集中返修；未闭保现场等所有者，不换线程/owner重置。Rollback
用新显式提交或独立片，不改共享历史。初版独立双审各0/2/0已触发一次集中返修：删除无据代次起点/偏移及历史Ref强制
active cut等式；已先更新计划再修改。真实parent来源认证/
合法当前读取、阶段义务及parent-scoped OAD另选有限片。当前含义/输入/剩余不以
Git或临时检查目录为唯一保存；结果待实际验证和精确审查后记录。

## 验证结果与待审边界

第一轮修正版当前253/253、新39文件无Git/无旧包/Environment导出253/253通过，
原223方法保留、新30方法；96原输入、完整r30/admitted工具前后、十三路径/链接/
编码/Git检查通过。原31接受反例仅未变17包复用，旧178/320不新跑。主会话亲核
原目标、全diff/关键调用与断言；root/deep和五种部分carrier probe保持每份内容/
载体只解码一次、已知冲突拒绝，无可用/授权结果。精确实质权威/架构与语义/实现/测试复审均接受，各P1/P2/P3=0/0/0。

## 设计校正、偏差与当前剩余

初版独立双审各0/2/0，两项P2经主会话复现后完成一次集中修正：删除无据的
first=1/successor>=2及全历史Ref强制active cut等式。已先更新计划再修改，保
非负安全整数编码但不从绝对值推历史；active cuts独立声明或Gap，全Refs含cut-only
来源统一核版本冲突/owner/self/future循环。测试保合法的任意代次起点、历史锚点
无活动cut、cut-only来源及空/未知cuts；required覆盖仍不由这些声明自动证明。
当前无未处理的范围偏差；必要finding均已关闭，双方未参与修改、全程只读且自有命令结束；未声称平台Gate。

真实来源/namespace认证、合法当前读取、前驱代次递进和完整阶段证明、criteria/
发布语义、完整required/传递闭包及实际spawn仍开放。后继优先核parent-scoped
OAD原内容与独立来源读取/当前知识，或parent原owner认证/合法当前读取，按实际
可达范围另选有限片。本片不是BP01执行实现或Application准入；当前含义不依赖
Git或临时检查目录唯一保存。

## 接受与交付边界

精确实质双审接受后七实质现字节/39受测快照冻结；只六状态Markdown收口，未
修改code/schema/fixtures或输入/工具，复用修正版当前253及新无Git253证据并补文档/
Git检查。已提交有限交付，一次集中返修已收敛，无未关闭必要finding或后台写入。
最终六状态精确双审、非force推送及HEAD/跟踪/FETCH_HEAD/实际remote相等和0/0
分别核对；本页不复制提交链。更高成熟度和真实source/执行证明维持上述剩余。
