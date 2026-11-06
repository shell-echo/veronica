# CT283 Scenario source/current含义的独立Blueprint提案

## 状态、目标与权威输入

`accepted / scenario-source-semantics-proposal`（仅提案交付）。从clean main锁execution
baseline于会话，主会话唯一writer；具体新含义只作待owner决定提案。
完整C2/C3目标保持，不以又一层reported状态或内容wrapper替代真实缺口。

依据根/Blueprint AGENTS、STATUS/plans索引、[C1完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)
及[原退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)。
当前r34 member10明确immutable Scenario owner/输入与执行边界，却未确定
Scenario自身是否有mutable current/replacement/revocation事实；member01
通则不替代具体选择，member11的Environment、Gate/Evidence及member04/06
OAD A/B规则各有专属scope。按完整当前源核定，不从旧CT46模拟journal补权。

[CT279三组owner提案](contract_foundation/OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)
仅作为未接受的draft素材；其原精确r35预览/问题保留，不改字节/默认授权。
CT281/282的实现/验证按未变范围复用，不把“待current reader”文字倒置为
Blueprint已授权的current fact。真实密码/传输方案或服务未部署不一概归架构缺口。

## Scope、比较与拟议结果

比较exact immutable selection、每revision独立可消费性事实、family/global
latest head三路，给出明确选择/取舍及正常/负面/unknown/重放/phase场景。
拟建议exact immutable selection：不新增Scenario自身head/撤销/可用性fact；
由已绑定的不可变设计有效期及全部原owner当前输入、合法读取、Applicability
与实际运行前置分别约束新use。作者不因此取得独立撤销已发行revision能力；
紧急限制仍需原BP03/源/资源/数据及适用Gate/profile治理，不能以改version修权限。
此为待选新决定，未被当前r34隐含承认。

准备可审查英文规范draft、精确插入/替换recipe、未来writer路径和私有完整
r36预览。r36直接从r34自包含构造，整合CT279四个未接受replacement的原样
载荷，另BP05-001-R1→R2，共15成员/60有效ADR/五replacement；55原载荷不变。
不消费r35为base或authority，不改原r35提案；新r36须另有owner明确决定，
对旧r35的回答不能自动批准它。候选发行/正式接受/C1选择是各自后继步骤。
复用既有打包/验收协议与helper算法，只改revision/展示/inherited/replacement
参数及必要的已知负例参数，不引新协议、包、toolchain或自定义parser。

## Non-goals与九路径白名单

不写spec/blueprint发行路径/接受记录，不改r34/C1/32CSV、机器/Schema/loader/
locks/guards/AGENTS或CT279原提案。无真实source/current/SDK/VM/Witness/Gate
执行，不提供安装/执行准入，不新造authority/actor/public Port/通用CAS。

唯一writer只写STATUS.md、plans/README.md、本计划；contract_foundation下
SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md、CT283_REVIEW.md、C2_C3_COMPLETION_PATH.md、
SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md、WITNESS_SCENARIO_CONTENT.md。
私有scratch仅.checks/ct283-20261107/，持续恢复沿用原唯一checkpoint。
reviewer只读取证，不执行作者代码、写入、联网、改refs或递归委派。

## 验证与接受

核三路差异及建议能否满足当前源：无latest/数字revision排序、不可变注册
唯一性、设计expiry非当前授权、普通Scenario读取非OAD A/B、各原owner
current/有效性不合并、历史read/比较与新语义use分离、in-flight不自动改写。
架构case只是规范要求，不记真实领域执行或Conformance通过。

私有两个独立16文件导出：15/60、五替换/55不变、CT279四draft载荷逐字复用；
无Git/旧包/AcceptanceRecord，candidate与相关helper正负内容自检通过，
accepted缺record拒绝；独立ADR/package framing摘要复算及recipe/member一致。
核九白名单、实际路径/链接/UTF8LF、diff/show；精确candidate独立双审关闭
必要finding，提交发布/处理PR并核本地与实际远端；不重跑未变21/20或旧全域。

## 停止、Rollback、偏差与风险

不能表达完整current语义、需扩另owner/公共含义却无计划、与CT279原样载荷
冲突、默认接受新r36/旧r35授权、输入/Scope漂移、必要finding未闭即停受影响部分。
实质Scope/验证变化先改计划；回滚用新显式提交，不重写共享历史。
保留当前C1 r34、三个原owner及本片Scenario语义待决；真实source认证、合法
读取/current、domain定义、C2/C3整体及C4–C7不提升。发布仅交付提案，须拿
具体已审内容供owner决定，不先创建接受记录追认。

## 实际结果

三路比较、英文draft、20新增场景与整合r36精确recipe已完成。两个独立
16文件导出candidate内容通过、accepted缺记录拒绝、独立helper自检通过，
包/五ADR独立framing与精确member/helper recipe一致。15/60、五替换/55
原样、四CT279草稿原样；49架构场景未执行。实质独立双审各0/0/0，
无必要finding；九文档/13新增本地链接、UTF8LF和diff/show通过。仅登记
收尾文字后再核增量与发布实际远端，未预称同步完成。C1仍r34、原r35
决定未答，未改机器行为、不重跑CT281/282有效20/21测试。
