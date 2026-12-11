# CT495 r36 ContractArtifactGate 结果候选一致性

`accepted`（有限 C3）。比较一个合成结果候选及其独立签发者观察与同一次评估的实际输出。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 203–217、327 行。承接
[CT494](CT494_R36_CONTRACT_ARTIFACT_ASSESSMENT.md) 和 [CT492](CT492_R36_GATE_DEFINITION_APPLICABILITY_TRACE.md)。
关联 B5-W0469–0481、B5-W0483–0485、B5-W0539、B5-W0802。核独立选定的合成候选摘要、
定义指定 issuer、本次 issuer 观察、主题、适用性、策略、已选执行和证据。仅在 CT494 复验实际
逐项判定后比较候选 outcome、理由、有效区间。已验证的失败或未知保留其处置。缺少有效复验时
保持 `unresolved`。

范围限候选比较。正式签发、实际 GateResult、持久后继与撤回、依赖锁和 Application按原阶段验收。
主会话唯一 writer。八路径白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下 `artifact_result.py`、`test_artifact_result.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。核真实复验路径、结果漂移、映射 scope、发行者、期限，已验证失败和未知，
以及实际证明丢失后的拒绝。核原表、白名单、链接、`git diff --check`，独立双审精确候选。
输入漂移、证明范围不清或 P1/P2 未闭停止接受。回滚采用新显式提交。验收记录偏差与 P3。

## 验收

CPython 3.9.6 与 3.13.16 默认模式各通过 47/47。核 18 项工作及原父、8 条白名单路径、
链接和 `git diff --check`。首审后单独测试总体 outcome、单项 outcome 和单项理由漂移。
独立复审各为 P1/P2/P3 0/0/1。P3 是缺少仅由到期端点触发的独立回归。无实施偏差。
原工作与案例为 `open` 和 `not_executed`。
