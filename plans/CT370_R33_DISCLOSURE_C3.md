# CT370 r33 Provisioning disclosure limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r33 Provisioning 的 **disclosure 36 父**（O062–O079、O131–O148）建立有限 C3
参考模型与测试：9 维（reader/product lineage/target Ref/action/purpose/representation/destination/
environment/request）必须同时由 BP03 read policy 与 original source disclosure 独立准许且 exact 匹配；
A 不发行新 OAD/Handling；B 需自身 Handling/own-cut（classification/predicate 未编码）；drift 停止
payload；denied/unresolved 不因合法读取变 authorized。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_DISCLOSURE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/provisioning_disclosure_v1/{provisioning_disclosure.py,test_provisioning_disclosure.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 disclosure 36 父。BP03 read policy 与原
source disclosure 是两个独立许可来源；A/B 披露在既有 committed binding 上重验。

## Model and tests

`DisclosureGate`：
- `permit_policy(dim, value)` / `permit_source(dim, value)`：dim 必须在 9 维集合；同维不同值 →
  `policy-conflict` / `source-conflict`。
- `check(request)`：9 维必须完整；任一维缺 policy/source 许可 → `unknown-dimension`；任一维不等 →
  `disclosure-mismatch`；全等返回 digest。
- `a_read(oad_present, needs_new_handling)`：无 OAD → unknown；A 不发行新 Handling（true → 拒绝）。
- `b_read(handling_present, own_cut)`：缺任一 → 拒绝。
- `drift(before, after)`：不等 → 拒绝。

测试（16 个 case）：normal 9 维、维度不完整、未知维度、缺 policy/source 维、policy-only/source-only
mismatch、request mismatch、wildcard、extra dimension、policy/source conflict、A 新 Handling、A 无 OAD、
B 缺控制、drift。A/B 成功路径不经过 9 维 check，组合未编码。

## Verification

运行 `python3 spec/contract/reference_models/provisioning_disclosure_v1/test_provisioning_disclosure.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 36 父的部分谓词。

当前候选已生成：`provisioning_disclosure.py`、`test_provisioning_disclosure.py`、`README.md`，16 个
case 全 PASS；`R36_R33_DISCLOSURE_C3.md` 记录 36 父矩阵（19/8/9）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `4594f9cf`：语义 P1/P2=0/0；
  结构 P1/P2=0/0（结构 P2 的旧数字已在 4594f9cf 修正）。
- P1（矩阵 4 行 partial 零谓词）与 P2（冲突许可 fail-open、虚构 denied API、双来源测试未隔离）
  已修复：矩阵 19/8/9，policy/source-conflict，16 个 case。
- 最终 candidate：36 父、16 case PASS；190 行 r33 c3_status/case_status 不变（全 open）。
- P3 residual：extra dimension 命名、A/B 与 9 维组合未编码、O147 drift 为 opaque 等值、
  authenticated identity/handling content 为 premise；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 5 个 r33 phase、190 行
C3 全 open；本片未动 8,564 父，CT368+CT369+CT370 共 108 父，其余 8,492 父仍 open。
