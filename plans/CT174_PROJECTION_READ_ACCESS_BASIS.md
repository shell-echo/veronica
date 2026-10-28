# CT174 两投影读取的独立 access basis

## 状态、权威输入与所有权

`accepted / projection-read-access-basis-baseline`。所有者授权核缺口、独立计划、实施、验证、
独立双审、提交推送及实际远端一致性。主会话唯一writer；只读取证代理核规范，
两名未参与修改者审精确candidate，不再委派。目录/branch/HEAD/三棵树、STATUS/
索引及前片已核，execution baseline仅临时锁于任务上下文；只写restored、保原
checks。配置启用，沿用implementation_agent gpt-6-sol/xhigh preset及同配置已确认
真实型号元数据不可见限制，未见不符，不改模型/权限/AGENTS。

唯一架构输入为[C1完整accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员/六十有效ADR及独立接受五元组，并遵守C1声明/素材处置。直接依据同包
member00 identity/lineage、member01 owner、member04:104–137/191–200/246–284及完整
ADR-BP03-001-R2；member06:9–34/69–101与完整ADR-BP03R2-001-R1，特别1964–1996。
Blueprint/C1/原schema/锁/admitted工具保持。旧r29 Environment Handling/Auth实现
仅作可达性导航，不成为r30意义或本片依赖。

## 缺口、实际可达与有限Scope

CT173只有两角色独立query/report及read observation cut，无真实Handling/read OAD
内容、认证或current服务。r30明确分类/适用privacy/lifecycle/export/content-safety
-> Data Handling Authority -> BP03独立最终read OAD -> executor，并在动作边界
复核；父spawn OAD与reported_allowed不供read权限。完整Handling内容涉及原分类
顺序/输出与各owner当前谓词，超出本片。本片选独立caller intent与解析前预检：

- 在两角色read-query/report scope增加access：action=read、有限完整native JCS
  representation、原destination与environment Ref或Gap；这些字段纳入同role scope/
  request Digest/read cut，不能借旧报告换目的地/环境或表示。actor/lineage、phase、
  purpose和source继续来自原context/requested。两角色可选不同destination/env。
  environment不强制为BP05 Assessment Environment，destination也不以DataScope代替。
- ProjectionReadAccessBasis每角色至多一份，绑定精确read-query Digest、role、source
  Ref、原actor/lineage、protected_source_read phase、action/purpose/representation、
  destination/environment、精确DataHandlingDecision Ref和独立最终read OAD Ref或
  Gap；reader/handling_issuer/authorization_issuer/source_issuer四类独立认证来源
  Ref或Gap分别声明。不使用authenticated=true或身份标签作认证，不从body补预期。
- Handling Ref保Data Handling Authority/type/version；read OAD保BP03原type/version，
  必须不同于本次parent-spawn OAD精确Ref，同版本异Digest冲突拒绝。不据不同Ref
  就声称其operation/target/current正确；这些须后继原生内容证明。两角色不强制
  不同Handling/OAD身份，不发明未授权的唯一性或head/key规则。
- 已给basis在read缺伙伴/原native不可读时也核caller actor/phase/purpose、已知query/
  report Digest/selection/access、原spawn OAD区别。各access维逐对known比较，某Gap
  不盖另一known冲突；Query或Basis的未知不互补。跨角色全部typed refs联合核
  同版本fork，独立认证来源不能是自身源投影、Handling/read OAD、派生Grant、未来
  execution或transport wrapper。未选原source类型仅保声明，不伪造认证Fact kind。
- 原Grant/OAD/native与CT173按role读取守卫保持。完整read scope前置下reported
  denied/noncurrent只保守阻本地候选；query destination/env Gap不具完整消费范围，
  先unresolved。reported allowed/current后缺basis或任一必需来源/Ref/适用性Gap，
  停本role payload/cut解析；另一完整角色仍核已给坏内容，不能由缺伙伴盖known错绑。
- 完整basis只允许继续**已由caller提供的离线候选字节**一致性核对，仍保固定
  unverified/unresolved与原UNPROVEN。没有Handling/read OAD内容/current/认证证据
  或真实权限结果；不得据本片fetch、释放或消费真实受保护source。basis/query
  Digest是post-Grant检查范围，不能反填原Handling/OAD payload或形成future child
  Grant/待读内容作为其自身授权上游的环。

## Non-goals、方案与边界

不做Handling原生内容/分类序列/政策与四类适用当前谓词、不解释或认证read OAD
原生内容、不选认证/签名/密钥或source服务协议、不造DataScope通用类型、actual
read permission/handling/issuer-current、head/key/新authority或真实消费事务。
Conversation/Memory privacy或export专属决定不无条件套到projection read。完整
required/transitive闭包、其它typed源、bound收缩/time-use/Approval/Credential、
parent资格/实际spawn及C2/U2/C3整体/C4–C7/Application保持开放，原Env保r29。

比较现有admitted jsonschema/RFC8785/严格JSON/Ref/Gap/固定两role reader helper与
新服务/框架：前者足够本片静态消费范围和独立预期校验，后者不能补真实authority
且扩大部署/供应链。只扩同一reader及其独立owned schema，复用集合/Ref/比较和
原context；原大schema保持字节，wire预算不扩。无新依赖、动态codec、兼容别名、
第二writer或复制旧Environment。未发行profile直接收紧当前scope，不维护历史wire。

## 白名单、验证与交付

十五路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT174_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下README.md、grant_read.py、commercial_projection_read.py、
commercial_projection_read.schema.json、spawn_authorization_content.py；tests/下
projection_read_fixtures.py、test_commercial_grant.py、test_commercial_projection_read.py、
新test_projection_read_access.py。九实质主会话独占，接受后冻结，只六状态收口。
原商业/状态内容helper、原native/status测试与其它reader/原schema/锁保持；fixture
显式装独立basis并将access纳scope，production不自动构造或填补新前置。

当前与新51文件无Git/无旧包/Environment导出实际跑全部新basis测试和原203方法
（40 read+43 status+37 commercial+40 native+36 OAD read+7入口）。原449其余246
未变方法按原定义/默认无新carrier路径/锁复用，不称全量；完整r30/admitted工具
前后核，31接受负例仅未变17包复用，旧178/320不新跑。测closed/required/canonical/
NFC/size/集合角色重复、精确query/source/actor/phase/action/purpose/representation/
destination/environment、Handling/read OAD owner/version/与父OAD区分、独立认证
来源/各Gap/跨source fork/循环、缺伙伴known错绑、负面和缺basis守本role解析/
另一完整role坏内容仍拒、once-only/无current缓存。主会话亲核全diff/链/断言并补
独立probe；105保留输入、历史状态、旧CSV/C1/Env、路径/链接/UTF8/LF/无symlink/
Git diff/show --check核。精确candidate权威/架构与语义/实现/测试独立双审清finding
后冻结九实质，六状态收口再精确双审；授权非force推当前origin分支，四ref实等/
0/0、tracked/index净、自有命令/SSH结束，保留原checks。

## 停止、Rollback、偏差与剩余

输入/范围/验证实变先停并更新计划；intent/Ref/label自证权限、用父spawn OAD或
reported_allowed替代read授权/认证、Gap掩known冲突、source认证自循环、移植旧
Environment权威/发明DataScope或新owner、工具漂移或必要finding未闭即停受影响
后继。首交审后最多两轮集中返修，不换线程/owner重置，未闭保现场等所有者。
Rollback用新显式提交/独立片，不改共享历史。当前无范围偏差；真实Handling/
read OAD/认证/current/source服务/完整闭包及消费仍未证。当前意义/输入/状态/
风险/后继计划不依赖Git或临时checks唯一保存。

## 已执行验证与审查状态

当前和新51文件无Git副本各242定向测试通过：39新access、40 read、43 status、37
commercial、40 native、36 OAD read、7旧入口；共发现488，另外246未变方法复用，
未称最终488全量重跑。105保护输入、旧Env/r29/CSV/C1、完整r30接受包与admitted
工具前后保持，原31接受负例仅按未变包复用，旧178与CT161的320要求未新跑。
主会话亲核全部diff、关键链和断言；另行probe确认缺basis不解受保护payload、父
spawn OAD替代拒绝、缺一role仍拒另一完整role坏内容、12 carrier各一次解码及
完整basis不升级认证/权限。路径/链接/UTF8/LF/无symlink和diff检查通过；精确实质
双审各P1/P2/P3=0/0/0，无集中返修。两reviewer未参与实现，全程只读、自有命令
均结束。九实质已冻结、只六状态页收口；最终状态另作精确双审，实际非force
推送/四ref相等与0/0/三棵树/自有命令及SSH结束分别核对。

## 当前结论与后继边界

接受本片有限caller access-basis预检。无范围偏差；未发行历史wire不保兼容别名，
不新增依赖/重复认证服务。下一独立片先核原DataHandlingDecision的完整分类顺序/
输出、原政策及四类适用当前谓词的内容和来源预期，界定是否足够落原生内容消费；
最终read OAD的原operation/target/Handling绑定及其合法当前读取另核。没有原生
内容或current/认证证据时继续保Gap/unresolved；不把现有basis接入真实受保护
source服务。BA issuer-current、完整来源闭包、parent资格/spawn及C2/U2/C3整体和
更高成熟度仍未证明。
