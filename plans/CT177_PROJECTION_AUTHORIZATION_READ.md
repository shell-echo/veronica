# CT177 最终 read OAD 自身独立读取知识

## 状态、输入与所有权

`accepted / projection-authorization-read-baseline`。所有者明确授权核缺口、有限计划、实现、
验证、独立双审、提交推送和实际远端核验。restored 现场 branch/HEAD 与三棵树已核，
execution baseline 临时锁于任务上下文；原 checks 保留。主会话唯一 writer，原取证
代理只读，两名未参与修改者独立复核精确候选，不再委派。agents=true，未见显式
multi_agent 关闭；implementation_agent 沿用 gpt-6-sol/xhigh preset，真实模型 metadata
不可见沿用已接受观测限制，未见配置不符，不修改模型、权限或 AGENTS。

唯一架构输入为 [C1 完整 accepted r30](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
十五成员、六十有效 ADR 和包外独立接受五元组；直接依据 member00:121–163 身份/
actor、member01 owner、member04:94–137/191–200/246–284、完整 ADR-BP03-001-R2，
member06:69–102 与完整 ADR-BP03R2-001-R1。[CT176](CT176_PROJECTION_READ_AUTHORIZATION_CONTENT.md)
只提供原生声明/独立预期实现入口，不是新增语义权威。旧 r29 Environment 不作来源。

## 缺口与实际可达范围

最终 read OAD 已绑定原生 operation/单一 target/Handling/完整 request，但它自身没有
独立 source-read query/report。r30 要求原 owner、精确当前合法输入及行动边界重验，
未固定 OAD 自身 head/key/current slot、受保护源服务、认证 reader 或自身读取的信任
根/递归授权协议。两级 Grant 的 head/key/cut 协议不能移植；当前无法证明真实合法
读取。本片只补离线 reported 知识和解析守卫，不发行/认证/授权/读取真实服务。

## Scope

- 在既有 owned reader schema/helper 增加 ProjectionReadAuthorizationReadQuery 与
  ProjectionReadAuthorizationReadCandidate，各 role 至多一份。query 由 caller 独立
  选择，绑定 exact BP03 最终 OAD Ref、原投影 role/source、原 Handling Ref、原 operation
  request Digest、投影 read-query Digest、当前检查的 Grant query Digest、完整 reader
  context 及已声明 WorkOrder/parent Run/祖先 Grant 链。request Digest 是对原 request
  的检查绑定，不反填原 OAD，也不替代原 operation payload Digest。
- report 绑定 exact query bytes Digest 和同一完整 scope；reported_allowed/denied/unknown
  与 reported_current/noncurrent/unknown/unavailable/damaged/conflicting 分开。独立
  opaque observation cut 只绑定 BP03、requested、role、scope Digest/token，无 head/key，
  不等于原投影 source cut、Handling current 或商业 issuer-current。known current/noncurrent
  必须有 readable cut；无 access 不带 cut，gaps 有界且确定排序，不隐选赢家。
- 已给 query/report 独立核 outer context/parent 链、basis、原投影 query/report、CT176
  独立预期及原 native selections/cuts 中可核部分；缺伙伴/Gap 不掩盖已知矛盾。所有
  references 纳入原 fork/cycle 守卫；同 Ref 的完整 request Digest 声明不能矛盾。
  bare shared Ref 仍可 unresolved，不发明 batch target 或领域非法结论。
- 原 read/basis/Handling guard 后，新增 OAD 自身读取 guard 先于 OAD body parser，缺
  query/report、unknown/负面/gaps 停对应 role 的 OAD 与投影 parser，另一完整 role
  仍验已给坏内容。报告不生成独立 query/预期或 Ref。完整正面报告只允许继续已给
  字节一致性，body request Digest 必须匹配 query/report；仍 unverified/unresolved
  和七 UNPROVEN，真实授权/认证/current/ordering 不提升。每载体只 decode 一次，
  不长期缓存 current 或结果。非适用入口拒非空新载体，空集合默认不补输入。
- 复用既有固定两资源 registry、严格 JSON/canonical/Ref/Gap、有界 role parser、原
  request/scope/parent 比较；将两种 projection 观察的相同 cut/access/current/gap 检查
  提为局部共享函数，保原错误语义，不造通用框架。fixture 显式选择独立 query，
  在对 submitted carrier 做变异前固定；旧测试只适配新前置/精确早期错误，不弱化断言。

## Non-goals 与候选方案比较

不选 OAD head/key/current slot/首发 absence、authenticated reader、服务/信任根或
递归授权协议，不复制 Grant 或旧 Environment current 机制。不把 bound Handling
当成读取 OAD 自身的权限；此读取的真实 Handling/授权及认证仍未证。不做发行、
签名、真实 fetch/内容释放、动作 ordering、原 request payload/Port/Profile/policy/
lifecycle/time/use 完整来源闭包或收缩。原 Env/r29、C2/U2/C3、父资格/spawn 和更高
成熟度均不提升。现有 admitted jsonschema/RFC8785/Ref 与 parser 足够本地一致性；
成熟认证服务/数据库无法补缺失 authority 选择，新增框架反增供应链/运维，本片
不引 package/服务/动态 codec/兼容别名，不改原 protocol schema 或 wire 预算。

## 白名单与所有权边界

十八路径，十二实质/六状态：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/{CT177_REVIEW,SOURCE_INPUTS,CONTRACT_CLOSEOUT}.md；
spec/contract/source_inputs/capability_grant/ 下 README.md、grant_read.py、
commercial_projection_read.py、commercial_projection_read.schema.json、
projection_read_authorization.py、spawn_authorization_content.py；tests/ 下
projection_read_fixtures.py、test_commercial_grant.py、test_projection_read_access.py、
test_projection_handling.py、test_projection_read_authorization.py、新增
test_projection_authorization_read.py。原 schema/其它 reader/Handling helper/工具锁/
Blueprint/C1/旧 CSV/Env/r29 不改；107 份范围外输入受保护。双审后冻结十二实质，
只六状态收口。没有独立第二 writer；本片不扩展其它领域生产者。

## 验证与验收

先跑新载体与关键 parser guard/已知冲突/单故障用例，再按实际依赖重跑原346受影响
定向方法和新增方法；原246未变方法按定义、默认无新载体路径与工具锁复用，不能
称发现总数全量通过。新建必要完整导出的无 Git 副本，同受测快照跑相同定向集，
不包含旧包/Env。核 closed/required/bytes/NFC/size/role/owner/version、query/report
独立 scope 与 request/cut、父链/跨角色/已知冲突、负面/未知/缺伙伴、原 guards/另一
role/单次 decode/无缓存，正面仍七未证。主会话亲核完整 diff、关键链和断言并 probe。
核107保护输入、原schema和既有定义、完整r30与admitted工具前后、路径/链接/UTF8/
LF/无symlink、git diff/show --check。原31接受负例仅复用未变包；旧178和CT161的320
要求不新跑。精确实质提交独立权威/架构与语义/实现/测试双审，finding闭后只六状态
收口提交并精确复核。授权非force推当前origin分支，四ref实等/ahead-behind 0/0，
tracked/index净，原checks保留，所有自有命令/SSH结束；不把Repository证据升平台Gate。

## 停止、Rollback、偏差与剩余风险

输入/范围/验证实变先停并改计划；以 reported/current/cut 或自身 OAD/parent Grant/
spawn OAD 证明真实读权限、借用 Grant key/head/absence、填独立预期、Gap盖known矛盾、
parser guard缺失、未闭review finding或源/工具漂移时停受影响后继。首交审后最多两轮
集中返修，不换线程/owner清零。Rollback用新的显式提交/独立切片，不改共享历史。
当前无偏差。真实 read OAD/Handling current、原source认证与完整闭包、读取信任根/
合法服务及行动边界 ordering 仍未证；后继须先核权威是否已具备，另建有限计划，
不能持续用 reported 层数量代替原认证/实际 consumer。当前含义/状态/输入/风险/
后继不依赖 Git 或临时checks唯一保存。

## 已执行验证与审查状态

当前/新56文件无Git副本各377定向通过：31新OAD source-read、55原生read OAD、49
Handling、39 access、40 projection read、43 status、37 commercial、40 native、36
spawn OAD read及7旧入口。发现623，246未变方法按定义/默认无新载体路径/锁复用，
未称623全量。107保护输入、原schema/既有reader定义、旧Env/r29/CSV/C1、完整r30及
admitted工具前后保持。原31接受负例仅复用未变包，旧178与CT161的320要求未新跑。
主会话亲核全部18路径diff、关键链/断言与schema；debug30新增及15旧受影响方法通过。
部分含Gap预期不伪作完整request Digest，known字段仍逐维比较；原body/原cut/共享
single-target守卫的精确断言保持，新元数据更早拒绝的少数用例改核精确新错误。
独立probe确认缺query守OAD及投影、unknown只停本role、缺native仍拒known scope错、
各新载体一次decode和全匹配仍七UNPROVEN。路径/链接/UTF8/LF/无symlink/diff核验
通过。未参与修改的权威/架构与语义/实现/测试两位审查者对精确候选各自独立
接受，P1/P2/P3均0/0/0，无必要finding，无集中返修。十二实质冻结，仅六状态收口，
最终状态精确复核和授权Git交付分别核对。后继须先处理OAD读取信任根/合法服务/
认证/current的具体权威缺口，另建有限计划，不能把正面reported知识当成真实读取。
