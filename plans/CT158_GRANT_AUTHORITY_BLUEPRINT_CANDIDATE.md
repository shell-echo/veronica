# CT158 两级 Grant 归属与来源的 Blueprint 候选

## 状态、输入与所有权

`accepted / grant-authority-candidate-delivered`。所有者已授权本片核定来源、必要时
交付独立Blueprint澄清候选，验证、独立双审、提交推送及同源核对；不含正式接受。
主会话唯一writer，两名reviewer只读且不再委派，沿用已确认同preset观测限制。
开始时branch/HEAD/三棵树、CT157状态已核，tracked/index净，仅原checks；execution
baseline锁于可见任务上下文，不将Git或候选review当架构输入/接受。

根AGENTS→STATUS→plans索引/本计划→spec/blueprint/AGENTS→C1 CONTRACT_DECLARATION/
BLUEPRINT_INPUT_SCOPE、SOURCE_INPUTS、CONTRACT_CLOSEOUT、ATOMIC_TRACE及其中
O-03C-0394/0395。架构输入是完整accepted r29十五成员/六十ADR及独立接受绑定；
直接核member00身份/计划target、01唯一writer/事务、02 create/spawn/handoff、04
减权链/商业current/Approval/Credential及ADR-BP03-001-R1，11验收义务与BP00-008-R4
standalone/replacement规则。C2仅定位未决，不据其选择架构owner。旧代码非权威素材。

## 实际缺口与范围

r29只明确OAD唯一BP03 issuer，没有为WorkOrderCapabilityGrant/AgentRunCapabilityGrant
唯一定位producer、grant current键与计划target首发时态；C2两行仍pending。不能把
CT157候选Header恢复为已定issuer。member02 create/spawn在BP01创建前就要Grant引用，
仅在已存在WO/Run后发行会循环。当前实际可达结果是**完整自包含r30候选**，不是
r29来源映射已关闭或真实producer已实现。

拟将两级Grant明确分配既有BP03 Authorization Authority；以完整适用产品lineage/
WorkOrder身份和grant domain定BP03自身key，分别保WO及每Run独立current slot，
不并入BP01执行key，不用全局head覆盖兄弟。原商业issuer-current、BP01当前树和
其他owner源独立验证。计划身份可在创建前绑定，Grant不证明对象已存在；BP01
只在原create/spawn事务复核/引用，不写BP03事实。先后、孤儿、撤销、重放与失败
边界须在候选明确；不得用Grant分配顺便解决Approval-use/Credential等归属。

## 交付与不变量

新目录spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/，十五
canonical成员与一个非成员verify_revision.py，**不含ACCEPTANCE_RECORD**。完整复制
当前含义后仅调整当前revision身份陈述和两Grant相关规范；59个不涉及的有效ADR
payload身份/Digest/顺序不变，BP03-001-R1原位替换为BP03-001-R2。local inherited60、
effective60、恰一显式replacement及全部有效payload自包含；不读r29/Git作r30验证源。
README唯一入口，重算ADR与包Digest，所有规范文字英文，无生命周期状态字段。

member01明确每type唯一issuer/事务；member04定义versioned身份/唯一claim、planned/
existing target绑定、源与current/单向收缩、首发expected-absence/后继CAS、幂等及
durable intent；member02明确create/root与spawn输入时序、父级OAD不依赖未来子Grant。
member11/新ADR列具名正负验收场景；无新Kernel分类、Gate、事实authority名称、
schema/服务/数据库/框架/网络协议或生产能力。拟选的是现有logical authority，不是
r29已定事实。compare既有BP03、BP01和新增Grant authority，取舍记录在独立审计页。

Grant preissue不自动创建、激活、spawn/handoff或授权effect；unknown目标/创建结果
不当成功，失败/竞争后的原Grant仅历史/孤儿知识，须当前source与精确实际绑定才
可消费。父级/商业撤销、失效/过期/缺源即时阻受影响新消费，不把同字节/子head未动
当许可。外部源与BP01/BP03没有隐藏共同事务；current read cut不是跨owner提交时态
证明或物理fence，不可证明边界即停。原r29/接受记录、全部Contract/tool锁不改，
原59文件/STATUS CT139 tail保持。r30正式接受与Contract输入选择/实现由后继独立片。

## 方案、白名单与验证

复用现有standalone c14n-v2、ADR c14n-v2和Python标准库SHA-256/path验证；不加依赖。
r29 helper硬编码58/60与空replacement，需本片独立r30 helper支持60/60一显式原位替换，
而非改r29或创建通用新ProjectControl Gate。无Git导出只含r30，缺任何旧包仍能校验。

二十四路径：STATUS.md、plans/README.md、本计划、docs/README.md；
plans/contract_foundation/下CT158_REVIEW.md、GRANT_AUTHORITY.md、SOURCE_INPUTS.md、
CONTRACT_CLOSEOUT.md；新r30目录下00–12共十三份同名编号成员、DECISIONS.md、README.md、
verify_revision.py。Root README/AGENTS、r29及更早包、C1三文件/二十CSV、Contract全部
实现/输入锁、Application均不写。scratch仅plans/contract_foundation/.checks/ct158-20261026/。

核所有实际改动/原始依据、路径/UTF-8/LF/链接/无symlink、git diff/show --check。
重算十五canonical成员/六十有效ADR与一replacement；当前和独立无Git candidate
integrity、自测试及r30专属替换/身份/路径/坏Digest/缺旧新混合/重复/循环等反例。
修改nonmember不改变包Digest；无接受record时accepted消费必须失败，不能自选信任。
完整accepted r29外部信任元组验证和59保留文件/所有Contract及tools无diff检查。
领域正负场景为具名架构验收要求，逐项检查一致性，不冒称执行Grant/平台Conformance。
不因文档候选重跑旧178或53分钟组件。精确实质candidate独立双审后冻结r30/审计页/
索引，仅六状态Markdown收口并双审最终提交；非强推送，核HEAD/tracking/FETCH_HEAD/
实际remote和ahead/behind0/0，结束自有命令/SSH。

## 停止、Rollback、偏差与风险

需改变两Grant外权威、根/子前提仍循环、跨owner原子假设、old identity重绑、payload
漂移无新ADR、提前正式接受/改Contract锁、越界writer/输入漂移或必要finding未闭即
停受影响写入；Scope/输入/验证实变先改计划。默认最多两轮集中返修，仍有必要
finding保现场等所有者决定。Rollback用新显式提交/独立片，不改共享历史。

本片候选交付可被Repository接受，但r30仍未正式接受；真实actor/Grant source/current/
Grant收缩、C3全闭包、Approval-use owner/key、Credential与Memory/Provider其他缺口
保持。新候选不能被下游静默消费或提升Gate/应用/生产成熟度。无实现偏差；必要验证/实质审查已闭合，
最终状态复核与实际Git同步分别核对。

## 本次验证记录

当前目录与仅含r30的独立无Git副本：candidate integrity和完整self-test均exit0，
缺ACCEPTANCE_RECORD的require-accepted均按预期exit1。十五成员/六十有效ADR、一
显式原位替换及新增替换反例通过；修改非成员helper不改变包Digest。59份未替换ADR
payload逐字节保持。前后完整accepted r29及admitted工具字节核验通过，24路径、
UTF-8/LF/链接/非symlink、59保留输入、历史tail及diff检查通过。未运行Grant领域
场景、旧组件全量或平台Conformance；新case只是架构验收要求。精确实质提交独立双审均接受，P1/P2/P3各0/0/0；
未发生集中返修。

## 接受范围、冻结与剩余计划

Repository只接受本片候选交付。权威/架构与语义/包及验证器两名独立reviewer均对
同一精确实质提交接受、finding各0/0/0，均只读且命令已结束。主会话复核输入、
全部范围及原create/spawn调用语义，冻结十六候选文件、审计页与文档索引共十八
产物；其后仅六状态Markdown记录接受范围，并接受最终精确提交复核。包及相关
输入未变，沿用本次当前/无Git验证，不重跑未受影响的组件。

后继先核r30正式接受条件并建立独立生命周期计划，取得适用授权后形成独立接受
绑定；此前不生成ACCEPTANCE_RECORD或包外trusted tuple，不迁移Contract锁。其后
再独立完成Contract完整输入选择、两Grant producer/source/current的机器编码及
实际消费。真实actor/商业issuer-current/创建与撤销竞态、Approval-use原子owner/
key、Credential、其他C3来源及C2/U2/C3整体仍未证，不据包检查或双审提升成熟度。
授权提交推送在必要最终审查及本地验收通过后执行，actual remote一致性单独核验。
