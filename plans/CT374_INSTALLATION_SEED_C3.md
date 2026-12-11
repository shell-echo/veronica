# CT374 installation before-seed limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 installation 的 **before_seed 66 父**建立有限 C3 参考模型与测试：唯一 fresh
installation、external authority designation（repo ownership/key possession/provider admin/self-signed
不提供 delegation）、20 维 mandate 由 Lineage 与 BP03 各自独立核验且缺失非 wildcard、one-use claim/
seed 真正未初始化。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、
runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_SEED_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_seed_v1/{installation_seed.py,test_installation_seed.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的 before_seed 66 父。

## Model and tests

`InstallationMandate`：designate（独立 external authority、拒绝 repo/key/provider/self-signed）、
one_installation（恰为 1）、bind（20 维缺失/wildcard → missing-dimension；已绑定不同值 →
mandate-conflict）、check（与绑定 mandate 逐维比较，错配 → dimension-mismatch）、claim（同 payload
幂等/异 payload 冲突）、seed（authority+bind 必须有、claim 存在/payload 匹配、truly_uninitialized、
同 owner/claim 一次）。

测试 13 个 case：normal、no delegation、independent designation、missing dimension、mismatch、check
authority/mandate、unknown owner、one installation、claim one-use/conflict、seed claim/authority/
uninitialized、authority conflict、rebind mandate。

## Verification

运行 `python3 spec/contract/reference_models/installation_seed_v1/test_installation_seed.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 66 父的部分谓词。

当前候选已生成：`installation_seed.py`、`test_installation_seed.py`、`README.md`，13 个 case 全 PASS；
`R36_INSTALLATION_SEED_C3.md` 记录 66 父矩阵（42/22/2）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `79159ba8`：语义 P1/P2=0/0；
  结构 P1/P2=0/0；随后 `e64e36fd` 只完成 P3（seed 要求 bind、测试/文案补全），严格化未引入新谓词。
- P1（check 未比对 mandate、authority 脱钩）与 P2（one-use、bind 可换 mandate）已修复：bind 不可变、
  check mismatch、claim 一次、seed 要求 designate+bind。
- 最终 candidate：66 父、13 case PASS；214 行 installation c3_status/case_status 不变（全 open）。
- P3 residual：mandate 重放冲突、wildcard 仅 `"*"`、partial note 模板、actor/fact 分支未建模；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
其余 148 个 installation 父与 8,386 个其他域父仍 open。
