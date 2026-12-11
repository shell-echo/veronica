# CT379 r30 Grant derive limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r30 Grant 的 **derive 41 父**建立有限 C3 参考模型与测试：self Ref 显式绑定
kind/namespace/identity/revision/digest；原子 claim identity/slot，first issuance expected absence，
successor 比较 predecessor；同 idempotency 异 payload/competing/stale/fork 不产生第二 head；bounds
不扩张；derivation 无 approval-use/credential/resource/state/accounting 副作用。范围仅 reference
model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R30_GRANT_DERIVE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/grant_derive_v1/{grant_derive.py,test_grant_derive.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 r30 ADR-BP03-001-R2 的 derive 文本（在已 accepted r36 R6 中原样
保留）；CT362 的 derive 41 父。

## Model and tests

`GrantDerive`：derive（kind/namespace/identity/revision/digest/source、parent/source/self current、
同 identity 不同 Ref 拒绝，first issuance only）、claim（expected absence、slot/identity occupancy）、
successor（predecessor 匹配）、no_second_head、bounds、no_side_effects。

测试 9 个 case：normal、absent/unknown、parent/source/self stale、self-ref、second head、
claim absence/slot-occupied/identity-already-claimed、successor、no second head/bounds、side effects。

## Verification

运行 `python3 spec/contract/reference_models/grant_derive_v1/test_grant_derive.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 28 父的部分谓词、13 父 out。

当前候选已生成：`grant_derive.py`、`test_grant_derive.py`、`README.md`，9 个 case 全 PASS；
`R36_R30_GRANT_DERIVE_C3.md` 记录 41 父矩阵（19/9/13）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `88e93640`：语义 P1/P2=0/0；
  结构 P1/P2=0/0；`6dcd7fb5` 只完成 P3（空值、stale/fork、摘要、premise）。
- P1（slot/head 混用、slot 未编码）与 P2（O029/O038/O039/O045、摘要/口径）已修复：claim
  slot/identity occupancy、矩阵 19/9/13、9 个 case。
- 最终 candidate：41 父、9 case PASS；268 行 r30 Grant c3_status/case_status 不变（全 open）。
- P3 residual：self_current 语义位置、-O 假绿、KINDS 单值、note 模板、claim/derive 顺序；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；268 行 r30 Grant C3 全 open，
其余 227 个 Grant 父（194 未覆盖 + 33 属 CT378 处置范围）与 8,332 个其他域父仍 open。
