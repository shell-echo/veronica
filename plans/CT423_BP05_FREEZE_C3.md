# CT423 bp05 freeze-activation/assessment-env limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 **freeze-activation 58 + assessment-env 53 = 111 父**建立有限 C3 参考
模型与测试：freeze 前置、activation 前置、assessment env。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_FREEZE_C3.md、
spec/contract/reference_models/bp05_freeze_v1/{bp05_freeze.py,test_bp05_freeze.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member12:20-125（freeze/activation）+ member11:134-178（assessment env）+
ADR-BP05-002-R1/003-R1；bp05 的 111 父。

## Model and tests

`FreezeActivation`：freeze、activation、assessment_env。

测试 3 个 case：freeze_eligibility、activation_zero_targets、assessment_env。

## Verification

运行 `python3 spec/contract/reference_models/bp05_freeze_v1/test_bp05_freeze.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，111 父全部 out。
Deviations: none beyond the 111 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_freeze.py`、`test_bp05_freeze.py`、`README.md`，3 个 case 全 PASS；
`R36_BP05_FREEZE_C3.md` 记录 111 父矩阵（0/0/111）。

## Acceptance

- 结构/语义 reviewer 在 `9cb58638` 判 P1=0；P2 指出权威缺 member12、activation 自造 authorized、
  freeze candidate、assessment env 披露。已修：member12/ADR-002-R1、zero-target bindings、
  publication、baseline subject、environment revision current、3 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 111 父全部 out；8 exact passed 前驱、decision identity、environment 全字段未编码。
- P3 residual：digest 为 fixture token、累计口径；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 3,922。
