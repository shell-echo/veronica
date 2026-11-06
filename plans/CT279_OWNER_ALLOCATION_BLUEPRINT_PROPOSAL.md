# CT279 Memory/Provider/approval-use的独立Blueprint提案

## Scope、输入、状态和所有权

accepted / owner-allocation-blueprint-proposal。从main临时锁execution
baseline于任务上下文；主会话唯一writer，先索引再写。用户持续目标授权
推进C2/C3及提交发布/PR处理，不用该授权代替尚未作出的新架构接受决定。

输入为[当前核定](contract_foundation/C2_C3_COMPLETION_PATH.md)、
[C1完整输入](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)、
[r34包外接受预期](contract_foundation/R34_BLUEPRINT_ACCEPTANCE.md)、
[完整accepted r34](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/README.md)，
尤其member00/01、member02 Memory/Context、member03 Provider Ref、member04
approval/OAD/Grant与初始authority allocation、member06独立privacy、member09
配置/激活、member11验收及有效BP01-004/BP02-004/BP03-002/BP02R3-001，
另保BP00-003/007/008接受/打包协议和BP03-001-R6独立Grant边界。
根及Blueprint AGENTS适用于规范草稿；原r29表只定位问题，不定义新含义。

交付[具体提案](contract_foundation/OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)：
方案比较、三个唯一writer/事实与竞争边界、Memory六维、Provider原source/
Lineage与无环配置、approval-use共同OAD事务/key/幂等/失败、英文规范草稿、
架构场景及未来逐文件writer路径。私有完整r35预览只为可审查性与内容
一致性验证，候选身份/完整包Digest在结果中固定；不是规范发行或接受。

## 逐文件白名单与Non-goals

仅9 tracked路径：STATUS.md、plans/README.md、本计划，及
plans/contract_foundation/{OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md,
CT279_REVIEW.md,C2_C3_COMPLETION_PATH.md,ATOMIC_TRACE.md,SOURCE_INPUTS.md,
CONTRACT_CLOSEOUT.md}。自有scratch限.checks/ct279-20261107/；唯一当前
目标恢复入口仍.checks/pr-stack-20261107/CHECKPOINT.md。

不写spec/blueprint/的发行路径、接受记录或新包外预期；不改accepted r34、
C1选择/32CSV/定位JSON/机器/Schema/loader/locks/guards/AGENTS。不选技术栈/
服务/DB/协议/Provider，不创建Kernel类型、公共Port、actor分支、真实身份/
授权或安装执行准入。新规范含义仅作为明确待owner决定的提案。

未来r35沿用15成员/60有效ADR与既有canonicalization，拟原位替换
BP01-004-R1→R2、BP02-004-R1→R2、BP03-002-R1→R2、BP02R3-001-R1→R2，
其余56身份/载荷/相对顺序保持；实际提案如需扩大必须先修本计划。
BP00只对齐事实接口矩阵，不补其它domain含义；BP03 R6/Grant和privacy
原义不修改。候选发行、正式接受、C1改选与下游C2/C3分别为后继阶段。

## 方法比较与验证

比较既有authority内精确分配、新authority/跨owner协议及维持缺口三类
方案；优先复用已有单writer/CAS/immutable revision/幂等/Outbox机制。
不把现有framework或产品能力当Veronica架构来源，不为提案引入依赖。

私有预览从完整r34逐文件构造，所有新增规范须可从tracked提案恢复；
仅在其独占导出中更新新身份、四ADR载荷/声明与包Digest。原helper的
验证算法复用，只改显式revision/两处展示文字/完整inherited/replacement参数和一处
因新replacement target造成的同值负例；不弱化拒绝。私有导出必须仅
16文件、自包含且无Git/旧包/网络，accepted消费缺记录必须拒绝。

核15/60、四replacement/56不变、完整路径、UTF8/LF/本地链接、ADR/包
Digest独立复算、diff/show检查、当前/独立无Git预览与helper相关正负
内容自检。正文架构场景从原要求推导正常/边界/竞争/失败/重放预期，
只验证规范定义完整一致，不把文字/模拟或内容自检记为真实领域执行。
旧完整接受与旧域矩阵按不变输入复用，无SDK/VM/密码/候选二进制/Gate。
精确candidate由两位未参与设计写入者独立复核，按既定显式配置；请求
值与不可见backend runtime metadata分开。实质冻结后收尾登记单独审增量。

## 停止、Rollback、偏差与剩余风险

需改其它authority/Kernel分类/公共承诺、无法给出精确key/无环前置、
输入漂移、规范矛盾或必要finding未闭时停止受影响内容并先更新计划。
提案审查不能解除当前U2、替代owner接受或证明来源/current与物理原子性。
Rollback用新显式提交，不改共享历史。结束自有命令/preview使用后仅清
明确无用途可再生物，保审查必要完整预览及证据，不清共享缓存/旧大制品。

后继必须拿具体已审提案/精确预览供owner决定，不能先自行发行accepted
记录再请求追认；明确接口的C2/C3其它部分仍可按其独立计划推进。
偏差及剩余未知在结果中如实记录，目标不缩小为本片提案交付。

## 结果与审查

三组具体选择、英文草稿/29架构场景、现有协议/未来16路径与canonical
15成员顺序已交付；29项均not_executed。私有完整r35预览的15/60、四
原位替换/56原payload不变、helper六组明确修改与提案/实际member一致。
预览及独立无Git/旧包两导出均candidate exit0，均缺接受记录拒绝accepted
消费；独立frame摘要一致，无Githelper内容正负自检exit0。未运行真实
source、并发事务、SDK/VM/密码或Gate；旧接受/域证据按未变输入复用。

9文档/原14新链接、UTF8/LF/diff/show检查通过，实质独立双审各P1/P2/P3
=0/0/0，无必要finding，见[审查](contract_foundation/CT279_REVIEW.md)。追加
有限诊断确认planned subject/expected-absence允许normal本地初发，不被
运行activation反向要求；逐动作独立授权/适用性仍归C3，不推N/A。

初构造清单漏列仅当前身份变更成员已补齐；初负例harness误要求missing
一词而实际正确拒绝是cannot-resolve/no-such-file，已修断言。随后自查补
Grant精确allocation绑定及Memory不可扩scope后重建当前预览并验证，均为
交付前调试，无Scope偏差或交付后返修。本片最终仅登记五页结果/审查，
规范草稿/case/recipe和两预览字节保持；两新增登记链接另核，共16。

accepted只指Repository提案交付；新Blueprint未发行/接受，C1仍r34，
C2/C3持续目标仍active。依BP00-008-R4§8/9，下一步以精确已审提案与
preview供owner另作发行/接受/C1改选决定，不自行创建接受记录追认。
