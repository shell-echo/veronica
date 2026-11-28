# CT432 bp01 remaining shape-only C3 reference model

`in_progress`。目标：为 **bp01 余 312 父**（原 1,105 父中 CT398–CT410 未覆盖部分）建立 entry-only
shape fixture（authority/admission/effect），三谓词为 shape-only premise，不绑定父。范围仅
reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP01_ORIGINAL_C3.md、
spec/contract/reference_models/bp01_remaining_v1/{bp01_remaining.py,test_bp01_remaining.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

bp01_obligations.csv 余量 312 父；权威 r36 member02 + BP01 ADR。三谓词为 shape-only，不从
Blueprint 推导。

## Model and tests

`Bp01Remaining`：authority、admission、effect。

测试 3 个 case：authority、admission、effect。

## Verification

运行 `python3 spec/contract/reference_models/bp01_remaining_v1/test_bp01_remaining.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供 entry-only fixture，312 父全部 out。
Deviations: none beyond the 312 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp01_remaining.py`、`test_bp01_remaining.py`、`README.md`，3 个 case 全 PASS；
`R36_BP01_ORIGINAL_C3.md` 记录 312 父矩阵（0/0/312）。独立审查尚未完成，CT432 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 258 父无本类矩阵行。
