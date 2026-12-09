# CT538 r36 Workspace 合并动作前置

`accepted`（有限 C3）。承接 [CT537](CT537_R36_WORKSPACE_ENDPOINT_ORDER.md)。

## 范围与权威

按 CT312 选定的 accepted r36，采用 member02 第 176–181、278–305 行、member04
第 104–138、882–903 行、member06 第 69–103 行、member11 第 36、42 行及
ADR-BP01-006-R1。通过 CT537
比较三条准入、holder 和端点顺序后，在同一个精确动作绑定独立选定的最终 OAD、
当前授权政策的适用性和各原谓词。WorkOrder/Run grant、政策、用途及普通
Handling 必需。Approval、Credential、sharing 由当次政策显式选择，跨 Workspace
合并须有 sharing 及兼容 lineage。当次适用性绑定各角色是否必需。Credential 为
最终 OAD 的后继输入，动作消费检查其精确上游 OAD 及适用 Approval。Handling
观察核精确所选引用、动作、当前状态和允许结果，原始 representation、environment
和 classification coverage 的完整验证仍待后继。

独立复核 Context 的目标 head、贡献覆盖、lineage 兼容观察和合并策略。贡献 cut 按
请求顺序完整绑定来源 Workspace、治理 head、lineage、可见性和 provenance。
跨 ClientApplication 或 Tenant 直接拒绝。缺失、未知、拒绝、过时及错配均阻止正向比较。
观察采用作为前置提供的归一化原来源，实际授权评估、认证、合法读取与真实时点复验
按对应阶段验收。旧 W28 候选的独立否定断言用于选取回归场景，复用 CT536/537 的
类型与比较入口。本片输出比较结果，实际合并提交、持久化和正式 Gate 留在各自阶段。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，正向准入与 Lease 仍须核当前授权、sharing、Credential、覆盖和合并策略。 |
| O-05-0328 | B5-W0281 | workspace | partial，在同一待执行合并组合 CT537 顺序与独立授权、Context 前置。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md`，及
`spec/contract/source_inputs/workspace_writer_r36/` 下的
`README.md`、`merge_preconditions.py`、`test_merge_preconditions.py`。

本机 CPython 3.13.16 默认断言模式运行 Workspace 定向及与 approval-use 的组合。
验证各谓词独立失败、适用性、OAD 与 Handling 绑定、端点动作与来源切点错配、
head 漂移、贡献遗漏/重排、跨 lineage 和合并策略拒绝。核原表、路径、链接与
`git diff --check`。两位独立只读 reviewer 核精确候选。若来源漂移或 P1/P2 未关闭，
保留差异并暂停接受。回滚使用新显式提交，偏差和余项随验收记录。

## 验收

本机 CPython 3.13.16 默认断言模式下 Workspace 定向 38/38，含 approval-use 的
组合 164/164。两路独立终审从精确候选复验定向 38/38。8 条白名单路径、
两组原父与工作映射、本地链接及 `git diff --check` 通过。

审查后补齐 Credential 的原签发者、精确上游 OAD 与适用 Approval。上游 grant
及 Handling 用各自的观察形状，拒绝反向引用。贡献 cut 固定原 Workspace、治理
head、lineage、可见性与 provenance。跨 Workspace 增加独立当前兼容观察。
两路终审 P1/P2/P3 均为 0/0/1。

P3 包括兼容观察缺失、过时及 cut 错配的仓内状态断言，以及 approval-use 和
Credential 来源接口的 Approval 签发者字面映射。终审已独立确认三种兼容问题
均返回 `unresolved`。本机使用现有 CPython 3.13.16。原父与工作为 `open`，
案例为 `not_executed`，原矩阵为 `out`。Handling 的完整表示、环境及分类覆盖，
以及实际原来源、受保护读取和动作事务仍待验收。
