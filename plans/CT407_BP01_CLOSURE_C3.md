# CT407 bp01 closure/cancel/resume limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 剩余 10 个 phase 共 **51 父**建立有限 C3 参考模型与测试：execution
closure、local transaction、request-cancel 边、unique root、resume ancestor 限制、cleanup boundary。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_CLOSURE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_closure_v1/{bp01_closure.py,test_bp01_closure.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 51 父。

## Model and tests

`ExecutionClosure`：closure、local_transaction、request_cancel、unique_root、resume、cleanup_boundary。

测试 6 个 case：closure、transaction、cancel、root、resume、cleanup。

## Verification

运行 `python3 spec/contract/reference_models/bp01_closure_v1/test_bp01_closure.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试证明 4 父的部分谓词、47 父 out。
Deviations: none.

当前候选已生成：`bp01_closure.py`、`test_bp01_closure.py`、`README.md`，6 个 case 全 PASS；
`R36_BP01_CLOSURE_C3.md` 记录 51 父矩阵（0/4/47）。

## Acceptance

- 语义 reviewer 在 `8a5eb7ea` 指出 42→4 partial、closure 用 quiescent 顶替 closed、cleanup 反向、
  root replay。已修：closure 要求 descendants closed、retired allocation 不授权写、root replay 历史、
  resume ready/waiting、矩阵 0/4/47、6 个 case。
- 本切片只声明 4 父的部分谓词、47 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 省略 WorkOrder-open 之外的 checkpoint/fencing、ancestor reduction 全表；47 父 out；
  C3/C4–C7/Gate/runtime/成熟度未提升。
- P3 residual：-O 假绿、request_cancel 缺口；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,450 父尚无
matrix 入口。
