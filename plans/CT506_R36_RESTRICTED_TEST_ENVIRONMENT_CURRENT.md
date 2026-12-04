# CT506 r36 受限测试环境当前读

`accepted`（有限 C3）。准入和执行已接入同一精确 BP05 环境版本的本地当前读。

## 范围与权威

依据 accepted r36 member09 第 227–250 行、member11 第 134–168、411–412 行及 member08 的版本化当前状态约束。
将 CT505 的 BP05 本地当前读接入 CT504 的完整声明准入及执行入口。
准入观察的摘要绑定本地 checkpoint，准入候选继续绑定该观察的精确引用。
执行要求当次观察和原准入观察绑定同一个 checkpoint，读取当前头时核其提交时间覆盖准入时点，
并核当次声明有效。替换、撤回、缺头、错 checkpoint、历史错绑或 SQLite 查询故障均阻断正向比较。
沿用既有完整声明、来源与授权比较。一次本地 SQLite 读事务校验同一头及其时间边界。

真实认证及合法读取、跨 owner 一致性、物理执行、实际 Gate 和当前读之后的效果提交仍待对应验收。
CT500–CT504 的合成比较入口仍可供独立夹具使用。使用 CT505 生命周期的入口要求实际本地读成功。

| 原父 | 工作 | 阶段 | 本片覆盖 | 理由 |
|---|---|---|---|---|
| O-05-0488 | B5-W0441 | assessment-env | partial | 合成准入消费精确本地 BP05 头，仍依独立来源及授权检查。 |
| O-05-0489 | B5-W0442 | assessment-env | partial | 本地执行边界核原准入绑定、当次头和精确环境。 |
| O-05-0724 | B5-W0677 | fixtures | partial | 本地覆盖撤回、替换、过期和读故障，原正式案例待执行。 |
| O-05-0725 | B5-W0678 | fixtures | partial | 本地覆盖错误绑定与历史错配，原正式案例待执行。 |

## 所有权、验证、停止与回滚

主会话唯一 writer。白名单为本计划、`STATUS.md`、`plans/README.md`、
`plans/contract_foundation/C2_C3_COMPLETION_PATH.md`，以及
`spec/contract/source_inputs/assessment_environment_r36/` 的 `restricted_test.py`、`lifecycle.py`、
`current_use.py`、`test_current_use.py` 和 `README.md`。

在本机 CPython 3.9、3.13 默认模式运行当前读和相邻环境及 Evidence Trust 回归。
核首次签发后的准入与执行正向、替换、撤回、缺头、损坏、准入早于本地首发、
错误 checkpoint、原引用重标及合成入口兼容。核原表、白名单和 `git diff --check`，独立语义及结构审查精确候选。
输入漂移、越界或 P1/P2 未闭时停受影响验收。已提交变更用新显式提交回滚。

## 验收

CPython 3.9.6 和 3.13.16 默认模式各通过 83 项，含 9 项当前读、
59 项环境相关回归及 15 项 Evidence Trust 回归。确认四条原表映射、九条白名单路径、
五处新增链接和 `git diff --check`。独立语义和结构审查均为 P1/P2/P3 0/0/0。

独立补测验证旧观察摘要兼容、原准入引用拒绝重封的观察、以及两阶段各使用一次读取事务。
在同一 WAL 文件的两个连接中，替换在快照前提交时拒绝旧头，快照建立后提交时本次读仍一致，
下次读拒绝旧头。偏差为无。

验收范围为 SQLite 本地快照和日志记录的时点。真实认证、合法读取、跨 owner 一致性与效果提交待验。
原工作仍为 `open`，原案例仍为 `not_executed`，全域 C2/C3 仍在进行。
