# 两级 Grant 的来源核对与架构候选边界

本页是Repository审计/候选导航，不定义Veronica事实或替代Blueprint。实施边界见
[独立计划](../CT158_GRANT_AUTHORITY_BLUEPRINT_CANDIDATE.md)，C1设计现选择
[完整r30](BLUEPRINT_INPUT_SCOPE.md)，差异与后继见[R30输入核定](R30_INPUT_DELTA.md)；
机器模型及C2原件仍按[原r29锚点](ATOMIC_TRACE.md)解释；当前架构r30接受与独立信任见
[STATUS](../../STATUS.md)及[CT159](../CT159_R30_BLUEPRINT_ACCEPTANCE.md)。

## 已确认与未定位

r29 member04:92–139及ADR-BP03-001-R1定义ExecutionGrantSnapshot→WorkOrderCapabilityGrant
→AgentRunCapabilityGrant→OperationAuthorizationDecision的减权链和完整绑定/当前检查，
只明确OAD由BP03 Authorization Authority发行。member01的Admission/OperationAuthorization
行没有为两个中间Grant分别定位producer/current key；BP01只拥有执行状态与树。
[C2定位](ATOMIC_TRACE.md)的O-03C-0394/0395保留producer/source/issuer/authority pending。
因此原来源无法由r29内容唯一证明，不能恢复CT157中被移除的issuer/版本推定。

member02 create行在BP01原子创建WO/root时需要initial non-expanding grant refs，
spawn行同样要child grant ref；两行均不发行Grant。若规定Grant只在执行对象已创建
后发行，将形成相互等待。计划身份与已创建实例必须区分，不能用fixture伪造存在。

## 候选选择与取舍

| 方案 | 对现有边界的影响 | 本片选择 |
|---|---|---|
| 明确交既有BP03 Authorization Authority | 保授权与执行分离，复用已有BP03治理角色；仍必须新定义grant key/源、计划target时序和当前验证 | r30候选采用；不是从r29的OAD issuer反推已有事实 |
| 交BP01 Execution Authority | 将grant语义发行移入执行authority，扩大既有owner边界，仍须明确商业源/收缩/撤销与Grant来源 | 未采用；不以创建/拓扑所有权推导授权所有权 |
| 新建BP03 Grant Authority | 引入额外logical context、信任源及跨owner协议；没有证据表明现有BP03角色不足 | 未采用；不靠新增名称填producer空白 |

本片不选择IAM、数据库、workflow、KMS或Provider SDK；工具不能决定领域authority。
包/内容验证复用既有standalone c14n-v2和标准库SHA-256，只有r30一替换规则需要新
helper适配，不建立新的ProjectControl Gate或运行时Grant engine。

## 明确提出的架构内容

[唯一候选阅读入口](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/README.md)
完整本地含15成员/60有效ADR；BP03-001-R2原位替换R1，其余59有效载荷保持。
候选提出：

- BP03拥有两个versioned Grant及其自己的current disposition，grant domain与BP01
  execution key不同；以完整适用lineage/WO身份定域，各Run有独立slot，父子CAS在
  BP03同key序列化，不让兄弟grant互相覆盖。
- BP01可先准备精确计划身份/command/proposal。admitted WO→WO Grant→root Grant→
  BP01原子create；existing parent chain/OAD→planned child Grant→BP01 spawn。父级
  spawn OAD不读未来子Grant；BP01不跨写BP03，Grant不冒充已创建实例。
- 首发expected-absence及后继exact-current/parent CAS、身份claim、immutable revision/
  slot、幂等disposition与publication intent同属BP03本地事务。重放只返历史，不复权。
- 实际消费还要独立验证BP01创建绑定、当前树/eligibility、商业issuer-current、所有
  ancestor/Policy/Port/Profile及其他原owner输入。grant read cut不是跨owner提交证据、
  物理fence或one-use admission；不能证明时态即未决，不发明全局原子快照。
- 失败/未知/竞争创建留下unfulfilled/orphan适用知识；不得凭其activate/handoff/
  dispatch、换child或自动回滚原Grant。父/商业撤销或未知即阻受影响新消费，子head
  与旧OAD同字节不能恢复权利；历史/安全收敛规则保持。

这些规则由r30规范成员/ADR完整定义，正式接受由CT159单独完成。本页只是导航，
C1设计选择不替代机器接口和来源认证；旧r29模型未按独立片落实新语义前不得
静默消费其分配。Grant、OAD、Approval、Credential、BP01、BP04和BA原件不合并。

## 交付、验证及后继门槛

候选交付与正式接受分离：CT158没有接受记录；CT159在精确预案双审后按所有者委托
先独立发行r30/R2身份、激活16原路径，再另行发行接受记录并保持原内容字节。
包外预期信任在发行前独立固定，当前与无Git实际接受消费及31项拒绝反例通过；
这不等于密码学签名或真实来源认证。完整接受绑定见STATUS，不从本页或记录自选
trust。CT160已选择完整r30设计输入并核义务/依赖差异，原C2/C3机器模型仍r29，
两个Grant在原机器中仍保未解析source。CT161已完成[有限r30增量追溯](GRANT_DELTA_TRACE.md)，
后继须另核原生内容/来源/current编码与真实producer/reader证明，不能只改原r29
O-03C-0394/0395的pending就称来源认证或全域语义退出。

本片验证范围是canonical包/替换/身份/路径/完整性与无Git自包含、文档与架构正负
场景一致性。member11及新ADR的具名case是未来验收要求；没有运行真实Grant发行/
撤销/创建竞态、Conformance、Gate或生产测试。原r29/Contract/tool及C1材料保留。

Approval-use logical writer/key/原子消费、Credential来源/use、Memory6/Provider3和
其他C3来源证明仍独立开放，不能因候选新分配BP03 grant key而代为关闭。
