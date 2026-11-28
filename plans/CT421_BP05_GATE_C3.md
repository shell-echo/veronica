# CT421 bp05 gate-catalog limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 **gate-catalog 128 父**建立有限 C3 参考模型与测试：gate 定义三字段、GateResult 三态（passed 需 evidence）、九个 subject branch 封闭集合。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_GATE_C3.md、
spec/contract/reference_models/bp05_gate_v1/{bp05_gate.py,test_bp05_gate.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member11:101-130/180-217/318-345 + member12 + ADR-BP05-002-R1；bp05 的 128 父。
member10 仅作背景。

## Model and tests

`GateCatalog`：define、no_self_claim、subject_branch。

测试 4 个 case：define、result、self-claim、branch。

## Verification

运行 `python3 spec/contract/reference_models/bp05_gate_v1/test_bp05_gate.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，128 父全部 out。
Deviations: none beyond the 128 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_gate.py`、`test_bp05_gate.py`、`README.md`，4 个 case 全 PASS；
`R36_BP05_GATE_C3.md` 记录 128 父矩阵（0/0/128）。

## Acceptance

- 结构 reviewer 在 `a95f1651` 判 P1：branch 词表四值错误；语义 reviewer 另判 P1：权威错位、
  不能自报未编码。已修：九 branch 封闭集合、GateResult 三态、删除虚构 status、权威改
  member11/12/ADR-002-R1、no_self_claim 加 issuer、补负例、4 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 128 父全部 out；13 Gate 闭包/依赖图/acyclicity/predecessor 未编码。
- P3 residual：无 catalog 成员闭包、805 余量口径；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 4,178。
