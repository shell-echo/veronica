# CT519 r36 baseline 的双前置消费

`accepted`（有限 C3）。

## 范围与权威

accepted r36 member11 第 203–217、282–292、320–329 行要求 baseline
独立核精确 Contract 与依赖锁的当前通过结果及原证据。复用 CT497 和 CT518，
对同一 baseline 及其精确 Contract、lock、reader、lineage 组合两项核验。
直接 Contract 前置要求独立用途的原证据和 Result Authority 的当次签名观察，
并核与 lock 所绑定的精确当前 Contract 结果及原发行记录一致。两项核验后
重读各本地结果和信任位置。真实 authority、合法读、跨 owner 原子性、
baseline 组件及完整 Gate 仍待验收。无新增依赖。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0597 | B5-W0550 | gate-catalog | partial | 独立复验 baseline 的精确 Contract 结果和双前置；真实来源及完整 baseline 待验。 |
| O-05-0596 | B5-W0549 | gate-catalog | partial | 在同一 baseline 中组合 CT518 的锁前置与独立 Contract 前置。 |
| O-05-0532 | B5-W0485 | gate-definitions | partial | 复核两项本地结果、消费方、证明及当次信任位置；真实跨 owner 消费待验。 |

## 所有权、验证、停止与回滚

主会话为唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下的
`artifact_predecessor.py`、`baseline_predecessors.py`、
`test_baseline_predecessors.py`、`README.md`。

核精确双前置、各自用途、当前证据、错配、撤回、过期、历史重放及中途漂移。
复用现有 CT497/CT518 比较，核原调用兼容。使用本机 CPython 3.9.6 与
3.13.16 默认模式运行定向及相关组合回归。核原表映射、白名单、链接及
`git diff --check`。独立语义与结构审查精确候选。输入漂移、越界、权威缺口或
P1/P2 未闭时停止验收。已提交变更使用新提交回滚。

## 验收

初始候选在 CPython 3.9.6 和 3.13.16 默认模式各运行 206 项
contract_subject_r36 与 evidence_trust_r36 组合回归，3.9.6 跳过 1 项既有 SQLite 用例。
独立结构初审两版各通过 38 项直接组合回归。最终候选两版各通过 12 项本片定向测试，
其余 197 项复用未受影响的组合回归。使用本机解释器，未引入未锁定镜像。
原表三项映射、九路径白名单、文档链接、`git diff --check` 均核对通过。

两轮 P2 为新直接消费记录及访问引用的同版本冲突，随后扩充至完整已选证明与绑定记录。
修复后独立语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。
P3 剩余风险为直接观察的超大 expires_at 缺少上界，JSON 序列化可能产生异常或额外资源开销。
真实 authority、合法读、跨 owner 原子性及完整组件验收仍开放。
三项原工作保持 `open`，原案例保持 `not_executed`。全域 C2/C3 仍 `in_progress`。
后继聚合 B5-W0551–0556 的组件、资源、错误、清理、可复现依赖消费及 baseline 结果边界。
