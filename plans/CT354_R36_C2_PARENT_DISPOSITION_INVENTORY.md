# CT354 r36 C2 parent disposition inventory

`accepted有限盘点`。范围为当前 tracked 追溯材料的集合核对，用于确定完整 C2 的后继工作，
不再从局部 C3 suite 或切片数量推断全域进展。

## Scope and ownership

主会话唯一 writer。白名单：本计划、plans/README.md、STATUS.md、
plans/contract_foundation/C2_C3_COMPLETION_PATH.md、
plans/contract_foundation/R36_C2_PARENT_DISPOSITION_INVENTORY.md、
plans/contract_foundation/traceability/r36_parent_disposition_inventory.csv。
原父/处置/source 表、Contract、Blueprint 和已有审查记录只读。

## Authoritative inputs

领域唯一输入为 BLUEPRINT_INPUT_SCOPE.md 选择的完整 accepted r36 和
R36_BLUEPRINT_ACCEPTANCE.md。Repository 完成标准为 CONTRACT_CLOSEOUT.md 的
C2/C3 原退出条件，ATOMIC_TRACE.md、R36_INPUT_DELTA.md、C2_C3_COMPLETION_PATH.md
与现有 traceability 原父/处置表只提供其已声明范围的追溯材料。

## Non-goals

不重新定义原义务、owner、source/current、适用性、真实 case 或平台事实。
统计原父不等穷尽 r36 新规范；文件名称/字段命中不证明语义已迁移。无对应显式
逐父行不代表完全没有其它追溯材料；早期表也不能自动改名为 r36。
不改原 32 表、不标 C2/C3 complete，不处理 C4–C7 或真实运行。

## Verification

读取原父表的 obligation_id 与逐父表的 legacy_obligation_id/obligation_id，
核唯一、非空、集合包含和原父总集；先按文件范围分 r36 与早期，再按同一原父去重。
每个原父恰归 r36显式行、仅早期显式行、两者均无显式行三类，逐域和总计相等；
所有引用路径存在，CSV UTF8/LF/列宽/往返一致，git diff --check 与实际写入白名单核对。
独立 review 核统计定义和据此提出的后继工作，不以数量声称语义完成。

## Stop conditions, rollback and remaining risk

原表重复身份、引用不完整或语义范围无法判断时停止相应结论；保留差异和未知。
只增加当前盘点，回滚用新显式 Commit，不改写原历史。无新设施、依赖、外部副作用。
剩余为完整当前源逐原子/双向/适用性与传递依赖复核、全部强制 C3 验证关系；
真实 source/current/合法读取/物理事务/runtime/Gate 继续未闭。

## Acceptance

13 张原父表、19 张处置表及三互斥集合独立重算一致，8600/1347/4397/2856
只按本片统计定义成立。精确文档 candidate 独立 review P1/P2/P3=0/0/0，路径、
UTF8/LF、CSV 往返、白名单与 whitespace 检查通过；不执行或提升领域 case。
