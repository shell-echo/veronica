# 单映射当前读取的完整预期绑定

[CT200计划](../CT200_BOUND_MAPPING_READ.md)管理本次Repository内部消费切片。
唯一架构仍是完整accepted r31及独立[C1输入](BLUEPRINT_INPUT_SCOPE.md)，不是本页
产生新的身份、存储分配、读取权限或平台Gate。

## 剩余缺口与选定边界

[CT199原组件](SERVICE_ACCOUNT_MAPPING.md)只证明合成原映射下的owner本地记录/
限制/currentcut。原canonical身份/parent/namespace发行、mapping合法来源、稳定
存储分配、独立source认证/current/期限非撤销、完整发布/审计及治理仍缺。
现有Lineage/r26 fixture、Grant/r30及Environment/r29仍不能供这些真实输入；
CT198临时provider active也不能成为Lineage身份或BP03权限。

代码及实际调用方核对显示，该source只有候选自身离线测试调用，没有真实
Application/A/B reader。原read_current以store.context填入expected_context，
只收外部selector。这是CT199固定owner语境下的局部API，不是已证生产漏洞；
后继consumer需要表达自己所求的完整canonical上下文，不能只靠store选得正确。

member00要求相同外部身份在不同产品上下文不自动合并；member01保留Lineage
writer；member04精确reader/lineage/target且缺维度非wildcard；member08保留实际
当前和动作边界。因此本片收紧一个未发行内部入口，沿用已有Binding schema，
不增加兼容wrapper、schema、公共Port、路由表或新事实类型。

## 实现与先验

调用方必须提供完整`{context, selector}`；context包含预选BA投影、CA和service
principal三tuple，selector包含issuer/subject/client_id/audience。原JCS/JSON
Schema冻结整个对象，拒绝缺/多/错类型；调用方预期与store固定context不等则
在任何SQLite观察前拒绝。随后同一事务取得实际cut，已有verify_cut消费显式
预期和实际cut，不再从store填预期。record/restrict/字节格式/源锁均未修改。

正常为两个不同context、相同外部selector各自精确查询；失败为串用两源、任一
canonical维度漂移、缺context/selector/子字段或加Tenant/auth字段、旧简化查询。
一源restricted时，另一context的局部match不能冒充原请求；历史cut/current和
四selector拒绝机制继续适用，整个请求在读事务前冻结，外部alias不能改查询。
LocalMatch仍仅局部状态/cut Digest，不返回actor/authenticated/authorized。

“独立预期”是consumer必须另行满足的输入责任；这个私有函数只校shape和精确
相等，不能证明其真实来源/可信性。同context被重新指向新DB的情况仍不能被
它识别；原owner稳定存储分配和来源认证未实现。结果不能用于未准入跨边界
读取，也不能解释为已阻止所有换库恢复或已获治理权限。

## 当前验证

新selector-only拒绝反例在原入口上先复现一次失败（原23项仍通过），只说明
旧接口不能表达新consumer要求，不改写CT199有限接受结论。收紧入口后当前
28项通过；原断言均保留或加强为完整Binding，新的SQLite trace和source tripwire
验证wrong-context在状态读取前拒绝。新双源/限制串用和完整输入alias用例通过。
无Git/旧缓存的独立28文件源树也28项通过，原工具/r31前后核验及39项保护输入
（含schema/源绑定/launcher与CT198十四份raw）保持。两路独立代码/断言/结果
审查各P1/P2/P3及blocker/major/minor均0/0/0，无必要finding、集中返修0轮。
不运行provider/JVM/新服务。

此28项仍包括原本地writer/读者的实际磁盘重开、两连接竞争、WAL、只读和
故障回滚检查，不以新5个接口反例替换这些业务断言；原23项只是改用完整
Binding，scope/current校验更强。代码状态与受测字节保持，结果文档不构成
重跑旧native或无关全量的理由。私有API签名变化不改变原Cut/Command编码。

这里只接受显式预期下的owner内部局部消费；原供给、真实认证/current信任、
存储分配、完整发布审计、治理及C3整体保持开放。后继应围绕一个真实原输入
或已准入consumer的供给链推进，不用此结构检查替代它们。
