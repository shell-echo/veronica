# member01 r34差异与既有profile覆盖的有限定位

原r29 member01的162单位已逐项定位到C1所选r34：160逐字相同、1个revision
声明变化、1个Operation Authorization事实行改写。另把r30/r31/r33/r34
表中该成员全部19条既有记录定位到当前源，保留原版本/ID、叶、case和
处置状态。见[映射](bp00-member01-r34-reanchor.json)、[计划](../CT269_BP00_MEMBER01_SOURCE_REANCHOR.md)、
[校验入口](../../tools/source_trace_probe/README.md)及[审查](CT269_REVIEW.md)。

## 差异和已有覆盖

| 当前r34位置 | 实际差异 | 复用范围及仍未证 |
|---|---|---|
| 7 | standalone revision身份由r29改为r34 | 显式identity change，不重标旧接受或领域义务 |
| 26 | Authorization由一般决策行改为BP03 OAD/trust/read/own-current；r33又补original provisioning qualifier | M01-U0017及G30-S005/OR31-S002明确changed，不能称逐字相同；OP33-S002与当前文字相同仅其原供给profile范围，不等全行语义覆盖 |
| 27 | 新增WO/Run capability grants事实行 | G30-S006既有Grant逐叶关联，不把独立BP03 key与BP01执行key合并 |
| 64–70 | OAD source-read职责 | OR31-S003原有限读取profile；Lineage认证reader、原owner认证事实/披露，Handling不代另一owner输入 |
| 74–83 | Grant writer exclusion | G30-S008，BP03独占Grant事实/各Run slot，BP01独占创建；未给approval-use另选writer/key |
| 138 | 初始安装归属标题 | IN34-S029仅metadata，不充当规范义务 |
| 140–148 | 初始安装归属正文 | IN34-S002已有安装叶/case；Lineage、BP03各写本地结果/own current，Audit单独append，custody只供委任和claim，staging/closure/eligibility分开 |

IN34-S025/026/027仍dependency_open；r30的8条、r31的3条、r33的3条及
r34的5条分别保原profile。接口记录即使文字相同，也不能从一个profile
推整行所有事务已重基线。五新增区域的明确链接只提供现有追溯导航，
不复制CT161/183/209/215，也不新增一套叶、owner或case。

## 来源选择与检查边界

当前tuple独立沿[完整C1输入](BLUEPRINT_INPUT_SCOPE.md)和
[包外预期](R34_BLUEPRINT_ACCEPTANCE.md)，而非从待查JSON反选。原r29及
r30/31/33成员只解释其旧表定位，不贡献当前r34接受、信任或base。
十个固定文本输入pin防止原成员/表漂移后静默复用；pin是Repository范围
保护，不能认证publisher、当前撤销或完整包接受，五tuple匹配不重验C1。

复用CT268已审只读基础函数和stdlib，member01入口独立，只读取固定本地
文件，无网络/写入/动态原包helper/Git查询，不做通用Markdown或平台codec。
每个旧unit精确保旧区间/section/叶关联，当前区间无重叠、有序并覆盖非空
原文；重复表符号受section/顺序约束，不能全局加offset或模糊匹配。
单一改写行与新增区域显式区分；对r31授权行也保其r33后续qualification
差异，不能借关联到新文本宣称旧profile语义已自动迁移。

16个校验器方法通过，覆盖正常、缺项/重复/前中尾非对象、同长度替换、
版本/身份/changed关系、重复符号错位、bool/float/越界、原叶/处置漂移、
新增段漏项或scope升格、输入漂移、重复JSON键及往返。测试验证校验器
真实拒绝，不是原领域case或真实认证。实际CLI与13文件最小无Git树结果一致，11路径/15新增本地链接/
UTF8-LF和diff检查通过；不称完整包或全项目无Git验收。独立实质双审各0/0/0，无必要finding，
旧CT268及其它未受影响证据直接复用。本片只接受有限定位交付，
未证明边界不由发布或Repository审查解除。

全部语义迁移、domain case执行、source/current认证、安装执行准入与
C2/C3关闭标志保持false。原32表/机器/Schema/loader/锁/Blueprint/CT268
实现均不改；C2/U2原owner退出、其它成员/ADR和完整语义覆盖仍开放。
CT267认证停止点、kernel反证及五false保持，未执行候选/密码/SDK/VM，
未调查新工具或重哈旧大制品。有限定位交付不等平台成熟度。
