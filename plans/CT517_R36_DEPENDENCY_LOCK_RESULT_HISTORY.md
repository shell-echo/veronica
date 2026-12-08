# CT517 r36 依赖锁结果的本地历史

`in_progress`（有限 C3）。将 CT516 的依赖锁候选接入一个精确定义、主体及指定发行者的本地日志。

## 范围与权威

依据 accepted r36 member11 第 203–217、320–329 行与 B5-W0482、B5-W0485、B5-W0802。
复用 CT496 的 SQLite 日志、期望值、幂等回执、事务及完整历史核验，仅对候选类型、编码及核验
入口作适配。原 ContractArtifactGate 日志格式和调用仍可用。依赖锁使用独立格式，存储完整
ResultBinding、ResultClosure 和 VerdictCandidate，保持三层摘要链。发行者观察匹配精确命令与
定义所指权威，首发/替换在本地写事务中重验 CT516，撤回核当前命令、原权威与有效时点。
替换需要新结果及新评估执行身份。重复请求恢复历史回执，同键不同载荷、过时前驱、无效证明
或部分写入失败不得产生新头。读取核精确 checkpoint、结果引用及本地效期，拒撤回和过期。

范围限一个依赖锁结果的本地生命周期及读取。后继消费仍需按实际用途取得新鲜原权威、适用性、
政策和证据，区分历史内容和当前观察。真实发行者认证、合法读、跨 owner 当前性、实际 Gate、
平台持久性及故障恢复按原阶段验收。无新增依赖。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0529 | B5-W0482 | gate-definitions | partial | 核首发、替换、撤回、同键重放及本地单头事务。真实来源与持久运行待验。 |
| O-05-0532 | B5-W0485 | gate-definitions | partial | 核发行时 CT516 复验及本地当前结果读取。后继使用时的原来源复验待验。 |
| O-05-0850 | B5-W0802 | gate-definitions | partial | 使用定义指定的发行者及当前选定观察核精确命令。真实签发授权及可信来源待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下的 `artifact_result_store.py`、
`dependency_lock_result_store.py`、`test_dependency_lock_result_store.py`、`README.md`。

沿用本机 CPython 3.9/3.13 默认模式（无锁定 Python 测试镜像）。核旧格式、首发/替换/撤回、
独立发行者观察、同键和新身份、历史恢复、两个连接争用、事务回滚、错误日志与当前效期。
核原表、白名单、链接及 `git diff --check`，独立语义和结构审查精确候选。输入漂移、
越界、实质权威缺口或 P1/P2 未闭时停止受影响验收。已提交变更采用新提交回滚。

## 验收

验证、偏差、审查与剩余风险待记录。全域 C2/C3 仍 `in_progress`。
