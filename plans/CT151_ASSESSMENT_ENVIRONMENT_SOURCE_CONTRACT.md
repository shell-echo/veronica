# CT151 C3 Environment 来源读取与阶段绑定接口

## 状态、范围与所有权

`accepted / environment-source-interface-baseline`。所有者授权本片核实、实施、验证、独立
双审、提交并推送。当前分支及三棵树已核；execution baseline在可见任务上下文固定，
tracked/index干净，原checks保留。主会话唯一writer，负责范围、设计、实现和验收；
两位未参与写入者只读审精确candidate。沿用已接受的preset型号元数据观测边界，
agents.enabled=true、multi_agent未显式关闭；不改配置或递归委派。

C2完整2,813源已有处置。Memory6、Provider3原事实初发、approval-use原子writer/key
仍需原Blueprint-BP01/BP02/BP03澄清；C3不能补定。全域来源认证、原owner当前读取、
失效和阶段消费亦未兑现。首片只选B19 Environment来源读取的**机器接口与条件校验**：
原ENV issuer已明确，不依这三组未决writer。不是Environment producer/状态机或真实
source proof服务，不关闭C2/U2、C3全域或Application进入条件。

## 适用输入与实际可达范围

根AGENTS→STATUS→plans索引/本计划→C1三声明、CONTRACT_CLOSEOUT、ATOMIC_TRACE。
唯一架构输入为完整accepted r29十五成员/六十ADR，精确信任见BLUEPRINT_INPUT_SCOPE。
直接规则为member00身份/引用及权威分离、member01单owner/独立当前消费、member11
Assessment environment ownership and exact matching、member09 Restricted test
admission及ADR-BP05-002-R1/BP00-004-R2。C2仅作追溯导航，不提供新领域含义。

ENV只拥有声明及自己的current/replacement/revocation；Contract/App/BP02/BP03/BP04
底层事实保持原owner。自己的head/Digest命中也不能排除支持来源撤销或漂移。所有
restricted test（含非Witness）执行时须核同admission精确环境；发行/查询时快照不代
执行时current。Scope/purpose/lineage、内容引用、来源闭包及实际phase分别核，不以
相同hostlabel、历史manifest或scalar permit代替。

本片定义有限principal-scoped读取wire profile，使用明确BusinessApplication、
ClientApplication、Tenant、Principal规范身份元组；其他scope在此profile为unsupported，
不新设平台scope集合或推N/A。只支持restricted-test-admission与restricted-test-execution
两个读取用途。admission阶段不预存未来测试execution或admission决定；execution阶段
须绑定既有MinimumTestAdmissionDecision引用及其原环境引用。该引用的真实发行、
完整内容与其他准入/授权前置不由本接口自证。

请求明确选定既有EnvironmentRef、scope/purpose及required支持来源引用序列；读取
候选绑定完整请求Digest、本ENV声明投影、current/head与逐支持来源状态/原cut引用。
规范序列不排序修复，同一精确版本身份重复/不同Digest或缺/多source均拒；不把所有
immutable来源修订强加一个global current-head。缺read、
unknown/不可达/撤销/drift阻正向条件匹配。EnvironmentRef仅为既有EnvironmentRevision
的引用编码，不是新fact/issuer。读取投影不是Environment canonical content或其Digest
证明；本片不重新定义完整EnvironmentRevision字节格式或哈希任意dict冒充它。

接口输入全按未认证候选处理。即使全部结构与绑定匹配，也只返回不可作平台事实的
`conditional_match`及明确未证义务；**真实来源/当前性/完整闭包/授权/执行资格均未证**，
不得输出可消费current、准入、Gate或授权成功。source reader的Application责任包括
原issuer认证、完整原声明闭包解析、各原owner在实际消费边界的current/失效/授权读取、
受保护引用合法解析与传输/重放/观察顺序。这些义务不由candidate字段、Digest、自称
signature、时间戳或fixture满足。本片正例只证编码/条件逻辑，actual source proof保持开放。

支持来源引用的首个wire子集仅ContractRevision及Application lock/baseline/integration、
DeploymentRevision五类，按member11已有原owner分别编码；其他type在本接口显式
unsupported，不推无义务或N/A。source report只声称本精确版本在该边界reported_usable，
不是对所有immutable修订建立global head。cut_token是未解析的受保护来源定位符，
不是typed cut proof；完整原cut解析/认证与来源闭包仍未证，不能据此做positive消费。

## 实现取舍与非目标

复用已准入JSON Schema 2020-12、rfc8785与CT01严格JSON/JCS通用primitive；不重造
parser/serializer，不引依赖或crypto。通用标准不能选择原owner、证明current或定义
phase关系，故仅补本seam的schema和短小条件验证。旧environment_v1仅为只读素材，
其r27 source/投影owner不沿用；不复制其状态机/fixture seal或改旧pins。新source_inputs
是C1已选B19的缺项接口，不新增第111个候选、不改变110项处置或发行Contract。

不实现签名/认证、持久current/CAS、源发行/替换/撤销、Outbox/Inbox或物理资源/测试。
不选framework/存储/真实服务或收费设施。不迁移旧r26/r27/r28代码，不保持未上线私有
格式兼容支路；C4按唯一实现选择后消费此接口，C5另发行完整成员。无Conformance/Gate/
Witness/完整Application/生产通过，不创建新的平台Gate/Evidence或ProjectControl schema。

## 十二路径白名单

唯一writer主会话：STATUS.md、plans/README.md、本计划，以及
plans/contract_foundation/CONTRACT_CLOSEOUT.md、SOURCE_INPUTS.md、CT151_REVIEW.md；
spec/contract/source_inputs/assessment_environment/下仅README.md、contract.py、
protocol.schema.json、source_binding.json、run.py、tests/test_contract.py。
不写C1三声明、九域十八CSV/表及surface_review/source_backlog，不改旧candidate/tools/
Blueprint/AGENTS。此前源分解与C1共二十一文件、两个全域CSV及STATUS从CT139起历史
tail保持。临时证据限plans/contract_foundation/.checks/ct151-20261026/，原checks不清理。

## 验证与接受

新schema本地引用、标准validator、严格UTF-8/NFC/JCS/长度/深度/类型和精确closed shape。
有源正反例验证phase、不预存future output、existing/planned区分、issuer/scope/purpose/
request-Digest/ref/current/head/source closure各单fault、撤销/unknown/失效、旧请求回执
与非Witness执行场景；匹配结果始终保留未认证/未授权/无Gate结论。测试只用明确synthetic
候选，不称真实认证。无网络schema检索/文件抓取、runtime隐式加载或untrusted callbacks。

通过已admitted工具字节验证后运行定向unittest；完整r29包外固定信任在当前与独立
无Git导出各消费一次，导出复制仅必要源码/原包/通用依赖，工具显式指向原已准入
tool-root。记录命令/结果/代码状态，区分接口测试、未执行平台case和仍开放的App证明。
检查真实路径/symlink、十二路径、文档链接/计数、保留文件/历史tail及git diff/show
--check；不跑未受影响约53分钟旧组件。主会话亲核全部改动与原source/case断言，
精确实质candidate独立双审，必要修正后仅Markdown状态收口，复核最终candidate，
再非强推送，核HEAD/tracking/FETCH_HEAD/真实remote及0/0，结束自有命令/SSH。

## 停止、Rollback、偏差与剩余风险

未明owner/新领域含义、source/基线漂移、越界/并发写、把conditional_match改成source
认证/current/授权或Gate通过、漏原支持源current或省非Witness执行、试图补三组writer、
必要审查未关闭时停受影响部分。输入/Scope/验证实变先更新计划，不以旧结果覆盖。
Rollback以新显式提交或独立索引切片，不改共享历史。

本片只能接受接口编码与条件规则，真实ENV reader/多owner supporting reads、认证/
current freshness/失效/授权、完整原声明内容解析、C3其余来源与phase、C4–C7仍开放。
偏差和实际审查结果在本计划与复核页更新，不把Git身份或命令历史回填为架构输入。

## 实际验证与当前状态

接口当前31/31、独立无Git导出31/31定向unittest通过；两端由launcher消费完整精确r29
并在测试前后核已admitted runtime/八包字节。测试源码、schema、source pins及通用
依赖与导出快照逐字对应。十二路径/真实路径/链接/UTF-8/LF、二十三保留文件、历史
STATUS tail及Git空白检查通过。主会话核三组原writer阻塞原文及完整本片代码/case。
无实现范围偏差。未执行真实source reader/认证/physical test、平台Witness/Conformance/
Gate或旧组件全量；31项只证明接口/条件逻辑，C2/U2与C3 source proof保持开放。
修正版精确实质双审各0/0/0；实际Git交付另核。

## 必要修正与复核

首轮authority为0/0/0，semantic为0/1/1，仍未双审接受。真实无cut的unknown/unavailable
不能被wire迫使填旧值；同范围按status允许explicit null gap（invalidated亦可缺cut），
仅reported_usable要求非空locator，并补各状态单fault。用标准$defs/allOf复用身份和
引用/phase结构，消除七份版本身份复制与未用定义；不改每type原owner/space/closed shape。
输入/Scope/十二路径不变；新schema组合影响完整接口解析，重跑全部定向当前/无Git，
旧28项结果只保留为前版证据。真实proof/授权未证及三组owner阻塞不变。

修正版当前31/31、独立无Git31/31通过，launcher两端前后核admitted工具字节及完整
精确r29接受。新增null gap/usable-null拒绝及共享身份各独立wrong-space/extra-field
反例；549行schema复用标准defs，原per-type常量及closed边界保持。十二路径/二十三
原文件/历史tail和空白检查通过。修正版精确实质双审各0/0/0，未扩展真实source证据范围。

## 接受范围与最终复核

修正版精确实质authority与semantic独立复审均0/0/0；主会话核全部目标/源/代码和单项
反例。六接口文件受审字节冻结，仅六Markdown接受状态收口，再审精确最终提交。
31+31测试只证明有限wire/条件逻辑，当前source真实性/当前性/完整闭包/授权仍未证。
C2/U2、Memory6/Provider3/approval-use与C3其余proof及C4–C7保持，未运行平台case/
Conformance/Gate/真实Witness或旧组件全量。非强推送、真实remote一致、命令及自有SSH
结束另核；Repository接受不是平台成熟度。
