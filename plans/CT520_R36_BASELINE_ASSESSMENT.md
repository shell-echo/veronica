# CT520 r36 baseline 组件验收组合

`accepted`（有限 C3）。

## Scope 与权威输入

accepted r36 member11 100–124、182–217、282–292、320–329 行，
member12 27–31 行。聚合 B5-W0551–0556，并复用 CT514、CT516、CT519。
在独立选定的完整有界 baseline 夹具中绑定精确 Contract、lock、实现、构建输出、
组件闭包及运行 profile。Gate 定义的精确 predicate 引用绑定每组件五类预选判据，
包含 case、资源量上限、错误分类、清理结果和重复构建的锁定依赖与输出。
逐项对认证的测量夹具推导 passed/failed/unresolved；证据必须覆盖每组件每类判据，
精确关联同一执行、producer、manifest/bundle 和定义指定的规则。重复构建要求不同
运行身份、预选重复次数（至少两次）及精确依赖集合和输出。候选绑定两个必需前置结果、
逐项判定和效期，复验 CT519 两前置及本次信任位置。只形成 baseline 范围内的候选比较。

保留既有三字段 baseline 夹具入口及原编码。完整新候选要求全字段精确内容。此夹具支持 1–6 个组件，每组件五项判据，
每非构建判据覆盖 1–32 项选定目标，夹具依赖集合上限 64，构建重复次数 2–32。
复用同一版本引用核验新增记录及证据用途，补 CT519 的时间戳上界 P3。
测量认证成员使用预选 predicate Ref 及完整类型化测量的 canonical Digest，调用方提供原测量并重算核对，
保持最大有界组合在既有单成员字节上限内。旧测试 helper 的 lock manifest/bundle 使用独立身份，
修正前置与 lock 证据的合成同版本冲突。
本片判据和测量是有限合成数据，正式组件测试、实际度量、完整 lock 数据来源、真实
authority/current、合法读取、跨 owner 原子性、正式发行及 integration 仍待验收。
无新增依赖。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0598 | B5-W0551 | gate-catalog | partial | 每组件精确预选 case 和逐项观察，组件真实执行待验。 |
| O-05-0599 | B5-W0552 | gate-catalog | partial | 每组件预选资源上限及独立测量，环境真实度量待验。 |
| O-05-0600 | B5-W0553 | gate-catalog | partial | 每组件选定错误分类与观察，实际错误边界待验。 |
| O-05-0601 | B5-W0554 | gate-catalog | partial | 每组件选定清理目标及观察，实际清理待验。 |
| O-05-0602 | B5-W0555 | gate-catalog | partial | 重复构建的精确依赖与输出夹具比较，实构建和完整 lock 来源待验。 |
| O-05-0603 | B5-W0556 | gate-catalog | partial | 候选范围、双前置、逐义务推导和当前证据；正式结果与后继独立验收待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，及
`spec/contract/source_inputs/contract_subject_r36/` 下的
`dependency_lock_predecessor.py`、`baseline_predecessors.py`、
`baseline_assessment.py`、`test_baseline_assessment.py`、`test_gate_result_closure.py`、`README.md`。

核单故障与未知、闭包、选定 predicate、认证证据精确字节、结果聚合、效期、
前置撤回、来源证明篡改、旧调用兼容。采用本机 CPython 3.9.6 与 3.13.16 默认模式，
运行定向与相关组合回归。核原表、路径、链接和 `git diff --check`。
独立语义与结构审查精确候选。输入漂移、越界、权威缺口或 P1/P2 未闭时停止。
已提交变更用新提交回滚。

## 验收

最终候选在 CPython 3.9.6 和 3.13.16 默认模式各运行 222 项
contract_subject_r36 与 evidence_trust_r36 组合回归。3.9.6 通过 221 项并跳过
1 项既有 SQLite 用例，3.13.16 全部通过。含 13 项本片测试，覆盖单故障、未知、
两组件的 32×64 重复构建、双前置、独立签名、摘要和版本冲突。
使用本机解释器，未引入未锁定镜像。六项原表映射、11 路径白名单及
`git diff --check` 核对通过。

初审两项 P2 为跨组合版本摘要冲突和最大重复构建的证据成员超界。修复后，
独立语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。
P3 为错 lock 的 BuildRun 负例同时存在未重封摘要，后继补单一变量回归。
偏差为修正旧 lock 测试 helper 的 manifest/bundle 同版本身份复用并更新白名单，
测量认证改作完整类型化测量的 canonical Digest 承诺。CT519 超大 expires_at
异常 P3 已补时间上界及定向断言。实际度量、真实 authority、合法读取、
跨 owner 原子性及正式发行仍待验。六项原工作仍 `open`，原案例仍 `not_executed`。
全域 C2/C3 仍 `in_progress`。后继核 baseline 候选的本地历史及 integration 消费。
