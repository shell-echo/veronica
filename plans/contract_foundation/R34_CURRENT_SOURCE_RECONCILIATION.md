# r34 来源逐父语义桥接与有效 ADR 待办

## 本片实际增量

[CT304](../CT304_R34_CURRENT_SOURCE_RECONCILIATION.md)在完整 accepted r34 下，
把原 BP05 240、README 44、DECISIONS 声明区 130 共 414 source 接到当前
已有逐父语义处置。原十列、原反边保留；另列 3 个当前声明新增行。
这与 CT280 的文本定位不同：本片核定无父条目的限制性含义，并显式给出
逐父 current predicate、owner、phase、适用性及尚未完成的规范范围。
来源原文、逐父处置及上下文各有职责，引用存在不是语义充分性自动证明。

权威是 [C1](BLUEPRINT_INPUT_SCOPE.md)选择的完整 accepted r34 与有效 ADR；
[CT278 的三组 owner 核定](C2_C3_COMPLETION_PATH.md)、[CT280 定位](R34_TRACE_RECONCILIATION.md)
以及 main 已有 CT284–287/CT291 当前逐父处置只按实际范围复用。
本片没有导入 CT301/302/303 未合并分支文件，也没有把 CT303 的 Provider
79 父覆盖算入 main。CT303 已核 producer 停止点与 main 的原缺口一致，
不因该候选存在而解除任何缺口。

## 三表的语义与读法

| 表 | 实际覆盖与限制 |
|---|---|
| [来源](traceability/r34_current_source_reconciliation.csv) | 414 原 source 保原十列，current exact 原文/行段、literal/text/value 关系、source 职责、无父 context 分类及每父引用；3 新行无伪造 legacy 父。417 行不是417原子义务。 |
| [经父桥接](traceability/r34_current_source_parent_edges.csv) | 1370 个 source/父/disposition 三元组，含 957 个不同原父。current predicate/owner/phase/适用性及父自己的 direct/context work 分列复制；这是经原父的路由，**不是每个 source 直接 governing 全部 work 的新边**。 |
| [完整有效 ADR 待办](traceability/r34_effective_adr_audit.csv) | 60 有序 effective ADR，全帧、owner 标签、58 同载荷/两替换、原source/父、main 已关联父与明确 pending 父。原关联父并集4394，其中2232有main当前逐父引用、2162尚无；不等当前唯一义务数或完成率。 |

表中 original parent 与 existing current parent 的含义/适用性均须阅读。特别是
MR-U0003 已从 cleanup 介绍变 commissioning profile context，原 O-00-0491/
0978 的 cleanup/Admission 主谓词靠各自其它当前主源保留；本 source 不能直接
支持其旧谓词，更不能把其全部工作扇出成安装前置。MR-U0041 的数值角色与
O0869/0870 历史规则、O1081 的独立接受禁令也分别保留。

BP05 原 860 父在 CT284–287 已逐项处置，README/声明经原边选中97个 BP00
父，二者共957；没有新增957个已实现行为。来源表中299个有原父单位均有
main当前处置引用，其余115个原无父单位各有源文分类；不将无父行改成
`mapped`、删去、N/A 或当前全域通过。逐父表 `c3_status` 继续 not_closed_here，
case 未在本片执行；已有机器/合成测试仅能复用原范围。

## BP05 的79个无父来源逐类裁决

完整原文逐条保留在来源表。它们来自 member10 的9、member11的19、
member12的11以及四 BP05 ADR 的40个单位：

| 当前源类型 | 数量 | 本片裁决及仍须保留的约束 |
|---|---:|---|
| 章节/ADR标题 | 45 | 阅读/section边界，正文已有逐父 predicate/适用性不可因标题没有父而免除。 |
| 表头/分隔符 | 14 | 界定coverage/case/predecessor各列角色；各规范行仍required，不作为另一个domain事实或执行case。 |
| canonical START/END | 8 | 包/ADR完整性frame，按BP00精确grammar消费；不是业务producer或成熟度证据。 |
| Decision Revision identity | 4 | 精确本ADR identity标签，与effective声明/marker/payload一致；后缀不选择替换。 |
| Owner标签 | 4 | 仅本ADR命名角色，按Decision和对应成员限制writer/consumer；不是issuer认证，也不能取得其它owner事实。 |
| ADR Context段 | 4 | 明确不供应完整下游决定、实现/成熟度或其它owner事实；限制性含义保留，不能仅当无义metadata删除。 |

`context_source_ids`只提供同文件的相同section或同ADR可审查正文入口；三条
当前声明新增行另按包级声明关系显式引用README的MR-U0040/MR-U0041。它们不是
新的source→work、authority或运行依赖边。Context中“没有完整下游决定”不能
反推整域都需新Blueprint决定；已明确的关系可继续编码。原Scenario自身
current的真正待决含义仍保持 WD-G28，而非发明Scenario head或撤销服务。

## README/DECISIONS声明的当前含义

README全44单位均列出。MR1标题/六变化的定位沿CT280；规范解释沿
[包处置](R34_PACKAGE_DISPOSITION.md)，不重新定义包协议：

- MR2完整本地r34与旧包非base；MR3只有限commissioning context。
- MR23当前精确metadata/15 ordered keys与通用grammar分开。
- MR41是60 comparison/60 effective，R6仅替本地comparison R5、零append。
  MD27 current27是inherited R5，MD89 current91是effective R6；MD33/current33
  和MD95/current97的R2各保各自声明角色。r29旧58/append2/空replacement保历史。
- 新current62/63为两comparison行，current132为R6→R5 replacement行；原effective
  payload并未因此新增。它们按PK-W13/16/17核grammar/角色，不伪造新原父。
- MR43的Candidate文句不创record；实际accepted仍靠CT213/214原授权与独立
  预期。MR44拒Digest/Git/review替接受，并保持显式authorized rollback。

README的阅读链接、标题、`with:`、marker与DEC声明结构行保具体context，
不把包grammar的required结构错误解释成“没有领域父，所以可忽略”。

## 60有效ADR的覆盖与两种比较基线

58同identity载荷相对r29逐字相同，仅证载荷关系；仍须当前consumer、成员
引用、适用性和传递语义核定。表中main_pending_parent_ids逐项给出未有main
当前处置的原父；main_parent_refs是已有有限处置，不宣整ADR已关闭。
完整current ADR内的historical具体条款仍须按原revision scope解释，尤其
BP00-003/006/007的r2/r4/r7不能由effective身份泛化到r34。

相对r29的两替换为BP03-001-R1→R6、BP03R2-001-R1→R2；与r34 README的
“相对本地inherited comparison仅R6替R5”是两个不同问题。旧53 source保
历史，不扇出映射到新canonical payload；旧父存在current处置也不能证明
新payload全部逐义务穷尽。R6 current完整1358–1624与R2完整2055–2192另用
原Grant/OAD/供给/安装增量作有范围入口；dependency_open不改通过。

本次更精确的下一步是从表中2162个尚无main当前处置的原ADR关联父选择
有明确writer和输入的范围，补当前predicate/适用性/consumer与必要规范边，
再检查跨source传递闭包；其中BP02/BP04不能借未合并候选算已集成。未列入
414原source的member11新增块依原四增量独立跟进，不由BP05原860父覆盖
替代；当前全域规范总数仍unknown，不按表计数计算完成率。

## 五类后继预期与停止边界

正常：exact当前source/原父/owner/phase相符，只复用已证明范围；单错：把
inherited R5当effective或MR3当cleanup直接依据须拒其等价声明；unknown：
无current父行/无原父不能自行推N/A；replay：旧接受/来源receipt不证明当前
source或后继授权；phase：设计字段不需未来Result，actual Result需要真实
既有Evidence/current/适用前序。上述为文档检查预期，非执行领域case。

C2/C3仍in_progress。Memory6、Provider3、approval-use原writer/key、Scenario
自身current待决定问题、真实source/current与原predicate、独立信任/OS/
kernel/资源和安装执行停止点全部保留；未部署本身也不豁免规范C3。C4–C7
按原退出条件，不合并、不签发GateResult、不由Repository双审提升成熟度。
