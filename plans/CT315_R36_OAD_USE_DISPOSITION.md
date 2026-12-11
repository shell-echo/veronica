# CT315 r36 OAD／approval-use 当前处置

## 状态、范围与输入

`accepted / r36-oad-use-disposition`（仅有限C2）。主会话唯一writer，从已合并main独立分支，
execution baseline临时锁于任务上下文；不依赖未合并Provider切片。
权威为[完整accepted r36 C1](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[独立接受预期](contract_foundation/R36_BLUEPRINT_ACCEPTANCE.md)、
[全部增量](contract_foundation/R36_INPUT_DELTA.md) E14–E22，以及完整member01、
member04和有效BP03-002-R2／保留R6及其它适用ADR。

范围为[CT292](CT292_R34_AUTHORIZATION_TRANSACTION.md)原11父，以及
[CT300](CT300_R34_AUTHORIZATION_CORE_DISPOSITION.md)中C-W16–19和全部九项AT-W
直接父的精确并集128父，共139父，保原16列逐值。十三项Core工作逐项迁移，
其余54项Core工作登记保留范围及受影响后继，不宣全Core传递闭包已迁完。
原case、字段、owner/phase、完整OAD内容与所有required输入保持，新补当前
allocation／key／事务及A1–A15路由；原blocked或definition_gap不重标pass。

## 方案、所有权与Non-goals

比较只改四blocked、沿用CT16 staged模型、独立新处置：前两路不能满足
独立治理assignment、所有OAD的共同key、完整原子成员与永久allocation binding，
采用独立处置，复用旧native内容和机械的实际子覆盖。CSV/标准库足够，无新增
框架、服务、密码学协议、锁或依赖。Repository不决定领域owner。

区分Operation Authorization和Approval/Control、Grant WO key、BP01、Lineage、
Audit；同allocation不是global head。无finite approval仍守OAD key／幂等，
不造reservation。grant发行先消费独立assignment，两个空库不双初始化；
claim命名空间不靠payload分流，reservation／consume／release各完整同提交。
原source current排序、unknown恢复、actual dispatch重验与BP04传播分phase。

不改Blueprint／接受记录、C1实质、原32CSV、CT292/300及其它既有处置、机器/
Schema／Fixture／锁／AGENTS；不实现真实issuer／持久事务或运行SDK/服务。
全部C3 open、A1–A15及原case未执行；真实来源/current/合法读、独立信任、
OS/kernel/资源及运行/Gate前置未闭，安装执行关闭。完整C2/C3目标保持。

## 白名单与验证

仅写13 tracked路径：STATUS.md、plans/README.md、本计划；contract_foundation下
R36_OAD_USE_DISPOSITION.md、CT315_REVIEW.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；traceability下
r36_oad_use_disposition.csv、r36_oad_use_work.csv、r36_oad_use_sources.csv、
r36_oad_use_core_inventory.csv。私有证据在.checks/ct315-20261117/。

从原文独立推出正常／边界／拒绝／unknown／replay／phase，再核139父原值、
精确范围与Core67工作完整清单、原五类预期及C3缺项。核新增两处同一A1–A15、
逐段义务、共同key／三类claim、三事务完整成员、原source ordering及恢复边界；
来源原文／行区间、正反关系、CSV往返/唯一/UTF8LF/regular、白名单/实际路径、
本地链接与git diff --check。少量文档损坏拒绝只证明文档检查，非领域测试。
复用未变旧suite证据，不全量重跑。两位未参与设计实现者对精确candidate独立
语义／边界双审，显式default/gpt-6-astra/high/fork_turns=none，只读、不写/联网/
改refs/运行作者代码/再委派；请求配置不证明独立后端元数据。

## 停止、交付、Rollback与剩余

范围/输入实变先更新计划；源/父/规范遗漏、无据owner/key/phase、旧未知冒成功、
必要finding未闭或并发writer时停受影响写入，保可审diff。验证和必要双审闭合后
提交推送/创建PR并核实际远端一致；按最新用户约定由人工亲自最终合并，不启用
自动合并。Rollback用新显式提交，不改共享历史。清明确归属本片且无用途的
可再生临时产物，保必要证据。当前无偏差。

Scenario迁移、Memory/Provider/OAD强制C3、其余Core传递影响、CT309先核Memory/
OAD传递影响并更新输入后恢复297原父、其它808原BP01父与完整退出仍待。

## 定向验证

139父16原列、43工作/107原文来源、Core67清单及原五预期、全部正反关系、
新增两处同一A1–A15及规范行、key/claim/三事务成员核对通过；五文档损坏
全部拒绝。13路径/12新增本地链接目标、CSV往返/UTF8LF/regular/Git检查通过。
仅文档检查，未跑领域代码或旧suite；精确candidate独立语义/边界双审各
P1/P2/P3及blocker/major/minor均0/0/0，无finding。全部C3 open、case未执行，
完整C2/C3与安装执行停止点保持；接受不代表PR已合并或平台Gate通过。
