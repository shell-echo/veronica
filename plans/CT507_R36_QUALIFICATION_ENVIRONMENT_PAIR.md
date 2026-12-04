# CT507 r36 资格认证实现对的环境绑定

`in_progress`（有限 C3）。

## 范围与权威

依据 accepted r36 member09 第 252–269 行、member10 第 173–185 行及 member11 第 118、162–168 行。
以独立选定的合成 Profile/Witness 输入为准，核两个实现各自的准入、执行、环境和原观察绑定。
两路各自运行 CT506 本地当前检查，并要求本夹具的精确 `restricted-test` 用途。观察摘要绑定实现、准入、执行、环境、checkpoint、运行与
状态归属、故障证据引用、覆盖和时点。逐项比较独立要求的共同字段，核声明内容差异清单，
保留不同环境。覆盖缺项、观察错绑、共用同一运行或状态归属、共同条件不相容均阻断。
同一观察版本或环境版本的内容冲突，以及同作用域的当前头冲突，也阻断比较。

验收范围为一组有限 fixture 的环境、观察和覆盖关系。真实独立实现、实际故障证据、授权、
资格认定、合法读取、实际 Gate 和适用性按各自范围验收。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0398 | B5-W0351 | subject-branches | partial | 保留完整实现对中每个实现的精确环境与观察，正式主体及 Gate 待验。 |
| O-05-0490 | B5-W0443 | assessment-env | partial | 允许不同环境，核共同条件、差异及独立选定覆盖，实际独立性及故障证据待验。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md` 和
`spec/contract/source_inputs/assessment_environment_r36/` 的 `qualification.py`、`test_qualification.py`、
`test_current_use.py`、`README.md`。

本机 CPython 3.9 和 3.13 默认模式运行新比较及相邻环境与 Evidence Trust 回归。
核不同环境正向、两侧当前头、交换观察、原引用重封、差异缺项、共同条件错配、未决与失败覆盖、实现归属冲突。
核原表及路径、链接和 `git diff --check`。由独立语义和结构审查精确候选。
输入漂移、越界、出现实质权威缺口或 P1/P2 未闭停受影响验收。已提交变更用新显式提交回滚。
偏差与剩余风险随验收记录。
