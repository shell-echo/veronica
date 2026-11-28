# CT375 installation handoff/handoff-read limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 installation 的 **handoff 17 + handoff_read 15 = 32 父**建立有限 C3 参考
模型与测试：consumer 必须独立核 Lineage/BP03 exact current committed result、durable local closure、
matching terminal claim、publication/expected-audit 收敛；每个 owner 在自身 handoff/handoff_read
独立重验 delegation/material/claim/Lineage/BP03 current；final-read 只允许 mandate 指定 read-only
recipient 与精确 representation，不赋 write/general read。范围仅 reference model，不声明真实
source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_HANDOFF_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_handoff_v1/{installation_handoff.py,test_installation_handoff.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的 handoff/handoff_read 32 父。

## Model and tests

`Handoff`：consume（exact consumer、lineage/bp03 current、lineage/bp03 closure、claim、publication
全真、audits 全真非空）、revalidate（owner+boundary、5 维 current、返回绑定 digest）、final_read
（exact recipient/representation、privilege 仅 read）。

测试 8 个 case：normal、wrong consumer、7 类 single-fault、unknown handoff、revalidate boundary/current、
revalidate stale/absent、final-read exact、final-read only read。

## Verification

运行 `python3 spec/contract/reference_models/installation_handoff_v1/test_installation_handoff.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 32 父的部分谓词。

当前候选已生成：`installation_handoff.py`、`test_installation_handoff.py`、`README.md`，8 个 case 全
PASS；`R36_INSTALLATION_HANDOFF_C3.md` 记录 32 父矩阵（3/28/1）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `45f08cb5` / `408551d8` / `8fc3c28f`：
  语义 P1/P2=0/0；结构 P1/P2=0/0（最后只剩记账口径，已在 acceptance commit 精确到 85/88/9/1）。
- P1（closure 未拆分、矩阵/文档不一致、O142–O148 encoded 过称）与 P2（final-read fail-open、
  revalidate token 未绑输入、old-observation/ordinary-use 未披露、记账）已修复。
- 最终 candidate：32 父、8 case PASS；214 行 installation c3_status/case_status 不变（全 open）。
- P3 residual：self.reads 死状态、-O 假绿、audits=[] 语义、expected_representations None、
  unknown-owner/absent 分支未测；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
另 182 个 installation 父不在本片内（85 已由 seed/write 覆盖、88 未被任何 installation 切片处置、
9 为其它切片 out）；全 214 父中 98 个仍无任何模型覆盖（88+9+本片 1 个 out），8,386 个其他域父仍 open。
