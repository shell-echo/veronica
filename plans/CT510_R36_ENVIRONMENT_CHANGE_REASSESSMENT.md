# CT510 r36 环境变化后的消费者重评

`in_progress`（有限 C3）。环境当前头变化后，原消费者重新核对各自依赖。

## 范围与权威

依据 accepted r36 member11 第 133–178、193–217、337–339 行，
member10 第 240–248 行、member12 第 100–112 行和 B5-W0450。
复用 CT505 的本地环境生命周期、CT506–CT509 的消费者入口和既有旧版
`production_v1` 的就绪前置选择关系。旧候选的编码及整套运行环境留在其版本范围。
本片无新增依赖。

以各原 owner 已独立选定的夹具记录为输入。就绪侧复核 CT508 的同部署资格及评估，
并逐项匹配 EvaluationGate 和 ProductionReadinessGate 各自的适用性、准确的评估
决定及两个结果候选。环境、正式激活集合、主体、定义、执行和前置结果引用须保持其
精确关系。同一适用性、定义或结果版本只能指向一个精确 Gate 输入。
本地头替换后验证当前用途拒绝旧引用，历史可按原请求恢复。受限测试和部署作用域
分别重验，并保留未受影响的单独消费者。测试覆盖新记录链可消费、部分换绑与跨环境
转用失败。

范围限于这些消费者的有限记录、SQLite 快照和合成前置。各原 owner 保留发行职责。
正式定义、适用性求值、真实来源授权、真实故障结果和生产批准仍按各自阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0497 | B5-W0450 | assessment-env | partial | 核本地环境换版对选定消费者和就绪前置的精确重验。实际 owner 通知、全域适用性及正式裁决待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 下的 `reassessment.py`、
`test_reassessment.py`、`test_current_use.py` 和 `README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。核旧候选与未受影响
作用域、已签历史、重评后的新候选、单项错配、时点、非正结果、原 owner 与白名单。
由独立语义和结构审查精确候选。输入漂移、越界、实质权威缺口或 P1/P2 未闭时
停止受影响验收。已提交变更用新提交回滚。

## 验收

验证、偏差和剩余风险待精确候选审查。全域 C2/C3 仍 `in_progress`。
