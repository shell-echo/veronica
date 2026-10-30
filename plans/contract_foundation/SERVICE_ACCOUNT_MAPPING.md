# 单个 service-account 映射：权威核查与内部当前来源

此页是[CT199](../CT199_SERVICE_ACCOUNT_MAPPING.md)的Repository评估和组件结果，
不定义新的Blueprint、身份发行、治理事务或平台Gate。

## 已核输入与可达范围

唯一架构为完整accepted r31，独立预期在[C1输入](BLUEPRINT_INPUT_SCOPE.md)。
member00身份tuple/lineage和actor非授权、member01 Lineage sole writer、member04
独立trust/reader及当前性、member08本地原子发布和不可变比较纪律共同适用。
完整包与相关ADR不能由下表摘要替代。

| 实际入口 | 已实现 | 缺失/不能推论 |
|---|---|---|
| [Lineage Snapshot](../../spec/contract/candidates/lineage_v1/validate_lineage.py)及其[编码](../../spec/contract/candidates/lineage_v1/ENCODING.md#context-inputs) | 锁r26；按供给的namespace/nodes/authenticated_actors作有限结构与角色检查 | fixture不是真实reader认证、原mapping或current；不能用新token替换一项断言来声称r31接入 |
| [BP03 local read](../../spec/contract/source_inputs/oad_local_disposition/local.py) | 锁r31；真实SQLite owner-local处置/current cut | owner内部无actor参数；不能暴露为A/B或让BP03写Lineage事实 |
| [Grant source read](../../spec/contract/source_inputs/capability_grant/grant_read.py)与[商业投影读](../../spec/contract/source_inputs/capability_grant/commercial_projection_read.py) | 锁r30；reader lineage/source Ref结构与绑定 | 仍认证/current未证，不供r31真实identity source |
| [Environment source](../../spec/contract/source_inputs/assessment_environment/contract.py) | 锁r29的完整候选仍拒绝认证/current未证 | 不能以其reported/protected字节替代独立原映射供给 |
| [CT198](SERVICE_ACCOUNT_AUTHENTICATION.md) | 临时provider认证/introspection/自然过期机制实测 | 外部subject/client/aud不是canonical身份、Lineage current或治理授权 |

未见上述入口存在可用一处守卫关闭的正面授权绕过。缺少真正Lineage服务、
独立原主体/parent/namespace、真实mapping发行与current信任输入；原授权/治理
bootstrap和合法A/B读取仍blocked。工程委托不成为领域授权。

## 选定的上游有限组件

[新内部候选](../../spec/contract/source_inputs/service_account_mapping/README.md)
只记录一个原owner已另行选定的既有映射及其不可恢复的局部限制；真实SQLite
current比较不依赖自报current或缓存时长。一个owner分配上下文中的唯一记录/
lineage link、幂等请求、不可变事件、当前anchor和未发送publication intent
同事务。仅局部claim，不发行namespace或验证原事实合法性；新DB不提供绕过限制
的合法性，实际存储分配仍由原owner供给。

选择已准入SQLite事务/约束与成熟JCS/JSON Schema，复用锁定launcher的工具和
accepted包校验；不复制BP03的领域实现，不新建认证/密码/current服务。
Keycloak属性/roles不取得Lineage事实权威，普通dict/文件不能解决多连接原子比较。
schema和编码仅adapter-private/unissued；namespace literals或Digest不认证来源。

私有结果只有local-binding-match/unrecorded/mapping-mismatch/restricted及cut
Digest，既不返回actor也不产生authenticated/authorized。历史cut不能恢复已提交
限制；历史重试不写当前状态。只证明读到的局部快照，不证明之后无撤销、原身份
有效期/源非撤销或动作fence。实际治理writer尚未接入，不宣称已验证治理写拒绝。

## 当前验证与剩余计划

实现和离线验证进行中，当前状态以STATUS/独立计划为准。最终报告须区分合成
身份输入、真实SQLite事务行为、无Git源树验证以及未执行的真实认证/治理路径。
后继应先补原Lineage身份/关系和存储分配、合法映射发行、独立source认证及
current/expiry/nonrevocation供给，再选独立consumer绑定，不用provider active补齐。
旧锁/七项未证义务、C2/U2/C3整体、正式Contract/Application/所有Gate仍开放。
