# CT368 r33 Provisioning limited C3 reference model

`accepted`（limited reference-model C3；C3 全域仍 open）。目标：为 CT364 已接受的 r33 Provisioning 190 父中 **local-commit 12、commit-revalidate 7、
retry-recovery 9、delivery 4 = 32 个父**建立四 phase 规则的有限 C3 参考模型与测试（6 encoded /
16 partial / 10 out；逐父矩阵见 R36 文档）。范围仅 reference-model
谓词级语义（失败、unknown、replay），不声明真实 source/current、读取、持久事务、
physical fencing、runtime/Gate 或成熟度。

## Scope and ownership

主会话唯一 writer。白名单为本计划、STATUS.md、plans/README.md、
plans/contract_foundation/{R36_R33_PROVISIONING_C3.md,ATOMIC_TRACE.md,C2_C3_COMPLETION_PATH.md}、
spec/contract/reference_models/provisioning_v1/{provisioning.py,test_provisioning.py,README.md}。
其余原表、Blueprint、Contract、工具和审查记录只读。

## Authoritative inputs

accepted r36 member01/04/11 与 ADR-BP03-001-R6；CT364 的 32 个父：
- local-commit 12：atomic/owner-scoped，无隐藏跨 owner transaction；
- commit-revalidate 7：commit 前重验 exact current，stale/unknown 阻断；
- retry-recovery 9：保 committed facts/exact current，不重放 effect；
- delivery 4：只交付 selected original inputs，不授 domain authority。

## Model and tests

参考模型 `ProvisioningLedger`：
- `local_commit(owner, key, payload, current, revalidated)`：要求 owner==grant owner、grant 存在、非 revoked、
  revalidated 为真、current 非 None 且匹配；否则拒绝（cross-owner/unknown-grant/revoked/not-revalidated/
  unknown-current/stale-current/conflicting-commit）；grant-conflict 由 grant() 抛出。同 payload 重放同 digest，effect 不增。
- `grant(key, owner, current)`：owner 必须是 BP03 Authorization Authority（否则 not-bp03-writer）；
  同值幂等；不同值拒绝 grant-conflict（不静默覆盖）。
- `retry(owner, key)`：已 committed 返回 committed digest，不重复 effect；未提交返回 unknown。
- `deliver(consumer, expected_consumer, selected_inputs, claims_domain_authority, required_keys=())`：
  consumer 必须等于 expected；required_keys 中任一 revoked 则拒绝；声称 domain authority 拒绝。
- `recover(authorized_by)`：仅 `independent-governance` 可恢复；保留 committed facts；不复活 revoked grant。

测试（plain Python，无 pytest）17 个 case：normal commit、cross-owner、stale、unknown-current、not-revalidated、
unknown-grant、non-BP03 grant、duplicate grant、grant-conflict、replay、conflicting、retry unknown→committed、
exact consumer、domain authority、revoked input、recovery authorization、recovery no reuse。

## Verification

运行 `python3 spec/contract/reference_models/provisioning_v1/test_provisioning.py`，17 个断言通过。Docker 在本机
不可用（`docker: command not found`），按用户规则改用本机 Python 3.9 并说明；不使用全局安装。

## Non-goals and stop conditions

不改 Blueprint/Contract 原表/部署。真实 source/current、合法读取、持久事务、物理 fencing、runtime/Gate、
C4–C7 与成熟度继续未闭。模型与测试只证明四 phase 的部分谓词，不覆盖 32 父全部要求，不提升
C3 全域完成。

当前候选已生成：`provisioning.py`、`test_provisioning.py`、`README.md`，17 个 case 全 PASS；文档
`R36_R33_PROVISIONING_C3.md` 记录 32 父逐项矩阵（6/16/10）与边界。

## Acceptance

- 两位未参与写入者的 independent reviewer 读取精确 candidate `1dbaaf01`：语义 P1/P2=0/0；
  结构 P1/P2=0（仅余一行覆盖记账，已在 acceptance commit 修正）。
- P1（writer 边界、matrix 高估）与 P2（8,568 记账、candidate 目录漂移、旧验证路径）均已修复：
  grant 限 BP03 Authorization Authority；矩阵 6 encoded/16 partial/10 out；移到
  `spec/contract/reference_models/`；17 个 case PASS。
- 最终 candidate：32 父四 phase 规则的 reference model；190 行 r33 c3_status/case_status 不变
  （全 open/not_executed）。
- P3 residual：recover 授权为字面 fixture premise、deliver 的 revoked 为 opt-in、assert harness
  非 -O、candidate 目录 110 不变。均不提升 C3。
- C3 全域、真实 source/current、合法读取、持久事务、fencing、runtime/Gate 与生产成熟度未闭。

## Rollback and residual risk

失败保留可审查 diff，用新显式 Commit 回滚。参考模型不等于真实执行；8,600 父的 C3 全 open；32 父
有本片逐项矩阵，其中 22 父（6 encoded/16 partial）有子覆盖、10 父 out 未实现；158 个其余 r33 父
无本片覆盖；其余 8,410 父本片未动。
