# CT199 单个 service-account 映射的内部当前来源

## 状态、缺口与有限目标

`accepted / service-account-local-mapping-subset`。CT198已证明一次临时provider
认证/受保护查询机制，但不供真实canonical主体、独立mapping/current或治理授权。
旧Lineage候选锁r26且authenticated_actors仅fixture；r31 BP03 read_current只读
自身OAD局部处置；Grant/r30与Environment/r29仍认证/current未证。核查未见可用
局部守卫修复的正面授权绕过；不能把这些路径拼接为合法reader。

本片选择上游有限C3组件：一个Lineage owner内部的映射记录、不可恢复的局部
限制知识和同一SQLite事务的当前cut读取。只记录原owner已另行选定的既有
BusinessApplication/ClientApplication/service-principal关系及外部selector，
不创建canonical身份、不从token/响应自动生成mapping，不调用原生provider。
测试身份/来源均为合成输入；实际SQLite提交/current比较属于真实组件行为，
不是独立认证、原供给合法性或C3整体通过。

## Scope 与 Non-goals

- 新独立r31 source_inputs/service_account_mapping内部候选，不迁移旧候选/锁。
- 一个固定owner上下文只允许record一次、restrict一次；两事件有序/原比较cut/
  请求幂等/不可变事实/局部unique claim、lineage link、当前anchor与未发送publication
  intent同事务。限制不被旧record重放清除；不实现解除、轮换、迁移或新生命周期。
- 预选上下文是三个既有typed canonical identity tuple；外部issuer/subject/client/
  audience作为Adapter-private精确selector，不是平台Ref、权限或namespace owner。
- 同一owner当前事务检查完整已提交cut；过时cut拒绝。查询精确selector/上下文
  绑定，缺记录、局部限制或不匹配均不能得到局部匹配结果；只返回私有局部状态/
  cut Digest，不返回authenticated/authorized/OperationActorRef或受保护原内容。
- 原存储损坏/缺后缀/幂等冲突/竞争/不安全SQLite模式拒绝，读写均不依赖调用者
  current=true或缓存时长。当前只证明所读快照，不承诺之后无撤销/物理fence。
- 没有真实主体/原映射发行、credential verifier、原current epoch、治理bootstrap/
  授权、A/B披露/Handling、正式Contract/Gate/Application；真实接入仍blocked。
  不测试或声称实际治理写拒绝；该API与合法治理writer都尚未接入。

## 适用权威输入与成熟方案

唯一架构为[完整accepted r31](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md)，
独立预期见[C1输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)：00身份/lineage/
actor非授权、01 Lineage sole writer/最小原子成员、04独立认证与治理/current边界、
08不可变事实/比较更新/Outbox、完整同包相关ADR。设计摘要不补原文。
[原供给缺口](contract_foundation/GOVERNANCE_BOOTSTRAP_INPUTS.md)与
[CT198范围](contract_foundation/SERVICE_ACCOUNT_AUTHENTICATION.md)保持独立。

用已准入CPython3.13.16/SQLite3.53.1事务、unique约束、比较更新及成熟JCS/JSON
Schema；不引包、不安装、不启动服务。对比Keycloak属性/role只属原provider，
不能供Lineage事实与独立局部current；普通dict/JSON文件不能给多连接原子比较；
不采用自写身份服务器/密码/current服务。SQLite原
[事务规则](https://www.sqlite.org/lang_transaction.html)支撑BEGIN IMMEDIATE与快照，
不据组件测试声称断电/生产并发安全。

只复用已锁CT01 JSON/JCS/Schema和r31 OAD launcher的工具校验/accepted-package
解析机制；不导入其BP03 local.py或任何r26/r29/r30领域语义。新source_binding与
launcher独立固定同一r31信任元组及helper SHA；未来升级须重审，不跟随latest。

## 所有权、白名单与验证

主会话唯一writer，负责设计/实现/整合/最终验收；只读取证代理不参与最终双审。
两名独立reviewer未参与设计实现，先按原源列正常/边界/失败预期，再审精确candidate
与断言/实际结果，不递归。临时execution baseline在会话中锁定，不回填Git身份。

白名单：本计划、plans/README.md、STATUS.md；plans/contract_foundation/
SERVICE_ACCOUNT_MAPPING.md、CT199_REVIEW.md、GOVERNANCE_BOOTSTRAP_INPUTS.md；
spec/contract/source_inputs/service_account_mapping/下README.md、local.py、
local.schema.json、run.py、source_binding.json、tests/test_mapping.py。共12路径。
scratch仅plans/contract_foundation/.checks/ct199-20261030/及测试自有临时子目录。
不改accepted输入、旧候选/锁/现场、AGENTS或provider控制器，不使用旧原生额度。

验证：git diff --check、实际路径/编码/链接、精确r31/工具锁前后；新候选的独立
正常字节/完整绑定与未知/局部限制/跨上下文/旧cut/篡改/幂等重放、同事务失败
回滚、磁盘重开、两连接竞争及读快照、unsafe模式和alias隔离；当前和无Git/
旧scratch源树各执行，导出用另行已准入原工具。旧业务/CT198代码和raw不改，
按未影响范围复用，不运行Keycloak/JVM或无关全量。必要双审精确提交通过后提交
推送、创建并按用户明确授权合并PR，最后核本地远端一致及清理已合并临时分支。

## 停止、Rollback、偏差与剩余风险

权威不足以支持本地记录语义、需发行新身份/授权或新生命周期、来源/锁漂移、
必要finding未闭、scope变化或未知副作用即停止受影响路径；先更新计划再继续。
Rollback用显式新提交/独立后继，不改共享历史。初次交付后最多两轮集中返修。
所选关系和selector的真实来源/当前合法性、原writer准入和独立读取信任、映射
有效期/轮换/解除、源闭包、治理操作授权和C3整体保持开放；局部匹配不授予权限。

内存SQLite只用于短时机制fixture，不提供持久性；持久存储义务仅在原owner给定的
磁盘配置讨论，组件测试不构成断电资格。首次双审的三P2按同轮反例集中修复：
全字符串Unicode Cc/严格结尾、构造前unsafe同步拒绝且不归一化、写事务内回读
完整新cut后才成功；原失败复现记录保留。新candidate须重新定向测试和双审。

## 实际验证与接受范围

正常本地record/精确四selector/单向限制、旧cut与历史幂等不恢复、跨context/
损坏/unsafe模式拒绝均通过。实际磁盘重开、两连接竞争与写锁、WAL旧快照/
后继读取、只读连接、事件或head失败回滚、临时表不能冒充main与alias隔离通过。

初次20项未覆盖三类反例；新增3测试先在修复前实际产生14个子例失败。修复后
当前23项与独立28文件源树23项均通过，源树无Git/旧缓存/旧scratch，工具由
独立已准入tool-root前后验证。完整r31及helper/锁、旧CT198十四份raw保持。
磁盘配置只证所测事务/重开，不是断电资格；内存profile仅短时fixture。

双审对精确代码/断言/实际结果复核各P1/P2/P3及blocker/major/minor均0/0/0，
集中返修一轮；后续仅结果文档，不重跑未影响的原候选或Keycloak/JVM。
只接受合成原映射下的owner内部存储/current组件。完整原主体发行/namespace与
parent合法性、稳定存储分配、真实source认证/current/期限/非撤销、publication/
审计消费、治理授权及C3整体仍缺。下一片应围绕这些原输入选择单一consumer，
不能把local-binding-match或provider active补成authenticated/authorized。
