# CT405 bp01 suspend/close/completion/CAS limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 剩余 10 个 phase 共 **78 父**建立有限 C3 参考模型与测试：suspend 证据
current、transition from/to/closed absorbing、completion conclusive、CAS expected current + one-shot、
close outcome precedence。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_SUSPEND_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_suspend_v1/{bp01_suspend.py,test_bp01_suspend.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 78 父。

## Model and tests

`SuspendClose`：confirm_suspend、transition、completion、cas_consume、outcome_precedence。

测试 5 个 case：confirm、transition、completion、CAS、precedence。

## Verification

运行 `python3 spec/contract/reference_models/bp01_suspend_v1/test_bp01_suspend.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试证明 48 父的部分谓词、30 父 out。
Deviations: none.

当前候选已生成：`bp01_suspend.py`、`test_bp01_suspend.py`、`README.md`，5 个 case 全 PASS；
`R36_BP01_SUSPEND_C3.md` 记录 78 父矩阵（0/48/30）。

## Acceptance

- 结构 reviewer 在 `7bfa5a0b` 指出 confirm-suspend 接受 closed、precedence 拒绝 failed+cancelled、
  30 父无谓词。已修：suspending→suspended、failed>cancelled>succeeded、all-false 拒绝、
  WorkOrder phase、CAS 绑 assignment、矩阵 0/48/30、5 个 case。
- 本切片只声明 48 父的部分谓词、30 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：phase 枚举重复、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,577 父尚无
matrix 入口。
