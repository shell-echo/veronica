# CT314 r36 Provider 原事实与无环配置处置

## 状态、目标与权威输入

`accepted / r36-provider-disposition`。从当前main独立分支，临时execution
baseline锁定在可见任务上下文，主会话唯一writer。完整C2/C3目标不缩减。
消费[完整accepted r36 C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)和
[完整差异](contract_foundation/R36_INPUT_DELTA.md)。主源为member03原Provider
seam及新增187–239、member09配置/激活71–143，完整BP02-004-R2与
BP02R3-001-R2；member01原fact/单writer/本地事务及member09共同规则作支持。
其余有效ADR仍适用，不因未选主源而豁免；Repository不生成领域事实。

## Scope、比较与所有权

比较仅重标三blocked项、沿用CT10/CT40全部旧模型、独立逐父/逐源/工作处置：
前两路不能表达新原fact发行与两配置角色、当前读取及来源认证关系，选第三路，
复用旧组件真实子覆盖而不重跑未变suite，不引入框架或自写Provider服务。
精确旧父由bp02_obligations中M03-U0035/MD-U0610/M09-U0012/U0013/U0014
反边求并，48父；保原16列，另记当前owner/phase、角色适用性、正常/拒绝/
unknown/replay要求、direct/context双向边与具体C3缺项。48只是主源原父集，
不是全Provider/BP02/传递闭包或原子总量。

覆盖三原fact分别identity/key/claim/revision/current/idempotency/publication、
successor比较/重放/冲突、外部issuer/Veronica projection/Lineage独立性、
trust/lawful disclosure/current unknown阻正向、两配置role及逐字段解释、
无环发行/使用顺序和全部P1–P7规范出现。原Ref含义、安装/集成/BP03条件、
activation/Dispatchability/final auth及BP04物理事实/在途对账均分phase保留。
不以工作组或复用label代原源，不提升private对象、投影或Digest为信任。

## 白名单、验证和交付

仅写12个tracked路径：STATUS.md、plans/README.md、本计划；
plans/contract_foundation下R36_PROVIDER_DISPOSITION.md、CT314_REVIEW.md、
ATOMIC_TRACE.md、SOURCE_INPUTS.md、C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；
traceability下r36_provider_disposition.csv、r36_provider_work.csv、r36_provider_sources.csv。
私有必要验证/证据在.checks/ct314-20261117/。不改原32CSV、C1实质、机器/锁、
Blueprint/接受记录、CT313实质或CT309原计划；无其它writer。

先从原文推出正常/边界/拒绝，再核48父原值及所有新增/改写规范、四处P1–P7
出现、逐fact原子成员与逐role字段/阶段、source/parent/work正反direct/context。
核CSV列宽/唯一/往返、UTF8LF/regular、白名单/本地路径、git diff --check。
只做文档检查；不运行未准入领域代码/服务，不把机器未迁移当规范完成。
精确不可变candidate由两位未参与设计/实现者独立语义/边界双审，显式
default/gpt-6-astra/high/fork_turns=none，只读、不执行作者代码、不写/联网/
改refs/再委派；请求配置不等独立运行元数据。必要finding闭合后登记、提交、
推送/PR发布并核本地与实际远端一致；PR按本会话明确授权处理。

## Non-goals、停止、Rollback、偏差和剩余

本片只接受有限C2规范处置与具体C3后继，不实现原fact producer、配置协议/
Adapter、信任服务或持久运行。P1–P7未执行，全部C3缺项保持open，不改标旧
pass或宣全Provider/C2/C3、C4–C7/Gate通过，不用计数证明完整穷尽。
Memory强制C3、OAD/use与Scenario迁移、CT309的Memory/OAD传递重核和独立
输入更新后297原父、其它808原BP01父仍待。独立信任、真实source/current/
合法读、持久事务、OS/kernel/资源硬界及运行/Gate前置未闭，安装执行关闭。
输入漂移、源/父/规范遗漏、无依据角色/owner/key/阶段、越界或finding未闭时
停受影响写入，先更新计划并保可审diff。Rollback用新显式提交，不改共享历史。
按明确清单清本片无用途可再生临时产物，保必要证据。当前无偏差。

## 最终验证和独立结论

48父原16列、110工作/61源、256direct/791context源边及父边双向核对通过；
三fact各五原子成员、两role字段、新增/改写规范及四处同一P1–P7已核，五
文档损坏拒绝和路径/链接/CSV/UTF8LF/Git检查通过。两路精确candidate独立
语义/边界审查各P1/P2/P3及blocker/major/minor均0/0/0，无finding。
仅接受有限C2规范处置，全部C3 open、领域case未执行；完整目标及安装执行
停止点保持。具体交付/后继见[处置](contract_foundation/R36_PROVIDER_DISPOSITION.md)
和[审查](contract_foundation/CT314_REVIEW.md)。当前无偏差。
