# CT500 r36 受限测试执行环境复核

`accepted`（有限 C3）。验证一项合成执行前置如何消费精确 BP02 准入与 BP05 环境当前观察。

## 范围和权威

采用 CT312 选定的 accepted r36。依据 member09 第 227–247 行及 member11 第 134–168、411–412 行。
关联 B5-W0437、B5-W0441–0442、B5-W0676–0678，承接 CT499 的环境相关必需拒绝场景。
CT151 的 r29 接口已比较 Query 内的精确环境引用。CT500 复用现有 r36 引用、时间窗与比较结果表示，
在独立的 r36 输入中比较已选的准入候选、执行请求候选，以及分别属于 BP02 和 BP05 的当次观察。
验证候选摘要、同一受限测试目标、Fixture、用途、作用域和完整环境引用。分别检测失效、撤回、过时与未知。
执行请求携带独立 BP03 授权引用，执行时核该授权引用与当次观察一致。准入发行时的环境当前性、
授权原决定及其实际消费、真实来源与合法读、实际准入与执行、
资格认证、部署及 Gate 进入各自验收。

## 所有权、验证、停止和回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`、`plans/contract_foundation/R36_BP05_REQUIRED_GATE_CASE_TRACE.md`
和 `spec/contract/source_inputs/assessment_environment_r36/` 下的 `restricted_test.py`、`test_restricted_test.py`、`README.md`。

用 CPython 3.9 和 3.13 默认模式核正向同版本关系、单项漂移、错误角色、期限、撤回、未知和历史复用。
核原工作矩阵、路径、本地链接和 `git diff --check`。独立语义和结构复核精确候选。
输入或范围漂移、P1/P2 未闭时保留可审差异并停受影响验收。新显式提交用于回滚。验收记录偏差和 P3。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 21 项，共含 13 项 CT500、8 项 Evidence Trust 回归。
核六组原工作及原父、八条白名单路径、五条新增链接与 `git diff --check`。
首审问题按当次准入结论、精确授权引用、时间与执行状态修复。复审发现序列化前必须将夹具时间限制在
非负 63 位整数范围，已补两版回归。最终独立语义和结构复审分别为 P1/P2/P3 0/0/0 和 0/0/1。
P3 为错 BP02/BP03 观察发行者与错 actor 的仓库回归缺项，独立补测均已拒绝。
旧 r29 Environment 套件本机缺少锁定工具环境和 `jsonschema`，本轮未执行到用例。
验收限于 C3 合成输入比较，实际准入、合法读取与执行仍待验证。原工作为 `open`，原案例为 `not_executed`。
