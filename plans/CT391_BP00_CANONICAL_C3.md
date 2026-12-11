# CT391 bp00 kernel-boundaries/canonical-rules limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp00 的 **kernel-boundaries 45 + canonical-rules 46 = 91 父**建立有限 C3
参考模型与测试：tuple 四分量/NFC/length-delimited/roundtrip、alias 非 identity、unknown/duplicate
fail closed、单 writer/禁 writer。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP00_CANONICAL_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp00_canonical_v1/{bp00_canonical.py,test_bp00_canonical.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member00/01 与 bp00 ADR；CT357 的 kernel/canonical 91 父。

## Model and tests

`CanonicalTuple`：encode、alias_is_not_identity、single_writer、forbidden_writer、fail_closed。

测试 6 个 case：tuple、whitespace、alias、writer、fail closed。

## Verification

运行 `python3 spec/contract/reference_models/bp00_canonical_v1/test_bp00_canonical.py`；并核对
`git diff --check`、白名单路径与 bp00 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 16 父的部分谓词、75 父 out。

当前候选已生成：`bp00_canonical.py`、`test_bp00_canonical.py`、`README.md`，6 个 case 全 PASS；
`R36_BP00_CANONICAL_C3.md` 记录 91 父矩阵（0/16/75）。

## Acceptance

- 结构 reviewer 在 `aa49a6ef` 指出 bp01 被禁、NFC 静默归一化、duplicate 无路径、kernel 行误判。
  已修：FORBIDDEN 去 bp01、非 NFC 拒绝、duplicate 集合、矩阵 0/34/57、6 个 case。
- 本切片只声明 34 父的部分谓词、57 父 out；876 行 bp00 c3_status/case_status 不变（全 open）。
- P3 residual：single_writer 无 authority key、alias/fail_closed 布尔桩、roundtrip 未编码；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6,799 父（741 bp00 +
6,058 其他域）仍 open。
