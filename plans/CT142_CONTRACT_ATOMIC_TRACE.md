# CT142 BP01 原子基线与 C2 全域源待办

## 状态、授权、输入与责任

`accepted / bp01-atomic-baseline`。所有者授权继续C2及分阶段提交／推送。主会话负责
范围、BP01完整执行／Workspace／恢复原子分解、源审阅、整合与验收。初始三个子问题
对BP00、BP02/BP03、BP04/BP05试填后发现机械拆分无法保证owner／谓词／case正确性；
已全部停写，命令结束，未接受草稿保留scratch，不整合作为原子结果。当前只有主会话
写入交付文件；最终两名未参与修改者独立审查精确候选及最终提交。

根AGENTS、STATUS、plans索引、C1的CONTRACT_DECLARATION／CANDIDATE_DISPOSITION／
BLUEPRINT_INPUT_SCOPE及CONTRACT_CLOSEOUT适用。唯一架构输入为完整accepted
veronica-blueprint-kernel-v1-revision-0029的15规范成员／同包60有效ADR；精确信任见
BLUEPRINT_INPUT_SCOPE。C1的8应用面／21内部路由及零公开target保持，不用旧候选
补造当前意义。执行baseline只在任务上下文临时锁定。

## 实际可达范围与Scope

本片是**C2的BP01完整原子基线**，不是C2全域关闭。源分段有2,813个审阅单位，字段、
条件与用例密度远高于成员／ADR数量。初始全域机械试填的反证包括跨owner误归、否定
句拆断、复合项和通用case不能检验字段；继续堆行不能满足收口板退出条件。已先停止
受影响写入，再收紧为一个可语义复核的完整domain，而非以自动源覆盖替代原子覆盖。

1. 固定全部15成员／60ADR的源单位清单，清晰区分本片BP01处置和其余待人工分解；
   未分解单位保留pending，不以无must关键词或结构分段宣称已覆盖。后继域固定为
   BP00基础→BP02/BP03→BP04/BP05，仍遵守原C2全域退出条件，不新增平台Gate。
2. 人工分解完整member02与10项有效BP01 ADR：WorkOrder／AgentRun 18矩阵行及其全局
   条件、Context／Conversation、Memory阻塞、Workspace pending→allocation→active→
   work→use→merge→completion、撤销／fence、恢复／结果／观察与失败场景。
   一行一项可独立失败的字段绑定／条件／禁止，显式标明输入／参数／记录绑定／
   原子输出／后置消息，不把新record要求为已有；不能一段作为一个atom。
3. 每项记录精确source单位、事实owner、type／字段或predicate、consumer、A/B面、
   适用性、真实旧实现参考或明确gap、正／负／unknown或故障用例意图与后继包。
   ADR与member同义来源可关联同一义务，不能复制writer；未执行case不称fixture/pass。
4. 反向检查全部A01–A08／B00–B20：列出本片关联义务与尚未覆盖的其他domain，不能
   将BP01局部映射说成整个应用面完成。Memory源精确writer不足明确返BP01，阻塞该
   事实规范发行／实现，不能默认Context；独立已明确义务继续。
5. 只接受本片BP01分解交付、完整源待办与反向边界；**C2整体仍in_progress，U2不关闭**。
   若BP01仍有未拆规范／复合项，记录具体剩余并保持本片未接受。C3–C7均未通过。
   全域义务总数未知；任何单位／行／case数都不等于实现完成率。

采用现有纯文本／CSV与标准Git及隔离Python检查；既有CT57/75/76仅有限参考，不能
满足当前全域分解。本片无需引入需求管理服务、依赖、通用框架、内容Manifest或新的
ProjectControl Gate/Evidence schema。源语义归Blueprint，表只组织可派发工作。

## Non-goals

不修改Blueprint／Contract／Application／tools、既有接受包／锁或C1三份实质声明；
不补机器实现，不发行ContractRevision／Manifest／稳定API版本，不运行组件套件／
ConformanceSuite／平台Gate，不启动实际App／物理执行／Q0优化，不保留旧私有格式
运行兼容分支，不以Repository审查代替任何平台授权或成熟度结果。

## 所有权白名单与表契约

主会话唯一writer：STATUS.md、plans/README.md、本计划、
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT142_REVIEW.md，及
plans/contract_foundation/traceability/source_backlog.csv、bp01_sources.csv、
bp01_obligations.csv、surface_review.csv。原子表列契约见ATOMIC_TRACE；增加binding_role显式分辨input_guard／decision_parameter／
record_binding／atomic_output／post_commit_message／behavioral_invariant／case_requirement，
防止把本次生成物反当前置输入。所有CSV为
UTF-8／LF。source unit本地ID只是Repository定位，不是义务或平台identity／authority。
所有实质源位置与未完成状态保存在tracked表，不依赖Git或scratch才能继续当前含义。
临时生成器／未接受草稿／验证日志仅在plans/contract_foundation/.checks/ct142-20261025/。
其余文件不写，旧checks不清理，三个已停写子问题不再修改任何文件。

## 验证与接受

核对真实路径／symlink、UTF-8/LF、链接与source范围、15成员／60ADR完整且有序来源、
BP01 source单位有语义处置、其他源明确pending、atom↔source及consumer／surface反向引用无悬空、单一owner和
适用性／case／缺口明确、现有实现引用真实存在、白名单及git diff/show --check。
原子性与owner语义需人工逐BP01章节／ADR复核，结构计数不能替代。按同源未变范围复用既有r29
及tools证据；另校验当前完整accepted输入和独立无Git导出可消费性，不称新平台Gate。
本片只改文档与追溯表，不重跑约53分钟组件套件。冻结精确candidate独立双审，必要
finding关闭后收口状态并保持实质表不变，审最终精确提交，授权非强推送后实核
HEAD／tracking／FETCH_HEAD／真实远端及ahead/behind；清点自有命令与传输。

## 停止、Rollback、偏差与剩余风险

baseline／输入／共享表契约漂移、越界／共享写入、遗漏规范、复合义务未解释、无源
扩义、混同writer、未知适用性当豁免、虚称代码／fixture／Conformance通过或必要review
未关闭时停受影响部分。Scope／验证变化先修计划；含义缺口返Blueprint owner，不由
表命名补造。回滚用新显式提交／索引切片，不重写共享历史、不清理旧checks。
C3规范输入、C4迁移、C5发行与consumer绑定、C6完整Conformance、C7合法实际Gate和
Application仍开放；本片不承诺原子义务总数或上线日期。偏差为上述范围收紧；首个精确候选又发现绑定模板输入/产物方向系统性错误，已先停止
实质写入并重审：逐bind组按原文分类生命周期，不只改case字词；同时修owner、创建
竞态和fence/live-write缺项。保留全部反证与未接受草稿；当前实施结果见CT142_REVIEW。


本片10路径文档／CSV／source范围和双向引用检查通过；当前／17文件独立无Gitr29
精确接受及工具元数据检查均退出0，未改原输入。两轮集中修正及initial cuts补充已
关闭必要finding，最终修正精确候选两位未参与写入者均接受，各P1/P2/P3=0/0/0；零
写入／网络／组件套件／子委派，全部自有命令结束。主会话亲自核对原源、全部组合与
证据，只接受BP01基线。最终状态收口保持四CSV字节，ATOMIC_TRACE仅更新审查状态
短句，再核精确最终提交与实际Git交付。C2全域/U2仍开放，2,565源单位pending；
6条Memory上游阻塞及C3–C7均不因本片接受消失。
