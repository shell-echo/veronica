# CT155 Contract 读取 actor、接收方与表示绑定

## 状态、范围与输入

`accepted / contract-read-context-baseline`。所有者授权核缺口、有限计划、实现、验证、独立
双审、提交并推送。branch/HEAD与三棵树已核，execution baseline锁于可见任务上下文；
tracked/index干净，仅原checks保留。主会话唯一writer，独立reviewer只读、不再委派，
沿用已确认同preset观测限制，不改代理/模型/权限配置。

根AGENTS→STATUS→plans索引/本计划→C1 CONTRACT_DECLARATION、CANDIDATE_DISPOSITION、
BLUEPRINT_INPUT_SCOPE、SOURCE_INPUTS、CONTRACT_CLOSEOUT、ATOMIC_TRACE。架构唯一
完整accepted r29十五成员/六十ADR；直接核member00 OperationActorRef/lineage、
member01原owner/read-model排除、member04:94–139最终操作授权、member06:36–101
classification→独立handling→最终authorization方向、member11:103–160/228–245
来源与当前合法消费，以及BP00-004-R2/BP05-002-R1。C2表只导航，原二十三文件保持。

## 缺口、选择与非目标

CT154来源请求绑定完整Environment Query，但未绑定实际读取actor、材料接收方和
requested representation；同一响应无法区分这些读取上下文。assess先解析原内容，
再处理已提供原owner的拒读/未知报告，已有错误内容先触发解析的复现证据。
真实Contract issuer/受保护reader/认证、BP03最终决定、独立DataHandlingDecision、
真实required/传递闭包仍无。不能合并handling/authorization，不能从ENV scope推成
已认证actor，也不能由候选authorized或read_access开放真实材料。

本片限**显式读取上下文绑定及已知负面/未知/引用范围先于原内容解析**。不编码
缺少全部上游维度的简化OperationAuthorizationDecision，不发行handling/授权事实、
签名或auth=true；真实发行/策略/当前输入必须另立。只校验调用方明确给的未认证
candidate bytes，无网络/文件source reader、callback或数据释放。不会宣称当前合法
读取已实现，其他App/BP02/03/04来源与C4/C5最终成员也不在本片。

## 有限协议与不变量

ContractReadContext为closed canonical候选，含明确action=read_contract_source、
actor的tenant_principal分支及完整PrincipalScope、destination的完整PrincipalScope、
representation=source_reference或canonical_content。本profile只表示同一Tenant/
product lineage内的principal读者与接收方，principal可不同；不代表允许读取他人数据。
拒cross-product/Tenant、缺字段/unknown branch或representation、自报authenticated/
authorized/policy结果；service actor等其他合法分支明确未支持，不能伪装principal。

actor由调用方显式传入，不能由Query scope/owner推导默认值。ContractReadQuery必须
携带该context，原完整Environment Query Digest、source及immutable cut继续绑定；
原owner响应请求Digest因actor/destination/representation改变而变化，旧响应错绑拒绝。
purpose/环境/phase/admission/来源集合仍由完整Query Digest绑定，不丢字段或借投影。

assess新增read_context_raw，缺上下文时不能消费native内容或独立来源响应，不保留
旧读取旁路；非本片原有负面和wire前置仍保持。先核q/d与source-cut元数据、显式
context和响应绑定，再综合原owner拒读/失效、ENV负面及已报告unknown/unavailable。
有已知拒绝或未知时不得进入_source_contents/native成员解析。reference-only上下文
明确保持未决且不解析内容，即使调用方附了字节，也不能悄悄升级canonical_content。
只有显式canonical_content路径才继续本地未认证候选字节的完整性校验；缺原内容/
独立响应及未支持来源仍未决，所有匹配恒unverified/unresolved与原七项未证义务。

这种排序只是本地候选验证前置，不是受保护读取或可信授权执行；当前外部来源仍
未接入。真实actor认证、独立handling与BP03最终决定及其当前输入、来源真实性/
当前性、actual closure均未证，不能以context、Digest、label或reported_allowed补足。

## 方案、所有权与验证

复用已准入JSON Schema/$defs、strict JSON/JCS、hashlib与原r29 verifier；标准机制
可验字节/形状/绑定，不能决定可信actor/handling/授权/closure，故只补本seam。
不增package/crypto/服务/SDK、通用认证框架或重复状态机，无新owner/global head。

十六路径唯一writer主会话：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/的CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT155_REVIEW.md；
spec/contract/source_inputs/assessment_environment/的README.md、contract.py、
protocol.schema.json、source_binding.json、run.py、tests/test_contract.py、
tests/test_declaration.py、tests/test_source_cut.py、tests/test_source_read.py、
tests/test_read_context.py。run/source_binding预期保持，原58方法字节保持；只适配原
候选测试的显式context fixture，保原91场景断言，不弱化为通过或补默认权限。
C1三文件/二十CSV、STATUS CT139起历史tail保持；scratch仅本仓库
plans/contract_foundation/.checks/ct155-20261026/，保留原checks。

验证actor/destination/representation改变的旧响应、跨lineage/未知分支/缺字段/自证
字段、无生产默认context，canonical wire/Digest、source/Env/phase/admission仍绑定；
用sentinel/mock证明拒读/失效/unknown/unavailable与reference-only在原内容解析前
返回，且跨上下文响应不能阻成另一个actor的真实事实。canonical-content路径保完整
native验证与所有未证义务，缺源/closure不变N/A。当前与独立无Git跑全部相关接口，
精确r29与admitted工具字节前后核验；不跑未受影响旧53分钟组件、不称真实source/
认证/权限/Conformance/Witness/Gate/物理测试。git diff/show --check、十六真实路径/
symlink/UTF-8/LF/链接、二十三保留文件及历史tail检查。

精确实质candidate独立双审，必要修正后冻结十接口，仅六Markdown状态收口再审
精确最终提交；实际非强推送并核HEAD/tracking/FETCH_HEAD/remote和ahead/behind0/0，
结束自有命令/SSH。C2/U2/C3整体/C4–C7及Memory6/Provider3/approval-use保持开放。

## 停止、Rollback、偏差与风险

输入/baseline漂移、并发writer/越界、新owner/架构含义、scope默认actor、metadata
范围升级内容、候选报告代替真实handling/授权/认证/current、遗漏positive或必要
审查未关闭则停受影响写入；Scope/输入/验证实变先更新计划。Rollback用新显式
提交或独立切片，不改共享历史。当前无Scope偏差，验证/审查结果交付时记录。
接受只限候选context/绑定/前置顺序；真实当前合法读取和完整来源闭包仍是停止后继
正向准入的限制，不由Repository审查或测试升级。

## 当前验证结果

当前105/105、独立无Git105/105通过；原91场景只适配显式synthetic context fixture，
未改其断言，原58方法字节不变。新增14方法含native解析sentinel，证明已报告拒读/
失效/unknown/unavailable、缺context、仅引用范围在原内容解析前返回；不同actor/
destination/表示的旧响应拒绝，完整匹配仍unverified/unresolved与原七proof。
两端launcher完整精确r29/有序ADR/接受记录和admitted runtime/八包字节前后核验
通过，三十导出文件与当前受测内容逐字一致。十六路径/真实路径/链接/UTF-8/LF、
二十三保留文件、历史tail与Git检查通过。主会话核原文/全部改动/调用链/单fault，
精确实质独立双审各0/0/0接受本有限切片，无开放finding；十接口与两端受测字节
冻结一致，之后仅六Markdown状态收口，精确最终状态复核与实际非强推送/四ref
同源核对另行完成。原顺序缺口已复现；无Scope/输入/依赖漂移或隐藏失败。
未执行真实身份/reader/handling/最终授权/Conformance/Witness/Gate或物理测试。
