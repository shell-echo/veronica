# CT397 bp00 identity-lineage/contract-stability/tf-hypothesis limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **identity-lineage 16 + contract-stability-tier 54 + tf-hypothesis
16 = 86 父**建立有限 C3 参考模型与测试：tier 与 admission class 正交、identity stable、lineage
绑定、report current 且自报 not_applicable 不构成适用性。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_STABILITY_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_stability_v1/{bp00_stability.py,test_bp00_stability.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01/03 与 bp00 ADR；CT357 的剩余 86 父。

## Model and tests

`StabilityLineage`：tier、admission_orthogonal_tier、lineage、identity_stable、hypothesis_report。

测试 6 个 case：tiers、orthogonal、lineage、identity、hypothesis。

## Verification

运行 `python3 spec/contract/reference_models/bp00_stability_v1/test_bp00_stability.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明通用前置，86 父均为 partial。

当前候选已生成：`bp00_stability.py`、`test_bp00_stability.py`、`README.md`，6 个 case 全 PASS；
`R36_BP00_STABILITY_C3.md` 记录 86 父矩阵（0/85/1）。

## Acceptance

- 结构 reviewer 在 `cf424c50` 指出 TIERS 与 ADR-002 冲突、正交/identity/lineage/hypothesis 过浅。
  已修：ADR-002 六 tier、admission 四类、同 concept 多 tier 拒绝、lineage 四元组、新 revision 新
  identity、hypothesis 六字段、6 个 case。
- 本切片只声明通用前置，85 父 partial、1 父 out（O-00-0792 无路径）；bp00 876 父全部有矩阵入口，C3 全域 8,600 全 open。
- P3 residual：-O 假绿、tier 承诺文本、ancestor 图、veto owner；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；bp00 876 父至此全部有矩阵入口，
其余 6,728 个非 bp02/bp00 父（其中 6,058 尚无矩阵入口）仍 open。
