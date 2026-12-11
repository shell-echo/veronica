# CT522 r36 integration 前置与 Witness 组合

`accepted`（有限 C3）。

## 范围与权威

accepted r36 member11 100–124、193–217、282–292、320–330 行及
member10 3–20、128–162、190–209 行，member12 27–31 行。复用 CT497、CT518、
CT521，在同一精确 integration / baseline / lock / Contract、reader、lineage 下
独立验证三个当前 passed 的前置结果和各自证据读取用途。直接 lock 使用原评估及当次
适用性、政策和证据，直接 Contract 使用其独立证据用途。两项额外签名观察绑定精确 integration，
且所有前置及祖先回执、proof 位置与引用版本组合必须一致。拒绝复用其他用途的访问记录。

组合 integration 候选与独立选定的 Kernel 覆盖及跨 owner 关系。核 member10 的十项
Kernel 覆盖行和四项 scope 行，本 fixture 对每行选定一个正、负、故障分支，
绑定精确 Scenario、owner、实现、环境、输入与适用性，
核各分支执行标识、观察、期望和清理，缺证或未知阻通过。跨 owner fixture 核 2–6 个组件、1–32 条选定组件接口关系、
配置与源/消费的事实引用一致性及分别认证的当前观察。候选精确绑定三前置、
本次 applicability、policy、execution、manifest/bundle、逐义务结果和效期。
使用有界合成测量及证明，不声明实际 Witness 运行或完整实际分支设计覆盖。
真实来源/合法读、跨 owner 物理当前性、真实实现独立性、正式 Gate 及公共激活仍待原阶段验收。
无新增依赖。

| 原父 | 工作 | 阶段 | 覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0606 | B5-W0559 | gate-catalog | partial | integration 对精确 lock 结果的独立复验用途。 |
| O-05-0607 | B5-W0560 | gate-catalog | partial | integration 对精确 Contract 结果的独立复验用途。 |
| O-05-0608 | B5-W0561 | gate-catalog | partial | 有界 Kernel 选定分支的逐项观察与 verdict；实际 Witness 待验。 |
| O-05-0609 | B5-W0562 | gate-catalog | partial | 选定跨 owner 的两侧实际引用/接口组合夹具；真实 owner 当前性待验。 |
| O-05-0610 | B5-W0563 | gate-catalog | partial | 限定 integration 候选的完整证明与聚合；正式结果、公共激活待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_CONTRACT_ARTIFACT_GATE_TRACE.md`，
以及 `spec/contract/source_inputs/contract_subject_r36/` 下
`dependency_lock_predecessor.py`、`integration_predecessors.py`、
`integration_assessment.py`、`test_integration_predecessors.py`、
`test_integration_assessment.py`、`test_baseline_result_use.py`、`README.md`。
核三前置、独立 proof、错配、撤回、过期、同版冲突及各类观测未知/单故障与候选范围。
两版 CPython 3.9/3.13 默认模式运行定向及相关回归，核原表、白名单、链接、
`git diff --check`，独立语义和结构审查精确候选。输入漂移、越界、权威缺口或
P1/P2 未闭时停止验收。已提交变更用新提交回滚。

## 验收

候选在本机 CPython 3.9.6 与 3.13.16 默认模式各运行 250 项
`contract_subject_r36` 与 `evidence_trust_r36` 组合回归，3.9 通过 249 项并跳过 1 项
既有 SQLite 用例，3.13 全部通过。五项原表映射、12 条白名单路径、CT522 文档链接
及 `git diff --check` 通过。初审语义 P1/P2/P3 为 0/1/0，结构为 0/0/2。
P2 为 Scenario、Fixture 和 Execution 的跨角色逻辑身份比较不完整；已补全集合互斥
及同身份异版本、跨行身份复用的拒绝断言。首轮复审确认原 P2 已关闭，另发现跨 owner
逻辑身份比较不完整，已补同 owner 异版本拒绝断言。两版最终受影响回归各 8/8 通过。
独立语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。P3 为多组件多 link 和
直接前置独立过期的测试覆盖余量，STATUS 进度同步问题已关闭。终审核累计 12 条路径、
原表映射及 `git diff --check` 通过，复用已有未受影响回归证据。
偏差为审查后增加两项逻辑身份定向断言；实际验证使用本机解释器。
五项原工作保持 `open`，案例保持 `not_executed`，全域 C2/C3 仍 `in_progress`。
