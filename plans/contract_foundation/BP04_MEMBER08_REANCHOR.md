# member08 r34差异与原可靠性来源定位

沿[完整C1输入](BLUEPRINT_INPUT_SCOPE.md)和[独立接受预期](R34_BLUEPRINT_ACCEPTANCE.md)
选择完整r34。member08的r29/r34均518行，唯一差异是第6行revision
声明。原97来源单位全部按同一精确区间定位：96literal、M08-U0003
一处identity（5–9行声明段），保原kind/heading/处置/reason/义务链接。
见[映射](bp04-member08-r34-reanchor.json)、[计划](../CT276_BP04_MEMBER08_SOURCE_REANCHOR.md)、
[入口](../../tools/source_trace_probe/README.md)及[审查](CT276_REVIEW.md)。

## 已有覆盖及原开放范围

四固定增量表r30 Grant/r31 OAD/r33供给/r34安装没有member08记录，
仅说明这些表的观察范围，不推N/A、无依赖或全行语义穷尽。原342
来源中的本成员97、11ADR245各保原输入；完整818追溯行不重做。
714关联原义务有序ID和双向source链接保持，均保definition_gap/
implementation_ref none；完整owner/predicate/case/跨ADR/followup仍在
不变原CSV中自包含。714是原追溯行，不是唯一规范义务数或功能进度。
原mapped或文字相同不升当前实现/case通过；TF00/App非平台行的
surfaces none及followup不被重标为C6或Gate。

原[BP04边界](ATOMIC_TRACE.md#bp04-可靠性运维与受保护实际执行边界)的四来源映射是Resource policy、Capacity
bucket policy revisions、Backpressure/shedding/fairness policies及
ReliabilityProfile policy input，原明确issuer不改列未分配。八source
proof保原producer、stablekey/ownership、完整endpoint/effect/fence/
durableclaim、accounting应用水位、delivery closure、event/operability、
observation/export与Reliability evaluation；accounting及delivery分别
独立。五phase proof是append/versioned与Dispatch组合、Accounting
A-path各outcome、cleanup阶段、Capacity first/attach、运维source/
target/checkpoint。先C3核原source/current/编码/适用性，确需新owner/
含义返Blueprint，不凭B标签/selfseal/current Boolean补证。

源owner共提交source/current与Outbox，Publication/Inbox只写原attempt/
receipt或processing attempt，目的owner写自身final receipt/后继/
watermark/Outbox。Dispatch写派发知识/normalized outcome，Provider
Convergence只写自身保护观察/delivery/migration，BP02保semantic
completion。Accounting仅应用原BP03R1本type合法输出，不把授权、
应用结果或unknown互相替代。各本地序列点不合为global snapshot。

物理write仍需producer认证、耐久claim、完整端点覆盖及actual effect/
fence排序/ack证明，Repository接受/定位/模拟都不能解除。负面Lease
不证明旧holder quiescent；有限cleanup one-attempt/no-resend不借通用
retry重发，历史route/receipt不恢复当前effect许可，也不等于absence/
reuse。event首次读取参数不预存未来item，运维每affectedauthority的
source/current/phase独立证明，未列面不能猜N/A。原TF00技术假设与
非权威报告不选择基础设施、发ReliabilityProfile或满足Gate。

## 校验与剩余边界

入口复用已审member00纯函数和既有薄Adapter模式，固定两版成员、原
source/obligations及四表共8输入pin，使用stdlib且只读固定路径；无
新依赖、网络/Git/原包helper或写入。pin及C1 tuple只作Repository输入
限制，不认证publisher/current或重验完整包接受。正文除第6行替换
须全同，原处置/链接、空选择与714原未闭范围不得升级。

17定向测试通过，实际CLI当前/11文件最小无Git结果相同；11路径/
18新增本地链接含anchor及结果登记/UTF8LF/diff通过，独立双审各
P1/P2/P3=0/0/0。
证据仅覆盖定位校验器，不是领域case、全行
语义迁移、完整包或全仓无Git验收。原32表/Blueprint/机器/锁/共享和
旧工具测试/guard保持，六proof/五false、CT267停点/kernel反证和C2/U2/
C3及真实current/独立认证/物理write/安装执行SDKVM前置未闭；不重跑
旧矩阵/密码/SDK或旧大制品hash，不运行TF00或实际端点。
