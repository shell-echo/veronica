# CT408 bp01 state/transition records limited C3 reference model

`in_progress`。目标：为 bp01 剩余 10 个 phase 共 **40 父**建立有限 C3 参考模型与测试：record edge、
final outcome、generation +1、context assembly、activation、restriction race。范围仅 reference model，
不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_STATE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_state_v1/{bp01_state.py,test_bp01_state.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 40 父。

## Model and tests

`StateRecord`：record、final_outcome、generations、assembly、activation、restriction_race。

测试 6 个 case：record、outcome、generation、assembly、activation、restriction。

## Verification

运行 `python3 spec/contract/reference_models/bp01_state_v1/test_bp01_state.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，40 父均为 partial。
Deviations: none.

当前候选已生成：`bp01_state.py`、`test_bp01_state.py`、`README.md`，6 个 case 全 PASS；
`R36_BP01_STATE_C3.md` 记录 40 父矩阵（0/40/0）。独立审查尚未完成，CT408 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,410 父尚无
matrix 入口。
