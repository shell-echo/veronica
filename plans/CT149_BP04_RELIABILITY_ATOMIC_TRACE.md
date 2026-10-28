# CT149 BP04 可靠性与执行边界原子追溯

## 状态、范围与执行基线

`accepted / bp04-atomic-baseline`。所有者授权先核范围、独立计划、实现/验证、独立双审、
提交并推送、核真实远端。本片实现是C2文档/CSV来源分解，不是物理执行或平台准入。
主会话核当前branch/HEAD和三棵树，在可见任务上下文锁定未漂移execution baseline；
tracked/index干净，仅旧checks未跟踪且保留。主会话独占writer，负责关键分解、组合
与验收；两名只读reviewer审精确candidate。沿用已接受同preset型号元数据不可见边界；
agents.enabled=true、multi_agent未显式关闭，不改配置、不递归委派。

有限范围为完整BP04：member08的97源单位＋11项ADR的245单位，共342。按ADR001–011
分别24/23/24/23/24/23/23/23/24/12/22。此前七分区保持；本片后BP05的240单位仍
pending。源、行、case数不是功能数、唯一规范义务总量或上线百分比。

## 适用权威输入与设计

按根AGENTS→STATUS→plans索引/本计划→C1三声明CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE及CONTRACT_CLOSEOUT/ATOMIC_TRACE读取。
唯一架构输入是完整accepted r29十五成员/六十有效ADR，精确包外信任见
BLUEPRINT_INPUT_SCOPE。实际分解member08和ADR-BP04-001至011-R1；核同包member01的
事务/原writer、member02的BP01准入/暂停、member03/09的Capability/Provider/Artifact、
member04的当前BP03与cleanup授权、member05的各type账务、member06/07的handling/
安全及member11相应物理前置。旧包、旧模型或Git不是架构补源。

1. 源owner+Outbox、Publication attempts/receipts、InboxProcessingAttempt和目的owner
   final receipt+自己后继/watermark分别归原writer和本地事务。首次事务输出不预存。
   传输ack/attempt不是最终claim或semantic完成；未知/crash/重放保持精确同payload。
2. append-only与versioned各type分别适用：前者不改旧记录/不统一强加CAS；后者首次
   absence、后继exact predecessor/current/identity/revision/Digest，本key唯一head。
   共同字段按原载体拆分，输出/record/input guard/真正co-commit不变量分别追溯。
   同部署、global clock、private workflow history、telemetry不能合并writer或current。
3. Accounting Application只应用BP03R1每type已授权的精确A-path，按本type真实outcome
   消费，不将全部决定硬作字面allowed。Entry/current、application entry、幂等与
   publication原子；unknown只由原权威后继关闭，不靠reconciliation观察直接改账。
4. Dispatch disposition、normalized outcome、Provider protected observation、BP02
   semantic completion及BP01 recovery分开。unknown不是failed；通用retry三个合法
   证明分支与有限cleanup one-attempt/no-resend不同，不能将通用retry偷渡进本profile。
5. Resource/Lease、Workspace稳定resource key、pending/holder/Run ownership与BP01
   work/BP04 use各自当前绑定。本key撤销不被新payload/config/Run绕过；orphan不因
   activation失败消失。负面Lease/use禁止与物理fence/全部在途义务收敛分别证明；
   actual endpoint覆盖/顺序/认证/current来源未证则阻该实际write profile。
6. cleanup Binding→最终BP03 effect授权→Resource admission→Dispatch claim→真实
   endpoint acceptance/effect是各自局部序列点。既有attempt/negative Lease、完整command/
   actor/endpoint/route贯穿；Binding和admission各自提交，不以自身proposed output
   授权，不要求未来输出预存。retirement不改Workspace head/writer、不激活普通Lease。
   late success与current限制同存，ack/acceptance/success observation不自行结清orphan。
7. Provider callback/poll、DeliveryAttempt/Receipt、Migration独立；chunk/range closure/
   resume/current授权、source/target及fence分别核，物理delivery不产生资格/语义完成。
8. Capacity admission/reservation、multi-bucket原子性、attach/current/生命周期与Budget/
   Lease不互代。Event envelope/stream与payload原owner分开，运维结果逐affected边界；
   Observability Policy与各producer流分开，model字段可选，R2 no-export先于export。
9. ReliabilityProfile明确原issuer，evaluation/current只按exact scope，T1–T7仅为未执行
   可否决候选的技术假设，不选设施、不定SLO或Gate。所需policy/current/可信source/
   物理coverage/phase/outcome适用性先交C3核现有合法来源；需新语义才返原Blueprint，
   不用B路由或旧fixture自封writer/Boolean proof。
10. 逐源关联义务/实际consumer与29面反查，通用规范不机械扇出所有表面。字段与每项
    禁止/条件独立，真正同义源合并，case保持正负unknown/fault单项反例的未执行要求。

标准CSV/文本与已admitted Python足够本片追溯；成熟Outbox/工作流/存储框架仍是
后继技术候选，不能代原源权威/物理证明。本片不引依赖、不重复造通用实现或新增
ProjectControl Gate/Evidence schema，后继选型先有独立计划/版本及准入检查。

## 首轮同范围修正

首轮同范围修正约束：Capacity请求只作原调用参数/实际消费，不由Capacity自发请求
fact；Event append与consumer cursor/读取现场参数分载体，不预存未来订阅位置。
future TF00实验前声明及后验非权威报告不属RP profile issuer，报告不引用自身作前置。
新cleanup attempt/交付/续传的现场current资格/权限，与原attempt的历史route/receipt
引用及当前独立collection/handling分开；撤销后迟到知识依法保留，不恢复effect权限。
所有C3项按本项真实source/consumer逐条路由，不默认扇出五面。Scope/源/白名单保持。

第二轮同范围澄清：事件consumer在预读阶段仅选择已知stream/cut/cursor等请求边界；
实际event的source identity/revision/Digest、payload/projection/retention在读取后逐项核
绑定，不能预存未来事件。`surfaces=none`仅作为Repository的无运行时Contract consumer
标记，用于future TF00/App非平台实验/技术比较；不是新A/B面或平台N/A，不删除任何
真正Contract义务。其followup是独立TF00/App计划，非必须执行的C6平台case。总66条
case设计中区分56领域case要求与10非平台实验case要求，均未执行。验证扩展核此
标记/分类/反查，旧表不迁移；失败族按本族实际面，通用counterparts才条件性多域。
运维按每operation实际声明的affected authorities逐type验证；B17仅程序面，不能
默认只资源B15，也不能由未列downstream推N/A。C3必须建立每实际affected consumer
映射（如Budget账本为B12），未知/缺映射或任一required水位未证即阻本操作收敛/复用。

## Non-goals

不改Blueprint、机器Contract候选、Application、tools/锁、AGENTS、C1三声明或旧分区。
不实现网络/存储/Provider/真实writer，不跑cleanup、真实发送或生产操作；Git交付除外。
不选数据库/工作流/telemetry/scanner/SDK，不为未上线私有格式加兼容分支，不补
Memory/Provider/approval-use或R1/R2/R3待核语义。不完成BP05/C2整体、C3–C7，不声明
Conformance、真实fence、端到端exactly-once或生产成熟度。

## 所有权与十路径白名单

唯一writer主会话：STATUS.md、plans/README.md、本计划，以及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT149_REVIEW.md，
traceability/source_backlog.csv、surface_review.csv、bp04_sources.csv、bp04_obligations.csv。
四CSV在plans/contract_foundation/下；其余tracked不写。C1三声明和此前七分区十四表
共十七文件逐字保持；STATUS自CT139标记起历史tail保持。只改已定位当前段落。

source十列、obligation十六列含binding_role，surface新增bp04两列并保留旧七分区列。
UTF-8/LF，多值`|`，本地ID仅Repository标签。临时脚本/检查/传输记录限
plans/contract_foundation/.checks/ct149-20261026/；旧checks不清理。reviewer只读，无
组件/网络/写入/子委派。

## 验证与接受

主会话亲核全部原源、改动、owner/type/phase/current/consumer与case断言。核十路径/
真实路径/symlink/UTF-8/LF/链接/结构、2813源span/15成员/60ADR、342逐源处置、
source↔row↔29面图、240 pending、此前十七文件/七分区反查/历史tail保持及git
diff/show --check。结构不替代语义。核当前及17文件独立无Git精确r29信任消费，核
admitted runtime/八包metadata/依赖与路径。仅文档/CSV，不重跑旧约53分钟组件；
case/Conformance/Gate/性能未执行。精确实质candidate独立双审，必要finding闭合后
冻结四CSV，仅六Markdown状态收口并复核精确最终提交。非强推送，核HEAD/tracking/
FETCH_HEAD/真实remote与ahead/behind，清点命令/关闭自有SSH。

## 停止、Rollback、偏差与剩余风险

baseline/输入漂移、越界/共享写、无源扩义、wrong writer/current、首发要求未来输出、
append/CAS或phase/outcome混同、隐式跨owner事务/global snapshot、未知变positive、
物理来源/覆盖未证却声称可写或必要review未闭合时停受影响部分。输入/范围/验证
实变先改计划再实施。Rollback用新显式提交/独立索引切片，不改共享历史。

当前只核C2原源可达分解；真实producer/端点认证/持久claim/全endpoint fence排序仍
按上游要求阻实际写，不能借来源表/Repository接受解除。缺来源/编码/phase proof先
交C3核，不从不明输入选择语义owner。此前七域未决保持。偏差、验证与review结论
交付时记录；BP05 240、C2/U2、C3–C7及Application仍开放。

当前342源已处置（192 mapped／135 metadata／15 context），818追溯行含66待执行case（56领域／10非平台实验）。
4来源映射、8可信source proof、5阶段适用性待C3核，物理write前置及既有缺口保持。
当前/17文件无Git精确r29与工具环境检查各退出0，十路径/格式/源span/双向图/240
pending及此前十七文件/七域反查/历史tail保持检查通过，git diff --check通过；精确
修正版实质精确独立双审各0/0/0，实际Git交付另核；不把来源表或Repository接受当物理proof或成熟度。

首轮独立authority/semantic各0/5/0，未接受；按同范围约束集中修正请求/consumer/实验
载体与阶段、late知识与新effect current、delivery动态guard和C3逐项路由。proposal
授权bounds是供BP03评估的本次参数，不预存将产生的授权。四CSV图更新后815行，
342源/65case和4/8/5待核、240 pending保持；修正版精确双审/实际Git交付待完成。

第一轮复审authority 0/2/0、semantic 0/0/0，尚未满足双审；具体事件预读/后读及
failure-family/TF00/operability路由反证优先，已第二轮集中修正。当前818行与66case
分类明确，新增Budget affected水位单项反例；342源、4/8/5待核及240 pending保持。
修正版图/格式/角色/阶段/none限定与逐族路由检查通过，修正版实质精确双审各0/0/0。

第二轮修正后的精确实质authority与semantic独立复审均0/0/0；主会话核原目标、全部
改动、来源/type/phase/current/consumer及oracle。仅接受BP04本片C2分解，4/8/5待核、
真实producer/physical write前置及既有阻塞保持；C2/U2和C3–C7未关闭。66设计仍未
执行，32项非平台行不成为Contract consumer/C6/Gate。四CSV冻结，仅六Markdown状态
收口后审精确最终提交；非强推送、真实远端一致和命令/SSH结束分别核对。
