# CT511 r36 Gate 定义与封闭目录

`accepted`（有限 C3）。比较 r36 目录内各 Gate 的精确定义输入。

## 范围与权威

依据 accepted r36 member11 第 102–128、182–191、203–217、320–345 行，
member12 的八个 Kernel freeze 前置和有效 ADR-BP05-002-R1。
复用 CT481 的成员字节与引用校验、CT493 的定义选定边界及旧 `gate_v1` 的目录对照。
旧候选的编码和绑定仅适用于各自版本。本片无新增依赖。

按 13 项目录比较一个定义。定义锁同一 accepted Blueprint、精确 Contract、
允许的主体分支、前置主题关系、义务映射和分别选定的 evaluator、Fixture、
policy/profile、证据规则、有效性、撤回、超时/未知和结果权威。扩展测试依赖、
适用 Module 前置与 Kernel freeze 的八个无条件前置按原条件核。首个基线的排除
仅适用于兼容性演进的前任迁移义务。超时或未知的输入保留未决。
验证范围为定义与其输入投影、合成 Contract 检查点和目录保护。
实际主体内容解析、策略来源和当前性、适用性求值、实际前置结果及正式 Gate 按各自阶段验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0498 | B5-W0451 | gate-definitions | partial | 核定义与目录中允许的唯一主体分支。 |
| O-05-0499 | B5-W0452 | gate-definitions | partial | 核独立解析的 accepted r36 成员及 ADR。 |
| O-05-0500 | B5-W0453 | gate-definitions | partial | 核同一已核选定 Contract 内容检查点。 |
| O-05-0501 | B5-W0454 | gate-definitions | partial | 核必需前置类型、主题关系及原条件。 |
| O-05-0502 | B5-W0455 | gate-definitions | partial | 核独立义务映射和必需语义组。 |
| O-05-0503 | B5-W0456 | gate-definitions | partial | 核独立选定 evaluator 的精确引用。 |
| O-05-0504 | B5-W0457 | gate-definitions | partial | 核独立选定 Fixture 的精确引用。 |
| O-05-0505 | B5-W0458 | gate-definitions | partial | 核独立选定 policy revision。 |
| O-05-0506 | B5-W0459 | gate-definitions | partial | 核独立选定 profile revision。 |
| O-05-0507 | B5-W0460 | gate-definitions | partial | 核独立选定证据规则及逐义务引用。 |
| O-05-0508 | B5-W0461 | gate-definitions | partial | 核独立选定的有效性规则。 |
| O-05-0509 | B5-W0462 | gate-definitions | partial | 核独立选定的撤回规则。 |
| O-05-0510 | B5-W0463 | gate-definitions | partial | 核超时及未知前置的未决语义。 |
| O-05-0511 | B5-W0464 | gate-definitions | partial | 核独立选定的结果发行权威。 |
| O-05-0512 | B5-W0465 | gate-definitions | partial | 核 13 项闭集和合法主体与前置。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、
`plans/contract_foundation/R36_GATE_DEFINITION_APPLICABILITY_TRACE.md` 及
`spec/contract/source_inputs/contract_subject_r36/` 下的
`gate_definition.py`、`test_gate_definition.py`、`README.md`。

Docker daemon 不可用，使用本机 CPython 3.9 和 3.13 默认模式。核全目录分支、
八项冻结前置、受条件约束的前置、义务映射、语义版本漂移、源选择与摘要。
核原表、白名单、链接、`git diff --check`，由独立语义和结构审查精确候选。
输入漂移、越界、实质权威缺口或 P1/P2 未闭时停止受影响验收。已提交变更用新提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各运行 256 项扩展回归，含 11 项本片测试。
3.13.16 全过，3.9.6 通过 255 项并跳过 1 项既有 SQLite 日志模式用例。
核 15 条原义务映射、八条白名单路径、五个文档链接及 `git diff --check`。
环境偏差为 Docker daemon 不可用及 3.9.6 的既有用例跳过。

独立语义终审 P1/P2/P3 为 0/0/0，结构终审为 0/0/1。首基线排除仅能绑定
兼容性演进的前任迁移义务，维持其他义务。两版独立补验均核 13 个合法目录定义并
拒绝 196 个排除变体。P3 为持久用例缺少同组不同谓词和证据规则的测试。独立补验
确认重新选定后可以通过，沿用原选择时拒绝。

证据范围为定义投影及合成 Contract 检查点。实际策略来源和当前性、适用性求值、
前置结果消费与正式 Gate 仍待验收。原父仍为 `open`，原案例仍为 `not_executed`，
全域 C2/C3 仍 `in_progress`。后继从 B5-W0466 核执行前固定权威策略版本，
再核原 Gate Applicability Authority 的适用性输出及正向排除条件。
