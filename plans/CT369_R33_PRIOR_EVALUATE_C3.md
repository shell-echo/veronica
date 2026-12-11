# CT369 r33 Provisioning prior/evaluate limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r33 Provisioning 的 **prior-inputs 21 + provision-evaluate 19 = 40 父**建立
可执行的有限 C3 参考模型与测试：prior roots（actor identity/namespace/parent）必须由 Lineage 提供且
current 精确匹配；evaluate 要求 prior roots 存在、producer 已授权、无 self-supply；missing →
unknown，stale/mismatch/unauthorized → 拒绝。范围仅 reference model，不声明真实 source/current、
读取、持久事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_PRIOR_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/provisioning_prior_v1/{provisioning_prior.py,test_provisioning_prior.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 40 父（prior-inputs O004–O024 共 21；provision-evaluate O094–O109 + O188–O190 共 19）。
prior roots 由原 Lineage 独立提供；evaluate 在原治理评价时精确匹配。

## Model and tests

`PriorInputs`：
- `provide(kind, name, lineage_current, source)`：source 必须是 Lineage；同值幂等，不同值拒绝。
- `evaluate(actor, producer, namespace, parent, producer_authorized, currents, roots_present)`：
  roots 缺失 → `unknown-roots`；每个 root 与各自 current 不匹配 → `stale-prior`；producer 未授权 →
  `producer-unauthorized`；self-supply → `self-supply`；否则返回 evaluation digest。

测试（14 个 case）：normal、per-root independent currents、missing roots、unknown prior、stale
actor/namespace/parent、producer unauthorized、self-supply、namespace/parent mismatch、non-Lineage
source、unknown kind、prior conflict。

## Verification

运行 `python3 spec/contract/reference_models/provisioning_prior_v1/test_provisioning_prior.py`。Docker
本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 40 父的部分谓词，不覆盖 40 父全部要求。

当前候选已生成：`provisioning_prior.py`、`test_provisioning_prior.py`、`README.md`，14 个 case 全
PASS；`R36_R33_PRIOR_C3.md` 记录 40 父矩阵（3/5/32）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `21cdc7f0`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（矩阵 9 partial 高估）已下调为 3 encoded/5 partial/32 out（逐父 note）；P2（40 父范围、
  三 root current 压缩、O094 认证、旧数字残留）已修复。
- 补齐 fail-open：provide 的 None current 与 evaluate 缺失 current 均拒绝 unknown-current。
- 最终 candidate：40 父、14 个 case PASS；190 行 r33 c3_status/case_status 不变（全 open）。
- P3 residual：roots_present=False 分支无测试、kind 说明、deviations 记录；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 6 个 r33 phase、118 父无本片覆盖；190 行 C3 全 open；其余 8,560 父
C3 仍 open。
