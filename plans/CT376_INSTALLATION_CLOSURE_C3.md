# CT376 installation closure/audit/review limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 installation 的 **owner_closure 20 + audit_append 8 + review 8 = 36 父**建立
有限 C3 参考模型与测试：owner 自身 closure 重验 5 维 current、exact result 提交后 durable 且不可逆转；
Audit 仅 mandate-authorized producer append 精确 metadata，窄路径不建 root/producer 权利、receipt 不
结 expected-audit、不改 seed；binding 是私有控制输入，不是新 Kernel ID/type。范围仅 reference
model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_INSTALLATION_CLOSURE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/installation_closure_v1/{installation_closure.py,test_installation_closure.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 installation ADR；CT358 的 owner_closure/audit_append/review 36 父。

## Model and tests

`ClosureAudit`：close（owner 限 Lineage/BP03、5 维 current、committed/durable/irreversible）、
audit_append（仅 Audit Append Authority、exact metadata、拒 future OAD/root/receipt/seed 变更、input
缺失 handoff-incomplete）、review（binding private、拒新 Kernel ID/type/design 选择）。

测试 11 个 case：normal、stale/absent、committed/durable/irreversible、unknown owner、audit authority、
receipt/future OAD/root/seed、absent/unauthenticated、review、None 三态、lawful/metadata、BP03 close。

## Verification

运行 `python3 spec/contract/reference_models/installation_closure_v1/test_installation_closure.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 27 父的部分谓词、9 父 out。

当前候选已生成：`installation_closure.py`、`test_installation_closure.py`、`README.md`，11 个 case 全
PASS；`R36_INSTALLATION_CLOSURE_C3.md` 记录 36 父矩阵（0/27/9）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `8b23a305`：语义 P1/P2=0/0；
  结构 P1/P2=0（两个记录级 P2：71 记账、out 定义，已在 acceptance commit 修正）。
- P1（None fail-open）与 P2（矩阵 encoded 过称、判据、计数传播）已修复：None → absent、矩阵
  0/27/9、11 个 case。
- 最终 candidate：36 父、11 case PASS；214 行 installation c3_status/case_status 不变（全 open）。
- P3 residual：closed/audits 死状态、-O 假绿、note 模板、非 bool 真值；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；214 行 installation C3 全 open，
其余 178 个 installation 父与 8,386 个其他域父仍 open。
