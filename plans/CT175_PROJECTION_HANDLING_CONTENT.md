# CT175 两投影的原生 Handling 声明内容

## 状态、输入与所有权

`accepted / projection-handling-content-baseline`。主会话唯一 writer；所有者已授权有限实施、
验证、独立双审、提交推送和远端实核。已核 restored 目录、branch/HEAD、三棵树、
STATUS/索引与前片；execution baseline 临时锁于任务上下文，保留原 checks。
独立取证/双审只读、不再委派。agents 启用、无显式 multi_agent 关闭；沿用已确认的
implementation_agent gpt-6-sol/xhigh preset，实际型号 metadata 不可见的同配置限制，
未观察不符，不改模型/权限/AGENTS。

唯一权威是 [C1 完整 accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md) 的
十五成员/六十有效 ADR 与独立接受五元组。直接依据同包 member00:121–129/01 身份和 owner，
member06:9–102 与完整 ADR-BP03R2-001-R1，member04:104–137/191–200/246–284 与
ADR-BP03-001-R2。旧 r29 Environment/candidate 仅作可达性导航，不迁移其含义。

## 核定缺口、实际可达与 Scope

现有 CT174 仅有 caller access basis、两角色独立 read observation 与原 spawn OAD
内容；无原 Handling、classification/predicate policy/current reader 或最终 read OAD
原内容/合法读取服务。r30 已明确 Handling owner、必需字段与三 outcome，但没有给
此处 Handling 的首发 absence/current slot 或认证协议；不能移用 DCD 的首发规则。

本片只消费两投影的**已声明**原生 Handling 候选及独立预期，核离线一致性，不证明
真实完整分类、适用谓词、allowed/current 或合法读取：

- 新 ProjectionHandlingContent 保 DataHandlingDecision/Data Handling Authority、精确
  versioned identity、request、allowed/denied/unresolved 与 reason。canonical 全内容
  bytes 的 Digest 形成外部 Ref，不在 body 放自身 Digest。request 保 actor/完整 lineage、
  read/action/purpose、destination/environment、native JCS representation、原 policy、
  idempotency identity 与精确 expected-current predecessor 或 Gap；不造首发 absence。
- coverage 覆盖一或两种原投影 source/representation，每项保完整**声明**有序 DCD Ref
  序列及绑定 DataClassRef 输出，均可显式 Gap。拒绝重复、错 owner/type/source 和已知
  顺序/输出冲突；不按 JSON/Ref 排序冒充原 policy 的顺序。DataClassRef 保 governed-open
  原身份 tuple（可无 revision，versioned 时显式给 revision），不要求 class 的 type/
  authority/payload Digest，不混作不可变 Source fact。原 space/namespace 未被本片
  认作已注册；accepted registry 的解析证据仍未选、未证，未知不能供真实 allowed。
  不造 full/redacted 等 class 枚举。真实完整性仍未证明。
- 四类 privacy/lifecycle/export/content-safety 谓词各自声明 required/inapplicable 与原
  适用规则 Ref、原来源序列或 Gap。required 不接受空列表；inapplicable 必须显式原规则
  与空来源，规则未知仍 Gap/unresolved，绝不由空列表自动豁免。没有这些原生谓词内容，
  不能证明其分类依赖与完整序列相同。下游 read OAD/派生 Grant/transport 不作上游。
- 同一 exact 分类决定 Ref 的已声明输出跨 coverage/role/预期/内容必须一致；保留全部
  已给 known 对比，不能由首项 Gap 遮住另两份 known 输出冲突。
- ProjectionHandlingExpectation 每 role 至多一份，caller 独立固定 read-query Digest、
  Handling Ref 与完整 request 预期。已给 intent 在原 read/native 缺伙伴时仍核 query/
  actor/purpose、basis 的 Handling/source/各已知 access 维；递归逐维 known 比较，Gap
  不填另一载体，也不盖其他冲突。原 policy/idempotency/predecessor/coverage/分类顺序/
  输出/谓词按独立预期核对，保未证语义。
- assess 增加 role->canonical bytes 的 projection_handling_contents（空或 None 表缺）及
  有界两份 projection_handling_expectations；不按目录发现。内容只在原 Grant/native
  OAD/read/basis 的 guards 完整后解析；缺内容/预期/必需知识，停本 role 投影正文/cut。
  另一完整 role 仍验已给坏内容。同一 Handling Ref 可覆盖两 role，瞬时按 exact raw
  bytes 复用一次 decode，必须同一内容且 coverage 覆盖各自 source；无长期 current cache。
- 完整且 declared allowed 仅继续 caller 已给投影离线字节一致性，结果仍原 unverified/
  unresolved 与七 UNPROVEN。declared denied 只保守阻本地候选，unresolved 不通过。
  原 Handling/current/认证/registry/policy/谓词、read OAD 内容/当前合法读取与动作边界
  ordering 均未实现，不 fetch/释放真实内容，不把 query/basis/hash 反填原 Handling 上游。

## Non-goals 与方案比较

不做 classification/predicate producer、registry/policy 解释、真实 required/transitive
闭包、Handling 首发协议/服务/认证/current、原生最终 read OAD、实际权限/源读取、
time/use/Approval/Credential 或 parent/spawn；原 Env/r29、C2/U2/C3 整体和 C4–C7/
Application 不提升。完整 read OAD 要消费原 Handling，不能倒向原 Handling 上游。

现有 admitted jsonschema/RFC8785、严格 JSON/Ref/Gap、固定两资源 registry、既有
source 比较和两角色 reader 足够静态绑定；新框架/服务不能提供缺失原 authority，反会
扩大部署/供应链。本片加局部 Handling helper 和独立 owned reader schema 定义，复用
原 parser/Ref/原 context；不增依赖、动态 schema、原 schema/wire 预算或兼容别名，
不复制旧 Environment。项目未上线，直接收紧当前有限 profile。

## 白名单、验证与交付

十五路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CT175_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；spec/contract/source_inputs/
capability_grant/下 README.md、grant_read.py、
commercial_projection_read.schema.json、spawn_authorization_content.py、新 projection_handling.py；
tests/下 projection_read_fixtures.py、test_commercial_grant.py、新 test_projection_handling.py、
test_projection_read_access.py。九实质、六状态；main 独占，双审后冻结实质再收状态。

当前和新无 Git/无旧包/Environment 的完整必要导出跑新 Handling 测试及原 242 定向
方法；原 488 的其余 246 未变方法按默认无新 carrier 路径/定义/锁复用，不称全量。
针对 closed/required/canonical/NFC/size/role 集合、精确 bytes/Ref/scope/query、分类
顺序/输出/覆盖、谓词规则与缺项、policy/前驱/自循环、缺伙伴 known 冲突、每 role
guard/另一完整 role 坏内容、共享 Handling 与 once-only/无缓存补测。主会话亲核全
diff/关键链/断言并做独立 probe；107 原保护输入、原 schema/旧 Env/r29/旧 CSV/C1/
完整 r30/admitted 工具前后核验。原31接受负例仅按未变包复用，旧178/320要求不新跑。
路径/链接/UTF8/LF/无 symlink、diff/show --check 与精确候选独立权威/架构及语义/
实现/测试双审，清 finding 后冻结九实质，仅六状态收口再精确双审。授权非 force
推当前 origin 分支，核四 ref 实等/0/0、tracked/index 净、自有命令及 SSH 结束。

## 停止、Rollback、偏差及剩余风险

范围/输入/验证实变先停并改计划；把候选/独立声明冒充原事实、空来源豁免、Gap
盖 known 错绑、policy 排序自造、Handling 首发规则自造、下游自证/工具漂移/必要
finding 未闭，停止受影响后继。首交审后最多两轮集中返修，不换线程或 owner 清零。
Rollback 用新显式提交或独立片，不重写共享历史。当前无偏差；完整真实分类/谓词/
认证/Handling/read OAD/current/源服务和父资格/spawn 仍开放。当前含义、输入、状态、
风险与后继不依赖 Git 或临时 checks 独有信息。

## 已执行验证与审查状态

一轮集中修正将class输出改为member00身份tuple/可选revision，不要求class的
source authority/payload Digest；DCD仍保原事实Ref/owner/version/Digest。未知registry
解析证据未选未证，不据此供真实allowed。合法identity-only/显式identity version
的两正例修前无法编码，修后通过；原错误Source fact形状和额外class事实字段拒绝。
当前和新53文件无Git副本各291定向通过：49新Handling、39 access、40 read、43
status、37 commercial、40 native、36 OAD read、7旧入口；共发现537，另外246未变
方法按定义/默认无新carrier路径/锁复用，未称最终537全量重跑。107保护输入、
旧Env/r29/CSV/C1、完整r30接受包和admitted工具前后保持；原31接受负例只按未变
包复用，旧178与CT161的320要求未新跑。主会话亲核全diff/关键链/断言；同DCD
输出跨coverage/role冲突、首Gap盖另两known输出、共享Handling预期冲突及无关
native Gap盖source fork已先复现再修正并纳用例。独立probe确认原guard/缺Handling
守投影、另一role坏内容仍拒、共享decode一次及不升级权限。原schema字节/reader
既有定义、路径/链接/UTF8/LF/无symlink/diff检查通过；修正版本精确权威/架构及语义/实现/测试双审各P1/P2/P3=0/0/0，原P2
已闭，集中返修共一轮。reviewer未参与实现、全程只读、自有命令均结束。九实质
冻结，只六状态页收口；最终状态精确复核和授权非force推送/四ref相等/0/0/三棵树/
自有命令与SSH结束分别核对。

## 当前结论与后继边界

接受有限原生Handling声明/独立预期消费。class身份修正已纳本片Scope，其余无
范围偏差；真实registry解析、原分类/适用谓词/policy、Handling发行/认证/current/
完整来源闭包仍未证。下一独立片先核最终read OAD原生operation/target/精确
Handling绑定及独立合法当前读取的原owner输入和可达consumer，划定有限实现。
任何原来源或current/认证证据缺失继续unresolved，不把此离线preflight接真实
source服务。父资格/spawn、原Env/r29及C2/U2/C3整体与更高成熟度保持开放。
