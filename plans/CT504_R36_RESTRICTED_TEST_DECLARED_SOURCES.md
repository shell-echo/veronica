# CT504 r36 受限测试已声明来源复核

`in_progress`（有限 C3）。

## 范围与权威

依据 accepted r36 member09 第 227–250 行、member11 第 134–168、411–412 行和 ADR-BP05-002-R1。
把 CT503 环境声明接入 CT500–CT502 的准入与执行比较。两个阶段使用同一精确声明并分别核其效期、
用途、租户、主体、lineage 和申报的 Contract 包。每个已声明直接来源及其完整原切点序列都须有一份
按来源 owner、阶段、环境、精确消费方、时点和摘要绑定的当次观察。
准入摘要绑定签发时的 BP05 环境观察与所有原来源观察。执行重查这组历史输入和自己的当次观察。
同一摘要下的切点漂移、缺漏、多余、同选同漏、冲突、撤回、未知、阶段或消费方错配须阻断正向比较。

沿用单来源夹具已有摘要编码和入口。完整声明使用 CT503 摘要及独立的观察形状。
真实来源认证、合法读取、实际准入与执行、全部应有及传递来源、适用性、资格认证和正式 Gate 进入相应验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0474 | B5-W0427 | assessment-env | partial | 在准入和执行时逐项核声明已绑定的直接来源及切点。 |
| O-05-0484 | B5-W0437 | assessment-env | partial | 各阶段核每项合成来源的漂移、撤回、缺漏和未知。 |
| O-05-0488 | B5-W0441 | assessment-env | partial | 核签发所选完整声明及所有已声明来源观察。 |
| O-05-0489 | B5-W0442 | assessment-env | partial | 核同一准入的历史来源观察和实际执行入口的当次合成观察。 |
| O-05-0725 | B5-W0678 | fixtures | partial | 核合成跨阶段错配及同环境版本的消费前置。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 下的 `declaration.py`、`restricted_test.py`、
`test_declaration.py`、`test_declared_sources.py` 和 `README.md`。

本机 CPython 3.9 和 3.13 默认模式运行声明、准入、执行及相关 Evidence Trust 回归。
核多 owner 同阶段正向、切点漂移、空集及共同漏项、多余、顺序与重复、历史观察替代、作用域漂移及源状态。
核原表映射、路径与 `git diff --check`，由独立语义及结构审查精确候选。
出现新权威缺口、输入漂移、越界或未闭 P1/P2 时停受影响验收。已提交变更用新显式提交回滚。
偏差和剩余风险随验收记录。
