# CT424 bp05 evidence/fixtures limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp05 **evidence 47 + fixtures 46 = 93 父**建立有限 C3 参考模型与测试：
evidence issuer/current/非 aggregate、fixtures 未执行。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/R36_BP05_EVIDENCE_C3.md、
spec/contract/reference_models/bp05_evidence_v1/{bp05_evidence.py,test_bp05_evidence.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member10/member11 与 ADR-BP05-002-R1；bp05 的 93 父。

## Model and tests

`Evidence`：evidence、fixture。

测试 2 个 case：evidence、fixture。

## Verification

运行 `python3 spec/contract/reference_models/bp05_evidence_v1/test_bp05_evidence.py`；并核对
`git diff --check`、白名单路径与 bp05 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型只提供无父绑定 fixture，93 父全部 out。
Deviations: none beyond the 93 out. 停止条件：输入漂移、白名单外改动、测试失败、C3 状态被改变或
越界声明即停止。

当前候选已生成：`bp05_evidence.py`、`test_bp05_evidence.py`、`README.md`，2 个 case 全 PASS；
`R36_BP05_EVIDENCE_C3.md` 记录 93 父矩阵（0/1/92）。

## Acceptance

- 结构 reviewer 在 `15691c31` 判 P1=0；语义 reviewer 判 P2 指出 aggregate/self-evidence 标签过宽。P2 指出 aggregate 误判。已修：aggregate override 语义、
  self-evidence 身份比较、current bool、fixture kind/execution、missing issuer→unresolved、2 个 case。
- 本切片只提供无父绑定 fixture；8,600 父 C3 全域全 open，本片未关闭任何父。
- Deviations: 92 父 out、1 父 partial；EvidenceBundle resolution/trust policy/revocation 未编码。
- P3 residual：digest 不绑维度、测试窄；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父全 open，累计余量 3,829。
