# CT184 单个 OAD 本地处置 typed source

## 状态、范围与所有权

`accepted / oad-local-disposition-source-local-subset`。本轮明确授权有限C3实现、验证、独立双审、
提交推送及处理当前/历史PR，覆盖此前用户级人工合并约定；不修改AGENTS。主会话
唯一writer，未参与修改的两名reviewer只读精确Commit、不再委派。已核目录、当前
分支/HEAD及三棵树；execution baseline仅在可见任务上下文临时固定。

前置历史PR已按依赖指向main归并；每步结果树等于对应已审树，无新领域改动。
本片从干净归并基线独立分支实施，当前状态/导航将清除过时待合并表述。Git归并
不增加架构/Contract authority。角色preset及实际型号metadata不可见限制沿用已
确认配置，不改权限、模型、代理或依赖环境。

## 唯一适用输入与剩余缺口

C1选择的完整accepted r31、独立包外接受预期及两个完整BP03-001-R3/BP03R2-001-R2
是权威；重点member01:26/33/64–70、member04:142–274、member06:104–144及member11
对应要求。CT183的有限追溯仅作分派，尤其O295–O311/O320–O333，不替规范。

单个typed source选BP03的精确OAD own local consumability-disposition cut。BP03是
自身committed identity/有序restriction/successor的唯一writer；Lineage、DCA/DHA和
其它原源不可代写。旧authorization_v1仅锁r27的合成内存oracle，Lineage和Handling
也只有fixture身份/原registry/policy输入；实际Grant/r30、Environment/r29均无
真实独立认证、合法current source fetch。它们不能作为已存在的r31生产服务。

正面跨边界读取仍缺独立治理供给、具体actor分支认证/治理授权、当前read policy、
reader认证、各原披露准入及A/B实际披露重验。本片不放行A/B或业务operation。
治理provisioner不一律归Lineage；真正reader规则保持。局部cut不证外owner当前、
cut后无撤销、one-use、Approval/OAD-use或物理fence，初始创建无第二OAD前置。

## 有限实现与Non-goals

新建独立r31源输入候选，原owner内部事务写入OAD引用登记、restriction和显式
successor知识，保有序local comparison、幂等payload、未发送publication intent及
独立pending expected-audit义务，指向原Audit Append Authority；本地事件不是
AuditRecord，不执行实际append/确认。登记仅记录原BP03产生的OAD引用，不发行或授权。
SQLite内部持有与事件同事务更新的已提交序位/cut摘要锚点，以拒绝缺后缀或元数据/
日志不一致；这只检测本地损坏，不认证任意外来数据库或防篡改者同时重写所有存储。
一个明确context Digest分隔本地候选日志，非新Kernel Ref、Grant key或per-Run head。
opaque revision不按数值/字典序推顺序；顺序只来自本地提交序位和显式前驱。

生产者从实际本地提交状态产生完整cut；纯consumer核精确来源/上下文/Ref、全有序
历史与独立expected cut，owner本地consumer另从同一事务快照核当前完整cut。遗漏、
损坏、重排、竞争、restriction/successor及读取后漂移均不能由reported旗标覆盖。
局部结果只描述该cut下本地restriction知识，不是native outcome或operation许可。
旧reported链不接新包、不加wrapper，未证明义务不删除；跨边界consumer另片接入。

技术比较：旧CT15内存结构无持久化/重启原子性；自写JSON append/锁/恢复会重复通用
事务机制。复用已准入CPython自带SQLite事务、唯一约束和rollback，JCS/严格JSON/
Schema复用既有锁定工具与CT01编码机械。SQLite对象只在内部storage adapter使用，
不进入normalized Contract字段；本片不选网络服务/PKI/算法、数据库部署或外部付费
设施，不下载依赖。SQLite属于已固定runtime的bundled库，开跑前核实际版本/能力。

Non-goals：不改Blueprint/接受记录/helper、C1四实质、CT183四追溯、旧26表、旧模型/
机器锁、tools或AGENTS；不新建owner、复活权限、实现发布送达/消费结算或跨owner
事务。不称C2/U2/C3整体、C4–C7、Conformance/Gate、Application或生产通过。
最多64个事件/64KiB完整cut是未发行的有限codec预算，非全平台新限制/兼容承诺。

## 路径与验证

14条writer白名单：STATUS.md、plans/README.md、本计划；plans/contract_foundation/
CT184_REVIEW.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、OAD_SOURCE_AUTHORITY_GAPS.md；
spec/contract/source_inputs/oad_local_disposition/下README.md、ENCODING.md、source_binding.json、
run.py、local.py、local.schema.json、tests/test_local.py。scratch仅忽略的
plans/contract_foundation/.checks/ct184-20261029/。无其它writer或共享产物写入。
测试用数据库仅在自有TemporaryDirectory内，关闭连接后清理，不打开既有用户数据库。

先以失败场景验证原子性/重启与竞争，再完成字段/图/边界测试。当前和只含完整r31
包/本片及必要机械依赖的无Git/旧包导出均跑本片测试、accepted输入和admitted工具
前后核。覆盖登记/限制/successor、前驱/幂等冲突、失败rollback/重启、实际SQLite
双连接竞争、遗漏/重排/损坏/重签历史、不完整intent、坏版本/Digest/context、mutable
alias、同逻辑版本重绑、缺/未知/未登记、读后restriction及cut后边界。未完成真实
认证/披露或机器输入锁迁移，不把合成前置和本地SQLite测试当服务端到端。

至少git diff/show --check、精确14路径、UTF8/LF/本地链接、旧输入/工具/r31包/受测
机器/原26CSV哈希保持。旧业务377+377/246及既有接受/追溯证据仅在未变范围复用，
不因新目录重跑无关全量或把此前通过写成本次通过。

独立权威/原owner与语义/原子性/失败边界双审精确实质Commit；必要finding关闭后
冻结七实质，只七状态/计划页收口并最终精确双审。提交推送独立分支/PR，核实际
远端、HEAD/upstream/FETCH_HEAD一致、0/0/干净及自有进程结束。按本轮授权核检查/
无未关finding/无新漂移后直接合入main，再核合并树与本地远端；不绕过保护。

## 停止、Rollback、偏差与剩余风险

源身份/owner含义不足、暗造current/head/新authority、认证或披露前置被省、原source
不独立、SQLite原子性/日志完整性不可证明、输入/锁漂移、范围变化或必要finding
未闭即停止受影响实现；范围实变先更新计划。初次交付后默认最多两轮集中返修，
达到验收即收尾，不用新线程清零。Rollback用显式新提交或已索引后继，不重写
共享历史/覆盖用户工作。当前无偏差。

本片可证明的只是内部候选producer/consumer的local语义与事务；真实BP03部署、
治理认证/当前读取、合法供给、原输入完整闭包及实际披露/效果ordering仍开放。
本地commit后未发送intent不等于已发布/Inbox或外部副作用收敛。后继必须先满足
这些独立前置，再建立实际跨边界读取/消费切片，不能从局部“无已知限制”推授权。

## 当前验证

当前及仅r31包/必要机械依赖的27文件无Git导出，各26项本片测试通过；源输入
actual accepted与工具前后保持。另核r31/r30当前/各独立包accepted通过；112旧保护
输入、17包、56受测机器、原26CSV和CT183实质不变。14路径/928本地链接与锚点/
编码/Git检查通过，集中返修1轮后精确独立双审各P1/P2/P3及blocker/major/minor
均0/0/0，无必要finding；七实质冻结，只七状态/计划页收口。最终精确复核与实际
Git同步分别核对。语义reviewer独立新跑26项通过，权威reviewer复用未变测试。
初始导出缺原工具锁与
文档检查将JSON Schema正则误识别为Markdown链接已分别在harness纠正；失败现场
保留，产品断言/范围未弱化。真实服务/623全量未执行，旧证据只复用未变范围。

第1轮集中返修闭合两项P2：内部domain event不能代AuditRecord，按member01:33将
指向原Audit Append Authority的独立expected-audit pending义务、事件绑定和发布
意图同事务保存；不发行或确认AuditRecord。另在连接接纳及每次事务前核安全
隔离、同步与journal模式，拒绝dirty-read/关闭rollback模式；SQL固定main schema，
不让temp表冒充source。补真实shared-cache双连接、OFF journal回滚破坏与义务
缺失/错绑/原子性反例。范围仍14路径，不增owner/服务或关闭真实认证/披露缺口。
