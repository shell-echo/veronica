# CT386 bp02 module/provider/skill-lifecycle limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **module/provider/skill-lifecycle 150 父**建立有限 C3 参考模型与测试：
private IDs 不替代 ProviderBinding identity；lifecycle 必须显式 decision + current inputs；process/
config/reachability 存在时 fail closed。范围仅 reference model，不声明真实 source/current、读取、
事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_PROVIDER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_provider_v1/{bp02_provider.py,test_bp02_provider.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03/09 等与 bp02 ADR；CT356 的 module/provider 150 父。

## Model and tests

`ProviderBindingLifecycle`：binding、lifecycle、fail_closed。

测试 7 个 case：binding exact、all private ids、lifecycle explicit、current inputs、unknown state、
existence not success。

## Verification

运行 `python3 spec/contract/reference_models/bp02_provider_v1/test_bp02_provider.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 15 父的部分谓词、135 父 out。

当前候选已生成：`bp02_provider.py`、`test_bp02_provider.py`、`README.md`，7 个 case 全 PASS；
`R36_BP02_PROVIDER_C3.md` 记录 150 父矩阵（0/15/135）。

## Acceptance

- 语义 reviewer 在 `327da782` 指出 partial 边界/导语过称；结构 reviewer 指出 0204/0210 反向误分与
  fail_closed 未耦合。已修：矩阵 0/15/135、lifecycle 耦合 existence、7 个 case。
- 本切片只声明 15 父的部分谓词、135 父 out；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：8,450 口径、偏差节、-O 假绿、protected observation；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
482 个 bp02 父与 7,604 个非 bp02 父仍 open。
