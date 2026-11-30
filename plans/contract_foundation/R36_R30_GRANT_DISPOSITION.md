# r36 r30 Grant 剩余父语义处置

本页记录 CT362 对 r30 Grant（`r30_grant_obligations.csv`）268 父的 r36 当前处置。输入是
accepted r36 的 member01/02/04/11 与 ADR-BP03-001-R6。原 102 source unit（r30 基线）中 97 个在
r36 逐字存在、5 个改写（member01 OA 行、member04 559-570、ADR R2→R6 的 marker/标题/revision/END）。
本页只表示 C2 当前处置与 C3 缺口登记，不表示 C3 执行、真实 source/current、读取、事务、fencing
或 runtime/Gate。

## 范围与表

原父表是 [r30_grant_obligations.csv](traceability/r30_grant_obligations.csv)，共 268 行、17 列。
处置表是 [r36_r30_grant_disposition.csv](traceability/r36_r30_grant_disposition.csv)，268 行，
保留原 17 列并追加 current owner、phase、phase rule、applicability、source、work、guard 和状态。
工作表是 [r36_r30_grant_work.csv](traceability/r36_r30_grant_work.csv)，source 表是
[r36_r30_grant_sources.csv](traceability/r36_r30_grant_sources.csv)，guard 表是
[r36_r30_grant_guards.csv](traceability/r36_r30_grant_guards.csv)。

102 source：97 literal_equal、5 blueprint_revision_or_current_edit；DECISIONS 按
ADR-BP03-001-R6 block + 行号定位。原 phase 是 multi-value 阶段集，保留在 `phase` 列；
current_phase 按下列显式优先级归一为 family：

```text
all → c3-meta > admission > source-read > authorization > create-spawn
  > derive_root/derive_child/grant_successor → derive
  > postcreate_use → postcreate > replay/reconcile → reconcile
```

（O236/O237 是 approval/Credential 跨域边界，单列 boundary，不按 token 归一。）
current_applicability 记录 family + original_phase。current_owner 取 disposition.current_owner
（7 行为 fact_owner 加 `UNRESOLVED-OWNER:` 前缀）。work 的 8 列镜像 disposition/current 字段
（phase=current_phase、requirement=field_or_predicate、title=subject、consumer=consumer、
normal=required_when、single_fault=on_failure、applicability=current_applicability、
current_owner=disposition.current_owner）；unknown/replay/phase_error/remaining/existing_subcoverage
是单一模板，不构成逐父 C3 分解。本 r36 表取代 r34_grant_disposition.csv 的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| create-spawn | 141 | Creation/spawn 绑定 exact proposal、root/child identity、writer exclusion 与 current grant consumption。 |
| derive | 41 | Grant/root/child/successor derivation 保 exact identity/lineage/parent/unique claim/expected absence/acyclic authority。 |
| postcreate | 25 | Post-create use 在自身边界消费 one exact current grant/current disposition；不扩权/不 replay。 |
| source-read | 26 | Protected source read 使用 exact current source/currentness/disclosure；不替代。 |
| admission | 25 | Grant admission 使用 exact current admission/authorization decision；不自授/绕过。 |
| authorization | 5 | OperationAuthorizationDecision issuance/consumption 使用 exact current actor/lineage/operation/target；无隐藏跨 owner commit。 |
| reconcile | 1 | Replay/reconcile 保 committed facts 与 one exact current result；不二次 claim。 |
| boundary | 2 | approval/Credential 跨域边界（O236/O237）；无 aggregate writer、无静默 key 分配。 |
| c3-meta | 2 | C3/canonical 规划行（`all`）；不是 r36 predicate，not executed。 |

全部 268 行仍 `c3_status=open`、`case_status=not_executed`；case_requirement 保持 not_executed。

## Guard catalog

`G-r30-create-spawn`（141 父，仅主 family）约束 creation/spawn。
`G-r30-derive`（41 父，仅主 family）约束 grant/root/child/successor derivation。
`G-r30-source-read`（26 父，仅主 family）约束 protected source read。
`G-r30-postcreate`（25 父，仅主 family）约束 post-create use。
`G-r30-admission`（25 父，仅主 family）约束 grant admission。
`G-r30-authorization`（5 父，仅主 family）约束 OAD issuance/consumption。
`G-r30-reconcile`（1 父，仅主 family）约束 replay/reconcile。

7 个 guard 覆盖 264 父；boundary 2 与 c3-meta 2 未挂 guard。每行只挂主 family guard；原 phase
含多个 family 的行（133/268），secondary family 条件未单独挂 guard，不得读成完整条件覆盖。
guard 是 semantic-family 条件索引，不是 phase 覆盖证明；混合 family 的 guard owner 写“各具体
type 原 owner 分别约束”，不冒充单一 writer。

## 验证范围

CT362 验证 268 父集合、原 17 列逐值保留、102 source current_text 与 r36 字节一致（97 literal/
5 edit）、ADR-BP03-001-R6 canonical 边界（S068 锚 START 行、S102 锚 END 行；按含 marker 行定义
0 越界，按内容区间 [1478,1742] 则为 2 个 marker edit）、source/work/parent/guard direct 列对、
case not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明
本片材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work 8 列镜像 disposition/current 字段，5 列模板；不是逐父 C3 oracle。原 phase 是 multi-value，
current_phase 是显式优先级 family 映射，二者都保留。真实 source/current、合法 ordinary read、
持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度另行治理。

## CT467 发行、后继和实际消费

member01 第 28 行的同一 writer 与完整原子成员由 member04 的流程细化。
既有工作用于独立定位发行输入、权威状态、消费边界和失败结果。
[CT467 计划](../CT467_R36_GRANT_ISSUANCE_CONSUMPTION_TRACE.md) ·
[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md#L28) ·
[member04](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md#L512) ·
[Grant 工作表](traceability/r36_r30_grant_work.csv) · [Grant 来源表](traceability/r36_r30_grant_sources.csv)

| 原条款 | 责任、阶段与正向条件 | 失败、未知或历史路径 | 既有工作 |
|---|---|---|---|
| member01 28；member04 512–526 | BP03 发行 WorkOrder 和 AgentRun Grant，维护各自的处置。精确 Ref 包含 kind、namespace owner、不可回收 identity、immutable revision、canonical payload Digest | 以 caller、Provider、codec、显示名、storage key 或 latest 代原发行者及精确 Ref，阻消费 | RG-W0001–RG-W0002 / RG-W0013–RG-W0019 |
| member04 528–535 | BP03 在 Grant domain、完整产品 lineage 与精确 WorkOrder 的共同 key 中序列。一个 WO slot，各精确 Run 各一个 slot。identity 与 slot 同时 claim | 已占 slot 不接受第二 identity。兄弟各自保 current；不向 BP01 执行或外部源写入 | RG-W0020–RG-W0028 |
| member04 537–541 | 首次发行比 identity 与 slot 的期望缺席。后继比精确自身前驱 identity/revision/Digest 和每个适用 parent head | 单独查出 child 缺席、自身 current 或一个 parent 都不能替其余适用比较 | RG-W0029–RG-W0034 |
| member01 28；member04 539–541 | 一个 BP03 事务原子提交各适用比较、immutable revision、自身 current slot、request disposition/幂等及 durable publication intent | 缺任一成员则整体失败，保持已提交历史 | RG-W0035–RG-W0039 |
| member04 541–545 | 相同幂等身份与相同 payload 返回原处置及 Ref | 异 payload、并发首发、旧前驱、分叉或竞争后继不生成第二 head。损坏或多个 current 保持 unresolved | RG-W0040–RG-W0046 |
| member04 547–555 | BP03 绑定商业原 grant snapshot 和独立 issuer-status、完整 lineage/actor、WorkOrder/Run 与根或直接父关系、目标和 proposal、source cuts、Port/Profile、适用 lifecycle、policy、purpose/operation、time/use、幂等身份与 Digest、期望缺席或精确前驱。Run 绑定 WO grant，child 另绑 direct parent 和完整祖先链 | 每个适用维度都须在所有上游界限内。必要事实未知保 unresolved，不能以空限额或豁免补齐 | RG-W0047–RG-W0078 |
| member04 559–570 | BP01 认证不可变 proposal，绑定精确计划身份、适用既有 parent、lineage、actor、purpose、bounds、source command 和比较。BP03 由已验证商业权威与当前派生政策评价 | proposal 不产生执行事实；Grant 不认证 proposal。生成目标 Grant 的派生不以该 Grant 派生出的 OAD 为前置，保护源读取有独立合法条件 | RG-W0113–RG-W0124 |
| member01 24、28、81–84；member04 572–584 | 当前 admitted 绑定预定 WO。BP03 先发 WO Grant，再从其精确当前版为同 WO/root 发 root Grant。BP01 在原创建比较下提交身份/初态、Grant refs、精确 proposal/criteria/source cuts、一次 admission 消费及两项发布 | 早先 Grant 无需未来 BP01 current revision。创建处 revalidate absence、admission、两 Grant、accounting 与其它原谓词。缺输入时不消费 admission；这一分支不加第二 OAD | RG-W0125–RG-W0147 |
| member04 586–594 | spawn 消费现有 WO/parent Grant 支持的 parent-scoped 授权。BP03 见同 proposal 与祖先 current 后先发 child Grant，BP01 再按原 spawn 比较提交 child 和 parent binding，附精确 child Grant Ref | parent Authorization 不得依赖未来 child Grant 或执行版本。handoff 核已创建直系子关系及当前 Grant | RG-W0148–RG-W0167 / RG-W0191 |
| member04 596–606 | planned Grant 只进入对应创建协议。后续使用须复核 BP01 精确已提交绑定、target、lineage、父或根关系、当前执行适用性及自身最终授权；后继追到原创建绑定 | 只是 planned 时阻 activation/dispatch/handoff/ownership/capacity/业务效果。变 proposal 按同目标重新比较并证明收缩，界限无法保持时另行 admit 新目标 | RG-W0168–RG-W0185 |
| member04 608–614 | 创建已失败或竞争失利时保原已提交 Grant 及 unfulfilled/orphan 适用性。BP03 各自保后继限制，BP01 持有创建和对账证据 | 结果未知不能推成成功或缺席。只有原 proposal 精确幂等重试且输入仍 current 才可完成。失败的 child Grant 不可改绑或恢复许可 | RG-W0186–RG-W0190 |
| member04 618–631 | BP03 原历史和各 Grant 的槽位出具受保护当前性观察，绑定原 authority、精确 key/identity/revision/Digest、本地 cut、完整祖先、限制与 gaps | 不选隐式 winner。商业原状态、BP01 topology/ownership、BP02 lifecycle 和其它政策由各原 owner 验证。旧授权或本地 head 不恢复失效商业来源 | RG-W0192–RG-W0208 |
| member04 633–642 | parent 限制与 child 派生同一 BP03 key 比较。限制先胜阻旧 parent 派生，child 先提交则保历史，后续核当前祖先链。每个新 successor 同时不超过自身精确前驱的界限及全部适用的当前上游界限 | 即使当前上游允许扩大，超过自身前驱界限也拒绝 successor。parent revision、限制、source/scope 漂移、过期、耗尽、缺 proof 或 unknown 分别阻正向消费，即使 child head 与旧 OAD 字节一致。换幂等名或续发不还权限 | RG-W0078 / RG-W0209–RG-W0220 |
| member04 644–654 | BP01 创建和每个操作执行者均在自身边界核 target、exact current Grant/祖先/原输入、原授权及适用的其它条件 | 当前性须证明适用边界的顺序。撤销先于权威复核即拒绝，先前读或收据不能解决后来竞态。未知顺序留 unresolved，读取 cut 不提供事务、Lease、单次准入或 fence | RG-W0221–RG-W0230 |

原派生、实际执行、合法读取和当前证据仍各按适用阶段验收。原父和原案例
继续按表保持 `open` / `not_executed`。后续机器关系仍需对各 phase 的
完整输入、失败、未知、重放与真实 consumer 独立验证。
