# 当前r34有限Kernel Scenario内容与消费边界

## 输入与当前交付

[CT282独立计划](../CT282_WITNESS_SCENARIO_CONTENT.md)在
[完整accepted r34 C1](BLUEPRINT_INPUT_SCOPE.md)下组合
[既有branch关系](WITNESS_BRANCH_BINDING.md)，机器入口仍在
[同一source_inputs组件](../../spec/contract/source_inputs/witness_branch_design/README.md)。
旧CT46/47、CT281单帧算法/schema/20项测试、32CSV及Blueprint/C1保持。
复用CT01严格JSON/JCS、现有r34全包/接受预期核验和既有工具准入，不引新包。

本片是该有限profile的整体typed设计内容及已声明成员/逐行关系闭包，不是
全域语义穷尽、真实Scenario发行或current。原
[member10](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/10_KERNEL_WITNESS_AND_EVALUATION.md)
第12–18行设计字段、19–21行后继执行身份、25–60行覆盖、90–109行结果/
运行前置分别适用；[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
第209–248行高层输入/输出/phase不混同。有效ADR-BP05-001-R1完整载荷3360–3389
及member09规范zero target保持。Git/目录/本片测试不是领域权威或Gate证据。

## 当前字段与原义务的正反向处置

原入口见[bp05_obligations.csv](traceability/bp05_obligations.csv)。O-05-0002
至0022是原表21行字段分组，Blueprint与ADR在首行合列，不据wire字段个数
制造一个新的全域atom总数。下表只记录该组当前机器表达，原状态/来源不改名。

| 原行/当前要求 | 当前机器关系 | 仍未证部分 |
|---|---|---|
| 0002 exact Blueprint/ADR | root.blueprint固定r34/BP05 ADR，adrs精确有序完整60；branch共用精确Blueprint；按全包及独立接受预期核输入 | 架构接受不是domain source/current或执行许可 |
| 0003 exact Contract | root.contract及所有definition的exact Contract/member/Digest一致，跨帧同版本Ref或definition不得改type/issuer/Digest | 当前Contract内容及各definition原生语义/真实性、真实required closure未证 |
| 0004 purpose | purpose绑定不可变definition；完整独立期望锁其选择 | 实际purpose适用性/许可由原owner另核 |
| 0005 subject class | 当前有限profile显式kernel | 不形成永久Scenario enum或Applicability裁决 |
| 0006 fixture/source revisions | fixture与sources保完整immutable Ref，分支fixture精确同根；不复制输入事实 | native content/cut、合法读取与current未证 |
| 0007 deterministic setup | 显式step/definition/after，ID唯一且after须在前；不接受未来依赖或环 | step实际执行与语义确定性未证 |
| 0008 ordering | 显式ordering definition及数组顺序固定 | policy合法来源/值语义、实际执行顺序未证 |
| 0009 subjects/lineage | required_subjects区分planned/existing；声明两产品及四scope关系，观察subject须列入声明集 | 非真实Lineage父链/namespace/current证明，不给身份或访问权 |
| 0010 applicable obligations | 十五当前coverage key各有独立definition及行帧；branch义务与行引用双向一致 | 不等所有named positive/adversarial predicate语义充分或total Applicability |
| 0011 observation interfaces | branch保interface/source definition及owner/boundary/subject；行显式选本branch内观察ID，结果/absence各自原边界核 | 三信息层标签不证明原源/collector/接口许可或现场观察 |
| 0012 positive branch | 每行选至少一个positive branch，成员身份/Digest与自己的完整outcome选择精确 | actual positive observation/结果未执行 |
| 0013 negative branch | 每行选negative及自己的expected/effect/observation，不能只凭共享branch存在 | 原domain拒绝/未决与完整无effect证明未执行 |
| 0014 fault branch | durable recovery另须fault；可明确选择其它fault分支 | 其它场景fault是否充分、真实注入/恢复待domain/evaluator定义及执行 |
| 0015 expected outcomes | 每行保完整selected对象，须等于该exact branch中同ID对象；含value/definition与自身原owner/观察关系 | 值/definition非空不证明原predicate真值或其完整编码 |
| 0016 allowed unresolved | 行显式选alternative，所有已声明alternative须有反查，无隐含全branch继承 | 实际哪些允许、原predicate结果仍未证；unknown不变passed |
| 0017 evaluator | 显式definition，sampling选择在内容中固定 | evaluator/threshold/repeat-policy值的合法issuer与native语义未证，不由Scenario签发 |
| 0018 resources | resources definition及有限max_steps字段绑定 | codec上限不是实际内存/CPU硬界，OS/运行前置未闭 |
| 0019 isolation | isolation/handling definition固定 | 真实隔离/当前Handling及其它BP03/BP04前置未证 |
| 0020 cleanup | owner/procedure/completion均是独立definition要求 | 没有actual cleanup complete事实，不把定义当完成 |
| 0021 rollback | rollback definition固定 | 实际rollback行为/权限、物理副作用收敛未证 |
| 0022 stopping | stops明确、有界、去重 | 实际触发/enforcement及合法终止/未决处理待原consumer |

反向每个机器字段均归上述设计组或member01高层/本文后继完整性要求。
environment是原member10/11的精确设计输入，非第十GateSubject；validity、
sampling/seeds/fault schedule/uncertainty是执行前固定的policy选择/编码，不
产生可信clock/current或测量结果。manifest/row/member Digest是当前typed
内容完整性编码；有限数组/字节/整数范围不变成运行政策、owner或全局CAS。

## 多帧与逐行闭包

root逐个绑定branch的完整设计身份/Digest，以及十五coverage row的key/
definition/Digest。每个CoverageRow另成canonical帧，含自身branch选择的
完整身份/Digest、expected/allowed-unresolved/prohibited-effect对象及观察ID。
行帧被root摘要固定，branch帧被同一root成员固定；局部ID仅在该exact branch
解释。所有成员必须显式提供、与声明数量/顺序/字节摘要精确相同；缺/额外/
重复/换序/错摘要不派生typed Scenario Ref。跨root/row/branch核同版本Ref及
同Contract/member definition不可重绑定，不能只累加单帧通过。

每行所选obligation确属该branch；selected对象完整等于native branch对应对象，
其实际引用观察须列在本行选择中。反向每个branch声明的obligation/outcome/
alternative/effect/observation均须有行引用。共享branch合法，不能按裸ID借
另一branch或让一行默认继承另一行的关系。每行positive/negative、durable
fault、operability telemetry与全profile三信息层分别核，不以E2E/总test数替代。

所有observation/outcome/alternative/effect主体须列入根required_subjects及
lineage约束，包含null absence的effect。negative/fault每行还需自己的effect
要求；null observation仍是未选absence，不豁免主体声明。
返回限定到row+branch+effect的gap，whole match不删除它。BP03 OAD denied与
BP01未创建WorkOrder等各自原owner继续分开；不会默认同owner。行的definition
仍未解析为全部domain谓词：若actual与expected共同选择了不充分的要求，本片
不会证明其充分性。独立期望及语义evaluator仍不可省，当前不称所有Kernel行为覆盖。

根/row/branch每帧均沿用原64KiB/depth32解析，最多64branch+15row与root合计
2MiB。为保留完整关系而拆帧，不删除字段、放宽parser或自写大JSON路径。
typed whole Ref只在完整closure验证后由canonical root派生；root已绑定全部
子Digest，不能接受任意dict hash/缺成员fallback。Ref仍为未认证未发行候选。

## source/current、phase和consumer/App责任

| 阶段/consumer | 必需规范关系与失败边界 | 当前状态 |
|---|---|---|
| Scenario内容assembler | 独立选择完整root/成员/行规则及精确输入；planned身份不是已发行事实，不预存future execution/cleanup成功 | 有typed声明与成员/关系校验；domain definition语义、原source真实性与完整性仍待 |
| Scenario source与消费reader | 验原issuer/namespace/lineage、native内容/cut、合法披露及各原输入适用current/expiry/revocation/drift；请求绑定exact source/内容/消费上下文，不信自身摘要/标签 | 原Scenario自己的current含义尚待上游选择，不能从本待办推出；完整验证关系仍是C3缺口，服务未部署本身不阻已明确设计编码 |
| Applicability consumer | exact subject/scenario/accepted target的total mapping及owner，positive N/A rule须真实满足；缺mapping/unknown/stale停止正向结果 | 不发分类；zero target只零extension成员，十五Kernel设计关系不豁免 |
| 实际test/Witness executor | 现场已有MinimumTestAdmission、当前BP03、resource/data/environment及合法观察接口；逐次新execution ID，精确绑Scenario/subject/implementation/inputs | requirement定义不是已有OAD/admission/执行；真实producer/App与原policy/native输入待闭，继续关闭 |
| branch evaluator/Result consumer | 同exact execution的原owner outcome与全部required absence/cleanup，各自来源/auth/current有效；failed/unresolved不可被多数/历史掩盖 | 本片只保设计所选要求；实际evaluator/原事实/current/native predicate与单branch verdict仍待，不由Scenario代签 |
| 后继/重放 | 独立期望固定root及所有member Digest；变化重估适用性，新执行保历史；内容重放只回同局部知识 | 比较始终unresolved/四false，不刷新current、恢复use/资格/执行或新增通用successor/CAS |

这些未闭规范关系逐项保C3，而非只写归App后移走。实际producer、受保护
reader、密钥/存储/执行器和物理effect由各原owner/App实现；Contract仍须补
typed source/current/合法消费与domain定义内容协议。完整C2/C3、三组owner
恢复/r35决定及C4–C7按原退出条件继续，不被本片字段或内容闭包替代。

[CT283语义提案](SCENARIO_SOURCE_SEMANTICS_PROPOSAL.md)修正待办解释：r34
明确immutable issuer，未选定Scenario自身的mutable current/替换/撤销事实。
上表所需原输入current保持，不能据旧reader文字反向授权一个Scenario
current store。新建议exact immutable selection、完整注册及设计有效期边界
仍待owner决定；普通Scenario读取必须有自己的完整Handling/OAD链，不能
借OAD A/B或复用该OAD的Handling。私有r36与49未执行要求不改变本codec
及其原有效测试，不提升source认证/C2/C3或运行准入。

## 验证范围

新增Scenario suite当前/34文件最小无Git各21项通过（4.508s/4.498s），
正常组合31branch/15row；完整r34/60 ADR/包外接受预期与既有工具/八包原
准入前后检查通过。CT281 branch.py/schema/20测试字节不变，原有效证据复用。
首次正常root超64KiB整次失败，不计通过；拆帧后旧负例仍只检查root encode，
已改到whole Ref API核实际row未知字段。两路首审各0/1/0同一null effect主体
漏核已修正，新增根未声明拒绝/声明后保gap，21项覆盖修后内容；旧20项不
冒充新增差异验证。没有执行原153领域case、
真实SDK/VM/Witness/Conformance/Gate。
[实质独立复核](CT282_REVIEW.md)各0/0/0、原P2关闭，不预称全部C2/C3通过。
