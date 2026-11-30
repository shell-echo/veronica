# CT493 r36 ContractArtifactGate 定义与适用性输入

`accepted`（有限 C3）。比较独立选定的一个 ContractArtifactGate 定义、适用性观察及
精确合成 Contract 内容。

## 范围与权威

采用 CT312 的 accepted r36。依据 member11 第 182–201、320–327 行。承接
[CT492](CT492_R36_GATE_DEFINITION_APPLICABILITY_TRACE.md) 的 B5-W0451–0468 和
[CT479](CT479_R36_CONTRACT_ARTIFACT_GATE_TRACE.md) 的 B5-W0532–0538。复用 CT480 与
CT481 的 accepted r36 及合成成员校验。限定 ContractRevision 分支、无 Gate 前置，核
六类必需输入的有限声明及精确 evaluator、Fixture、policy、profile、证据要求、有效性、
撤回、timeout 和 Result Authority。独立比较定义与适用性的规范摘要。适用性核相同
定义、内容检查点、当前规则与时点。ContractArtifactGate 的本片肯定分支仅为 `required`。

CT51 的 r27 实现仅作设计对照。本片结论限合成输入复验。正式类型、各义务的实际机器
与同版 Conformance、真实来源、Gate 执行、正式裁决及 Application 各按原阶段验收。
主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_GATE_DEFINITION_APPLICABILITY_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下 `gate_inputs.py`、`test_gate_inputs.py` 和 `README.md`。

## 验证、停止与回滚

默认 CPython 3.9、3.13。以原语义核分支、前置、有序六类、精确内容和二层选择/完整性，
核适用性错绑、未知、排除与过期。核原表、白名单、链接、`git diff --check` 并独立双审。
遇输入漂移、证明边界不清或 P1/P2 未闭停止接受。回滚采用新显式提交。验收记录偏差与 P3。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 26/26。核 25 条工作及原父、8 个白名单路径、
7 个新增链接和 `git diff --check`。独立语义与结构审查分别为 P1/P2/P3 0/0/1 和 0/0/0。
P3 是为到期端点及零宽有效区间增加持久回归，独立定向补验已观察到预期拒绝。
无实施偏差。原工作与案例仍为 `open` 和 `not_executed`。
