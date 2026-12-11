# r36 BP01 其余原父的当前处置

[CT325计划](../CT325_R36_BP01_REMAINING.md)只交付有限C2。唯一领域输入是
[完整accepted r36](BLUEPRINT_INPUT_SCOPE.md)与[独立接受预期](R36_BLUEPRINT_ACCEPTANCE.md)；
原BP01两表/旧候选仅解释其原scope，不因同文或已有模型升当前完整实现。

## 原父分区与当前资产

| 资产 | 范围、读取和限制 |
|---|---|
| [逐父处置](traceability/r36_bp01_remaining_disposition.csv) | 原BP01 1,105父扣除[CT309](R36_EXECUTION_DISPOSITION.md)297父和[Memory](R36_MEMORY_DISPOSITION.md)15父后793父；三集合无交叠、并回原全集。原16列/旧status/owner/预期逐值保留，当前列明确r36/实际phase。集合完整只针对原1105父，不是全当前BP01新增规范或全域原子义务穷尽。 |
| [工作](traceability/r36_bp01_remaining_work.csv) | 793原predicate各自一工作，原正常/单fault/unknown完整保存并给当前重放/phase边界；case仍not_executed/C3 open。原case来源中135个具体row的直接matrix依据显式提升为direct，原source边集合不增删；不由generic case段单独证明具体row。 |
| [来源](traceability/r36_bp01_remaining_sources.csv) | 141原primary、9原反边joint共150原source，保原10列/全部原反边/完整旧与当前引文。147段literal相同；另3段只将有效BP01-004 identity/marker从R1显式变R2，旧R1仍只历史。标题/无父source原理由保留，不造已实现义务或推N/A。 |
| [条件guard清单](traceability/r36_bp01_remaining_guard_inventory.csv) | 复用CT309的12个guard，各记原owner/direct来源与本片work/父子scope反查，共2,487条件context引用。引用是实际选中分支的约束，不是每个字段的direct实现，不要求每个case同时适用四域。 |

952 direct/1,042 context source边与793 direct父边分别反查；135项row依据从原context
提升direct；21个active继承字段直接连接M02-U0036，3个source-cut lineage/visibility/
provenance字段直接连接MD-U0500，均保原边集合。source原obligation_ids保本片外父，不能当新增direct覆盖。
来源与条件guard的编号/统计是Repository导航，不形成平台type/closed enum、证明数量
或全域完成率。无Git仍可从原表、当前三表、guard清单和被引用的已accepted资产继续。

## Conversation、Context和原Memory关系

原platform治理类别不变，不把具体Conversation/Context/Workspace/Memory type提升
Kernel Core。Conversation分creator/owner/participant/visibility与message author/actor；
read/append/branch/share/revoke各自受权，同Tenant/BusinessApplication不推Principal可读。
历史进入Context只取immutable authorized cut，复制不恢复撤销可见性。

Context记录exact attempt的immutable sources、provenance/trust、显式instruction precedence、
目标representation和bounded capacity。内容/representation/media/capability各自独立；
Prompt/history/Memory/retrieval/tool/Provider/model/Skill/Artifact/external内容不成control。
模型action intent不等OAD，每actual effect重验原current grant/policy/Credential/scope/
Accounting。各selection/ordering/projection/allocation/prune/truncation/compaction/offload/
retrieve/invalidate/recovery/quality分开，lossless/lossy不混，保原lineage/omission/uncertainty/
reason/depth，不overwrite源或静默丢内容。过限/转换失败按原reject、已有授权降级、BP02
新target结果或缩scope，不自行选fallback。BP02独占compatibility/offering/window/selection。
Context质量看fidelity/constraints/omission/uncertainty/task suitability，不是BP05 Evaluation。

Memory原15父及新增record/cut当前工作已由CT313保原scope；本片只有实际选中Memory的
Context/History/representation/reuse分支才引用EX36-K05。Context Authority原writer、exact
record/cut/provenance/current/lawful source独立；普通Context carrier不要求Memory服务，
taxonomy不创建记录，vector/opaque retained object不代原fact或变成instruction/state。

## Workspace与三owner单次操作

原contribution/fork/sharing/request/decision/policy/conflict各约束自己的carrier，未来merge
结果不回填旧contribution。只有authorized merged写expected-current successor；cross-
ClientApplication/Tenant merge拒，cross-Workspace须policy/compatible lineage。arrival/
filesystem/Runtime/handle/协作图不选merge。输出保exact invocation/sourcecut/content；partial/
unknown不推success。BP01只可提出Artifact source/promotion request，BP02独占其lifecycle/
delivery资格，文件已存不等可交付。

Context按稳定Workspace/lineage/protected-boundary key写assignment，不由payload/holder/
Run/attempt改key。initial比absence，以后含consumed/revoked后的proposal都比exact current、
advance generation；完整command/actor/lineage/purpose/WorkOrder/Run/ownership/current source/
Workspace/head/contribution/cuts/policy/resource/holder/BP04 key均固定，unknown非wildcard。
pending→BP04 allocation→active三步分别commit，各自idempotency/publication；BP04依pending，
不等future active hash。active完全继承pending bounds，新decision不授重选旧immutable字段。
activation失败或原source/ownership变化不出active；既有BP04 allocation留orphan义务，不
假rollback。command/holder/Binding/ownership/Lease/target变须原key新bounded proposal，
无implicit renewal/transfer/resume继承。

active不等work admission。Execution在原WorkOrder tree key对running Run/assigned owner/
当前状态与ancestor/current独立auth核一次bounded work-admission/claim/outstanding/publication，
serialized against suspend/stop/ownership。ready/waiting/reduction/closed不准新merge；old
sourcecut与cached phase不代current。admission先赢即in-flight义务，restriction先赢无新
admission，不能丢unknown outstanding使suspend成功。BP04随后按自己stable resource-use
key/current decision/generation/fence/Binding/holder/independent auth写单次use-admission，
失败显式保或收敛原义务，不换assignment/Lease重试。

actual endpoint要认证holder→Run ownership/受保护resource scope，核active current assignment/
两admission及真正fence ordering和全部applicable BP03 current输入。matching identifier/
无合法binding的signature/positive Lease/raw journal/in-process对象均不证明这些条件。
Context只在authorized merged时同commit assignment consumed/merge/current/idempotency/
causal admissions/publication；revocation与consume原Context key排序。loser不改head或报
消费成功；ambiguous/nonmerged保显式知识。historical replay当前合法read下回原结果，
不新merge/work/use。Context completion由Execution/Resource各自幂等settle，失reply不
再mutate、不推effect不存在或Accounting完成；不是分布式transaction。

Context revoke、Execution no-new-work和BP04 logical use restriction/physical fence分开。
请求/拒绝不是fence ACK，inflight按原effect/fence/cleanup知识收敛；单个profile不证明
所有入口/full-tree quiescence，nonapplicable不免其它profile。真实holder/endpoint/物理
producer没通过前不能live write。

## 剩余state、row、criteria和case

WO open/closing/closed、Run ready/running/waiting/suspending/suspended/stopping/closed
词汇和闭矩阵不变；只有closed带succeeded/failed/cancelled，unresolved非phase或成功默认。
immutable revisions保原expected predecessor/absence、decision、lineage、generation/cuts/
publication；state generation、BP01 ownership generation、Lease generation和Audit/transport
order不混。optional显式absence不代unknown。initial cuts只实际existing引用要原源存在，
真正不适用显式absent，不把所有字段当新fact/事务。

immutable completion criteria在create绑定exact admitted purpose/request，required child role
在spawn前固定；replan不放宽，改objective/criteria须新WorkOrder/admission。每row按其
原operation-specific authority与current source施行，纯收敛不续business权、合法读证据与
new effect仍独立。close必须原effects/所有descendants/result及resource ownership cleanup
收敛；failed cleanup不能靠timer结束。required failure优先、已commit cancel其次、全部
criteria已证才success；optional-result child也要 relinquish ownership。late conflict保历史
阻future result消费，不复活/重写。执行close不是Accounting/Artifact/Gate或zero-use证明。

本片补原其它row/field及同case段150父（135个case要求、15个typed允许关系）；
CT309另保同段27父（24case要求、3允许关系），本片另有Context质量5父。
这些类型/范围分开，不能把数量当已执行。15个具体row的case/allowed-pair直接对应
原matrix，self-contained原source明确；创建/atomic member/A-B-C/Handoff/ancestor effect/
failure-cancel/fencing/双resume/unknown migration/root-close/child result/cleanup/late usage/
callback等special cases保原要求。禁止unlisted edges和terminal resurrection。实际执行
测试、真实两独立Witness与运行证据仍待C3/C6/App/适用Gate，文档检查不代行为。

## 既有子覆盖与后继

[CT309已有覆盖表](R36_EXECUTION_DISPOSITION.md#已有覆盖与仍待c3)保CT06/58/61/62/64/
75/76/77/127各原有限r27/r28输入；不因本片同文重跑旧suite或升r36/current/durability。
[CT07 Context](../../spec/contract/candidates/context_v1/README.md)与
[CT94历史Context](../../spec/contract/candidates/context_revision_issuance_v1/README.md)只有限cuts/
CAS/provenance/质量与serial历史，不是r36 Memory原fact或真实来源认证。Workspace相关
writer/admission/settlement原有限profile只覆盖所选边，不是实际holder/endpoint/全tree证明。
本片不依赖未消费CT308文件或其r34待定结论，当前含义全部从当前树/完整r36可读。

原1105父当前有限C2现有组合不关闭其它domain/新增义务/传递源的全域C2；每work的C3
仍open。后继须把所有强制typed完整内容/可信role/source/ordinary read/current/phase/
失败重放/事务/consumer规范实际编码，App提供真实producer/受保护运行/持久性/物理
隔离/资源/fence证据；不能用App或未部署标签免缺规范。C4当前选型、C5闭包、C6最终
同输入Conformance、C7 Gate分别验收，真实安装执行关闭。[本片审查](CT325_REVIEW.md)。
