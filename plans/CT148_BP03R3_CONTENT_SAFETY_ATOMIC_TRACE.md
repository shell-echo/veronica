# CT148 BP03R3 内容安全原子追溯

## 状态与执行边界

`accepted / bp03r3-atomic-baseline`。所有者授权继续有限切片、验证、独立双审、提交并
推送。当前 branch/HEAD 与三棵树在可见任务上下文核对并锁定 execution baseline；
tracked/index 干净，原 checks 未跟踪且保留。主会话独占 writer，负责需求、架构、
关键分解、组合核验与验收；两名只读 reviewer 独立审精确 candidate，不委派写入。
沿用已接受同 preset 型号元数据不可见边界；agents.enabled=true，multi_agent 未显式
关闭，不改模型或配置，不递归委派。

## Scope 与适用权威输入

按根 AGENTS→STATUS→plans 索引/本计划→C1 的 CONTRACT_DECLARATION、
CANDIDATE_DISPOSITION、BLUEPRINT_INPUT_SCOPE 及 CONTRACT_CLOSEOUT/ATOMIC_TRACE 读取。
唯一架构输入是完整 accepted r29 十五规范成员、六十有效 ADR；精确包外信任与 Digest
见 BLUEPRINT_INPUT_SCOPE，不读旧包或 Git 补充含义。本片覆盖 member07 的136源单位及
四项 ADR-BP03R3-001/002/003/004-R1 的107单位（26/27/27/27），共243。核同包
member01/02/03/04/06/08 相应交界；此前六分区表保持。本片后 BP04/BP05 的582单位
仍 pending；源/追溯/case 数均不是功能完成率或已通过的机器规则数量。

逐源拆分四类决定的精确字段、前置、不可变/本地 current 不变量、consumer、正负与
unknown/fault case 意图，并建立 source↔obligation↔29面反查。重点如下：

1. 四 authority 各写 ContentSafety、InterpretationSafety、SkillSafety、ArtifactScan
   自己的决定；BP01 的 role/precedence/cut、BP02 的内容/分类/生命周期、R2 谓词、
   最终 BP03 授权及 BP04 执行/观察保持原归属。scanner/模型/引擎输出不是语义 writer。
2. 每类决定首次按完整 key expected-absence 原子建唯一 head；后继绑定精确原 identity/
   revision/Digest 并比较本 key current。重放/冲突/分叉/多头/损坏分别处理，不造跨
   authority 全局 CAS。已知 drift 立即阻旧 positive 消费，即使负面 successor 尚未发出。
3. common 字段与每类专有字段分别分解。outcome 仅 satisfied/allowed/passed 各原 type
   的唯一 current positive 可消费；其他结果和未知来源不授予动作。动态 current 不由
   静态 ref、相同 bytes 或 mutable alias 证明；正常负面决定可按本 type 合法发行。
4. 内容不升格 control；role/precedence 由 BP01 原源证明。八个已列 mode 各只约束本
   exact mode，governed-open 不拒已被 current policy 正式认识的扩展。opaque 许可不
   自动扩展解释/执行，claimed/observed 表示、闭包/资源及 active scopes 分别核验。
5. Skill 两种已解析分类均须安全谓词，executable-bearing 不自动 deny。执行同时消费
   Skill 和 interpretation；Skill↔Artifact 扫描须 accepted exact identity/revision/
   Digest mapping，等 bytes/path/name/handle 不补来源。scan passed 须 current policy
   所需完整闭包、无 unresolved region、精确证据，派生输出不继承源 pass。
6. 每 exact action 的 dependency DAG 由 current policy 声明；决定不消费自身/本次将
   产生的决定及 downstream Handling/OpAuth/attempt/completion/eligibility/delivery。
   上游独立发行、下游 Handling→OpAuth→实际动作依序收缩；扫描/解析等治理动作仍
   需各自当前 Handling 和 OpAuth。C3 必须证明准备动作、证据产生和后继消费的阶段
   DAG，未知则停相关 positive，不自设豁免或要求未来输出预存。
7. policy/processor/profile/rule-set、protected scanner/attestation、canonical evidence/
   coverage 与 accepted Skill↔Artifact mapping 的 producer/current/可信源和适用性
   据完整上游逐项核；缺编码/来源证明交 C3，需新逻辑 owner/含义才返 Blueprint。
   不把路由 B14 或 ADR owner 直接当每个上游 fact 的 issuer。

标准 CSV/文本与已 admitted Python 足以承载追溯；外部需求服务或扫描框架不能提供
本片的规范权威判断，因此不新增依赖、不自造 ProjectControl Gate 或 schema。

## 首轮同范围修正

同范围首轮修正约束：Skill绑定原BP02内容分类决定及其实际三outcome，不能把
member07的executable-bearing简称扩成全type发行前置；declarative_only与实际
executable_bearing分别按自身条件核，unresolved不positive。实际动作守卫须按原
执行者及各operation关联B05/B07/B08/B09/B10/B15等真实consumer，并为A04实际受治理
Capability调用保留条件性消费；不对全部请求施加四类R3全域前置。来源/范围不变。

## Non-goals

不改 Blueprint、机器 Contract 候选、Application、tools/锁、AGENTS 或 C1 三声明。
不选 scanner/parser/policy engine/数据库，不运行真实扫描/执行/外部操作，不补
Memory/Provider/approval-use 归属，不迁移旧私有格式兼容层。不关闭 C2/U2、C3–C7，
不声明 Conformance、Gate、生产成熟度或 security certification。BP04/BP05 全域分解
留后继独立切片；case 均是待执行要求。

## 所有权与十路径白名单

唯一 writer 主会话：STATUS.md、plans/README.md、本计划，以及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、ATOMIC_TRACE.md、CT148_REVIEW.md，
traceability/source_backlog.csv、surface_review.csv、bp03r3_sources.csv、
bp03r3_obligations.csv。四 CSV 均在 plans/contract_foundation/ 下。其余 tracked 不写；
C1 三声明和此前六分区十二表逐字保持。STATUS 自 CT139 标记起历史 tail 保持。

source 十列、obligation 十六列含 binding_role，新增 R3 独立 surface 反查列，保留
六分区列。UTF-8/LF，多值 `|`，ID 仅 Repository 标签。临时脚本/证据只在
plans/contract_foundation/.checks/ct148-20261026/；不清理旧 checks。reviewer 只读，无
组件、网络或子委派；原源意见不代 Blueprint 授权。

## 验证与接受

亲核原文、全量改动、owner/type/key/phase/current/consumer 和断言。检查十路径/
真实路径/symlink/UTF-8/LF/链接/Markdown 结构、2813源 span 与15成员/60ADR、243逐源
处置、双向图、582 pending、此前十五文件/历史 tail 保持及 git diff/show --check。
结构检查不替代语义。核当前与17文件独立无 Git 精确 r29 接受输入和 admitted runtime/
八包 metadata/路径。仅文档/CSV，不重跑旧约53分钟组件套件；cases、Conformance、
Gate、性能不执行。精确 substantive candidate 独立双审；必要修正闭合后冻结四 CSV，
仅六 Markdown 状态收口，再独立复核精确最终提交。非强推送并核 HEAD/tracking/
FETCH_HEAD/真实远端及 ahead/behind，清点命令并关闭自有 SSH。

## 停止条件、Rollback、偏差与剩余风险

源/baseline 漂移、越界或并发写入、无源扩义、writer/consumer 错置、跨域强合 head、
未来输出预存/循环授权、current 静态化、unknown 默认为 N/A/positive、必要 review 未
关闭时停受影响部分。输入/范围/验证实变先改计划再实施。Rollback 用新显式提交或
独立索引切片，不改共享历史。先核 C3 是否能证明既有合法来源；不能为闭合输入自封
issuer、伪造 Boolean/可信 seal 或选择语义赢家。当前 phase/source proof 待逐项核实。

此前 Memory 六项、Provider 三项、approval-use 原子归属、R1/R2 producer/source 与
phase proof 缺口保持。偏差与审查/验证结果在交付时记录；本片只接受源分解和缺项
分派，未得到下游实现或完整 Contract 接受。

当前分解：243源已处置（174 mapped／62 metadata／7 context），890追溯行含30待执行
case；九producer/source、四source proof、一phase DAG待核。当前/17文件无Git精确r29
与工具环境检查已退出0；十路径/格式/源span/双向图/582 pending及此前十五文件、
六分区反查与历史tail保持检查通过，git diff --check通过。修正版实质精确独立双审各0/0/0；实际Git
交付另核，未运行case/组件/Conformance/Gate。

首轮独立authority 0/2/0、semantic 0/1/0，未接受；同范围集中修正Skill字段/正负case
及逐动作真实consumer/反向路由，增A04条件性消费后890行。243处置、30case及既有
缺口不变，未扩大Blueprint或机器实现范围；修正版实质精确双审各0/0/0；最终状态和实际Git交付分别核对。

本片实质接受：集中修正后精确authority与semantic独立审查均0/0/0。主会话核对全部
改动、来源/反查/断言和原目标；没有输入/范围漂移，九/四/一来源和phase待核及此前
上游阻塞保持。四CSV冻结，仅六Markdown状态收口，再对精确最终提交复核；授权
非强推送、实际remote一致与自有命令/SSH结束分别核对。case/组件/Conformance/Gate
未执行，仅接受本片C2分解，不关闭C2/U2或C3–C7。下一BP04/BP05独立计划。
