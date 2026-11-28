# CT404 bp01 required execution-state cases limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 的 **Required execution-state cases 45 组 150 父**建立有限 C3 参考模型与
测试：case id/expected/observed outcome 匹配、case 非 authority/maturity、unresolved 非 pass。范围仅
reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_CASES_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_cases_v1/{bp01_cases.py,test_bp01_cases.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 150 case 父。

## Model and tests

`CaseRequirement`：case、no_authority、unresolved_not_pass。

测试 3 个 case：outcome、no authority、unresolved。

## Verification

运行 `python3 spec/contract/reference_models/bp01_cases_v1/test_bp01_cases.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，150 父均为 partial。

当前候选已生成：`bp01_cases.py`、`test_bp01_cases.py`、`README.md`，3 个 case 全 PASS；
`R36_BP01_CASES_C3.md` 记录 150 父矩阵（0/135/15）。

## Acceptance

- 结构 reviewer 在 `7b5031a0` 判 P1/P2=0；P3 已修：duplicate/blank case id 拒绝、3 个测试措辞、
  45 组构成说明。
- 本切片只声明通用前置（15 typed relation 父 out）；150 为 remaining 集合，非 member02 全部 required cases，135 父 partial、15 typed relation 父 out、0 encoded；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：unresolved 路径、guard 调用方自证、-O 假绿、5,655 继承口径；均不提升 C3。
- Deviations: none. C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与
  生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,655 父尚无
matrix 入口。
