# CT388 bp02 identity/scope/classification/checkpoint limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **identity/scope/classification/checkpoint 216 父**建立有限 C3 参考模型
与测试：Port/Revision/Profile/CPPR 身份、Profile 不跨 revision、ProfileSet 显式有限、checkpoint
current。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_IDENTITY_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_identity_v1/{bp02_identity.py,test_bp02_identity.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member02/03/09 等与 bp02 ADR；CT356 的 identity 216 父。

## Model and tests

`IdentityScope`：port、revision、profile、profile_set、checkpoint。

测试 4 个 case：port/revision/profile、profile set、checkpoint、absent。

## Verification

运行 `python3 spec/contract/reference_models/bp02_identity_v1/test_bp02_identity.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 8 父的部分谓词、208 父 out。

当前候选已生成：`bp02_identity.py`、`test_bp02_identity.py`、`README.md`，4 个 case 全 PASS；
`R36_BP02_IDENTITY_C3.md` 记录 216 父矩阵（0/8/208）。

## Acceptance

- 结构 reviewer 在 `9ceb968a` 指出 40 块状 partial、导语过称；语义 reviewer 指出 identity 派生碰撞、
  ProfileSet 非 exact、checkpoint 恒真。已修：矩阵 0/8/208、port→revision→profile 链式派生、
  latest/current/* 拒绝、bool checkpoint。
- 本切片只声明 8 父的部分谓词、208 父 out；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：接受任意真值、-O 假绿、6,982 措辞；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
6,982 父（48 bp02 provider + 6,934 其他域）仍 open。
