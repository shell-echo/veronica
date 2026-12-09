# CT545 r36 Workspace 合并的 Context 来源追溯

`accepted`（有限 C2）。承接 [CT544](CT544_R36_WORKSPACE_SAFETY_DECISION_HISTORY.md)。

## 范围与权威

沿用 CT312 选定的 accepted r36。追溯 BP01 的原贡献切点、治理头、声明角色和指令
优先级，及 Content Safety Authority 发行和 Workspace 合并消费时各自的检查。只覆盖
一个适用内容安全的 AgentRun 单次合并。交付为原文与既有工作的追溯，以及 Context
查询的验收输入。真实来源接线、存储选型、信任配置、正式 Conformance 和实际写入归后继。
[C1 输入选择](CT312_R36_CONTRACT_INPUT_SELECTION.md)

## 原文与工作

member02 第 148–153 行规定 ExecutionContext 回指一次 attempt 的不可变来源，保留
provenance、信任分类、显式优先级及目标表示。第 162–168 行要求在源撤销、授权或分类漂移、
目标变化时重评消费。第 176–180 行规定 Workspace 贡献从同一不可变切点和治理头读入，
并限制跨边界合并。第 211–218 行将精确不可变贡献／fork 切点和预期目标头绑定到 assignment。
[Context Engineering](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L148) ·
[Workspace 原文](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L176) ·
[Assignment](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L211)

member07 第 19–27 行保留 BP01 的切点、角色和优先级权威。第 92–108 行要求原样绑定
BP01 声明角色和精确优先级引用。第 110–112 行明确这两项事实仍由 BP01 决定。
表中直接来源保留工作表列明的 ADR 归属，原表仍保存上下文来源。
[权威边界](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md#L19) ·
[Content Safety](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md#L92) ·
[ADR 载荷](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L2687) ·
[ADR 权威边界](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md#L2713)

member02 第 278–286 行要求在真实动作处核各原来源和独立当前谓词。member11 第 36、42 行
分别要求独立拒绝和端点失败闭合。下面两条是整体场景中与本片有关的断言。
[实际动作](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md#L278) ·
[验收场景](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md#L29)

| 原父 | 工作 | 阶段 | 当前直接来源 | 后继核查 |
|---|---|---|---|---|
| O-01-0118 | BR36-P-0118 | Context Engineering / ExecutionContext | BR36-M02-U0020 | ExecutionContext 生产者和读方各核同一 attempt 与精确不可变来源。 |
| O-01-0119 | BR36-P-0119 | Context Engineering / ExecutionContext | BR36-M02-U0020 | 生产者保留原来源 provenance，消费方检查其与选定来源的关系。 |
| O-01-0120 | BR36-P-0120 | Context Engineering / ExecutionContext | BR36-M02-U0020 | 保留选定来源的信任分类。BP03R2 的适用分类判断另行核验。 |
| O-01-0121 | BR36-P-0121 | Context Engineering / ExecutionContext | BR36-M02-U0020 | 用 BP01 选定的精确优先级解释冲突指令。 |
| O-01-0122 | BR36-P-0122 | Context Engineering / ExecutionContext | BR36-M02-U0020 | 读取和消费核同一 Context 目标表示。 |
| O-01-0195 | BR36-P-0195 | Workspace and results / Workspace contribution consumption | BR36-M02-U0025 | 从 BP01 披露结果核验同一不可变 Workspace 贡献切点。 |
| O-01-0196 | BR36-P-0196 | Workspace and results / Workspace contribution consumption | BR36-M02-U0025 | 解析该贡献切点同时绑定的治理头。 |
| O-01-0204 | BR36-P-0204 | Workspace and results / Workspace.merge | BR36-M02-U0025 | 只换源 ClientApplication 时拒绝。 |
| O-01-0205 | BR36-P-0205 | Workspace and results / Workspace.merge | BR36-M02-U0025 | 只换源 Tenant 时拒绝。 |
| O-01-0206 | BR36-P-0206 | Workspace and results / Workspace.merge | BR36-M02-U0025 | 同产品同租户跨 Workspace 时核适用政策和兼容 lineage。 |
| O-03R3-0006 | BT-W0006 | scope-authority | R7S-M07-U0009 | BP01 决定 Context 切点，R3 解析原引用。 |
| O-03R3-0007 | BT-W0007 | scope-authority | R7S-M07-U0009 | BP01 声明对应贡献的角色，R3 核原出处。 |
| O-03R3-0008 | BT-W0008 | scope-authority | R7S-M07-U0009 | BP01 决定指令优先级，R3 核原出处。 |
| O-03R3-0435 | BT-W0435 | content-safety | R7S-M07-U0028、R7S-MD-U0984 | Content Safety 决定的不可变载荷绑定该 BP01 声明角色。 |
| O-03R3-0436 | BT-W0436 | content-safety | R7S-M07-U0028、R7S-MD-U0984 | 同一决定绑定精确的 BP01 优先级引用。 |
| O-03R3-0454 | BT-W0454 | content-safety | R7S-M07-U0035、R7S-MD-U0987 | 即使安全决定满足，BP01 仍是声明角色的原权威。 |
| O-03R3-0455 | BT-W0455 | content-safety | R7S-M07-U0035、R7S-MD-U0987 | 即使安全决定满足，优先级仍以 BP01 原输入为准。 |
| O-05-0322 | B5-W0275 | workspace | M11-U0014 | 有效 assignment 和 Lease 下，单独验证当前 sharing、coverage 或 merge policy 的拒绝。 |
| O-05-0328 | B5-W0281 | workspace | M11-U0020 | 保持端点对当前 assignment 和物理 fencing 的独立验收。 |

[BP01 来源](contract_foundation/traceability/r36_bp01_remaining_sources.csv) ·
[原父](contract_foundation/traceability/bp01_obligations.csv) ·
[处置](contract_foundation/traceability/r36_bp01_remaining_disposition.csv) ·
[工作](contract_foundation/traceability/r36_bp01_remaining_work.csv)

[BP03R3 来源](contract_foundation/traceability/r36_bp03r3_sources.csv) ·
[原父](contract_foundation/traceability/bp03r3_obligations.csv) ·
[处置](contract_foundation/traceability/r36_bp03r3_disposition.csv) ·
[工作](contract_foundation/traceability/r36_bp03r3_work.csv)

[BP05 来源](contract_foundation/traceability/r36_bp05_remaining_sources.csv) ·
[原父](contract_foundation/traceability/bp05_obligations.csv) ·
[处置](contract_foundation/traceability/r36_bp05_remaining_disposition.csv) ·
[工作](contract_foundation/traceability/r36_bp05_remaining_work.csv)

## Context 查询的验收输入

以独立选定的当次 merge／assignment 的贡献切点、目标 Workspace 和预期目标头为比较
基线。受保护查询须从 BP01 原来源取得每个贡献的不可变切点与该切点绑定的源治理头，
以及适用的原声明角色与优先级引用。历史切点可以保留。当前选择、适用的读取与分享、
授权、分类和目标在实际边界仍分别核验。按普通读取使用属于该读的 Handling、最终
OAD 和原 owner 当次披露。查询证据需覆盖原权威、精确 Ref／revision／Digest、查询和
消费者、表示、当次 trust/policy、来源自己的切点、限制及显式缺口。member04 的受限
OAD 来源读取提供认证参考，普通 Context 读取沿 member06 的授权顺序。
[普通读取](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md#L88) ·
[消费复核](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md#L134) ·
[认证参考](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L480) ·
[受保护读比较](CT543_R36_WORKSPACE_SAFETY_SOURCE_READS.md)

下一片接入 BP01 查询入口，有限验证可使用独立供给的本地数据。先核原披露的贡献切点、
治理头及其摘要绑定，对照独立选定的 `ContextSelection` 和 assignment，再归一到
`ContextObservation`。同一受保护 BP01 查询的声明角色与优先级进入 CT543 Context
读取支路。组合入口核两处观察回指同一原 BP01 披露切点及同一组精确贡献切点。
CT543 响应当前覆盖声明角色、优先级和状态。治理头及其原披露由后继补齐。
[贡献和治理头比较](../spec/contract/source_inputs/workspace_writer_r36/merge_preconditions.py#L215) ·
[CT543 响应编码](../spec/contract/source_inputs/workspace_writer_r36/safety_source_access.py#L77)

在组合入口用完整查询做正向对照，保持 CT543 原角色及优先级比较有效时单独替换源治理头，
验证正向结果停止。分别覆盖贡献切点、角色或优先级错配、披露拒绝、来源缺失、已知漂移、
当次信任未知及历史回放。测试数据提供有限查询和比较证据。目标环境需另行核服务配置和
实际动作。CT543 目前按独立回调接入证据，CT544 的 SQLite 仓
仅持有 Content Safety 决定。CT94 与 CT60 的 r27 候选分别提供 History 支撑的 Context
提案和本地消费检查。CT60 接入 CT59 的受保护查询，适用单个 Conversation 或 Memory 来源。
迁移前需按 r36 重验来源与用途。
[候选处置](contract_foundation/CANDIDATE_DISPOSITION.md) ·
[CT94 入口](../spec/contract/candidates/context_revision_issuance_v1/README.md) ·
[Context guard 入口](../spec/contract/candidates/context_guard_v1/README.md)

## 所有权、验证、停止和回滚

主会话是唯一 writer。白名单为本计划、`plans/README.md`、`STATUS.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`plans/contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md`。

核 accepted 原文位置、原父与处置、工作和直接来源的双向关系，以及实际路径、相对链接
和 `git diff --check`。两个独立只读 reviewer 从原文出发审精确候选的语义和结构。
权威输入漂移、归属不明或 P1/P2 未关闭时暂停本片验收。回滚使用新的显式提交。
偏差及剩余风险随验收记录。

## 验收

19 组原父、处置及工作一一对应。23 条直接关系双向一致，9 段来源与 accepted r36
原文逐字相符，36 处新增相对链接和五条白名单路径通过。Git 空白检查通过。
语义和结构终审的 P1/P2/P3 均为 0/0/0。首审的治理头覆盖缺口已补为同一 BP01
披露的两条核验路径及组合反例。

首审 P3 余项为原角色／优先级与合并选择的表述区分，以及 CT94 的 r27 能力概述。
CT94 还在合资格的局部路径发行 Context 与当前槽，并保留未传输的发布意图。
后继引用表中五项 ExecutionContext 要求时需保留其原载体。

无实施偏差。19 个原父和工作保持 `open`，原案例为 `not_executed`。
BP01 查询接线及运行验证按后继切片验收。
