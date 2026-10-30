# 完整预期绑定读取独立审查

[计划](../CT200_BOUND_MAPPING_READ.md)和[边界记录](BOUND_MAPPING_READ.md)限定审查。
主会话唯一writer；两名未参与设计/实现的reviewer按完整r31原职责和用户目标
先列正常/边界/失败先验，再核精确candidate、原23断言保留/加强及新增反例。

两路按原r31同外部身份不跨产品合并、Lineage owner及独立精确reader/current
要求复核后，必要finding均0：P1/P2/P3与blocker/major/minor各0/0/0。
完整Binding在SQLite事务前冻结/比对，显式context/selector交已有verify_cut；
旧简化调用只在负例中保留，实际调用方迁移完整，没有兼容fallback。

旧接口新要求反例24中1失败先复现，当前及独立28文件源树各28项通过；新5项
与原23断言对应，双源/受限串用、trace空和alias检查有实际行为断言。39保护
输入与受测字节保持，未改schema/锁/原生现场，不把局部读取升为认证或Gate。
same-context换库/预期真实来源等局限有明示；原身份/独立来源/真实认证/current、
存储分配、治理与C3整体仍开放，不能由local-binding-match或Binding对象补齐。
