# CT389 bp02 provider reference/binding limited C3 reference model

`in_progress`。目标：为 r36 provider 表中 bp02 的 **48 父**建立有限 C3 参考模型与测试：
ProviderDefinitionRef/ExternalProviderServiceRef/ProviderBindingRef 身份、binding 的 definition+
service+profiles/scope/config、consumer 不 mint。范围仅 reference model，不声明真实 source/current、
读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_PROVIDER_REF_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_provider_ref_v1/{bp02_provider_ref.py,test_bp02_provider_ref.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03 等与 bp02 ADR；provider 表 bp02 48 父。

## Model and tests

`ProviderRef`：definition、service、binding、binding_revision、no_mint。

测试 4 个 case：definition/service/binding、binding revision、no mint、absent。

## Verification

运行 `python3 spec/contract/reference_models/bp02_provider_ref_v1/test_bp02_provider_ref.py`；并核对
`git diff --check`、白名单路径与 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 20 父的部分谓词、28 父 out。

当前候选已生成：`bp02_provider_ref.py`、`test_bp02_provider_ref.py`、`README.md`，4 个 case 全 PASS；
`R36_BP02_PROVIDER_REF_C3.md` 记录 48 父矩阵（0/20/28）。独立审查尚未完成，CT389 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,934 个非 bp02 父仍 open，
C3 全域 8,600 全 open。
