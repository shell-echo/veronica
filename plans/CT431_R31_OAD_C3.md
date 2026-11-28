# CT431 r31 OAD shape-only C3 reference model

`in_progress`。目标：为 **r31 OAD 379 父**建立 entry-only shape fixture（ownership/enforce/binding），
三谓词为 shape-only premise，不绑定父。范围仅 reference model，不声明真实 source/current、读取、
事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_R31_OAD_C3.md、
spec/contract/reference_models/r31_oad_v1/{r31_oad.py,test_r31_oad.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

r36_r31_oad_disposition.csv（379 父）+ r36_r31_oad_work.csv；权威 r36 member08 + r31 OAD ADR。三谓词
为 shape-only，不从 Blueprint 推导。

## Model and tests

`R31`：ownership、enforce、binding。

测试 3 个 case：ownership、enforce、binding。

## Verification

运行 `python3 spec/contract/reference_models/r31_oad_v1/test_r31_oad.py`；并核对
`git diff --check`、白名单路径与 r31 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供 entry-only fixture，379 父全部 out。
Deviations: none beyond the 379 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`r31_oad.py`、`test_r31_oad.py`、`README.md`，3 个 case 全 PASS；
`R36_R31_OAD_C3.md` 记录 379 父矩阵（0/0/379）。独立审查尚未完成，CT431 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 570 父无本类矩阵行。
