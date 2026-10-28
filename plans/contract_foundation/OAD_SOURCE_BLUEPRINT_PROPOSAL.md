# OAD 来源读取：未发行的精确 Blueprint 提案

这是 [CT179](../CT179_OAD_SOURCE_BLUEPRINT_PROPOSAL.md) 的非权威、发行前提案。
**以下是后继候选 writer 的拟议身份/路径，尚未发行/激活；新规范包不存在。**
当前独立提案计划内的 ProjectControl 写入，不等于激活 successor 候选 writer。
当前仍只选择 [完整 accepted r30](BLUEPRINT_INPUT_SCOPE.md)。本页不是 Blueprint、
实际根信任、读权限或接受记录。[现有缺口](OAD_SOURCE_AUTHORITY_GAPS.md)的真实正面
实现仍受阻。所有者对零问题审查后的精确提案另行发行，才允许写入下述候选路径。

## 精确拟议身份与协议

| 项 | 唯一拟议值 |
|---|---|
| Successor BlueprintRevision | `veronica-blueprint-kernel-v1-revision-0031` |
| 新 Decision Revision 1 | `ADR-BP03-001-R3`，原位替换当前有效 `ADR-BP03-001-R2` |
| 新 Decision Revision 2 | `ADR-BP03R2-001-R2`，原位替换当前有效 `ADR-BP03R2-001-R1` |
| metadata_version | `veronica-blueprint-standalone-successor-metadata-v1` |
| Blueprint canonicalization | `veronica-blueprint-standalone-successor-c14n-v2` |
| ADR canonicalization | `veronica-adr-c14n-v2` |
| Digest algorithm | `sha-256` |
| physical_representation | `standalone_snapshot` |
| 既有后继接受格式／c14n | `veronica-blueprint-acceptance-v1` / `veronica-blueprint-acceptance-c14n-v1` |
| 新 packaging / read wire / crypto 协议身份 | 无；不选 source-read wire 或密码机制 |
| canonical package path | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031` |
| 唯一 noncanonical helper path | `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/verify_revision.py` |

编号只表示本次具体拟议值，不以数字、ADR family 或目录顺序推断替换/权威。
不发行第三个 ADR、新 actor 分支、身份空间、Kernel 类型、事实 authority 或公开
surface。source trust/read-policy 是既有 BP03 授权策略职责的细化；各原事实/证明
writer 保持。具体内部表示仍须适用原 Kernel admission/身份规则，不能据本提案
自动成为 Kernel Core。若方案实际需要额外身份/协议/member/path，必须换提案重审，
不能在发行后由 writer 自补。尚无 successor 内容 Digest，也不伪造一个未写包的 Digest。

## 十五个有序 canonical members

下列顺序及完整相对路径均属于本次发行请求；不通过目录发现增加成员。

```text
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/00_ARCHITECTURE_BASELINE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/10_KERNEL_WITNESS_AND_EVALUATION.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/11_ARCHITECTURE_ACCEPTANCE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/12_EXTENSION_AND_KERNEL_FREEZE.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/DECISIONS.md
spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0031/README.md
```

未来包本地 inherited declaration 采用当前 r30 的**有效**六十项，不能沿用 r30 的旧
inherited 比较表。effective 仍六十项，两次显式 replacement 按 inherited 位置排列；
其余58项身份/Digest/payload/相对顺序逐字节保留。没有追加 ADR，旧被替换 payload
不混入 effective 集。所有当前有效语义完整本地提供，旧包/Git 不是验证源。

## 完整后继 writer path set：24 路径

以上十五成员和唯一 helper 共十六路径，另加下面八路径，**恰好24**。本节不会
激活路径；owner 另行发行后，还须先在索引建立该候选实施计划，再由唯一 writer
写入。未列路径保持；尤其旧 r30、C1/CSV、Contract 与工具锁、AGENTS 均不写。

```text
STATUS.md
plans/README.md
plans/CT180_OAD_SOURCE_BLUEPRINT_CANDIDATE.md
plans/contract_foundation/CT180_REVIEW.md
plans/contract_foundation/SOURCE_INPUTS.md
plans/contract_foundation/CONTRACT_CLOSEOUT.md
plans/contract_foundation/OAD_SOURCE_AUTHORITY_GAPS.md
docs/README.md
```

候选包不含 `ACCEPTANCE_RECORD`，也不创建包外 trusted tuple、C1 选择或实际信任
密钥。helper 只做显式选定包/ADR一致性和 transient fixtures，不实现 source read。
候选实质包括十六包文件及文档索引；冻结后只更新七份状态/计划页。本文保持为
发行依据，**不在后继 writer set 中**，不得由后继 writer 改写已发行的选择。

## 有限语义设计（待写入新候选，不是 r30 现有许可）

### 1. 独立治理输入是真实起点

既有 BP03 Authorization Authority 治理版本化 source trust binding 与受限 source-read
policy；原 Lineage Authority 认证既有 OperationActorRef，原 source owner 认证其原
事实/证明并执行自己的披露约束，不能由 BP03 代写分类/Handling/身份事实。

首次信任、read policy 和每次轮换/撤销来自原 authority 边界的**独立可信治理预配**：
具名既有认证治理 actor、exact authority/scope、版本/epoch 与当前处置均由该边界
核准。该输入是本协议的信任前提，不能从待读 OAD、本次响应、caller声明、服务
名称、Digest、Blueprint 接受记录或本通道返回的 policy 自签推出。reader 在进入
通道前已独立认证；通道不能先查询身份再拿同一个响应认证该查询者。

原 owner 的 source mapping/披露策略和 BP03 读取策略须同时明确允许 exact reader、
单一目标 Ref、产品谱系、目的、动作、表示、接收方/环境及请求绑定。未知、冲突、
未授权、超范围或依赖未就绪时不披露。预配旧 root 只能验证签名来源，不证明当下
未撤销；当前 root/policy 证据也必须独立于本次响应。轮换由既有独立可信治理权限
批准，不能仅用新 root 自证新 root；撤销、过期或未知不通过缓存、时钟或重新签名
恢复。没有可用当前独立治理输入时，结果保持 unresolved。

这不是赋予管理员/服务名普遍权限。治理配置/恢复本身须有独立授权链，不能仅以
本通道的一次成功替其变更授权；该通道不修改 policy/root/OAD/任何业务事实。

### 2. A：受限控制来源验证

新候选明定一个窄治理读取 profile，只为**一个 exact OAD 的读取**验证必要控制
输入。允许的原 owner/控制对象集封闭为：

- BP03 Authorization Authority：OAD 提交绑定/本地限制处置，以及已经独立受信的
  source-trust/read-policy 当前绑定；policy回读不能成为自身查询的初始准入依据。
- Lineage Authority：已经独立认证 reader 的 exact identity/谱系/当前身份有效性证明；
  不做身份目录、跨租户检索或创建身份。
- Data Handling Authority：该 exact OAD source/表示的 Handling 绑定和其自身当前性。
- Data Classification Authority：该 Handling 明确绑定的 exact classification 决定、
  完整 canonical 输出/顺序及其自身当前性；不得查询不相关 source/class。

控制事实/证明可能敏感，**不称它们自动 public、无分类或可解密**。每项表示都须
通过上述独立 BP03 policy 和原 owner 当前披露/隐私/lifecycle/export 约束，限定
最小必要且可验证的字段。不得让未授权回复泄露对象是否存在、分类、主体、目的
或策略，不允许枚举/通配 target、任意 policy/Handling/身份目录、secret 或用户内容。
若完整必要绑定不能合法最小披露，就 unresolved；不得删字段后冒称原完整决定，
或用 opaque aggregate/自报 current 填未知成员。

A **明确不递归要求另一 Handling 或 OAD**，这是新候选拟采用的有限治理验证规则，
由 BP03/BP03R2 在对应 member/ADR 明示；其权限来自独立当前 read policy 和原 owner
披露约束。它不授权业务效果、不生成普通授权 Grant、不释放任意业务/商业/
CapabilityGrant/WorkOrder/Run 内容，也不成为任意 Tool/file/network/process 调用许可。
若实际传输使用受治理 capability/endpoint，仍须满足适用 BP02/BP04 路由约束。

A 不扩大为“所有依赖都可任意读”的通道。Privacy Access、Data Lifecycle、Export
Governance、content-safety、registry 或其它原 source 的独立合法当前证明仍按原
authority 取得，不能由 DHA/DCA 一句 current 代替，也不从本窄 owner 集隐式扩展。
若这些必需证明没有独立合法路径或形成间接自引用，读取继续 unresolved。

### 3. B：受控 OAD 原生表示

披露 exact OAD bytes 需要 BP03 的独立当前 source-read admission，以及**针对 OAD
这个 source/actor/action/purpose/表示/destination/environment 的 exact current allowed
Handling**；投影自己的 Handling 不适用。A 可验证这些必要控制事实，但不能只验
“DHD 当前”就忽略完整有序 classification identities/revisions/outputs、适用 registry
与 classifier policy、privacy/lifecycle/export 和适用 accepted content-safety 原谓词。
每个原 owner 仍证明自己部分；重排、缺项、版本/输出/范围漂移或任一未知都不披露。

B 在此窄 source-read 治理 profile 内**不要求另一个 OAD**。这一受控读取必须同时
满足独立当前 trust/read policy、已认证 reader 与原 owner 披露准入、该 OAD 自身的
exact current allowed Handling 及其完整分类和原 owner 谓词闭包，以及 BP03 对该
exact OAD 自身在来源 cut 的当前可消费处置证明。任何缺项、冲突、限制或未知均
不披露；两项输入的自洽不能替代其余独立当前输入，也不授其它操作权。A/B 两项
有限规则都须写入 member04/member06 及两个替换 ADR，不能暗称“只读所以豁免”。普通数据/投影读取、
Capability effect 和其它业务操作仍遵守既有 Handling → final OAD → executor。

```mermaid
flowchart TD
    R[原authority独立治理预配与已认证reader] --> A[窄控制来源验证 A]
    A --> H[该 OAD 表示的 Handling 与完整原来源闭包]
    I[其它原owner独立合法当前证明] --> H
    R --> B[受控 OAD 原生表示 B]
    H --> B
    B --> O[普通操作仍核自身 Handling 和最终 OAD]
    O --> E[原执行 owner 在实际边界重验]
```

正面路径只在这条有限依赖图实际完整、无环且每项独立合法时成立。不能拿 B 的
输出、待读 OAD、future child Grant 或本次尚未准入的读取结果倒填 R/A/H。外部
证明未就绪不是豁免条件；本提案没有宣称真实来源闭包已实现。

### 4. 真实性、当前性与消费排序

来源响应绑定原 authority、exact Ref/immutable revision/Digest、query/consumer request
及上下文/表示、当前 policy/trust epochs、自身来源 cut 和已知限制/显式 gaps；
通道/保护完整性和当前信任均须可独立验证。允许读取/验真不把 denied/unresolved
OAD 改成 authorized；业务消费者仍须另验原 outcome 与所有绑定输入。重放的已签字节不能借新请求或新
epoch 使用；服务 URL、成功transport、publication/inbox/Audit 不是来源真实性。

BP03 只证明 exact immutable OAD 的真实提交及其**自身在来源 cut 的可消费处置**。
本地撤销、后继、冲突或限制不能被历史 authorized 字节盖住。自身 current proof
须覆盖截至该 cut 的完整已提交本地限制/后继知识，证明没有漏掉该 cut 内更晚的
限制，不能只签静态 OAD bytes。BP03 对这些自身处置保持唯一 writer、局部有序
比较/幂等和必要审计/持久义务；不机械增设 Grant key/per-Run head，不改变审批 use
writer/key或原子OAD use的未决边界。具体 lossless proof/key encoding 留 Contract。

来源 cut 不证明 cut **之后**没有新限制。OAD 本地可消费不等于各 bound input 均
当前：商业 issuer、Grant祖先、BP01 execution、BP02 lifecycle、Handling 与各 policy/
time/use source 各自保持原独立 authority。真实消费者在其 accepted action boundary
重验 OAD处置和所有适用原输入；读后撤销/跨owner漂移/无法证明 ordering 则停止新
消费。不会合并 owner transaction，不把 cut 变成 lease、one-use admission 或 fence。

### 5. 修改映射与不变量

| 新包成员 | 计划内含义变化 |
|---|---|
| member01 | 在原 Operation Authorization/policy 职责明确 BP03 trust/read-policy 治理、原 owner source/证明责任与局部处置边界；不新建逻辑 writer 或 Kernel 类别 |
| member04 | 追加 A/B 独立来源读取与信任治理；同步“governance role不补protected read”段，明确唯有该显式窄profile按独立policy准入，普通链/Grant规则保持 |
| member06 | 将原“唯一方向”与 A/B 两项窄规则一致化，保持完整Handling闭包/隐私约束，禁止隐式declassification/循环 |
| member11 | 加 exact actor/source/trust/policy/currentness/完整Handling/排序/成熟度正负验收要求；不增 Gate 分支或改变现有前置 |
| DECISIONS | 两项显式原位 replacement；R3 保 r30 两级Grant内容并加来源边界，R2 保 classification/Handling 内容并明示窄profile；58项有效payload不变 |
| README / 其它编号成员 | 唯一入口、完整有序选择/内容Digest/两项replacement及当前revision身份同步；其它语义保持，不引入历史运行依赖 |
| nonmember helper | 复用当前standalone grammar，改为精确新revision和两项replacement，增其一致性反例；不是语义决策者或source-service实现 |

初始 WorkOrder/root 创建继续不要求第二 OAD，也不以未来实例/Grant作自身准入。
本方案不替 BA issuer-current、Grant producer/完整当前读取、审批/Credential use、
真实classification/父资格/spawn等其它开放问题。独立包完整复制当前语义是包的
可移植性要求，不是保留重复实现或建立旧包动态base。

## 后继验证和接受边界

身份/路径发行后，后继 writer 只在已审24路径准备候选，重算两个 ADR 和包 Digest，
验证完整十五成员/六十有效ADR/两项replacement/58项保持；仅含新包的无Git副本
须通过 candidate integrity/self-test，缺接受记录的 require-accepted 必须失败。
wrong identity/protocol/path/order、缺/重复/冲突/循环replacement、旧新混合、越界/
symlink/非regular member、坏Digest、自述lifecycle和身份替换等反例须拒绝；改 helper
不改变规范Digest。与既有规则等价的 c14n/路径机制复用，不新增协议身份或依赖。

member11/两个 ADR 还须列具名架构要求：独立合法reader与source根的正例；自签根、
旧/撤销root/policy、跨lineage/目的/表示、未授权存在性探针、间接自引用、投影
Handling替代OAD Handling、完整分类/原谓词缺证、签旧bytes而漏限制、read/effect竞态、
初始WO/root额外OAD、普通业务借A/B逃逸、候选/包检查被当成真实服务或正式接受。
列入要求与包一致性检查不等于已经执行这些真实服务场景。

发行只分配本文的身份/路径，不是正式接受，也不授权改变已审选择。若已发行
candidate被拒绝，保持其不可变，另提独立proposal/review/owner发行，不能在原身份
修补。通过候选验证/审查后，正式接受、独立C1输入选择/差异、Contract编码与真实
服务分别按适用步骤推进；当前r30/C1/机器输入及C2/U2/C3状态不因本提案改变。
