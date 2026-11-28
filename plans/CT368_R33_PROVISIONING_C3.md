# CT368 r33 Provisioning limited C3 reference model

`in_progress`。目标：为 CT364 已接受的 r33 Provisioning 190 父中 **local-commit 12、commit-revalidate 7、
retry-recovery 9、delivery 4 = 32 个父**建立四 phase 规则的有限 C3 参考模型与测试（11 encoded /
12 partial / 9 out；逐父矩阵见 R36 文档）。范围仅 reference-model
语义（typed payload/状态机/失败、unknown、replay），不声明真实 source/current、读取、持久事务、
physical fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_PROVISIONING_C3.md,ATOMIC_TRACE.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/candidates/provisioning_v1/{provisioning.py,test_provisioning.py}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 32 个父：
- local-commit 12：atomic/owner-scoped，无隐藏跨 owner transaction；
- commit-revalidate 7：commit 前重验 exact current，stale/unknown 阻断；
- retry-recovery 9：保 committed facts/exact current，不重放 effect；
- delivery 4：只交付 selected original inputs，不授 domain authority。

## Model and tests

参考模型 `ProvisioningLedger`：
- `local_commit(owner, key, payload, current, revalidated)`：要求 owner==grant owner、current 匹配、
  revalidated 为真；否则拒绝（cross-owner/stale/unknown）；同 payload 重放返回同一 digest，effect 计数不增。
- `retry(owner, key)`：已 committed 返回 committed digest，不重复 effect；未提交返回 unknown。
- `deliver(consumer, selected_inputs, claims_domain_authority)`：仅交付 selected inputs；若 consumer
  声称 domain authority 则拒绝。
- `recover()`：已 committed 事实保留；不恢复已撤销 grant。

测试（plain Python，无 pytest）：
normal commit、cross-owner 拒绝、stale current 拒绝、unknown current 拒绝、replay digest 相同且 effect=1、
delivery 不授 authority、delivery 声称 authority 拒绝、recovery 保 committed fact 且不复活 revoked。

## Verification

运行 `python3 spec/contract/candidates/provisioning_v1/test_provisioning.py`，全部断言通过。Docker 在本机
不可用（`docker: command not found`），按用户规则改用本机 Python 3.9 并说明；不使用全局安装。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明四 phase 的部分谓词，不覆盖 32 父全部要求，不提升
C3 全域完成。

当前候选已生成：`provisioning.py` 与 `test_provisioning.py`，11 个 case 全 PASS；文档
`R36_R33_PROVISIONING_C3.md` 记录 32 父逐项矩阵（11/12/9）与边界。独立审查尚未完成，CT368
仍不能 accepted。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8 个其余 r33 phase 与其余
8,568 父的 C3 仍 open。
