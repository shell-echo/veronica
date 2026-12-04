# CT501 r36 受限测试环境支撑来源复核

`in_progress`（有限 C3）。

## 范围和权威

采用 CT312 选定的 accepted r36。依据 member09 第 227–247 行和 member11 第 134–168、411–412 行。
沿 CT500 的受限测试执行比较入口，编码一组支持环境声明的合成 Contract 包来源切点。
环境修订的完整引用和声明摘要绑定该切点、包、用途及作用域。执行时独立选择并比较原来源的当次观察，
核精确执行、版本、来源、切点、效期与当前处置。环境摘要保持相同时，切点漂移、来源撤回或缺失、
当前性未知或历史观察重放均阻断正向比较。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0484 | B5-W0437 | assessment-env | partial | 核一组有界来源切点及当次状态。全声明来源闭包和真实认证读取待验。 |
| O-05-0489 | B5-W0442 | assessment-env | partial | 接入精确准入环境的合成执行前复核。目标环境的实际执行待验。 |

实际来源认证及合法读取、BP02 准入发行时的独立来源复核、完整环境声明、发行和持久化、
实际受限测试、资格认证、部署与 Gate 各进入相应验收。工作及案例沿用原表状态。

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_BP05_REQUIRED_GATE_CASE_TRACE.md`，
以及 `spec/contract/source_inputs/assessment_environment_r36/` 下的 `restricted_test.py`、
`test_restricted_test.py`、`README.md`。

用本机 CPython 3.9、3.13 默认模式运行环境比较与 Evidence Trust 当前性回归。
核同一声明及原切点正例、无切点或来源、同摘要漂移、撤回、未知、选错来源角色、
跨执行复用、过期及历史重放。逐行核原义务、work、disposition 和路径白名单，运行 `git diff --check`。
对精确候选做独立语义和结构审查。发现输入漂移、超范围或未闭 P1/P2 时保留差异并停止受影响验收。
已提交变更用新显式提交回滚。

## 偏差和剩余风险

验收时登记偏差与 P3。候选只覆盖一组按声明选定的支撑来源和执行阶段。
