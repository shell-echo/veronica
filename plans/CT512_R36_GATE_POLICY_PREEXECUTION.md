# CT512 r36 Gate 策略的执行前选定

`in_progress`（有限 C3）。核原策略权威的版本、执行前选定及消费时的当前观察。

## 范围与权威

依据 accepted r36 member11 第 182–191、203–217 行、member10 的 Witness 和
Evaluation 预先固定规则，以及 B5-W0466、B5-W0797。
复用 CT511 的定义与 Contract 检查点和 CT486/CT489 的独立证明验证入口。
Evidence Trust 的策略记录继续承担验证用途。具体 Gate 策略保持原权威的独立版本，
由本夹具独立选定其发行者。无新增依赖。

本夹具以一个整数阈值和重复次数为策略载荷。定义绑定该版本，执行绑定精确定义、
主体、evaluator、Fixture、profile 和策略。原权威分别提供执行前的选定观察与
消费时的当前观察，两者都绑定同一执行身份及策略版本。执行前选定须有可比较的
先后时点。每个观察用独立选定的证据与验证帧核验，消费方需匹配定义指定权威。
过期、撤回、错发行者、重复版本冲突和执行后换绑均阻断复验。

范围限于测试夹具的策略载荷、观察、时点和本地证明验证。真实策略服务、实际执行和
测量、跨来源一致性、合法读取、适用性求值和正式结果按各自阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0513 | B5-W0466 | gate-definitions | partial | 核同一定义所选策略、原权威观察及执行前固定关系。真实来源待验。 |
| O-05-0844 | B5-W0797 | execution | partial | 以选定阈值、重复次数和 evaluator/Fixture 核一次执行的策略版本。实际执行、种子、测量及来源待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_GATE_DEFINITION_APPLICABILITY_TRACE.md`，及
`spec/contract/source_inputs/contract_subject_r36/` 下的 `gate_policy.py`、
`test_gate_policy.py`、`README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。验证合法先后、
按原阈值复验、换绑、原观察摘要、时点、当前撤回、两份证明及独立选定。
核原表、白名单、链接和 `git diff --check`，由独立语义和结构审查精确候选。
输入漂移、越界、实质权威缺口或 P1/P2 未闭时停止受影响验收。已提交变更用新提交回滚。

## 验收

验证、偏差和剩余风险待候选审查后记录。全域 C2/C3 仍 `in_progress`。
