# CT464 r36 OAD 实际消费原子追溯

`in_progress`（有限 C2）。把普通操作的受保护输入、最终授权、实际动作复核
和 approval-use 历史分解为可分别验证的要求。后续 C3 可据此连接 CT458
的本地 OAD 查询和 CT350 的有限 BP04 dispatch 模型。

## 范围与权威

采用 CT312 选定的 accepted r36。直接输入为 member04 第 119–140、
469–508、817–844、855–859 行，member06 第 88–103、134–142 行，
member08 第 60–64、115–141 行及 ADR-BP03-002-R2 第 1893–1899、
1910–1914 行中相应的条款。复用 r31 OAD、r36 OAD/use 和 BP04 的当前工作与
来源表。CT458 与 CT350 只提供各自已审查的本地行为。

交付本片条款的逐原子适用性、失败/重放与直接工作导航，以及 C3 的消费
前置缺口。真实输入认证、合法读取、BP04 实际动作、物理持久性、跨 owner
顺序、fencing 和 Gate 各沿原阶段验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`plans/contract_foundation/R36_OAD_USE_DISPOSITION.md`。

逐行核原文、角色、consumer 和失败条件，核前置方向、工作、直接边反查、
链接及 `git diff --check`。两位独立只读 reviewer 审精确候选。输入漂移、
适用性未知或 P1/P2 未关闭时暂停受影响验收并保留差异。回滚使用新显式提交。
原工作和案例状态依原表，偏差与余项随验收记录。

## 候选验证

9 行关联 42 个既有工作。核 52 个原文引文及 162 条去重直接关系，工作
与来源双方集合相同。五路径、16 个本地链接与 `git diff --check` 通过。
