# CT303 r34 Provider 引用、配置与激活有限处置

## 状态与目标

`accepted / r34-provider-disposition-static-closed`。Root 为唯一 writer。目标是从当前 accepted r34
重核 Provider 两个正文章节关联的79个原 BP02 父项，将引用消费、binding current-use、
configuration/activation、BP03/BP04边界及三个原fact producer缺口分开；形成可直接派发
的有限 C2 当前语义/阶段/工作对应，不把整个 BP02 或 Provider 全生命周期宣称完成。

本片从实际 main 独立分支；CT301/CT302 分支及已提交候选保留，不引用其新增文件或
结论作为本片前置。CT302 的79个无父 source 保持其原 unresolved，和本片79父不是同一
集合。CT301/302 未合并不阻本片原始 r34 输入、旧 BP02 表与 CT278 的已有核定。

## 权威输入与范围

当前 C1 为 `contract_foundation/BLUEPRINT_INPUT_SCOPE.md` 指定的完整 accepted r34：
member01:15–30 单writer矩阵，member03:155–185 Provider引用/消费，member09:13–31
共同决策及69–96配置/激活，完整有效 ADR-BP02-004-R1 与 ADR-BP02R3-001-R1。
`contract_foundation/C2_C3_COMPLETION_PATH.md` 已明确三个原fact writer/source seam未定，
引用结构及已点名configuration/activation/instance可继续；它是恢复边界，不代Blueprint。

原表为 `bp02_sources.csv` / `bp02_obligations.csv` 的 r29 基线；原16列与原状态保持。
选择原source M03-U0035–0038、M09-U0011–0014 的父项并集：O-02-0174–0212、
0497–0533、0759–0761共79父。原联合 ADR source MD-U0610–0613同时保留；M09标题
metadata保原reason，不制造义务。原 source↔parent反边与当前章节/ADR文本逐项核对。
共同决策和BP02R3采用句仅为确切适用上下文，不逐字段伪造直接source或额外父项。

## 交付、所有权与白名单

12路径：本计划、plans/README.md、STATUS.md；contract_foundation下
R34_PROVIDER_DISPOSITION.md、CT303_REVIEW.md、ATOMIC_TRACE.md、SOURCE_INPUTS.md、
C2_C3_COMPLETION_PATH.md、CONTRACT_CLOSEOUT.md；traceability下
r34_provider_disposition.csv、r34_provider_sources.csv、r34_provider_work.csv。

处置表保79父全部原列，追加current含义、原owner/source角色、实际generation/consumption
phase、现有机器覆盖/限制、direct/context工作、C3/case状态。来源表逐行保原source十列，
增加current定位和所选父/工作反查；工作表为有界具体C3/owner后继，保normal/single-fault/
unknown/replay/phase与实际适用。对三个producer分别保Blueprint阻塞，不把已知consumer、
BP02标签或同host当issuer。binding use/revocation的BP02-owned lifecycle与member09点名
四fact的issuer分别记录，不靠后者补前三fact初发writer。

## Non-goals与停止条件

不改Blueprint/C1、原表、既有机器/锁或CT301/302；不引入依赖、运行候选/旧suite/领域
case、真实Provider/SDK/网络read/安装/crypto/VM或effect，不代为合并。这里只核79父，
其他917原BP02行、通用规则全部逐父迁移、原130case及全域穷尽保持后继；79父不是新
唯一原子总数。metadata和空选不能推N/A，缺source/current/认证/phase保持unknown。

若当前正文无法支持原predicate、身份/ADR变化、出现需新writer/key/跨owner事务的实质
决定、引用未来config作已存binding循环、scope/phase扇出或必要finding未闭，停止受影响
写入并保可审查候选；不由Contract补上游。真实source与运行停止点不因本片解除。

## 验证、审查与Rollback

标准CSV检查行/列/唯一性、原字段逐行保留、源定位/原联合ADR、selected79并集、
source-parent-work direct/context双向集合、work身份/scope、UTF8/LF/逐字往返和实际链接；
从原r34推正常/单fault/unknown/replay/phase场景抽核，特别是配置不等激活、activation
不等Dispatchability/最终授权、drain/revoke不等cleanup、不可借replay或test/formal迁移
恢复权限。检查git diff --check，原表/机器未改复用未受影响证据，不跑旧suite。

两路未参与作者按显式default/gpt-6-astra/high审精确candidate，只读、无联网/作者代码/
副作用/子代理；先从原需求推场景，再审内容。模型请求与可见后端元数据分别说明。
必要finding闭后收口并按授权发布。Rollback用新的显式提交，不改写现有分支或共享历史。
全域C2/C3、U2/U3、独立信任/隔离与真实安装执行前置保持未闭。

## 本片验收与剩余工作

79父原16列/12源十列、selected集合、正文与联合ADR当前定位、79direct/11context父-work、
31direct/3context source-work、20项工作作用域、UTF8/LF/CSV往返、链接及12路径diff check
通过。两路未参与作者从原规范推场景后审精确candidate，各P1/P2/P3=0/0/0，无必要finding。
仅有限静态C2处置accepted，不代表C3、原130case、917未选父或完整Provider/BP02完成。
三原fact producer仍分别blocked，真实source/current与所有执行停止点保持，无旧suite新跑。
本片无实质范围偏差；main独立分支和CT301/302保留关系在任务上下文核实际引用，不改写历史。
