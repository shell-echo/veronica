# CT497 r36 依赖锁的 ContractArtifactGate 前置消费

`accepted`（有限 C3）。验证一个合成依赖锁主体消费其精确 Contract 当前结果的前置关系。

## 范围与权威

采用 CT312 选定的 accepted r36。依据 member11 第 182–217、320–323、327–328 行。
承接 [CT495](CT495_R36_ARTIFACT_RESULT_COMPARISON.md)、[CT496](CT496_R36_ARTIFACT_RESULT_HISTORY.md)
及 [结果追溯](contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md) 的 B5-W0485、B5-W0531、B5-W0540–0541。
比较独立选定的依赖锁主体、Contract 引用、消费方、授权观察、精确结果及当前策略组成。
独立合成锁声明的类型化摘要绑定精确锁身份、分支与内含 Contract，供消费观察复核。
只接收本地日志当前且有效的 `passed` 合成记录。在原评估时点核原执行关系，
在消费时点重验原证据字节和单项判定、指定发行者、本次访问和策略观察。
证据检查前后读取同一条本地日志，已观察撤回或替换阻断消费。
本片的授权与当前性输入为受控样例。实际发行者认证、合法读取、跨 owner 原子当前性、依赖锁验收和正式 Gate 按原阶段交付。

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下 `artifact_assessment.py`、`artifact_result.py`、
`artifact_predecessor.py`、`test_artifact_predecessor.py`、`README.md`。

用 CPython 3.9 和 3.13 默认模式跑受影响 Contract subject 套件。核消费晚于原评估、绑定漂移、
过期、非正面结果、已经及检查中撤回、证据失效、原工作表、白名单、链接及 `git diff --check`。
独立语义与结构审查精确候选。输入漂移、证明不足或 P1/P2 未闭时停止接受。
回滚采用新显式提交。验收记录偏差与 P3 余项。

## 验收

CPython 3.9.6 与 3.13.16 默认模式各通过 65/65，含 10 项本片测试。
核 4 项原工作及父项、10 个白名单路径、8 个本地链接及 `git diff --check`。
首审修正借用 ContractRevision 引用充当依赖锁的问题。独立语义和结构复审均为 P1/P2/P3 0/0/1。
共享 P3 是逐项访问引用的独立错配回归。无实施偏差。
原工作和架构案例仍为 `open` / `not_executed`。
