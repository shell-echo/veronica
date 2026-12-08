# CT521 r36 baseline 结果历史与集成前置

`in_progress`（有限 C3）。

## 范围与权威

accepted r36 member11 100–124、193–217、282–292、320–330 行及 member12
27–31 行。复用 CT496/CT517 的本地日志和 CT520 的完整 baseline 候选，
实现独立结果流及首发、替换、撤回、历史恢复与当前读取。同键核完整命令，
新发行核定义指定 authority、独立当次签名观察与候选的全部证明。
日志保存精确 binding/closure/verdict，独立编码及有界事件容量（128 事件、单事件 65,536 字节，普通发行保留撤回空间），
旧格式与接口兼容。
补既有非对象日志异常归一化。

再核一种有界 PlatformIntegrationRevision 的精确 baseline、组件及接口组合、
配置修订、状态与迁移兼容输入。按当次 integration Result Authority 的 reader 和
lineage 核当前 passed baseline 结果、独立签名消费观察及完整原测量与证据。
保留原发行时点的判定，分别核消费时原适用性规则和政策及嵌套前置的当次证据，
复核各日志和信任位置以及跨组合版本摘要。用于多层消费的旧 lock 测试 helper
将原 Contract 适用性夹具窗口扩大至 23（各阶段独立生成当次访问证明），
保留原独立 artifact 用例的过期边界。仅限该 baseline 前置的消费，
integration 自身独立 lock/Contract 前置、Witness、跨 owner 组合和正式结果待后继。
无新增依赖。真实 authority/current、合法读取、平台持久性、真实执行及正式 Gate 待验。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0529 | B5-W0482 | gate-definitions | partial | 核本地 baseline 单结果流、重放、替换和撤回。 |
| O-05-0532 | B5-W0485 | gate-definitions | partial | 核发行及后继原证明、当前输入与本地当前性。 |
| O-05-0850 | B5-W0802 | gate-definitions | partial | 核签名合成发行和后继消费观察。 |
| O-05-0604 | B5-W0557 | gate-catalog | partial | 核有界 integration 主体的精确 baseline 及组成输入。 |
| O-05-0605 | B5-W0558 | gate-catalog | partial | 核当前 passed baseline 及精确原证据消费。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下的
`artifact_result_store.py`、`dependency_lock_result_store.py`、
`dependency_lock_predecessor.py`、`baseline_predecessors.py`、
`baseline_assessment.py`、`baseline_result_store.py`、`baseline_result_use.py`、
`test_baseline_result_store.py`、`test_baseline_result_use.py`、`test_baseline_assessment.py`、
`test_dependency_lock_predecessor.py`、`test_gate_result_closure.py`、`README.md`。

核首发/替换/撤回/同键历史及事务、签名及原时点、后继实际读者、缺证和漂移、
错组合、结果/政策/适用性撤回与过期。采用 CPython 3.9/3.13 默认模式相关组合
回归；核 CSV、路径、链接和 `git diff --check`。独立语义和结构审查精确候选。
输入、范围漂移、必要权威缺口或 P1/P2 未闭时停止，已提交变更用新提交回滚。

## 验收

待实现、测试和独立审查。原工作为 `open`，原案例为 `not_executed`。
