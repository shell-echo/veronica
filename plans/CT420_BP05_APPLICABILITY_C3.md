# CT420 bp05 applicability limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 **applicability 141 父**建立有限 C3 参考模型与测试：required/not_applicable/unresolved 三分类、not_applicable 需 accepted rule + 理由、
self-report 拒绝、required→not_applicable 需 rule（不得无据放宽）。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_APPLICABILITY_C3.md、
spec/contract/reference_models/bp05_applicability_v1/{bp05_applicability.py,test_bp05_applicability.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member10:126-137 + member00:179-201 + ADR-BP05-001-R2；bp05 的 141 父。member05
仅作背景。

## Model and tests

`Applicability`：applies、no_inheritance。

测试 3 个 case：applies（三类 + self-report）、not_applicable rule/reason、no_broadening。

## Verification

运行 `python3 spec/contract/reference_models/bp05_applicability_v1/test_bp05_applicability.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，141 父全部 out。
Deviations: none beyond the 141 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_applicability.py`、`test_bp05_applicability.py`、`README.md`，3 个 case 全 PASS；
`R36_BP05_APPLICABILITY_C3.md` 记录 141 父矩阵（0/0/141）。

## Acceptance

- 结构 reviewer 在 `43fb660e` 判 P1：继承方向反、not_applicable 自报。已修：三分类含
  unresolved、self-report 拒绝、not_applicable 需 accepted rule + 理由、required→not_applicable
  需 rule、权威改 member10/member00/ADR-001-R2、3 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 141 父全部 out；每 requirement 的具体 rule/条件未编码。
- P3 residual：no_broadening 裸 True、4,306 按切片累计（去重 4,338）；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 4,306。
