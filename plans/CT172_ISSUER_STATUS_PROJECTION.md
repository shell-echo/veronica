# CT172 issuer status 原生投影与商业 Grant 联核

## 状态、输入与所有权

`accepted / issuer-status-projection-baseline`。所有者授权核缺口、独立计划、实施、验证、
独立双审、提交推送和实际远端一致性。主会话唯一writer，只读取证代理核规范；
两名未参与修改者审精确candidate，不再委派。branch/HEAD/三棵树、STATUS/索引及
前片已核，execution baseline仅临时锁于任务上下文；只写restored、保原checks。
配置启用，沿用implementation_agent gpt-6-sol/xhigh preset与已确认真实型号元数据
不可见限制，未见不符；不改模型/权限/AGENTS。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员/六十有效ADR及独立接受五元组，并遵守C1声明/素材处置。直接依据同包
member00 identity/lineage、member01:21–23、member04:27–59/64/104–137/179–187/
249–284及完整ADR-BP03-001-R2，特别1376–1383。Blueprint/C1/原机器锁/admitted
工具保持，旧包/Environment不定义本片语义。

## 缺口、实际可达范围与Scope

已有OAD原生请求、独立原声明清单与commercial_grant投影静态联核，issuer_status
尚仅是Ref。只有本地assess与离线fixtures可达，真实BA/BP03发行、合法read/current
服务与消费事务不可达。本片选独立status原生投影及与商业投影的联合静态绑定：

- CommercialGrantStatusContent保ExecutionGrantStatusSnapshot原type/BP03 authority/
  version、完整lineage、观察/验证理由和四适用性Ref或Gap；issuer_source精确指向
  与商业投影同一BA原ExecutionGrant identity/revision/payload Digest。另有独立
  status_source，保原BA issuer、原status identity/revision/payload Digest或显式Gap；
  不以Grant source的kind或revision替换status。原status identity的space/namespace
  保留原声明，不固定为r30未定义的外部type，不注册平台类型或选择decoder。
  已知Veronica投影/执行/派生授权或transport类型不能冒充BA原status源。
- CommercialGrantStatusSourceCut绑定独立status projection Ref、lineage、两原source
  和不透明position。OAD issuer_status原cut对应固定profile encoding与此canonical
  cut候选Digest locator；不借商业投影/Grant/read cut或历史清单替代。只有静态
  声明等值，无真实BA/BP03 commit/read/current协议，不发明status head/key/首发。
- CommercialGrantStatusExpectation由caller独立提供GrantQuery Digest、OAD Ref、
  预选status projection Ref、lineage、issuer_source/status_source、四适用性预期和
  原cut或Gap。原status源与投影/请求/cut Digest分离，预期在候选扰动前固定，不从
  body补齐、不由内容选codec；post-Grant字段不进原upstream。
- 在同一commercial helper内复用schema/比较/Ref/cut/Gap/来源守卫，仅用明确有限
  profile区分两个独立source slot/kind/encoding与status额外字段，不复制parser、
  runner或第二套生产者。每carrier解析一次，无源/current/权限缓存。
- 两份E元数据先核query/OAD及彼此已知issuer/source/lineage与原source版本冲突，
  不因OAD读取缺失或native Gap省略caller intent的独立联核；原native可读后分别
  核各自OAD原slot/lineage。原Grant/
  OAD读取/native scope与独立request/inventory前置保持，native缺失/Gap/denied/
  unresolved不解析新body/cut；这些离线候选并不证明商业或status源的合法read。
- 原native完整authorized候选前置之后，两个profile中每份已给body/cut/E分别核
  known关系，再报告缺伙伴。status不以commercial内容缺失为由跳过已给候选；
  两profile所有已知carrier逐对比较lineage/issuer_source，某body或cut/E字段Gap
  不盖另一对known矛盾。status_source的known原issuer/identity/revision/payload
  逐对比，Gap不填，原BA源同version不能有两Digest。
- 同版本fork、自投影任意历史/当前、后发Grant/OAD/执行或已知transport上游拒绝；
  两profile适用性Ref与原OAD声明清单联合核冲突，已知原owner不因标签迁移。
  缺内容/cut/E或必需Gap具名unresolved；原commercial缺口保优先但不盖status
  known冲突，双路完整匹配仍unverified/unresolved并保原UNPROVEN，无权限标志。

## Non-goals、候选方案与边界

不解释原BA status payload/状态枚举、不以admission或OAD outcome当status、不证明
真实issuer-current或撤销/过期/替代状态。protected integrity分支、BA事实认证、
projection发行/current、namespace注册、真实cut/源read/消费ordering、完整required/
transitive闭包与其它named typed源另证。商业bound语义/全维收缩/time-use/Approval/
Credential、parent资格/实际spawn及C2/U2/C3整体/C4–C7/Application不提升，原Env保r29。

已比较现有admitted jsonschema/RFC8785/严格JSON/Ref/Gap/helper与新框架/授权服务：
现有机制可完成本片静态绑定，新服务不能补原authority且扩大依赖/运维边界。
复用单helper和shared schema，固定两个profile，无通用可注册插件/动态codec、
新package/SDK/兼容别名或第二writer。原公开codec与候选字段保留必要行为。

## 白名单、验证与交付

十三路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT172_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、protocol.schema.json、commercial_grant.py、
spawn_authorization_content.py、tests/test_commercial_grant.py、新tests/test_issuer_status.py。
七实质主会话独占，接受后冻结，只六状态收口。旧schema定义/fixtures/其它reader与
原native测试保持；原商业成功frontier改缺status内容，无默认carrier或旧兼容别名。

当前和新46文件无Git/无旧包/Environment导出，实际跑全部新status方法、原37商业/
40 native/36 OAD read及7旧frontier/default方法。原366中246未变路径按未变schema/
默认无新输入/输入锁复用，不称全量；完整r30和admitted工具前后核，31接受负例仅
未变17包复用，旧178/320不新跑。测closed/required/canonical/NFC/size、BP03原header/
BA原source、status与Grant source各版本/Digest区分、独立预期、4适用性、原cut配对/
错profile/读cut替代、缺伙伴/双向Gap与known矛盾、两profile各carrier关系、fork/
self/future/transport、读取/native负面不解析和once-only。主会话亲核全diff/链/断言
并做独立probe；103原输入、历史状态、旧CSV/C1/Env、路径/链接/UTF8/LF/无symlink/
Git diff/show --check核。精确candidate权威/架构与语义/实现/测试独立双审，finding
清零后冻结七实质，六状态收口再精确双审；非force推当前origin分支，四ref实等/
0/0、tracked/index净、自有命令/SSH结束、保留checks。

## 停止、Rollback、偏差与剩余

输入/范围/验证实变先停并更新计划；误用BA authority、source角色互换、Gap掩known
矛盾、用静态cut/源Digest自证current/合法read/权限、发明状态/head协议、未来环、
工具漂移或必要finding未闭即停受影响写入。初交审后最多两轮集中返修，不换
线程/owner重置；未闭保现场等待所有者。Rollback用新显式提交/独立片，不改共享
历史。当前无范围偏差；profile为有限候选编码，真实源认证/当前性/闭包/消费等未证。
当前含义/输入/状态/风险/后继计划不依赖Git或临时checks唯一保存。

## 验证与待审

当前/新46文件无Git各163定向通过（43 status+37 commercial+40 native+36 OAD read+7旧入口），
246未变方法复用，未称409全量；103保留输入/完整r30/admitted工具前后保持。
43新status、原37商业/40 native/36 OAD read及7入口实际均通过。原31接受负例仅
未变17包复用，旧178/320不新跑；原schema定义保持。主会话亲核全部变化/真实链/
断言，独立完整assess probe证status重hash不能覆盖独立原source payload、六source
carrier各解析一次；独立E对已知关系在read缺失/native Gap时也检查，反例先复现
再修复并回归。路径/链接/编码/Git检查通过。七实质停止修改，精确权威/架构与
语义/实现/测试双审均接受，各P1/P2/P3=0/0/0。双方未参与修改、全程只读，自有命令结束。

## 接受与后继

有限交付已提交，七实质/46受测字节冻结，只六状态Markdown收口，code/schema/
fixture/输入/工具保持。163+163定向与246未变方法按范围复用，未称409全量重跑；
状态变化补文档/Git检查。无未关闭必要finding，无首交审后集中返修；最终六状态
精确双审与授权非force推送/四ref实等及0/0分别核对，不回填Git链。

后继先核两商业投影的独立原owner current/read知识与scope/合法消费边界；r30尚无
其完整source服务协议，不将Grant current slot或OAD read cut移作projection current。
原BA status type/payload语义、issuer-current认证、真实cut/消费ordering与完整required/
transitive闭包仍待证明。其它named typed源、bound收缩/time-use/Approval/Credential、
parent资格/child absence/SpawnDecision/实际spawn及原Env/r29、C2/U2/C3整体/C4–C7/
Application仍开放。当前意义/输入/状态/风险/计划不依赖Git或临时checks唯一保存。
