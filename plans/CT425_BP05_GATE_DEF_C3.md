# CT425 bp05 gate-definitions/execution/independence limited C3 reference model

`in_progress`。目标：为 bp05 **gate-definitions 36 + execution 31 + independence 27 = 94 父**建立有限
C3 参考模型与测试：gate 定义、execution 无 aggregate、branch 独立。范围仅 reference model，不声明
真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_GATE_DEF_C3.md、
spec/contract/reference_models/bp05_gate_def_v1/{bp05_gate_def.py,test_bp05_gate_def.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member11 与 ADR-BP05-002-R1；bp05 的 94 父。

## Model and tests

`GateDefinition`：definition、execution、independence。

测试 3 个 case：definition、execution、independence。

## Verification

运行 `python3 spec/contract/reference_models/bp05_gate_def_v1/test_bp05_gate_def.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，94 父全部 out。
Deviations: none beyond the 94 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_gate_def.py`、`test_bp05_gate_def.py`、`README.md`，3 个 case 全 PASS；
`R36_BP05_GATE_DEF_C3.md` 记录 94 父矩阵（0/0/94）。独立审查尚未完成，CT425 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 3,735。
