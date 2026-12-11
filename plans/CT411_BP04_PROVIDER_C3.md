# CT411 bp04 provider observation/delivery limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **Provider observation / physical delivery / migration and recovery 79 父**
建立有限 C3 参考模型与测试：Convergence-only 写、binding 三字段非空、delivery 非 authority、
migration 三态 fail-closed、recovery 仅 succeeded。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP04_PROVIDER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp04_provider_v1/{bp04_provider.py,test_bp04_provider.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08（BP04 来源；member04 是 BP03 输入）与 ADR-BP04-005；bp04 的 provider 79 父。

## Model and tests

`ProviderObservation`：convergence_only、binding、delivery、migration、recovery。

测试 5 个 case：convergence、binding、delivery、migration、recovery。

## Verification

运行 `python3 spec/contract/reference_models/bp04_provider_v1/test_bp04_provider.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只提供无父绑定 fixture，79 父全部 out。
Deviations: none.

当前候选已生成：`bp04_provider.py`、`test_bp04_provider.py`、`README.md`，5 个 case 全 PASS；
`R36_BP04_PROVIDER_C3.md` 记录 79 父矩阵（0/0/79）。

## Acceptance

- 结构 reviewer 在 `c2b8fb2b` 判 P1=0；P2 指出 79 父全 partial 无父绑定、work 列空、raw producer
  维度错、migration 门控缺失、CT350/CT351 未引用。已修：矩阵 0/0/79 + work 锚点、raw producer 认证
  独立、migration succeeded/failed/unknown、recovery 仅 succeeded、引用既有覆盖、5 个 case。
- 本切片只提供通用 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 79 父全部 out；observation 侧由 CT350/CT351 提供更强既有覆盖。
- P3 residual：摘要丢维度、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，5,186 父尚无
matrix 入口。
