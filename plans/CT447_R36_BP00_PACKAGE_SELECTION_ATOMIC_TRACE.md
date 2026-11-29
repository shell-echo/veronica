# CT447 r36 BP00 包选择与接受原子追溯

`in_progress`（有限 C2）。核 accepted r36 README 的精确选择、当前 ADR 替换
和独立接受边界，分别定位原义务与 r36 现值。

## 范围与权威输入

以 CT312 选定的完整 accepted r36 为输入，使用 README 第 37–82、141–176 行、
DECISIONS 的本地声明与 ADR-BP00-007-R2、ADR-BP00-008-R4，并核对
CT311 的独立包外预期和当前 ACCEPTANCE_RECORD。沿用 CT366 的来源与工作关系，
按 r36 纠正仅保留旧 r29 数值或 locator 的追溯，避免误读为当前值。元数据
字节 framing、全部 ADR 内容分解、全域 C2/C3 与项目外信任继续按各自范围验收。

## 所有权、验证、停止与回滚

主会话唯一 writer。五路径白名单是本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_BP00_PACKAGE_DISPOSITION.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。

逐条核原文、分配、前置、单故障和后继 consumer，检查 source/work/parent
关系。比 effective/inherited/replacement 声明和独立接受记录的精确顺序。
复用 CT311/312 已锁定包的内容及无 Git 证据，核白名单、链接和
`git diff --check`。两位独立 reviewer 审精确候选。来源或 owner 无法证明、
输入漂移或 P1/P2 未关闭时停止受影响接受，保留差异。回滚用新显式提交。
原 206 父与既有 case 按原状态，架构接受、C1、后继 Gate 各按自己的验收条件。

## 候选交付

32 行关联 35 个已有工作。对照当前 README、独立接受预期和有效
ADR，核原父与工作来源、五项替换及完整 15/60 本地顺序。文档复用原包核验和
独立接受证据。初审已补精确 identity 比较、可移植副本与接受顺序，独立复审待完成。
