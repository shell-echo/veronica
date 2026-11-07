# CT295 完整 DCD 声明与 Handling 内容连接

## 状态、目标与权威输入

`accepted / classification-content-binding`。Root 唯一 writer，从已核 clean main
临时锁定 execution baseline 于会话。当前 [CT294](CT294_HANDLING_OPERATION_BINDING.md)
已连接完整 DHD、原 payload、OAD 和 consumer；DHD classifications 仍为 Ref+outputs。
本片补完整 DCD 声明、独立完整期望及其与 DHD 的精确内容边。

权威仍是 [C1 完整 accepted r34](contract_foundation/BLUEPRINT_INPUT_SCOPE.md)，
member06:41–103、ADR-BP03R2-001-R2 的 DCA/DHA 字段、证据和授权方向，以及
member04 的原 source/实际消费边界。对应 [当前 OAD 缺项](contract_foundation/R34_OAD_DISPOSITION.md)
OA-G23–30/31–36/53；[完整 C2/C3 退出](contract_foundation/CONTRACT_CLOSEOUT.md#固定剩余工作包与退出条件)
不变。尚未回复的 r35/r36、Memory/Provider/approval-use owner/key 不补定。

## 候选比较、Scope 与 Non-goals

已核 CT22 data_handling_v1 有完整分类/evidence/registry/policy 模型，但入口依赖旧
r27 kind/ref、CT15 subject、protected fixture DB/current 和固定 jcs-v1 顺序；没有
可独立拿来连接当前 SourceRefCandidate 的完整 DCD codec。assessment_environment
的 ClassificationBinding 仍是 metadata，并非 native DCD body。不能伪造旧数据库、
query 或被信任的 producer 来调用旧链。选新增有限 domain codec 与薄 Adapter，
继续复用 CT01 strict JSON/JCS/Schema、当前 Ref/identity、成熟递归比较及全引用冲突检查；
不重写通用解析/密码学/issuer/current 机制，不引入包、SDK、服务或外部供给。

新独立组件 projection_classification_binding 消费 CT294 六帧及成对的 DCD raw / 独立
ClassificationSelection raw。完整 DCD 有原 DCA、不可变 version identity、完整 request、
classified/unresolved、有序 outputs 和 reason；whole-content Ref 的 Digest 绑定整份
payload，不加自含 Digest 或把原 read payload Digest 借作分类 payload。

request 显式保数据侧 subject、source、lineage、owner、provenance、representation、
classifier policy/registry 精确版本、完整 evidence 序列、coverage dimensions、幂等和
expected-current/显式 first expected-absence。每 evidence item 保 issuer、含原 authority/
identity/revision/Digest 的 Ref、subject/source/representation。未知字段可保明确 gap；
classified outputs 非空、unresolved outputs 为空，已知空 evidence/coverage 不支持 classified。
采用 CT01 identity 对象表示 CT22 的 unversioned data.class tuple；registry revision 独立，
不将 class 当 full/redacted 等处置，也不把候选 identity 当已注册/适用 class。

独立 selection 含 expected_ref、完整 expected_request、expected_outcome/outputs/reason，
不得从收到 body 反填。比较全部已知字段；whole Ref 必须匹配独立选择与 DHD 条目；
source/representation/outputs 对应完整 coverage。处理实际与独立 Handling 期望中所有已知
DCD Ref，既不只挑 actual target，也不裁第二 coverage。成对 body 集合按 exact Ref 解析，
重复/缺项/多余 body 拒绝；运输集合顺序不充当 DHD/policy 的序列。native DHD 的已知 allowed
条目不能绑定 unresolved DCD；负面结果可检查内容而不变准入。gap 不补，已知冲突不被 gap 隐藏。

数据侧 subject/lineage/owner 不从 reader context 推导，owner 不强等 reader；evidence
subject/source/representation 只和所声明的数据侧 context 比较，不据此证明原 source 内容。
数据侧声明与原 projection 的真实对应、evidence native source、registry/classifier policy
producer/current/total order/适用性及原 predicate 仍未证。没有合法来源证据时只称与独立
期望一致，不发明通用 SourceContext、writer、issuer 或豁免来关闭缺口。

本片仅两商业投影普通 read 的内容候选，不是 OAD 自身读取的 Handling/A-B，不增第二 OAD。
既有 CT293/294 接口与全部字节不改；不调用旧 Blueprint accepted/main，不把旧编码重标 r34。
原 source/current/适用性/真实身份、合法取得/独立选择、ordering/atomic use/effect 和完整
C2/C3 仍未闭；不发正式 Contract/Gate/Evidence 或成熟度。SDK/VM/crypto/commissioning/
protected read/effect 安装执行继续关闭。

## 已核输入限制与范围修正

首轮 32 项测试明确暴露旧 r30 ProjectionHandlingClassification.outputs 的 minItems=1：
它不能表达 r34 的 unresolved DCD 空输出，既有 DHD v1 的 gap 也不能代替精确空序列。
已停止该组合路径，先修正本计划；旧验证不覆盖新增编码。另一个失败为 test helper
重复装载旧 binding 导致 Rejection 类型身份不同，需使已固定 fixture 复用同一已准入模块。
首轮失败保留，不计整体通过；不修改旧 schema/code/pins 或弱化正常/负面断言。

新增明确的 unissued DHD v2 内容/选择编码，保原字段和成熟 check/compare/scope/
classification_bindings 规则，仅允许精确空 outputs 以完整表达负面 DCD。新组件直接
复用 CT293 原四帧绑定与上述 native primitives，核 v2 wholeRef/六 scope/完整 coverage，
不造 v1 gap 替身、不裁字段、不伪造 query。v2 body encoding 与 selection encoding 均独立，
不能别名重标 v1 bytes；新组合入口只选该 v2。CT293/294 v1 原入口、全部 bytes/证据保持；
这只是本片内容编码选择，不称全域 C4 归并或实际 producer 已迁移。新测试须覆盖 v2
negative DHD+unresolved/空 DCD 的精确完整内容关系、allowed+unresolved 拒绝、旧 v1 tag
拒绝及原 scope/coverage/owner/gap 约束。独立审查同时核这条有限迁移与未证边界。

## 所有权与 15 路径白名单

Root 唯一 writer：STATUS.md、plans/README.md、本计划；contract_foundation 下
CLASSIFICATION_CONTENT_BINDING.md、CT295_REVIEW.md、ATOMIC_TRACE.md、C2_C3_COMPLETION_PATH.md、
SOURCE_INPUTS.md、CONTRACT_CLOSEOUT.md；新组件下 README.md、run.py、classification.py、
protocol.schema.json、source_binding.json、tests/test_classification.py。私有证据限本任务
.checks/ct295-20261107，沿用唯一恢复 checkpoint；不改 AGENTS、旧组件/表、C1/Blueprint。
必要独立双审继续由未参与实现的 A/B 对精确 candidate 进行；诊断不担终审。沿用显式
default/gpt-6-astra/high 请求，独立运行元数据不可见。只读文件/Git，不写/联网/refs/
运行作者代码测试依赖/副作用/子代理。

## 验证、资源、停止、Rollback

每 raw 64KiB，DCD 对最多 32（完整双 coverage 各最多 16 的既有界），总最多 70 帧/
4480KiB；先核 collection/bytes 上界再 parse。原六帧仍受 CT294 自身资源界约束。
固定当前 r34 工具链和 CT294 原 4 实现/2 fixture 文件；其 16 codec pins 原样复用。
使用 CT281 admitted-tools 精确视图，完整工具 manifest 与 r34 accepted 输入前后准入。

新独立正常/拒绝/边界测试：双 coverage 全 DCD、同 Tenant 不同 reader/data owner、
negative/unresolved、显式 first/current predecessor、whole bytes vs request hash、
错误 owner/version/Ref、数据侧全部字段及 evidence issuer/subject/source/repr 漂移、
同 authority+logical evidence 两 revision/重复 ref/output/coverage、顺序/漏项/多余项/
裁第二 coverage、known conflict+gap、unknown 不填及 replay 不刷新 current、错误下游依赖、
canonical/closed schema/资源上界。预期来自上述原规范和独立固定 fixture，不由映射函数反造。

当前及精确 55 文件无 Git/无旧 Blueprint 包导出只运行本新组件 suite；CT294 原 49 项未变
证据复用，旧 CT22/Environment/SDK/领域 suite 不重跑。核 15 路径、链接、UTF8/LF/AST、
原依赖字节和测试证据、git diff/show --check、独立双审必要 finding；最后发布/处理 PR 并核
本地与实际远端一致。本任务自有无用途导出/生成器按清单清理，保必要证据/既有工具与大制品。

Scope/权威输入漂移、错 owner/反向授权、用 reader 代 data owner/source、隐式自补 gap、
未证 policy order/issuer/current 冒已闭、来源/原 pins 漂移、必要 finding 未闭时先停受影响写入、
更新计划。Rollback 用新显式提交，不重写共享历史。偏差和剩余风险在验证与审查后登记；
必要源事实不具备时保持 open，不以多一层 Schema/布尔值关闭。

## 验证与审查结果

当前及55文件无Git/无旧Blueprint导出各46项新测试通过，完整工具manifest与r34accepted
前后准入。含32份DCD、各16项序列、explicit v2负面空输出及原owner独立性；原49项证据
未变复用、不重跑。15路径、15新增本地链接、UTF8/LF/AST、v2最小schema差异与原6依赖
字节、Git检查通过。首轮原编码限制和fixture模块身份失败保留，不计整体通过。

独立首审同一P2为同 exact evidence Ref 的跨DCD附带声明未联合比较。已先单项实际复现，
修正native/独立期望全部声明的pairwise已知字段比较，不把首条gap当权威示例。六项回归
覆盖一致复用、不同revision、四字段冲突、selection侧冲突及gap-first/运输换序。两路
修正复核各P1/P2/P3=0/0/0，原P2关闭；不运行作者代码测试，复用最终46项证据。该修正
补原完整证据一致性缺口，不变权威/owner。仅有限C3内容边accepted，全域退出和未证保持。
