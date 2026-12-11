# CT541 r36 Workspace 合并的 ContentSafetyDecision

`accepted`（有限 C3）。承接 [CT540](CT540_R36_WORKSPACE_HANDLING_PREDICATES.md)。

## 范围与权威

按 [CT312](CT312_R36_CONTRACT_INPUT_SELECTION.md) 选定的 accepted r36，核 member02
第 278–286 行、member06 第 11–27、69–104 行、member07 第 90–125 行、member11
第 36、42 行及 `ADR-BP03R3-001-R1`。适用时，Workspace 合并入口消费 Content Safety
Authority 的精确 `ContentSafetyDecision`。本片比较该决定的作用域、结果和 digest，
核有序分类覆盖及预选的 `PrivacyBasisDecision`、`DataRetentionDecision`、
`ExportEligibilityDecision` 三条当前原决定与各自原 cut。三类引用采用现存环境候选的
类型对应，作用域沿用 CT540 的 Workspace 类型。`satisfied` 为原决定正向值，精确拒绝
和证据未知沿用 CT540 的比较结果。不适用仍以原规则显式选择。

验证采用合成来源。原生全量载荷、BP01 内容角色与指令优先级、真实来源认证、分类证据、
当次有效期、唯一当前头、合法读取和写入等由其原 owner 及相应阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 |
|---|---|---|---|
| O-05-0322 | B5-W0275 | workspace | partial，核适用内容安全决定的原结果和独立前驱。 |
| O-05-0328 | B5-W0281 | workspace | partial，在同次待执行动作比较原内容安全决定引用。 |

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`，
及 `spec/contract/source_inputs/workspace_writer_r36/` 下的 `handling_coverage.py`、
`test_merge_preconditions.py`、`README.md`。

CPython 3.13.16 默认断言模式验证 Workspace 定向和 approval-use 组合。分别核原生值、
错误类型及发行者、上游遗漏、重排、旧版本、当次观察和下游引用替代。核两组来源、原父、
工作与原矩阵、白名单、链接和 `git diff --check`。两位独立只读 reviewer 审精确候选。
权威漂移或 P1/P2 开放时暂停接受。用新显式提交回滚，偏差与余项随验收记录。

## 验收

CPython 3.13.16 默认断言模式下 Workspace 定向 53/53，含 approval-use 的组合
179/179。两位独立 reviewer 各通过定向 53/53，并分别通过 52 项和 98 项独立合成断言。
八条白名单路径、两组来源与工作映射、13 处相对链接和 Git 空白检查通过。

两路审查各为 P1/P2/P3 0/0/1。语义 P3 为仓内尚缺同签发者错误决定类型、Safety 原 cut
漂移和不同端点动作的直接回归。结构 P3 为仓内尚缺同步更新选定前驱、Handling 与 OAD
却沿用旧 Safety 摘要的回归。独立断言已验证这些情况均返回 `unresolved`。

无实施偏差。两组原父与工作仍为 `open`，原案例为 `not_executed`，原矩阵为 `out`。
