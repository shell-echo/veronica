# CT443 r36 BP00 OAD/use 原子追溯

`accepted`（有限 C2）。核定 accepted r36 member01 第 27 行中 Operation
Authorization 与 approval-use 的职责、同键序列化和有限额度原子提交。

## 范围与权威输入

CT312 选定的完整 accepted r36 为输入。使用 member01 第 27 行，member04
第 759–864 行和有效 ADR-BP03-002-R2 对应分配。沿用 CT315 的原文、工作
和处置表。BP03 source-trust/read policy 沿既有治理，仅核其与有限额度写入
的分界。使用 CT434 的 O-00-0414 及已有 C3 子片对照实际消费范围。

在既有 OAD/use 处置页分列适用阶段、各原子成员、拒绝或未知条件、owner 和
待实现的 C3 关系。保持旧原父、A1–A15 和原始 CSV 状态。真实 source/current、
合法读取、物理事务、fencing、运行 Gate、C4–C7 与生产成熟度按原条件验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md` 和
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。

从原文推导治理与 grant 前置、共同 key 和独立 slot、reservation、有限和
非有限 OAD、release、重放及 actual 消费。核对精确原文、direct/context
双向关系、原状态、链接、白名单和 `git diff --check`。两位独立 reviewer 只读
复核精确候选。输入漂移、owner 或适用性无法证明时停受影响接受。P1/P2
归零后接受，P3 记剩余风险。回滚用新显式提交。

## 验收

50 行关联 24 个既有工作。核对 55 条唯一工作与来源直接关系、38 个精确 r36 引文、
原状态、五路径、链接及 `git diff --check`。片内为文档变更，按相关实现核对已有
r31 journal 和 r36 Provider OAD 内容关系的证据范围。

首轮审查发现部分直接来源不足以支撑行内断言，以及缺少分别核对 reservation 与
有限额度 OAD 的 allocation。修订后独立语义与结构复审均为 P1/P2/P3 0/0/0，
无偏差或 P3 剩余项。原 139 父、43 个工作与 A1–A15 保持 `open` / `not_executed`。
原 OAD 发行、有限额度事务与实际消费仍待实现及验证。
