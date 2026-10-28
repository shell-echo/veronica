# CT176 单一投影 read OAD 原生声明内容

## 状态、输入与所有权

`accepted / projection-read-authorization-content-baseline`。所有者授权核缺口、独立有限计划、
实现、验证、独立双审、提交推送及远端实核。已核 restored 目录、branch/HEAD、三棵
树、STATUS/索引及前片；execution baseline 临时锁于可见任务上下文，保留原 checks。
主会话唯一 writer，取证及两名独立 reviewer 只读、不再委派。agents 已启用，未见
显式 multi_agent 关闭；沿用 implementation_agent gpt-6-sol/xhigh preset 和同配置已
确认真实型号 metadata 不可见限制，未见不符，不改配置/权限/AGENTS。

唯一架构权威为 [C1 完整 accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员/六十有效 ADR 和独立接受五元组。直接依据同包 member00:121–163 身份/
actor，member01 owner，member04:94–137/191–200/246–284 及完整 ADR-BP03-001-R2，
member06:69–102 与完整 ADR-BP03R2-001-R1。旧 r29 Environment 只作导航，不成语义来源。

## 缺口、可达范围与有限 Scope

CT175 只有原生 Handling **声明**/独立预期与 CT174 两角色 read/basis；最终 read OAD
仍只一 Ref。r30 明确 BP03 独家 OAD、一个 exact operation/target、三 outcome 及
current allowed Handling -> 最终 OAD -> executor 单向；但 OAD 自身 head/key/current
slot/认证 reader/源服务协议未定义。Grant key/cut/ancestor heads 只属于两级 Grant，
不能借作 OAD 协议。真实合法当前读取目前不可证明。本片选原生内容静态消费，
不新增 current/read service、head/key 或正面权限证明：

- 新 ProjectionReadAuthorizationContent 为 BP03 OperationAuthorizationDecision 的
  canonical 原生候选，保 versioned identity、request、authorized/denied/unresolved、
  reason。外部 Ref Digest 从完整 bytes 算，不在 body 放自身 Digest。request 绑定
  read operation、单一原投影 source target、actor/完整 lineage、purpose、表示、
  destination/environment、精确 Handling Ref 或 Gap、原 side-effect boundary。
- 本有限 profile 只描述现存 WorkOrder/parent AgentRun 下读取。request 显式绑定
  原 WorkOrder/parent 身份及现存 parent Grant 链或 Gap；按外层声明/原 parent OAD
  read 联核，future child Grant/实例不作自身读取上游。链的真实 current、范围收缩
  或 actor 适用性仍未证，不据 parent 链/proposal/spawn OAD 得读权限。
- 原 actor source、Port/Profile、lifecycle/policy/authorization inputs、source cut、
  time/use、idempotency、原 operation request payload Digest 和 expected-current
  predecessor 都显式带 Ref/值或 Gap；缺维度不作 wildcard。time/use 复用固定原
  TimeWindow/UseLimit codec 与 ValueCandidate 源声明，source_encoding 不选择 parser，
  不验证实际 clock/counter/范围收缩。原 source cut 与 post-Grant read observation cut
  分开；原 payload Digest 不从后续 query/basis 构造。首发 absence/OAD key 不选。
- ProjectionReadAuthorizationExpectation 每 role 至多一份，caller 独立固定 read-query
  Digest、最终 OAD Ref 和完整 request。原生 request 不含 role、query/basis hash 或
  future child Grant。原 Handling、最终 read OAD 和 parent spawn OAD 各自 owner/
  Ref 保留；read OAD 不能等于原 spawn OAD，同版本不同 Digest 拒绝。
- 已给预期先核 query/context/known source/basis/Handling 及现存 parent 范围；逐维
  known 比较，Gap 不填也不盖另一冲突。原 parent native OAD 可达时再核已知原
  selections/cuts/source inventory，不能由无关 native Gap 掩盖 fork。已给同 OAD Ref
  的两个完整 single-target 预期不得互相矛盾。
  已给投影 original-cut 独立预期同属安全metadata，codec/locator与parent原声明的
  known矛盾在新增前置Gap之前拒绝；不借缺read OAD内容遮盖既有已知冲突。
- assess 增加两 role->canonical bytes 的 projection_read_authorization_contents 与
  有界 projection_read_authorization_expectations。原 Grant/parent OAD/read/basis/
  Handling guards 完整后才解析本 role read OAD；缺内容/独立预期/必需知识或声明
  unresolved 阻本 role 投影 body/cut，另一完整 role 仍核已给坏内容。declared denied
  只保守阻本地候选。完整 declared authorized 仅继续 caller 已给离线字节一致性，
  仍原 unverified/unresolved 和七 UNPROVEN，不发行/认证/授权/fetch/释放真实内容。
- 同 Ref 在 basis 层不全局判非法，也不发明 batch read 或复合 target 权限。没有
  native 内容的共享声明保持 unresolved；此 single-target profile 已给内容若指向
  一源却拿来消费另一源，则 exact target 冲突拒绝。每载体一次 decode，同 exact
  bytes 瞬时复用、无长期 current cache；原 Handling 可继续共享覆盖两源。

## Non-goals 与方案比较

不做最终 OAD 发行/真实源认证/合法 current reader/动作边界 ordering，不选择服务
协议、head/key/首发 absence、batch target、不将未证 policy/applicability 变为已知
不适用。不做原 operation payload/Port/Profile/lifecycle/policy/clock/use 的真实来源
闭包、Grant 收缩、真实 Handling registry/分类/谓词/current、源服务或 parent/spawn。
原 Env/r29、C2/U2/C3 整体和 C4–C7/Application 不提升。

现有 admitted jsonschema/RFC8785、严格 JSON/Ref/Gap、固定两资源 registry、两 role
parser、Handling 递归比较及原 time/use codec 已够静态声明绑定。新框架/服务不能补
原 authority，反增部署/供应链。本片加 read OAD 局部 helper/owned schema 定义，
复用原工具和比较，不增依赖/动态 codec/兼容别名/原 schema 或 wire 预算，不复制旧
Environment，也不把其 current 协议改标 r30。未上线 profile 直接收紧。

## 白名单、验证与交付

十六路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT176_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下 README.md、grant_read.py、commercial_projection_read.schema.json、
spawn_authorization_content.py、新 projection_read_authorization.py；tests/下
projection_read_fixtures.py、test_commercial_grant.py、test_projection_read_access.py、
test_projection_handling.py、新 test_projection_read_authorization.py。十实质/六状态，
唯一 main writer；双审通过后冻结十实质、只六状态收口。原 Handling helper/所有
其它 reader/原 schema/locks/tools 和 Blueprint/C1 保持；fixture 显式选择独立原生
OAD 与预期，生产不从 body 合成预期。原测试仅同步新 fixture 或去额外 carrier
以独立保持原 guard 的精确断言，不弱化现有安全/业务要求。
CG-only fixture 的 status 原 cut 尚未选 typed codec，现更早停为 read OAD required-input
gap，仍 unverified/unresolved；真实 status 内容缺失不被补齐。fixture 仅按完整独立
选择/父范围/query Digest 键控静态模板并深拷贝，避免重复构造；验证结果和生产
current 知识不缓存，实际 assess 仍逐次解析校验。

当前/新无 Git、无旧包/Environment 完整必要导出跑新 OAD 测试与原291定向方法；
原537其余246未变方法按原定义/默认无新 carrier 路径/锁复用，不称全量。验证
closed/required/canonical/NFC/size/role 集合、完整 known request/Ref/Digest/query/
actor/lineage/operation/target/Handling/parent/cut/time-use、前驱及 self/future 环、
Gap/缺伙伴不盖 known 矛盾、guard/另一完整 role 坏内容/负面、共享边界/once-only/
无缓存。主会话亲核全 diff/链/断言并独立 probe；108保护输入、旧CSV/Env/r29/C1、
原 schema、完整 r30/admitted 工具前后核验。原31接受负例只复用未变包，旧178/
CT161的320要求不新跑。路径/链接/UTF8/LF/无 symlink、diff/show --check 与精确
candidate 权威/架构及语义/实现/测试独立双审，finding 清后实质冻结、六状态收口
再精确双审。授权非 force 推当前 origin 分支，四 ref 实等/0/0、tracked/index 净、
自有命令及 SSH 结束，原 checks 保留。

## 停止、Rollback、偏差和剩余风险

输入/范围/验证实变先停并更新计划；以 parent/future Grant/proposal 自证读权限、
将声明/bare Ref/reported current/结构验证升级真实授权、搬 Grant key/head/absence、
用 read query hash 反填原 OAD、Gap 盖 known 冲突、双审 finding 未闭或工具/源漂移，
停止受影响后继。首交审后最多两轮集中返修，不换线程/owner 清零。Rollback 用新
显式提交/独立片，不改共享历史。当前无偏差；独立合法当前读取、原 source/policy/
Handling/最终 OAD 认证和 current/完整闭包/ordering 仍未证。当前含义/状态/输入/
风险/后继不依赖 Git 或临时 checks 唯一保存。

## 已执行验证与审查状态

当前及新55文件无Git副本各346定向测试通过：55新read OAD、49 Handling、39 access、
40 projection read、43 status、37 commercial、40 native、36 OAD read、7旧入口。共
发现592，246未变方法按定义/默认无新carrier路径/锁复用，未称最终592全量重跑。
108保护输入、原schema/reader既有定义、旧Env/r29/CSV/C1、完整r30及admitted工具
前后保持。原31接受负例仅复用未变包；旧178与CT161的320要求未新跑。
主会话亲核全diff/关键链/测试断言，142合并debug及8项原cut补测通过；补原cut
安全metadata与parent声明codec/locator联核，保证新OAD Gap不遮住已知冲突，原
missing/null语义及旧错误owner前缀保留。独立probe确认缺OAD/Handling守原生及
投影parser、原cut错绑在缺E时仍拒、另一role坏内容不被缺项盖、新载体各解一次、
fixture模板深拷贝/完整输入键及完整声明仍七UNPROVEN。路径/链接/UTF8/LF/无
symlink/diff检查通过。精确实质权威/架构与语义/实现/测试两位未参与修改者
独立审查各P1/P2/P3=0/0/0，无必要finding，无集中返修。十实质冻结，只六状态
收口；最终状态精确复核与授权Git交付分别核对，不由Repository验证升级平台结论。
后继先核最终read OAD自身独立来源读取、reported current知识及原owner边界的可达
范围，另建有限计划；不预选OAD head/key/current服务或承诺真实合法读取。
