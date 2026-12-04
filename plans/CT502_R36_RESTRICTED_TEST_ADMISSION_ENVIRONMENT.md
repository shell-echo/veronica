# CT502 r36 受限测试准入环境复核

`in_progress`（有限 C3）。

## 范围与权威

以 CT312 选定的 accepted r36 为输入。依据 member09 第 227–250 行及 member11 第 134–168、411–412 行。
在 CT500–CT501 的合成受限测试链路补 BP02 签发前的环境输入。独立选定的 BP05 环境观察与原 Contract 包来源观察
分别绑定同一精确 BP02 候选、环境版本和签发时点。核原声明、用途、作用域、包、来源切点、处置和效期。
候选摘要同时绑定签发比较选中的两项精确观察引用。两项观察使用独立编码的候选主体摘要，避免循环引用。
执行入口同时复核同一准入的历史前置和 CT500–CT501 的当次观察。缺历史输入、旧观察重标、
把未来执行观察充当签发前置、同摘要来源漂移或来源失效均阻断正向比较。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0484 | B5-W0437 | assessment-env | partial | 核准入签发时一个原来源切点的漂移与失效。完整来源闭包待验证。 |
| O-05-0488 | B5-W0441 | assessment-env | partial | 核一组合成环境的 BP02 签发前置。真实合法来源及其余准入谓词待验证。 |
| O-05-0489 | B5-W0442 | assessment-env | partial | 合成执行同时要求同一准入的历史前置和当次观察。实际执行及其它受限测试输入待验证。 |
| O-05-0725 | B5-W0678 | fixtures | partial | 合成比较核跨阶段置换和精确绑定。正式案例仍待同版执行。 |

完整准入判定与发行、真实认证和合法读取、完整环境声明与来源闭包、实际隔离执行、资格认证与 Gate 进入相应验收。
原工作和案例继续依原表状态。

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_BP05_REQUIRED_GATE_CASE_TRACE.md`，
以及 `spec/contract/source_inputs/assessment_environment_r36/` 下的 `restricted_test.py`、
`test_restricted_test.py`、`README.md`。

本机 CPython 3.9、3.13 默认模式运行环境比较与 Evidence Trust 相关回归。测试分阶段的当次正例、
声明用途与作用域分别错配、同摘要来源漂移、缺失/未知/撤回、精确候选错配、错 issuer、过期和重放。
逐行核原义务、work、disposition 和路径白名单，运行 `git diff --check`，独立语义及结构审查精确候选。
输入漂移、超范围或 P1/P2 未闭时停止受影响验收，保留差异。已提交变更用新显式提交回滚。
