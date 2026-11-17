# 110候选逐资产处置

本表固定[当前声明](CONTRACT_DECLARATION.md)的素材选择；全部110目录恰好一次。
它不列发行成员、哈希Manifest或r36通过清单；当前完整设计输入见
[源表](BLUEPRINT_INPUT_SCOPE.md)，与原 r34 设计输入的差异及旧来源证据边界见
[输入差异](R36_INPUT_DELTA.md)。原目录与锁保持；C4另索引后才实施
归并／迁移／删冗余。每行B标签继承声明表按具体事实分开的owner和consumer；路由归组不是一个聚合writer。

## 四类处置与旧输入读取方法

- 选用改编：领域基础素材优先保留语义／反例，仍须C2逐义务映射、C3缺边、C4按选定r36改编（尚未证明）。
- 归并：后续有限profile的规则／反例并入唯一目标，禁止作为第二state writer或另一个
  公共入口；其跨owner源只引用，不因复用完整fixture而复制owner。
- 验证参考：不成为规范机器成员；用于C2漏项检查／C6反例设计，mandatory语义仍由
  目标边界实现。旧非空／两成员fixture不反向改变本次零public-target选择。
- 排除：当前发行不采用该包装／私有carriage实现。排除的是编码／装配选择，不是
  当前选定r36义务；理由与替代责任见行内。原文件保留，不把排除当测试失败或删除授权。

输入码是当前源码取证导航，不能代替精确锁或运行结果：

| 码 | 实际来源与校验入口 | 本次选择及后继 |
|---|---|---|
| P26 | CT56 assembly明确CT01–05的r26来源；identity看README／validate.py，其他看run.py／catalog／bootstrap | 不改旧r26来源；codec／scope／ownership规则按当前完整输入重新验证（待C4） |
| P27 | CT56原CT06–55的r27来源；各run.py／catalog及其显式bootstrap／verifier常量 | 不将r26工具／primitive字节依赖误称整r26包运行消费；C4替换旧catalog／编码 |
| BR27 | foundation_bridge的run.py主r27、pins.UPSTREAM及SOURCES保留r26/r27字节追溯 | 仅验证参考；不作为r29/r30/r31/r33/r34/r36等价或兼容发行器 |
| L27 | 后续r27有限组合；各run.py直接或通过原launcher的blueprint_check委托，pins.FILES若有；无pins者仍看固定loader／常量 | 不以REVISION字面量缺失判定无锁；C4按当前所选完整输入重作接口（待后继） |
| W28 | Workspace链由workspace_resource_scope直接校验r28并消费原Context r27；其余pending／allocation／active／work／use／boundary／completion沿launcher委托，Execution仍校验r27 | r28/r27有限混合，不标为r29/r30/r31/r33/r34/r36；C4逐边归并并保持事实归属与原子性 |
| C29 | resource_completion直接校验r29并委托旧completion链；cleanup_dispatch→resource、endpoint→dispatch，继续存在r28/r27下游校验 | 最新局部也非纯r29完整闭包；C3补来源／current／failure，C4再统一当前输入 |

逐项链接中“入口”为实际run.py（identity为validate.py），“锁”为存在的pins.py；
它们指向可独立阅读的具体锁／loader，不是对所有依赖已执行的声明。所有候选的README
及ENCODING仍保留其自己范围；源索引和此表共同定义迁移目标。静态检查只核对既有
FILES／UPSTREAM／SOURCES字面SHA256条目，catalog／bootstrap和运行时真实性另按其
原入口核验；完整r36设计输入在独立源表固定，不从这些旧锁拼接；上表r29只描述旧素材来源，
不代表已迁移。现有110行的素材/类别/主目标不变，不据新选择把任一素材标为已满足
r36；旧r29理由只在原范围作参考，所有素材的r36适配与依赖证明仍待C4逐项核验。

本次处置计数：选用改编55、归并46、验证参考7、排除2。计数只表示素材取舍。

| 候选 | 处置 | 唯一主目标 | 旧输入与实际入口 | 理由／后继责任 |
|---|---|---|---|---|
| [accounting_application_v1](../../spec/contract/candidates/accounting_application_v1/README.md) | 选用改编 | B12 | P27 [入口](../../spec/contract/candidates/accounting_application_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [admission_v1](../../spec/contract/candidates/admission_v1/README.md) | 选用改编 | B02 | P27 [入口](../../spec/contract/candidates/admission_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [applicability_v1](../../spec/contract/candidates/applicability_v1/README.md) | 选用改编 | B00 | P26 [入口](../../spec/contract/candidates/applicability_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [approval_v1](../../spec/contract/candidates/approval_v1/README.md) | 选用改编 | B03 | P27 [入口](../../spec/contract/candidates/approval_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [artifact_scan_v1](../../spec/contract/candidates/artifact_scan_v1/README.md) | 选用改编 | B14 | P27 [入口](../../spec/contract/candidates/artifact_scan_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [artifact_v1](../../spec/contract/candidates/artifact_v1/README.md) | 选用改编 | B10 | P27 [入口](../../spec/contract/candidates/artifact_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [authorization_v1](../../spec/contract/candidates/authorization_v1/README.md) | 选用改编 | B03 | P27 [入口](../../spec/contract/candidates/authorization_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [budget_v1](../../spec/contract/candidates/budget_v1/README.md) | 选用改编 | B11 | P27 [入口](../../spec/contract/candidates/budget_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [capability_completion_v1](../../spec/contract/candidates/capability_completion_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/capability_completion_v1/run.py) | 由独立Capability Operation Authority写operation／completion；不归Capability Governance或Dispatch writer |
| [capability_v1](../../spec/contract/candidates/capability_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/capability_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [capacity_v1](../../spec/contract/candidates/capacity_v1/README.md) | 选用改编 | B12 | P27 [入口](../../spec/contract/candidates/capacity_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [child_result_consumption_v1](../../spec/contract/candidates/child_result_consumption_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/child_result_consumption_v1/run.py) [锁](../../spec/contract/candidates/child_result_consumption_v1/pins.py) | 真实child结果来源归入直接child消费；不保留另一个树状态入口 |
| [cleanup_dispatch_v1](../../spec/contract/candidates/cleanup_dispatch_v1/README.md) | 归并 | B09 | C29 [入口](../../spec/contract/candidates/cleanup_dispatch_v1/run.py) [锁](../../spec/contract/candidates/cleanup_dispatch_v1/pins.py) | BP04 Dispatch Reliability唯一写cleanup attempt／knowledge；不归Capability Dispatch或Resource结算writer |
| [cleanup_endpoint_v1](../../spec/contract/candidates/cleanup_endpoint_v1/README.md) | 归并 | B09 | C29 [入口](../../spec/contract/candidates/cleanup_endpoint_v1/run.py) [锁](../../spec/contract/candidates/cleanup_endpoint_v1/pins.py) | 受保护端点独立本地序列化acceptance／effect／fence watermark；不写Dispatch／Resource事实，物理实现仍归App |
| [compatibility_v1](../../spec/contract/candidates/compatibility_v1/README.md) | 选用改编 | B20 | P27 [入口](../../spec/contract/candidates/compatibility_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [completion_publication_v1](../../spec/contract/candidates/completion_publication_v1/README.md) | 归并 | B16 | W28 [入口](../../spec/contract/candidates/completion_publication_v1/run.py) [锁](../../spec/contract/candidates/completion_publication_v1/pins.py) | 双路completion映射归入Outbox／Inbox，两个owner分别结算 |
| [composition_v1](../../spec/contract/candidates/composition_v1/README.md) | 选用改编 | B00 | P26 [入口](../../spec/contract/candidates/composition_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [content_safety_v1](../../spec/contract/candidates/content_safety_v1/README.md) | 选用改编 | B14 | P27 [入口](../../spec/contract/candidates/content_safety_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [context_guard_v1](../../spec/contract/candidates/context_guard_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/context_guard_v1/run.py) [锁](../../spec/contract/candidates/context_guard_v1/pins.py) | 当前安全与读guard归入Context每次消费 |
| [context_revision_issuance_v1](../../spec/contract/candidates/context_revision_issuance_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/context_revision_issuance_v1/run.py) [锁](../../spec/contract/candidates/context_revision_issuance_v1/pins.py) | 保留History来源发行规则，归并Context入口 |
| [context_v1](../../spec/contract/candidates/context_v1/README.md) | 选用改编 | B05 | P27 [入口](../../spec/contract/candidates/context_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [contract_composition_v1](../../spec/contract/candidates/contract_composition_v1/README.md) | 排除 | B19 | L27 [入口](../../spec/contract/candidates/contract_composition_v1/run.py) | 旧55目录／457文件包装器不选作当前发行器；C5重建当前明确闭包 |
| [conversation_governance_v1](../../spec/contract/candidates/conversation_governance_v1/README.md) | 归并 | B06 | L27 [入口](../../spec/contract/candidates/conversation_governance_v1/run.py) [锁](../../spec/contract/candidates/conversation_governance_v1/pins.py) | BP03治理消费归入Conversation／Memory，不复制隐私writer |
| [conversation_v1](../../spec/contract/candidates/conversation_v1/README.md) | 选用改编 | B06 | P27 [入口](../../spec/contract/candidates/conversation_v1/run.py) | Conversation投影与Memory原事实／source-cut按BP01分别保持；不假定Memory等于Context writer，C2缺唯一绑定就阻塞该行 |
| [credential_v1](../../spec/contract/candidates/credential_v1/README.md) | 选用改编 | B03 | P27 [入口](../../spec/contract/candidates/credential_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [data_handling_v1](../../spec/contract/candidates/data_handling_v1/README.md) | 选用改编 | B13 | P27 [入口](../../spec/contract/candidates/data_handling_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [dispatch_v1](../../spec/contract/candidates/dispatch_v1/README.md) | 选用改编 | B09 | P27 [入口](../../spec/contract/candidates/dispatch_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [environment_v1](../../spec/contract/candidates/environment_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/environment_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [evaluation_v1](../../spec/contract/candidates/evaluation_v1/README.md) | 选用改编 | B20 | P27 [入口](../../spec/contract/candidates/evaluation_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [evidence_v1](../../spec/contract/candidates/evidence_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/evidence_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [execution_authority_v1](../../spec/contract/candidates/execution_authority_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/execution_authority_v1/run.py) [锁](../../spec/contract/candidates/execution_authority_v1/pins.py) | 非创建授权消费归入全部适用执行转换 |
| [execution_completion_v1](../../spec/contract/candidates/execution_completion_v1/README.md) | 归并 | B04 | W28 [入口](../../spec/contract/candidates/execution_completion_v1/run.py) [锁](../../spec/contract/candidates/execution_completion_v1/pins.py) | work义务原子结算归入唯一Execution writer |
| [execution_matrix_trace_v1](../../spec/contract/candidates/execution_matrix_trace_v1/README.md) | 验证参考 | B04 | L27 [入口](../../spec/contract/candidates/execution_matrix_trace_v1/run.py) [锁](../../spec/contract/candidates/execution_matrix_trace_v1/pins.py) | 只覆盖18矩阵行，不替代r29或新选r36的完整原子义务 |
| [execution_publication_v1](../../spec/contract/candidates/execution_publication_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/execution_publication_v1/run.py) [锁](../../spec/contract/candidates/execution_publication_v1/pins.py) | 原执行观察映射归入同一client观察入口 |
| [execution_recovery_v1](../../spec/contract/candidates/execution_recovery_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/execution_recovery_v1/run.py) [锁](../../spec/contract/candidates/execution_recovery_v1/pins.py) | 当前恢复与checkpoint消费归入Execution |
| [execution_result_consumption_v1](../../spec/contract/candidates/execution_result_consumption_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/execution_result_consumption_v1/run.py) [锁](../../spec/contract/candidates/execution_result_consumption_v1/pins.py) | 结果来源归入Execution result转换 |
| [execution_terminal_trace_v1](../../spec/contract/candidates/execution_terminal_trace_v1/README.md) | 验证参考 | B04 | L27 [入口](../../spec/contract/candidates/execution_terminal_trace_v1/run.py) [锁](../../spec/contract/candidates/execution_terminal_trace_v1/pins.py) | 22选定终态predicate只作C2反向核验 |
| [execution_v1](../../spec/contract/candidates/execution_v1/README.md) | 选用改编 | B04 | P27 [入口](../../spec/contract/candidates/execution_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [export_v1](../../spec/contract/candidates/export_v1/README.md) | 选用改编 | B13 | P27 [入口](../../spec/contract/candidates/export_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [formal_activation_graph_v1](../../spec/contract/candidates/formal_activation_graph_v1/README.md) | 验证参考 | B08 | L27 [入口](../../spec/contract/candidates/formal_activation_graph_v1/run.py) [锁](../../spec/contract/candidates/formal_activation_graph_v1/pins.py) | 两成员图仅验证参考；规范完整依赖闭包仍纳入B08 |
| [formal_activation_set_consumption_v1](../../spec/contract/candidates/formal_activation_set_consumption_v1/README.md) | 归并 | B08 | L27 [入口](../../spec/contract/candidates/formal_activation_set_consumption_v1/run.py) [锁](../../spec/contract/candidates/formal_activation_set_consumption_v1/pins.py) | 完整激活集合消费归入Lifecycle；零target不省略Kernel |
| [formal_admission_consumption_v1](../../spec/contract/candidates/formal_admission_consumption_v1/README.md) | 归并 | B08 | L27 [入口](../../spec/contract/candidates/formal_admission_consumption_v1/run.py) [锁](../../spec/contract/candidates/formal_admission_consumption_v1/pins.py) | 正式admission仍归BP02 Formal Module Admission；当前BP05 Gate输入只作为独立前置消费 |
| [formal_admission_v1](../../spec/contract/candidates/formal_admission_v1/README.md) | 选用改编 | B08 | P27 [入口](../../spec/contract/candidates/formal_admission_v1/run.py) | BP02 Formal Module Admission Authority写formal admission／完整activation set；BP05的Gate pass只是前置，不代写admission |
| [formal_lifecycle_consumption_v1](../../spec/contract/candidates/formal_lifecycle_consumption_v1/README.md) | 归并 | B08 | L27 [入口](../../spec/contract/candidates/formal_lifecycle_consumption_v1/run.py) [锁](../../spec/contract/candidates/formal_lifecycle_consumption_v1/pins.py) | 生命周期限制归入同一正式资格消费 |
| [foundation_bridge_v1](../../spec/contract/candidates/foundation_bridge_v1/README.md) | 验证参考 | B00 | BR27 [入口](../../spec/contract/candidates/foundation_bridge_v1/run.py) [锁](../../spec/contract/candidates/foundation_bridge_v1/pins.py) | 旧r26到r27有限追溯不是r29或r31等价证明 |
| [freeze_v1](../../spec/contract/candidates/freeze_v1/README.md) | 选用改编 | B20 | P27 [入口](../../spec/contract/candidates/freeze_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [full_run_observation_v1](../../spec/contract/candidates/full_run_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/full_run_observation_v1/run.py) [锁](../../spec/contract/candidates/full_run_observation_v1/pins.py) | 整Run解析是观察规范入口，不按有限bundle另发公共API |
| [gate_v1](../../spec/contract/candidates/gate_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/gate_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [history_cut_issuance_v1](../../spec/contract/candidates/history_cut_issuance_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/history_cut_issuance_v1/run.py) [锁](../../spec/contract/candidates/history_cut_issuance_v1/pins.py) | cut生产／消费归入History入口 |
| [identity_v1](../../spec/contract/candidates/identity_v1/README.md) | 选用改编 | B00 | P26 [入口](../../spec/contract/candidates/identity_v1/validate.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [interpretation_safety_v1](../../spec/contract/candidates/interpretation_safety_v1/README.md) | 选用改编 | B14 | P27 [入口](../../spec/contract/candidates/interpretation_safety_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [joint_tree_result_observation_v1](../../spec/contract/candidates/joint_tree_result_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/joint_tree_result_observation_v1/run.py) [锁](../../spec/contract/candidates/joint_tree_result_observation_v1/pins.py) | 完整树joint cut归入同一观察，保留各owner独立cut |
| [lifecycle_v1](../../spec/contract/candidates/lifecycle_v1/README.md) | 选用改编 | B13 | P27 [入口](../../spec/contract/candidates/lifecycle_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [lineage_v1](../../spec/contract/candidates/lineage_v1/README.md) | 选用改编 | B00 | P26 [入口](../../spec/contract/candidates/lineage_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [module_lifecycle_v1](../../spec/contract/candidates/module_lifecycle_v1/README.md) | 选用改编 | B08 | P27 [入口](../../spec/contract/candidates/module_lifecycle_v1/run.py) | Module Lifecycle Authority独立写Module package／installation／activation，不与Provider或Skill生命周期合并 |
| [observability_v1](../../spec/contract/candidates/observability_v1/README.md) | 选用改编 | B17 | P27 [入口](../../spec/contract/candidates/observability_v1/run.py) | Observability Policy Authority独立写policy/profile；producer仅写自身stream，无领域事实writer |
| [offering_selection_v1](../../spec/contract/candidates/offering_selection_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/offering_selection_v1/run.py) | Offering Authority写Offering；Selection Authority独立写selection policy／decision，均非Governance或Operation writer |
| [operability_v1](../../spec/contract/candidates/operability_v1/README.md) | 选用改编 | B17 | P27 [入口](../../spec/contract/candidates/operability_v1/run.py) | Platform Event and Operability Authority独立写event／操作程序；源事实不转移 |
| [parent_context_binding_v1](../../spec/contract/candidates/parent_context_binding_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/parent_context_binding_v1/run.py) [锁](../../spec/contract/candidates/parent_context_binding_v1/pins.py) | 父Context权威来源绑定归入Context发行，不另设父owner |
| [parent_joint_source_binding_v1](../../spec/contract/candidates/parent_joint_source_binding_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/parent_joint_source_binding_v1/run.py) [锁](../../spec/contract/candidates/parent_joint_source_binding_v1/pins.py) | 联合Context／Workspace来源只作该入口的明确组合约束 |
| [parent_own_result_v1](../../spec/contract/candidates/parent_own_result_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/parent_own_result_v1/run.py) [锁](../../spec/contract/candidates/parent_own_result_v1/pins.py) | 父自有结果归入原Execution owner，不由child直接写 |
| [parent_resource_fencing_v1](../../spec/contract/candidates/parent_resource_fencing_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/parent_resource_fencing_v1/run.py) [锁](../../spec/contract/candidates/parent_resource_fencing_v1/pins.py) | 消费B15 fence证据归入Execution控制；不把scope fence当整树证明 |
| [parent_result_continuation_v1](../../spec/contract/candidates/parent_result_continuation_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/parent_result_continuation_v1/run.py) [锁](../../spec/contract/candidates/parent_result_continuation_v1/pins.py) | child成功结果与父继续归入原状态矩阵 |
| [parent_revocation_suspension_v1](../../spec/contract/candidates/parent_revocation_suspension_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/parent_revocation_suspension_v1/run.py) [锁](../../spec/contract/candidates/parent_revocation_suspension_v1/pins.py) | 保护性暂停归入Execution限制边；不授新effect |
| [parent_terminal_continuation_v1](../../spec/contract/candidates/parent_terminal_continuation_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/parent_terminal_continuation_v1/run.py) [锁](../../spec/contract/candidates/parent_terminal_continuation_v1/pins.py) | 失败／取消child结果归入同一继续矩阵 |
| [parent_workspace_binding_v1](../../spec/contract/candidates/parent_workspace_binding_v1/README.md) | 归并 | B05 | L27 [入口](../../spec/contract/candidates/parent_workspace_binding_v1/run.py) [锁](../../spec/contract/candidates/parent_workspace_binding_v1/pins.py) | 父Workspace绑定归入原Context来源协议 |
| [privacy_v1](../../spec/contract/candidates/privacy_v1/README.md) | 选用改编 | B13 | P27 [入口](../../spec/contract/candidates/privacy_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [production_activation_consumption_v1](../../spec/contract/candidates/production_activation_consumption_v1/README.md) | 验证参考 | B20 | L27 [入口](../../spec/contract/candidates/production_activation_consumption_v1/run.py) [锁](../../spec/contract/candidates/production_activation_consumption_v1/pins.py) | 非空fixture仅参考；正式生产完整激活消费规则仍保留 |
| [production_dependency_consumption_v1](../../spec/contract/candidates/production_dependency_consumption_v1/README.md) | 验证参考 | B20 | L27 [入口](../../spec/contract/candidates/production_dependency_consumption_v1/run.py) [锁](../../spec/contract/candidates/production_dependency_consumption_v1/pins.py) | 两成员production组合仅参考；规范依赖消费仍保留 |
| [production_v1](../../spec/contract/candidates/production_v1/README.md) | 选用改编 | B20 | P27 [入口](../../spec/contract/candidates/production_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [proof_history_capacity_v1](../../spec/contract/candidates/proof_history_capacity_v1/README.md) | 排除 | B19 | L27 [入口](../../spec/contract/candidates/proof_history_capacity_v1/run.py) | 旧完整proof的私有容量／carriage编码不选作规范跨owner证据格式；C3/C5另定受保护可验证引用 |
| [protective_intent_v1](../../spec/contract/candidates/protective_intent_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/protective_intent_v1/run.py) [锁](../../spec/contract/candidates/protective_intent_v1/pins.py) | 暂停intent发布／接收／最终观察归入B16到B18单一映射 |
| [provider_convergence_v1](../../spec/contract/candidates/provider_convergence_v1/README.md) | 选用改编 | B15 | P27 [入口](../../spec/contract/candidates/provider_convergence_v1/run.py) | Provider Convergence Authority独立写callback／physical delivery／migration；归组B15不合并Resource writer |
| [provider_lifecycle_v1](../../spec/contract/candidates/provider_lifecycle_v1/README.md) | 选用改编 | B08 | P27 [入口](../../spec/contract/candidates/provider_lifecycle_v1/run.py) | Provider Lifecycle Authority独立写Provider configuration／activation，不与Module或Skill生命周期合并 |
| [provider_v1](../../spec/contract/candidates/provider_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/provider_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [publication_v1](../../spec/contract/candidates/publication_v1/README.md) | 选用改编 | B16 | P27 [入口](../../spec/contract/candidates/publication_v1/run.py) | 原source／consumer领域writer、Publication Reliability与Inbox Reliability分别提交各自事实；不合并跨owner事务 |
| [recovery_bridge_v1](../../spec/contract/candidates/recovery_bridge_v1/README.md) | 归并 | B15 | L27 [入口](../../spec/contract/candidates/recovery_bridge_v1/run.py) [锁](../../spec/contract/candidates/recovery_bridge_v1/pins.py) | 迁移恢复只消费独立BP01／BP04结果，不再建recovery owner |
| [reliability_v1](../../spec/contract/candidates/reliability_v1/README.md) | 选用改编 | B16 | P27 [入口](../../spec/contract/candidates/reliability_v1/run.py) | Reliability Profile Authority独立发行profile；归组B16不合并Publication／Inbox或BP05 Gate结果writer |
| [resource_completion_v1](../../spec/contract/candidates/resource_completion_v1/README.md) | 归并 | B15 | C29 [入口](../../spec/contract/candidates/resource_completion_v1/run.py) [锁](../../spec/contract/candidates/resource_completion_v1/pins.py) | use／orphan／清理Binding与准入归入唯一Resource writer |
| [resource_handoff_v1](../../spec/contract/candidates/resource_handoff_v1/README.md) | 归并 | B15 | L27 [入口](../../spec/contract/candidates/resource_handoff_v1/run.py) [锁](../../spec/contract/candidates/resource_handoff_v1/pins.py) | 资源交接／Provider迁移归入Resource协议 |
| [resource_lifecycle_v1](../../spec/contract/candidates/resource_lifecycle_v1/README.md) | 选用改编 | B15 | P27 [入口](../../spec/contract/candidates/resource_lifecycle_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [result_cut_resolution_v1](../../spec/contract/candidates/result_cut_resolution_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/result_cut_resolution_v1/run.py) [锁](../../spec/contract/candidates/result_cut_resolution_v1/pins.py) | 结果cut来源解析归入观察入口，保留原authoritative来源 |
| [result_observation_v1](../../spec/contract/candidates/result_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/result_observation_v1/run.py) [锁](../../spec/contract/candidates/result_observation_v1/pins.py) | root结果发布／重连归入同一观察协议 |
| [selection_consumption_v1](../../spec/contract/candidates/selection_consumption_v1/README.md) | 归并 | B07 | L27 [入口](../../spec/contract/candidates/selection_consumption_v1/run.py) [锁](../../spec/contract/candidates/selection_consumption_v1/pins.py) | Context／Dispatch分别消费选择，选择事实只由BP02持有 |
| [semantic_usage_consumption_v1](../../spec/contract/candidates/semantic_usage_consumption_v1/README.md) | 归并 | B11 | L27 [入口](../../spec/contract/candidates/semantic_usage_consumption_v1/run.py) [锁](../../spec/contract/candidates/semantic_usage_consumption_v1/pins.py) | 语义来源归入Usage；操作成功不推出零用量或封账 |
| [settlement_v1](../../spec/contract/candidates/settlement_v1/README.md) | 选用改编 | B11 | P27 [入口](../../spec/contract/candidates/settlement_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [shared_evidence_group_v1](../../spec/contract/candidates/shared_evidence_group_v1/README.md) | 验证参考 | B19 | L27 [入口](../../spec/contract/candidates/shared_evidence_group_v1/run.py) [锁](../../spec/contract/candidates/shared_evidence_group_v1/pins.py) | 合并证据组仅验证参考；每个Result／subject仍独立 |
| [skill_lifecycle_v1](../../spec/contract/candidates/skill_lifecycle_v1/README.md) | 选用改编 | B08 | P27 [入口](../../spec/contract/candidates/skill_lifecycle_v1/run.py) | Skill Lifecycle Authority独立写Skill lifecycle；Interoperability Mapping Authority另写逐方向mapping，均不归Module或Provider writer |
| [skill_safety_v1](../../spec/contract/candidates/skill_safety_v1/README.md) | 选用改编 | B14 | P27 [入口](../../spec/contract/candidates/skill_safety_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [skill_v1](../../spec/contract/candidates/skill_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/skill_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [subject_v1](../../spec/contract/candidates/subject_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/subject_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [surface_v1](../../spec/contract/candidates/surface_v1/README.md) | 选用改编 | B00 | P26 [入口](../../spec/contract/candidates/surface_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [test_qualification_v1](../../spec/contract/candidates/test_qualification_v1/README.md) | 选用改编 | B08 | P27 [入口](../../spec/contract/candidates/test_qualification_v1/run.py) | BP02 Test Admission与Compatibility Qualification分别写受限test admission／qualification，BP05只提供所需Witness／Evidence／Gate输入 |
| [transformation_v1](../../spec/contract/candidates/transformation_v1/README.md) | 选用改编 | B07 | P27 [入口](../../spec/contract/candidates/transformation_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [tree_observation_v1](../../spec/contract/candidates/tree_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/tree_observation_v1/run.py) [锁](../../spec/contract/candidates/tree_observation_v1/pins.py) | 固定树／WorkOrder组合归入单一完整观察入口；不把有界fixture形状当平台全集 |
| [tree_result_observation_v1](../../spec/contract/candidates/tree_result_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/tree_result_observation_v1/run.py) [锁](../../spec/contract/candidates/tree_result_observation_v1/pins.py) | 固定树／WorkOrder组合归入单一完整观察入口；不把有界fixture形状当平台全集 |
| [tree_workorder_result_v1](../../spec/contract/candidates/tree_workorder_result_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/tree_workorder_result_v1/run.py) [锁](../../spec/contract/candidates/tree_workorder_result_v1/pins.py) | 固定树／WorkOrder组合归入单一完整观察入口；不把有界fixture形状当平台全集 |
| [usage_adjustment_v1](../../spec/contract/candidates/usage_adjustment_v1/README.md) | 选用改编 | B11 | P27 [入口](../../spec/contract/candidates/usage_adjustment_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [usage_v1](../../spec/contract/candidates/usage_v1/README.md) | 选用改编 | B11 | P27 [入口](../../spec/contract/candidates/usage_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [witness_applicability_v1](../../spec/contract/candidates/witness_applicability_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/witness_applicability_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [witness_execution_v1](../../spec/contract/candidates/witness_execution_v1/README.md) | 选用改编 | B19 | P27 [入口](../../spec/contract/candidates/witness_execution_v1/run.py) | 保留该领域基础规则／反例素材；按当前完整输入重作定义与consumer核验（待后继） |
| [workorder_observation_v1](../../spec/contract/candidates/workorder_observation_v1/README.md) | 归并 | B18 | L27 [入口](../../spec/contract/candidates/workorder_observation_v1/run.py) [锁](../../spec/contract/candidates/workorder_observation_v1/pins.py) | 固定树／WorkOrder组合归入单一完整观察入口；不把有界fixture形状当平台全集 |
| [workorder_result_consumption_v1](../../spec/contract/candidates/workorder_result_consumption_v1/README.md) | 归并 | B04 | L27 [入口](../../spec/contract/candidates/workorder_result_consumption_v1/run.py) [锁](../../spec/contract/candidates/workorder_result_consumption_v1/pins.py) | root结果传播到WorkOrder归入唯一Execution writer |
| [workspace_active_v1](../../spec/contract/candidates/workspace_active_v1/README.md) | 归并 | B05 | W28 [入口](../../spec/contract/candidates/workspace_active_v1/run.py) [锁](../../spec/contract/candidates/workspace_active_v1/pins.py) | active归入Context assignment，当前资格分别核验 |
| [workspace_allocation_v1](../../spec/contract/candidates/workspace_allocation_v1/README.md) | 归并 | B15 | W28 [入口](../../spec/contract/candidates/workspace_allocation_v1/run.py) [锁](../../spec/contract/candidates/workspace_allocation_v1/pins.py) | allocation／holder Binding归入Resource，不发行active |
| [workspace_boundary_v1](../../spec/contract/candidates/workspace_boundary_v1/README.md) | 归并 | B05 | W28 [入口](../../spec/contract/candidates/workspace_boundary_v1/run.py) [锁](../../spec/contract/candidates/workspace_boundary_v1/pins.py) | merge消费assignment归入原Context事务边界 |
| [workspace_pending_v1](../../spec/contract/candidates/workspace_pending_v1/README.md) | 归并 | B05 | W28 [入口](../../spec/contract/candidates/workspace_pending_v1/run.py) [锁](../../spec/contract/candidates/workspace_pending_v1/pins.py) | pending归入Context assignment，来源Run／Resource只读 |
| [workspace_resource_scope_v1](../../spec/contract/candidates/workspace_resource_scope_v1/README.md) | 归并 | B15 | W28 [入口](../../spec/contract/candidates/workspace_resource_scope_v1/run.py) [锁](../../spec/contract/candidates/workspace_resource_scope_v1/pins.py) | 资源键claim／planned归入唯一Resource namespace |
| [workspace_use_v1](../../spec/contract/candidates/workspace_use_v1/README.md) | 归并 | B15 | W28 [入口](../../spec/contract/candidates/workspace_use_v1/run.py) [锁](../../spec/contract/candidates/workspace_use_v1/pins.py) | 单次Lease-use归入Resource，不改Execution／Context |
| [workspace_work_v1](../../spec/contract/candidates/workspace_work_v1/README.md) | 归并 | B04 | W28 [入口](../../spec/contract/candidates/workspace_work_v1/run.py) [锁](../../spec/contract/candidates/workspace_work_v1/pins.py) | 单次work准入归入Execution，不授Lease使用或merge |

有限首次安装的原委任／custody／current／合法输入、closure／handoff consumer
尚无当前合格实现，现有 110 素材不会因选择新 profile 自动提供这些能力。
缺项进入原 owner 的 C2/C3/C4，不造第 111 个伪 producer，也不把旧 provider
凭据或 SQLite 根当真实 authority；不因此变更原四类处置／唯一目标。

## 迁移与停止边界

所有110项去向已选，未发行任何一项旧字节。基元改编和组合归并必须通过C2完整语义
对照，不能按行数或旧pass直接完成C4。当前事实source、消息版本、codec和持久格式
分别锁定；同一规范入口只有一份当前定义，禁止留下旧wrapper支持矩阵来制造兼容负担。
CT56包装器由C5当前内容闭包替代；CT74私有carriage只保留反例设计价值，受保护原始
证据／引用的真实性及consumer验证关系属于B19/B09/B15对应C3，未因排除而延期豁免。
完整源15成员／60ADR是C2入口，库存缺项直接开C3/C4，而不是再追加一个局部目录掩盖。
