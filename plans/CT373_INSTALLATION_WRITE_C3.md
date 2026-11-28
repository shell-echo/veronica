# CT373 installation initial-write limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 installation 的 **lineage_write 15 + bp03_write 13 = 28 父**建立有限 C3
参考模型与测试：只允许 Lineage 发初始 identity、只允许 BP03 在 external commissioning mandate 指定
actions/scopes 内发初始 policy；每个 owner 只在自身本地事务提交自身 staged fact，不跨 owner、不标他人
done；staged facts 不 eligible for ordinary operations；revalidate 外部 delegation/material/claim
continuity。范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或
成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_WRITE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_write_v1/{installation_write.py,test_installation_write.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的 28 父。

## Model and tests

`InitialWrite`：mandate、initial_identity（Lineage-only）、initial_policy（BP03-only、mandate scope 子集）、
local_commit（owner/kind 匹配、BP03 不标他人 done、冲突拒绝）、ordinary_use（staged-only 拒绝）、
revalidate（delegation/material/claim current，None/失败拒绝）。

测试 17 个 case：normal、identity/policy 来源、policy widening、unknown mandate、absent dimensions、
mandate conflict、cross-owner、BP03 marks other done、Lineage/BP03 audit kind、unknown kind、commit
without mandate、scopes outside mandate、commit conflict、staged not ordinary、revalidate。

## Verification

运行 `python3 spec/contract/reference_models/installation_write_v1/test_installation_write.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 28 父的部分谓词。

当前候选已生成：`installation_write.py`、`test_installation_write.py`、`README.md`，17 个 case 全
PASS；`R36_INSTALLATION_WRITE_C3.md` 记录 28 父矩阵（2/19/7）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `64b1b23a`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（O080–O084 过称、owner-local fail-open、O090/O093/O094 零谓词 partial）已修复：矩阵
  2/19/7、kind 白名单/mandate 前置、17 个 case。
- 最终 candidate：28 父、17 case PASS；214 行 installation c3_status/case_status 不变（全 open）。
- P3 residual：revalidate owner 未用、mandate 同 payload 重放冲突、initial_policy 可无 Lineage
  result、列表粒度、格式；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
其余 186 个 installation 父与 8,386 个其他域父仍 open。
