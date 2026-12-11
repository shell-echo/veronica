# CT387 bp02 artifact/transformation/skill-content limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **artifact/transformation/skill-content 218 父**建立有限 C3 参考模型与
测试：Artifact identity non-recycled、Revision immutable、8 项绑定、object path/storage key fail
closed。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_ARTIFACT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_artifact_v1/{bp02_artifact.py,test_bp02_artifact.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03/09 等与 bp02 ADR；CT356 的 artifact 218 父。

## Model and tests

`ArtifactBinding`：identity、revision、bind、fail_closed。

测试 5 个 case：identity、revision、bind、path key、absent。

## Verification

运行 `python3 spec/contract/reference_models/bp02_artifact_v1/test_bp02_artifact.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 13 父的部分谓词、205 父 out。

当前候选已生成：`bp02_artifact.py`、`test_bp02_artifact.py`、`README.md`，5 个 case 全 PASS；
`R36_BP02_ARTIFACT_C3.md` 记录 218 父矩阵（0/13/205）。

## Acceptance

- 语义 reviewer 在 `1e86b527` 指出 partial 高估、8 项绑定误拒、fail_closed 未耦合；结构 reviewer 在
  `a500389d` 指出 content_length=0 被拒；语义 reviewer 在最终候选 `0f114780` 复核 P1/P2=0。
- 已修：矩阵 0/13/205、when-known/OR、identity 耦合、非负长度（0 合法）。
- 本切片只声明 13 父的部分谓词、205 父 out；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：required 存在性放宽（0/False/[] 被接受）、when-known 正向测试、storage key 直接测试、
  -O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
264 个 bp02 父与 7,604 个非 bp02 父仍 open。
