# CT382 bp02 decision-carrier/public-target/boundary limited C3 reference model

`in_progress`。目标：为 bp02 的 **common-governed-decision 22 + public-target-baseline 19 +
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

测试 9 个 case：normal/replay、missing binding、absent expected absence、co-commit、replay conflict、
negative not positive、zero target、boundary。

## Verification

运行 `python3 spec/contract/reference_models/bp02_carrier_v1/test_bp02_carrier.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 37 父的部分谓词、13 父 out。

当前候选已生成：`bp02_carrier.py`、`test_bp02_carrier.py`、`README.md`，9 个 case 全 PASS；
`R36_BP02_CARRIER_C3.md` 记录 50 父矩阵（11/26/13）。独立审查尚未完成，CT382 仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；948 行 bp02 C3 全 open，其余
946 个 bp02 父与 7,604 个非 bp02 父仍 open。
