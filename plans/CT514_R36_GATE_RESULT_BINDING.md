# CT514 r36 GateResult 的定义、主体与执行绑定

`accepted`（有限 C3）。把 Gate 适用性和执行政策的原观察接到同一个未签发结果候选的绑定检查。

## 范围与权威

以 accepted r36 member11 第 101–130、182–217 行和 member10 第 201–208 行为准。
CT495 已覆盖一个 ContractArtifactGate 候选与评估证据的比较。其定义及适用性使用早期
夹具载体。CT514 沿用 CT511–CT513 的精确目录、政策和适用性载体，核结果的五组字段。
使用现有标准库编码、Evidence Trust 和本地验证入口，无新增依赖。

比较独立选定的结果绑定与当次载荷，核完整引用及候选摘要。按定义所指 Result Authority
复验结果比较时的适用性、当次规则、执行前选定的政策及当次政策观察。结果、决定和执行绑定同一
定义、主体、用途及作用域，并在四份证明复验后重查各本地信任位置。执行夹具编码加入可选用途，
旧 CT512 夹具用原摘要，CT514 需要两组原证明各自覆盖本次选择的同一用途。
本片覆盖夹具中的结果绑定字段。真实原来源、完整主体内容、真实执行、其余当前输入、
前置结果、Manifest/Bundle、逐义务判定、有效期及实际发行由对应切片验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0516 | B5-W0469 | gate-definitions | partial | 验精确定义及该定义指定的结果权威。真实来源待验。 |
| O-05-0517 | B5-W0470 | gate-definitions | partial | 核主体引用、分支、用途和作用域与两组证明的关系。完整主体解析待验。 |
| O-05-0518 | B5-W0471 | gate-definitions | partial | 核结果所引决定和当次规则并复验其原证明。实际规则求值待验。 |
| O-05-0519 | B5-W0472 | gate-definitions | partial | 绑定所选政策及本片两种当前观察。完整当前输入闭包待验。 |
| O-05-0520 | B5-W0473 | gate-definitions | partial | 核同一执行引用及定义指定的 evaluator、Fixture、profile。实际执行和结果证据待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，以及
`spec/contract/source_inputs/contract_subject_r36/` 下的 `gate_result_binding.py`、
`test_gate_result_binding.py`、`gate_policy.py`、`README.md`。`gate_policy.py` 仅用于为
执行摘要和政策证明显式绑定用途，保留 CT512 缺省用途的编码。

Docker daemon 不可用，使用 CPython 3.9 和 3.13 默认模式。核逐字段漂移、跨主体及
跨执行拼接、证据复验顺序、未知及有效本地信任在组合间变化。核原表、白名单、链接与
`git diff --check`，由独立语义和结构审查精确候选。输入漂移、越界、实质权威缺口或
P1/P2 未闭时停止受影响验收。已提交变更用新提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各运行 284 项扩展回归，含 9 项本片测试。
3.13.16 全过，3.9.6 通过 283 项并跳过 1 项既有 SQLite 日志模式用例。Docker daemon
不可用，记录为环境偏差。五项原表映射、九条白名单路径、文档链接及 `git diff --check` 通过。

独立语义及结构终审 P1/P2/P3 各为 0/0/0。初审复现了换入另一用途的适用性决定时可复用原
执行政策证明。修正后，双方各自认证同一用途。独立补验拒绝错用途、漏用途、重封执行后沿用
原观察、替换任一旧政策证明及跨执行换绑。原 CT512 执行、政策和观察的编码与摘要均可复用。

本片验证结果比较时的适用性和同一执行的政策证明。执行开始时的适用性、真实执行和跨来源
当前性仍待各阶段验收。五项原工作仍为 `open`，原案例仍为 `not_executed`，全域 C2/C3
仍 `in_progress`。下一步从 B5-W0474 核结果的精确适用前置和证据闭包。
