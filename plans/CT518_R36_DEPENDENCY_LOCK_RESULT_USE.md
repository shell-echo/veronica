# CT518 r36 依赖锁结果的后继消费复核

`in_progress`（有限 C3）。核一个精确 ApplicationBaselineRevision 对已发行依赖锁结果的消费。

## 范围与权威

依据 accepted r36 member11 第 101–130、193–217、282–292、320–329 行及
B5-W0485、B5-W0549。复用 CT517 的本地结果、CT516 判定组合和 CT497 的前置结果复核。
在独立选定的 baseline 夹具中绑定精确 Contract 与 lock。以消费方定义指定 Result Authority
为本次 proof reader，核发行日志中的原定义、主体、执行、政策、适用性和证据，保持原历史摘要。
历史语义检查采用发行时点，证明、前置当前读取及本次授权观察采用消费时点。现有发行调用保持原时点。

另外核原适用性权威的当次决定及规则观察、原政策权威的当次观察，要求与原结果同一已选规则、
主体、执行、政策和作用域。原发行者的当次观察签名绑定结果、baseline、reader、lineage 和本次目的。
每份证明均在本次 reader 的授权夹具下复验，最后重读原 Contract 结果、依赖锁结果和各本地信任位置。
历史适用性/政策观察与当次输入分开，历史结果保持不变。仅接受当前 `passed` 依赖锁结果。

范围限一个 baseline 对 lock 前置的消费。baseline 对 Contract 的独立前置和完整组件、真实来源
唯一当前性、正式授权、合法读、实际执行及跨 owner 原子性仍待后继验收。无新增依赖。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0532 | B5-W0485 | gate-definitions | partial | 核原结果、当前来源、当次读取、原证据及本地当前结果。真实来源待验。 |
| O-05-0596 | B5-W0549 | gate-catalog | partial | 核合成 baseline 的精确 lock 及当前 passed 结果消费。完整 baseline/Contract 前置待验。 |

## 所有权、验证、停止与回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下的 `gate_applicability.py`、`gate_policy.py`、
`gate_result_binding.py`、`gate_result_closure.py`、`gate_result_verdicts.py`、`dependency_lock_predecessor.py`、
`test_dependency_lock_predecessor.py`、`README.md`。现有证明比较入口支持显式历史语义时点及当次证明时点。

沿用 CPython 3.9/3.13 默认模式。核后继真实 tick 的新鲜观察、原内容完整性、精确 baseline/lock/Contract、
来源换绑、过期、撤回、中途漂移、历史重放和原发行调用兼容。核原表映射、白名单、链接和
`git diff --check`。独立语义与结构审查精确候选。输入漂移、越界、权威缺口或 P1/P2 未闭时停止验收。
已提交变更用新提交回滚。

## 验收

验证、偏差、审查及剩余风险待记录。全域 C2/C3 仍 `in_progress`。
