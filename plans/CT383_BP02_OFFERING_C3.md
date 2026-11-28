# CT383 bp02 offering/selection/completion limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **offering/selection/completion 73 父**建立有限 C3 参考模型与测试：
14 项为 Capability/Model/Tool union 覆盖；offering 不单独授予 execution authorization/fixed modality；outcome 精确为
selected/no-match/unresolved（selection；completion 未建模）。范围仅 reference model，不声明真实 source/current、读取、事务、
fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_OFFERING_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_offering_v1/{bp02_offering.py,test_bp02_offering.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member03/09 与 ADR-BP02R3-002-R1；CT356 的 offering 73 父。

## Model and tests

`OfferingSelection`：bind、select、outcome_is_exact、not_authorization。

测试 6 个 case：normal bind、replaced binding、missing binding、exact outcomes、unknown outcome、
offering not authorization。

## Verification

运行 `python3 spec/contract/reference_models/bp02_offering_v1/test_bp02_offering.py`；并核对
`git diff --check`、白名单路径与 948 行 C3 状态不变。Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 22 父的部分谓词、51 父 out。

当前候选已生成：`bp02_offering.py`、`test_bp02_offering.py`、`README.md`，6 个 case 全 PASS；
`R36_BP02_OFFERING_C3.md` 记录 73 父矩阵（7/15/51）。

## Acceptance

- 结构 reviewer 在 `9c613ff1` 判 P1/P2=0；语义 reviewer 在 `2b0c901c` 判 P1=0、两处记录 P2，
  已在本 commit 修正（bind exact、6 case/PASS 6）。
- P1（0574–0577 仅 presence）、P2（三载体 union、0609/0952、0594–0598、no-match/unresolved）
  已修复：expected 比对、矩阵 7/15/51、6 个 case。
- 最终 candidate：73 父、6 case PASS；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：4/10 判据、completion 未建模、tie-break None 语义、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
873 个 bp02 父与 7,604 个非 bp02 父仍 open。
