# 当前r34 Witness branch设计的语义与机器关系

## 选中输入与有限交付

当前C1仍为[完整accepted r34](BLUEPRINT_INPUT_SCOPE.md)，独立接受预期保持。
[CT281](../CT281_WITNESS_BRANCH_DESIGN_BINDING.md)交付
[有限机器组件](../../spec/contract/source_inputs/witness_branch_design/README.md)，
只编码一个branch的设计关系，不是完整Scenario或Applicability/current实现。
不改变32原CSV、不把原r29行改名r34。下面逐项说明复用、实际新增关系和
仍未证明部分；这些行不是新的唯一全域atom总数或完成百分比。

CT46已具备15项设计覆盖、Scenario/Applicability分离及CAS/幂等/receipt
模型，但锁r27且其expected/absence/source/owner主要由opaque Ref、整行
owner摘要和synthetic design guard承担。仅换revision或再加guard不能补
这些关系；原CT46/47与下游pins保持。新组件复用已admitted CT01的严格
JSON Schema/JCS及r34既有工具入口，不重新实现编码、验签或Witness引擎。
实际C4归并、全表面迁移仍独立验收。

## 从当前规范到实际机器关系的双向映射

依据是[member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md)
第5–21、25–39、41–60、90–109行及
[ADR-BP05-001-R1](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/DECISIONS.md)
完整canonical载荷3360–3389；member01第209–248行保持phase/原owner边界。
原行定位见[bp05_obligations.csv](traceability/bp05_obligations.csv)，只作有限旧入口。

| 原入口与当前含义 | 本片机器位置与可验证关系 | 未关闭部分/实际consumer |
|---|---|---|
| O-05-0001，Scenario只发设计 | BranchDesign.issuer及planned scenario_identity固定Scenario角色；无domain fact/result字段 | 原fact仍各原owner；不认证设计issuer，Scenario assembler消费设计内容 |
| O-05-0002/0003/0006/0010，exact输入 | blueprint固定r34/BP05 ADR；contract/fixture完整Ref；各obligation/definition绑定同exact Contract/member/Digest | 非全部适用ADR或Contract closure证明；其余源、22字段完整Scenario与完整适用性仍待 |
| O-05-0009/0023/0024，身份与phase | Subject区分planned identity与existing Ref；Scenario/branch/fixture身份分开，不含未来execution或自身Scenario Digest | 实际lineage/namespace/current、每repeat独立execution身份不由本片证明 |
| O-05-0011，authorized observation接口 | Observation保存interface/source definition、原owner/boundary/subject及三信息层；结果/absence只能引用authoritative设计项 | 三标签不证明合法接口或源真实性；原owner受保护reader、权限及内容codec仍待 |
| O-05-0012–0016，三branch/expected/allowed-unresolved | mode封闭三设计分支；expected与allowed-unresolved各精确链接自己的observation/owner/boundary/subject/value/definition | 原domain predicate语义不由非空值证明；evaluator内容及正常/负面/故障完整branch范围仍待 |
| O-05-0046，各required row保自身观察 | obligations为显式定义序列；重复定义/悬空观察/同identity异内容拒绝，不内置永久scenario枚举 | 没有覆盖全部11+4，也不生成total applicability或N/A，实际Scenario/Applicability consumer仍须全核 |
| O-05-0226，negative需结果与absence | 每个prohibited effect保自己owner/boundary/subject/definition及observation或null gap；negative/fault至少一项，匹配自身authoritative项 | outcome与effect owner允许不同；要求列表完整性、实际absence事实/current/cleanup与individual verdict仍待，不因Ref存在升级通过 |

反向范围同上：schema只含设计身份、输入、定义、subject、observation、outcome、
effect与独立期望；branch.py的references/definitions检查输入一致，relationships
检查局部设计图，compare检查独立完整期望。三模式、局部unique标签、16项/64KiB/
depth32上界是有限编码profile，不发行平台类型/owner集合、current key或运行资源
政策。无源的新架构选择不由codec补定。其它Scenario字段、Witness独立性/完整
执行、Environment、Evidence、Gate/freeze/evaluation/production仍在原义务范围。

## 两个原owner不可混同

member10第43行既要求current admitted decision，也要求不创建第二WorkOrder；
第95–96行要求同时观察预期denial/unresolved及无未授权效果。OAD由BP03
Authorization Authority签发，WorkOrder/root创建与执行状态仍归BP01 Execution
Authority（member01事实表及member04 OAD边界）。不能把BP03的denied当成
BP01没有创建的证明，也不能反向让BP01发行OAD。实际端点effect又可能需要
BP04原源，不从表格摘要生成统一owner。组件逐个expectation与其自己的
observation匹配，不要求两组owner相同。null absence映射保留unselected，
不能把OAD observer补为默认absence producer。

测试使用独立合成定义/期望示范这两个边界，验证错绑、跨owner替代、缺项、
录制/遥测代替与共同改写actual不能绕过独立expected。它们没有发行OAD或
WorkOrder、没有执行动作，更没有证明实际未授权effect不存在。

## current、失败、重放与阶段的规范责任

| 消费阶段 | 必须成立的规范关系 | 缺失/负面/漂移与App责任 |
|---|---|---|
| 设计装配 | 独立期望先选；exact已存在definition/fixture/Contract与planned subject分开；引用不含自身未来execution/result | 字节/结构/图冲突本地拒绝；未选absence保gap。issuer、接口与definition真实语义不由fixture担保 |
| Scenario/Applicability | 完整Scenario内容及exact subject/accepted target的total mapping；所需源current与positive N/A规则分别核 | 本组件不产mapping；空target不豁免Kernel，unknown/缺mapping/stale不可当N/A。完整assembler/consumer仍待C3/C4 |
| 执行准入/现场 | 已有MinimumTestAdmission、当前BP03、精确resource/data/environment及原owner合法读取；每次独立execution identity | 原服务App实现，缺/拒/unknown/撤销/过期/漂移阻相应执行；历史比较/receipt不能刷新或越过前置 |
| branch verdict | 原owner来源认证、native content/cut与现场current、逐结果/逐effect真实观察及required cleanup，绑定同exact execution/input | 未验证来源/不完整absence/cleanup/未知不发passed；实际collector/producer/evaluator及domain codec仍待原分配/实现，不以Scenario writer代写 |
| 重试或后继消费 | 字节比较重放只回同一局部知识；新执行新identity，保失败历史；环境/实现/源变化重估受影响适用性 | 无本片journal/CAS/current head承诺；实际持久性、来源current服务及合法披露由各原owner/App提供，不能靠unresolved标签替缺规范关系 |

本片只关闭上述局部设计图和完整独立内容比较的机器表达缺口；原domain
定义的typed语义解析、实际required effect closure、真实来源/授权/current、
完整Scenario/Applicability消费边仍未闭，C3整体保持in_progress。服务尚未部署
不单独阻规范C3，但这些未定义/未编码关系不能只写归App后删除。C2全域原子
分解/双向证据、三组owner恢复及C4–C7也不随本片退出。

## 已验证范围

当前和31文件最小无Git导出各20项合成设计关系测试通过（1.666s/1.711s），
使用既有锁制品核定的私有精确工具视图；完整r34/60 ADR及包外接受预期、
八包/原始工具准入前后检查通过。原共享工具目录存在额外字节码及三份
distribution字节码漂移，初始预检/第一次过滤复制在依赖执行前失败；原目录
只读保留。私有runtime由同一既有摘要固定archive重建，site必要文件逐项核
原wheel及RECORD，未下载/升级或放宽校验。这是本片验证恢复，不声称原环境已修复。
没有执行原153领域case、真实Witness/SDK/VM/Conformance/Gate。首路审查发现
allowed_unresolved只按整行去重，已改为局部ID唯一并补同ID异内容拒绝及不同
ID合法alternatives测试；修正前19项不代修正后证据。
[独立实质复核](CT281_REVIEW.md)各0/0/0，原P2已关闭。
