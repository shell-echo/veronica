# CT431 r31 OAD shape-only C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 **r31 OAD 379 父**建立 entry-only shape fixture（ownership/enforce/binding），
三谓词为 shape-only premise，不绑定父。范围仅 reference model，不声明真实 source/current、读取、
事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_R31_OAD_C3.md、
spec/contract/reference_models/r31_oad_v1/{r31_oad.py,test_r31_oad.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

r36_r31_oad_disposition.csv（379 父）+ r36_r31_oad_work.csv；权威 r36 member01/04/06/11 + DECISIONS.md（ADR-BP03-001-R6 51、ADR-BP03R2-001-R2 37、无 ADR 74）
（r36_r31_oad_sources.csv）；member08 在 r31 OAD 为 0 units（其 BP04 全局 97 units 不涉及本片）。
三谓词为 shape-only，不从 Blueprint 推导；member08 为 0 source units。

## Model and tests

`R31`：ownership、enforce、binding。

测试 3 个 case：ownership、enforce、binding。

## Verification

运行 `python3 spec/contract/reference_models/r31_oad_v1/test_r31_oad.py`；并核对
`git diff --check`、白名单路径与 r31 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供 entry-only fixture，379 父全部 out。
Deviations: none beyond the 379 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`r31_oad.py`、`test_r31_oad.py`、`README.md`，3 个 case 全 PASS；
`R36_R31_OAD_C3.md` 记录 379 父矩阵（0/0/379）。

## Acceptance

- 结构 reviewer 在 `642e8cc6` 判 P1=0；P2 指出 member08 不适用、余量 570/602→586/618、ownership 前提
  与 62 行相反。已修：权威 member01/04/06/11 + ADR-BP03-001-R6/ADR-BP03R2-001-R2、计数、ownership
  改为 issuer 写自身事实（允许 fact owner ≠ original source owner）、3 个 case。
- 本切片只提供 entry-only shape fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 379 父全部 out；431 源 case 全 not_executed；digest 维度未绑。
- P3 residual：测试窄、case 口径；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 586 父无本类矩阵行。
