# CT494 r36 ContractArtifactGate 有界评估证据组合

`accepted`（有限 C3）。把已选 Gate 输入、一次合成评估和六类判定的验证证据组合。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 203–217、282–307、327 行。承接
[CT493](CT493_R36_CONTRACT_ARTIFACT_GATE_INPUTS.md) 和 [CT489](CT489_R36_AUTHENTICATED_INLINE_EVIDENCE.md)，
核 B5-W0469–0481、B5-W0483–0485 与 B5-W0532–0539 的相关闭包。先复验独立选定的
定义、主题、适用性和精确评估身份。使用 CT489 对同一次评估的合成 Manifest、Bundle
与全部六项内联证据逐项验证。每个规范 verdict 字节绑定该行的义务类型、predicate、
evidence rule、评估、实际 producer 和理由。完整证据明确违反时返回有限 `failed`，
证明未知或缺失时返回 `unresolved`。仅六项有限证明均已验证时返回合成输入复验。

本片范围是组合机器关系。实际 evaluator、真实来源、全域追溯、全部同版 Conformance、
正式 GateResult 签发与部署各按原阶段验收。主会话唯一 writer。八路径白名单为本计划、
`STATUS.md`、`plans/README.md`、`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下 `artifact_assessment.py`、
`test_artifact_assessment.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。核精确执行、证据组上下文、六类覆盖、判定内容、失败及未知和错
认证。核原表、路径、链接、`git diff --check`，独立双审精确候选。遇漂移、阶段变化或
P1/P2 未闭停止接受。回滚采用新显式提交。验收记录偏差与 P3。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 40/40。核 24 项工作及原父、8 条白名单
路径、文档链接和 `git diff --check`。独立语义和结构审查各为 P1/P2/P3 0/0/1。
P3 余项是把已独立验证的规范字节逐字段错绑用例固定到仓内。无实施偏差。
原工作与案例为 `open` 和 `not_executed`。
