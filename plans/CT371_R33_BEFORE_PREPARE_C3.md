# CT371 r33 before-prepare limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 r33 Provisioning 的 **before-prepare 47 父**（O001–O003、O029–O061、O080–O090）
建立有限 C3 参考模型与测试：first trust 在既有 BP03 authorization 内；prior roots 先于 target binding；
producer 不建新 installation identity/governance authority；actor 由 Lineage 认证且不可替代；write
permit 绑定 actor+exact operation 且 current；authentication 不授 write；provenance 终止于独立输入。
范围仅 reference model，不声明真实 source/current、读取、事务、fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_BEFORE_C3.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/provisioning_before_v1/{provisioning_before.py,test_provisioning_before.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 before-prepare 47 父。

## Model and tests

`BeforePrepare`：
- `admit_actor(actor, canonical, source)`：source 必须 Lineage；actor==canonical；falsy 拒绝 absent-dimension。
- `grant_write(actor, operation, permit_current, source)`：source 必须 BP03；actor 已认证。
- `check_write(...)`：authentication_only → auth-does-not-grant-write；未知 actor/operation；permit 不等
  → stale-permit；target 先于 roots → target-binding-before-roots。
- `first_trust(actor, authorization_present, authorization_source, target_binding_first)`：actor 已认证、
  source 必须 BP03；`allocate_producer(new_installation_identity)`；
  `provenance(chain, target_oad_used, target_binding_used)`。

测试 19 个 case：normal、auth no write、absent dimensions（含单维）、unknown actor、admitted-actor
other-permit、unknown operation、stale permit、target before roots、provider-subject/certificate/
process/service substitution、non-Lineage、non-BP03、permit conflict、first trust actor/BP03、producer
new identity、provenance root/recursion。

## Verification

运行 `python3 spec/contract/reference_models/provisioning_before_v1/test_provisioning_before.py`。
Docker 本机不可用，按用户规则使用本机 Python 3.9。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明 47 父的部分谓词。

当前候选已生成：`provisioning_before.py`、`test_provisioning_before.py`、`README.md`，19 个 case 全
PASS；`R36_R33_BEFORE_C3.md` 记录 47 父矩阵（14/7/26）。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `fee62362`：语义 P1/P2=0/0；
  结构 P1/P2=0/0。
- P1（None/falsy fail-open、矩阵 partial 高估）与 P2（O003/O041、lineage_current、具名替代负例）
  已修复：四入口 absent-dimension、矩阵 14/7/26、17→19 个 case。
- 最终 candidate：47 父、19 case PASS；190 行 r33 c3_status/case_status 不变（全 open）。
- P3 residual：布尔触发标志接受 None、self.trusts 未用、O086 note 已限定 empty-chain；均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；其余 4 个 r33 phase、190 行
C3 全 open；本片未动 8,553 父，CT368–CT371 共 155 父，其余 8,445 父仍 open。
