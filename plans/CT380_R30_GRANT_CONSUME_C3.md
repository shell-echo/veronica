# CT380 r30 Grant source-read/postcreate limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r30 Grant 的 **source-read 26 + postcreate 25 = 51 父**建立有限 C3 参考模型与
测试：damaged/multiply-current → unresolved、不选隐式 winner；cut 绑定 9 项；cut 不是 Lease/one-use/
fence/cross-owner transaction；consumer 消费与 operation/target 精确匹配的 current authorized OAD，
Credential 不超过 OAD；planned Grant 不 activate/dispatch/handoff/ownership/capacity/business effect。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R30_GRANT_CONSUME_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/grant_consume_v1/{grant_consume.py,test_grant_consume.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 r30 Grant ADR；CT362 的 51 父。

## Model and tests

`GrantConsume`：source_read（damaged/multiply unresolved、9 项 binding、无 winner）、consume（current/
authorized/exact/Credential within）、planned_grant_has_no_effect、cut_is_not。

测试 7 个 case：normal、damaged/multiply、implicit winner、missing binding、consume、planned grant、
cut is not fence。

## Verification

运行 `python3 spec/contract/reference_models/grant_consume_v1/test_grant_consume.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 32 父的部分谓词、19 父 out。

当前候选已生成：`grant_consume.py`、`test_grant_consume.py`、`README.md`，7 个 case 全 PASS；
`R36_R30_GRANT_CONSUME_C3.md` 记录 51 父矩阵（12/20/19）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `08e3c53e`：语义 P1/P2=0（统一判据）；
  结构 P1/P2=0（empty binding P2 已在 acceptance commit 修正）。
- P1（矩阵混判）与 P2（O202/O104、known-empty）已修复：矩阵 12/20/19、专用谓词判据、空值分层。
- 最终 candidate：51 父、7 case PASS；268 行 r30 Grant c3_status/case_status 不变（全 open）。
- P3 residual：O257 判据 underclaim、-O 假绿、winner 语义、reader authentication 未编码；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；268 行 r30 Grant C3 全 open，
其余 217 个 Grant 父与 8,332 个其他域父仍 open。
