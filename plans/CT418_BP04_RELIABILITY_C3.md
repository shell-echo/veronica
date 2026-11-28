# CT418 bp04 reliability profile/authorization limited C3 reference model

`in_progress`。目标：为 bp04 **ReliabilityProfile issuance/evaluation or non-authoritative TF00/App planning 47 + BP03R1 decision to
A-path 41 = 88 父**建立有限 C3 参考模型与测试：planning 非权威、profile current、BP03R1 决定。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP04_RELIABILITY_C3.md、
spec/contract/reference_models/bp04_reliability_v1/{bp04_reliability.py,test_bp04_reliability.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member08 与 ADR-BP04-009-R1/002-R1；bp04 的 88 父。

## Model and tests

`ReliabilityProfile`：issue、evaluate、authorize。

测试 3 个 case：issue、evaluate、authorize。

## Verification

运行 `python3 spec/contract/reference_models/bp04_reliability_v1/test_bp04_reliability.py`；并核对
`git diff --check`、白名单路径与 bp04 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，88 父全部 out。
Deviations: 88 父全部 out；RPA 身份/CAS、三值 evaluation 全表、decision ledger/scope 绑定未编码。 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp04_reliability.py`、`test_bp04_reliability.py`、`README.md`，3 个 case 全 PASS；
`R36_BP04_RELIABILITY_C3.md` 记录 88 父矩阵（0/0/88）。

## Acceptance

- 语义/结构 reviewer 在 `d6db7d66` 判 P1：authorize 无 admission、evaluate 接受 superseded；P2：issue
  拒绝合法 RPA。已修：admission 三值仅 allowed、evaluation 三值仅 satisfied、RPA 校验、issue 绑
  planning/authority、3 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- P3 residual：单一类承载两 authority、4,488 按切片累计、-O 已硬拦；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，4,488 父尚无
matrix 入口。
