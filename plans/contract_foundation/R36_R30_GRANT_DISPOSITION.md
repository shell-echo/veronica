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
  > 含 grant_successor → derive > postcreate_use → postcreate
  > 仅 derive_root/derive_child 或 replay/reconcile → reconcile
```

（`derive` 只覆盖含 grant_successor 的行；仅 derive_root/derive_child 的行归 reconcile。）

current_applicability 记录 family + original_phase。current_owner 取 disposition.current_owner（其中 7 行为 fact_owner 加 `UNRESOLVED-OWNER:` 前缀）。work 的 8 列逐值
复制原 17 列（phase=current_phase、requirement=field_or_predicate、title=subject、consumer=consumer、
normal=required_when、single_fault=on_failure、applicability=current_applicability、
current_owner=fact_owner）；unknown/replay/phase_error/remaining/existing_subcoverage 是单一模板，
不构成逐父 C3 分解。本 r36 表取代 r34_grant_disposition.csv 的当前语义。

## 当前 phase 与边界

| phase | 父项数 | 语义边界 |
|---|---:|---|
| create-spawn | 141 | Creation/spawn 绑定 exact proposal、root/child identity、writer exclusion 与 current grant consumption。 |
| derive | 31 | Grant/root/child/successor derivation 保 exact identity/lineage/parent/acyclic authority。 |
| postcreate | 27 | Post-create use 在自身边界消费 one exact current grant/current disposition；不扩权/不 replay。 |
| source-read | 26 | Protected source read 使用 exact current source/currentness/disclosure；不替代。 |
| admission | 25 | Grant admission 使用 exact current admission/authorization decision；不自授/绕过。 |
| reconcile | 11 | Reconcile/replay 保 committed facts 与 one exact current result；不二次 claim。 |
| authorization | 5 | OperationAuthorizationDecision issuance/consumption 使用 exact current actor/lineage/operation/target；无隐藏跨 owner commit。 |
| c3-meta | 2 | C3/canonical 规划行（`all`）；不是 r36 predicate，not executed。 |

全部 268 行仍 `c3_status=open`、`case_status=not_executed`；case_requirement 保持 not_executed。

## Guard catalog

`G-r30-create-spawn`（141 父）约束 creation/spawn。
`G-r30-derive`（31 父）约束 grant/root/child/successor derivation。
`G-r30-postcreate`（27 父）约束 post-create use。
`G-r30-source-read`（26 父）约束 protected source read。
`G-r30-admission`（25 父）约束 grant admission。
`G-r30-reconcile`（11 父）约束 reconcile/replay。
`G-r30-authorization`（5 父）约束 operation authorization consumption。

7 个 guard 覆盖 266 父；c3-meta 2 父未建立跨域 guard。每行只挂主 family guard；原 phase 含多个
family 的行，secondary family 条件未单独挂 guard（133/268 行属此类），不得读成完整条件覆盖。guard 是 semantic-family 条件索引，
不是 phase 覆盖证明；混合 family 的 guard owner 写“各具体type原owner分别约束”，不冒充单一 writer。

## 验证范围

CT362 验证 268 父集合、原 17 列逐值保留、102 source current_text 与 r36 字节一致（97 literal/
5 edit）、ADR-BP03-001-R6 canonical 边界（S068 锚 START 行、S102 锚 END 行；按含 marker 行定义
0 越界，按内容区间 [1478,1742] 则为 2 个 marker edit）、source/work/parent/guard direct 列对、case
not_executed、CSV UTF-8/LF/固定列宽/round-trip、路径与 `git diff --check`。所有结果只证明本片
材料一致性，不证明 C3 case 执行或真实运行前提。

## 剩余风险

work 8 列逐值复制原 17 列，unknown/replay/phase_error/remaining/existing_subcoverage 5 列为模板；
不是逐父 C3 oracle。原 phase
是 multi-value，current_phase 是显式优先级 family 映射，二者都保留。真实 source/current、合法
ordinary read、持久事务、物理 fencing、runtime/Gate 与全域 C2/C3 仍未闭；C4–C7 与生产成熟度
另行治理。
