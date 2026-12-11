# CT395 bp00 fact-authority-matrix limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **fact-authority-matrix 128 父**建立有限 C3 参考模型与测试：仅原文
writer 拥有 fact、副本/consumer 不决定、Veronica 不加入跨 owner 事务、signed/versioned + verified
projection 收敛、source 不可用 fail closed、本地分支同事务提交。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_FACT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_fact_v1/{bp00_fact.py,test_bp00_fact.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp00 ADR；CT357 的 fact-authority 128 父。

## Model and tests

`FactAuthority`：owns、copy_not_decision、transaction_boundary、convergence、local_commit。

测试 5 个 case：writer、copy、transaction、convergence、local commit。

## Verification

运行 `python3 spec/contract/reference_models/bp00_fact_v1/test_bp00_fact.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，128 父均为 partial。

当前候选已生成：`bp00_fact.py`、`test_bp00_fact.py`、`README.md`，5 个 case 全 PASS；
`R36_BP00_FACT_C3.md` 记录 128 父矩阵（0/128/0）。

## Acceptance

- 结构 reviewer 在 `3ce92899` 指出 30/98 为 ID 前缀截断、consumer 决定未编码。已修：矩阵
  0/128/0（通用前置口径）、copy_not_decision 增加 consumer 分支、5 个 case。
- 本切片只声明通用前置覆盖，128 父全部 partial；876 行 bp00 c3_status/case_status 不变（全 open）。
- P3 residual：transaction_boundary 措辞、local_commit 合并、-O 假绿、偏差节；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,371 父（313 bp00 +
6,058 其他域）尚无矩阵入口。
