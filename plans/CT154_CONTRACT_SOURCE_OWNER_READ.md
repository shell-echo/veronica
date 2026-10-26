# CT154 Contract 原 owner 来源读取候选

## 状态、范围、权威输入

`accepted / contract-source-owner-read-baseline`。所有者授权核缺口/可达范围、独立计划、
实现验证、独立双审、提交并推送。当前branch/HEAD及三棵树已核，execution baseline
临时锁定于可见任务上下文；tracked/index干净，仅原checks保留。主会话唯一writer，
独立reviewer只读、不再委派；沿用已确认同preset观测限制，不改代理/模型配置。

根AGENTS→STATUS→plans索引/本计划→C1 CONTRACT_DECLARATION、CANDIDATE_DISPOSITION、
BLUEPRINT_INPUT_SCOPE、SOURCE_INPUTS、CONTRACT_CLOSEOUT与ATOMIC_TRACE。架构唯一
完整accepted r29十五成员/六十ADR；直接核member00身份/权威分离、member01原事实
owner及read-model排除、member08 append/versioned纪律、member11 ContractRevision
typed内容与Environment原source/current/invalidation，及BP00-004-R2/BP05-002-R1。
旧candidate只复用已锁JSON/JCS工具，不补架构含义。C2表仅导航，二十三原文件保留。

## 已核缺口与本片选择

CT153已能解析Contract原生内容候选、绑定原immutable cut；Environment仍只消费ENV
代报的source_reports，没有独立Contract原owner读取响应入口。真实Contract issuer、
受保护reader/认证机制与合法读取/handling尚无；真实required/传递成员闭包、其他
四类App及BP02/03/04来源也未闭合，不能用Blueprint接受或fixture补成真实来源。

选定**单一ContractRevision的来源读取请求/响应候选及Environment真实调用接入**。
这不是来源发行或可信读取实现。Contract revision authority保原内容角色；ENV只拥有
其声明与自身current，不代签来源。读候选不是新fact/current-slot owner、BP03授权
决定或平台Gate。不可为immutable Contract强造global-current head或latest版本规则。

## 封闭协议与调用不变量

ContractReadQuery固定encoding，绑定完整canonical Environment Query Digest、
精确ContractRevision Ref及原whole-content immutable cut（已选codec/自身Digest）。
完整Query Digest涵盖Environment/scope/purpose、phase、request_id、来源集合及适用
admission；不重复或投影掉消费上下文，也不把Digest当nonce真实性/认证/新鲜度证明。
构造器只接受Query已列的精确source，不允许跨source/type/Digest/版本替换。

ContractReadCandidate固定encoding/原issuer，绑定独立来源请求Digest与精确source，
分别携带reported_usable/invalidated/unknown/unavailable、read_access的reported_allowed/
reported_denied/unknown，以及opaque消费现场cut_token。仅reported_usable要求非空
token，其他允许null。read_access只报告读取检查的候选知识，不发行BP03决定，
reported_allowed不证明合法读取/处理或实际actor/角色/认证；不能输入authenticated/
authorized/Gate/current head等自证字段。无签名/服务或新依赖，不读取/执行locator。

assess另收显式来源响应bytes tuple，逐条核canonical/原kind/owner/精确source/请求
Digest/声明原cut，拒重复、多余、错绑。必须先消费所有已提供响应的绑定，再综合
负面/未知；不能让另一unknown/unsupported或ENV“usable”掩盖来源invalidated或
reported_denied。原owner负面候选只阻本次候选匹配，不写成真实撤销/授权事实。
ENV自己的撤销/错绑/失效守卫保留；来源unknown/unavailable/read_access未知保持
unresolved，不从token/历史字节猜positive。来源fresh token不等同原immutable cut，
不建立跨source全局水位或序列；所有正面报告仍需真实当前受保护读取及认证。

已选原native内容/cut完整时，独立来源响应是必需输入；缺失仍unresolved，不保留
只凭ENV代报绕过此义务的路径。响应不能替代原native内容，完整原source/声明集合
仍由现有链核；所有本地匹配仍未认证/unresolved，保原七项未证义务及无授权/Gate
结果。原CT153相关断言只按新增必要输入更新原因，不弱化unresolved/拒绝边界。

## 非目标、方案取舍与所有权

复用已准入JSON Schema/$defs、CT01 strict JSON/JCS、hashlib及原r29 verifier；成熟
机制负责字节/形状/摘要，不能提供原owner/可信角色/当前读取语义，故仅补本seam
请求/响应绑定和失败路径。不引crypto/服务/SDK、通用验证插件或重复状态机。
真实来源签发/认证、actor/权限/handling规则、reader网络/持久服务、实际required/
传递闭包、其他原生类型、C4/C5最终成员、Conformance/Witness/Gate/物理/生产均非
本片。Memory6/Provider3/approval-use继续返原Blueprint；C2/U2/C3整体/C4–C7开放。

十五路径唯一writer主会话：STATUS.md、plans/README.md、本计划；
plans/contract_foundation/的CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT154_REVIEW.md；
spec/contract/source_inputs/assessment_environment/的README.md、contract.py、
protocol.schema.json、source_binding.json、run.py、tests/test_contract.py、
tests/test_declaration.py、tests/test_source_cut.py、tests/test_source_read.py。
run/source_binding预期不变。C1三文件/二十CSV及STATUS CT139起历史tail不变；scratch
仅plans/contract_foundation/.checks/ct154-20261026/，保原checks；无其他writer。

## 验证、停止、Rollback与风险

覆盖跨Environment/scope/purpose/phase/request/admission/source集合改变后的旧响应、
错issuer/type/ref/Digest/cut、自证字段、重复/多余/缺失响应、负面先于unknown、ENV
usable不能替原owner、失效/拒读/unknown/unavailable及null token、响应不能替内容、
fresh/immutable cut分离、完整匹配仍未认证。保原76相关场景，只适配新增必要输入；
当前和独立无Git跑全部相关接口，完整精确r29及admitted工具字节前后核验。
不重跑未受影响旧53分钟组件，不称真实来源/Conformance/平台或生产测试。

git diff/show --check、十五真实路径/symlink/UTF-8/LF/链接、二十三保留字节/历史tail。
精确实质candidate独立双审，必要修正后冻结九接口文件，仅六Markdown状态收口并
审精确最终提交；非强推送，核HEAD/tracking/FETCH_HEAD/实际remote及ahead/behind0/0，
结束自有命令/SSH。不将Repository接受或协议匹配提升为平台结论。

输入/baseline漂移、越界/并发writer、新owner/全局head/新架构含义、以报告label或
Boolean当真实认证/handling/current、遗漏仍positive、必要审查未关闭则停止受影响
写入；范围/输入/验证实变先更新计划。Rollback用新显式提交或独立切片，不改历史。
当前无Scope偏差，验证/审查实际结果交付时记录。当前最大限制是真实来源及受保护
认证/当前读取未实现，不能据本片关闭真实闭包/原义务或开始Application输入锁。

## 当前验证结果

当前91/91、独立无Git91/91通过；原76场景保留，两个原原因断言按新增必要响应
适配且未认证/unresolved断言保持，原58方法字节不变；新增15方法覆盖全部新边界。
两端launcher完整精确r29/有序ADR/独立接受记录与admitted runtime/八包字节前后
核验通过，二十九导出文件与当前受测内容逐字匹配。十五路径/真实路径/链接/
UTF-8/LF、二十三保留文件、历史tail及Git检查通过。主会话核原文/完整改动/调用链/
单fault断言；精确实质独立双审各0/0/0接受本有限切片，无开放finding。九接口与
两端受测字节冻结一致，之后仅六Markdown状态收口，精确最终状态复核与实际非强
推送/四ref同源核对另行完成。首轮91通过后只补source集合变化的旧响应
反例，最终91为补测后当前/无Git组合，无失败隐藏或Scope/输入/依赖漂移。
未执行真实reader/签发/认证/权限、Conformance/Witness/Gate、物理或旧组件全量。
