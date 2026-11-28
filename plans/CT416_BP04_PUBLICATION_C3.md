# CT416 bp04 publication/dispatch attempts limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp04 **source publication / publication attempts 53 + new attempt / protected
observations / explicit reconciliation 50 = 103 父**建立有限 C3 参考模型与测试：publication 四绑定、
attempt owner/claim/replay、observation current、reconciliation 显式。范围仅 reference model，不声明
真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_PUBLICATION_C3.md、
spec/contract/reference_models/bp04_publication_v1/{bp04_publication.py,test_bp04_publication.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 + ADR-BP04-001-R1（publication 53）+ ADR-BP04-003-R1（attempt 50；
O-04-0169/0170/0171 见 ADR-BP04-005-R1）；bp04 的 103 父。

## Model and tests

`Publication`：bind、attempt、owner_only、reconciliation。

测试 5 个 case：bind、attempt、outcome、owner、reconcile。

## Verification

运行 `python3 spec/contract/reference_models/bp04_publication_v1/test_bp04_publication.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，103 父全部 out。
停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或越界声明即停止。
Deviations: none beyond the 103 out.

当前候选已生成：`bp04_publication.py`、`test_bp04_publication.py`、`README.md`，5 个 case 全 PASS；
`R36_BP04_PUBLICATION_C3.md` 记录 103 父矩阵（0/0/103）。

## Acceptance

- 语义 reviewer 在 `45975822` 判 P1=0；P2 指出 ADR-006 误引、attempt 无语义。已修：ADR-001/003
  （+005）、disposition/outcome 词汇、no-prior-dispatch 证明、reconciliation 绑 observation、
  owner 错误码、5 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 103 父全部 out；incoming final application/watermark/crash window 未编码。
- P3 residual：4,678 按切片累计口径、bind 仅非空（无 conflict 规则）；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,678 父尚无
matrix 入口。
