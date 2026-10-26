# CT157 独立最终操作授权绑定与消费前置

## 状态、输入与所有权

`in_progress / operation-authorization-consumption`。所有者已授权本片实现、验证、独立
双审、提交推送和远端一致性核对。主会话唯一writer；两名独立reviewer只读，沿用
已确认的同preset观测限制，不改模型/代理/权限。开始时branch/HEAD/三棵树及当前
CT156接受状态已核，tracked/index干净，仅原checks保留；execution baseline临时锁
于可见任务上下文，不将Git身份作为内容输入。

根AGENTS→STATUS→plans索引/本计划→C1 CONTRACT_DECLARATION、CANDIDATE_DISPOSITION、
BLUEPRINT_INPUT_SCOPE、SOURCE_INPUTS、CONTRACT_CLOSEOUT及ATOMIC_TRACE。唯一架构输入
完整accepted r29十五成员/六十ADR；直接核member00:143–158 actor/lineage、member01
原owner、member04:27–139授权链/必需维度与BP03-001-R1/002-R1/003-R1、member06:68–102
Handling→最终授权方向、member11:103–163/228–245原来源/当前合法读取。C2只导航。

## 缺口核对与选定范围

CT156已绑定独立Handling内容/current及读取上下文，仍无独立最终操作授权输入；
完整synthetic Handling/原owner报告可继续解析本地候选字节。当前没有真实BP03
issuer、actor认证、完整Grant/政策/Port/Profile来源或受保护reader，不能据此执行。

本片限同Tenant tenant_principal、单一Contract native cut的**未发行授权请求、
OperationAuthorizationDecision内容与原owner当前读取候选**，接入本地候选消费前置。
请求完整只指消费者字段与相互绑定，不称完整原生Grant/Approval/Credential codec。
保原七proof，所有匹配仍unverified/unresolved，不产生真实授权/材料释放或fetch。

## 封闭输入与不变量

独立AuthorizationRequest带完整HandlingRequest、预期精确Handling Ref、execution_scope
的原WorkOrder/AgentRun ordinary IDs或explicit gap，及固定authority_inputs。后者显式
保actor认证、ExecutionGrantSnapshot及独立ExecutionGrantStatusSnapshot、
WorkOrderCapabilityGrant/AgentRunCapabilityGrant、
适用性、capability route/lifecycle、政策、Approval、Credential、time/use边界各原引用/
当前知识报告/cut或gap。ExecutionGrantSnapshot及状态投影保原type/BP03 owner；
两级WorkOrder/AgentRun Grant只保已知type的未解析原引用或gap，不从链名/OAD issuer
推producer、authority或版本身份形态。Approval槽只保原
ApprovalUseReservation精确未解析引用（原Identity/VersionIdentity或gap），不选择其
writer/key或造revision；Credential槽只保上游CredentialRevision引用，governing
issuer/source仍未选。policy/route/actor/time/use的精确type/issuer/current key同样
不选定，不补造原事实。CredentialGrant/GrantDecision/use是OAD下游，不得作其上游。
其他未选source角色也原样保Identity/VersionIdentity候选；仅已明确versioned的snapshot/
状态投影、policy和CredentialRevision强制版本。Approval真实consumed successor/原子use
和owner/key仍是上游阻塞，Ref/current报告不建立授权；正例只校调用方已有未认证bytes。

当前独立读取没有accepted规则证明WorkOrder/Run、Grant、Port/Profile、Approval或
Credential不适用：不支持N/A、not_required、默认none或缺维度通配。实际未知用gap/
unknown，解析前未决；全部synthetic引用和reported_required/current仅为绑定正例，
不证明真实适用性、Grant收缩、认证、时间有效性、use/Approval预留或Credential消费。
这些原owner的完整内容/来源及实际边界核验仍未证，不由本consumer发行或修改。

请求的Environment/phase/admission/correlation、actor/action/target/source/cut/purpose/
destination/representation从独立Query/ReadContext及已核Handling Ref比对，不从决定
自拷expected。上游角色引用拒已知错误角色、自授权及下游依赖，已知新Ref在generic
Query/Read/Declaration及嵌套carrier保原owner/space/版本；同identity/version异body拒。

AuthorizationDecision固定BP03 Authorization Authority、OperationAuthorizationDecision、
authorized/denied/unresolved、完整请求、idempotency/reason/payload Digest和原授权
前驱Ref或gap。Digest从验证后的typed canonical字节重算。只消费既有决定候选；
不实现首次发行、CAS/current唯一性，不补absence。Handling owner不代签最终授权。

AuthorizationReadQuery/current候选绑定独立请求Digest、精确Auth Ref/Handling Ref/source，
原BP03 issuer、当前head和opaque cut。已报revoked/expired/superseded/invalidated或错
head阻断，unknown/unavailable/缺cut未决；不把header/token当认证或全局head。
所有已提供包先逐条核source/原cut/消费请求/角色/Ref/重复/额外输入，再归并负面；
已知拒绝/失效不能被缺包或未知掩盖。缺独立请求/决定/current，gap、unresolved及
未知均在_source_contents前停止；reference-only也不豁免，Auth不能修复缺失Handling。

## 方案与非目标

复用admitted JSON Schema 2020-12、离线referencing registry、CT01 strict JSON/JCS及
hashlib；它们可验封闭字节/形状/绑定，不能提供BP03事实或当前权限。新增独立自有
authorization.schema.json，仅注册固定本地资源；不按payload载入URL/模块，不加依赖。
旧r27 authorization_v1仅借鉴编码和负例，不当r29权威、不直接用其无Approval/Credential
合成正向规则；原byte/锁不改。复用现有引用/知识编码，不重建Grant/发行状态机。

真实issuer/reader、Grant链完整内容与收缩、政策/route/适用性、Approval reservation/
Credential/use/时间执行、其他actor/source、实际副作用、C4/C5闭包和Conformance/
Witness/Gate/生产均非目标。Memory6/Provider3/approval-use、C2/U2/C3整体/C4–C7开放。

## 写范围与验证

二十二路径：STATUS.md、plans/README.md、本计划；plans/contract_foundation/下
CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT157_REVIEW.md；assessment_environment/下
README.md、contract.py、protocol.schema.json、handling.schema.json、authorization.schema.json、
source_binding.json、run.py及tests/下test_contract.py、test_declaration.py、test_source_cut.py、
test_source_read.py、test_read_context.py、test_handling.py、handling_fixtures.py、
authorization_fixtures.py、test_authorization.py。以上接口目录均在spec/contract/source_inputs/。
run/source_binding/原58方法预期字节保持；原142场景只按必要新输入适配显式synthetic
fixture，保原断言，不在生产路径补默认许可。原二十三文件/STATUS CT139 tail保持。
scratch仅plans/contract_foundation/.checks/ct157-20261026/，保留原checks。

先复现无最终授权仍可解析的边界，再核原文、全部改动/调用链和单fault矩阵：缺每路、
拒绝/未知/失效/错head/旧响应、actor/target/source/cut/purpose/phase/admission漂移、
旧Handling Ref、角色/owner/版本/自身Digest、duplicate/extra/同key异body；parser sentinel
证明所有负面/缺失/未知前置，正例仍保七proof，不能由授权候选绕Handling或原owner。
当前与独立无Git跑完整相关接口，精确r29与admitted工具前后核验；不重跑未受影响
旧53分钟组件，不称真实授权/原服务/Gate测试。Git空白、二十二真实路径/UTF-8/LF/
链接/无symlink、原保留字节与历史tail检查。精确实质candidate独立双审，通过后冻结
十六接口，仅六Markdown收口并复核最终精确提交；非强推送，核HEAD/tracking/FETCH_HEAD/
实际remote及ahead/behind0/0，结束自有命令/SSH。

## 停止、Rollback与剩余风险

输入/依赖/baseline漂移、并发/越界writer、原owner未明却选issuer、新增事实/架构、
隐式N/A/通配、Handling或self-report充真实最终许可、必要审查未关闭即停受影响写入。
范围/输入/验证实变先更新计划；默认最多两轮集中返修，仍有必要finding保现场等待
所有者决定。Rollback用新显式提交或独立切片，不改共享历史。真实来源/身份/current/
适用性/完整Grant与原owner消费、受保护reader/actual closure仍未证，不提升后继准入。

## 当前验证与审查状态

当前178/178、独立无Git178/178通过，十六接口与36文件导出受测内容逐字一致。
原142方法的全部assertion AST保持，原58方法、handling fixture、run/source_binding
字节不变；新增36方法。精确完整r29/有序ADR/接受记录与admitted runtime/八包字节
前后核验通过；二十二路径/真实路径/链接/UTF-8/LF、二十三保留文件/历史tail和Git
空白检查通过。未重跑未受影响旧组件，不称真实授权或Gate验证。

实施前原文预核进一步明确CredentialGrant是下游，改保CredentialRevision上游引用；
Approval只保未解析原reservation引用，不选其owner/key或版本形态，原子use/consumed
successor仍待原owner。显式Grant状态投影不由Grant快照的current报告代替；未知源
身份保原形态。早版173/176只属前版字节证据，当前178已重验修正组合。主会话核原文、
全部改动/调用链和single-fault；精确独立双审待完成，尚未接受或推送。

## 首轮独立双审后的集中修正

authority/semantic均0/1/0，暂不接受。原文及C2的O-03C-0394/0395未定位两级Grant的
producer/source/issuer/authority，本片原先固定BP03 header/版本形态过早。先移除该
推定，保精确未解析type/原identity形态或gap，不以C2导航代选架构owner。另一处是
未解析actor等槽误收已知WorkOrderAdmissionDecision，违已知异角色先拒边界；补齐
本BP03范围内已明确的商业源/准入/请求等非该角色类型排斥，保真正未知issuer未选。
补两级Grant的3/4段原Ref保留、未知producer及跨generic carrier反例，以及一致重算
三路包的单引用错角色/parser sentinel。仍在二十二路径内，不变原七proof/C3开放。
修正组合当前/无Git各178/178通过，新增两方法；原142 assertion AST与保留字节保持。
精确修正提交待独立复审，不据旧176或候选current报告关闭真实来源/归属缺口。
