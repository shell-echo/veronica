# CT516 r36 GateResult 的逐义务判定与有效边界

`accepted`（有限 C3）。在 CT515 的依赖锁结果闭包上核逐义务判定、整体结果、理由和有效边界。

## 范围与权威

依据 accepted r36 member11 第 203–217、282–292、320–328 行及 B5-W0477–0481、
B5-W0483–0484。复用 CT515 组合验证、标准库 canonical 编码及 Evidence Trust。
每个有界内联成员记录一个已选义务的精确 identity、predicate、evidence rule、执行引用、
producer、完成时点、判定及理由；字段与已通过闭包复核的成员一致。候选绑定选择的闭包、
有序判定、结果理由和效期，独立选定本次评估 producer。完整证据中有确证违反时整体为
`failed`，有未决项且无确证违反时为 `unresolved`，全部通过才为 `passed`。
缺失、错误或未认证的证据停止候选复验。效期检查执行开始、已证明的夹具完成时点和
当前使用时点的顺序及半开区间。该时点来自所有精确判定内容，CT516 只核一个统一完成时点的夹具。

覆盖限于候选内容和已选夹具判定的绑定。真实谓词测量、规则权威发行的具体有效期规则、
真实完成观察、其他 Gate 分支、持久发行和跨来源当前性按各自后继验收。原 CT515 夹具
仍可比较内联闭包。无新增依赖。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0524 | B5-W0477 | gate-definitions | partial | 核义务 identity、有序判定、谓词及原证据字节绑定。实际谓词测量待验。 |
| O-05-0525 | B5-W0478 | gate-definitions | partial | 核逐项理由和整体理由的有限确定规则。正式结果理由待验。 |
| O-05-0526 | B5-W0479 | gate-definitions | partial | 核夹具完成时点与候选当前有效区间。正式 validity rule 待验。 |
| O-05-0527 | B5-W0480 | gate-definitions | partial | 同一依赖锁评估执行引用和统一完成时点绑定。实际执行待验。 |
| O-05-0528 | B5-W0481 | gate-definitions | partial | 核三类精确有限结果及定义指定结果权威的候选关系。正式发行待验。 |
| O-05-0530 | B5-W0483 | gate-definitions | partial | 本次选定全部判定通过且本地前置和证据复验成功才接受 passed 候选。全域证明待验。 |
| O-05-0531 | B5-W0484 | gate-definitions | partial | 区分有据违反与已报告未知，缺证停止复验。真实原证据待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下的 `gate_result_verdicts.py`、
`test_gate_result_verdicts.py`、`test_gate_result_closure.py`、`README.md`。原测试辅助构造器增加
可选 payload，保留其默认行为。

Docker daemon 可达，但本机没有锁定的 Python 测试镜像。沿用既有 CPython 3.9/3.13
默认模式验证，记录环境选择。测试独立错义务/谓词/规则/producer/时点、假结果与理由、
缺项、未认证内容、过期、时间反转及选择漂移，再核两版组合回归、原表、白名单、链接和
`git diff --check`。独立语义及结构审查精确候选。输入漂移、越界、权威缺口或 P1/P2
未闭时停止受影响验收。已提交变更使用新提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各运行 301 项组合回归，含 8 项本片测试。
3.13.16 全过，3.9.6 通过 300 项并跳过 1 项既有 SQLite 日志模式用例。Docker daemon 已可达，
本机无锁定 Python 测试镜像，沿用原本机验证入口。七项原表映射、九条白名单路径、文档链接和
`git diff --check` 通过。

独立语义及结构终审 P1/P2/P3 均为 0/0/0，独立定向回归各 17/17。补验确认独立认证的同 owner
错 producer、摘要漂移及非法时间类型/值均被拒绝。真实谓词测量、原有效期规则、实际完成观察、
正式发行和跨来源当前性仍待对应验收。七项原工作仍为 `open`，原案例仍为 `not_executed`。
全域 C2/C3 仍 `in_progress`。后继从 B5-W0482 核依赖锁结果的首发、替换、撤回与当前消费。
