# CT461 r36 Credential 发行与使用原子追溯

`accepted`（有限 C2）。按阶段核 Credential 载体、短期 grant、有限次
使用及受保护解析，并反查规范原文、既有工作和架构案例。

## 范围与权威

采用 CT312 选定的 accepted r36。直接输入为 member04 第 868–925、
993–1000 行和 ADR-BP03-003-R1 第 1936–1992、1998–2012 行。
接续 CT459 的 Context 差集和 CT460 的批准额度分界。关联 CT363 的
Credential 工作与 CT349 的有限机器关系。保留原输入、发行与实际消费区别。
真实来源、合法物料解析、物理侧效应和跨 owner 排序按原有条件验收。

## 所有权、验证和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md` 及
`plans/contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md`。

逐组核原文字段、owner、phase、适用性、直接来源和相关单故障案例。核路径、
链接、计数和 `git diff --check`。精确候选交两位新上下文 reviewer。
输入漂移、原来源未能定位或 P1/P2 未闭时保留差异并停止接受，回滚采用新
显式提交。原工作和案例按原表，偏差和余项随验收记录。

## 验收

21 行关联 142 个既有工作，逐条反查 312 条工作与来源的直接关系。
六路径、九个本地链接和 `git diff --check` 通过。

首轮补齐两种不可变记录的自身字段绑定，以及拒绝允许明文暴露的设计和已发生
暴露的安全失败判定。独立语义与结构复审均为 P1/P2/P3 0/0/0。无偏差或
余项。原工作和案例保持 `open` / `not_executed`。
