# CT459 r36 C2 原文定位核对

`accepted`（有限 C2）。对照 accepted r36 的完整成员与有效 ADR，核对
现有 r36 来源表对原文的定位，登记差集和后继核对范围。

## 范围与权威

采用 CT312 的独立接受预期和成员选择。读取包 README 的有序成员和
DECISIONS 的有效表、规范块。核现有 `r36*_sources.csv` 中的当前成员、
行区间及逐字引文。同一文件行只计一次。检查 125 条差集中的规范含义、
重复说明和文档结构，给出精确位置和后继入口。

引文定位与工作链接不同于原子分解、适用性、反向追溯及机器关系的验收。
完整 C2/C3 及真实来源、实际消费和运行 Gate 各沿原退出条件验收。

## 所有权与验证

主会话唯一 writer。五路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`plans/contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md`。

核 15 个成员与 60 个有效 ADR 的精确顺序、引文逐字及每成员差集。
核历史记录处置、缺失行清单、路径和 `git diff --check`。精确候选交两个
独立 reviewer。输入漂移或 P1/P2 未关闭时保留差异并停止接受。
回滚采用新显式提交。原父及架构案例按原表，偏差与余项随验收记录。

## 验收

核对 19 张来源表的当前区间与引文，15 个成员和 60 项有效 ADR 同序。
8,113 个非空行中，7,988 行已有精确引文，6,715 行有至少一个带直接
工作引用的引文单元。125 行差集的位置逐项与核对页一致。
[原文定位核对](contract_foundation/R36_C2_SOURCE_LOCATION_AUDIT.md)

独立语义和结构审查分别为 P1/P2/P3 0/0/1 和 0/0/0。P3 余项随 BP03
后继核对明确关联 ADR-BP03-002-R2 的 reduction-only intervention 正负例。
五路径、九个本地链接和 `git diff --check` 通过。无偏差。原 C3 父及
架构案例按原表仍为 `open` / `not_executed`。
