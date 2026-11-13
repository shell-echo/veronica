# CT310 r36 独立 Blueprint 候选发行

## 状态、授权与输入

`accepted / r36-blueprint-candidate`。owner明确批准已审四项方向并进入独立
候选发行、接受及C1改选流程。Root唯一writer，从实际main锁定临时execution
baseline于会话。CT309仅保留planned计划草稿；本片不消费未合并CT301–308。

依据根及[Blueprint规则](../spec/blueprint/AGENTS.md)、完整accepted r34的
BP00-003-R2/007-R2/008-R4，尤其§8/9；已完成实质双审各0/0/0的
[owner分配提案](contract_foundation/OWNER_ALLOCATION_BLUEPRINT_PROPOSAL.md)与
[Scenario提案](contract_foundation/SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)是本次
owner明确批准的精确发行素材，而非从低层代码补定义。r35不发行、不作为base。

## Scope与精确发行

独立发行`veronica-blueprint-kernel-v1-revision-0036`，预期Blueprint Digest为
`sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0`。
完整15规范成员/60有效ADR；原位五替换BP01-004、BP02-004、BP03-002、
BP02R3-001、BP05-001各R1→R2，55身份/载荷/Digest/相对顺序保持。
四个owner分配R2及BP05 R2的精确摘要均见上述tracked提案，不可自选改绑。

复用既有standalone metadata/c14n、ADR c14n及接受协议，不新造parser或
引入package。原目录留存的私有preview只作传输缓存；须先在本仓库私有
位置核对tracked recipe、精确Digest与当前r34关系，才复制为同字节候选。
缓存不能成为唯一架构输入或唯一续办依据。49架构case均not_executed。

## 所有权与白名单

唯一写入22路径：STATUS.md、plans/README.md、CT309_R34_EXECUTION_DISPOSITION.md、
本计划（后两者均在plans/），以及plans/contract_foundation下
R36_BLUEPRINT_ISSUANCE.md、CT310_REVIEW.md；另新目录
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/`内精确16路径：

1. 00_ARCHITECTURE_BASELINE.md
2. 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
3. 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
4. 03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
5. 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
6. 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
7. 06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
8. 07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
9. 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
10. 09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
11. 10_KERNEL_WITNESS_AND_EVALUATION.md
12. 11_ARCHITECTURE_ACCEPTANCE.md
13. 12_EXTENSION_AND_KERNEL_FREEZE.md
14. DECISIONS.md
15. README.md
16. verify_revision.py（nonmember）

私有证据仅plans/contract_foundation/.checks/ct310-20261113/。不改旧目录，
不改既有r34/接受记录/C1/机器输入/原表/AGENTS；不建真实服务/安装或执行。
接受预期/record由下一独立计划逐阶段处理，不以candidate通过冒充accepted。

## 验证与双审

从tracked规范recipe核对内容、15/60、五替换/55不变、五ADR及包framing摘要，
helper仅批准的revision/两处展示/inherited/replacements/负例参数变化。
允许系统Python在独占检查目录执行既有内容helper与静态检查，不允许运行
SDK/VM/新外部代码或领域case。当前候选与仅16文件无Git/旧包导出均核
candidate、缺record拒绝accepted，独立导出运行既有helper正负自检；旧领域
suite按未变范围复用。核22路径、UTF8/LF/本地链接、diff/show。

冻结精确candidate提交，未参与实现者独立双审：显式default/gpt-6-astra/high、
fork_turns=none，只读取证分析，不写文件、不运行作者代码、不联网、不建
子代理。区分请求配置与不可见独立后端元数据。必要finding未闭不推进。
通过后登记结果、提交推送、核实际远端、创建attach PR；最终人工合并。

## 停止、Rollback、偏差与剩余风险

精确候选/recipe/摘要不一致、输入漂移、未批准含义、路径变化、必要finding
或状态不可证明即停受影响步骤。不得原位修复已发行身份；按BP00另立合法
后继。回滚以新显式提交或授权选择不可变旧输入，不重写共享历史。

架构/C1正式接受状态仍r34；方向批准和候选发行不等正式接受、全域C2/C3、
原source/current/独立认证、物理原子性、运行或Gate通过。kernel版本不一致、
OS隔离/资源硬界及真实供给停点保持，安装执行关闭。当前无范围偏差。

## 实际结果

从本仓库源重新构造与原已审缓存16文件逐字相同。包/五ADR独立framing
相符、55载荷保持，current/无Git内容检查及缺record拒绝、导出正负自检
通过；22路径/1,032本地链接/编码/diff/show通过。精确实质双审各0/0/0，
49架构case未执行。当前仅候选交付接受，后继正式接受由独立计划处理。
