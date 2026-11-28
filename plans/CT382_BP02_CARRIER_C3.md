# CT382 bp02 decision-carrier/public-target/boundary limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 bp02 的 **common-governed-decision 22 + public-target-baseline 19 +
cross-owner-boundary 9 = 50 父**建立有限 C3 参考模型与测试：载体 11 项精确绑定、缺 scope 非 wildcard；
co-commit；same key/payload 同 outcome；negative 非 positive head；zero target 不授权；BP02 不写他
owner。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_BP02_CARRIER_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/bp02_carrier_v1/{bp02_carrier.py,test_bp02_carrier.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member02/09 等与 bp02 ADR；CT356 的 50 父。

## Model and tests

`DecisionCarrier`：bind、co_commit、replay、negative_is_not_transition、zero_target、boundary。

测试 13 个 case：normal/replay、missing binding、absent expected absence、co-commit、replay conflict、
negative not positive、zero target、boundary。

## Verification

运行 `python3 spec/contract/reference_models/bp02_carrier_v1/test_bp02_carrier.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 31 父的部分谓词、19 父 out。

当前候选已生成：`bp02_carrier.py`、`test_bp02_carrier.py`、`README.md`，13 个 case 全 PASS；
`R36_BP02_CARRIER_C3.md` 记录 50 父矩阵（12/19/19）。

## Acceptance

- 独立 reviewer 在 `06355875`/`f7aef518` 上指出 O0425、0752–0758/0976、bind/replay 关联未闭；
  本切片据以修正后在 `037dd423` 复核：模型/矩阵 P1/P2=0，仅记录层旧账。
- P1（O0425、12 行仅 presence）与 P2（计数、bind 覆盖、unbound replay、key-idempotency）已修复：
  矩阵 12/19/19、13 个 case、bind-conflict/bind-mismatch/not-bound 与负账本、显式 zero target。
- 最终 candidate：50 父、13 case PASS；948 行 bp02 c3_status/case_status 不变（全 open）。
- P3 residual：0976 判据、copy-package 与 cross-owner 同码、note 模板、-O 假绿；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
946 个 bp02 父与 7,604 个非 bp02 父仍 open。
