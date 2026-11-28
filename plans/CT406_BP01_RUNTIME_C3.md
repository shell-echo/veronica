# CT406 bp01 execution/termination/serialization limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 剩余 11 个 phase 共 **69 父**建立有限 C3 参考模型与测试：request 边、
closed outcome、crash recovery current、ExecutionContext 四字段、serialization、immutable criteria。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_RUNTIME_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_runtime_v1/{bp01_runtime.py,test_bp01_runtime.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 69 父。

## Model and tests

`RuntimeState`：request、terminal、crash_recovery、execution_context、serialized、immutable_criteria。

测试 6 个 case：request、terminal、recovery、context、serialization、criteria。

## Verification

运行 `python3 spec/contract/reference_models/bp01_runtime_v1/test_bp01_runtime.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 2 父的部分谓词、67 父 out。
Deviations: none.

当前候选已生成：`bp01_runtime.py`、`test_bp01_runtime.py`、`README.md`，6 个 case 全 PASS；
`R36_BP01_RUNTIME_C3.md` 记录 69 父矩阵（0/2/67）。

## Acceptance

- 语义 reviewer 在 `7dd64239` 指出 request 边反例、67 父无检查、ExecutionContext/serialization/
  criteria 过称。已修：request-stop→stopping、request-suspend→suspending、closed absorbing、
  矩阵 0/2/67、6 个 case。
- 本切片只声明 2 父的部分谓词、67 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: request-suspend 仅模型检查，未计入 69 父；ExecutionContext 四字段非 member02 语义。
- P3 residual：terminal succeeded、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,501 父尚无
matrix 入口。
