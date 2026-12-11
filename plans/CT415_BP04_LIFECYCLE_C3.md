# CT415 bp04 planning/lifecycle limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **planning / lifecycle successor / bounded use / protected effect 59 父**
建立有限 C3 参考模型与测试：governed lifecycle、phase、bounded use、protected effect。范围仅
reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_LIFECYCLE_C3.md、
spec/contract/reference_models/bp04_lifecycle_v1/{bp04_lifecycle.py,test_bp04_lifecycle.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08:153-245 与 ADR-BP04-004-R1；bp04 的 59 父（member02:220-244 仅作
Workspace allocation 交叉引用，属 CT414）。

## Model and tests

`Lifecycle`：issue、phase、bounded_use、protected_effect。

测试 4 个 case：issue、phase、bounded use、protected effect。

## Verification

运行 `python3 spec/contract/reference_models/bp04_lifecycle_v1/test_bp04_lifecycle.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，59 父全部 out。
Deviations: none beyond the 59 out.

当前候选已生成：`bp04_lifecycle.py`、`test_bp04_lifecycle.py`、`README.md`，4 个 case 全 PASS；
`R36_BP04_LIFECYCLE_C3.md` 记录 59 父矩阵（0/0/59）。

## Acceptance

- 结构 reviewer 在 `44029a50` 判 P1=0；P2 指出权威应为 member08 + ADR-BP04-004-R1。已修：
  member08:153-245/ADR-004-R1、phase 词汇 + terminal absorbing、budget>0、source proof/budget 入
  digest、方法链未声明补入、4 个 case。
- 语义 reviewer 在 `44029a50` 另指出 phase caller 自证、bounded 0 放行、digest 未绑输入；已在
  `72925303..HEAD` 修复。P3 residual：protected_effect 裸 True、时间/cleanup 未编码。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 59 父全部 out；successor CAS/fence-vs-effect ordering、time/cleanup 未编码。
- P3 residual：方法互不链接、protected_effect 返回裸 True、-O 已硬拦；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,781 父尚无
matrix 入口。
