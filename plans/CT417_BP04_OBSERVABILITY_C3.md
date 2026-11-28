# CT417 bp04 observability/reservation limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **observability policy 53 + reservation lifecycle 49 = 102 父**建立有限
C3 参考模型与测试：own stream/governed export、reservation request/admission/lifecycle、protected
release。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或
成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_OBSERVABILITY_C3.md、
spec/contract/reference_models/bp04_observability_v1/{bp04_observability.py,test_bp04_observability.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 + ADR-BP04-008-R1（observability 53）+ ADR-BP04-006-R1（reservation 49）；
O-04-0751/0756 仅 member08。bp04 的 102 父。

## Model and tests

`ObservabilityReservation`：stream_policy、reservation、protected_release（无父绑定 fixture）。

测试 4 个 case：policy、lifecycle、admission、release。

## Verification

运行 `python3 spec/contract/reference_models/bp04_observability_v1/test_bp04_observability.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，102 父全部 out。
Deviations: none beyond the 102 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp04_observability.py`、`test_bp04_observability.py`、`README.md`，4 个 case 全 PASS；
`R36_BP04_OBSERVABILITY_C3.md` 记录 102 父矩阵（0/0/102）。

## Acceptance

- 结构 reviewer 在 `746b558e` 判 P1=0；P2 指出 admission fail-open、cross-tenant 无权威。已修：
  admission 三值仅 allowed、state 对齐 attach/renew/release/expire/revoke、export decision/redaction/
  retention、release 不得擦除 measured use、digest 绑维度、4 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 102 父全部 out；CAS/幂等/冲突、budget non-substitution、no-export 决策全表未编码。
- 语义 reviewer 在 `746b558e` 判 P1：ADR-002 应为 ADR-008；已改 008+006，release 要求 allowed。
- P3 residual：release 幂等缺失、4,576 按切片累计；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,576 父尚无
matrix 入口。
