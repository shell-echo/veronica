# CT378 r30 Grant authorization/boundary/reconcile/admission limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r30 Grant 的 **authorization 5 + boundary 2 + reconcile 1 + admission 25 = 33 父**
建立有限 C3 参考模型与测试：只有 BP03 发行 immutable OAD；authorized 仅 exact operation 且输入
current，denied 完整拒绝，unresolved 不是 permit；OAD 不等于目标事实；Grant key 不分配 approval-use/
OAD consumption，上游 Ref 不等于材料；同 idempotency+payload 返回相同历史；projection exact 且不
替代商业原事实。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/
Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R30_GRANT_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/grant_issuance_v1/{grant_issuance.py,test_grant_issuance.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 r30 Grant ADR；CT362 的 33 父。

## Model and tests

`GrantIssuance`：authorize（仅 BP03、decision 三态、authorized 需 current、unresolved 拒绝）、
oad_is_not_effect、boundary、credential_independent、reconcile（同 idem+payload 同 Ref、异 payload
冲突）、admission（projection exact、不替代原事实）。

测试 9 个 case：only BP03、denied、unresolved、inputs current、OAD not effect、boundary、upstream ref、
reconcile、admission。

## Verification

运行 `python3 spec/contract/reference_models/grant_issuance_v1/test_grant_issuance.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 9 父的部分谓词、24 父 out。

当前候选已生成：`grant_issuance.py`、`test_grant_issuance.py`、`README.md`，9 个 case 全 PASS；
`R36_R30_GRANT_C3.md` 记录 33 父矩阵（2/7/24）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `5a3b3a45` / `d6b02ac9`：语义 P1/P2=0
  （计数 P2 已修）；结构 P1/P2=0（O099/O236 已降 partial）。
- P1（矩阵 8/25/0 高估、denied 不可区分）与 P2（exact operation/六动词/Credential 独立、计数）
  已修复：矩阵 2/7/24、denied 独立 outcome、9 个 case。
- 最终 candidate：33 父、9 case PASS；268 行 r30 Grant c3_status/case_status 不变（全 open）。
- P3 residual：O040 未显式 no-new-grant、unresolved 异常表示、note 模板、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；268 行 r30 Grant C3 全 open，
其余 235 个 Grant 父与 8,332 个其他域父仍 open。
