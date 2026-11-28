# CT381 r30 Grant create-spawn limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r30 Grant 的 **create-spawn 141 父**建立有限 C3 参考模型与测试：唯一 issuer
BP03；非 BP03 不 mint/seal；versioned identity/exact key/slot；first/successor 输出绑定；projection
不扩张；alias 不是 Ref。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R30_GRANT_CREATE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/grant_create_v1/{grant_create.py,test_grant_create.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 r30 Grant ADR；CT362 的 create-spawn 141 父。

## Model and tests

`GrantCreate`：issue（BP03、两类 grant、非空绑定、slot 占用）、no_other_mint、alias_is_not_ref、
distinct_authority_domains、projection_does_not_expand。

测试 9 个 case：normal/replay、only BP03、unknown type、absent binding、slot occupied、no other mint、
alias not ref、distinct domains、projection no expand。

## Verification

运行 `python3 spec/contract/reference_models/grant_create_v1/test_grant_create.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 30 父的部分谓词、111 父 out。

当前候选已生成：`grant_create.py`、`test_grant_create.py`、`README.md`，9 个 case 全 PASS；
`R36_R30_GRANT_CREATE_C3.md` 记录 141 父矩阵（3/19/119）。

## Acceptance

- accepted commit 为 `96ad2e55`（`c294f912` 上的两处计数残行已在此修正）；语义与结构复审在
  `c294f912`/`96ad2e55` 上均无 P1，记录级 P2 已在 acceptance 修正。
- P1（O001–O003/O018/O020–O022/O024/O025 伪 encoded）与 P2（identity head 未约束、摘要过称）
  已修复：矩阵 3/27/111、identity head、first/successor/slot/seal 未编码披露。
- 最终 candidate：141 父、9 case PASS；268 行 r30 Grant c3_status/case_status 不变（全 open）。
- P3 residual：Summary 措辞仍偏强、判据判断性、second-current-head 用例漏记；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；268 行 r30 Grant C3 全 open，
其余 127 个 Grant 父与 8,332 个其他域父仍 open。
