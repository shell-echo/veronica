# CT392 bp00 case-requirements/admission-execution limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **case-requirements 40 + admission-execution-boundary 17 = 57 父**建立有限 C3
参考模型与测试（本模型只覆盖 case-requirements 的 8 父，admission 17 父全部 out）：跨 Tenant/
ClientApplication/Principal 隔离、visible/resolvable/dispatchable 不得跳过、expired/stale 拒绝、
Provider 自报不构成适用性、Runtime/Telemetry 非 authority、framework ID 非 identity。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或
成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_CASE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_case_v1/{bp00_case.py,test_bp00_case.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01/02/03 与 bp00 ADR；CT357 的 case/admission-execution 57 父。

## Model and tests

`CaseCounterexample`：tenant_isolation、visible_not_resolvable、stale_or_expired、
provider_not_applicable_ignored、observation_not_authority、framework_id_not_identity。

测试 6 个 case：tenant、visibility、stale、provider、observation、framework ID。

## Verification

运行 `python3 spec/contract/reference_models/bp00_case_v1/test_bp00_case.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 8 父的部分谓词、49 父 out。

当前候选已生成：`bp00_case.py`、`test_bp00_case.py`、`README.md`，6 个 case 全 PASS；
`R36_BP00_CASE_C3.md` 记录 57 父矩阵（0/8/49）。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,742 父（684 bp00 +
6,058 其他域）仍 open。
