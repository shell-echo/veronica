# 完整 DCD 与普通投影 Handling 的内容候选

本组件落实 [CT295](../../../../plans/CT295_CLASSIFICATION_CONTENT_BINDING.md) 与
[CT296](../../../../plans/CT296_PROJECTION_SOURCE_CONTENT.md) 的有限 C3 内容边。
依据完整 accepted r34 member06:41–103 与 ADR-BP03R2-001-R2；是 unissued Contract
候选，不是原 source、正式 Contract、平台 Gate 或完整 C2/C3/C4 通过。

## 输入与完整字段

`classification.bind(payload_raw, decision_raw, consumer_raw, selection_raw=...,
handling_raw=..., handling_selection_raw=..., classification_raws=...,
classification_selection_raws=...)` 消费 CT293 的四个独立原始帧，以及本组件明确
版本化的完整 DHD v2/独立 HandlingSelection v2 和成对的完整 DCD/独立 selection。
原六业务 payload 与十二授权 context 保持分开，原 bytes 及 whole OAD Ref 的绑定复用
固定的 operation_payload_binding；不能用检查 query 摘要代替原 payload。

每个 DCD 是 ProjectionClassificationContent：

| 字段 | 内容 |
|---|---|
| encoding/type/authority/identity | 固定 `veronica-projection-classification-content-jcs-v1`、DataClassificationDecision、Data Classification Authority、不可变 version identity。 |
| request | subject、source、lineage、owner、provenance、representation、classifier_policy、registry、evidence、coverage、idempotency_identity、comparison、expected_current_predecessor，全部字段必须存在。 |
| outcome/outputs/reason | classified 或 unresolved、完整有序 data.class identity outputs、原 reason。classified 非空；unresolved 为空。 |

source 是两种商业投影之一的完整 version Ref，不能只给裸 Digest。subject、lineage、
owner 是独立数据侧声明，既不由 reader 填充，也不要求 owner=reader。subject 不从
projection Ref 猜得；provenance、policy/registry 原 source 和真实映射仍需证明。
policy/registry 是精确 version Ref，不从 DCA 名字指定其真实 writer。

每个 evidence item 保 reference（type/原 authority/identity/revision/Digest）、issuer
identity、subject、source 和 representation。每项 subject/source/representation 与
所声明数据侧 context 比较；issuer 与完整独立期望比较，不据名字认证 issuer。
证据按 authority+logical identity 唯一，不能用同 identity 的两个 revision 制造独立性。
同一 exact evidence Ref 在所有 DCD 实际内容与独立期望中，issuer/subject/source/
representation 的已知声明必须一致。每条与此前全部声明比较，首条 gap 不能遮盖后续
两个 known 值冲突；gap 不反填。不同 Ref/revision 的独立记录不被合并。
provenance/coverage/outputs 无重复；classified 的已知 evidence、coverage、provenance
不得为空。保留 caller 的 evidence/outputs 顺序，不排序修复；是否来自 governing
classifier policy 的完整 total order 仍未证明。

data.class 使用 CT01 unversioned Identity 对象的三字段表示，保 CT22 class tuple 的
独立 namespace owner/local identity；不允许把 registry revision 混入 class identity。
名称集合保持 governed-open，这个 shape 不证明已注册、已接受或适用于表示。

comparison 明确选择 expected_current 或 expected_absence；前者需同逻辑 DCD、不同
revision 的原 DCA predecessor 或明确 gap，后者需显式 null。显式 first absence 是已知
比较条件，不计作 unknown；不把 DCD first 规则移植成 DHD first mode。whole DCD Ref
的 Digest 绑定完整 canonical body 的 payload，不内嵌自含 Digest，也不借 read payload
或 request 子集 hash 代替它。

ClassificationSelection 固定 `veronica-projection-classification-selection-jcs-v1`，包含
expected_ref、完整 expected_request、expected_outcome、expected_outputs、expected_reason。
它覆盖完整 native 声明所有可变字段，必须由调用方独立选择，不能由收到的 body 反填。
明确 gap 留在原 request；所有已知字段逐一比较，另一 gap 不遮冲突。

## DHD v2 与精确连接

旧 r30 DHD v1 的 classifications.outputs 最少一项，无法表达 r34 unresolved DCD 的
精确空输出。本组件因此明确使用：

- `veronica-projection-handling-content-jcs-v2`；
- `veronica-projection-handling-operation-selection-jcs-v2`。

v2 保留 v1 完整字段和成熟关系规则，只将每条 outputs 的数组最小项数从 1 改为 0。
v1 tag 在这个新组合入口拒绝；不把 v1 bytes 别名重标，不伪造 gap 替身。旧 CT293/294
入口、原 schema/code/pins 和既有证据原样保留；本片不宣称 producer 已实际迁移或全域
C4 已归并。v2 decoder 复用成熟 native check/compare/scope/classification_bindings，
与原四帧进行 whole DHD Ref、六 scope、完整 coverage 和所有已知 Handling Ref 的连接。
已知 authorized OAD 与 exact denied/unresolved DHD 的矛盾仍拒绝。

新连接处理实际 DHD 和独立完整 Handling 期望中的所有已知 DCD Ref，并保每个原序列。
每份 body 必须有独立 selection、匹配 whole Ref，且 source/representation/outputs 精确
对应 coverage 条目。完整双 coverage 中另一投影的 DCD 也必须提供。成对运输集合按 exact
Ref 解析，不充当 policy 序列；运输对可换位置而不改变原 DHD/evidence/output 顺序。
缺失、重复、多余 body 拒绝；gap 条目不靠额外 body 选定。所有帧联合检查同版本引用冲突。
native allowed DHD 的已知条目不能绑定 unresolved DCD；negative DHD 可与 unresolved/空
DCD 做完整内容核对，结果不变许可。

## 输出、资源与调用者责任

ClassificationContentBinding 包含原 HandlingContentBinding、按原引用出现次序的
canonical exact Ref 字符串/native outcome 记录、declared_gaps 和十类固定未证项。
content_matches 只表示声明内容关系无 gap。没有 permission/current/eligible/admitted/
consume/执行接口。replay 不刷新任何 current、权利、lease、one-use 或事实状态。

完整 DCD body 不等于完整 evidence native source/原 registry 或 classifier policy：
原 producer/authentication/current/合法读取、注册适用性、total order/completeness、原
predicate closure 仍未证。数据侧 subject/lineage/owner 与真实 projection/source 的映射
单列为未证；独立期望也不代替源事实。原九类未证项保持，另加此数据侧映射。未知 scope
或适用性不能按 caller not_required/布尔值豁免，内容 self-consistency 不成为准入。

每 raw 必须是 strict JSON/JCS bytes，最多 65536；DCD 对至多 32，六帧加 64 个 DCD/
selection 帧总最多 4587520 bytes（4480KiB）。所有集合/类型/字节上界在解析前检查。
非法 UTF8、重复 key、非 NFC/noncanonical、额外字段及资源越界拒绝，不 normalize。

run.py/source_binding.json 锁定 schema、CT294 原 4 实现/2 fixture 文件；它们继续验证原
16 codec pins、当前 r34 工具与 accepted 输入。只复用旧 CT22/CT01 机制，不调用其旧
Blueprint accepted/main 或受信 fixture DB。测试只导入已固定的旧 fixture builders，不
发现/重跑它们的 49 项 suite。使用 CT281 admitted-tools，完整 manifest 与 r34 accepted
前后准入；默认 tools 若漂移即拒绝，无安装、网络、SDK/VM/crypto/source read/effect。

本组件只普通投影 read 内容，不是读取 OAD 自身的 Handling 或 A/B。实际 source/身份存在、
独立选择 provenance、认证/current、approval-Credential/其它 predicates、ordering/atomic
use、真实 read/effect、全域 C2/C3/C4 与安装执行前置仍需各自证据。

## 完整原投影内容与数据 lineage

`source.bind` 保留上述 CT295 raw 参数，另收 `source_raws`、`source_selection_raws`。
只解析固定成熟 CommercialGrantContent/CommercialGrantStatusContent；type 只在这两
profile 中分派，encoding tag 不选代码。原 codec 保留 BP03 版本、原 issuer/lineage、
status issuer、applicability upstream-role、闭 schema 和 canonical 检查，不改旧字节/锁。

ProjectionContentSelection 固定 `veronica-native-projection-content-selection-jcs-v1`，
包含 expected_ref 与完整 expected_content。expected_content 是独立选择的完整字面
native payload，不是部分匹配模板；其 whole Ref 必须与 expected_ref 自洽，实际完整
body 与其同内容/Ref。不能从收到 body 反造期望，也不能将 source 内 gap 当另一 body
已知内容的通配符。source 自身明确 gap 可被完整选择，但仍计入 declared_gaps。

whole projection Ref 散列整份 canonical native body；issuer_source/status_source 的
payload_digest 绑定原 BA source，不能代替 projection payload、原 read 或 query Digest。
全部已知 DHD actual/expected coverage、DCD actual/expected source 和原 target 都须有
一份完整 body/selection，包括另一 coverage。运输集合不是源/policy 顺序，缺/多/重复
body 拒绝；同一原 issuer+immutable source identity/revision 的 payload Digest 冲突拒绝。
两个目标可以是独立原 Grant/status，甚至同一 native profile 的不同投影；不虚构 spawn 配对。

每个 DCD actual/expected request 的 source 精确解析到 body，再比较该 body.lineage 与
数据侧 request.lineage；已知不符拒绝，另一 DCD 的 gap 不遮冲突，也不从 body 填其 gap。
所有原六帧/DCD/source/独立选择联合核同版本 Ref 冲突。没有调用旧 spawn query/
authorization/cut workflow；原 source-key 一致性不强加旧 Grant/status 配对相等关系。

SourceContentBinding 仅含 ClassificationContentBinding、canonical exact source Ref
字符串、gaps 与原十类未证项，content_matches 只说明内容无 gap。完整 body 证明所给
bytes 的关系，不证明原 producer、原 BA source/status payload、认证/current 或可读取。
observation/verification reason、freshness/expiry/supersession/revocation Ref 不代替原证明。

数据侧 `projection ↔ 独立source选择 ↔ DCD.lineage` 与 reader 的 OAD/consumer/actor
授权链分别保持。target 投影不是 reader 能力祖先；不移植旧 spawn 的 lineage 相等规则，
不从 writer/issuer 推 data owner，也不宣称跨 Principal 商业投影读取已合法。两套 scope
间实际访问适用性与原 predicate 仍未证；Conversation/Memory privacy 规则不提供该许可。
native body 没有独立 data owner/subject 字段，其真实映射仍 open，不造 SourceContext 补足。

每帧仍64KiB，source 对最多2，合原32对DCD至多74帧/4849664 bytes（4736KiB）。
集合/bytes 界先于解析；原70帧子界同时保持。schema 只追加此 selection 定义，更新自身
pin，原 DCD/v2定义、classification.py/原46测试及依赖 pins 不改。共享 schema/launcher
入口改变，故当前组件合跑原46与source新测试；旧 capability/CT22/Environment/领域
suite 不跑。无 Git 精确57文件导出同样运行当前组件；工具/r34 accepted 前后准入保持。
