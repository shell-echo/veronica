# CT399 bp01 protected merge/active assignment inheritance limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp01 的 **protected merge 22 + active assignment immutable inheritance 21 =
43 父**建立有限 C3 参考模型与测试：active 五字段必须等于 pending predecessor、mutation 独立消费六类
current。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP01_INHERITANCE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp01_inheritance_v1/{bp01_inheritance.py,test_bp01_inheritance.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/02 与 bp01 ADR；bp01 remaining 的 43 父。

## Model and tests

`AssignmentInheritance`：inherit、consume_current。

测试 3 个 case：inheritance match/mismatch、missing、consume current。

## Verification

运行 `python3 spec/contract/reference_models/bp01_inheritance_v1/test_bp01_inheritance.py`；并核对
`git diff --check`、白名单路径与 bp01 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 11 父的部分谓词、32 父 out。

当前候选已生成：`bp01_inheritance.py`、`test_bp01_inheritance.py`、`README.md`，3 个 case 全 PASS；
`R36_BP01_INHERITANCE_C3.md` 记录 43 父矩阵（0/11/32）。

## Acceptance

- 结构 reviewer 在 `ba24f007` 指出 16 继承父无路径、6 current 父有路径。已修：矩阵 0/11/32、
  16 父 out、6 父 partial、Data Handling 披露、3 个 case。
- 本切片只声明 11 父的部分谓词、32 父 out；793 行 bp01 c3_status/case_status 不变（全 open）。
- P3 residual：五字段集合未参数化、truthiness、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；C3 全域 8,600（含本片 43 父）
全 open；其余 8,557 父无本片矩阵入口。
