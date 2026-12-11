# r36 Scenario 原子注册与恢复关系

[计划](../CT321_R36_SCENARIO_REGISTRATION.md)以完整accepted r36 member10:25–48、
89–99及member01:35/39/93–122为输入。[适配器](../../spec/contract/source_inputs/witness_scenario_r36/registration.py)
实际调用CT319双侧完整native比较，复用当前精确runtime SQLite与成熟JCS，不新增包。

| 原要求 | 有限实现 | 仍未证明 |
|---|---|---|
| 一个logical authority key、永久版本claim | 一个独占connection/key；全root/有序branch/row同原claim持久保存；不同opaque版本共存 | 真实authority provisioning/唯一实际writer/外部store完整性 |
| 原子immutable fact/request/publication/audit | BEGIN IMMEDIATE内写七表，提交前复核完整snapshot；unsent publication与Audit Append Authority pending义务同存 | 跨owner发送/审计append及物理durability，不产生AuditRecord |
| 独立幂等namespace | key/register/request固定namespace；完整Ref/context Digest属payload，变化拒绝 | context真实性、真实调用方授权，不以相等建立信任 |
| 精确retry仅历史结果 | 返回原始receipt及原checkpoint，不刷新为最新状态；不同request重复版本有限profile拒绝 | 不是新的注册/读取/use准入或Scenario current |
| recovery保claim/disposition/pending | 必须独立expected checkpoint；snapshot核全部内容/义务/顺序；缺失/孤儿/损坏拒绝，无修复 | checkpoint真实性/外部锚定/防全库及锚点一起回滚 |
| 空store不能重建authority | create明确仅合成storage分配；非空checkpoint不能初始化空库 | 空checkpoint来源仍须治理，不能证明首次authority |

SQLite表、connection与内部checkpoint是私有实现数据，不进入公共Contract。仅支持8个
fact/16MiB完整native内容，每frame64KiB；读取持久blob前用SQL count/length预算拒绝，
每次操作要求独占autocommit connection、read_uncommitted=0、FULL/EXTRA同步、安全
journal，main限定防temp遮蔽，BaseException回滚。预算不是OS硬界，事务不是实际部署
可靠性证明。外部篡改者同时重封全库与独立checkpoint仍不能由本组件识别。

比较纯内存、新数据库框架和既有OAD SQLite模式后复用后者；只写必要Scenario领域
映射，不复制OAD的restrict/current/supersede。尚未处理publication attempt/receipt或
expected-audit reconciliation；本片义务保持pending，不能假装已送达或审计完整。

所有Outcome固定unresolved/七准入false，无current/head/revoke/replace。完整native相等
不证明source authenticity/合法读；调用者必须在读取这些bytes之前满足原数据与授权规则。
CT320仍只是待验证任务。普通Handling/finalOAD/A-B/disclosure、原current/actualconsumer、
真实治理与approved verifier、全域C2/C3/运行Gate继续，不把19合成测试算S1–20执行。

## 验证状态

current与38文件noGit各19项合成测试通过，10路径/6链接目标、AST/UTF8LF/Git及完整
工具/accepted输入pre/post通过。精确修正candidate双独立语义/边界审查各0/0/0。初轮缺失member的测试断言仅接selection Rejection，实际native
正确拒绝；已改为接两个具体拒绝类，未放宽成功行为，失败收据保留。未变旧suite复用
其有效证据。无真实服务、密码验证、外发、AuditRecord append或安装执行。

首轮双独立审查报告同一P2：非STRICT SQLite的TEXT/NUL及遗漏metadata字段可绕过
物化前预算。新增反例已复现；首次反例suite另含ordinal更新违反唯一约束的测试设置
错误，已限定ordinal=0，原失败日志保留。修正对所有实际读取字段先验storage class，
TEXT/BLOB按CAST AS BLOB字节长度限额，INTEGER按精确类型及有界非负值检查；200字符
text保留最多800 UTF8 bytes，不把字节限额错误缩成200。修正current与38文件noGit各22项通过，10路径/6链接及工具/accepted pre/post通过；
两位独立审查者对精确修正增量复核均0/0/0，原P2已关闭，无新增finding。
仅静态审查并直接读作者收据，未独立重跑；实际后端metadata不可见。有限交付accepted。
