# CT173 两商业投影的独立读取与消费范围候选

## 状态、输入与所有权

`accepted / commercial-projection-read-baseline`。所有者延续授权下一有限片的核缺口、独立
计划、实现、验证、独立双审、提交推送与实际远端一致性。主会话唯一writer；只读
取证代理核规范，两名未参与实现者审精确candidate，不再委派。目录/branch/HEAD/
三棵树、STATUS/索引及前片已核，execution baseline仅临时锁于任务上下文；只写
restored、保留原checks。配置启用，沿用implementation_agent gpt-6-sol/xhigh preset
及同配置已确认真实型号元数据不可见限制，未见不符，不改模型/权限/AGENTS。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员/六十有效ADR及独立接受五元组，并遵守C1声明/素材处置。直接依据同包
member00 identity/lineage、member01:21–23、member04:27–59/104–137/179–187/249–284
及完整ADR-BP03-001-R2，特别1376–1383/1456–1467。原Blueprint/C1/机器锁/admitted
工具保持，旧包/Environment不是本片语义输入。

## 缺口、实际可达与有限Scope

CT171/172已核两投影内容/独立预期/原声明cut，尚无其独立read/current知识。只有
本地assess和离线fixture可达；无BA/BP03 source服务或真实消费事务。r30已定BA原
Grant/status与BP03投影分权，要求current projection binding，但未定义projection
head/key/slot或source read服务协议。本片只编码两个角色独立的未发行读取候选：

- 共用CommercialProjectionReadQuery/Candidate两个closed canonical形状，role只选
  commercial_grant或issuer_status，每角色至多一请求/一报告。两角色各自有精确
  requested Ref及自己的request Digest/read cut，不把一份观察当联合原子snapshot。
  输入集合顺序无意义，重复role拒绝，数量/总字节受限，无自动配对或winner。
- scope绑定原GrantQuery Digest、原OAD Ref、完整OAD read scope Digest、原context、
  两个独立预选projection Refs和BA原Grant issuer_source。OAD scope Digest复用
  CT169固定scope算法，含原actor/lineage/WO/root/parent/链/planned child/proposal/
  consumer context/basis，避免再复制一套scope语义；各已给OAD read scope均须相等。
  requested必须等于selections[role]，context完全等于caller GrantQuery.context；
  issuer_source的BA须等于该lineage。query/report不是原投影/OAD的upstream。
- 报告保同一scope、精确query Digest、read_access、reported projection
  current-applicability及显式gaps。read observation cut绑定role/requested/scope Digest
  和独立opaque token，无head/事务key/clock/fence。known current/noncurrent须有
  allowed read与cut；denied/unknown read不能带cut。其它current知识保持unknown/
  unavailable/damaged/conflicting，无隐式winner或BA status枚举。
- 已给请求/报告元数据先与caller/既有OAD read/basis及投影E已知选择联核；同角色
  report与query逐scope/request Digest比较，跨角色selections/issuer_source也逐对比，
  缺伙伴或Gap不能盖known矛盾。query/report各解析一次，复用已解析context，无
  源/current/权限缓存。原native可读后再核原OAD两个source slot，Gap不填。
- 保原Grant、OAD读取/native负面与Gap前置。完整native authorized候选前置之后，
  每角色query/report匹配才使用其观察：reported denied/noncurrent只阻本地候选，
  unknown/current缺口/missing/gaps保持unresolved，且不解析对应受保护body/cut。
  另一角色若allowed/current且scope完整，仍独立解析并核已给body/cut，已知坏字节
  或冲突不能被别角色的缺失/负面遮蔽。caller E及其cut是安全intent，仍可联核。
- allowed/current角色继续CT171/172原内容/独立预期/原声明cut绑定，两路已知carrier
  仍联合核同BA/原Grant/lineage、版本fork。reader scope的issuer_source也逐对比较
  所有已知投影carrier，不靠内容反造caller预期。原parent/OAD负面优先，两个
  projection负面只在完整独立query/report与原native选择范围绑定后阻本地候选。
- 双路reported allowed/current及全部原内容绑定匹配仍保unverified/unresolved与
  原UNPROVEN，无可用/认证/授权标志。投影当前适用性不等于BA issuer-current，
  protected_source_read范围不是实际spawn/effect ordering证明。

## Non-goals、方案与边界

不实现真实source服务/持久化/网络/read permission/handling认证、BA issuer-current
或status payload语义、投影head/key/current slot或首发协议，不借Grant key/cut/heads
或OAD cut替代projection source。原声明cut与新read observation cut各自独立，
不把后发read请求或context反填原投影/OAD内容，避免因果环。完整required/transitive
闭包、其它typed源、bound收缩/time-use/Approval/Credential、parent资格/实际spawn
和C2/U2/C3整体/C4–C7/Application不提升，原Env保r29。

比较既有admitted jsonschema/RFC8785/严格JSON/Ref/Gap/OAD scope helper与新服务/
框架：现有机制足够本片形状/静态绑定，后者不能补原authority并扩大运维/供应链。
只加一个两角色共用reader helper，复用scope/比较而非复制parser/runner/两套读取；
新增schema为独立受控本地资源，registry固定注册原/新两个id，复用原Context/Ref
定义，不从wire选择schema或外取。原共用schema已接近64 KiB，禁止为静态资源扩张
wire预算；原schema完整字节和原wire解析限制保持。
无新依赖、动态codec、兼容别名或注册框架。真实服务protocol须另审适用上游授权。

## 白名单、验证与交付

十六路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT173_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、新commercial_projection_read.schema.json、commercial_grant.py、
spawn_authorization_content.py、新commercial_projection_read.py；tests/下
test_commercial_grant.py、test_spawn_authorization_content.py、新projection_read_fixtures.py、
新test_commercial_projection_read.py。十实质主会话独占，接受后冻结，只六状态收口。
原status/其它reader/schema定义/锁保持；原商业fixture显式装独立正向query/read以
继续验证原内容失败断言，不在production默认补carrier。native原成功frontier仅改
为缺projection read，原读取负面行为保持。

当前及新50文件无Git/无旧包/Environment导出实际跑全部新reader测试和原163方法
（43 status+37 commercial+40 native+36 OAD read+7旧入口）。原409其余246方法按
未变schema/默认无新carrier路径/锁复用，不称全量；r30/admitted工具前后核，31
接受负例仅未变17包复用，旧178/320不新跑。测closed/required/canonical/NFC/size/
角色数量与重复、逐scope/query/OAD/context/selection/issuer_source、独立原source
预期、role错位/跨BA lineage、各角色current/access/cut/gap、缺伙伴known冲突、
负面未知不解析本角色/不盖另一allowed角色坏内容、原声明cut/别owner cut替代、
先后/自依赖/transport、once-only。主会话亲核全diff/链/断言并补独立probe；103
保留输入（含原schema）、历史状态、旧CSV/C1/Env、路径/链接/UTF8/LF/无symlink、Git diff/show
--check均核。精确candidate独立权威/架构与语义/实现/测试双审清finding后冻结十
实质；六状态收口再精确双审，非force推当前origin分支，HEAD/跟踪/FETCH_HEAD/
实际remote相等及0/0、tracked/index净、自有命令/SSH结束，保留原checks。

## 停止、Rollback、偏差与剩余

输入/范围/验证实变先停并更新计划；发明projection head/key协议、误转BA当前权威、
候选cut/label自证合法read/current/权限、Gap或别角色缺失遮known冲突、原upstream
环、工具漂移、必要finding未闭即停受影响后继。首交审后最多两轮集中返修，不换
线程/owner重置，未闭保现场等所有者。Rollback用新显式提交/独立片，不改共享历史。
已记录偏差：原共用schema触及64 KiB限制，新增定义改为独立受控资源，不调整wire
预算或复制基础定义；其余Scope保持。真实源认证/合法当前读取/BA issuer-current/完整闭包/实际消费等
仍开放。当前含义/输入/状态/风险/后继计划不依赖Git或临时checks唯一保存。

## 验证与待审

当前/新50文件无Git各203定向通过（40新read+原163），246未变方法复用，
未称449全量；103保留输入、原schema/原wire预算和完整r30/admitted工具前后保持。
40新read方法与原43status/37commercial/40native/36OAD read及7入口实际通过，
原31接受负例仅未变17包复用，旧178/320不新跑。原schema完整字节不改，新schema
固定本地registry引用原定义，二者各小于64 KiB；wire预算不变。主会话亲核全部
变化/真实链/断言并完整probe：拒读本角色坏payload不解析，另一allowed角色坏
payload仍拒绝，known报告scope错绑不由缺query盖，十carrier各解析一次。十六
路径/链接/编码/Git检查通过，十实质字节冻结；精确权威/架构与语义/实现/测试
双审均接受，各P1/P2/P3=0/0/0，双方未参与实现、全程只读、自有命令结束。

## 接受与后继

有限交付已提交，十实质/50受测字节冻结，只六状态Markdown收口，code/schema/
fixture/输入/工具保持。203+203定向与246未变方法按范围复用，未称449全量重跑；
状态变动补文档/Git检查，无未关闭必要finding，无首交审后集中返修。最终六状态
精确双审、授权非force推送与四ref实等/0/0分别核对，不回填Git链。

后继先核两投影实际读取的Handling/最终授权前置及其独立原认证来源与适用范围；
reported_allowed、原parent-spawn OAD或匹配read cut均不是实际读取权限，不能直接
接真实受保护source服务。真实BP03投影服务/合法current/read、BA issuer-current/
status语义、required/transitive闭包及其它typed源仍待证明；bound收缩/time-use/
Approval/Credential、parent资格/child absence/SpawnDecision/实际spawn及原Env/r29、
C2/U2/C3整体/C4–C7/Application不提升。当前意义/输入/状态/风险/后继计划不依赖
Git或临时checks唯一保存。
