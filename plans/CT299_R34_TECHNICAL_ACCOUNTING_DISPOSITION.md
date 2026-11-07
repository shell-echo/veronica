# CT299 BP03R1完整原父的当前r34处置

## 状态、目标与权威输入

`accepted / r34-technical-accounting-disposition`。Root唯一writer，开始写入前从clean
main临时锁execution baseline于会话。[完整C2/C3退出条件](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)
保持；本片核原O-03R1-0001..0579全579父，不能以member05同文或旧模型代当前语义。

权威是[完整accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)的member05与三有效
ADR-BP03R1-001-R1/002-R1/003-R1，并按真实接口消费member01原owner、member02执行事实、
member03操作/Provider原源、member04授权与源读取、member06/07数据与安全、member08 BP04
应用/对账、member11验收范围。原bp03r1_sources/obligations两表是冻结比较索引，181原
来源/579行/16字段及28case意图全保。复用[CT273定位](contract_foundation/BP03R1_MEMBER05_REANCHOR.md)、
CT280 frames及[当前OAD接口处置](contract_foundation/R34_OAD_DISPOSITION.md)，不重查有效
源定位/原包接受或跑旧suite。source/phase诊断只读，不担终审。

## Scope、方案与Non-goals

首审A为0/0/0、B为0/1/0；同根P2涉及0532/0534/0536跨阶段要求被缩到单一阶段，
已修正经双路复核关闭，分别补对应分支：0532在原调整W37外加Transition发行W33/实际应用W34/unknown W35；
0534保NoUsage W48并加Closure W41与closed历史/适用reopen W42；0536保Closure W41
并加Finalization W45。各type/阶段独立适用，不堆成同次前置；保护closed历史本身也不
强制发行reopen。Scope与原source保持，更新phase/解释/正反与针对三行的回归断言。

比较改写原表、只加摘要计数、独立当前三表，选第三项。逐父保原ID/完整原行tracked
联接、原owner/consumer/predicate/role/surface/适用性；当前authority解释、phase、具体工作、
当前源/有限旧机制子覆盖及剩余工作可独立读。direct/context及source-work分别正反。
保181原source及实际literal/identity关系，member08 A/B/C与精确应用是当前规范补充，
OA仅所选nativeOAD读取真实接口上下文，不变原sourceunits或造新全域atom/case计数。
不造ProjectControl Schema/Gate或机器框架。

Usage/Budget/Settlement各原决定与BP04应用分开。shared字段保所有原required，包括
request的decisionidentity/outcome；0053及0401的预决定request创建owner/权限、字段阶段
和outcome含义仍须原Blueprint明确，不能因Settlement发ClosureDecision就推其发request，
不能删字段、拿未来决定倒填、套决定enum或伪造requestoutcome。各已明决定可在自身发行
生成/绑定identity/outcome，后续授权/应用消费已发决定，不要求本次决定/Entry先存在。
原owner字段仅保比较，0401当前authority未知须明示；只停受影响request分支，不停整R1。

recognition比较原Entryabsence，同key/payload仅同次决定；调整用真实targetEntry/current
causalhead及向后无环前驱，late无Entry在适用reopen后late-original，不造调整前驱。单位/
dimension各版本身份，转换/聚合/比较须accepted current normalization保源值/精度/舍入/
lineage，不以label/值推等价。原观察/注册不认可usage，missing不证明zero，冲突保各源。

BudgetAuthorization只消费原policy/account/currentOpAuth并许可非扩张reservation决定；
Transition按reserve消费原authorization、consume/release消费原reservation，Adjustment按
account/Entry/head，不能给后两阶段无条件追加Policy/Account重读/重新发行。语义expected-
current和BP04 ledger应用各自比较，unknowndispatch/consumption保持unavailable，release
须充分非消费proof或accepted future BP04边界的适用reconciliation，不猜成功或返还。

ClosureRequest/Closure/Reopen/Finalization/NoUsage分别载体与phase，原outcome分别保
closed/opened/finalized/attested及negative；pending/possibly-dispatched/未应用/源缺失/
冲突/openreservation/gap逐项阻falseclosed/zero，waitexpiry不补证明。reopen已有closed
前驱，finalized不被late回写，policy分支不得默许新Entry。BA Adapter保exact引用和unknown，
不反写平台账务或推价格/税/发票/付款；capacity不写Budget或反推capacitydenial事实。

BP04按type许可的精确输出应用，不能硬把authorized/closed等换成字面allowed，也不能
BudgetAuthorization越过Transition直接写reservationEntry。A-path共提交获准Entry/后继、
watermark、claim、immutableapplication及适用unsentdurableintent；intent已提交不等已发布。
B publication与C attempt/receipt/reconcile不等语义决定或已应用。timeout/crash/partial/
unknown对账同决定，不替换semanticdecision/重复Entry/猜零；0251只有无法保accepted
语义时才返Blueprint，非预定全部Apath不可实现。

3producer父0280/0281/0282须据原source核精确issuer/currentkey；未部署不一概返Blueprint，
缺规范不得甩App，需新归属/含义才返原owner。CT18–21只实际r27有限profile子机制，
不统一记无实现、不升r34真实source/current或耐久应用。28case全not_executed、C3全open；
Provider3/Memory6/approval-use仅挂真实相关consumer/route/usefact，不全R1阻塞。C1r34/
r35r36待真实owner回复、供给信任/OS/kernel/安装执行及完整C2/C3/C4–C7保持不提升。

## 所有权与12路径白名单

Root写STATUS.md、plans/README.md、本计划；contract_foundation下
R34_TECHNICAL_ACCOUNTING_DISPOSITION.md、CT299_REVIEW.md、ATOMIC_TRACE.md、C2_C3_COMPLETION_PATH.md、
SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；traceability下r34_technical_accounting_disposition.csv、
r34_technical_accounting_work.csv、r34_technical_accounting_sources.csv。原32表/CT297与CT298
三表/Blueprint/C1/全部机器schema-loader-pins-test-tools不改；私有证据限.checks/ct299-20261107，
沿用唯一恢复checkpoint。A/B未参与设计/写入审精确candidate，沿用显式default/gpt-6-astra/
high请求，独立后端元数据不可见；只读无写/联网/refs/作者脚本代码测试/依赖副作用/子代理。

## 验证、停止、Rollback及剩余风险

当前静态核查通过：579父/原16字段trackedjoin、currentauthority与0053/0401未明分支、
3producer及各type/阶段/case保留，53新3scoped/619direct5context/185源两类正反、45父
应用补充反查准确；180literal/1identity与2BP04规范/2OA context有据。12路径/18新增链接/
UTF8LF/CSV/diff通过，没有旧suite/领域/SDKVM或真实动作执行。修正candidate独立A/B各P1/P2/P3=0/0/0，B原P2关闭；最后登记仅九Markdown、三CSV不变。
[独立审查结论](contract_foundation/CT299_REVIEW.md)保范围与finding，
静态关系核查不替source认证、真正current或C3实现。

核579父及原16字段trackedjoin/ownerconsumer/当前authority解释/phase/适用性、各字段及
28case意图不丢，181原来源/kind/reason/current范围与实际literal/identity、补充规范/条件
OA源分开。工作五预期和direct/context/source-work反边无悬空。重点0053/0401 request
owner/字段未明与各已明决定发行分开、firstEntryabsence与重放/调整真实前驱、Budget逐stage
current/input/语义与应用竞态、typeoutcome正向作用、A共提交/B/C/unknown、Settlement
各阶段/late/absence及源/规范App边界。UTF8LF/CSV、12实际路径/新增链接及git diff/show
--check；无机器修改，静态数据/文档核查足够，不跑旧suite/领域/SDKVM/真实动作。

必要finding关闭后独立双审、提交发布处理PR，并核本地与实际远端一致。所有命令/代理
停写后精确清理本片无用途可再生成临时物，保必要证据/共享工具/预览/大制品。输入/Scope
漂移、源不明、丢原字段case、错owner/phase、未来输出/假requestenum/泛化allowed或局部
旧机制升整父、必要finding未闭或外部副作用不明即停受影响写入，先更新计划。Rollback
用新显式提交，不改共享历史；有限C2分派不能缩完整目标或关闭真实来源/规范/执行风险。
