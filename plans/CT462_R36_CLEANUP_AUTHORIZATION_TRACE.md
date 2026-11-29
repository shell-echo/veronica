# CT462 r36 cleanup 执行者与授权追溯

`accepted`（有限 C2）。核 cleanup 的独立身份、技术 Binding、最终授权、
实际效果及迟到结果读取，关联既有工作与待执行案例。

## 范围与权威

采用 CT312 选定的 accepted r36。直接依据 member04 第 666–706 行和
ADR-BP03-004-R1 第 4049–4088 行，接续 CT459 的来源盘点。member08 第
310–320 行用于核受保护 endpoint 的实际效果边界，引用 BP04 对应工作。
其余行以 CT363 的核心工作表为反查入口。
本片交付原文、适用性、消费阶段和失败预期。真实认证、合法读取、实际操作、
物理 fencing 和 Gate 继续按各自条件验收。

## 所有权、验证与回滚

主会话唯一 writer。六路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_BP03_CORE_DISPOSITION.md` 及
`plans/contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md`。

确认逐项原文、工作双向链接、原案例状态、计数及 `git diff --check`。
两位新上下文独立 reviewer 审精确提交，P1/P2 未闭或原输入漂移时停止受影响
接受，保留差异。回滚用新提交。偏差和余项随验收记录。

## 验收

14 行关联 88 个既有工作。逐条核 105 条工作与来源的直接关系、六路径、
11 个本地链接及 `git diff --check`。原工作和架构案例状态按原表。

首轮补齐实际效果处执行者及 endpoint 的独立认证、协调器检查不足的失败条件
及负向 Lease 无权单独授权的边界。独立语义与结构复审均为 P1/P2/P3 0/0/0。
无偏差或余项。原 C3 和案例保持 `open` / `not_executed`。
