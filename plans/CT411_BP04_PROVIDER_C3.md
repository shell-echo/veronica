# CT411 bp04 provider observation/delivery limited C3 reference model

`in_progress`。目标：为 bp04 **Provider observation / physical delivery / migration and recovery 79 父**
建立有限 C3 参考模型与测试：Convergence-only 写、binding exact、delivery 非 authority、migration
fail-closed、recovery current。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP04_PROVIDER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp04_provider_v1/{bp04_provider.py,test_bp04_provider.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member04 与 bp04 ADR；bp04 的 provider 79 父。

## Model and tests

`ProviderObservation`：convergence_only、binding、delivery、migration、recovery。

测试 5 个 case：convergence、binding、delivery、migration、recovery。

## Verification

运行 `python3 spec/contract/reference_models/bp04_provider_v1/test_bp04_provider.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，79 父均为 partial。
Deviations: none.

当前候选已生成：`bp04_provider.py`、`test_bp04_provider.py`、`README.md`，5 个 case 全 PASS；
`R36_BP04_PROVIDER_C3.md` 记录 79 父矩阵（0/79/0）。独立审查尚未完成，CT411 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,186 父尚无
matrix 入口。
