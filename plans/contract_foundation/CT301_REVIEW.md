# CT301 静态核验与独立审查记录

## Candidate 与范围

Candidate 是当前工作区的三张未跟踪 CSV、CT301 计划及 STATUS/索引更新；原
`bp04_obligations.csv`、`bp04_sources.csv`、accepted r34 规范和已有 CT276/CT280/
CT297–300 证据只读消费。未运行生成器、旧 suite、66 个领域 case、候选安装、真实
source/effect 或外部 effect。

## 结构与关系核验

使用 Python `csv.reader`/`csv.DictReader`（标准库）逐行解析，并做内存
parse→write→parse、UTF-8/LF、末尾换行、无 NUL/尾随空白和列宽检查：

- `bp04_obligations.csv` 与 disposition 各 818 行；原 16 列逐父映射差异为 0，ID 为
  `O-04-0001..0818` 且无重复。
- `bp04_sources.csv` 与 current sources 各 342 行；341 `literal_equal`、唯一
  `M08-U0003 → BP-S003` 为 `identity_revision_update`，原 source member/行段/
  kind/disposition/reason/obligation 关系一对一保留。current member/行段均在
  accepted r34 的 `08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md` 或 `DECISIONS.md`
  范围内。
- work 共 209 行：192 `new_bp04_source_work`、17 `scoped_existing_work`。新 work
  的 direct parent 覆盖 818 父；scoped 精确为 R1-W17..23、C-W08/W10/W11/W12/W14、
  AT-W06/W11、OA-G42、R2-W39/W43。
- disposition 的 current work/source、work 的 parent/source、source 的 work 反向边
  均无悬空且双向闭合；每父至少一个 current work/source。`c3_status` 全 open，
  disposition/work 的 `case_status` 全 not_executed；66 父为 future case requirement。
- 原始 `implementation_status` 全为 `definition_gap`；不以这些静态结果宣称 Contract、
  Gate、完整 C2/C3 或生产准入。

## 规范语义抽查

accepted r34 对 positive、single fault、unknown、replay 和 phase 的关键边界提供直接
依据：unknown 不转 failure/许可，response loss 不得盲 replay，Dispatch outcome 与
Provider callback/poll observation、BP02 completion 分开，只有 exact succeeded migration
进入 BP01 recovery，旧/新 token 不得双用。三表相应列均非空并保持 open/not_executed。

两路未参与作者独立只读审查均为 `P1/P2/P3=0/0/0`。审查提出两项 P2 可审查性说明，已
按限制记录而未伪造输入：

1. `BP-W001..BP-W012`（覆盖 `O-04-0001..0054`）的 phase 文案只有 owner/consumer
   角色边界；尤其 BP-W007 的 BP-S010 只定义 Provider Convergence writer 类别。它们
   不构成 phase proof；后继 C3 必须补 writer→consumer→actual-action phase tuple，或
   保留 unknown。
2. scoped 排除原先只在计划 prose 中表达，故补充以下负向交集记录。

## Scoped exclusion matrix

| 排除对象 | 原始证据 | 当前 BP04 交集检查 | 处置 |
|---|---|---|---|
| AT-W07 | `r34_authorization_transaction_work.csv#AT-W07`，direct parent `O-00-0410`，native OAD exact operation/target/phase | 不属于 CT301 `O-04-*` parent；无 BP-S047..053 direct/context source edge | 不纳入 scoped |
| OA-G21/G22 | `r34_oad_gaps.csv#OA-G21/#OA-G22`，OR31 legacy parents，B native OAD Handling/closure | 无 CT301 parent/source 对应；BP04 cleanup 无同 predicate | 不纳入 scoped |
| AT-W12 | `r34_authorization_transaction_work.csv#AT-W12`，`O-00-0405/O-00-0408/O-00-0413`，finite approval-use 且 writer/key 未决 | CT301 cleanup parents 无 approval-use required edge | 不纳入 scoped；U2 继续 open |
| U0056 callback/poll | current source `BP-S056`（M08-U0056，Provider observation） | R2-W39/W43 仅 `BP-S057/BP-S058`；无 `BP-S056` source-work/context edge | 不扩入 R2 |
| U0059 migration | current source `BP-S059`（M08-U0059，migration→recovery） | R2-W39/W43 仅 `BP-S057/BP-S058`；无 `BP-S059` source-work/context edge | 不扩入 R2 |

该矩阵只证明本片 scoped 交集的负向适用性，不证明被排除项不存在规范义务；若权威
输入变化，必须重新索引和复核交集。

## 结论与剩余风险

Candidate 可作为有限静态 C2 处置提交发布，审查 finding 已关闭为记录性 P2，不影响本片
发布。C3 typed payload/source/current、逐父 phase proof、66 case、真实认证/source/
effect、完整覆盖、独立信任/隔离、安装与执行仍未关闭。发布后按
`CONTRACT_CLOSEOUT.md` 选择首个不越权且输入完整的后继切片。
