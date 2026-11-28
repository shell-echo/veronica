# CT427 bp03 core shape-only C3 reference model

`in_progress`。目标：为 **bp03_core 528 父**建立 entry-only shape fixture（scope/decision/
retained-owner），三谓词为 shape-only premise，不绑定父。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP03_CORE_C3.md、
spec/contract/reference_models/bp03_core_v1/{bp03_core.py,test_bp03_core.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

bp03_core_obligations.csv（528 父）；参考背景 r36 member03 core 段。三谓词为 shape-only，
不从 Blueprint 推导。

## Model and tests

`Bp03Core`：scope、decision、retained_owner。

测试 3 个 case：scope、decision、retained。

## Verification

运行 `python3 spec/contract/reference_models/bp03_core_v1/test_bp03_core.py`；并核对
`git diff --check`、白名单路径与 bp03 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供 entry-only fixture，528 父全部 out。
Deviations: none beyond the 528 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp03_core.py`、`test_bp03_core.py`、`README.md`，3 个 case 全 PASS；
`R36_BP03_CORE_C3.md` 记录 528 父矩阵（0/0/528）。独立审查尚未完成，CT427 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 3,098 父无本类矩阵行。
