# CT535 r36 Workspace 单次合并验收追溯

`accepted`（有限 C2）。

## 范围与权威

对照 CT312 选定的 accepted r36。核 member11 第 22–27、31–48 行的共同前置和
18 项 Workspace 单次合并验收案例。按 member02 的 Single-use Workspace writer assignment、
member08 的 Workspace-scoped allocation and enforcement，以及有效 ADR-BP01-010-R1 和
ADR-BP04-010-R1 核各阶段原 owner、消费者、失败与回放结果。逐行反查 BP05 原父、
当前处置、工作及来源表。

按 W28 候选处置区分可迁移的旧锁断言、待补的 C3 强制机器关系与实际运行证据。
范围限本组架构要求及其验证入口。原案例执行、机器输入迁移、物理写入、
形式化 Conformance 和正式 Gate 按其对应计划验收。

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/` 下的 `C2_C3_COMPLETION_PATH.md`、
`R36_BP05_REMAINING_DISPOSITION.md`、`R36_WORKSPACE_WRITER_CASE_TRACE.md`。

核 19 组原文定位、原父和工作双向关系、旧锁测试入口及未证明输入。核实际路径、
本地链接和 `git diff --check`。两位独立只读 reviewer 分别审精确候选的语义与结构。
输入或映射漂移、P1/P2 未关闭时保留差异并暂停接受。用新显式提交回滚。
偏差、P3 与剩余风险随验收记录。

## 验收

逐字核 19 组原文及来源、原父、处置、工作和矩阵的双向关系，包括 18 项
未执行案例和 1 条共同前置。6 条白名单路径、39 处新增本地链接及
`git diff --check` 通过。旧候选验证采用静态断言及输入锁检查。

首审补齐各 owner 事务成员与收敛路径、各阶段授权及未知结果、C4 归并边界。
修订候选独立语义和结构终审各 P1/P2/P3 为 0/0/1。两项 P3 为旧候选链接粒度，
需直达原 pending 当前性、Context 撤回/消耗各序以及两条准入各自准入先行的断言。
无实施偏差。19 项 C3 工作仍为 `open`，原状态为 `not_executed`，原矩阵等级为
`out`。r36 精确机器引用、实际来源及端点证据仍待各自阶段验收。
[Workspace 验收追溯](contract_foundation/R36_WORKSPACE_WRITER_CASE_TRACE.md)
