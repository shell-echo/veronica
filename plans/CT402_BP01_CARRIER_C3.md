# CT402 bp01 context/derived/immutable revision/transition decision limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 的 **Context内容 16 + DerivedContextResult 13 + ImmutableExecutionRevision
12 + ImmutableTransitionDecision 12 = 53 父**建立有限 C3 参考模型与测试：content 非权威、derived
五字段（含 depth）且不覆盖源、revision 四字段、decision 四字段。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_CARRIER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_carrier_v1/{bp01_carrier.py,test_bp01_carrier.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 53 父。

## Model and tests

`ContextCarrier`：content_not_authority、derived、execution_revision、transition_decision。

测试 4 个 case：content、derived、revision、decision。

## Verification

运行 `python3 spec/contract/reference_models/bp01_carrier_v1/test_bp01_carrier.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试证明 29 父的部分谓词、24 父 out。

当前候选已生成：`bp01_carrier.py`、`test_bp01_carrier.py`、`README.md`，4 个 case 全 PASS；
`R36_BP01_CARRIER_C3.md` 记录 53 父矩阵（0/29/24）。

## Acceptance

- 结构 reviewer 在 `1554948e` 指出 24 父无维度、16 父与 CT401 重叠。已修：矩阵 0/29/24、
  5,867/602 口径、derived 空串拒绝、4 个 case。
- 本切片只声明 29 父的部分谓词、24 父 out；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：derived 字段真值、context 单组合、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,851 父尚无
matrix 入口。
