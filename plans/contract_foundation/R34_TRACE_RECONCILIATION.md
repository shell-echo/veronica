# 固定r34的剩余来源与联合追溯核对

## 输入与已证明范围

[CT280](../CT280_R34_TRACE_RECONCILIATION.md)选择[完整C1/r34](BLUEPRINT_INPUT_SCOPE.md)
及[包外预期](R34_BLUEPRINT_ACCEPTANCE.md)。它是Repository来源/文本定位
入口，不是新的Blueprint verifier、Contract、信任根、Gate或C2/C3退出。
当前r35[提案](OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)待owner决定，未发行/
接受或改变本入口输入；未来选择变更不得静默把本r34结果改标。

[frame数据](r34-remaining-source-frames.json)与[只读入口](../../tools/source_trace_probe/remaining_map.py)
把十份已审member00–09定位之外的1720个原单位集中核对到固定r34。保留
各原source的kind、disposition、reason和obligation/case链接，既有32CSV及
十份JSON/旧工具均未改。原r29文本和r30/r31/r33片段仅供比较，不是当前
接受或Blueprint解析的base/fallback。

| 剩余原来源 | 本片定位与保留边界 |
|---|---|
| BP05 member10/11/12，188单位 | M10的36/M12的43全文同文；M11的109原单位在三个有据分段中定位，四新增块沿原Grant/OAD/供给/安装追溯 |
| README，44单位 | 38 literal及6 text_changed；标题/介绍、metadata、60/60比较与record locator变化分开，不迁旧义务值 |
| DECISIONS声明区，130单位 | 按inherited/effective/replacement角色关联，126同文/4值变化，另3条当前声明新增仅为metadata |
| 58个同文ADR，1305原单位 | 完整frame及每原source区间逐字相同/有序关联，保当前包/consumer依赖待核，不从同文升语义通过 |
| 两个被替换ADR，53原单位 | BP03-001-R1的25、BP03R2-001-R1的28只保历史；当前R6/R2仅是替换context，禁止把每旧叶扇出绑到整新payload |

因此1667个旧单位有当前位置，53个有显式历史处置，未过滤未匹配单位。
上述仍是原来源单位，不能改称当前唯一原子义务数量。完整当前15规范
成员的非空文字均有联合定位；空白、重叠片段与metadata不产生新义务。

## 当前差异和原增量的精确关系

README六改写为MR-U0001/0002/0003/0023/0041/0043，范围见frame数据。
尤其原O-00-0869/0870的58/60/append/空replacement和O-00-1040的旧record
不能改标当前值；旧cleanup介绍也不能迁为初始安装语义。

声明区变化的原source是MD-U0027/0033/0089/0095：

- inherited的BP03-001-R1对应当前比较target R5；effective则对应当前R6，
  不能混成同一个角色。BP03R2-001-R1在两表均对应R2。
- 当前增加inherited comparison的BP03-004-R1、BP04-011-R1两行，及明确
  R6替换R5的一行；没有新effective payload append。
- 无heading在原CSV编码为空字符串，不与当前同样无heading的None制造
  虚假context改写。真实heading变化仅前三README单位，正文不被规范化。

剩余四profile共279记录，与十份既有定位中的192记录共同覆盖原471
profile source记录；它们保各r30/r31/r33/r34范围，重叠不加总为当前义务。
本片279中268 literal、9仅revision身份声明变化、2 text_changed：

| 原source | 当前位置/关系 | 不能据此作出的结论 |
|---|---|---|
| G30-S068/069/102、OR31-S075/077/125、OP33-S067/069/119 | R6 start/identity/end metadata；9 identity_revision_change | 不把各原R2/R3/R5完整语义、case或producer/current改标R6 |
| OR31-S053 | member11第378–382行，R3→R6引用改写；原4义务/6case链接保留 | 不能只平移行号或当当前来源/授权已证 |
| OP33-S088 | R6第1522–1532行，原供给route限定既有根，并区分独立初始安装；原19义务/21case链接保留 | 原mapped只属于r33；不把当前route差异、委任或首发证明算通过 |

OR31-S054/S055的重复表头/分隔符精确取当前384/385，不选前面同文表。
R6中40条dependency_open及原供给/Grant/OAD保留依赖仍按[原范围](C2_C3_COMPLETION_PATH.md)
继续处理。source处置mapped、metadata、dependency_open等不等实际predicate
满足；case始终保原未执行要求，本片没有真实来源/并发/运行case结果。

## 原九域正反关系和直接影响

新的联合读取核定原r29九域：2813 source IDs、7549 obligation IDs均唯一，
13479条forward与declared reverse边集合完全一致，无dangling ref。
这只证明原九域这组已声明关系；r30/r31/r33/r34原增量保独立scope，不能
把旧图或文本联合当成当前全部原子义务/全部传递依赖图。

| 原implementation_status | 原行数 | 当前边界 |
|---|---|---|
| definition_gap | 6484 | 规范/编码缺口保持，未因定位实现 |
| reference_only | 134 | 原参考不升级为当前实现 |
| migration_required | 918 | 原版本迁移义务保持 |
| blueprint_blocked | 13 | 原Memory6/Provider3/approval-use4及其当前核定仍待上游恢复 |

由六README改写、两ADR替换等直接source边可定位309个旧义务ID，独立
测试另从原reverse链接导出同一集合。入口库返回完整有序ID集合供逐项
继续；CLI仅打印数量。该集合是直接重审入口，不是完整当前影响闭包，
也不证明其余行无跨owner/适用性/phase影响。当前唯一原子义务总数仍unknown。

## 入口、验证和失败边界

```sh
python3 -I -B tools/source_trace_probe/remaining_map.py
python3 -I -B tools/source_trace_probe/test_remaining_map.py
```

入口固定读取58个比较/定位输入，复用member00纯函数，不运行其它十个CLI，
不读Git、网络、目录发现或未知latest。pin和固定C1 tuple仅限制本工具
输入，不认证publisher/current、不重验完整包接受；普通Python stdlib
不引入新package或SDK。frame数据不允许自选pin、issuer或另一revision。

新增定向测试核精确有序对象集、前中尾非对象、line bounds/type（含bool）、
58同文/53历史边界、声明角色/新增metadata、六README改写、两个profile
改写与重复表行、原关系/反边/状态、固定输入漂移、六false、未知字段/
重复JSON键和往返。正常预期来自原source、C1/CT278及原CSV反向链接，
不把新实现的输出当领域预期。

最小无Git副本只含该入口及base代码、frame数据与58固定输入，恰61文件。
验证此入口与当前输出一致；它不是完整Blueprint或全仓无Git验收。源/
定位/字段漂移、集合漏重乱序、跨frame、虚造逐叶等价或扩大证明均拒绝。
文本coverage、source元数据或CLI exit0均不能关闭C2/C3、发真实OAD或准入运行。

## 尚未完成的当前义务

本片提供完整固定输入的文本定位、原关系保护及直接差异入口。当前逐
原子predicate/字段/适用性/consumer的语义迁移、替换/改写与新增义务的
联合分解、传递依赖/owner恢复、所有C3规范边和C4–C7仍按[原退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)
完成；不由309或7549等旧计数决定剩余工期。r35未获owner决定时不执行
发行/接受/C1改选，已有明确owner且无依赖的工作可继续。

所有六proof flags及五准入false保持；CT267、kernel反证、原供给/信任/
OS资源和真实安装执行停止点保留。当前仅完成新只读工具的定向检查，
未重跑旧矩阵/密码/SDK/VM，也未产生Conformance、Gate或App成熟度结果。
