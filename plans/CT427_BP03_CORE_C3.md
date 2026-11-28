# CT427 bp03 core shape-only C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 **bp03_core 528 父**建立 entry-only shape fixture（scope/decision/
retained-owner），三谓词为 shape-only premise，不绑定父。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP03_CORE_C3.md、
spec/contract/reference_models/bp03_core_v1/{bp03_core.py,test_bp03_core.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

bp03_core_obligations.csv（528 父）+ r36_bp03_core_work.csv（400 work 行）；权威 r36 member04
（Security/Tenancy/Data Governance = BP03 core）+ DECISIONS.md（member03 是 BP02）。三谓词为
shape-only，不从 Blueprint 推导。

## Model and tests

`Bp03Core`：scope、decision、retained_owner。

测试 3 个 case：scope、decision、retained。

## Verification

运行 `python3 spec/contract/reference_models/bp03_core_v1/test_bp03_core.py`；并核对
`git diff --check`、白名单路径与 bp03 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供 entry-only fixture，528 父全部 out。
Deviations: none beyond the 528 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp03_core.py`、`test_bp03_core.py`、`README.md`，3 个 case 全 PASS；
`R36_BP03_CORE_C3.md` 记录 528 父矩阵（0/4/524）。

## Acceptance

- 结构 reviewer 在 `f76a35d5` 判 P1=0；P2 指出余量 3,098→3,146、member03 应为 member04。已修：
  计数 3,114/3,146、权威 member04、400 work 锚点 + 128 CT315 标注、retained 主体（bp03_writes）、
  decision 占位词、O-03C-0002..0005 partial。语义 reviewer 同判 P2（retained 主体、计数口径），已修。
- 本切片只提供 entry-only shape fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 524 父 out、4 父 partial（O-03C-0002..0005 no-write）；三谓词不从 Blueprint 推导。
- P3 residual：digest 不绑维度、状态词占位、测试窄；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 3,098 父无本类矩阵行。
