# r36 C2 原父逐行处置盘点

本页沿用 [CT354](../CT354_R36_C2_PARENT_DISPOSITION_INVENTORY.md)的集合定义，并由
CT355 更新为当前目录中的显式逐父处置。它只盘点原父身份和处置行，不是当前原子
义务矩阵或语义迁移证明。领域含义仍来自
[完整 accepted r36](BLUEPRINT_INPUT_SCOPE.md)和[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)。
[C2/C3 原退出条件](CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)保持，C2/C3 仍未完成。

## 集合定义与可复核输入

原父输入为 traceability 下 13 张带 obligation_id 的 *_obligations.csv；各表身份非空、
表内和跨表唯一，共 8,600 行。它们保留各自 r29/r30/r31/r33/r34 范围，不能当 r36
当前原子总数。r36 新增规范、ADR 全载荷、适用性与传递依赖另须逐源核查。

当前统计纳入同目录下带 legacy_obligation_id 或 obligation_id 的 *_disposition.csv，共 32 张：
19 张 r36、13 张早期。CT354 的 19 张、CT355 的 20 张、CT356 的 21 张、CT357 的 22 张、CT358 的
23 张、CT359 的 24 张、CT360 的 25 张、CT361 的 26 张、CT362 的 27 张分别由其计划和记录保留为
历史快照，当前表随着 CT367 新增 bp05 805 个仅早期父逐父处置而更新。所有显式父身份均属于上述原总集；同父在多表出现先去重。
每域的三列互斥并恰好并回其原父集：先取 r36 身份交集，再取早期有而 r36 无，
最后取两者都无。目录名称仅区分材料范围，不替代逐行 source/owner/phase/适用性验证。

“无对应行”仅表示本统计定义未找到此类逐父行，不断言其它 source/work/guard/重定位
材料不存在；“r36 有行”也不代表完整迁移已验收。早期表保留原证据范围，不能自动
重标为当前 r36。集合差不能充当 C3 缺规范的逐项裁决。

[机器可读盘点](traceability/r36_parent_disposition_inventory.csv)逐域列出实际对应表名，
从原表和对应表即可重算，不依赖 Git history、私有生成器或外部记录。

## 原父集合与显式处置行

| 原父表 | 原行数 | r36 有行 | 仅早期有行 | 两者均无行 |
|---|---:|---:|---:|---:|
| [bp00_obligations.csv](traceability/bp00_obligations.csv) | 1093 | 1093 | 0 | 0 |
| [bp01_obligations.csv](traceability/bp01_obligations.csv) | 1105 | 1105 | 0 | 0 |
| [bp02_obligations.csv](traceability/bp02_obligations.csv) | 996 | 996 | 0 | 0 |
| [bp03_core_obligations.csv](traceability/bp03_core_obligations.csv) | 528 | 528 | 0 | 0 |
| [bp03r1_obligations.csv](traceability/bp03r1_obligations.csv) | 579 | 579 | 0 | 0 |
| [bp03r2_obligations.csv](traceability/bp03r2_obligations.csv) | 680 | 680 | 0 | 0 |
| [bp03r3_obligations.csv](traceability/bp03r3_obligations.csv) | 890 | 890 | 0 | 0 |
| [bp04_obligations.csv](traceability/bp04_obligations.csv) | 818 | 818 | 0 | 0 |
| [bp05_obligations.csv](traceability/bp05_obligations.csv) | 860 | 860 | 0 | 0（805 个不在 r36_scenario，源已按 r36 重锚并新建 r36_bp05_remaining_disposition；早期谱系在 3 张 r34 表，witness_design 属 55-scenario） |
| [r30_grant_obligations.csv](traceability/r30_grant_obligations.csv) | 268 | 268 | 0 | 0 |
| [r31_oad_obligations.csv](traceability/r31_oad_obligations.csv) | 379 | 379 | 0 | 0 |
| [r33_provisioning_obligations.csv](traceability/r33_provisioning_obligations.csv) | 190 | 190 | 0 | 0 |
| [r34_installation_obligations.csv](traceability/r34_installation_obligations.csv) | 214 | 214 | 0 | 0 |
| 合计（仅旧父） | 8,600 | 8,600 | 0 | 0 |

数字是当前材料定位结果，不是已完成/还剩的当前原子数，也不允许换算完成百分比。
即使 BP01 的 1,105 个原父全部有 r36 行，其原规范新增与 C3 case 仍须按已声明边界
继续验收；原 c3_status/case_status 本片均不修改。

## 当前后继顺序与完成标准

1. CT355 已建立 BP04 原 818 父的当前 source、owner、phase、consumer、direct/context
   双向关系和 guard catalog。818 行仍全部 `c3_status=open`、`case_status=not_executed`，
   所以该表只完成本片集合定位，不关闭 BP04 C3。
2. CT356 已建立 BP02 余 948 父的当前 source、owner、phase、consumer、direct/context
   双向关系和 guard catalog。948 行仍全部 `c3_status=open`、`case_status=not_executed`，
   所以该表只完成本片集合定位，不关闭 BP02 C3。
3. CT357 已建立 BP00 余 876 父的当前 source、owner、phase、consumer、direct/context
   双向关系和 guard catalog。876 行仍全部 `c3_status=open`、`case_status=not_executed`，
   所以该表只完成本片集合定位，不关闭 BP00 C3；r36 新增 BP00 原子需后继切片登记。
4. CT358 已建立原安装 214 父的当前 source、owner、phase、consumer、direct 关系和 guard catalog。
   214 行仍全部 `c3_status=open`、`case_status=not_executed`，226 case 保持 not_executed；
   该表只完成本片集合定位，不关闭安装 C3。仅早期有行的各域仍按 R36_INPUT_DELTA 继续核。
5. 以上只是原父工作路由；完整 C2 还必须对全部当前 15 成员/60 ADR 原子分解、
   反向覆盖和适用性作独立完整性复核。之后 C3 对全部选中强制缺规范行分别提供
   机器定义、protected-input 验证关系与实际 consumer，不能用测试总数替代。

## 已验证与保持开放

已核当前 13 张原父表与 32 张处置表的唯一身份/总集包含、三集合分区、计数、CSV UTF8/LF/列宽/往返、
所引路径和 whitespace；这只是盘点材料检查，不执行原领域 case。
真实 source/current/独立信任、合法 ordinary read、原子持久/物理事务、资源硬界、
runtime/Gate 和全域 C2/C3 仍未闭。无新增平台事实、authority、实现选择或 Gate 结果。
