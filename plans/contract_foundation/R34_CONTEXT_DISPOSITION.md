# r34 Conversation、Memory消费与Context Engineering处置

[CT308](../CT308_R34_CONTEXT_DISPOSITION.md)处理原BP01两个正文节及有效
BP01-004-R1/005-R1的127父：O-01-0086..0194、1020..1037。当前是有限C2
语义分派；其它978父、完整BP01/全域当前原子追溯及C3不由本片关闭。

## 精确范围与三表

| 资产 | 内容与读取方式 |
|---|---|
| [逐父](traceability/r34_context_disposition.csv) | 原127行全部16列原样保留，再记当前predicate/authority/phase、direct/context来源、工作、旧机制子覆盖及剩余；原positive/negative/unknown意图仍not_executed。 |
| [工作](traceability/r34_context_work.csv) | 20项有界工作，127条直接父-work反边、各自normal/single-fault/unknown/replay/phase预期与原source；不是20新fact authority或已执行用例。 |
| [来源](traceability/r34_context_sources.csv) | 35主source加3联合source，共38行保原十列与原反边。当前member02与有效ADR位置、所选/未选父及两种source-work反查均明确。 |

原[BP01父](traceability/bp01_obligations.csv)与[原source](traceability/bp01_sources.csv)
保原r29锚点/状态；本表追加当前r34解释，不改名旧pass。CT270/280的有效同文
定位复用；38行文本在当前位置均保留，不等当前逐叶语义自动通过。member02
Boundary checks、BP01-009的保留规则和BP01-010分类/范围是context，不逐字段
伪装直接依据；其余原BP01父仍可从原source反边读到，没有因本片选择而删除。
所有原source-parent共351边，当前按逐父predicate分为225 direct及126 context。
primary/joint_scope_only仅表示本片的来源选择范围，不代表该源直接支持其全部
所选父。来源表另列direct_selected_parent_ids/context_selected_parent_ids，逐父
互斥且联合等于所选父。38 direct及21 context source-work边按这些精确父反查；
同一来源对同一work内不同父可分别承担两角色，因此source-work两列允许重叠，
不能抹掉父-source层的区分。原字段/聚合反边不变，不用机械一致性证明语义直接性。

## 当前owner与phase

member01矩阵已分配Context Authority写Conversation/Workspace projection、source cut
与execution-context revision；creator/owner/participant/author/actor是载体内各角色，
不是多个并行fact writer。原消息/外部事实仍有其原owner。BP01 Execution Authority
独占execution/attempt事实；BP02供target/兼容/selection/fallback；BP03分别供最终授权、
Handling及各原数据/security谓词；Accounting引用不转由Context签发。

Conversation read/append/branch/share/revoke逐动作授权，同Tenant/BA/participant不代
Principal许可。history只经exact immutable且合法取得的source cut入Context；原source
发行/当前合法读取、Context组装/发行、new consumption与实际dispatch是不同phase。
普通Conversation/Memory/Context操作沿原predicate→Handling→最终OAD与现场重验；
OAD A/B的特殊有限读取路径不能被借作通用原读豁免。

Memory六维要求仍是上游停止点。旧聚合subject MemoryFact/SourceCut不是已选canonical
type；Context矩阵、CT08的memory对象或CT279草稿不补原fact具体concept/writer/key。
原privacy/consent/lifecycle/classification/retrieval/export/isolation/audit各owner已明的
消费边可以继续；只有真正依赖未选Memory原fact正面发行的分支阻断。未部署服务不
自动等于Blueprint缺口，缺payload/可信角色/current/失败关系也不能只归App移走。

## Context变换与当前消费

attempt-bound Context记录精确immutable sources/provenance/trust/precedence、target
representation和bounded capacity。内容/MIME/opaque保存、相似表示或模型意图均不授
parse/render/model-consume/execute/control权；原source role不能自签final authorization。
十二变换操作分开，派生保完整原source、lineage、omissions、uncertainty、reason和depth。
不覆盖源、不混lossless/lossy、不扩八项可见性/信任/权限/账务界限。

结构coverage/depth正确不能证明文本fidelity、约束保留、uncertainty或task suitability。
五维是质量fixture/适用质量语义要求，不新增每次操作统一Quality Authority/service。
Context质量不替BP05 Evaluation/Witness/Gate。超界/变换失败只可reject、已获权降级、
新BP02 target结果或scope收缩，不静默丢内容、切模型或增额度。

source撤销/删除、授权/Grant/policy/classification及model/window/target漂移在新消费
边界重验。历史revision/cut不必被重写成latest，但旧Context/复制/相同bytes或历史成功
不能恢复当前权。实际side-effecting dispatch还须独立重验所有真正适用原输入，不能
由Context构建成功替代；不无据给ordinary无approval分支加usechain前置。

## 真实已有子覆盖与剩余

CT07的[context validator](../../spec/contract/candidates/context_v1/validate_context.py)已核
exact refs、递归ancestor/partition/depth、role precedence、cut-entry顺序、representation/
unit/allocated/measured/limit；语义质量、trust/non-expansion及原current仍靠exact owner
fixture oracle。它不是完整r34生产/验证源，不能把其保守固定角色变平台通用顺序。

CT08的[Conversation/Memory模型](../../spec/contract/candidates/conversation_v1/README.md)
有角色/History、五Conversation及五Memory操作、CAS/幂等；CT59的
[治理消费](../../spec/contract/candidates/conversation_governance_v1/README.md)实际调用
CT23/24并在check_read重查privacy/lifecycle，旧CT08入口不自动获得这条链。CT60的
[守卫](../../spec/contract/candidates/context_guard_v1/README.md)再核CT26/27安全/解释，
仅同Principal、单完整source的model_consume与限定读取操作，不是通用多源/所有模式。
CT94的[Context发行](../../spec/contract/candidates/context_revision_issuance_v1/README.md)
连接CT93已提交History、protected opaque attempt和当前消费，串行提交有限Context/
current/intent；没有真实attempt/target producer、durable发布或实际模型调用。

这些均是锁旧输入的unissued有限合成实现，原字节/锁/证据保留，不升r34或真实source。
后继Contract须补每项完整payload/ref、独立可信issuer/reader、exact内容与原scope/phase
binding、可验证current/负面/unknown/失败/replay和实际consumer。App负责真实服务/
存储/测量/端点enforcement，但不能以App标签豁免缺规范；不递归安装新工具来掩盖缺口。

原case与本20工作五预期均未运行，C3全部open；真实source/current/信任、OS/kernel/
资源硬界、安装执行及平台Gate停止点保持。验证和独立审查结果见
[CT308 review](CT308_REVIEW.md)，不由本说明推定通过。
