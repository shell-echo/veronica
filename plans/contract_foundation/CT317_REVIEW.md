# CT317 验证与独立审查

当前为 `accepted` 有限 C3 内容关系交付；不等完整 C2/C3 退出。范围和后继见
[计划](../CT317_R36_SCENARIO_SELECTION.md)与[当前关系](R36_SCENARIO_SELECTION.md)。

## 作者定向验证

完整 r36、60 effective ADR 及固定包外 tuple 的严格 accepted 消费核对通过。
当前目录与仅三文件的无 Git 组件各29项标准库合成测试通过；12路径/11本地链接
目标、UTF8LF/AST/Git检查通过。原 suite/旧工具依赖未变，不全量重跑。
旧 CT01 runtime 在本机不存在，本片不使用或修复它；使用已有 host Python 仅测试
本仓库标准库内容模型，不形成替代 runtime、OS 隔离或真实执行准入。

测试从规范推导 full Ref/whole bytes/独立 logical key、两版本共存/不择新、所选及
其它已知 version claim 冲突、跨 logical 不误冲突、缺 claim unknown、unknown 不
遮 known conflict、重放不升权、不可变与本地类型/容量/Unicode/Digest 边界。
abc/hello 的固定摘要向量独立于生产方法；body 非 Scenario 内容也可匹配，因此
native closure 明确保留未证。仅case子关系，不把 S1–S20/原49架构case改标执行。

## 独立双审

两位未参与设计实现者分别审精确 candidate 的语义与边界，先读原 r36 member10/
member01 与有效 BP05-001-R2 推预期，再核实现、测试断言及12路径当前文档。
两路 P1/P2/P3 与 blocker/major/minor 均0/0/0，无必要 finding 或修正。

审查者只读精确 Git 对象，未执行作者代码、测试或检查器，未写/联网/改 refs/
再委派。审查者未直接读取私有收据，运行结果按作者提供证据处理；不推测未读取
的原因。独立结论是对原规范、实现与断言的静态复核，不能称独立测试重现。
请求配置 default/gpt-6-astra/high/fork_turns=none；独立后端运行元数据不可见，
请求值不能证明实际型号。当前没有交付后返修轮次。

## 保持与后继

旧 r34 codec/schema/fixtures/pins、Blueprint/C1/原32表未改；不创造 Scenario
current/revocation/store 或事实。比较始终 unresolved，七项准入 flags false；
给定 claims 不变全域/持久 store。真实来源/独立信任/完整 native 闭包、ordinary
读/Handling/final OAD/A-B、window/time/current/use、注册事务/idempotency/
publication/expected-audit/recovery 仍须后继实际编码及验证，不靠清单代替。
全域 C2/C3、所有原父/传递与 CT309 未闭；安装及真实执行关闭，最终人工合并。

最终登记边界增量复核0/0/0；语义增量复核0/0/1指出收据可见性原因未证，
不能由一次路径查询失败推出正确位置不可见。已改为“未直接读取”的事实，
无代码/测试或范围变化，不使实质29+29/双审证据失效。两路精确修正文档增量复核
均0/0/0，原minor已闭，无新增finding。最终关闭登记仅记录已返回结论，提交者定向自检。
