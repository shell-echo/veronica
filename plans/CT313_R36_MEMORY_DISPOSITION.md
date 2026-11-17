# CT313 r36 Memory 原父与新增 allocation 的 C2 处置

## 状态、目标与适用权威输入

`accepted / r36-memory-disposition`。完整C2/C3目标不缩减。本片从实际main
独立分支，主会话唯一writer；execution baseline临时锁定于可见任务上下文。
采用[完整accepted r36 C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)及
[完整差异](contract_foundation/R36_INPUT_DELTA.md)，不修改已发行包或接受记录。
直接读member02的原Memory段及新增85–144、完整BP01-004-R2；member01原
writer/key/事务与member06原Privacy/Handling职责作为必要支持。其余有效ADR
仍适用，未选为本片主源不免其义务；Git、计划、框架不产生领域权威。

## Scope、所有权及方案比较

比较只改六条旧owner标记、复用Context发行模型、独立逐父/逐源/工作三表：
前两路不足以表达两个概念的六维与新key/原子成员及真实来源缺项，选第三路。
复用原CSV/CT312比较及CT94等已证子范围，不自建通用机制或重复跑旧suite。
本片是C2规范处置及明确C3后继，不实现Memory服务或新机器协议。

原父集合从bp01_obligations的M02-U0018/MD-U0476反边独立求并集，15父
O-01-0103..0117。保完整原16列及原来源/预期；当前父逐项区分direct/context。
覆盖r36两个Memory概念的六维、新record/cut独立key和本地原子成员、
create absence/successor CAS/target-only merge、idempotency/publication、
索引投影、不可变lineage、合法import、每次原source/BP03/current重验和M1–M7。
原member06及其它BP01父不因未进本片而免除；15不是全部Memory父或原子总数。
工作分组不是新Contract类型/closed enum；每组保正常/拒绝/unknown/replay/phase
预期及全部直接/支持来源、parent双向边、当前真实子覆盖/剩余与原owner。

## 白名单及交付

只写12个tracked路径：STATUS.md、plans/README.md、本计划；
plans/contract_foundation下R36_MEMORY_DISPOSITION.md、CT313_REVIEW.md、
ATOMIC_TRACE.md、SOURCE_INPUTS.md、C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；
traceability下r36_memory_disposition.csv、r36_memory_work.csv、r36_memory_sources.csv。
私有必要检查在.checks/ct313-20261117/。其它只读，无其它writer；不改AGENTS、
原32CSV、C1三实质、机器/锁、Blueprint、接受预期或CT309原输入计划。

## 验证、独立双审及发布

先从原源/需求推导场景，再逐父/逐规范源核处置。核原15集合/16列、源原文
与当前位置、所有新增Memory规范非空行/完整R2新增重复源、工作/父/源双向边，
每概念六维、事务成员和原predicate角色/phase。支持源不机械变所有父的direct。
标准CSV列宽/唯一/往返、UTF8LF/regular、实际12路径、本地链接及git diff --check。
复用CT312完整15/60选择/接受和CT94等旧组件证据，不执行作者未审领域代码，
所有领域case保持not_executed，C3缺规范不靠计数或关键词检查宣告关闭。
精确candidate由两位未参与设计实现者独立语义/边界双审：显式default/
gpt-6-astra/high、fork_turns=none，只读取证、不写、不执行作者代码、不联网
改refs、不递归。请求配置与不可见后端元数据区分。必要finding关闭后登记、
提交推送、创建/附加PR、核本地/实际远端一致；本会话由agent按用户授权处理PR。

## Non-goals、停止条件、Rollback、偏差与剩余

不将旧六条blocked原地重标，不宣全Memory/C2/C3、C4–C7或真实域场景通过。
不核准新概念/跨产品访问，不把原source或BP03事实转给Context；不装包、不
执行真实SDK/VM/服务或修改运行准入。Provider/OAD/Scenario迁移及CT309的
297原父和另808父仍待，恢复前核Memory/OAD传递影响并独立更新计划输入。
独立信任、真实source/current/合法读、持久原子性、OS/kernel/资源硬界及运行/
平台Gate前置未闭，安装执行关闭。
输入漂移、无依据owner/key/phase、遗漏必要源/父/规范、越白名单、必要finding
未闭或旧证据升格时停止，先更新计划；保可审diff。Rollback用新显式提交，
不改共享历史或不可变身份。收尾按本任务明确清单清可再生scratch，保必要证据。
当前无偏差；Repository验证不签发source信任、Conformance或平台Gate。

## 最终验证与交付

15父原16列、50工作/48精确源、149direct/415context源边及原父双向边核对通过；
新增规范/ADR重复源、六维、七case、四文档损坏拒绝、12路径与本地链接检查通过。
两路精确候选独立审查各P1/P2/P3与blocker/major/minor均0/0/0，无finding。
只接受本片有限C2规范处置，所有C3仍open、领域case未执行；当前状态和后继
见[处置](contract_foundation/R36_MEMORY_DISPOSITION.md)及[审查](contract_foundation/CT313_REVIEW.md)。
无偏差，完整C2/C3和原安装执行停止点保持。
