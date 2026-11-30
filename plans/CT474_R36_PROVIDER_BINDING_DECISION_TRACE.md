# CT474 r36 Binding 使用或撤销决定的原子追溯

`in_progress`（有限 C2）。对照原文拆分 BP02 决定的输入、当前性、提交、
重放及消费边界，供接续实现原决定的产生与读取。

## 范围与权威

采用 CT312 选定的 accepted r36。适用 member03 第 157–185、189–227 行，
member09 第 15–31、71–97、123–131 行，ADR-BP02-004-R2 及 ADR-BP02R3-001-R2
第 3480 行。member01 第 31 和 35 行分别提供原事实与适用审计的上下文。
按 CT314 来源及工作表保留原有 direct/context 关系，将普通 Binding 使用/撤销
关系与配置决定、激活及 BP04 作用边界逐条定位。对共用治理规则注明原适用范围、
消费阶段和与现有工作的关联。精确的新决定存储键、请求编码及正式生产者验收
随 C3 计划，原表与架构案例状态按现有记录。

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md`。

## 验证、停止与回滚

核原文区间、工作关联、每行适用阶段与反例、Markdown 链接、路径和
`git diff --check`。独立语义与结构审查精确候选。输入歧义、关联错误或 P1/P2
未闭时停止接受并保留差异。回滚用新显式提交。偏差和 P3 余项随验收记录。
