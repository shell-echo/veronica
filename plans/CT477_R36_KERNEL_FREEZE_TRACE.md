# CT477 r36 Kernel 冻结前置、决定与公共激活追溯

`accepted`（有限 C2）。核 accepted r36 现有 BP05 追溯能否逐项定位 Kernel
冻结主题、八个前置、独立决定、公共激活和撤销的原子要求。

## 范围与权威

采用 CT312 选定的 accepted r36。核 member12 第 5–72、131–136、140–141 行，
并在适用处保留 BP02、BP04、BP05 的原职责。逐行核对 CT367 使用的 BP05
来源和工作表，承接 CT459 的现行来源定位。对早期 Evaluation、非空与空目标、
单个失效前置和历史回滚分别给出分派。支持策略的具体承诺、正式 Module、部署和
生产批准继续按其实际范围核定。本片仅为切片追溯，不出具正式 Gate 或运行证据。

主会话唯一 writer。六路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/ATOMIC_TRACE.md`
及 `plans/contract_foundation/R36_KERNEL_FREEZE_TRACE.md`。

## 验证、停止与回滚

核来源逐字、原工作与来源双向关系、路径、链接及 `git diff --check`。独立语义
与结构审查精确候选。来源漂移、关系歧义或 P1/P2 未闭时保留差异并停止接受。
回滚使用新显式提交。偏差和 P3 余项随验收记录。

## 验收

核 23 行、23 个逐字来源单元、69 个既有工作及 71 条双向直接关系。六路径、
八链接与 `git diff --check` 通过。首审将 BP05 原表归属从 CT365 纠正为 CT367。
独立语义复审 P1/P2/P3 为 0/0/1，结构复审为 0/0/0。P3 余项是把 B5-W0738
中新增公共目标或破坏兼容含义时返回 BP02 和 Blueprint/Contract 的分派直接写入
追溯行。无偏差。原工作和架构案例保持 `open` 和 `not_executed`。
