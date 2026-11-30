# CT498 r36 Grant 与 OAD 架构案例追溯

`in_progress`（有限 C2）。核 member11 的两组案例要求如何路由到原案例、原父和当前工作。

## 范围与权威

采用 CT312 选定的 accepted r36，直接核 member11 第 227–238、386–404 行。
承接 [CT459](CT459_R36_C2_SOURCE_LOCATION_AUDIT.md) 的来源定位，并沿相应 r36 来源表、
r30 Grant 与 r31 OAD 原案例和 obligations 表、r36 disposition/work 表核实际关系。
逐原文区分正常、单错、未知与越阶段输入，并标明对应行为边界。原文到案例、
案例到父、父到工作分别双向核对，保留直接来源边与经案例路由的区别。
本片验收到案例路由。各叶义务语义是否足以覆盖原文、机器证明、原案例运行及正式 Gate 进入后继验收。
[案例追溯表](contract_foundation/R36_BP05_GRANT_OAD_CASE_TRACE.md)

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单是本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`R36_C2_SOURCE_LOCATION_AUDIT.md`
和 `R36_BP05_GRANT_OAD_CASE_TRACE.md`，后两文件均在 `plans/contract_foundation/`。

核原文与引文逐字、两组表的三层关系、原状态、表格单元格、路径、链接和 `git diff --check`。
独立语义及结构审查精确候选。来源或关系漂移、P1/P2 未闭时停止接受并保留差异。
新显式提交用于回滚，验收记录偏差、P3 及后继范围。
