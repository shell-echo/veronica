# CT352 r36 Capacity admission and reservation composition

`accepted有限C3 / r36-capacity-admission-composition`。本片依据 accepted r36 Blueprint
member08 的 Capacity authority 条款，重建一个有限、无时钟/无分布式存储的
Capacity Authority。它只验证多 bucket 原子 admission、Tenant FIFO、公平性、
reservation current successor、attach/renew/release/observe/reconcile 边界。

## Scope

- 绑定 exact subject/Tenant/product lineage、Capability/Profile/Binding、resource
  class、region/failure domain、priority/fairness、bucket/policy revisions、quantity/
  duration、authorization、Budget non-substitution ref 与 idempotency。
- `allowed|denied|unresolved` admission；multi-bucket reserve 全成全败，竞争最后
  units 用 expected-current CAS 失败闭合，较晚同 Tenant request 不越过 FIFO。
- attach、renew、expire/revoke、release 使用 immutable current successor；attached
  release 必须有完整 current use observation cut 与 protected quiescent clearance。
- observation 只保存资源使用 evidence；reconciliation 只记录 mismatch，不直接改
  bucket/reservation head。

## Ownership and implementation choice

主会话为唯一 writer；白名单为本计划、capacity_r36 目录和 STATUS/计划索引/
C2_C3_COMPLETION_PATH 的本片状态。独立 reviewer 只读取精确 candidate Commit。
标准库 dataclass/hashlib/json 用于有限规范输入和 canonical Digest；数据库事务、
scheduler/分布式配额服务属于后继 Application，本片不自建它们或引入依赖。
串行模型用 expected absence/CAS 展示语义，不声称分布式最后单位竞争已经证明。

## Authoritative inputs

- accepted r36 BP04 member08 Capacity authority 条款。
- accepted CT346/CT350/CT351 的 operation/profile/dispatch/convergence refs 仅作
  protected non-substitution inputs；本片不发行它们、不消费 Provider 结果。
- 旧 `capacity_v1` 仅作历史语义参考，不作为 r36 authority 或实现依赖。

## Non-goals and stop conditions

不连接真实 scheduler、clock、database、Budget、Lease/FencingToken、Provider、
Delivery、network 或 physical capacity；不认定 technical usage、authorization、
completion、runtime/Gate 或生产资源可用性。缺失/stale/unknown guard、bucket/payload/
tenant drift、fairness violation、clearance/cut mismatch 或 release 后新 evidence
均 fail closed。

## Verification and acceptance

运行 `capacity_r36` launcher、定向 unittest、`py_compile` 与 `git diff --check`。
覆盖 exact submit/admit、multi-bucket atomicity、FIFO/fairness、denied/unresolved、
attach/renew/CAS、release clearance、late evidence/reconciliation 与 all-no-effect
flags；独立 boundary/semantic review 最终需 P1/P2/P3=0/0/0。接受仍仅限有限 C3，
真实 capacity service、Lease/fence、Budget、Provider、physical transaction、runtime/Gate
与全域 C2/C3 保持 unresolved。

## Rollback and residual risk

只新增本片计划、`spec/contract/source_inputs/capacity_r36/` 与索引/状态记录；失败时
保留可审查 diff，不修改 CT350/CT351 或其他 accepted/immutable rejected 资产。

## Validation and acceptance

26 项定向用例通过，包含 partial-bucket atomic failure、current authorization 缺失/unknown
重试、expiry/revocation 持有与受保护释放、lifecycle replay、cross-key conflict、immutable
predecessor/Digest/readback 隔离、denial 历史不变、late evidence 阻断 attach/renew 和
reservation identity 跨请求组合。内存编译、diff-check 通过。CT353 修正后的精确 candidate
独立 boundary/semantic review 各 P1/P2/P3=0/0/0，接受仅限本计划有限范围。
serial finite 模型不提供分布式 bucket 竞争、真实认证或物理资源证明，全域 C2/C3 未闭。
