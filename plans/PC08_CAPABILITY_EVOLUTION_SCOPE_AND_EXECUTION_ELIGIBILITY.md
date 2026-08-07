# PC08 Capability evolution scope and execution eligibility

## 状态

`accepted`。唯一 writer threadId=`019fdb31-eb95-7191-87b5-fc906c7a8313`、hostId=`local`；source ProjectControl threadId=`019fd14b-4b5a-72d3-9a3b-b1d3f46b3743`、hostId=`local` 保持只读。启动与 PC08 execution baseline 为 `main@3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`；计划 Commit=`95eac946b36012aa59cff04da4028f807e2c271c`，候选 Commit=`734c07db41cddcc279a06ae94b2d01683f36cee0`，closeout Commit=`72c5accce370e9a58af33bf8934adef41f11ffe3`。reviewer threadId=`019fdb4b-be7e-71e1-b9d6-3dc74312f3c0`、hostId=`local` 对精确候选独立只读审查为 blocker=`0`、major=`0`、minor=`0`。closeout 已冻结并成为当前 BP00 readiness source；BP00=`ready` 但 execution baseline 未锁定，Blueprint 未开始。本 Repository 结果不形成 BlueprintRevision、ADR Decision Revision、ContractRevision 或平台 Gate/Evidence。

仓库所有者已授权启动 PC08、修改本计划两阶段白名单并形成本切片必要的本地计划 Commit 与候选 Commit；未授权 push、PR、部署、生产写入、外部发布或 Git 配置修改。本切片只维护 Repository ProjectControl 计划、状态、范围与未来验收责任，不开始 BP00，不形成 Blueprint Candidate/Revision、ADR、Contract、Application、Module、Fixture 实现、GateResult、EvidenceBundle、EvidenceManifest 或任何平台成熟度。

## 目标

- 撤回当前 BP00 readiness 并把 BP00 调整为 `planned`，原因是能力 identity、scope、演进、可见性、解析与调用资格责任需要重新规划；这是 `readiness withdrawn for replanning`，不是 blocked finding。
- 将能力演进和执行资格问题分别收敛到 BP00 基础责任与 BP02 详细责任，要求未来 accepted Blueprint/Contract 作出封闭决定并验证，而不由 PC08 提前写答案。
- 让 Scope、验收要求、未来关闭证据和停止条件逐项闭合，避免以关键词出现或计划自报代替语义审查。
- 冻结独立计划 Commit 与候选 Commit，消费未参与修改者对精确候选的 findings-first 独立只读审查，并以单独 closeout Commit 关闭 PC08；BP00 readiness 必须继续由后继独立 Commit 处理。

## Scope

### A. 未来 BP00 必须决定和验证的基础责任

#### A1. 稳定 identity space 边界

- 只对跨边界、允许独立实现或允许外部参与方扩展/注册的稳定 identity space，要求 Blueprint 明确 open/closed、namespace owner、canonical encoding/normalization、冲突处理、保留前缀、版本、废弃、迁移和 fail-closed 规则。
- 普通内部 instance identity，例如 WorkOrderId，不因含有 identity 就被默认纳入上述开放扩展治理；BP00 必须给出纳入标准和反例，防止过度形式化。

#### A2. Scope 与 Actor 不授予运行权限

- `CapabilityScopeRef` 只表达能力归属、可见与激活目标谱系；`OperationActorRef` 只表达操作主体身份。两者单独或组合都不授予发现、解析、安装、激活、调用或其他运行权限。
- 未来 BP00 必须要求后继授权和资格检查具有独立权威来源，且未知、缺失或谱系不匹配时 fail closed。

#### A3. 三个独立 eligibility checkpoints

- Discoverability、Resolvability、Dispatchability 是三个独立且不可互相替代的 eligibility checkpoints，不预设为线性生命周期、状态机或新的 PascalCase Contract 类型。
- 内部或无 UI 流程可以没有用户可见 discovery，但后继 resolution/dispatch 仍必须执行等价的 scope、exposure policy 和适用授权检查，不能以“不可见”替代资格验证。

#### A4. Applicability owner 与 fail-closed

- 适用谓词只能由未来 accepted Blueprint/Contract 针对精确 Capability/Profile 类别封闭定义；Provider、Module 或 Application 不得自行删减谓词或声明 `not_applicable`。
- 未知类别、缺失 applicability 映射、未解析输入或冲突定义必须 fail closed，并成为后继 BP02 验收矩阵的强制输入。

### B. 未来 BP02 必须决定和验证的详细责任

#### B1. Capability Family Evolution Matrix

未来 BP02 必须形成并验证 Capability Family Evolution Matrix，至少区分以下五类问题；矩阵名称只是计划中的审查视图，不是新 Contract 类型：

1. 已有能力的新 Provider：由既有 Port/Profile 语义下的 ProviderDefinition/Binding 责任处理；
2. 新协议但平台语义相同：形成 Interop Mapping 并复用既有 Port，不因协议新增自动创建 PortId；
3. 已有 Port 的兼容语义演进：保持 same PortId，形成 new PortRevision/Profile；
4. 全新平台语义：形成 new PortId、initial PortRevision、ADR 和 explicit classification；
5. Internal/Experimental 到 Public candidate、qualification、freeze 的责任边界：分类、测试资格、兼容资格和最终公共承诺分别决定，不能互相推导。

#### B2. Initial family candidates 与未知 identity

- 现有五个 family 只能作为 Kernel v1 initial reserved/canonical candidates，不得在无架构审查和差异证据时固化为永久封闭全集；open identity space 不等于 open execution eligibility。
- 未知或未分类 identity 对普通 BusinessApplication、Tenant、Principal 必须不可 discovery、resolution 或 dispatch。
- 若治理面需要接入诊断，BP02 只能把“是否建立获授权、purpose-bound、字段最小化、可审计诊断路径”保留为待 Blueprint 决定的问题；不得由计划预设 Port registry、registration lifecycle 或 formal unclassified 状态。

#### B3. 显式分类而非默认 Experimental

- 新能力不得默认 Experimental；BP02 必须显式决定 internal、experimental、remove、defer 或目标 public candidate 等适用结果，并记录理由、消费者、风险与复审触发条件。
- Experimental 分类不授予 minimum test admission、formal admission、安装、激活、解析、业务运行或生产运行资格。

#### B4. Capability Ownership / Visibility / Activation Matrix

- BP02 必须覆盖 `platform`、`client_application`、`tenant`、`principal` 四级 scope，并逐项区分 Package content、ProviderDefinition、Installation、Enablement、ProviderConfiguration、ProviderBinding、Activation、Credential、Discovery、Offering Snapshot、Cache、ExecutionCapabilitySet、Event/Audit/Usage 的 owner、visibility、activation target、授权读取者和禁止升级路径。
- 物理存储、逻辑 identity、可见性、激活和授权必须分别说明，不得用同一字段或同一 Digest 推导其他维度。

#### B5. Tenant-shared 与 Principal-private MCP/Skill

- BP02 必须明确 Tenant-shared MCP/Skill 与 Principal-private MCP/Skill 的 identity、可见性、安装、激活、缓存、Offering、事件、用量和审计边界。
- 相同 content Digest 只允许在策略明确允许时进行物理字节去重；不得自动合并或扩大 Package 可见性、Installation、Activation、逻辑 identity 或授权。

#### B6. ExternalProviderServiceRef identity 与跨 scope 复用

- `ExternalProviderServiceRef` 不得被预设为可跨 scope 复用。BP02 必须决定 service、account、region、Endpoint 中哪些构成 identity equivalence，哪些是敏感字段或 opaque/ref，谁可枚举、解析或读取 metadata，Digest 去重边界，以及何时允许或禁止跨 scope 复用。
- same URL 不证明 same Ref。若需要分离公共服务目录与私有连接身份，只能记录为 BP02 待决设计，不在 PC08 预造新类型。

#### B7. Cache 语义等价与失效不变量

- Cache 只锁定语义等价与失效不变量，不锁死物理 key 结构。完整 scope lineage、Binding/Configuration/Profile/Offering 来源，以及所有影响可见性或资格的 policy/credential version 输入发生变化时，必须避免旧缓存复用。
- Secret、API key、Token 不得进入 cache key、Event、Audit message 或 Telemetry。稳定 Credential Ref 若在轮换或撤销时不改变，不能单独成为失效证据；BP02 必须决定可验证的 version/status 输入。

#### B8. Discoverability / Resolvability / Dispatchability Matrix

- Discoverability 至少决定 scope、exposure policy、非敏感 metadata，以及业务读取与治理读取的授权和字段边界。
- Resolvability 至少决定适用 admission authority、package/binding lifecycle、installation/enablement、configuration、activation、profile compatibility 与当前策略。
- Dispatchability 至少要求调用时重新验证 OperationAuthorizationDecision、CredentialGrant/版本有效性、Budget/Capacity、Lease/Fencing、撤销、幂等与副作用安全等适用谓词。
- Lease/Fencing 与 Budget/Capacity 是 dispatch-time safety/resource preconditions，不得误建模为 Capability 生命周期状态；各精确能力的适用谓词仍由未来 accepted Blueprint/Contract 决定。

#### B9. Package content 与 service identity 的复用边界

- 不得把 Package content、service identity、Digest 或 Endpoint 一概写成“可以复用”。BP02 必须分别决定物理字节去重、逻辑 identity、visibility、installation/activation 和 authorization，并证明任一去重不会扩大其他维度。

#### B10. 必备 Fixture obligation

下列 Fixture 只是未来 BP02/Contract 的验收义务，不创建 Fixture 实现、Schema、状态或 Gate/Evidence：

- `F1 新 Port 与分类`：new PortId + initial Revision/Profile 在未显式分类和 admission 前，业务面不可发现、解析或调用；分类为 Experimental 后仍只能进入受限 minimum test admission，不能获得其他资格。
- `F2 identity fail closed`：覆盖 namespace collision、保留前缀、canonicalization、未知 identity、stale revision；全部 fail closed，且不得退化为 string + arbitrary payload。
- `F3 scope combinations`：相同 content、service、Digest 或 Endpoint 的 platform/client_application/tenant/principal 组合不得发生 scope escalation。
- `F4 principal privacy`：Principal 私有能力在 discovery、cache、offering、event、usage、audit 的业务读面不泄漏；治理聚合必须 purpose-bound、字段最小化、授权过滤并审计访问。
- `F5 resolution-to-dispatch drift`：resolution 后、dispatch 前发生 policy deny、credential revoke/rotate、binding deactivate、module disable、skill deactivate、configuration retire 或 profile/source drift 时，不得继续 dispatch，必须拒绝或按未来规则重新解析。
- `F6 historical side-effect duty`：撤销未来执行资格不得删除已有 `DispatchDisposition=possibly_dispatched` 或 `CapabilityInvocationOutcome=pending|unknown` 的副作用对账责任；BP02 必须消费 BP01 已有责任，不修改 BP01。
- `F7 Experimental safety`：Experimental 可见性不得绕过来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、清理、撤销和证据要求；测试流量不得扩大为业务或生产流量。

### C. 文件与权威边界

- 第一阶段只修改 `STATUS.md`、`plans/README.md` 和本计划；形成独立计划 Commit 后才允许修改 BP00/BP02。
- 第二阶段候选只修改上述三路径及 BP00、BP02；候选形成后停止等待独立只读审查，不自行 closeout PC08、不恢复 BP00=`ready`、不开始 BP00。
- 根 `AGENTS.md`、`README.md`、`docs/README.md`、`docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`docs/REFERENCES.md`、BP01、BP03-BP05、PC00-PC07 全程只读。
- 不创建 `spec/blueprint/`、`spec/contract/`、`application/`、`modules/`、源码、spike、Fixture 实现、翻译、validator 或 Gate/Evidence 资产。
- 项目级文档只在未来 canonical Blueprint 候选已形成相应权威后，由 BP00 按既有计划作收缩性同步；PC08 不提前写答案。

## Non-goals

- 不决定任何 identity space 的最终 open/closed 结论、namespace 值、编码算法、Registry 或迁移协议。
- 不把 Discoverability、Resolvability、Dispatchability 建模为线性状态机、Capability 生命周期或新的 PascalCase 类型。
- 不决定五个 family 是永久封闭全集，不默认任何新能力为 Experimental，不授予测试、正式、业务或生产运行资格。
- 不决定 ExternalProviderServiceRef 的最终字段、可见性、跨 scope 复用或公共目录/私有连接拆分方案。
- 不锁定 Cache 物理 key，不把 Secret、API key 或 Token 写入计划示例或验证输出。
- 不修改 BP01 既有副作用对账责任，不修改 BP03-BP05 或项目级文档。
- 不形成 Blueprint/Contract/Application/Module、Fixture、validator、Gate/Evidence、实现或成熟度结论。
- 不执行 push、PR、部署、生产写入、外部发布或 Git 配置修改。

## 权威输入与 execution baseline Commit

- 仓库固定为 `/Users/echo/Projects/shell-echo/veronica`，分支必须保持 `main`。
- PC08 启动与 execution baseline 固定为 `3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`；第一阶段计划 Commit 的 Parent 必须精确为该 Commit。
- 必读权威按根规则顺序为根 `AGENTS.md`、`README.md`、`docs/README.md`、`docs/TERMINOLOGY.md`、`docs/ROADMAP.md`、`STATUS.md`、`docs/REFERENCES.md`、`plans/README.md`，以及当前 BP00、BP02、PC07 计划；仓库内只有根 `AGENTS.md`。
- PC01-PC07 在 baseline 均为 `accepted`；BP00=`ready`、BP01-BP05=`planned`，Blueprint/Contract/Application/Module 均未开始。PC07 closeout `ba07f578d16dcba10450bcab1f629ca6797dd71c` 只保留为 BP00 历史 readiness source；PC08 启动后 readiness 被主动撤回用于 replanning，BP00 变为 `planned`，不是 `blocked`。
- BP00 execution baseline 继续未锁定。PC08 baseline、计划 Commit、候选 Commit 或未来 closeout 都不得替代 BP00 execution baseline 或自动恢复 readiness。
- 本计划只把当前项目级候选描述与 BP00/BP02 计划作为待收缩、待决定的输入；它们不是 accepted Blueprint/Contract authority。

## 阶段

1. **启动只读审计**：完整读取必读，核验 branch/HEAD、working/staged/untracked、Git lock/writer、状态、禁止路径、适用 AGENTS 和授权；任一漂移停止。
2. **计划与 readiness 撤回**：只创建本计划并更新 `plans/README.md`、`STATUS.md`；PC08=`in_progress`，BP00=`planned`，明确 `readiness withdrawn for replanning` 而非 blocked。
3. **计划 Commit 冻结**：Parent 精确为 baseline，提交路径精确为第一阶段三路径；重跑链接、路径、状态、只读、禁区和干净现场检查。全部通过后才进入第二阶段。
4. **责任计划候选**：只在第二阶段五路径内，把 A1-A4 和 B1-B10/F1-F7 分别写入 BP00、BP02 的 Scope、验证、证据、停止条件，并更新本计划执行记录、索引与状态说明。PC08 保持 `in_progress`，BP00 保持 `planned`。
5. **候选 Commit 冻结与停止**：候选 Parent 精确为计划 Commit，提交路径精确为第二阶段五路径，baseline 累计路径精确为同五路径。提交后重跑全部验证并停止，等待未参与修改者独立只读审查。
6. **独立审查与 closeout**：精确候选获得 blocker=`0`、major=`0`、minor=`0` 且无未关闭 finding 后，单独形成三路径 closeout；PC08=`accepted`、BP00=`planned`，closeout 不自引用，也不恢复 readiness。
7. **独立 readiness 恢复**：closeout 真实形成并冻结后，以其精确 SHA 为唯一当前 readiness source，单独形成四路径 readiness Commit；BP00 严格 `planned -> ready`，但 Blueprint 不开始且 BP00 execution baseline 不锁定。

候选阶段不自行 closeout；closeout 与 readiness 必须严格分离。readiness 形成后仍不锁定 BP00 execution baseline 或派发 BP00，只有仓库所有者未来另行明确授权 actual `ready -> in_progress` 才能开始。

## 所有权边界

第一阶段计划提交白名单精确为：

- `STATUS.md`
- `plans/README.md`
- `plans/PC08_CAPABILITY_EVOLUTION_SCOPE_AND_EXECUTION_ELIGIBILITY.md`

第二阶段候选提交白名单精确为：

- `STATUS.md`
- `plans/README.md`
- `plans/PC08_CAPABILITY_EVOLUTION_SCOPE_AND_EXECUTION_ELIGIBILITY.md`
- `plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md`
- `plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md`

两阶段累计白名单精确为第二阶段五路径。其他全部路径只读；同一所有权边界只有本 task 可以写。

## 语义责任闭合矩阵

下表要求 Parent diff 的逐项语义审查。词语出现、正则命中或 writer 自报只能辅助定位，不构成通过证据。

| ID | 第二阶段落点 | PC08 候选验收 | 未来 BP 关闭证据 | 对应停止条件 |
|---|---|---|---|---|
| A1 | BP00 Scope/验证/证据/停止条件 | 稳定 identity space 的纳入标准、普通 instance identity 反例和完整治理维度均成为未来 obligation | BP00 accepted Blueprint 中的 identity space matrix、ADR、canonicalization/conflict/migration Fixture 和独立审查 | 必须把所有内部 ID 都开放治理，或任一治理维度无 owner/验证 |
| A2 | BP00 Scope/验证/证据/停止条件 | ScopeRef 与 ActorRef 的表达边界和不授予权限规则均明确 | BP00 权威/授权矩阵、负向 Fixture、Blueprint/ADR 追溯 | 任一 Ref 可单独推导运行权限，或谱系/缺失输入不 fail closed |
| A3 | BP00 Scope/验证/证据/停止条件 | 三 checkpoint 独立、非线性、非新类型，且无 UI 路径仍重验 scope/policy | BP00 eligibility responsibility matrix、无 UI Fixture、独立审查 | 需要把三者合并为状态机/生命周期，或 discovery 缺席可绕过检查 |
| A4 | BP00 Scope/验证/证据/停止条件 | applicability 仅由 accepted Blueprint/Contract 按精确类别封闭定义 | BP00 applicability owner matrix、未知/缺失 fail-closed Fixture | Provider/Module/Application 可自报不适用或删减谓词 |
| B1 | BP02 Scope/验证/证据/停止条件 | 五类 evolution 分支及其 Port/Profile/Interop/ADR/classification 责任互斥可判定 | BP02 Capability Family Evolution Matrix、ADR、兼容/全新语义 Fixture | 任一分支只能靠协议名或实现数量推导，或 same/new PortId 责任不明 |
| B2 | BP02 Scope/验证/证据/停止条件 | 五 family 仅为 initial candidates，open identity 与 execution eligibility 分离，未知 identity 业务面 fail closed | BP02 family/classification matrix、治理诊断 ADR 与授权/最小字段审查 | 五 family 被永久封闭，或未知 identity 可进入业务 discovery/resolution/dispatch |
| B3 | BP02 Scope/验证/证据/停止条件 | 新能力具有显式结果，Experimental 不授予任一后继资格 | BP02 分类 ADR、非目标结果记录、受限测试负向 Fixture | 新能力默认 Experimental，或分类自动获得测试/正式/运行业务资格 |
| B4 | BP02 Scope/验证/证据/停止条件 | 四级 scope 与 13 类资产/视图逐项有 owner、visibility、activation、reader 和禁止升级结论 | BP02 Ownership/Visibility/Activation Matrix、跨 scope Fixture、独立审查 | 任一维度缺失，或物理去重/identity/visibility/authorization 互相推导 |
| B5 | BP02 Scope/验证/证据/停止条件 | Tenant-shared 与 Principal-private MCP/Skill 及 Digest 去重边界明确 | BP02 scope matrix、privacy/cache/event/usage/audit Fixture | 相同 Digest 自动合并逻辑 identity、visibility、installation、activation 或授权 |
| B6 | BP02 Scope/验证/证据/停止条件 | Service/Account/Region/Endpoint 等价、敏感/opaque、枚举/解析和跨 scope 条件均列为待决 | BP02 ExternalProviderServiceRef ADR、same URL 负向 Fixture、权限矩阵 | 预设跨 scope 复用、same URL 推导 same Ref，或 PC08 预造类型 |
| B7 | BP02 Scope/验证/证据/停止条件 | Cache 只锁定语义/失效不变量，覆盖完整 lineage 与所有资格来源；Secret 不泄漏 | BP02 cache invariant matrix、credential rotate/revoke 与 source drift Fixture | 锁死物理 key、Secret 进入 key/Event/Audit/Telemetry，或稳定 Ref 被当作充分失效证据 |
| B8 | BP02 Scope/验证/证据/停止条件 | 三 checkpoint 的谓词矩阵完整，dispatch-time safety/resource precondition 不成为 Capability 状态 | BP02 eligibility matrix、resolution-to-dispatch drift Fixture、适用谓词追溯 | checkpoint 互相替代，或 Lease/Budget 等被建模为 Capability 生命周期 |
| B9 | BP02 Scope/验证/证据/停止条件 | Package/service/Digest/Endpoint 的物理去重、逻辑 identity、visibility、activation、authorization 分离 | BP02 reuse matrix、scope escalation Fixture | 一概写成可复用，或一个维度自动扩大另一个维度 |
| F1-F7 | BP02 验证/证据/停止条件 | 七组 Fixture obligation 均有输入、预期拒绝/重解析、权威责任和禁止提升结论 | 未来 BP02 accepted Blueprint/Contract 对应 Fixture、验证结果和独立架构审查 | 任一 Fixture 必须删减、修改 BP01/项目级文档、预造类型/状态机或绕过安全边界才能成立 |

## 验证

- 每阶段先核验 branch=`main`、精确 HEAD/Parent、working/staged/untracked、Git lock、可见 writer 和授权；任一不一致立即停止。
- 第一阶段计划 Commit Parent 必须精确为 `3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`，提交路径必须精确为第一阶段三路径。
- 第二阶段候选 Commit Parent 必须精确为计划 Commit，提交路径必须精确为第二阶段五路径；baseline 到候选的 committed/working/staged/untracked 累计路径并集必须精确为同五路径。
- 每次实质修改后分别执行 `git diff --check`、`git diff --cached --check`、适用 Parent/baseline `git diff --check`；每个提交后执行 `git show --check`。
- 检查全部 tracked Markdown 相对链接；URL、页内锚点和代码块中的示例不作为本地相对路径。
- closeout Commit 状态机必须精确为 PC01-PC08=`accepted`、BP00=`planned`、BP01-BP05=`planned`；后继 readiness Commit 状态机必须精确为 PC01-PC08=`accepted`、BP00=`ready`、BP01-BP05=`planned`。任一阶段不得出现 BP00=`blocked` 或 `in_progress` 的当前声明。
- 检查仓库内只有根 `AGENTS.md`；`spec/`、`blueprint/`、`contract/`、`application/`、`modules/`、源码/spike/Fixture 实现、翻译资产和 `scripts/validate-project-control.sh` 均未创建或恢复。
- 检查根 `AGENTS.md`、`README.md`、全部 `docs/`、BP01、BP03-BP05、PC00-PC07 相对 baseline blob 未漂移。
- 对 A1-A4、B1-B9、F1-F7 逐行执行 Scope、验收、未来关闭证据和停止条件的 Parent diff 映射审查；必须检查语义、否定条件、owner 和成熟度边界，禁止用关键词数量作为通过证明。
- 检查 PC08 baseline/计划/candidate 没有成为 BP00 readiness source 或 execution baseline；只有已审查并冻结的 closeout `72c5accce370e9a58af33bf8934adef41f11ffe3` 是当前 readiness source，PC02-PC07 closeout 仅保留历史 source，Blueprint 仍未开始。
- 检查未执行 push、PR、部署、生产写入、外部发布或 Git 配置修改。失败命令不计为通过证据。
- 每次本地提交后确认 working、staged、untracked 全空。

## 证据

- 第一阶段记录启动 baseline、计划 Commit、精确 Parent、三路径、状态矩阵、Markdown 链接、diff/check、只读 blob、禁止路径、Git lock/writer 和提交后干净现场。
- 第二阶段记录计划 Commit、候选 Commit、精确 Parent、五路径、baseline 累计路径、A1-A4/B1-B9/F1-F7 语义责任闭合审查、Markdown 链接、diff/check、只读 blob、禁止路径、状态矩阵和提交后干净现场。
- 候选 Commit 形成后由未参与修改者对精确 baseline、plan Commit、candidate Commit、两阶段 Parent/path、每个语义矩阵项、authority/maturity 边界和验证记录作独立只读审查；0 findings 只作为后继 closeout 输入，不自动 closeout PC08 或恢复 BP00 readiness。
- closeout 记录 reviewer threadId/hostId、精确 candidate、0/0/0 结论、reviewer 与 writer 冻结验证、全部非证据偏差、自动 committer identity 提示、成熟度边界和剩余风险；closeout SHA 只能由提交后验证及后继 readiness Commit 记录，不在自身内容中预写。
- readiness 记录真实 closeout SHA、精确 Parent/四路径、closeout 与 readiness 两提交冻结链、状态转换、readiness source/execution baseline 分离、验证、偏差和剩余风险；readiness Commit 不自引用自身 SHA。
- PC08 的 Repository 验证和审查不是 Blueprint/Contract/Gate/Evidence 或平台成熟度证据。

## 停止条件

- branch、HEAD/Parent、working/staged/untracked、Git lock、可见 writer、权限、计划状态或权威输入与当前阶段预期不一致。
- 第一阶段 Parent/三路径不精确，计划字段缺失，BP00 未严格 `ready -> planned`，或计划 Commit 未冻结就开始修改 BP00/BP02。
- 第二阶段需要超出五路径，或需要修改 BP01、BP03-BP05、PC00-PC07、根 `AGENTS.md`、README/`docs/`、项目级状态以外资产，才能完成语义闭合。
- 任一 A1-A4、B1-B9、F1-F7 不能同时映射到 Scope、候选验收、未来关闭证据与明确停止条件，或只能靠关键词命中证明。
- 必须预造新的 PascalCase 类型、Registry、registration lifecycle、formal unclassified 状态、线性 eligibility 状态机、Cache 物理 key 或 ExternalProviderServiceRef 字段答案才能继续。
- 必须把五个 family 固化为永久封闭全集、把新能力默认为 Experimental、让未知 identity 进入普通业务面，或让 Provider/Module/Application 自行声明 applicability。
- 任何 scope、Digest、service、Endpoint、Package content 或 cache 去重会自动扩大逻辑 identity、visibility、installation、activation 或 authorization。
- 必须让 Secret/API key/Token 进入 cache key、Event、Audit message、Telemetry 或验证输出，或无法为 credential rotation/revocation 提供独立失效输入。
- resolution 后发生资格/来源漂移仍可 dispatch，撤销未来资格会删除既有 pending/unknown 副作用对账责任，或必须修改 BP01 才能保留该责任。
- Experimental 路径必须绕过来源/Digest、许可证、供应链、Trust、Isolation、Credential、网络、文件、进程、资源、测试流量、清理、撤销或证据要求。
- 任一 Parent、路径、diff、链接、状态、只读 blob、根 AGENTS 唯一性、禁区、成熟度或提交后干净现场验证失败。
- 候选形成后有人要求在独立只读审查前 closeout PC08、恢复 BP00=`ready`、派发 BP00 或开始 Blueprint。

命中任一条件时立即停止继续写入，保留可审查 diff，记录原因、恢复条件和未证明风险；不得扩大范围或把失败结果计为证据。

## Rollback

- 第一阶段提交前，只撤销本 task 在第一阶段三路径中的未提交修改；任何无法归因变化都保留并停止。
- 计划 Commit 或候选 Commit 形成后，回滚必须使用新的显式本地 Commit，不 amend、reset、rebase 或重写历史。
- 候选进入独立审查或被后继计划引用后，必须先建立并授权新的已索引修订/回滚切片；不得删除验证失败、审查 finding、历史 readiness 或提交链。
- 本切片没有运行时、数据、部署、生产或外部发布回滚。

## 偏差

- 启动审计、必读、baseline、状态、权限、路径和第一阶段计划编写前无已知偏差。
- 若 Git 提交时自动推导 committer identity，只记录提示，不修改 Git 配置、不 amend。
- 任何验证命令的失败尝试必须记录为非证据，并在修正命令后完整重跑；不得用部分通过覆盖失败。
- 第二阶段并行只读检查期间曾观察到瞬时 `.git/index.lock`；该输出不计为通过证据，也未直接解释为外部漂移。并行命令全部结束后已依次复核 lock 消失、无活跃 Git writer、HEAD 仍为计划 Commit 且五路径 working diff 未变化；候选暂存前仍须串行重跑完整冻结检查。除该瞬时检查干扰外，没有 Scope、路径、状态、authority、writer、权限或外部操作偏差。
- 候选暂存前一次只读冻结命令中的 Git writer 子检查因 `awk` 转义错误退出，命令末尾打印的通过摘要不计为证据；随后第一版状态检查器错误假定 PC/BP 两张索引表的状态都在第二列，因而只解析出 PC01-PC08 并退出。两次失败均为只读命令且未写仓库；修正后已分别完整重跑：Git lock/writer、只读 blob、唯一 AGENTS、禁区与旧 validator 检查通过，分表解析的精确状态矩阵检查通过。只有修正后的结果进入候选证据。
- 另有一次工具封装层 JavaScript 字符串解析失败，shell 与仓库命令均未执行；该输出不计为验证证据，后续命令拆分并串行重跑。计划 Commit 与候选 Commit 均由 Git 自动推导 committer identity 为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史。

## 剩余风险

- PC08 只关闭 Repository ProjectControl 的责任缺口；identity、family、scope、service equivalence、cache invalidation、applicability 和 eligibility 的架构答案仍未形成。
- 项目级 `README.md`、`docs/TERMINOLOGY.md` 与 `docs/ROADMAP.md` 仍包含待 BP00 依据未来 canonical Blueprint 候选收缩的候选陈述，PC08 不修改也不采纳它们为权威。
- 真实 Provider、协议、Credential rotation、跨 scope 存储和缓存实现可能暴露新增变量；需要未来 BP02 ADR、Fixture 和独立架构审查，而不是由计划推断。
- Principal privacy 与治理聚合存在诊断价值、最小字段、授权和审计成本之间的权衡，当前没有 accepted 结论。
- PC08 候选已经 0/0/0 独立审查且 closeout 已冻结，但这只关闭 Repository ProjectControl 责任缺口；BP00 当前 `ready`，只表示计划输入、范围和验证可派发，execution baseline 未锁定，Blueprint 未开始。

## 执行记录

- 启动只读核验确认 task threadId=`019fdb31-eb95-7191-87b5-fc906c7a8313`、hostId=`local`，source ProjectControl threadId=`019fd14b-4b5a-72d3-9a3b-b1d3f46b3743`、hostId=`local` 保持只读；同一所有权边界无第二 writer。
- 启动现场为 `main@3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`，working/staged/untracked 全空，无 remote/upstream、Git lock、Git 文件活跃句柄或第二 worktree；仓库内只有根 `AGENTS.md`。
- 启动状态为 PC01-PC07=`accepted`、BP00=`ready`、BP01-BP05=`planned`；禁止目录与旧 validator 不存在，Blueprint/Contract/Application/Module 未开始。
- 已按根规则顺序完整读取必读文档及 BP00、BP02、PC07；未把记忆或历史快照替代现场权威。
- 第一阶段计划 Commit 已形成：`95eac946b36012aa59cff04da4028f807e2c271c`，Parent 精确为 `3715347ba0efa7fd8bb1eeeb3ace7f1a45bc2b25`，提交路径精确为 `STATUS.md`、`plans/README.md` 和本计划。`git diff --check`、`git diff --cached --check`、Parent/baseline diff check 与 `git show --check` 均 exit `0`；Markdown 检查覆盖 23 个文件、26 个相对链接，missing=`0`；状态矩阵、唯一根 AGENTS、只读 blob、禁止路径、Git lock/writer 和提交后 working/staged/untracked 全空检查均通过。
- 计划 Commit 与候选 Commit 提交时 Git 均自动推导 committer identity 为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史。
- 第二阶段开始前确认 `main@95eac946b36012aa59cff04da4028f807e2c271c`、working/staged/untracked 全空，计划 Commit 的 Parent/三路径冻结；本阶段只写第二阶段五路径，PC08=`in_progress`、BP00=`planned`，不修改 BP01 或项目级文档。
- 候选暂存前 working 路径精确为第二阶段五路径，baseline 到 HEAD/working/staged/untracked 的累计路径并集同样精确为五路径；计划 Commit Parent 精确为 baseline，计划提交路径精确为第一阶段三路径。working、staged、计划 Parent 和 baseline `git diff --check` 均 exit `0`。
- 状态矩阵检查为 PC01-PC07=`accepted`、PC08=`in_progress`、BP00-BP05=`planned`，BP00 与 BP02 计划正文也均为 `planned`；Markdown 检查覆盖 23 个文件、26 个相对链接，missing=`0`。根 AGENTS 唯一、禁止路径与旧 validator 缺席、根 AGENTS/README/全部 docs/BP01/BP03-BP05/PC00-PC07 相对 baseline blob 未漂移。
- 已逐项审查 Parent diff，而非以术语计数代替语义：A1-A4 分别闭合到 BP00 的 Scope、验证、证据和停止条件；B1-B9 与 F1-F7 分别闭合到 BP02 的 Scope、验证、证据和停止条件。审查确认 ScopeRef/ActorRef 不授予权限、三 checkpoint 非线性/非新类型、五 family 仅为 initial candidates、未知 identity 业务面 fail closed、Experimental 不授予资格、四级 scope/隐私/去重、ExternalProviderServiceRef、Cache、dispatch-time 重验和既有副作用对账责任均保持待 accepted Blueprint/Contract 决定与验证，未修改 BP01 或项目级文档。
- 候选 Commit `734c07db41cddcc279a06ae94b2d01683f36cee0` 的 Parent 精确为计划 Commit，提交路径及 baseline 累计范围精确为五路径；`git show --check`、Parent/baseline diff、23 个 Markdown/26 个相对链接、状态、只读 blob、唯一根 AGENTS、禁区、Git lock/writer 与提交后干净现场检查均通过。
- reviewer threadId=`019fdb4b-be7e-71e1-b9d6-3dc74312f3c0`、hostId=`local` 对精确候选完成独立只读审查，开始与结束均为 `main@candidate` 且 working/staged/untracked 全空，无 lock/writer；Parent/三路径/五路径/累计路径、Markdown、只读 blob、禁区、状态和逐项语义审查通过，结论 blocker=`0`、major=`0`、minor=`0`，无未关闭 finding。该结论只作为 closeout 输入，不形成 readiness 或平台成熟度。
- closeout 启动前 writer 确认 reviewer task=`idle`、`main@734c07db41cddcc279a06ae94b2d01683f36cee0`、working/staged/untracked 全空、单一 worktree且无 Git lock/writer；closeout 只修改 `STATUS.md`、本计划和 `plans/README.md`，PC08=`accepted`、BP00=`planned`，不预写 closeout SHA，不恢复 readiness 或开始 Blueprint。
- closeout Commit `72c5accce370e9a58af33bf8934adef41f11ffe3` 的 Parent 精确为候选，提交路径精确为 `STATUS.md`、本计划和 `plans/README.md`；Parent/baseline diff、`git show --check`、baseline 累计五路径、23 个 Markdown/26 个相对链接、状态、只读 blob、禁区、自引用缺席、Git lock/writer 与干净现场检查均通过。提交时 Git 自动推导 committer identity 为 `Echo <echo@EchoWorkMacBook.local>`；未修改 Git 配置、未 amend 或重写历史。
- readiness 提交前确认 `main@72c5accce370e9a58af33bf8934adef41f11ffe3`、working/staged/untracked 全空，closeout Parent/三路径/冻结结果精确；readiness 只修改 `STATUS.md`、`plans/README.md`、BP00 计划和本计划，记录 closeout 为当前 source。PC01-PC08=`accepted`、BP00=`ready`、BP01-BP05=`planned`；BP00 execution baseline 未锁定，Blueprint 未开始，readiness Commit 不预写自身 SHA。
