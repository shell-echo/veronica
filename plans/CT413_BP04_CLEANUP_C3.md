# CT413 bp04 cleanup proposal/binding/endpoint limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **cleanup proposal / Binding authorization / issued Binding / final
effect auth / admission / one attempt / endpoint 147 父**建立有限 C3 参考模型与测试：retirement 仅退役
exact allocation-scoped resource（exactness 为 fixture，不校验）、Binding 绑 allocation + one attempt
（new identity 拒绝）、endpoint authorized。范围仅 reference
model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_CLEANUP_C3.md、
spec/contract/reference_models/bp04_cleanup_v1/{bp04_cleanup.py,test_bp04_cleanup.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 与 ADR-BP03-004-R1 + ADR-BP04-011-R1（ADR-BP04-006 仅作 Capacity
上下文）；bp04 的 cleanup 147 父（G-cleanup-finite 集合）。

## Model and tests

`Cleanup`：proposal、binding、admission、endpoint（admission 需 issued Binding，endpoint 需 admission）。

测试 5 个 case：proposal、binding、binding not current、admission、endpoint。

## Verification

运行 `python3 spec/contract/reference_models/bp04_cleanup_v1/test_bp04_cleanup.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，147 父全部 out。
Deviations: none beyond the 147 out.

当前候选已生成：`bp04_cleanup.py`、`test_bp04_cleanup.py`、`README.md`，5 个 case 全 PASS；
`R36_BP04_CLEANUP_C3.md` 记录 147 父矩阵（0/0/147）。

## Acceptance

- 结构 reviewer 在 `cfbb54af` 判 P1=0；P2 指出 ADR 引错、one-attempt key 未绑 identity。已修：
  ADR-BP03-004-R1/BP04-011-R1、binding 绑 allocation + new-identity 拒绝、5/7 forbidden 说明、
  G-cleanup-finite 来源、未编码清单、4 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 147 父全部 out；exactness/fencing/endpoint 认证/late observation 未编码；三方法链已加 admission。
- P3 residual：-O 假绿、测试覆盖窄；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,964 父尚无
matrix 入口。
