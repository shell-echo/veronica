# CT505 r36 环境修订本地生命周期

`accepted`（有限 C3）。一个 BP05 环境作用域的首发、替换、撤回和历史恢复已验证。

## 范围与权威

依据 accepted r36 member11 第 134–160 行及 member08 的 Immutable append and versioned-current discipline。
复用 CT503 声明的类型、摘要和闭包校验，在一个精确 BP05 环境作用域内实现本地首发、替换和撤回。
首发要求空状态，替换及撤回要求精确前版及当前处置。独立选定的合成 BP03 观察绑定命令摘要、actor、用途和时点。
SQLite 事务同步建立不可变记录、当前指针与待发布项。同请求同载荷返回原历史回执，异载荷、过时前置和竞争后继拒绝。
使用标准库 SQLite 的串行写锁和回滚日志，沿用 CT485 与 ContractArtifactGate 本地历史的检查方式。
现有存储的作用域和载体分别绑定 Evidence Trust 与 Gate 结果，本片使用独立的 BP05 声明记录与待发布项。

后续按各自条件验收真实 BP03 签发、来源认证、合法读取、跨库一致性、实际发布及恢复。
CT504 消费入口与本地环境历史的接线另行验收。本片验证在 SQLite 中的本地提交、重读、竞争与回滚。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0477 | B5-W0430 | assessment-env | partial | 一个精确作用域的首次空状态及首发。 |
| O-05-0478 | B5-W0431 | assessment-env | partial | 替换与撤回的精确前版及处置比较。 |
| O-05-0479 | B5-W0432 | assessment-env | partial | 合成授权观察绑定命令的 actor，真实授权待验。 |
| O-05-0480 | B5-W0433 | assessment-env | partial | 命令、存储作用域与合成授权观察绑定同一用途。 |
| O-05-0481 | B5-W0434 | assessment-env | partial | 同请求同载荷历史恢复与异载荷拒绝。 |
| O-05-0482 | B5-W0435 | assessment-env | partial | 内容、前版、actor、用途和时点进入命令摘要。 |
| O-05-0483 | B5-W0436 | assessment-env | partial | 本地原子提交、故障回滚、竞争和不可变声明历史，实际发布待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 下的 `lifecycle.py`、`test_lifecycle.py`、`README.md`。

本机 CPython 3.9 和 3.13 默认模式运行生命周期及环境声明、使用比较的邻接回归。
核首发、替换、撤回、同请求重放、原记录恢复、错前版与错 scope、逐成员失败回滚、并发竞争、存储重开和损坏拒绝。
核原表映射、白名单与 `git diff --check`。对精确候选做独立语义及结构审查。
输入漂移、越界、实质权威缺口或 P1/P2 未闭时停受影响验收。已提交变更用新显式提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 74 项，含 11 项本地生命周期、
48 项环境声明及使用比较和 15 项 Evidence Trust 回归。核七条原表映射、七条白名单路径、
五条本切片链接和 `git diff --check`。

首审 P2 已关闭。同一请求的同一命令载荷即使用另一份有效授权观察，也只返回原回执并保留原授权观察。
独立语义和结构终审均为 P1/P2/P3 0/0/0。独立补测覆盖两个进程争用同一前版、
提交失败后的完整回滚、只读重开和恢复后的重试。写入使用显式事务连接（`isolation_level=None`）。
提交时点约束用于新写入，历史重放返回原记录。偏差为无。

真实授权、来源认证、合法读取、跨库一致性、实际发布及 CT504 接线仍待相应验收。
原工作为 `open`，原案例为 `not_executed`，全域 C2/C3 仍在进行。
