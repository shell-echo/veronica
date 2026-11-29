# CT442 r36 BP00 Provider 原子追溯

`in_progress`（有限 C2）。逐项核定 accepted r36 member01 第 31 行列出的三种
Provider 原事实及其提交成员，定位各自的 owner、适用阶段和验证缺口。

## 范围与输入

CT312 选定的完整 accepted r36 为权威。适用 member01 第 31 行、member03 第
187–227 行、member09 的 Provider 原事实及配置角色段，以及有效 ADR-BP02-004-R2
和 ADR-BP02R3-001-R2。沿用 CT314 来源表的 `S-fact` 上下文关系和工作表的
直接来源。处置收入既有 Provider 处置页。

主会话唯一 writer。白名单包括本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/R36_PROVIDER_DISPOSITION.md` 和
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`。

## 验证、停止与回滚

从原文推导三种独立 fact key、创建和 successor、五类原子提交成员、原 source/Lineage
及 binding 和配置的先后边界。逐项核对来源、工作关联、单故障和仍缺的 C3 验证，
检查链接、实际路径和 `git diff --check`。两位独立只读 reviewer 审查精确候选。
输入漂移、工作歧义或 P1/P2 未关闭时停受影响接受，保留差异。用新显式提交回滚。
原父与 P1–P7 架构场景保持开放。全域 C2/C3、真实 source/current、合法读取、
物理事务、运行 Gate 和成熟度按原条件验收。

## 候选交付

既有处置页新增 39 行，关联 39 个工作。逐行列出直接来源、适用条件、单故障及
C3 缺口。三种原事实的共同恢复条件和外源与配置的阻断条件随表列出。保留
`S-fact` 的 context 边及原父与架构场景状态。片内交付为文档，按现有实现核对 Provider 内容及 current 关系的适用范围。无已知偏差，独立双审待完成。
