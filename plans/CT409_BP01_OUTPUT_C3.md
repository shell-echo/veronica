# CT409 bp01 output source/workspace/convergence limited C3 reference model

`in_progress`。目标：为 bp01 剩余 15 个 phase 共 **44 父**建立有限 C3 参考模型与测试：output 非权威、
WWA 字段、三类 restriction、live write producer、create-root 唯一、pure convergence、source cut。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_OUTPUT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_output_v1/{bp01_output.py,test_bp01_output.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 44 父。

## Model and tests

`OutputSource`：output、writer_assignment、restriction、live_write、create_root、convergence、source_cut。

测试 7 个 case：output、assignment、restriction、live、root、convergence、cut。

## Verification

运行 `python3 spec/contract/reference_models/bp01_output_v1/test_bp01_output.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，44 父均为 partial。
Deviations: none.

当前候选已生成：`bp01_output.py`、`test_bp01_output.py`、`README.md`，7 个 case 全 PASS；
`R36_BP01_OUTPUT_C3.md` 记录 44 父矩阵（0/44/0）。独立审查尚未完成，CT409 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,366 父尚无
matrix 入口。
