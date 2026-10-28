# CT159 r30 Blueprint 正式接受

## 状态、授权与输入

`accepted / r30-blueprint-acceptance-closed`。所有者在明确建议“独立核定并正式接受r30，
再推进Contract输入选择与实现”后授权继续；本片完成必要的独立身份发行/路径激活、正式接受、验证、独立双审、
提交推送及远端一致性核对，不迁移Contract输入或实现Grant。主会话唯一writer，两名
原reviewer只读、不再委派，沿用已确认的同preset观测边界。branch/HEAD/三棵树已核，
tracked/index净、只有原checks；执行baseline临时锁于可见任务上下文。

按根AGENTS、STATUS、plans索引/本计划、spec/blueprint/AGENTS顺序；直接权威输入为
r30完整十五canonical成员/六十有效ADR、member00/README和ADR-BP00-008-R4接受与
包外信任规则、member01/02/04/11及BP03-001-R2的Grant边界。CT158计划/审计只作
候选交付与范围证据，不提供接受authority。C1 CONTRACT_DECLARATION、BLUEPRINT_INPUT_SCOPE
及SOURCE_INPUTS/CLOSEOUT只定位当前r29 Contract锁与未决项；不得用其反向定义r30。

## Scope、Non-goals 与可达范围

保持已交付r30十六文件（十五规范成员加非成员helper）逐字节不变，以独立revision-
scoped非规范ACCEPTANCE_RECORD绑定精确revision/Blueprint Digest与完整有序六十ADR。
先从明确选中的候选形成原稿，主会话按所有者委托独立固定包外预期authority/record
identity/record Digest于STATUS。精确双审零必要finding后，按R4第8项先单独发行
已审身份并激活精确路径，再依第9项另行发行接受原稿；两动作不互相代替。消费显式
提供这组预期值，不从待信任记录读取或自选trust；记录不进入Blueprint Digest。
这不是密码学签名、独立发行者认证或真实来源current证明。

R4身份发行与路径激活单独采用以下精确预案：BlueprintRevision是
`veronica-blueprint-kernel-v1-revision-0030`，唯一新DecisionRevision是
`ADR-BP03-001-R2`；不发行新protocol，不重新发行另59个已有有效DecisionRevision。
有序canonical成员、内容Digest与ADR有效序列严格采用该r30 README/DECISIONS的
已审声明。package路径固定为spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/。
激活的完整16路径是该prefix下以下精确文件（编号范围不隐含额外文件）：

- 00_ARCHITECTURE_BASELINE.md
- 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
- 02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
- 03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
- 04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
- 05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
- 06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
- 07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
- 08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
- 09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
- 10_KERNEL_WITNESS_AND_EVALUATION.md
- 11_ARCHITECTURE_ACCEPTANCE.md
- 12_EXTENSION_AND_KERNEL_FREEZE.md
- DECISIONS.md
- README.md
- verify_revision.py（非canonical helper）

本次用户对明确正式接受后继的授权作为Repository owner委托，主会话在双审后
显式记录该独立发行/激活动作；不从review/校验结果自动推导authority，不追认CT158
已经完成它。原16文件不再写入；以上激活集合不是扩大文件写白名单。之后以另外
的非规范ACCEPTANCE_RECORD履行接受绑定。任一身份/字节/协议/路径改变即停并返回
新提案，不凭“修复”重绑已发行身份。

正式接受后，STATUS选择r30供新后继架构工作显式消费；README导航与当前工作板分别
说明新架构选择和现有Contract的r29输入。r29及更早接受不撤销；禁止自动升级、fallback
或别名重标。C1三页/二十CSV、全部Contract/tool字节与锁保持；后继须独立完成完整
r30输入选择及所有义务/依赖迁移证明，之后才实施Grant来源/current编码与消费。

本片不改canonical/ADR/helper、不增协议、依赖、schema、服务、数据库或自定义校验器；
不修Approval-use/Credential/Memory/Provider、不执行Grant领域竞态或关闭C2/U2/C3、
不声称Conformance/Gate/Application/生产成熟度。比较既有standalone接受协议与新签名/
registry机制：既有c14n-v1记录和包外显式tuple已满足本片有限Repository委托接受，
新增机制没有当前需求与信任设施，不采用；复用Python标准库和原helper，不引依赖。

## 路径与唯一写入边界

九路径：STATUS.md、README.md、plans/README.md、本计划
plans/CT159_R30_BLUEPRINT_ACCEPTANCE.md；plans/contract_foundation/下CT159_REVIEW.md、
GRANT_AUTHORITY.md、SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；以及
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0030/ACCEPTANCE_RECORD。
不写AGENTS、docs索引、任何旧计划、r30原十六文件或其他Blueprint/Contract/Application。
scratch仅plans/contract_foundation/.checks/ct159-20261026/；既有checks不清理。
STATUS除当前选择节、顶部本片与CT158交付时态外，历史段保持；不能继续冻结本片
明确授权替换的旧架构选择节。审查者不写任何共享产物，主会话汇总实际结果。

## 验证、审查和停止条件

核全部九路径、UTF-8/LF/链接/无symlink、git diff/show --check；75保留文件包括r30
十六原件、完整r29十七文件、C1/来源CSV及受测Contract/tool输入，另核所有Contract/
tools相对baseline无diff。记录67行严格字段/六十ADR/包与record Digest重算；当前及
仅r30十七文件、无Git/旧包导出分别实际require-accepted通过。包Digest保持，接受
record非成员。完整accepted r29在当前仍验证，原Contract显式锁与admitted工具前后核。

接受负例覆盖缺失/不完整/错误包外tuple、wrong authority/record id/record Digest、
缺record、wrong revision/包Digest/decision、ADR缺失/重复/额外/错Digest/重排/旧R1
混用、record自声明Digest或内容被改、旧record套新包、symlink/非LF、候选模式误用。
结构攻击重算record Digest并供显式transient预期，避免仅靠外层checksum遮盖结构；
分别记录实际原因与exit，fixtures仅scratch不改原包。复用CT158对未改candidate的
完整self-test及身份/路径/replacement证据，不把其无record拒绝结论用于已接受状态，
也不重跑未受影响旧组件。架构具名case仍是要求，不声称运行真实Grant场景。

精确身份/路径提案与包外预期信任先提交双审；零必要finding后单独记录身份发行/
路径激活，再发行实际接受记录并核当前/无Git正负
例，收口实际状态、偏差/风险，提交精确最终candidate并双审。最终组合与已测快照
一致才推送当前origin同分支（非force），核HEAD/tracking/FETCH_HEAD/实际remote与
0/0。所有自有进程/SSH结束。默认最多两轮集中返修，重大反证立即重审；必要finding
未闭、未授权/不匹配trust、输入/字节漂移、接受条件不足、越界、隐形Contract迁移或
成熟度提升即停受影响后继。Scope/输入/验证实变先更新计划；不推送有finding的结果。

## Rollback、偏差与剩余风险

Rollback按独立授权显式选择并验证旧不可变包，以新提交记录，不改写历史或删除旧
接受。首轮预核发现R4身份发行/路径激活前置未列明，
已在发行接受记录之前补齐计划与预案，不改原规范内容；记为一轮集中修正。
正式接受只关闭r30架构接受：两级Grant唯一writer/计划target/
current来源规则可供后继编码；真实actor/issuer认证、current与消费竞态、完整来源
闭包/Grant运行场景、Approval-use owner/key、Credential、C2/U2/C3及C4–C7仍未证。
当前Contract固定r29，不以接受新架构自动扩张既有测试证明。本次验证与预案审查结果如下，最终精确组合审查和实际Git同步分别核对。

## 实际交付与验证

首轮预核的独立身份发行前置P2在一轮集中修正后关闭；修正预案同一精确提交的
权威/架构、语义/接受协议两名reviewer均接受、P1/P2/P3各0/0/0，均只读且命令
结束。主会话随后按本次所有者委托先在STATUS显式记录r30/R2身份发行和16路径
激活，再另行发行与先前原稿/包外预期完全相同的67行非规范接受记录；不将review
作为authority，不追认CT158已经执行发行。

当前和仅含17个r30文件的无Git/旧包导出实际accepted-consumption各exit0；31项
负例均exit1且匹配预期原因，结构反例独立重算record Digest仍拒绝。75保留输入
包括原16文件、旧r29包与C1/Contract/tool受测来源均保持；原accepted r29与admitted
工具前后核验通过，所有Contract/tools相对baseline无diff。接受记录不改原包Digest，
17接受包文件受测字节冻结；九路径与链接/UTF-8/LF/无symlink及Git检查按最终组合
核验。原CT158完整self-test仅在未变16文件范围复用，未重跑旧组件或真实Grant场景。

r30现在可被后继架构工作按完整显式tuple选择，当前C1/Contract仍r29；独立完整
r30输入选择/义务差异与机器编码/实际消费待派发。除一轮前置修正外无范围偏差，
上述来源/current/竞态与C2/U2/C3等风险保持；本片不形成Gate或Application结论。
