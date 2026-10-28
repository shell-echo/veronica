# CT170 parent-scoped OAD 原生内容与独立预期

## 状态、输入与所有权

`accepted / parent-spawn-authorization-content-baseline`。所有者授权核范围、独立计划、实现、
验证、独立双审、提交推送与实际远端一致性。根AGENTS/STATUS/索引/前片已读，
branch/HEAD/三棵树已核，execution baseline仅临时锁于任务上下文。主会话唯一
writer；既有implementation代理只读核规范，两名未参与修改者审精确candidate，
不再委派。配置/实际活动已核，沿用已确认同preset观测限制，不改模型/权限/
AGENTS。只写restored仓库、保留原checks，提交与push在本片明确授权内。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)十五
成员/六十有效ADR与独立接受五元组；直接依据member00 identity/lineage、member01
OAD原owner、member02:427–434/450–457、member04:104–137/216–223/249–284及完整
ADR-BP03-001-R2:1394–1414/1434–1458。原r29 Environment/OAD与r27执行模型仅作
可达性导航，不定义r30意义。Blueprint/C1/原机器锁和admitted工具保持。

## 缺口、实际可达范围与有限Scope

现有assess能核独立OAD Ref/read scope/current-applicability候选及跨BP01 parent
版本，尚无完整OAD原生payload/独立请求预期/原声明支持来源清单。组件API/tests
可达，真实BP03签发/认证/current服务、操作边界和spawn事务不可达。本片选择
下列未发行原生内容profile；不是OAD正式签发协议或实际授权：

- SpawnAuthorizationRequest为closed/canonical原请求候选：完整lineage与同主体actor、
  已有WO/root/parent、parent目标精确BP01 Ref或Gap、现有parent Grant链、原proposal
  Ref和完整planned child target、operation=spawn、OAD本身purpose/operation boundary、
  七维source-linked边界、source command、idempotency、原payload Digest、适用
  expected-current predecessor Ref或显式Gap；商业/status/actor/Port/Profile/lineage/
  lifecycle/policy/current authorization来源分别声明。OAD边界不同于child边界。
- SpawnAuthorizationContent保原BP03 OAD身份/revision、原request、三outcome和reason、
  原source cuts；自身Fact Digest只由完整canonical内容求，不借请求payload、读取
  报告或cut的hash。matching authorized只表示候选内字样，结果仍未认证/未决。
  不从generic predecessor发明OAD自身head/key/首发absence；保原类型/owner/ref，
  不证明其角色、历史或不适用规则，未知用Gap，不以null省略必需知识。
- SpawnAuthorizationExpectation由调用方独立提供：完整GrantQuery Digest、预选OAD
  Ref、原request canonical Digest与原声明来源集合Digest（各可显式Gap）。不从body
  合成缺预期或选择decoder。预期hash只绑定候选字节/来源清单，不能自证权威。
- 原request字段与已解析read scope、basis、proposal/child、actor、parent链逐项联核。
  child target先独立与Grant body的known字段/七bounds比较，再独立与原proposal
  比较；每一对的Gap仅使该对未决，不能掩盖另一对known冲突，不用Grant body重构proposal
  的完整字节；原提案Ref仍精确匹配。body/expectation哪个已给就校其可核部分，
  缺伙伴不盖known错绑。native Ref另与独立basis/read/预期/child source成员联核。
- 所有原声明typed refs（包括child/bounds sources、历史predecessor、named sources和
  cut-only refs）汇总为canonical唯一集合，独立source-set Digest核完整声明清单；
  role/版本/Digest冲突、自引用和future来源同查。cuts独立有序集合或Gap，不要求
  每个历史Ref有active cut，也不能凭cut填缺原source。这里只闭合声明清单，实际
  required/transitive闭包、typed源语义及原cut真实性仍未证。
- 禁止自身current版本、非显式前驱的自身历史、未来child Grant/执行版本及已知
  query/read/basis/expectation等transport wrapper成为原生OAD上游；Grant来源只选
  已有parent链，不把CT169后发GrantQuery/basis Digest反填原生body。proposal仍不
  反含OAD，避免自派生Digest环。原source cut与CT169 read cut不混同。
- 保原Grant读/content/value及CT169读取scope/拒读/未知/noncurrent/gap前置；缺合法
  候选read不能进入新native解析。独立expectation属于caller intent，其元数据先核；
  已报告OAD读取负面或未知可阻止native解析，但不掩盖已给独立预期元数据错绑。
  通过原read前置后，native/expectation的known矛盾先于伙伴缺失。复用已解析
  proposal/basis/read scope，每份新carrier解析一次，不缓存source/current/authority。
- 缺内容/预期、必需Gap、native unresolved均保持未决。完整独立scope/request/来源
  清单匹配且无声明Gap时，native denied仅阻本地候选；authorized匹配仍固定
  unverified/unresolved，继续列真实认证/current/消费顺序证明，无可用或权限标志。

## Non-goals、方案与边界

不实现BP03 producer、签发/封印/身份claim、实际current/source服务或存储，不解释
未选typed源/opaque值语义或证明收缩、clock/use消耗、原predecessor适用性、首发
协议/absence、不适用豁免、Approval-use/Credential、合法handling/当前读取或跨owner
排序。parent/WO/全祖先当前资格、child absence/SpawnDecision和实际spawn CAS仍未证。
原Environment保r29，C2/U2/C3整体及C4–C7/Application不提升。

比较新建授权服务/新框架与已admitted机制：锁定的jsonschema/RFC8785/严格JSON、
Ref/Gap/ValueCandidate/成员与比较helper足够本片shape/canonical/hash/声明比对，
不能替代原owner认证与权威。只加局部native helper，共享request schema，不复制
parser/runner或引package/SDK/共享设施，不加历史兼容别名。

## 白名单、验证与交付

十三路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT170_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、protocol.schema.json、spawn_authorization_read.py、
tests/test_spawn_authorization_read.py、新spawn_authorization_content.py及新
tests/test_spawn_authorization_content.py。七实质主会话独占，接受后冻结，只六状态
收口。原字段/方法保留，旧OAD读全匹配后只更新下一缺内容理由，不注入默认native。
100原输入保持，parent reader/native及原测试、Grant/proposal/value/tool均不改。

按影响链在当前与新43文件无Git/无旧包/Environment导出，实际跑全部新native
测试、原36个OAD read方法及7个既有frontier/default入口；原289中其余246方法按
未变Schema定义/默认无新carrier路径和原字段/输入复用，不声称本次全量重跑。
完整r30/原admitted工具前后核；原31接受负例仅未变17包复用，旧178/320不新跑。
新增closed/required/canonical/NFC/size、原header/Ref/Digest、独立预期与缺伙伴、
Scope/源角色/集合逐字段、source cut/历史分离、cut-only版本fork/self/future、
三outcome/负面未知/读取前置、双向bound Gap、缺proposal语义和once-only反例。
预期request/source清单先由独立fixture输入建立，不由变更body重算作为oracle。
主会话亲核目标、全diff、实际链/断言并补独立probe；100输入/历史STATUS/旧CSV/
C1/原Env、路径/链接/UTF-8/LF/无symlink及Git diff/show --check核验。

精确candidate由权威/架构和语义/实现/测试独立双审，必要finding清零后冻结七实质，
只六状态收口并最终精确复核；非force推当前origin分支，核HEAD/跟踪/FETCH_HEAD/
实际remote相等及0/0，tracked/index净，结束自有命令/SSH，保留原checks。

## 停止、Rollback、偏差与剩余

输入/Scope/owner无据漂移、报告/字节自证原生authority/current/权限、发明OAD
head/key/首发协议、缺项盖known冲突、source/cut/未来child循环混淆、工具漂移或
必要finding未闭即停受影响写入，先更新计划。初次交付后最多两轮集中返修，
不换线程/owner重置，未闭保现场等待所有者。Rollback用新显式提交或独立片，
不改共享历史。当前无范围偏差；真实原来源/typed cut/认证/current/合法消费与
parent/spawn仍为后继，当前含义/输入/风险/计划不依赖Git或临时检查目录唯一保存。

## 验证与待审结果

一轮修正版当前及新43文件无Git/无旧包/Environment导出各83定向实际通过：40个
native方法、原36 OAD read方法和7个既有frontier/default入口；其余246按未变Schema/
无新carrier路径/输入复用，未称329全量重跑。100输入、完整r30/admitted工具前后、
十三路径/链接/编码/Git检查通过。原31接受负例仅未变17包复用，旧178/320不新跑。
主会话亲核全diff、实际链/断言；child/deep一次解析、重hash候选不能覆盖独立
request、独立source-set known冲突不被request Gap遮蔽及修复前后known-pair完整
assess probe通过。精确权威/架构及语义/实现/测试双审均接受，各P1/P2/P3=0/0/0，原P2已闭；
双方未参与修改，全程只读、自有命令结束。

## 第一轮集中修复

独立语义审查发现并由主会话复现P2：只比native child与proposal时，proposal某维
Gap会遮蔽Grant body已知A/native已知B的冲突。先更新计划再修复：将body作为独立
known比较来源，复用同一逐字段/逐维helper分别比body和proposal，不通过一个Gap
早退。补proposal Gap与body Gap两方向的完整assess反例。缺proposal时原read前置
仍阻native解析；不绕过保护读来强行比较。修前81仅对应旧版，本轮全部40 native+
36 OAD read+7旧入口在当前/新无Git各83重验，246未变路径复用；不称329全量。

## 接受与当前剩余

七实质/43受测现字节冻结，只六状态Markdown收口；code/schema/fixture/输入/工具
保持，83+83及246未变路径证据按范围复用，文档变化补文档/Git检查。有限交付
已提交，一轮集中修复已收敛，无未关闭必要finding。最终六状态精确双审、非force
推送与HEAD/跟踪/FETCH_HEAD/实际remote相等及0/0分别核对，不回填Git链。

后继先核原named来源的typed原内容/owner/适用性与独立预期及typed cut，再按原
owner/实际消费边界证明合法当前读取、认证及完整required/transitive闭包；不能
以本片request/source-set hash自证这些事实。OAD first协议/predecessor实际角色、
全维收缩/time-use/approval/Credential、parent/WO/祖先资格、child absence/SpawnDecision/
实际spawn与跨owner顺序仍未证；原Env/r29、C2/U2/C3及更高成熟度保持开放。
当前含义/输入/状态/后继计划不依赖Git或临时检查目录唯一保存。
